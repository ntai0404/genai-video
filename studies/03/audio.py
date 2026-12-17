import numpy as np
from scipy.signal import resample_poly
from scipy.io.wavfile import read,write
from pathlib import Path
import subprocess as sp,os
os.chdir(Path(__file__).parent)
sr=48000
dst=Path('../../runs/coffee')
n=16*sr
rng=np.random.default_rng(36)
time=np.arange(n)/sr
mix=np.zeros((n,2))
def play(at,seq,pan=.5):
    lo=round(at*sr)
    hi=min(lo+len(seq),n)
    mix[lo:hi]+=seq[:hi-lo,None]*np.sqrt([1-pan,pan])
def pluck(at,f,vol=.08,decay=.23,pan=.5,sweep=0):
    t=np.arange(int(decay*5*sr))/sr
    ph=2*np.pi*(f*t+sweep*(1-np.exp(-30*t)))
    play(at,vol*np.exp(-t/decay)*np.minimum(t/.002,1)*(np.sin(ph)+.22*np.sin(2.01*ph)+.09*np.sin(3*ph)),pan)
# 120 BPM. Electric piano, brushed hats and bass.
for bar,notes in enumerate([[50,54,57,61],[47,50,54,57],[43,47,50,54],[45,49,52,55]]*2):
    def f(m):return 440*2**((m-69)/12)
    at=bar*2
    for k in [0,.79,1.5]:
        for j,m in enumerate(notes):
            pluck(at+k+.018*j,f(m+12),.055,.22,.2+.18*j)
    for k in [0,1.25]:
        pluck(at+k,f(notes[0]-12),.15,.21)
        pluck(at+k,60,.15,.066,sweep=3)
    for k in [.26,.76,1.26,1.76]:
        play(at+k,np.diff(rng.normal(0,.024,3601))*np.exp(-np.arange(3600)/630),.7)
    for k in [.5,1.5]:pluck(at+k,570,.075,.03,pan=.25)
for at in [0,5,10,13]:
    pluck(at,505,.22,.09,sweep=-7)
for j in range(25):
    pluck(6+j*.139,rng.uniform(1800,3000),.038,.017,pan=rng.uniform(.2,.8))
for j in range(4):
    pluck(10.18+j*.61,1430,.082,.19,.3+j*.12)
    pluck(10.19+j*.61,2250,.068,.11)
for j,m in enumerate([62,66,69,74,76,78]):pluck(13.19+j*.245,f(m+12),.14,.35,.23+.09*j)
for j,at in enumerate([.55,5.45,10.45]):
    rate,x=read(f'../01/voice/c{j+1}.wav')
    x=resample_poly(x.astype(float),sr,rate)
    x=x/np.max(abs(x))
    x=np.tanh(2*x)*.77
    mix*=np.interp(time,[at-.2,at,at+len(x)/sr,at+len(x)/sr+.25],[1,.33,.33,1])[:,None]
    play(at,x)
mix*=np.minimum(1,(16-time)/.56)[:,None]
write(dst/'mix.wav',sr,(mix*32767).clip(-32767,32767).astype('int16'))
sp.run(['ffmpeg','-v','error','-y','-i',dst/'dry.mp4','-i',dst/'mix.wav','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','social.mp4'],check=True)
