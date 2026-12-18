from contracts import *
import unittest,copy
base=Path(__file__).parent/'example'
class Contract(unittest.TestCase):
    def test_documents(self):
        docs=load(base)
        self.assertEqual(validate(base,docs,historical=True),24)
        for key,path,value,error in [
            ('brief','schemaVersion',2,'schemaVersion'),('brief','goal',None,'goal'),
            ('brief','profile.aspect','1','aspect'),('brief','profile.fps','1/0','fps'),
            ('brief','profile.width',0,'width'),('brief','profile.seconds','1/200','duration'),
            ('timeline','revision','wrong','revision'),('timeline','shots.0.in',-1,'bounds'),
            ('timeline','shots.0.out',0,'bounds'),('timeline','shots.0.in',1,'gap'),
            ('timeline','shots.0.cues',['?'],'reference'),('asset-manifest','assets.0.path','../test','path'),
            ('capability-log','attempts.0.sample','../foo','path')]:
            d=copy.deepcopy(docs);r=d[key];parts=path.split('.')
            for k in parts[:-1]: r=r[int(k) if k.isdigit() else k]
            r[parts[-1]]=value
            with self.assertRaisesRegex(ValueError,error):validate(base,d,historical=True)
        d=docs['timeline']['shots'];d.append(dict(d[0]))
        with self.assertRaisesRegex(ValueError,'duplicate'):validate(base,docs,historical=True)
        d[-1].update(id='b',**{'in':12})
        with self.assertRaisesRegex(ValueError,'overlap'):validate(base,docs,historical=True)
        d[-1]['overlap']=True;validate(base,docs,historical=True)
        d[0]['out']=10;d[-1]['gap']=True;validate(base,docs,historical=True)
    def test_clock(self):
        rate=Q(24000,1001)
        edges=[tick(Q(i,10),rate) for i in range(101)]
        self.assertEqual((edges[-1],100*edges[1],tick('0.3',48000),tick('1/2',1)),(240,200,14400,1))
        print('absolute edges',edges)
    def test_route(self):
        a=dict(name='native',native=True,allowed=True,paid=False,quota='UNKNOWN',result='PASS',covers=['draw'],evidenceLevel='VERIFIED')
        b=dict(a,name='local',native=False)
        self.assertEqual(route([b,a],['draw']),'native')
        for bad in [dict(paid=True),dict(allowed=False),dict(quota=0),dict(result='FAIL'),dict(evidenceLevel='INFERRED')]:
            self.assertEqual(route([dict(a,**bad),b],['draw']),'local')
            with self.assertRaisesRegex(ValueError,'BLOCKED'):route([dict(a,**bad)],['draw'])
        for x in ['native-video','3D','phoneme','advanced-realism']:
            with self.assertRaisesRegex(ValueError,'BLOCKED'):route([dict(a,covers=[x])],[x])
if __name__=='__main__':unittest.main()
