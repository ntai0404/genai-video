"""Portable document checks. No renderer imports."""
from pathlib import Path
import json,hashlib
from fractions import Fraction as Q
def need(test,field):
    if not test: raise ValueError(field)
def read(p): return json.loads(Path(p).read_text(encoding='utf8'))
def save(p,x): Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def local(base,p):
    f=Path(p)
    need(not f.anchor and '..' not in f.parts and (base/f).resolve().is_relative_to(base.resolve()),'path')
    return base/f
def tick(t,rate):
    need(Q(t)>=0 and Q(rate)>0,'time')
    return int(Q(t)*Q(rate)+Q(1,2))
def fields(o,names):
    for k in names.split(): need(k in o and o[k] not in (None,''),k)
def unique(rows):
    ids=[r['id'] for r in rows]
    need(len(ids)==len(set(ids)),'duplicate')
    return set(ids)
def route(options,required):
    extensions={'native-video','3D','phoneme','advanced-realism'}
    for o in sorted(options,key=lambda c:not c.get('native')):
        if (not set(required)&extensions and set(required)<=set(o['covers'])
            and o['allowed'] and not o['paid'] and o['quota']!=0 and o['result']=='PASS'
            and o['evidenceLevel']=='VERIFIED'):
            return o['name']
    raise ValueError('BLOCKED')
def permitted(asset,scope):
    fields(asset,'source license scope credit session-generated')
    need(isinstance(asset['scope'],list) and scope in asset['scope'],'rights scope')
    need(str(asset['license']).strip().lower() not in ('','unknown','rights-unknown','none'),'rights unknown')
    if asset['session-generated'] and scope!='internal':
        need(asset.get('clearance'),'rights clearance')
def validate(root,docs,scope='internal'):
    b,t,a,c=[docs[k] for k in names]
    for d in docs.values():
        fields(d,'jobId revision variantId schemaVersion')
        need(d['schemaVersion']==1,'schemaVersion')
        for k in ('jobId','variantId','revision'): need(d[k]==b[k],k)
    fields(b,'prompt goal audience language channel required freedom usage budget defaults profile acceptance')
    p=b['profile']
    fields(p,'width height aspect fps seconds format codec quality audio subtitles tolerance')
    for k in ('width','height'): need(type(p[k])==int and p[k]>0,k)
    need(Q(p['width'],p['height'])==Q(p['aspect']),'aspect')
    for k in ('fps','seconds'):
        try: good=Q(p[k])>0
        except (ValueError,ZeroDivisionError): good=False
        need(good,k)
    n=tick(p['seconds'],p['fps'])
    need(n and abs(Q(n)/Q(p['fps'])-Q(p['seconds']))<=Q(str(p['tolerance'])),'duration')
    ids=unique(a['assets'])
    for r in a['assets']:
        fields(r,'source path sha256 license scope credit session-generated')
        permitted(r,scope)
        need(sha(local(root,r['path']))==r['sha256'],'hash')
    need(c['attempts'],'attempts')
    for r in c['attempts']:
        fields(r,'kind environment version at scope evidenceLevel verdict reason calls elapsed resources quota')
        need(r['evidenceLevel'] in ('VERIFIED','INFERRED','NOT_TESTED') and r['verdict'] in ('PASS','FAIL','BLOCKED','N/A'),'evidence')
        if r['verdict']=='PASS': need(r['evidenceLevel']=='VERIFIED' and local(root,r['sample']).is_file(),'sample')
        else: fields(r,'error')
    unique(t['shots']); cues=unique(t['cues'])
    for cue in t['cues']:
        fields(cue,'start end rate')
        need(0<=cue['start']<cue['end']<=tick(p['seconds'],cue['rate']),'cue')
    tracks={}
    for s in t['shots']:
        fields(s,'track in out assets cues')
        i,j=s['in'],s['out']
        need(type(i)==type(j)==int and 0<=i<j<=n,'bounds')
        need(set(s['assets'])<=ids and set(s['cues'])<=cues,'reference')
        tracks.setdefault(s['track'],[]).append((i,j,s))
    need(t['primary'] in tracks,'primary')
    for key,rows in tracks.items():
        end=0
        for i,j,s in sorted(rows,key=lambda x:x[:2]):
            need(i>=end or s.get('overlap'),'overlap')
            need(i<=end or s.get('gap') or key!=t['primary'],'gap')
            end=max(end,j)
        need(end==n or key!=t['primary'] or t.get('tailPause'),'tail')
    return n
names=['brief','timeline','asset-manifest','capability-log']
def load(root): return {k:read(root/(k+'.json')) for k in names}
if __name__=='__main__':
    import sys
    root=Path(sys.argv[1])
    print(validate(root,load(root)),'frames')

def revision(history,limit,reason,affected):
    need(reason.strip() and affected,'edit scope')
    used=sum(e['cost'] for e in history)
    event=dict(reason=reason,affected=affected,cost=int(used<limit),decision='NEEDS_EDIT' if used<limit else 'BLOCKED')
    history.append(event)
    need(event['cost'],'edit budget exhausted')
    return event
def inside(rect,window):
    x,y,u,v=rect;a,b,c,d=window
    need(a<=x<u<=c and b<=y<v<=d,'crop')
