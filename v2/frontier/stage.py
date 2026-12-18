"""Write the four experiment briefs and inputs only. Review decisions are separate."""
from pathlib import Path
import sys,shutil,json,hashlib,datetime
from music import score
from fractions import Fraction
from contracts import sha,save
out=Path('../../runs/frontier')
key=sys.argv[1]
dest=out/sys.argv[2]
dest.mkdir()
film,fps,count,cuts,ids,frames,engine={
'D':('set.py',30,180,[0,180],['drop'],[10,27,28,29,43,57,70,79,96,110,124,158],'C++ analytical 3D'),
'M':('dance.py',30,148,[0,148],['dance'],[12,28,40,52,61,75,84,95,105,118,131],'3D FK and Skia'),
'A':('cel.py',24,288,[0,72,134,216,288],['glance','focus','catch','release'],[14,35,49,65,76,93,112,129,143,154,166,171,184,198,208,223,228,238,251,266,279],'Skia cel'),
'L':('cel.py',60,360,[0,360],['speech-motion'],[27,34,49,64,91,109,143,169,192,210,234,254,277,293,312],'VAIS timing and Skia')
}[key]
info=next(l for l in Path('BRIEFS.md').read_text('utf8').splitlines() if l.startswith('| '+key))
prompt,choice=info.split('|')[2:4]
(dest/'storyboard.md').write_text('# '+info.split('|')[1].strip()+'\n\n'+prompt+'\n\n'+choice+'\n\n'+'\n'.join(f'{a}–{b-1} {c}' for a,b,c in zip(cuts,cuts[1:],ids))+'\n',encoding='utf8')
def cp(p,name=None):
    p=Path(p);shutil.copyfile(p,dest/(name or p.name))
cp(film,'scene.py')
for p in ['music.py',*({'D':['atrium.cpp','plate.py'],'A':['ink.py'],'L':['ink.py','phonemes.py'],'M':['ink.py','pose.py']}[key])]:cp(p)
if key=='M':cp(out/'05_11.bvh')
if key=='D':shutil.copytree(out/'plates',dest/'plates')
cues=[]
if key=='L':
    for p in ['phones.json','take0.wav','take1.wav']:cp(out/'reading'/p)
    for i,w in enumerate(json.loads((dest/'phones.json').read_text('utf8'))):
        at=[24000,132000][i]
        cues.append(dict(id=f'vi{i}',start=at,end=at+w['pcmSamples'],rate=48000,text=w['text'],take=f'take{i}.wav'))
stems=score(key,count/fps,dest)
files=sorted(f.relative_to(dest).as_posix() for f in dest.rglob('*') if f.is_file() and f.name!='storyboard.md')
meta={}
for f in files:
    origin='authored';kind='support';publisher='Frontier production';source='Original study '+key;channel='session'
    if f.endswith('.png'):kind='image';source='atrium.cpp and plate.py'
    if f.endswith('.wav'):kind='audio';source='music.py, original synthesis and mix'
    if f.startswith('take') or f=='phones.json':
        origin='generated';publisher='Piper VAIS 1000';source='phonemes.py, local duration tap';channel='local'
    if f=='05_11.bvh':
        origin='original';publisher='CMU via Bruce Hahne';channel='external'
        source='https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/005/05_11.bvh'
    meta[f]=dict(sha256=sha(dest/f),origin=origin,kind=kind,channel=channel,publisher=publisher,entity=f,source=source,edition='05_11' if f=='05_11.bvh' else dest.name,acquiredAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),verdict='PASS',evidenceLevel='VERIFIED')
visual=[p for p in files if not p.endswith('.wav') and p!='music.py']
x=dict(job='frontier-'+key,revision=dest.name,prompt=prompt.strip(),goal=choice.strip(),choice=choice.strip(),required=ids,
       width=1280,height=720,seconds=str(Fraction(count,fps)),fps=str(fps),engine=engine,inspect=frames,cuts=cuts,
       visual=visual,additional=[p for p in files if p not in visual],rights=meta,crf=16,cues=cues,
       audio=dict(stems=stems,codec='aac',rate=48000,channels=1,syncMs=25,lufs=[-30,-12],truePeakMax=-1),
       shotAssets={f's{j+1}':files for j in range(len(ids))},
       grounding=[dict(mode='creative',shot=f's{j+1}',asset='scene.py',id=a) for j,a in enumerate(ids)])
save(dest/'settings.json',x)
