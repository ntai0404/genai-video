"""Rephotograph the tracking scene directly at the target rate."""
from pathlib import Path as P
from timing import tracking
import subprocess as sp
import json

def position(values):
    return '+'.join(f'{v}*eq(n,{i+1})' for i,v in enumerate(values))

def shoot(fps):
    schedule=tracking(fps)
    x,y=zip(*[pose[2:] for pose in schedule])
    # Key before optical blur. Keep background motion and two light pools continuous across held cels.
    filters=f"""[0:v]format=rgb24,crop=960:540:'18+1485*t':90,avgblur=sizeX=10:sizeY=1,
    gblur=sigma=1.9,eq=brightness=-0.060:saturation=0.9,scale=1632:918,setsar=1[bg];
    [1:v]format=rgba,colorkey=0x09f65e:0.215:0.25,despill=type=green:mix=0.62:expand=0.11,
    scale=1760:990:flags=lanczos,setsar=1[fg];
    [bg][fg]overlay=x='{position(x)}':y='{position(y)}':eval=frame:shortest=1:format=rgb,
    eq=brightness='-0.014+0.02*sin(18*t-0.43)':eval=frame,format=rgb24[v]"""
    path=P(f'hfr/track{fps}')
    path.mkdir(exist_ok=True)
    with sp.Popen(['ffmpeg','-v','error','-y','-filter_complex_threads','3',
                   '-framerate',str(fps),'-loop','1','-i','art/station.png',
                   '-f','image2pipe','-framerate',str(fps),'-c:v','png','-i','-',
                   '-filter_complex',filters.replace('\n',''),'-map','[v]','-frames:v',str(len(schedule)),
                   path/'%03d.png'],stdin=sp.PIPE) as proc:
        for sheet,i,_,_ in schedule:
            proc.stdin.write(P(f'hfr/hfr-clean/{sheet}-{i:03}.png').read_bytes())
        proc.stdin.close()
        assert proc.wait()==0
    assert len(list(path.glob('*.png')))==len(schedule)
    (path/'poses.json').write_text(json.dumps(schedule))
    print(fps,len(schedule),len(set((s,k) for s,k,_,_ in schedule)),flush=True)

if __name__=='__main__':
    for rate in (60,48):
        shoot(rate)
