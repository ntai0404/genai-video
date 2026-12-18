"""Original glass keys, plucked strings, air and contact sounds. 48 kHz mono."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from math import sqrt
S=48000
def impacts():
    t=.35+sqrt(3.6/9.81);v=sqrt(3.6*9.81)
    while v>.22:
        yield t,v
        v*=.78;t+=2*v/9.81
def score(key,length,where):
    rng=np.random.default_rng(44)
    n=round(length*S)
    m=np.zeros(n);fx=m.copy();speech=m.copy()
    def add(a,t,x):
        j=round(t*S);size=min(len(x),n-j)
        if size>0:a[j:j+size]+=x[:size]
    def note(t,p,d=1.6,vol=.105,a=m):
        u=np.arange(int(S*d))/S
        w=u*2*np.pi*440*2**((p-69)/12)
        x=np.sin(w)+.32*np.sin(2.003*w)+.15*np.sin(3.01*w)*np.exp(-10*u)
        x*=np.minimum(u*154,1)*np.exp(-u*4/d)*np.minimum((d-u)*12,1)
        add(a,t,x*vol)
        add(a,t+.187,x*vol*.19)
    def air(t,d,v):
        u=np.arange(round(d*S))/S
        x=sosfilt(butter(3,1400,fs=S,output='sos'),rng.normal(size=len(u)))
        add(fx,t,x*np.sin(np.pi*u/d)**2*v)
    if key=='D':
        for t,v in impacts():
            u=np.arange(int(.21*S))/S
            x=(np.sin(2*np.pi*(146*u-153*u*u))*np.exp(-33*u)+.37*rng.normal(size=len(u))*np.exp(-210*u))
            add(fx,t,.46*x*(v/6)**.85)
            add(fx,t+.077,.061*x*v/6)
        for j,p in enumerate([42,54,61,65,68,73,75,77]):
            note(.095+j*.63,p,2.3,.037)
    if key=='M':
        for j,p in enumerate([54,61,66,68,69,73,78,76,73,69,66,64,61,64,66,73,76,78,81,85,78,76,73,66]):
            note(.04+.174*j,p,1.42,.13 if j%3==0 else .072)
            if j%6==0:note(.04+.174*j,[42,38,45,40][j//6],2.75,.105)
        air(.89,1.9,.132)
    if key=='A':
        for j,ch in enumerate([(48,55,64,71),(45,52,60,64),(41,48,57,64),(43,50,59,62),(45,52,60,67),(41,48,57,64),(43,50,60,62),(48,55,64,72)]):
            for b,k in enumerate([0,1,2,3,2,1]):note(.06+j*1.5+b*.25,ch[k],2.25,.077 if b else .136)
        for t,p in [(1.48,88),(1.66,91),(5.41,84),(6.15,83),(7.05,79),(7.17,86),(9.40,84),(9.58,88),(9.82,91),(10.1,96)]:
            note(t,p,1.44,.076,fx)
        for a,d in [(0,2.4),(3.9,1.6),(6.33,.88),(8.86,2.1)]:air(a,d,.127)
    if key=='L':
        for i,t in enumerate([.5,2.75]):
            _,a=wavfile.read(where/f'take{i}.wav')
            add(speech,t,a/32768.)
        for k,p in enumerate([52,59,64,71,50,57,62,69,55,62,71,74]):note(.05+k*.46,p,2.1,.045)
        note(5.12,86,1,.04,fx)
    env=np.clip((n-np.arange(n))/S/.41,0,1)
    stems={'bgm':m*env,'sfx':fx*env}
    if key=='L':stems['speech']=speech
    mix=sum(stems.values())
    if key!='L':
        scale=min(.73/max(abs(mix)),.081/np.sqrt(np.mean(mix**2)))
        for name in stems:stems[name]*=scale
        mix*=scale
    assert np.max(np.abs(mix))<.95
    for nm,data in dict(stems,mix=mix).items():
        wavfile.write(where/(nm+'.wav'),S,np.rint(data*32768).astype('int16'))
    return list(stems)
