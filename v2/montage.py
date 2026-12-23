"""Frame-addressed local footage -> silent picture.mp4 for studio. No model at render or QA."""
import argparse
from collections import deque
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import time

import cv2
import numpy as np

from contracts import Q, fields, known, local, need, passed, permitted, read, save, sha, tick, transformation

PICTURE = 'picture.mp4'
EDL = 'edl.json'
RECEIPT = 'montage.receipt.json'
ENGINE = 'Montage / EDL'
INPUT = ['-protocol_whitelist', 'file', '-format_whitelist', 'mov,matroska,webm,avi,mpegts,ogg']
FF = ['ffmpeg', '-hide_banner', '-nostdin', '-v', 'error', '-xerror', '-filter_threads', '1']


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def checked(base, name, expected):
    path = local(Path(base), name)
    need(Path(name).as_posix() == name and path.is_file() and
         sha(path) == expected, 'missing or changed footage / asset ' + name)
    return path


def probe(path, *, picture=False):
    """Accept only CFR, square-pixel, non-rotated SDR. Frame zero = first displayed PTS."""
    args = ['ffprobe', '-v', 'error', *INPUT, '-i', str(Path(path).resolve()),
            '-show_streams', '-show_entries', 'packet=pts,stream_index', '-of', 'json']
    data = json.loads(sp.check_output(args))
    videos = [v for v in data['streams'] if v['codec_type'] == 'video']
    need(len(videos) == 1 and not videos[0]['disposition']['attached_pic'], 'one video stream required')
    v = videos[0]
    need(v.get('sample_aspect_ratio', '1:1') in ('1:1', 'N/A') and
         v.get('field_order', 'progressive') in ('progressive', 'unknown') and
         not any(d.get('rotation') for d in v.get('side_data_list', [])), 'normalize SAR, fields or rotation')
    matrix = v.get('color_space', 'unknown')
    need(matrix in ('unknown', 'bt709', 'smpte170m', 'bt470bg', 'gbr') and
         v.get('color_transfer') not in ('smpte2084', 'arib-std-b67') and
         v.get('color_primaries') != 'bt2020', 'convert to SDR before indexing')
    packets = [p for p in data['packets'] if p['stream_index'] == v['index']]
    need(packets and all('pts' in p for p in packets), 'presentation timestamps required')
    pts = sorted(p['pts'] for p in packets)
    tb = Q(v['time_base'])
    # Prefer declared CFR when average is estimated (e.g. Matroska millisecond clock).
    rates = [Q(v[k]) for k in ('avg_frame_rate', 'r_frame_rate') if v.get(k) not in (None, '0/0', '0')]
    rate = next((r for r in rates if r > 0 and all(
        abs((p-pts[0])*float(tb*r)-i) < .1 for i, p in enumerate(pts))), None)
    need(rate and len(set(pts)) == len(pts), 'VFR or discontinuity: normalize CFR with reviewed provenance')
    if picture:
        need(len(data['streams']) == 1 and v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p' and
             pts[0] == 0 and rate == Q(v['avg_frame_rate']) and
             all(p*tb*rate == i for i, p in enumerate(pts)), 'silent H.264 CFR picture required')
    return dict(width=v['width'], height=v['height'], fps=str(rate), frames=len(pts), firstPTS=pts[0],
                timeBase=str(tb), matrix=matrix, range=v.get('color_range', 'unknown'))


def source_meta(meta):
    permitted(meta, 'internal')
    need(meta['kind'] == 'video' and meta['origin'] == 'original' and
         not set(meta) & {'path', 'id', 'visual', 'session-generated'}, 'verified original video required')
    transformation(meta, 'excerpt')
    return meta


def clip_id(sha256, span):
    return digest([sha256, span])[:24]


def interval(pair, limit):
    need(isinstance(pair, list) and len(pair) == 2 and all(type(i) is int for i in pair)
         and 0 <= pair[0] < pair[1] <= limit, 'half-open frame interval')
    return pair


def rectangle(box, width, height):
    need(isinstance(box, list) and len(box) == 4 and all(type(i) is int and i % 2 == 0 for i in box),
         'even pixel rectangle')
    x, y, w, h = box
    need(x >= 0 and y >= 0 and min(w, h) >= 16 and x+w <= width and y+h <= height, 'rectangle outside picture')
    return box


def editable():
    need(not any(Path(f).exists() for f in ('preview.json', 'approval.json', 'master.mp4', 'manifest.json')),
         'edit in a fresh revision')


def plan(library, decisions, *, replace=None, base=None):
    """Resolve reviewed picks once. Rendering and delivery never read the library."""
    editable()
    library = Path(library).resolve()
    corpus = read(library/'corpus.json')
    previous = None
    need(replace is not None or base is None, '--base requires --replace')
    if replace is not None:
        previous = read(base or EDL)
        schedule(previous)
        need(previous['corpus'] == sha(library/'corpus.json'), 'different library, review a new plan')
        need(type(replace) is int and 1 <= replace <= len(previous['shots']), '1-based shot number')
        shots = [{k: v for k, v in s.items() if k not in ('file', 'profile', 'provenance', 'window', 'libraryPath')}
                 for s in previous['shots']]
        shots[replace-1] = decisions
        decisions = dict({k: previous[k] for k in ('width', 'height', 'fps', 'overlay') if k in previous}, shots=shots)
    need(corpus['schema'] == 'footage/1' and decisions['shots'], 'corpus and selected takes required')
    need(not set(decisions) - {'width', 'height', 'fps', 'shots', 'overlay'}, 'unsupported EDL options')
    edl = dict(schema='montage/1', corpus=sha(library/'corpus.json'),
               width=decisions['width'], height=decisions['height'], fps=str(Q(decisions['fps'])), shots=[])
    if 'overlay' in decisions:
        edl['overlay'] = deepcopy(decisions['overlay'])
    for pick in decisions['shots']:
        need(not set(pick) - {'clip', 'src', 'framing', 'crop', 'retime', 'transition', 'traits', 'review'},
             'unsupported shot options')
        key = pick['clip']
        need(key in corpus['clips'], 'unknown clip')
        candidate = corpus['clips'][key]
        rec = corpus['sources'][candidate['file']]
        meta = source_meta(rec['provenance'])
        need(read(local(library, candidate['file']+'.json')) == meta, 'source record changed since ingest')
        src = checked(library, candidate['file'], meta['sha256'])
        dest = 'media/'+meta['sha256']+src.suffix.lower()
        path = local(Path.cwd(), dest)
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            with src.open('rb') as original, path.open('xb') as copy:
                shutil.copyfileobj(original, copy)
        shot = dict(deepcopy(pick), file=dest, profile=rec['profile'], provenance=meta,
                    window=candidate['span'], libraryPath=candidate['file'])
        shot.setdefault('framing', 'fill')
        shot.setdefault('transition', {'kind': 'cut'})
        shot.setdefault('retime', 'native')
        stamp = selection(shot)
        review = shot.get('review')
        need(isinstance(review, dict) and review.get('selection', stamp) == stamp,
             'review already bound to another selection, inspect this shot again')
        review['selection'] = stamp
        edl['shots'].append(shot)
    pieces = schedule(edl)
    validate_files(edl, pieces)
    if previous is not None:
        need(all(a == b for i, (a, b) in enumerate(zip(previous['shots'], edl['shots'], strict=True), 1) if i != replace),
             'unrelated shot changed')
    save(EDL, edl)
    return edl


def selection(shot):
    return digest({k: v for k, v in shot.items() if k != 'review'})


def geometry(edl, shot):
    """Crop in source coordinates, then center-fill or contain. Return occupied output pixels."""
    w, h = edl['width'], edl['height']
    sw, sh = shot['profile']['width'], shot['profile']['height']
    x, y, cw, ch = rectangle(shot.get('crop', [0, 0, sw, sh]), sw, sh)
    need(shot['framing'] in ('fill', 'fit'), 'framing')
    box = [0, 0, w, h]
    if shot['framing'] == 'fill':
        a, b = min(cw, ch*w//h), min(ch, cw*h//w)
        x += ((cw-a)//4)*2
        y += ((ch-b)//4)*2
        cw, ch = a//2*2, b//2*2
    else:
        a, b = min(w, h*cw//ch), min(h, w*ch//cw)
        a, b = a//2*2, b//2*2
        # Align the occupied image to the 4:2:0 chroma grid as well as the source crop.
        box = [(w-a)//4*2, (h-b)//4*2, a, b]
    need(min(cw, ch, box[2], box[3]) >= 16, 'tiny reference area')
    return [x, y, cw, ch], box


def schedule(edl):
    """Split overlaps into independent pieces. Both parents remain mandatory during a fade."""
    need(edl['schema'] == 'montage/1' and edl['shots'] and Q(edl['fps']) > 0 and
         all(type(edl[k]) is int and edl[k] >= 16 and edl[k] % 2 == 0 for k in ('width', 'height')),
         'montage profile')
    if 'overlay' in edl:
        plate = edl['overlay']
        fields(plate, 'file sha256 box provenance')
        need(known(plate.get('reason')), 'describe overlay')
        rectangle(plate['box'], edl['width'], edl['height'])
    pieces = []
    start = 0
    for i, shot in enumerate(edl['shots']):
        meta = source_meta(shot['provenance'])
        review = shot['review']
        need(known(shot['traits']) and passed(review) and known(review.get('finding')) and
             review.get('selection') == selection(shot), 'review candidate and selected range again')
        info = shot['profile']
        left, right = interval(shot['window'], info['frames'])
        a, b = interval(shot['src'], right)
        need(left <= a and clip_id(meta['sha256'], shot['window']) == shot['clip'], 'clip identity or window')
        geometry(edl, shot)
        rate = Q(info['fps'])
        ratio = Q(edl['fps'])/rate
        need(shot['retime'] == ('native' if ratio == 1 else 'nearest'), 'explicit FPS conversion required')
        length = tick(Q(b-a, 1)/rate, edl['fps'])
        transition = shot['transition']
        fade = transition.get('frames', 0)
        need(type(fade) is int and (transition == {'kind': 'cut'} or
             (i and fade > 0 and transition == dict(kind='crossfade', frames=fade))), 'cut or incoming crossfade')
        need(length > fade, 'no opaque footage after transition')
        if fade:
            prev = pieces[-1]
            need(prev['frames'][1]-prev['frames'][0] > fade, 'overlapping transitions')
            prev['frames'][1] -= fade
            k, offset = prev['tracks'][0]
            pieces.append(dict(frames=[start-fade, start],
                               tracks=[[k, offset+start-fade-prev['frames'][0]], [i, 0]]))
        end = start+length-fade
        pieces.append(dict(frames=[start, end], tracks=[[i, fade]]))
        start = end
    uses(edl, pieces)  # Validate masked area against the actual occupied reference.
    return pieces


def frame_at(edl, shot, j):
    """Nearest sample at the output frame centre. Exact rational time, ties to later frame."""
    a, b = shot['src']
    return min(b-1, a+int(Q(2*j+1, 2)*Q(shot['profile']['fps'])/Q(edl['fps'])))


def uses(edl, pieces):
    from contracts import exclusions
    result = []
    for i, part in enumerate(pieces, 1):
        for j, (k, offset) in enumerate(part['tracks'], 1):
            shot = edl['shots'][k]
            meta = shot['provenance']
            box = geometry(edl, shot)[1]
            use = dict(id=f'footage-{i}-{j}', shot=f's{i}', montage=EDL, asset=shot['file'],
                       mode='supplied' if meta['channel'] == 'user' else 'authentic',
                       operation='excerpt', frames=part['frames'], box=box, traits=shot['traits'],
                       offset=frame_at(edl, shot, offset),
                       **{k: meta[k] for k in ('sha256', 'entity', 'edition', 'kind')})
            if 'overlay' in edl:
                x, y, w, h = box
                a, b, c, d = edl['overlay']['box']
                x0, y0 = max(a, x), max(b, y)
                x1, y1 = min(a+c, x+w), min(b+d, y+h)
                if x0 < x1 and y0 < y1:
                    use['exclude'] = [[x0, y0, x1-x0, y1-y0]]
                    exclusions(use)
            result.append(use)
    return result


def validate_files(edl, pieces):
    files = {}
    profiles = {}
    for shot in edl['shots']:
        name, meta = shot['file'], shot['provenance']
        if name not in files:
            source = checked('.', name, meta['sha256'])
            profiles[name] = probe(source)
            files[name] = meta
        need(meta == files[name] and profiles[name] == shot['profile'], 'source identity or timing changed')
    if 'overlay' in edl:
        plate = edl['overlay']
        name, meta = plate['file'], plate['provenance']
        permitted(meta, 'internal')
        need(name not in files and meta['kind'] == 'video' and meta['origin'] in ('generated', 'authored') and
             meta['sha256'] == plate['sha256'], 'title plate provenance')
        profile = probe(checked('.', name, meta['sha256']), picture=True)
        w, h = plate['box'][2:]
        need([profile['width'], profile['height']] == [w, 2*h] and
             profile['frames'] == pieces[-1]['frames'][1], 'stacked RGB/matte dimensions or frame count')
        need(Q(profile['fps']) == Q(edl['fps']) or plate.get('sync') == 'ordinal', 'plate frame mapping')
        files[name] = meta
    return files


def scale(info, width, height):
    matrix = info['matrix']
    if matrix == 'unknown':
        matrix = 'bt709' if info['height'] >= 720 else 'smpte170m'
    mode = 'bt709' if matrix == 'bt709' else 'bt601'
    level = 'full' if info['range'] == 'pc' else 'limited'
    return f'scale={width}:{height}:flags=lanczos:in_color_matrix={mode}:in_range={level},format=bgr24'


@contextmanager
def decode(path, info, first, stop, transform=None, *, sequential=False):
    """Seek with preroll, trim by timestamps. Acceptance decodes by ordinal from zero instead."""
    need(0 <= first < stop <= info['frames'], 'decode interval')
    rate = Q(info['fps'])
    args = [*FF, '-threads', '3', *INPUT]
    if sequential:
        filters = [f'trim=start_frame={first}:end_frame={stop}']
    else:
        seek = max(0., float(first/rate)-.75)
        # Threshold lies strictly between samples even with container timebase rounding.
        threshold = info['firstPTS']+round((first-Q(1, 2))/rate/Q(info['timeBase']))
        args.extend(['-copyts', '-ss', f'{seek:.8f}'])
        filters = [f'trim=start_pts={threshold}']
    w, h = info['width'], info['height']
    if transform:
        (x, y, cw, ch), (_, _, w, h) = transform
        filters.append(f'crop={cw}:{ch}:{x}:{y}')
    filters += ['setpts=PTS-STARTPTS', scale(info, w, h)]
    args.extend(['-i', str(Path(path).resolve()), '-map', '0:v:0', '-an', '-vf', ','.join(filters),
                 '-frames:v', str(stop-first), '-fps_mode', 'passthrough', '-f', 'rawvideo', 'pipe:1'])
    size = w*h*3
    with sp.Popen(args, stdout=sp.PIPE) as proc:
        def take():
            buf = proc.stdout.read(size)
            need(len(buf) == size, f'short read {path}')
            return np.frombuffer(buf, np.uint8).reshape(h, w, 3)
        try:
            yield take
            need(not proc.stdout.read(1) and proc.wait() == 0, 'decode count')
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.kill()


def track(stack, edl, shot, offset, length, verify):
    info = shot['profile']
    first = frame_at(edl, shot, offset)
    end = frame_at(edl, shot, offset+length-1)+1
    start = max(0, first-int(verify))
    stop = min(info['frames'], end+int(verify))
    transform = geometry(edl, shot)
    x, y, w, h = transform[1]
    take = stack.enter_context(decode(shot['file'], info, start, stop, transform, sequential=verify))

    def sequence():
        pos = start
        window = deque(maxlen=3)
        for j in range(offset, offset+length):
            index = frame_at(edl, shot, j)
            while pos < min(stop, index+1+int(verify)):
                image = take()
                if w != edl['width'] or h != edl['height']:
                    image = cv2.copyMakeBorder(image, y, edl['height']-y-h, x, edl['width']-x-w,
                                               cv2.BORDER_CONSTANT, value=0)
                window.append((pos, image))
                pos += 1
            frames = dict(window)
            yield frames.get(index-1), frames[index], frames.get(index+1)
    return sequence()


def composite(base, plate, box):
    x, y, w, h = box
    rgb, matte = np.split(plate, 2)
    alpha = cv2.cvtColor(matte, cv2.COLOR_BGR2GRAY).astype(np.float32)[:, :, None]/255
    result = base.copy()
    roi = result[y:y+h, x:x+w]
    roi[:] = np.rint(alpha*rgb+(1-alpha)*roi).astype(np.uint8)
    return result


def frames(edl, part, *, verify=False):
    """Stream at most three neighboring frames per layer, independent of clip length."""
    a, b = part['frames']
    with ExitStack() as stack:
        tracks = [track(stack, edl, edl['shots'][k], offset, b-a, verify) for k, offset in part['tracks']]
        plate = edl.get('overlay')
        if plate:
            info = probe(plate['file'], picture=True)
            title = stack.enter_context(decode(plate['file'], info, a, b, sequential=verify))
        for f in range(a, b):
            parents = [next(t) for t in tracks]
            image = parents[0][1]
            if len(parents) == 2:
                alpha = (f-a+1)/(b-a+1)
                image = cv2.addWeighted(image, 1-alpha, parents[1][1], alpha, 0)
            result = composite(image, title(), plate['box']) if plate else image
            yield result, image, parents


def recipe(edl, part, version):
    tracks = []
    for i, offset in part['tracks']:
        shot = edl['shots'][i]
        tracks.append(dict(source=shot['provenance']['sha256'], src=shot['src'], offset=offset,
                           profile=shot['profile'], geometry=geometry(edl, shot), retime=shot['retime']))
    a, b = part['frames']
    key = dict(version=version, tracks=tracks, length=b-a, fps=edl['fps'], width=edl['width'], height=edl['height'])
    if 'overlay' in edl:
        plate = edl['overlay']
        key['overlay'] = dict(sha256=plate['sha256'], box=plate['box'], start=a)
    return digest(key)


def encode(edl, part, target):
    rate = edl['fps']
    args = [*FF, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f"{edl['width']}x{edl['height']}",
            '-r', rate, '-i', 'pipe:0', '-an', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
            '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
            '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-threads', '3', '-g', '60', '-bf', '0',
            '-video_track_timescale', str(Q(rate).numerator), '-n', str(target)]
    reference = hashlib.sha256()
    with sp.Popen(args, stdin=sp.PIPE) as proc:
        try:
            for image, _, _ in frames(edl, part):
                reference.update(image)
                proc.stdin.write(image)
            proc.stdin.close()
            need(proc.wait() == 0, 'segment encode')
        finally:
            if proc.poll() is None:
                proc.kill()
    return reference.hexdigest()


def join(edl, parts, folder, target):
    lines = ['ffconcat version 1.0']
    for row in parts:
        a, b = row['frames']
        lines += ["file '"+row['key']+".mp4'", f"duration {float((b-a)/Q(edl['fps'])):.9f}"]
    with tempfile.TemporaryDirectory(dir=folder) as stage:
        # Use only hash-named pieces and safe relative paths, including when the project path has spaces.
        listing = folder/(Path(stage).name+'.ffconcat')
        try:
            listing.write_text('\n'.join(lines)+'\n', 'ascii')
            sp.run([*FF, '-protocol_whitelist', 'file', '-f', 'concat', '-safe', '1', '-i', str(listing),
                    '-map', '0:v:0', '-an', '-c:v', 'copy', '-video_track_timescale', str(Q(edl['fps']).numerator),
                    '-movflags', '+faststart', '-n', str(target)], check=True)
        finally:
            listing.unlink(missing_ok=True)
    info = probe(target, picture=True)
    need([info[k] for k in ('width', 'height', 'fps', 'frames')] ==
         [edl['width'], edl['height'], edl['fps'], parts[-1]['frames'][1]], 'assembled profile')


def cache_record(folder, key):
    """A partial or malformed cache entry is a miss. Source errors still stop the render."""
    video, side = folder/(key+'.mp4'), folder/(key+'.json')
    if not video.is_file() or not side.is_file():
        return None
    try:
        entry = read(side)
    except (ValueError, OSError):
        return None
    if (isinstance(entry, dict) and set(entry) == {'key', 'sha256', 'reference'} and
            entry['key'] == key and isinstance(entry['reference'], str) and
            re.fullmatch('[0-9a-f]{64}', entry['reference']) and sha(video) == entry['sha256']):
        return entry
    return None


def render(cache=Path('.segments')):
    editable()
    started = time.monotonic()
    edl_sha = sha(EDL)
    edl = read(EDL)
    pieces = schedule(edl)
    validate_files(edl, pieces)
    folder = Path(cache).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    version = dict(module=sha(__file__), opencv=cv2.__version__, numpy=np.__version__,
                   ffmpeg=sp.check_output(['ffmpeg', '-version']).decode().splitlines()[0])
    parts = []
    for part in pieces:
        start = time.monotonic()
        key = recipe(edl, part, version)
        path, side = folder/(key+'.mp4'), folder/(key+'.json')
        cached = cache_record(folder, key)
        hit = cached is not None
        if not hit:
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                video = Path(temp)/'new.mp4'
                raw = encode(edl, part, video)
                cached = dict(key=key, sha256=sha(video), reference=raw)
                save(Path(temp)/'new.json', cached)
                video.replace(path)
                (Path(temp)/'new.json').replace(side)
        parts.append(dict(part, **cached, hit=hit, elapsed=round(time.monotonic()-start, 4)))
    with tempfile.TemporaryDirectory(dir='.') as temp:
        video = Path(temp)/PICTURE
        join(edl, parts, folder, video)
        need(sha(EDL) == edl_sha, 'EDL changed while assembling')
        record = dict(edl=edl_sha, sha256=sha(video), version=version, parts=parts,
                      at=datetime.now(timezone.utc).isoformat(), elapsed=round(time.monotonic()-started, 4))
        save(Path(temp)/RECEIPT, record)
        video.replace(PICTURE)
        (Path(temp)/RECEIPT).replace(RECEIPT)
    return record


def bound():
    edl, record = read(EDL), read(RECEIPT)
    need(record['edl'] == sha(EDL) and record['sha256'] == sha(PICTURE), 'stale EDL or picture')
    pieces = schedule(edl)
    files = validate_files(edl, pieces)
    need(len(record['parts']) == len(pieces), 'assembly span count')
    for part, row in zip(pieces, record['parts'], strict=True):
        need(all(row[k] == part[k] for k in part) and row['key'] == recipe(edl, part, record['version']),
             'assembly span changed')
    return edl, record, pieces, files


def bind(plan):
    """Add the EDL to an author plan before sound.score. Never synthesize source clearance."""
    p = deepcopy(plan)
    need(not set(p) & {'picture', 'engine', 'engines'} and not p.get('shotAssets'), 'conflicting picture route')
    edl, record, pieces, files = bound()
    cuts = [0]+[part['frames'][1] for part in pieces]
    for key, value in dict(width=edl['width'], height=edl['height'], fps=edl['fps'],
                           seconds=str(Q(cuts[-1])/Q(edl['fps'])), cuts=cuts).items():
        need(key not in p or p[key] == value, 'conflicting montage '+key)
        p[key] = value
    p.update(picture=PICTURE, engine=ENGINE, shotAssets={})
    sources = p.setdefault('rights', {})
    visual = p.setdefault('visual', [])
    for name in [PICTURE, EDL, RECEIPT]:
        files[name] = dict(kind='video' if name == PICTURE else 'support', entity=name, edition=record['edl'][:16],
                           publisher=ENGINE, channel='local', acquiredAt=record['at'], sha256=sha(name),
                           source='Local assembly / reviewed selections in edl.json', origin='generated',
                           license='UNKNOWN', scope=['internal'], evidenceLevel='VERIFIED', verdict='PASS')
    files[PICTURE]['parents'] = [dict(path=name, sha256=meta['sha256']) for name, meta in files.items()
                                 if name != PICTURE and meta['kind'] == 'video']
    for name, meta in files.items():
        need(name not in sources or sources[name] == meta, 'conflicting provenance '+name)
        sources[name] = meta
        if name not in visual:
            visual.append(name)
    refs = uses(edl, pieces)
    p.setdefault('required', []).extend(u['id'] for u in refs)
    p.setdefault('grounding', []).extend(refs)
    originals = {s['file'] for s in edl['shots']}
    for i in range(1, len(pieces)+1):
        sid = f's{i}'
        selected = {u['asset'] for u in refs if u['shot'] == sid}
        p['shotAssets'][sid] = [f for f in visual+p.get('additional', []) if f not in originals or f in selected]
    p.setdefault('attempts', []).append(dict(
        kind=ENGINE, version=record['version']['ffmpeg'], at=record['at'], environment='CPU / local',
        evidenceLevel='VERIFIED', verdict='PASS', scope='internal', reason='Reviewed footage in edl.json',
        sample=PICTURE, calls=1, elapsed=record['elapsed'], resources=dict(pieces=len(pieces)),
        quota='offline', sha256=record['sha256'], shots=list(p['shotAssets'])))
    return p


def region(image, box):
    if image is None:
        return None
    x, y, w, h = box
    return image[y:y+h, x:x+w]


def check_master(master, docs):
    """Replay source frames by ordinal, ignoring cache and the assembler's seek path."""
    import grounding as g
    edl, record, pieces, files = bound()
    brief = docs['brief']
    refs = uses(edl, pieces)
    need(refs == [u for u in brief['grounding'] if 'montage' in u], 'EDL grounding changed')
    assets = {a['path']: a for a in docs['asset-manifest']['assets']}
    need(all(name in assets and assets[name]['sha256'] == sha(name) for name in (EDL, PICTURE, RECEIPT)),
         'missing assembly evidence')
    for path, meta in files.items():
        need(path in assets and all(assets[path].get(k) == v for k, v in meta.items()
                                    if k != 'license' or known(v)), 'EDL provenance changed')
    info = probe(master)
    n = pieces[-1]['frames'][1]
    need(info['frames'] == n and info['firstPTS'] == 0 and
         all(info[k] == edl[k] == brief['profile'][k] for k in ('width', 'height', 'fps')), 'master timing')
    result = {}
    with decode(master, info, 0, n, sequential=True) as take:
        for i, (part, row) in enumerate(zip(pieces, record['parts'], strict=True), 1):
            parents = [u for u in refs if u['shot'] == f's{i}']
            masks = [g.visible(u) for u in parents]
            registration = g.Registration(masks[0]) if len(parents) == 1 else None
            scores = [[] for u in parents]
            reference = hashlib.sha256()
            composed = []
            for frame, (paint, clean, layers) in enumerate(frames(edl, part, verify=True), part['frames'][0]):
                reference.update(paint)
                actual = take()
                if 'overlay' in edl:
                    composed.append(g.match(paint, actual, 'composite', frame))
                for j, u in enumerate(parents):
                    box = u['box']
                    shown = region(actual, box)
                    scores[j].append(g.match(region(clean, box), shown, u['id'], frame, masks[j]))
                    if registration:
                        registration.add(shown, *(region(im, box) for im in layers[j]))
            need(reference.hexdigest() == row['reference'], 'ordinal replay differs from rendered input')
            for j, u in enumerate(parents):
                group = scores[j]
                mask = masks[j]
                metrics = dict(count=len(group), worstMAE=max(s['mae'] for s in group),
                               minCorrelation=min(s['correlation'] for s in group),
                               visiblePixels=cv2.countNonZero(mask) if mask is not None else u['box'][2]*u['box'][3],
                               reference=row['reference'], replay='ordinal')
                if registration:
                    metrics['offsetCosts'] = registration.finish(u['id'])
                else:
                    metrics['blend'] = 'linear two-parent replay'
                if composed:
                    metrics['compositeWorstMAE'] = max(s['mae'] for s in composed)
                result[u['id']] = dict(source=u['sha256'], frames=u['frames'], metrics=metrics,
                                       evidenceLevel='VERIFIED', verdict='PASS')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    author = actions.add_parser('plan')
    author.add_argument('library', type=Path)
    author.add_argument('decisions', type=Path)
    author.add_argument('--replace', type=int, help='1-based source shot. Supply a single reviewed pick.')
    author.add_argument('--base', type=Path, help='previous edl.json in a separate revision')
    assemble = actions.add_parser('render')
    assemble.add_argument('--cache', type=Path, default=Path('.segments'))
    args = parser.parse_args()
    if args.action == 'plan':
        edl = plan(args.library, read(args.decisions), replace=args.replace, base=args.base)
        print(EDL, len(edl['shots']), 'shots', schedule(edl)[-1]['frames'][1], 'frames')
    else:
        record = render(args.cache)
        print(PICTURE, record['sha256'], record['elapsed'], 's', sum(p['hit'] for p in record['parts']),
              '/', len(record['parts']), 'cache hits')


if __name__ == '__main__':
    main()
