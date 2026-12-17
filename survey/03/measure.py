from scipy.io import wavfile
from scipy.signal import correlate,resample_poly
import numpy as np
def mono(f):
    r,a=wavfile.read(f)
    a=a.astype(float)
    if a.ndim>1: a=a.mean(1)
    return resample_poly(a,16000,r)
a=mono('listen.wav')
print('offline fallback peak',abs(mono('fallback.wav')).max())
for f,expected in [('line1.wav',.25),('line2.wav',3.70)]:
    b=mono(f)
    t=np.argmax(correlate(a,b,'valid'))/16000
    print(f,'offset',t,'delta_ms',round((t-expected)*1000,3))
print('BGM gap 3.0 to 3.4 s, RMS dBFS',20*np.log10(np.mean(a[48000:54400]**2)**.5/32768))
