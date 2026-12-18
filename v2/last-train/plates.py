"""Extract the production cels. Retake the profile using a second pass through the closed-eye key."""
from pathlib import Path as P
import shutil, subprocess as sp
from restore import upscale

old=P('../production-check/anim')
exe=next(P('../anime-study/tools').rglob('rife-ncnn-vulkan.exe')).resolve()
src=P('takes')
src.mkdir(exist_ok=True)
for i in range(9):
    sp.run(['ffmpeg','-loglevel','error','-y','-i','art/sprint.png','-vf',
            f'crop=544:306:{6+557*(i%3)}:{4+313*(i//3)}',str(src/f'sprint-{i+1:03}.png')],check=True)
for key,poses in [('turn',[7,6,5,8,9])]:
    raw=P(key,'in').resolve()
    dst=P(key,'out').resolve()
    raw.mkdir(parents=True,exist_ok=True)
    dst.mkdir(parents=True,exist_ok=True)
    for i,pos in enumerate(poses,1):
        shutil.copyfile(old/'echo/in'/f'{pos:03}.png',raw/f'{i:03}.png')
    with P('qa',key+'.log').open('w') as log:
        sp.run([exe,'-m','rife-v4.6','-i',raw,'-o',dst,'-n',str(6*len(poses)),
                '-g','0','-f','%03d.png'],cwd=exe.parent,stdout=log,stderr=sp.STDOUT,check=True)
    for i in range(1,26):
        shutil.copyfile(dst/f'{i:03}.png',src/f'{key}-{i:03}.png')
for key,ids in [('echo',[20,21,22,23,24]),('platform',[20,21,22,23,24]),('departure',[20,21,22,23,24,26,27,28,29,30])]:
    for i in ids:
        shutil.copyfile(old/key/'out'/f'{i:03}.png',src/f'{key}-{i:03}.png')
upscale(src,P('retakes'))
