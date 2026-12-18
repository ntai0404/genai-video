"""Run only on disposable internal copies."""
from pathlib import Path
import tempfile,unittest,os,shutil
from unittest.mock import patch
from contracts import *
base=Path(__file__).resolve().parent
source=base/'jobs/dawn/revisions/r1/variants/main'
scratch=base.parent/'runs/v2'
scratch.mkdir(parents=True,exist_ok=True)
import studio as s
from test_support import plan,start,accept
class Gate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        work=Path(tmp.name)/'fresh'
        self.addCleanup(os.chdir,Path.cwd())
        plan(work)
        start()
        accept()
    def test_measurement(self):
        with patch.object(s,'cmd',side_effect=FileNotFoundError('ffmpeg')):
            with self.assertRaises(FileNotFoundError):s.qa()
        self.assertEqual(read('technical.json')['verdict'],'BLOCKED')
        with self.assertRaises(ValueError):s.gate()
    def test_incomplete_or_forged_measurements(self):
        # Even matching hashes must not make a partial or fabricated report valid.
        from copy import deepcopy
        original=read('technical.json')
        for observed in ({k:original['observed'][k] for k in ('decode','sources')},
                         dict(original['observed'],frames=999)):
            report=deepcopy(original)
            report['observed']=observed
            save('technical.json',report)
            notes=read('observations.json')
            notes['technical']=sha('technical.json')
            save('observations.json',notes)
            approval=read('approval.json')
            save('approval.json',dict(approval,technical=sha('technical.json'),observations=sha('observations.json')))
            with self.assertRaisesRegex(ValueError,'technical measurements'):s.gate()
            with self.assertRaisesRegex(ValueError,'technical measurements'):s.judge()
            self.assertFalse(passed(read('approval.json')))
    def test_art(self):
        save('observations.json',{'shots':['-']})
        with self.assertRaises(ValueError):s.judge()
        accept()
        f=Path('artistic.md')
        f.write_text(f.read_text(encoding='utf8').replace('PASS','FAIL'),encoding='utf8')
        with self.assertRaisesRegex(ValueError,'review hash'):s.gate()
    def test_approval(self):
        save('approval.json',dict(read('approval.json'),master='0'))
        with self.assertRaisesRegex(ValueError,'identity'):s.gate()
    def test_preview(self):
        save('preview.json',dict(read('preview.json'),status='FAIL'))
        with self.assertRaisesRegex(ValueError,'preview'):s.render()
    def test_loss(self):
        save('manifest.json',dict(files=s.inventory(s.root)))
        Path('scene.py').unlink()
        with self.assertRaisesRegex(ValueError,'inventory'):s.verify(s.root)
    def test_changed_while_rendering(self):
        old=sha('master.mp4')
        def mutate(*args):
            with open('scene.py','ab') as f:f.write(b' ')
            return s.Image.new('RGB',(160,100))
        with patch.object(s,'frame',mutate),patch.object(s,'production',lambda:None),patch.object(s.sys,'argv',['studio','render']):
            with self.assertRaisesRegex(ValueError,'changed during render'):s.render()
        self.assertEqual(old,sha('master.mp4'))
    def test_probe(self):
        p=read('brief.json')['profile']
        with self.assertRaisesRegex(ValueError,'encoder dimensions'):s.probe(dict(p,width=959))
        s.probe(p)
        self.assertTrue(Path('probe.mp4').stat().st_size>0)
if __name__=='__main__':unittest.main()
