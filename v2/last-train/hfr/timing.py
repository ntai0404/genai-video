"""Shot-specific exposure sheets. Cue boundaries are rounded once at the delivery rate."""
import math
from pathlib import Path as P
import numpy as np
from scipy.interpolate import PchipInterpolator

def nearest(t):
    return math.floor(t+.5)

def cuts(fps):
    return [nearest(n*fps/24) for n in (0,24,39,54,80,118,137,192)]

# First column is time in 60ths from start of tracking, even for 48 fps.
# At the high points the fist hangs. Pass the waist quickly. The coat tip trails the turn.
run = [
    (0,'pass',2),(2,'pass',3),(4,'pass',4),(6,'drive',4),(8,'pass',5),
    (10,'drive',5),(12,'pass',6),(13,'drive',6),(15,'drive',7),
    (16,'drive',8),(17,'drive',9),(18,'swing',1),(19,'swing',2),
    (20,'swing',3),(21,'swing',4),(23,'swing',5),(25,'swing',6),
    (27,'swing',7),(29,'swing',8),(30,'swing',3),(31,'swing',9),(32,'swing',2),
    (33,'swing',1),(34,'drive',1),(35,'pass',2),(37,'pass',3)
]

def tracking(fps):
    n=cuts(fps)[2]-fps
    t=np.arange(n)*60/fps
    times=[nearest(k*fps/60) for k,_,_ in run]
    ids=np.searchsorted(times,np.arange(n),side='right')-1
    # Two footfalls at 1.18 and 1.46. The body compresses slightly after each footfall.
    bob=PchipInterpolator([0,4,9,13,16,21,23,27,30,34,38],
                          [-33,-53,-22,-7,-22,-54,-56,-26,-8,-21,-50])
    pan=PchipInterpolator([0,10,18,25,32,38],[-365,-238,-222,-204,-171,-158])
    return [(run[k][1],run[k][2],round(float(pan(s))),round(float(bob(s)))) for k,s in zip(ids,t)]

def schedule(fps, revision=2):
    assert fps in (48,60)
    boundaries=cuts(fps)
    durations=np.diff(boundaries)
    def pose(shot,j,keys):
        coords=np.array(keys)
        curve=PchipInterpolator(coords[:,0],coords[:,1])
        return [(shot,nearest(curve(t))) for t in np.linspace(0,1,durations[j])]
    # Each strip has its own distinct timing. The shoe contact stays on the source drawings.
    items=pose('train',0,[(0,1),(.24,12),(.41,21),(.60,39),(.85,59),(1,65)])
    items+=[('track',i+1) for i in range(durations[1])]
    shoe=[(0,1),(1,4),(2,7),(3,13),(4,16),(5,19),(6.7,25),(8.1,31),
          (9.3,34),(10,37),(11.3,40),(12.6,43),(13.9,46),(14.7,49)]
    items+=[('stride',max(p for f,p in shoe if f<=t)) for t in np.linspace(0,14.99,durations[2])]
    items+=pose('platform',3,[(0,1),(.20,15),(.30,17),(.47,24),(.65,32),(.89,41),(1,41)])
    items+=pose('glass',4,[(0,1),(.24,16),(.45,31),(.65,47),(.87,63),(.95,65),(1,65)])
    if revision==2:
        items+=pose('departure',5,[(0,1),(.33,10),(.58,20),(.82,32),(1,41)])
    else:
        assert revision==3
        # Drawings 7 and 19 soften the little finger. Keep the train accelerating to the left.
        wave=[1,2,3,4,5,6,8,9,10,12,13,14,15,16,17,18,20,21,22,23,24,25,26,27,29,31,32,33]
        if fps==48:
            wave=[1,2,4,6,8,10,12,14,16,17,18,20,21,23,25,27,30,33]
        # Wave 37 and departure 25 are the same drawing. Join on that frame.
        wave.extend([34,35,36,37])
        assert len(wave)+16==durations[5]
        items+=[('wave',i) for i in wave]
        items+=[('departure',i) for i in range(26,42)]
    # Head falls, the eyelid rests, shoulder and fringe follow. Leave room to read the smile.
    items+=pose('echo',6,[(0,1),(.22,20),(.34,28),(.44,38),(.54,49),(.605,53),
                         (.680,66),(.755,81),(.842,95),(.952,113),(1,113)])
    assert len(items)==8*fps
    return items
