"""Local reference measurements. Only the agent can review story and propose a new board."""
import argparse
from collections import deque
from copy import deepcopy
from contextlib import contextmanager
from pathlib import Path
import math
import re
import tempfile
import shutil
import subprocess as sp
import time

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

from contracts import Q, known, local, need, read, save, sha
from montage import FF, INPUT, probe, rectangle
from montage_search import split, stream
import reference_audio as audio
import reference_guard as guard
import reference_match as match
import reference_macro as macro

VERSION = '0.2.1'


def dimensions(profile, limit):
    w, h = profile['width'], profile['height']
    scale = min(1,limit/max(w,h))
    return max(1,round(w*scale)), max(1,round(h*scale))


def frames(path, profile, limit, ids=None):
    w,h = dimensions(profile,limit)
    filt = f'scale={w}:{h}:flags=area'
    if ids is not None:
        # Decode in order. Sequential frame indices are independent of time base rounding.
        select = '+'.join(rf'eq(n\,{i})' for i in sorted(ids))
        if len(select) <= 10000:
            filt = "select='"+select+"',"+filt
        else:
            yield from (frame for i,frame in enumerate(frames(path,profile,limit)) if i in ids)
            return
    yield from stream(path, filt, (h,w,3))


def optical(previous, gray):
    """Sparse displacement of image features, not proof of physical camera motion."""
    if previous is None:
        return [0.,0.,0.]
    pts = cv.goodFeaturesToTrack(previous, 55, .025, 7)
    if pts is None:
        return None
    nxt, ok, error = cv.calcOpticalFlowPyrLK(previous, gray, pts, None, winSize=(15,15),maxLevel=2)
    keep = (ok.ravel()==1) & (error.ravel()<22)
    if keep.sum() < 5:
        return None
    flow = (nxt-pts).reshape(-1,2)[keep]
    off = np.median(flow,axis=0)
    spread = np.median(np.linalg.norm(flow-off,axis=1))
    return [round(float(i),2) for i in (*off,spread)]


def zoom(a,b):
    """Match keypoints at two scales, reject unrelated cuts and tiny local matches."""
    sift = cv.SIFT_create(nfeatures=380, contrastThreshold=.018)
    pa, da = sift.detectAndCompute(a,None)
    pb, db = sift.detectAndCompute(b,None)
    if da is None or db is None or len(db)<2:
        return None
    matches = [m for m,n in cv.BFMatcher().knnMatch(da,db,k=2) if m.distance<.76*n.distance]
    if len(matches)<7:
        return None
    p = np.float32([pa[m.queryIdx].pt for m in matches])
    q = np.float32([pb[m.trainIdx].pt for m in matches])
    affine, ok = cv.estimateAffinePartial2D(p,q,ransacReprojThreshold=2)
    if affine is None or ok.sum() < max(7,min(20,.50*len(matches))):
        return None
    ratio = math.hypot(*affine[:,0])
    support = np.ptp(p[ok.ravel()>0],axis=0)
    if not (.30 <= ratio <= 3.5 and abs(math.log(ratio)) >= .095 and np.max(support) >= .13*max(a.shape)):
        return None
    return dict(scale=round(ratio,4),matches=len(matches),inliers=int(ok.sum()),
                evidence='mixed' if ok.mean()<.5 else 'coherent')


def normbox(x,y,w,h,width,height):
    return [round(float(k),4) for k in (x/width,y/height,w/width,h/height)]


def outlines(rgb):
    """Hollow saturated contours are candidates for annotations, not identified objects."""
    h,w = rgb.shape[:2]
    # Test very saturated primaries separately so a surrounding coloured shirt / sky
    # does not join a thin marker, including a marker cut off by the frame edge.
    masks = [cv.inRange(rgb,lo,hi) for lo,hi in [
        ((180,0,0),(255,84,84)), ((0,180,0),(84,255,84)),
        ((0,0,180),(84,84,255)), ((180,180,0),(255,255,84))]]
    return [b for mask in masks for b in hollow(mask,w,h)][:3]


def hollow(mask,w,h):
    contours,_ = cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    boxes = []
    for contour in contours:
        x,y,b,d = cv.boundingRect(contour)
        if not (.08*w<b<.8*w and .08*h<d<.88*h and .48 < b/d < 2.2):
            continue
        part = mask[y:y+d,x:x+b]>0
        if (.045 < part.mean() < .33 and part[d//3:2*d//3,b//3:2*b//3].mean()<.15
                and cv.arcLength(contour,True) > 1.9*(b+d)*.52):
            boxes.append(normbox(x,y,b,d,w,h))
    return boxes[:3]


def regions(rgb):
    """Coarse reading and contrast proposals, no OCR or gaze attribution."""
    gray = cv.cvtColor(rgb,cv.COLOR_RGB2GRAY)
    h,w = gray.shape
    edges = cv.convertScaleAbs(cv.Sobel(gray,cv.CV_16S,1,0,ksize=3))
    mask = cv.morphologyEx(cv.threshold(edges,125,255,cv.THRESH_BINARY)[1],
                           cv.MORPH_CLOSE,np.ones((3,max(3,w//50)),np.uint8))
    rects = []
    for c in cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
        x,y,b,d = cv.boundingRect(c)
        if .025*h <= d <= .26*h and b > .065*w and b >= 1.75*d:
            rects.append((b*d,normbox(x,y,b,d,w,h)))
    contrast = cv.absdiff(gray,cv.GaussianBlur(gray,(0,0),max(1,min(w,h)/26)))
    tiles = cv.resize(contrast,(8,6),interpolation=cv.INTER_AREA)
    i,j = np.unravel_index(tiles.argmax(),tiles.shape)
    pixels = cv.resize(rgb,(64,36),interpolation=cv.INTER_AREA).reshape(-1,3)
    vals,count = np.unique((pixels//40).astype(int),axis=0,return_counts=True)
    palette = ['#%02x%02x%02x'%tuple(np.minimum(255,vals[k]*40+20)) for k in count.argsort()[::-1][:4]]
    return dict(text=[r for _,r in sorted(rects,reverse=True)[:4]],
                contrast=normbox(j,i,1,1,8,6) if tiles.max()>=4 else None,palette=palette)


def signals(images, fps, thumbnails=None):
    rows, proposals = [], []
    recent = deque([0.],maxlen=7)
    prev = hist = None
    for i, rgb in enumerate(images):
        if thumbnails is not None:
            thumbnails.append(match.small(rgb))
        gray = cv.cvtColor(rgb,cv.COLOR_RGB2GRAY)
        h = cv.calcHist([rgb],[0,1,2],None,[8,8,8],[0,256]*3)
        change = dist = 0.
        punch = None
        proposal = False
        if prev is not None:
            change = sum(cv.mean(cv.absdiff(prev,rgb))[:3])/3
            dist = cv.compareHist(h,hist,cv.HISTCMP_BHATTACHARYYA)
            jump = change/max(1,float(np.median(recent)))
            proposal = change>=11 and (jump>=2.15 or dist>.58) and (dist>.25 or change>=28)
            if change>=8 and dist<.6 and (jump>=1.8 or dist>.28):
                punch = zoom(old,gray)
            # Same-palette motion is frequently a limb or insert. Preserve weak
            # proposals for vision, including those suppressed by the frame gap.
            if proposal and (dist>=.30 or change>=55 or punch):
                proposals.append((change*(1+dist),i))
            recent.append(change)
        rows.append(dict(delta=round(change,3), histogram=round(dist,4),light=round(float(gray.mean()),1),
                         flow=optical(None if prev is None or change<.35 else old,gray),
                         outline=outlines(rgb), zoom=punch, candidate=proposal))
        prev,hist,old = rgb,h,gray
    need(rows, 'empty footage')
    # Do not coalesce short comic inserts into 0.55 s footage windows.
    gap = max(1,round(.085*fps))
    blocked = set()
    cuts = []
    for _,frame in sorted(proposals,reverse=True):
        if frame not in blocked:
            cuts.append(frame)
            blocked.update(range(frame-gap+1, frame+gap))
    return rows, sorted(cuts)


def shot_plan(profile, trace, cuts):
    fps = Q(profile['fps'])
    result = []
    for num,(a,b) in enumerate(split(profile['frames'],cuts),1):
        mid = (a+b-1)//2
        inner = trace[a+1:b]
        still = sum(r['delta']<1 for r in inner)
        candidates = [i for i in range(a,b) if trace[i]['outline'] or trace[i]['zoom']]
        peak = max(range(a+1,b),key=lambda j:trace[j]['delta'],default=a)
        if len(inner)>1 and trace[peak]['delta']>6:
            candidates.append(peak)
        detail = list(dict.fromkeys([*candidates[:1],*candidates[-1:]]))
        weak = [j for j in range(a+1,b) if trace[j].get('candidate')]
        detail.extend(j for j in weak if j not in detail)
        focus = [i for i in range(a,b) if trace[i]['outline']]
        flow = [row['flow'] for row in inner if row['flow'] is not None]
        change = np.diff([r['light'] for r in trace[a:b]])
        rise = int(np.argmax(abs(change))) if len(change) else 0
        ramp = change[max(0,rise-3):rise+5]
        result.append(dict(id=num, frames=[a,b], time=[round(float(i/fps),5) for i in (a,b)],
                           picks=dict(first=a,mid=mid,last=b-1,**{'detail'+str(i+1):j for i,j in enumerate(detail)}),
                           changePeak=[peak,trace[peak]['delta']] if inner else None,
                           nearStill=round(still/len(inner),4) if inner else None,
                           flowPx=[round(float(v),2) for v in np.median(flow,axis=0)] if flow else None,
                           inspect=weak,outlineFrames=focus,
                           punches=[dict(frame=i,**trace[i]['zoom']) for i in range(a,b) if trace[i]['zoom']],
                           rampCandidate=a+rise+1 if len(ramp)>=4 and abs(sum(ramp))>32 and
                           abs(sum(ramp))>.8*sum(abs(ramp)) and max(abs(ramp))<.64*abs(sum(ramp)) else None))
    return result


def thumb(folder, index):
    return folder/'frames'/f'f{index:07d}.jpg'


def board(folder, shots, output, *, overview=False):
    columns = 5 if overview else 4
    cell = 228 if overview else 312
    rows = math.ceil(len(shots)/columns) if overview else len(shots)
    with Image.open(thumb(folder,shots[0]['picks']['mid'])) as sample:
        height = min(300, max(66,round(cell*sample.height/sample.width)))
    sheet = Image.new('RGB',(cell*columns, rows*(height+27)), '#0c1725')
    draw = ImageDraw.Draw(sheet)
    for i,shot in enumerate(shots):
        keys = shot['picks']
        for j,f in enumerate([keys['mid']] if overview else
                             [keys['first'],keys['mid'],keys['last'],keys.get('detail1')]):
            if f is None:
                continue
            x = cell*(i%columns if overview else j)
            y = (height+27)*(i//columns if overview else i)
            with Image.open(thumb(folder,f)) as photo:
                photo.thumbnail((cell-4,height-2))
                sheet.paste(photo,(x+(cell-photo.width)//2,y+1))
            draw.text((x+6,y+height+5),f"#{shot['id']:02d}   f{f}  "+('' if overview else ['IN','MID','OUT-1','CHECK'][j]),
                      fill='#7de8cc' if j!=3 else '#ffb951')
    sheet.save(folder/output,quality=91)


def visualize(folder, path, profile, trace, cuts):
    shots = shot_plan(profile,trace,cuts)
    ids = {i for s in shots for i in s['picks'].values()}
    centers = {s['picks']['mid']:s for s in shots}
    (folder/'frames').mkdir(exist_ok=True)
    for i,img in zip(sorted(ids),frames(path,profile,960,ids),strict=True):
        if i in centers:
            centers[i]['regions'] = regions(img)
        Image.fromarray(img).save(thumb(folder,i),quality=94,subsampling=0)
    sheets = []
    for n in range(0,len(shots),120):
        name = 'storyboard.jpg' if not n else f'storyboard-{1+n//120}.jpg'
        board(folder,shots[n:n+120],name,overview=True)
        sheets.append(name)
    for n in range(0,len(shots),6):
        name = f'group-{1+n//6:02d}.jpg'
        board(folder,shots[n:n+6],name)
        sheets.append(name)
    return shots,sheets

def file(path):
    path = Path(path)
    need(not str(path).startswith(('\\\\','//')) and not path.is_symlink() and path.is_file(),
         'local file required')
    return path.resolve()


def source_files(src, related, transcript, stems):
    sources = {'source':file(src)}
    for i,p in enumerate(related):
        sources[f'related-{i}'] = file(p)
    if transcript:
        sources['transcript'] = file(transcript)
    if stems:
        record = read(file(stems))
        need(record['source'] == sha(sources['source']) and record['layers']
             and known(record.get('method')), 'stem provenance')
        for name,spec in record['layers'].items():
            need(name in ('vocals','music','effects'), 'stem id')
            p = file(Path(stems).parent/spec['file'])
            need(sha(p)==spec['sha256'], 'stem hash')
            sources[name] = p
    return {k:dict(file=str(p),sha256=sha(p)) for k,p in sources.items()}


def checked_sources(data):
    for entry in data.values():
        need(sha(file(entry['file']))==entry['sha256'], 'reference input changed')


def seal(folder, name, sources, old=None, blueprint=None):
    entries = guard.file_map(folder)
    entry = dict(study=name, sources=sorted({item['sha256'] for item in sources.values()}),
                 files=entries,history=[])
    if old:
        prior = guard.hashes(old)
        if (folder/'quarantine.json').is_file():
            prior.add(sha(folder/'quarantine.json'))
        entry['history'] = sorted(prior-guard.hashes(entry))
    if blueprint is not None:
        blueprint['quarantine'] = sorted(guard.hashes(entry))
        save(folder/'blueprint.json',blueprint)
        entries['blueprint.json'] = sha(folder/'blueprint.json')
    save(folder/'quarantine.json',dict(entry,seal=guard.fingerprint(entry)))


def scan(name, path, *, metadata=None, captions=None, groups=16):
    """Seal the whole-work samples separately before any close reading."""
    folder = guard.study(name)
    need(not folder.exists(),'new study id required')
    inputs = source_files(path,[p for p in (metadata,captions) if p],None,None)
    full = file(path)
    profile = probe(full)
    folder.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent,prefix='.scan-') as tmp:
        stage = Path(tmp)/name
        stage.mkdir()
        save(stage/'private.json',inputs)
        data = macro.scan(stage,full,profile,frames,groups,metadata,captions)
        checked_sources(inputs)
        seal(stage,name,inputs)
        stage.rename(folder)
    return data


def build(name, path, *, language='vi', asr=None, transcript=None, stems=None, related=(),
          description='Nghiên cứu nhịp, bố cục và thiết kế âm thanh.', parent=None, cuts=None,
          scan_id=None, macro_notes=None, start_at=0, metadata=None):
    from reference_review import documents
    folder = guard.study(name)
    need(not folder.exists(),'new study id required')
    start = time.perf_counter()
    need(re.fullmatch('[a-z]{2,3}(-[A-Za-z0-9]{2,8})*',language) and known(description)
         and len(description)<850 and '\n' not in description,'language / description')
    source = source_files(path,related,transcript,stems) if not parent else read(parent/'private.json')
    src = file(source['source']['file'])
    checked_sources(source)
    profile = probe(src)
    fps = Q(profile['fps'])
    if metadata:
        macro.metadata(src,macro.seconds(profile),file(metadata))
        source['metadata'] = dict(file=str(file(metadata)),sha256=sha(metadata))
    inherited = read(parent/'breakdown.json').get('macro') if parent else None
    assessment = inherited
    if scan_id:
        need(macro_notes is not None,'provide reviewed whole-work scan notes')
        if inherited:
            need(inherited['scan']==scan_id and start_at==inherited['start'],
                 'macro decision must refer to the same scan and excerpt')
        scan_folder, wide, record = opened(scan_id)
        need(wide['status']=='MACRO_REVIEW_REQUIRED','expected a macro scan')
        originals = read(scan_folder/'private.json')
        checked_sources(originals)
        full = file(originals['source']['file'])
        verdict = macro.assess(wide,macro_notes,sha(scan_folder/'breakdown.json'),record)
        if inherited:
            # A missing source can arrive after a sealed, blocked review. Revalidate the new
            # approval on a new study ID, without silently reclassifying the original study.
            prior = [{k:v for k,v in asset.items() if k!='verified'} for asset in inherited['requiredAssets']]
            now = [{k:v for k,v in asset.items() if k!='verified'} for asset in verdict['requiredAssets']]
            need(prior==now and inherited['macroEssence']==verdict['macroEssence']
                 and inherited['digest']==sha(scan_folder/'quarantine.json'),
                 'macro decision changed, review from the full source again')
        macro.link(full,wide['profile'],src,profile,start_at)
        source.update({'macro-'+k:v for k,v in originals.items()})
        assessment = dict(**verdict,scan=scan_id,start=start_at,digest=sha(scan_folder/'quarantine.json'),
                          metadata=wide['metadata'],boards=wide['boards'],reviewer=macro_notes['reviewer'],
                          groups=[dict(row,**note) for row,note in zip(wide['samples'],macro_notes['rows'])],
                          listening=[dict(row,**note) for row,note in
                                     zip(wide['voiceSamples'],macro_notes['listening'])])
    else:
        need(not macro_notes and not start_at,'specify --scan with --macro-notes and --start-at')
        if not assessment:
            for k,entry in source.items():
                f = Path(entry['file'])
                if k.startswith('related-') and f.suffix.lower() in ('.mp4','.mov','.webm','.mkv','.avi'):
                    need(macro.seconds(probe(f))<=macro.seconds(profile)+1,
                         'BLOCKED · related source is longer, scan the full video')
            if parent:
                need(read(parent/'breakdown.json').get('standaloneShort'),
                     'BLOCKED · scan the original source before refining a legacy fragment')
        need(assessment or macro.seconds(profile)<macro.LONG,
             'BLOCKED · run reference.py scan on the entire source before micro analysis')
    folder.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent,prefix='.work-') as tmp:
        temp = Path(tmp)/name
        temp.mkdir()
        save(temp/'private.json',source)
        if assessment:
            scan_folder = guard.study(assessment['scan'])
            guard.ledger(scan_folder,full=True)
            need(sha(scan_folder/'quarantine.json')==assessment['digest'],'macro scan changed')
            for item in assessment['boards']+[c['file'] for c in assessment['listening']]:
                shutil.copyfile(scan_folder/item,temp/item)
        if parent:
            before = read(parent/'breakdown.json')
            need(before['profile']==profile and before['source']==sha(src), 'different video for refinement')
            trace = read(parent/'signal.json')
            auto = before['autoCuts']
            for n in ('listen.wav','speech.wav',match.BANK):
                if (parent/n).is_file():
                    shutil.copyfile(parent/n,temp/n)
            sound = before['audio']
            description = before['description']
        else:
            thumbnails = []
            trace,auto = signals(frames(src,profile,360),float(fps),thumbnails)
            sound = None
        need(len(trace)==profile['frames'],'decoded reference frame count')
        save(temp/'signal.json',trace)
        selected = auto if cuts is None else cuts
        shots, sheets = visualize(temp,src,profile,trace,selected)
        visual_time = time.perf_counter()-start
        if sound is None:
            tracks = []
            sound = audio.analyze(src,profile,temp,language=language,asr=asr,collect=tracks,
                                  transcript=file(transcript) if transcript else None,
                                  stems={k:Path(v['file']) for k,v in source.items() if k in ('vocals','music','effects')})
            match.store(temp/match.BANK,thumbnails,tracks)
            if stems:
                sound['stemMethod'] = read(stems)['method']
        need(sound['measured'] or not stems, 'no audio to measure')
        checked_sources(source)
        result = dict(version=VERSION,study=name,description=description,source=sha(src),
                      profile=profile,signalSize=dimensions(profile,360),range='[first, stop)',
                      autoCuts=auto,cuts=selected,boundaries='agent' if cuts is not None else 'candidate',
                      shots=shots,boards=sheets,audio=sound,moments=[],
                      elapsed=dict(visual=round(visual_time,3),total=round(time.perf_counter()-start,3)),
                      status='VISION_REQUIRED')
        if assessment:
            result['macro'] = assessment
        else:
            result['standaloneShort'] = True
        if parent:
            result.update(refinedFrom=parent.name,measurements=sha(parent/'breakdown.json'))
        save(temp/'breakdown.json',result)
        documents(temp,result)
        old = guard.ledger(parent,full=True) if parent else None
        if parent:
            old['history'].append(sha(parent/'quarantine.json'))
        if assessment:
            old = old or dict(sources=[],files={},history=[])
            old['history'].extend(guard.hashes(guard.ledger(scan_folder,full=True))|{assessment['digest']})
        seal(temp,name,source,old)
        temp.rename(folder)
    return result


def opened(name, *, editing=False):
    folder = guard.study(name)
    old = guard.ledger(folder,full=True)
    need(not editing or not (folder/'blueprint.json').exists(), 'review sealed, create a fresh study')
    data = read(folder/'breakdown.json')
    need(data['study']==name,'study identity')
    return folder,data,old


def refine(name,target,cuts,**options):
    folder,data,_ = opened(name)
    need(isinstance(cuts,list),'cuts are sorted interior frame numbers')
    return build(target,None,parent=folder,cuts=cuts,**options)


@contextmanager
def revision(name):
    """Work off to the side. A bad note or failed encode must not poison the original seal."""
    folder,data,old = opened(name,editing=True)
    with tempfile.TemporaryDirectory(dir=folder.parent,prefix='.revision-') as tmp:
        stage = Path(tmp)/name
        shutil.copytree(folder, stage)
        yield stage,data,old
        record = guard.ledger(stage,full=True)
        need(guard.ledger(folder,full=True)==old,'reference changed concurrently')
        for key,digest in record['files'].items():
            if old['files'].get(key) != digest:
                target = local(folder,key)
                target.parent.mkdir(parents=True,exist_ok=True)
                local(stage,key).replace(target)
        (stage/'quarantine.json').replace(folder/'quarantine.json')


def moment(name,start,end,*,box=None,slow=3):
    with revision(name) as (folder,data,old):
        return add_moment(folder,data,old,start,end,box=box,slow=slow)


def add_moment(folder,data,old,start,end,*,box,slow):
    from reference_review import documents
    name = folder.name
    info = data['profile']
    need(type(start)==type(end)==int and 0<=start<end<=info['frames'] and
         1<=slow<=8 and (end-start)/Q(info['fps'])<=12, 'moment range, at most 12 seconds')
    width,height = info['width'],info['height']
    x,y,w,h = rectangle(box,width,height) if box else (0,0,width,height)
    need(w>=2 and h>=2,'detail region')
    sources = read(folder/'private.json')
    src = file(sources['source']['file'])
    need(sha(src)==data['source'],'reference changed')
    idx = len(data['moments'])+1
    tag = f'moment-{idx:02d}'
    filters = (f'trim=start_frame={start}:end_frame={end},setpts=(PTS-STARTPTS)*{slow},'
               rf'format=yuv444p,crop={w}:{h}:{x}:{y},scale=trunc(iw*min(2\,1024/max(iw\,ih))/2)*2:-2,setsar=1')
    with tempfile.TemporaryDirectory(dir=folder.parent,prefix='.slow-') as tmp:
        out = Path(tmp)/(tag+'.mp4')
        sp.run([*FF,*INPUT,'-i',str(src),'-an','-map_metadata','-1','-vf',filters,'-fps_mode','cfr',
                '-r',str(Q(info['fps'])/slow),'-c:v','libx264','-pix_fmt','yuv420p','-crf','14',str(out)],check=True)
        meta = probe(out,picture=True)
        need(meta['frames']==end-start and Q(meta['fps'])==Q(info['fps'])/slow,'slow-motion timeline')
        ids = sorted(set(np.linspace(0,end-start-1,min(end-start,12)).round().astype(int).tolist()))
        tiles = list(frames(out,meta,300,ids))
        need(len(tiles)==len(ids),'moment decode')
        h1,w1 = tiles[0].shape[:2]
        sheet = Image.new('RGB',(min(4,len(ids))*w1,math.ceil(len(ids)/4)*(h1+23)),'#091625')
        draw = ImageDraw.Draw(sheet)
        for i,(img,t) in enumerate(zip(tiles,ids)):
            left,top = (i%4)*w1,(i//4)*(h1+23)
            sheet.paste(Image.fromarray(img),(left,top))
            draw.text((left+4,top+h1+4),f'f{start+t}',fill='#aff9de')
        sheet.save(Path(tmp)/(tag+'.jpg'),quality=95)
        features = list(match.video_frames([*match.LOCAL,'-i',str(out)],0))
        match.store(Path(tmp)/(tag+'.npz'),np.vstack(features),[])
        for p in Path(tmp).iterdir():
            p.rename(folder/p.name)
    item = dict(frames=[start,end],box=[x,y,w,h],slow=slow,silent=True,clip=tag+'.mp4',sheet=tag+'.jpg')
    data['moments'].append(item)
    save(folder/'breakdown.json',data)
    documents(folder,data)
    seal(folder,name,sources,old)
    return item


def review(name,notes):
    from reference_review import director, documents, report
    with revision(name) as (folder,data,old):
        sources = read(folder/'private.json')
        checked_sources(sources)
        plan = director(data,notes,sha(folder/'breakdown.json'))
        save(folder/'review.json',notes)
        documents(folder,data,notes,plan)
        report(folder,data,notes,plan)
        seal(folder,name,sources,old,plan)
        guard.snapshot(folder)
    return plan


def bind(plan,name):
    """Only a digest and denial metadata cross into studio, never the reference files."""
    need('reference' not in plan, 'already bound to a reference')
    out = deepcopy(plan)
    folder = guard.study(name)
    out['reference'] = guard.snapshot(folder)
    bp = read(folder/'blueprint.json')
    need('macroEssence' in bp or bp.get('scope')=='standalone-short',
         'BLOCKED · legacy fragment, scan the whole work before a new production')
    guard.declarations(Path.cwd(),out)
    return out


def main():
    cv.setNumThreads(2)
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='action',required=True)
    install = sub.add_parser('install')
    install.add_argument('--fetch', action='store_true')
    install.add_argument('--from-dir',type=Path)
    jobs = {action:sub.add_parser(action) for action in
            ['scan','analyze','refine','moments','review','verify','bind']}
    for parser in jobs.values():
        parser.add_argument('study')
    jobs['scan'].add_argument('source',type=Path)
    jobs['scan'].add_argument('--metadata',type=Path)
    jobs['scan'].add_argument('--captions',type=Path)
    jobs['scan'].add_argument('--groups',type=int,default=16)
    for tool in ('analyze','refine'):
        jobs[tool].add_argument('--scan',dest='scan_id')
        jobs[tool].add_argument('--macro-notes',type=Path)
        jobs[tool].add_argument('--start-at',type=float,default=0)
    analyze = jobs['analyze']
    analyze.add_argument('--metadata',type=Path)
    analyze.add_argument('--standalone-short',action='store_true',
                         help='entire short work under 60s with no required footage, not an excerpt')
    analyze.add_argument('source',type=Path)
    analyze.add_argument('--language',default='vi')
    analyze.add_argument('--asr',choices=('none','viet','pho','both'))
    analyze.add_argument('--transcript',type=Path)
    analyze.add_argument('--stems',type=Path)
    analyze.add_argument('--related',action='append',type=Path,default=[])
    analyze.add_argument('--description')
    jobs['refine'].add_argument('target')
    jobs['refine'].add_argument('cuts',type=Path)
    moments = jobs['moments']
    moments.add_argument('start',type=int)
    moments.add_argument('end',type=int)
    moments.add_argument('--slow',type=int,default=3)
    moments.add_argument('--box',type=int,nargs=4)
    jobs['review'].add_argument('notes',type=Path)
    jobs['bind'].add_argument('plan',type=Path)
    args = cli.parse_args()
    if args.action == 'install':
        print(audio.weights(fetch=args.fetch,mirror=args.from_dir))
        print('sherpa-onnx',audio.voice_asr.runtime().__version__)
        return
    name = args.study
    if getattr(args,'macro_notes',None):
        args.macro_notes = read(args.macro_notes)
    if args.action == 'scan':
        out = scan(name,args.source,metadata=args.metadata,captions=args.captions,groups=args.groups)
        print(out['metadata'],len(out['samples']),'strata',len(out['voiceSamples']),'audio checks')
    elif args.action == 'analyze':
        short = vars(args).pop('standalone_short')
        need(bool(args.scan_id) != short,
             'BLOCKED · use --scan and --macro-notes, or declare --standalone-short for a complete original short')
        out = build(name,args.source,**{k:v for k,v in vars(args).items() if k not in
                    ('action','study','source') and v is not None})
        print(len(out['shots']),'candidate shots',out['elapsed'])
    elif args.action == 'refine':
        out = refine(name,args.target,read(args.cuts),scan_id=args.scan_id,
                     macro_notes=args.macro_notes,start_at=args.start_at)
        print(args.target,len(out['shots']),'agent shots')
    elif args.action == 'moments':
        print(moment(name,args.start,args.end,box=args.box,slow=args.slow))
    elif args.action == 'review':
        plan = review(name,read(args.notes))
        print('blueprint',len(plan['phases']),'phases,',len(plan['quarantine']),'protected hashes')
    elif args.action == 'verify':
        folder,data,_ = opened(name)
        if (folder/'blueprint.json').exists():
            guard.snapshot(folder)
            print('review verified')
        else:
            print('measurements verified, review pending')
    else:
        path = args.plan.resolve()
        need(path.parent == Path.cwd().resolve() and path.name in ('settings.json','plan.json')
             and path.parent.is_relative_to(guard.PROJECT/'runs') and not path.parent.is_relative_to(guard.ROOT)
             and not any(Path(f).exists() for f in ('preview.json','revision.json','manifest.json')),
             'bind in a fresh local job before preview')
        save(path,bind(read(path),name))
    if args.action in ('analyze','refine','review','verify'):
        result = data if args.action=='verify' else plan if args.action=='review' else out
        verdict = result.get('macro',result).get('feasibilityVerdict')
        if verdict:
            print('Feasibility',verdict['status'],verdict['reason'])
    print(guard.study(args.target if args.action=='refine' else name))


if __name__ == '__main__':
    main()
