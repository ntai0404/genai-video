from pathlib import Path as P
import subprocess as sp
exe=next(P('../anime-study/tools').rglob('rife-ncnn-vulkan.exe')).resolve()
for width,model in [(544,'rife-anime'),(288,'rife-v4.6'),(160,'rife-v4.6')]:
 src=P('qa',f'arms-{width}','in').resolve()
 out=P('qa',f'arms-{width}','out').resolve()
 for f in [src,out]:f.mkdir(exist_ok=True,parents=True)
 sp.run(['ffmpeg','-v','error','-y','-i','takes/sprint-%03d.png','-vf',f'scale={width}:-2:flags=lanczos',src/'%03d.png'],check=True)
 with (out.parent/'trial.log').open('w') as log:
    sp.run([exe,'-m',model,'-i',src,'-o',out,'-g','0','-f','%03d.png'],cwd=exe.parent,stdout=log,stderr=sp.STDOUT,check=True)
