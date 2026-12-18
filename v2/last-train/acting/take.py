"""Stage R5 from the verified R3 cut and the new hand-picked exposures."""
from cinema import P,digest,root,old
from datetime import datetime,timezone
import shutil,json

def read(f):
    return json.loads(P(f).read_text('utf8'))

def stage():
    source=P(__file__).parent
    r3=P('r3-60')
    assert digest(r3/'master.mp4')==old
    data=read(root/'acting.json')
    assert digest(root/'acting.mp4')==data['picture']
    assert len(data['cuts'])==10
    target=P('r5-acting')
    target.mkdir()
    s=read(r3/'settings.json')
    s.update(revision='r5',variant='acting',variants=['acting'],cuts=data['cuts'],picture='acting.mp4')
    s['prompt']+=' Tiếp tục cải thiện diễn xuất và chất lượng hình, giữ mốc 60 fps để đối chiếu với R3.'
    s['choice']='Dùng nét và thiết kế nhân vật đã có, vẽ mới cận mắt và phản chiếu người chạy, góc toàn thân theo dáng CMU, tay giơ trước khi cô đáp và góc ngược lúc nụ cười trở lại. Bỏ các tư thế trung gian hỏng ngón, chân, đồng tử và môi. Giữ cảnh đáp lời, tàu đi và âm thanh gốc để so riêng phần diễn xuất.'
    s['inspect']=[8,20,28,34,37,41,50,55,63,68,71,74,77,79,82,86,88,91,94,96,104,105,109,116,121,
                  122,128,142,150,155,160,166,173,176,177,178,179,180,181,182,183,184,185,186,187,188,194,205,232,250,269,
                  308,314,315,326,327,333,359,375,390,395,399,405,413,421,431,436,445,453,466,473]
    # Carry forward exact source hashes for all retained plates and stems, never approvals.
    for f,meta in s['rights'].items():
        assert digest(r3/f)==meta['sha256']
        shutil.copyfile(r3/f,target/f)
    assert digest('raw/127_03.bvh')==digest(target/'127_03.bvh')
    for src in ['sprint','platform','echo','station']:
        assert digest('art/'+src+'.png')==digest(target/(src+'.png'))
    def asset(path,kind='support',origin='authored',desc='Original cut / exposure and render record'):
        f=path.name
        assert f not in s['rights']
        s['visual'].append(f)
        shutil.copyfile(path,target/f)
        s['rights'][f]=dict(kind=kind,source=desc+' / '+f,entity=f,edition='5',
                 channel='session',origin=origin,publisher='Internal production',scope=['internal'],
                 acquiredAt=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
                 sha256=digest(path),verdict='PASS',evidenceLevel='VERIFIED')
    for f in ['block.py','inks.py','exposure.py','cinema.py','rain.py','drawing.json']:
        asset(source/f)
    for f in ['acting-clean.json','lift-clean.json','hand-clean.json']:
        asset(P('qa',f))
    asset(root/'keys.png','image','authored','Projected CMU 127_03 / block.py')
    for key in read(source/'drawing.json'):
        asset(root/(key+'.png'),'image','generated','Native image generation / drawing.json')
    asset(root/'acting.json')
    asset(root/'acting.mp4','video','authored','New cut / cinema.py')
    shots=[
        ('Cúi đầu trong toa.','picture60 train'),
        ('Mở mắt. Phản chiếu bóng anh chạy trong mắt cô.','glint dash keys train'),
        ('Toàn thân anh băng qua sân ga, chân phải rồi trái tiếp nước.','station sprint keys dash'),
        ('Giày trượt vào vũng nước rồi hãm lại.','stride'),
        ('Anh lấy hơi, nhìn thấy cô và giơ bàn tay trái.','platform reach fingers open'),
        ('Cô mỉm cười, áp bàn tay đáp lại qua kính.','picture60 glass reply'),
        ('Tàu trôi đi. Anh hạ tay.','picture60 departure bridge'),
        ('Góc nghiêng. Anh nhắm mắt khi ánh tàu đi qua.','picture60 echo'),
        ('Đổi góc trên nhịp cúi. Mắt mở, gió hất tóc rồi nụ cười ở lại.','echo breath resolve')]
    board=['# Chuyến cuối · R5 · 60 fps',s['choice']]
    s['shotAssets']={}
    for n,(note,images) in enumerate(shots):
        a,b=s['cuts'][n:n+2]
        board.append(f's{n+1} [{a}, {b}) · {note}')
        s['shotAssets'][f's{n+1}']=['acting.mp4','mix.wav']+[
            q+('.mp4' if q=='picture60' else '.png') for q in images.split()]
    for g,(shot,src) in zip(s['grounding'],[(2,'glint'),(3,'dash'),(4,'stride'),(5,'reach'),
                                              (6,'glass'),(7,'departure'),(9,'resolve')],strict=True):
        g.update(asset=src+'.png',shot='s'+str(shot))
    (target/'storyboard.md').write_text('\n\n'.join(board)+'\n','utf8')
    (target/'settings.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n','utf8')

if __name__=='__main__':
    stage()
