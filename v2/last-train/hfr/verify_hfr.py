"""Verify decoded frames, per-shot provenance, presentation times, sound and playback evidence."""
from pathlib import Path as P
from fractions import Fraction
from hashlib import sha256
import json, subprocess as sp
from timing import schedule, cuts, tracking
from photograph import digest,files
from wrist import report

def read(name):
    return json.loads(P(name).read_text('utf8'))

def pcm(file):
    b=sp.check_output(['ffmpeg','-v','error','-xerror','-i',file,'-map','0:a:0','-f','s16le','-'])
    assert len(b)==48000*8*4
    return sha256(b).hexdigest()

def check_video(file,fps):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
        '-show_streams','-show_entries','stream=width,height,avg_frame_rate,r_frame_rate,time_base,duration,nb_frames:frame=pts',
        '-of','json',file]))
    stream=data['streams'][0]
    assert Fraction(stream['duration'])==8
    assert Fraction(stream['avg_frame_rate'])==Fraction(stream['r_frame_rate'])==fps
    assert len(data['frames'])==int(stream['nb_frames'])==fps*8
    assert all(int(f['pts'])*Fraction(stream['time_base'])==Fraction(i,fps)
               for i,f in enumerate(data['frames']))
    sp.run(['ffmpeg','-v','error','-xerror','-i',file,'-f','null','-'],check=True)
    return dict(file=str(file),sha256=digest(file),profile=stream,checkedPTS=len(data['frames']),audio=pcm(file))

def check_variant(fps,original,revision):
    name='r3-'+str(fps) if revision==3 else 'hfr'+str(fps)
    take=P('hfr/r3') if revision==3 else P('hfr')
    d=P(name)
    result=check_video(d/'master.mp4',fps)
    assert result['audio']==original['audio']
    technical=read(d/'technical.json')
    assert technical['verdict']=='PASS' and technical['master']==result['sha256']
    settings=read(d/'settings.json')
    r1=read('new/settings.json')
    assert settings['acceptance']==r1['acceptance']
    assert settings['required']==r1['required']
    assert settings['revision']=='r'+str(revision) and settings['variant']=='hfr'+str(fps)
    assert all(digest(d/f)==v['sha256'] for f,v in settings['rights'].items())
    assert all(digest(d/f)==digest(P('new',f)) for f in ['bgm.wav','sfx.wav','mix.wav'])
    sheet=read(d/f'sheet{fps}.json')
    assert digest(d/settings['picture'])==sheet['picture']==digest(take/f'picture{fps}.mp4')
    assert digest(f'hfr/fx{fps}.mkv')==sheet['fx']
    assert sheet['cuts']==cuts(fps)==settings['cuts']
    assert len(sheet['exposures'])==8*fps
    track=tracking(fps)
    assert read(f'hfr/track{fps}/poses.json')==[list(t) for t in track]
    for index,(n,k) in enumerate(schedule(fps,revision)):
        exp=[index,*track[k-1]] if n=='track' else [index,n,k]
        assert exp==sheet['exposures'][index]
    shots=[]
    for i,(start,end) in enumerate(zip(cuts(fps),cuts(fps)[1:])):
        exposures=sheet['exposures'][start:end]
        assert all((('bridge' if e[1]=='wave' else e[1])+'.png') in settings['shotAssets'][f's{i+1}'] for e in exposures)
        c=settings['cues'][i]
        assert c['start']*fps==start*48000 and c['end']*fps==end*48000
        shots.append(dict(start=start,end=end,frameCount=end-start,
                          uniquePlateIds=len({tuple(e[1:3]) for e in exposures})))
    result.update(shots=shots,exposureSheet=digest(d/f'sheet{fps}.json'),
                  wristOnSource=report(fps),technical=technical['verdict'],
                  observed={k:technical['observed'][k] for k in ['LUFS','dBTP','lagSamples','black','longestStill']})
    result['playback']=[]
    for folder in (['play','play/repeat1','play/repeat2'] if revision==2 else ['play']):
        p=read(P(folder,name+'-play','log.json'))
        assert p['sha256']==result['sha256'] and p['total']==fps*8
        assert p['ended'] and p['rate']==1 and p['audioBytes']>0 and not p['muted']
        result['playback'].append({k:v for k,v in p.items() if k not in ('marks','sha256')})
    return result

def audit(revision,post_review=False):
    old=check_video('new/master.mp4',24)
    assert old['sha256']=='f853df4bc88a94429b7a9da9e6da564c6475e8841637fb3cbaa4a2c4556a6e83'
    old['wristOnSource']=report(24)
    book=read('qa/hfr-clean.json')
    assert all([digest(P('hfr',folder,key)) for folder in ('raw','hfr-clean')]==h
              for key,h in book['frames'].items())
    take=P('hfr/r3') if revision==3 else P('hfr')
    if revision==3:
        # Match both raw and restored lines exactly before cutting back to the original train.
        join=[digest(p) for p in files(('wave',37))]
        assert join==[digest(p) for p in files(('departure',25))]
        art=read('qa/clean-wave.json')
        assert all([digest(P('hfr',folder,key)) for folder in ('wave/inks','clean-wave')]==h
                   for key,h in art['frames'].items())
        for fps in (48,60):
            r2=read(f'hfr/sheet{fps}.json')
            r3=read(take/f'sheet{fps}.json')
            assert r2['fx']==r3['fx'] and r2['cuts']==r3['cuts']
            start,end=cuts(fps)[5:7]
            assert [row[1:] for row in r3['exposures'][end-17:end-15]]==[['wave',37],['departure',26]]
            assert all(a==b for n,(a,b) in enumerate(zip(r2['exposures'],r3['exposures'])) if not start<=n<end)
    keys=read(take/'drawings.json')
    assert keys==[list(k) for k in sorted({k for fps in [48,60] for k in schedule(fps,revision) if k[0]!='track'})]
    assert all(p.exists() for key in keys for p in files(key))
    results=dict(original=old,cleanFrames=len(book['frames']),upscaleSeconds=book['seconds'],
                 hfr48=check_variant(48,old,revision),hfr60=check_variant(60,old,revision),
                 pair=check_video('R3-24-60.mp4' if revision==3 else 'AB-24-60.mp4',60))
    if revision==3:
        results.update(joinRestoredRaw=join,extraFrames=len(art['frames']),extraUpscaleSeconds=art['seconds'])
    assert results['pair']['audio']==old['audio']
    if post_review:
        repeats=read('qa/r3-playback.json' if revision==3 else 'qa/hfr-playback.json')
        assert len(repeats)==6
        for fps in (48,60):
            variant=results['hfr'+str(fps)]
            runs=[r for r in repeats if r['fps']==fps]
            assert len(runs)==3
            assert all(r['sha256']==variant['sha256'] and r['ended'] and r['seconds']==8
                       and r['rate']==1 and not r['muted'] and r['audioBytes']>0
                       and r['total']==fps*8 for r in runs)
            folder=P(variant['file']).parent
            review=read(folder/'observations.json')
            assert review['master']==variant['sha256'] and review['revision']=='r'+str(revision)
            status=(folder/'artistic.md').read_text('utf8').splitlines()[2]
            assert status==('BLOCKED' if revision==3 else 'FAIL')
            assert read(folder/'approval.json')['verdict']=='BLOCKED'
            if revision==3:
                assert 'ValueError: review identity' in P('qa',folder.name+'-gate.log').read_text('utf8')
            variant.update(artistic=status,approval='BLOCKED',observations=digest(folder/'observations.json'),
                           reviewChecks={k:v['verdict'] for k,v in review['checks'].items()},
                           repeatedDrops=[r['drops'] for r in runs])
    P('qa/r3-checked.json' if revision==3 else 'qa/hfr-checked.json').write_text(json.dumps(results,indent=2)+'\n','utf8')
    print('Verified all PTS, sheet timings, source hashes, sound and replay records.',flush=True)

if __name__=='__main__':
    import sys
    audit(3 if '--r3' in sys.argv else 2, '--post-review' in sys.argv)
