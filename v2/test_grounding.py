"""Isolated controls, never publish test jobs. See also media_check.py and audit_r1.py."""
import copy
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from contracts import *
from test_support import plan, start, accept, scratch, meta
import studio as s
import grounding as g


class Grounding(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir,Path.cwd())
        self.addCleanup(setattr,s,'here',s.here)
        self.addCleanup(setattr,s,'root',s.root)
        self.home=Path(temp.name)
        self.x=plan(self.home/'work',mode='authentic')

    def reject(self,x,message):
        save('settings.json',x)
        with self.assertRaisesRegex(ValueError,message):s.preview()

    def test_retrieval_and_no_generated_fallback(self):
        failure=HTTPError('https://example.org','404','Not Found',None,None)
        with patch('grounding.build_opener') as op:
            op.return_value.open.side_effect=failure
            with self.assertRaises(HTTPError):g.acquire('image','https://example.org/missing','out.png')
        Path('fake.jpg').write_text('<html>Error page</html>')
        with self.assertRaisesRegex(ValueError,'HTML'):g.acquire('image','fake.jpg','out.png')
        with self.assertRaisesRegex(ValueError,'source hash'):g.acquire('image','mark.png','out.png','0')
        self.assertFalse(Path('out.png').exists())
        x=self.x
        self.reject(dict(x,grounding=[]),'coverage')
        self.reject(dict(x,required=['mark','missing']),'coverage')
        x['rights']['mark.png'].update(channel='session',origin='generated',license='licensed')
        self.reject(x,'original required')

    def test_manifest_present_but_wrong_master(self):
        for replacement in ["    pass","    im.paste(ImageOps.mirror(icon),(60,10))",
                            "    im.paste(ImageOps.mirror(icon) if i==7 else icon,(60,10))"]:
            with self.subTest(replacement=replacement):
                p=Path('scene.py')
                raw=p.read_text()
                p.write_text(raw.replace('    im.paste(icon,(60,10))',replacement))
                x=self.x
                x['rights']['scene.py']=meta('scene.py')
                save('settings.json',x)
                start()
                self.assertEqual(read('asset-manifest.json')['assets'][1]['sha256'],sha('mark.png'))
                with self.assertRaisesRegex(ValueError,'differs at frame'):s.qa()
                self.assertEqual(read('technical.json')['verdict'],'FAIL')
                with self.assertRaises(ValueError):s.gate()
                p.write_text(raw)

    def test_identity_and_shot(self):
        for k in ['entity','edition','sha256']:
            x=copy.deepcopy(self.x)
            x['grounding'][0][k]='wrong'
            self.reject(x,'source mismatch')
        self.reject(dict(self.x,shotAssets={'s1':['scene.py']}),'shot binding')
        x=self.x
        x['grounding'][0]['operation']='mirror'
        self.reject(x,'transformation')

    def test_unknown_rights_internal_only(self):
        x=self.x
        self.reject(dict(x,rights={}),'explicit provenance')
        for k in ['source','publisher','entity','edition','origin','channel','acquiredAt']:
            y=copy.deepcopy(x)
            del y['rights']['mark.png'][k]
            self.reject(y,'provenance')
        self.reject(dict(x,usage='distribution'),'distribution scope')
        for a in x['rights'].values():
            for k in ('license','rightsEvidence','credit','scope','allowed','bundle'):
                a.pop(k)
        save('settings.json',x)
        start()
        accept()
        rows=read('asset-manifest.json')['assets']
        self.assertTrue(all(r['license']=='UNKNOWN' for r in rows))
        for a in rows:
            with self.assertRaises(ValueError):permitted(a,'distribution')
        s.here=self.home/'tools'
        shutil.copytree(s.root/'tools',s.here)
        dest=s.here/'jobs/internal'
        s.deliver([s.root],dest)
        package=dest/'revisions/r1/variants/main'
        m=s.verify(package)
        self.assertEqual((m['scope'],m['publication']),('internal','NOT_ASSESSED'))
        save(package/'manifest.json',dict(m,scope='public'))
        with self.assertRaisesRegex(ValueError,'internal package'):s.verify(package)

    def test_structured_decisions_and_staleness(self):
        start()
        accept()
        original=read('observations.json')
        for status,level in [('FAIL','VERIFIED'),('BLOCKED','NOT_TESTED'),('PASS','INFERRED'),('PASS','NOT_TESTED')]:
            notes=copy.deepcopy(original)
            notes['checks']['required:mark'].update(verdict=status,evidenceLevel=level,
                finding='A long and detailed observation of the wrong arrow at the center of the image.')
            save('observations.json',notes)
            with self.assertRaises(ValueError):s.judge()
            with self.assertRaises(ValueError):s.gate()
            self.assertFalse(passed(read('approval.json')))
        for placeholder in ('x',' X ','…',''):
            notes=copy.deepcopy(original)
            notes['checks']['brief']['finding']=placeholder
            save('observations.json',notes)
            with self.assertRaisesRegex(ValueError,'placeholder'):s.judge()
            with self.assertRaises(ValueError):s.gate()
        for key in ['source','frame','verdict','evidenceLevel']:
            notes=copy.deepcopy(original)
            notes['checks']['required:mark'].pop(key)
            save('observations.json',notes)
            with self.assertRaises(ValueError):s.judge()
        for key in ['brief','shot:s1','required:mark']:
            notes=copy.deepcopy(original)
            del notes['checks'][key]
            save('observations.json',notes)
            with self.assertRaisesRegex(ValueError,'coverage'):s.judge()
        save('observations.json',original)
        s.judge()
        for f in ['mark.png','settings.json','observations.json','technical.json','revision.json','frames.jpg','master.mp4','tools/grounding.py']:
            p=Path(f)
            raw=p.read_bytes()
            p.write_bytes(raw+b' ')
            with self.subTest(f=f),self.assertRaises(ValueError):s.gate()
            p.write_bytes(raw)
        s.gate()
        # Even an updated approval hash cannot attest to a fabricated source comparison.
        report=read('technical.json')
        report['observed']['sources']={}
        save('technical.json',report)
        save('approval.json',dict(read('approval.json'),technical=sha('technical.json')))
        with self.assertRaisesRegex(ValueError,'source evidence'):s.gate()

    def test_negative_preview(self):
        s.preview()
        save('preview-review.json',dict(read('preview-review.json'),finding='Detailed observation with sufficient characters for the old check',
             verdict='FAIL',evidenceLevel='VERIFIED'))
        with self.assertRaisesRegex(ValueError,'FAIL'):s.approve()
        with self.assertRaises(ValueError):s.render()

    def test_user_upload_and_delivery(self):
        self.x['grounding'][0]['mode']='supplied'
        save('settings.json',self.x)
        start()
        accept()
        s.here=self.home/'tools'
        shutil.copytree(s.root/'tools',s.here)
        dest=s.here/'jobs/test'
        s.deliver([s.root],dest)
        s.verify(dest/'revisions/r1/variants/main')
        save('observations.json',{})
        with self.assertRaises(ValueError):s.deliver([s.root],dest.parent/'invalid')
        self.assertFalse((dest.parent/'invalid').exists())

    def test_derivation(self):
        x=self.x
        shutil.copyfile('mark.png','copy.png')
        x['additional']=['copy.png']
        x['rights']['copy.png']=meta('copy.png',origin='derived',license='permission',parent='mark.png',
                                     parentHash=sha('mark.png'),operation='fit',kind='image')
        save('settings.json',x)
        s.preview()
        x['rights']['copy.png']['parentHash']='tampered'
        self.reject(x,'stale parent')

    def test_original_creative(self):
        plan(self.home/'original')
        start()
        accept()
        self.assertEqual(read('technical.json')['observed']['sources'],{})


class VideoGrounding(unittest.TestCase):
    """Adjacent frames are deliberately similar enough for the old spatial thresholds."""

    def setUp(self):
        import numpy as np
        temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        y, x = np.indices((90, 160))
        base = np.stack((x, 2*y, 210-x), axis=-1).astype('uint8')
        self.frames = np.stack([base+i for i in range(20)])
        self.source = self.write('source', self.frames)
        self.use = dict(id='pan', kind='video', mode='authentic', box=[0, 0, 160, 90],
                        frames=[0, 12], offset=4)

    def write(self, name, frames):
        import subprocess
        path = self.folder/(name+'.mkv')
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'bgr24',
                        '-s', '160x90', '-r', '10', '-i', '-', '-c:v', 'ffv1', '-pix_fmt', 'bgr0', path],
                       input=frames.tobytes(), check=True)
        return path

    def test_neighbor_not_just_similarity(self):
        master = self.write('correct', self.frames[4:16])
        self.assertGreater(g.similarity(self.frames[4], self.frames[5])['correlation'], .99)
        result = g.visual(master, self.source, self.use, '10')
        self.assertEqual(result['offsetCosts']['0'], 0)
        for offset in (3, 5):
            with self.assertRaisesRegex(ValueError, 'frame offset'):
                g.visual(master, self.source, dict(self.use, offset=offset), '10')
        with self.assertRaisesRegex(ValueError, 'retime'):
            g.visual(master, self.source, self.use, '25')

    def test_identical_adjacent_window_is_not_evidence(self):
        frozen = self.frames.copy()
        frozen[:] = frozen[0]
        master = self.write('frozen', frozen)
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            g.visual(master, master, self.use, '10')

    def test_mask_preserves_temporal_and_visible_identity(self):
        images = self.frames[4:16].copy()
        images[:, 68:88, 4:100] = 255
        master = self.write('title', images)
        use = dict(self.use, exclude=[[4, 68, 96, 20]])
        with self.assertRaisesRegex(ValueError, 'differs'):
            g.visual(master, self.source, self.use, '10')
        proof = g.visual(master, self.source, use, '10')
        self.assertEqual(proof['visiblePixels'], 160*90-96*20)
        with self.assertRaisesRegex(ValueError, 'offset'):
            g.visual(master, self.source, dict(use, offset=5), '10')
        images[8, :36, 40:120] = 0
        with self.assertRaisesRegex(ValueError, 'differs at frame 8'):
            g.visual(self.write('tamper', images), self.source, use, '10')

    def test_mask_validation(self):
        for mask in ([], [[1, 1, 0, 10]], [[0, 0, 160, 23]], [[0, 89, 1, 3]],
                     [[0, 2, 2.5, 2]], [[False, 0, 2, 2]], [[0, 0, 2, 2]]*5):
            with self.subTest(mask=mask), self.assertRaisesRegex(ValueError, 'exclu'):
                g.visible(dict(self.use, exclude=mask))
        with self.assertRaisesRegex(ValueError, 'video'):
            g.visible(dict(self.use, kind='image', exclude=[[1, 1, 12, 12]]))


if __name__=='__main__':unittest.main()
