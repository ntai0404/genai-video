"""Equal clock and size. No rate conversion, interpolation or time stretching in A/B."""
from cinema import sp, root, digest, old, call
import sys
from pathlib import Path as P

def pair():
    assert digest('r3-60/master.mp4')==old
    graph=("[0:v]scale=960:540:flags=lanczos,setsar=1[a];"
           "[1:v]scale=960:540:flags=lanczos,setsar=1[b];"
           "[a][b]hstack=inputs=2:shortest=1,pad=1920:600:0:60:color=0x10151c,"
           r"drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='R3    /    60 FPS':fontsize=26:x=30:y=17:fontcolor=0xced5dc,"
           r"drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':text='R5    /    60 FPS':fontsize=26:x=990:y=17:fontcolor=0xffd28a[v]")
    sp.run(call(['-i','r3-60/master.mp4','-i','r5-acting/master.mp4','-filter_complex',graph,
                 '-map','[v]','-map','1:a:0','-c:v','libx264','-threads','4','-crf','14',
                 '-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','-c:a','copy',
                 'R3-R5-60.mp4']),check=True)

if __name__=='__main__':
    pair()
