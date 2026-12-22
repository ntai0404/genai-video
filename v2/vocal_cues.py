"""Compose tagged speech and small, pinned CC0 reactions before final mastering."""
import re
import subprocess as sp
import unicodedata
from pathlib import Path

import numpy as np
from scipy import signal

from contracts import local, need, read, sha
from dialogue import RATE, TAG
from mastering import edge_check, levels, protect_edges

ROOT = Path(__file__).with_name('vocal-cues')
LOCK = ROOT / 'sources.json'
FADE = round(.018 * RATE)
TAGS = {
    'laugh': ('cười', 'cuoi', 'chuckle', '<|emotion_1|>'),
    'sigh': ('thở dài', 'tho dai', 'sigh', '<|emotion_2|>'),
    'throat': ('hắng giọng', 'hang giong', 'clear throat', '<|emotion_3|>'),
}
# Relative to the dialogue. Breathing should not compete with a stressed syllable.
OFFSET = {'speech': 0., 'laugh': -2., 'sigh': -3., 'throat': -3.}


def split(text):
    text = unicodedata.normalize('NFC', text)
    parts = []
    pos = 0

    def words(s):
        s = re.sub(r'^[\s,.:;!?…]+', '', s).strip()
        if re.search(r'\w', s):
            parts.append(('speech', s))

    for match in TAG.finditer(text):
        words(text[pos:match.start()])
        token = ' '.join(match[0].strip('[]').casefold().split())
        if token.startswith('<'):
            token = re.sub(r'\s+', '', token)
        action = next((k for k, names in TAGS.items() if token in names), None)
        need(action, 'unsupported emotion token')
        parts.append((action, match[0]))
        pos = match.end()
    words(text[pos:])
    need(any(kind == 'speech' for kind, _ in parts), 'tags require spoken text')
    return parts


def plan(row):
    text = unicodedata.normalize('NFC', row['text'])
    mode = row.get('cueMode', 'hybrid')
    bank = row.get('cueBank', 'auto')
    need(mode in ('hybrid', 'native') and bank in ('auto', 'low', 'high'), 'cue mode or bank')
    if not TAG.search(text):
        need('cueBank' not in row and 'cueMode' not in row, 'cue options require a tag')
        return None
    split(text)
    if mode == 'native':
        need(bank == 'auto', 'native tags do not use a cue bank')
        return dict(mode=mode)
    return dict(mode=mode, bank=bank, lock=sha(LOCK))


def cue(meta):
    path = local(ROOT, meta['path'])
    need(meta['license'] == 'CC0-1.0' and not path.is_symlink() and path.is_file()
         and path.stat().st_size == meta['bytes'] and sha(path) == meta['sha256'], 'invalid vocal cue source')
    wave = sp.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'mp3', '-i', str(path),
                   '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], stdout=sp.PIPE, check=True)
    samples = np.frombuffer(wave.stdout, '<f4').astype(float)
    a, b = (round(t * RATE / 1000) for t in meta['trimMs'])
    need(0 <= a < b <= len(samples) and np.isfinite(samples).all(), 'invalid vocal cue range')
    x = samples[a:b]
    # Round off both cut points before the crossfade, including tags at either edge.
    x[:FADE] *= np.linspace(0, 1, FADE)
    x[-FADE:] *= np.linspace(1, 0, FADE)
    return np.pad(x, FADE)


def pitch(segments):
    """Median periodicity of voiced windows, only to select between the two cue registers."""
    estimates = []
    for part in segments:
        x = signal.resample_poly(part[:3 * RATE], 1, 6)
        for i in range(0, len(x) - 320, 240):
            frame = x[i:i+320]
            if np.max(abs(frame)) < .015:
                continue
            f = frame - frame.mean()
            ac = signal.correlate(f, f, mode='full')[319:]
            peaks = signal.find_peaks(ac[:111])[0]
            valid = [p for p in peaks if p >= 21 and ac[p] > .42 * ac[0]]
            if valid:
                estimates.append(8000 / max(valid, key=ac.__getitem__))
    return round(float(np.median(estimates)), 1) if estimates else None


def compose(text, config, speak):
    """Use actual speech, never a name or a speaker ID, to estimate the vocal register."""
    need(config['lock'] == sha(LOCK), 'cue source lock changed')
    parts = split(text)
    speech = [speak(s) for kind, s in parts if kind == 'speech']
    hz = pitch(speech)
    bank = config['bank']
    if bank == 'auto':
        bank = 'high' if hz and hz >= 165 else 'low'
    sources = read(LOCK)[bank]
    log, chunks = [], []
    total = 0
    raw_flags = []
    ramp = np.sin(np.linspace(0, np.pi/2, FADE)) ** 2
    for kind, s in parts:
        item = dict(kind=kind, text=s)
        if kind == 'speech':
            x = speech.pop(0)
            # Compare the same peak-normalized input as the standalone raw-take check.
            item['edges'], item['flags'] = edge_check(x / np.max(abs(x)) * (24000 / 32768))
            raw_flags.extend(item['flags'])
            x = protect_edges(x)[0]
        else:
            item['source'] = sources[kind]
            x = cue(sources[kind])
        measured = levels(x)
        value = measured['lufs']
        ref = value if value is not None else measured['rmsDbfs']
        gain = -20 + OFFSET[kind] - ref
        need(np.isfinite(x).all() and np.max(abs(x)) > .001 and gain < 45, 'empty vocal segment')
        x = x * 10 ** (gain / 20)
        start = total
        if chunks:
            start -= FADE
            chunks[-1][-FADE:] = chunks[-1][-FADE:] * (1 - ramp) + x[:FADE] * ramp
            x = x[FADE:]
        chunks.append(x)
        total += len(x)
        log.append(dict(item, rawStart=start, rawEnd=total, meter='LUFS' if value is not None else 'RMS',
                        measured=ref, gainDb=round(gain, 2), relativeDb=OFFSET[kind]))
    return np.concatenate(chunks), dict(bank=bank, pitchHz=hz, crossfadeSamples=FADE, segments=log,
                                        speechFlags=sorted(set(raw_flags)))
