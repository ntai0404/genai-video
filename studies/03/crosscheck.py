"""Read-only observations for the three studies. Run from this directory."""
from pathlib import Path
import json, hashlib, subprocess as sp
import numpy as np
from scipy.io import wavfile
def get(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(condition):
    if not condition: raise ValueError('Review mismatch')
b=get('bench/verified.json')
require(sha('bench/input.html')==b['source_sha'] and sha('bench/package-lock.json')==b['lock_sha'])
require(sorted(r['workers'] for r in b['runs'])==[1,1,1,2,2,2])
require(all(r['sha256']==sha('wide.mp4') for r in b['runs']))
ev=get('evidence.json')
for p in ['wide.mp4','social.mp4']:
    require(ev[p]['sha256']==sha(p))
    require(ev[p]['cuts']==[120,240,312])
    sp.run(['ffmpeg','-v','error','-xerror','-i',p,'-f','null','-'],check=True)
for k,v in get('bounds.json').items():
    x,y,u,w=v['bounds'];a,d,e,f=v['safe']
    require(a<=x<u<=e and d<=y<w<=f)
for p in ['../01/anime.mp4','../02/harbor.mp4']:
    j=get(Path(p).with_name('checks.json'))
    require(j['sha256']==sha(p) and all(j['cases'].values()))
    for shift,probes in j['shiftedStem_samples_confidence'].items():
        require(all(abs(delta-int(shift))<50 for delta,c in probes))
for name,val in get('../01/voice/voice.json')['lines'].items():
    require(val['sha256']==sha('../01/voice/'+name+'.wav'))
print('4 masters, 9 takes, shift fixtures, 2 layouts, 6 bench runs OK')
# Replay the old film pause in memory. Insert 300 ms upstream but keep
# the duration of the final line's pause. Do not alter the baseline.
sr,x=wavfile.read('../../integrated/lantern/audio/line5.wav')
idx=np.flatnonzero(np.abs(x)>max(abs(x))*.006)
j=np.argmax(np.diff(idx))
u,v=(idx[j:j+2]-max(idx[0]-140,0))/sr/1.025
start=30.5
delay=get('../01/edit.json')['newEnd']-get('../01/edit.json')['oldEnd']
require(abs(delay-.300)<1e-6)
y=np.r_[np.zeros(round(delay*sr*1.025)),x[max(idx[0]-140,0):]]
samples=round(sr*1.025/24)
def opens(z):
    return np.sqrt(np.mean((z.astype(float)/32768)**2))>.006
q=[opens(y[k:k+samples]) for k in range(round((u+delay)*sr*1.025)+1,round((v+delay)*sr*1.025)-samples,samples)]
require(len(q)>=20 and not any(q))
print('Old pause',round(u+start,4),round(v+start,4),'shifted',round(start+u+delay,4),round(start+v+delay,4),'closed windows',len(q))
