import base64,subprocess as sp,json
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch()
 pg=b.new_page()
 pg.set_content('<canvas width="1280" height="720"></canvas><img src="data:image/png;base64,'+base64.b64encode(Path('sheet.png').read_bytes()).decode()+'">')
 pg.evaluate('document.images[0].decode()')
 pg.add_script_tag(content='const timeline='+Path('timeline.json').read_text(encoding='utf8')+';'+Path('cel.js').read_text(encoding='utf8'))
 enc=sp.Popen(['ffmpeg','-v','error','-y','-framerate','24','-f','image2pipe','-c:v','mjpeg','-i','-','-i','mix.wav','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','anime.mp4'],stdin=sp.PIPE)
 for n in range(480):
  enc.stdin.write(base64.b64decode(pg.evaluate('n=>render(n)',n)))
 enc.stdin.close()
 if enc.wait():raise RuntimeError('encode')
 b.close()
