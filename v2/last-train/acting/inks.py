"""Cut the new artwork into individual cels with FFmpeg. Keep every trial separate."""
from pathlib import Path as P
import sys, subprocess as sp, json
import cv2 as cv
import numpy as np
import shutil
sys.path.insert(0,str(P(__file__).resolve().parents[1]))
from restore import upscale,sha
root=P('acting')

def cut(name, boxes, steps, loop=False):
    take=root/name
    src=root/(name+'.png')
    keys=take/'keys'
    keys.mkdir(exist_ok=True,parents=True)
    for i,(x,y,w,h) in enumerate(boxes,1):
        sp.run(['ffmpeg','-y','-v','error','-i',src,'-vf',f'crop={w}:{h}:{x}:{y}:exact=1',keys/f'{i:03}.png'],check=True)
    count=len(boxes)
    if name=='greet':
        # Keep one camera. Reconnect the two sheets on the bowed head and the open palm.
        seq=[('reach',i) for i in (1,2,3)]+[('fingers',i) for i in range(1,10)]+[('reach',8),('reach',9)]
        count=len(seq)
        for j,(sheet,k) in enumerate(seq):
            shutil.copyfile(root/sheet/'keys'/f'{k:03}.png',keys/f'{j+1:03}.png')
        src=root/'fingers.png'
        boxes=seq
    if name=='breath':
        count+=1
        shutil.copyfile(root/'resolve/keys/002.png',keys/f'{count:03}.png')
    if loop:
        count+=1
        shutil.copyfile(keys/'001.png',keys/f'{count:03}.png')
    out=take/'out'
    out.mkdir(exist_ok=True)
    exe=next(P('../anime-study/tools').rglob('rife-ncnn-vulkan.exe')).resolve()
    with (take/'rife.log').open('w') as log:
        sp.run([exe,'-m','rife-v4.6','-i',keys.resolve(),'-o',out.resolve(),
                '-n',str(count*steps),'-g','0','-f','%03d.png'],cwd=exe.parent,stdout=log,stderr=sp.STDOUT,check=True)
    last=(count-1)*steps+1
    for i in range(count):
        a=cv.imread(str(keys/f'{i+1:03}.png'))
        b=cv.imread(str(out/f'{i*steps+1:03}.png'))
        assert a is not None and np.array_equal(a,b)
    (take/'record.json').write_text(json.dumps(dict(source=sha(src),boxes=boxes,steps=steps,
                         rife=sha(exe),last=last,loop=loop),indent=2))
    print(name,last,flush=True)

if __name__=='__main__':
    for name in sys.argv[1:]:
        if name=='dash':
            cut(name,[(362*(i%4),362*(i//4),362,362) for i in range(12)],4,True)
        elif name=='open':
            cut(name,[(round(1672*(i%3)/3)+6,round(941*(i//3)/3)+4,544,306) for i in range(9)],4)
        elif name=='greet':
            cut(name,[],4)
        elif name in ('reach','fingers'):
            cut(name,[(round(1672*(i%3)/3)+6,round(941*(i//3)/3)+4,544,306) for i in range(9)],8)
        elif name=='breath':
            cut(name,[(836*(i%2)+238,[3,315,629][i//2],544,306) for i in range(5)],4)
        elif name=='resolve':
            cut(name,[(836*(i%2)+238,round(941*(i//2)/3)+4,544,306) for i in range(6)],16)
        elif name=='glint':
            cut(name,[(836*(i%2)+10,471*(i//2)+5,816,459) for i in range(4)],8)
        elif name=='hand':
            upscale(root/'hand',root/'hand-clean')
        elif name=='lift':
            upscale(root/'lift',root/'lift-clean')
        elif name=='finish':
            upscale(root/'selected',root/'acting-clean')
        else:
            raise ValueError(name)
