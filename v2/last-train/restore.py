"""Local footage only, run from runs/last-train after verifying the release."""
from pathlib import Path as P
import subprocess as sp
import hashlib, json, shutil, time

def sha(file):
    return hashlib.sha256(P(file).read_bytes()).hexdigest()

def upscale(source, output):
    exe = P('raw/esr/realesrgan-ncnn-vulkan.exe')
    assert sha('raw/realesr.zip')=='abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d'
    output.mkdir(exist_ok=True)
    assert not list(output.glob('*.png'))
    args = [str(exe), '-m', 'raw/esr/models', '-n', 'realesr-animevideov3', '-s','3',
            '-i',str(source), '-o', str(output), '-g','0','-t','128','-j','1:2:2','-f','png']
    start=time.monotonic()
    with open('qa/'+output.name+'.log','wb') as log:
        sp.run(args,stdout=log,stderr=sp.STDOUT,check=True)
    files = sorted(f.name for f in source.glob('*.png'))
    assert files == sorted(f.name for f in output.glob('*.png'))
    report = dict(command=args,seconds=round(time.monotonic()-start,2),exe=sha(exe),
                  model={f.name:sha(f) for f in exe.parent.glob('models/realesr-animevideov3-x3.*')},
                  frames={f:[sha(source/f),sha(output/f)] for f in files})
    P('qa/'+output.name+'.json').write_text(json.dumps(report,indent=2))
    print(report['seconds'],len(files))

if __name__=='__main__':
    old=P('../production-check')
    source=P('base')
    source.mkdir()
    for line in (old/'reel4/exposures.txt').read_text().splitlines():
        _,shot,pose=line.split()
        dest=source/f'{shot}-{int(pose):03}.png'
        if not dest.exists():
            shutil.copyfile(old/'anim'/shot/'out'/f'{int(pose):03}.png',dest)
    upscale(source,P('clean'))
