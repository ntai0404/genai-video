"""Local optional route. Run only when new takes are needed, never to reproduce existing PCM."""
import sys,time,platform
from pathlib import Path
from contracts import *
from studio import attempt
start=time.monotonic()
vo=Path(__file__).resolve().parents[1]/'runs/vo'
sys.path.insert(0,str(vo/'libs'))
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from piper_tts import PiperVoice
model=vo/'vi_VN-vais1000-medium.onnx'
pins={model:'0567643f67b8329a46b3f0b549befc58e1e7e21ef558677768068d23a41d8471',Path(str(model)+'.json'):'19240ab1eb13e5eb9c7dd00f9d1de5db08ff88d591c5008cbd24f1a25f51e13a'}
for path,h in pins.items():need(sha(path)==h,'model hash')
voice=PiperVoice.load(str(model))
lines=read('lines.json')
for row in lines:
    chunks=list(voice.synthesize(row['text']))
    x=np.concatenate([c.audio_float_array for c in chunks])
    rate=chunks[0].sample_rate
    nz=np.flatnonzero(abs(x)>.004*abs(x).max())
    x=x[max(0,nz[0]-rate//25):nz[-1]+rate//10]
    x=resample_poly(x,48000,round(rate*row.get('speed',1)))
    f=row['id']+'.wav'
    need(not Path(f).exists(),'take already exists')
    wavfile.write(f,48000,(x*24000/max(abs(x))).astype('int16'))
    print(row['text'],len(x)/48000)
log=attempt('local Vietnamese TTS','Piper 1.9.2 vais1000-medium',lines[0]['id']+'.wav','no native speech interface observed, use pinned local voice and review takes',start,len(lines))
log['sha256']=sha(log['sample'])
log['model']={p.name:h for p,h in pins.items()}
save('voice.json',log)
