"""A night performance. Project the actual 05_11 skeleton with depths retained."""
from ink import *
from pose import joints
P,tree=joints('05_11.bvh')
# Discard BVH rest pose. Estimate support plane from local lows without locking horizontal steps.
from scipy.ndimage import minimum_filter1d,gaussian_filter1d
low=np.min([P[s+k][:,1] for k in ('Foot','ToeBase','ToeBaseTip') for s in ('Left','Right')],axis=0)
floor=gaussian_filter1d(minimum_filter1d(low,29),5)
for point in P.values():point[:,1]+=0.29-floor
def project(x):
    u,v,z=x
    k=1510/(101+.44*u-.898*(z-18))
    return np.array([640+(.898*u+.44*(z-18))*k,350+(13-v)*k,k])
def joint(n,i):return project(P[n][i])
def body(i):
    pts={n:project(t[i]) for n,t in P.items()}
    strokes=[]
    def part(a,b,r,q,shade='ivory'):
        p=pts[a];e=pts[b]
        strokes.append(((p[2]+e[2])/2,p,e,r,q,shade))
    for s in ('Left','Right'):
        part(s+'UpLeg',s+'Leg',1.23,.67,'ink')
        part(s+'Leg',s+'Foot',.72,.37,'ink')
        part(s+'Foot',s+'ToeBase',.45,.32,'gold')
        part(s+'ToeBase',s+'ToeBaseTip',.34,.21,'gold')
        part(s+'Arm',s+'ForeArm',.72,.5)
        part(s+'ForeArm',s+'Hand',.52,.30)
        part(s+'Hand',s+'FingerBase',.37,.36,'gold')
        part(s+'FingerBase',s+'HandIndex1',.35,.19,'gold')
        part('Spine1',s+'Arm',.9,.72)
        part('Hips',s+'UpLeg',1.8,1.2,'ink')
    part('Hips','Spine',2.09,1.62,'ink')
    part('Spine','Spine1',1.66,2.15)
    part('Spine1','Neck',1.8,.68)
    part('Neck','Head',.64,.65,'gold')
    part('Head','HeadTip',1.54,1.52,'gold')
    palette={'ink':['203355','467f94','183454'],'gold':['db662e','fff8b1','e89350'],'ivory':['94cbc7','fff9d9','4cacae']}
    for _,a,b,r,q,colr in sorted(strokes,key=lambda x:x[0]):
        x,y,k=a;u,v,h=b
        r*=k;q*=h
        l=hypot(u-x,v-y)
        push(x,y,1,degrees(atan2(v-y,u-x)))
        sh=grad((0,-r),(0,r),*palette[colr])
        path([(0,-r),(l,-q),(l,q),(0,r)],sh)
        oval(0,0,r,r,sh);oval(l,0,q,q,sh)
        line(0,-r,l,-q,'bef8d588',1.35)
        pop()
    for s in ('Left','Right'):
        x,y,k=pts[s+'Hand']; oval(x,y,3.8,3.8,'fffec7')
def frame(f,t,w,h):
    i=f*4+1
    start()
    box(0,0,1280,720,grad((0,0),(0,720),'080e26','1a3a58','0c2736','071129'))
    oval(655,310,644,644,glow(655,310,644,'ab258999','571d637f','00000000'))
    for r in (260,264,290):
        oval(640,318,r,r,'85fac582',1.3)
    for k in range(120):
        a=2*pi*k/120+.06*t
        m=278 if k%5 else 272
        line(640+290*sin(a),318+290*cos(a),640+m*sin(a),318+m*cos(a),'86eecc8e',1.4)
    for y in [0,1]:
        for j in range(6):
            x=48+j*28 if not y else 1280-48-j*28
            box(x,0,8,522,grad((0,0),(0,530),'02fffbcb','55bfe8cd','04bdfdea'))
    box(0,530,1280,190,grad((0,530),(0,720),'102f42','16324b','080f25'))
    for r in [350,411,420,436]:oval(640,552,r,r*.208,'68e0bf8a',1.5)
    for j in range(150):
        x=(637*j+42*sin(j+t))%1280;y=(j*137-t*(7+j%13))%630
        oval(x,y,1+j%3*.3,1+j%3*.3,'92ffe59b')
    for s in ('Left','Right'):
        x,y,k=project(P[s+'ToeBase'][i]*[1,0,1])
        opacity=int(136/(1+.88*max(0,P[s+'ToeBase'][i,1]-.4)))
        oval(x,y,64,8,('%02x'%opacity)+'03091e')
        # Short exposure ribbons follow the recorded wrists, no invented motion.
        for j in range(max(1,i-54),i,2):
            a=joint(s+'Hand',j);b=joint(s+'Hand',min(i,j+2))
            u=(54-i+j)/54
            line(*a[:2],*b[:2],('%02x'%int(214*u))+('ffbf76' if s=='Left' else '6ff2e6'),u*4+.3)
    body(i)
    return finish()
