"""Cache original 3D frames for the shot. Never stream text-mode RGB in PowerShell."""
import os, subprocess as sp, time
from pathlib import Path
import cv2, numpy as np
out=Path('../../runs/frontier')
plates=out/'plates'
plates.mkdir(exist_ok=True)
t=time.monotonic()
w,h=1280,720
os.environ['OMP_NUM_THREADS']='6'
with sp.Popen([out/'atrium.exe',str(w),'0','180'],stdout=sp.PIPE) as run:
    for i in range(180):
        a=np.frombuffer(run.stdout.read(w*h*3),np.uint8).reshape(h,w,3)
        if not cv2.imwrite(str(plates/f'{i:03}.png'),a[:,:,::-1]):raise OSError(i)
    if run.wait():raise RuntimeError('3D plate')
print(round(time.monotonic()-t,2))
