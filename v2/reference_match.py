"""Secondary checks for re-encodes. Feature banks stay with the study, never in a job."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess as sp

import cv2
import numpy as np

from contracts import need, sha

BANK = 'features.npz'
SHAPE = (12, 16, 3)
# Difference from the original frame, in average 8-bit channel values.
MAX_MAE = 3
AUDIO_WIDTH = 20 * 12
FF = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-threads', '2', '-filter_threads', '1']
LOCAL = ['-protocol_whitelist', 'file', '-format_whitelist',
         'mov,matroska,webm,avi,mpegts,ogg,wav,flac,mp3,aac,aiff,gif,image2,png_pipe,jpeg_pipe,webp_pipe,bmp_pipe']


def small(rgb):
    return cv2.resize(rgb, SHAPE[1::-1], interpolation=cv2.INTER_AREA)


def picture_features(frames):
    # Do not blacklist unrelated fades, blank frames or flat single-colour backgrounds.
    grid = np.asarray(frames, dtype=np.uint8).reshape((-1, *SHAPE))
    detail = np.abs(np.diff(grid.astype(np.int16), axis=2)).mean(axis=(1, 2, 3))
    return grid[detail >= 8].reshape(-1, np.prod(SHAPE))


def audio_features(samples, step=1):
    """Compare 400 ms of changing spectral envelopes at 10 ms resolution, independent of gain."""
    x = np.asarray(samples, dtype=np.float32)
    if len(x) < 6400:
        return np.empty((0, AUDIO_WIDTH), np.float32)
    blocks = np.lib.stride_tricks.sliding_window_view(x, 320)[::160]
    spectrum = np.abs(np.fft.rfft(blocks * np.hanning(320), axis=1))[:, 1:145]
    bands = np.log1p(spectrum.reshape(-1, 12, 12).mean(axis=2)).astype(np.float32)
    windows = np.lib.stride_tricks.sliding_window_view(bands, 39, axis=0)[::step, :, ::2]
    diff = windows - windows.mean(axis=2, keepdims=True)
    flat = diff.reshape(len(diff), -1)
    norm = np.linalg.norm(flat, axis=1)
    mask = norm > .22
    return np.ascontiguousarray(flat[mask] / norm[mask, None])


def store(path, frames, tracks):
    audio = [audio_features(x) for x in tracks]
    np.savez_compressed(path, pixels=picture_features(frames),
                        audio=np.vstack(audio) if audio else audio_features([]))


@lru_cache(maxsize=24)
def bank(path, digest):
    need(sha(path) == digest, 'reference feature bank changed')
    with np.load(path, allow_pickle=False) as f:
        return f['pixels'], f['audio']


def compare(query, pools, kind, path):
    if kind == 'audio' and len(query):
        # A single consonant next to a long pause can look identical in unrelated voices.
        # Require activity across the window, not just one similar attack at the edge.
        mass = (query.reshape(-1, 12, 20)**2).sum(axis=1)
        query = query[((mass > .01).sum(axis=1) >= 6) & (mass.max(axis=1) < .55)]
    if not len(query):
        return
    image = kind == 'video'
    dtype, norm, threshold = ((cv2.CV_32S, cv2.NORM_L1, MAX_MAE * query.shape[1])
                              if image else (cv2.CV_32F, cv2.NORM_L2, .18))
    for location, digest in pools:
        reference = bank(location, digest)[0 if image else 1]
        if len(reference):
            d, _ = cv2.batchDistance(query, reference, dtype, normType=norm, K=1)
            need(d.min() > threshold, 'reference quarantine likely '+kind+' match in '+path.name)


def video_frames(args, stream):
    cmd = [*FF, *args, '-map', f'0:{stream}', '-an', '-vf', 'scale=16:12:flags=area+full_chroma_int',
           '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            while data := proc.stdout.read(int(256*np.prod(SHAPE))):
                yield picture_features(np.frombuffer(data, np.uint8))
            need(proc.wait() == 0, 'visual quarantine decode')
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.kill()


@lru_cache(maxsize=256)
def check_media(path, digest, pools):
    # The caller verifies the current file hash and every bank hash before using the cache.
    with path.open('rb') as f:
        if f.read(8).startswith((b'\xff\xd8\xff', b'\x89PNG', b'BM')):
            bgr = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
            need(bgr is not None, 'reference image decode')
            compare(picture_features([small(bgr)[:,:,::-1]]), pools, 'video', path)
            return
    args = [*LOCAL, '-i', str(Path(path).resolve())]
    streams = json.loads(sp.check_output(['ffprobe', '-v', 'error', *args, '-show_entries',
                                          'stream=index,codec_type', '-of', 'json']))['streams']
    for stream in streams:
        kind = stream['codec_type']
        if kind == 'video':
            for batch in video_frames(args, stream['index']):
                compare(batch, pools, kind, path)
        elif kind == 'audio':
            raw = sp.check_output([*FF, *args, '-map', '0:'+str(stream['index']),
                                   '-ar', '16000', '-ac', '1', '-f', 'f32le', '-'])
            compare(audio_features(np.frombuffer(raw, '<f4'), step=15), pools, kind, path)
