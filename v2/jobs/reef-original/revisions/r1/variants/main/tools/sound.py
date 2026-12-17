"""Optional PCM tools, 48 kHz mono example profile."""
from contracts import *
import numpy as np,subprocess as sp,cv2,re
from scipy.io import wavfile
from scipy.signal import correlate
from PIL import ImageDraw,ImageFont
S=48000
def pcm(f):
    rate,x=wavfile.read(f)
    need(rate==S and x.ndim==1 and x.dtype==np.int16,'PCM format')
    need(np.max(abs(x.astype(float)))>100,'silent '+str(f))
    return x.astype(float)/32768
def write(f,x):
    need(np.max(abs(x))<1,'clipping '+f)
    wavfile.write(f,S,(x*32767).astype('int16'))
def stamp(k):
    m=tick(Q(k,S),1000)
    return f'{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}'
def subtitles(lines):
    return '\n\n'.join(f"{k+1}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for k,c in enumerate(lines))+'\n'
def typeset(im,t,lines):
    for c in lines:
        if 'text' not in c or not c['start']<=round(t*S)<c['end']:continue
        w,h=im.size;size=round(min(w,h)*.058)
        d=ImageDraw.Draw(im)
        font=ImageFont.truetype('arialbd.ttf',size)
        while d.textlength(c['text'],font=font)>w*.86:
            size-=1
            need(size>12,'unsafe caption')
            font=ImageFont.truetype('arialbd.ttf',size)
        y=h*.87
        rect=d.textbbox((w/2,y),c['text'],font=font,anchor='mm')
        need(rect[0]>=w*.05 and rect[2]<=w*.95 and rect[3]<h*.95,'crop caption')
        d.rounded_rectangle((rect[0]-12,rect[1]-7,rect[2]+12,rect[3]+8),10,'#102039')
        d.text((w/2,y),c['text'],anchor='mm',font=font,fill='#fffbee')
    return im
def mix(x,lines,music,fx,marks,notes):
    n=tick(x['seconds'],S)
    speech=np.zeros(n); duck=np.ones(n); cues=[]; t=np.arange(n)
    need(len(music)==len(fx)==n,'length')
    credit='VAIS 1000 dataset CC BY 4.0 · Piper vais1000-medium fine-tuned from hifi_tts_92. Trimmed, normalized and resampled.'
    rights=x.setdefault('rights',{})
    for line in lines:
        f=line['id']+'.wav'
        rights[f]=dict(source='https://huggingface.co/rhasspy/piper-voices/blob/main/vi/vi_VN/vais1000/medium/MODEL_CARD',credit=credit,scope=['internal'],license='internal test only, no commercial clearance')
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
    x['additional']=['lines.json','voice.json','score.py','mix.wav','sfx.wav','bgm.wav']+[r['id']+'.wav' for r in lines]
    x['attempts']=[read('voice.json')]
    save('settings.json',x)
def lag(a,b,limit):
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
        need(lines and Path('vi.srt').read_text(encoding='utf8')==subtitles(lines),'stale subtitle')
        need(sha('C:/Windows/Fonts/arialbd.ttf')==read('font.json')['sha256'],'font')
        out['captions']=[c['id'] for c in lines]
    if not p['audio']:return out
    a=p['audio'];v=streams[0]
    need((int(v['sample_rate']),v['channels'],v['codec_name'])==(S,1,'aac'),'audio format')
    decoded=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i','master.mp4','-f','f32le','-']),dtype='<f4')
    need(abs(len(decoded)-tick(p['seconds'],S))<=1024 and max(abs(decoded))>.01,'audio duration or silence')
    log=sp.run(['ffmpeg','-hide_banner','-i','master.mp4','-vn','-af','loudnorm=print_format=json','-f','null','-'],check=True,stderr=sp.PIPE).stderr.decode()
    report=json.loads(log[log.rfind('{'):log.rfind('}')+1])
    lufs=float(report['input_i']);peak=float(report['input_tp'])
    need(a['lufs'][0]<=lufs<=a['lufs'][1] and peak<=a['truePeakMax'],f'mix {lufs} LUFS {peak} dBTP')
    out.update(LUFS=lufs,dBTP=peak,audioSamples=len(decoded),lagSamples=lag(decoded,pcm('mix.wav'),a['syncMs']))
    for stem in a['stems']:
        data=pcm(stem+'.wav')
        need(len(data)==tick(p['seconds'],S),'stem duration')
        out[stem+'Peak']=round(max(abs(data)),4)
        out[stem+'OffsetSamples']=lag(decoded,data,a['syncMs'])
    if 'speech' in a['stems']:
        w=pcm('speech.wav')
        for c in lines:
            need(np.allclose(w[c['start']:c['end']],pcm(c['take']),atol=.00005),'cue '+c['id'])
        if any(c.get('mouth') for c in lines):
            out['mouth']=check_mouth(w,p,read('settings.json')['mouthPixel'],lines)
    return out
