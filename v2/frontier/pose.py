"""Forward kinematics for CMU 05_11. Coordinates retain BVH units and source time."""
import hashlib, io
import numpy as np
from scipy.spatial.transform import Rotation
from pathlib import Path

def joints(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!='50e801a21638ee2abf89fadba0ac99acd6de1650fca3510dc790fdd600fb3418':
        raise ValueError('motion pin')
    hierarchy,frames=raw.decode('ascii').split('MOTION')
    names=[]; parents={}; stack=[]; offset={}
    for line in hierarchy.splitlines():
        t=line.split()
        if not t: continue
        if t[0] in ('ROOT','JOINT','End'):
            nextname=t[1] if t[0]!='End' else stack[-1]+'Tip'
            if t[0]!='End':names.append(nextname)
        elif t[0]=='{':
            parents[nextname]=stack[-1] if stack else None
            stack.append(nextname)
        elif t[0]=='}':stack.pop()
        elif t[0]=='OFFSET':offset[stack[-1]]=np.array(t[1:],float)
        elif t[0]=='CHANNELS':assert t[-3:]==['Zrotation','Yrotation','Xrotation']
    lines=frames.strip().splitlines()
    assert abs(float(lines[1].split()[-1])*120-1)<.00001
    x=np.loadtxt(io.StringIO('\n'.join(lines[2:])))
    assert x.shape==(592,3+3*len(names))
    P={};R={}
    for name in parents:
        parent=parents[name]
        if name in names:
            i=names.index(name)*3+3
            rot=Rotation.from_euler('ZYX',x[:,i:i+3],degrees=True).as_matrix()
        else:rot=np.eye(3)
        if parent is None:P[name]=x[:,:3];R[name]=rot
        else:
            P[name]=P[parent]+R[parent]@offset[name]
            R[name]=R[parent]@rot
    return P,parents

if __name__=='__main__':
    p,tree=joints('../../runs/frontier/05_11.bvh')
    for name in ['Hips','Head','HeadTip','LeftToeBase','LeftToeBaseTip','RightToeBaseTip','LeftHand','LeftLeg','LeftFoot']:
        print(name,np.round([p[name].min(0),p[name].max(0),p[name][0]],2))
    print(p['Hips'][::60].round(1))
