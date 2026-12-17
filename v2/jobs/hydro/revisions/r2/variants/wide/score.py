from sound import *
import sys
x=read('plan.json')
if 'tall' in sys.argv:x.update(width=486,height=864,fps='30',seconds='8',variant='tall',crf=20)
fps=int(x['fps'])
x.update(cuts=[0,2*fps,5*fps,int(x['seconds'])*fps],inspect=[int(fps*t) for t in (1.4,1.8,2.2,2.7,3.08,3.46,3.8,5.7,6.1)],layers=[dict(id='pulse',track='overlay',assets=['scene.py'],cues=[],**{'in':int(1.5*fps),'out':int(2.5*fps)})])
n=S*int(x['seconds']);t=np.arange(n)/S;bg=np.zeros(n)
for j in range(14):
    a=np.clip(t-j*.55,0,None)
    bg+=.061*np.sin(2*np.pi*[146.83,220,293.66,329.63,440,392,246.94][j%7]*a)*np.exp(-2*a)*np.minimum(1,50*a)
bg*=np.clip((n/S-t)*3,0,1)
fx=np.zeros(n);marks=[]
for i,(start,hz) in enumerate([(1.24,270),(2,400),(5.15,1100)]):
    a=np.maximum(t-start,0)
    fx+=.14*np.sin(2*np.pi*(hz*a+205*a*a))*np.exp(-10*a)
    marks.append(('strike'+str(i),round(start*S),round((start+.4)*S)))
mix(x,read('lines.json'),bg,fx,marks,'VO nghe rõ Nước chảy, bánh xe quay và Đèn sáng rồi. Chèn 300 ms sau chảy, giữ câu hai.')
