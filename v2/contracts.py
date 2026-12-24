"""Portable document checks. No renderer imports."""
from pathlib import Path
import json,hashlib
from fractions import Fraction as Q
def need(test,field):
    if not test: raise ValueError(field)
def _object(items):
    need(len(items)==len(dict(items)),'duplicate JSON key')
    return dict(items)
def read(p): return json.loads(Path(p).read_text(encoding='utf8'),object_pairs_hook=_object)
def save(p,x):
    p=Path(p)
    if p.name in ('settings.json','plan.json') and isinstance(x,dict) and ('rights' in x or 'reference' in x):
        from reference_guard import declarations
        declarations(p.absolute().parent,x)
    if p.name=='asset-manifest.json' and isinstance(x,dict):
        from reference_guard import manifest
        manifest(p.absolute().parent,x.get('assets',[]))
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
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
    # Rank only work needed for this brief. Installed features have no penalty.
    for o in sorted(options,key=lambda c:(c.get('extraSteps',0),not c.get('native'))):
        if (not set(required)&extensions and set(required)<=set(o['covers'])
            and o['allowed'] and not o['paid'] and o['quota']!=0 and o['result']=='PASS'
            and o['evidenceLevel']=='VERIFIED'):
            return o['name']
    raise ValueError('BLOCKED')
def known(value):
    return isinstance(value,str) and value.strip().casefold() not in (
        '', '-', '?', 'n/a', 'none', 'unknown', 'not_tested', 'pending', 'tbd', 'rights-unknown')

def passed(record):
    return record.get('verdict')=='PASS' and record.get('evidenceLevel')=='VERIFIED'

def permitted(asset,scope):
    """Source verdicts concern identity. Internal QA never certifies publication rights."""
    from datetime import datetime,timezone
    for k in 'source entity edition publisher acquiredAt channel origin kind'.split():
        need(known(asset.get(k)),'missing provenance '+k)
    need(passed(asset),'source verification')
    now=datetime.now(timezone.utc)
    need(datetime.fromisoformat(asset['acquiredAt'])<=now,'acquisition time')
    channel,origin=asset['channel'],asset['origin']
    need(channel in ('user','external','local','session'),'acquisition channel')
    need(origin in ('original','derived','authored','generated'),'unknown provenance')
    need(asset['kind'] in ('image','audio','video','text','support'),'asset kind')
    need(origin!='original' or channel!='session','session substitute')
    need(channel!='external' or asset['source'].startswith('https://') or known(asset.get('locatorId')),'external citation')
    if 'allowed' in asset:
        need(isinstance(asset['allowed'],list) and all(known(v) for v in asset['allowed']),'transformation list')
    for field in ('source','rightsEvidence'):
        v=(asset.get(field) or '').lower()
        need(not any(k in v for k in ('token=','signature=','sig=','api_key=','password=','x-amz-')),'private locator')
        if '://' in v:
            from urllib.parse import urlsplit
            u=urlsplit(v)
            need(u.scheme=='https' and u.hostname and u.username is None,'public locator')
    if scope=='internal':
        return
    # Separate review of an explicit distribution scope. Studio has no publish action.
    need(isinstance(asset.get('scope'),list) and scope in asset['scope'],'distribution scope')
    need(known(asset.get('license')) and known(asset.get('rightsEvidence')) and
         asset.get('bundle') is True and asset.get('distributionVerified') is True,'distribution not verified')
    if asset.get('expires') is not None:
        need(datetime.fromisoformat(asset['expires'])>now,'distribution expired')

def transformation(asset,operation):
    # "allowed" constrains editing for fidelity. No license metadata is required.
    need(known(operation) and (not asset.get('allowed') or operation in asset['allowed']),'transformation')

def exclusions(use):
    """Small, explicit rectangles in output pixels. Never mask a whole reference."""
    if 'exclude' not in use:
        return []
    rects = use['exclude']
    need(use.get('kind') == 'video' and use.get('mode') != 'creative' and
         isinstance(rects, list) and 1 <= len(rects) <= 4, 'video exclusion list')
    x, y, w, h = use['box']
    area = 0
    for rect in rects:
        need(isinstance(rect, list) and len(rect) == 4 and all(type(i) is int for i in rect),
             'exclusion pixels')
        a, b, c, d = rect
        need(x <= a < a+c <= x+w and y <= b < b+d <= y+h, 'exclusion outside reference')
        area += c*d
    need(4*area <= w*h, 'exclusion exceeds 25% of reference')
    return rects


def grounding(b,t,rows):
    assets={a['id']:a for a in rows}
    shots={s['id']:s for s in t['shots']}
    for a in rows:
        need(a['id']==a['path'],'asset identity')
        permitted(a,b['usage'])
        seen=set()
        while a['origin']=='derived':
            need(a['id'] not in seen,'cyclic derivation')
            seen.add(a['id'])
            parent=assets.get(a.get('parent'))
            need(parent and a.get('parentHash')==parent['sha256'],'missing or stale parent')
            transformation(parent,a.get('operation'))
            a=parent
    required=b['required']
    uses=b.get('grounding',[])
    need(isinstance(required,list) and required and all(known(k) for k in required)
         and len(required)==len(set(required)) and unique(uses)==set(required),'mandatory coverage')
    for u in uses:
        mode=u.get('mode')
        need(mode in ('creative','authentic','supplied','citation'),'classification')
        need(u.get('shot') in shots and u.get('asset') in assets,'missing source or shot')
        shot=shots[u['shot']]
        asset=assets[u['asset']]
        need(asset['id'] in shot['assets'],'missing shot binding')
        if 'exclude' in u:exclusions(u)
        if 'montage' in u:
            need(mode in ('supplied','authentic') and u.get('kind')=='video' and
                 u['montage']=='edl.json','montage use')
        if mode=='creative':
            need(asset['origin'] in ('authored','generated','derived'),'creative origin')
            need(not set(u)&{'sha256','entity','edition','kind','traits','frames','box','cue'},'ambiguous creative use')
            continue
        need(asset['kind']!='support' and (mode!='citation' or asset['kind']=='text'),'reference type')
        if mode=='supplied':
            need(asset['channel']=='user','user file required')
        else:
            need(asset['origin']=='original' and asset['channel']!='session','original required')
        for k in ('sha256','entity','edition','kind'):
            need(u.get(k)==asset[k],'source mismatch '+k)
        need(known(u.get('traits')),'source traits')
        transformation(asset,u.get('operation'))
        start,end=u['frames']
        need(type(start)==type(end)==int and shot['in']<=start<end<=shot['out'],'usage interval')
        kind=u['kind']
        need(u['operation']==dict(image='fit',video='excerpt',audio='mix',text='caption')[kind],'unsupported transform')
        if kind!='audio':
            x,y,w,h=u['box']
            need(all(type(z)==int for z in (x,y,w,h)) and min(x,y)>=0 and min(w,h)>=16
                 and x+w<=b['profile']['width'] and y+h<=b['profile']['height'],'reference box')
        if kind in ('video','audio'):
            need(type(u['offset'])==int and u['offset']>=0,'source offset')
        if kind=='text':
            need(known(u.get('excerpt')) and known(u.get('caption')),'text evidence')
            if mode!='citation':need(u['caption']==u['excerpt'],'verbatim text')
        if kind=='audio' or 'cue' in u:
            need(u.get('cue') in shot['cues'],'cue binding')
            c=next(c for c in t['cues'] if c['id']==u['cue'])
            need((tick(Q(c['start'],c['rate']),b['profile']['fps']),tick(Q(c['end'],c['rate']),b['profile']['fps']))==(start,end),'cue interval')
            if kind=='audio':need(b['profile']['audio'] and c['rate']==48000,'audio profile')
            if kind=='text':need(c['text']==u['caption'],'claim differs from cue')

def validate(root,docs,scope='internal',*,historical=False):
    b,t,a,c=[docs[k] for k in names]
    for d in docs.values():
        fields(d,'jobId revision variantId schemaVersion')
        need(d['schemaVersion']==(1 if historical else 2),'schemaVersion')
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
    if not historical and scope=='internal':
        need(a.get('scope')=='internal' and a.get('publication')=='NOT_ASSESSED','internal asset manifest')
    if not historical:
        from reference_guard import manifest
        manifest(root,a['assets'],b)
    ids=unique(a['assets'])
    for r in a['assets']:
        fields(r,'source path sha256')
        if historical:
            fields(r,'license scope credit')
            need(scope in r['scope'] and known(r['license']),'historical rights')
        else:need(b['usage']==scope,'job scope')
        need(sha(local(root,r['path']))==r['sha256'],'hash')
    need(c['attempts'],'attempts')
    for r in c['attempts']:
        if r.get('mandatory'):need(passed(r),'mandatory capability')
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
    if not historical:grounding(b,t,a['assets'])
    return n
names=['brief','timeline','asset-manifest','capability-log']
def load(root): return {k:read(root/(k+'.json')) for k in names}
if __name__=='__main__':
    import sys
    root=Path(sys.argv[1])
    docs=load(root)
    legacy=docs['brief']['schemaVersion']==1
    print(validate(root,docs,historical=legacy),'frames', 'historical inventory only' if legacy else 'contract only')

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
