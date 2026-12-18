"""Single lateral tracking shot. BG, hand-drawn character exposures and rain use separate clocks."""
from pathlib import Path as P
import subprocess as sp
import json

# At 1.18 & 1.46 s the recorded steps are ~7 frames apart. Put the recovery between them.
poses=[1,2,2,3,3,4,4,5,6,6,7,7,8,8,9]
# Camera catches up then overtakes. Two compressions after footfalls. Top of hair clipped on cels 4–7.
x=[-470,-442,-417,-395,-378,-365,-355,-346,-337,-324,-309,-292,-275,-260,-248]
y=[-42,-54,-50,-38,-22,-8,-7,-20,-42,-58,-58,-45,-24,-9,-6]

def curve(vals):
    return '+'.join(f'{v}*eq(n,{i+1})' for i,v in enumerate(vals))

def render():
    spec = f"""[0:v]format=rgb24,crop=960:540:'18+64*n':90,avgblur=sizeX=14:sizeY=1,
    gblur=sigma=2.3,eq=brightness=-0.045:saturation=0.93,scale=1632:918,setsar=1[bg];
    [1:v]format=rgba,colorkey=0x17ec5b:0.21:0.26,despill=type=green:mix=0.62:expand=0.11,
    scale=1760:990:flags=lanczos,setsar=1[fg];
    [bg][fg]overlay=x='{curve(x)}':y='{curve(y)}':eval=frame:shortest=1:format=rgb,format=rgb24[v]"""
    with sp.Popen(['ffmpeg','-v','error','-y','-filter_complex_threads','3',
                   '-framerate','24','-loop','1','-i','art/station.png',
                   '-f','image2pipe','-framerate','24','-c:v','png','-i','-',
                   '-filter_complex',spec.replace('\n',''),'-map','[v]','-frames:v','15',
                   'tracking/%03d.png'],stdin=sp.PIPE) as proc:
        for p in poses:
            proc.stdin.write(P(f'retakes/sprint-{p:03}.png').read_bytes())
        proc.stdin.close()
        assert proc.wait()==0
    assert len(list(P('tracking').glob('*.png')))==15
    P('qa/tracking.json').write_text(json.dumps(dict(poses=poses,x=x,y=y)))

if __name__=='__main__':
    P('tracking').mkdir(exist_ok=True)
    render()
