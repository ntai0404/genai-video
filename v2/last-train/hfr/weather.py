"""Independent projected rain and ballistic splash pass, always evaluated in seconds."""
import cv2 as cv
import numpy as np
from timing import cuts
import subprocess as sp
from pathlib import Path as P

W,H=816,459
cv.setNumThreads(1)

def seed():
    rng=np.random.default_rng(15947)
    # Relative to lens, in metres. Recycle a larger window than the gate to avoid visible resets.
    rain=[]
    for count,z,opacity in [(340,8,14),(175,4.2,24),(84,2.3,32)]:
        for i in range(count):
            distance=rng.uniform(.89,1.17)*z
            scale=560/distance
            rain.append((rng.uniform(0,W+120),rng.uniform(0,H+120),scale,
                         scale*rng.uniform(5.2,7.2),opacity*rng.uniform(.42,1.2),rng.uniform(0,6.28)))
    splash=[]
    # Land on the glints by the heel and toe. The second footfall trails the first.
    for when,spot,waterline,sign,n in [(1.75,418,381,-1,65),(1.75,730,375,1,43),
                                       (2.03,290,355,1,35),(2.03,120,360,-1,38)]:
        for i in range(n):
            scale=rng.uniform(890,1190)
            splash.append((when+rng.uniform(0,.046),spot+rng.uniform(-17,17),waterline+rng.uniform(-3,4),
                          sign*rng.uniform(.14,.95)*scale,rng.uniform(.35,1.65)*scale,
                          9.81*scale,rng.uniform(42,158)))
    return rain,splash

def layer(fps):
    rain,splash=seed()
    boundaries=cuts(fps)
    with sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size',
                   f'{W}x{H}','-framerate',str(fps),'-i','-','-c:v','ffv1','-threads','3',
                   f'hfr/fx{fps}.mkv'],stdin=sp.PIPE) as proc:
        for frame in range(8*fps):
            t=frame/fps
            s=int(np.searchsorted(boundaries,frame,side='right'))
            lateral=(t-1)*5.4 if s==2 else 0
            wind=-.72-(5.4 if s==2 else 0)
            speed=1/64 if s==2 else 1/78
            matte=np.zeros((H,W,3),np.uint8)
            for u,v,scale,vy,level,phase in rain:
                x=(u+(-.72*t-lateral)*scale)%(W+120)-60
                y=(v+vy*t)%(H+120)-60
                if s in [1,5] and x>174:
                    continue
                gain=.86+.14*np.sin(phase+7*t)
                g=level*gain*(.38 if s in [1,5] else .75 if s==3 else 1.38 if s==2 else .88)
                cv.line(matte,(round(x),round(y)),(round(x+wind*speed*scale),round(y+vy*speed)),
                        (g*1.14,g*1.05,g),1,cv.LINE_AA)
            if s==3:
                for when,u,v,vx,vy,gravity,level in splash:
                    dt=t-when
                    if dt<=0 or dt>2*vy/gravity:
                        continue
                    x=u+dt*vx
                    y=v-vy*dt+.5*gravity*dt*dt
                    g=level*(1-.55*dt*gravity/(2*vy))
                    cv.line(matte,(round(x),round(y)),(round(x+vx*.004),round(y+(.004*(gravity*dt-vy)))),
                            (g*.55,g*.83,g),1,cv.LINE_AA)
            proc.stdin.write(cv.GaussianBlur(matte,(3,3),.57).tobytes())
        proc.stdin.close()
        assert proc.wait()==0

if __name__=='__main__':
    for rate in (60,48):
        layer(rate)
        print(rate,'FX',flush=True)
