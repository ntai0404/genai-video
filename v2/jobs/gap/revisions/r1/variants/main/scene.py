from PIL import Image,ImageDraw
from math import *
from random import Random
K='#000000';W='#ffffff';R='#ef0019'
def clamp(t):return max(0,min(t,1))
def ease(t):
    t=clamp(t)
    return t*t*(3-2*t)
def between(a,b,t):return a+(b-a)*t
def gap(t):
    return max(0,298-16*t-144*ease((t-10.92)/.56))
def frame(i,t,w,h):
    im=Image.new('RGB',(w,h),W)
    d=ImageDraw.Draw(im)
    step=1.2
    H=210
    top=9*H+104
    apex=10.8
    land=12.8
    j=min(8,int(t/step)); u=(t-j*step)/step
    face=-1 if j%2==0 else 1
    v=clamp((t-apex)/2)
    pull=ease((t-12.9)/2.4)
    zoom=1-.36*pull
    floor=894-170*pull
    cam=H*t/step+740
    if t>=apex:cam=H*9+740+(top+floor-740-H*9)*ease(v)
    def world(x,z):return 360+x*zoom,floor+(cam-z-floor)*zoom
    def rock(side,z):
        return side*(gap(t)+2+3*sin(z*.054+side)+2*sin(z*.14))
    r=Random(68)
    # Fractures remain registered in world coordinates
    for side in [-1,1]:
        contour=[world(rock(side,z),z) for z in range(-860,top,13)]
        if t>=11.47:contour=[world(-10*side,z) for z in range(-860,top,13)]
        edge=360+1000*side
        d.polygon([(edge,1600)]+contour+[world(rock(side,top),top),(edge,world(0,top)[1])],K)
        for k in range(95):
            z=r.uniform(-700,top-55)
            x=side*(gap(t)+r.uniform(16,300))
            length=r.uniform(12,120)
            if z+length>top:continue
            d.polygon([world(x,z),world(x+side*11,z+length*.44),world(x+side*8,z+length*.47),world(x+side*17,z+length)],W)
        if t<apex:
            for k in range(12):
                z=((t*560+k*193)%1400)-30
                x=360+side*(gap(t)-7-k%4*6)
                d.line((x,z,x,z+19+(11*k)%56),K,1)
    # Loose shards thrown from each point of contact. Gravity is positive downscreen.
    for k in range(10):
        a=t-k*step
        if not 0<=a<1.4:continue
        side=1 if k%2==0 else -1
        rr=Random(k+75)
        for l in range(13):
            x=side*(gap(k*step)-a*rr.uniform(37,273))
            z=k*H-27+rr.uniform(-130,132)*a-478*a*a
            X,Y=world(x,z)
            angle=rr.random()*5+a*7
            size=rr.uniform(3,14)
            d.polygon([(X+size*cos(angle+b),Y+size*sin(angle+b)) for b in (0,1.5,3.7)],K)
    # Pull back from the black lip into negative space
    if t>=land:
        boundary=floor+420-419*ease((t-land)*.94)
        d.rectangle((0,boundary+36,w,1500),W)
        for k in range(40):
            x=r.random()*1080-288
            y=boundary+r.uniform(1,43)
            length=r.uniform(70,285)
            d.polygon([(x,y),(x+length,y+4),(x+length+30,1500),(x,1500)],W)
    if t<apex:
        X=between(-face*(gap(j*step)-61),face*(gap((j+1)*step)-61),u)
        z=j*H+u*H+4*198*u*(1-u)
        px,py=world(X,z)
        angle=0
    else:
        face=1
        px,py=world(-gap(apex)+61+202*v,9*H+(top+85-9*H)*v+4*441*v*(1-v))
        angle=2*pi*ease((v-.17)/.68)
        u=clamp(v*2)
    crouch=sin(pi*clamp((t-land)/.56)) if t>=land else 0
    if t>=land:py=floor-(85-34*crouch)*zoom
    def point(a,b):
        return (px+zoom*face*(a*cos(angle)-b*sin(angle)),py+zoom*(a*sin(angle)+b*cos(angle)))
    def oval(a,b,r,c):
        x,y=point(a,b);r*=zoom
        d.ellipse((x-r,y-r,x+r,y+r),c)
    def poly(z,c):d.polygon([point(*a) for a in z],c)
    def bone(a,b,r1,r2,c):
        dx,dy=b[0]-a[0],b[1]-a[1]
        m=hypot(dx,dy) or 1
        ux,uy=dy/m,-dx/m
        poly([(x+ux*r,y+uy*r) for (x,y),r in ((a,r1),(b,r2),(b,-r2),(a,-r1))],c)
        oval(*a,r1,c);oval(*b,r2,c)
    def leg(x,y,knee):
        length=hypot(x,y)
        offset=sqrt(max(0,43**2-(length/2)**2))
        joint=(x/2+knee*y/length*offset,y/2-knee*x/length*offset)
        bone((0,0),joint,13,9,K)
        bone(joint,(x,y),9,5,K)
        bone((x-6,y+3),(x+11,y+4),5,4,K)
    tuck=sin(pi*ease((v-.10)/.78))
    if t>=land:
        leg(-26,77-34*crouch,1);leg(27,77-34*crouch,1)
        d.ellipse((px-63*zoom,floor-3,px+80*zoom,floor+4),K)
    elif t>=apex:
        leg(between(-55,-26,u),between(36,77,u)-46*tuck,1)
        leg(27,between(9,77,u)-52*tuck,1)
    else:
        # End of each bound mirrors the next launch.
        leg(-55+29*u,36+31*sin(pi*u)-25*u,1)
        leg(26+25*u,11+25*u+15*sin(2*pi*u),1)
    lean=13+12*sin(pi*u) if t<apex else 12+22*tuck
    if t>=land:lean=19*crouch+2+2*sin(3*t)
    neck=(lean,-52+lean*.37)
    ax,ay=neck
    # Arms windmill and fold close on the somersault
    reach=sin(pi*u)
    elbow=(ax-31,ay+11);hand=(ax-52,ay+30)
    elbow2=(ax+22,ay+15);hand2=(ax+35,ay-6-24*reach)
    if t>=apex:
        hand=(ax-54+67*tuck,ay+16+17*tuck)
        hand2=(ax+38,ay-21+65*tuck)
    if t<apex:
        elbow=(ax-26-9*reach,ay+18-14*reach)
        hand=(ax-45-17*reach,ay+38-35*reach)
        elbow2=(ax+18+9*reach,ay+21-30*reach)
        hand2=(ax+32+4*reach,ay+4-38*reach)
    if t>=land:
        elbow=(ax-23,ay+27);hand=(ax-25-24*crouch,ay+55-14*crouch)
        elbow2=(ax+16,ay+28);hand2=(ax+20+21*crouch,ay+54-20*crouch)
    for e,f in [(elbow,hand),(elbow2,hand2)]:
        bone((ax,ay+7),e,7,5,K);bone(e,f,5,4,K)
    # Scarf follows the direction of travel
    trail=1-ease(t-land)
    poly([(ax,ay),(ax-39,ay+10),(ax-60-27*trail,ay+8+14*sin(13*t)*trail),(ax-43,ay+20),(ax,ay+11)],R)
    oval(ax+4,ay-16,15,K)
    poly([(ax+14,ay-20),(ax+24,ay-11),(ax+10,ay-8)],K)
    bone((ax,ay-10),(ax,ay+7),8,8,K)
    poly([(ax-14,ay-3),(ax+15,ay),(ax+18,ay+14),(17,-5),(14,4),(-22,3),(-14,-16)],R)
    for el in [elbow,elbow2]:bone((ax,ay+7),el,10,7,R)
    bone((ax-8,ay-22),(ax-20,ay-27),7,7,K)
    oval(ax+12,ay-18,2,W)
    return im
