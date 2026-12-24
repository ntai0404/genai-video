"""Synthetic offline tests. Nothing in this file approves a production review."""
import base64
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import zipfile

import cv2
import numpy as np
from PIL import Image

from contracts import read, save, sha
import reference as ref
import reference_audio as audio
import reference_guard as guard
import reference_match as match
import reference_review as review
from test_support import accept, meta, plan, s, scratch, start


def fixture(path, silence=False):
    """Two textured static shots separated by one known cut at frame ten."""
    rng = np.random.default_rng(42)
    small = rng.integers(0, 150, (2, 12, 16, 3), dtype=np.uint8)
    small[0, :, :, 0] += 96
    small[1, :, :, 2] += 96
    frames = np.repeat(small, 8, axis=1).repeat(8, axis=2).repeat(10, axis=0)
    args = ['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-s', '128x96', '-pix_fmt', 'rgb24',
            '-r', '10', '-i', '-']
    if silence:
        args += ['-f', 'lavfi', '-i', 'anullsrc=r=16000:cl=mono:d=2', '-c:a', 'aac']
    sp.run([*args, '-c:v', 'libx264', '-crf', '10', '-pix_fmt', 'yuv420p', path],
           input=frames.tobytes(), check=True)


def form(folder):
    data = read(folder/'breakdown.json')
    fields = read(folder/'review-template.json')
    fields.update(reviewer='fixture only', boardsSeen=data['boards'],
                  momentsSeen=[m['sheet'] for m in data['moments']])
    for row in fields['shots']:
        row.update(seen='colour field', focus='centre', tech='code_render',
                   why='sharp edges', direction='draw a curve')
    if fields['listening']:
        fields['listening'][0]['heard'] = 'test silence'
    fields['beats'][0].update(title='change', point='contrast', sound='quiet')
    for k, row in fields['playbook'].items():
        row.update(observation=k+' at cut', rule='leave room', test='watch once')
    p = fields['plan']
    p.update(title='New clock', premise='Minutes skip')
    phase = p['phases'][0]
    phase.update(title='alarm', purpose='show the gap')
    phase['shots'][0].update(action='turn hand', engine='Pillow', direction='left to right',
                              audio='wait after question', seconds=2.5, pause=1, voice='Mấy giờ rồi?',
                              readHold=1.3, jokeHold=.8)
    return fields


class Local(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.addCleanup(setattr, s, 'root', s.root)
        self.addCleanup(setattr, s, 'here', s.here)
        self.home = Path(tmp.name).resolve()
        os.chdir(self.home)
        self.enterContext(patch.object(guard, 'ROOT', self.home/'runs/reference'))
        self.enterContext(patch.object(guard, 'PROJECT', self.home))
        self.src = self.home/'sample.mp4'
        self.case = guard.study('cut')

    def measure(self, **options):
        fixture(self.src)
        return ref.build('cut', self.src, **options)

    def complete(self):
        self.measure()
        return ref.review('cut', form(self.case))


class Reference(Local):
    def test_measure_cuts_and_layered_docs(self):
        data = self.measure()
        self.assertEqual(data['cuts'], [10])
        self.assertFalse(data['audio']['measured'])
        self.assertEqual([s['frames'] for s in data['shots']], [[0, 10], [10, 20]])
        for shot in data['shots']:
            a, b = shot['frames']
            self.assertEqual(shot['picks']['first'], a)
            self.assertEqual(shot['picks']['last'], b-1)
            self.assertGreater(shot['nearStill'], .8)
            self.assertTrue(shot['regions']['palette'])
            for f in shot['picks'].values():
                with Image.open(ref.thumb(self.case, f)) as pic:
                    self.assertEqual(pic.size, (128, 96))
        doc = (self.case/'VIDEO.md').read_text('utf8')
        self.assertIn('videomd: 1', doc)
        self.assertIn('```videomd-map', doc)
        self.assertIn('video/timeline.md', doc)
        self.assertEqual(read(self.case/'breakdown.json')['study'], 'cut')
        self.assertTrue((self.case/'video/shots/02.md').is_file())
        self.assertTrue((self.case/'group-01.jpg').is_file())
        self.assertFalse((self.case/'blueprint.json').exists())
        with self.assertRaisesRegex(ValueError, 'new study'):
            ref.build('cut', self.src)

    def test_optical_and_punch_zoom(self):
        img = np.random.default_rng(2).integers(0, 256, (208, 360), dtype=np.uint8)
        img = cv2.GaussianBlur(img, (5,5), .9)
        blown = cv2.warpAffine(img, cv2.getRotationMatrix2D((180,104), 0, 1.32), (360,208))
        self.assertAlmostEqual(ref.zoom(img, blown)['scale'], 1.32, delta=.02)
        self.assertIsNone(ref.zoom(img, img))
        moved = cv2.warpAffine(img, np.float32([[1,0,4],[0,1,-2]]), (360,208))
        self.assertTrue(np.allclose(ref.optical(img, moved)[:2], [4,-2], atol=.4))
        rgb = np.zeros((208,360,3), dtype=np.uint8)
        cv2.circle(rgb, (176,100), 46, (255,0,0), 5)
        self.assertTrue(ref.outlines(rgb))

    def test_refine_keeps_signals_history_and_validates_intervals(self):
        data = self.measure()
        prior = guard.hashes(guard.ledger(self.case))
        with patch.object(audio,'analyze',side_effect=AssertionError):
            out = ref.refine('cut','verified',[8,10])
        self.assertEqual(out['autoCuts'], data['cuts'])
        self.assertEqual(out['boundaries'], 'agent')
        folder = guard.study('verified')
        self.assertTrue(prior.issubset(guard.hashes(guard.ledger(folder,full=True))))
        self.assertEqual(sha(folder/match.BANK), sha(self.case/match.BANK))
        with self.assertRaises(ValueError):
            ref.refine('cut','bad',[9,5])
        self.assertFalse(guard.study('bad').exists())
        for name in ['../spill', '/out', 'a/b', '.tmp', 'C:unsafe', 'UPPER']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                guard.study(name)

    def test_moments_zoom_slow_and_form_invalidation(self):
        self.measure()
        stale = form(self.case)
        before = sha(self.case/'quarantine.json')
        m = ref.moment('cut', 7, 13, box=[0,0,64,48], slow=4)
        probe = ref.probe(self.case/m['clip'], picture=True)
        self.assertEqual((probe['frames'],ref.Q(probe['fps'])), (6,ref.Q(5,2)))
        self.assertIn(before,guard.forbidden())
        self.assertIn(m['sheet'], (self.case/'video/x-moments.md').read_text('utf8'))
        with self.assertRaisesRegex(ValueError,'stale'):
            ref.review('cut',stale)
        with self.assertRaises(ValueError):
            ref.moment('cut', 15, 21)
        b = ref.review('cut', form(self.case))
        self.assertIn(sha(self.case/m['clip']), b['quarantine'])
        with self.assertRaisesRegex(ValueError,'sealed'):
            ref.moment('cut', 2, 4)

    def test_foreign_srt_and_untimed_text(self):
        side = self.home/'dialogue.srt'
        side.write_text('1\n00:00:00,100 --> 00:00:00,700\nIs it?\n\n2\n00:00:01,000 --> 00:00:02,000\nYes, now.', 'utf-8-sig')
        with patch.object(audio,'transcribe',side_effect=AssertionError):
            data = self.measure(language='en', transcript=side)
        self.assertEqual(data['audio']['units'], 4)
        self.assertEqual(data['audio']['unitsPerSecond'], 2)
        self.assertIn('00:00:00.100 -->', (self.case/'video/transcript.vtt').read_text('utf8'))
        self.assertIn(sha(side), guard.forbidden())
        with self.assertRaisesRegex(ValueError,'SRT range'):
            audio.sidecar(side,1)
        txt = self.home/'voice.txt'
        txt.write_text('Trois petits chats.', 'utf8')
        row = audio.sidecar(txt,2)[0]
        self.assertIsNone(row['start'])
        with self.assertRaisesRegex(ValueError,'Vietnamese ASR'):
            audio.analyze(self.src,data['profile'],self.home,language='en',asr='pho')

    def test_vad_asr_route_without_model_download(self):
        fixture(self.src,silence=True)
        fake = self.home/'model'
        fake.write_bytes(b'stub')
        results = lambda x, model: [dict(text=model+' đọc rõ',start=0,end=2)]
        with patch.object(audio,'weights',return_value=fake), \
             patch.object(audio,'speech',return_value=[[.1,.6],[1.1,1.9]]), \
             patch.object(audio,'transcribe',side_effect=results) as calls:
            item = ref.build('cut', self.src, asr='both')['audio']
        self.assertEqual([c.args[1] for c in calls.call_args_list],['pho','viet'])
        self.assertEqual(item['alternate']['transcript'],'viet')
        self.assertEqual(item['pauses'],[[.6,1.1]])
        self.assertAlmostEqual(item['duty'],.65)
        self.assertEqual(item['layers']['mix']['attacks'],[])
        self.assertEqual(len(item['layers']['mix']['dbfs']),20)
        draft = form(self.case)
        draft['listening'] = []
        with self.assertRaisesRegex(ValueError,'listen'):
            ref.review('cut',draft)
        self.assertIn(sha(self.case/'listen.wav'),guard.forbidden())

    def test_silero_pin_offline_and_stem_provenance(self):
        spec = read(audio.LOCK)
        self.assertEqual(spec['sha256'],'9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6')
        self.assertEqual(spec['version'],read(audio.voice_asr.LOCK)['version'])
        mirror = self.home/spec['model']
        mirror.write_bytes(b'dummy')
        lock = self.home/'pin.json'
        save(lock,dict(spec,bytes=5,sha256=sha(mirror)))
        with patch.object(audio,'LOCK',lock), patch.object(audio,'CACHE',self.home/'models'), \
             patch.object(sp,'run',side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError,'--fetch'):
                audio.weights()
            file = audio.weights(fetch=True, mirror=self.home)
            self.assertEqual(audio.weights(),file)
            file.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'corrupt'):
                audio.weights()
            mirror.write_bytes(b'other')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                audio.weights(fetch=True,mirror=self.home)
        save(self.home/'stems.json',dict(source=sha(lock),method='fixture',
             layers={'vocals':dict(file=mirror.name,sha256='0'*64)}))
        with self.assertRaisesRegex(ValueError,'stem hash'):
            ref.source_files(lock,[],None,self.home/'stems.json')

    def test_asr_chunks_no_gap_engine_pin_and_partial_vad(self):
        x = np.zeros(51*audio.RATE+137,dtype=np.float32)
        for pho in (False,True):
            spans = list(audio.chunks(x,pho))
            self.assertEqual((spans[0][0],spans[-1][1]), (0,len(x)))
            self.assertTrue(all(b==c for (_,b),(c,_) in zip(spans,spans[1:])))
            self.assertTrue(all(b-a <= audio.RATE*(20 if pho else 16) for a,b in spans))
        engine = audio.voice_asr.VietASR.__new__(audio.voice_asr.VietASR)
        engine.pho = None
        with self.assertRaisesRegex(ValueError,'PhoWhisper'):
            engine.transcribe(x[:800],pho=True)
        with self.assertRaisesRegex(ValueError,'chunk length'):
            engine.transcribe(x)
        engine.engine = MagicMock()
        stream = engine.engine.create_stream.return_value
        stream.result.text = ' xin chào '
        self.assertEqual(engine.transcribe(x[:800]),'xin chào')
        runtime = MagicMock()
        runtime.VadModelConfig.return_value.silero_vad.window_size = 512
        detector = runtime.VoiceActivityDetector.return_value
        detector.empty.return_value = True
        with patch.object(audio,'weights',return_value='pin'), patch.object(audio.voice_asr,'runtime',return_value=runtime):
            self.assertEqual(audio.speech(x[:513]), [])
        self.assertEqual(detector.accept_waveform.call_count,2)
        detector.flush.assert_called_once()



class Direction(Local):
    def test_blueprint_budget_and_media_free_report(self):
        self.measure()
        draft = form(self.case)
        draft['headline'] = '<script>notTrusted()</script>'
        out = ref.review('cut',draft)
        self.assertEqual((out['units'],out['maxUnits'],out['seconds']),(3,6,2.5))
        self.assertEqual(set(out['principles']),set(review.RULES))
        self.assertNotIn('seen',json.dumps(out))
        self.assertNotIn('frames/',json.dumps(out))
        html = (self.case/'report.html').read_text('utf8')
        self.assertIn('&lt;script&gt;',html)
        self.assertNotIn('<script>notTrusted()',html)
        self.assertIn('Remake Plan',html)
        self.assertIn('frames/f0000000.jpg',html)
        self.assertTrue(set(out['quarantine']) < set(guard.snapshot(self.case)['quarantine']))

    def test_block_omitted_evidence_and_fake_certainty(self):
        data = self.measure()
        for key, bad in [('boardsSeen',[]),('shots',[]),('playbook',{}),('beats',[])]:
            with self.subTest(field=key), self.assertRaises(ValueError):
                ref.review('cut',dict(form(self.case),**{key:bad}))
        draft = form(self.case)
        draft['shots'][0]['certainty'] = 'VERIFIED'
        with self.assertRaisesRegex(ValueError,'hypothesis'):
            review.director(data,draft,draft['breakdown'])
        self.assertFalse((self.case/'review.json').exists())

    def test_limits_per_shot_and_no_source_pointers(self):
        self.measure()
        for field,value in [('voice','Một hai ba bốn năm sáu bảy'), ('pause',.7), ('readHold',.9),
                            ('jokeHold',.6),('direction','frames/f0000020.jpg'),('seconds',float('nan')),
                            ('clip','sample.mp4')]:
            draft = form(self.case)
            draft['plan']['phases'][0]['shots'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                ref.review('cut',draft)
        for rate in [3.79, 4.51]:
            draft = form(self.case)
            draft['plan']['pace'] = rate
            with self.assertRaisesRegex(ValueError,'VieNeu'):
                ref.review('cut',draft)

    def test_detect_mechanical_mapping_and_verbatim_words(self):
        self.measure()
        ref.refine('cut','four',[5,10,15])
        four = guard.study('four')
        draft = form(four)
        draft['plan']['phases'][0]['shots'] *= 4
        with self.assertRaisesRegex(ValueError,'mechanically'):
            ref.review('four',draft)
        line = 'Bầu trời trong xanh hôm nay'
        with self.assertRaisesRegex(ValueError,'copied'):
            review.no_copy(dict(words=line.upper()),dict(lines=[],alternate=dict(lines=[dict(text=line)])))

    def test_failed_report_leaves_a_retryable_study(self):
        self.measure()
        with self.assertRaisesRegex(ValueError,'before binding'):
            ref.bind({},'cut')
        before = sha(self.case/'quarantine.json')
        draft = form(self.case)
        draft['beats'][0]['show'] = [3]
        with self.assertRaisesRegex(ValueError,'beat images'):
            ref.review('cut',draft)
        self.assertEqual(before,sha(self.case/'quarantine.json'))
        self.assertFalse((self.case/'review.json').exists())
        ref.review('cut',form(self.case))
        guard.snapshot(self.case)

    def test_stale_source_and_tampered_measurements(self):
        self.measure()
        draft = form(self.case)
        self.src.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'input changed'):
            ref.review('cut',draft)
        (self.case/'group-01.jpg').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'evidence changed'):
            ref.opened('cut')


class Quarantine(Local):
    def test_relabelled_files_and_false_manifest_hash(self):
        self.measure()
        job = self.home/'job'
        cfg = plan(job)
        before = sha('settings.json')
        for file in [self.src,ref.thumb(self.case,0),self.case/'storyboard.jpg',self.case/'VIDEO.md']:
            shutil.copyfile(file,'prop.bin')
            cfg['rights']['prop.bin'] = dict(meta('prop.bin'),sha256='0'*64)
            with self.subTest(name=file.name), self.assertRaisesRegex(ValueError,'quarantine'):
                save('settings.json',cfg)
            with self.assertRaisesRegex(ValueError,'quarantine'):
                save('asset-manifest.json',dict(assets=[dict(path='prop.bin',sha256='1'*64)]))
            self.assertEqual(sha('settings.json'),before)
        with self.assertRaisesRegex(ValueError,'provenance'):
            save('settings.json',dict(rights={'scene.py':dict(parentHash=sha(self.src).upper())}))
        cfg['additional'] = ['prop.bin']
        cfg['rights']['prop.bin'] = meta('prop.bin')
        Path('settings.json').write_text(json.dumps(cfg),'utf8')
        with self.assertRaisesRegex(ValueError,'quarantine'):
            s.preview()
        self.assertFalse(Path('asset-manifest.json').exists())

    def test_reencodes_attachments_and_false_positive_control(self):
        self.measure()
        denied = guard.forbidden()
        p = ref.thumb(self.case,0)
        with Image.open(p) as im:
            im.resize((256,192)).save('renamed.png')
        sp.run(['ffmpeg','-v','error','-i',self.src,'-ss','0.4','-t','0.6',
                '-vf','scale=256:192','-c:v','libx264','clip.mp4'], check=True)
        payload = base64.b64encode(p.read_bytes()).decode()
        Path('inline.html').write_text('<img src="data:image/jpeg;base64,'+payload+'">')
        with zipfile.ZipFile('archive.bin','w') as z:
            z.write(p,'newname')
        for name in ['renamed.png','clip.mp4','inline.html','archive.bin']:
            with self.subTest(file=name), self.assertRaisesRegex(ValueError,'quarantine'):
                guard.check_file(Path(name),sha(name),denied)
        Image.new('RGB',(128,96),'black').save('blank.png')
        guard.check_file(Path('blank.png'),sha('blank.png'),denied)

    def test_audio_slice_and_gain_match_but_not_silence(self):
        # Numeric test vectors, independent of reference clips and ASR models.
        rng = np.random.default_rng(213)
        x = rng.normal(0,.15,2*audio.RATE).astype(np.float32)
        bank = self.home/match.BANK
        match.store(bank,[],[x])
        pools = ((bank,sha(bank)),)
        with self.assertRaisesRegex(ValueError,'audio match'):
            match.compare(match.audio_features(x[1600:17600]*.92,15),pools,'audio',bank)
        match.compare(match.audio_features(x[::-1],15),pools,'audio',bank)
        self.assertEqual(len(match.audio_features(np.zeros(len(x)))),0)
        edge = np.zeros(6400,dtype=np.float32)
        edge[-320:] = x[:320]
        impulse = self.home/'edge.npz'
        match.store(impulse,[],[edge])
        match.compare(match.audio_features(edge),((impulse,sha(impulse)),),'audio',bank)

    def test_bound_snapshot_detects_tamper_and_survives_restore(self):
        self.complete()
        config = ref.bind({},'cut')
        self.assertIn(sha(self.src),guard.forbidden(config))
        with patch.object(guard,'ROOT',None):
            self.assertRaisesRegex(ValueError,'provenance',guard.metadata,
                                   {'hash':sha(self.src)},guard.forbidden(config))
        broken = deepcopy(config)
        broken['reference']['quarantine'].remove(sha(self.src))
        with self.assertRaisesRegex(ValueError,'bind'):
            guard.forbidden(broken)
        save(self.case/'blueprint.json',{})
        with self.assertRaisesRegex(ValueError,'changed'):
            guard.forbidden(config)
        save(self.case/'quarantine.json',dict(study='cut',sources=[],files={}))
        with self.assertRaisesRegex(ValueError,'corrupted'):
            guard.forbidden()

    def production(self):
        self.complete()
        job = self.home/'job'
        settings = ref.bind(plan(job),'cut')
        save('settings.json',settings)
        start()
        accept()
        s.here = self.home/'tools'
        shutil.copytree(job/'tools',s.here)
        return job,s.here/'jobs/internal'

    def test_studio_clean_delivery_then_detect_undeclared_insert(self):
        job,dest = self.production()
        s.deliver([job],dest)
        package = dest/'revisions/r1/variants/main'
        manifest = s.verify(package)
        self.assertIn('tools/reference_guard.py',manifest['files'])
        self.assertIn('tools/reference_match.py',manifest['files'])
        self.assertTrue(set(manifest['files'].values()).isdisjoint(guard.forbidden()))
        leaked = 'tools/other.bin'
        shutil.copyfile(self.src,package/leaked)
        manifest['files'] = s.inventory(package)
        save(package/'manifest.json',manifest)
        with self.assertRaisesRegex(ValueError,'reference quarantine'):
            s.verify(package)

    def test_studio_blocks_reference_inserted_during_deliver(self):
        job,dest = self.production()
        original = shutil.copyfile
        def inject(src, dst, *args, **kwargs):
            if Path(src).name == 'artistic.md':
                src = self.src
            return original(src,dst,*args,**kwargs)
        with patch.object(shutil,'copyfile',side_effect=inject):
            with self.assertRaisesRegex(ValueError,'reference quarantine'):
                s.deliver([job],dest)
        self.assertFalse(dest.exists())
        self.assertFalse(dest.with_name('internal.pending').exists())
        self.assertFalse(list((self.home/'runs').glob('.delivery-*')))

    def test_gate_rescans_master_after_approval(self):
        job,dest = self.production()
        ref.build('later',job/'master.mp4',asr='none')
        with self.assertRaisesRegex(ValueError,'reference quarantine'):
            s.gate()
        with self.assertRaisesRegex(ValueError,'reference quarantine'):
            s.deliver([job],dest)
        self.assertFalse(dest.exists())



class Macro(Local):
    def full(self):
        self.full_path = self.home/'whole.mp4'
        # A 96 s CFR source with five audible-track inspection windows (declared silence).
        sp.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=128x96:rate=1:duration=96',
                '-f','lavfi','-i','anullsrc=r=16000:cl=mono:d=96','-map','1:a','-map','0:v',
                '-c:v','libx264','-crf','10',
                '-c:a','aac',self.full_path],check=True)
        sp.run(['ffmpeg','-v','error','-i',self.full_path,'-t','5','-an','-c:v','libx264','-crf','10',self.src],check=True)
        save('meta.json',dict(duration=96,title='Full example',chapters=[dict(start_time=60,title='Second act')]))
        Path('captions.srt').write_text('1\n00:01:10,100 --> 00:01:11,900\nKết thúc\n',encoding='utf8')

    def scan(self):
        self.full()
        with patch.object(audio,'speech',return_value=[]):
            d = ref.scan('whole',self.full_path,metadata=Path('meta.json'),captions=Path('captions.srt'))
        notes = read(guard.study('whole')/'macro-template.json')
        notes.update(reviewer='test',genre='Film commentary',category='film-review',boardsSeen=d['boards'],
                     appeal='reaction',reuse='edit rhythm',doNotReuse='source',voiceFinding='silence',
                     requiresFootage=False,target='Case study',
                     creative=[dict(role='new titles',method='typography')])
        for row in notes['rows']:
            row.update(dominant='FFRFT',finding='isolated reaction')
        for row in notes['listening']:
            row.update(heard='silence')
        return d,notes

    def test_full_source_first_even_when_only_an_intro_was_provided(self):
        self.full()
        with patch.object(ref,'signals',side_effect=AssertionError('micro ran early')):
            with self.assertRaisesRegex(ValueError,'BLOCKED'):
                ref.build('long',self.full_path)
            with self.assertRaisesRegex(ValueError,'duration'):
                ref.build('intro',self.src,metadata=Path('meta.json'))
            with self.assertRaisesRegex(ValueError,'related source'):
                ref.build('short',self.src,related=[self.full_path])
            with self.assertRaisesRegex(ValueError,'duration'):
                ref.scan('bad',self.src,metadata=Path('meta.json'))
        self.assertFalse(guard.study('bad').exists())

    def test_non_footage_format_and_independent_production_input(self):
        data,notes = self.scan()
        wide = guard.study('whole')
        digest = sha(wide/'breakdown.json')
        ledger = guard.ledger(wide,full=True)
        def assess(**options):
            return ref.macro.assess(data,dict(notes,**options),digest,ledger)
        # An optional graphics-led production is not forced to obtain movie footage.
        titles = [dict(row,dominant='TTTRR') for row in notes['rows']]
        good = assess(category='other',rows=titles)
        self.assertEqual(good['feasibilityVerdict']['status'],'PASS')
        self.assertTrue(all(a['origin']=='new' for a in good['requiredAssets']))
        for opt in (dict(category='other'),dict(category='anime-review',rows=titles),
                    dict(category='other',rows=titles,requiresFootage=True),
                    dict(approval=dict(internalExcerptConfirmed=False))):
            self.assertEqual(assess(**opt)['feasibilityVerdict']['status'],'BLOCKED')
        m = meta(self.full_path,origin='original',channel='user',kind='video',entity='Case study',
                 allowed=['excerpt'],license='UNKNOWN')
        with self.assertRaisesRegex(ValueError,'independent'):
            assess(approval=dict(file=str(self.full_path),provenance=m,internalExcerptConfirmed=True))

    def test_audio_strata_respect_video_origin_and_speech(self):
        samples = np.random.default_rng(10).normal(0,.1,audio.RATE*48).astype('f')
        with patch.object(audio,'pcm',return_value=samples):
            x,offset = audio.aligned(Path('mix.mp4'),dict(firstPTS=2,timeBase='1/2'),50,'2.25')
        self.assertEqual(offset,20000)
        np.testing.assert_array_equal(x[:offset],0)
        np.testing.assert_array_equal(x[offset:offset+len(samples)],samples)
        # Prefer the quieter speech over the louder non-speech material in the same stratum.
        for i in range(5):
            a = audio.RATE*(10*i+2)
            x[a:a+5*audio.RATE] *= .1
        regions = [[10*i+2,10*i+7] for i in range(5)]
        with patch.object(audio,'speech',return_value=regions):
            clips = ref.macro.voice_samples(self.home,x)
        self.assertEqual([c['at'] for c in clips],[2,12,22,32,42])
        self.assertTrue(all(c['speechSeconds']==5.0 for c in clips))

    def test_distribution_review_and_no_unrelated_excerpt(self):
        data,notes = self.scan()
        ids = [f for r in data['samples'] for f in r['frames']]
        self.assertEqual(len(set(ids)),80)
        self.assertLess(ids[0],2)
        self.assertGreater(ids[-1],93)
        self.assertEqual(len(data['voiceSamples']),5)
        self.assertGreater(data['voiceSamples'][-1]['at'],75)
        self.assertEqual(data['metadata']['chapters'][0]['title'],'Second act')
        self.assertEqual(sum(s['captionUnits'] for s in data['samples']),2)
        for patch_ in [dict(rows=notes['rows'][:-1]),dict(listening=notes['listening'][:1]),
                       dict(boardsSeen=[]),dict(scan='0'*64)]:
            with self.assertRaises(ValueError):
                ref.build('bad',self.src,scan_id='whole',macro_notes=dict(notes,**patch_))
        wrong = self.home/'unrelated.mp4'
        fixture(wrong)
        with self.assertRaisesRegex(ValueError,'does not match'):
            ref.build('other',wrong,scan_id='whole',macro_notes=notes)

    def test_block_without_footage_and_show_first_in_all_views(self):
        _,notes = self.scan()
        data = ref.build('cut',self.src,scan_id='whole',macro_notes=notes)
        self.assertEqual(data['macro']['feasibilityVerdict']['status'],'BLOCKED')
        ref.refine('cut','next',data['cuts'])
        folder = guard.study('next')
        plan = ref.review('next',form(folder))
        self.assertEqual(list(plan)[:3],['macroEssence','requiredAssets','feasibilityVerdict'])
        self.assertEqual(plan['macroEssence']['composition']['F']['percent'],60)
        self.assertTrue(plan['requiredAssets'][0]['required'])
        self.assertIsNone(plan['requiredAssets'][0]['verified'])
        self.assertIn(sha(self.full_path),plan['quarantine'])
        self.assertIn(sha(guard.study('whole')/'voice-05.wav'),plan['quarantine'])
        for name,after in [('VIDEO.md','## Đoạn'),('report.html','01 / Breakdown')]:
            doc = (folder/name).read_text('utf8')
            self.assertLess(doc.index('Macro Essence'),doc.index(after))
            self.assertLess(doc.index('BLOCKED'),doc.index(after))
        with self.assertRaisesRegex(ValueError,'BLOCKED'):
            ref.bind({},'next')

    def test_macro_evidence_is_live_and_recovery_needs_new_review(self):
        _, notes = self.scan()
        measured = ref.build('cut',self.src,scan_id='whole',macro_notes=notes)
        ref.review('cut',form(self.case))
        original = self.home/'quote.mp4'
        fixture(original)
        m = meta('quote.mp4',origin='original',channel='user',kind='video',entity='Case study',
                 allowed=['excerpt'],license='UNKNOWN')
        notes['approval'] = dict(file=str(original),provenance=m,internalExcerptConfirmed=True)
        # A new decision does not mutate the old sealed report or allow a weaker assessment.
        prior = sha(self.case/'blueprint.json')
        with self.assertRaisesRegex(ValueError,'macro decision'):
            ref.refine('cut','bypass',measured['cuts'],scan_id='whole',
                       macro_notes=dict(notes,category='other'))
        renewed = ref.refine('cut','renewed',measured['cuts'],scan_id='whole',macro_notes=notes)
        self.assertEqual(renewed['macro']['feasibilityVerdict']['status'],'PASS')
        self.assertEqual(sha(self.case/'blueprint.json'),prior)
        with self.assertRaisesRegex(ValueError,'BLOCKED'):
            ref.bind({},'cut')
        ref.review('renewed',form(guard.study('renewed')))
        guard.snapshot(guard.study('renewed'))
        (guard.study('whole')/'macro-01.jpg').write_bytes(b'altered')
        with self.assertRaisesRegex(ValueError,'changed'):
            guard.snapshot(guard.study('renewed'))

    def test_no_silent_substitution_uses_verified_video_and_grounding(self):
        _,notes = self.scan()
        original = self.home/'quote.mp4'
        fixture(original)
        m = meta('quote.mp4',origin='original',channel='user',kind='video',entity='Case study',
                 allowed=['excerpt'],license='UNKNOWN')
        approval = dict(file=str(original),provenance=m,internalExcerptConfirmed=True)
        ref.build('cut',self.src,scan_id='whole',macro_notes=dict(notes,approval=approval))
        out = ref.review('cut',form(self.case))
        self.assertEqual(out['feasibilityVerdict']['status'],'PASS')
        config = dict(rights={'quote.mp4':m})
        with self.assertRaisesRegex(ValueError,'No Silent'):
            ref.bind(config,'cut')  # manifest only
        use = dict(asset='quote.mp4',mode='supplied',operation='excerpt',kind='video',frames=[0,6],
                   sha256=m['sha256'],entity=m['entity'],edition=m['edition'])
        config['grounding'] = [use]
        good = ref.bind(config,'cut')
        brief = {k:v for k,v in good.items() if k!='rights'}
        row = dict(m, path='quote.mp4',id='quote.mp4')
        guard.manifest(self.home,[row],brief)
        for rows in ([],[dict(row,edition='wrong')],[dict(row,origin='generated')]):
            with self.assertRaisesRegex(ValueError,'BLOCKED'):
                guard.manifest(self.home,rows,brief)
        for bad in [dict(mode='creative'),dict(kind='image'),dict(edition='2'),dict(frames=[2,2])]:
            with self.assertRaisesRegex(ValueError,'BLOCKED'):
                guard.declarations(self.home,dict(good,grounding=[dict(use,**bad)]))
        with self.assertRaisesRegex(ValueError,'BLOCKED'):
            guard.package(self.home,[],dict(good,rights={'quote.mp4':dict(m,origin='generated')}))
        original.write_bytes(b'wrong source')
        with self.assertRaisesRegex(ValueError,'changed'):
            guard.declarations(self.home,good)


class AudioSequence(Local):
    def test_unrelated_take_and_mix_with_similar_envelopes(self):
        rng = np.random.default_rng(64)
        shape = np.repeat(np.linspace(.02,.4,100),320)
        x = rng.normal(size=len(shape))*shape
        bank = self.home/match.BANK
        match.store(bank,[],[x])
        pools = ((bank,sha(bank)),)
        fresh = rng.normal(size=len(x))*shape
        fresh[12000:12900] = x[12000:12900]  # isolated common attack, shorter than a window
        for q in (fresh, fresh*.6+rng.normal(size=len(x))*.04, x[::-1]):
            match.compare(match.audio_features(q),pools,'audio',bank)
        # An identical envelope without phase coherence is not the same waveform.
        scrambled = np.concatenate([v[::-1] for v in np.split(x,100)])
        match.compare(match.audio_features(scrambled),pools,'audio',bank)

    def test_cut_gain_reencode_and_arbitrary_grid_offset(self):
        rng = np.random.default_rng(608)
        x = rng.normal(0,.08,audio.RATE*3).astype('f')
        bank = self.home/match.BANK
        match.store(bank,[],[x*.8,x])
        for gain in (.03,.39,1.65):
            query = np.pad(x[3197:15314]*gain,(151,2170))
            audio.write_wav(Path('edit.wav'),query)
            with self.assertRaisesRegex(ValueError,'confirmed audio match'):
                match.check_media(Path('edit.wav'),sha('edit.wav'),((bank,sha(bank)),))

    def test_shared_low_band_with_independent_detail_is_not_a_copy(self):
        # A sustained common bass component can exceed .94 in three adjacent windows.
        # Fine structure is independent in the two recordings.
        rng = np.random.default_rng(712)
        axis = np.arange(16000)
        low = np.interp(axis,axis[::140],rng.normal(0,.1,len(axis[::140])))
        x,y = [low+rng.normal(0,.012,len(low)) for _ in range(2)]
        self.assertGreater(np.corrcoef(x,y)[0,1],.94)
        self.assertFalse(match.correlated(x,y,8000,8000))
        self.assertTrue(match.correlated(x*.08,x,8000,8000))

    def test_off_center_run_and_polarity_are_verified_at_one_lag(self):
        rng = np.random.default_rng(111)
        x = rng.normal(0,.03,16000).astype('f')
        # A loud onset near the edge. The matching run is not centred on its local peak.
        x[4712] = .8
        for gain in (.3,-.5):
            edited = rng.normal(0,.08,16000).astype('f')
            edited[2001:2001+match.SPAN] = x[4100:4100+match.SPAN]*gain
            self.assertTrue(match.correlated(edited,x,2613,4712))
            self.assertIsNotNone(match.audio_match(match.anchors(edited,query=True),match.anchors(x)))
            edited[2001+match.WINDOW:2001+2*match.WINDOW] *= -1
            self.assertIsNone(match.audio_match(match.anchors(edited,query=True),match.anchors(x)))

    def test_noncontiguous_or_separate_tracks_are_not_a_sequence(self):
        x = np.random.default_rng(15).normal(0,.15,16000).astype('f')
        bank = self.home/match.BANK
        # Same windows but in the wrong order, or straddling different tracks.
        k = match.WINDOW
        y = np.hstack([x[2*k:3*k],x[k:2*k],x[:k]])
        match.store(bank,[],[x,x[:4800],x[8400:]])
        for q in (y, np.hstack([x[3100:4800],x[8400:10100]])):
            match.compare(match.audio_features(q),((bank,sha(bank)),),'audio',bank)


if __name__ == '__main__':
    unittest.main()
