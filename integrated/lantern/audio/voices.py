import json
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,resample
from pathlib import Path

sr=48000
def voices():
    out=[]
    track=np.zeros(sr*36)
    for i,(at,speaker,line) in enumerate(json.loads(Path('lines.json').read_text())):
        rate,x=wavfile.read(f'line{i}.wav')
        x=x.astype(float)
        st=np.flatnonzero(abs(x)>max(abs(x))*.006)
        x=x[max(0,st[0]-140):st[-1]+250]
        star=speaker=='David'
        x=resample(x,int(len(x)*sr/rate/(1.31 if star else 1.025)))
        x=sosfilt(butter(2,[160 if star else 95,8400],fs=sr,btype='bandpass',output='sos'),x)
        x=np.tanh(.24*x/np.std(x))
        if star:
            x=x*(1+.07*np.sin(2*np.pi*43*np.arange(len(x))/sr))
        x*=np.clip(np.minimum(np.arange(len(x)),np.arange(len(x))[::-1])/230,0,1)
        offset=round(at*sr)
        track[offset:offset+len(x)]=x*.68
        out.append(dict(speaker=speaker,line=line,start=at,end=round(at+len(x)/sr,4),duration=round(len(x)/sr,4),samples=len(x)))
    Path('timing.json').write_text(json.dumps(out,indent=2))
    return track,out
if __name__=='__main__':voices()
