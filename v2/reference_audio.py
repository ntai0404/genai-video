"""Local speech activity, bounded text decoding and energy cues. No model auto-download."""
import math
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import unicodedata
import wave

import numpy as np

from contracts import Q, need, read, sha
from montage import FF, INPUT
import voice_asr

LOCK = Path(__file__).with_name('reference-lock.json')
CACHE = LOCK.parents[1]/'runs/reference-models'
RATE = 16000
HOP = 320


def weights(*, fetch=False, mirror=None):
    spec = read(LOCK)
    need(spec['model'] == 'silero_vad.onnx' and spec['runtime'] == 'sherpa-onnx'
         and spec['version'] == read(voice_asr.LOCK)['version'] and spec['provider'] == 'cpu'
         and spec['rate'] == RATE and re.fullmatch('[0-9a-f]{64}', spec['sha256'])
         and 0 < spec['bytes'] < 10**7 and spec['url'].startswith('https://'), 'Silero lock')
    need(mirror is None or fetch, '--from-dir requires --fetch')
    dest = CACHE/spec['model']
    need(dest.absolute() == dest.resolve() and not dest.is_symlink(), 'Silero cache path')

    def valid(p):
        return p.is_file() and p.stat().st_size == spec['bytes'] and sha(p) == spec['sha256']

    if not valid(dest):
        need(fetch, 'missing or corrupt Silero, run reference.py install --fetch')
        CACHE.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as temp:
            part = Path(temp)/'vad.part'
            if mirror is not None:
                shutil.copyfile(Path(mirror)/dest.name, part)
            else:
                sp.run(['curl.exe', '--proto', '=https', '--proto-redir', '=https', '-fsSL',
                        '--max-time', '180', '--max-filesize', str(spec['bytes']),
                        spec['url'], '-o', part], check=True)
            need(valid(part), 'Silero hash mismatch')
            part.replace(dest)
    return dest


def speech(samples):
    model = weights()
    sherpa = voice_asr.runtime()
    cfg = sherpa.VadModelConfig()
    cfg.sample_rate = RATE
    cfg.num_threads = 1
    cfg.silero_vad.model = str(model)
    cfg.silero_vad.min_silence_duration = .30
    cfg.silero_vad.min_speech_duration = .18
    cfg.silero_vad.max_speech_duration = 15
    detector = sherpa.VoiceActivityDetector(cfg, buffer_size_in_seconds=30)
    hop = cfg.silero_vad.window_size
    regions = []
    for i in range(0, len(samples), hop):
        block = samples[i:i+hop]
        detector.accept_waveform(block if len(block) == hop else np.pad(block, (0, hop-len(block))))
        if i+hop >= len(samples):
            detector.flush()
        while not detector.empty():
            segment = detector.front
            start = max(0, segment.start)
            end = min(len(samples), start+len(segment.samples))
            if start < end:
                if regions and start-regions[-1][1] < RATE*.2:
                    regions[-1][1] = max(regions[-1][1], end)
                else:
                    regions.append([start, end])
            detector.pop()
    return [[round(a/RATE, 4), round(b/RATE, 4)] for a, b in regions]


def chunks(x, pho):
    # A quiet 100 ms window inside the safe range, no silent trimming or lexical prompt.
    first = 0
    while first < len(x):
        stop = len(x)
        if stop-first > (20 if pho else 16)*RATE:
            left = first + (10 if pho else 8)*RATE
            right = first + (18 if pho else 15)*RATE
            power = np.mean(x[left:right].reshape(-1, 1600)**2, axis=1)
            stop = left + 1600*int(power.argmin()) + 800
        yield first, stop
        first = stop


def transcribe(x, engine):
    need(engine in ('pho', 'viet'), 'Vietnamese decoder')
    pho = engine == 'pho'
    asr = voice_asr.VietASR(voice_asr.WITH_PHO if pho else voice_asr.BUILTIN)
    rows = []
    for a, b in chunks(x, pho):
        words = asr.transcribe(x[a:b], pho=pho)
        if words:
            rows.append(dict(start=round(a/RATE, 4), end=round(b/RATE, 4), text=words))
    return rows


def sidecar(path, duration):
    data = path.read_text(encoding='utf-8-sig').strip()
    need(data and '\0' not in data, 'empty transcript')
    if path.suffix.lower() == '.txt':
        return [dict(start=None, end=None, text=data)]
    need(path.suffix.lower() == '.srt', 'transcript must be UTF-8 .srt or .txt')

    def stamp(s):
        m = re.fullmatch(r'(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})', s.strip())
        need(m, 'SRT timestamp')
        h, minute, sec, ms = map(int, m.groups())
        return 3600*h + minute*60 + sec + ms/1000

    rows = []
    for paragraph in re.split(r'\n[ \t]*\n+', data):
        lines = paragraph.strip().splitlines()
        if lines and lines[0].strip().isdecimal():
            lines.pop(0)
        need(len(lines) > 1 and lines[0].count('-->') == 1, 'SRT cue')
        a, b = map(stamp, lines[0].split('-->'))
        text = ' '.join(lines[1:]).strip()
        need(text and a < b <= duration+.05 and (not rows or a >= rows[-1]['start']), 'SRT range / order')
        rows.append(dict(start=a, end=b, text=text))
    return rows


def pcm(path, *, stem=False):
    limit = ['-protocol_whitelist','file','-format_whitelist','wav,flac'] if stem else INPUT
    raw = sp.check_output([*FF, *limit, '-i', str(path.resolve()), '-map','0:a:0','-ac','1',
                           '-ar', str(RATE), '-f','f32le','-'])
    x = np.frombuffer(raw, '<f4').copy()
    need(x.size and np.isfinite(x).all(), 'invalid audio')
    return x


def aligned(path, profile, seconds, audio_start):
    """Place decoded mono samples on the actual first video PTS, including silent gaps."""
    x = pcm(path)
    offset = round((Q(audio_start)-profile['firstPTS']*Q(profile['timeBase']))*RATE)
    length = round(seconds*RATE)
    need(offset < length and -offset < len(x), 'no audio overlap')
    return np.pad(x[max(0,-offset):], (max(0,offset), max(0,length-len(x)-offset)))[:length], offset


def write_wav(path, x):
    with wave.open(str(path), 'wb') as w:
        w.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        w.writeframes(np.clip(np.rint(x*32768), -32768, 32767).astype('<i2').tobytes())


def energy(x):
    """20 ms RMS and positive spectral flux. Summarise in 100 ms display windows."""
    blocks = np.pad(x, (0, (-len(x)) % HOP)).reshape(-1, HOP)
    power = np.mean(blocks**2, axis=1)
    db = 10*np.log10(np.maximum(power, 1e-10))
    fft = np.abs(np.fft.rfft(blocks*np.hanning(HOP), axis=1))
    flux = np.maximum(np.diff(fft, axis=0, prepend=fft[:1]), 0).sum(1)
    peaks = []
    threshold = max(.05, float(np.percentile(flux, 90)))
    blocked = np.zeros(len(flux), dtype=bool)
    for i in np.argsort(-flux):
        if flux[i] < threshold or len(peaks) >= math.ceil(len(db)/50*1.2):
            break
        if not blocked[i]:
            peaks.append(int(i))
            blocked[max(0,i-7):i+8] = True
    peaks.sort()
    values = [round(10*math.log10(max(1e-10, float(np.mean(power[i:i+5])))), 1)
              for i in range(0,len(power),5)]
    changes = []
    for i in range(3,len(values)-2):
        diff = np.median(values[i:i+3]) - np.median(values[i-3:i])
        if abs(diff) >= 10 and (not changes or i/10-changes[-1]['t'] >= .4):
            changes.append(dict(t=i/10, deltaDb=round(float(diff), 1)))
    return dict(dbfs=values, transitions=changes,
                attacks=[dict(t=i/50, dbfs=round(float(db[i]),1), flux=round(float(flux[i]),2)) for i in peaks])


def units(text):
    return re.findall(r'\w+', unicodedata.normalize('NFC', text), flags=re.UNICODE)


def analyze(path, profile, folder, *, language='vi', asr=None, transcript=None, stems=None, collect=None):
    seconds = float(profile['frames']/Q(profile['fps']))
    vi = language.lower().split('-')[0] == 'vi'
    mode = asr if asr is not None else ('pho' if vi and not transcript else 'none')
    need(mode in ('pho','viet','both','none') and (mode=='none' or (vi and not transcript)),
         'select Vietnamese ASR or external transcript')
    rows = sidecar(transcript, seconds) if transcript else []
    result = dict(language=language, transcript='sidecar' if transcript else 'none',
                  lines=rows, measured=False, layers={}, speech=[], pauses=[], seconds=round(seconds,4))
    streams = sp.check_output(['ffprobe','-v','error',*INPUT,'-select_streams','a:0',
                               '-show_entries','stream=start_time,index','-of','json',str(path.resolve())])
    import json
    audio = json.loads(streams)['streams']
    if audio:
        x, offset = aligned(path, profile, seconds, audio[0].get('start_time','0'))
        length = len(x)
        tracks = {'mix':x}
        for name, file in (stems or {}).items():
            need(name in ('vocals','music','effects'), 'unknown stem')
            y = pcm(file, stem=True)
            need(abs(len(y)-length) <= RATE*.1,'unaligned stem length')
            tracks[name] = np.pad(y[:length],(0,max(0,length-len(y))))
        if collect is not None:
            collect.extend(tracks.values())
        spoken = tracks.get('vocals',x)
        regions = speech(spoken)
        active = round(sum(b-a for a,b in regions),4)
        for name, samples in tracks.items():
            result['layers'][name] = energy(samples)
        write_wav(folder/'listen.wav', x)
        if 'vocals' in tracks:
            write_wav(folder/'speech.wav', spoken)
        result.update(measured=True, sampleRate=RATE, windowMs=100, offsetSamples=offset,
                      vad='Silero', vadHash=sha(weights()), vadInput='vocals' if 'vocals' in tracks else 'mix',
                      speech=regions, active=active, duty=round(active/seconds,4),
                      pauses=[[b,c] for (_,b),(c,_) in zip(regions, regions[1:]) if c-b>=.30],
                      limits='Mix peaks may be speech. Separated layers are supplied estimates, not event labels.')
        if mode != 'none' and regions:
            primary = 'viet' if mode=='viet' else 'pho'
            rows = transcribe(x, primary)
            result.update(transcript=primary, lines=rows, timing='chunk, not word',
                          asrLock=sha(voice_asr.LOCK), phoLock=sha(voice_asr.PHO_LOCK) if primary=='pho' else None)
            if mode == 'both':
                result['alternate'] = dict(transcript='viet',lines=transcribe(x,'viet'))
    else:
        need(not stems, 'stems without audio')
    n = sum(len(units(line['text'])) for line in rows)
    result.update(units=n if rows else None, unitsPerSecond=round(n/seconds,3) if rows else None,
                  unitsPerSpeechSecond=round(n/result['active'],3) if rows and result.get('active') else None)
    return result
