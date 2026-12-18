"""Drawing tools for the illustrated shots, in a 1280x720 layout."""
from math import *
import re
import numpy as np, skia
from PIL import Image

def col(c):
    return int(c,16)+(0xff000000 if len(c)==6 else 0)
def paint(c,w=0):
    p=skia.Paint(AntiAlias=True)
    if isinstance(c,str):p.setColor(col(c))
    else:p.setShader(c)
    if w:p.setStyle(skia.Paint.kStroke_Style);p.setStrokeWidth(w);p.setStrokeCap(skia.Paint.kRound_Cap);p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def grad(a,b,*c):return skia.GradientShader.MakeLinear([a,b],list(map(col,c)))
def glow(x,y,r,*c):return skia.GradientShader.MakeRadial((x,y),r,list(map(col,c)))
def start(w=1280,h=720):
    global ctx,surf
    surf=skia.Surface(w,h)
    ctx=surf.getCanvas()
    ctx.scale(w/1280,h/720)
def finish():return Image.fromarray(surf.makeImageSnapshot().toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)[:,:,:3])
def push(x=0,y=0,s=1,r=0,sy=None):
    ctx.save();ctx.translate(x,y);ctx.rotate(r);ctx.scale(s,s if sy==None else sy)
def pop():ctx.restore()
def box(x,y,w,h,c):ctx.drawRect(skia.Rect.MakeXYWH(x,y,w,h),paint(c))
def oval(x,y,w,h,c,l=0):ctx.drawOval(skia.Rect.MakeXYWH(x-w,y-h,w*2,h*2),paint(c,l))
def line(x,y,u,v,c,w=1):ctx.drawLine(x,y,u,v,paint(c,w))
def path(a,c,l=0):
    q=skia.Path()
    if isinstance(a,str):
        it=iter(re.findall(r'[MLCQZ]|-?(?:\d+\.?\d*|\.\d+)',a))
        for k in it:
            if k=='Z':q.close();continue
            n={'M':2,'L':2,'Q':4,'C':6}[k]
            {'M':q.moveTo,'L':q.lineTo,'Q':q.quadTo,'C':q.cubicTo}[k](*[float(next(it)) for _ in range(n)])
    else:
        q.moveTo(*a[0])
        for p in a[1:]: q.lineTo(*p)
        if not l:q.close()
    ctx.drawPath(q,paint(c,l))
def ease(x):
    t=min(1,max(0,x))
    return t*t*(3-2*t)
def curve(t,*points):
    if t<=points[0][0]:return points[0][1]
    for (x,a),(y,b) in zip(points,points[1:]):
        if t<y:return a+(b-a)*ease((t-x)/(y-x))
    return points[-1][1]
