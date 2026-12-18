"""Last light / Tomorrow. All strokes are rebuilt from pose and eye/hand targets."""
from ink import *
import json, random
from pathlib import Path
talk=Path('phones.json').exists()
phones=json.loads(Path('phones.json').read_text('utf8')) if talk else []
ink='231e39';skin='ffdfbd'
def shape(q,c,w=2.3,edge=ink):
    path(q,c)
    if w:path(q,edge,w)
def sky(t):
    box(0,0,1280,720,grad((0,0),(0,666),'453673','b96c91','ff9b71','ffce81','fff5bc'))
    rng=random.Random(67)
    for j in range(34):
        x=(rng.random()*1600-t*(4+j%6))%1600-170;y=rng.randint(22,390)
        push(x,y,rng.uniform(.24,1.04),-4)
        path('M-158 3 L-47 -3 Q-22 -15 -5 -12 Q20 -43 53 -28 Q79 -31 88 -14 Q117 -20 147 -7 L244 -4 Q198 4 113 6 L-42 8 Z',('38fec59b','a3ffbc96','56fff3bd')[j%3])
        path('M-114 4 Q24 4 71 -4 L146 0 L240 -4 L138 4 L-57 10 Z','9cffe8b1')
        pop()
    oval(976,316,112,112,'fff7cc')
    oval(976,316,470,470,glow(976,316,470,'abfff7ae','42ffbb77','00ffe6a3'))
    path('M0 459 L238 381 L390 427 L575 394 L650 411 L751 401 L818 416 L1100 360 L1162 372 L1280 336 L1280 598 L0 598 Z','95b06780')
    for d,shade in enumerate(['bb778d','80567c','49385d']):
        x=-60-5*t*d
        while x<1350:
            u=rng.randint(27,88)+12*d;y=rng.randint(390,482)+d*57
            box(x,y,u,720-y,shade);box(x+u*.76,y,u*.24,720-y,'28ffd1a5')
            box(x+8,y-14,u*.32,14,shade)
            if rng.random()<.38:line(x+14,y,x+14,y-49,shade,2)
            for k in range(int((640-y)//15)):
                for z in range(int(u//13)):
                    if rng.random()>.58:box(x+5+z*12,y+9+k*15,6,4,'a7ffd59e')
            x+=u+1
    line(1116,136,1147,636,'55375b',12)
    for x,y in [(1118,152),(1121,202)]:
        line(x-61,y+6,x+58,y-6,'613e62',8)
        for u in [-50,36]:
            line(x+u,y+4,x+u-2,y-19,'59375a',7)
            path(f'M-20 {y-198+u*.38} Q530 {y+90+u*.5} {x+u} {y-13} Q1163 {y+19} 1430 {y-68}','5f426b',1.6)
    for k in range(3):
        x=850+t*18+k*67;y=188+k*18+10*sin(t+k);h=4*sin(t*8+k)
        path(f'M{x-12} {y+h} Q{x-5} {y-3} {x} {y+3} Q{x+4} {y-2} {x+10} {y+h-1}','754564',2)
    for x in range(26,1450,232):box(x,514,10,206,'332d51')
    for y in [515,619]:
        box(0,y,1280,11,'322949');box(0,y-1,1280,2,'fdae8b')
    oval(935,381,362,362,glow(935,381,362,'93fff5bc','40ffb376','00ffb15a'))
def eye(side,x,y,tilt,blink,wide,gaze,vertical,happy):
    push(x,y,side*(1 if side<0 else .88),tilt,1)
    path('M-39 -48 Q-4 -67 34 -57 Q12 -63 -22 -48 Z',ink)
    b=1-blink
    if blink>.48:
        path(f'M-40 0 Q-10 {13-24*happy} 43 -7 L50 -11',ink,6.6)
        line(34,-4,45,-13,ink,3.0)
        pop();return
    push(0,0,1,0,.06+(.94+wide*.26-happy*.14)*b)
    q='M-42 3 Q-32 -42 13 -34 Q38 -30 42 -11 Q31 29 -1 27 Q-28 27 -42 3 Z'
    path(q,'fff8e8')
    path('M-41 2 Q-29 -43 14 -33 L41 -12 Q-10 -29 -41 2','dcc8d3')
    cx=4+side*gaze;cy=-3+vertical
    oval(cx,cy,22.6,28.6,grad((0,-26),(0,24),'181535','313865','1c8c98','70efd7'))
    oval(cx,cy,22.6,28.6,'302042',2.6)
    oval(cx,cy-2,11.5,19,'201c44')
    path(f'M{cx-17} {cy+8} Q{cx} {cy+30} {cx+17} {cy+8} Q{cx} {cy+40} {cx-17} {cy+8}','99ffe3')
    for a in [-1,1]:
        line(cx+a*15,cy+10,cx+a*18,cy+14,'fff6b8',1.9)
    oval(cx+side*9,cy-13,7.7,7.7,'ffffff');oval(cx-side*10,cy+10,3.7,3.7,'fff7cc')
    oval(cx+side*14,cy-3,2,2,'fff6f0')
    path('M-45 7 Q-39 -36 0 -40 Q22 -43 37 -30 L48 -34 L41 -23 L55 -25 Q47 -11 32 -4 Q25 -32 1 -30 Q-26 -32 -45 7',ink)
    path('M8 27 Q23 24 29 16','80384b',1.9)
    pop()
    if blink>.46:
        push(0,0,1,0,.065+(.94+wide*.26-happy*.14)*b)
        path(q,grad((0,-28),(0,31),'f3a285','ffd5af'))
        path('M-42 3 Q-32 -42 13 -34 Q38 -30 42 -11 Q34 -16 -9 -16 Q-23 -12 -42 3',ink)
        pop()
    if blink>.44:path(f'M-40 2 Q-6 {-13*happy+13*(1-happy)} 42 -7',ink,blink*7)
    pop()
def lips(f):
    # half width and opening. Hold stress/length/tonal markers with the preceding phone.
    vis={'closed':(29,0),'open':(27,27),'spread':(35,11),'round':(14,19),'soft':(23,9),'rest':(24,0),'teeth':(29,5)}
    target='rest'
    for start,chunk in zip([30,165],phones):
        if not start<=f<start+chunk['pcmSamples']/800:continue
        for ph,lo,hi in chunk['phones']:
            if lo>(f-start+.5)*chunk['originalRate']/60:break
            if ph in ['b','m','p']:target='closed'
            elif ph in ['o','u','ɔ']:target='round'
            elif ph in ['i','e','j','ɛ']:target='spread'
            elif ph in ['a']:target='open'
            elif ph in ['v','s','ʃ']:target='teeth'
            elif ph in ['ɲ','ə','ɗ','ŋ','y','n','h','t','c']:target='soft'
            elif ph in ['.','$','^']:target='rest'
    return np.array(vis[target])
def mouth(x,y,w,h,smile):
    push(x,y)
    if h<1.7:
        path(f'M{-w} -2 Q0 {smile*13+1} {w} -3','7f3843',3)
    else:
        push(0,0,w/28,0,h/24)
        shape('M-28 -4 Q-7 -9 28 -4 Q18 19 0 19 Q-17 19 -28 -4','76273e',2,'862d3c')
        if h>7:path('M-20 8 Q-3 -1 18 9 Q0 27 -20 8','ff8880')
        if w>18:path('M-26 -4 Q0 -9 26 -4 L21 0 Q2 3 -20 0 Z','fff8dc')
        pop()
    path('M-7 24 Q0 26 7 23','c77568',1.55)
    pop()
def acting(t):
    x=450+curve(t,(0,-26),(1,0),(2.7,18),(4.8,0),(6,47),(7.3,70),(8.3,30),(9.42,65),(10.5,29),(12,10))
    y=266+6*sin(3*t)+curve(t,(0,18),(1.4,18),(1.9,-14),(3,3),(5,-4),(7.18,48),(8.6,8),(9.1,32),(9.6,-21),(11,-6))
    a=curve(t,(0,7),(1.5,5),(1.93,-10),(2.6,-5),(4.8,0),(5.6,-6),(7.35,10),(8.45,5),(9.12,8),(9.57,-12),(10.48,-7),(12,-3))+1.5*sin(4*t)
    wide=curve(t,(0,0),(1.43,0),(1.72,1),(2.8,.3),(4.2,.9),(5.6,.42),(7.2,.98),(7.76,0),(9.6,.6),(11,0))
    smile=curve(t,(0,0),(5.7,0),(6.5,.27),(7.18,.13),(8.12,1),(12,1))
    blink=max(exp(-((t-k)/.082)**2) for k in ([.21,2.36,4.91,5.52] if talk else [.63,1.37,3.94,5.55,7.47,8.93,10.9]))
    return x,y,a,wide,smile,blink
def face(t,f,a,wide,happy,blink):
    swing=sin(t*4-1)*13+sin(t*6)*4
    push(0,0,1,a)
    # A single continuous mass under the separated wind-blown locks.
    shape('M-175 16 C-203 -230 14 -238 103 -156 Q184 -114 137 60 L186 145 Q129 136 111 110 L122 137 Q100 146 85 148 L95 125 Q-20 171 -72 133 L-104 165 L-92 134 Q-147 167 -203 124 Z',grad((0,-198),(0,175),'534467','2b294b','1e1a39'))
    shape('M-119 -83 Q84 -183 129 -58 Q151 -3 132 65 Q127 102 62 145 Q37 164 16 154 Q-58 126 -98 76 Q-152 13 -119 -83',grad((0,-48),(0,131),'f39c83','ffdebf','ffe7c3'),2.8)
    path('M-116 -78 Q16 -141 128 -67 L138 -13 L100 -68 L121 -13 Q68 -34 62 -82 L14 -8 L29 -80 L-52 -20 L-57 32 L-104 72 Z','dc887e')
    for x in [-52,111]:
        oval(x,53,37,22,glow(x,53,37,'aaff7465','00ff867b'))
        for j in range(3):line(x-13+8*j,51,x-8+8*j,45,'bcdf786e',1.6)
    gaze=2 if talk else 9+3*sin(t*3)
    v=0 if talk else curve(t,(0,4),(1.4,4),(1.64,-3),(2.9,0),(4.4,-2),(6.4,3),(7.3,6),(9,4),(9.7,-4),(12,-2))
    eye(-1,-28,14,-5+wide*4,blink,wide,gaze,v,happy)
    eye(1,95,8,-2-wide*5,blink,wide,gaze,v,happy)
    path('M53 30 L61 50 L50 55','d07966',2);line(51,52,57,50,'fff5cf',3)
    if talk:
        w,h=.14*lips(f-1)+.72*lips(f)+.14*lips(f+1)
        if lips(f)[1]==0:h=0
    else:w,h=18+9*happy-6*wide,16*wide*(1-happy)+happy*ease((t-9.3)*4)*10
    mouth(43,94,w,h,happy)
    shape('M-101 27 C-160 -11 -161 73 -96 79 L-81 48 Z',skin)
    path('M-127 29 Q-106 22 -105 57 Q-118 40 -120 52','bc655d',3)
    # Fringe and hair glints
    shape('M-169 26 C-187 -130 -97 -211 8 -194 C82 -195 159 -143 156 -54 Q152 -12 169 32 Q138 22 113 -66 Q118 -45 126 -28 Q81 -49 69 -116 Q60 -62 16 -24 L33 -92 Q-4 -31 -59 -20 L-33 -63 Q-93 -6 -95 46 L-106 25 L-133 10 Z',grad((0,-187),(0,40),'5d476c','302c54','22233f'))
    path('M-152 -90 Q-66 -165 37 -152 Q-10 -148 -41 -122 L-24 -130 L-77 -97 L-64 -116 L-132 -76 Z','706187')
    path('M69 -170 Q145 -129 149 -70 L129 -93 L136 -73 Q102 -103 69 -170','ad6a83')
    path('M-98 -148 Q-38 -199 31 -186 Q101 -183 130 -132','ffbe8c',4.4)
    for j in range(6):
        path(f'M{-115+j*34} {-111-j%2*8} L{-127+j*34} {-96-j%2*8}', '73f9aaa1',2.6)
    for j in range(4):
        s=sin(4*t-.52*j)*14+swing
        u=-111-j*16
        shape(f'M{u} -92 Q{u+10} 33 {u-48+s} {127+j*16} Q{u-30+s} 108 {u-12} 61 L{u-20+s} 120 Q{u-26} -38 {u} -92','39335a',1.3)
    path(f'M-54 -168 Q-147 7 {-171+swing} 152','947190',2)
    for j in range(2):
        line(-124,-32+j*20,-77,-65+j*20,'382141',11)
        line(-124,-32+j*20,-77,-65+j*20,'ffb542',7)
        line(-120,-36+j*20,-89,-58+j*20,'fff2b5',2)
    push(-108,72,1,swing)
    line(0,0,0,27,'fee28b',2.3)
    shape([(0,20),(9,33),(0,49),(-9,33)],'ffb448',1.6)
    oval(0,33,3,4,'fffaab')
    pop()
    path(f'M-5 -189 Q-60 {-259+swing} -101 -207 Q-47 {-246+swing} -17 -185','372646',2.5)
    path('M135 66 Q128 94 100 114','fff9d6',4)
    pop()
def reach(t):
    x=curve(t,(0,268),(1.7,247),(2.64,249),(5.4,274),(6.41,362),(7.1,382),(7.35,374),(8.45,343),(9.08,351),(9.61,386),(10.6,359),(12,299))
    y=curve(t,(0,451),(1.7,483),(2.7,429),(5.55,412),(6.65,199),(7,185),(7.3,233),(8.36,178),(9.06,226),(9.57,52),(10.54,104),(12,211))
    return x,y
def coat(t):
    # scarf trail reacts with phase delay
    for j in range(2):
        a=59*(sin(2*t-.8*j)+.5*cos(3*t)) -65*ease((t-8.8)*2)
        b=42*cos(3*t-.4*j)
        push(-34,180+j*16,1,j*7-3)
        shape(f'M0 8 C-112 -50 -214 {a} -310 {-48+b} Q-401 {-84+a} -629 {-59+b} Q-493 {-148+b} -268 {-93+b} C-179 {a-55} -91 -91 0 -30 Z','cf3450' if j else '932744')
        path(f'M-11 -30 Q-124 -104 -286 {-86+b} Q-398 {-129+b} -607 {-63+b}','ff8a55',4)
        pop()
    shape('M-59 76 L57 90 L80 214 L-96 227 Z','ce7662')
    shape('M-86 174 Q-242 195 -223 426 L-252 726 L195 727 L174 278 Q169 180 64 173 Z',grad((-200,201),(84,435),'445078','263257','131d37'),4)
    path('M-200 251 L-122 218 L-189 369 L-221 386 Z','65719b')
    shape('M-135 177 L-42 177 L46 248 L64 202 L121 206 L79 271 L106 292 L49 471 L-92 305 L-64 275 Z','394d76')
    path('M-45 232 L50 415 L76 247 Z','fff6da')
    path('M-106 180 L-91 199 L-236 496 L-275 504 Z','191b37')
    shape('M-134 211 L-103 201 L75 471 L32 490 Z','824244')
    line(-111,217,48,463,'fc9863',3)
    push(-43,343,.97,-31)
    box(-23,-17,46,39,'f8ba62');box(-15,-11,30,27,'70314a');box(-15,-3,32,5,'ffc979')
    pop()
    shape('M-130 130 Q-32 194 98 146 L112 218 Q-6 274 -137 200 Z','d63247',3)
    path('M-121 147 Q-15 208 99 155 L105 184 Q19 242 -117 187 Z','fa5942')
    path('M-115 137 Q-16 182 92 149','ffc06e',4)
    line(64,346,96,361,'d0ad77',2)
    for j in range(3):oval(84,346+54*j,6,6,'ffce79')
def arm(t):
    x,y=reach(t)
    ox,oy=139,250
    r=hypot(x-ox,y-oy)
    theta=atan2(y-oy,x-ox)+acos(max(-1,min(1,(r*r+189**2-205**2)/(378*r))))
    u=ox+189*cos(theta);v=oy+189*sin(theta)
    # two sleeves, then cuff, palm, thumb and independently curled fingers
    for j,(xx,yy,xx2,yy2) in enumerate([(ox,oy,u,v),(u,v,x,y)]):
        l=hypot(xx2-xx,yy2-yy)
        push(xx,yy,1,degrees(atan2(yy2-yy,xx2-xx)))
        k=47-j*9
        shape(f'M-3 {-k} Q{l*.5} {-k-3} {l} {-k+6} Q{l+49} 4 {l} {k-6} Q80 {k+10} -5 {k} C-70 36 -69 -48 -3 {-k} Z',grad((0,-k),(0,k),'687096','373f67','192441'),3)
        path(f'M-7 {-k+4} Q72 {-k-3} {l-3} {-k+9}','ffa972',4)
        path(f'M6 {-k+6} Q30 -27 56 21 Q24 -4 13 6 Q27 0 30 16 L-6 10 Z','55393d66')
        path(f'M{l-18} {-k+8} L{l-56} 8 L{l-20} -1 L{l-64} 25','313155',3)
        if j:
            shape([(l-45,-39),(l-4,-34),(l,35),(l-44,37)],'ca3947')
            line(l-34,-35,l-34,31,'ffb264',7)
        pop()
    rot=curve(t,(0,44),(2.5,26),(5.6,20),(6.85,-14),(7.3,-4),(8.42,-18),(9.09,-4),(9.69,-38),(10.74,-16),(12,1))
    push(x,y,1,rot)
    shape('M-7 -14 Q4 -19 17 -26 Q30 -42 43 -41 Q50 -39 45 -32 L34 -15 L56 -16 L68 8 Q37 21 3 18 Z','eca08a')
    for j in range(4):
        curl=-7-5*(3-j)-14*sin(t*4-j*.24)-23*exp(-((t-7.6)/.52)**2)
        push(43+j*2,-10+j*6,1,curl)
        n=[52,67,60,48][j]
        shape(f'M0 0 L29 -2 Q{n-10} -15 {n} -14 Q{n+6} -9 {n-2} -4 L32 9 L-2 12 Z',skin,1.65,'98475a')
        pop()
    path('M-8 -14 Q24 -10 48 -12 L65 9 Q26 25 3 16 Z',skin)
    path('M1 16 Q31 21 56 14','ab585b',1.6)
    pop()
def fire(t):
    x,y,ang,*_=acting(t)
    u,v=reach(t)
    # settle over the palm and leave on the upstroke
    a=ease((t-5.3)/1.78)
    bx=(1-a)*(1165-73*t+62*sin(2.9*t))+a*(x+u+50)
    by=(1-a)*(361-25*t+82*cos(2.48*t))+a*(y+v-62+8*sin(5*t))
    b=ease((t-9.43)/2.8)
    return (bx*(1-b)+(1210+64*sin(5*t))*b,by*(1-b)+(-120+125*cos(4*t))*b)
def light(t):
    for k in reversed(range(16)):
        x,y=fire(max(0,t-k*.031))
        oval(x,y,8-k*.42,8-k*.42,'78ffec8c')
    x,y=fire(t)
    oval(x,y,164,164,glow(x,y,164,'e6fffbb4','6dffb34c','00ff961b'))
    line(x-66,y,x+66,y,'5fffe8ad',1.5)
    line(x,y-53,x,y+53,'62ffebba',1.1)
    push(x,y,.94+.12*sin(11*t),18*sin(t*3))
    for j in [-1,1]:
        push(0,0,j,0,.66+.28*cos(t*17))
        path('M-3 0 Q17 -49 47 -38 Q45 -6 5 4 Z','fffbd9')
        path('M0 0 L42 -34 L15 -4 Z','ffe780')
        path('M3 1 Q30 -1 26 22 Q9 20 3 1 Z','fff9a7')
        pop()
    oval(0,0,9,12,'fffef3');pop()
    for j in range(17):
        q=fract(t*.86+j*.73)
        px=x+119*q*cos(1.71*j);py=y+90*q*sin(1.71*j)
        sparkle(px,py,(1-q)*7)
def fract(x):return x-floor(x)
def sparkle(x,y,r):
    push(x,y,r,5)
    path([(0,-1.49),(.25,-.2),(1,0),(.2,.2),(0,1.5),(-.25,.2),(-1,0),(-.2,-.2)],'fff8b9');pop()
def frame(f,t,w,h,solo=False):
    start(w,h)
    x,y,a,wide,happy,blink=acting(t)
    if talk:x,y,a,wide,happy=640,348,1.2*sin(t*3),.05,.55
    close=72<=f<134 and not talk
    if solo:
        box(0,0,1280,720,'202020')
        push(441-x,258-y)
    elif talk:push(640-640*1.89,334-348*1.89,1.89)
    elif close:
        zoom=2.18+(f-72)*.004
        push(509-x*zoom,313-y*zoom,zoom)
    elif f>=216:push(90,60,.853)
    else:push()
    if not solo:
        if not talk and f>=216:
            push(-108,-72,1.19)
            sky(t)
            pop()
        else:sky(t)
    push(x,y)
    coat(t)
    face(t,f,a,wide,happy,blink)
    if not talk:arm(t)
    pop()
    if not solo:
        if not talk:light(t)
        for j in range(48):
            px=(j*971-t*(28+j%15))%1280
            py=(j*77+t*9+31*sin(j+t*2))%720
            if abs(px-x)>157: sparkle(px,py,.7+3*(.5+.5*cos(t*3+j)))
    pop()
    return finish()
