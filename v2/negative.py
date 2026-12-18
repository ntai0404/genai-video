"""D9. Run in isolation, never publish test fixtures."""
# Historical fault injection only. Use frozen readers in a separate process.
import tempfile,os,shutil,subprocess as sp,sys,hashlib,json
from pathlib import Path
frozen=Path(__file__).resolve().parent
tools=frozen/'jobs/moon/revisions/r2/variants/main/tools'
for name in ('studio.py','contracts.py','sound.py'):
    if hashlib.sha256((tools/name).read_bytes()).hexdigest()!=json.loads((frozen/'freeze.json').read_bytes())['pins'][name]:
        raise ValueError('historical tool pin')
sys.path.insert(0,str(tools))
from contracts import *
import sound as snd
import studio as s
import numpy as np
base=Path(__file__).resolve().parent
p=base/'jobs/reef-original/revisions/r1/variants/main'
r=base/'jobs/reef/revisions/r2/variants/main'
scratch=base.parent/'runs/v2'
scratch.mkdir(parents=True,exist_ok=True)
def reject(rule,source,reason,fn,fix):
    try:fn()
    except (ValueError,FileNotFoundError,sp.CalledProcessError) as e:
        need(reason in str(e),f'{rule}: {e}')
        print(rule,source,'REJECTED',reason,'->',fix)
        return
    raise ValueError('false accept '+rule)
def trial():
    docs=load(s.root);prof=docs['brief']['profile']
    s.verify(s.root);s.gate()
    a,b=[read(f/'revision.json') for f in (p,r)]
    need(a['visual']==b['visual'] and a['visualHash']==b['visualHash'] and b['reuse'] and a['master']!=b['master'] and a['before']!=b['before'],'BGM dependency')
    history=[]
    revision(history,1,'alternate melody',['bgm','mix','master','both approvals'])
    reject('budget','1/1','edit budget',lambda:revision(history,1,'repeat',['bgm']),'stop')
    print(history,a['visual'],b['visual'],a['master'],b['master'])
    (s.root/'scene.py').write_bytes((p/'scene.py').read_bytes()+b' ')
    reject('art edit','scene.py','stale revision',s.gate,'rebuild visual, retain prior record')
    shutil.copyfile(p/'scene.py','scene.py')
    silence=np.zeros(48000)
    snd.write('quiet.wav',silence)
    reject('01','quiet.wav','silent',lambda:snd.pcm('quiet.wav'),'replace take')
    # Exercise actual decoded frames and explicit controls
    def clip(color):
        s.cmd('ffmpeg','-v','error','-y','-f','lavfi','-i',f'color={color}:s=128x72:r=25:d=1.2','-c:v','libx264','master.mp4')
    def visual(intent):
        o=s.decoded(dict(prof,intent=intent),30,[0,29])
        need(not o['black'] or intent.get('black'),'black')
        need(o['longestStill']<25 or intent.get('static'),'freeze')
    clip('black')
    reject('02','black clip','black',lambda:visual({}),'restore shot')
    visual(dict(black=True,static=True))
    clip('yellow');visual(dict(static=True))
    reject('freeze','yellow clip','freeze',lambda:visual({}),'restore movement')
    reject('03','lamp right cut','crop',lambda:inside((590,118,650,178),(0,0,610,540)),'reframe lamp')
    docs['asset-manifest']['assets'][0]['sha256']='0'
    reject('04','scene digest','hash',lambda:validate(s.root,docs),'restore asset')
    Path('timeline.json').rename('hold.json')
    reject('05','timeline','timeline.json',lambda:load(s.root),'restore timeline')
    Path('hold.json').rename('timeline.json')
    docs=load(s.root);docs['timeline']['cues'].pop(0)
    reject('06','missing VO','reference',lambda:validate(s.root,docs),'restore cue')
    Path('vi.srt').write_text('00:00:00,300',encoding='utf8')
    reject('07','vi.srt','stale subtitle',lambda:snd.inspect(prof,[]),'retime')
    shutil.copyfile(p/'vi.srt','vi.srt')
    voice=snd.pcm('speech.wav')
    for j,ms in enumerate([80,-80,150,-150],8):
        offset=ms*48
        reject(str(j),str(ms)+' ms','sync '+str(offset),lambda:snd.lag(np.roll(voice,offset),voice,20),'realign cue')
    reject('12','invalid encoder','returned non-zero',lambda:s.cmd('ffmpeg','-v','error','-i','master.mp4','-c:v','bad_codec','broken.mp4'),'change route')
    shutil.copyfile(p/'master.mp4','master.mp4')
    Path('approval.json').rename('old.json')
    reject('13','missing approval','approval.json',s.gate,'review again')
    Path('old.json').rename('approval.json')
    s.cmd('ffmpeg','-v','error','-i','master.mp4','-c','copy','-metadata','comment=alternate','new.mp4')
    need(sha('new.mp4')!=a['master'],'alternate')
    Path('new.mp4').replace('master.mp4')
    reject('swap','remux','master replaced',s.gate,'new revision and re-review')
    # No TTS invoked. Exercise real mux paths for independent voice-free profiles.
    s.cmd('ffmpeg','-v','error','-y','-f','lavfi','-i','color=navy:s=960x540:r=25:d=7','-i','bgm.wav','-c:a','aac','-c:v','libx264','master.mp4')
    mp=dict(prof,audio=dict(prof['audio'],stems=['bgm'],lufs=[-40,-12]),subtitles=False)
    shutil.copyfile('bgm.wav','mix.wav')
    def streams():return json.loads(s.cmd('ffprobe','-v','error','-select_streams','a','-show_streams','-of','json','master.mp4'))['streams']
    print('music only',snd.inspect(mp,streams()))
    s.cmd('ffmpeg','-v','error','-y','-i','master.mp4','-an','-c:v','copy','captioned.mp4')
    Path('captioned.mp4').replace('master.mp4')
    need(not streams(),'unexpected sound')
    print('intentional silence and sidecar only',snd.inspect(dict(prof,audio=False,subtitles='sidecar'),[]))
    print('intentional freeze, black, silence PASS; no publish calls')
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        s.root=Path(temp)/'test';shutil.copytree(p,s.root)
        os.chdir(s.root)
        try:trial()
        finally:os.chdir(base)
