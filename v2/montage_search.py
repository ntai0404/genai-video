"""Local footage library, OpenCV cut proposals and optional SigLIP 2 FP32 search."""
import argparse
from collections import Counter, deque
import math
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import unicodedata
from urllib.request import urlopen

import cv2
import numpy as np
from PIL import Image

from contracts import Q, known, local, need, read, save, sha, tick
from montage import FF, INPUT, checked, clip_id, probe, source_meta

HERE = Path(__file__).resolve().parent
LOCK = HERE/'montage-lock.json'
MODEL = HERE.parent/'runs'/'montage'/'siglip2-fp32'
VIDEO = {'.mp4', '.m4v', '.mov', '.mkv', '.webm', '.avi', '.ogv', '.ts'}


def weights(folder=MODEL, *, fetch=False, mirror=None):
    """Provision only when explicitly requested. Never fall back from a local mirror to HTTP."""
    pin = read(LOCK)
    need(pin['precision'] == 'fp32' and re.fullmatch('[a-f0-9]{40}', pin['revision']) and
         {'onnx/vision_model.onnx', 'onnx/text_model.onnx', 'tokenizer.json'} <= pin['files'].keys(),
         'SigLIP 2 FP32 lock')
    need(mirror is None or fetch, '--from-dir requires --fetch')
    def valid(file, record):
        return file.is_file() and file.stat().st_size == record['bytes'] and sha(file) == record['sha256']

    for name, record in pin['files'].items():
        target = local(Path(folder), name)
        if valid(target, record):
            continue
        need(fetch, f'missing or corrupt {name}, run install --fetch')
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp)/'part'
            if mirror is not None:
                shutil.copyfile(local(Path(mirror), name), stage)
            else:
                url = f"https://huggingface.co/{pin['model']}/resolve/{pin['revision']}/{name}"
                with urlopen(url, timeout=180) as src, stage.open('xb') as dst:
                    need(src.status == 200 and src.url.startswith('https://'), 'model download')
                    shutil.copyfileobj(src, dst, 1024*1024)
            need(valid(stage, record), 'model hash mismatch ' + name)
            stage.replace(target)
    return pin


def stream(path, filters, shape):
    size = math.prod(shape)
    args = [*FF, '-threads', '3', *INPUT, '-i', str(path.resolve()), '-map', '0:v:0', '-an',
            '-vf', filters, '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    with sp.Popen(args, stdout=sp.PIPE) as proc:
        try:
            while buf := proc.stdout.read(size):
                need(len(buf) == size, 'truncated frame')
                yield np.frombuffer(buf, np.uint8).reshape(shape)
            need(proc.wait() == 0, 'footage decode')
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.kill()


def detect(frames, fps):
    """A hard cut must beat recent motion. Prefer the strongest of close proposals."""
    previous = hist = None
    recent = deque([0.], maxlen=7)
    gap = max(1, tick('.55', fps))
    candidates = []
    count = 0
    for i, rgb in enumerate(frames):
        current = cv2.calcHist([rgb], [0, 1, 2], None, [8]*3, [0, 256]*3)
        if previous is not None:
            delta = sum(cv2.mean(cv2.absdiff(previous, rgb))[:3])/3
            if delta >= 11 and delta > 2.3*max(1, float(np.median(recent))):
                dist = cv2.compareHist(current, hist, cv2.HISTCMP_BHATTACHARYYA)
                if dist > .25 or delta >= 31:
                    candidates.append((delta*(1+dist), i))
            recent.append(delta)
        previous, hist = rgb, current
        count += 1
    kept = []
    for _, pos in sorted(candidates, reverse=True):
        if gap <= pos <= count-gap and all(abs(other-pos) > gap for other in kept):
            kept.append(pos)
    return count, sorted(kept)


def split(total, cuts, limit=None):
    need(isinstance(cuts, list) and all(type(i) is int and 0 < i < total for i in cuts)
         and cuts == sorted(set(cuts)), 'manual cuts must be unique interior frame numbers in order')
    need(limit is None or limit > 0, 'window shorter than a frame')
    for a, b in zip([0]+cuts, cuts+[total], strict=True):
        # Balance the last two windows so a dissolve does not leave a one-frame tail.
        n = math.ceil((b-a)/limit) if limit else 1
        for i in range(n):
            yield [a+(b-a)*i//n, a+(b-a)*(i+1)//n]


def keyframes(path, profile, spans, directory):
    picks = [sorted({a+(b-a-1)*i//4 for i in (1, 2, 3)}) for a, b in spans]
    ids = [i for group in picks for i in group]
    directory.mkdir(parents=True, exist_ok=True)
    h, w = profile['height'], profile['width']
    # Keep the command short on Windows even for hour-long footage.
    select = directory/'frames.txt'
    select.write_text('select=' + '+'.join(f'eq(n\\,{i})' for i in ids) +
                      ',scale=320:224:force_original_aspect_ratio=decrease:flags=area,'
                      'pad=320:224:(ow-iw)/2:(oh-ih)/2', 'ascii')
    args = [*FF, '-threads', '3', *INPUT, '-i', str(path.resolve()), '-map', '0:v:0', '-an',
            '-filter_script:v', str(select), '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24',
            '-f', 'rawvideo', '-']
    records = {}
    with sp.Popen(args, stdout=sp.PIPE) as proc:
        try:
            for i in ids:
                raw = proc.stdout.read(320*224*3)
                need(len(raw) == 320*224*3, 'keyframe missing')
                rgb = Image.frombytes('RGB', (320, 224), raw)
                factor = min(320/w, 224/h)
                x, y = int((320-w*factor)/2), int((224-h*factor)/2)
                file = directory/f'{i}.jpg'
                rgb.crop((x, y, 320-x, 224-y)).save(file, quality=94)
                records[i] = dict(frame=i, file=file.as_posix(), sha256=sha(file))
            need(not proc.stdout.read(1) and proc.wait() == 0, 'keyframe count')
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.kill()
    return [[records[i] for i in group] for group in picks]


def ingest(folder, window=None, manual=None, windows_only=False):
    """Run from a library directory. Every source needs a sibling <filename>.json."""
    root = Path.cwd()
    base = local(root, folder)
    need(base.is_dir() and (window or not windows_only), 'source directory / window')
    manual = {} if manual is None else manual
    paths = sorted(p.relative_to(root).as_posix() for p in base.rglob('*') if p.is_file()
                   and p.suffix.lower() in VIDEO)
    need(paths and isinstance(manual, dict) and manual.keys() <= set(paths), 'empty library or unknown cut source')
    sources, clips, seen = {}, {}, set()
    for name in paths:
        meta = source_meta(read(local(root, name+'.json')))
        path = checked(root, name, meta['sha256'])
        need(meta['sha256'] not in seen, 'duplicate footage, keep a single verified citation per original')
        seen.add(meta['sha256'])
        info = probe(path)
        rate = Q(info['fps'])
        if name in manual:
            cuts, method = manual[name], 'manual'
        elif windows_only:
            cuts, method = [], 'windows'
        else:
            count, cuts = detect(stream(path, 'scale=160:90:flags=fast_bilinear', (90, 160, 3)), rate)
            need(count == info['frames'], 'packet/decode count')
            method = 'opencv'
        spans = list(split(info['frames'], cuts, tick(window, rate) if window is not None else None))
        keys = keyframes(path, info, spans, Path('keys')/meta['sha256'])
        need(sha(path) == meta['sha256'], 'footage changed during ingest')
        sources[name] = dict(provenance=meta, profile=info, cuts=cuts, method=method)
        for span, previews in zip(spans, keys, strict=True):
            clips[clip_id(meta['sha256'], span)] = dict(file=name, span=span, keys=previews)
        print(name, method, len(cuts), 'cuts', len(spans), 'candidates', flush=True)
    save('corpus.json', dict(schema='footage/1', window=window, sources=sources, clips=clips))
    return clips


def encoder(kind, folder=MODEL):
    from onnxruntime import SessionOptions, InferenceSession
    options = SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    options.log_severity_level = 3
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    session = InferenceSession(str(folder/'onnx'/f'{kind}_model.onnx'), options, providers=['CPUExecutionProvider'])
    need(session.get_providers() == ['CPUExecutionProvider'], 'CPU only')
    if kind == 'text':
        from tokenizers import Tokenizer
        tokenizer = Tokenizer.from_file(str(folder/'tokenizer.json'))
        tokenizer.enable_padding(length=64, pad_id=0, pad_token='<pad>')
        tokenizer.enable_truncation(max_length=64)

    def run(value):
        if kind == 'text':
            ids = tokenizer.encode(unicodedata.normalize('NFC', value.strip().lower())).ids
            need(len(ids) == 64 and 1 in ids, 'tokenizer EOS / padding')
            inputs = {'input_ids': np.array([ids], np.int64)}
        else:
            with Image.open(value) as im:
                image = im.convert('RGB').resize((224, 224), Image.Resampling.BILINEAR)
                pixels = np.asarray(image, np.float32)/np.float32(127.5)-1
            inputs = {'pixel_values': np.ascontiguousarray(pixels.transpose(2, 0, 1)[None])}
        return unit(session.run(['pooler_output'], inputs)[0][0])
    return run


def unit(values):
    length = np.linalg.norm(values)
    need(length > 1.e-8 and np.isfinite(length), 'invalid embedding')
    return values/length


def verify_source(name, row):
    meta = source_meta(row['provenance'])
    need(read(local(Path.cwd(), name+'.json')) == meta, 'source record changed since ingest')
    checked('.', name, meta['sha256'])


def index():
    pin = weights()
    before = sha('corpus.json')
    library = read('corpus.json')
    need(library['schema'] == 'footage/1' and library['clips'], 'empty corpus')
    for path, row in library['sources'].items():
        verify_source(path, row)
    encode = encoder('vision')
    vectors = []
    for key, clip in library['clips'].items():
        src = library['sources'][clip['file']]['provenance']
        need(clip_id(src['sha256'], clip['span']) == key and clip['keys'], 'clip identity')
        features = [encode(checked('.', k['file'], k['sha256'])) for k in clip['keys']]
        vectors.append(unit(np.mean(features, axis=0)))
    need(sha('corpus.json') == before, 'corpus changed during indexing')
    np.save('embeddings.npy', np.stack(vectors), allow_pickle=False)
    record = dict(model=pin['model'], revision=pin['revision'], lock=sha(LOCK), corpus=before,
                  sha256=sha('embeddings.npy'), ids=list(library['clips']), precision='fp32', provider='CPU')
    save('index.json', record)
    return record


def terms(text):
    words = re.findall(r'[^\W_]+', unicodedata.normalize('NFC', text.casefold()))
    return set(words) | {a+' '+b for a, b in zip(words, words[1:], strict=False)}


def hybrid(query, scores, ids, tags):
    """Optional lexical tie-breaker. Always expose the visual ranking too."""
    need(isinstance(tags, dict) and tags.keys() <= set(ids) and all(known(s) for s in tags.values()),
         'tags must map known clip IDs to reviewed descriptions')
    if not tags:
        return scores
    words = terms(query)
    labels = [terms(tags.get(i, '')) for i in ids]
    count = Counter(word for label in labels for word in label)
    bonus = np.asarray([math.fsum(math.log((len(ids)+1)/(count[w]+1)) for w in words & label)
                        for label in labels])
    if np.ptp(bonus) < 1.e-8:
        return scores
    def z(a):
        return (a-a.mean())/max(float(a.std()), 1.e-6)

    return .7*z(scores)+.3*z(bonus)


def search(queries, limit=6, tags=None):
    pin = weights()
    info = read('index.json')
    need(sha('corpus.json') == info['corpus'] and info['lock'] == sha(LOCK) and
         info['provider'] == 'CPU' and info['precision'] == pin['precision'] and info['model'] == pin['model'] and
         pin['revision'] == info['revision'] and info['sha256'] == sha('embeddings.npy'), 'stale index')
    lib = read('corpus.json')
    clips = lib['clips']
    ids = info['ids']
    vectors = np.load('embeddings.npy', allow_pickle=False)
    need(ids == list(clips) and len(vectors) == len(ids) and vectors.ndim == 2 and
         vectors.dtype == np.float32 and np.isfinite(vectors).all(), 'invalid index')
    need(limit > 0 and queries and all(known(q) for q in queries), 'search query and limit')
    encode = encoder('text')
    verified = set()
    rows = []
    def top(values):
        return sorted(range(len(ids)), key=lambda k: (-float(values[k]), ids[k]))[:limit]

    for query in queries:
        scores = vectors @ encode(query)
        fused = hybrid(query, scores, ids, {} if tags is None else tags)
        visual, ranked = top(scores), top(fused)
        candidates = []
        for i in dict.fromkeys(ranked + visual):
            item = clips[ids[i]]
            name = item['file']
            src = lib['sources'][name]
            if name not in verified:
                verify_source(name, src)
                verified.add(name)
            for key in item['keys']:
                checked('.', key['file'], key['sha256'])
            candidates.append(dict(clip=ids[i], file=name, span=item['span'], fps=src['profile']['fps'],
                                   source=src['provenance']['source'], keys=[k['file'] for k in item['keys']],
                                   description=(tags or {}).get(ids[i]), cosine=float(scores[i]),
                                   visualRank=visual.index(i)+1 if i in visual else None,
                                   rank=ranked.index(i)+1 if i in ranked else None))
        rows.append(dict(query=query, candidates=candidates))
    return dict(index=sha('index.json'), corpus=info['corpus'], model=pin['revision'],
                review='REQUIRED', hybrid=bool(tags), results=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    setup = sub.add_parser('install')
    setup.add_argument('--fetch', action='store_true')
    setup.add_argument('--from-dir', type=Path)
    scanner = sub.add_parser('ingest')
    scanner.add_argument('folder')
    scanner.add_argument('--window', help='cap each proposal at this many seconds')
    scanner.add_argument('--windows-only', action='store_true')
    scanner.add_argument('--cuts', help='JSON object mapping file names to interior frame numbers')
    sub.add_parser('index')
    query = sub.add_parser('search')
    query.add_argument('queries', nargs='+')
    query.add_argument('--tags')
    query.add_argument('--limit', type=int, default=6)
    args = parser.parse_args()
    if args.action == 'install':
        print(weights(fetch=args.fetch, mirror=args.from_dir)['revision'], MODEL)
    elif args.action == 'ingest':
        clips = ingest(args.folder, args.window, read(args.cuts) if args.cuts else None, args.windows_only)
        print('corpus.json', len(clips), 'candidates')
    elif args.action == 'index':
        print('index.json', len(index()['ids']), 'embeddings')
    else:
        result = search(args.queries, args.limit, read(args.tags) if args.tags else None)
        save('candidates.json', result)
        for row in result['results']:
            print(row['query'])
            for item in row['candidates']:
                print(item['rank'], item['visualRank'], item['clip'], item['file'], item['span'])
        print('Review original frames and source before selecting. See candidates.json.')


if __name__ == '__main__':
    main()
