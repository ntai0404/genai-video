"""Score and cue edit for the two studies. Run inside 01 or 02."""
import numpy as np, json, hashlib
from scipy.io import wavfile
from scipy.signal import resample_poly,butter,sosfilt
from pathlib import Path
from math import gcd
sr=48000
anime=Path.cwd().name=='01'
duration=20 if anime else 18
t=np.arange(sr*duration)/sr
voice=np.zeros_like(t)
cues=[]
lines=[json.loads(Path('../01/voice/voice.json').read_text(encoding='utf8'))['lines'][('a' if anime else 'b')+str(i)]['text'] for i in range(1,4)]
for i,start in enumerate([3.8,10.25,14.8] if anime else [1,5.6,13.7]):
    f=Path('../01/voice')/(('a' if anime else 'b')+str(i+1)+'.wav')
    hz,x=wavfile.read(f)
    x=x.astype(float)
    if x.ndim>1:x=x.mean(axis=1)
    g=gcd(hz,sr)
    x=resample_poly(x,sr//g,hz//g)
    x=.63*x/np.max(abs(x))
    k=np.flatnonzero(abs(x)>.006)
    x=x[max(0,k[0]-600):k[-1]+1000]
    old=start+len(x)/sr
    if anime and i==0:
        split=min(range(int(.22*len(x)),int(.52*len(x)),120),key=lambda q:np.mean(x[q-240:q+240]**2))
        x[split-240:split]*=np.linspace(1,0,240)
        x[split:split+240]*=np.linspace(0,1,240)
        x=np.r_[x[:split],np.zeros(14400),x[split:]]
        Path('edit.json').write_text(json.dumps(dict(oldEnd=old,newEnd=start+len(x)/sr,pause=start+split/sr,insertSamples=14400),indent=2))
    a=round(start*sr)
    voice[a:a+len(x)]=x
    cues.append(dict(start=start,end=start+len(x)/sr,subtitleEnd=start+len(x)/sr+.8 if anime and i==0 else max(start+2.55,start+len(x)/sr+.22),text=lines[i],hash=hashlib.sha256(f.read_bytes()).hexdigest()))
wavfile.write('voice.wav',sr,(voice*32767).astype('int16'))
energy=np.mean(voice.reshape(-1,2000)**2,axis=1)**.5
jaw=np.clip((energy-.006)*9,0,1)
Path('timeline.json').write_text(json.dumps(dict(cues=cues,jaw=jaw.round(3).tolist()),ensure_ascii=False,indent=1),encoding='utf8')
rng=np.random.default_rng(246)
noise=rng.normal(size=len(t))
def band(lo,hi):return sosfilt(butter(2,[lo,hi],fs=sr,btype='band',output='sos'),noise)
rain=band(2000,11500)*.014+band(180,1100)*.049
bed=rain*(.77+.19*np.sin(2*t))*(np.clip(1.65-t/13,.23,1) if anime else 1.1+.45*np.sin(1.3*t))
music=np.zeros_like(t)
def note(at,hz,gain,decay):
    q=t[int(sr*at):]-at
    music[int(sr*at):]+=gain*(1-np.exp(-q*65))*np.exp(-q/decay)*(np.sin(6.283185*hz*q)+.28*np.sin(12.573*hz*q)+.13*np.sin(18.86*hz*q))
for i,ch in enumerate(([50,57,64,65],[46,53,60,62],[41,48,55,60],[48,55,62,64],[53,60,65,69]) if anime else ([38,45,52],[41,48,57],[36,43,50],[43,50,55],[38,45,54])):
    for j,m in enumerate(ch):
        note(i*(4 if anime else 3.5)+j*.38,440*2**((m-69)/12),.055,2.4)
for a in ([.85,1.24,7.64,13.82,18.5,19.14] if anime else [3.86,4.18,8.16,8.58,9,12.6]):
    q=np.maximum(t-a,0)
    bed+=band(620,6300)*np.exp(-q*10)*(t>a)*.115
    note(a,190 if a>18 else 1046,.06,.24)
if not anime:
    bed+=.028*np.sin(2*np.pi*65*t)*(.6+.4*np.cos(4*t))
duck=np.ones_like(t)
for cue in cues:
    duck*=1-.55*np.clip(np.minimum(t-cue['start']+.18,cue['end']+.35-t)*6,0,1)
fade=np.clip(np.minimum(t*3,(duration-t)*1.4),0,1)
z=np.column_stack([voice+(bed+music)*duck,voice+(np.roll(bed,721)+np.roll(music,312))*duck])
wavfile.write('mix.wav',sr,(np.tanh(1.48*z)*fade[:,None]*29000).astype('int16'))
print(cues)
