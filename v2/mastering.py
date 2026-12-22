"""Offline 48 kHz dialogue processing. Input and output are distinct, hashable PCM16 files."""

import json
import math
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile

from contracts import need, sha
from dialogue import RATE, clean_text, window

TARGET = -20.0
CEILING = -2.0
MAX_TEMPO = 1.15
PAD = round(0.045 * RATE)
FADE = round(0.004 * RATE)


def db(value):
    return 20 * math.log10(max(float(value), 1e-12))


def ffmpeg(x, *args):
    return sp.run(
        ['ffmpeg', '-nostdin', '-hide_banner', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', 'pipe:0', *args],
        input=np.asarray(x, '<f4').tobytes(),
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        check=True,
    )


def levels(x):
    """Use the FFmpeg loudnorm input meter. Short signals may not fill a gated LUFS block."""
    result = ffmpeg(x, '-af', 'loudnorm=print_format=json', '-f', 'null', '-')
    log = result.stderr.decode('utf8', 'replace')
    metrics = json.JSONDecoder().raw_decode(log[log.rfind('{') :])[0]
    loud = float(metrics['input_i'])
    peak = float(metrics['input_tp'])
    if not math.isfinite(peak):
        peak = db(abs(signal.resample_poly(x, 4, 1)).max())
    return dict(
        samples=len(x),
        seconds=round(len(x) / RATE, 6),
        lufs=loud if math.isfinite(loud) else None,
        truePeakDbtp=round(peak, 3),
        rmsDbfs=round(db(np.sqrt(np.mean(x * x))), 3),
    )


def protect_edges(x):
    # A quiet consonant can be well below the speech detector threshold. Use individual
    # samples for editing and a separate energy envelope for warnings and caption timing.
    nz = np.flatnonzero(abs(x) > 4 / 32768)
    need(len(nz), 'empty input for mastering')
    head, tail = int(nz[0]), len(x) - int(nz[-1]) - 1
    left, right = max(0, head - PAD), max(0, tail - PAD)
    pad_l, pad_r = max(0, PAD - head), max(0, PAD - tail)
    y = np.pad(x[left : len(x) - right], (pad_l, pad_r))
    # If the source already starts mid-wave, bridge that edge without fading the phoneme.
    ramp = np.sin(np.linspace(0, np.pi / 2, FADE)) ** 2
    for end, pad in ((y, pad_l), (y[::-1], pad_r)):
        n = min(pad, FADE)
        if n:
            end[pad - n : pad] = end[pad] * ramp[:n] if n == FADE else 0
        end[:FADE] *= ramp
    return y, dict(
        headSamples=left, tailSamples=right, padHead=pad_l, padTail=pad_r, guardMs=45, fadeMs=4, thresholdPcm=4
    )


def fit(x, maximum, key):
    if maximum is None or len(x) <= maximum:
        return x, 1.0, 'none'
    required = len(x) / maximum
    excess = (len(x) - maximum) / RATE
    need(
        required <= MAX_TEMPO,
        f'{key} exceeds slot by {excess:.4f}s ({required:.4f}x > {MAX_TEMPO}x). Shorten the line or change voice.',
    )
    # Filters may return a slightly different number of samples than requested.
    # Never truncate their output. Retry from the original with a bounded correction.
    for family in ('rubberband', 'atempo'):
        speed = required
        for _ in range(4):
            filt = (
                f'rubberband=tempo={speed:.10f}:pitch=1:formant=preserved:transients=smooth'
                if family == 'rubberband'
                else f'atempo={speed:.10f}'
            )
            try:
                proc = ffmpeg(x, '-af', filt, '-ar', str(RATE), '-ac', '1', '-f', 'f32le', '-')
            except sp.CalledProcessError:
                break
            y = np.frombuffer(proc.stdout, '<f4').astype(float)
            if not len(y) or len(y) < maximum - 0.040 * RATE:
                break
            if len(y) <= maximum:
                return np.pad(y, (0, maximum - len(y))), speed, family
            if speed >= MAX_TEMPO:
                break
            speed = min(MAX_TEMPO, speed * (len(y) + 48) / maximum)
    raise ValueError(f'{key} exceeds slot by {excess:.4f}s. No safe local fit without truncation.')


def limit(x):
    """Look ahead at 4x sample rate. Smooth the gain around peaks, then meter the real PCM."""
    up = signal.resample_poly(x, 4, 1)
    ceiling = 10 ** ((CEILING - 0.25) / 20)
    if np.max(abs(up)) <= ceiling:
        return x, 0.0
    size = 4 * round(0.004 * RATE)
    envelope = ndimage.maximum_filter1d(abs(up), 2 * size + 1)
    gain = ndimage.uniform_filter1d(np.minimum(1, ceiling / np.maximum(envelope, 1e-9)), size)
    return signal.resample_poly(up * gain, 1, 4), round(-db(gain.min()), 3)


def normalize(x):
    measured = levels(x)
    reference = measured['lufs']
    if reference is None:
        reference = measured['rmsDbfs']
    trim_db = TARGET - reference
    y, reduction = limit(x * 10 ** (trim_db / 20))
    correction = 0.0
    for _ in range(3):
        need(np.isfinite(y).all() and abs(y).max() < 1, 'unsafe dialogue peak')
        pcm = np.rint(y * 32767).astype('<i2')
        post = levels(pcm.astype(float) / 32768)
        if post['truePeakDbtp'] <= CEILING:
            return (
                pcm,
                post,
                dict(
                    target=TARGET,
                    meter='LUFS' if measured['lufs'] is not None else 'RMS',
                    gainDb=round(trim_db, 3),
                    ceilingDbtp=CEILING,
                    limiterReductionDb=reduction,
                    safetyGainDb=round(correction, 3),
                ),
            )
        diff = CEILING - post['truePeakDbtp'] - 0.1
        correction += diff
        y *= 10 ** (diff / 20)
    raise ValueError('true peak above ceiling')


def edge_check(raw):
    """Observe exposed edges before any padding or fades can hide a cut onset."""
    hop = RATE // 100
    start = db(np.sqrt(np.mean(raw[:hop] ** 2)))
    onset = db(np.sqrt(np.mean(raw[:2 * hop] ** 2)))
    end = db(np.sqrt(np.mean(raw[-hop:] ** 2)))
    flags = []
    if start > -38:
        flags.append('HOT_START')
    elif onset > -38:
        flags.append('EARLY_ONSET')
    if end > -38:
        flags.append('HOT_END')
    return dict(first10msDbfs=round(start, 1), first20msDbfs=round(onset, 1),
                last10msDbfs=round(end, 1)), flags


def check_take(text, raw, final):
    hop = RATE // 100
    frames = np.pad(final, (0, -len(final) % hop)).reshape(-1, hop)
    rms = np.sqrt(np.mean(frames**2, axis=1))
    active = np.flatnonzero(rms > max(0.001, 0.025 * rms.max()))
    need(len(active), 'no speech activity')
    first, last = int(active[0]), int(active[-1])
    duration = (last - first + 1) / 100
    units = len(re.findall(r'\w+', clean_text(text), re.UNICODE))
    pace = round(units / duration, 2)
    pause = int(max(np.diff(active), default=1) - 1) * 10
    edges, edge_flags = edge_check(raw)
    flags = []
    if units and pace > 7:
        flags.append('FAST_OR_MISSING_WORDS')
    if units and pace < 2:
        flags.append('SLOW_OR_EXTRA_WORDS')
    flags.extend(edge_flags)
    if pause >= 750:
        flags.append('LONG_PAUSE')
    return dict(
        wordUnits=units,
        syllablesPerSecond=pace,
        activeSpanMs=round(duration * 1000),
        longestPauseMs=pause,
        **edges,
        proxy='whitespace words, 10 ms energy windows',
    ), flags


def asr_check(wav, model, text):
    """Use the pinned transducer, or a local legacy whisper.cpp file with fixed filter arguments."""
    from voice_asr import MODELS, VietASR, compare
    if str(model) in MODELS:
        model = VietASR(str(model))
    if isinstance(model, VietASR):
        return model.check(wav, text)
    import time
    start = time.perf_counter()
    model = Path(model).resolve(strict=True)
    need(model.is_file() and model.suffix.lower() == '.bin', 'local whisper.cpp .bin weights required')
    # The model may live on another drive or have spaces in its path. Pass a simple
    # relative name to libavfilter without interpolating untrusted paths into it.
    with tempfile.TemporaryDirectory(dir=wav.parent) as tmp:
        link = Path(tmp) / 'model.bin'
        try:
            os.link(model, link)
        except OSError:
            import shutil

            shutil.copyfile(model, link)
        proc = sp.run(
            [
                'ffmpeg',
                '-nostdin',
                '-v',
                'error',
                '-i',
                str(wav.resolve()),
                '-af',
                'whisper=model=model.bin:language=vi:use_gpu=0:queue=10:destination=words.txt:format=text',
                '-f',
                'null',
                '-',
            ],
            cwd=tmp,
            stderr=sp.PIPE,
        )
        need(
            proc.returncode == 0 and (Path(tmp) / 'words.txt').is_file(),
            'local ASR failed: check FFmpeg whisper filter and Vietnamese .bin weights',
        )
        heard = (Path(tmp) / 'words.txt').read_text(encoding='utf8').strip()

        return dict(compare(text, heard), model=sha(model), engine='ffmpeg whisper CPU', wavSha256=sha(wav),
                    elapsedMs=round(1000 * (time.perf_counter() - start), 2))


def master(raw, dest, row, asr=None):
    rate, data = wavfile.read(raw)
    need(rate == RATE and data.dtype == np.int16 and data.ndim == 1, 'raw take must be mono PCM16 48 kHz')
    x = data.astype(float) / 32768
    before = levels(x)
    y, trim = protect_edges(x)
    # A gentle causal single pole avoids pre-ringing at consonants.
    y = signal.sosfilt(signal.butter(1, 75, btype='highpass', fs=RATE, output='sos'), y)
    _, maximum = window(row)
    trimmed = len(y)
    y, tempo, algorithm = fit(y, maximum, row['id'])
    pcm, after, gain = normalize(y)
    gain['highpassHz'] = 75
    if algorithm == 'rubberband':
        gain['rubberband'] = dict(pitch=1, formant='preserved', transients='smooth')
    wavfile.write(dest, RATE, pcm)
    checks, flags = check_take(row['text'], x, pcm.astype(float) / 32768)
    if after['lufs'] is not None and abs(after['lufs'] - TARGET) > 1:
        flags.append('LOUDNESS_OFFSET')
    if asr is not None:
        checks['asr'] = asr_check(dest, asr, row['text'])
        flags.extend(checks['asr'].get('flags', ()))
        if checks['asr']['similarity'] < 0.8 and 'ASR_MISMATCH' not in flags:
            flags.append('ASR_MISMATCH')
    return dict(
        samples=len(pcm),
        sha256=sha(dest),
        pcmPeak=int(np.abs(pcm).max()),
        raw=dict(path=raw.name, sha256=sha(raw), **before),
        after=after,
        mastering=gain,
        trim=trim,
        trimmedSamples=trimmed,
        timeStretch=round(tempo, 8),
        tempoFilter=algorithm,
        maxSamples=maximum,
        checks=checks,
        flags=flags,
    )
