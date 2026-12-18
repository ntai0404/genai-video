"""Example local route. Invoke only on a reviewed production source directory."""
import io,sys,os,platform,shutil,hashlib,time,subprocess as sp,datetime as dt
from contracts import *
import numpy as np, cv2, PIL
import grounding as ground
from PIL import Image
here=Path(__file__).resolve().parent
root=Path.cwd()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def cmd(*args):return sp.check_output(args,stderr=sp.STDOUT)
def digest(data):
    return hashlib.sha256(json.dumps(data,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def fingerprint(folder,files):
    return digest(sorted([[role,f,f,sha(local(folder,f))] for f,role in files.items()]))
def inventory(folder):
    return {f.relative_to(folder).as_posix():sha(f) for f in sorted(folder.rglob('*')) if f.is_file() and f!=folder/'manifest.json'}
def production():
    sys.path.insert(0,str(root))
    import scene
    return scene
def encoder(p):
    # This example route accepts only AVC 4:2:0. Other profiles use other routes.
    need(p['codec']=='h264' and p['format']=='mp4','codec')
    need(not(p['width']%2 or p['height']%2),'encoder dimensions')
    return ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f"{p['width']}x{p['height']}",'-r',p['fps'],'-i','pipe:0','-an','-c:v','libx264','-crf',str(p['quality']['crf']),'-pix_fmt','yuv420p','-movflags','+faststart']
def probe(p):
    data=bytes(3*p['width']*p['height'])
    sp.run(encoder(p)+['probe.mp4'],input=data,check=True)
    cmd('ffmpeg','-v','error','-xerror','-i','probe.mp4','-f','null','-')
def attempt(kind,version,sample,reason,start,calls=1):
    return dict(kind=kind,environment=platform.platform(),version=version,at=now(),scope='internal test, this profile',evidenceLevel='VERIFIED',verdict='PASS',reason=reason,calls=calls,elapsed=round(time.monotonic()-start,3),resources=dict(cpu=os.environ.get('PROCESSOR_IDENTIFIER','UNKNOWN'),threads=os.cpu_count(),ram='UNKNOWN'),quota='UNKNOWN',sample=sample)
def common(config):
    return dict(jobId=config.get('job',root.name),revision=config.get('revision','r1'),variantId=config.get('variant','main'),schemaVersion=2)
def config_docs(x):
    w,h=x['width'],x['height']
    p=dict(width=w,height=h,aspect=x.get('aspect',str(Q(w,h))),fps=x['fps'],seconds=x['seconds'],format='mp4',codec='h264',quality=dict(crf=x.get('crf',17),minimumKbps=x.get('minimumKbps',10)),audio=x.get('audio',False),subtitles=x.get('subtitles',False),tolerance=x.get('tolerance','1/40'),intent=x.get('intent',{}))
    b=dict(**common(x),prompt=x['prompt'],goal=x['goal'],audience=x.get('audience','người xem thử'),language='vi',channel=x.get('channel','screen'),required=x['required'],freedom=x.get('freedom','bố cục, chất liệu và đường dựng'),usage=x.get('usage','internal'),grounding=x.get('grounding',[]),budget=dict(edit=x.get('edits',3),external=0,native='available subscription only'),defaults=x.get('defaults','H.264 4:2:0 cho màn hình, CRF ưu tiên chi tiết, thời gian theo cue. Không tự thêm thành phần ngoài yêu cầu.'),profile=p,acceptance=x.get('acceptance',x['required']))
    need(isinstance(b['acceptance'],list) and b['acceptance'] and all(known(k) for k in b['acceptance']),'acceptance list')
    return b
def artfiles():
    return ['brief.json','storyboard.md','timeline.json','shot.json']+[i['path'] for i in read('asset-manifest.json')['assets'] if i.get('visual')]
def inputs():
    r={f:'visual' for f in artfiles()}
    for i in read('asset-manifest.json')['assets']:r.setdefault(i['path'],'asset')
    for f in ['asset-manifest.json','capability-log.json','settings.json','preview-review.json','preview.json','preview.jpg','probe.mp4','restore.md']:r[f]='contract'
    for f in Path('tools').rglob('*'):
        if f.is_file():r[f.as_posix()]='tool'
    return r
def assets(x):
    visual=x.get('visual',['scene.py'])
    files=visual+x.get('additional',[])
    rights=x.get('rights',{})
    need('scene.py' in visual and len(set(files))==len(files) and set(files)==set(rights),'explicit provenance for each asset')
    if x.get('audio'):
        for f in ['mix.wav',*(s+'.wav' for s in x['audio']['stems']),*(c['take'] for c in x.get('cues',[]) if 'take' in c)]:
            need(f in files,'untracked audio '+f)
    if x.get('subtitles'):need({'font.json','vi.srt'}<=set(files),'untracked subtitles')
    rows=[]
    for f in files:
        path=local(root,f)
        meta=dict(rights[f])
        if not known(meta.get('license')):meta['license']='UNKNOWN'
        need(f==Path(f).as_posix() and not set(meta)&{'id','path','visual','session-generated'},'asset metadata')
        need(sha(path)==meta.get('sha256'),'unverified bytes '+f)
        permitted(meta,x.get('usage','internal'))
        rows.append(dict(id=f,path=f,visual=f in visual,**meta))
    return rows
def sheet(pairs,name):
    images=[]
    for k,img in pairs:
        thumb=img.copy()
        thumb.thumbnail((350,245))
        images.append(thumb)
    cols=min(3,len(images))
    w,h=images[0].size
    out=Image.new('RGB',(w*cols,h*((len(images)+cols-1)//cols)))
    for j,im in enumerate(images):out.paste(im,(j%cols*w,j//cols*h))
    out.save(name,format='JPEG',quality=94)
def samples(x,n):
    return sorted(set([0,n-1]+x.get('inspect',[])+[i for s in read('timeline.json')['shots'] for i in [s['in'],(s['in']+s['out'])//2,s['out']-1]]))
def frame(scene,i,p):
    im=scene.frame(i,float(Q(i)/Q(p['fps'])),p['width'],p['height'])
    need(im.size==(p['width'],p['height']),'frame geometry')
    return im.convert('RGB')
def preview():
    x=read('settings.json')
    b=config_docs(x); p=b['profile']; start=time.monotonic()
    save('brief.json',b)
    rows=assets(x)
    need(b['usage']=='internal','only internal packages on this route')
    save('asset-manifest.json',dict(**common(x),assets=rows,scope='internal',publication='NOT_ASSESSED'))
    n=tick(p['seconds'],p['fps'])
    cuts=x.get('cuts',[0,n])
    shots=[]
    for j,(i,k) in enumerate(zip(cuts,cuts[1:])):
        shots.append(dict(id=f's{j+1}',track='main',assets=x['shotAssets'][f's{j+1}'],cues=[c['id'] for c in x.get('cues',[]) if tick(Q(c['start'],c['rate']),p['fps'])<k and tick(Q(c['end'],c['rate']),p['fps'])>i],**{'in':i,'out':k}))
    shots+=x.get('layers',[])
    save('timeline.json',dict(**common(x),primary='main',shots=shots,cues=x.get('cues',[])))
    grounding(b,read('timeline.json'),rows)
    for a in rows:
        if a['kind']!='support':ground.inspect_source(a['path'],a['kind'])
    probe(p)
    version=cmd('ffmpeg','-version').decode().splitlines()[0].split(' Copyright')[0]
    log=[attempt('local encode/decode',version,'probe.mp4','offline, available, no external transfer',start)]
    scene=production()
    ids=samples(x,n)
    sheet([(i,frame(scene,i,p)) for i in ids],'preview.jpg')
    versions=f'Python {platform.python_version()}, Pillow {PIL.__version__}, numpy {np.__version__}, OpenCV {cv2.__version__}'
    log.append(attempt(x.get('engine','Pillow'),versions,'preview.jpg',x['choice'],start))
    log+=x.get('attempts',[])
    save('capability-log.json',dict(**common(x),attempts=log))
    validate(root,load(root))
    for f in ['studio.py','contracts.py','grounding.py','restore.md','skills','sound.py']:
        if here==root/'tools':continue
        if not (here/f).exists():continue
        (root/'tools').mkdir(exist_ok=True)
        if f=='skills':shutil.copytree(here/f,root/'tools'/f,dirs_exist_ok=True)
        else:shutil.copyfile(here/f,root/f if f=='restore.md' else root/'tools'/f)
    for s in shots:
        s['engine']=x.get('engines',{}).get(s['id'],x.get('engine','Pillow'))
        s['source']=x.get('sources',{}).get(s['id'],'scene.py')
        need(s['source'] in [a['path'] for a in rows],'shot source')
    save('shot.json',dict(shots=shots,source='scene.py',output='master.mp4',version=versions,engine=x.get('engine','Pillow'),command='python -B tools/studio.py render',seed=x.get('seed','deterministic'),profile=p,previewFrames=ids))
    save('preview.json',dict(frames=ids,revision=common(x)['revision'],hash=sha('preview.jpg'),status='PENDING',snapshot=snapshot()))
    save('preview-review.json',dict(snapshot=snapshot(),verdict='BLOCKED',evidenceLevel='NOT_TESTED',finding=''))
    print(ids)
def snapshot():
    return fingerprint(root,{k:v for k,v in inputs().items() if k not in ('preview.json','preview-review.json')})

def decision(item):
    # A missing observation is incomplete evidence, independent of the declared verdict.
    finding=item.get('finding')
    need(known(finding) and finding.strip().casefold() not in ('x','...','…','pass','fail','blocked'),
         'missing or placeholder observation')
    need(item.get('verdict') in ('PASS','FAIL','BLOCKED') and item.get('evidenceLevel') in
         ('VERIFIED','INFERRED','NOT_TESTED'),'explicit verdict and observation')
    return passed(item)

def approve():
    d=read('preview.json')
    review=read('preview-review.json')
    need(review.get('snapshot')==d['snapshot']==snapshot() and sha('preview.jpg')==d['hash'],'preview changed')
    ok=decision(review)
    d.update(status=review['verdict'] if ok or review['verdict']=='FAIL' else 'BLOCKED',
             role='director',review=sha('preview-review.json'),at=now())
    save('preview.json',d)
    need(ok,'preview '+d['status'])

def check_preview():
    d=read('preview.json')
    x=read('settings.json')
    x.setdefault('job',read('brief.json')['jobId'])
    need(read('brief.json')==config_docs(x) and read('asset-manifest.json')['assets']==assets(x),'input declarations')
    need(d['status']=='PASS' and d['snapshot']==snapshot(),'preview approval')
    review=read('preview-review.json')
    need(d['review']==sha('preview-review.json') and review['snapshot']==d['snapshot'] and decision(review),'preview review')
    need(sha('preview.jpg')==d['hash'] and d['revision']==read('brief.json')['revision'],'preview identity')
def visual_key(files):
    # Revision IDs are bookkeeping. Hash the actual visual metadata and dependencies.
    items=[]
    for f,v in files.items():
        if v not in ('visual','tool'):continue
        h=sha(f)
        if f in ('brief.json','timeline.json'):
            d=read(f)
            d.pop('revision')
            h=digest(d)
        items.append((f,h))
    return digest(sorted(items))
def match_tools():
    for name in ['studio.py','contracts.py','sound.py','grounding.py']:
        need(sha(here/name)==sha(Path('tools')/name),'tool drift, preview again')
def render():
    check_preview()
    docs=load(root); p=docs['brief']['profile']; n=validate(root,docs)
    need(not Path('manifest.json').exists(),'sealed')
    match_tools()
    files=inputs(); before=fingerprint(root,files)
    visual=visual_key(files)
    start=time.monotonic()
    if len(sys.argv)>2:
        src=Path(sys.argv[2]); prev=read(src/'revision.json')
        need(visual==prev['visual'] and sha(src/'visual.mp4')==prev['visualHash'],'stale visual')
        shutil.copyfile(src/'visual.mp4','visual.mp4')
    else:
        scene=production()
        with sp.Popen(encoder(p)+['visual.mp4'],stdin=sp.PIPE) as proc:
            for i in range(n):proc.stdin.write(frame(scene,i,p).tobytes())
            proc.stdin.close()
            need(proc.wait()==0,'encoder')
    if p['audio']:
        cmd('ffmpeg','-v','error','-y','-i','visual.mp4','-i','mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart','candidate.mp4')
    else:shutil.copyfile('visual.mp4','candidate.mp4')
    need(before==fingerprint(root,inputs()),'changed during render')
    Path('candidate.mp4').replace('master.mp4')
    rev=dict(**common(read('settings.json')),before=before,after=fingerprint(root,files),visual=visual,visualHash=sha('visual.mp4'),master=sha('master.mp4'),inputs=files,at=now(),seconds=time.monotonic()-start,reuse=len(sys.argv)>2,status='REVIEW')
    save('revision.json',rev)
    print(rev['master'],rev['seconds'])

def current():
    rev=read('revision.json')
    need(sha('master.mp4')==rev['master'],'master replaced')
    need(fingerprint(root,inputs())==rev['before']==rev['after'],'stale revision')
    need(all(rev[k]==read('brief.json')[k] for k in ('jobId','variantId','revision','schemaVersion')),'revision identity')
    return dict({k:rev[k] for k in ['jobId','variantId','revision','master','before']},renderRecord=sha('revision.json'))
def decoded(p,n,ids,output='frames.jpg'):
    cap=cv2.VideoCapture('master.mp4')
    last=None; pairs=[]; black=[]; still=0; longest=0; diff=[]
    for i in range(n):
        ok,img=cap.read()
        need(ok,'decode')
        if i in ids:pairs.append((i,Image.fromarray(img[:,:,::-1])))
        a=cv2.resize(img,(128,72),interpolation=cv2.INTER_AREA)
        if a.max()<13:black.append(i)
        if last is not None:
            delta=float(cv2.absdiff(a,last).mean())
            diff.append(delta)
            still=still+1 if delta<.04 else 0
            longest=max(longest,still)
        last=a
    need(not cap.read()[0],'extra frames')
    cap.release()
    sheet(pairs,output)
    return dict(black=black,longestStill=longest,meanChange=round(float(np.mean(diff)),4) if diff else 0)
def measure(*,recheck=False):
    match_tools()
    d=current()
    docs=load(root);n=validate(root,docs);p=docs['brief']['profile']
    cmd('ffmpeg','-v','error','-xerror','-i','master.mp4','-f','null','-')
    info=json.loads(cmd('ffprobe','-v','error','-show_streams','-show_format','-of','json','master.mp4'))
    video=[s for s in info['streams'] if s['codec_type']=='video']
    audio=[s for s in info['streams'] if s['codec_type']=='audio']
    need(len(video)==1 and len(audio)==int(bool(p['audio'])) and len(info['streams'])==1+len(audio),'streams')
    v=video[0]
    need((v['width'],v['height'],Q(v['avg_frame_rate']),v['codec_name'])==(p['width'],p['height'],Q(p['fps']),p['codec']),'video profile')
    need(abs(Q(info['format']['duration'])-Q(p['seconds']))<=Q(p['tolerance']),'duration')
    need(int(v['bit_rate'])>=p['quality']['minimumKbps']*1000,'bitrate')
    ids=samples(read('settings.json'),n)
    contact=io.BytesIO()
    obs=decoded(p,n,ids,contact)
    need(not obs['black'] or p['intent'].get('black'),'black')
    need(obs['longestStill']<float(Q(p['fps'])) or p['intent'].get('static'),'freeze')
    if p['audio'] or p['subtitles']:
        from sound import inspect
        obs.update(inspect(p,audio))
    else:obs.update(sound='N/A silent by brief',subtitles='N/A none requested')
    obs['sources']=ground.compare('master.mp4',docs)
    obs.update(seconds=info['format']['duration'],pixels=[v['width'],v['height']],fps=v['avg_frame_rate'],codec=v['codec_name'],bitrate_bps=v['bit_rate'],frames=n,samples=ids,decode='full')
    # Recheck uses the entire measurement path without overwriting evidence.
    if recheck:
        return obs,hashlib.sha256(contact.getbuffer()).hexdigest()
    Path('frames.jpg').write_bytes(contact.getvalue())
    save('technical.json',dict(**d,evidenceLevel='VERIFIED',verdict='PASS',at=now(),role='decode and measure',source='master.mp4',sheet=sha('frames.jpg'),expected=p,observed=obs))
    save('review-form.json',form())
    print(obs)
def qa():
    try:measure()
    except Exception as e:
        save('technical.json',dict(evidenceLevel='NOT_TESTED' if isinstance(e,(FileNotFoundError,ImportError)) else 'VERIFIED',verdict='BLOCKED' if isinstance(e,(FileNotFoundError,ImportError)) else 'FAIL',error=str(e)))
        raise
def form():
    d=current()
    b=read('brief.json')
    shots={s['id']:s for s in read('timeline.json')['shots']}
    checks={}
    def add(key,shot=None,source=None):
        item=dict(verdict='BLOCKED',evidenceLevel='NOT_TESTED',finding='')
        if shot:item.update(shot=shot,frame=None)
        if source:item.update(source=source)
        checks[key]=item
    add('brief')
    if b['acceptance']!=b['required']:
        for item in b['acceptance']:add('acceptance:'+item)
    for key in shots:add('shot:'+key,key)
    for u in b['grounding']:add('required:'+u['id'],u['shot'],u.get('sha256'))
    if b['profile']['audio']:add('audio')
    if b['profile']['subtitles']:add('subtitles')
    return dict(**d,technical=sha('technical.json'),checks=checks)

def artistic(review):
    expected=form()
    checks=expected.pop('checks')
    need(set(review)==set(expected)|{'checks'} and all(review.get(k)==v for k,v in expected.items()),'stale artistic review')
    need(checks.keys()==review['checks'].keys(),'mandatory review coverage')
    shots={s['id']:(s['in'],s['out']) for s in read('timeline.json')['shots']}
    ranges={'required:'+u['id']:u['frames'] for u in read('brief.json')['grounding'] if u['mode']!='creative'}
    verdict='PASS'
    for key,template in checks.items():
        item=review['checks'][key]
        ok=decision(item)
        if not ok:
            if item['verdict']=='FAIL':verdict='FAIL'
            elif verdict!='FAIL':verdict='BLOCKED'
            continue
        if 'shot' in template:
            need(item.get('shot')==template['shot'] and item.get('source')==template.get('source'),'source or shot review')
            first,last=ranges.get(key,shots[template['shot']])
            need(type(item.get('frame'))==int and first<=item['frame']<last,'review frame '+key)
    return verdict

def technical():
    d=current()
    t=read('technical.json')
    need(all(t.get(k)==v for k,v in d.items()) and passed(t),'technical')
    need(t['sheet']==sha('frames.jpg'),'sample evidence')
    docs=load(root)
    need(t['expected']==docs['brief']['profile'] and t['observed']['decode']=='full','technical coverage')
    need(t.get('source')=='master.mp4' and t.get('role')=='decode and measure' and known(t.get('at')),'technical origin')
    observed,sheet_hash=measure(recheck=True)
    need(t['sheet']==sheet_hash,'decoded sample evidence')
    need(t['observed'].get('sources')==observed['sources'],'source evidence')
    need(t['observed']==observed,'technical measurements')
    need(current()==d,'changed during QA')
    return d

def judge():
    save('approval.json',dict(verdict='BLOCKED',evidenceLevel='NOT_TESTED'))
    review=read('observations.json')
    verdict=artistic(review)
    text=['# Artistic review',verdict,'Director · '+now(),json.dumps(review,ensure_ascii=False,indent=2)]
    Path('artistic.md').write_text('\n\n'.join(text)+'\n',encoding='utf8')
    need(verdict=='PASS','artistic '+verdict)
    check_preview()
    match_tools()
    validate(root,load(root))
    d=technical()
    save('approval.json',dict(**d,verdict='PASS',evidenceLevel='VERIFIED',technical=sha('technical.json'),
                              observations=sha('observations.json'),artistic=sha('artistic.md')))

def gate():
    docs=load(root)
    need(docs['brief'].get('grounding'),'BLOCKED missing mandatory source classification')
    validate(root,docs)
    match_tools()
    check_preview()
    d=technical()
    a=read('approval.json')
    need(all(a.get(k)==v for k,v in d.items()) and passed(a),'review identity')
    need(artistic(read('observations.json'))=='PASS','artistic')
    need(a['technical']==sha('technical.json') and a['artistic']==sha('artistic.md')
         and a['observations']==sha('observations.json'),'review hash')
    return d
def verify(directory):
    m=read(directory/'manifest.json')
    need(inventory(directory)==m['files'],'inventory')
    need(sha(directory/'master.mp4')==m['master'],'master digest')
    docs=load(directory)
    historical=docs['brief']['schemaVersion']==1
    if not historical:
        need(m.get('scope')=='internal' and m.get('publication')=='NOT_ASSESSED','internal package only')
    validate(directory,docs,historical=historical)
    return m
def deliver(paths,dest):
    global root
    prior=root
    dest=dest.absolute()
    need(dest.name not in ("..",".","") and dest.parent==here/"jobs","output path")
    previous=Path.cwd()
    need(not dest.exists(),'existing package')
    temp=dest.with_name(dest.name+'.pending')
    temp.mkdir(parents=True)
    try:
        variants=set(); identity=None
        for path in paths:
            os.chdir(path)
            root=Path.cwd()
            match_tools()
            d=gate()
            required=set(read('settings.json').get('variants',[d['variantId']]))
            if identity is None:identity=(d['jobId'],d['revision'],required)
            need(identity==(d['jobId'],d['revision'],required) and d['variantId'] not in variants,'variant conflict')
            for key in ('revision','variantId'):
                need(Path(d[key]).name==d[key] and d[key] not in ('.','..',''),'invalid id')
            variants.add(d['variantId'])
            target=temp/'revisions'/d['revision']/'variants'/d['variantId']
            target.mkdir(parents=True)
            for f in [*inputs(),'master.mp4','revision.json','technical.json','frames.jpg','observations.json','artistic.md','approval.json']:
                q=local(target,f);q.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(f,q)
            save(target/'manifest.json',dict(**d,files=inventory(target),scope='internal',publication='NOT_ASSESSED',restore='restore.md',status='DELIVERED'))
            verify(target)
            os.chdir(target);root=target.resolve()
            gate()
            os.chdir(previous);root=prior
        need(variants==identity[2],'missing variant')
        temp.rename(dest)
    finally:
        os.chdir(previous);root=prior
        if temp.exists():print('not published:',temp)
if __name__=='__main__':
    action=sys.argv[1]
    if action not in ('verify','gate'):need(not Path('manifest.json').exists(),'sealed')
    if action=='approve':
        need(len(sys.argv)==2,'use preview-review.json')
        approve()
    elif action=='review':judge()
    elif action=='gate':print(gate())
    elif action=='deliver':deliver([root]+[Path(p).resolve() for p in sys.argv[3:]],here/'jobs'/sys.argv[2])
    elif action=='verify':print('inventory only',verify(root)['master'])
    else:{'preview':preview,'render':render,'qa':qa}[action]()
