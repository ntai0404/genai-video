from pathlib import Path
from playwright.sync_api import sync_playwright
import base64,shutil,subprocess,sys
src=Path('../../runs/upstream/05/skills/code-cartoon').resolve()
job=Path('../../runs/cartoon05').resolve()
if not job.exists():shutil.copytree(src/'assets/template',job)
for name in ['index.html','scene.js','cues.js']:
    text=(src/'assets/template'/name).read_text(encoding='utf8')
    for k,v in dict(W='720',H='1280',DUR='10',TITLE='SPARK',LANG='en',PALETTE='neon').items():
        text=text.replace('__'+k+'__',v)
    (job/name).write_text(text,encoding='utf8')
(job/'audio').mkdir(exist_ok=True)
subprocess.run([sys.executable,'-B',str(src/'scripts/synth_audio.py'),str(job)],check=True)
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.route('http**/*',lambda r:r.abort())
    pg.on('pageerror',lambda e: print(e))
    pg.goto((job/'index.html').as_uri())
    pg.wait_for_function('!!window.__timelines?.main',timeout=10000)
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','12','-c:v','png','-i','-','-i',str(job/'audio/mix.wav'),'-t','10','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','actor.mp4' if '--actor' in sys.argv else 'spark.mp4'],stdin=subprocess.PIPE)
    for i in range(120):
        data=pg.evaluate('t=>{window.__timelines.main.time(t,false);return document.querySelector("canvas").toDataURL().split(",")[1]}',i/12)
        if '--actor' in sys.argv:
            data=pg.evaluate("""t=>{
              const c=document.querySelector('canvas'),o=document.createElement('canvas');
              o.width=c.width;o.height=c.height;
              const g=o.getContext('2d');g.drawImage(c,0,0);g.scale(c.width/720,c.height/1280);
              g.translate(90+54*t,1184-18*Math.abs(Math.sin(4*t)));
              g.rotate(.15*Math.sin(4*t));g.lineWidth=7;g.lineCap='round';
              g.strokeStyle='#70ffc0';g.fillStyle=t<3.8?'#eee':'#ffc85c';
              for(let s of [-1,1]){
                g.beginPath();g.moveTo(s*30,0);g.lineTo(s*73,t<3.8?17:-42+14*Math.cos(t*8));
                g.moveTo(s*16,25);g.lineTo(s*18+18*s*Math.sin(t*4),53);g.stroke()
              }
              g.beginPath();g.roundRect(-49,-40,98,78,23);g.fill();
              g.fillStyle='#15202a';for(let s of [-1,1])g.fillRect(s*19-4,-21,10,15);
              g.beginPath();g.arc(0,6,12,0,Math.PI);g.fill();
              return o.toDataURL().split(',')[1]
            }""",i/12)
        ff.stdin.write(base64.b64decode(data))
    ff.stdin.close()
    assert ff.wait()==0
    b.close()

