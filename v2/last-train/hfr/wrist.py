"""Check selected cel coordinates against the exposure sheet. No camera displacement in this metric."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np
from timing import tracking

def locate(sheet,i):
    root='takes' if sheet=='sprint' else 'hfr/raw'
    frame=cv.imread(f'{root}/{sheet}-{i:03}.png')
    mask=cv.inRange(cv.cvtColor(frame,cv.COLOR_BGR2HSV),(5,85,124),(25,220,251))
    mask[:121]=0
    mask=cv.morphologyEx(mask,cv.MORPH_OPEN,np.ones((7,7),np.uint8))
    count,_,stats,centers=cv.connectedComponentsWithStats(mask)
    # Closest connected skin region to the hand position identified on each drawing.
    marks={'sprint':{5:(317,292),6:(432,162),7:(445,144),8:(335,272)},
           'swing':{1:(277,287),2:(312,266),3:(338,227),4:(369,188),5:(389,156),
                    6:(399,142),7:(398,157),8:(372,190),9:(317,256)}}
    target=marks[sheet][i]
    pts=[centers[k] for k in range(1,count) if stats[k,4]>350]
    p=min(pts,key=lambda v:np.linalg.norm(v-target))
    assert np.linalg.norm(p-target)<9
    return list(map(int,p))

def report(fps):
    if fps==24:
        poses=json.loads(Path('new/tracking.json').read_text('utf8'))['poses']
        assert len(poses)==15 and len(set(poses))==9
        seq=[('sprint',n) for n in poses[poses.index(5):poses.index(8)+1]]
    else:
        seq=[(s,n) for s,n,_,_ in tracking(fps) if s=='swing']
    pts=[locate(*p) for p in seq]
    peak=int(np.argmin(np.array(pts)[:,1]))
    dist=np.linalg.norm(np.diff(pts,axis=0),axis=1)
    return dict(celXY=pts,up=round(float(max(dist[:peak])),1),down=round(float(max(dist[peak:])),1))

if __name__=='__main__':
    for fps in [24,48,60]:
        print(fps,report(fps))
