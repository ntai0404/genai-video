"""Read-only checks of the comparison, source hashes, timing and stance marks."""
from pathlib import Path as P
import json, sys, subprocess as sp
import numpy as np
import cv2 as cv
from exposure import old,track,greet,end,iris,shoes
from cinema import digest
sys.path.insert(0,str(P(__file__).resolve().parents[1]/'hfr'))
from verify_hfr import check_video,read

def luma(path):
    data=sp.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-an','-vf',
                          'scale=192:108:flags=area,format=gray','-pix_fmt','gray','-f','rawvideo','-'])
    return np.frombuffer(data,np.uint8).reshape(480,108,192).astype(np.int16)

def streaks(path):
    # Measure the isolated effect, avoiding lines from the station artwork.
    v=cv.VideoCapture(str(path))
    v.set(cv.CAP_PROP_POS_FRAMES,80)
    ok,layer=v.read()
    v.release()
    assert ok and layer.shape==(459,816,3)
    spans=[]
    for column in cv.cvtColor(layer,cv.COLOR_BGR2GRAY).T:
        edges=np.diff(np.r_[0,(column>8).astype(int),0])
        spans.extend(np.where(edges==-1)[0]-np.where(edges==1)[0])
    return dict(frame=80,threshold=8,maxRun=int(max(spans)),over100=int(sum(k>100 for k in spans)),
                layer=digest(path))

def audit():
    job=P('r5-acting')
    src=P('r3-60')
    tech=read(job/'technical.json')
    s=read(job/'settings.json')
    before=read(src/'settings.json')
    shot=read(job/'acting.json')
    assert s['cuts']==shot['cuts']==[0,24,60,98,135,200,295,343,382,480]
    assert all(s[k]==before[k] for k in ('seconds','fps','width','height','required','acceptance','cues','audio'))
    assert digest(job/s['picture'])==shot['picture']
    assert all(digest(job/k)==item['sha256'] for k,item in s['rights'].items())
    for f in ('bgm.wav','sfx.wav','mix.wav'):
        assert digest(job/f)==digest(src/f)
    for k,h in shot['newArt'].items():
        assert digest(job/(k+'.png'))==h
    stats={}
    for name,sub,clean in [('hand-clean','hand','hand-clean'),('lift-clean','lift','lift-clean'),('acting-clean','selected','acting-clean')]:
        book=read(job/(name+'.json'))
        for k,(x,y) in book['frames'].items():
            assert digest(P('acting',sub,k))==x and digest(P('acting',clean,k))==y
        stats[name]=[len(book['frames']),book['seconds']]
    assert shot['track']==track() and shot['wave']==list(map(list,greet())) and shot['glint']==iris()
    assert shot['brake']==shoes() and shot['last']==list(map(list,end()))
    contacts=[]
    for phase in (1,2):
        frames=[(n+60,row) for n,row in enumerate(track()) if row['phase']==phase]
        proj={(p['x']+p['camera']+2*p['sole'][0],p['y']+2*p['sole'][1]) for _,p in frames}
        assert len(proj)==1
        contacts.append(dict(frames=[frames[0][0],frames[-1][0]],plannedSole=proj.pop()))
    a=check_video(src/'master.mp4',60)
    b=check_video(job/'master.mp4',60)
    ab=check_video('R3-R5-60.mp4',60)
    assert a['sha256']==shot['reference']==old
    assert a['audio']==b['audio']==ab['audio']
    assert tech['verdict']=='PASS' and tech['master']==b['sha256']
    player=read('play/r5-acting-play/log.json')
    assert player['sha256']==b['sha256'] and player['rate']==1 and not player['muted']
    assert player['ended'] and player['total']==480 and player['audioBytes']>0
    ref,new=luma(src/'master.mp4'),luma(job/'master.mp4')
    # Compare exact source times, including the profile retime. No artistic score.
    same=list(range(24))+list(range(200,343))
    e=np.abs(new[same]-ref[same]).mean((1,2))
    cut=np.abs(new[343:382]-ref[shot['profile']]).mean((1,2))
    assert len(e)==167 and len(cut)==39 and max(e)<3 and max(cut)<3
    summary=dict(r3=a,r5=b,comparison=ab,technical=tech['verdict'],cuts=s['cuts'],
        retainedFrames=len(e),maxRetainedLumaMAE=round(float(max(e)),3),
        maxRetimedLumaMAE=round(float(max(cut)),3),restoration=stats,stanceLayout=contacts,
        audioVideo={k:v for k,v in tech['observed'].items() if k in ('LUFS','dBTP','lagSamples','audioSamples','channels','black','longestStill')},
        assets=len(s['rights']),art=shot['newArt'],sheet=digest(job/'acting.json'),
        playback={k:v for k,v in player.items() if k!='marks'})
    summary['rain']=streaks(P('acting/light5.mkv'))
    assert summary['rain']['over100']==0
    if P('acting/light.mkv').exists():
        summary['rejectedRain']=streaks(P('acting/light.mkv'))
    if '--review' in sys.argv:
        r=read(job/'observations.json')
        assert r['master']==b['sha256']
        summary.update(artistic=(job/'artistic.md').read_text('utf8').splitlines()[2],
                       approval=read(job/'approval.json')['verdict'],checks=r['checks'])
        assert summary['approval']=='BLOCKED'
    P('qa/acting-audit.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n','utf8')
    print('Timing and assets verified',contacts,summary['maxRetainedLumaMAE'],summary['maxRetimedLumaMAE'])

if __name__=='__main__':
    audit()
