"""Optional 48 kHz PCM tools. Mono synthesis helper, mono or stereo mastering."""
from contracts import *
import numpy as np,subprocess as sp,cv2,re
from scipy.io import wavfile
from scipy.signal import correlate
from PIL import ImageDraw,ImageFont
S=48000
def pcm(f):
    rate,x=wavfile.read(f)
    need(rate==S and (x.ndim==1 or (x.ndim==2 and x.shape[1]==2)) and x.dtype in (np.int16,np.int32),'PCM format')
    full=float(-np.iinfo(x.dtype).min)
    need(np.max(abs(x.astype(float)))>full*(100/32768),'silent '+str(f))
    return x.astype(float)/full
def write(f,x):
    need(np.max(abs(x))<1,'clipping '+f)
    wavfile.write(f,S,(x*32767).astype('int16'))
def stamp(k):
    m=tick(Q(k,S),1000)
    return f'{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}'
def subtitles(lines):
    return '\n\n'.join(f"{k+1}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for k,c in enumerate(lines))+'\n'
def caption_files(setting):
    if not isinstance(setting,dict):return ['vi.srt','font.json']
    need(setting.get('mode') in ('sidecar','burned') and setting['path'].endswith('.srt'),'caption profile')
    return [setting['path']]+(['font.json'] if setting['mode']=='burned' else [])

def typeset(im,t,lines,font_path='arialbd.ttf'):
    for c in lines:
        if 'text' not in c or not c['start']<=round(t*S)<c['end']:continue
        w,h=im.size;size=round(min(w,h)*.058)
        d=ImageDraw.Draw(im)
        font=ImageFont.truetype(font_path,size)
        while d.textlength(c['text'],font=font)>w*.86:
            size-=1
            need(size>12,'unsafe caption')
            font=ImageFont.truetype(font_path,size)
        y=h*.87
        rect=d.textbbox((w/2,y),c['text'],font=font,anchor='mm')
        need(rect[0]>=w*.05 and rect[2]<=w*.95 and rect[3]<h*.95,'crop caption')
        d.rounded_rectangle((rect[0]-12,rect[1]-7,rect[2]+12,rect[3]+8),10,'#102039')
        d.text((w/2,y),c['text'],anchor='mm',font=font,fill='#fffbee')
    return im
def recording(lines):
    """Bind the current script and WAVs before writing any mix. Older voice logs have no take schema."""
    need(not Path('.voice-busy').exists(), 'recording in progress')
    if not Path('voice.json').is_file():
        return None
    log = read('voice.json')
    if 'takeSchema' not in log:
        return log
    need(log['takeSchema'] == 1 and sha('lines.json') == log['script'], 'stale voice script')
    sidecar = Path('phoneme_dict.json')
    need(log['dictionaries'].get('job') == (sha(sidecar) if sidecar.is_file() else None),
         'stale job dictionary')
    takes = {t['id']: t for t in log['takes']}
    need(len(takes) == len(log['takes']) == len(lines) and set(takes) == unique(lines), 'voice inventory')
    for line in lines:
        take = takes[line['id']]
        need(take['path'] == line['id'] + '.wav' and take['text'] == line['text']
             and take['voice'] == line['voice'] and sha(take['path']) == take['sha256'],
             'stale voice take ' + line['id'])
        if 'alignment' in take:
            cue = Path(take['path']).with_suffix('.mouth.json')
            need(sha(cue) == take['alignment'] and read(cue)['source'] == take['sha256'], 'stale mouth cues')
    return log

def mix(x,lines,music,fx,marks,notes):
    voice = recording(lines)
    n=tick(x['seconds'],S)
    speech=np.zeros(n); duck=np.ones(n); cues=[]; t=np.arange(n)
    need(len(music)==len(fx)==n,'length')
    for line in lines:
        f=line['id']+'.wav'
        v=pcm(f)
        a=tick(str(line['at']),S);b=a+len(v)
        need(b<=n and not speech[a:b].any(),'take overlap')
        speech[a:b]=v
        duck=np.minimum(duck,.37+.63*np.clip(np.maximum(a-t,t-b)/9600,0,1))
        cues.append(dict(**line,start=a,end=b,rate=S,take=f))
    Path('vi.srt').write_bytes(subtitles(cues).encode())
    for key,data in [('speech',speech),('bgm',music),('sfx',fx),('mix',speech*.79+music*duck+fx)]:
        write(key+'.wav',data)
        pcm(key+'.wav')
    for name,a,b in [('music',0,n),*marks]:
        cues.append(dict(id=name,start=a,end=b,rate=S))
    x['cues']=cues
    x.update(audio=dict(codec='aac',rate=S,channels=1,stems=['speech','bgm','sfx'],syncMs=20,lufs=[-30,-12],truePeakMax=-1,language='vi',mix='voice .79, music .37 under voice with 200 ms ramps, FX 1',takeReview=notes),subtitles='vi.srt + burned')
    x['visual']+=['speech.wav','vi.srt','font.json']
    font=Path('C:/Windows/Fonts/arialbd.ttf')
    save('font.json',dict(id='Arial Bold',source='Windows Fonts/arialbd.ttf',license='system use, not bundled',credit='Arial',scope=['internal'],sha256=sha(font)))
    extra=['lines.json','score.py','mix.wav','sfx.wav','bgm.wav']+[r['id']+'.wav' for r in lines]
    if voice is not None:
        extra.append('voice.json')
        if voice.get('takeSchema') == 1:
            if 'job' in voice['dictionaries']:extra.append('phoneme_dict.json')
            extra.extend(t['id'] + '.mouth.json' for t in voice['takes'] if 'alignment' in t)
        x.setdefault('attempts',[]).append(voice)
    x['additional']=list(dict.fromkeys(x.get('additional',[])+extra))
    save('settings.json',x)
def lag(a,b,limit):
    if a.ndim==2:
        if b.ndim==1:return lag(a.mean(axis=1),b,limit)
        offsets=[]
        for left,right in zip(a.T,b.T):
            if np.max(abs(right))<.00003:continue
            offsets.append(lag(left,right,limit))
        need(offsets,'silent stereo')
        return max(offsets,key=abs)
    need(b.ndim==1,'stem channels')
    offset=int(np.argmax(correlate(a,b,mode='full',method='fft')))-len(b)+1
    need(abs(offset)*1000<=S*limit,'sync '+str(offset))
    return offset
def opening(w,t):
    j=round(t*S); seg=w[max(0,j-960):j+960]
    return float(np.sqrt(np.mean(seg**2))) if len(seg) else 0.
def check_mouth(w,p,box,lines):
    x,y=box
    cap=cv2.VideoCapture('master.mp4')
    pauses=[];active=0; count=0
    for i in range(tick(p['seconds'],p['fps'])):
        ok,img=cap.read()
        need(ok,'mouth frame')
        t=float(i/Q(p['fps']))
        if not any(c.get('mouth') and c['start']/S-.32<=t<c['end']/S+.32 for c in lines):continue
        count+=1
        # Dark inside mouth at offset from the closed line.
        dark=img[y-1:y+2,x-1:x+2].mean()<90
        if opening(w,t)<.01:
            need(not dark,'open mouth in pause')
            pauses.append(i)
        elif dark:active+=1
    cap.release()
    need(pauses and active,'mouth control')
    return dict(windows=count,closedPauseFrames=pauses,activeFrames=active,rmsThreshold=.01,windowMs=40)
def inspect(p,streams):
    lines=[c for c in read('timeline.json')['cues'] if 'text' in c]
    out={}
    if p['subtitles']:
        files=caption_files(p['subtitles'])
        need(lines and Path(files[0]).read_text(encoding='utf8')==subtitles(lines),'stale subtitle')
        if len(files)>1:
            font=read('font.json')
            need(sha(font.get('path','C:/Windows/Fonts/arialbd.ttf'))==font['sha256'],'font')
        out['captions']=[c['id'] for c in lines]
    if not p['audio']:return out
    a=p['audio'];v=streams[0]
    channels=a['channels']
    need(channels in (1,2) and (int(v['sample_rate']),v['channels'],v['codec_name'])==(S,channels,'aac'),'audio format')
    decoded=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i','master.mp4','-f','f32le','-']),dtype='<f4')
    if channels==2:decoded=decoded.reshape(-1,2)
    need(abs(len(decoded)-tick(p['seconds'],S))<=1024 and np.max(abs(decoded))>.01,'audio duration or silence')
    log=sp.run(['ffmpeg','-hide_banner','-i','master.mp4','-vn','-af','loudnorm=print_format=json','-f','null','-'],check=True,stderr=sp.PIPE).stderr.decode()
    report=json.loads(log[log.rfind('{'):log.rfind('}')+1])
    lufs=float(report['input_i']);peak=float(report['input_tp'])
    need(a['lufs'][0]<=lufs<=a['lufs'][1] and peak<=a['truePeakMax'],f'mix {lufs} LUFS {peak} dBTP')
    mixdown=pcm('mix.wav')
    need(mixdown.ndim==channels and len(mixdown)==tick(p['seconds'],S),'mix profile')
    offset=lag(decoded,mixdown,a['syncMs'])
    for i,(left,right) in enumerate(zip(decoded.reshape(-1,channels).T,mixdown.reshape(-1,channels).T)):
        x=left[max(offset,0):]
        y=right[max(-offset,0):]
        n=min(len(x),len(y))
        if np.max(abs(y))<.00003:
            need(np.max(abs(x[:n]))<.01,'silent channel changed')
        else:
            need(np.corrcoef(x[:n],y[:n])[0,1]>.9,'mix channel mismatch '+str(i))
    out.update(LUFS=lufs,dBTP=peak,audioSamples=len(decoded),channels=channels,lagSamples=offset)
    for stem in a['stems']:
        data=pcm(stem+'.wav')
        need(len(data)==tick(p['seconds'],S),'stem duration')
        out[stem+'Peak']=round(float(np.max(abs(data))),4)
        out[stem+'OffsetSamples']=lag(decoded,data,a['syncMs'])
    if 'speech' in a['stems']:
        w=pcm('speech.wav')
        for c in lines:
            if 'take' not in c and c.get('captionOnly') is True and not c.get('mouth'):continue
            need(np.allclose(w[c['start']:c['end']],pcm(c['take']),atol=.00005),'cue '+c['id'])
        if any(c.get('mouth') for c in lines):
            out['mouth']=check_mouth(w.mean(axis=1) if w.ndim==2 else w,p,read('settings.json')['mouthPixel'],lines)
    return out
