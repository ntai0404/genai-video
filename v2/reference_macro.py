"""Whole-work evidence first. Keep research media separate from approved production footage."""
from collections import Counter
import json
from pathlib import Path
import subprocess as sp

import numpy as np
from PIL import Image, ImageDraw

from contracts import Q, known, need, read, save, sha
from montage import FF, INPUT, probe, source_meta
import reference_audio as audio
import reference_guard as guard
import reference_match as match

LONG = 60
TYPES = {'F':'Trích phim / tư liệu', 'R':'Ảnh phản ứng / meme', 'T':'Chữ / đồ họa', 'O':'Khác'}
SAMPLES = 5
GATE = 'Cần video gốc và xác nhận trích dẫn nội bộ. Không thay bằng minh họa.'


def seconds(profile):
    return float(profile['frames']/Q(profile['fps']))


def positions(profile, groups):
    need(type(groups) is int and 12 <= groups <= 20, '12–20 macro groups')
    n = groups*SAMPLES
    need(profile['frames'] >= n, 'not enough distinct macro frames')
    return [((2*i+1)*profile['frames'])//(2*n) for i in range(n)]


def stamp(t):
    return f'{int(t)//60:02d}:{int(t)%60:02d}'


def metadata(path, duration, sidecar):
    native = json.loads(sp.check_output(['ffprobe','-v','error',*INPUT,'-i',str(path),
                        '-show_chapters','-show_entries','format_tags=title,artist:stream=codec_type,start_time',
                        '-of','json']))
    info = read(sidecar) if sidecar else {}
    tags = native.get('format',{}).get('tags',{})
    need(abs(float(info.get('duration',duration))-duration) <= 1.05,
         'BLOCKED · source duration differs from full metadata, supply the full video')
    chapters = []
    for entry in info.get('chapters') or native.get('chapters',[]):
        t = float(entry['start_time'])
        need(0 <= t < duration and (not chapters or t >= chapters[-1]['at']), 'chapter outside source')
        chapters.append(dict(at=t,title=entry.get('title') or entry.get('tags',{}).get('title','')))
    track = next((s for s in native['streams'] if s['codec_type']=='audio'), None)
    return dict(title=info.get('title') or tags.get('title') or path.stem,
                publisher=info.get('channel') or tags.get('artist') or 'chưa xác định',
                seconds=round(duration,4),chapters=chapters,
                audio=track is not None, audioStart=(track or {}).get('start_time','0'))


def caption_times(path, duration):
    if not path:
        return []
    if path.suffix.lower()=='.json3':
        out = []
        for e in read(path)['events']:
            for seg in e.get('segs',[]):
                t = (e['tStartMs']+seg.get('tOffsetMs',0))/1000
                out.extend([t]*len(audio.units(seg.get('utf8',''))))
    else:
        need(path.suffix.lower()=='.srt','timed SRT or JSON3 only')
        out = [r['start'] for r in audio.sidecar(path,duration) for _ in audio.units(r['text'])]
    need(out and min(out)>=0 and max(out)<=duration+1, 'caption timeline outside full source')
    return out


def overview(folder, frames, profile, ids):
    width = 252
    h = min(330,round(width*profile['height']/profile['width']))
    boards = []
    for page in range(0,len(ids),SAMPLES*5):
        batch = ids[page:page+SAMPLES*5]
        sheet = Image.new('RGB',(width*SAMPLES,(h+26)*(len(batch)//SAMPLES)),'#101b27')
        draw = ImageDraw.Draw(sheet)
        for i,frame in enumerate(batch):
            photo = Image.fromarray(next(frames))
            photo.thumbnail((width-3,h-2))
            x,y = i%SAMPLES*width,i//SAMPLES*(h+26)
            sheet.paste(photo,(x+(width-photo.width)//2,y))
            t = float(frame/Q(profile['fps']))
            draw.text((x+5,y+h+4),f"{(page+i)//SAMPLES+1:02}.{i%SAMPLES+1}   {stamp(t)}    f{frame}",
                      fill='#93f5ce')
        name = f'macro-{len(boards)+1:02d}.jpg'
        sheet.save(folder/name,quality=94)
        boards.append(name)
    return boards


def voice_samples(folder, track):
    """Prefer actual speech in each fifth. Retain a listening check even if VAD finds none."""
    rate = audio.RATE
    speech = [(round(a*rate),round(b*rate)) for a,b in audio.speech(track)]
    clips = []
    for i in range(5):
        a,b = i*len(track)//5,(i+1)*len(track)//5
        count = min(5*rate,b-a)
        need(count>0,'empty audio stratum')
        regions = [(max(a,u),min(b,v)) for u,v in speech if u<b and v>a]
        candidates = {int(t) for t in np.linspace(a,b-count,13,dtype=int)}
        for u,v in regions:
            candidates.update((min(u,b-count),max(a,v-count)))
        def rank(t):
            spoken = sum(max(0,min(t+count,v)-max(t,u)) for u,v in regions)
            return spoken,float(np.mean(track[t:t+count]**2)),-t
        start = max(candidates,key=rank)
        name = f'voice-{i+1:02}.wav'
        audio.write_wav(folder/name,track[start:start+count])
        clips.append(dict(file=name,at=round(start/rate,3),seconds=round(count/rate,3),
                          speechSeconds=round(rank(start)[0]/rate,3)))
    return clips


def scan(folder, full, profile, get_frames, groups, sidecar=None, captions=None):
    period = seconds(profile)
    info = metadata(full,period,sidecar)
    ids = positions(profile,groups)
    boards = overview(folder,iter(get_frames(full,profile,400,ids)),profile,ids)
    words = caption_times(captions,period)
    clips, tracks = [], []
    if info['audio']:
        track, offset = audio.aligned(full,profile,period,info['audioStart'])
        info['audioOffsetSamples'] = offset
        tracks.append(track)
        clips = voice_samples(folder,track)
    # Full-frame thumbnails for quarantine, including the gaps between evidence boards.
    batches = list(match.video_frames([*match.LOCAL,'-i',str(full)],'v:0'))
    match.store(folder/match.BANK,np.vstack(batches),tracks)
    rows = []
    for i in range(groups):
        a,b = i*period/groups,(i+1)*period/groups
        rows.append(dict(id=i+1,range=[round(a,3),round(b,3)],
                         frames=ids[i*SAMPLES:(i+1)*SAMPLES],
                         captionUnits=sum(a<=x<b for x in words) if words else None))
    data = dict(study=folder.name,status='MACRO_REVIEW_REQUIRED',source=sha(full),
                profile=profile,metadata=info,boards=boards,samples=rows,voiceSamples=clips)
    save(folder/'breakdown.json',data)
    save(folder/'macro-template.json',dict(scan=sha(folder/'breakdown.json'),reviewer='',genre='',
        category='',appeal='',reuse='',doNotReuse='',voiceFinding='',boardsSeen=[],
        rows=[dict(id=r['id'],dominant='',finding='') for r in rows],
        listening=[dict(at=c['at'],heard='') for c in clips],requiresFootage=None,
        target='',creative=[],approval=None))
    return data


def link(full, profile, excerpt, sub, start):
    """Check an excerpt against the declared position, allowing a one-frame demux offset."""
    need(type(start) in (float,int) and 0 <= start and start+seconds(sub)<=seconds(profile)+.1,
         'macro excerpt time')
    if full==excerpt:
        need(start==0,'full source offset')
        return
    def frame(path,t):
        raw = sp.check_output([*FF,*INPUT,'-ss',f'{max(0,t-1e-5):.6f}','-i',str(path),'-an','-frames:v','1',
                               '-vf','scale=48:28:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'])
        need(len(raw)==48*28*3,'macro frame unavailable')
        return np.frombuffer(raw,'u1').astype('f')
    for ratio in (.1,.5,.9):
        offset = float(int((sub['frames']-1)*ratio)/Q(sub['fps']))
        target = frame(excerpt,offset)
        base = start+offset
        last = float((profile['frames']-1)/Q(profile['fps']))
        need(any(np.abs(frame(full,min(last,base+d/float(Q(profile['fps']))))-target).mean()<8
                 for d in (0,-1,1)), 'BLOCKED · micro excerpt does not match full scan')


def approve(approval, target, study):
    """Production identity is an independent input. Do not add it to the study deny list."""
    need(approval is None or isinstance(approval,dict),'BLOCKED · invalid footage confirmation')
    if not approval or approval.get('internalExcerptConfirmed') is not True:
        return None
    need(known(approval.get('file')) and isinstance(approval.get('provenance'),dict),
         'BLOCKED · require production footage and provenance')
    p = Path(approval['file'])
    meta = source_meta(approval['provenance'])
    denied = guard.forbidden()
    need(p.is_file() and not p.is_symlink() and p.resolve()==p.absolute()
         and not p.resolve().is_relative_to(guard.ROOT.resolve())
         and meta['entity']==target and sha(p)==meta['sha256'] and meta['sha256'] not in denied
         and meta['sha256'] not in guard.hashes(study), 'BLOCKED · verify independent original footage')
    probe(p)
    guard.check_file(p,meta['sha256'],denied)
    return dict(sha256=meta['sha256'],entity=target,edition=meta['edition'],scope='internal',
                internalExcerptConfirmed=True)


def assess(data, notes, digest, ledger):
    need(notes.get('scan')==digest and notes['boardsSeen']==data['boards'],'stale or unseen macro scan')
    for k in ('reviewer','genre','appeal','reuse','doNotReuse','voiceFinding'):
        need(known(notes.get(k)),'missing macro finding '+k)
    rows = notes['rows']
    need([r.get('id') for r in rows]==[s['id'] for s in data['samples']],'review every macro group')
    counts = Counter()
    for r in rows:
        labels = r['dominant']
        need(isinstance(labels,str) and len(labels)==SAMPLES and set(labels)<=set(TYPES)
             and known(r['finding']), 'classify all macro frames F/R/T/O')
        counts.update(labels)
    need([r['at'] for r in notes['listening']]==[c['at'] for c in data['voiceSamples']]
         and all(known(r.get('heard')) for r in notes['listening']), 'listen across the full duration')
    need(notes['category'] in ('anime-review','film-review','footage-led','other')
         and type(notes['requiresFootage']) is bool,'explicit reference category and source decision')
    mandatory = (notes['requiresFootage'] or notes['category']!='other' or
                 counts['F']>=max(counts.values()))
    total = sum(counts.values())
    classes = {k:dict(label=v,count=counts[k],percent=round(100*counts[k]/total,2)) for k,v in TYPES.items()}
    info = data['metadata']
    essence = dict(genre=notes['genre'],category=notes['category'],appeal=notes['appeal'],
                   duration=info['seconds'],groups=len(rows),samples=total,composition=classes,
                   basis='Dominant visual per stratified sample. Estimated share, not runtime.',
                   voice=notes['voiceFinding'],voiceCoverage='REVIEWED' if data['voiceSamples'] else
                   ('CAPTIONS_ONLY' if data['samples'][0]['captionUnits'] is not None else 'NO_AUDIO'),
                   reuse=notes['reuse'],doNotReuse=notes['doNotReuse'])
    creative = notes['creative']
    need(isinstance(creative,list) and creative and all(isinstance(item,dict) and
         set(item)=={'role','method'} and known(item['role']) and known(item['method'])
         for item in creative), 'list original production layers')
    assets = [dict(role=item['role'],method=item['method'],origin='new') for item in creative]
    proof = None
    if mandatory:
        need(known(notes.get('target')),'name the required footage')
        proof = approve(notes.get('approval'),notes['target'],ledger)
        assets.insert(0,dict(role='footage',method='Montage / EDL',origin='original',
                             entity=notes['target'],required=True,verified=proof))
    feasible = not mandatory or proof is not None
    return dict(macroEssence=essence,requiredAssets=assets,
                feasibilityVerdict=dict(status='PASS' if feasible else 'BLOCKED',
                    scope='internal',reason=GATE if not feasible else
                    ('Đã đối chiếu nguồn riêng và xác nhận trích dẫn nội bộ. Phải kiểm lại trên master.'
                     if mandatory else 'Các lớp cho phép sáng tạo đã được phân loại.')))
