from pathlib import Path
import subprocess as sp, base64, sys, os
from playwright.sync_api import sync_playwright
os.chdir(Path(__file__).parent)
proof='--proof' in sys.argv
out=Path('qa')
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.on('pageerror',lambda e:print(e,flush=True))
    page.route("http**/*",lambda r:r.abort())
    html=Path('stage.html').read_text()
    for bg in ('pier.png','cliff.png','sky.png'):
        html=html.replace(bg,'data:image/png;base64,'+base64.b64encode(Path(bg).read_bytes()).decode())
    for name in ('fox.js','film.js'):
        html=html.replace(f'<script src="{name}"></script>','<script>'+Path(name).read_text(encoding='utf8')+'</script>')
    page.set_content(html)
    page.evaluate('Promise.all([...document.images].map(i=>i.decode()))')
    def capture(t):
        return base64.b64decode(page.evaluate("t=>{paint(t);return canvas.toDataURL('image/jpeg',.96).split(',')[1]}",t))
    if proof:
        for i,t in enumerate([.8,3.7,7.8,11.3,13.5,16.8,18.7,19.6,21.5,25.1,28,31.1,33,35]):
            (out/f'p{i:02}.jpg').write_bytes(capture(t))
        sp.run(['ffmpeg','-y','-loglevel','error','-i','qa/p%02d.jpg','-vf','scale=384:216,tile=3x5','-frames:v','1','qa/preview.jpg'],check=True)
    else:
        f=sp.Popen(['ffmpeg','-y','-v','error','-f','image2pipe','-framerate','24','-c:v','mjpeg','-i','-','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','silent.mp4'],stdin=sp.PIPE)
        for n in range(864):
            f.stdin.write(capture(n/24))
            if n%96==0:print(n,flush=True)
        f.stdin.close()
        assert f.wait()==0
    browser.close()
