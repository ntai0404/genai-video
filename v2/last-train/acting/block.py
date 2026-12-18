"""Pose board for the wide shot. Project 12 samples of the pinned CMU run."""
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
import hashlib
from scipy.spatial.transform import Rotation

def board():
    # The original guide.py also renders its own board when imported. Reuse only its FK.
    import ast
    src = Path(__file__).resolve().parents[1]/'guide.py'
    body = ast.parse(src.read_text('utf8'))
    fn = next(n for n in body.body if isinstance(n, ast.FunctionDef) and n.name=='joints')
    env = dict(hashlib=hashlib, Path=Path, io=__import__('io'), np=np, Rotation=Rotation)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(src), 'exec'), env)
    joints, _ = env['joints']('raw/127_03.bvh')
    out = Path('acting')
    out.mkdir(exist_ok=True)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="1536">']
    for i, t in enumerate(range(263, 332, 6)):
        def point(key):
            x,y,z = joints[key][t]
            u = (joints['Hips'][t,2]-z)*15.4+243
            if y>17: u+= (y-17)*2.6
            return np.array([u,474-y*14.25])
        def line(a,b,w,col):
            x,y=a
            u,v=b
            svg.append(f'<path d="M{x},{y}L{u},{v}" fill="none" stroke="{col}" stroke-linecap="round" stroke-width="{w}"/>')
        def limb(side, color):
            a,b,c,d = [point(side+k) for k in ('UpLeg','Leg','Foot','ToeBaseTip')]
            line(a,b,49,color)
            line(b,c,36,color)
            line(c,d,26,'#171527')
        def arm(side,col):
            a,b,c = [point(side+k) for k in ('Arm','ForeArm','Hand')]
            line(a,b,39,col)
            line(b,c,32,col)
            line(c,c+[7,-4],27,'#edac7e')
        svg.append(f'<svg x="{512*(i%4)}" y="{512*(i//4)}" width="512" height="512"><rect width="512" height="512" fill="#11dc50"/>')
        limb('Left','#232434')
        arm('Left','#232434')
        limb('Right','#444d6b')
        line(point('Hips'),point('Neck'),94,'#34384c')
        neck=point('Neck')
        h=point('Head')+[17,0]
        line(neck,h,44,'#eaaf85')
        x,y=h
        svg.append(f'<ellipse cx="{x}" cy="{y}" rx="28" ry="33" fill="#eaaf85"/><path d="M{x+25} {y-4}q-30 -12 -63 13q2 -60 61 -36z" fill="#1b1629"/>')
        arm('Right','#566184')
        svg.append('</svg>')
    svg.append('</svg>')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chromium',headless=True)
        page=browser.new_page(viewport={'width':2048,'height':1536})
        page.set_content('<style>body{margin:0}</style>'+''.join(svg))
        page.screenshot(path='acting/keys.png')
        browser.close()

if __name__=='__main__':
    board()
