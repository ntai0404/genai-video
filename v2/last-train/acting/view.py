"""Repeat normal local playback without still capture, keeping dropped-frame counters."""
import json
from pathlib import Path as P
from playwright.sync_api import sync_playwright
from cinema import digest

def watch():
    reports=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chromium',headless=True,ignore_default_args=['--mute-audio'],
            args=['--autoplay-policy=no-user-gesture-required','--allow-file-access-from-files'])
        for name in ['r5-acting/master.mp4','R3-R5-60.mp4','r5-acting/master.mp4','r5-acting/master.mp4']:
            clip=P(name).resolve()
            page=b.new_page(viewport={'width':1280,'height':720})
            page.goto(clip.parent.as_uri()+'/')
            page.set_content('<body style="margin:0;background:black"><video width="1280" height="720"></video></body>')
            item=page.evaluate("""async src=>{
                const v=document.querySelector('video')
                const done=new Promise((ok,fail)=>{v.onended=ok;v.onerror=()=>fail('decode')})
                v.src=src
                await v.play()
                const start=performance.now()
                await done
                let q=v.getVideoPlaybackQuality()
                return {seconds:v.currentTime,ended:v.ended,rate:v.playbackRate,muted:v.muted,
                    audioBytes:v.webkitAudioDecodedByteCount,total:q.totalVideoFrames,drops:q.droppedVideoFrames,
                    elapsedMs:Math.round(performance.now()-start)}
                }""",clip.as_uri())
            page.close()
            assert item['ended'] and item['rate']==1 and not item['muted'] and item['seconds']==8
            assert item['audioBytes']>0 and item['total']==480
            reports.append(dict(item,file=name,player=b.version,sha256=digest(clip)))
            print(name,item['drops'],flush=True)
        b.close()
    P('qa/acting-play.json').write_text(json.dumps(reports,indent=2)+'\n','utf8')

if __name__=='__main__':
    watch()
