from pathlib import Path
import subprocess as sp,os,base64,json,sys
from playwright.sync_api import sync_playwright
os.chdir(Path(__file__).parent)
tmp=Path('../../runs/coffee').resolve();tmp.mkdir(exist_ok=True,parents=True)
def source(w,h):
    return f'<!DOCTYPE html><html data-duration="16" data-width="{w}" data-height="{h}" data-fps="24"><head><meta charset="UTF-8"><style>body{{margin:0}}</style></head><body><section id="s1" class="scene" data-start="0" data-duration="16"><canvas width="{w}" height="{h}"></canvas></section><script>'+Path('cafe.js').read_text(encoding='utf8')+'</script></body></html>'
(tmp/'index.html').write_text(source(1280,720),encoding='utf8')
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page()
    out={}
    for w,h,lim in [(1280,720,[64,36,1216,684]),(720,1280,[54,140,590,1030])]:
        pg.set_content(source(w,h)) if w==1280 else None
        if w==720:
            pg=b.new_page();pg.set_content(source(w,h))
        rects=pg.evaluate('()=>Array.from({length:384},(_,i)=>paint(i/24)).flat()')
        bounds=[min(r[1][0] for r in rects),min(r[1][1] for r in rects),max(r[2][0] for r in rects),max(r[2][1] for r in rects)]
        out[w]=dict(bounds=bounds,safe=lim,ok=all(a>=b for a,b in zip(bounds[:2],lim[:2])) and all(a<=b for a,b in zip(bounds[2:],lim[2:])))
        print(out[w],flush=True)
        for i in [1,6,11,14]: (tmp/f'{w}-{i}.jpg').write_bytes(base64.b64decode(pg.evaluate("t=>{paint(t);return canvas.toDataURL('image/jpeg',.94).split(',')[1]}",i)))
    Path('bounds.json').write_text(json.dumps(out,indent=2))
    if '--proof' not in sys.argv:
        f=sp.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','24','-i','-','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','15',str(tmp/'dry.mp4')],stdin=sp.PIPE)
        for i in range(384):
            f.stdin.write(base64.b64decode(pg.evaluate("t=>{paint(t);return canvas.toDataURL('image/png').split(',')[1]}",i/24)))
        f.stdin.close()
        if f.wait():raise RuntimeError('encoding')
    b.close()
