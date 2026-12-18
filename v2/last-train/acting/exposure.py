"""Frame numbers start at zero. Coordinates for the track are in final screen pixels."""
from pathlib import Path as P
import numpy as np
from scipy.interpolate import PchipInterpolator
import shutil

root=P('acting')
old='c1a2a72fa9201d0967c0488c3a7041ec82adae61ed0b014920ad0a9f0eee34dd'

def ramp(keys):
    xy=np.array(keys)
    f=PchipInterpolator(xy[:,0],xy[:,1])
    return np.rint(f(np.arange(keys[0][0],keys[-1][0]+1))).astype(int).tolist()

# Frame, drawing, horizontal position under supporting shoe, bottom, running phase.
# Explicitly avoid RIFE around limb crossings. Right and left strikes at 71 and 88.
action=[
 (0,37,158,340,0),(3,41,104,340,0),(5,45,65,342,0),(6,1,55,343,0),
 (7,3,42,338,None),(8,5,224,335,None),(10,7,222,335,None),
 (11,9,214,338,1),(12,11,193,338,1),(14,13,166,339,1),
 (17,17,119,338,1),(19,21,83,339,1),(22,25,34,338,1),
 (24,27,33,327,None),(26,29,254,332,None),(27,31,230,336,None),
 (28,33,208,340,2),(31,37,156,340,2),(34,41,103,340,2),
 (36,45,66,342,2),(37,1,56,343,2)]

def track():
    poses=[]
    # Match floor in the background plate. Project each support point to a stationary
    # world position for its stance. Travel of the camera is shared with the splashes.
    for frame in range(38):
        f,k,u,v,phase=max(row for row in action if row[0]<=frame)
        x=round(55+14.0*frame)
        if phase is not None:
            world=[386,924,1479][phase]
            # Sample the ground pan on each change of drawing during stance.
            camera=world-round(2*u)-round(55+14.0*f)
            x=world-camera-round(2*u)
        else:
            camera={7:176,8:226,10:287,24:520,26:585,27:605}[f]
        y=790-2*v
        if phase is None:
            y-= {7:16,8:30,10:14,24:29,26:39,27:17}[f]
        poses.append(dict(cel=k,x=x,y=y,camera=camera,phase=phase,sole=[u,v]))
    return poses

def iris():
    # The sudden saccade is a single drawing change. Omit the muddy in-between.
    return [1,1,2,2,3,4,5,6,7,8,9,10,11,15,16,17,18,19,20,21,22,23,24,25,25,25,25,25,25,25,25,25,25,25,25,25]

def end():
    # Match breath 21 and resolve 17. Gaze first, train wind, jaw relaxes, smile.
    a=ramp([(0,1),(7,5),(13,9),(17,13),(22,17),(27,21)])
    b=ramp([(0,18),(8,29),(15,34),(24,47),(28,49),(41,62),(47,65),(61,79),(69,81)])
    return [('breath',i) for i in a]+[('resolve',i) for i in b]

def greet():
    # Follow the hand at collar height, lead with the thumb and fan the fingers.
    start=ramp([(0,1),(7,5),(15,9),(21,13),(27,20)])+[21,23,26,27,29,31,32,34]
    unfold=[1,4,6,8,9,11,12,13,17,18,19,20,21,22,23,24,25,27,29,33]
    return ([('greet',i) for i in start]+[('open',i) for i in unfold]+
            [('greet',i) for i in (49,50,50,51,51,52,52,53,53)])

def shoes():
    return [1,2,3,4,5,6,7,8,10,12,13,14,15,16,17,18,19,20,21,22,23,25,27,29,31,32,33,34,36,37,38,40,42,44,46,48,49]

def gather(items,directory=root/'selected'):
    directory.mkdir(exist_ok=True)
    for name,k in sorted(set(items)):
        tile=f'{k:03}.png'
        src=(P('../production-check/anim/stride/out') if name=='shoe' else root/name/'out')/tile
        shutil.copyfile(src,directory/f'{name}-{tile}')

if __name__=='__main__':
    seq=track()
    assert len(end())==98 and len(iris())==36
    print([p['camera'] for p in seq])
    assert len(greet())==65
    gather([item for item in greet() if item[0]=='open'],root/'hand')
    # The retained R4 restoration includes the full previous wave for comparison.
    lift=set(ramp([(0,1),(7,5),(16,9),(23,13),(30,20),(36,29),(41,37)])+
             [41,42,43,44,45,49,50,51,52,53])
    assert all(k in lift for s,k in greet() if s=='greet')
    gather([('greet',i) for i in lift],root/'lift')
    gather([('dash',p['cel']) for p in seq]+[('glint',i) for i in iris()]+end()+[('shoe',i) for i in shoes()])
