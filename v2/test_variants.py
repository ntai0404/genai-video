from contracts import *
import studio as s
import tempfile,os,shutil
base=Path(__file__).resolve().parent
start=Path.cwd()
(base.parent/'runs/v2').mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=base.parent/'runs/v2') as temp:
    try:
        from test_support import plan,start as build,accept
        x=plan(Path(temp)/'copy','wide')
        x['variants']=['wide','tall']
        save('settings.json',x)
        build()
        accept()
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
