"""Synthetic contract fixtures. No production decision or external file is approved here."""
from contracts import *
import studio as s
import os,shutil,sys
from unittest.mock import patch

base=Path(__file__).resolve().parent
scratch=base.parent/'runs/v2'
scratch.mkdir(parents=True,exist_ok=True)

def meta(f,**kw):
    result=dict(source='unit test',channel='session',origin='authored',entity=f,
                edition='1',sha256=sha(f),publisher='test',kind='support',acquiredAt=s.now(),
                license='author',scope=['internal'],credit='test',bundle=True,
                rightsEvidence='test authorship',allowed=['compose'],evidenceLevel='VERIFIED',verdict='PASS')
    return dict(result,**kw)

def plan(folder,variant='main',mode='creative'):
    folder.mkdir()
    os.chdir(folder)
    s.root=folder
    s.here=base
    Path('storyboard.md').write_text('circle moves right')
    Path('scene.py').write_text("""from PIL import Image,ImageDraw,ImageOps
def frame(i,t,w,h):
    im=Image.new('RGB',(w,h),'#224155')
    ImageDraw.Draw(im).ellipse((6+i,8,36+i,38),fill='orange')
    return im
""")
    rights={'scene.py':meta('scene.py')}
    item=dict(id='mark',mode=mode,asset='scene.py',shot='s1')
    if mode!='creative':
        from PIL import Image,ImageDraw
        im=Image.new('RGB',(80,80),'#306498')
        ImageDraw.Draw(im).polygon([(10,10),(64,40),(10,70)],fill='white')
        im.save('mark.png')
        scene=Path('scene.py')
        scene.write_text(scene.read_text().replace('    return im',"    icon=Image.open('mark.png').convert('RGB')\n    im.paste(icon,(60,10))\n    return im"))
        rights['scene.py']=meta('scene.py')
        rights['mark.png']=meta('mark.png',channel='user',origin='original',kind='image',
            entity='right arrow',license='permission',source='fixture upload 1',allowed=['fit'])
        item.update(asset='mark.png',entity='right arrow',edition='1',kind='image',traits='points right',
                    frames=[1,9],box=[60,10,80,80],operation='fit',sha256=sha('mark.png'))
    x=dict(job='test',variant=variant,variants=[variant],prompt='test mark',goal='motion',required=['mark'],
           width=160,height=100,fps='10',seconds='1',choice='unit test',
           visual=list(rights),rights=rights,grounding=[item],shotAssets={'s1':list(rights)})
    save('settings.json',x)
    return x

def start():
    sys.modules.pop('scene',None)
    s.preview()
    save('preview-review.json',dict(read('preview-review.json'),verdict='PASS',evidenceLevel='VERIFIED',finding='test'))
    s.approve()
    with patch.object(sys,'argv',['studio','render']):s.render()

def accept():
    # Stub a reviewer only in synthetic tests.
    s.qa()
    form=read('review-form.json')
    for item in form['checks'].values():
        item.update(verdict='PASS',evidenceLevel='VERIFIED',finding='test')
        if 'frame' in item:item['frame']=5
    save('observations.json',form)
    s.judge()
    s.gate()
