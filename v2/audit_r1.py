"""Read-only incident regression. Private materials retained outside the tracked tests."""
from pathlib import Path
import os
import sys
from contracts import need, sha, read, json
import studio
from grounding import visual

def audit(package, audit_dir, refs):
    baseline='011bd76b6d9a9e655f1ed069cb664c981f0b2b6b70dbb4be82fcb60bf775daf0'
    def intact():
        need(studio.verify(package)['master']==baseline,'R1 changed')
        for f,h in read(audit_dir/'hashes.json').items():
            need(sha(audit_dir/f)==h,'incident evidence '+f)
    intact()
    previous,root=Path.cwd(),studio.root
    try:
        os.chdir(package)
        studio.root=package
        try:studio.gate()
        except ValueError as error:
            need('missing mandatory source classification' in str(error),'unexpected gate')
            result=dict(master=baseline,gate=str(error),checks=[])
        else:raise ValueError('old master approved')
        for product,code,frame,pin in [
            ('629407','ALIN-EN028',144,'159af7ccb1c91118a3995d8eb3c1f6b9d52d1f561ffbad086b57a6d2159c9a17'),
            ('629440','ALIN-EN052',264,'4781e452b49b16b16133033d56b4980ce3e2e83b6ed3eba48f1e19b5248516d7')]:
            ref=refs/(product+'.jpg')
            need(sha(ref)==pin,'comparison scan changed')
            # Center a true-aspect 332x484 card within the old 370x484 slot.
            use=dict(id=code,kind='image',frames=[frame,frame+1],box=[91,56,332,484])
            try:visual('master.mp4',ref,use,24)
            except ValueError as error:
                need('differs at frame' in str(error),'missing measurement')
                result['checks'].append(dict(**use,reference=pin,product=product,error=str(error),verdict='FAIL'))
            else:raise ValueError('unmatched R1 accepted')
        intact()
        print(json.dumps(result,indent=2))
    finally:
        os.chdir(previous)
        studio.root=root

if __name__=='__main__':audit(*(Path(f).resolve() for f in sys.argv[1:]))
