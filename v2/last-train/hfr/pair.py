"""A/B viewing copy only. R1 frames are held on the common 60 Hz clock."""
import subprocess as sp
from pathlib import Path as P

def pair(revision=2):
    candidate='r3-60' if revision==3 else 'hfr60'
    outfile='R3-24-60.mp4' if revision==3 else 'AB-24-60.mp4'
    font='C:/Windows/Fonts/arial.ttf'
    if not P(font).is_file():
        raise FileNotFoundError(font)
    font=font.replace(':',r'\:')
    graph=("[0:v]fps=fps=60:round=up,scale=960:540:flags=lanczos,setsar=1[a];"
           "[1:v]scale=960:540:flags=lanczos,setsar=1[b];"
           "[a][b]hstack=inputs=2:shortest=1,pad=1920:600:0:60:color=0x10151c,"
           f"drawtext=fontfile='{font}':text='R1    /    24 FPS':fontsize=26:x=30:y=17:fontcolor=0xced5dc,"
           f"drawtext=fontfile='{font}':text='R{revision}    /    60 FPS':fontsize=26:x=990:y=17:fontcolor=0xffd28a[v]")
    sp.run(['ffmpeg','-v','error','-y','-filter_complex_threads','3','-i','new/master.mp4',
            '-i',candidate+'/master.mp4','-filter_complex',graph,'-map','[v]','-map','1:a:0',
            '-c:v','libx264','-threads','4','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',
            '-movflags','+faststart','-c:a','copy',outfile],check=True)

if __name__=='__main__':
    import sys
    pair(3 if '--r3' in sys.argv else 2)
