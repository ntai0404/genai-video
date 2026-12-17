"""Blue-hour montage, 18 s @ 24 fps. Five cuts, water is real film."""
import subprocess as sp,sys
from pathlib import Path
sp.run([sys.executable,'../01/score.py'],check=True)
# 4 / 3.5 / 2.5 / 3 / 5 seconds. Plates stay rigid. Focus resolves on each plate.
g=['[0:v]split=4[a][b][c][d]']
for i,(frames,x,y) in enumerate([(96,5,2),(84,841,2),(72,5,474),(120,841,474)]):
    v='abcd'[i]
    shift=',pad=1280:788:0:68,crop=1280:720:0:0' if i==3 else ''
    g.append(f'[{v}]crop=824:462:{x}:{y},scale=1280:720:flags=lanczos,setsar=1{shift},fps=24,trim=end_frame={frames},setpts=PTS-STARTPTS,split=2[s{i}][r{i}]')
    g.append(f'[r{i}]gblur=sigma=8[soft{i}]')
    g.append(f"[s{i}][soft{i}]blend=all_expr='A*(1-clip(1-T*2.4,0,1))+B*clip(1-T*2.4,0,1)':enable='lt(t,0.44)'[p{i}]")
g.append('[1:v]setsar=1,fps=24,trim=end_frame=60,setpts=PTS-STARTPTS,eq=contrast=1.05:brightness=0.02,colorbalance=bs=.22:gm=.13:bm=.15,format=yuv420p[w]')
g.append('[p0][p1][w][p2][p3]concat=n=5:v=1:a=0,noise=alls=3:allf=t+u,drawbox=y=0:w=iw:h=86:color=black:t=fill,drawbox=y=634:w=iw:h=86:color=black:t=fill,fade=in:d=0.6,fade=out:st=17.15:d=0.85[v]')

import json
titles=json.loads(Path('timeline.json').read_text(encoding='utf8'))['cues']
def stamp(t):
 h,ms=divmod(round(t*1000),1000)
 return f'00:00:{h:02},{ms:03}'
srt=''.join(f"{i+1}\\n{stamp(q['start'])} --> {stamp(q['subtitleEnd'])}\\n{q['text']}\\n\\n" for i,q in enumerate(titles))
Path('harbor.srt').write_text(srt.replace('\\n','\n').rstrip()+chr(10),encoding='utf8')
g.append("[v]subtitles=harbor.srt:force_style='Fontname=Segoe UI,Fontsize=14,MarginV=14,Outline=0,Shadow=0',drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':text='BỐN GIỜ SÁNG':fontsize=38:fontcolor=white:x=(w-tw)/2:y=657:alpha='clip((t-16.25)*4,0,1)*clip((17.75-t)*3,0,1)'[out]")
sp.run(['ffmpeg','-y','-v','error','-filter_complex_threads','3','-loop','1','-framerate','24','-i','sheet.png','-i','water.mp4','-i','mix.wav','-filter_complex',';'.join(g),'-map','[out]','-map','2:a','-t','18','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-preset','veryfast','-c:a','aac','-b:a','192k','-movflags','+faststart','harbor.mp4'],check=True)
