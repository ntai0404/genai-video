"""Prepare an internal, four-modality integration check. Never writes approvals.
Usage: python -B v2/media_check.py SOURCE_DIRECTORY EMPTY_NEW_DIRECTORY
See FIX-0.2.1.md for required inputs, scope and inspection steps.
"""
from pathlib import Path
import os
import sys
import numpy as np
import grounding
from contracts import need, save, sha
from studio import now
from sound import write

SCENE = """from PIL import Image,ImageDraw
import cv2
from grounding import caption
from contracts import read
background=Image.open('sky.png').convert('RGB').resize((800,480))
earth=Image.open('earth.jpg').convert('RGB').resize((320,320),Image.Resampling.LANCZOS)
clip=cv2.VideoCapture('water.webm')
label=caption(read('settings.json')['grounding'][1]['caption'],(320,46))
def frame(i,t,w,h):
    im=background.copy()
    if round(clip.get(cv2.CAP_PROP_POS_FRAMES))!=i:clip.set(cv2.CAP_PROP_POS_FRAMES,i)
    ok,data=clip.read()
    if not ok:raise ValueError('short clip')
    im.paste(Image.fromarray(cv2.resize(data,(234,416),interpolation=cv2.INTER_AREA)[:,:,::-1]),(504,32))
    im.paste(earth,(94,48))
    im.paste(label,(94,379))
    ImageDraw.Draw(im).rectangle((94,439,94+int(320*i/99),442),fill='#ffc665')
    return im
"""
earth = 'https://commons.wikimedia.org/wiki/File:The_Earth_seen_from_Apollo_17.jpg'
water = 'https://commons.wikimedia.org/wiki/File:Water_surface.webm'
voice = 'https://commons.wikimedia.org/wiki/File:LL-Q9199_%28vie%29-Jessica_Nguyen_%28Pamputt%29-anh_h%C3%B9ng_ca.wav'
pins = {
    'earth.jpg':'51049ed4e34514880bfbe39d34e2dd2c56e31f55919e7f4f0b34ef1698cb9f50',
    'voice.wav':'5e094e3fb5d3739d5044178402d7223495c7b0b5b9636ac6899c9e6d118a07fb',
    'water.webm':'f9151005b131635b83d843b707364332874adacb66848a678ddad96b31779978',
    'sky.png':'4eb06e4dfe7c91b5c24815c10266567c7d81ddbbf8a520eb2dbc37864e91190e'
}

def prepare(src, job):
    job.mkdir()
    os.chdir(job)
    for f, kind in [('earth.jpg','image'),('voice.wav','audio'),('water.webm','video'),('sky.png','image')]:
        source = src/f if f!='sky.png' else Path(__file__).resolve().parent/'jobs/moon/revisions/r2/variants/main/sky.png'
        grounding.acquire(kind,str(source),f,pins[f])
    date='December 7, 1972'
    html=(src/'earth.html').read_text('utf8')
    need('photograph of the Earth taken on '+date in html and 'Apollo 17' in html,'citation')
    Path('date.txt').write_text(date,encoding='utf8')
    Path('scene.py').write_text(SCENE,encoding='utf8')
    Path('storyboard.md').write_text('0–4 s • Apollo 17, date and surface footage, AI sky. Recording at 1 second.',encoding='utf8')
    speech=grounding.samples('voice.wav')
    end=48000+len(speech)
    mix=np.zeros(192000)
    mix[48000:end]=speech*.60
    write('mix.wav',mix)
    rights={}
    def register(f,kind,entity,edition,source,by,op,license,**kw):
        rights[f]=dict(sha256=sha(f),channel='external',origin='original',kind=kind,entity=entity,
                       edition=edition,source=source,publisher=by,acquiredAt=now(),credit=by,
                       allowed=[op],scope=['internal'],bundle=True,license=license,rightsEvidence=source,
                       verdict='PASS',evidenceLevel='VERIFIED')
        rights[f].update(kw)
    register('earth.jpg','image','The Blue Marble','3000x3002',earth,'NASA Apollo 17 crew','fit','public-domain')
    register('date.txt','text','Photo date','Apollo 17',earth,'Commons file description','caption','public-domain',
             rightsEvidence='Isolated calendar date only',pageHash=sha(src/'earth.html'))
    register('water.webm','video','Water surface','539 frames',water,'17davidsons','excerpt','CC0')
    register('voice.wav','audio','anh hùng ca','LL-Q9199',voice,'Jessica Nguyen / Pamputt','mix','CC0')
    register('sky.png','image','AI sky','moon r2','moon r2 asset-manifest.json','genai-video','compose','licensed',
             channel='local',origin='generated',rightsEvidence='moon r2 internal evaluation only')
    register('scene.py','support','layout','v1','media_check.py','genai-video','compose','author',
             channel='session',origin='authored')
    register('mix.wav','audio','clip at 1s','v1','media_check.py','genai-video','compose','CC0',
             channel='session',origin='derived',parent='voice.wav',parentHash=sha('voice.wav'),
             operation='mix',rightsEvidence=voice,credit='Jessica Nguyen / Pamputt')
    def use(f,traits,frames=(0,100),**kw):
        a=rights[f]
        return dict(id=a['entity'],asset=f,shot='s1',traits=traits,frames=frames,operation=a['allowed'][0],
                    mode='authentic',**{k:a[k] for k in ('entity','edition','sha256','kind')},**kw)
    items=[use('earth.jpg','Africa and Antarctica, upright',box=[94,48,320,320]),
           use('date.txt','exact mission photo date',excerpt=date,caption=date,box=[94,379,320,46]),
           use('water.webm','first four seconds of ripples',box=[504,32,234,416],offset=0),
           use('voice.wav','same Vietnamese recording',frames=(25,round(end/1920)),offset=0,cue='word'),
           dict(id='background',asset='sky.png',shot='s1',mode='creative')]
    save('settings.json',dict(prompt='Four-source fidelity check on a paper sky',goal='internal QA only',
        required=[i['id'] for i in items],grounding=items,rights=rights,shotAssets={'s1':list(rights)},
        width=800,height=480,fps='25',seconds='4',choice='Pillow and native clip decode',
        visual=['scene.py','sky.png','earth.jpg','date.txt','water.webm'],additional=['mix.wav','voice.wav'],
        audio=dict(rate=48000,codec='aac',channels=1,stems=[],syncMs=20,lufs=[-40,-12],truePeakMax=-1),
        cues=[dict(id='word',rate=48000,start=48000,end=end)],inspect=[15,25,70,91]))

if __name__=='__main__':
    prepare(*[Path(p).resolve() for p in sys.argv[1:]])
