"""Original 36 s score. Run from this directory with python -B score.py."""
from voices import voices,sr
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
sin,exp,pi=np.sin,np.exp,np.pi
rng=np.random.default_rng(6714)
m=np.zeros((36*sr,2))
T=np.arange(len(m))/sr

def clip(x):
    return np.clip(x,0,1)
def put(at,x,p=0):
    k=round(sr*at)
    x=x[:len(m)-k]
    for i,v in enumerate([-1,1]):
        m[k:k+len(x),i]+=x*np.sqrt(1+v*p)

def note(at,n,a,kind='key',d=3,p=0):
    t=T[:int(sr*d)]
    w=2*pi*440*2**((n-69)/12)*t
    if kind=='key':
        x=sin(w)+.32*sin(w*2.002)*exp(-1*t)+.14*sin(w*3.008)*exp(-3*t)+.075*sin(w*5.023)*exp(-10*t)
        x=(x*.71+.29*sin(w*.9985))*exp(-2.2*t)
    elif kind=='bell':
        x=(sin(w)+.39*sin(2.71*w)*exp(-4*t)+.14*sin(5.2*w)*exp(-9*t))*exp(-2.8*t)
    else:
        v=.26*sin(t*30+n)
        x=(sin(w+v)+.75*sin(w*.996+v)+.35*sin(w*2-v)+.16*sin(3.005*w))*np.sin(pi*t/d)**1.2
    put(at,x*a*clip(t/.006)*clip((d-t)/.05),p)

def air(at,d,low,high,a,p=0,impact=False):
    t=T[:int(d*sr)]
    x=sosfilt(butter(2,[low,high],fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(t)))
    env=exp(-25*t)*clip(t/.002) if impact else sin(pi*t/d)**2
    put(at,x/np.std(x)*a*env*clip((d-t)/.01),p)

# D major with a B minor opening. Rising fourth and a descending answer.
chords=[[47,54,62,66,69],[43,50,59,62,69],[38,50,57,64,66],[45,52,59,62,64],
        [47,54,62,66,69],[43,50,59,62,69],[45,52,57,62,64],[42,49,57,62,66],
        [43,50,59,62,69],[45,52,59,61,64],[38,50,57,62,66],[38,45,57,64,66]]
for j,c in enumerate(chords):
    t=j*3
    flying=6<=j<=8
    for i,n in enumerate(c):
        note(t,n,(.029 if flying else .017)*(1.3 if i==0 else 1),'pad',4.1,[-.1,.3,-.5,.43,-.22][i])
    note(t,c[0],.068,d=3.8)
    pattern=[1,2,3,4,3,2] if not flying else [1,2,3,4,3,2,3,4,3,2,3,4]
    if j!=11:
        for b,k in enumerate(pattern):
            note(t+b*3/len(pattern),c[k],(.04 if flying else .029)*rng.uniform(.76,1.1),p=(k-3)*.24)
for t,n in [(0.35,71),(.94,76),(2.38,74),(4.6,71),(5.12,78),(5.89,76),(6.62,74),(9.12,69),(9.65,74),
            (10.5,76),(11,74),(11.75,69),(12.4,71),(14.22,78),(14.7,76),(15.41,74),(17.5,76),
            (18.5,81),(19.25,85),(20,86),(20.5,81),(21.26,78),(21.75,76),(22.51,74),(23.25,81),
            (24,83),(26.56,81),(27.5,76),(28.52,73),(29.2,76),(30,74),(33,66),(33.5,69),(34,74)]:
    note(t,n,.077 if t<18 else .096,p=.13)
# Shoreline and wind gusts.
for i in range(11):
    at=i*3.2
    air(at,5,90,510,.013,(-1)**i*.64)
    air(at,5,720,3700,.004,(-1)**i*.5)
air(0,1.75,730,2150,.014,.5)
t=T[:int(1.6*sr)]
put(0,.032*sin(2*pi*(1568*t-307*t*t))*sin(pi*t/1.6)**2,.42)
for at,n in [(1.6,86),(1.67,93),(1.78,90),(2.09,81)]:
    note(at,n,.079,'bell',p=.33)
for i in range(18):
    at=10+i*.26-i*i*.0016
    air(at,.29,140,490,.062,(-1)**i*.23,True)
    air(at+.016,.19,1800,4300,.016,0,True)
    note(at,48+i%2,.059,'key',.11)
air(15.7,4.9,180,1100,.038,.35)
air(17.46,2.2,900,6100,.021,-.45)
air(18.5,.4,75,420,.121,0,True)
note(18.5,38,.16)
for i in range(3):
    air(18.6+i*2,3.3,320,1400,.016,(-1)**i*.62)
for i,n in enumerate([81,85,88,90,93,97,98,100]):
    note(27+.37*i,n,.058,'bell',p=-.68+i*.18)
note(34,86,.105,'bell')
note(34.07,93,.045,'bell',p=.4)

# Speech remains central, with a filtered echo on the star.
voice,lines=voices()
for line in lines:
    a,b=line['start'],line['end']
    i,j=round(sr*a),round(sr*b)
    m[i-int(sr*.2):j+int(sr*.42)]*=1-.59*clip(np.minimum((T[i-int(sr*.2):j+int(sr*.42)]-a+.2)/.2,(b+.42-T[i-int(sr*.2):j+int(sr*.42)])/.42))[:,None]
    if line['speaker']=='David':
        put(a+.105,.113*voice[i:j],-.57)
        put(a+.207,.068*voice[i:j],.47)
for i in range(2):
    t=T[:sr*2]
    ir=rng.normal(size=len(t))*exp(-3.7*t)*clip((t-.036)/.035)
    ir/=np.linalg.norm(ir)
    wet=fftconvolve(m[:,i]+.29*voice,ir)[:len(m)]
    m[:,i]+=.265*sosfilt(butter(2,5600,fs=sr,output='sos'),wet)+voice
m*=clip(T/.12)[:,None]*clip((36-T)/1.35)[:,None]
m=.94*np.tanh(m*1.36)
wavfile.write('mix.wav',sr,(m*32767).astype('int16'))
print(m.shape, np.max(abs(m)),np.std(m))
