from contracts import *
import unittest
class Rights(unittest.TestCase):
    def test_use(self):
        from test_support import meta
        a=meta(__file__)
        permitted(a,'internal')
        for bad in [dict(channel='external'),dict(verdict='BLOCKED'),dict(evidenceLevel='INFERRED'),
                    dict(channel='unknown'),dict(origin='unknown'),dict(source='unknown')]:
            with self.assertRaises(ValueError):permitted(dict(a,**bad),'internal')
        # Legal metadata never supplies a missing source verdict or vice versa.
        for info in [dict(scope=[]),dict(license='rights-unknown'),dict(license='custom terms'),
                     dict(rightsEvidence='UNKNOWN'),dict(expires='2000-01-01T00:00:00Z'),dict(bundle=False)]:
            internal=dict(a,**info)
            permitted(internal,'internal')
            with self.assertRaises(ValueError):permitted(internal,'distribution')
        sample=Path(__file__).parents[1]/'studies/01/voice/test/human.wav'
        cc0=meta(str(sample),source='Wikimedia Lingua Libre',channel='local',origin='original',
                 license='CC0',credit='Jessica Nguyen, Pamputt',scope=['internal','distribution'])
        with self.assertRaises(ValueError):permitted(cc0,'distribution')
        cc0['distributionVerified']=True
        permitted(cc0,'distribution')
        for bad in [dict(expires='2000-01-01T00:00:00Z'),dict(license='UNKNOWN'),dict(bundle=False)]:
            with self.assertRaises(ValueError):permitted(dict(cc0,**bad),'distribution')
    def test_no_external(self):
        for paid,allowed in [(True,True),(False,False)]:
            with self.assertRaisesRegex(ValueError,'BLOCKED'):
                route([dict(allowed=allowed,paid=paid,covers=['voice'],quota=500,result='PASS',evidenceLevel='VERIFIED',name='mock')],['voice'])
        print('paid / forbidden transfer rejected before invocation. Calls 0')
if __name__=='__main__':unittest.main()
