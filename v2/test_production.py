"""Isolated checks of the local route. Test approvals never leave runs/."""
from pathlib import Path
import os, tempfile, unittest, time
import numpy as np
from contracts import read,save,route,sha
from test_support import scratch, plan, start, accept, meta
import studio as s

class Production(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir,Path.cwd())
        self.addCleanup(setattr,s,'root',s.root)
        self.x=plan(Path(temp.name)/'fixture')

    def test_engine_evidence(self):
        for patch in [dict(engine='fictional'),dict(engines={'s1':'fictional'}),
                      dict(engines={'s99':'unused'}),dict(choice='x')]:
            save('settings.json',dict(self.x,**patch))
            with self.assertRaises(ValueError):s.preview()

    def test_exact_match(self):
        a=dict(name='plain',covers=['draw'],allowed=True,paid=False,quota='UNKNOWN',
               result='PASS',evidenceLevel='VERIFIED',native=False)
        b=dict(a,name='extra',native=True,covers=['draw','pose'],extraSteps=2)
        self.assertEqual(route([b,a],['draw']),'plain')
        self.assertEqual(route([b,a],['pose']),'extra')

    def test_engine_sample_and_review(self):
        self.picture()
        a=s.attempt('editor','1.0','picture.mp4','timeline',time.monotonic())
        a.update(shots=['s1'],sha256='0'*64)
        self.x.update(engine='editor',attempts=[a],intent={'static':True})
        save('settings.json',self.x)
        with self.assertRaisesRegex(ValueError,'operator sample'):s.preview()
        a['sha256']=sha('picture.mp4')
        save('settings.json',self.x)
        start()
        accept()
        self.assertIn('engine:s1',s.form()['checks'])
        self.assertEqual(read('capability-log.json')['attempts'][2]['by'],'operator')
        log=read('capability-log.json')
        log['attempts'][1]['kind']='fictional'
        save('capability-log.json',log)
        with self.assertRaisesRegex(ValueError,'capability evidence'):s.gate()

    def test_source_metric(self):
        from grounding import similarity
        rng=np.random.default_rng(404)
        a=rng.integers(0,256,(180,320,3),dtype=np.uint8)
        b=a.copy()
        b[:20]=b[:20,::-1]
        score=similarity(a,b)
        x,y=[c.astype(float)-c.mean(axis=(0,1)) for c in (a,b)]
        self.assertAlmostEqual(score['correlation'],(x*y).sum()/np.sqrt((x*x).sum()*(y*y).sum()),6)
        err=abs(a.astype(float)-b)
        self.assertAlmostEqual(score['mae'],err.mean(),4)
        self.assertAlmostEqual(score['badFraction'],(err.max(axis=2)>72).mean(),6)

    def test_language(self):
        self.assertEqual(s.config_docs(dict(self.x,language='en'))['language'],'en')

    def test_small_movement(self):
        for w,h in [(160,100),(320,180),(640,360),(1280,720)]:
            with self.subTest(width=w):
                save('settings.json',dict(self.x,width=w,height=h,seconds='3',fps='24' if w>160 else '12'))
                start()
                s.qa()
                self.assertLess(read('technical.json')['observed']['longestStill'],12)
        save('settings.json',dict(self.x,minimumKbps=999999))
        start()
        with self.assertRaisesRegex(ValueError,'bitrate'):s.qa()

    def picture(self):
        s.cmd('ffmpeg','-v','error','-f','lavfi','-i','color=navy:s=160x100:r=10:d=2',
              '-pix_fmt','yuv420p','-c:v','libx264','picture.mp4')
        self.x.update(picture='picture.mp4',visual=['picture.mp4'],seconds='2',
                      rights={'picture.mp4':meta('picture.mp4',kind='video')},
                      shotAssets={'s1':['picture.mp4']})
        self.x['grounding'][0]['asset']='picture.mp4'
        Path('scene.py').unlink()

    def test_still_intervals(self):
        self.picture()
        for intent in [{},{'static':[[0,5]]}]:
            save('settings.json',dict(self.x,intent=intent))
            start()
            with self.assertRaisesRegex(ValueError,'freeze'):s.qa()
        save('settings.json',dict(self.x,intent={'static':[[0,20]]}))
        start()
        accept()
        self.assertEqual(sha('picture.mp4'),sha('master.mp4'))
        self.assertNotIn('audio',s.form()['checks'])

    def test_changed_picture_stream(self):
        from unittest.mock import patch
        import shutil
        self.picture()
        save('settings.json',dict(self.x,intent={'static':True}))
        s.cmd('ffmpeg','-v','error','-f','lavfi','-i','color=green:s=160x100:r=10:d=2',
              '-pix_fmt','yuv420p','-c:v','libx264','other.mp4')
        copy=shutil.copyfile
        def substitute(source,target,*args,**kwargs):
            if str(target)=='visual.mp4':source='other.mp4'
            return copy(source,target,*args,**kwargs)
        with patch.object(s.shutil,'copyfile',side_effect=substitute):start()
        with self.assertRaisesRegex(ValueError,'picture stream changed'):s.qa()

    def test_profile_mismatch(self):
        self.picture()
        save('settings.json',dict(self.x,width=200))
        with self.assertRaisesRegex(ValueError,'picture profile'):s.preview()
        save('settings.json',dict(self.x,seconds='3'))
        with self.assertRaisesRegex(ValueError,'picture timeline'):s.preview()
        save('settings.json',dict(self.x,audio=dict(rate=44100,channels=2,codec='aac')))
        with self.assertRaisesRegex(ValueError,'unsupported audio'):s.preview()

    def test_stereo_and_sidecar(self):
        import sound
        t=np.arange(48000)/48000
        rng=np.random.default_rng(32)
        sound.write('mix.wav',rng.normal(0,.06,(len(t),2)))
        cue=dict(id='sub',start=0,end=len(t),rate=48000,text='Listen.')
        Path('en.srt').write_text(sound.subtitles([cue]),encoding='utf8')
        self.x.update(language='en',cues=[cue],subtitles={'mode':'sidecar','path':'en.srt'},
            audio=dict(rate=48000,channels=2,codec='aac',stems=[],syncMs=20,lufs=[-35,-10],truePeakMax=-1),
            additional=['mix.wav','en.srt'])
        self.x['rights'].update({'mix.wav':meta('mix.wav',kind='audio'),'en.srt':meta('en.srt',kind='text')})
        save('settings.json',self.x)
        start()
        accept()
        self.assertEqual(read('technical.json')['observed']['channels'],2)
        import grounding as g
        original=sound.pcm('mix.wav')
        g.audio('master.mp4','mix.wav',{'offset':0},cue)
        sound.write('mix.wav',original[:,::-1])
        with self.assertRaisesRegex(ValueError,'recording mismatch'):
            g.audio('master.mp4','mix.wav',{'offset':0},cue)
        with self.assertRaises(ValueError):sound.inspect(read('brief.json')['profile'],[dict(codec_name='aac',channels=2,sample_rate=48000)])
        Path('en.srt').write_text('out of date')
        with self.assertRaisesRegex(ValueError,'stale subtitle'):sound.inspect(read('brief.json')['profile'],[])

if __name__=='__main__':unittest.main()
