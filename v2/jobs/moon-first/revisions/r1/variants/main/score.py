from sound import *
x=read('plan.json')
n=S*18
rng=np.random.default_rng(718)
bg=np.zeros(n); fx=np.zeros(n); marks=[]
def add(dst,t,y):
    j=round(t*S);k=min(n,j+len(y));dst[j:k]+=y[:k-j]
# Pentatonic zither model, plucked harmonics plus aftertouch bends
mel=[0,7,12,16,14,7,4,2,0,4,7,12,14,19,16,14,12,7,9,12,14,16,19,21,19,16,12,14,9,7,12,16,19,21,24,19,16,12,7,4,2,0]
for j,m in enumerate(mel):
    t=j*.41+.04*(j%2)
    a=np.arange(2*S)/S
    hz=196*2**(m/12)
    phase=2*np.pi*hz*(a+.00028*np.sin(2*np.pi*a*5)+.002*(1-np.exp(-15*a)))
    pluck=sum(np.sin(phase*k)*np.exp(-(2.9+k*.75)*a)*np.sin(k*1.1)/k for k in range(1,8))
    add(bg,t,.088*pluck*np.minimum(1,a*500))
    if j%4==0:add(bg,t,.064*np.sin(phase*.5)*np.exp(-2*a)*np.minimum(1,a*80))
bg+=.22*np.roll(bg,9100)
def effect(key,t,y):
    add(fx,t,y);marks.append((key,round(t*S),round(t*S)+len(y)))
a=np.arange(int(.44*S))/S
noise=rng.normal(size=len(a))
effect('rip',2.42,.088*(noise-np.roll(noise,2))*np.sin(np.pi*a/.44)*(.62+.33*np.sin(134*a+14*np.sin(a*19))))
effect('toss',7.23,.06*np.sin(2*np.pi*(250*a+1800*a*a))*np.sin(np.pi*a/.44))
a=np.arange(7200)/S
for j in range(12):
    effect('stitch'+str(j),10.25+.27*j,(.16*np.sin((1800+j%3*260)*2*np.pi*a)+rng.normal(size=len(a))*.07)*np.exp(-70*a))
laugh=pcm('giggle.wav')
effect('laugh',15.45,.63*laugh)
effect('laughEcho',15.94,.42*np.interp(np.arange(0,len(laugh),.92),np.arange(len(laugh)),laugh))
bg[-S:]*=np.linspace(1,0,S)
lines=read('lines.json')[:2];lines[1]['mouth']=True
mix(x,lines,bg,fx,marks,'Đã nghe trọn bản thu. Nữ nhẹ và chậm, Để con vá nhanh, cao. Tiếng cười cách điệu Hi hi hi từ cùng giọng, không phải thu trẻ thật.')
x['additional']+=['giggle.wav','plan.json']
x['rights']['giggle.wav']=x['rights']['child.wav']
save('settings.json',x)
