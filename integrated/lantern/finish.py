from pathlib import Path
import json,os,hashlib,subprocess as sp
import numpy as np
from scipy.signal import correlate
from scipy.io import wavfile
os.chdir(Path(__file__).parent)
movie='Nho-gio-ve-troi.mp4'
qa=Path('qa')
qa.mkdir(exist_ok=True)
def ff(*args):
    return sp.check_output(['ffmpeg','-y','-v','error','-xerror',*args])
ff('-i','silent.mp4','-i','audio/mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart',movie)
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',movie]))
(qa/'probe.json').write_text(json.dumps(info,indent=2))
v,a=info['streams']
assert (v['width'],v['height'],v['avg_frame_rate'],v['nb_frames'],a['sample_rate'],a['channels'])==(1920,1080,'24/1','864','48000',2)
assert abs(float(v['duration'])-float(a['duration']))<.042
raw=ff('-i',movie,'-vf','scale=160:90,format=gray','-f','rawvideo','-')
frames=np.frombuffer(raw,dtype='uint8').reshape(864,90,160).astype('int16')
d=np.abs(np.diff(frames,axis=0)).mean((1,2))
ff('-i',movie,'-vn','-ac','1','-ar','16000','qa/listen.wav')
for i in range(3):
    ff('-ss',str(i*12),'-i',movie,'-t','12','-vn','-ac','1','-ar','16000',f'qa/a{i}.wav')
ff('-i',movie,'-vf',"select='eq(mod(n,24),12)',scale=320:180,tile=4x9",'-frames:v','1','-q:v','2','qa/film.jpg')
ff('-ss','18.25','-i',movie,'-vf','fps=5,scale=300:168,tile=3x4','-frames:v','1','qa/leap.jpg')
r=sp.run(['ffmpeg','-hide_banner','-nostats','-i',movie,'-af','ebur128=peak=true','-f','null','-'],stderr=sp.PIPE,check=True).stderr.decode(errors='replace').split('Summary:')[-1]
(qa/'loudness.txt').write_text(r)
ff('-i','audio/mix.wav','-ac','1','-ar','16000','qa/reference.wav')
ref=wavfile.read('qa/reference.wav')[1].astype(float)
decoded=wavfile.read('qa/listen.wav')[1].astype(float)
lags=[]
for line in json.loads(Path('audio/timing.json').read_text()):
    start=int(line['start']*16000)
    seg=ref[start:start+16000]
    corr=correlate(decoded[start-1600:start+17600],seg,mode='valid')
    lags.append(float((corr.argmax()-1600)/16))
metrics=dict(file=movie,sha256=hashlib.sha256(Path(movie).read_bytes()).hexdigest(),size=Path(movie).stat().st_size,duration=info['format']['duration'],decode_frames=len(frames),mean_abs_delta_per_shot=[],identical_adjacent=int(sum(d==0)),mix_lag_ms=lags)
cuts=[0,120,240,353,432,492,648,864]
for i,j in zip(cuts,cuts[1:]):
    metrics['mean_abs_delta_per_shot'].append(round(float(d[i:j-1].mean()),4))
(qa/'checks.json').write_text(json.dumps(metrics,indent=2))
print(metrics,r)
