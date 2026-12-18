"""Compare two actual decoded masters. Run from runs/last-train."""
from pathlib import Path as P
import cv2, numpy as np
import subprocess as sp
import json
from restore import sha

a='../production-check/reel4/master.mp4'
b='new/master.mp4'

def tip(file):
    # The leftmost skin pixel of the main component inside the profile ROI, after noise rejection.
    cap=cv2.VideoCapture(file)
    cap.set(cv2.CAP_PROP_POS_FRAMES,168)
    coords=[]
    for n in range(168,192):
        ok,im=cap.read()
        assert ok
        v=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA)
        m=cv2.inRange(cv2.cvtColor(v,cv2.COLOR_BGR2HSV),(0,69,74),(23,238,245))
        m[:132]=0
        m[:,490:]=0
        m[:,:235]=0
        m[360:]=0
        m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
        _,lab,stat,_=cv2.connectedComponentsWithStats(m)
        idx=np.argmax(stat[1:,4])+1
        x=int(stat[idx,0])
        y=np.where(lab[:,x:x+3]==idx)[0]
        coords.append([x,int(y.mean())])
    cap.release()
    steps=np.linalg.norm(np.diff(coords,axis=0),axis=1)
    return dict(sha256=sha(file),first=168,xy=coords,peak=round(float(steps.max()),2),
                transition=int(168+steps.argmax()))

def ff(filters,tail):
    sp.run(['ffmpeg','-loglevel','error','-y','-filter_complex_threads','4','-i',a,'-i',b,
            '-filter_complex',filters,'-map','[out]']+tail,check=True)

def decoded_audio(file):
    return sp.check_output(['ffmpeg','-v','error','-i',file,'-map','0:a','-f','s16le','-'])

if __name__=='__main__':
    out=dict(R4=tip(a),test=tip(b),same_decoded_pcm=decoded_audio(a)==decoded_audio(b))
    print(out['R4']['peak'],out['test']['peak'],out['same_decoded_pcm'])
    P('qa/profile.json').write_text(json.dumps(out,indent=2))
    ff("[0:v]setsar=1[l];[1:v]scale=960:540:flags=lanczos,setsar=1[r];[l][r]hstack,pad=1920:596:0:56:0x12131a,"
       "drawtext=font=Arial:text='A    /    R4':fontsize=24:x=26:y=15:fontcolor=white,"
       "drawtext=font=Arial:text='B    /    NEW CUT':fontsize=24:x=986:y=15:fontcolor=0x93e5df[out]",
       ['-map','1:a','-c:v','libx264','-crf','13','-threads','4','-preset','veryfast',
        '-pix_fmt','yuv420p','-movflags','+faststart','-c:a','copy','AB.mp4'])
    for name,frames,crop in [('detail',[75,94,146],'crop=556:264:634:112'),
                             ('lift',[171,174,175,176,177,178,179,182,187],'scale=480:270,crop=320:206:86:14')]:
        ids='+'.join(f'eq(n,{i})' for i in frames)
        ff(f"[0:v]select='{ids}',scale=1632:918:flags=lanczos,setsar=1,{crop}[l];"
           f"[1:v]select='{ids}',setsar=1,{crop}[r];[l][r]hstack,tile=1x{len(frames)}[out]",
           ['-frames:v','1',f'qa/{name}-master.png'])
