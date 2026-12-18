from pathlib import Path as P
import subprocess as sp,shutil
exe=next(P('../anime-study/tools').rglob('rife-ncnn-vulkan.exe')).resolve()
for j,seq in [('head',[7,6,8,9]), ('arms',range(1,10)), ('foot',range(1,10))]:
 src=P('qa',j,'in').resolve()
 out=P('qa',j,'out').resolve()
 for f in [src,out]:f.mkdir(exist_ok=True,parents=True)
 for i,n in enumerate(seq,1):
    a=P('takes',f'sprint-{n:03}.png') if j=='arms' else P('../production-check/anim',('echo' if j=='head' else 'stride'),'in',f'{n:03}.png')
    shutil.copyfile(a,src/f'{i:03}.png')
 with (out.parent/'trial.log').open('w') as log:
    sp.run([exe,'-m','rife-v4.6','-i',src,'-o',out,'-n',str(2*len(seq) if j!='head' else 24),'-g','0','-f','%03d.png'],cwd=exe.parent,stdout=log,stderr=sp.STDOUT,check=True)
