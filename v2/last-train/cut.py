"""8 s / 24 fps. Use the existing R4 ambient pass and actual source drawings, before delivery encoding."""
from pathlib import Path as P
import subprocess as sp
import json
from restore import sha

old=P('../production-check')
lines=(old/'reel4/exposures.txt').read_text().splitlines()
original=[(l.split()[1],int(l.split()[2])) for l in lines]
def series(name, ids):
    return [(name,n) for n in ids]
cut=series('train',[1,2,3,5,6,7,9,11,13,16,19,22,25,27,29,31,33,35,37,39,41,43,47,49])
cut+=series('tracking',range(1,16))
cut+=series('stride',[1,4,7,13,16,19,19,25,31,34,37,40,43,46,49])
cut+=series('platform',[19,21,23,25,27,29])+original[60:80]
cut+=original[80:118]
cut+=series('departure',[1,2,3,4,5,6,7,9,11,13,15,17,19,21,23,25,27,29,31])
cut+=series('echo',[1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,23,25,26,27,29,30,31,32,33,34,35,36,37,37])
cut+=series('turn',[2,4,6,8,10,12,14,15,16,17,18,19,21,22,23,24,25,25,25,25])
assert len(cut)==len(original)==192

def frame(shot,n):
    if shot=='tracking':
        f=P(f'tracking/{n:03}.png')
        return f,f
    key=f'{shot}-{n:03}.png'
    if (P('base')/key).exists():
        return P('clean')/key,P('base')/key
    if (P('beats')/key).exists():
        return P('contacts')/key,P('beats')/key
    return P('retakes')/key,P('takes')/key

def reel(name,paths):
    with sp.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','24','-c:v','png','-i','-',
                   '-vf','scale=1632:918:flags=lanczos,format=gbrp,setsar=1','-c:v','ffv1',
                   '-threads','4',name],stdin=sp.PIPE) as proc:
        for p in paths:
            proc.stdin.write(p.read_bytes())
        proc.stdin.close()
        assert proc.wait()==0

def compose():
    frames=[frame(*item) for item in cut]
    # Never switch input dimensions within an image2pipe stream.
    for i in range(24,39):
        frames[i]=(frames[i][0],P('base/train-001.png'))
    reel('qa/restored.mkv',[a for a,b in frames])
    reel('qa/original.mkv',[b for a,b in frames])
    rain=old/'anim/rain3.mkv'
    # Preserve original fine rain, fabric and grain under the new contours. The tracking plate already has its own grade.
    filters="""[0:v]settb=1/24,setpts=N,format=gbrp[hi];
    [1:v]settb=1/24,setpts=N,format=gbrp[lo];
    [hi][lo]blend=all_mode=normal:all_opacity=0.76:enable='not(between(n,24,38))'[art];
    [2:v]settb=1/24,setpts=N,split=3[before][middle][after];
    [before]trim=end_frame=24,setpts=PTS-STARTPTS[a];
    [middle]trim=start_frame=30:end_frame=45,setpts=PTS-STARTPTS,
    scroll=h=0.025,scale=1440:810,shear=shx=0.62:fillcolor=black,crop=960:540,format=gbrp,
    lutrgb=r=val*1.62:g=val*1.72:b=val*1.85[b];
    [after]trim=start_frame=39,setpts=PTS-STARTPTS[c];
    [a][b][c]concat=n=3:v=1:a=0,scale=1632:918:flags=bicubic,setsar=1,format=gbrp,
    lutrgb=r=val*1.55:g=val*1.58:b=val*1.65,settb=1/24,setpts=N[r];
    [art][r]blend=all_mode=screen,format=yuv420p[out]"""
    sp.run(['ffmpeg','-v','error','-y','-filter_complex_threads','4','-i','qa/restored.mkv',
            '-i','qa/original.mkv','-i',rain,'-filter_complex',filters.replace('\n',''),
            '-map','[out]','-c:v','libx264','-preset','veryfast','-crf','13','-threads','4',
            '-r','24','-fps_mode','cfr','-movflags','+faststart','qa/picture.mp4'],check=True)
    manifest=[f'{i} {s} {n} {sha(a)} {sha(b) if s!="tracking" else "-"}' for i,((s,n),(a,b)) in enumerate(zip(cut,frames))]
    P('qa/exposures.txt').write_text('\n'.join(manifest)+'\n')
    P('qa/inputs.json').write_text(json.dumps({'rain':sha(rain),'R4':sha(old/'reel4/master.mp4'),
        'picture':sha('qa/picture.mp4'),'exposures':sha('qa/exposures.txt')},indent=2))
if __name__=='__main__':
    compose()
