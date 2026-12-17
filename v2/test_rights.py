from contracts import *
import unittest
class Rights(unittest.TestCase):
    def test_use(self):
        base=Path(__file__).parent/'jobs/reef/revisions/r2/variants/main'
        assets=read(base/'asset-manifest.json')['assets']
        font=read(base/'font.json');font['session-generated']=False
        voice=next(a for a in assets if a['id']=='vo.wav')
        for a in [voice,font,assets[0]]:
            permitted(a,'internal')
            with self.assertRaisesRegex(ValueError,'rights'):permitted(a,'distribution')
            with self.assertRaisesRegex(ValueError,'rights unknown'):
                permitted(dict(a,license='rights-unknown',operatorApproved=True),'internal')
        with self.assertRaisesRegex(ValueError,'clearance'):permitted(dict(voice,scope=['distribution']),'distribution')
        sample=Path(__file__).parents[1]/'studies/01/voice/test/human.wav'
        cc0=dict(source='Wikimedia Lingua Libre, see studies/01/voice/README.md',license='CC0',credit='Jessica Nguyen, Pamputt',sha256=sha(sample),scope=['internal','distribution'],**{'session-generated':False})
        permitted(cc0,'distribution')
        print('CC0',cc0['sha256'],'internal generated and system font restricted, unknown blocked')
    def test_no_external(self):
        for paid,allowed in [(True,True),(False,False)]:
            with self.assertRaisesRegex(ValueError,'BLOCKED'):
                route([dict(allowed=allowed,paid=paid,covers=['voice'],quota=500,result='PASS',evidenceLevel='VERIFIED',name='mock')],['voice'])
        print('paid / forbidden transfer rejected before invocation. Calls 0')
if __name__=='__main__':unittest.main()
