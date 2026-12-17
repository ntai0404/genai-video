from sound import *
from PIL import Image
from math import *
import random
speech=pcm('speech.wav')
lines=read('timeline.json')['cues']
w,h=960,540
Y,X=np.mgrid[:h,:w]
sea=np.uint8(np.stack([10+Y*.006,103-80*Y/h,131-76*Y/h],axis=2))
def frame(i,t,w,h):
    r=random.Random(35)
    light=0.35+.55/(1+exp(-5*(t-2.5)))+.07*sin(t*5)
    im=Image.fromarray(sea.copy())
    d=ImageDraw.Draw(im,'RGBA')
    for j in range(9):
        x=j*141+30*sin(j+t*.55)
        d.polygon([(x,0),(x+36,0),(x-106,500),(x-185,500)],(133,245,227,12))
    for j in range(170):
        a=r.randrange(w); b=(r.randrange(h)-t*r.randrange(3,19))%h
        d.ellipse((a,b,a+2,b+2),fill='#6fa5af')
    for j in range(70):
        x=r.choice([12,930])+r.gauss(0,87);l=r.randrange(60,323)
        pts=[(x+12*sin(k*.62+t+j),h-k*l/18) for k in range(19)]
        d.line(pts,r.choice(['#0c3552','#075169','#107178','#092842']),r.randrange(6,17))
    def oval(x,y,a,b,c):d.ellipse((x-a,y-b,x+a,y+b),fill=c)
    # Sweeping caudal fin and two flippers
    q=sin(6*t)
    d.polygon([(368,260),(235+16*q,188-24*q),(259,259),(235+16*q,338-22*q)],'#ed6855')
    d.line([(433,220),(452,145),(491,99),(547,89),(600,108),(621,148)],'#ecaa56',6,joint='curve')
    oval(449,263,134,96,'#e6624b')
    oval(450,247,132,82,'#ffa846')
    oval(471,292,104,56,'#ffd286')
    for j in range(4):
        oval(360+j*25,251-22*sin(j),6,5,'#fff1ac')
    oval(406,301+7*q,45,21+6*q,'#f47b42')
    blink=1-.98*max(0,cos((t-2.3)*2.3))**85
    oval(516,235,32,36*blink,'#fff4cb')
    oval(525,235,21,26*blink,'#18213d')
    oval(531,224,7*blink,7*blink,'white')
    oval(504,279,15,6,'#f78a67')
    if 3.75<=t<5 and opening(speech,t)>=.01:
        oval(555,284,14,14+min(6,opening(speech,t)*60),'#411c33')
    else:d.arc((535,267,573,285),10,171,'#6b2831',4)
    for j in range(16,0,-1):
        size=9*j
        oval(621,148,size,size,(116,255,214,int(3+light*15)))
    oval(621,148,17+light*8,17+light*8,'#fffbae')
    oval(613,140,6,6,'white')
    for j,a in enumerate([2.7,2.94,3.22,5.5,5.73]):
        if t>a:
            y=274-133*(t-a); x=597+15*j+9*sin(5*t+j); b=7+j*2
            d.ellipse((x-b,y-b,x+b,y+b),outline='#9deedd',width=2)
            oval(x-3,y-4,2,2,'white')
    return typeset(im,t,lines)
