"""New V0.2.1 review inputs for the 48 and 60 fps variants. Keep all R1 approvals separate."""
from pathlib import Path as P
from timing import cuts,nearest
from photograph import digest
from datetime import datetime, timezone
import json, shutil, sys

source=P(__file__).parent
def stage(fps,revision=2):
    take=P('hfr/r3') if revision==3 else P('hfr')
    old=P('new')
    assert digest(old/'master.mp4')=='f853df4bc88a94429b7a9da9e6da564c6475e8841637fb3cbaa4a2c4556a6e83'
    dest=P('r3-'+str(fps) if revision==3 else 'hfr'+str(fps))
    dest.mkdir(exist_ok=True)
    assert not (dest/'settings.json').exists()
    s=json.loads((old/'settings.json').read_text('utf8'))
    s.update(revision='r'+str(revision),variant='hfr'+str(fps),variants=['hfr48','hfr60'],fps=str(fps),cuts=cuts(fps))
    s['prompt']+=' Tăng FPS, cập nhật diễn xuất và chuyển động theo phong cách studio anime.'
    s['choice']='Giữ nguyên nhạc và thời lượng. Thử 48 và 60 fps. Vẽ tiếp theo các tư thế chạy R1 và cận cảnh cuối, đặt nhịp cổ tay riêng. Giữ hình tiếp xúc giày, tách mưa và nước bắn, căn chuyển động máy theo thời gian. Không dùng nội suy cho cánh tay chạy hoặc bắc qua cắt cảnh.'
    s['inspect']=sorted({nearest(f*fps/24) for f in [10,21,24,26,28,30,31,32,33,34,35,36,37,38,39,42,
                         46,48,49,52,60,69,75,82,94,100,108,123,129,134,144,155,164,168,173,177,181,186,190]})
    for i,c in enumerate(s['cues']):
        c.update(start=s['cuts'][i]*48000//fps,end=s['cuts'][i+1]*48000//fps)
    s['shotAssets']['s2']+=['pass.png','drive.png','swing.png']
    s['shotAssets']['s7']+=['lift2.png']
    for g in s['grounding']:
        if g['id']=='rush':
            g['asset']='swing.png'
    for name in ['exposures.txt','tracking.json','inputs.json','cut.py','track.py','retakes.json',
                 'clean.json','contacts.json','plates.py','contact.py']:
        s['visual'].remove(name)
        del s['rights'][name]
    for name in s['visual']+s['additional']:
        if name=='picture.mp4':
            continue
        assert digest(old/name)==s['rights'][name]['sha256']
        shutil.copyfile(old/name,dest/name)

    def register(path,kind='support',origin='authored',description='Shot timing and local render record'):
        name=path.name
        if name not in s['visual']:
            s['visual'].append(name)
        shutil.copyfile(path,dest/name)
        s['rights'][name]=dict(kind=kind,source=description+' / '+name,entity=name,edition=str(revision),
                 channel='session',origin=origin,publisher='Internal production',scope=['internal'],
                 acquiredAt=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
                 sha256=digest(path),verdict='PASS',evidenceLevel='VERIFIED')
    for f in ['retakes.json','pencils.py','camera.py','weather.py','timing.py','photograph.py']:
        register(source/f)
    for n in ['drive','pass','swing','lift2']:
        register(P('art',n+'.png'),'image','generated','Native image generation from R1 / retakes.json')
    register(P('qa/hfr-clean.json'))
    if revision==3:
        s['inspect']=sorted(set(s['inspect']) | {nearest(k*fps/60) for k in (309,314,315,325,326,327)})
        register(source/'wave.py')
        register(source/'wave-prompt.json')
        register(P('qa/clean-wave.json'))
        register(P('art/bridge.png'),'image','generated','Native image generation from departure.png / wave-prompt.json')
        s['shotAssets']['s6'].append('bridge.png')
        s['choice']+=' R3 vẽ lại đoạn hạ tay đầu cảnh 6, nối về các dáng cũ ở cuối cảnh. R2 bị bóng kép ở đầu ngón.'
    register(take/f'sheet{fps}.json')
    sheet=json.loads((dest/f'sheet{fps}.json').read_text('utf8'))
    assert digest(take/f'picture{fps}.mp4')==sheet['picture']
    assert digest(f'hfr/fx{fps}.mkv')==sheet['fx']
    referenced={row[1] for row in sheet['exposures']}
    if revision==3:
        referenced.remove('wave')
    assert {'drive','pass','swing','echo','glass','stride','departure','train','platform'}==referenced
    s['visual'].remove('picture.mp4')
    picture=take/f'picture{fps}.mp4'
    s['picture']=picture.name
    del s['rights']['picture.mp4']
    for items in s['shotAssets'].values():
        items[items.index('picture.mp4')]=picture.name
    register(picture,'video','authored','Original picture / photograph.py')
    board=[f'# Chuyến cuối · R{revision} · {fps} fps',s['choice']]
    shots=['Ánh mắt bị đánh thức qua kính.', 'Thân người nghiêng, khuỷu hất ra sau, cổ tay lướt qua ngực.',
           'Chân trước đáp, nước bắn, chân sau hãm lại.', 'Đầu cúi xuống hít thở rồi ngẩng lên.',
           'Cô đặt tay lên kính, mỉm cười trong nước mắt.', 'Tàu trượt trái, anh hạ tay.',
           'Đèn lướt qua mặt. Anh cúi đầu, ngước nhìn. Tóc lật trong gió rồi hạ, mắt và môi dịu lại.']
    for i,(a,b) in enumerate(zip(s['cuts'],s['cuts'][1:])):
        board.append(f"s{i+1} [{a}, {b}) · {s['cues'][i]['id']} · {shots[i]}")
    (dest/'storyboard.md').write_text('\n\n'.join(board)+'\n','utf8')
    (dest/'settings.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),'utf8')
    print(dest, 'staged')

if __name__=='__main__':
    for rate in sys.argv[1:]:
        if rate!='--r3':
            stage(int(rate),3 if '--r3' in sys.argv else 2)
