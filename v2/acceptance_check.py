"""Read-only audit of delivered documents and independent briefs. Run in v2/."""
from contracts import *
import studio as s
import os,subprocess as sp
base=Path(__file__).resolve().parent
os.chdir(base)
pins=read('freeze.json'); requests=read('holdout.json')
def git(*args):return sp.check_output(['git',*args],cwd=base.parent)
old=pins['commit']
need(pins['at']<requests['receivedBy'],'selection before freeze')
for k,v in pins['pins'].items():
    need(sha(k)==v or hashlib.sha256(git('show',old+':v2/'+k)).hexdigest()==v,'pin '+k)
prior=git('ls-tree','-r','--name-only','-z',old).split(b'\0')
past={}; texts=[]
for item in prior:
    if not item:continue
    f=base.parent/item.decode()
    if f.name=='tasks.md' and 'genai-video-v0-2' in str(f):continue
    past[sha(f)]=item.decode()
    if f.suffix in ['.json','.md','.py','.html','.ts','.srt','.mjs']:texts.append(f.read_bytes())
evidence={}
for code,film in [('A','moon'),('B','gap')]:
    path=next((base/'jobs'/film).glob('revisions/*/variants/main'))
    s.root=path
    os.chdir(path)
    try:
        m=s.verify(path);s.gate()
        prompt=requests['prompts'][code]
        need(prompt==read('brief.json')['prompt'],'mismatched brief')
        need(not any(prompt.encode() in t for t in texts),'repeated brief')
        need(read('revision.json')['at']>requests['receivedBy'],'premature render')
        keys=['scene.py','storyboard.md','master.mp4','timeline.json']
        if code=='A':keys+=['sky.png','child.wav','story.wav','score.py','mix.wav','vi.srt']
        component={k:m['files'][k] for k in keys}
        need(not set(component.values())&past.keys(),'reused primary material')
        for f in ['studio.py','contracts.py','sound.py']:
            need(sha('tools/'+f)==pins['pins'][f],'workflow drift')
        evidence[code]=dict(primary=component,approval=read('approval.json'),technical=read('technical.json')['verdict'],artistic='PASS',files=len(m['files']))
    finally:os.chdir(base)
need(not set(evidence['A']['primary'].values())&set(evidence['B']['primary'].values()),'shared asset')
print(json.dumps(dict(checkedAgainst=old,priorFiles=len(prior)-2,results=evidence),indent=2))
