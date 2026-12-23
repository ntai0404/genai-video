"""One offline HyperFrames composition -> the existing V0.2.1 silent picture input."""
import argparse
from copy import deepcopy
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import unquote, urlsplit
from uuid import uuid4

from contracts import Q, need, read, save, sha, tick
import hyperframes_runtime as rt

GPU_PROBE = rt.HERE / 'hyperframes-gpu.cjs'
SOURCE = 'hf'
PICTURE = 'picture.mp4'
RECEIPT = 'picture.receipt.json'
ENGINE = 'HyperFrames'
TEXT = {'.html', '.htm', '.svg', '.css', '.js', '.mjs', '.json'}
MEDIA = {'.mp4', '.mov', '.webm', '.avif', '.jpeg', '.jpg', '.png', '.webp', '.gif',
         '.ttf', '.woff', '.woff2', '.otf', '.wav', '.mp3', '.srt', '.vtt', '.txt', '.md'}
NOTICES = {'three': 'three-license.txt', 'lottie-web': 'lottie-license.md'}


def notice(name, item):
    if name.endswith('.ttf'):
        return name.split('-')[0].lower() + '-OFL.txt'
    return NOTICES.get(item.get('package'))


def vendor(names, folder):
    pins = rt.verify()['vendor']
    need(set(names) <= set(pins), 'unknown vendor, use ' + ', '.join(pins))
    folder.mkdir(exist_ok=True)
    rt.plain(folder)
    for name in dict.fromkeys(names + [notice(n, pins[n]) for n in names]):
        if name:
            path = folder / name
            if path.exists():
                rt.plain(path)
                need(sha(path) == pins[name]['sha256'], 'refusing to replace ' + name)
            else:
                with path.open('xb') as out:
                    out.write((rt.ROOT / 'vendor' / name).read_bytes())


def normalize(text):
    # Inspect the common escaped URL spellings in HTML, CSS, JSON and JS too.
    for _ in range(2):
        text = unquote(html.unescape(text)).replace(r'\/', '/')
    text = re.sub(r'\\(?:x([0-9a-f]{2})|u([0-9a-f]{4})|([0-9a-f]{1,6})\s?)',
                  lambda m: chr(min(0x10ffff, int(next(g for g in m.groups() if g), 16))), text, flags=re.I)
    return text.replace('\\', '/')


def reference(raw, file):
    value = normalize(raw.strip())
    if value.startswith('#'):
        return
    path = value.split('#', 1)[0].split('?', 1)[0]
    need(path and not path.startswith('/') and ':' not in path and '..' not in path.split('/')
         and all(ord(c) >= 32 for c in path), 'nonlocal path in ' + file.name)
    need((file.parent / path).is_file(), 'missing asset ' + path)


class Document(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.file, self.roots, self.fps = file, [], None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        need(tag not in ('base', 'iframe', 'object', 'embed') and
             (attrs.get('http-equiv') or '').lower() != 'refresh', 'external navigation')
        if tag == 'html':
            self.fps = attrs.get('data-fps')
        if 'data-composition-id' in attrs:
            self.roots.append(attrs)
        for key, value in attrs.items():
            if key in ('src', 'href', 'poster', 'xlink:href', 'data-composition-src', 'action', 'data-src'):
                reference(value or '', self.file)
            if key in ('srcset', 'imagesrcset'):
                for part in value.split(','):
                    reference(part.strip().split(' ')[0], self.file)


def inspect_text(file):
    text = file.read_text('utf-8-sig')
    # SVG namespaces are identifiers. They are not granted an exception as resource URLs.
    raw = re.sub(r'\bxmlns(?::xlink)?\s*=\s*["\']http://www\.w3\.org/(?:2000/svg|1999/xlink)["\']', '', text)
    raw = re.sub(r'createElementNS\(\s*["\']http://www\.w3\.org/2000/svg["\']', '', raw)
    decoded = normalize(raw)
    forbidden = (r'(?<![\w+.-])(?:https?|wss?|ftp|file|rtsp|javascript):|(?:^|["\x27\x60(=])\s*//[^\s/]|'
                 r'(?:^|["\x27\x60(=/])\s*\.\./|["\x27\x60][a-z]:/')
    need(not re.search(forbidden, decoded, re.I), 'network URL or outside file: ' + file.name)
    if file.suffix.lower() in ('.html', '.htm', '.svg', '.css'):
        for value in re.findall(r'@import\s*["\x27]([^"\x27]+)', text, re.I):
            reference(value, file)
        for value in re.findall(r'\burl\(\s*([^)]*?)\s*\)', text, re.I):
            if value.strip(' "\'').startswith('#'):
                continue
            reference(value.strip(' "\''), file)
    if file.suffix.lower() in ('.html', '.htm', '.svg'):
        doc = Document(file)
        doc.feed(text)
        doc.close()
        return doc


def inspect(folder, profile, pins):
    """Inspect the entire small author folder, before starting any browser or copying files."""
    need((folder / 'index.html').is_file(), 'create hf/index.html')
    hashes = {}
    for file in sorted(rt.files(folder)):
        key = file.relative_to(folder)
        need(all(not part.startswith('.') and part != 'node_modules' for part in key.parts)
             and file.suffix.lower() in TEXT | MEDIA, 'unexpected composition file ' + str(key))
        digest = hashes[key.as_posix()] = sha(file)
        if file.name == 'three.js' and digest == pins.get('three.min.js', {}).get('sha256'):
            raise ValueError('use the vendor name three.min.js')
        if file.name in pins:
            need(digest == pins[file.name]['sha256'], 'modified vendor ' + file.name)
            also = notice(file.name, pins[file.name])
            if also:
                need((file.parent / also).is_file(), 'missing notice ' + also)
        elif file.suffix.lower() in TEXT:
            doc = inspect_text(file)
            if key.as_posix() == 'index.html':
                need(doc.roots, 'missing data-composition-id')
                attrs = doc.roots[0]
                for k in ('width', 'height'):
                    need(type(profile[k]) is int and profile[k] > 0 and profile[k] % 2 == 0
                         and int(attrs['data-' + k]) == profile[k], 'composition ' + k)
                fps = Q(profile['fps'])
                need(1 <= fps <= 240 and all(Q(f) == fps for f in (doc.fps, attrs.get('data-fps')) if f),
                     'composition fps')
                duration = Q(profile['seconds'])
                need(tick(duration, fps) > 0 and abs(Q(attrs['data-duration']) - duration) < Q(1, 1000000),
                     'composition duration')
    need('index.html' in hashes, 'use the exact name index.html')
    need((folder / 'index.motion.json').is_file() == ('index.motion.json' in hashes),
         'use the exact name index.motion.json')
    if 'index.motion.json' in hashes:
        spec = read(folder / 'index.motion.json')
        need(spec.get('assertions') and isinstance(spec['assertions'], list)
             and abs(Q(str(spec['duration'])) - Q(profile['seconds'])) < Q(1, 1000000), 'motion assertions/duration')
    return hashes


def timing_warnings(folder, hashes, pins):
    """Authoring hints across local source files, not a claim of byte determinism."""
    text = '\n'.join((folder / name).read_text('utf-8-sig') for name in hashes
                     if Path(name).name not in pins and Path(name).suffix.lower()
                     in {'.html', '.htm', '.css', '.svg', '.js', '.mjs'})
    warnings = []
    if re.search(r'\b(?:Math\.random|Date\.now|performance\.now|requestAnimationFrame|setInterval)\s*\(', text):
        warnings.append('Use absolute seek time and seeded randomness, not a live clock')
    if re.search(r'(?:^|[;{\s"\x27])(?:animation|transition)(?:-[\w-]+)?\s*:\s*(?!none\b|\s)', text, re.I):
        warnings.append('Pause CSS animations and drive their time explicitly, remove transitions')
    if re.search(r'@font-face', text, re.I) and not re.search(r'\bfonts\.(?:load|ready)\b', text):
        warnings.append('Wait for the actual font weights before registering the timeline')
    if re.search(r'<img\b|\bnew\s+Image\s*\(', text, re.I) and not re.search(r'\.decode\s*\(', text):
        warnings.append('Await every local image.decode() before frame zero')
    if re.search(r'<video\b', text, re.I):
        warnings.append('Verify decoded video at first frame, cuts and end against source PTS')
    if re.search(r'(?:box|text)-shadow\s*:', text, re.I) and re.search(r'\btransform\b', text, re.I):
        warnings.append('Check raster stability of transformed shadows and text across two renders')
    if re.search(r'(?:translate|transform)[^;\n]*Math\.round\s*\(|Math\.exp\(\s*-delta\(', text):
        warnings.append('Keep slow transforms fractional and ease both attack and release')
    return warnings


def flags(action, profile, gpu, *, at=None, zoom=None, samples=9):
    mode = '--browser-gpu' if gpu else '--no-browser-gpu'
    if action == 'lint':
        return ['lint', SOURCE, '--json']
    if action in ('check', 'motion'):
        need(samples > 0, 'positive check samples')
        return ['check', SOURCE, mode, '--no-cache', '--json', '--samples', str(samples)]
    if action == 'snapshot':
        need(at and all(0 <= Q(v) < Q(profile['seconds']) for v in at.split(',')), 'snapshot time')
        cmd = ['snapshot', SOURCE, mode, '--json', '--at', at, '--no-end', '--output', 'frames']
        if zoom:
            cmd += ['--zoom', zoom, '--zoom-scale', '2']
        return cmd
    need(action == 'render', 'unknown action')
    return ['render', SOURCE, mode, '--fps', str(Q(profile['fps'])), '--workers', '1', '--quality', 'looks',
            '--crf', '16', '--refuse-outside-files', '--no-best-effort', '--output', 'render.mp4']


def audit_log(audit, action):
    events = [json.loads(line) for line in audit.read_text('utf8').splitlines()]
    need(any('guard' in row for row in events), 'offline preload missing')
    browsers = [row['gpu'] for row in events if 'browser' in row]
    need(browsers or action == 'lint', 'no guarded browser')
    blocked = [row for row in events if 'blocked' in row]
    need(all(action in ('check', 'motion') and row.get('optional') for row in blocked), 'blocked network request')
    # Some short-lived Chrome probes do not close the final JSON bracket. Inspect each complete event.
    logs = list(audit.parent.glob(audit.name + '.*.json'))
    requests = 0
    for log in logs:
        with log.open(encoding='utf8', errors='replace') as stream:
            for line in stream:
                if '"url"' in line and '"params"' in line:
                    try:
                        url = json.loads(line.rstrip().rstrip(','))['params'].get('url')
                    except (json.JSONDecodeError, KeyError):
                        continue
                    if url:
                        value = urlsplit(url)
                        need(value.scheme in ('data', 'blob', 'file', 'about') or
                             value.hostname in ('127.0.0.1', '::1', 'localhost'), 'browser requested external URL')
                        requests += 1
    # The WebGL probe only draws on about:blank. There is no navigation or local HTTP server.
    if action == 'gpu':
        need(logs and all(isinstance(read(log).get('events'), list) for log in logs), 'missing probe network log')
    else:
        need(action == 'lint' or requests, 'missing browser request evidence')
    return dict(gpuFlags=browsers, offlineRequests=requests, optionalDenied=blocked)


def require_hardware(data, chrome):
    """An ANGLE flag alone also succeeds with WARP/SwiftShader. Require a working D3D11 context."""
    for key in ('renderer', 'systemRenderer'):
        renderer = data.get(key) or ''
        need(not re.search(r'swiftshader|llvmpipe|softpipe|software|\bwarp\b|basic render|lavapipe', renderer, re.I),
             f'--browser-gpu fell back to software: {renderer}')
        need('ANGLE' in renderer and re.search(r'Direct3D11|D3D11', renderer, re.I),
             f'--browser-gpu cannot confirm hardware WebGL2: {renderer or "no renderer"}')
    need(data.get('webgl2') is True and data.get('status') == 'enabled'
         and data.get('chrome') == 'HeadlessChrome/' + chrome, '--browser-gpu context or Chrome unverified')


def require_gpu_flags(browsers):
    need(browsers and all('--use-angle=d3d11' in args and '--use-gl=angle' in args
                          and '--disable-software-rasterizer' in args
                          and not any('swiftshader' in a or a == '--disable-gpu' for a in args)
                          for args in browsers), 'expected hardware Chrome flags, refusing fallback')


def probe_gpu(stage, proof, chrome):
    audit = stage / 'gpu.network'
    try:
        result = subprocess.run([rt.ROOT / 'node.exe', GPU_PROBE], cwd=stage,
                                env=rt.environment(rt.ROOT, stage, audit), capture_output=True, timeout=16)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('--browser-gpu probe timed out after 16s, render cancelled') from exc
    (proof / 'gpu.stderr').write_bytes(result.stderr)
    need(result.returncode == 0, f'--browser-gpu probe failed, see {proof / "gpu.stderr"}')
    evidence = json.loads(result.stdout.decode('utf8'))
    evidence.update(audit_log(audit, 'gpu'))
    save(proof / 'gpu.json', evidence)
    need(evidence['offlineRequests'] == 0, 'unexpected GPU probe traffic')
    require_hardware(evidence, chrome)
    require_gpu_flags(evidence['gpuFlags'])
    print('WebGL2:', evidence['renderer'], flush=True)
    return sha(proof / 'gpu.json')


def check_result(action, data, motion):
    need(data.get('ok') is True and data['_meta']['version'] == rt.VERSION, 'CLI failure or unexpected version')
    if action in ('check', 'motion'):
        need(data.get('browserSkipped') is False and all(data[k]['ok'] for k in ('lint', 'runtime', 'layout')),
             'incomplete browser check')
        if motion:
            m = data['motion']
            need(m['ok'] and m['enabled'] and m['samples'] > 0 and not m['errorCount'], 'motion unverified')
    if action == 'snapshot':
        need(data.get('frames'), 'no snapshots')


def invoke(stage, proof, args, motion):
    kind = args[0]
    audit = stage / (kind + '.network')
    env = rt.environment(rt.ROOT, stage, audit)
    if '--browser-gpu' in args:
        env['GENAI_HF_REQUIRE_GPU'] = '1'
    t = time.monotonic()
    result = subprocess.run([rt.ROOT / 'node.exe', rt.ROOT / rt.CLI, *args], cwd=stage, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    elapsed = round(time.monotonic() - t, 3)
    for name, data in (('stdout', result.stdout), ('stderr', result.stderr)):
        (proof / (kind + '.' + name)).write_bytes(data)
    if result.returncode and '--browser-gpu' in args and audit.is_file():
        need('GPU fallback' not in audit.read_text('utf8'), 'GPU fallback during Chrome launch, render cancelled')
    need(result.returncode == 0, f'{kind} failed, see {proof}')
    evidence = audit_log(audit, kind)
    if '--browser-gpu' in args:
        require_gpu_flags(evidence['gpuFlags'])
    snapshots = []
    if kind != 'render':
        data = json.loads(result.stdout.decode('utf8'))
        check_result(kind, data, motion)
        if kind == 'check':
            evidence.update(motionSamples=data['motion']['samples'],
                            warnings={k: row.get('warningCount', 0) for k, row in data.items()
                                      if isinstance(row, dict) and row.get('warningCount')})
        if kind == 'snapshot':
            times = [float(t) for t in args[args.index('--at') + 1].split(',')]
            need(len(data['frames']) == len(times), 'incomplete snapshots')
            for row, at in zip(data['frames'], times):
                need(abs(row['time'] - at) <= .001, 'snapshot time mismatch')
                frame = Path(row['path'])
                need(frame.resolve().parent == stage / 'frames' and frame.is_file(), 'snapshot missing')
                snapshots.append(dict(at=at, path='frames/' + frame.name, sha256=sha(frame)))
            shutil.copytree(stage / 'frames', proof / 'frames')
            evidence['frames'] = snapshots
    if evidence.get('optionalDenied'):
        print('Offline: optional OpenCV face detector unavailable')
    print(kind, elapsed, 's', evidence.get('warnings', ''), flush=True)
    return dict(argv=args, elapsed=elapsed, stdout=sha(proof / (kind + '.stdout')),
                stderr=sha(proof / (kind + '.stderr')), **evidence)


def silent(source, dst, profile):
    """Keep the encoded picture. An embedded video must not contribute an accidental soundtrack."""
    import studio

    subprocess.run([rt.ROOT / 'ffmpeg.exe', '-nostdin', '-v', 'error', '-n', '-i', source,
                    '-map', '0:v:0', '-c:v', 'copy', '-an', '-map_metadata', '-1', '-movflags', '+faststart', dst],
                   check=True)
    n = tick(profile['seconds'], profile['fps'])
    studio.picture_preview(str(dst), profile, n, [])
    return n


def tool_hashes():
    return dict(lock=sha(rt.LOCK), wrapper=sha(__file__), guard=sha(rt.GUARD), gpuProbe=sha(GPU_PROBE),
                runtime=sha(rt.HERE / 'hyperframes_runtime.py'))


def run(action, plan, *, gpu=False, at=None, zoom=None, samples=9, expect_sha256=None):
    import studio

    folder = Path(SOURCE)
    pins = rt.locked()
    profile = {k: plan[k] for k in ('width', 'height', 'fps', 'seconds')}
    hashes = inspect(folder, profile, pins['vendor'])
    hints = timing_warnings(folder, hashes, pins['vendor'])
    for hint in hints:
        print('Timing:', hint, flush=True)
    motion = 'index.motion.json' in hashes
    need(action != 'motion' or motion, 'motion requires hf/index.motion.json')
    render = action == 'render'
    if expect_sha256 is not None:
        need(render and re.fullmatch('[0-9a-fA-F]{64}', expect_sha256), 'expected SHA-256 of picture.mp4')
        expect_sha256 = expect_sha256.lower()
    if render:
        need(not any(Path(p).exists() for p in (PICTURE, RECEIPT, 'preview.json', 'master.mp4', 'manifest.json')),
             'render in a fresh revision')
    commands = [flags(k, profile, gpu, at=at, zoom=zoom, samples=samples)
                for k in (['lint', 'check', 'render'] if render else [action])]
    installed = rt.verify()
    reports = Path('hf-proof')
    reports.mkdir(exist_ok=True)
    rt.plain(reports)
    proof = reports / (action + '-' + uuid4().hex[:12])
    proof.mkdir()
    print('Proof:', proof, flush=True)
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=rt.BASE) as tmp:
        stage = Path(tmp)
        # Only the inspected files, never the job, its voice profiles or local configuration.
        for key, digest in hashes.items():
            dest = stage / SOURCE / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / key, dest)
            need(digest == sha(dest), 'input changed during copy')
        code = tool_hashes()
        gpu_hash = probe_gpu(stage, proof, pins['browser']['version']) if gpu else None
        history = [invoke(stage, proof, cmd, motion) for cmd in commands]
        need(code == tool_hashes(), 'tool changed during render')
        report = dict(version=rt.VERSION, profile=profile, files=hashes, commands=history, proof=proof.name,
                      browser='hardware' if gpu else 'software', motion=motion, timingWarnings=hints, **code,
                      chrome=pins['browser']['version'], runtimeTree=installed['installedTree'], gpuEvidence=gpu_hash)
        if render:
            picture = stage / PICTURE
            n = silent(stage / 'render.mp4', picture, profile)
            need(inspect(folder, profile, pins['vendor']) == hashes, 'composition changed, render again')
            attempt = studio.attempt(ENGINE, rt.VERSION, PICTURE, 'offline composition, decoded every frame', start)
            attempt.update(sha256=sha(picture))
            report.update(attempt=attempt, frames=n, sha256=attempt['sha256'], codec='h264', pixelFormat='yuv420p',
                          audio=False, renderFps=round(n / history[-1]['elapsed'], 3))
            if expect_sha256 is not None:
                report['expectedSha256'] = expect_sha256
                save(proof / 'comparison.json', dict(expected=expect_sha256, actual=attempt['sha256']))
                need(attempt['sha256'] == expect_sha256, f'picture SHA-256 differs, see {proof / "comparison.json"}')
            save(stage / RECEIPT, report)
            # The staged pair has already passed the exact V0.2.1 import validator.
            picture.rename(PICTURE)
            (stage / RECEIPT).rename(RECEIPT)
        save(proof / 'result.json', report)
    return report


def verify_proof(rec, pins):
    # Reread the evidence in the author workspace before the studio seals the receipt.
    need(rec['browser'] in ('software', 'hardware') and rec['audio'] is False
         and (rec['codec'], rec['pixelFormat']) == ('h264', 'yuv420p'), 'receipt format')
    need(rec.get('expectedSha256', rec['sha256']) == rec['sha256'], 'receipt hash expectation')
    rt.check_tree(rec['runtimeTree'], pins)
    need(rec['chrome'] == pins['browser']['version']
         and all(rec.get(k) == h for k, h in tool_hashes().items()), 'receipt tool hashes')
    commands = rec['commands']
    check = commands[1]
    need(rec['motion'] is ('index.motion.json' in rec['files'])
         and (not rec['motion'] or check.get('motionSamples', 0) > 0), 'receipt motion')
    args = check['argv']
    need('--samples' in args and args[-1].isdigit(), 'receipt samples')
    gpu = rec['browser'] == 'hardware'
    for name, cmd in zip(('lint', 'check', 'render'), commands, strict=True):
        need(cmd['argv'] == flags(name, rec['profile'], gpu, samples=int(args[-1])), 'receipt flags')
    need(re.fullmatch('render-[0-9a-f]{12}', rec.get('proof', '')), 'receipt proof')
    proof = Path('hf-proof') / rec['proof']
    rt.plain(proof.parent)
    rt.plain(proof)
    rt.plain(proof / 'result.json')
    need(read(proof / 'result.json') == rec, 'receipt differs from render log')
    if 'expectedSha256' in rec:
        path = proof / 'comparison.json'
        rt.plain(path)
        need(read(path) == dict(expected=rec['expectedSha256'], actual=rec['sha256']), 'changed comparison')
    if gpu:
        path = proof / 'gpu.json'
        rt.plain(path)
        need(sha(path) == rec['gpuEvidence'], 'changed GPU evidence')
        data = read(path)
        need(not data['optionalDenied'] and data['offlineRequests'] == 0, 'unexpected GPU probe traffic')
        require_hardware(data, rec['chrome'])
        require_gpu_flags(data['gpuFlags'])
        for cmd in commands[1:]:
            require_gpu_flags(cmd['gpuFlags'])
    else:
        need(rec['gpuEvidence'] is None, 'unexpected GPU evidence')
    for cmd in commands:
        for key in ('stdout', 'stderr'):
            path = proof / (cmd['argv'][0] + '.' + key)
            rt.plain(path)
            need(sha(path) == cmd[key], 'changed log ' + path.name)


def bind(plan):
    """Return a new plan. Only register our generated files and exact locked vendor bytes."""
    p = deepcopy(plan)
    rt.plain(Path(RECEIPT))
    rt.plain(Path(PICTURE))
    rec = read(RECEIPT)
    need(rec['version'] == rt.VERSION and rec['lock'] == sha(rt.LOCK), 'receipt lock')
    need(rec['profile'] == {k: p[k] for k in ('width', 'height', 'fps', 'seconds')}
         and rec['frames'] == tick(p['seconds'], p['fps']),
         'receipt profile')
    need([r['argv'][0] for r in rec['commands']] == ['lint', 'check', 'render']
         and rec['attempt']['kind'] == ENGINE and rec['attempt']['version'] == rt.VERSION, 'missing render evidence')
    data = rt.locked()
    pins = data['vendor']
    verify_proof(rec, data)
    need(inspect(Path(SOURCE), p, pins) == rec['files'], 'stale composition')
    need(rec['sha256'] == rec['attempt']['sha256'] == sha(PICTURE) and rec['attempt']['sample'] == PICTURE,
         'stale picture')
    need(not any(k in p for k in ('engine', 'engines', 'picture')) and 'scene.py' not in p.get('visual', []),
         'conflicting picture source')
    rights = p.setdefault('rights', {})
    shots = ['s' + str(i) for i in range(1, len(p.get('cuts', [0, rec['frames']])))]
    p.update(engine=ENGINE, picture=PICTURE)
    p.setdefault('attempts', []).append(dict(rec['attempt'], shots=shots))
    visual = p.setdefault('visual', [])
    for path in [PICTURE, RECEIPT] + [SOURCE + '/' + k for k in rec['files']]:
        if path not in visual:
            visual.append(path)
        name = Path(path).name
        spec = pins.get(name, {})
        if path not in (RECEIPT, PICTURE) and not spec:
            continue  # Caller supplies real sources or declares exact session inputs in sound.score.
        need(path not in rights, 'conflicting receipt metadata ' + path)
        rights[path] = dict(
            kind='video' if path == PICTURE else 'support', entity=path,
            edition=spec.get('version', rt.VERSION), publisher=spec.get('package', 'Google Fonts' if spec else ENGINE),
            acquiredAt=rec['attempt']['at'], channel='local',
            origin='original' if spec and name != 'three.min.js' else 'generated',
            source=spec.get('url') or spec.get('source') or 'HyperFrames offline render / ' + RECEIPT,
            license=spec.get('license', 'UNKNOWN'), scope=['internal'], sha256=sha(path),
            evidenceLevel='VERIFIED', verdict='PASS')
    bindings = p.setdefault('shotAssets', {})
    for shot in shots:
        bindings[shot] = list(dict.fromkeys(bindings.get(shot, visual) + [PICTURE, RECEIPT]))
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='action', required=True)
    cmds.add_parser('install').add_argument('--fetch', action='store_true', help='provision cache, network allowed')
    cmds.add_parser('verify')
    cmds.add_parser('vendor').add_argument('names', nargs='+')
    for name in ('lint', 'check', 'motion', 'snapshot', 'render'):
        sub = cmds.add_parser(name)
        sub.add_argument('--plan', choices=('plan.json', 'settings.json'), default='plan.json')
        if name != 'lint':
            sub.add_argument('--browser-gpu', action='store_true')
        if name in ('check', 'motion', 'render'):
            sub.add_argument('--samples', type=int, default=9)
        if name == 'render':
            sub.add_argument('--expect-sha256', help='only publish picture.mp4 if its bytes match a known render')
        if name == 'snapshot':
            sub.add_argument('--at', required=True)
            sub.add_argument('--zoom')
    args = parser.parse_args()
    if args.action == 'install':
        return rt.install(args.fetch)
    if args.action == 'verify':
        verified = rt.verify()
        print('Verified', verified['version'], rt.ROOT, verified['installedTree'])
        return
    need(Path.cwd().is_relative_to(rt.BASE.parent) and not Path.cwd().is_relative_to(rt.BASE),
         'work in a job under runs/, outside the runtime')
    if args.action == 'vendor':
        return vendor(args.names, Path(SOURCE))
    run(args.action, read(args.plan), gpu=getattr(args, 'browser_gpu', False),
        at=getattr(args, 'at', None), zoom=getattr(args, 'zoom', None), samples=getattr(args, 'samples', 9),
        expect_sha256=getattr(args, 'expect_sha256', None))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit('HyperFrames: ' + str(exc))
