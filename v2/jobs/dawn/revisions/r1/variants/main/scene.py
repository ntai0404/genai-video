from PIL import Image,ImageDraw
import numpy as np
from math import *
import random
def frame(i,t,w,h):
    r=random.Random(272)
    y,x=np.mgrid[:h,:w]
    sy=296-24*t; sx=608
    yy=np.where(y<305,y,610-y)
    rad=np.hypot(x-sx,yy-sy)
    cols=[[29,27,71],[127,66,98],[248,105,77],[255,183,105]]
    arr=np.stack([np.interp(yy,[0,130,220,305],k) for k in zip(*cols)],axis=2)
    arr+=np.exp(-rad[:,:,None]/97)*[47,52,25]
    arr[rad<82]=[255,237,166]
    for k in range(3):
        hill=251+20*k+12*np.sin(.009*x+2*k)+6*np.sin(x*.021+3*k)+2*np.sin(x*.07)
        arr[yy>hill]=[[170,77,92],[116,58,87],[65,44,75]][k]
    arr[305:]*=np.array([.84,.68,.86])
    arr[305:]=arr[305:][np.clip(np.arange(h-305)[:,None]+(6*np.sin(y[305:]*1.8+t*2+x[305:]*.022)).astype(int),0,h-306),x[305:]]
    im=Image.fromarray(np.uint8(np.clip(arr,0,255))).resize((2*w,2*h))
    d=ImageDraw.Draw(im)
    for j in range(300):
        a=r.uniform(0,960); b=r.uniform(306,480)
        base=a; a+=7*sin(t*1.8+j)
        d.line((2*a,2*b,2*a+r.uniform(8,69),2*b),r.choice(['#76435c','#552d51','#9c475c']) if abs(base-596)>r.uniform(5,96) else '#ffb169',r.randint(1,4))
    for j in range(23):
        age=max(0,t-.3-j*.06)
        u=64+r.random()*333+age*(115+7*r.random())
        v=326+r.random()*35-(1-exp(-age*.7))*(95+r.random()*185)+6*sin(age*3)
        size=r.uniform(6,14); color='#211934'; phase=age*12+j
        d.ellipse(((u-size*.55)*2,(v-2)*2,(u+size*.55)*2,(v+2)*2),color)
        for side in (-1,1):
            flap=sin(phase+side*.3) if age else .12
            pts=[(0,1),(.37,-flap*.83-.2),(1,-flap),(.45,-flap*.42),(.04,.18)]
            d.polygon([((u+side*size*a)*2,(v+size*b)*2) for a,b in pts],color)
        d.line((2*u,2*v,2*(u+size*.87),2*v-3),color,3)
    for j in range(270):
        a=r.choice([0,920])+r.gauss(0,82); l=r.uniform(23,230)*max(.12,1-min(abs(a),abs(a-960))/230)
        b=a+r.gauss(0,28)+6*cos(t+j)
        d.polygon([(2*a-4,960),(2*b,960-2*l),(2*a+6,960)],'#1e1835')
    return im.resize((w,h),Image.Resampling.LANCZOS)
