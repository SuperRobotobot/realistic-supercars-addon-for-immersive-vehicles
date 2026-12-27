"""Tyre smoke puffs and the skid mark strip."""
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
from gen import A
os.makedirs(f'{A}/textures/particles', exist_ok=True)
def noise(rng, n, first, octaves=5, fall=.55):
    a = np.zeros((n,n)); w = 1
    for o in range(octaves):
        k = first*2**o; g = rng.random((k+3,k+3)); a += w*zoom(g, n/k, order=3)[:n,:n]; w *= fall
    return (a-a.min())/(a.max()-a.min())
N = 128; y, x = np.mgrid[0:N,0:N]/(N-1)*2-1
for i in range(6):
    rng = np.random.default_rng(40+i); wx, wy = noise(rng,N,3)-.5, noise(rng,N,3)-.5; r = np.hypot(x+wx*.55, y+wy*.55)
    body = np.clip(1-r/.78,0,1)**.8; n = noise(rng,N,4); al = np.clip(body*1.5-(1-n)*.75,0,1)*np.clip((1-np.hypot(x,y))/.25,0,1); al = gaussian_filter(al,1.2)
    lit = gaussian_filter(n,1.5); gy, gx = np.gradient(lit); sh = np.clip(.86-gy*5-gx*2.5-(y*.07),.62,1)      # billows lit from above
    Image.fromarray(np.dstack([sh*250,sh*250,sh*254,al*255]).clip(0,255).astype('u1'),'RGBA').save(f'{A}/textures/particles/smoke_{i}.png')
W, H = 32, 256; rng = np.random.default_rng(7); u = np.abs(np.linspace(-1,1,W)); prof = np.clip((1-u)/.16,0,1)*(.72+.28*np.clip((u-.45)/.3,0,1))      # shoulders print darker
col = gaussian_filter(rng.random(W),1); col = .8+.35*(col-col.min())/(np.ptp(col)); t = gaussian_filter(rng.random((H,W)),(9,1.2),mode='wrap'); t = .72+.4*(t-t.min())/np.ptp(t); g = .9+.1*rng.random((H,W))
Image.fromarray(np.dstack([np.zeros((H,W,3)), np.clip(prof*col*t*g,0,1)*255]).astype('u1'),'RGBA').save(f'{A}/textures/particles/skid.png')
