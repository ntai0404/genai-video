from pathlib import Path as P
from restore import upscale
import shutil

P('beats').mkdir()
for shot,ids in [('stride',[4,16,34,40,46]),('train',[16])]:
    for n in ids:
        shutil.copyfile(P('../production-check/anim',shot,'out',f'{n:03}.png'),P('beats',f'{shot}-{n:03}.png'))
upscale(P('beats'),P('contacts'))
