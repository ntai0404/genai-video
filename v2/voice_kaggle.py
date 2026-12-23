"""Explicit private T4 route. Never copy a working directory, a profile or credentials into a kernel."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import time
from uuid import uuid4

from contracts import need, read, save, sha
from voice_engines import describe, manifest, mono48

HERE = Path(__file__).resolve().parent
GPU = 'NvidiaTeslaT4'


def selection(takes):
    """Build an allowlist. In particular do not export job IDs, paths, captions, audio or extra line fields."""
    plan = []
    for t in takes:
        p = t['settings']
        need(p.get('kaggle') is True and t['engine'] in ('qwen3', 'voxcpm2') and not t.get('cuePlan'),
             'only explicitly permitted acting lines can leave the machine')
        line = dict(engine=t['engine'], language=p['language'], voice=t['voice'], text=t['text'], instruct=p['instruct'])
        params, source = describe(dict(line, kaggle=True))
        need(params == p and t['source'] == source, 'remote actor settings changed')
        plan.append(line)
    need(plan, 'no permitted lines')
    return plan


def account():
    cfg = Path(os.environ.get('KAGGLE_CONFIG_DIR') or Path.home() / '.kaggle')
    user, token = os.getenv('KAGGLE_USERNAME'), os.getenv('KAGGLE_API_TOKEN') or os.getenv('KAGGLE_KEY')
    if (cfg / 'kaggle.json').is_file():
        try:
            info = json.loads((cfg / 'kaggle.json').read_text('utf-8-sig'))
            user, token = user or info.get('username'), token or info.get('key')
        except (ValueError, OSError, AttributeError):
            raise ValueError('invalid Kaggle config, no transfer') from None
    need(user and re.fullmatch('[a-zA-Z0-9_-]+', user) and (token or (cfg / 'access_token').is_file()),
         'missing Kaggle credentials or KAGGLE_USERNAME, no transfer')
    return user


def invoke(cli, *args):
    try:
        p = sp.run([cli, 'kernels', *args], capture_output=True, timeout=180, stdin=sp.DEVNULL)
    except (OSError, sp.TimeoutExpired):
        raise ValueError('Kaggle CLI unavailable or timed out, check the private run before retrying') from None
    response = (p.stdout + p.stderr).decode('utf8', 'replace')
    # Never echo CLI errors. They can contain private URLs and credential material.
    need(not re.search(r'\b(401|403|unauthorized|forbidden|unauthenticated|expired|login required)\b|'
                       r'invalid token|could not find kaggle', response, re.I),
         'Kaggle authorization failed or token expired, renew before retrying')
    need(p.returncode == 0, 'Kaggle ' + args[0] + ' failed, check authentication, quota and connectivity')
    return response


def collect(folder, nonce, takes):
    from scipy.io import wavfile
    receipt = read(folder / 'receipt.json')
    need(receipt['nonce'] == nonce and 'T4' in receipt['device']
         and len(receipt['files']) == len(takes), 'stale or incomplete Kaggle output')
    results = {}
    for i, t in enumerate(takes):
        item = receipt['files'][i]
        path = folder / f'take{i}.wav'
        need(not path.is_symlink() and path.is_file() and item['sha256'] == sha(path)
             and item['revision'] == t['source']['revision'] and item['index'] == i, 'wrong Kaggle take')
        rate, samples = wavfile.read(path)
        need(rate == t['source']['nativeRate'], 'unexpected worker sample rate')
        results[t['id']] = mono48(samples, rate), dict(item, device=receipt['device'], run=nonce)
    return results


def run(takes):
    plan = selection(takes)
    owner = account()
    cli = shutil.which('kaggle')
    need(cli, 'install Kaggle CLI before --kaggle')
    invoke(cli, 'list', '--mine', '--page-size', '1')  # authentication before creating a script with dialogue
    nonce = uuid4().hex
    name = 'voice-' + nonce
    kernel = owner + '/' + name
    specs = {row['engine']: manifest(row['engine'])['kaggle'] for row in plan}
    cfg = dict(nonce=nonce, lines=plan, specs=specs,
               requirements=(HERE / 'kaggle-voice-requirements.txt').read_text('ascii'))
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / 'kernel', Path(tmp) / 'output'
        src.mkdir()
        out.mkdir()
        save(src / 'kernel-metadata.json', dict(id=kernel, title='Voice ' + nonce, code_file='voice.py',
             language='python', kernel_type='script', is_private=True, enable_gpu=True, machine_shape=GPU,
             enable_internet=True, dataset_sources=[], competition_sources=[], kernel_sources=[], model_sources=[]))
        body = (HERE / 'voice_worker.py').read_text('utf8')
        (src / 'voice.py').write_text('CONFIG = ' + ascii(cfg) + '\n' + body, 'utf8')
        need({p.name for p in src.iterdir()} == {'kernel-metadata.json', 'voice.py'}, 'unexpected upload file')
        print('Kaggle private T4', name, 'permitted lines', len(plan), flush=True)
        response = invoke(cli, 'push', '-p', str(src), '--accelerator', GPU, '--timeout', '3600')
        need(name in response and 'error' not in response.lower(), 'Kaggle did not confirm private job')
        deadline = time.monotonic() + 3750
        while time.monotonic() < deadline:
            status = invoke(cli, 'status', kernel).lower()
            if re.search(r'\bcomplete\b', status):
                break
            need(re.search(r'\b(queued|running|pending|starting)\b', status), 'Kaggle worker failed or status unknown')
            time.sleep(15)
        else:
            raise ValueError('Kaggle timed out, check the private run before retrying')
        invoke(cli, 'output', kernel, '-q', '-p', str(out), '--file-pattern', r'^(take[0-9]+\.wav|receipt\.json)$')
        return collect(out, nonce, takes)
