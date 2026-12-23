"""Pinned, optional speech backends. No model discovery, installer or remote call during local recording."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
import zipfile

from contracts import local, need, read, save, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'runs/voice-runtime'
KOKORO = HERE / 'kokoro-lock.json'
ACTING = HERE / 'acting-lock.json'
ENGINES = ('vieneu', 'kokoro', 'qwen3', 'voxcpm2')
LANGUAGES = dict(en='English', es='Spanish', fr='French', de='German', it='Italian', pt='Portuguese',
                 ru='Russian', zh='Chinese', ja='Japanese', ko='Korean')
SPEAKERS = ('ryan', 'aiden', 'dylan', 'eric', 'ono_anna', 'serena', 'sohee', 'uncle_fu', 'vivian')


def checked(path, entry):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size == entry['bytes']
         and sha(path) == entry['sha256'], 'missing or corrupt pinned file: ' + path.name)
    return path


def download(url, dest, entry):
    """Publish only verified downloads. A bad or incomplete cache never silently changes models."""
    need(not dest.exists() and not dest.is_symlink(), 'refuse to overwrite ' + dest.name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        part = Path(tmp) / 'download'
        sp.run(['curl.exe' if sys.platform == 'win32' else 'curl', '--proto', '=https', '--proto-redir',
                '=https', '-fsSL', '--retry', '2', url, '-o', part], check=True)
        checked(part, entry).rename(dest)


def manifest(engine):
    need(engine in ENGINES[1:], 'unknown engine')
    return read(KOKORO) if engine == 'kokoro' else read(ACTING)[engine]


def verify(engine, fetch=False):
    spec = manifest(engine)
    base = local(ROOT, 'models/' + engine + '/' + spec['revision'])
    for file, entry in spec['files'].items():
        path = local(base, file)
        if fetch and not path.exists():
            download(f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{file}", path, entry)
        need(path.exists(), f'missing {file}, run --fetch {engine}')
        checked(path, entry)
    if 'runtime' in spec:
        runtime = spec['runtime']
        tools = local(ROOT, 'bin/' + engine)
        if fetch and 'release' in runtime and any(not local(tools, n).exists() for n in runtime['files']):
            tools.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=tools) as folder:
                archive = Path(folder) / 'runtime.zip'
                download(runtime['release']['url'], archive, runtime['release'])
                with zipfile.ZipFile(archive) as z:
                    for name, entry in runtime['files'].items():
                        dest = local(tools, name)
                        if not dest.exists() and not dest.is_symlink():
                            part = Path(folder) / 'part'
                            part.write_bytes(z.read(name))
                            dest.parent.mkdir(exist_ok=True, parents=True)
                            checked(part, entry).rename(dest)
        for name, entry in runtime['files'].items():
            need(local(tools, name).is_file(), f'install pinned {engine} runtime in {tools} (see VieNeu.md)')
            checked(local(tools, name), entry)
    return base


def describe(row):
    """Validate the script without touching credentials, importing native code or loading weights."""
    engine = row['engine']
    spec = manifest(engine)
    name = row['voice']
    remote = row.get('kaggle', False)
    need(type(remote) is bool, 'kaggle must be a boolean')
    language = row.get('language', 'vi' if engine == 'voxcpm2' else 'en')
    params = dict(language=language, kaggle=remote)
    if engine == 'kokoro':
        locale = spec['voices'].get(name)
        need(locale and not remote and 'instruct' not in row, 'Kokoro requires a local pinned voice, no instruct')
        need(row.get('language', locale.split('-')[0]) in (locale, locale.split('-')[0]), 'voice/language mismatch')
        params.update(language=locale.split('-')[0], locale=locale)
    else:
        inst = row.get('instruct')
        need(isinstance(inst, str) and inst.strip() and inst.isprintable() and len(inst) <= 500,
             'short, single-line instruct required for acting')
        need(all(c not in row['text'] for c in '\r\n\x00') and len(row['text']) <= 250,
             'split acting into short single-line takes')
        params.update(instruct=inst, seed=387)
        if engine == 'qwen3':
            need(name.casefold() in SPEAKERS and language in LANGUAGES, 'Qwen3 speaker or language')
            params.update(temperature=.8, top_p=.9, maxTokens=160)
        else:
            need(language == 'vi' and name in ('design', 'vi-neutral') and not (remote and name != 'design'),
                 'VoxCPM2 requires language vi, voice design or local vi-neutral')
            need(not set('()（）').intersection(inst), 'VoxCPM2 wraps instruct in parentheses')
            params.update(timesteps=10 if remote else 5, cfg=2, maxSteps=240 if remote else 80)
    model = spec['kaggle'] if remote else spec
    receipt = dict(type='synthetic-anchor' if name == 'vi-neutral' else 'design' if name == 'design' else 'preset',
                   engine=engine, repo=model['repo'], revision=model['revision'], precision=model['precision'],
                   nativeRate=spec['rate'], lock=sha(KOKORO if engine == 'kokoro' else ACTING),
                   version=model['repo'] + ' / Kaggle T4' if remote else spec['version'])
    if 'runtime' in spec and not remote:
        rt = spec['runtime']
        receipt['executable'] = rt['files'][rt['exe']]['sha256']
    if name == 'vi-neutral':
        receipt['anchor'] = spec['anchor']
    return params, receipt


def mono48(samples, rate):
    import numpy as np
    from scipy.signal import resample_poly
    need(rate in (24000, 48000) and samples.ndim == 1 and samples.size and
         (samples.dtype == np.int16 or samples.dtype.kind == 'f') and np.isfinite(samples).all(),
         'expected mono PCM16 or finite float, 24/48 kHz')
    x = samples.astype(float) / (32768 if samples.dtype == np.int16 else 1)
    return resample_poly(x, 2, 1) if rate == 24000 else x


def kokoro(base):
    """Use a single FP32 CPU session for all Kokoro takes, choosing a style by phoneme count."""
    lib = str(ROOT / 'lib')
    if lib not in sys.path:
        sys.path.insert(0, lib)
    import numpy as np
    import onnxruntime as ort
    import phonemizer
    import espeakng_loader
    from phonemizer.backend.espeak.wrapper import EspeakWrapper
    from importlib.metadata import version
    need(version('phonemizer') == '3.4.0' and version('espeakng-loader') == '0.2.4'
         and ort.__version__ == '1.23.2', 'install pinned Kokoro dependencies (see VieNeu.md)')
    EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
    EspeakWrapper.set_library(espeakng_loader.get_library_path())
    vocab = read(base / 'tokenizer.json')['model']['vocab']
    options = ort.SessionOptions()
    options.intra_op_num_threads, options.inter_op_num_threads = 4, 1
    session = ort.InferenceSession(str(base / 'onnx/model.onnx'), options, providers=['CPUExecutionProvider'])
    need(session.get_providers() == ['CPUExecutionProvider'], 'Kokoro ONNX CPU required')
    styles = {k: np.fromfile(base / 'voices' / (k + '.bin'), dtype='<f4').reshape(-1, 1, 256)
              for k in manifest('kokoro')['voices']}

    def speak(text, voice, params):
        phones = phonemizer.phonemize(text.strip(), params['locale'], preserve_punctuation=True, with_stress=True)
        seq = [vocab[p] for p in ''.join(p for p in phones if p in vocab).strip()]
        need(1 < len(seq) < 510, 'Kokoro requires 2–509 phonemes per phrase, split the line')
        inputs = dict(input_ids=np.array([[0, *seq, 0]], np.int64), speed=np.array([1.], np.float32),
                      style=styles[voice][len(seq)-1])
        samples = session.run(None, inputs)[0].ravel()
        return mono48(samples, 24000)

    return speak


def _run(cmd, folder, payload):
    """GGUF loads are sequential. Bound memory pressure and stop the child on timeout or interruption."""
    import psutil
    need(psutil.virtual_memory().available >= 3.85e9, 'free at least 3.85 GB RAM before local GGUF acting')
    with (folder / 'log').open('w+b') as log:
        start = time.monotonic()
        with sp.Popen(cmd, cwd=folder, stdin=sp.PIPE, stdout=log, stderr=sp.STDOUT) as proc:
            try:
                proc.stdin.write(payload)
                proc.stdin.close()
                while proc.poll() is None:
                    need(psutil.virtual_memory().available > 475e6, 'stopped GGUF under memory pressure')
                    need(time.monotonic() - start < 650, 'local GGUF timeout')
                    time.sleep(.12)
            finally:
                if proc.poll() is None:
                    proc.kill()
        log.seek(0)
        content = log.read().decode('utf8', 'replace')
        need(proc.returncode == 0, f'local acting failed ({proc.returncode}): ' + content[-420:])
        return content


def acting(engine, base, text, voice, params):
    from scipy.io import wavfile
    need(engine in ('qwen3', 'voxcpm2') and not params['kaggle'], 'local actor only')
    spec = manifest(engine)
    exe = ROOT / 'bin' / engine / spec['runtime']['exe']
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        folder = Path(tmp)
        out = folder / 'speech.wav'
        if engine == 'qwen3':
            req = folder / 'request.json'
            save(req, [dict(id='speech', text=text, language=LANGUAGES[params['language']], seed=params['seed'],
                            options=dict(voice_id=voice, instruct=params['instruct']), max_tokens=params['maxTokens'],
                            temperature=params['temperature'], top_p=params['top_p'])])
            cmd = [exe, '--family', 'qwen3_tts', '--task', 'tts', '--backend', 'cpu', '--threads', '4',
                   '--model', base / next(iter(spec['files'])), '--out-dir', folder, '--metrics']
            for setting in ('mem_saver=true', 'conv_weight_type=f16', 'kv_cache_type=f16', 'speech_decoder_weight_type=q8_0'):
                cmd.extend(['--session-option', 'qwen3_tts.' + setting])
            _run(cmd + ['--request-sequence', req], folder, b'')
        else:
            cmd = [exe, '--n-gpu-layers', '0', '-t', '@stdin', '--steps', str(params['maxSteps']),
                   '--timesteps', str(params['timesteps']), '--cfg', str(params['cfg']), '--seed', str(params['seed']),
                   '-o', out, base / 'VoxCPM2-BaseLM-Q8_0.gguf', base / 'VoxCPM2-Acoustic-F16.gguf']
            if voice == 'vi-neutral':
                entry = spec['anchor']
                cmd.extend(['-r', checked(local(HERE / 'voice-anchors', entry['path']), entry)])
            phrase = '(' + params['instruct'] + ')' + text
            log = _run(cmd, folder, (phrase + '\n').encode('utf8'))
            need('custom component backend=Vulkan' in log and phrase in log, 'VoxCPM2 backend or UTF-8 text mismatch')
        need(out.is_file() and not out.is_symlink(), 'missing actor output')
        rate, samples = wavfile.read(out)
        need(rate == spec['rate'], 'unexpected actor sample rate')
        return mono48(samples, rate)
