from sound import *
from PIL import Image,ImageChops,ImageFilter
from math import *
from random import Random
scene=Image.open('sky.png').convert('RGB').resize((1280,720),Image.Resampling.LANCZOS)
soft=scene.filter(ImageFilter.GaussianBlur(6))
voice=pcm('speech.wav')
lines=read('timeline.json')['cues']
child=[c for c in lines if c['id']=='child'][0]
grain=Image.fromarray(np.uint8(np.clip(np.random.default_rng(718).normal(129,6,(720,1280)),0,255))).convert('RGB')
def ease(v):
    v=max(0,min(1,v));return v*v*(3-2*v)
def oval(d,x,y,w,h,c):d.ellipse((x-w,y-h,x+w,y+h),fill=c)
def flower(d,x,y,r,c):
    for j in range(5):
        a=j*pi*.4
        oval(d,x+r*cos(a),y+r*sin(a),.71*r,.71*r,c)
    oval(d,x,y,r*.48,r*.48,'#e86947')
def cloth():
    im=Image.new('RGBA',(248,162))
    d=ImageDraw.Draw(im)
    d.polygon([(0,10),(240,0),(247,144),(17,161)],'#125665')
    d.polygon([(1,6),(240,0),(247,139),(17,156)],'#38b49c')
    for j in range(5):
        for k in range(3):
            x=37+42*j+7*(k%2);y=32+42*k
            flower(d,x,y,8,'#fff3bf' if (k+j)%2 else '#ffc09a')
            d.line((x-5,y+6,x-10,y+14),'#277464',4)
    for j in range(18):
        d.line((10+j*13,12,16+j*13,12),'#fff0a2',2)
    return im
swatch=cloth()
def paste(im,obj,x,y,k=1,a=0):
    f=obj.resize((round(obj.width*k),round(obj.height*k)),Image.Resampling.BICUBIC)
    if a:f=f.rotate(a,Image.Resampling.BICUBIC,expand=True)
    im.paste(f,(round(x-f.width/2),round(y-f.height/2)),f)
def moon(t,rip):
    im=Image.new('RGBA',(640,640))
    d=ImageDraw.Draw(im)
    oval(d,320,326,296,296,'#df853c')
    oval(d,320,316,296,296,'#ffcc54')
    oval(d,324,311,285,285,'#ffe387')
    for x,y,r in [(143,168,34),(177,119,14),(455,112,23),(498,150,9),(564,244,14),(239,538,15),(207,523,7)]:
        oval(d,x,y,r,r,'#f9cd68')
    for x in (214,439):
        if t>=13.2:
            d.arc((x-36,210,x+36,272),194,344,'#5e312f',10)
        elif 2.43<t<3.06:
            oval(d,x,248,17,29,'#603032')
        else:
            d.arc((x-36,213,x+36,269),13,167,'#603032',11)
        oval(d,x-2,300,44,20,'#ffac63')
    if rip:
        jag=[(6,415),(143,366),(150,379),(194,345),(222,371),(249,362),(275,412),(212,439),(195,475),(121,489),(78,527)]
        d.polygon(jag,(0,0,0,0))
        d.line(jag[1:8],fill='#ae502f',width=5)
    if t>=9.56:
        paste(im,swatch,188,415,.96,16)
        progress=min(1,max(0,(t-10.25)/3.24))
        def loc(a):return (135+a*368,360+106*sin(pi*a))
        for j in range(12):
            if progress<=j/12:break
            d.line([loc(j/12),loc(min(progress,(j+.79)/12))],'#c1222f',12)
        if t<13.8:
            x,y=loc(progress);ang=cos(progress*pi)
            d.line((x,y,x+68,y+62*ang-55),'#875348',12)
            d.line((x,y,x+68,y+62*ang-55),'#e6fbff',7)
            d.line([(x+68+j*5,y+62*ang-55+sin(j/5+t*5)*22-j*2) for j in range(37)],'#c82242',5)
            for k in (-1,1):d.line((x-22,y+22*k,x+22,y-22*k),'white',4)
    elif rip:oval(d,328,382,22,32,'#92462f')
    return im
def girl(im,t,x,y,k,close):
    d=ImageDraw.Draw(im)
    def p(a,b):return x+a*k,y+b*k
    def e(a,b,w,h,c):oval(d,*p(a,b),w*k,h*k,c)
    def poly(pts,c):d.polygon([p(*v) for v in pts],c)
    def line(pts,c,l):d.line([p(*v) for v in pts],c,max(1,int(l*k)),joint='curve')
    ink='#211935';skin='#f6ab76'
    if not close:
        for leg in (-1,1):
            line([(leg*47,262),(leg*52,395)],ink,51)
            e(leg*60,393,37,15,"#e4a655")
    else:
        poly([(-150,270),(150,270),(194,480),(-180,480)],"#dc4240")
        line([(-84,160),(-148,254),(-139,346)],"#ef6c56",60)
        e(-139,346,32,36,skin)
    arm=ease((t-6.72)/.61)*(1-.55*ease((t-14)/3))
    for j in (-1,1):
        e(136*j,-103+9*sin(t*4),70,72,ink)
        e(135*j,-120+9*sin(t*4),52,44,'#342444')
        poly([(120*j,-89),(187*j,-92),(214*j,8),(133*j,-56)],'#d64447')
    e(0,-6,180,171,ink)
    poly([(-154,316),(-112,146),(-59,105),(53,105),(131,149),(164,332)],'#b2273e')
    poly([(-139,303),(-95,143),(-46,112),(46,112),(105,135),(154,319)],'#e64b47')
    for a in range(3):flower(d,*p(17,175+a*50),10*k,'#ffd688')
    if close:
        e(20,9,151,142,skin)
        e(-121,45,31,34,skin)
        e(37,8,133,128,'#ffc389')
        poly([(-147,19),(-117,-94),(-62,-154),(98,-132),(163,-54),(124,-63),(62,-85),(73,-49),(9,-83),(-23,-42),(-20,-84),(-99,-19),(-88,46)],ink)
        flower(d,*p(-107,-85),18*k,'#f5c647')
        for a in [-24,113]:
            blink=1-.96*max(0,cos((t-5.26)*4))**60
            e(a,-1,16,27*blink,ink);e(a+6,-11,5,6*blink,'white')
            e(a-7,39,27,12,'#f08360')
        if child['start']/S<=t<child['end']/S and opening(voice,t)>=.01:
            e(59,68,23,20+min(12,opening(voice,t)*95),'#461835')
        else:line([(37,59),(55,69),(69,68),(84,55)],'#963032',6)
    else:
        e(0,-34,136,110,'#302444')
        flower(d,*p(101,-104),19*k,'#ffb641')
    ang=.05-1.01*arm+.06*sin(5*t)
    a,b=99+158*cos(ang),155+158*sin(ang)
    elbow=(95+89*cos(ang+.31),150+89*sin(ang+.31))
    line([(88,157),elbow,(a,b)],'#bc373b',76)
    line([(93,147),(elbow[0],elbow[1]-8),(a,b)],'#f7634d',61)
    e(a,b,33,31,skin)
    if close and t<7.37:paste(im,swatch,*p(a+62,b-50),.74,10+t*2)
    return p(a,b)
def frame(i,t,w,h):
    im=scene.copy()
    d=ImageDraw.Draw(im)
    r=Random(267)
    for j in range(63):
        x,y=r.randint(35,w-35),r.randint(18,363)
        s=1+2*(1+sin(2*t+j))**2
        d.line((x-s,y,x+s,y),'#ffdb95',1)
        d.line((x,y-s,x,y+s),'#faf6b1',1)
    if 4.5<=t<7.5:
        im=soft.copy()
        girl(im,t,450,300,1,True)
        if t>=7.37:paste(im,swatch,720+1780*(t-7.37),191-1130*(t-7.37),.74,22+t*12)
    elif 10<=t<14:
        im=soft.copy()
        paste(im,moon(t,True),640+90*(12-t),214+45*(t-12),1.64)
    else:
        v=ease(t/2.43);lift=ease((t-14)/3)
        mx=1034-192*v+76*lift;my=68+179*v-73*lift
        if 2.42<t<2.86:mx+=6*sin(t*60)
        for j in range(26,0,-1):
            oval(ImageDraw.Draw(im,'RGBA'),mx,my,176+j*4,176+j*4,(255,190,91,4))
        paste(im,moon(t,t>=2.43),mx,my,.59)
        d=ImageDraw.Draw(im)
        d.line((658,655,658,374,735,298),'#a4a6a0',7)
        for a in range(4):
            y=369+a*28
            d.line((570+a*8,y+20,741-a*8,y-19),'#beb7a1',6)
        if 2.43<=t<3.8:
            a=t-2.43
            d.polygon([(720-80*a,315+201*a*a),(769-121*a,327+192*a*a),(735-66*a,367+169*a*a)],'#ffe37e')
        d.rectangle((0,595,w,h),'#15243e')
        d.rectangle((0,587,w,603),'#85404b')
        for j in range(23):d.line((j*61,604,j*61-33,h),'#2f3851',3)
        girl(im,t,315,479+(6*sin(t*18) if t>15 else 0),.56,False)
        if 7.5<=t<9.56:
            s=(t-7.5)/2.06
            paste(im,swatch,419+345*s,445-142*s-169*sin(pi*s),.53+.05*s,16+360*s)
    im=ImageChops.add(im,grain,offset=-129)
    return typeset(im,t,lines)
