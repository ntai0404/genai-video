"""Clean V0.1 replay, isolated under ignored runs/. No working tree installs."""
from contracts import *
import subprocess as sp,tempfile,zipfile,sys,shutil,re
repo=Path(__file__).resolve().parents[1]
commit='77913bcbc9bb2ae089a24da4159621358f89c724'
def git(*args):return sp.check_output(['git',*args],cwd=repo)
files=git('ls-tree','-rz','--name-only',commit).decode().strip('\0').split('\0')
def stamp(dir):
    return hashlib.sha256(b''.join(f.encode()+bytes.fromhex(sha(dir/f)) for f in sorted(files))).hexdigest()
with open(repo/'v2'/sys.argv[1],'w',encoding='utf8') as out:
    def log(v):print(v,file=out,flush=True)
    initial=stamp(repo)
    log((commit,len(files),initial))
    need(not git('diff','--name-only',commit,'--','.',':(exclude)v2',':(exclude)AGENTS.md',':(exclude)README.md',':(exclude).kiro/specs/genai-video-v0-2'),'baseline diff')
    work=Path(tempfile.mkdtemp(dir=repo/'runs',prefix='regression-'))
    archive=work/'clean.zip'
    sp.run(['git','archive','--format=zip','-o',archive,commit],check=True,cwd=repo)
    job=work/'baseline'
    with zipfile.ZipFile(archive) as z:z.extractall(job)
    clean=stamp(job);log(('export',clean))
    need(not (job/'node_modules').exists(),'dirty install')
    for args in [['ci','--no-audit','--no-fund','--prefer-offline'],['test'],['run','test:render']]:
        result=sp.run([shutil.which('npm.cmd') or shutil.which('npm'),*args],cwd=job,stdout=sp.PIPE,stderr=sp.STDOUT)
        log((args,result.returncode))
        text=result.stdout.decode('utf8','replace').replace('\\','/').replace(work.as_posix(),'<test>').replace(repo.as_posix(),'<project>')
        log('\n'.join(line.rstrip() for line in text.splitlines() if line.strip()))
        result.check_returncode()
    need(stamp(job)==clean and stamp(repo)==initial,'baseline changed')
    log('PASS baseline and exported files unchanged')
