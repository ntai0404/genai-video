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


# Three *disjoint* windows at one sample-accurate lag. Peaks only propose lags.
# The old spectral distance could flag a single consonant or the decay of a note.
WINDOW = 1024  # 64 ms at 16 kHz
SPAN = WINDOW * 3
FLOOR = 2e-5


def audio_features(samples, step=1):
    """Keep actual PCM for verification. step is the legacy search hint, not a time grid."""
    x = np.ascontiguousarray(samples, dtype=np.float32)
    need(x.ndim == 1 and np.isfinite(x).all(), 'invalid reference PCM')
    return x if len(x) >= SPAN and np.max(np.abs(x)) > FLOOR else x[:0]


def store(path, frames, tracks):
    tracks = [audio_features(x) for x in tracks]
    np.savez_compressed(path, pixels=picture_features(frames),
                        lengths=np.array([len(x) for x in tracks], dtype=np.int64),
                        pcm=np.concatenate(tracks) if tracks else audio_features([]))


@lru_cache(maxsize=24)
def bank(path, digest):
    need(sha(path) == digest, 'reference feature bank changed')
    with np.load(path, allow_pickle=False) as f:
        pixels = f['pixels']
        if 'pcm' in f:
            pcm, lengths = f['pcm'], f['lengths']
            need(np.all(lengths >= 0) and sum(lengths) == len(pcm), 'invalid reference audio bank')
            tracks = np.split(pcm, np.cumsum(lengths)[:-1]) if len(lengths) else []
        else:
            tracks = legacy_tracks(path, digest) if len(f['audio']) else []
    return pixels, [anchors(x) for x in tracks if len(x)]


def legacy_tracks(path, digest):
    """A sealed v1 study has spectra only. Restore the actual tracks, or fail closed."""
    from contracts import read
    from reference_guard import ledger
    folder = path.parent
    record = ledger(folder)
    def verified(name):
        p = folder/name
        need(not p.is_symlink() and p.is_file() and sha(p) == record['files'].get(name),
             'reference quarantine missing legacy track '+name)
        return p
    need(record['files'].get(path.name) == digest, 'legacy reference bank mismatch')
    files = [verified('listen.wav')]
    for key, row in read(verified('private.json')).items():
        if key not in ('vocals', 'music', 'effects'):
            continue
        p = Path(row['file'])
        need(p.is_file() and not p.is_symlink() and sha(p) == row['sha256']
             and row['sha256'] in record['sources'], 'reference quarantine missing legacy stem '+key)
        files.append(p)
    return [audio_features(np.frombuffer(sp.check_output(
        [*FF, '-protocol_whitelist','file','-format_whitelist','wav,flac','-i',str(p),
         '-ar','16000','-ac','1','-f','f32le','-']), '<f4')) for p in files]


def anchors(x, *, query=False):
    """Gain-invariant coarse lookup at local peaks. Retain exact sample offsets and track boundaries."""
    # Keep decays near edit boundaries searchable (10 ms on the query, 9 ms in the index).
    radius = 160 if query else 144
    a = np.abs(x)
    # Prefix/suffix block maxima implement a centred rolling maximum in linear time.
    width = 2*radius+1
    blocks = np.pad(a, (radius, radius+(-(len(a)+2*radius))%width)).reshape(-1,width)
    left = np.maximum.accumulate(blocks[:, ::-1], axis=1)[:, ::-1].reshape(-1)
    right = np.maximum.accumulate(blocks, axis=1).reshape(-1)
    peaks = np.maximum(left[:len(a)], right[width-1:width-1+len(a)])
    pos = np.flatnonzero((a == peaks) & (a > FLOOR))
    # Keep the first point on a clipped plateau and bound the number of identical proposals.
    pos = pos[np.diff(pos, prepend=-2) > 1]
    pos = pos[(pos >= WINDOW//2) & (pos+WINDOW//2 < len(x))]
    taps = np.arange(-WINDOW//2, WINDOW//2, 16)
    # Canonicalize polarity for lookup only. Verification requires one polarity across all windows.
    sketches = x[pos[:, None] + taps] * np.sign(x[pos, None])
    sketches -= sketches.mean(axis=1, keepdims=True)
    sketches /= np.maximum(1e-9, np.linalg.norm(sketches, axis=1, keepdims=True))
    return x, pos, sketches


def correlated(query, track, at, there):
    """Verify signed Pearson correlation across a contiguous run, never across stems."""
    # The strongest sound can be near an edit, not in the middle. Check all complete
    # runs containing this peak without borrowing samples on the wrong side of a cut.
    start = max(-at, -there, 1-SPAN)
    stop = min(len(query)-at, len(track)-there, SPAN)
    if stop-start < SPAN:
        return False
    x = query[at+start:at+stop].astype(np.float64)
    y = track[there+start:there+stop].astype(np.float64)

    def pearson(u, v, size, floor):
        def sums(z):
            prefix = np.cumsum(np.r_[0., z])
            return prefix[size:] - prefix[:-size]
        su, sv = sums(u), sums(v)
        vu = sums(u*u) - su*su/size
        vv = sums(v*v) - sv*sv/size
        good = np.minimum(vu, vv) > floor**2*size
        rho = np.zeros(len(su))
        rho[good] = (sums(u*v) - su*sv/size)[good] / np.sqrt(vu[good]*vv[good])
        return rho

    def runs(rho):
        return np.stack((rho[:-2*WINDOW],rho[WINDOW:-WINDOW],rho[2*WINDOW:]))

    # One lag and polarity, three successive non-overlapping 64 ms windows.
    raw = runs(pearson(x, y, WINDOW, FLOOR))
    sign = np.sign(raw[0])
    strong = ((raw*sign).min(axis=0) >= .88) & (np.abs(raw.mean(axis=0)) >= .94)
    if not strong.any():
        return False
    # A common sustained low note can dominate all three Pearson scores. Confirm
    # the fine structure at the SAME lag and windows, excluding boundary jumps.
    detail = runs(pearson(np.diff(x), np.diff(y), WINDOW-1, 1e-8)) * sign
    return bool(np.any(strong & (detail.min(axis=0) >= .45) & (detail.mean(axis=0) >= .68)))


def audio_match(query, reference):
    x, pos, q = query
    y, locations, r = reference
    if not len(q) or not len(r):
        return None
    d, indices = cv2.batchDistance(q, r, cv2.CV_32F, normType=cv2.NORM_L2, K=min(4,len(r)))
    for i,j in zip(*np.nonzero(d <= .78)):
        a,b = int(pos[i]),int(locations[indices[i,j]])
        if correlated(x,y,a,b):
            return a,b
    return None


def coarse(pixels):
    # 4x4 block means are a lower bound on per-pixel L1 (plus <1 for integer rounding).
    # Screen out impossible hits before comparing a master with tens of thousands of frames.
    grid = pixels.reshape(-1,3,4,4,4,3)
    return (grid.sum(axis=(2,4), dtype=np.uint16)//16).astype(np.uint8).reshape(-1,36)


@lru_cache(maxsize=24)
def signatures(path, digest):
    return coarse(bank(path, digest)[0])


def compare(query, pools, kind, path):
    if not len(query):
        return
    if kind == 'audio':
        candidates = anchors(query, query=True)
        for location,digest in pools:
            for track in bank(location,digest)[1]:
                hit = audio_match(candidates,track)
                if hit is not None:
                    raise ValueError(f'reference quarantine confirmed audio match in {path.name} '
                                     f'at {hit[0]/16000:.3f}s near reference {hit[1]/16000:.3f}s')
        return
    sketch = coarse(query)
    for location,digest in pools:
        reference = bank(location,digest)[0]
        if len(reference):
            distances,_ = cv2.batchDistance(sketch,signatures(location,digest),cv2.CV_32S,
                                             normType=cv2.NORM_L1,K=1)
            possible = query[distances[:,0] <= (MAX_MAE+1)*sketch.shape[1]]
            if not len(possible):
                continue
            d,_ = cv2.batchDistance(possible,reference,cv2.CV_32S,normType=cv2.NORM_L1,K=1)
            need(d.min() > MAX_MAE * query.shape[1], 'reference quarantine likely video match in '+path.name)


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
            compare(audio_features(np.frombuffer(raw, '<f4')), pools, kind, path)
