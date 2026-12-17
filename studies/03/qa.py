import subprocess as sp,os,json,hashlib
import numpy as np
from scipy.signal import correlate
from scipy.io.wavfile import read
from pathlib import Path
os.chdir(Path(__file__).parent)
data={}
for file in ['wide.mp4','social.mp4']:
    v=file.startswith('s')
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,codec_name,nb_frames,avg_frame_rate,sample_rate,channels:format=duration,size','-of','json',file]))
    probe['sha256']=hashlib.sha256(Path(file).read_bytes()).hexdigest()
    s=probe['streams']
    if len(s)!=1+v or s[0]['nb_frames']!='384' or s[0]['avg_frame_rate']!='24/1':raise ValueError(s)
    sp.run(['ffmpeg','-v','error','-xerror','-i',file,'-f','null','-'],check=True)
    w,h=(180,320) if v else (320,180)
    thumb=sp.check_output(['ffmpeg','-v','error','-i',file,'-vf','scale=64:64','-pix_fmt','rgb24','-f','rawvideo','-'])
    frame=np.frombuffer(thumb,dtype='uint8').reshape(384,64,64,3)
    d=np.mean(abs(np.diff(frame.astype('int16'),axis=0)),axis=(1,2,3))
    cuts=sorted((np.argsort(d)[-3:]+1).tolist())
    if cuts!=[120,240,312]:raise ValueError(cuts)
    probe['cuts']=cuts
    sel='+'.join(f'eq(n,{k})' for k in [20,67,119,120,147,190,239,240,278,311,312,360])
    sp.run(['ffmpeg','-loglevel','error','-y','-i',file,'-vf',f"select='{sel}',scale={w}:{h},tile=4x3",'-frames:v','1','-q:v','2',file[:-4]+'.jpg'],check=True)
    data[file]=probe
p='social.mp4'
x=sp.check_output(['ffmpeg','-v','error','-i',p,'-vn','-ac','1','-ar','48000','-f','f32le','-'])
decoded=np.frombuffer(x,dtype='float32')
lag=[]
for j,t in enumerate([.55,5.45,10.45]):
    sr,z=read(f'../01/voice/c{j+1}.wav')
    if sr!=48000:raise ValueError(sr)
    a=round(t*sr)
    lag.append(int(correlate(decoded[a-12000:a+len(z)+12000],z.astype(float),'valid').argmax()-12000))
data['offset_samples']=lag
if max(map(abs,lag))>2000:raise ValueError(lag)
data['LUFS']=sp.run(['ffmpeg','-nostats','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True).stderr.decode(errors='replace').split('Summary:')[-1].split('[out')[0].strip()
Path('evidence.json').write_text(json.dumps(data,indent=2))
