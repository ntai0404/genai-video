"""Expose the same VAIS inference's duration tensor in memory. Do not change model files."""
from pathlib import Path
import hashlib, json
import numpy as np
import onnx, onnxruntime as ort
from scipy.io import wavfile
from scipy.signal import resample_poly
from piper_tts import PiperVoice
from piper_tts.voice import SynthesisConfig
voice=Path('../../runs/vo/vi_VN-vais1000-medium.onnx')
base=Path('../../runs/frontier/reading')
base.mkdir(exist_ok=True)
for p,h in [(voice,'0567643f67b8329a46b3f0b549befc58e1e7e21ef558677768068d23a41d8471'),(Path(str(voice)+'.json'),'19240ab1eb13e5eb9c7dd00f9d1de5db08ff88d591c5008cbd24f1a25f51e13a')]:
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
ort.set_seed(148)
v=PiperVoice.load(str(voice))
m=onnx.load(voice)
dur=next(o for n in m.graph.node if n.op_type=='Ceil' for o in n.output if o=='/Ceil_output_0')
assert any(n.op_type=='CumSum' and n.name=='/CumSum' for n in m.graph.node)
m.graph.output.append(onnx.helper.make_tensor_value_info(dur,onnx.TensorProto.FLOAT,[1,1,None]))
v.session=ort.InferenceSession(m.SerializeToString(),providers=['CPUExecutionProvider'])
data=[]
for j,line in enumerate(['Mình vừa bắt được một đốm nắng.','Mai mình sẽ mang mùa hè về cho bạn.']):
    chunk,=v.synthesize(line,SynthesisConfig(length_scale=1.38),include_alignments=True)
    a=chunk.audio_float_array
    rate=chunk.sample_rate
    cur=0; items=[]
    for part in chunk.phoneme_alignments:
        start=cur
        cur+=int(part.num_samples)
        items.append([part.phoneme,start,cur])
    print(line,rate,len(a),cur,[(p,round(s/rate,3),round((e-s)/rate,3)) for p,s,e in items if e>s])
    assert cur==len(a) and cur>0
    take=resample_poly(a,48000,rate)
    wavfile.write(base/f'take{j}.wav',48000,np.round(take*22000/max(abs(take))).astype('int16'))
    data.append(dict(text=line,originalRate=rate,originalSamples=cur,pcmSamples=len(take),phones=items))
(base/'phones.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
