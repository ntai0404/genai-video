"""Compose tagged speech and small, pinned CC0 reactions before final mastering."""
import re
import subprocess as sp
import sys
import unicodedata
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

from contracts import local, need, read, sha
from dialogue import RATE, TAG, TAGS
from mastering import edge_check, levels, protect_edges

ROOT = Path(__file__).with_name('vocal-cues')
LOCK = ROOT / 'sources.json'
FADE = round(.018 * RATE)
# Relative to dialogue. Leave space for the words even on an emphatic reaction.
OFFSET = dict(speech=0., chuckle=-3., laugh=-2., scoff=-3., sigh=-3., throat=-3., gasp=-3.,
              sob=-3., yawn=-4., cough=-4., um=-3., wow=-2., pant=-4.)
NATIVE = ('cười', 'cuoi', 'chuckle', 'thở dài', 'tho dai', 'sigh', 'hắng giọng', 'hang giong',
          'clear throat', '<|emotion_1|>', '<|emotion_2|>', '<|emotion_3|>')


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
    match = row.get('cueMatch', 'none')
    need(match in ('none', 'praat', 'rubber'), 'cueMatch must be none, praat or rubber')
    if not TAG.search(text):
        need(not {'cueBank', 'cueMode', 'cueMatch'}.intersection(row), 'cue options require a tag')
        return None
    parts = split(text)
    if mode == 'native':
        need(bank == 'auto' and match == 'none', 'native tags do not use a cue bank or pitch matching')
        need(row.get('engine', 'vieneu') == 'vieneu' and all(
            token.strip('[] ').casefold() in NATIVE for kind, token in parts if kind != 'speech'),
            'native tags are only available for legacy VieNeu reactions')
        return dict(mode=mode)
    result = dict(mode=mode, bank=bank, lock=sha(LOCK))
    if match != 'none':
        result['match'] = match
    return result


def cue(meta):
    path = local(ROOT, meta['path'])
    need(meta['license'] == 'CC0-1.0' and not path.is_symlink() and path.is_file()
         and path.stat().st_size == meta['bytes'] and sha(path) == meta['sha256'], 'invalid vocal cue source')
    rate, samples = wavfile.read(path)
    need(rate == meta['rate'] and rate in (44100, RATE) and samples.dtype == np.int16
         and samples.ndim == 1 and len(samples) > 2 * FADE, 'invalid vocal cue PCM')
    x = samples.astype(float) / 32768
    if rate != RATE:
        x = signal.resample_poly(x, 160, 147)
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


def _f0(pm, samples):
    track = pm.Sound(samples, 24000).to_pitch_ac(time_step=.01, pitch_floor=65, pitch_ceiling=540)
    hz = track.selected_array['frequency']
    voiced = hz[hz > 0]
    return (float(np.median(voiced)) if len(voiced) >= 6 else 0.), len(voiced) / max(1, len(hz))


def _rubber(x, ratio, formants):
    filt = f'rubberband=pitch={ratio:.6f}:formant={formants}:pitchq=quality'
    proc = sp.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'f32le', '-ar', '24000', '-ac', '1',
                   '-i', 'pipe:0', '-af', filt, '-f', 'f32le', 'pipe:1'],
                  input=x.astype('<f4').tobytes(), capture_output=True, timeout=30)
    need(not proc.returncode, 'cueMatch requires FFmpeg with the rubberband filter')
    return np.frombuffer(proc.stdout, '<f4')


def match_pitch(cut, speech, method):
    """Survey BALANCE, conditions B to C. Never process the speaker or change dialogue timing."""
    lib = str(ROOT.parents[1] / 'runs/voice-runtime/lib')
    if lib not in sys.path:
        sys.path.insert(0, lib)
    try:
        import parselmouth as pm
    except ImportError as exc:
        raise ValueError('install praat-parselmouth for cueMatch (see VieNeu.md)') from exc
    x = signal.resample_poly(cut[FADE:-FADE], 1, 2)
    base, fraction = _f0(pm, x)
    target, _ = _f0(pm, signal.resample_poly(speech, 1, 2))
    voiced = base > 0 and fraction >= .2
    ratio = float(np.clip((target or 202) / (base or 192), .85, 1.17)) if voiced else 1.055
    form = float(np.clip(ratio**.55, .93, 1.09))
    fallback = None
    if method == 'rubber':
        algo, form = 'rubberband-preserved', 1.
        y = _rubber(x, ratio, 'preserved')
    else:
        if voiced:
            try:
                algo = 'praat'
                y = pm.praat.call(pm.Sound(x, 24000), 'Change gender', 65., 540., form,
                                  base * ratio, 1., 1.).values[0]
            except pm.PraatError:
                fallback = 'Praat error'
        else:
            fallback = 'low voicing'
        if fallback:
            algo, form = 'rubberband-shifted', ratio
            y = _rubber(x, ratio, 'shifted')
    need(.7 * len(x) < len(y) < 1.3 * len(x) and np.isfinite(y).all(), 'invalid matched cue')
    result = signal.resample_poly(y.astype(float), 2, 1)
    return np.pad(result, FADE), dict(algorithm=algo, fallback=fallback, pitchFactor=ratio,
                                     formantFactor=form, localF0Hz=base, voiceF0Hz=target,
                                     voicedFraction=round(fraction, 3))


def compose(text, config, speak):
    """Use actual speech, never a name or a speaker ID, to estimate the vocal register."""
    need(config['lock'] == sha(LOCK), 'cue source lock changed')
    parts = split(text)
    speech = [speak(s) for kind, s in parts if kind == 'speech']
    hz = pitch(speech)
    target = np.concatenate(speech)[:RATE * 12] if 'match' in config else None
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
            if target is not None:
                x, item['match'] = match_pitch(x, target, config['match'])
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
