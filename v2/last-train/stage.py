"""Prepare the internal job after inspecting the plates and their hashes. Does not approve anything."""
from pathlib import Path as P
import json, shutil
from datetime import datetime, timezone
from restore import sha

old=P('../production-check/reel4')
new=P('new')
src=P(__file__).parent
assert not (new/'settings.json').exists()
assert sha(old/'master.mp4')=='29a86aa2d72f75934a56b1388248f2310c07964a21c767b71328c5b7004968f8'
s=json.loads((old/'settings.json').read_text('utf8'))
s.update(job='last-train',revision='r1',width=1632,height=918)
s['choice']='Thử lại cùng đề bài, nhân vật, âm nhạc và hiệu ứng R4. Dùng dữ liệu chạy để định dáng, vẽ riêng nhân vật và ga, ghép máy bám ngang. Chọn nét phục hồi có giữ lại một phần nền cũ. Bỏ nội suy tay vì mất ngón và lặp nắm đấm. Chia cú ngẩng mặt qua tư thế trung gian nhắm mắt. Đánh giá nội bộ theo cùng tiêu chí R4.'
s['cuts'][1]=24
s['inspect']=sorted(set(s['inspect']+[9,10,21,23,24,26,28,29,30,31,32,34,35,36,37,38,39,42,47,48,50,54,55,125,129,132,160,166,172,174,177,178,179,180,182,186,191]))
s['cues'][0]['end']=s['cues'][1]['start']=48000
s['grounding'][1]['asset']='sprint.png'
s['shotAssets']['s2']=['picture.mp4','sprint.png','station.png','guide.png','platform.png','mix.wav']
for f in s['visual']+s['additional']:
    if f in ('picture.mp4','exposures.txt'):continue
    assert sha(old/f)==s['rights'][f]['sha256']
    shutil.copyfile(old/f,new/f)
def add(path,kind,description,origin='authored',channel='session',**meta):
    name=path.name
    shutil.copyfile(path,new/name)
    if name not in s['visual']:
        s['visual'].append(name)
    s['rights'][name]=dict(kind=kind,source=description,entity=name,edition='1',channel=channel,
        origin=origin,publisher=meta.pop('publisher','Internal production'),
        acquiredAt=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
        sha256=sha(path),scope=['internal'],verdict='PASS',evidenceLevel='VERIFIED',**meta)
for f in ['prompts.json','guide.py','restore.py','plates.py','contact.py','track.py','cut.py']:
    add(src/f,'support','Original case source / '+f)
for f in ['clean.json','retakes.json','contacts.json','inputs.json','tracking.json','exposures.txt']:
    add(P('qa',f),'support','Local render record / '+f)
motion='127_03.bvh'
assert sha('raw/'+motion)=='345910174422668dfc6785a43f233b7aa4db9ad78ea277eaa53ca7855c3c80c6'
add(P('raw',motion),'support',
    'https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/09a07f54f3bbb58797325f009282d0b2048a2871/data/127/127_03.bvh',
    'original','external',publisher='CMU Graphics Lab / BVH mirror',rightsEvidence='https://mocap.cs.cmu.edu/',
    credit='The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.',license='UNKNOWN')
add(P('art/guide.png'),'image','Projection of CMU 127_03 Run with retargeted shoulders','derived',
    parent=motion,parentHash=sha('raw/'+motion),operation='Project joints at samples 255 to 319 with guide.py')
for f in ['sprint.png','station.png']:
    add(P('art',f),'image','Native image generation / prompts.json / '+f,'generated')
add(P('qa/picture.mp4'),'video','Original cut / track.py + cut.py / R4 animation, new cels and 3-depth rain')
(new/'settings.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),'utf8')
desc=['Cô ngước nhìn qua kính.','Máy bám ngang khi anh chạy, áo tung, hai tay đổi bên.',
      'Đôi giày dừng lại, nước bắn rồi lắng.','Anh cúi lấy hơi rồi mỉm cười.',
      'Cô mừng rơi lệ, đặt bàn tay lên kính.','Tàu khuất, tay anh hạ xuống.',
      'Đèn lướt qua. Anh cúi đầu, nhắm mắt, ngẩng lên và cười khẽ.']
board=['# Chuyến cuối · Thử lại sau R4',s['choice']]
for i,(a,b) in enumerate(zip(s['cuts'],s['cuts'][1:])):
    board.append(f"s{i+1} [{a}, {b}) · {s['cues'][i]['id']} · {desc[i]}")
(new/'storyboard.md').write_text('\n\n'.join(board)+'\n','utf8')
