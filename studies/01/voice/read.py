"""Render local speech. Model files and Python wheel stay in runs/vo."""
import json, sys, hashlib
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

here = Path(__file__).resolve().parent
cache = here.parents[2] / "runs/vo"
sys.path.insert(0, str(cache / "libs"))
from piper_tts import PiperVoice

texts = {
    "a1": "Bố ơi, con đã đỗ rồi.",
    "a2": "Giá mà bố còn ở đây.",
    "a3": "Con sẽ đi tiếp.",
    "b1": "Bốn giờ sáng, cảng cá vẫn còn ngủ.",
    "b2": "Chỉ có những đôi tay đã thức.",
    "b3": "Và ngày mới bắt đầu.",
    "c1": "Cà phê đắng quá à?",
    "c2": "Thử một nhúm muối thật nhỏ.",
    "c3": "Khuấy đều rồi nếm lại.",
}

def generate(model, dest):
    base = cache / ("vi_VN-" + model + ".onnx")
    if model == "vais1000-medium":
        for path, expected in [(base, "0567643f67b8329a46b3f0b549befc58e1e7e21ef558677768068d23a41d8471"),
                               (Path(str(base)+".json"), "19240ab1eb13e5eb9c7dd00f9d1de5db08ff88d591c5008cbd24f1a25f51e13a")]:
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Unexpected model hash for {path}")
    voice = PiperVoice.load(str(base))
    dest.mkdir(parents=True, exist_ok=True)
    stats = {}
    for key, text in texts.items():
        chunks = list(voice.synthesize(text))
        x = np.concatenate([c.audio_float_array for c in chunks])
        rate = chunks[0].sample_rate
        if not np.all(np.isfinite(x)) or abs(x).max() < .01:
            raise ValueError(key)
        nz = np.flatnonzero(abs(x) > .004 * abs(x).max())
        x = x[max(0, nz[0] - rate//25):nz[-1]+rate//10]
        x = resample_poly(x, 48000, rate)
        if not .3 < len(x)/48000 < 3.8:
            raise ValueError((key,len(x)/48000))
        pcm = (x * (25000 / abs(x).max())).astype('int16')
        path = dest / (key + ".wav")
        wavfile.write(path, 48000, pcm)
        stats[key] = dict(text=text, samples=len(x), duration=len(x)/48000,
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        print(key, len(x)/48000, flush=True)
    (dest / 'voice.json').write_text(json.dumps(dict(model=model,lines=stats),
        indent=2,ensure_ascii=False), encoding='utf8')

if __name__ == "__main__":
    generate("vais1000-medium", cache / "regenerated")
