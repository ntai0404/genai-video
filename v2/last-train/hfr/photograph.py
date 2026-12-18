"""Prepare a matched pair of internal picture tracks directly from the exposure sheets."""
from pathlib import Path as P
from timing import schedule,tracking,cuts
from hashlib import sha256
import subprocess as sp
import json, time, sys
from camera import shoot

root=P('hfr')
size=1632*918*3
def digest(p):
    return sha256(P(p).read_bytes()).hexdigest()

def files(item):
    name,i=item
    key=f'{name}-{i:03}.png'
    if name=='wave':
        return root/'clean-wave'/key,root/'wave/inks'/key
    if name=='stride':
        for src,hi in [('base','clean'),('beats','contacts')]:
            if (P(src)/key).exists():
                return P(hi,key),P(src,key)
        raise FileNotFoundError(key)
    return root/'hfr-clean'/key,root/'raw'/key

def mix(revision=2):
    target=root if revision==2 else root/'r3'
    target.mkdir(exist_ok=True)
    # One RGB pass over the union of both sheets. All source files here are the same size per input.
    keys=sorted({k for fps in [48,60] for k in schedule(fps,revision) if k[0]!='track'})
    inputs=[]
    for j in range(2):
        manifest=target/f'ink{j}.ffconcat'
        manifest.write_text('ffconcat version 1.0\n'+''.join(
            f"file '{'../' if revision==2 else '../../'}{files(k)[j].as_posix()}'\nduration 0.04\n" for k in keys),'ascii')
        inputs+=['-threads','3','-f','concat','-safe','0','-i',manifest]
    graph=('[0:v]settb=1/25,setpts=N,setsar=1,format=gbrp[ink];[1:v]settb=1/25,setpts=N,scale=1632:918:flags=lanczos,setsar=1,'
           'format=gbrp[paper];[ink][paper]blend=all_mode=normal:all_opacity=0.725,format=rgb24[v]')
    sp.run(['ffmpeg','-y','-v','error','-filter_complex_threads','4',*inputs,
            '-filter_complex',graph,'-map','[v]','-fps_mode','passthrough','-f','rawvideo',
            target/'drawings.rgb'],check=True)
    assert (target/'drawings.rgb').stat().st_size==size*len(keys)
    (target/'drawings.json').write_text(json.dumps(keys))
    print(len(keys),'restored drawings',flush=True)

def photograph(fps,revision=2):
    target=root if revision==2 else root/'r3'
    index={tuple(k):i for i,k in enumerate(json.loads((target/'drawings.json').read_text()))}
    take=root/f'track{fps}'
    sp.run(['ffmpeg','-v','error','-y','-i',take/'%03d.png','-pix_fmt','rgb24','-f','rawvideo',
            take/'run.rgb'],check=True)
    seq=schedule(fps,revision)
    poses=tracking(fps)
    fx=root/f'fx{fps}.mkv'
    assert (take/'run.rgb').stat().st_size==size*len(poses)
    assert int(sp.check_output(['ffprobe','-v','error','-count_packets','-select_streams','v:0',
          '-show_entries','stream=nb_read_packets','-of','csv=p=0',fx]))==len(seq)
    record=[]
    graph=(f'[0:v]settb=1/{fps},setpts=N,setsar=1,format=gbrp[d];'
           f'[1:v]scale=1632:918:flags=bicubic,setsar=1,format=gbrp,settb=1/{fps},setpts=N[r];'
           '[d][r]blend=all_mode=screen:shortest=1,format=yuv420p[v]')
    with sp.Popen(['ffmpeg','-v','error','-y','-filter_complex_threads','4','-f','rawvideo',
                   '-pix_fmt','rgb24','-s','1632x918','-framerate',str(fps),'-i','-','-i',fx,
                   '-filter_complex',graph,'-map','[v]','-c:v','libx264','-threads','4','-preset',
                   'veryfast','-crf','14','-r',str(fps),'-fps_mode','cfr','-movflags','+faststart',
                   target/f'picture{fps}.mp4'],stdin=sp.PIPE) as proc:
        with (target/'drawings.rgb').open('rb') as book,(take/'run.rgb').open('rb') as runner:
            for n,item in enumerate(seq):
                if item[0]=='track':
                    s,i,x,y=poses[item[1]-1]
                    record.append([n,s,i,x,y])
                    frame=runner.read(size)
                else:
                    book.seek(index[item]*size)
                    frame=book.read(size)
                    record.append([n,*item])
                assert len(frame)==size
                proc.stdin.write(frame)
        proc.stdin.close()
        assert proc.wait()==0
    data=dict(fps=fps,cuts=cuts(fps),exposures=record,fx=digest(fx),picture=digest(target/f'picture{fps}.mp4'))
    (target/f'sheet{fps}.json').write_text(json.dumps(data))
    print(fps,len(seq),data['picture'],flush=True)

if __name__=='__main__':
    start=time.perf_counter()
    revision=int(sys.argv[1]) if len(sys.argv)>1 else 2
    mix(revision)
    for rate in (60,48):
        if revision==2:
            shoot(rate)
        photograph(rate,revision)
        print(round(time.perf_counter()-start,1),'seconds',flush=True)
