"""Generate in-betweens only within a shot, never over a cut or the running arm."""
from pathlib import Path as P
import shutil, subprocess as sp, sys
sys.path.insert(0,str(P(__file__).resolve().parents[1]))
from restore import sha, upscale

base=P('hfr')
original=P('../production-check/anim')
exe=next(P('../anime-study/tools').rglob('rife-ncnn-vulkan.exe')).resolve()
assert sha('new/master.mp4')=='f853df4bc88a94429b7a9da9e6da564c6475e8841637fb3cbaa4a2c4556a6e83'

def cells(name):
    folder=base/name/'in'
    folder.mkdir(exist_ok=True,parents=True)
    for i in range(9):
        sp.run(['ffmpeg','-v','error','-y','-i',f'art/{name}.png',
                '-vf',f'crop=544:306:{6+557*(i%3)}:{4+313*(i//3)}',
                folder/f'{i+1:03}.png'],check=True)
    return folder

def animate(name,images,steps):
    inp=(base/name/'keys').resolve()
    out=(base/name/'out').resolve()
    for folder in [inp,out]:
        folder.mkdir(exist_ok=True,parents=True)
    for i,image in enumerate(images,1):
        shutil.copyfile(image,inp/f'{i:03}.png')
    with (base/name/'rife.log').open('w') as log:
        sp.run([exe,'-m','rife-v4.6','-i',inp,'-o',out,'-n',str(len(images)*steps),
                '-g','0','-f','%03d.png'],cwd=exe.parent,stdout=log,stderr=sp.STDOUT,check=True)

def collect(name,path,indices):
    for i in indices:
        shutil.copyfile(path/f'{i:03}.png',base/'raw'/f'{name}-{i:03}.png')

if __name__=='__main__':
    for name in ['swing','drive','pass']:
        collect(name,cells(name),range(1,10))
    for name,start,end in [('train',1,9),('platform',4,9),('glass',1,9),('departure',1,6),('echo',1,6)]:
        keys=[original/name/'in'/f'{i:03}.png' for i in range(start,end+1)]
        if name=='echo':
            keys+=sorted(cells('lift2').glob('*.png'))
        animate(name,keys,8)
        collect(name,base/name/'out',range(1,(len(keys)-1)*8+2))
    print('Plates ready',flush=True)
    upscale(base/'raw',base/'hfr-clean')
