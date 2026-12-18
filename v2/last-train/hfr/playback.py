"""Repeat normal player runs without screenshot capture. Records player counters, not artistic approval."""
from pathlib import Path as P
from hashlib import sha256
from playwright.sync_api import sync_playwright
import json

def repeat(revision):
    prefix='r3-' if revision==3 else 'hfr'
    runs=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='chromium',headless=True,
            args=['--autoplay-policy=no-user-gesture-required','--allow-file-access-from-files'],
            ignore_default_args=['--mute-audio'])
        try:
            for fps in [60,48,48,60,60,48]:
                clip=P(f'{prefix}{fps}/master.mp4').resolve()
                page=browser.new_page(viewport={'width':1280,'height':720})
                page.goto(clip.parent.as_uri()+'/')
                page.set_content('<body style="margin:0"><video preload="auto" width="1280" height="720"></video></body>')
                data=page.evaluate("""async src=>{
                    let v=document.querySelector('video')
                    v.playbackRate=1
                    v.muted=false
                    const done=new Promise((resolve,reject)=>{
                        v.onended=resolve
                        v.onerror=()=>reject('decode')
                    })
                    v.src=src
                    await v.play()
                    const start=performance.now()
                    await done
                    let q=v.getVideoPlaybackQuality()
                    return {ended:v.ended,seconds:v.currentTime,muted:v.muted,rate:v.playbackRate,
                      audioBytes:v.webkitAudioDecodedByteCount,total:q.totalVideoFrames,drops:q.droppedVideoFrames,
                      elapsedMs:Math.round(performance.now()-start)}
                    }""",clip.as_uri())
                page.close()
                data.update(fps=fps,sha256=sha256(clip.read_bytes()).hexdigest(),player=browser.version)
                assert data['total']==8*fps and data['ended'] and data['audioBytes']>0
                runs.append(data)
                print(fps,data['total'],data['drops'],data['elapsedMs'],flush=True)
                P('qa/r3-playback.json' if revision==3 else 'qa/hfr-playback.json').write_text(json.dumps(runs,indent=2)+'\n')
        finally:
            browser.close()

if __name__=='__main__':
    import sys
    repeat(3 if '--r3' in sys.argv else 2)
