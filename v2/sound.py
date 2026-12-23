"""Optional 48 kHz PCM tools. Mono synthesis helper, mono or stereo mastering."""

from contracts import *
from dialogue import blocks, caption_parts, caption_text, fragments, position
import numpy as np, subprocess as sp, cv2
from scipy.io import wavfile
from scipy.signal import correlate
from PIL import ImageDraw, ImageFont

S = 48000


def pcm(f):
    rate, x = wavfile.read(f)
    need(
        rate == S and (x.ndim == 1 or (x.ndim == 2 and x.shape[1] == 2)) and x.dtype in (np.int16, np.int32),
        'PCM format',
    )
    full = float(-np.iinfo(x.dtype).min)
    need(np.max(abs(x.astype(float))) > full * (100 / 32768), 'silent ' + str(f))
    return x.astype(float) / full


def write(f, x, *, exact=False):
    need(np.max(abs(x)) < 1, 'clipping ' + str(f))
    # With headroom, round on the same scale pcm() uses. Legacy scores truncate at 32767.
    values = np.rint(x * 32768) if exact else x * 32767
    need(values.max() < 32768, 'unsafe quantization ' + str(f))
    wavfile.write(f, S, values.astype('int16'))


def stamp(k):
    m = tick(Q(k, S), 1000)
    return f'{m // 3600000:02}:{m // 60000 % 60:02}:{m // 1000 % 60:02},{m % 1000:03}'


def subtitles(lines):
    return (
        '\n\n'.join(
            f'{k + 1}\n{stamp(c["start"])} --> {stamp(c["end"])}\n{c["text"]}' for k, c in enumerate(blocks(lines))
        )
        + '\n'
    )


def caption_files(setting):
    if not isinstance(setting, dict):
        return ['vi.srt', 'font.json']
    need(setting.get('mode') in ('sidecar', 'burned') and setting['path'].endswith('.srt'), 'caption profile')
    return [setting['path']] + (['font.json'] if setting['mode'] == 'burned' else [])


def typeset(im, t, lines, font_path='arialbd.ttf'):
    sample = round(t * S)
    active = [
        part['text']
        for cue in lines
        if 'text' in cue and cue['start'] <= sample < cue['end']
        for part in fragments(cue)
        if part['start'] <= sample < part['end']
    ]
    if not active:
        return im
    w, h = im.size
    d = ImageDraw.Draw(im)
    size = round(min(w, h) * 0.058)
    font = ImageFont.truetype(font_path, size)
    while max(d.textlength(s, font=font) for s in active) > w * 0.86:
        size -= 1
        need(size > 12, 'unsafe caption')
        font = ImageFont.truetype(font_path, size)
    for i, text in enumerate(reversed(active)):
        y = h * 0.87 - i * (size * 1.28 + 18)
        rect = d.textbbox((w / 2, y), text, font=font, anchor='mm')
        need(
            rect[0] >= w * 0.05 and rect[2] <= w * 0.95 and rect[1] >= h * 0.05 and rect[3] < h * 0.95,
            'crop caption',
        )
        d.rounded_rectangle((rect[0] - 12, rect[1] - 7, rect[2] + 12, rect[3] + 8), 10, '#102039')
        d.text((w / 2, y), text, anchor='mm', font=font, fill='#fffbee')
    return im


def recording(lines):
    """Bind the current script and WAVs before writing any mix. Older voice logs have no take schema."""
    need(not Path('.voice-busy').exists(), 'recording in progress')
    if not Path('voice.json').is_file():
        return None
    log = read('voice.json')
    if 'takeSchema' not in log:
        return log
    need(log['takeSchema'] == 1 and sha('lines.json') == log['script'], 'stale voice script')
    sidecar = Path('phoneme_dict.json')
    need(log['dictionaries'].get('job') == (sha(sidecar) if sidecar.is_file() else None), 'stale job dictionary')
    takes = {t['id']: t for t in log['takes']}
    need(len(takes) == len(log['takes']) == len(lines) and set(takes) == unique(lines), 'voice inventory')
    for line in lines:
        take = takes[line['id']]
        need(
            take['path'] == line['id'] + '.wav'
            and take['text'] == line['text']
            and take['voice'] == line['voice']
            and take.get('engine', 'vieneu') == line.get('engine', 'vieneu')
            and sha(local(Path.cwd(), take['path'])) == take['sha256'],
            'stale voice take ' + line['id'],
        )
        if log.get('engineSchema') == 1:
            remote = line.get('kaggle', False)
            need(isinstance(remote, bool) and remote == ('worker' in take)
                 and remote == take.get('settings', {}).get('kaggle', False), 'wrong worker ' + line['id'])
            if line.get('engine', 'vieneu') == 'vieneu':
                need(take.get('precision') in ('int8', 'fp32'), 'missing VieNeu precision')
            else:
                source = take['source']
                need(source['engine'] == line['engine'] and source['precision'] == take['precision']
                     and take['settings'].get('instruct') == line.get('instruct'), 'stale actor settings')
        if 'raw' in take:
            raw = take['raw']
            need(
                raw['path'] == line['id'] + '.raw.wav' and sha(local(Path.cwd(), raw['path'])) == raw['sha256'],
                'stale raw take ' + line['id'],
            )
        if 'alignment' in take:
            cue = Path(take['path']).with_suffix('.mouth.json')
            need(sha(cue) == take['alignment'] and read(cue)['source'] == take['sha256'], 'stale mouth cues')
    if log.get('engineSchema') == 1:
        need(log['offline'] is (not any('worker' in t for t in takes.values())), 'worker provenance mismatch')
    return log


def _headroom(x):
    from scipy.signal import resample_poly

    need(x.ndim == 1 and np.isfinite(x).all(), 'expected finite mono samples')
    # Bound the 4x temporary even for long programmes. Keep neighbouring samples for the FIR.
    peak = float(abs(x).max())
    for first in range(0, len(x), 5 * S):
        last = min(first + 5 * S, len(x))
        begin = max(0, first - 32)
        up = resample_poly(x[begin : last + 32], 4, 1)
        peak = max(peak, float(abs(up[4 * (first - begin) : 4 * (last - begin)]).max()))
    return min(1.0, 0.88 / max(peak, 1e-9))


def _duck(duck, start, end):
    # 200 ms ramps. Only touch the affected range.
    a, b = max(0, start - 9600), min(len(duck), end + 9600)
    t = np.arange(a, b)
    duck[a:b] = np.minimum(duck[a:b], 0.37 + 0.63 * np.maximum(0, np.maximum(start - t, t - end)) / 9600)


def pace(lines, n, gap=0.25, *, split=True):
    """Place the actual WAVs in samples. An explicit slot/at is absolute, a gap is relative."""
    speech, duck = np.zeros(n), np.ones(n)
    cues, overlaps = [], []
    previous = 0
    unique(lines)
    for row in lines:
        need(row['id'].lower() not in ('speech', 'mix', 'bgm', 'sfx', 'reactions'), 'reserved stem name')
        path = row['id'] + '.wav'
        v = pcm(local(Path.cwd(), path))
        need(v.ndim == 1, 'expected mono dialogue')
        a, b = position(row, len(v), previous, gap)
        need(b <= n, 'dialogue exceeds timeline ' + row['id'])
        for other in cues:
            cross = min(b, other['end']) - max(a, other['start'])
            if cross > 0:
                overlaps.append(dict(first=other['id'], second=row['id'], samples=cross))
        speech[a:b] += v
        previous = max(previous, b)
        _duck(duck, a, b)
        text = caption_text(row)
        cue = dict(row, start=a, end=b, rate=S, take=path, caption=text)
        need('captionParts' not in row, 'captionParts are derived from the take')
        parts = caption_parts(text, a, v, row.get('captionMaxChars', 52)) if split else []
        if parts:
            cue['captionParts'] = parts
        cues.append(cue)
    gain = _headroom(speech)
    return cues, speech * gain, duck, gain, overlaps


def _reaction_start(item, ends):
    need(('at' in item) != ('after' in item), 'reaction needs at or after')
    if 'after' in item:
        need(item['after'] in ends, 'unknown reaction cue')
        return ends[item['after']] + tick(str(item.get('delay', 0)), S)
    need('delay' not in item, 'delay requires after')
    return tick(str(item['at']), S)


def _reaction_bus(events, cues, rights, n):
    out = np.zeros(n)
    rows = []
    ends = {c['id']: c['end'] for c in cues}
    for item in events:
        path = item['path']
        need(
            local(Path.cwd(), path).resolve()
            not in {Path(stem + '.wav').resolve() for stem in ('speech', 'mix', 'bgm', 'sfx', 'reactions')},
            'reaction cannot overwrite its input',
        )
        need(path in rights, 'reaction needs explicit source ' + path)
        meta = rights[path]
        permitted(meta, 'internal')
        transformation(meta, 'mix')
        need(meta['kind'] == 'audio' and meta['sha256'] == sha(local(Path.cwd(), path)), 'reaction source ' + path)
        a = _reaction_start(item, ends)
        v = pcm(path)
        b = a + len(v)
        gain = item.get('gain', 1.0)
        need(type(gain) in (float, int) and 0 < gain and np.isfinite(gain), 'reaction gain')
        need(v.ndim == 1 and b <= n, 'reaction exceeds timeline')
        out[a:b] += v * gain
        timing = {k: item[k] for k in ('at', 'after', 'delay') if k in item}
        rows.append(
            dict(id=item['id'], start=a, end=b, rate=S, reaction=path, gain=gain, sha256=meta['sha256'], **timing)
        )
    gain = _headroom(out)
    return rows, out * gain, gain


def mix(
    x,
    lines,
    music=None,
    fx=None,
    marks=(),
    notes=None,
    *,
    gap=0.25,
    reactions=(),
    captions='burned',
    save_settings=True,
):
    """Build only requested stems, with explicit speech overlaps and optional reaction clips."""
    need(
        not any(Path(f).exists() for f in ('manifest.json', 'preview.json', 'master.mp4')),
        'mix in a fresh revision',
    )
    voice = recording(lines)
    n = tick(x['seconds'], S)
    need(lines and n > 0 and captions in ('burned', 'sidecar', False), 'dialogue or captions')
    # Preserve one subtitle per line for pre-VieNeu, explicitly placed three-stem scores.
    legacy = (
        not (voice or {}).get('takeSchema')
        and music is not None
        and fx is not None
        and not reactions
        and all(
            'at' in c and not {'caption', 'captionMaxChars', 'allowOverlap', 'slot', 'maxSeconds'} & c.keys()
            for c in lines
        )
    )
    cues, speech, duck, speech_gain, overlaps = pace(lines, n, gap, split=bool(captions) and not legacy)
    if any(isinstance(row.get('mouth'), str) for row in lines):
        need(x.get('mouthTracks'), 'missing mouth tracks')
    if x.get('mouthTracks'):
        need(all(not c.get('mouth') or isinstance(c['mouth'], str) for c in cues), 'mixed mouth modes')
        rhubarb(cues, x['mouthTracks'])
    stems = {'speech': speech}
    for key, data in [('bgm', music), ('sfx', fx)]:
        if data is None:
            continue
        data = np.asarray(data, dtype=float)
        need(data.shape == (n,) and np.isfinite(data).all(), 'length')
        stems[key] = data
    reaction_gain = 1.0
    if reactions:
        events, stems['reactions'], reaction_gain = _reaction_bus(reactions, cues, x.get('rights', {}), n)
        cues.extend(events)
    if music is not None:
        cues.append(dict(id='music', start=0, end=n, rate=S))
    for name, a, b in marks:
        need(0 <= a < b <= n, 'sound mark')
        cues.append(dict(id=name, start=a, end=b, rate=S))
    unique(cues)
    spoken_gain = 0.79 if len(stems) > 1 else 1.0
    total = speech * spoken_gain
    for key, data in stems.items():
        if key != 'speech':
            total += data * duck if key == 'bgm' else data
    mix_gain = _headroom(total)
    extra = ['lines.json', 'score.py', 'mix.wav']
    x.setdefault('visual', ['scene.py'])
    outputs = [*stems.items(), ('mix', total * mix_gain)]
    for name, data in outputs:
        need(100 / 32768 < abs(data).max() < 1, 'silent or clipping stem ' + name)
    for name, data in outputs:
        path = name + '.wav'
        write(path, data, exact=not legacy and name in ('speech', 'mix', 'reactions'))
        if name == 'speech':
            x['visual'].append(path)
        elif name != 'mix':
            extra.append(path)
    extra.extend(c['take'] for c in cues if 'take' in c)
    extra.extend(c['reaction'] for c in cues if 'reaction' in c)
    if captions:
        Path('vi.srt').write_bytes(subtitles(cues).encode())
        if captions == 'burned':
            x['visual'].extend(['vi.srt', 'font.json'])
            font = Path('C:/Windows/Fonts/arialbd.ttf')
            save(
                'font.json',
                dict(
                    id='Arial Bold',
                    source='Windows Fonts/arialbd.ttf',
                    license='system use, not bundled',
                    credit='Arial',
                    scope=['internal'],
                    sha256=sha(font),
                ),
            )
        else:
            extra.append('vi.srt')
    if voice is not None:
        extra.append('voice.json')
        if voice.get('takeSchema') == 1:
            if 'job' in voice['dictionaries']:
                extra.append('phoneme_dict.json')
            for take in voice['takes']:
                if 'raw' in take:
                    extra.append(take['raw']['path'])
                if 'alignment' in take:
                    x['visual'].append(take['id'] + '.mouth.json')
        x.setdefault('attempts', []).append(voice)
    if x.get('mouthTracks'):
        x['visual'].extend(track['atlas'] for track in x['mouthTracks'].values())
    x['visual'] = list(dict.fromkeys(x['visual']))
    x['additional'] = [f for f in dict.fromkeys(x.get('additional', []) + extra) if f not in x['visual']]
    recipe = dict(
        defaultGap=gap,
        overlaps=overlaps,
        speechGain=speech_gain,
        reactionGain=reaction_gain,
        quantizer='truncate' if legacy else 'round',
        dialogueGain=spoken_gain,
        mixGain=mix_gain,
    )
    x.update(
        cues=cues,
        audio=dict(
            codec='aac',
            rate=S,
            channels=1,
            stems=list(stems),
            syncMs=20,
            lufs=[-30, -12],
            truePeakMax=-1,
            language=x.get('language', 'vi'),
            mix='music ducked to .37 with 200 ms ramps' if music is not None else 'no music',
            dialogue=recipe,
            takeReview=notes,
        ),
        subtitles=dict(mode=captions, path='vi.srt') if captions else False,
    )
    if save_settings:
        save('settings.json', x)
    return x


def _listen(log, path):
    review = read(local(Path.cwd(), path))
    need(
        review['voiceLog'] == sha('voice.json') and set(review['takes']) == unique(log['takes']),
        'stale listening log',
    )
    for take in log['takes']:
        row = review['takes'][take['id']]
        need(
            passed(row)
            and known(row.get('finding'))
            and row['sha256'] == take['sha256']
            and row['finding'].strip().casefold() not in ('pass', 'fail', 'blocked', 'x', '...', '…'),
            'listen again ' + take['id'],
        )


def score(plan, *, creator, authored, review='listening.json', **options):
    """Score a reviewed local_voice job. Declare session inputs explicitly, retain imported provenance."""
    from copy import deepcopy
    from datetime import datetime, timezone

    x = deepcopy(plan)
    lines = read('lines.json')
    log = recording(lines)
    need(log and log.get('takeSchema') == 1 and passed(log) and known(creator), 'verified local voice required')
    _listen(log, review)
    rights = x.setdefault('rights', {})
    now = datetime.now(timezone.utc).isoformat()

    def register(path, kind, source, origin):
        need(path not in rights, 'conflicting provenance ' + path)
        digest = sha(local(Path.cwd(), path))
        rights[path] = dict(
            source=source,
            entity=path,
            edition=digest[:16],
            publisher=creator,
            acquiredAt=now,
            channel='session' if origin == 'authored' else 'local',
            origin=origin,
            kind=kind,
            verdict='PASS',
            evidenceLevel='VERIFIED',
            sha256=digest,
            scope=['internal'],
            license='UNKNOWN',
            credit=creator,
        )

    for path, meta in rights.items():
        permitted(meta, 'internal')
        need(meta['sha256'] == sha(local(Path.cwd(), path)), 'stale source ' + path)
    for path, kind in authored.items():
        register(path, kind, 'Session work by ' + creator, 'authored')
    # No blanket defaults for scripts, reactions, images, dictionaries or other imported media.
    for path in ['lines.json', 'score.py', review]:
        need(path in rights, 'declare input ' + path)
    inputs = list(x.get('visual', ['scene.py'])) + x.get('additional', [])
    inputs += [track['atlas'] for track in x.get('mouthTracks', {}).values()]
    if 'job' in log['dictionaries']:
        inputs.append('phoneme_dict.json')
    for path in inputs:
        need(path in rights, 'undeclared input ' + path)
    outputs = {
        'mix.wav',
        'speech.wav',
        'reactions.wav',
        'bgm.wav',
        'sfx.wav',
        'vi.srt',
        'font.json',
        'settings.json',
    }
    need(not outputs.intersection(rights), 'input conflicts with a mix output')
    x['additional'] = list(dict.fromkeys(x.get('additional', []) + list(authored) + [review]))
    mix(x, lines, notes=review, save_settings=False, **options)
    x['audio']['dialogue']['listening'] = review
    for name in x['audio']['stems'] + ['mix']:
        register(name + '.wav', 'audio', 'sound.mix / score.py', 'generated')
    if x['subtitles']:
        for path in caption_files(x['subtitles']):
            register(path, 'text' if path.endswith('.srt') else 'support', 'sound.mix / lines.json', 'generated')
    register('voice.json', 'support', log['version'], 'generated')
    timed = {}
    for take in log['takes']:
        key = take['id']
        source = take.get('version', log['version']) + ' / ' + take['voice'] + ' / voice.json'
        paths = [take['path']]
        if 'raw' in take:
            paths.append(take['raw']['path'])
        reactions = [seg['source'] for seg in take.get('composition', {}).get('segments', []) if 'source' in seg]
        if reactions:
            source += ' / hybrid speech with CC0 cues'
        for path in paths:
            mastered = reactions and path == take['path']
            register(path, 'audio', source, 'derived' if mastered else 'generated')
            if 'worker' in take:
                rights[path].update(channel='external', locatorId='private-kaggle-' + take['worker']['run'],
                                    worker=take['worker'])
            if reactions:
                rights[path].update(cueSources=reactions, credit=creator + ' / ' + ', '.join(
                    r['publisher'] for r in reactions), rightsEvidence='voice.json / ' + key + ' / composition')
            if mastered:
                rights[path].update(parent=take['raw']['path'], parentHash=take['raw']['sha256'],
                                    operation='master')
        if 'alignment' in take:
            path = key + '.mouth.json'
            register(path, 'support', read(path)['engine'] + ' / ' + take['sha256'], 'generated')
            paths.append(path)
        timed[key] = paths
    for c in x['cues']:
        if 'reaction' in c:
            timed[c['id']] = [c['reaction']]
    paths = x['visual'] + x['additional']
    need(set(paths) == set(rights), 'undeclared or unused inputs ' + str(sorted(set(paths) ^ set(rights))))
    for meta in rights.values():
        permitted(meta, 'internal')
    fps = x['fps']
    cuts = x.get('cuts', [0, tick(x['seconds'], fps)])
    bindings = x.setdefault('shotAssets', {})
    scoped = {path for files in timed.values() for path in files}
    # Preserve explicit shot assignments for non-dialogue art. Derive the dialogue uses from actual samples.
    for i, (start, end) in enumerate(zip(cuts, cuts[1:]), 1):
        key = 's' + str(i)
        active = {
            path
            for c in x['cues']
            if tick(Q(c['start'], S), fps) < end and tick(Q(c['end'], S), fps) > start
            for path in timed.get(c['id'], [])
        }
        shared = bindings.get(key, paths)
        need(set(shared) <= set(paths), 'unknown shot asset')
        bindings[key] = [path for path in paths if path in active or path in shared and path not in scoped]
    save('settings.json', x)
    return x


def lag(a,b,limit):
    if a.ndim==2:
        if b.ndim==1:return lag(a.mean(axis=1),b,limit)
        offsets=[]
        for left,right in zip(a.T,b.T):
            if np.max(abs(right))<.00003:continue
            offsets.append(lag(left,right,limit))
        need(offsets,'silent stereo')
        return max(offsets,key=abs)
    need(b.ndim==1,'stem channels')
    offset=int(np.argmax(correlate(a,b,mode='full',method='fft')))-len(b)+1
    need(abs(offset)*1000<=S*limit,'sync '+str(offset))
    return offset
def opening(w,t):
    j=round(t*S); seg=w[max(0,j-960):j+960]
    return float(np.sqrt(np.mean(seg**2))) if len(seg) else 0.
def check_mouth(w,p,box,lines):
    x,y=box
    cap=cv2.VideoCapture('master.mp4')
    pauses=[];active=0; count=0
    for i in range(tick(p['seconds'],p['fps'])):
        ok,img=cap.read()
        need(ok,'mouth frame')
        t=float(i/Q(p['fps']))
        if not any(c.get('mouth') and c['start']/S-.32<=t<c['end']/S+.32 for c in lines):continue
        count+=1
        # Dark inside mouth at offset from the closed line.
        dark=img[y-1:y+2,x-1:x+2].mean()<90
        if opening(w,t)<.01:
            need(not dark,'open mouth in pause')
            pauses.append(i)
        elif dark:active+=1
    cap.release()
    need(pauses and active,'mouth control')
    return dict(windows=count,closedPauseFrames=pauses,activeFrames=active,rmsThreshold=.01,windowMs=40)


SHAPES = 'ABCDEFGHX'


def rhubarb(lines, tracks):
    """Validate once, returning a function from (role, frame time in seconds) to A–H/X."""
    log = read('voice.json')
    takes = {take['id']: take for take in log['takes']}
    actors = {role: [] for role in tracks}
    for line in lines:
        role = line.get('mouth')
        if not isinstance(role, str):
            continue
        need(role in tracks, 'undeclared mouth track')
        key = line['id']
        path = local(Path.cwd(), key + '.mouth.json')
        take = takes[key]
        need(sha(path) == take.get('alignment'), 'wrong alignment ' + key)
        data = read(path)
        need(data['source'] == take['sha256'] == sha(line['take']), 'mouth source ' + key)
        start, end = line['start'], line['end']
        need(end - start == take['samples'] and line['rate'] == S, 'mouth window ' + key)
        intervals = actors[role]
        need(not intervals or start >= intervals[-1][1], 'one mouth cannot speak twice')
        previous = 0
        for cue in data['mouthCues']:
            a, b = tick(str(cue['start']), S), tick(str(cue['end']), S)
            need(
                previous == a < b <= take['samples'] + S // 100
                and a < take['samples']
                and cue['value'] in tuple(SHAPES),
                'mouth cue ' + key,
            )
            intervals.append((start + a, min(start + b, end), cue['value']))
            previous = b
        need(abs(previous - take['samples']) <= S // 100, 'incomplete alignment ' + key)
    need(actors and all(actors.values()), 'unbound mouth track')
    from bisect import bisect_right

    starts = {role: [r[0] for r in intervals] for role, intervals in actors.items()}

    def at(role, seconds):
        sample = round(seconds * S)
        i = bisect_right(starts[role], sample) - 1
        if i >= 0 and sample < actors[role][i][1]:
            return actors[role][i][2]
        return 'X'

    return at


def mouth_sprites(track):
    """Row of nine actual RGB mouth crops at delivery resolution, in ABCDEFGHX order."""
    from PIL import Image

    x, y, w, h = track['box']
    need(all(type(v) is int and v >= 0 for v in (x, y, w, h)) and min(w, h) >= 12, 'mouth box')
    with Image.open(local(Path.cwd(), track['atlas'])) as src:
        need(src.size == (len(SHAPES) * w, h) and src.mode == 'RGB', 'mouth atlas size or mode')
        return {code: src.crop((i * w, 0, (i + 1) * w, h)) for i, code in enumerate(SHAPES)}


def check_rhubarb(p, lines, tracks):
    """Compare the visible mouth against all reference sprites, including the resting pose."""
    at = rhubarb(lines, tracks)
    templates = {}
    report = {}
    for role, track in tracks.items():
        x, y, w, h = track['box']
        need(x + w <= p['width'] and y + h <= p['height'], 'mouth outside picture')
        crops = mouth_sprites(track)
        bank = np.stack([np.asarray(crops[k], dtype=np.float32)[:, :, ::-1] for k in SHAPES])
        # Uniform background must not dilute shape mismatch. Never accept ambiguous references.
        mask = np.ptp(bank, axis=0).max(axis=2) > 30
        need(mask.sum() >= 32, 'empty mouth atlas')
        bank = bank[:, mask, :]
        distances = np.abs(bank[:, None] - bank[None, :]).mean(axis=(2, 3))
        need(distances[np.triu_indices(len(SHAPES), 1)].min() > 3, 'ambiguous mouth shapes')
        templates[role] = (x, y, w, h, mask, bank)
        report[role] = dict(frames=0, matched=0, poses={}, maxMAE=0.0)
    cap = cv2.VideoCapture('master.mp4')
    try:
        for i in range(tick(p['seconds'], p['fps'])):
            ok, frame = cap.read()
            need(ok, 'mouth frame')
            for role, (x, y, w, h, mask, bank) in templates.items():
                expected = at(role, float(i / Q(p['fps'])))
                crop = frame[y : y + h, x : x + w][mask]
                errors = np.abs(bank - crop).mean(axis=(1, 2))
                best, second = np.argsort(errors)[:2]
                measured = SHAPES[best]
                err = float(errors[best])
                need(
                    expected == measured and err < 18 and errors[second] - err > 1,
                    f'mouth mismatch {role} frame {i}: expected {expected}, closest {measured}, MAE {err:.2f}',
                )
                stats = report[role]
                stats['frames'] += 1
                stats['matched'] += 1
                stats['poses'][expected] = stats['poses'].get(expected, 0) + 1
                stats['maxMAE'] = max(stats['maxMAE'], round(err, 3))
    finally:
        cap.release()
    for role, stats in report.items():
        need(len(stats['poses']) > 1, 'no mouth motion ' + role)
    return report


def check_dialogue(p, lines, w, mixdown):
    """Reconstruct the linear sum, including interruptions and reactions, not just isolated turns."""
    recipe = p['audio']['dialogue']
    need(recipe['quantizer'] in ('round', 'truncate'), 'dialogue quantizer')
    original = recording(lines)
    if 'listening' in recipe:
        need(original and original.get('takeSchema') == 1, 'missing reviewed takes')
    if original is not None and original.get('takeSchema') == 1:
        script = read('lines.json')
        if 'listening' in recipe:
            _listen(original, recipe['listening'])
        for row, source in zip(lines, script):
            need(row['id'] == source['id'] and row['take'] == source['id'] + '.wav', 'changed take order or path')
            for k in ('slot', 'maxSeconds', 'at', 'gap', 'allowOverlap', 'mouth', 'captionMaxChars'):
                need(row.get(k) == source.get(k), 'changed dialogue ' + k)
            need(caption_text(row) == caption_text(source), 'caption differs from script')
    total, duck = np.zeros(len(w)), np.ones(len(w))
    previous = 0
    overlaps = []
    for i, c in enumerate(lines):
        v = pcm(c['take'])
        a, b = position(c, len(v), previous, recipe['defaultGap'])
        need((a, b) == (c['start'], c['end']) and c['rate'] == S, 'speech window ' + c['id'])
        if p.get('subtitles') and original is not None and original.get('takeSchema') == 1:
            need(
                c.get('captionParts', []) == caption_parts(caption_text(c), a, v, c.get('captionMaxChars', 52)),
                'changed caption boundaries',
            )
        for other in lines[:i]:
            cross = min(b, other['end']) - max(a, other['start'])
            if cross > 0:
                overlaps.append(dict(first=other['id'], second=c['id'], samples=cross))
        previous = max(previous, b)
        total[a:b] += v
        _duck(duck, a, b)
    need(
        overlaps == recipe['overlaps'] and abs(recipe['speechGain'] - _headroom(total)) < 1e-7, 'overlap evidence'
    )
    summed = total * recipe['speechGain']
    expected = np.rint(summed * 32768) if recipe['quantizer'] == 'round' else np.trunc(summed * 32767)
    need(np.array_equal(expected, w * 32768), 'speech sum')
    full = w * recipe['dialogueGain']
    for stem in p['audio']['stems']:
        if stem == 'speech':
            continue
        data = pcm(stem + '.wav')
        if stem == 'reactions':
            bus = np.zeros(len(w))
            ends = {c['id']: c['end'] for c in lines}
            for c in read('timeline.json')['cues']:
                if 'reaction' in c:
                    path = local(Path.cwd(), c['reaction'])
                    need(sha(path) == c['sha256'], 'reaction digest')
                    samples = pcm(path)
                    start = _reaction_start(c, ends)
                    need((start, start + len(samples), S) == (c['start'], c['end'], c['rate']), 'reaction window')
                    bus[c['start'] : c['end']] += samples * c['gain']
            need(abs(recipe['reactionGain'] - _headroom(bus)) < 1e-7, 'reaction level')
            need(np.array_equal(np.rint(bus * recipe['reactionGain'] * 32768), data * 32768), 'reaction sum')
        full += data * duck if stem == 'bgm' else data
    need(
        0 < recipe['mixGain'] <= 1 and recipe['dialogueGain'] == (0.79 if len(p['audio']['stems']) > 1 else 1.0),
        'dialogue gain',
    )
    need(np.allclose(full * recipe['mixGain'], mixdown, atol=0.00024), 'dialogue mix differs from stems')
    return dict(verifiedTakes=len(lines), overlaps=overlaps)


def inspect(p,streams):
    lines=[c for c in read('timeline.json')['cues'] if 'text' in c]
    out={}
    if p['subtitles']:
        files=caption_files(p['subtitles'])
        need(lines and Path(files[0]).read_text(encoding='utf8')==subtitles(lines),'stale subtitle')
        if len(files)>1:
            font=read('font.json')
            need(sha(font.get('path','C:/Windows/Fonts/arialbd.ttf'))==font['sha256'],'font')
        out['captions']=[c['id'] for c in lines]
    if not p['audio']:return out
    a=p['audio'];v=streams[0]
    channels=a['channels']
    need(channels in (1,2) and (int(v['sample_rate']),v['channels'],v['codec_name'])==(S,channels,'aac'),'audio format')
    decoded=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i','master.mp4','-f','f32le','-']),dtype='<f4')
    if channels==2:decoded=decoded.reshape(-1,2)
    need(abs(len(decoded)-tick(p['seconds'],S))<=1024 and np.max(abs(decoded))>.01,'audio duration or silence')
    log=sp.run(['ffmpeg','-hide_banner','-i','master.mp4','-vn','-af','loudnorm=print_format=json','-f','null','-'],check=True,stderr=sp.PIPE).stderr.decode()
    report=json.loads(log[log.rfind('{'):log.rfind('}')+1])
    lufs=float(report['input_i']);peak=float(report['input_tp'])
    need(a['lufs'][0]<=lufs<=a['lufs'][1] and peak<=a['truePeakMax'],f'mix {lufs} LUFS {peak} dBTP')
    mixdown=pcm('mix.wav')
    need(mixdown.ndim==channels and len(mixdown)==tick(p['seconds'],S),'mix profile')
    offset=lag(decoded,mixdown,a['syncMs'])
    for i,(left,right) in enumerate(zip(decoded.reshape(-1,channels).T,mixdown.reshape(-1,channels).T)):
        x=left[max(offset,0):]
        y=right[max(-offset,0):]
        n=min(len(x),len(y))
        if np.max(abs(y))<.00003:
            need(np.max(abs(x[:n]))<.01,'silent channel changed')
        else:
            need(np.corrcoef(x[:n],y[:n])[0,1]>.9,'mix channel mismatch '+str(i))
    out.update(LUFS=lufs,dBTP=peak,audioSamples=len(decoded),channels=channels,lagSamples=offset)
    for stem in a['stems']:
        data=pcm(stem+'.wav')
        need(len(data)==tick(p['seconds'],S),'stem duration')
        out[stem+'Peak']=round(float(np.max(abs(data))),4)
        out[stem+'OffsetSamples']=lag(decoded,data,a['syncMs'])
    if 'speech' in a['stems']:
        w=pcm('speech.wav')
        if 'dialogue' in a:
            out['dialogue'] = check_dialogue(p,lines,w,mixdown)
        else:
            for c in lines:
                if 'take' not in c and c.get('captionOnly') is True and not c.get('mouth'):continue
                need(np.allclose(w[c['start']:c['end']],pcm(c['take']),atol=.00005),'cue '+c['id'])
        settings = read('settings.json') if Path('settings.json').is_file() else {}
        if settings.get('mouthTracks'):
            out['rhubarb'] = check_rhubarb(p,lines,settings['mouthTracks'])
        elif any(c.get('mouth') for c in lines):
            out['mouth']=check_mouth(w.mean(axis=1) if w.ndim==2 else w,p,settings['mouthPixel'],lines)
    return out
