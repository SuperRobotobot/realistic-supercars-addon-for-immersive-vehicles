import sys,glob,os,numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
def f(p):
    a=np.asarray(Image.open(p).convert('RGBA')).astype(int); b=a.copy(); b[...,:3]=np.clip(((a[...,:3]+3)//7)*7,0,255); e=np.abs(a-b).max(); s0=os.path.getsize(p)
    im=Image.fromarray(b.astype('u1'),'RGBA')
    if (b[...,3]==255).all(): im=im.convert('RGB')
    im.save(p,optimize=True); return os.path.basename(p),s0,os.path.getsize(p),e
if __name__=='__main__':
    L=glob.glob('assets/apexsc/textures/vehicles/*.png')+glob.glob('assets/apexsc/textures/parts/*.png')
    with ProcessPoolExecutor(4) as x: R=list(x.map(f,L))
    print(len(R),'MB before %.1f after %.1f'%(sum(r[1] for r in R)/1e6,sum(r[2] for r in R)/1e6),'max colour change',max(r[3] for r in R),'/255')
