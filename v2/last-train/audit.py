"""Offline readback of the experimental cut. Run from runs/last-train. No publication or approval."""
from pathlib import Path as P
from restore import sha
from compare import a,b,tip,decoded_audio
import subprocess as sp
import json

def read(f):
    return json.loads(P(f).read_text('utf8'))

def audit():
    check=read('new/technical.json')
    review=read('new/observations.json')
    settings=read('new/settings.json')
    player=read('play/new-play/log.json')
    old=read('../production-check/reel4/settings.json')
    artists=review['checks']
    assert check['master']==review['master']==player['sha256']==sha(b)
    assert check['verdict']=='PASS'
    assert sha('new/technical.json')==review['technical']
    assert sha(a)=='29a86aa2d72f75934a56b1388248f2310c07964a21c767b71328c5b7004968f8'
    assert settings['prompt']==old['prompt'] and settings['acceptance']==old['acceptance']
    assert settings['grounding'][1]['asset']=='sprint.png'
    for k,v in settings['rights'].items():
        assert v['sha256']==sha(P('new')/k),k
    assert artists['acceptance:production-acting']['verdict']=='FAIL'
    assert artists['acceptance:continuous-av-1x']['verdict']=='BLOCKED'
    assert read('new/approval.json')['verdict']=='BLOCKED'
    assert 'ValueError: artistic FAIL' in P('qa/new-review.log').read_text('utf8')
    assert 'ValueError: review identity' in P('qa/new-gate.log').read_text('utf8')
    assert player['ended'] and player['rate']==1 and not player['muted']
    paths=['raw/127_03.bvh','art/guide.png','art/platform.png','art/sprint.png','art/station.png',
           'raw/restore.glsl','raw/up.glsl','raw/realesr.zip','qa/exposures.txt','qa/tracking.json',
           'new/settings.json','new/observations.json','new/technical.json','new/mix.wav',
           'new/artistic.md','play/new-play/log.json','qa/detail-rgb.png','qa/detail-master.png',
           'qa/lift-master.png',a,b,'AB.mp4']
    for master in [a,b,'AB.mp4']:
        sp.run(['ffmpeg','-xerror','-loglevel','error','-i',master,'-f','null','-'],check=True)
    assert decoded_audio(a)==decoded_audio(b)==decoded_audio('AB.mp4')
    stats={}
    for key in ['clean','retakes','contacts']:
        data=read(f'qa/{key}.json')
        stats[key]=dict(seconds=data['seconds'],frames=len(data['frames']))
        assert all(sha(P(key)/f)==v[1] for f,v in data['frames'].items())
    for index,line in enumerate(P('qa/exposures.txt').read_text().splitlines()):
        n,shot,take,hi,lo=line.split()
        assert int(n)==index
        if 24<=index<39:
            assert shot=='tracking' and hi==sha(f'tracking/{index-23:03}.png') and lo=='-'
        else:
            file=f'{shot}-{int(take):03}.png'
            assert any(sha(P(k)/file)==hi and sha(P(v)/file)==lo for k,v in
                       [('clean','base'),('retakes','takes'),('contacts','beats')] if (P(k)/file).exists())
    assert index==191
    profiles=read('qa/profile.json')
    assert profiles['R4']==tip(a) and profiles['test']==tip(b)
    return dict(technical=check['verdict'],acting='FAIL',continuousAV='BLOCKED',delivery='BLOCKED',
                playback={k:v for k,v in player.items() if k!='marks'},
                observed={k:v for k,v in check['observed'].items() if k in
                          ['fps','frames','pixels','lagSamples','LUFS','dBTP','seconds']},
                identicalDecodedAudio=True,portrait=profiles,upscale=stats,sha256={f:sha(f) for f in paths})

if __name__=='__main__':
    report=audit()
    P('qa/record.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print('Verified local evidence for rejected production candidate.')
