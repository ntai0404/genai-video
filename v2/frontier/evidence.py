"""Collect only hashes, findings and measurements. Keep source media and generated videos local."""
from pathlib import Path
import cv2, numpy as np, subprocess as sp, json, zipfile,hashlib
from contracts import read,need,passed,sha,save
from measure import base
exp=Path('evidence')
exp.mkdir(exist_ok=True)
jobs=['A1','L1','M2','D1']
def capture(j):
    src=base/j
    p=base/'internal/jobs'/j/'revisions'/j/'variants/main'
    m=read(p/'manifest.json');a=read(p/'approval.json')
    r=read(p/'revision.json');t=read(p/'technical.json');art=read(p/'observations.json')
    h=sha(p/'master.mp4')
    need(passed(t) and passed(a) and all(passed(c) for c in art['checks'].values()),'review')
    need(t['master']==m['master']==a['master']==r['master']==art['master']==sha(src/'master.mp4')==h,'identity')
    need(m['status']=='DELIVERED' and m['scope']=='internal' and m['publication']=='NOT_ASSESSED','scope')
    for file,pin in m['files'].items():need(sha(p/file)==pin,'inventory')
    for k,f in [('technical','technical.json'),('observations','observations.json'),('renderRecord','revision.json'),('artistic','artistic.md')]:
        need(sha(p/f)==a[k],f)
    q=read(base/(j+'-measured.json'))
    need(h==q['master'],'wrong master')
    for f in p.glob('*.py'):
        main={'A1':'cel.py','L1':'cel.py','M2':'dance.py','D1':'set.py'}
        orig=main[j] if f.name=='scene.py' else f.name
        need(sha(f)==sha(orig),orig)
    extra={}
    if j=='L1':
        early=read(base/'L1-box-estimate.json')
        need(h==early['master'],'different mouth check')
        extra['firstBoxEstimate']=early['measurements']
        extra['sourcePhones']=read(p/'phones.json')
        extra['holdout']=read(base/'held/result.json')
        need(extra['holdout']['master']==sha(base/'held/master.mp4'),'holdout')
        need(extra['holdout']['measure']==sha('measure.py') and extra['holdout']['cel']==sha('cel.py'),'tuned after holdout')
    if j=='M2':
        extra['rejected']=read(base/'M1/observations.json')
        need(extra['rejected']['checks']['brief']['verdict']=='FAIL','rejection')
        extra['input']=sha(p/'05_11.bvh')
    return dict(scope='internal experiment',publication=m['publication'],inventoryFiles=len(m['files']),inventory=sha(p/'manifest.json'),
        renderSeconds=r['seconds'],technical=t,approval=a,creative=art['checks'],measurements=q['measurements'],**extra)
def comparison():
    f=base/'4-vs-24.mp4'
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(f),'-f','null','-'],check=True)
    cap=cv2.VideoCapture(str(f))
    changes=[];last=None
    while True:
        ok,img=cap.read()
        if not ok:break
        if last is not None:changes.append([np.mean(c) for c in np.hsplit(cv2.absdiff(img,last),2)])
        last=img
    cap.release()
    delta=np.array(changes)
    need(delta.shape==(119,2),'A/B decode')
    return dict(sha256=sha(f),frames=120,seconds=5,medianAbsoluteDifferenceBGR=np.median(delta,0).round(4).tolist(),
                transitionsAboveOneLevel=(delta>1).sum(0).tolist())
if __name__=='__main__':
    results={j:capture(j) for j in jobs}
    results['A1']['comparison']=comparison()
    need(results['A1']['comparison']['sha256']==results['A1']['measurements']['abSHA256'],'comparison')
    for j,q in results.items():save(exp/(j+'.json'),q)
    archive=base/'frontier-internal.zip'
    files={name+'.mp4':base/j/'master.mp4' for name,j in zip(['01-anime','02-voice','03-dance','04-atrium'],jobs)}
    files['05-comparison.mp4']=base/'4-vs-24.mp4'
    for j in jobs:
        files[j+'/decoded.jpg']=base/j/'frames.jpg'
        files[j+'/review.json']=exp/(j+'.json')
    for img in ['contacts.jpg','hand.jpg','turn.jpg','visemes.jpg','held/visemes.jpg']:
        files[img]=base/img
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for name,path in files.items():z.write(path,name)
    with zipfile.ZipFile(archive) as z:
        need(z.testzip() is None and len(z.namelist())==len(files),'zip')
        for name,path in files.items():need(hashlib.sha256(z.read(name)).hexdigest()==sha(path),name)
    print(archive.name,archive.stat().st_size,sha(archive),results['A1']['comparison'])
