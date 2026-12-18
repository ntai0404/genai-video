"""Photograph the new cuts, preserving the original edit and mix at 60 Hz."""
from exposure import P,root,old,track,iris,greet,shoes,end
from hashlib import sha256
import subprocess as sp
import json,sys


def digest(p):
    return sha256(P(p).read_bytes()).hexdigest()

def call(args):
    return ['ffmpeg','-hide_banner','-v','error','-y','-filter_threads','3','-filter_complex_threads','3',*args]

def draw(cels,graph,file,more=()):
    # Feed PNGs of the same dimensions and cadence to one decoder per shot.
    filters=''.join(graph.splitlines())
    cmd=call(['-f','image2pipe','-framerate','60','-c:v','png','-i','-',*more,
        '-filter_complex',filters,'-map','[v]','-an','-frames:v',str(len(cels)),
        '-pix_fmt','yuv420p','-c:v','ffv1','-threads','4',root/(file+'.mkv')])
    with sp.Popen(cmd,stdin=sp.PIPE) as ff:
        for name,i in cels:
            clean={'greet':'lift-clean','open':'hand-clean'}.get(name,'acting-clean')
            ff.stdin.write((root/clean/f'{name}-{i:03}.png').read_bytes())
        ff.stdin.close()
        assert ff.wait()==0
    actual=int(sp.check_output(['ffprobe','-v','error','-count_packets','-select_streams','v:0',
                     '-show_entries','stream=nb_read_packets','-of','csv=p=0',root/(file+'.mkv')]))
    assert actual==len(cels),(file,actual,len(cels))
    print(file,len(cels),flush=True)

def expr(seq):
    return '+'.join(f'eq(n,{i+1})*{v}' for i,v in enumerate(seq))

def background(seq):
    pan=[v['camera'] for v in seq]
    # Lights travel continuously behind the platform. Ground motion follows planted cels.
    def path(coords):
        return '+'.join(f'eq(n,{i})*{v}' for i,v in enumerate(coords))
    horizon=path([round(15+20.8*i) for i in range(len(pan))])
    # The full picture is 1632 x 918, floor at y=790 in a 2816 px station panorama.
    cmd=call(['-framerate','60','-loop','1','-i','art/station.png','-vf',
       "format=rgb24,scale=2816:-1:flags=lanczos,format=gbrp,split[a][b];"+
       f"[a]crop=1632:918:'{horizon}':14,avgblur=sizeX=8:sizeY=1[far];"+
       f"[b]crop=1632:918:'{path(pan)}':14,avgblur=sizeX=3:sizeY=1[floor];"+
       "[far][floor]blend=all_expr='A*(1-clip((Y-694)/46,0,1))+B*clip((Y-694)/46,0,1)',"+
       'gblur=sigma=1.45,eq=contrast=1.04:brightness=-0.036:saturation=0.96,setsar=1',
       '-frames:v',str(len(seq)),'-c:v','ffv1','-pix_fmt','yuv420p',root/'bg.mkv'])
    sp.run(cmd,check=True)

def run():
    seq=track()
    x=expr([p['x'] for p in seq])
    y=expr([p['y'] for p in seq])
    reflect=expr([1580-p['y']-724 for p in seq])
    graph=f"""[0:v]format=rgba,colorkey=0x02E655:0.18:0.28,despill=type=green:mix=0.66:expand=0.1,
    scale=724:724:flags=lanczos,setsar=1,settb=1/60,setpts=N,split[body][mir];
    [mir]vflip,gblur=sigma=3:sigmaV=1.5,colorchannelmixer=aa=0.37[mirror];
    [1:v]settb=1/60,setpts=N[station];[station][mirror]overlay=x='{x}':y='{reflect}':format=rgb:shortest=1[base];
    [base][body]overlay=x='{x}':y='{y}':format=rgb:shortest=1,
    eq=brightness='0.035*cos(18*t+1.2)':eval=frame[v]"""
    draw([('dash',p['cel']) for p in seq],graph,'chase',['-i',root/'bg.mkv'])

def close():
    # A glancing reflection of his real running cycle enters the eye before the cut.
    seq=track()
    reflected=[('dash',seq[(i+3)%len(seq)]['cel']) for i in range(len(iris()))]
    tiles=root/'reflection'
    tiles.mkdir(exist_ok=True)
    for n,(name,k) in enumerate(reflected):
        (tiles/f'{n:03}.png').write_bytes((root/'acting-clean'/f'{name}-{k:03}.png').read_bytes())
    graph="""[0:v]scale=1632:918:flags=lanczos,setsar=1[eye];
    [1:v]format=rgba,colorkey=0x02e655:0.18:0.28,despill=type=green:mix=0.65,
    scale=214:214:flags=lanczos,setsar=1,gblur=sigma=1.65,colorchannelmixer=aa=0.62,
    fade=t=in:st=0.262:d=0.09:alpha=1[figure];
    [eye][figure]overlay=x='419+5.7*n':y='375+4*cos(0.39*n)':format=rgb:shortest=1,
    eq=brightness='0.012+0.032*sin(5*t)':eval=frame[v]"""
    draw([('glint',i) for i in iris()],graph,'eye',['-framerate','60','-i',tiles/'%03d.png'])
    draw([('shoe',i) for i in shoes()],"""[0:v]setsar=1,crop=1584:890:
         '30-0.65*n':'14+9*exp(-0.19*abs(n-7))*sin(0.77*(n-7))+4*exp(-0.21*abs(n-24))*sin(0.72*(n-24))',
         scale=1632:918:flags=lanczos,setsar=1[v]""",'brake')
    wave()
    draw(end(),'[0:v]setsar=1[v]','smile')

def wave():
    draw(greet(),'[0:v]setsar=1[v]','hello5')

def join():
    assert digest('r3-60/master.mp4')==old
    # Preserve R3 through the girl lowering her eyelids, her reply, and train motion.
    # R3 is already composited. New rain and splashes are active only on the retakes.
    args=['-i','r3-60/picture60.mp4']
    for s in ['eye','chase','brake','hello5','smile','light5']:
        args+=['-i',root/(s+'.mkv')]
    # Match on the lowered chin. The untouched profile at 381 is still looking up.
    profile=list(range(343,382,2))+list(range(383,402))
    assert len(profile)==39
    keep='+'.join(f'eq(n,{f})' for f in profile)
    graph=f"""[0:v]split=3[ra][rb][rc];[ra]trim=end_frame=24,setpts=N/(60*TB)[a];
    [rb]trim=start_frame=200:end_frame=343,setpts=N/(60*TB)[b];
    [rc]select='{keep}',setpts=N/(60*TB)[c];
    [a][1:v][2:v][3:v][4:v][b][c][5:v]concat=n=8:v=1:a=0,settb=1/60,setpts=N,format=gbrp[film];
    [6:v]scale=1632:918:flags=bicubic,format=gbrp,settb=1/60,setpts=N[fx];
    [film][fx]blend=all_mode=screen:shortest=1,format=yuv420p,setsar=1[v]"""
    sp.run(call([*args,'-filter_complex',''.join(graph.splitlines()),'-map','[v]','-c:v','libx264',
                '-threads','5','-crf','12','-preset','veryfast','-r','60','-fps_mode','cfr',
                '-movflags','+faststart',root/'acting.mp4']),check=True)
    count=int(sp.check_output(['ffprobe','-v','error','-count_packets','-select_streams','v:0',
                '-show_entries','stream=nb_read_packets','-of','csv=p=0',root/'acting.mp4']))
    assert count==480
    data=dict(reference=old,picture=digest(root/'acting.mp4'),cuts=[0,24,60,98,135,200,295,343,382,480],
              glint=iris(),track=track(),brake=shoes(),wave=greet(),profile=profile,last=end(),
              newArt={name:digest(root/(name+'.png')) for name in ['keys','dash','glint','breath','resolve','reach','fingers','open']})
    (root/'acting.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
    print(data['picture'])

if __name__=='__main__':
    for task in sys.argv[1:]:
        {'bg':lambda:background(track()),'run':run,'close':close,'wave':wave,'join':join}[task]()
