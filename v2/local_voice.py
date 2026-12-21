"""Record Vietnamese dialogue locally with VieNeu-TTS v3 Turbo. Only --fetch uses the network."""
import argparse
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


def verify_models(fetch=False, cloning=False):
    pins = {}
    for repo, rev, name, size, digest in read(LOCK):
        base = local(HUB, 'models--' + repo.replace('/', '--'))
        dest = local(base, f'snapshots/{rev}/{name}')
        if not dest.exists() and not dest.is_symlink():
            # Existing preset-only caches can be used before the next --fetch.
            if not fetch and not cloning and name in ('denoiser.onnx', 'speaker_encoder.onnx'):
                continue
            need(fetch, f'missing {name} (run --fetch)')
            dest.parent.mkdir(exist_ok=True, parents=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
                part = Path(folder) / 'download'
                sp.run(['curl.exe', '--proto', '=https', '--proto-redir', '=https', '-fsSL', '--retry', '2',
                        f'https://huggingface.co/{repo}/resolve/{rev}/{name}', '-o', part], check=True)
                need(part.stat().st_size == size and sha(part) == digest, name + ' download')
                part.rename(dest)
        need(dest.is_file() and dest.stat().st_size == size and sha(dest) == digest, name + ' model')
        ref = base / 'refs/main'
        if fetch and not ref.exists():
            ref.parent.mkdir(exist_ok=True)
            ref.write_text(rev, 'ascii')
        need(ref.read_text('ascii').strip() == rev, repo + ' revision')
        pins[repo] = rev
    return pins


def load_tts():
    os.environ.update(HF_HOME=str(ROOT / 'cache'), HF_HUB_CACHE=str(HUB), HUGGINGFACE_HUB_CACHE=str(HUB),
                      HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', TRANSFORMERS_OFFLINE='1',
                      OMP_NUM_THREADS='4')
    sys.path.insert(0, str(LIB))
    from importlib.metadata import version
    need(version('vieneu') == '3.8.7', 'VieNeu package version')
    need(sha(LIB / 'vieneu/assets/voices_v3_turbo.json') == PRESET_SHA, 'modified SDK voice bank')
    from vieneu import Vieneu
    tts = Vieneu(mode='v3turbo', backend='onnx', device='cpu', threads=4)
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
        need(isinstance(row.get('voice'), str) and row['voice'] in presets, 'unknown voice for ' + key)
        need(isinstance(row.get('text'), str) and row['text'].strip(), 'line')
        controls(row)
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


def synthesize(tts, text, voice, params, overrides, path):
    import numpy as np
    from scipy.io import wavfile
    # In 3.8.7 this guard is an engine property, NOT an infer() keyword.
    sampling = params.copy()
    original = tts.engine.babble_retries
    try:
        tts.engine.babble_retries = sampling.pop('babble_retries')
        x = tts.infer(text, voice=voice, phoneme_dict=overrides or None, **sampling)
    finally:
        tts.engine.babble_retries = original
    need(x.ndim == 1 and x.size and np.isfinite(x).all(), 'invalid take ' + path.name)
    peak = float(np.max(np.abs(x)))
    need(peak > .001, 'silent take ' + path.name)
    pcm = np.rint((x / peak) * 24000).astype(np.int16)
    wavfile.write(path, 48000, pcm)
    return dict(samples=len(pcm), sha256=sha(path), sourcePeak=peak, pcmPeak=int(np.abs(pcm).max()))


def previous(lines, pins, retry):
    if not retry:
        return {}, {}
    log = read(LOG)
    need(log['version'] == VERSION and log['model'] == pins and log['rate'] == 48000, 'different voice engine')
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


def record(tts, presets, private, pins, *, retry=(), align=False, shared=None, start=None, asr=None):
    from studio import attempt
    from mastering import master
    start = time.monotonic() if start is None else start
    need(not any(Path(p).exists() for p in ('preview.json', 'approval.json', 'revision.json', 'master.mp4',
                                           'manifest.json')), 'record in a fresh working revision before preview')
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
        stage = Path(folder)
        script = sha(SCRIPT)
        lines = read(SCRIPT)
        validate(lines, set(presets) | set(private), retry)
        old, existing = previous(lines, pins, retry)
        need(not DICT.is_symlink(), 'linked job dictionary')
        files = {'shared': shared, 'job': DICT if DICT.exists() else None}
        digests = {k: sha(p) for k, p in files.items() if p}
        defaults = {}
        for path in files.values():
            if path:
                defaults.update(dictionary(read(path)))
        warnings = flagged()
        plans = []
        takes = []
        for row in lines:
            key, name, text = row['id'], row['voice'], row['text']
            voice, receipt = private.get(name, (name, dict(type='preset', bank=PRESET_SHA)))
            params = controls(row)
            mapping = defaults | dictionary(row.get('phoneme_dict', {}))
            signature = fingerprint([name, receipt, text, params, mapping])
            prev = existing.get(key, {})
            if retry and key not in retry:
                need(prev.get('maxSamples') == window(row)[1], 'changed duration, retry ' + key)
                if 'input' not in prev:  # upgrade an original preset-only log on an unchanged script
                    need(old['script'] == script and name in presets and name == prev['voice']
                         and params == DEFAULTS and not mapping, 'legacy input changed, retry ' + key)
                elif prev['input'] != signature:
                    # A dictionary edit elsewhere is harmless only if the actual phone stream is unchanged.
                    original = fingerprint([name, receipt, text, params, prev.get('phoneme_dict', {})])
                    need(prev['input'] == original and prev.get('phonemes') == pronunciations(text, mapping)['phonemes'],
                         'changed input, retry ' + key)
                takes.append(dict(prev, id=key, input=prev.get('input', signature), text=text))
                continue
            notes = []
            if name in warnings:
                message = f'{key} · {name} † có nguy cơ hụt âm hoặc sai lời. Nghe lại đầu và cuối câu.'
                print('WARNING:', message, file=sys.stderr, flush=True)
                notes.append(message)
            take = dict(id=key, path=key + '.wav', voice=name, source=receipt, text=text, input=signature, speed=1,
                        settings=params, phoneme_dict=mapping, warnings=notes, **pronunciations(text, mapping))
            takes.append(take)
            plans.append((take, row, voice, align or 'alignment' in prev))
        if any(plan[-1] for plan in plans):
            need(LIP.is_file() and sha(LIP) == LIP_SHA, 'install pinned Rhubarb first')
        for take, row, voice, do_align in plans:
            path = stage / take['path']
            raw = path.with_suffix('.raw.wav')
            take.update(synthesize(tts, row['text'], voice, take['settings'], take['phoneme_dict'], raw))
            take.update(master(raw, path, row, asr))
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
        log = attempt('local Vietnamese TTS', VERSION, takes[0]['path'],
                      'Local synthesis only. Listen to each take before mixing.', start, len(plans))
        log.update(takeSchema=1, sha256=takes[0]['sha256'], takes=takes, rate=48000, channels=1, format='int16',
                   model=pins, lock=sha(LOCK), script=script, dictionaries=digests, history=history,
                   provider='CPUExecutionProvider', inferenceThreads=4, offline=True)
        save(stage / LOG, log)
        publish(stage, archive)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--fetch', action='store_true', help='download missing pinned models, including cloning')
    group.add_argument('--list', action='store_true', help='list presets and private voices')
    group.add_argument('--enroll', metavar='NAME', help='create an internal private profile from authorized audio')
    cli.add_argument('--reference', type=Path, help='reference clip for --enroll, up to 8 seconds')
    cli.add_argument('--source', type=Path, help='source and consent JSON for --enroll')
    cli.add_argument('--dict', dest='shared', type=Path, help='dictionary merged before job and line entries')
    cli.add_argument('--align', action='store_true', help='also write Rhubarb timing for new takes')
    cli.add_argument('--asr-model', type=Path, help='optional local multilingual whisper.cpp .bin for a CPU cross-check')
    cli.add_argument('--retry', action='extend', nargs='+', default=[], metavar='ID', help='replace selected takes only')
    args = cli.parse_args()
    if args.enroll is not None:
        if not args.enroll or not args.source or not args.reference:
            cli.error('--enroll NAME requires --source and --reference')
    elif args.source or args.reference:
        cli.error('--source and --reference require --enroll')
    if (args.list or args.fetch or args.enroll) and (args.retry or args.align or args.shared or args.asr_model):
        cli.error('--align, --dict, --asr-model and --retry are for recording only')
    if args.asr_model and not args.asr_model.is_file():
        cli.error('supply existing local --asr-model weights')
    start = time.monotonic()
    pins = verify_models(args.fetch, bool(args.enroll))
    if args.fetch:
        print(pins)
        return
    tts = load_tts()
    try:
        presets = {name for label, name in tts.list_preset_voices()}
        # Expired or unrelated profiles must not disable a preset-only session.
        selected = None if args.list else set()
        if not (args.list or args.enroll):
            rows = read(SCRIPT)
            need(isinstance(rows, list), 'expected a list of lines')
            selected = {r['voice'] for r in rows if isinstance(r, dict) and isinstance(r.get('voice'), str)} - presets
        private = library(PRIVATE, presets, pins, selected)
        if args.list:
            # Keep stdout copyable: each line must be accepted verbatim by lines.json.
            for _, name in tts.list_preset_voices():
                print(name)
            for name in private:
                print(name)
                print(f'Private voice · internal only · {name}', file=sys.stderr)
        elif args.enroll:
            digest = enroll(tts, PRIVATE, args.enroll, args.reference, read(args.source), pins, presets | set(private))
            print('Enrolled', args.enroll, digest)
        else:
            busy = Path('.voice-busy')
            busy.mkdir()
            try:
                record(tts, presets, private, pins, retry=args.retry, align=args.align, shared=args.shared, start=start,
                       asr=args.asr_model)
            finally:
                busy.rmdir()
    finally:
        tts.close()


if __name__ == '__main__':
    main()
