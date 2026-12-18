from contracts import *
import unittest
class Rights(unittest.TestCase):
    def test_use(self):
        from test_support import meta
        a=meta(__file__)
        permitted(a,'internal')
        for bad in [dict(scope=[]),dict(license='rights-unknown'),dict(license='looks fine'),
                    dict(channel='external'),dict(rightsEvidence='UNKNOWN'),dict(expires='2000-01-01T00:00:00Z'),
                    dict(verdict='BLOCKED'),dict(bundle=False),dict(evidenceLevel='INFERRED')]:
            with self.assertRaises(ValueError):permitted(dict(a,**bad),'internal')
        with self.assertRaises(ValueError):permitted(a,'distribution')
        sample=Path(__file__).parents[1]/'studies/01/voice/test/human.wav'
        cc0=meta(str(sample),source='Wikimedia Lingua Libre',channel='local',origin='original',
                 license='CC0',credit='Jessica Nguyen, Pamputt',scope=['internal','distribution'])
        permitted(cc0,'distribution')
        print('CC0 control',cc0['sha256'])
    def test_no_external(self):
        for paid,allowed in [(True,True),(False,False)]:
            with self.assertRaisesRegex(ValueError,'BLOCKED'):
                route([dict(allowed=allowed,paid=paid,covers=['voice'],quota=500,result='PASS',evidenceLevel='VERIFIED',name='mock')],['voice'])
        print('paid / forbidden transfer rejected before invocation. Calls 0')
if __name__=='__main__':unittest.main()
