#!/usr/bin/env python3
# make_atmo_atlas.py -- RGBA billboard atlases for real visible steam/smoke wisps and soft haze banks
import os, numpy as np, math
from PIL import Image, ImageFilter
ROOT='/Users/yang/Downloads/清明上河图'; OUT=os.path.join(ROOT,'assets','atmo'); os.makedirs(OUT,exist_ok=True)
def fractal(seed,n=512,octaves=((12,.30),(24,.24),(48,.20),(96,.14))):
    rng=np.random.default_rng(seed); acc=np.zeros((n,n),dtype=np.float32)
    for cells,amp in octaves:
        a=rng.random((cells,cells)).astype(np.float32)
        im=Image.fromarray((a*255).astype(np.uint8),'L').resize((n,n),Image.Resampling.BICUBIC)
        acc+=np.asarray(im,dtype=np.float32)/255.0*amp
    # contrast stretch into roughly 0..1
    acc=(acc-acc.mean())/(acc.std()+1e-6)*.25+.5; return np.clip(acc,0,1)
def tile(seed,kind):
    n=512; yy,xx=np.mgrid[0:n,0:n].astype(np.float32); x=(xx-n/2)/(n/2); y=(yy-n/2)/(n/2)
    frac=fractal(seed+40,n,octaves=((5,.42),(11,.30),(22,.18),(42,.10)))
    if kind=='wisp':
        # irregular plume: stronger centre, torn/frayed outer boundary, curling internal opacity
        r=np.sqrt(x*x*.75+y*y)
        env=np.clip(1.25-r*1.32,0,1)**1.4 * (0.60+0.65*fractal(seed+61,n,octaves=((5,.4),(12,.3),(24,.2),(48,.1))))
        a=np.clip((frac-.26)*1.8,0,1)**1.1 * env * 0.88
        # wispy overall fade near tile edges so cards never reveal rectangle borders
        edge=np.clip(1-np.maximum(np.abs(x),np.abs(y))*1.02,0,1)
        a*=np.clip(edge,0,1)**0.7
        base=np.array([.84,.81,.75]) if kind=='wisp' else np.array([.47,.43,.39])
    elif kind=='smoke':
        # rising irregular dark plume, hollow curls, soft edges
        r=np.sqrt(x*x*.6+(y+.1)*(y+.1)*1.15)
        env=np.clip(1.28-r*1.45,0,1)**1.5
        a=np.clip((frac-.22)*1.9,0,1)**1.3 * env * 0.72
        a*=np.clip(1-np.maximum(np.abs(x),np.abs(y))*1.04,0,1)**0.9
        base=np.array([.44,.40,.36])
    else: # haze bank: very soft, low opacity, uneven density and transparent edges
        r=np.sqrt(x*x*1.1+y*y*.75)
        env=np.clip(1.15-r,0,1)**2.1
        a=np.clip((frac-.25)*1.7,0,1)**1.1 * env * 0.42
        a*=np.clip(1-np.maximum(np.abs(x),np.abs(y))*1.06,0,1)**1.2
        base=np.array([.73,.71,.67])
    # internal luminance variation and subtle darker smoke core
    shade=np.clip(.55+frac*.7,0,1); col=np.clip(base[None,None,:]*shade[...,None]*1.04,0,1)
    arr=np.zeros((n,n,4),dtype=np.uint8); arr[:,:,:3]=np.clip(col*255,0,255).astype(np.uint8); arr[:,:,3]=np.clip(a*255,0,255).astype(np.uint8)
    return Image.fromarray(arr,'RGBA')
for name,kind,ncol in [("atlas_wisp_white.png","wisp",4),("atlas_wisp_smoke.png","smoke",4),("atlas_haze.png","haze",2)]:
    AS=512*ncol
    atlas=Image.new("RGBA",(AS,AS),(0,0,0,0))
    for i in range(ncol*ncol):
        atlas.paste(tile(i*17+5,kind),(i%ncol*512,i//ncol*512))
    atlas.save(os.path.join(OUT,name)); print("ATMOS_ATLAS",name,atlas.size)
