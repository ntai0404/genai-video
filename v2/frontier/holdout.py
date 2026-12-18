"""Out-of-sample validation fixture. No production approval or release of this test strip."""
from pathlib import Path
import json,subprocess as sp,sys
from contracts import sha,need
from music import score
from measure import base,lips
import cel
for name,pin in [('measure.py','4c2d32a1d6e449b90bcdebf2cf9dcaaa7cbe0f2ced51cc0ddd4b64086bbd1780'),
                 ('cel.py','5782eedb64ae2844306c10c8b114574527212f08b5b1f60e91179c160c1c4689'),
                 ('phonemes.py','529134e190a2d20a3a8fe89933dc0b356f2cde558a5b66583c9e2502bded5a72')]:
    need(sha(name)==pin,name)
d=base/'held'
need(not d.exists(),'use an empty test directory')
# Pinned local source only. Change the two fixed sentences and isolate output.
source=Path('phonemes.py').read_text('utf8').replace('frontier/reading','frontier/held')
source=source.replace('Mình vừa bắt được một đốm nắng.','Bố mua bí đỏ cho mẹ.').replace('Mai mình sẽ mang mùa hè về cho bạn.','Bé Mai ôm mèo bên bờ biển.')
p=base/'new-sentences.py'
p.write_text(source,encoding='utf8')
sp.run([sys.executable,'-B',p],check=True,stdout=sp.DEVNULL)
cel.talk=True
cel.phones=json.loads((d/'phones.json').read_text('utf8'))
need(all(c['pcmSamples']<96000 for c in cel.phones),'line duration')
score('L',6,d)
cmd=['ffmpeg','-v','error','-f','rawvideo','-s','1280x720','-pix_fmt','rgb24','-r','60','-i','pipe:0','-i',str(d/'mix.wav'),
    '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','veryfast','-c:a','aac','-b:a','192k',str(d/'master.mp4')]
with sp.Popen(cmd,stdin=sp.PIPE) as enc:
    for f in range(360):enc.stdin.write(cel.frame(f,f/60,1280,720).tobytes())
    enc.stdin.close()
    need(enc.wait()==0,'fixture')
import measure
output=measure.savegrid
measure.savegrid=lambda folder,tag,tiles,n: output(folder,'holdout-grid',tiles,n)
result=lips(d)
(base/'holdout-grid.jpg').rename(d/'visemes.jpg')
result.update(master=sha(d/'master.mp4'),lines=[c['text'] for c in cel.phones],measure=sha('measure.py'),cel=sha('cel.py'))
(d/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding='utf8')
print(result)
