#!/usr/bin/env python3
# make_sky_equirect.py -- photographic-looking 2:1 equirectangular spring-morning/afternoon sky panorama (sRGB PNG)
# Layered fractal cumulus/stratus clouds, horizon haze bank, diffused sun glow (no hard disc), soft zenith blue; avoids a flat two-stop airbrush gradient.
import os, numpy as np, math
from PIL import Image, ImageFilter
ROOT='/Users/yang/Downloads/清明上河图'; OUT=os.path.join(ROOT,'assets','sky'); os.makedirs(OUT,exist_ok=True)
W,H=4096,2048
rng=np.random.default_rng(8821)

def frac(seed, cells=8, size=(W,H), octaves=((8,.30),(16,.25),(32,.22),(64,.15),(128,.08))):
    # smooth bicubic fractal cloud lobes; wrap seam is feathered to transparent clouds (base gradient + periodic glow meet smoothly there)
    rr=np.random.default_rng(seed); acc=np.zeros((H,W),dtype=np.float32)
    for cells,amp in octaves:
        a=rr.random((cells,cells)).astype(np.float32)
        im=Image.fromarray((a*255).astype(np.uint8),'L').resize((W,H),Image.Resampling.BICUBIC)
        acc += np.asarray(im,dtype=np.float32)/255.0*amp
    acc=(acc-acc.mean())/(acc.std()+1e-6)*.22+.5
    return np.clip(acc,0,1)

yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
u=xx/(W-1); v=yy/(H-1)                     # v=0 zenith, v=1 below-horizon
elev=1.0-v                                # 1 zenith .. 0 horizon .. <0 below horizon
# soft zenith blue -> pale morning cyan -> warm dusty horizon cream; asymmetric warm glow on horizon
sky=np.zeros((H,W,3),dtype=np.float32)
zen=np.array([.23,.35,.49]); mid=np.array([.50,.56,.57]); hor=np.array([.83,.69,.52]); low=np.array([.44,.38,.30])
for c in range(3):
    sky[:,:,c]=np.where(elev>.0, np.where(elev<.42, hor[c]+(mid[c]-hor[c])*np.clip(elev/.42,0,1), mid[c]+(zen[c]-mid[c])*np.clip((elev-.42)/.58,0,1)), low[c])
# broad warm sun-side glow near horizon (azimuth u ~ .72; soft, no clipped disc)
u0=.55; du=np.minimum(np.abs(u-u0),1-np.abs(u-u0)); d=np.sqrt((du*2.0)**2+((v-.52)*6.0)**2)
glow=np.exp(-(d*d)/.35)
warm=np.array([1.0,.72,.42]); sky += glow[...,None]*warm[None,None,:]*.28
# clouds: low cumulus/stratus bands + high wispy cirrus
n1=frac(101,16); n2=frac(102,12); n3=frac(103,24); warp=frac(104,8)
# domain warp for torn, drawn-out clouds (less procedural checker look)
ui=(u + (warp-.5)*.10)%1.0; vi=np.clip(v + (frac(105,10)-.5)*.10,0,1)
i1=np.minimum((ui*W-1).clip(0,W-1).astype(int),W-1); i2=np.minimum((vi*(H-1)).astype(int),H-1)
w1=n1[i2,i1]; w2=n2[i2,i1]
# horizon-foreshortened stratus belt around elev .05-.25; cumulus clumps mid elev .18-.58; cirrus at .45-.85
belt=np.exp(-((elev-.16)/.13)**2)*.75 + np.exp(-((elev-.42)/.22)**2)*.55
m=w2*belt + w1*.25*np.clip((elev-.10)/.5,0,1)
dens=np.clip((m-.30)*2.8,0,1)*np.clip(1.16-(np.abs(u-.52)*.42),0,1)
dens=np.clip(dens,0,.88)*np.clip(np.minimum(u,1-u)*35.0,0,1)
# cumulus internally shaded: bright sunlit upper lobes, grey-blue undersides; overlaps of fields give torn edges
shade=np.clip(n3*.78 + w1*.22,0,1)
bright=np.clip(shade*.6+.4,0,1)
c_col=np.zeros((H,W,3),dtype=np.float32)
for c,(lo,hi) in enumerate([(.38,.98),(.37,.95),(.35,.90)]): c_col[:,:,c]=lo+(hi-lo)*bright
# a second fine wisp layer above that stretches as thin torn cirrus strands
cirk=np.clip((frac(106,22)-.44)*3.0,0,1)*np.clip((elev-.30)/.45,0,1)*.34*np.clip(np.minimum(u,1-u)*35.0,0,1)
c_col2=np.array([.83,.87,.90]); sky += cirk[...,None]*c_col2[None,None,:]*.50
# composite clouds; more opaque at belt centres, feathered shoulders
a=dens*1.0
sky = sky*(1-a[...,None]) + c_col*a[...,None]
# near horizon, dense warm haze veil hides sharp cloud bottoms (atmospheric extinction)
haze=np.exp(-((elev-.08)/.10)**2)*.55
sky = sky*(1-haze[...,None]) + np.array([.86,.72,.54])[None,None,:]*haze[...,None]*.55
# extra dimming toward top corners & soft stylised not-oversaturated palette
sky=np.clip(sky,0,1)
# subtle film-like uneven luminance in sky (never a clean airbrush)
lum=1.0+(rng.random((H,64))*.04-.02)[:, :].repeat(W//64,axis=1)
sky=sky*lum[...,None]
arr=np.clip(sky*255,0,255).astype(np.uint8)
Image.fromarray(arr,'RGB').save(os.path.join(OUT,'sky_equirect_4096.png'))
print('SKY_SAVED',os.path.join(OUT,'sky_equirect_4096.png'),os.path.getsize(os.path.join(OUT,'sky_equirect_4096.png')))
