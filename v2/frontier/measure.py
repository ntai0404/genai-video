"""Independent measurements from decoded masters. Run from studies/frontier."""
from pathlib import Path
from math import sqrt
import json,sys,subprocess as sp,hashlib
import numpy as np,cv2
from scipy.signal import butter,sosfilt,find_peaks,correlate
from scipy.spatial.distance import pdist
from contracts import sha
from pose import joints
base=Path('../../runs/frontier')
def read(folder,file):
    return json.loads((folder/file).read_text(encoding='utf8'))
def sample(folder):
    cap=cv2.VideoCapture(str(folder/'master.mp4'))
    while True:
        ok,f=cap.read()
        if not ok:break
        yield f
    cap.release()
def pcm(folder):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(folder/'master.mp4'),'-f','f32le','-']),np.float32)
def savegrid(folder,tag,tiles,n):
    a=np.vstack([np.hstack(tiles[k:k+n]) for k in range(0,len(tiles),n)])
    cv2.imwrite(str(folder.parent/(tag+'.jpg')),a)
def drop(folder):
    # Recover real-world height using pinhole projection, not the animation samples.
    Y=[];xrange=[];poles=[];tiles=[]
    for i,f in enumerate(sample(folder)):
        b,g,r=cv2.split(f)
        color=(r>122)&(g.astype(float)<.62*r)&(b.astype(float)<.55*r)
        ys,xs=np.where(color)
        assert len(xs)>1800
        y=(max(ys)+min(ys))/2
        Y.append(1.08-.78*np.clip((i/30-1)/4,0,1)+(360-y)*(4.85-2.12*i/180)/(720*1.62)-.225)
        xrange.append((min(xs)+max(xs))/2)
        if i in [0,90,179]:
            # Highlight on the nearest brass screen at the top edge.
            poles.append([i,int(np.argmax(g[12,:640]))])
        if i in range(26,32):
            tiles.append(cv2.resize(f[290:690,440:840],(216,216)))
    savegrid(folder,'contacts',tiles,3)
    assert len(Y)==180
    expected=[]
    for k in range(14):
        expected.append((.35+sqrt(2*1.8/9.81)*(1+2*sum(.78**j for j in range(1,k+1))))*30)
    y=np.array(Y)
    hits=find_peaks(-y,prominence=.018,distance=4)[0]
    # Early peaks are individually measurable. Spacing/resolution collapses in the tail.
    apex=[round(max(Y[i:j]),4) for i,j in zip(hits,hits[1:])]
    audio=abs(sosfilt(butter(4,4500,btype='high',fs=48000,output='sos'),pcm(folder)))
    ticks=np.sqrt(np.mean(audio[:288000].reshape(-1,48)**2,axis=1))
    raw=find_peaks(ticks,distance=35,height=.001)[0]
    # An audible room echo follows each impact at 77 ms. Reject only attenuated copies,
    # never the next full-strength transient even if its spacing is similar.
    click=np.array([i for i in raw if not any(74<=i-j<=80 and ticks[i]<.22*ticks[j] for j in raw)])*.03
    def error(arr,count):
        return np.max(np.abs(arr[:count]-np.array(expected[:count]))) if len(arr)>=count else 1e5
    err=error(hits,6);snd=error(click,6)
    tail=error(click,14); visible=error(hits,len(hits))
    passed=err<=2 and snd<=2 and len(apex)>=5 and np.all(np.diff(apex[:5])<0)
    return dict(firstSixWithinTwoFrames=bool(passed),expected=np.round(expected,2).tolist(),visibleContacts=hits.tolist(),
                audioEvents=np.round(click,2).tolist(),audioRawMs=raw.tolist(),allAudioFrameError=round(tail,3),visibleFrameError=round(visible,3),reboundMetres=apex,screenXMinMax=[min(xrange),max(xrange)],
                firstSixMaxFrameError=round(err,3),firstSixAudioMaxFrameError=round(snd,3),
                fiveFrameAudioSlipCaught=bool(error(click+5,6)>2),screenHighlight=poles)
def dance(folder):
    P,tree=joints(folder/'05_11.bvh')
    span=max(P['HeadTip'][:,1])-min(P['RightToeBaseTip'][:,1])
    bone=max(float(np.ptp(np.linalg.norm(P[n]-P[p],axis=1))) for n,p in tree.items() if p)
    # Track rest vs first motion and inspect support intervals without assuming fixed feet in a turn.
    rnd=lambda v:round(float(v),5)
    dist=np.linalg.norm(np.diff(P['RightHand'],axis=0),axis=1)
    drift={}
    for side,a,b in [('Right',29,39),('Left',99,140),('Right',104,140)]:
        pos=P[side+'ToeBase'][1::4][a:b+1]
        drift[side+str(a)+'-'+str(b)]=dict(maxHorizontalDistanceBVH=rnd(max(pdist(pos[:,[0,2]]))),
            percentOfHeight=rnd(100*max(pdist(pos[:,[0,2]]))/span))
    error=[];tiles=[];ids=[0,1,2,46,49,52,55,58,61,64,67,70]
    for i,f in enumerate(sample(folder)):
        if i in ids:tiles.append(cv2.resize(f[45:645,340:940],(205,205)))
        b,g,r=cv2.split(f[:400])
        mask=(r>180)&(g>96)&(b.astype(float)<.75*g)
        x,y,z=P['Head'][4*i+1]
        # Only compare horizontal position. Floor correction translates vertically.
        u=640+(.898*x+.44*(z-18))*1510/(101+.44*x-.898*(z-18))
        ys,xs=np.where(mask)
        near=xs[abs(xs-u)<47]
        if len(near)>270:error.append(abs(np.median(near)-u))
    savegrid(folder,'turn',tiles,4)
    return dict(maxBoneLengthVariation=bone,rightHandRestJump=rnd(dist[0]),firstRealStep=rnd(dist[1]),
                plantedDrift=drift,headFrames=len(error),medianHeadErrorPx=rnd(np.median(error)),p95HeadErrorPx=rnd(np.percentile(error,95)))
def lips(folder):
    # Visual classifications are inferred from decoded ink bounds, without scene.py.
    # Reference events come from /Ceil, cross-correlating each original take to the AAC.
    from scipy.io import wavfile
    m=pcm(folder);lines=read(folder,'phones.json');ref=[];starts=[]
    for i,line in enumerate(lines):
        rate,take=wavfile.read(folder/f'take{i}.wav')
        offset=int(np.argmax(correlate(m,take.astype(float),method='fft')))-len(take)+1
        starts.append(offset)
        for phoneme,a,b in line['phones']:
            if phoneme in ('m','b','a','i','u','ɔ','ɛ','o','e'):
                ref.append((int((offset/rate+(a+b)*.5/line['originalRate'])*60),phoneme))
    dims=[];frames=[]
    for i,f in enumerate(sample(folder)):
        cut=f[481:553,642:800]
        b,g,r=[a.astype(float) for a in cv2.split(cut)]
        y,x=np.where((g<119)&(r>1.35*g)&(b<156))
        w=np.ptp(x)+1 if len(x) else 0
        # A curved closed lip has a tall bounding box. Count central ink + teeth + tongue per column.
        contrast=((g<185)&(r>1.21*g)&(b<167))|((b>205)&(g>236)&(r>235))
        h=np.median(contrast[:67,68:90].sum(axis=0))
        dims.append((int(w),int(h)))
        frames.append(cut)
    def guess(w,h):
        if h<=9:return 'closed'
        if w<74 and h>=23:return 'round'
        if w>=115 and h<=30:return 'spread'
        if h>=35:return 'open'
        return 'other'
    labels=[guess(*d) for d in dims]
    def classify(seq):
        events=[]
        for f,ph in ref:
            target='closed' if ph in 'mb' else 'open' if ph=='a' else 'spread' if ph in 'iɛe' else 'round'
            candidates=[k for k in range(f-2,f+3) if seq[k]==target]
            k=min(candidates,key=lambda k:abs(f-k)) if candidates else f
            events.append([f,ph,target,seq[f],k-f if candidates else None,*dims[f]])
        return events
    ev=classify(labels)
    wrong=classify(['rest']*5+labels[:-5])
    swap=classify([{'open':'closed','closed':'open','round':'spread','spread':'round'}.get(x,x) for x in labels])
    misses=lambda row:sum(e[4]==None for e in row)
    tiles=[]
    for f,ph in ref:
        im=frames[f].copy()
        cv2.putText(im,str(f),(2,16),cv2.FONT_HERSHEY_SIMPLEX,.4,(40,40,40),1,cv2.LINE_AA)
        tiles.append(im)
    while len(tiles)%5:tiles.append(np.zeros_like(tiles[0]))
    savegrid(folder,'visemes',tiles,5)
    return dict(takeStartSamples=starts,frames=len(frames),events=ev,misses=misses(ev),
                delayMisses=misses(wrong),swapMisses=misses(swap),
                silentGapsClosed=all(x=='closed' for x in labels[:29]+labels[124:163]+labels[299:]))
def anime(folder):
    import cel
    counts=[];mads=[];poses=[];tiles=[];raw=[]
    last=None
    for i,f in enumerate(sample(folder)):
        if 165<=i<=176:tiles.append(cv2.resize(f[248:632,675:1059],(202,202)))
        if 144<=i<264:
            raw.append(cv2.resize(f,(640,360),interpolation=cv2.INTER_AREA))
        # Fixed root and scale. No backdrop, glow or particles. Compare a face/arm crop without the trailing scarf.
        x=np.asarray(cel.frame(i,i/24,640,360,solo=True))[17:352,163:501].copy()
        if last is not None:mads.append(int(np.count_nonzero(np.max(cv2.absdiff(x,last),axis=2)>16)))
        poses.append(hashlib.sha256(x).hexdigest())
        last=x
    for i in range(0,288,24):counts.append(len(set(poses[i:i+24])))
    savegrid(folder,'hand',tiles,4)
    # Same decoded frames. Left holds every sixth frame. Right preserves all original drawings.
    dest=base/'4-vs-24.mp4'
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-s','1280x360','-r','24','-pix_fmt','bgr24','-i','pipe:0',
        '-ss','6','-i',str(folder/'master.mp4'),'-map','0:v','-map','1:a','-t','5','-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-c:a','aac',str(dest)]
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for j,x in enumerate(raw):
            both=np.hstack([raw[j-j%6],x])
            for i,text in enumerate(['4 POSES / S','24 POSES / S']):
                x0=640*i
                cv2.rectangle(both,(x0+10,10),(x0+165,41),(46,22,18),-1)
                cv2.putText(both,text,(x0+20,32),cv2.FONT_HERSHEY_SIMPLEX,.54,(235,238,255),1,cv2.LINE_AA)
            enc.stdin.write(both.tobytes())
        enc.stdin.close()
        if enc.wait():raise ValueError('compare encoding')
    return dict(distinctDrawings=len(set(poses)),perSecond=counts,changedPixelsMin=int(min(mads)),
                medianChangedPixels=int(np.median(mads)),maxChangedPixels=int(max(mads)),abSHA256=sha(dest))
if __name__=='__main__':
    for name in sys.argv[1:]:
        folder=base/name
        data={'D':drop,'M':dance,'L':lips,'A':anime}[name[0]](folder)
        report=dict(job=name,master=sha(folder/'master.mp4'),measurements=data)
        (base/(name+'-measured.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        print(name,data)
