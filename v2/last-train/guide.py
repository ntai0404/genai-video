"""Forward kinematics for CMU 127_03. Coordinates retain BVH units and source time."""
import hashlib, io
import numpy as np
from scipy.spatial.transform import Rotation
from pathlib import Path

def joints(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!='345910174422668dfc6785a43f233b7aa4db9ad78ea277eaa53ca7855c3c80c6':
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
    assert x.shape==(333,3+3*len(names))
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


# Camera on his right flank. Project real shoulders, elbows and wrists as pose guides.
from playwright.sync_api import sync_playwright
frames = [255,263,271,279,287,295,303,311,319]
p,_ = joints("raw/127_03.bvh")
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1680" height="945">']
for i,f in enumerate(frames):
    def project(n):
        x,y,z=p[n][f]
        return np.array([245+(-z+p['Hips'][f,2]+.23*(x-p["Hips"][f,0]))*22, 47+(25.35-y)*22])
    # Retarget the large BVH shoulder offset to the proportions of the cel.
    def xy(n):
        if n=='Head': return project(n)+[24,-18]
        if n.endswith(('Arm','Hand')):
            shoulder = n[:4] if n.startswith('Left') else n[:5]
            return project('Neck')+[0,-6]+.54*(project(shoulder+'Arm')-project('Neck')) + .91*(project(n)-project(shoulder+'Arm'))
        return project(n)
    svg.append(f'<svg x="{560*(i%3)}" y="{315*(i//3)}" width="560" height="315"><rect width="560" height="315" fill="#18db57"/>')
    def bar(n1,n2,w,color):
        (x,y),(u,v)=xy(n1),xy(n2)
        svg.append(f'<path d="M{x},{y}L{u},{v}" fill="none" stroke="{color}" stroke-linecap="round" stroke-width="{w}"/>')
    def arm(side,color):
        bar(side+'Arm', side+'ForeArm',48,color)
        bar(side+'ForeArm',side+'Hand',39,color)
        bar(side+'Hand',side+'Hand',34,'#ffbc8c')
    arm('Left','#151624')
    bar('Hips','Neck',109,'#4a5167')
    bar('Neck','Head',50,'#bc8e70')
    x,y=xy('Head')
    svg.append(f'<ellipse cx="{x+10}" cy="{y-6}" rx="35" ry="41" fill="#f9bb8b"/><path d="M{x+8},{y+25} l34,-52" stroke="#945853" stroke-width="4"/>')
    arm('Right','#5069ae')
    svg.append('</svg>')
svg.append('</svg>')
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chromium",headless=True)
    page=b.new_page(viewport={'width':1680,'height':945})
    page.set_content('<style>body{margin:0}</style>'+''.join(svg))
    page.screenshot(path='art/guide.png')
    b.close()
