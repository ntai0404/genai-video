"""Local Vietnamese listening aids. A transcript is evidence for review, never an approval."""
from difflib import SequenceMatcher
from pathlib import Path
import os
import re
import shutil
import subprocess as sp
import sys
import tarfile
import tempfile
import time
import unicodedata

from contracts import local, need, read, sha
from dialogue import clean_text

LOCK = Path(__file__).with_name('asr-lock.json')
BASE = LOCK.parents[1] / 'runs/local-acting'
CACHE = BASE / 'cache/asr'
LIB = BASE / 'asr-lib'
BUILTIN = 'viet-asr'
WITH_PHO = 'viet-asr+pho'
MODELS = (BUILTIN, WITH_PHO)
FILES = ('encoder.int8.onnx', 'decoder.int8.onnx', 'joiner.int8.onnx', 'tokens.txt')
PHO_LOCK = LOCK.with_name('pho-lock.json')
PHO_FILES = ('phowhisper-small-encoder.int8.onnx', 'phowhisper-small-decoder.int8.onnx',
             'phowhisper-small-tokens.txt')


def _validate(path, info):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size == info['bytes']
         and sha(path) == info['sha256'], 'bad ASR weights ' + path.name)


def _download(spec, target, info, prefix=''):
    url = f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{prefix}{target.name}"
    sp.run(['curl.exe', '--proto', '=https', '--proto-redir', '=https', '-fsSL', '--retry', '2',
            url, '-o', target], check=True)
    _validate(target, info)


def verify(fetch=False):
    spec = read(LOCK)
    need(set(spec['files']) == set(FILES) and re.fullmatch('[a-f0-9]{40}', spec['revision']), 'ASR lock')
    directory = local(CACHE, spec['revision'])
    for name, info in spec['files'].items():
        path = local(directory, name)
        if not path.exists() and not path.is_symlink():
            need(fetch, 'missing ' + name + ' (run --fetch-asr)')
            directory.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=directory) as temp:
                part = Path(temp) / name
                _download(spec, part, info, 'int8/')
                os.link(part, path)
        _validate(path, info)
    return directory


def verify_pho(fetch=False):
    """Optional second opinion. Only unpack the three pinned regular files, never archive paths."""
    spec = read(PHO_LOCK)
    archive = spec['archive']
    need(set(spec['files']) == set(PHO_FILES) and re.fullmatch('[a-f0-9]{40}', spec['revision'])
         and archive['name'] == 'phowhisper-small-onnx.tar.gz'
         and spec['version'] == read(LOCK)['version'], 'PhoWhisper lock')
    directory = local(CACHE, spec['revision'])
    missing = []
    for name, info in spec['files'].items():
        path = local(directory, name)
        if path.exists() or path.is_symlink():
            _validate(path, info)
        else:
            missing.append(name)
    if missing:
        need(fetch, 'missing PhoWhisper (run --fetch-asr ' + WITH_PHO + ')')
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            tar = Path(temp) / archive['name']
            _download(spec, tar, archive)
            with tarfile.open(tar, 'r:gz') as src:
                for member in src:
                    if member.name not in missing:
                        continue
                    info = spec['files'][member.name]
                    need(member.isfile() and member.size == info['bytes'], 'PhoWhisper member type or size')
                    part = Path(temp) / member.name
                    with src.extractfile(member) as data, part.open('xb') as out:
                        shutil.copyfileobj(data, out)
                    _validate(part, info)
            for name in missing:
                need((Path(temp) / name).is_file(), 'incomplete PhoWhisper archive')
            for name in missing:
                os.link(Path(temp) / name, directory / name)
    return directory


def runtime():
    """Same local wheel and version checks for ASR and speech activity detection."""
    from importlib.metadata import distributions
    spec = read(LOCK)
    wheels = {d.name.replace('_', '-'): d.version for d in distributions(path=[str(LIB)])}
    need(all(wheels.get(n) == spec['version'] for n in ('sherpa-onnx', 'sherpa-onnx-core')),
         'install pinned asr-requirements.txt into runs/local-acting/asr-lib')
    if str(LIB) not in sys.path:
        sys.path.insert(0, str(LIB))
    import sherpa_onnx as sherpa
    need(sherpa.__version__ == spec['version'] and Path(sherpa.__file__).resolve().is_relative_to(LIB.resolve()),
         'unexpected sherpa-onnx runtime')
    return sherpa


class VietASR:
    """Share the recognizers across takes. The optional verifier only runs on suspect text."""
    def __init__(self, mode=BUILTIN):
        start = time.perf_counter()
        need(mode in MODELS, 'ASR mode')
        spec = read(LOCK)
        base = verify()
        self.pho = verify_pho() if mode == WITH_PHO else None
        self.verifier = None
        sherpa = runtime()
        self.engine = sherpa.OfflineRecognizer.from_transducer(
            encoder=str(base / FILES[0]), decoder=str(base / FILES[1]), joiner=str(base / FILES[2]),
            tokens=str(base / FILES[3]), provider='cpu', num_threads=2,
            decoding_method='modified_beam_search', max_active_paths=8,
        )
        self.info = dict(engine='sherpa-onnx CPU', mode=mode, version=spec['version'], repo=spec['repo'],
                         revision=spec['revision'], model=sha(LOCK), sampleRate=16000, threads=2)
        if self.pho:
            self.info['verifierLock'] = sha(PHO_LOCK)
        self.init_ms = round(1000 * (time.perf_counter() - start), 2)

    def _second_opinion(self, y, text):
        start = time.perf_counter()
        if self.verifier is None:
            import sherpa_onnx as sherpa
            need(sha(PHO_LOCK) == self.info['verifierLock'], 'PhoWhisper lock changed')
            enc, dec, vocab = [str(self.pho / f) for f in PHO_FILES]
            self.verifier = sherpa.OfflineRecognizer.from_whisper(
                encoder=enc, decoder=dec, tokens=vocab, language='vi', task='transcribe',
                num_threads=3, provider='cpu', tail_paddings=500)
        stream = self.verifier.create_stream()
        # Six tokens/s truncated even short Vietnamese phrases in sherpa-onnx 2.0.4.
        stream.set_option('max_tokens_per_second', '20')
        stream.accept_waveform(16000, y)
        self.verifier.decode_stream(stream)
        check = compare(text, stream.result.text)
        spec = read(PHO_LOCK)
        return dict(check, repo=spec['repo'], revision=spec['revision'], threads=3,
                    elapsedMs=round(1000 * (time.perf_counter() - start), 2))

    def transcribe(self, pcm, *, pho=False):
        """Decode one bounded 16 kHz mono float chunk without a reference script."""
        import numpy as np
        need(pcm.ndim == 1 and 0 < len(pcm) <= (20 if pho else 16)*16000, 'ASR chunk length')
        if pho:
            need(self.pho, 'PhoWhisper model required')
            return self._second_opinion(pcm, '')['transcript']
        stream = self.engine.create_stream()
        stream.accept_waveform(16000, np.pad(pcm, (3200, 4000)))
        self.engine.decode_stream(stream)
        return stream.result.text.strip()

    def check(self, wav, text):
        import numpy as np
        from scipy.io import wavfile
        from scipy.signal import resample_poly
        start = time.perf_counter()
        rate, x = wavfile.read(wav)
        need(rate == 48000 and x.ndim == 1 and x.dtype == np.int16 and len(x), 'ASR expects mono 48 kHz PCM16')
        y = resample_poly(x.astype(np.float32) / 32768, 1, 3)
        stream = self.engine.create_stream()
        # Short utterances need context at both edges. Never inject the script into the decoder.
        stream.accept_waveform(16000, np.pad(y, (3200, 4000)))
        self.engine.decode_stream(stream)
        result = compare(text, stream.result.text)
        if self.pho and result['suggestRetry']:
            # Keep the original transcript and flags, even when the second pass disagrees.
            result['primarySuggestRetry'] = True
            if len(y) <= 20 * 16000:
                second = result['secondOpinion'] = self._second_opinion(y, text)
                if second['transcript'] and not second['suggestRetry']:
                    result['suggestRetry'] = False
                    result['flags'].append('ASR_DISAGREE')
            else:
                result['flags'].append('ASR_VERIFY_TOO_LONG')
        return dict(self.info, **result, wavSha256=sha(wav), elapsedMs=round(1000 * (time.perf_counter() - start), 2))


DIGIT = 'không một hai ba bốn năm sáu bảy tám chín'.split()


def number(m):
    digits = m[0]
    if len(digits) > 2 or digits.startswith('0') or int(digits) < 10:
        return ' '.join(DIGIT[int(x)] for x in digits)
    a, b = map(int, digits)
    tens = 'mười' if a == 1 else DIGIT[a] + ' mươi'
    if b == 0:
        return tens
    unit = 'lăm' if b == 5 else 'mốt' if b == 1 and a > 1 else DIGIT[b]
    return tens + ' ' + unit


def tokens(text):
    text = unicodedata.normalize('NFC', text).casefold()
    text = re.sub(r'(?<=\d)h(?=\d|\b)', ' giờ ', text)
    text = re.sub(r'\b[0-9]+\b', number, text)
    return re.findall(r'\w+', text)


def onset(word):
    return re.match('[^aăâeêioôơuưy]*', ''.join(c for c in unicodedata.normalize('NFD', word)
                                                if not unicodedata.combining(c)))[0]


def compare(text, heard):
    """Distinguish word-level differences from higher priority retakes. Keep every difference visible."""
    expected = clean_text(text)
    a, b = tokens(expected), tokens(heard)
    matcher = SequenceMatcher(None, a, b, autojunk=False)
    similarity = matcher.ratio()
    flags, changes = [], []
    retry = False
    for op, i, j, k, n in matcher.get_opcodes():
        if op == 'equal':
            continue
        change = dict(op=op, start=i, heardStart=k, expected=a[i:j], heard=b[k:n])
        changes.append(change)
        if i == 0:
            flags.append('ASR_FIRST_WORD')
            if op == 'replace' and onset(a[0]) != onset(b[0]):
                flags.append('ASR_ONSET')
                retry = True
        if j - i > n - k:
            flags.append('ASR_MISSING')
        if j - i < n - k:
            flags.append('ASR_EXTRA')
        if op == 'replace':
            flags.append('ASR_WORD_CHANGE')
        # Unambiguous insertion/deletion, or several lost/added words in a substitution.
        if op != 'replace' or abs((n-k) - (j-i)) >= 2:
            retry = True
    if similarity < .8:
        flags.append('ASR_MISMATCH')
    if not b or similarity < .5:
        retry = True
    return dict(expected=expected, transcript=heard.strip(), similarity=round(similarity, 3),
                changes=changes, flags=list(dict.fromkeys(flags)), suggestRetry=retry)


def suggestions(takes):
    candidates, differences = [], []
    for t in takes:
        reasons = t.get('flags', [])
        asr = t.get('checks', {}).get('asr', {})
        if reasons:
            differences.append(t['id'])
        if asr.get('suggestRetry') or any(f in reasons for f in ('HOT_START', 'EARLY_ONSET', 'HOT_END')):
            candidates.append(t['id'])
    return dict(retryCandidates=candidates, flaggedIds=differences, listeningRequired=True)
