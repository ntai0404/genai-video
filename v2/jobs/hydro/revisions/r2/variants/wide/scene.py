from PIL import Image,ImageDraw
from math import sin,cos,pi,exp
from wheel import wheel
from sound import *
lines=read('timeline.json')['cues']
def frame(i,t,w,h):
    q=min(w,h)/486
    x,y=w/2,h*.425
    if 2<=t<5:
        # Angular progress follows the edited pause
        pause=(lines[0]['end']-lines[0]['start']-62973)/48000
        u=(t-2-max(0,min(t-2.85,pause)))/(3-pause)
        im=wheel(u,w,h)
    else:
        im=Image.new('RGB',(w,h),'#092339')
        d=ImageDraw.Draw(im,'RGBA')
        def ring(a,b,r,c,width=0):
            d.ellipse((a-r*q,b-r*q,a+r*q,b+r*q),fill=None if width else c,outline=c,width=width)
        for j in range(0,w,32):
            for k in range(0,h,32): ring(j,k,1,'#225068')
        for j in range(60):
            a=j*pi/30
            d.line([(x+sin(a)*(170+l)*q,y+cos(a)*(170+l)*q) for l in [0,9 if j%5 else 18]],'#398095',2)
        if t<2:
            k=min(1,t/1.24)
            yy=y-63+140*k**3
            for j in range(4):
                r=(t*92+j*34)%136
                d.ellipse((x-r,y+80-r*.19,x+r,y+80+r*.19),outline=(110,234,239,int((136-r)*1.75)),width=3)
            if k<1:
                d.polygon([(x-35,yy-14),(x,yy-89),(x+35,yy-14)],'#51dce6')
                ring(x,yy,38,'#51dce6')
                ring(x-16,yy,7,'#d3fff7')
            else:
                for j in range(13):
                    v=t-1.24
                    ring(x+v*230*sin(j),y+80-490*v*abs(cos(j))+720*v*v,5,'#51dce6')
        else:
            b=min(1,max(0,(t-5.3)*2.1))
            for j in range(29,0,-1):ring(x,y-16,6*j,(255,169,12,int(8*b)))
            ring(x,y-16,75,'#ffcf52' if b>.4 else '#537376')
            d.rounded_rectangle((x-32,y+33,x+32,y+95),13,'#f7b539')
            for j in range(3):d.line((x-34,y+68+10*j,x+34,y+68+10*j),'#092339',4)
            d.line([(x-17,y+46),(x-30,y-17),(x,y+5),(x+30,y-17),(x+17,y+46)],'#fffbca',6)
            for j in range(14):
                a=j*pi/7+.12*t
                d.line([(x+sin(a)*r,y-16+cos(a)*r) for r in (100,100+(31+10*sin(t*6))*b)],'#ffdf6b',4)
    if 1.5<=t<2.5:
        layer=Image.new('RGBA',(w,h))
        v=t-1.5;r=v*min(w,h)*.55
        ImageDraw.Draw(layer).ellipse((x-r,y-r,x+r,y+r),outline=(255,228,143,round(230*sin(pi*v))),width=7)
        im=Image.alpha_composite(im.convert('RGBA'),layer).convert('RGB')
    return typeset(im,t,lines)
