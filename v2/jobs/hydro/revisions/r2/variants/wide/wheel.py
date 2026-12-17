"""Hydropower, isolated RGB shot. OpenCV draws into an RGB canvas."""
from math import sin, cos, pi
import cv2 as cv
import numpy as np
from PIL import Image

def wheel(u,w,h):
    rgb=np.empty((h,w,3),dtype=np.uint8)
    sky=(9,35,57)
    rgb[:]=sky
    R=min(w,h)*.285
    X,Y=w*.475,h*.425
    grid=(16,51,72)
    deep=(6,23,41)
    aqua=(49,227,222)
    foam=(187,255,236)
    gold=(255,178,56)
    hot=(255,234,144)
    copper=(168,79,27)
    tau=2*pi
    def xy(x,y):return round(X+R*x),round(Y+R*y)
    def px(r):return max(1,round(r*R))
    def path(points,c,b=.006,loop=False):
        cv.polylines(rgb,[np.int32([xy(*p) for p in points])],loop,c,px(b),cv.LINE_AA)
    def dot(x,y,r,c):
        cv.circle(rgb,xy(x,y),px(r),c,-1,cv.LINE_AA)
    def fill(ps,c):cv.fillPoly(rgb,[np.int32([xy(*p) for p in ps])],c,cv.LINE_AA)
    def ring(r,c,b):
        cv.circle(rgb,xy(0,0),px(r),c,px(b),cv.LINE_AA)
    def rotor(x,y):return (rad[0]*x-rad[1]*y,rad[1]*x+rad[0]*y)
    for j in range(-18,19):
        z=j*.25
        path([(z,-4),(z,4)],grid)
        path([(-4,z),(4,z)],grid)
    for y in (-1.25,-.75,.75,1.25):
        for x in (-2.5,1.5,2.5):
            path([(x-.027,y),(x+.027,y)],(77,121,140))
            path([(x,y-.027),(x,y+.027)],(77,121,140))
    # Dark sump under the runner.
    for j,c in enumerate([(11,65,92),(14,108,134),(9,52,73)]):
        ps=[(i/20,1.06+j*.063+.021*sin(i*.5+2*j-u*18)) for i in range(-68,69)]
        fill(ps+[(3.45,4.5),(-3.45,4.5)],c)
        path(ps,(25,163,176) if j==1 else grid)
    for j in range(25):
        x=(j*2.31+u*3.5)%6.4-3.2
        y=1.19+(j*7%11)*.05
        path([(x,y),(x+.04+(j%4)*.04,y)],(24,97,117))
    # Degree scale, cast brass rim, and foreshortened cup blades.
    ring(1.085,(29,97,117),.007)
    for i in range(96):
        a=tau*i/96
        rad=cos(a),sin(a)
        path([rotor(1.084,0),rotor(1.145 if i%4==0 else 1.107,0)],(70,128,139))
    dot(0,0,.91,deep)
    for i in range(16):
        a=tau*i/16+u*5.55
        rad=cos(a),sin(a)
        if i%2==0:
            fill([rotor(x,y) for x,y in ((.16,-.07),(.76,-.036),(.76,.036),(.16,.07))],copper)
            path([rotor(.16,0),rotor(.73,0)],gold,.043)
        fill([rotor(x,y) for x,y in ((.73,-.13),(.97,-.13),(1,.085),(.77,.16))],(121,63,34))
        fill([rotor(x,y) for x,y in ((.8,-.11),(.97,-.13),(1,.06),(.84,.11))],gold)
        path([rotor(.805,-.115),rotor(.974,-.13),rotor(1,.06)],hot,.018)
        dot(*rotor(.9,-.015),.024,copper)
        dot(*rotor(.9,-.015),.012,hot)
    for r,c,b in [(.779,copper,.06),(.78,gold,.021),(.693,gold,.03),(.653,copper,.011),(.29,gold,.025)]:
        ring(r,c,b)
    # Jet from a cutaway feed pipe, with advecting white streaks.
    def jet(x):
        return -1.21+.46*max(0,x+.39)**2
    for j,c in enumerate([(19,133,170),aqua,foam]):
        ps=[(x/40,jet(x/40)+.05-.062*j+.012*sin(x*.35-20*u)) for x in range(-140,18)]
        path(ps,c,[.15,.13,.018][j])
    for j in range(21):
        x=(j*.37+u*5.3)%3.8-3.4
        y=.032*sin(53*j)
        path([(x,jet(x)+y),(x+.09,jet(x+.09)+y)],foam,.012)
    path([(-3.4,-1.077),(-.67,-1.077)],(51,115,132),.07)
    path([(-3.4,-1.036),(-.67,-1.036)],deep,.016)
    for i in range(36):
        a=(i*.617+u*3.65)%1
        x=.33+a*(.39+.57*(i%6)/6)
        y=-.995-(.8+.5*sin(i*47))*a+1.85*a*a
        dot(x,y,.01+.018*(1-a),foam if i%3==0 else aqua)
    # Generator axle and amber pulses leaving the runner.
    wire=[(0,0),(.45,0),(.66,.205),(3.4,.205)]
    for b,c in [(.112,deep),(.066,(151,84,33)),(.027,gold),(.01,hot)]:path(wire,c,b)
    for i in range(6):
        x=.73+((i*.53+u*3.05)%3.18)
        path([(x-.07,.205),(x+.036,.205)],hot,.034)
        dot(x,.205,.021,(255,255,228))
    for r,c in [(.257,copper),(.225,gold),(.174,deep),(.116,hot),(.083,gold)]:dot(0,0,r,c)
    for i in range(6):
        a=tau*i/6+u*5.55
        dot(.203*cos(a),.203*sin(a),.017,deep)
    return Image.fromarray(rgb)
