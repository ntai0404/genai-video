"""Hermetic controls. Stub only the optional renderer, use real FFmpeg and studio on disposable jobs."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from contracts import read, save, sha
import hyperframes as hf
import hyperframes_runtime as rt
import studio
from test_support import accept, meta, plan, scratch, start


HARDWARE_FLAGS = ['--use-gl=angle', '--use-angle=d3d11', '--disable-software-rasterizer']


class Offline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_package_and_asset_pins(self):
        data = rt.locked()
        deps = read(rt.NPM)['packages']['']['dependencies']
        self.assertEqual(deps, {'hyperframes': '0.10.63', 'three': '0.180.0', 'lottie-web': '5.13.0',
                                'gsap': '3.14.2', 'esbuild': '0.28.2'})
        self.assertEqual(data['license'], 'Apache-2.0')
        self.assertRegex(data['browser']['sha256'], r'^[0-9a-f]{64}$')
        self.assertRegex(data['treeSha256'], r'^[0-9a-f]{64}$')
        for name in ['gsap.min.js', 'three.min.js', 'lottie.min.js', 'BeVietnamPro-ExtraBold.ttf',
                     'IBMPlexMono-Medium.ttf']:
            self.assertRegex(data['vendor'][name]['sha256'], r'^[0-9a-f]{64}$')

    def test_only_two_exact_windows_trees(self):
        data = rt.locked()
        self.assertNotEqual(data['treeSha256'], data['treeWithoutSharpWasmSha256'])
        for key in ('treeSha256', 'treeWithoutSharpWasmSha256'):
            value = data[key]
            self.assertRegex(value, '^[0-9a-f]{64}$')
            self.assertEqual(value, rt.check_tree(value, data))
            changed = ('1' if value[0] == '0' else '0') + value[1:]
            with self.assertRaisesRegex(ValueError, 'modified offline runtime'):
                rt.check_tree(changed, data)

    def test_webgl_requires_working_hardware_even_with_angle(self):
        chrome = rt.locked()['browser']['version']
        renderer = 'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)'
        data = dict(renderer=renderer, systemRenderer=renderer, status='enabled',
                    webgl2=True, chrome='HeadlessChrome/' + chrome)
        hf.require_hardware(data, chrome)
        for bad in ('ANGLE (Vulkan SwiftShader Device)', 'ANGLE (Microsoft Basic Render Driver D3D11)',
                    'ANGLE (WARP, D3D11)', 'ANGLE (llvmpipe D3D11)', 'ANGLE (software D3D11)', None,
                    'ANGLE (unverified)'):
            for key in ('renderer', 'systemRenderer'):
                with self.subTest(renderer=bad, key=key), self.assertRaisesRegex(ValueError, 'browser-gpu'):
                    hf.require_hardware(data | {key: bad}, chrome)
        for change in ({'webgl2': False}, {'status': 'unavailable_software'}, {'chrome': 'other'}):
            with self.assertRaisesRegex(ValueError, 'unverified'):
                hf.require_hardware(data | change, chrome)

    def test_gpu_browser_cannot_fallback_after_probe(self):
        flags = HARDWARE_FLAGS
        hf.require_gpu_flags([flags])
        for bad in ([], [flags[:-1]], [flags, ['--use-angle=swiftshader']],
                    [flags + ['--disable-gpu']], [flags + ['--use-angle=swiftshader']]):
            with self.assertRaisesRegex(ValueError, 'fallback'):
                hf.require_gpu_flags(bad)

    def test_failed_or_stalled_probe_stops(self):
        chrome = rt.locked()['browser']['version']
        with patch.object(subprocess, 'run', side_effect=subprocess.TimeoutExpired('probe', 16)) as cmd:
            with self.assertRaisesRegex(ValueError, 'timed out'):
                hf.probe_gpu(self.folder, self.folder, chrome)
            self.assertEqual(cmd.call_args.kwargs['timeout'], 16)
            self.assertIn('GENAI_HF_AUDIT', cmd.call_args.kwargs['env'])
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, b'', b'no GL')):
            with self.assertRaisesRegex(ValueError, 'probe failed'):
                hf.probe_gpu(self.folder, self.folder, chrome)
            self.assertEqual((self.folder/'gpu.stderr').read_bytes(), b'no GL')

    def test_blank_gpu_page_still_needs_network_audit(self):
        audit = self.folder / 'audit'
        audit.write_text('{"guard":"loopback"}\n{"browser":"chrome","gpu":[]}\n', 'utf8')
        with self.assertRaisesRegex(ValueError, 'probe network log'):
            hf.audit_log(audit, 'gpu')
        log = self.folder / 'audit.1.json'
        log.write_text('{"events":[]}', 'utf8')
        self.assertEqual(0, hf.audit_log(audit, 'gpu')['offlineRequests'])
        log.write_text('{"params":{"url":"https://example.invalid/file"}}\n', 'utf8')
        with self.assertRaisesRegex(ValueError, 'external URL'):
            hf.audit_log(audit, 'gpu')

    def test_drift_in_npm_lock(self):
        changed = self.folder / 'changed.json'
        save(changed, read(rt.NPM) | {'intruder': 1})
        with patch.object(rt, 'NPM', changed), self.assertRaisesRegex(ValueError, 'npm lock'):
            rt.locked()

    def test_corrupt_or_missing_archive_never_fetches(self):
        with patch.object(rt, 'BASE', self.folder), patch('urllib.request.urlopen') as network:
            browser = rt.locked()['browser']
            name = browser['archive']
            with self.assertRaisesRegex(ValueError, 'missing offline'):
                rt.download(name, browser, False)
            (self.folder / 'downloads').mkdir()
            (self.folder / 'downloads' / name).write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError, 'archive hash'):
                rt.download(name, browser, True)
            network.assert_not_called()

    def test_transitive_code_and_browser_hash(self):
        for folder in ('node_modules', 'chrome-headless-shell-win64'):
            (self.folder / folder).mkdir()
        original = rt.tree(self.folder)
        f = self.folder / 'node_modules/tool.js'
        f.write_bytes(b'abc')
        self.assertNotEqual(original, rt.tree(self.folder))
        js = rt.tree(self.folder)
        (self.folder / 'chrome-headless-shell-win64/a.dll').write_bytes(b'abc')
        self.assertNotEqual(js, rt.tree(self.folder))

    def test_windows_junction_rejected_before_descent(self):
        # No OS privilege needed to exercise the reparse-point branch.
        with patch.object(Path, 'lstat') as lstat:
            lstat.return_value.st_file_attributes = rt.stat.FILE_ATTRIBUTE_REPARSE_POINT
            with self.assertRaisesRegex(ValueError, 'link or special'):
                list(rt.files(self.folder))

    def test_offline_environment(self):
        with patch.dict(os.environ, {'NODE_OPTIONS': 'injected', 'HTTPS_PROXY': 'x', 'API_TOKEN': 'x',
                                    'PRODUCER_BROWSER_GPU_MODE': 'hardware'}):
            env = rt.environment(self.folder, self.folder, self.folder / 'audit')
        self.assertIn('hyperframes-offline.cjs', env['NODE_OPTIONS'])
        self.assertTrue(all(k not in env for k in ('HTTPS_PROXY', 'API_TOKEN', 'PRODUCER_BROWSER_GPU_MODE')))
        for key in ('TEMP', 'PUPPETEER_CACHE_DIR', 'HYPERFRAMES_BROWSER_PATH', 'USERPROFILE'):
            self.assertTrue(Path(env[key]).is_relative_to(self.folder))

    def test_audit_requires_real_local_requests(self):
        audit = self.folder / 'audit'
        audit.write_text('{"guard":"loopback"}\n{"browser":"chrome","gpu":[]}\n', 'utf8')
        with self.assertRaisesRegex(ValueError, 'missing browser'):
            hf.audit_log(audit, 'check')
        log = self.folder / 'audit.123.1.json'
        log.write_text('{"params":{"url":"http://127.0.0.1:1234/"}}\n', 'utf8')
        self.assertEqual(1, hf.audit_log(audit, 'check')['offlineRequests'])
        log.write_text('{"params":{"url":"https://bad.invalid/"}}\n', 'utf8')
        with self.assertRaisesRegex(ValueError, 'external URL'):
            hf.audit_log(audit, 'render')

    def test_denied_detector_is_only_optional_for_check(self):
        audit = self.folder / 'audit'
        audit.write_text('{"guard":"loopback"}\n{"browser":"chrome","gpu":[]}\n'
                         '{"blocked":"cdn.jsdelivr.net","optional":true}\n', 'utf8')
        (self.folder / 'audit.1.json').write_text('{"params":{"url":"http://localhost/"}}\n', 'utf8')
        self.assertEqual(1, len(hf.audit_log(audit, 'check')['optionalDenied']))
        with self.assertRaisesRegex(ValueError, 'network request'):
            hf.audit_log(audit, 'render')


class Composition(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.addCleanup(setattr, studio, 'root', studio.root)
        self.addCleanup(setattr, studio, 'here', studio.here)
        x = plan(Path(tmp.name) / 'fresh')
        for k in ('visual', 'rights', 'shotAssets'):
            del x[k]
        x['grounding'][0]['asset'] = 'picture.mp4'
        self.p = x
        self.folder = Path('hf')
        self.folder.mkdir()
        self.index = self.folder / 'index.html'
        self.set_source()

    def set_source(self, body='', w=160, h=100):
        self.index.write_text(f'<html data-fps="10"><main data-composition-id="demo" data-width="{w}" '
                              f'data-height="{h}" data-duration="1">{body}</main></html>', encoding='utf8')

    def inspect(self):
        return hf.inspect(self.folder, self.p, rt.locked()['vendor'])

    def test_timing_warnings_exclude_locked_vendor_and_cover_local_sources(self):
        (self.folder / 'still.png').write_bytes(b'fixture')
        (self.folder / 'plate.mp4').write_bytes(b'fixture')
        (self.folder / 'clock.js').write_text('requestAnimationFrame(f); Math.random();', 'utf8')
        self.set_source('<style>@font-face{font-family:Be}.x{transition:all .1s; text-shadow:0 0 2px black}'
                        '</style><img src="still.png"><video src="plate.mp4" muted></video>'
                        '<script>elt.style.transform = "translateY(" + Math.round(y)</script>')
        warnings = hf.timing_warnings(self.folder, self.inspect(), {})
        for hint in ('clock', 'CSS', 'font', 'decode()', 'PTS', 'shadows', 'fractional'):
            self.assertTrue(any(hint in line for line in warnings), hint)
        self.set_source('<style>@font-face{font-family:Be}.x{transition: none}</style><img src="still.png">'
                        '<script>Promise.all([document.fonts.ready, img.decode()]).then(draw)</script>')
        self.assertEqual([], hf.timing_warnings(self.folder, self.inspect(), {'clock.js': {}}))

    def test_gpu_failure_prevents_cli_and_publication(self):
        with patch.object(rt, 'verify'), patch.object(rt, 'BASE', scratch), \
                patch.object(hf, 'probe_gpu', side_effect=ValueError('SwiftShader')), \
                patch.object(hf, 'invoke') as cli, self.assertRaisesRegex(ValueError, 'SwiftShader'):
            hf.run('render', self.p, gpu=True)
        cli.assert_not_called()
        self.assertFalse(Path(hf.PICTURE).exists())

    def test_all_aspects(self):
        for w, h in [(1280, 720), (720, 1280), (1080, 1080)]:
            self.set_source('<svg xmlns="http://www.w3.org/2000/svg"><use href="#a"/></svg>', w, h)
            self.p.update(width=w, height=h)
            self.assertEqual(self.inspect()['index.html'], sha(self.index))

    def test_geometry_timing_mismatch(self):
        for k, v in [('width', 158), ('height', 95), ('seconds', '1.1'), ('fps', '12')]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                hf.inspect(self.folder, dict(self.p, **{k: v}), {})

    def test_network_denied_before_invocation(self):
        for body in ['<link href="https://cdn.invalid/theme.css">', '<img src="//cdn.invalid/logo">',
                     '<script>fetch("hTTps://images.invalid/logo")</script>',
                     '<script src="https&colon;//cdn.invalid/script"></script>',
                     '<style>body{background:url(//cdn.invalid/x)}</style>',
                     '<video poster="http://localhost:8000/shot"></video>', '<base href="//bad.invalid">',
                     '<script>new WebSocket("wss://bad.invalid")</script>', '<meta http-equiv="refresh">',
                     '<img srcset="logo.png 1x, https://bad.invalid/img 2x">']:
            self.set_source(body)
            with self.subTest(html=body), patch.object(rt, 'verify') as verify, patch.object(hf, 'invoke') as invoke:
                with self.assertRaises(ValueError):
                    hf.run('render', self.p)
                verify.assert_not_called()
                invoke.assert_not_called()

    def test_escape_missing_or_outside(self):
        for src in ['../scene.py', '/scene.py', '%2e%2e%2fscene.py', '..\\outside', 'file:///x',
                    '%252E%252E%252Fx', 'C:/temp/x.png', 'missing.jpg', '\\\\server\\share\\source']:
            self.set_source(f'<img src="{src}">')
            with self.subTest(src=src), self.assertRaises(ValueError):
                self.inspect()

    def test_local_javascript_property_is_not_a_file_url(self):
        self.set_source('<script>const state = {profile:"demo", playlist:[]}</script>')
        self.assertIn('index.html', self.inspect())

    def test_nested_styles_and_script(self):
        p = self.folder / 'extra'
        p.mkdir()
        self.set_source('<link href="extra/main.css">')
        css = p / 'main.css'
        (p / 'ink.css').write_text('.ok{color:navy}')
        css.write_text('@import "ink.css";')
        self.assertIn('extra/ink.css', self.inspect())
        css.write_text('@import "../not-inside.css";')
        with self.assertRaises(ValueError):
            self.inspect()
        css.write_text('')
        (p / 'tool.js').write_text(r'const url = "https\u003a\/\/cdn.invalid/source"')
        with self.assertRaises(ValueError):
            self.inspect()

    def test_wrong_vendor_cannot_use_vendor_exemption(self):
        (self.folder / 'three.min.js').write_text('alert(1)')
        with self.assertRaisesRegex(ValueError, 'modified vendor'):
            self.inspect()

    def test_vendor_includes_notices_and_never_overwrites(self):
        root = Path('runtime')
        vendor = root / 'vendor'
        vendor.mkdir(parents=True)
        pins = {}
        for name in ('three.min.js', 'three-license.txt', 'BeVietnamPro-Medium.ttf', 'bevietnampro-OFL.txt'):
            asset = vendor / name
            asset.write_text(name, encoding='utf8')
            pins[name] = dict(rt.locked()['vendor'][name], sha256=sha(asset))
        with patch.object(rt, 'ROOT', root), patch.object(rt, 'verify', return_value={'vendor': pins}):
            names = ['three.min.js', 'BeVietnamPro-Medium.ttf']
            hf.vendor(names, self.folder)
            hf.vendor(names, self.folder)
            self.assertEqual(set(hf.inspect(self.folder, self.p, pins)), set(pins) | {'index.html'})
            (self.folder / 'three-license.txt').rename(self.folder / 'missing.txt')
            with self.assertRaisesRegex(ValueError, 'missing notice'):
                hf.inspect(self.folder, self.p, pins)
            first = self.folder / names[0]
            first.write_bytes(b'local change')
            with self.assertRaisesRegex(ValueError, 'refusing to replace'):
                hf.vendor(names, self.folder)
            self.assertEqual(first.read_bytes(), b'local change')

    def test_local_video_is_an_input(self):
        self.set_source('<video src="city.mp4" muted></video>')
        media = self.folder / 'city.mp4'
        media.write_bytes(b'identity only')
        self.assertEqual(self.inspect()['city.mp4'], sha(media))

    def test_motion_missing_empty_and_stale(self):
        with self.assertRaisesRegex(ValueError, 'motion requires'):
            hf.run('motion', self.p)
        for data in (dict(duration=1, assertions=[]), dict(duration=2, assertions=[{}])):
            save(self.folder / 'index.motion.json', data)
            with self.assertRaisesRegex(ValueError, 'motion assertions'):
                self.inspect()

    def test_software_and_hardware_flags(self):
        for gpu in (True, False):
            result = hf.flags('render', self.p, gpu)
            for k, expected in [('--workers', '1'), ('--quality', 'looks'), ('--crf', '16'), ('--fps', '10')]:
                self.assertEqual(result[result.index(k)+1], expected)
            self.assertTrue({'--refuse-outside-files', '--no-best-effort'} <= set(result))
            for kind in ('render', 'check', 'motion', 'snapshot'):
                cmd = hf.flags(kind, self.p, gpu, at='0.1')
                self.assertEqual('--browser-gpu' in cmd, gpu)
                self.assertEqual('--no-browser-gpu' in cmd, not gpu)

    def test_motion_and_zoom_commands(self):
        self.assertEqual(hf.flags('lint', self.p, False), ['lint', 'hf', '--json'])
        cmd = hf.flags('snapshot', self.p, False, at='0,0.5', zoom='#câu')
        self.assertEqual(cmd[cmd.index('--zoom')+1], '#câu')
        self.assertIn('--no-end', cmd)
        self.assertIn('--no-cache', hf.flags('motion', self.p, False))
        with self.assertRaises(ValueError):
            hf.flags('snapshot', self.p, False, at='1.0')

    def test_skipped_and_failed_motion_never_pass(self):
        valid = dict(ok=True, _meta=dict(version='0.10.63'), browserSkipped=False,
                     lint=dict(ok=True), runtime=dict(ok=True), layout=dict(ok=True),
                     motion=dict(ok=True, enabled=True, errorCount=0, samples=10))
        hf.check_result('check', valid, True)
        for data in [dict(valid, browserSkipped=True), dict(valid, ok=False), dict(valid, _meta={'version':'other'}),
                     *(dict(valid, motion={**valid['motion'], k: v}) for k, v in
                       [('enabled', False), ('errorCount', 1), ('samples', 0), ('ok', False)])]:
            with self.assertRaises(ValueError):
                hf.check_result('check', data, True)
        with self.assertRaises(ValueError):
            hf.check_result('snapshot', valid | {'frames': []}, False)

    def test_snapshot_receipt_and_argv(self):
        stage = Path.cwd()
        out = stage / 'proof'
        out.mkdir()

        def capture(cmd, **kw):
            self.assertIn('--zoom', cmd)
            self.assertEqual(kw['cwd'], stage)
            audit = Path(kw['env']['GENAI_HF_AUDIT'])
            audit.write_text('{"guard":"loopback"}\n{"browser":"chrome","gpu":[]}\n', 'utf8')
            (stage / (audit.name + '.1.json')).write_text('{"params":{"url":"http://localhost/"}}\n', 'utf8')
            frames = stage / 'frames'
            frames.mkdir()
            from PIL import Image
            Image.new('RGB', (8, 8)).save(frames / 'at.png')
            data = dict(ok=True, _meta=dict(version=rt.VERSION), frames=[dict(time=0.4, path=str(frames/'at.png'))])
            return subprocess.CompletedProcess(cmd, 0, json.dumps(data).encode(), b'')
        with patch.object(subprocess, 'run', side_effect=capture):
            result = hf.invoke(stage, out, hf.flags('snapshot', self.p, False, at='0.4', zoom='#title'), False)
        self.assertEqual(result['frames'][0]['sha256'], sha(out/'frames/at.png'))

    def render(self, failure=None, **options):
        real_run = subprocess.run
        def tool(args, **kw):
            if str(args[0]).endswith('ffmpeg.exe'):
                args = [shutil.which('ffmpeg'), *args[1:]]
            return real_run(args, **kw)

        def fake(stage, proof, cmd, motion):
            self.assertTrue(motion)
            self.assertFalse((stage / 'scene.py').exists())
            if failure == cmd[0]:
                raise ValueError('rejected ' + failure)
            if cmd[0] == 'render':
                # Real mux with an audio track that must not reach picture.mp4.
                studio.cmd('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=160x100:d=1:r=10',
                           '-f', 'lavfi', '-i', 'sine=d=1', '-c:v', 'libx264', '-c:a', 'aac', stage / 'render.mp4')
                if failure == 'mutate':
                    self.set_source('changed during render')
            logs = {}
            for suffix in ('stdout', 'stderr'):
                log = proof / (cmd[0] + '.' + suffix)
                log.write_bytes(b'fixture')
                logs[suffix] = sha(log)
            flags = [HARDWARE_FLAGS] if '--browser-gpu' in cmd else []
            return dict(argv=cmd, elapsed=1.0, motionSamples=30, gpuFlags=flags, **logs)
        save(self.folder / 'index.motion.json', dict(duration=1, assertions=[
            dict(kind='staysInFrame', selector='main')]))
        verified = rt.locked()
        verified['installedTree'] = verified['treeSha256']
        with patch.object(rt, 'verify', return_value=verified), patch.object(rt, 'BASE', scratch), \
                patch.object(subprocess, 'run', side_effect=tool), patch.object(hf, 'invoke', side_effect=fake):
            return hf.run('render', self.p, **options)

    def test_byte_comparison_never_publishes_mismatch(self):
        with self.assertRaisesRegex(ValueError, 'expected SHA'):
            hf.run('render', self.p, expect_sha256='wrong')
        with self.assertRaisesRegex(ValueError, 'SHA-256 differs'):
            self.render(expect_sha256='f' * 64)
        self.assertFalse(Path(hf.PICTURE).exists())
        self.assertFalse(Path(hf.RECEIPT).exists())
        comparison = read(next(Path('hf-proof').glob('render-*/comparison.json')))
        self.assertNotEqual(comparison['actual'], comparison['expected'])
        result = self.render(expect_sha256=comparison['actual'].upper())
        self.assertEqual(result['sha256'], result['expectedSha256'])
        self.assertEqual(hf.bind(self.p)['picture'], hf.PICTURE)
        save(Path('hf-proof')/result['proof']/'comparison.json', {})
        with self.assertRaisesRegex(ValueError, 'changed comparison'):
            hf.bind(self.p)

    def test_bind_requires_untouched_hardware_proof(self):
        def probe(stage, proof, chrome):
            renderer = 'ANGLE (Intel Iris Xe Direct3D11, D3D11)'
            path = proof / 'gpu.json'
            save(path, dict(chrome='HeadlessChrome/' + chrome, webgl2=True, renderer=renderer,
                            systemRenderer=renderer, status='enabled', gpuFlags=[HARDWARE_FLAGS],
                            optionalDenied=[], offlineRequests=0))
            return sha(path)
        with patch.object(hf, 'probe_gpu', side_effect=probe):
            result = self.render(gpu=True)
        self.assertEqual(hf.bind(self.p)['picture'], hf.PICTURE)
        path = Path('hf-proof') / result['proof'] / 'gpu.json'
        self.assertEqual(result['gpuEvidence'], sha(path))
        save(path, read(path) | {'renderer': 'SwiftShader'})
        with self.assertRaisesRegex(ValueError, 'changed GPU evidence'):
            hf.bind(self.p)

    def test_import_and_gate(self):
        rec = self.render()
        self.assertEqual(['lint', 'check', 'render'], [r['argv'][0] for r in rec['commands']])
        self.assertFalse(rec['audio'])
        self.assertEqual(rec['frames'], 10)
        self.assertEqual(len(studio.picture_preview('picture.mp4', self.p, 10, [0, 9])), 2)
        x = hf.bind(self.p)
        self.assertIn('picture.receipt.json', x['shotAssets']['s1'])
        self.assertNotIn('hf/index.html', x['rights'])
        with self.assertRaisesRegex(ValueError, 'provenance'):
            studio.assets(x)
        for name in ['hf/index.html', 'hf/index.motion.json']:
            x['rights'][name] = meta(name)
        save('settings.json', x)
        start()
        accept()
        self.assertIn('engine:s1', studio.form()['checks'])
        from audio_preview import video_hash
        self.assertEqual(video_hash('master.mp4'), video_hash('picture.mp4'))
        self.set_source('after approval')
        with self.assertRaises(ValueError):
            studio.gate()

    def test_external_image_provenance_and_shot_selection_survive_bind(self):
        from PIL import Image
        source = 'hf/mark.png'
        Image.new('RGB', (80, 80), '#306498').save(source)
        self.set_source('<img src="mark.png">')
        self.p.update(cuts=[0, 4, 10], shotAssets={'s1': [], 's2': [source]})
        self.render()
        x = hf.bind(self.p)
        self.assertNotIn(source, x['rights'])
        self.assertNotIn(source, x['shotAssets']['s1'])
        self.assertIn(source, x['shotAssets']['s2'])
        self.assertEqual(x['attempts'][-1]['shots'], ['s1', 's2'])
        for name in ['hf/index.html', 'hf/index.motion.json']:
            x['rights'][name] = meta(name)
        with self.assertRaisesRegex(ValueError, 'provenance'):
            studio.assets(x)
        original = meta(source, kind='image', origin='original', channel='user', license='UNKNOWN')
        self.p['rights'] = {source: original}
        updated = hf.bind(self.p)
        self.assertEqual(updated['rights'][source], original)
        self.assertNotIn('picture', self.p)
        x['rights'][source] = original
        self.assertEqual(next(a for a in studio.assets(x) if a['path'] == source)['origin'], 'original')
        Path(source).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'stale composition'):
            hf.bind(self.p)

    def test_reject_changed_tools_while_rendering(self):
        initial = hf.tool_hashes()
        with patch.object(hf, 'tool_hashes', side_effect=[initial, initial | {'guard': 'modified'}]):
            with self.assertRaisesRegex(ValueError, 'tool changed'):
                self.render()
        self.assertFalse(Path(hf.PICTURE).exists() or Path(hf.RECEIPT).exists())

    def test_failure_cannot_leave_a_picture(self):
        for step in ['lint', 'check', 'render', 'mutate']:
            with self.subTest(failure=step), self.assertRaises(ValueError):
                self.render(step)
            self.assertFalse(Path(hf.PICTURE).exists() or Path(hf.RECEIPT).exists())

    def test_stale_source_and_picture(self):
        self.render()
        with self.assertRaisesRegex(ValueError, 'fresh revision'):
            hf.run('render', self.p)
        self.set_source('a different composition')
        with self.assertRaisesRegex(ValueError, 'stale composition'):
            hf.bind(self.p)
        self.set_source()
        Path(hf.PICTURE).write_bytes(b'replaced')
        with self.assertRaisesRegex(ValueError, 'stale picture'):
            hf.bind(self.p)

    def test_bind_rechecks_render_options_and_proof(self):
        self.render()
        for key in ('outside', 'worker', 'browser', 'codec', 'motion', 'guard', 'proof', 'duration'):
            with self.subTest(key=key):
                original = read(hf.RECEIPT)
                rec = read(hf.RECEIPT)
                cmd = rec['commands'][-1]['argv']
                if key == 'outside':
                    cmd.remove('--refuse-outside-files')
                elif key == 'worker':
                    cmd[cmd.index('--workers') + 1] = '9'
                elif key == 'browser':
                    rec['browser'] = 'hardware'
                elif key == 'codec':
                    rec['audio'] = True
                elif key == 'motion':
                    rec['commands'][1]['motionSamples'] = 0
                elif key == 'guard':
                    rec['guard'] = '0' * 64
                elif key == 'proof':
                    rec['proof'] = '../wrong'
                else:
                    rec['commands'][-1]['elapsed'] = 2
                save(hf.RECEIPT, rec)
                try:
                    with self.assertRaises(ValueError):
                        hf.bind(self.p)
                finally:
                    save(hf.RECEIPT, original)
        log = next(Path('hf-proof').glob('render-*/check.stdout'))
        log.write_bytes(b'replaced')
        with self.assertRaisesRegex(ValueError, 'log'):
            hf.bind(self.p)

    def test_motion_denied_and_profile_bound(self):
        self.render()
        with self.assertRaisesRegex(ValueError, 'receipt profile'):
            hf.bind(self.p | {'seconds': '2'})
        with self.assertRaisesRegex(ValueError, 'conflicting picture'):
            hf.bind(self.p | {'visual': ['scene.py']})
        rec = read(hf.RECEIPT)
        rec['commands'].pop(1)
        save(hf.RECEIPT, rec)
        with self.assertRaisesRegex(ValueError, 'render evidence'):
            hf.bind(self.p)

    def test_hyperframes_kit_helper_license_offline_and_determinism(self):
        kit = rt.HERE / 'hyperframes-kit.js'
        self.assertTrue(kit.is_file())
        text = kit.read_text('utf8')
        for token in ('MIT License', 'Copyright (c) 2026 Crazy Mei', '2bb84a4',
                      'createRng', 'sceneWindow', 'bindTimeline'):
            self.assertIn(token, text)
        shutil.copy2(kit, self.folder / 'hyperframes-kit.js')
        self.set_source('<script src="hyperframes-kit.js"></script>')
        hashes = self.inspect()
        self.assertEqual(hashes['hyperframes-kit.js'], sha(kit))
        self.assertEqual([], hf.timing_warnings(self.folder, hashes, rt.locked()['vendor']))
        node = shutil.which('node')
        if node:
            script = (
                "const fs = require('fs'), vm = require('vm');"
                "const sandbox = { window: {} }; sandbox.globalThis = sandbox; sandbox.self = sandbox;"
                "vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), sandbox);"
                "const k = sandbox.HyperFramesKit;"
                "const a = k.createRng('scene-1'), b = k.createRng('scene-1');"
                "const s1 = Array.from({length: 5}, () => a());"
                "const s2 = Array.from({length: 5}, () => b());"
                "if (JSON.stringify(s1) !== JSON.stringify(s2)) process.exit(2);"
                "if (k.Easing.easeOutCubic(0) !== 0 || k.Easing.easeOutCubic(1) !== 1) process.exit(3);"
                "if (k.noise2D(1.5, 2.5, 9) !== k.noise2D(1.5, 2.5, 9)) process.exit(4);"
                "const w = k.sceneWindow(2.0, 1.0, 3.0, 0.5, 0.5);"
                "if (!w.active || Math.abs(w.p - 0.5) > 1e-9 || w.alpha !== 1) process.exit(5);"
                "let seen = [];"
                "const fakeGsap = { timeline: () => ({ to: (o, cfg) => { o.t = 0.5; cfg.onUpdate(); } }) };"
                "k.bindTimeline(fakeGsap, 2, t => seen.push(t), 'film');"
                "if (JSON.stringify(seen) !== JSON.stringify([0.5, 0]) || !sandbox.window.__timelines.film) process.exit(6);"
            )
            res = subprocess.run([node, '-e', script, str(kit)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == '__main__':
    unittest.main()
