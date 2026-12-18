from PIL import Image
def frame(i,t,w,h):
    with Image.open(f'plates/{i:03}.png') as p:return p.convert('RGB')
