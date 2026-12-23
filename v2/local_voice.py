"""Record multilingual takes offline. Downloads require --fetch, remote acting requires two opt-ins."""
import argparse
from contextlib import ExitStack
import math
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import unicodedata
from uuid import uuid4

from contracts import local, need, read, save, sha
from dialogue import caption_text, window
from voice_profiles import enroll, fingerprint, library
import voice_engines as engines

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT / 'runs/local-acting'
LIB = ROOT / 'lib'
PRIVATE = ROOT / 'private-voices'
CASTING = PROJECT / 'studies/voice-casting/README.md'
LOCK = Path(__file__).with_name('voice-lock.json')
HUB = ROOT / 'cache/hub'
LIP = ROOT / 'Rhubarb-Lip-Sync-1.14.0-Windows/rhubarb.exe'
LIP_SHA = '9e289c6b5939ef6b306a61e8105ec721fd8d52b3ce950d08891ea3cc7df5718d'
PRESET_SHA = '16c4fb501f6ce07a3a39f6a85cc745c76879c163f1470b7ef579ffac2cef8832'
VERSION = 'VieNeu 3.8.7 v3 Turbo ONNX CPU'
DEFAULTS = dict(temperature=.8, top_k=25, top_p=.95, repetition_penalty=1.2, babble_retries=2)
SCRIPT = Path('lines.json')
DICT = Path('phoneme_dict.json')
LOG = Path('voice.json')
HISTORY = Path('.voice-history')


def model_path(repo, rev, name):
    base = local(HUB, 'models--' + repo.replace('/', '--'))
    return local(base, f'snapshots/{rev}/{name}')


def choose_precision(requested=None):
    need(requested in (None, 'int8', 'fp32'), 'unknown VieNeu precision')
    if requested:
        return requested
    rows = [r for r in read(LOCK) if r[2].startswith('onnx_int8/')]
    # An incomplete download is not an INT8 installation. A complete but corrupt one must fail verification.
    return 'int8' if rows and all(model_path(*r[:3]).is_file() for r in rows) else 'fp32'


def verify_models(fetch=False, cloning=False, precision=None):
    precision = choose_precision(precision)
    if precision == 'int8':
        need(any(r[2].startswith('onnx_int8/') for r in read(LOCK)), 'INT8 lock missing')
    pins = {}
    for repo, rev, name, size, digest in read(LOCK):
        if not fetch and ((name.startswith('onnx_int8/') and precision != 'int8')
                          or (name.startswith('onnx_update/') and precision != 'fp32')):
            continue
        base = local(HUB, 'models--' + repo.replace('/', '--'))
        dest = model_path(repo, rev, name)
        if not dest.exists() and not dest.is_symlink():
            # Existing preset-only caches can be used before the next --fetch.
            if not fetch and not cloning and name in ('denoiser.onnx', 'speaker_encoder.onnx'):
                continue
            need(fetch, f'missing {name} (run --fetch)')
            engines.download(f'https://huggingface.co/{repo}/resolve/{rev}/{name}', dest,
                             dict(bytes=size, sha256=digest))
        engines.checked(dest, dict(bytes=size, sha256=digest))
        ref = base / 'refs/main'
        if fetch and not ref.exists():
            ref.parent.mkdir(exist_ok=True)
            ref.write_text(rev, 'ascii')
        need(ref.read_text('ascii').strip() == rev, repo + ' revision')
        pins[repo] = rev
    return pins


def offline_vieneu():
    os.environ.update(HF_HOME=str(ROOT / 'cache'), HF_HUB_CACHE=str(HUB), HUGGINGFACE_HUB_CACHE=str(HUB),
                      HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', TRANSFORMERS_OFFLINE='1',
                      OMP_NUM_THREADS='4')
    if str(LIB) not in sys.path:
        sys.path.insert(0, str(LIB))
    from importlib.metadata import version
    need(version('vieneu') == '3.8.7', 'VieNeu package version')
    bank = LIB / 'vieneu/assets/voices_v3_turbo.json'
    need(sha(bank) == PRESET_SHA, 'modified SDK voice bank')
    return bank


def load_tts(precision='fp32'):
    offline_vieneu()
    from vieneu import Vieneu
    folder = 'onnx_int8' if precision == 'int8' else 'onnx_update'
    repo, rev, *_ = next(r for r in read(LOCK) if r[2].startswith(folder + '/'))
    tts = Vieneu(mode='v3turbo', backend='onnx', device='cpu', threads=4, precision=precision,
                 onnx_dir=str(model_path(repo, rev, folder)))
    need(tts.sample_rate == 48000 and tts.backend == 'onnx'
         and tts.engine.sess_pre.get_providers() == ['CPUExecutionProvider'], 'expected ONNX CPU 48 kHz')
    return tts


def flagged():
    return set(re.findall(r'^\| v\d+ · (.+?) † \|', CASTING.read_text(encoding='utf8'), re.M))


def controls(row):
    need('style' not in row, 'style is deprecated on v3 Turbo')
    speed = row.get('speed', 1)
    need(type(speed) in (float, int) and speed == 1, 'keep speed at 1, retime and re-align separately')
    params = {k: row.get(k, v) for k, v in DEFAULTS.items()}
    for k, v in params.items():
        need(type(v) in (int, float) and math.isfinite(v), 'invalid ' + k)
    need(params['temperature'] >= 0, 'temperature')
    need(type(params['top_k']) is int and 0 <= params['top_k'] <= 1024, 'top_k')
    need(0 < params['top_p'] <= 1, 'top_p')
    need(params['repetition_penalty'] > 0, 'repetition_penalty')
    need(type(params['babble_retries']) is int and params['babble_retries'] >= 0, 'babble_retries')
    return params


def dictionary(entries):
    need(isinstance(entries, dict), 'phoneme_dict must be an object')
    result = {}
    for key, value in entries.items():
        need(isinstance(key, str) and key.strip() and isinstance(value, str) and value.strip(),
             'empty word or phonemes')
        # The SDK matches normalized words. For example, YouTube becomes "you tube".
        from vieneu_utils.phonemize_text import _get_normalizer
        word = _get_normalizer().normalize(unicodedata.normalize('NFC', key), punc_norm=False)
        word = ' '.join(word.lower().split())
        need(word and word not in result, 'ambiguous dictionary key ' + key)
        result[word] = value.strip()
    return result


def pronunciations(text, overrides):
    from vieneu.v3turbo import normalize_to_chunks_v3_with_gaps
    from vieneu_utils.phonemize_text import phonemize_text_with_emotions as phones
    chunks, _ = normalize_to_chunks_v3_with_gaps(text, max_chars=256)
    need(chunks, 'empty normalized line')
    base = [phones(c) for c in chunks]
    final = [phones(c, phoneme_dict=overrides) for c in chunks] if overrides else base
    return dict(phonemes=final, dictionaryChanged=base != final)


def validate(lines, presets, retry=()):
    need(isinstance(lines, list) and lines, 'empty script')
    need(not LOG.is_symlink() and LOG.is_file() == bool(retry), 'use --retry only with an existing voice.json')
    ids = set()
    for row in lines:
        need(isinstance(row, dict), 'line record')
        key = row.get('id')
        need(isinstance(key, str) and re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]{0,62}', key)
             and not Path(key).is_reserved(), 'take id')
        need(key.lower() not in ids | {'bgm', 'music', 'sfx', 'speech', 'mix', 'reactions'}, 'duplicate or reserved take')
        ids.add(key.lower())
        engine = row.get('engine', 'vieneu')
        need(engine in engines.ENGINES, 'unknown engine for ' + key)
        need(isinstance(row.get('voice'), str) and row['voice'].strip(), 'voice for ' + key)
        need(isinstance(row.get('text'), str) and row['text'].strip(), 'line')
        need('precision' not in row, 'set VieNeu --precision on the command line')
        controls(row)
        if engine == 'vieneu':
            need(row['voice'] in presets, 'unknown voice for ' + key)
            need(row.get('kaggle', False) is False and 'instruct' not in row, 'VieNeu is local without instruct')
        else:
            need(not (set(DEFAULTS) | {'phoneme_dict'}).intersection(row), 'VieNeu-only controls on ' + key)
            engines.describe(row)
        window(row)
        caption_text(row)
        for suffix in ('.wav', '.raw.wav', '.mouth.json'):
            target = Path(key + suffix)
            need(not target.is_symlink() and (retry or not target.exists()), 'existing or linked take ' + key)
    need(len(set(retry)) == len(retry) and set(retry) <= {r['id'] for r in lines}, 'unknown or duplicate retry id')


def timing(wav):
    need(sha(LIP) == LIP_SHA, 'Rhubarb release')
    with tempfile.TemporaryDirectory(dir=wav.parent) as work:
        out = Path(work) / 'timing.json'
        sp.run([LIP, '-r', 'phonetic', '-f', 'json', '--quiet', '-o', out, wav], check=True)
        cues = read(out)['mouthCues']
    need(cues and all(c['value'] in list('ABCDEFGHX') and 0 <= c['start'] < c['end'] for c in cues)
         and all(a['end'] <= b['start'] for a, b in zip(cues, cues[1:])), 'empty or bad timing')
    dest = wav.with_suffix('.mouth.json')
    save(dest, dict(engine='Rhubarb 1.14.0 phonetic', exe=LIP_SHA, source=sha(wav), mouthCues=cues))
    return sha(dest)


def spoken_phones(text, overrides, cues):
    if not cues or cues['mode'] == 'native':
        return pronunciations(text, overrides)
    from vocal_cues import split
    chunks = [pronunciations(s, overrides) for kind, s in split(text) if kind == 'speech']
    return dict(phonemes=[p for item in chunks for p in item['phonemes']],
                dictionaryChanged=any(item['dictionaryChanged'] for item in chunks))


def raw_take(text, path, cues, generate):
    import numpy as np
    from scipy.io import wavfile

    def speak(phrase):
        result = generate(phrase)
        need(result.ndim == 1 and result.size and np.isfinite(result).all(), 'invalid take ' + path.name)
        need(np.max(abs(result)) > .001, 'silent take ' + path.name)
        return result

    extra = {}
    if cues and cues['mode'] == 'hybrid':
        from vocal_cues import compose
        x, extra['composition'] = compose(text, cues, speak)
    else:
        x = speak(text)
    peak = float(np.max(np.abs(x)))
    pcm = np.rint((x / peak) * 24000).astype(np.int16)
    wavfile.write(path, 48000, pcm)
    return dict(samples=len(pcm), sha256=sha(path), sourcePeak=peak, pcmPeak=int(np.abs(pcm).max()), **extra)


def synthesize(tts, text, voice, params, overrides, path, cues=None):
    # In 3.8.7 this guard is an engine property, not an infer() keyword.
    sampling = params.copy()
    original = tts.engine.babble_retries
    try:
        tts.engine.babble_retries = sampling.pop('babble_retries')
        return raw_take(text, path, cues, lambda phrase: tts.infer(
            phrase, voice=voice, phoneme_dict=overrides or None, **sampling))
    finally:
        tts.engine.babble_retries = original


def previous(lines, pins, retry):
    if not retry:
        return {}, {}
    log = read(LOG)
    # The top-level model pins only describe VieNeu. Adding the first or replacing the last
    # VieNeu line may change {} ↔ pins, but a retained VieNeu take must still match its model.
    keep_vi = any(t.get('engine', 'vieneu') == 'vieneu' and Path(t['path']).stem not in retry for t in log['takes'])
    need((log['version'] == VERSION or log.get('engineSchema') == 1) and log['rate'] == 48000
         and (log['model'] == pins or (not keep_vi and bool(log['model']) != bool(pins))), 'different voice engine')
    need(len(log['takes']) == len(lines), 'retry cannot add or remove lines')
    ids = {row['id'] for row in lines}
    by_id = {}
    for take in log['takes']:
        key = Path(take['path']).stem
        need(key not in by_id and take.get('id', key) == key and key in ids
             and take['path'] == key + '.wav', 'retry take inventory')
        need(sha(take['path']) == take['sha256'], 'changed take ' + key)
        raw = Path(key + '.raw.wav')
        if 'raw' in take:
            need(take['raw']['path'] == raw.name and raw.is_file() and
                 sha(raw) == take['raw']['sha256'], 'changed raw take ' + key)
        else:
            need(not raw.exists(), 'untracked raw take ' + key)
        cue = Path(key + '.mouth.json')
        if 'alignment' in take:
            need(sha(cue) == take['alignment'] and read(cue)['source'] == take['sha256'], 'stale alignment ' + key)
        else:
            need(not cue.exists(), 'untracked alignment ' + key)
        by_id[key] = take
    return log, by_id


def publish(stage, archive):
    """Keep only the active takes in voice.json. Publish the new log last."""
    files = [p for p in stage.iterdir() if p.name != LOG.name] + [stage / LOG.name]
    if archive:
        need(not HISTORY.is_symlink(), 'history link')
        archive.mkdir(parents=True)
        for src in files:
            if Path(src.name).exists():
                shutil.copy2(src.name, archive / src.name)
    installed = []
    try:
        for src in files:
            dest = Path(src.name)
            need(not dest.is_symlink() and (archive or not dest.exists()), 'conflicting file ' + src.name)
            src.replace(dest)
            installed.append(dest)
    except BaseException:
        for dest in reversed(installed):
            if archive and (archive / dest).exists():
                shutil.copy2(archive / dest, dest)
            else:
                dest.unlink()
        raise


def render_plans(plans, tts, stage, kaggle):
    """Validate the entire batch before any transfer. Remote rows cannot include a private profile or cue."""
    remote = [take for take, *_ in plans if take['settings'].get('kaggle')]
    need(bool(remote) == kaggle, 'remote acting requires both --kaggle and kaggle:true on selected acting lines')
    need(not any('cuePlan' in t for t in remote), 'record remote acting without tags, add reactions locally')
    models = {}
    for take, *_ in plans:
        key = take['engine']
        if key != 'vieneu' and not take['settings'].get('kaggle') and key not in models:
            models[key] = engines.verify(key)
    if remote:
        from voice_kaggle import run
        results = run(remote)

    # Keep GGUF processes out of the RAM footprint of both ONNX sessions and ASR.
    # Only the render order changes. Logs, mastering, captions and mix keep script order.
    def priority(plan):
        take = plan[0]
        return {'vieneu': 1, 'kokoro': 2}.get(take['engine'], 0)

    kokoro = None
    with ExitStack() as resources:
        for take, row, voice, _ in sorted(plans, key=priority):
            engine = take['engine']
            raw = (stage / take['path']).with_suffix('.raw.wav')
            params = take['settings']
            cues = take.get('cuePlan')
            if engine == 'vieneu':
                if tts is None:
                    tts = load_tts(take['precision'])
                    resources.callback(tts.close)
                take.update(spoken_phones(row['text'], take['phoneme_dict'], cues), lock=sha(LOCK))
                data = synthesize(tts, row['text'], voice, params, take['phoneme_dict'], raw, cues)
            else:
                if engine == 'kokoro' and kokoro is None:
                    kokoro = engines.kokoro(models[engine])

                def speak(text):
                    if params['kaggle']:
                        audio, take['worker'] = results[take['id']]
                        return audio
                    if engine == 'kokoro':
                        return kokoro(text, voice, params)
                    return engines.acting(engine, models[engine], text, voice, params)
                data = raw_take(row['text'], raw, cues, speak)
            take.update(data)


def record(tts, presets, private, pins, *, retry=(), align=False, shared=None, start=None, asr=None,
           precision='fp32', kaggle=False):
    from studio import attempt
    from mastering import master
    from vocal_cues import plan as cue_plan
    from voice_asr import BUILTIN, MODELS, VietASR, suggestions
    start = time.monotonic() if start is None else start
    need(not any(Path(p).exists() for p in ('preview.json', 'approval.json', 'revision.json', 'master.mp4',
                                           'manifest.json')), 'record in a fresh working revision before preview')
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
        stage = Path(folder)
        script = sha(SCRIPT)
        lines = read(SCRIPT)
        validate(lines, set(presets) | set(private), retry)
        old, existing = previous(lines, pins, retry)
        previous_checks = [t.get('checks', {}).get('asr', {}) for t in existing.values()]
        if asr is None and any(previous_checks):
            need(all(not a or a.get('engine') == 'sherpa-onnx CPU' for a in previous_checks),
                 'repeat --asr-model for a retake with external weights')
            modes = {a.get('mode', BUILTIN) for a in previous_checks if a}
            need(len(modes) == 1, 'repeat --asr-model for mixed ASR modes')
            asr = modes.pop()
        if not any(row.get('engine', 'vieneu') in ('vieneu', 'voxcpm2') for row in lines):
            asr = None
        need(not DICT.is_symlink(), 'linked job dictionary')
        files = {'shared': shared, 'job': DICT if DICT.exists() else None}
        digests = {k: sha(p) for k, p in files.items() if p}
        defaults = {}
        has_vi = any(row.get('engine', 'vieneu') == 'vieneu' for row in lines)
        for path in files.values():
            if path and has_vi:
                defaults.update(dictionary(read(path)))
        warnings = flagged() if has_vi else set()
        plans = []
        takes = []
        for row in lines:
            key, name, text = row['id'], row['voice'], row['text']
            engine = row.get('engine', 'vieneu')
            prev = existing.get(key, {})
            unchanged = retry and key not in retry
            if engine == 'vieneu':
                voice, receipt = private.get(name, (name, dict(type='preset', bank=PRESET_SHA)))
                params = controls(row)
                mapping = defaults | dictionary(row.get('phoneme_dict', {}))
                bits = prev.get('precision', 'fp32') if unchanged else precision
                language = 'vi'
            else:
                params, receipt = engines.describe(row)
                voice, mapping = name, {}
                bits, language = receipt['precision'], params['language']
            cues = cue_plan(row)
            # Reuse the exact recorded cut on a retained take across cue-library upgrades.
            if unchanged and cues and cues['mode'] == 'hybrid' and prev.get('cuePlan', {}).get('lock'):
                cues['lock'] = prev['cuePlan']['lock']
            base = [name, receipt, text, params]
            signature = fingerprint(base + [mapping] + ([cues] if cues else []))
            if unchanged:
                need(prev.get('engine', 'vieneu') == engine, 'changed engine, retry ' + key)
                need(prev.get('maxSamples') == window(row)[1], 'changed duration, retry ' + key)
                if 'input' not in prev:  # upgrade an original preset-only log on an unchanged script
                    need(not cues and old['script'] == script and name in presets and name == prev['voice']
                         and params == DEFAULTS and not mapping, 'legacy input changed, retry ' + key)
                elif prev['input'] != signature:
                    # A dictionary edit elsewhere is harmless only if the actual phone stream is unchanged.
                    original = fingerprint(base + [prev.get('phoneme_dict', {})] + ([cues] if cues else []))
                    need(engine == 'vieneu' and prev['input'] == original and prev.get('phonemes') == spoken_phones(text, mapping, cues)['phonemes'],
                         'changed input, retry ' + key)
                takes.append(dict(prev, id=key, input=prev.get('input', signature), text=text,
                                  engine=engine, precision=bits, language=language))
                continue
            notes = []
            if engine == 'vieneu' and name in warnings:
                message = f'{key} · {name} † có nguy cơ hụt âm hoặc sai lời. Nghe lại đầu và cuối câu.'
                print('WARNING:', message, file=sys.stderr, flush=True)
                notes.append(message)
            take = dict(id=key, path=key + '.wav', voice=name, source=receipt, text=text, input=signature, speed=1,
                        settings=params, phoneme_dict=mapping, warnings=notes, engine=engine, precision=bits,
                        language=language, version=VERSION if engine == 'vieneu' else receipt['version'])
            if cues:
                take['cuePlan'] = cues
            takes.append(take)
            plans.append((take, row, voice, align or 'alignment' in prev))
        if any(plan[-1] for plan in plans):
            need(LIP.is_file() and sha(LIP) == LIP_SHA, 'install pinned Rhubarb first')
        render_plans(plans, tts, stage, kaggle)
        if str(asr) in MODELS and any(t['language'] == 'vi' for t, *_ in plans):
            asr = VietASR(str(asr))
        for take, row, _, do_align in plans:
            path = stage / take['path']
            raw = path.with_suffix('.raw.wav')
            take.update(master(raw, path, row, asr if take['language'] == 'vi' else None))
            if 'composition' in take:
                for edge in take['composition']['speechFlags']:
                    if edge not in take['flags']:
                        take['flags'].append(edge)
            for flag in take['flags']:
                print(f"PRE-QA {take['id']} · {flag} · listen before mixing", file=sys.stderr, flush=True)
            if do_align:
                take['alignment'] = timing(path)
            print(path.name, take['voice'], round(take['samples']/48000, 3), flush=True)
        need(sha(SCRIPT) == script and DICT.exists() == bool(files['job'])
             and all(sha(files[k]) == v for k, v in digests.items()), 'script or dictionary changed while recording')
        history = old.get('history', [])
        archive = None
        if retry:
            need(read(LOG) == old, 'voice.json changed while recording')
            previous(lines, pins, retry)
            archive = HISTORY / uuid4().hex
            history = history + [dict(replaced=list(retry), previousLog=sha(LOG), archive=archive.as_posix())]
        offline = not any(t.get('settings', {}).get('kaggle') for t in takes)
        versions = list(dict.fromkeys(t.get('version', VERSION) for t in takes))
        bits = {t['precision'] for t in takes}
        providers = sorted({'Kaggle T4' if t.get('settings', {}).get('kaggle') else
                            {'qwen3': 'GGUF CPU', 'voxcpm2': 'GGUF CPU + Vulkan'}.get(t['engine'], 'CPUExecutionProvider')
                            for t in takes})
        log = attempt('local TTS' if offline else 'TTS with explicit Kaggle acting', ' + '.join(versions),
                      takes[0]['path'], 'Listen to each take before mixing.', start, len(plans))
        log.update(takeSchema=1, engineSchema=1, sha256=takes[0]['sha256'], takes=takes, rate=48000,
                   channels=1, format='int16', model=pins, script=script, dictionaries=digests, history=history,
                   provider=' + '.join(providers), offline=offline, precision=bits.pop() if len(bits) == 1 else 'mixed')
        if has_vi:
            log['lock'] = sha(LOCK)
        log['engines'] = {k: sorted({t['precision'] for t in takes if t['engine'] == k})
                          for k in dict.fromkeys(t['engine'] for t in takes)}
        if offline:
            log['inferenceThreads'] = 4
        log['preflight'] = suggestions(takes)
        log['preflight']['transcribedIds'] = [t['id'] for t in takes if 'asr' in t.get('checks', {})]
        if isinstance(asr, VietASR):
            log['preflight']['asrInitMs'] = asr.init_ms
        save(stage / LOG, log)
        publish(stage, archive)


def main():
    # Standalone Kokoro / GGUF jobs also need the shared numpy, scipy, Pillow and OpenCV install.
    for lib in (LIB, engines.ROOT / 'lib'):
        if lib.is_dir() and str(lib) not in sys.path:
            sys.path.insert(0, str(lib))
    from voice_asr import BUILTIN, MODELS, WITH_PHO, verify, verify_pho
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--fetch', nargs='?', const='vieneu', choices=engines.ENGINES,
                       help='verify/download pinned files for one engine, default VieNeu FP32 + INT8 + cloning')
    cli.add_argument('--precision', choices=('int8', 'fp32'), help='VieNeu CPU, default INT8 when installed')
    cli.add_argument('--kaggle', action='store_true', help='private T4 for selected acting lines marked kaggle:true')
    group.add_argument('--fetch-asr', nargs='?', const=BUILTIN, choices=MODELS,
                       help='download and verify pinned Vietnamese ASR files, optionally with a second opinion')
    group.add_argument('--list', action='store_true', help='list presets and private voices')
    group.add_argument('--enroll', metavar='NAME', help='create an internal private profile from authorized audio')
    cli.add_argument('--reference', type=Path, help='reference clip for --enroll, up to 8 seconds')
    cli.add_argument('--source', type=Path, help='source and consent JSON for --enroll')
    cli.add_argument('--no-denoise', action='store_true', help='only for a verified clean enrollment reference')
    cli.add_argument('--dict', dest='shared', type=Path, help='dictionary merged before job and line entries')
    cli.add_argument('--align', action='store_true', help='also write Rhubarb timing for new takes')
    cli.add_argument('--asr-model', type=Path, help='viet-asr, viet-asr+pho (pinned CPU) or a local whisper.cpp .bin')
    cli.add_argument('--suggest-retry', action='store_true', help='print priority take IDs to check before retaking')
    cli.add_argument('--retry', action='extend', nargs='+', default=[], metavar='ID', help='replace selected takes only')
    args = cli.parse_args()
    if args.enroll is not None:
        if not args.enroll or not args.source or not args.reference:
            cli.error('--enroll NAME requires --source and --reference')
    elif args.source or args.reference or args.no_denoise:
        cli.error('--source, --reference and --no-denoise require --enroll')
    if (args.list or args.fetch or args.fetch_asr or args.enroll) and (
            args.retry or args.align or args.shared or args.asr_model or args.suggest_retry or args.kaggle):
        cli.error('--align, --dict, --asr-model, --suggest-retry, --kaggle and --retry are for recording only')
    if args.fetch_asr:
        print(verify(fetch=True))
        if args.fetch_asr == WITH_PHO:
            print(verify_pho(fetch=True))
        return
    if args.asr_model and str(args.asr_model) not in MODELS and not args.asr_model.is_file():
        cli.error('supply existing local --asr-model weights')
    start = time.monotonic()
    if args.fetch:
        print(verify_models(fetch=True) if args.fetch == 'vieneu' else engines.verify(args.fetch, fetch=True))
        return
    rows = [] if (args.list or args.enroll) else read(SCRIPT)
    need(isinstance(rows, list) and all(isinstance(row, dict) for row in rows), 'expected a list of lines')
    vi_rows = [r for r in rows if r.get('engine', 'vieneu') == 'vieneu']
    need(not args.precision or vi_rows or args.list or args.enroll, '--precision applies to VieNeu only')
    precision = choose_precision(args.precision) if vi_rows or args.list or args.enroll else None
    tts, presets, private, pins = None, set(), {}, {}
    try:
        if vi_rows or args.list or args.enroll:
            pins = verify_models(cloning=bool(args.enroll), precision=precision)
            if args.list or args.enroll:
                tts = load_tts(precision)
                presets = {name for label, name in tts.list_preset_voices()}
            else:
                presets = set(read(offline_vieneu())['presets'])
            selected = None if args.list else {r['voice'] for r in vi_rows if isinstance(r.get('voice'), str)} - presets
            private = library(PRIVATE, presets, pins, selected)
        if args.list:
            # Keep stdout copyable: each line must be accepted verbatim by lines.json.
            for _, name in tts.list_preset_voices():
                print(name)
            for name in private:
                print(name)
                print(f'Private voice · internal only · {name}', file=sys.stderr)
        elif args.enroll:
            digest = enroll(tts, PRIVATE, args.enroll, args.reference, read(args.source), pins,
                            presets | set(private), denoise=not args.no_denoise)
            print('Enrolled', args.enroll, digest)
        else:
            busy = Path('.voice-busy')
            busy.mkdir()
            try:
                record(tts, presets, private, pins, retry=args.retry, align=args.align, shared=args.shared, start=start,
                       asr=args.asr_model, precision=precision, kaggle=args.kaggle)
                if args.suggest_retry:
                    ids = read(LOG)['preflight']['retryCandidates']
                    print('Listen first. Suggested retakes:', '--retry ' + ' '.join(ids) if ids else 'none')
            finally:
                busy.rmdir()
    finally:
        if tts is not None:
            tts.close()


if __name__ == '__main__':
    main()
