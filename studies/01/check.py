"""Acceptance fixtures only. Run from 01 or 02 after encoding."""
import json,sys,hashlib,subprocess as sp
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate
A=Path.cwd().name=='01'
movie='anime.mp4' if A else 'harbor.mp4'
def need(cond,msg):
 if not cond:raise ValueError(msg)
def ff(*args):
 return sp.check_output(['ffmpeg','-v','error','-xerror','-i',movie,*args])
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
info=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_entries','stream=width,height,codec_name,channels,sample_rate,avg_frame_rate,nb_frames,duration:format=duration,size',movie]))
v,a=info['streams']
need((v['width'],v['height'],v['avg_frame_rate'],a['channels'],a['sample_rate'])==(1280,720,'24/1',2,'48000'),'format')
frames=np.frombuffer(ff('-vf','scale=160:90','-f','rawvideo','-pix_fmt','gray','-'),dtype='uint8').reshape(-1,90,160)
need(len(frames)==(480 if A else 432),'frame count')
decoded=np.frombuffer(ff('-vn','-ac','1','-ar','48000','-f','f32le','-'),dtype='float32')
need(abs(len(decoded)-len(frames)*2000)<2000,'duration')
rate,x=wavfile.read('voice.wav');x=x.astype(float)/32768
z=json.loads(Path('timeline.json').read_text(encoding='utf8'))
def lag(cue,sig):
 a=round(cue['start']*rate);b=round(cue['end']*rate);radius=rate//4
 ref=x[a:b]
 s=sig[a-radius:b+radius]
 cc=correlate(s,ref,'valid')
 i=int(np.argmax(cc))
 confidence=cc[i]/max(1e-12,np.linalg.norm(ref)*np.linalg.norm(s[i:i+len(ref)]))
 return [i-radius,round(float(confidence),4)]
def synced(measure):
 return all(abs(t)<=1000 and r>.40 for t,r in measure)
def picture(frame,blackAllowed=False):return bool(blackAllowed or frame.max()>12)
def tone(w,required=True):return bool(not required or np.max(abs(w))>.001)
def timing(doc):return bool(doc and len(doc.get('cues',[]))==3)
def validAsset(h):return h==sha('../01/voice/'+('a' if A else 'b')+'1.wav')
def inside(box,h):return box[1]>=0 and box[3]<h
lags=[lag(q,decoded) for q in z['cues']]
need(synced(lags) and tone(decoded) and timing(z) and validAsset(z['cues'][0]['hash']),'audio or asset')
need(all(picture(f) for f in frames[12:-24]),'unexpected black')
observed={}
for by in [-7200,-4000,4000,7200]:
 # Move the isolated spoken stem only. Preserve the original background.
 bad=decoded.copy();bad[:len(x)]+=1.37*(np.roll(x,by)-x)
 readings=[lag(q,bad) for q in z['cues']]
 need(not synced(readings) and all(abs(dt-by)<50 for dt,r in readings),'shift missed')
 observed[str(by)]=readings
badEncoder=sp.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=16x16:d=1','-c:v','missing_encoder_fixture','-f','null','-'],capture_output=True)
cases={'unexpectedBlack':not picture(np.zeros_like(frames[50])),'deliberateBlack':picture(np.zeros_like(frames[50]),True),'staticAllowed':all(picture(f) for f in [frames[50]]*6),'silentWav':not tone(np.zeros_like(x)),'intentionalMute':tone(np.zeros_like(x),False),'wrongHash':not validAsset('0'*64),'missingTiming':not timing(None),'encoder':badEncoder.returncode!=0 and b'missing_encoder_fixture' in badEncoder.stderr}
if A:
 e=json.loads(Path('edit.json').read_text());jaw=np.array(z['jaw']);k=np.arange(len(jaw))/24
 quiet=(k>e['pause'])&(k+1/24<e['pause']+.30)
 def closed(j):return bool(quiet.sum()>=5 and np.max(j[quiet])==0)
 def aligned(end):return abs(end-e['newEnd']-.80)<.001
 need(closed(jaw) and aligned(z['cues'][0]['subtitleEnd']),'pause/subtitle')
 cases.update(staleSubtitle=not aligned(e['oldEnd']+.8),falseMouth=not closed(np.where(quiet,1.,jaw)),earCrop=not inside([300,-7,415,128],720) and inside([300,12,415,147],720))
 info['closedFrames']=np.where(quiet)[0].tolist()
 # Test a known red silhouette from the previous film, not a universal detector.
 pic=sp.check_output(['ffmpeg','-v','error','-ss','23.5','-i','../../integrated/lantern/Nho-gio-ve-troi.mp4','-frames:v','1','-vf','scale=640:360','-f','rawvideo','-pix_fmt','rgb24','-'])
 r,g,b=np.frombuffer(pic,'uint8').reshape(360,640,3).transpose(2,0,1)
 mask=(r>190)&(g<135)&(b<105)
 edge=int(np.where(mask)[0].min())
 cases['redEarAtCrop']=bool(not mask[:4].any() and mask[edge:][0].any())
 info['redTopRow']=edge
need(all(cases.values()),'negative control')
info.update(sha256=sha(movie),inputs={p:sha(p) for p in ['sheet.png','voice.wav','mix.wav','timeline.json']},lag_samples_confidence=lags,shiftedStem_samples_confidence=observed,cases=cases)
Path('checks.json').write_text(json.dumps(info,indent=2))
print(movie,info['sha256'],lags,cases)
