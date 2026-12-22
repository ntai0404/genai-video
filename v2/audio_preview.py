"""Create an optional MP3 listening copy outside delivery. Never write to the master."""
import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np

from contracts import need, sha
from sound import lag

RUNS = Path(__file__).resolve().parents[1] / 'runs'


def streams(path):
    data = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path]))
    return [s for s in data['streams'] if s['codec_type'] in ('video', 'audio')]


def video_hash(path):
    return sp.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-map', '0:v:0', '-c:v', 'copy',
                            '-f', 'hash', '-hash', 'sha256', '-']).decode().strip()


def decode(path):
    data = sp.check_output(['ffmpeg', '-nostdin', '-xerror', '-v', 'error', '-i', path, '-map', '0:a:0',
                            '-f', 'f32le', '-'])
    return np.frombuffer(data, '<f4')


def preview(master, dest=None):
    master = Path(master).resolve(strict=True)
    original = sha(master)
    root = RUNS.resolve()
    path = Path(dest).resolve() if dest else root / 'v2/audio-previews' / original / 'listen-mp3.mp4'
    need(path.is_relative_to(root) and path.suffix.lower() == '.mp4' and path.name.lower() != 'master.mp4'
         and path != master and not path.is_relative_to(master.parent)
         and not any((p / 'manifest.json').is_file() for p in path.parents if p.is_relative_to(root)),
         'choose a separate .mp4 path under runs, outside the job and any delivered package')
    src = streams(master)
    need([s['codec_name'] for s in src] == ['h264', 'aac'] and src[1]['sample_rate'] == '48000'
         and src[1]['channels'] in (1, 2), 'expected H.264 and AAC 48 kHz mono or stereo')
    before = decode(master).reshape(-1, src[1]['channels'])
    need(len(before) and abs(before).max() > .001, 'silent master')
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / 'preview.mp4'
        if path.exists():
            need(path.is_file(), 'invalid destination')
            candidate = path
        else:
            # Discard only the AAC packet padding beyond the declared presentation time.
            duration = int(src[1]['duration_ts']) * Fraction(src[1]['time_base'])
            trim = f'atrim=end_sample={round(duration * 48000)}'
            filters = trim + (',pan=stereo|c0=c0|c1=c0' if src[1]['channels'] == 1 else '')
            sp.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', '-i', master, '-map', '0:v:0', '-map', '0:a:0',
                    '-c:v', 'copy', '-c:a', 'libmp3lame', '-ar', '48000', '-af', filters, '-b:a', '192k',
                    '-disposition:a:0', 'default', '-movflags', '+faststart', candidate], check=True)
        output = streams(candidate)
        need([s['codec_name'] for s in output] == ['h264', 'mp3'] and output[1]['sample_rate'] == '48000'
             and output[1]['channels'] == 2 and video_hash(master) == video_hash(candidate),
             'preview format or video mismatch')
        need(all(abs(float(x[key]) - float(y[key])) < .002 for x, y in zip(src, output)
                 for key in ('start_time', 'duration')),
             'preview timeline shifted')
        after = decode(candidate).reshape(-1, 2)
        need(abs(len(before)-len(after)) <= 1152, 'preview duration mismatch')
        if src[1]['channels'] == 1:
            before = np.repeat(before, 2, axis=1)
        offset = lag(after, before, 2)
        correlations = []
        for a, b in zip(after.T, before.T):
            a, b = a[max(offset, 0):], b[max(-offset, 0):]
            n = min(len(a), len(b))
            if abs(b).max() < .0001:
                need(abs(a).max() < .01, 'preview silent channel changed')
                continue
            corr = float(np.corrcoef(a[:n], b[:n])[0, 1])
            need(corr > .95, 'preview audio mismatch')
            correlations.append(round(corr, 6))
        need(sha(master) == original, 'master changed during preview')
        if path != candidate:
            os.link(candidate, path)
    return dict(path=str(path), sha256=sha(path), master=original, videoCopy=True, audio='MP3 stereo 48 kHz',
                lagSamples=offset, correlations=correlations)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('master', type=Path)
    cli.add_argument('--out', type=Path, help='separate path under runs, outside the master folder')
    args = cli.parse_args()
    print(json.dumps(preview(args.master, args.out), ensure_ascii=False, indent=2))
