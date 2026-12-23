"""Acquire a reviewed locator and compare pinned sources to a decoded master."""
from datetime import datetime, timezone
from pathlib import Path
import json
import shutil
import subprocess as sp
import tempfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from contracts import Q, exclusions, need, sha, tick


class Direct(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError('review redirect before fetching')


def inspect_source(path, kind):
    with open(path, 'rb') as f:
        prefix = f.read(1024).lstrip().lower()
    need(prefix and not prefix.startswith((b'<!doctype html', b'<html', b'<head', b'<body')), 'empty or HTML source')
    if kind == 'text':
        text = Path(path).read_text('utf-8-sig')
        need(text.strip() and '\0' not in text, 'invalid text')
        return dict(characters=len(text))
    if kind == 'image':
        with Image.open(path) as im:
            im.load()
            need(getattr(im, 'n_frames', 1) == 1, 'use video for animation')
            return dict(format=im.format, size=list(im.size))
    need(kind in ('audio', 'video'), 'unsupported source')
    opts = ['-v', 'error', '-protocol_whitelist', 'file', '-format_whitelist',
            'wav,flac,ogg,mp3,aac,mov,matroska,webm,avi,mpegts', '-i', str(path)]
    data = json.loads(sp.check_output(['ffprobe', *opts, '-show_streams', '-of', 'json']))
    streams = [s for s in data['streams'] if s['codec_type'] == kind and not s['disposition']['attached_pic']]
    need(len(streams) == 1, 'source stream')
    sp.run(['ffmpeg', '-xerror', *opts, '-map', '0:'+kind[0]+':0', '-f', 'null', '-'], check=True)
    return dict(codec=streams[0]['codec_name'], rate=streams[0].get('sample_rate') or streams[0]['avg_frame_rate'])


def acquire(kind, locator, destination, expected=None):
    """Only operator-reviewed public HTTPS or an explicit file, never credentials."""
    path = Path(destination)
    need(not path.exists(), 'new destination required')
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        part = Path(tmp)/'input'
        if '://' in locator:
            u = urlsplit(locator)
            need(u.scheme == 'https' and u.hostname and u.username is None and not u.query and not u.fragment,
                 'use a reviewed public download or import a local file')
            opener = build_opener(Direct())
            opener.addheaders = [('User-Agent', 'genai-video/0.2.1 (https://github.com/ntai0404/genai-video)')]
            with opener.open(locator, timeout=30) as response, part.open('xb') as out:
                need(response.status == 200, 'incomplete response')
                shutil.copyfileobj(response, out)
                if 'Content-Length' in response.headers:
                    need(part.stat().st_size == int(response.headers['Content-Length']), 'short read')
        else:
            shutil.copyfile(locator, part)
        digest = sha(part)
        need(expected is None or expected == digest, 'source hash')
        details = inspect_source(part, kind)
        with part.open('rb') as src, path.open('xb') as dst:
            shutil.copyfileobj(src, dst)
    return dict(kind=kind, sha256=digest, acquiredAt=datetime.now(timezone.utc).isoformat(),
                decoded=details, clearance='NOT_TESTED')


def caption(text, size):
    """Reference for the simple local caption profile. No job code runs during QA."""
    im = Image.new('RGB', size, '#101b31')
    font = ImageFont.load_default(size=24)
    draw = ImageDraw.Draw(im)
    center = (size[0]//2, size[1]//2)
    x, y, r, b = draw.textbbox(center, text, font=font, anchor='mm')
    need(min(x, y) >= 1 and r < size[0] and b < size[1], 'caption crop')
    draw.text(center, text, font=font, anchor='mm', fill='white')
    return im


def visible(use):
    rects = exclusions(use)
    if not rects:
        return None
    x, y, w, h = use['box']
    mask = np.full((h, w), 255, np.uint8)
    for a, b, c, d in rects:
        mask[b-y:b-y+d, a-x:a-x+c] = 0
    return mask


class Registration:
    """Compare whole-window costs. A slow pan can pass every individual image threshold."""
    def __init__(self, mask):
        self.mask = mask
        self.costs = [0., 0., 0.]
        self.counts = [0, 0, 0]

    def add(self, actual, before, expected, after):
        for i, candidate in enumerate((before, expected, after)):
            if candidate is not None:
                self.costs[i] += cv2.norm(candidate, actual, cv2.NORM_L2SQR, self.mask)
                self.counts[i] += 1

    def finish(self, key):
        n = self.counts[1]
        need(n, 'empty registration')
        costs = {str(i-1): int(round(c)) for i, c in enumerate(self.costs) if self.counts[i] == n}
        for shift in ('-1', '1'):
            if shift in costs:
                need(costs['0'] < costs[shift],
                     f'{key} frame offset ambiguous or wrong, adjacent {shift} costs {costs}')
        return costs


def similarity(reference, actual, mask=None):
    # Compression changes samples. Compare color and detail, including sparse glyphs.
    # Full resolution on every visible pixel. Recover covariance from squared distance
    # instead of allocating several full-size floating-point frames.
    a,b=[np.ascontiguousarray(im) for im in (reference,actual)]
    need(a.dtype==b.dtype==np.uint8 and a.shape==b.shape,'reference pixels')
    n=a.shape[0]*a.shape[1] if mask is None else cv2.countNonZero(mask)
    need(n > 0, 'no visible reference')
    ma,sa=cv2.meanStdDev(a,mask=mask)
    mb,sb=cv2.meanStdDev(b,mask=mask)
    va,vb=float((sa**2).sum()),float((sb**2).sum())
    distance=cv2.norm(a,b,cv2.NORM_L2SQR,mask)/n-float(((ma-mb)**2).sum())
    corr=(va+vb-distance)/(2*max((va*vb)**.5,1.e-9))
    err=cv2.absdiff(a,b)
    good=cv2.inRange(err,(0,0,0),(72,72,72))
    good=cv2.countNonZero(good if mask is None else cv2.bitwise_and(good,mask))
    return dict(mae=round(sum(cv2.mean(err,mask=mask))/3,4),correlation=round(corr,6),
                badFraction=round((n-good)/n,6))


def match(reference, actual, key, frame, mask=None):
    score = similarity(reference, actual, mask)
    need(score['correlation'] >= .96 and score['mae'] <= 10 and score['badFraction'] < .01,
         f'{key} differs at frame {frame} {score}')
    return score


def visual(master, source, use, fps):
    x, y, w, h = use['box']
    start, end = use['frames']
    kind = use['kind']
    clip = None
    mask = visible(use)
    registration = Registration(mask)
    if kind == 'text':
        need(use['excerpt'] in Path(source).read_text('utf-8-sig'), 'missing source excerpt')
        ref = caption(use['caption'], (w, h))
    elif kind == 'image':
        with Image.open(source) as im:
            need('A' not in im.getbands() and 'transparency' not in im.info, 'opaque reference required')
            need(abs(w*im.height/h/im.width-1) <= .015, 'reference aspect')
            ref = im.convert('RGB').resize((w, h), Image.Resampling.LANCZOS)
    else:
        clip = cv2.VideoCapture(str(source))
    cap = cv2.VideoCapture(str(master))
    scores = []
    try:
        need(cap.set(cv2.CAP_PROP_POS_FRAMES, start), 'master seek')
        if clip is not None:
            offset = use['offset']
            need(type(offset) is int and offset >= 0 and
                 clip.set(cv2.CAP_PROP_POS_FRAMES, max(0, offset-1)), 'clip seek')
            need(abs(clip.get(cv2.CAP_PROP_FPS)-float(Q(fps))) < .001, 'unsupported retime')
            need(abs(cap.get(cv2.CAP_PROP_FPS)-float(Q(fps))) < .001, 'master fps')

            def next_frame():
                ok, img = clip.read()
                if not ok:
                    return None
                need(abs(w*img.shape[0]/h/img.shape[1]-1) <= .015, 'clip range or aspect')
                return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)

            previous = next_frame() if offset else None
            ref = next_frame()
        for frame in range(start, end):
            ok, raw = cap.read()
            need(ok, 'master decode')
            region = raw[y:y+h, x:x+w]
            if clip is not None:
                need(ref is not None, 'clip range or aspect')
                following = next_frame()
                registration.add(region, previous, ref, following)
                scores.append(match(ref, region, use['id'], frame, mask))
                previous, ref = ref, following
                continue
            if kind == 'text':
                # A single wrong digit occupies too few pixels to affect whole-box correlation.
                ink = np.asarray(ref.convert('L'), dtype=np.int16)
                luma = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
                need(np.max(np.abs(ink-luma)) <= 64, f"{use['id']} glyph differs at frame {frame}")
            scores.append(match(ref, region[:, :, ::-1], use['id'], frame))
    finally:
        cap.release()
        if clip is not None:
            clip.release()
    result = dict(count=len(scores), worstMAE=max(s['mae'] for s in scores),
                  minCorrelation=min(s['correlation'] for s in scores))
    if clip is not None:
        result['offsetCosts'] = registration.finish(use['id'])
        if mask is not None:
            result['visiblePixels'] = cv2.countNonZero(mask)
    return result


def samples(path, channels=1):
    return np.frombuffer(sp.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
        '-map', '0:a:0', '-ac', str(channels), '-ar', '48000', '-f', 'f32le', '-']), dtype='<f4')


def audio(master, source, use, cue):
    start, end, offset = cue['start'], cue['end'], use['offset']
    def channels(path):
        return int(sp.check_output(['ffprobe','-v','error','-select_streams','a:0',
            '-show_entries','stream=channels','-of','csv=p=0',str(path)]))
    count = 2 if channels(master) == channels(source) == 2 else 1
    ref = samples(source,count).reshape(-1,count)[offset:offset+end-start].astype(float)
    actual = samples(master,count).reshape(-1,count)[start:end].astype(float)
    need(len(ref) == len(actual) == end-start and np.max(np.abs(ref)) > .01, 'audio range')
    if count == 1:
        return compare_channel(ref[:,0],actual[:,0],start)
    return dict(left=compare_channel(ref[:,0],actual[:,0],start),
                right=compare_channel(ref[:,1],actual[:,1],start))


def compare_channel(ref,actual,start):
    scores = []
    for i in range(0, len(ref), 9600):
        a, b = ref[i:i+9600], actual[i:i+9600]
        if np.mean(a*a) < 1e-5:
            continue
        score = float(np.sum(a*b) / max(1e-9, np.sqrt(np.sum(a*a)*np.sum(b*b))))
        need(score >= .85 and np.mean(b*b) > 1e-6, f"recording mismatch at sample {start+i}")
        scores.append(score)
    need(scores, 'no audible evidence')
    return dict(activeWindows=len(scores), minCorrelation=round(min(scores), 6))


def compare(master, docs):
    cues = {c['id']: c for c in docs['timeline']['cues']}
    result = {}
    uses = docs['brief']['grounding']
    if any('montage' in u for u in uses) or any(
            a['path'] == 'montage.receipt.json' for a in docs.get('asset-manifest', {}).get('assets', [])):
        from montage import check_master
        result.update(check_master(master, docs))
    for use in uses:
        if use['mode'] == 'creative' or 'montage' in use:
            continue
        src = use['asset']
        need(sha(src) == use['sha256'], 'reference changed')
        if use['kind'] == 'audio':
            scores = audio(master, src, use, cues[use['cue']])
        else:
            scores = visual(master, src, use, docs['brief']['profile']['fps'])
        result[use['id']] = dict(source=use['sha256'], frames=use['frames'], metrics=scores,
                                 evidenceLevel='VERIFIED', verdict='PASS')
    return result


if __name__ == '__main__':
    import sys
    print(json.dumps(acquire(*sys.argv[1:]), indent=2))
