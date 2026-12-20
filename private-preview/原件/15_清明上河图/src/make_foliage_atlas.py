#!/usr/bin/env python3
# make_foliage_atlas.py -- 4x4 photographic leaf-card atlases (RGBA cutouts) for willow, broadleaf, peach, bamboo, reed & grass
import os, numpy as np, random, math
from PIL import Image, ImageDraw, ImageFilter
ROOT='/Users/yang/Downloads/清明上河图'; OUT=os.path.join(ROOT,'assets','veg'); os.makedirs(OUT,exist_ok=True)
T=512; N=4; AS=T*N

def leaf_mask(kind,seed):
    rng=random.Random(seed); m=Image.new('L',(T,T),0); d=ImageDraw.Draw(m)
    # axes: base left ~x0, tip right ~x1; slight natural bend/slant
    if kind=='willow': x0,x1=34,478; wmax=rng.uniform(74,108); bend=rng.uniform(-14,14); power=.88
    elif kind=='broad': x0,x1=42,468; wmax=rng.uniform(150,224); bend=rng.uniform(-18,18); power=.74
    elif kind=='peach': x0,x1=35,470; wmax=rng.uniform(96,150); bend=rng.uniform(-6,10); power=.8
    elif kind=='bamboo': x0,x1=28,482; wmax=rng.uniform(48,74); bend=rng.uniform(-10,10); power=.85
    elif kind=='reed': x0,x1=24,487; wmax=rng.uniform(35,56); bend=rng.uniform(-14,14); power=.9
    else: x0,x1=24,487; wmax=rng.uniform(31,53); bend=rng.uniform(-16,16); power=.9
    n=26; top=[]; bot=[]
    for i in range(n+1):
        t=i/n; xx=x0+(x1-x0)*t;
        # lanceolate/ovate width profile with pointed tip; willow strongest mid, peach broad at .45
        base=.22 if kind in ('willow','bamboo','reed') else .25
        prof=base + (1-base)*(math.sin(math.pi*min(1,t*.95))**power)
        if kind=='peach': prof*=0.6+0.4*math.sin(math.pi*t*.9)
        ww=wmax*prof*rng.uniform(.96,1.04); yc=T/2 + bend*math.sin(math.pi*t*1.2) + rng.uniform(-3,3)
        top.append((xx, yc-ww)); bot.append((xx, yc+ww))
    pts=top+bot[::-1]; d.polygon(pts,fill=255)
    # slight edge softness; atlases are sampled at high pixel density
    return m.filter(ImageFilter.GaussianBlur(rng.uniform(.55,1.1)))

def make_tile(kind,seed):
    rng=random.Random(seed+500); m=np.array(leaf_mask(kind,seed),dtype=np.float32)/255.0
    # colors: subdued spring foliage, not neon game-green; dry/anthocyanin variation
    palettes={
       'willow':[(.22,.30,.12),(.28,.36,.16),(.35,.40,.20),(.28,.32,.15),(.21,.27,.11)],
       'broad':[(.20,.28,.10),(.26,.33,.14),(.33,.34,.18),(.24,.25,.13),(.36,.33,.23)],
       'peach':[(.74,.49,.40),(.83,.58,.50),(.88,.64,.56),(.72,.47,.39),(.92,.68,.58)],
       'bamboo':[(.20,.27,.10),(.26,.32,.13),(.31,.34,.16),(.23,.28,.12),(.35,.34,.21)],
       'reed':[(.30,.28,.12),(.34,.30,.15),(.24,.27,.11),(.38,.33,.19),(.32,.25,.14)],
       'grass':[(.18,.24,.09),(.25,.29,.13),(.31,.30,.15),(.32,.25,.14),(.22,.20,.10)],
    }
    base=palettes[kind][seed%len(palettes[kind])]; rngnp=np.random.default_rng(seed*3+7)
    yy=np.linspace(0,1,T)[:,None]; xx=np.linspace(0,1,T)[None,:]
    col=np.array(base)[None,None,:]+np.array([.03,.035,.02])[None,None,:]*np.sin(np.pi*yy)*.45
    col=col*(0.92+0.16*rngnp.random((T,T)))[...,None]
    # midrib & side veins darkening and texture noise
    d=Image.new('L',(T,T),0); dd=ImageDraw.Draw(d)
    if kind=='broad':
        for k in range(9):
            x=90+int((k/8)*365); dd.line([(x,T//2-5),(x+18,T//2-2),(x+15,T//2+4)],fill=180,width=2)
        dd.line([(45,T//2),(250,T//2),(465,T//2)],fill=210,width=3)
    else:
        dd.line([(40,T//2),(250,T//2+int(rng.randrange(-2,3))),(470,T//2)],fill=210,width=3)
        for k in range(5):
            x=100+int((k/5)*320); dd.line([(x,T//2),(x+20,T//2-18),(x+30,T//2-28)],fill=120,width=2)
    v=np.array(d,dtype=np.float32)/255.0; col=np.clip(col*(1-v*.32)[...,None],0,1)
    # browning spots / insect holes & dry tips; alpha drops at holes
    holes=Image.new('L',(T,T),0); dh=ImageDraw.Draw(holes)
    for k in range(rng.randrange(2,6)):
        px=rng.randrange(70,T-40); py=T//2+rng.randrange(-60,60); rr=rng.randrange(3,9); dh.ellipse([px-rr,py-rr,px+rr,py+rr],fill=255)
    hm=np.array(holes,dtype=np.float32)/255.0; m=np.clip(m*(1-hm*0.95),0,1)
    # alpha base: allow delicate soft margins from blurred polygon, never solid card edges
    alpha=np.clip(m*0.94+.03,0,1)*255
    arr=np.zeros((T,T,4),dtype=np.uint8); arr[:,:,:3]=np.clip(col*255,0,255).astype(np.uint8); arr[:,:,3]=np.clip(alpha,0,255).astype(np.uint8)
    return Image.fromarray(arr,'RGBA')

for kind,fn in [('willow','atlas_willow.png'),('broad','atlas_broadleaf.png'),('peach','atlas_peach.png'),('bamboo','atlas_bamboo.png'),('reed','atlas_reed.png'),('grass','atlas_grass.png')]:
    atlas=Image.new('RGBA',(AS,AS),(0,0,0,0))
    for i in range(N*N):
        tile=make_tile(kind,i+7); atlas.paste(tile,((i%N)*T,(i//N)*T))
    atlas.save(os.path.join(OUT,fn)); print('ATLAS',fn,AS,os.path.getsize(os.path.join(OUT,fn)))
