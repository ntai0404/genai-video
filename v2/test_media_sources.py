"""Negative controls for a prepared media_check.py job. Only reads the input job."""
from pathlib import Path
import os
import sys
import tempfile
from contracts import read, sha, need
import grounding as g


def reject(label, reason, fn):
    try:
        fn()
    except ValueError as exc:
        need(reason in str(exc),str(exc))
        print(label, 'REJECTED', str(exc))
        return
    raise AssertionError(label+' accepted')


def run(folder, tts):
    os.chdir(folder)
    before = sha('master.mp4')
    settings = read('settings.json')
    image, date, water, voice, _ = settings['grounding']
    reject('wrong footage', 'differs at frame', lambda:
           g.visual('master.mp4','water.webm',dict(water,offset=215),'25'))
    reject('wrong date in master', 'differs at frame', lambda:
           g.visual('master.mp4','date.txt',dict(date,caption='December 7, 1973'),'25'))
    reject('wrong date in source', 'missing source excerpt', lambda:
           g.visual('master.mp4','date.txt',dict(date,excerpt='December 7, 1973'),'25'))
    reject('moved photo', 'differs at frame', lambda:
           g.visual('master.mp4','earth.jpg',dict(image,box=[300,48,320,320]),'25'))
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        import subprocess as sp
        test = Path(tmp)/'swap.mp4'
        sp.run(['ffmpeg','-v','error','-i','master.mp4','-i',str(tts),'-filter_complex',
                '[1:a]adelay=1000:all=1,apad[swap]','-map','0:v:0','-map','[swap]',
                '-c:v','copy','-c:a','aac','-t','4',str(test)],check=True)
        reject('synthesized replacement','recording mismatch',lambda:
               g.audio(test,'voice.wav',voice,settings['cues'][0]))
    need(sha('master.mp4')==before,'mutated original')


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(), Path(__file__).resolve().parent/'jobs/moon/revisions/r2/variants/main/story.wav')
