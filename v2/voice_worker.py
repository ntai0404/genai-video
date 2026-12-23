"""Standalone Kaggle T4 script. The launcher prefixes a literal CONFIG for authorized lines only."""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys

WORK = Path('/kaggle/working')
TEMP = Path('/kaggle/temp/voice')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load_files(root, spec):
    import requests
    for item in spec['files']:
        path = root / item['name']
        path.parent.mkdir(exist_ok=True, parents=True)
        url = f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{item['name']}"
        with requests.get(url, timeout=(30, 180), stream=True) as res:
            res.raise_for_status()
            with path.open('wb') as f:
                for block in res.iter_content(2**20):
                    f.write(block)
        if path.stat().st_size != item['bytes'] or digest(path) != item['sha256']:
            raise ValueError('weight verification failed')


def generate(cfg, engine):
    import numpy as np
    import soundfile as sf
    import torch
    spec = cfg['specs'][engine]
    path = TEMP / engine
    load_files(path, spec)
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    if engine == 'qwen3':
        from qwen_tts import Qwen3TTSModel
        languages = dict(en='English', es='Spanish', fr='French', de='German', it='Italian', pt='Portuguese',
                         ru='Russian', zh='Chinese', ja='Japanese', ko='Korean')
        model = Qwen3TTSModel.from_pretrained(str(path), device_map='cuda:0', dtype=torch.float16,
                                             attn_implementation='sdpa')
    elif engine == 'voxcpm2':
        from voxcpm import VoxCPM
        c = path / 'config.json'
        c.write_text(json.dumps(dict(json.loads(c.read_text()), dtype='float32')))
        model = VoxCPM.from_pretrained(str(path), load_denoiser=False, optimize=False, device='cuda')
    else:
        raise ValueError('unsupported worker')
    for index, row in enumerate(cfg['lines']):
        if row['engine'] != engine:
            continue
        random.seed(387)
        np.random.seed(387)
        torch.manual_seed(387)
        with torch.inference_mode():
            if engine == 'qwen3':
                waves, rate = model.generate_custom_voice(text=row['text'], speaker=row['voice'],
                    language=languages[row['language']], instruct=row['instruct'],
                    max_new_tokens=160, do_sample=True, temperature=.8, top_p=.9)
                samples = waves[0]
            else:
                rate = model.tts_model.sample_rate
                samples = model.generate(text='(' + row['instruct'] + ')' + row['text'], cfg_value=2.,
                    inference_timesteps=10, max_len=240, retry_badcase=True, retry_badcase_max_times=2,
                    normalize=False, denoise=False)
        sf.write(WORK / f'take{index}.wav', samples, rate, subtype='FLOAT')


def main(cfg):
    os.environ.update(HF_HUB_DISABLE_TELEMETRY='1', TOKENIZERS_PARALLELISM='false', USE_TF='0', USE_FLAX='0')
    if len(sys.argv) == 2 and sys.argv[1] in cfg['specs']:
        generate(cfg, sys.argv[1])
        return
    device = subprocess.check_output(['nvidia-smi', '-i', '0', '--query-gpu=name',
                                      '--format=csv,noheader'], text=True).strip()
    if 'T4' not in device:
        raise RuntimeError('T4 not assigned')
    TEMP.mkdir(parents=True)
    req = TEMP / 'requirements.txt'
    req.write_text(cfg['requirements'])
    lib = TEMP / 'lib'
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-deps', '--require-hashes', '--no-cache-dir',
                    '--target', str(lib), '-r', str(req)], check=True)
    os.environ['PYTHONPATH'] = str(lib) + os.pathsep + os.environ.get('PYTHONPATH', '')
    for engine in cfg['specs']:
        subprocess.run([sys.executable, __file__, engine], check=True)
    files = [dict(index=i, revision=cfg['specs'][row['engine']]['revision'], sha256=digest(WORK / f'take{i}.wav'))
             for i, row in enumerate(cfg['lines'])]
    (WORK / 'receipt.json').write_text(json.dumps(dict(nonce=cfg['nonce'], device=device, files=files)))


if __name__ == '__main__':
    if 'CONFIG' not in globals():
        raise SystemExit('Launch only via local_voice.py --kaggle with permitted lines.')
    main(CONFIG)
