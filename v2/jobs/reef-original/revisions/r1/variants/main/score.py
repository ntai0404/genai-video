from sound import *
import sys
x=read('plan.json')
n=7*S;t=np.arange(n)/S
bg=np.zeros(n);fx=np.zeros(n)
for k,hz in enumerate(([196,293.66,392,493.88,587.33,392,293.66,369.99,440,587.33,739.99,880] if len(sys.argv)==1 else [220,329.63,440,523.25,659.25,440,293.66,440,523.25,659.25,880,1046.5])):
    a=np.maximum(0,t-.51*k)
    bg+=.071*np.sin(2*np.pi*hz*a)*np.exp(-a*2.3)*np.minimum(1,a*40)
marks=[]
for k,at in enumerate([2.7,2.94,3.22,5.5,5.73]):
    a=np.maximum(0,t-at)
    fx+=.17*np.sin(2*np.pi*((440+k*80)*a+1600*a*a))*np.exp(-a*24)
    marks.append(('bubble'+str(k),round(at*S),round((at+.2)*S)))
bg*=np.clip(7-t,0,1)
mix(x,read('lines.json'),bg,fx,marks,'VO 0–1.72 rõ dấu và nhịp chậm. Cá 0–1.03 cao, nhanh và rõ đường rồi. Cùng giọng tổng hợp, chưa có diễn xuất mạnh.')
