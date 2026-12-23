"""Self-contained footage fixtures. No model download, media service, or archived job writes."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from contracts import read, save, sha
import grounding
import montage as m
import montage_search as search
import studio
from test_support import base, scratch, start, accept, meta


def fixture(path, rate=10, width=160, height=90, count=30, hue=0):
    sp.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'testsrc2=s={width}x{height}:r={rate}',
            '-vf', f'hue=h={hue}', '-frames:v', str(count), '-c:v', 'libx264', '-crf', '12',
            '-pix_fmt', 'yuv420p', '-threads', '2', '-y', path], check=True)
    save(path+'.json', meta(path, origin='original', channel='user', kind='video', allowed=['excerpt']))


def hashes(path):
    data = sp.check_output(['ffprobe', '-v', 'error', '-show_packets', '-show_data_hash', 'sha256',
                            '-select_streams', 'v:0', '-show_entries', 'packet=data_hash', '-of', 'json', path])
    return [p['data_hash'] for p in json.loads(data)['packets']]


def pick(key, a=2, b=12, **options):
    return dict(clip=key, src=[a, b], traits='moving test pattern',
                review=dict(verdict='PASS', evidenceLevel='VERIFIED', finding='fixture range inspected'), **options)


def decisions(*shots):
    return dict(width=160, height=90, fps='10', shots=list(shots))


class Local(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.addCleanup(setattr, studio, 'root', studio.root)
        self.addCleanup(setattr, studio, 'here', studio.here)
        self.home = Path(tmp.name).resolve()
        self.lib = self.home/'library'
        self.job = self.home/'job'
        (self.lib/'raw').mkdir(parents=True)
        self.job.mkdir()
        os.chdir(self.lib)

    def ready(self, rate=10, width=160, height=90):
        fixture('raw/a.mp4', rate, width, height)
        clips = search.ingest('raw', manual={'raw/a.mp4': []})
        os.chdir(self.job)
        studio.root, studio.here = self.job, base
        return next(iter(clips))

    def test_wrong_hash_missing_identity_and_unknown_cuts(self):
        fixture('raw/a.mp4')
        original = read('raw/a.mp4.json')
        for change, error in [({'sha256': '0'*64}, 'changed'), ({'edition': 'UNKNOWN'}, 'provenance'),
                              ({'origin': 'generated'}, 'original'), ({'allowed': ['fit']}, 'transformation')]:
            save('raw/a.mp4.json', dict(original, **change))
            with self.assertRaisesRegex(ValueError, error):
                search.ingest('raw')
        save('raw/a.mp4.json', original)
        with self.assertRaisesRegex(ValueError, 'unknown cut'):
            search.ingest('raw', manual={'raw/b.mp4': []})
        with self.assertRaisesRegex(ValueError, 'path'):
            search.ingest('../')

    def test_detect_hard_cut_and_fallback_for_gradual_change(self):
        def pixels(values):
            return (np.full((90, 160, 3), i, dtype=np.uint8) for i in values)
        self.assertEqual(search.detect(pixels([20]*15+[200]*15), 10), (30, [15]))
        self.assertEqual(search.detect(pixels(range(0, 210, 7)), 10), (30, []))
        # A real encoded ramp with no abrupt step. Keep short windows even if there were no cuts.
        path = 'raw/dissolve.mp4'
        sp.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '160x90', '-r', '10',
                '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', path],
               input=b''.join(x.tobytes() for x in pixels(range(0, 210, 7))), check=True)
        save(path+'.json', meta(path, channel='local', origin='original', kind='video', allowed=['excerpt']))
        self.assertEqual(len(search.ingest('raw')), 1)
        self.assertEqual([v['span'] for v in search.ingest('raw', window='1').values()],
                         [[0, 10], [10, 20], [20, 30]])
        self.assertEqual(len(search.ingest('raw', window='1.5', windows_only=True)), 2)
        clips = search.ingest('raw', manual={path: [12, 19]})
        self.assertEqual([v['span'] for v in clips.values()], [[0, 12], [12, 19], [19, 30]])
        for c in clips.values():
            for k in c['keys']:
                self.assertEqual(k['sha256'], sha(k['file']))
        for cuts in ([1, 1], [3, 2], [0], [30], [1.5]):
            with self.assertRaisesRegex(ValueError, 'manual cuts'):
                list(search.split(30, cuts))

    def test_review_required_and_range_pinned(self):
        key = self.ready()
        denied = pick(key)
        denied['review']['verdict'] = 'BLOCKED'
        with self.assertRaisesRegex(ValueError, 'review'):
            m.plan(self.lib, decisions(denied))
        with self.assertRaisesRegex(ValueError, 'interval'):
            m.plan(self.lib, decisions(pick(key, 4, 31)))
        edl = m.plan(self.lib, decisions(pick(key)))
        edl['shots'][0]['src'] = [3, 13]
        save(m.EDL, edl)
        with self.assertRaisesRegex(ValueError, 'review'):
            m.render()
        self.assertFalse(Path(m.PICTURE).exists())

    def test_replace_rejects_review_already_bound_to_other_frames(self):
        key = self.ready()
        shot = m.plan(self.lib, decisions(pick(key)))['shots'][0]
        before = sha(m.EDL)
        changed = pick(key, 3, 13)
        changed['review'] = deepcopy(shot['review'])
        with self.assertRaisesRegex(ValueError, 'review'):
            m.plan(self.lib, changed, replace=1)
        self.assertEqual(sha(m.EDL), before)
        revised = m.plan(self.lib, pick(key, 3, 13), replace=1)
        self.assertNotEqual(revised['shots'][0]['review']['selection'], shot['review']['selection'])

    def test_damaged_cache_metadata_rebuilds_only_that_segment(self):
        key = self.ready()
        m.plan(self.lib, decisions(pick(key), pick(key, 14, 24)))
        first = m.render()
        row = first['parts'][1]
        side = Path('.segments')/(row['key']+'.json')
        for broken in ('{', '[]', json.dumps({'key': row['key'], 'sha256': row['sha256']})):
            with self.subTest(broken=broken):
                side.write_text(broken, encoding='utf-8')
                current = m.render()
                self.assertEqual([p['hit'] for p in current['parts']], [True, False])
                self.assertEqual(sha(m.PICTURE), first['sha256'])
                self.assertEqual(read(side)['reference'], row['reference'])

    def test_edit_one_shot_reuses_encoded_payloads_and_refuses_stale_media(self):
        key = self.ready()
        shots = [pick(key, i, i+9) for i in (0, 10, 20)]
        m.plan(self.lib, decisions(*shots))
        a = m.render()
        original = hashes(m.PICTURE)
        self.assertEqual(len(original), 27)
        self.assertFalse(any(row['hit'] for row in a['parts']))
        shots[1] = pick(key, 13, 22)
        before = read(m.EDL)
        with self.assertRaisesRegex(ValueError, 'shot number'):
            m.plan(self.lib, shots[1], replace=0)
        edl = m.plan(self.lib, shots[1], replace=2)
        self.assertEqual([a == b for a, b in zip(before['shots'], edl['shots'], strict=True)], [True, False, True])
        with self.assertRaisesRegex(ValueError, 'stale EDL'):
            m.bind({})
        b = m.render()
        edited = hashes(m.PICTURE)
        self.assertEqual([p['hit'] for p in b['parts']], [True, False, True])
        self.assertEqual(original[:9]+original[18:], edited[:9]+edited[18:])
        self.assertNotEqual(original[9:18], edited[9:18])
        self.assertEqual([p['sha256'] == q['sha256'] for p, q in zip(a['parts'], b['parts'], strict=True)],
                         [True, False, True])
        for p in b['parts']:
            self.assertEqual(sha(Path('.segments')/(p['key']+'.mp4')), p['sha256'])
        (Path('.segments')/(b['parts'][1]['key']+'.mp4')).write_bytes(b'corrupted')
        self.assertFalse(m.render()['parts'][1]['hit'])
        Path(edl['shots'][0]['file']).write_bytes(b'wrong source')
        with self.assertRaisesRegex(ValueError, 'changed'):
            m.render()

    def test_cut_fade_and_retimed_portrait_replay(self):
        key = self.ready(15)
        with self.assertRaisesRegex(ValueError, 'FPS'):
            m.plan(self.lib, decisions(pick(key)))
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            m.plan(self.lib, decisions(pick(key, 0, 3, retime='nearest'),
                                       pick(key, 12, 27, retime='nearest', transition=dict(kind='crossfade', frames=2))))
        d = decisions(pick(key, 0, 15, retime='nearest', crop=[8, 4, 144, 80]),
                      pick(key, 15, 30, retime='nearest', transition=dict(kind='crossfade', frames=3)))
        d.update(width=90, height=160)
        edl = m.plan(self.lib, d)
        self.assertEqual([m.frame_at(edl, edl['shots'][0], i) for i in range(5)], [0, 2, 3, 5, 6])
        m.render()
        x = m.bind({})
        self.assertEqual(x['cuts'], [0, 7, 10, 17])
        self.assertEqual(len(x['grounding']), 4)
        self.assertEqual(m.probe(m.PICTURE, picture=True)['frames'], 17)
        proof = self.proof(x)
        self.assertEqual(len(proof), 4)
        self.assertEqual(proof['footage-2-1']['metrics']['blend'], 'linear two-parent replay')

    def test_mixed_rates_and_replacing_one_parent_of_fade(self):
        fixture('raw/slow.mp4', rate=6, width=352, height=208, count=18)
        fixture('raw/normal.mp4', rate=10, width=320, height=180, hue=22)
        clips = search.ingest('raw', manual={'raw/slow.mp4': [], 'raw/normal.mp4': []})
        ids = {c['file']: k for k, c in clips.items()}
        normal, slow = ids['raw/normal.mp4'], ids['raw/slow.mp4']
        os.chdir(self.job)
        studio.root, studio.here = self.job, base
        fade = dict(kind='crossfade', frames=3)
        d = decisions(pick(normal, 0, 10), pick(slow, 0, 6, retime='nearest', transition=fade),
                      pick(normal, 17, 27))
        d.update(width=320, height=180)
        edl = m.plan(self.lib, d)
        self.assertEqual([m.frame_at(edl, edl['shots'][1], i) for i in range(10)],
                         [0, 0, 1, 2, 2, 3, 3, 4, 5, 5])
        a = m.render()
        self.assertEqual(m.bind({})['cuts'], [0, 7, 10, 17, 27])
        m.plan(self.lib, pick(slow, 6, 12, retime='nearest', transition=fade), replace=2)
        b = m.render()
        self.assertEqual([row['hit'] for row in b['parts']], [True, False, False, True])
        self.assertNotEqual(a['parts'][1]['sha256'], b['parts'][1]['sha256'])
        proof = self.proof(m.bind({}))
        self.assertEqual(len(proof), 5)
        self.assertEqual(proof['footage-3-1']['metrics']['count'], 7)

    def proof(self, x):
        docs = {'timeline': {'cues': []}, 'brief': dict(profile=x, grounding=x['grounding']),
                'asset-manifest': dict(assets=studio.assets(x))}
        return grounding.compare(m.PICTURE, docs)

    def test_studio_picture_route_and_archive(self):
        key = self.ready()
        m.plan(self.lib, decisions(pick(key)))
        m.render()
        x = m.bind(dict(job='proof', prompt='a short original clip', goal='keep motion', choice='footage edit'))
        save('settings.json', x)
        Path('storyboard.md').write_text('test fixture')
        start()
        self.assertEqual(sha('tools/montage.py'), sha(base/'montage.py'))
        accept()
        with self.assertRaisesRegex(ValueError, 'fresh revision'):
            m.render()
        self.assertEqual(read('technical.json')['observed']['sources']['footage-1-1']['metrics']['count'], 10)
        old = read(m.EDL)
        old['shots'][0]['src'] = [1, 11]
        save(m.EDL, old)
        with self.assertRaises(ValueError):
            studio.gate()

    def test_excluded_plate_is_also_verified_and_bound(self):
        key = self.ready()
        fixture('plate.mp4', width=60, height=48, count=10)
        overlay = dict(file='plate.mp4', sha256=sha('plate.mp4'), box=[0, 136, 60, 24],
                       provenance=meta('plate.mp4', kind='video'), reason='test lower third')
        d = dict(decisions(pick(key, framing='fit')), width=160, height=160, overlay=overlay)
        d['overlay']['box'][1] = 98
        m.plan(self.lib, d)
        m.render()
        x = m.bind({})
        res = self.proof(x)
        self.assertEqual(res['footage-1-1']['metrics']['visiblePixels'], 160*90-60*24)
        self.assertIn('compositeWorstMAE', res['footage-1-1']['metrics'])
        for field, value in [('offset', 3), ('exclude', [[0, 100, 60, 24]])]:
            bad = deepcopy(x)
            bad['grounding'][0][field] = value
            with self.assertRaisesRegex(ValueError, 'EDL grounding'):
                self.proof(bad)
        with self.assertRaisesRegex(ValueError, 'EDL grounding'):
            self.proof(dict(x, grounding=[]))
        Path('plate.mp4').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'changed'):
            m.bind({})

    def test_pins_require_explicit_fetch_and_verify_local_bytes(self):
        real = read(search.LOCK)
        self.assertEqual(real['revision'], 'dedd1e35000301332db9d8d769b3c0f9d5af72ad')
        self.assertEqual(real['precision'], 'fp32')
        self.assertEqual(real['files']['onnx/vision_model.onnx']['sha256'],
                         'c0573e3f4140c3a7c4e9cc5912bd6b26a033b46a6a8e8af26cbea262b163bcad')
        self.assertEqual(real['files']['onnx/text_model.onnx']['sha256'],
                         'baf12d941beabafafb14f7b4adb38dc15be18681b964a84410ec53d9d65e6293')
        mirror, target = self.home/'mirror', self.home/'weights'
        for name in real['files']:
            p = mirror/name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(name.encode())
            real['files'][name] = dict(bytes=p.stat().st_size, sha256=sha(p))
        save('test-lock.json', real)
        with patch.object(search, 'LOCK', Path('test-lock.json')), patch.object(search, 'urlopen') as network:
            with self.assertRaisesRegex(ValueError, 'fetch'):
                search.weights(target)
            search.weights(target, fetch=True, mirror=mirror)
            self.assertEqual(search.weights(target), real)
            for base_path in (target, mirror):
                (base_path/'tokenizer.json').write_bytes(b'X'*len('tokenizer.json'))
            with self.assertRaisesRegex(ValueError, 'corrupt'):
                search.weights(target)
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                search.weights(target, fetch=True, mirror=mirror)
            self.assertFalse(network.called)

    def test_hybrid_retains_visual_and_requests_review(self):
        ids = ['a', 'b', 'c', 'd']
        scores = np.array([.97, .96, .2, .1])
        tags = {'b': 'tàu lặn xanh blue submarine'}
        for text in ('tàu lặn', 'blue submarine'):
            self.assertEqual(np.argmax(search.hybrid(text, scores, ids, tags)), 1)
        self.assertEqual(np.argmax(search.hybrid('coral', scores, ids, tags)), 0)
        with self.assertRaisesRegex(ValueError, 'tags'):
            search.hybrid('coral', scores, ids, {'bogus': 'coral'})
        fixture('raw/a.mp4')
        clips = search.ingest('raw', manual={'raw/a.mp4': [15]})
        first = list(clips)[0]
        with patch.object(search, 'weights', return_value=read(search.LOCK)), \
             patch.object(search, 'encoder', return_value=lambda value: np.array([1., 0.], dtype=np.float32)):
            search.index()
            data = search.search(['tàu lặn', 'blue boat'], tags={first: 'tàu lặn blue boat'}, limit=1)
            self.assertEqual(data['review'], 'REQUIRED')
            self.assertEqual(data['results'][0]['candidates'][0]['clip'], first)
            self.assertFalse(Path(m.EDL).exists())
            old = Path('embeddings.npy').read_bytes()
            Path('embeddings.npy').write_bytes(old+b'X')
            with self.assertRaisesRegex(ValueError, 'stale index'):
                search.search(['boat'])
            Path('embeddings.npy').write_bytes(old)
            Path(clips[first]['keys'][0]['file']).write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'changed'):
                search.search(['boat'], tags={first: 'boat'})

    def test_rejects_changed_citation_and_mislabeled_index(self):
        fixture('raw/a.mp4')
        search.ingest('raw', manual={'raw/a.mp4': []})
        citation = read('raw/a.mp4.json')
        with patch.object(search, 'weights', return_value=read(search.LOCK)), \
             patch.object(search, 'encoder', return_value=lambda value: np.array([0., 1.], dtype=np.float32)):
            info = search.index()
            save('index.json', dict(info, precision='int8'))
            with self.assertRaisesRegex(ValueError, 'stale index'):
                search.search(['boat'])
            save('index.json', info)
            save('raw/a.mp4.json', dict(citation, edition='different cut'))
            with self.assertRaisesRegex(ValueError, 'source record changed'):
                search.search(['tàu lặn'])
            with self.assertRaisesRegex(ValueError, 'source record changed'):
                search.index()
            key = info['ids'][0]
            os.chdir(self.job)
            with self.assertRaisesRegex(ValueError, 'source record changed'):
                m.plan(self.lib, decisions(pick(key)))

    def test_vfr_and_mistagged_hdr_fail_closed(self):
        fixture('raw/a.mp4')
        real = sp.check_output
        def change(*args, **kw):
            data = json.loads(real(*args, **kw))
            data['packets'][1]['pts'] += 300
            return json.dumps(data)
        with patch.object(sp, 'check_output', side_effect=change), self.assertRaisesRegex(ValueError, 'VFR'):
            m.probe('raw/a.mp4')
        def hdr(*args, **kw):
            data = json.loads(real(*args, **kw))
            data['streams'][0]['color_transfer'] = 'smpte2084'
            return json.dumps(data)
        with patch.object(sp, 'check_output', side_effect=hdr), self.assertRaisesRegex(ValueError, 'SDR'):
            m.probe('raw/a.mp4')


if __name__ == '__main__':
    unittest.main()
