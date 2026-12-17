from contracts import *
import studio as s
import tempfile,os,shutil
base=Path(__file__).resolve().parent
start=Path.cwd()
with tempfile.TemporaryDirectory(dir=base.parent/'runs/v2') as temp:
    try:
        wide=base/'jobs/hydro/revisions/r2/variants/wide'
        s.root=Path(temp)/'copy'
        shutil.copytree(wide,s.root);os.chdir(s.root)
        s.here=s.root/'tools'
        dest=s.here/'jobs/test'
        # Keep the temporary target outside the tool tree scanned during approval.
        s.here=Path(temp)/'tools'
        shutil.copytree(s.root/'tools',s.here)
        dest=s.here/'jobs/test'
        try:s.deliver([s.root],dest)
        except ValueError as e:need(str(e)=='missing variant',str(e))
        else:raise ValueError('missing variant delivered')
        need(not dest.exists(),'partial delivery')
        print('missing tall blocks the entire package')
    finally:os.chdir(start)
for d in (base/'jobs').glob('*/revisions/*/variants/*'):
    s.verify(d)
    print('verified',d.relative_to(base))
