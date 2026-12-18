"""Depth pass for rain, surface spray and glints. Only synthetic light here."""
from exposure import root,track,P
import sys,math
sys.path.insert(0,str(P(__file__).resolve().parents[1]/'hfr'))
from weather import seed,W,H,cv,np,sp

def glint(field,x,y,energy,width,color):
    x,y=round(x),round(y)
    if energy<.01 or x<0 or y<0 or x>=W or y>=H:
        return
    r=round(width*3)
    roi=field[max(0,y-r):y+r+1,max(0,x-r):x+r+1]
    a,b=np.ogrid[max(-r,-y):min(r+1,H-y),max(-r,-x):min(r+1,W-x)]
    val=np.exp(-(a**2+b**2)/(2*width**2))[:,:,None]*np.array(color)
    cv.add(roi,np.clip(val*energy,0,255).astype('uint8'),dst=roi)

def anim():
    rain,splashes=seed()
    rng=np.random.default_rng(118)
    poses=track()
    kicks=[]
    for mark,world in [(59,386),(71,924),(88,1479)]:
        for i in range(125):
            scale=158*rng.uniform(.86,1.14)
            kicks.append((mark+rng.uniform(0,2),world/2+rng.uniform(-25,12),scale*rng.uniform(-1.75,.54),
                         scale*rng.uniform(.42,2.2),9.81*scale,rng.uniform(38,185)))
    cloud=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(1.1,4),rng.uniform(-2,2)) for _ in range(110)]
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}',
         '-framerate','60','-i','-','-c:v','ffv1','-threads','3',root/'light5.mkv']
    with sp.Popen(cmd,stdin=sp.PIPE) as ff:
        for f in range(480):
            light=np.zeros((H,W,3),np.uint8)
            t=f/60
            run=60<=f<98
            if 24<=f<60:
                # Pulse on the actual reflected lamp as the eye comes into focus.
                e=math.exp(-((f-42)/4.2)**2)
                glint(light,305,233,e,52,(23,91,172))
                glint(light,305,233,e,8,(137,214,255))
                glint(light,536,349,math.exp(-((f-54)/3.3)**2),5,(255,251,221))
            if 60<=f<200 or f>=382:
                for u,v,scale,vy,level,phase in rain:
                    wind=-.72-(5.6 if run else 0)
                    if f>=382:
                        wind+=1.55*math.exp(-((f-450)/16)**2)
                    x=(u+(-.72*t-(t-1)*5.6*run)*scale+max(0,min(f-435,28))*scale*.013)%(W+120)-60
                    y=(v+vy*t)%(H+120)-60
                    g=level*(.88+.12*math.sin(phase+7*t))*(1.4 if run else .74)
                    # The common seed already stores vertical velocity in px/s.
                    dx,dy=wind*scale/68,vy/68
                    assert 0<dy<32 and abs(dx)<32
                    cv.line(light,(round(x),round(y)),(round(x+dx),round(y+dy)),
                            (g*1.15,g*1.04,g),1,cv.LINE_AA)
                drops=[]
                if run:
                    pan=poses[f-60]['camera']/2
                    drops=[((f-when)/60,spot-pan,395,vx,vy,acc,amp) for when,spot,vx,vy,acc,amp in kicks]
                    for base in [5,30]:
                        x=(base-(f-60))*70+460
                        for y,r in [(84,29),(107,17),(95,80)]:
                            glint(light,x,y,.51,r,(45,117,201) if r<50 else (18,40,75))
                if 98<=f<135:
                    drops=[(t-when,spot,y,u,v,acc,g) for when,spot,y,u,v,acc,g in splashes]
                for dt,x,y,u,v,acc,g in drops:
                    if dt<=0 or dt>=2*v/acc:
                        continue
                    x+=u*dt
                    y+=.5*acc*dt*dt-v*dt
                    k=g*(1-.40*dt*acc/(2*v))
                    cv.line(light,(round(x),round(y)),(round(x+u*.006),round(y+(acc*dt-v)*.006)),
                            (.65*k,.88*k,1.3*k),1,cv.LINE_AA)
                if f>=409:
                    # Shed water from the whipping locks after the head has lifted.
                    for u,v,z,phase in cloud:
                        elapsed=(f-427)/60+phase/12
                        if not 0<elapsed<.61:
                            continue
                        scale=365/z
                        x=502+u*.14+scale*elapsed*(2.7+.35*phase)
                        y=28+v*.29+scale*(4.905*elapsed**2-(1.25+.8*phase)*elapsed)
                        k=math.sin(math.pi*elapsed/.61)**2
                        glint(light,x,y,k,3/z,(146,142,138))
                    glint(light,372,58,math.exp(-((f-436)/7)**2),29,(12,31,61))
            ff.stdin.write(cv.GaussianBlur(light,(3,3),.6).tobytes())
        ff.stdin.close()
        assert ff.wait()==0

if __name__=='__main__':
    anim()
