"""Make an offline editorial pack from one sealed studio delivery. Never upload."""

import argparse
import contextlib
import json
import math
import re
import shutil
import subprocess as sp
import tempfile
import unicodedata
from fractions import Fraction as Q
from pathlib import Path

import audio_preview
import cv2
import dialogue
import montage
import numpy as np
import publish_art as art
import publish_kinetic as kinetic
import reference_guard as guard
import sound
import studio
from contracts import known, local, need, passed, read, save, sha, tick
from PIL import Image

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent / 'runs'
RATE = sound.S
HOLD = 'HOLD_BEFORE_PUBLIC_UPLOAD'
FF = ['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-protocol_whitelist', 'file,pipe']


def approved(folder, expected=None):
    """Check the seal before any rendering. Run trusted, current studio code, never package scripts."""
    folder = Path(folder).resolve(strict=True)
    path = folder / 'manifest.json'
    need(
        path.is_file()
        and not path.is_symlink()
        and not any(
            p.name.endswith('.pending') or p.name.startswith('.delivery-') for p in (folder, *folder.parents)
        ),
        'a delivered manifest.json is required',
    )
    seal = sha(path)
    need(expected is None or seal == expected, 'manifest digest')
    m = read(path)
    need(
        isinstance(m, dict)
        and isinstance(m.get('files'), dict)
        and m.get('status') == 'DELIVERED'
        and m.get('scope') == 'internal'
        and m.get('publication') == 'NOT_ASSESSED'
        and m.get('restore') == 'restore.md',
        'delivery status',
    )
    for p in folder.rglob('*'):
        need(not p.is_symlink() and p.resolve() == p.absolute(), 'redirected package path')
    need(
        (folder / 'master.mp4').is_file()
        and sha(folder / 'master.mp4') == m.get('master') == m['files'].get('master.mp4'),
        'master digest',
    )
    for name in ('approval.json', 'technical.json'):
        need((folder / name).is_file(), 'missing gate evidence: ' + name)
        review = read(folder / name)
        need(
            passed(review)
            and review.get('master') == m['master']
            and sha(folder / name) == m['files'].get(name),
            'not approved: ' + name,
        )
    need(read(folder / 'brief.json')['schemaVersion'] == 2, 'requires V0.2.1')
    old = studio.root, studio.here
    try:
        with contextlib.chdir(folder):
            studio.root, studio.here = folder, HERE
            studio.match_tools()
            need(studio.verify(folder) == m, 'manifest changed')
            identity = studio.gate()
    finally:
        studio.root, studio.here = old
    need(
        m
        == dict(
            **identity,
            files=m['files'],
            scope='internal',
            publication='NOT_ASSESSED',
            restore='restore.md',
            status='DELIVERED',
        )
        and sha(path) == seal,
        'manifest identity',
    )
    return m, seal


def clean(value, field='copy'):
    need(known(value), field)
    value = unicodedata.normalize('NFC', value.strip())
    need(
        not re.search(r'\bmust\s+watch\b|\{\{|\}\}|<[^>]+>|[\x00-\x09\x0b-\x1f]', value, re.IGNORECASE),
        'placeholder or markup in ' + field,
    )
    portable(value)
    return value


def portable(text):
    # Public HTTPS citations are allowed. Do not export workstation paths, URI credentials or tokens.
    need(
        not re.search(
            r'(?i)[a-z]:[/\\](?!/)|\bfile:|\\|(?:^|[\s"(<\x27=\x60])(?:/(?=\S)|\.\./|~/)|'
            r'https?://[^/\s]*@|(?:[?&])(?:token|sig|api_key|signature|password|x-amz-[^=]+)=',
            text,
        ),
        'non-portable or private copy',
    )
    return text


def hashtag(value, *, ascii_only=False):
    text = clean(value, 'hashtag')
    if ascii_only:
        text = unicodedata.normalize('NFD', text.translate(str.maketrans('Đđ', 'Dd')))
        text = ''.join(c for c in text if not unicodedata.combining(c))
    words = re.findall(r'[^\W_]+', text)
    need(words, 'empty hashtag')
    tag = ''.join(w[:1].upper() + w[1:] for w in words)
    need(not ascii_only or tag.isascii(), 'unsupported transliteration')
    return '#' + tag


def clock(ms, sep='.'):
    return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{sep}{ms % 1000:03}'


def chapters(timeline, fps, titles, edl=None):
    shots = sorted((r for r in timeline['shots'] if r['track'] == timeline['primary']), key=lambda r: r['in'])
    need(set(titles) <= {s['id'] for s in shots}, 'unknown chapter')
    parts = montage.schedule(edl) if edl else None
    if parts:
        need(
            Q(edl['fps']) == fps and [p['frames'] for p in parts] == [[s['in'], s['out']] for s in shots],
            'EDL and timeline disagree',
        )
    lines = {c['id']: dialogue.caption_text(c) for c in timeline['cues'] if 'text' in c}
    result = []
    for i, shot in enumerate(shots):
        first, last = shot['in'], shot['out']
        default = next((lines[k] for k in shot['cues'] if k in lines), f'Cảnh {i + 1}')
        label = clean(titles.get(shot['id'], default), 'chapter')
        row = {
            'shot': shot['id'],
            'title': label,
            'frames': [first, last],
            'start': str(first / fps),
            'end': str(last / fps),
            'timestamp': clock(tick(first / fps, 1000)),
        }
        if parts:
            row['clips'] = [edl['shots'][k]['clip'] for k, _ in parts[i]['tracks']]
            row['transition'] = 'crossfade' if len(row['clips']) == 2 else 'cut'
        result.append(row)
    return result


def options(plan, source, chapters_, cues):
    """Prefer explicit editorial copy. Otherwise extract original Vietnamese phrases, never invent facts."""
    values = plan.get('copy')
    if values is None:
        board = (source / 'storyboard.md').read_text('utf-8-sig')
        heading = next((s[2:].strip() for s in board.splitlines() if s.startswith('# ')), '')
        heading = re.sub(r'\s*[·|–-]?\s*[Rr]\d+\s*$', '', heading).strip()
        phrases = [dialogue.caption_text(c) for c in cues if 'text' in c]
        need(read(source / 'brief.json')['language'].lower().startswith('vi'), 'supply Vietnamese copy')
        if not phrases:
            phrases = [r['title'] for r in chapters_ if not re.fullmatch(r'Cảnh \d+', r['title'])]
        # An English production slug is not a Vietnamese headline. Prefer the approved speech in that case.
        candidates = [heading] if not heading.isascii() else []
        keys = list(dict.fromkeys(h for h in [*candidates, *phrases] if h and len(h) <= 100))
        need(len(keys) >= 2 and phrases, 'supply two Vietnamese title and description options')
        values = [{'title': label} for label in keys[:2]]
        for i, row in enumerate(values):
            body = [p for p in phrases if p != row['title']]
            row['description'] = ' '.join(body[: 3 if i == 0 else 2]) or candidates[0]
    need(isinstance(values, list) and 2 <= len(values) <= 3, 'two or three copy options')
    out = []
    for item in values:
        need(set(item) == {'title', 'description'}, 'title and description only')
        title = clean(item['title'], 'title')
        need('\n' not in title and len(title) <= 100, 'shorten title')
        out.append({'title': title, 'description': clean(item['description'], 'description')})
    need(len({t['title'].casefold() for t in out}) == len(out), 'duplicate title')
    return out


def attribution(manifest, assets):
    credits, checks = [], []
    if manifest.get('publication') != 'VERIFIED' or assets.get('publication') != 'VERIFIED':
        checks.append('Chủ kênh cần xác nhận phạm vi công bố của bản ngang, các đoạn trích và ảnh bìa.')
    for item in assets['assets']:
        row = {
            k: item[k]
            for k in (
                'id',
                'entity',
                'kind',
                'publisher',
                'source',
                'sha256',
                'credit',
                'edition',
                'license',
                'scope',
                'rightsEvidence',
                'expires',
                'channel',
                'origin',
                'locatorId',
            )
            if k in item
        }
        if not known(row.get('license')):
            row['license'] = 'UNKNOWN'
        # Keep local source identities traceable by item id and content hash, never by private paths.
        for key in ('source', 'rightsEvidence', 'locatorId'):
            if isinstance(row.get(key), str):
                try:
                    portable(row[key])
                except ValueError:
                    row[key] = 'Xem hồ sơ nội bộ của tài sản ' + row['id']
                    row.setdefault('internalOnly', []).append(key)
        credits.append(row)
    unknown = [r['id'] for r in credits if r['license'] == 'UNKNOWN']
    if any(row.get('internalOnly') for row in credits):
        checks.append('Tra hồ sơ nguồn nội bộ theo mã và SHA-256 cho các mốc dẫn riêng tư đã lược bỏ.')
    if unknown:
        checks.append('Xác minh giấy phép và phạm vi dùng công khai cho từng tài sản chưa rõ quyền.')
    if manifest['scope'] == 'internal':
        checks.append(
            'Đối chiếu cách ghi công, quyền cắt khung hình và quyền sử dụng âm thanh trên từng kênh.'
        )
    return {
        'status': HOLD if checks else 'MANUAL_REVIEW',
        'publication': manifest['publication'],
        'scope': manifest['scope'],
        'confirm': checks,
        'unknown': unknown,
        'credits': credits,
    }


def window(spec, profile):
    fps = Q(profile['fps'])
    seconds = Q(profile['seconds'])
    start, end = (Q(str(spec.get(k, default))) for k, default in [('start', 0), ('end', seconds)])
    need(0 <= start < end <= seconds, 'highlight bounds')
    lo, hi = tick(start, fps), tick(end, fps)
    need(hi > lo, 'empty frame range')
    a = tick(lo / fps, RATE)
    b = min(tick(hi / fps, RATE), tick(seconds, RATE))
    need(b > a, 'empty audio range')
    # A valid studio master can end between frame boundaries. Pad only that final fraction of a frame.
    pad = tick(hi / fps, RATE) - b
    return {
        'requested': [str(start), str(end)],
        'frames': [lo, hi],
        'samples': [a, b],
        'tailPadSamples': pad,
        'fps': str(fps),
        'start': str(lo / fps),
        'end': str(hi / fps),
    }


def speech_bounds(wave, start, end):
    """Drop quiet edges in a verified speech stem only. Never use a music bed as VAD."""
    if wave is None:
        return start, end
    pcm = wave[start:end]
    if pcm.ndim == 2:
        pcm = np.max(np.abs(pcm), axis=1)
    hop = RATE // 100
    blocks = np.pad(pcm, (0, (-len(pcm)) % hop)).reshape(-1, hop)
    power = np.mean(np.square(blocks), axis=1)
    threshold = min(0.01**2, power.max() * 0.01)
    active = np.flatnonzero(power >= threshold)
    need(power.max() > 1e-9 and len(active), 'silent dialogue cue')
    lo, hi = int(active[0]) * hop, (int(active[-1]) + 1) * hop
    audible = np.flatnonzero(np.square(pcm[lo:hi]) >= threshold)
    return start + lo + int(audible[0]), start + lo + int(audible[-1]) + 1


def captions(cues, span, speech=None):
    """Intersect in integer samples, then quantize both SRT and complete display frames inward."""
    a, b = span['samples']
    fps = Q(span['fps'])
    need(all(c['rate'] == RATE for c in cues if 'text' in c), 'caption sample rate')
    rows = []
    for block in dialogue.blocks(cues):
        lo, hi = block['start'], block['end']
        if hi <= a or lo >= b:
            continue
        lo, hi = speech_bounds(speech, lo, hi)
        first, last = max(lo, a) - a, min(hi, b) - a
        start = (first + 47) // 48
        end = last // 48
        begin, stop = math.ceil(start * fps / 1000), math.floor(end * fps / 1000)
        if begin >= stop:
            continue
        rows.append(
            {
                'text': block['text'],
                'samples': [first, last],
                'ms': [start, end],
                'frames': [begin, stop],
                'clipped': lo < a or hi > b,
            }
        )
    return rows


def srt(rows):
    return (
        '\n\n'.join(
            f'{i}\n{clock(a, ",")} --> {clock(b, ",")}\n{row["text"]}'
            for i, row in enumerate(rows, 1)
            for a, b in [row['ms']]
        )
        + '\n'
    )


def framing(mode, focus, w, h):
    if mode == 'blur':
        # The foreground never loses a pixel of field of view. Blur only the small background.
        return (
            f'[v]split[front][back];[back]scale=-2:320,crop=180:320,gblur=sigma=13,'
            f'eq=brightness=-0.16:saturation=1.16,scale={w}:{h}[plate];'
            f'[front]scale={w}:-2:flags=lanczos[fit];[plate][fit]overlay=0:(H-h)/2:shortest=1[view]'
        )
    need(mode == 'crop' and 0 <= focus <= 1, 'crop focusX must be in [0,1]')
    x = f'2*floor(clip(iw*{focus:.8f}-ow/2,0,iw-ow)/2)'
    return f"[v]scale=-2:{h}:flags=lanczos,crop={w}:{h}:'{x}':0[view]"


def layers(count, rows, size, headline, font):
    """Stream one timestamped PNG per video frame. Cache only the blank and current cue."""
    empty = art.overlay(size, font, '', headline)
    cursor = 0
    for row in rows:
        first, last = row['frames']
        need(cursor <= first < last <= count, 'caption outside shot')
        for _ in range(first - cursor):
            yield empty
        tile = art.overlay(size, font, row['text'], headline)
        for _ in range(last - first):
            yield tile
        cursor = last
    for _ in range(count - cursor):
        yield empty


def loudness(path, trim=''):
    res = sp.run(
        [
            'ffmpeg',
            '-nostdin',
            '-hide_banner',
            '-nostats',
            '-protocol_whitelist',
            'file,pipe',
            '-i',
            path,
            '-vn',
            '-af',
            trim + 'loudnorm=print_format=json',
            '-f',
            'null',
            '-',
        ],
        check=True,
        stderr=sp.PIPE,
    )
    text = res.stderr.decode('utf8', 'replace')
    info = json.loads(text[text.rfind('{') : text.rfind('}') + 1])
    levels = float(info['input_i']), float(info['input_tp'])
    need(all(map(math.isfinite, levels)), 'silent or too short to measure LUFS')
    return levels


def audio_trim(span):
    a, b = span['samples']
    return f'atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS,'


def gain_for(source, span, config):
    lufs, tp = loudness(source, audio_trim(span))
    low, high = config['lufs']
    # A linear gain preserves timing and the original balance. No compression to rescue bad cuts.
    target = max(low + 0.5, min(high - 0.5, lufs))
    change = min(target - lufs, config['truePeakMax'] - 0.8 - tp)
    need(low <= lufs + change <= high, 'choose a better audio segment or remaster upstream')
    return round(change, 3)


def encode(source, dest, span, size, mode, focus, rows, headline, font, gain, *, ass_path=None):
    w, h = size
    lo, hi = span['frames']
    graph = (
        f'[0:v]trim=start_frame={lo}:end_frame={hi},setpts=PTS-STARTPTS[v];'
        + framing(mode, focus, w, h)
        + ';[view][1:v]overlay=0:0:shortest=1,setsar=1,format=yuv420p'
        + (',' + kinetic.burn_filter(span['fps']) if ass_path else '')
        + '[out]'
    )
    audio = audio_trim(span) + f'volume={gain}dB'
    if span['tailPadSamples']:
        audio += f',apad=pad_len={span["tailPadSamples"]}'
    cmd = [
        *FF,
        '-i',
        source,
        '-f',
        'image2pipe',
        '-framerate',
        span['fps'],
        '-c:v',
        'png',
        '-i',
        'pipe:0',
        '-filter_complex_threads',
        '2',
        '-filter_complex',
        graph,
        '-map',
        '[out]',
        '-map',
        '0:a:0',
        '-af',
        audio,
        '-ar',
        '48000',
        '-c:a',
        'aac',
        '-b:a',
        '256k',
        '-c:v',
        'libx264',
        '-pix_fmt',
        'yuv420p',
        '-crf',
        '16',
        '-preset',
        'veryfast',
        '-threads',
        '4',
        '-fps_mode',
        'passthrough',
        '-map_metadata',
        '-1',
        '-map_chapters',
        '-1',
        '-movflags',
        '+faststart',
        '-movie_timescale',
        '48000',
        '-n',
        dest,
    ]
    with contextlib.ExitStack() as stack:
        cwd = None
        if ass_path:
            # A private cwd avoids filter escaping and font discovery from arbitrary job directories.
            cwd = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=dest.parent)))
            (cwd / 'fonts').mkdir()
            shutil.copyfile(font, cwd / 'fonts/label.ttf')
            shutil.copyfile(ass_path, cwd / 'words.ass')
            cmd = [arg.resolve() if isinstance(arg, Path) else arg for arg in cmd]
        proc = stack.enter_context(sp.Popen(cmd, stdin=sp.PIPE, cwd=cwd))
        try:
            with proc.stdin:
                for frame in layers(hi - lo, rows, size, headline, font):
                    proc.stdin.write(frame)
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            raise
        need(proc.wait() == 0, 'short render failed')


def measure_clip(path, source, span, size, config):
    video, audio = audio_preview.streams(path)
    fps = Q(span['fps'])
    count = span['frames'][1] - span['frames'][0]
    need(
        video['codec_name'] == 'h264'
        and video['pix_fmt'] == 'yuv420p'
        and (video['width'], video['height']) == size
        and Q(video['avg_frame_rate']) == fps
        and int(video['nb_frames']) == count,
        'vertical stream',
    )
    need(
        audio['codec_name'] == 'aac'
        and audio['sample_rate'] == '48000'
        and audio['channels'] == config['channels'],
        'short audio format',
    )
    need(
        all(
            abs(Q(s['start_time'])) < Q(1, 1000) and abs(Q(s['duration']) - count / fps) < Q(2, 1000)
            for s in (video, audio)
        ),
        'short clock drift',
    )
    sp.run([*FF, '-i', path, '-f', 'null', '-'], check=True)
    lufs, peak = loudness(path)
    need(config['lufs'][0] <= lufs <= config['lufs'][1] and peak <= config['truePeakMax'], 'short loudness')
    raw = sp.check_output(
        [*FF, '-i', source, '-map', '0:a:0', '-af', audio_trim(span)[:-1], '-f', 'f32le', '-']
    )
    channels = audio['channels']
    expected = np.frombuffer(raw, '<f4').reshape(-1, channels)
    actual = audio_preview.decode(path).reshape(-1, channels)
    need(
        len(expected) == span['samples'][1] - span['samples'][0]
        and abs(len(actual) - len(expected) - span['tailPadSamples']) <= 1024,
        'audio cut samples',
    )
    offset = sound.lag(actual, expected, min(2, config['syncMs']))
    values = []
    for left, right in zip(actual.T, expected.T):
        a, b = left[max(offset, 0) :], right[max(-offset, 0) :]
        n = min(len(a), len(b))
        if abs(b).max() < 0.00003:
            need(abs(a[:n]).max() < 0.01, 'silent channel changed')
        else:
            value = float(np.corrcoef(a[:n], b[:n])[0, 1])
            need(value > 0.95, 'short audio mismatch')
            values.append(round(value, 6))
    return {
        'width': size[0],
        'height': size[1],
        'frames': count,
        'fps': str(fps),
        'seconds': float(video['duration']),
        'audioSeconds': float(audio['duration']),
        'audio': 'AAC',
        'rate': RATE,
        'channels': channels,
        'LUFS': lufs,
        'dBTP': peak,
        'lagSamples': offset,
        'correlations': values,
    }


def short(source, output, index, spec, profile, cues, speech, font):
    need(
        set(spec) <= {'start', 'end', 'width', 'mode', 'focusX', 'headline', 'captionMode'},
        'unknown highlight field',
    )
    caption_mode = spec.get('captionMode', 'phrase')
    need(caption_mode in ('phrase', 'kinetic'), 'captionMode must be phrase or kinetic')
    need(
        Q(profile['width'], profile['height']) == Q(16, 9) and profile['audio'],
        'short requires 16:9 and audio',
    )
    mode, width = spec.get('mode', 'blur'), spec.get('width', 720)
    need(type(width) is int and width in (720, 1080) and mode in ('blur', 'crop'), 'vertical profile')
    need('focusX' not in spec or mode == 'crop', 'focusX needs crop')
    size = (width, width * 16 // 9)
    focus = float(spec.get('focusX', 0.5))
    headline = clean(spec['headline'], 'headline') if 'headline' in spec else ''
    need(not headline or mode == 'blur', 'put headline in the blurred margin')
    subs = profile['subtitles']
    baked = bool(subs and (not isinstance(subs, dict) or subs['mode'] == 'burned'))
    need(not baked, 'use a clean master without baked captions to retime vertical text')
    span = window(spec, profile)
    is_kinetic = caption_mode == 'kinetic'
    rows = kinetic.captions(cues, span, speech, speech_bounds) if is_kinetic else captions(cues, span, speech)
    name = f'short-{index:02}' + ('-kinetic' if is_kinetic else '')
    video = output / 'shorts' / (name + '.mp4')
    preview = output / 'previews' / (name + '-vscode.mp4')
    video.parent.mkdir(exist_ok=True)
    gain = gain_for(source, span, profile['audio'])
    ass_path = None
    if is_kinetic:
        ass_path = video.with_suffix('.vi.ass')
        ass_path.write_text(kinetic.ass(rows, size, font), encoding='utf8', newline='\n')
    encode(
        source,
        video,
        span,
        size,
        mode,
        focus,
        [] if is_kinetic else rows,
        headline,
        font,
        gain,
        ass_path=ass_path,
    )
    measured = measure_clip(video, source, span, size, profile['audio'])
    info = audio_preview.preview(video, preview)
    info['path'] = preview.relative_to(output).as_posix()
    result = {
        'path': video.relative_to(output).as_posix(),
        'sha256': sha(video),
        'mode': mode,
        'gainDb': gain,
        'span': span,
        'headline': headline,
        'captions': rows,
        'technical': measured,
        'preview': info,
        'captionTiming': 'timeline + speech.wav' if speech is not None else 'timeline',
        'captionsBurned': bool(rows),
    }
    if ass_path:
        result.update(
            captionMode='kinetic',
            captionTiming='timeline + speech.wav (estimated words)',
            ass=ass_path.relative_to(output).as_posix(),
            assSha256=sha(ass_path),
        )
    if mode == 'crop':
        result['focusX'] = focus
    if rows:
        dest = video.with_suffix('.vi.srt')
        dest.write_text(srt(rows), encoding='utf8', newline='\n')
        result['srt'] = dest.relative_to(output).as_posix()
    return result


def cover_frames(source, chapters_, count):
    """Rank frame candidates for inspection, not an automatic artistic verdict."""
    ids = sorted({(a + b) // 2 for row in chapters_ for a, b in [row['frames']]})
    if len(ids) < count:
        length = chapters_[-1]['frames'][1]
        ids = sorted(set(ids + [length * i // (count + 1) for i in range(1, count + 1)]))
    capture = cv2.VideoCapture(str(source))
    scored = []
    try:
        for i in np.linspace(0, len(ids) - 1, min(15, len(ids)), dtype=int):
            capture.set(cv2.CAP_PROP_POS_FRAMES, ids[i])
            ok, image = capture.read()
            need(ok, 'cover frame unavailable')
            grey = cv2.cvtColor(
                cv2.resize(image, (384, 216), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY
            )
            score = float(grey.std()) + math.log1p(cv2.Laplacian(grey, cv2.CV_32F).var())
            scored.append((score, ids[i]))
    finally:
        capture.release()
    need(len(scored) >= count, 'supply cover frames')
    return [f for _, f in sorted(scored, reverse=True)[:count]]


def thumbnails(source, output, specs, chapters_, font):
    need(2 <= len(specs) <= 3, 'two or three cover designs')
    auto = cover_frames(source, chapters_, len(specs)) if any('frame' not in r for r in specs) else []
    images = []
    (output / 'covers').mkdir()
    for i, spec in enumerate(specs):
        need(set(spec) <= {'title', 'frame', 'focusX', 'zoom', 'kicker'}, 'unknown cover field')
        title = clean(spec['title'], 'cover title')
        kicker = clean(spec['kicker'], 'kicker') if 'kicker' in spec else ''
        n = spec['frame'] if 'frame' in spec else auto[i]
        need(type(n) is int and 0 <= n < chapters_[-1]['frames'][1], 'cover frame')
        # Decode in presentation order, rather than relying on keyframe seeking at fractional FPS.
        data = sp.check_output(
            [
                *FF,
                '-i',
                source,
                '-map',
                '0:v:0',
                '-vf',
                f'select=eq(n\\,{n})',
                '-frames:v',
                '1',
                '-f',
                'image2pipe',
                '-c:v',
                'png',
                '-',
            ]
        )
        frame = Image.fromarray(cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)[:, :, ::-1])
        for kind in ('thumbnail', 'cover'):
            opts = {'zoom': float(spec.get('zoom', 1)), 'focus': float(spec.get('focusX', 0.5))}
            im, info = art.cover(frame, title, i, font, portrait=kind == 'cover', kicker=kicker, **opts)
            rel = f'covers/{kind}-{i + 1:02}.png'
            im.save(output / rel)
            images.append(
                dict(
                    path=rel,
                    sha256=sha(output / rel),
                    kind=kind,
                    frame=n,
                    picked='editor' if 'frame' in spec else 'candidate',
                    title=title,
                    kicker=kicker,
                    focusX=opts['focus'],
                    zoom=opts['zoom'],
                    **info,
                )
            )
    return images


def platforms(horizontal, shorts, covers):
    wide = [c['path'] for c in covers if c['kind'] == 'thumbnail']
    tall = [c['path'] for c in covers if c['kind'] == 'cover']
    result = {}
    for name, vertical in [
        ('YouTube', False),
        ('YouTube Shorts', True),
        ('TikTok', True),
        ('Reels', True),
        ('Facebook', False),
    ]:
        media = shorts if vertical else [horizontal]
        result[name] = {
            'orientation': '9:16' if vertical else '16:9',
            'covers': tall if vertical else wide,
            'videos': [{k: v[k] for k in ('path', 'srt', 'ass') if k in v} for v in media],
            'copy': 'shortCopy' if vertical else 'copy',
            'chapters': not vertical,
        }
    return result


def markdown(pack):
    rights = pack['rights']
    out = [
        '# ' + pack['copy'][0]['title'],
        '',
        '**' + rights['status'] + '** · Bản chuẩn bị nội bộ. Chưa đăng.',
        '',
        (
            f'Phạm vi `{rights["scope"]}` · Công bố `{rights["publication"]}` · '
            f'{len(rights["unknown"])}/{len(rights["credits"])} mục có giấy phép `UNKNOWN`.'
        ),
        '',
        '## Chủ kênh cần xác nhận',
        '',
        *['- ' + x for x in rights['confirm']],
        '- Xem lại toàn bộ bản dọc, vùng chữ, ảnh bìa và nội dung mô tả trước khi dùng.',
        '',
        '## Chọn tệp theo kênh',
        '',
        '| Kênh | Khung | Video và phụ đề | Ảnh bìa |',
        '|---|---|---|---|',
    ]

    def link(p):
        return f'[{Path(p).name}]({p})'

    for name, route in pack['platforms'].items():
        files = [link(p) for video in route['videos'] for p in video.values()]
        covers = ' · '.join(map(link, route['covers']))
        out.append(
            f'| {name} | {route["orientation"]} | {" · ".join(files) or "Chưa chọn đoạn"} | {covers} |'
        )
    if pack['shorts']:
        out.extend(
            [
                '',
                '## Đoạn dọc và bản nghe MP3 cho VS Code',
                '',
                'Đoạn nào đã có chữ gắn hình thì dùng tệp SRT để đối chiếu hoặc biên tập, tránh bật hai lớp chữ.',
                '',
            ]
        )
        for item in pack['shorts']:
            t = item['technical']
            a, b = item['span']['frames']
            note = (
                ' **Cắt giữa câu, cần nghe lại hai đầu.**'
                if any(r['clipped'] for r in item['captions'])
                else ''
            )
            if 'ass' in item:
                note += (
                    ' Mốc tô từ ước tính từ giọng nói. Đối chiếu ' + link(item['ass']) + ' trước khi dùng.'
                )
            out.append(
                f'- {link(item["preview"]["path"])} · Khung {a}–{b - 1} của bản ngang · '
                f'{t["seconds"]:.3f} s · {t["width"]}×{t["height"]} · AAC 48 kHz ở bản dọc.{note}'
            )
    for key, label in [
        ('copy', 'YouTube ngang và Facebook'),
        ('shortCopy', 'YouTube Shorts, TikTok và Reels'),
    ]:
        if key == 'shortCopy' and not pack['shorts']:
            continue
        out.extend(['', '## ' + label])
        for i, pair in enumerate(pack[key], 1):
            out.extend(
                [
                    '',
                    f'### Phương án {i}',
                    '',
                    pair['title'],
                    '',
                    pair['description'],
                    '',
                    ' '.join(pack['hashtags']),
                ]
            )
    out.extend(
        [
            '',
            'Bộ thẻ không dấu để chọn thay thế',
            '',
            ' '.join(pack['asciiHashtags']),
            '',
            '## Mốc cảnh của bản ngang',
            '',
        ]
    )
    out.extend(f'- {r["timestamp"]}  {r["title"]}' for r in pack['chapters'])
    out.extend(['', '## Nguồn và ghi công', ''])
    credits = rights['credits']
    # Short, copyable display credits. The JSON retains every original record, including dependencies.
    displayed = []
    for row in credits:
        label = row.get('credit') or row['publisher']
        source = row.get('source', '')
        if source.startswith('https://') and row['kind'] != 'support':
            displayed.append(f'- [{label}]({source}) · {row["license"]}')
        elif row.get('credit') or row['kind'] != 'support':
            displayed.append(f'- {label}')
    out.extend(dict.fromkeys(displayed))
    if rights['unknown']:
        out.extend(['', '## Cần xác nhận giấy phép', ''])
        for row in credits:
            if row['id'] in rights['unknown']:
                label = row['entity'] + ' · ' if row['entity'] != row['id'] else ''
                out.append(f'- [ ] {label}`{row["id"]}` · {row["publisher"]}')
    out.extend(['', '[Chi tiết nguồn, mã băm và số đo](publish.json)', ''])
    return '\n'.join(out)


def compose(source, folder, manifest, seal, plan, *, caption_mode=None):
    need(
        set(plan)
        <= {
            'masterSha256',
            'highlights',
            'covers',
            'copy',
            'shortCopy',
            'hashtags',
            'chapterTitles',
            'captionMode',
        },
        'unknown plan field',
    )
    need(
        plan.get('masterSha256', manifest['master']) == manifest['master'], 'plan refers to different master'
    )
    brief, timeline, assets = [read(source / (n + '.json')) for n in ('brief', 'timeline', 'asset-manifest')]
    profile, cues = brief['profile'], timeline['cues']
    edl = read(source / 'edl.json') if any('montage' in u for u in brief['grounding']) else None
    rows = chapters(timeline, Q(profile['fps']), plan.get('chapterTitles', {}), edl)
    copy = options(plan, source, rows, cues)
    short_copy = options({'copy': plan['shortCopy']}, source, rows, cues) if 'shortCopy' in plan else copy
    tags = plan.get('hashtags', [copy[0]['title']])
    need(isinstance(tags, list) and tags, 'hashtags')
    credits = attribution(manifest, assets)
    font = art.font_file()
    main = folder / 'main'
    main.mkdir()
    master = main / 'master.mp4'
    shutil.copyfile(source / 'master.mp4', master)
    need(sha(master) == manifest['master'], 'source changed during export')
    horizontal = {
        'path': 'main/master.mp4',
        'sha256': manifest['master'],
        'fps': profile['fps'],
        'width': profile['width'],
        'height': profile['height'],
        'seconds': profile['seconds'],
    }
    config = profile['subtitles']
    if config:
        src = sound.caption_files(config)[0]
        shutil.copyfile(local(source, src), main / 'vi.srt')
        need(sha(main / 'vi.srt') == manifest['files'][src], 'source caption hash')
        horizontal['srt'] = 'main/vi.srt'
    selections = plan.get('highlights', [{}])
    need(isinstance(selections, list) and all(isinstance(s, dict) for s in selections), 'highlight list')
    default = plan.get('captionMode', 'phrase')
    need(default in ('phrase', 'kinetic') and caption_mode in (None, 'phrase', 'kinetic'), 'captionMode')
    selections = [dict(s, captionMode=caption_mode or s.get('captionMode', default)) for s in selections]
    speech = None
    if selections and profile['audio'] and 'speech' in profile['audio']['stems']:
        speech = sound.pcm(source / 'speech.wav')
    covers = plan.get('covers', [{'title': item['title']} for item in copy])
    images = thumbnails(master, folder, covers, rows, font)
    shorts = [short(master, folder, i, s, profile, cues, speech, font) for i, s in enumerate(selections, 1)]
    result = {
        'schema': 'publish-pack/1',
        'source': {k: manifest[k] for k in ('jobId', 'variantId', 'revision', 'master')},
        'manifestSha256': seal,
        'sourceGate': 'PASS',
        'derivativeReview': 'REQUIRED',
        'font': {'name': font.name, 'sha256': sha(font)},
        'horizontal': horizontal,
        'shorts': shorts,
        'covers': images,
        'copy': copy,
        'shortCopy': short_copy,
        'chapters': rows,
        'rights': credits,
        'hashtags': list(dict.fromkeys(hashtag(t) for t in tags)),
        'asciiHashtags': list(dict.fromkeys(hashtag(t, ascii_only=True) for t in tags)),
        'platforms': platforms(horizontal, shorts, images),
    }

    def check_strings(value):
        if isinstance(value, dict):
            for item in value.values():
                check_strings(item)
        elif isinstance(value, list):
            for item in value:
                check_strings(item)
        elif isinstance(value, str):
            portable(value)

    check_strings(result)
    (folder / 'publish.md').write_text(portable(markdown(result)), encoding='utf8', newline='\n')
    save(folder / 'publish.json', result)
    denied = guard.forbidden(brief)
    guard.metadata(result, denied)
    for item in folder.rglob('*'):
        if item.is_file() and item != master:
            guard.check_file(item, sha(item), denied)
            if item.suffix == '.ass':
                guard.embedded(item.read_bytes(), denied)
    return result


def build(package, output, plan=None, *, manifest_sha256=None, caption_mode=None):
    source = Path(package).resolve(strict=True)
    if source.name == 'manifest.json' and source.is_file():
        source = source.parent
    need((source / 'manifest.json').is_file(), 'a delivered manifest.json is required')
    dest = Path(output).resolve()
    need(
        dest.is_relative_to(RUNS.resolve())
        and not dest.is_relative_to(source)
        and not dest.is_relative_to((RUNS / 'reference').resolve())
        and not dest.exists()
        and not any(
            (p / 'manifest.json').is_file() for p in dest.parents if p.is_relative_to(RUNS.resolve())
        ),
        'choose a new output folder under runs outside any package',
    )
    m, seal = approved(source, manifest_sha256)
    if isinstance(plan, (Path, str)):
        plan = read(plan)
    need(plan is None or isinstance(plan, dict), 'expected a JSON object')
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix='.publish-') as tmp:
        folder = Path(tmp) / 'candidate'
        folder.mkdir()
        result = compose(source, folder, m, seal, plan or {}, caption_mode=caption_mode)
        need(
            sha(source / 'manifest.json') == seal and studio.inventory(source) == m['files'],
            'package changed',
        )
        need(not dest.exists(), 'existing destination')
        folder.rename(dest)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('package', type=Path, help='delivered variants/<id> folder or its manifest.json')
    cli.add_argument('--out', type=Path, default=RUNS / 'v2/publish-pack', help='new folder inside runs/')
    cli.add_argument('--plan', type=Path, help='optional editorial choices in JSON')
    cli.add_argument('--manifest-sha256', help='expected SHA-256 of the approved manifest.json')
    cli.add_argument(
        '--caption-mode',
        choices=['phrase', 'kinetic'],
        help='override captionMode for all highlights (default: phrase)',
    )
    args = cli.parse_args()
    try:
        result = build(
            args.package,
            args.out,
            args.plan,
            manifest_sha256=args.manifest_sha256,
            caption_mode=args.caption_mode,
        )
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError, sp.CalledProcessError) as exc:
        cli.error(str(exc))
    print(result['rights']['status'], args.out / 'publish.md')


if __name__ == '__main__':
    main()
