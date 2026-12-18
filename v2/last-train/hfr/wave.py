"""R3. Replace the problem interval with newly drawn exposures. Do not touch R2."""
from pathlib import Path as P
from pencils import cells,animate,upscale,original
import shutil

def build():
    strip=sorted(cells('bridge').glob('*.png'))
    panels=strip+[original/'departure/in'/f'{i:03}.png' for i in (4,5,6)]
    animate('wave',panels,4)
    src=P('hfr/wave/inks')
    src.mkdir(parents=True,exist_ok=True)
    for i in range(1,46):
        shutil.copyfile(P('hfr/wave/out',f'{i:03}.png'),src/f'wave-{i:03}.png')
    upscale(src,P('hfr/clean-wave'))

if __name__=='__main__':
    build()
