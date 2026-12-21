"""Local-only voice references. Never change or export the SDK's preset store."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unicodedata

from contracts import known, need, permitted, read, sha


def fingerprint(data):
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':'))
    return hashlib.sha256(raw.encode('utf8')).hexdigest()


def name_key(name):
    need(isinstance(name, str) and name == name.strip() and 0 < len(name) <= 96
         and name.isprintable() and not set(name) & set('/\\:*?"<>|'), 'private voice name')
    return unicodedata.normalize('NFC', name).casefold()


def check_source(meta):
    need(isinstance(meta, dict), 'reference metadata')
    permitted(meta, 'internal')
    need(meta['kind'] == 'audio' and isinstance(meta.get('scope'), list)
         and 'internal' in meta['scope'], 'internal audio scope')
    need({'voice-cloning', 'synthesis'} <= set(meta.get('allowed', [])), 'explicit cloning and synthesis rights')
    need(known(meta.get('rightsEvidence')), 'missing cloning rights evidence')
    consent = meta.get('consent')
    need(isinstance(consent, dict) and consent.get('confirmed') is True
         and consent.get('basis') in ('speaker-permission', 'synthetic-test')
         and consent.get('scope') == 'internal', 'missing internal cloning consent')
    if consent['basis'] == 'synthetic-test':
        need(meta['origin'] == 'generated' and meta['channel'] in ('session', 'local'),
             'synthetic-test requires locally generated source')
    if 'expires' in meta:
        need(isinstance(meta['expires'], str), 'invalid consent expiry')
        expires = datetime.fromisoformat(meta['expires'])
        need(expires.tzinfo and expires > datetime.now(timezone.utc), 'expired or undated cloning consent')
    need(isinstance(meta.get('sha256'), str) and len(meta['sha256']) == 64, 'reference sha256')


def vectors(profile):
    import numpy as np
    speaker = np.asarray(profile['speaker_emb'], dtype=np.float32)
    codes = np.asarray(profile['codes'])
    need(speaker.shape == (192,) and np.isfinite(speaker).all() and np.any(speaker), 'speaker vector')
    need(codes.ndim == 2 and codes.shape[1] == 16 and len(codes) > 0
         and codes.dtype.kind in 'iu' and codes.min() >= 0 and codes.max() < 1024, 'reference codes')
    return {'speaker_emb': speaker, 'codes': codes.astype(np.int64)}


def library(folder, presets, pins, selected=None):
    """Map display names to a private SDK voice dictionary and a small, non-biometric receipt."""
    result = {}
    occupied = {name_key(n) for n in presets}
    need(not folder.is_symlink(), 'private voice library link')
    paths = sorted(folder.glob('*.json')) if selected is None else [
        folder / (fingerprint(name_key(n)) + '.json') for n in selected]
    for path in paths:
        need(path.exists(), 'unknown private voice')
        need(path.is_file() and not path.is_symlink(), 'private profile link')
        data = read(path)
        checksum = data.pop('checksum')
        need(fingerprint(data) == checksum, 'private profile checksum')
        key = name_key(data['name'])
        need(path.stem == fingerprint(key) and key not in occupied, 'private voice collision')
        need(data['model'] == pins and data['sdk'] == '3.8.7', 'private voice model drift')
        check_source(data['reference'])
        receipt = dict(type='private', profile=sha(path), reference=data['reference']['sha256'],
                       consent=data['reference']['consent']['basis'], scope='internal')
        result[data['name']] = (vectors(data), receipt)
        occupied.add(key)
    return result


def enroll(tts, folder, name, audio, meta, pins, occupied):
    """Encode once and persist speaker vector + codec codes, never the input audio."""
    import numpy as np
    import soundfile as sf

    key = name_key(name)
    need(key not in {name_key(n) for n in occupied}, 'voice name already in use')
    check_source(meta)
    need(audio.is_file() and sha(audio) == meta['sha256'], 'wrong reference audio')
    need(tts.engine.denoiser is not None, 'ONNX denoiser unavailable')
    limit = 8  # v3 Turbo would silently truncate a longer reference
    info = sf.info(audio)
    need(0 < info.duration <= limit and info.channels in (1, 2), 'reference must be at most 8 seconds, mono or stereo')
    wav, _ = sf.read(audio, dtype='float32', always_2d=True)
    need(np.isfinite(wav).all() and np.max(abs(wav.mean(axis=1))) > .001, 'silent or invalid reference')
    need(not folder.is_symlink(), 'private voice library link')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = folder / (fingerprint(key) + '.json')
    need(not target.exists() and not target.is_symlink(), 'existing private profile')
    # Keep even the SDK's trimmed temporary reference inside this private directory.
    old = {k: os.environ.get(k) for k in ('HOME', 'USERPROFILE')}
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        try:
            os.environ.update({k: str(Path(tmp).resolve()) for k in old})
            speaker, codes = tts.encode_reference(str(audio.resolve()), denoise=True)
        finally:
            for k, value in old.items():
                if value is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = value
        need(sha(audio) == meta['sha256'], 'reference changed during enrollment')
        profile = dict(name=name, reference=meta, model=pins, sdk='3.8.7', denoise=True,
                       enrolledAt=datetime.now(timezone.utc).isoformat(), seconds=info.duration,
                       speaker_emb=speaker.tolist(), codes=codes.tolist())
        vectors(profile)
        profile['checksum'] = fingerprint(profile)
        staged = Path(tmp) / 'profile.json'
        with staged.open('x', encoding='utf8') as out:
            json.dump(profile, out, ensure_ascii=False, allow_nan=False)
        staged.chmod(0o600)
        os.link(staged, target)  # exclusive creation; a competing enroll cannot replace a profile
    return sha(target)
