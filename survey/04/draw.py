from PIL import Image, ImageDraw
from subprocess import Popen,PIPE
import json,math
ff=Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x900','-r','24','-i','-','-c:v','libx264','-pix_fmt','yuv420p','hello.mp4'],stdin=PIPE)
poses=json.load(open('poses.json'))
for f,p in enumerate(poses):
    two=f>=60
    im=Image.new('RGB',(720,900),'#39275e' if two else '#98e2ed')
    g=ImageDraw.Draw(im)
    s=316 if two else 181
    def pt(k):
        x,y,z=p[k]
        return (320+x*s,(1240 if two else 752)-s*y)
    def dot(x,y,r,c):
        g.ellipse((x-r,y-r,x+r,y+r),fill=c)
    ink='#162837'
    dot(527,189,105,'#ffceb1' if two else '#fff2b0')
    for i in range(13):
        x=(113*i+f*1.8)%860-64
        dot(x,712+96*math.sin(i),145,'#5d4681' if two else '#40b6af')
    g.rectangle((0,752,720,900),fill='#ffeab2')
    g.ellipse((130,734,522,780),fill='#c7a47e')
    for side in 'LR':
        for chain in [('hip','knee','ankle'),('shoulder','elbow','hand')]:
            a=[pt(k+side) for k in chain]
            g.line(a,fill=ink,width=int(s*.155),joint='curve')
            dot(*a[1],s*.078,ink)
            dot(*a[-1],s*.126,ink)
            if chain[2]=='hand':dot(*a[-1],s*.095,'#fff5e3')
    x,y=pt('chin')
    g.rounded_rectangle((x-.38*s,y-.1*s,x+.38*s,y+1.15*s),radius=.28*s,fill='#ff8a38',outline=ink,width=8)
    dot(x,y+.74*s,.105*s,'#ffe464')
    x,y=pt('head')
    for u in [-1,1]:
        dot(x+u*s*.34,y-s*.38,s*.192,ink)
    dot(x,y,.55*s,ink)
    dot(x,y,.49*s,'#fff6db')
    for u in [-1,1]:
        dot(x+u*.2*s,y,.046*s,ink)
        dot(x+u*.315*s,y+.11*s,.06*s,'#ff9982')
    g.arc((x-.095*s,y+.035*s,x+.095*s,y+.186*s),0,180,fill=ink,width=6)
    ff.stdin.write(im.tobytes())
ff.stdin.close()
assert ff.wait()==0
