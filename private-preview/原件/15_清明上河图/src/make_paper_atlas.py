#!/usr/bin/env python3
# make_paper_atlas.py -- aged woodblock-printed paper-goods sheet atlas (RGBA, frayed edges, ink borders, seals, stains)
import os, numpy as np, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT='/Users/yang/Downloads/清明上河图'; OUT=os.path.join(ROOT,'assets','paper'); os.makedirs(OUT,exist_ok=True)
FONT='/Users/yang/Downloads/清明上河图/assets/fonts/LXGWWenKaiTC-Regular.ttf'
T=512; N=4; AS=T*N
texts=['紙馬','王家紙','清明','祈福','春紙','紙貨','壽','香']
def make_tile(i):
    rng=random.Random(431+i*17); bgc=rng.choice([(.67,.57,.42),(.72,.62,.47),(.62,.53,.39),(.58,.50,.38),(.70,.61,.45)])
    arr=np.zeros((T,T,4),dtype=np.uint8)
    # ragged hand-cut paper silhouette: inset from tile edges with torn irregular border
    mask=Image.new('L',(T,T),0); d=ImageDraw.Draw(mask)
    # hand-folded rectangular printed sheet with frayed edges and torn corners (not a circular coaster)
    pts=[]
    for k in range(10): pts.append((22+rng.uniform(0,4)+k*46, 14+rng.uniform(-4,5)))
    for k in range(10): pts.append((496-rng.uniform(-3,4), 16+k*46+rng.uniform(-4,5)))
    for k in range(10): pts.append((488-k*46+rng.uniform(-4,2), 496-rng.uniform(-4,5)))
    for k in range(10): pts.append((16+rng.uniform(-2,4), 490-k*46+rng.uniform(-5,4)))
    # irregular nicks torn out of corners/sides: inset a few pixels from the polygon edges
    pts[0]=(44+rng.uniform(0,8),32+rng.uniform(0,8)); pts[9]=(444-rng.uniform(0,10),28+rng.uniform(0,10)); pts[20]=(450-rng.uniform(0,8),474-rng.uniform(0,10)); pts[29]=(32+rng.uniform(0,8),464+rng.uniform(0,8))
    d.polygon(pts,fill=255); mask=mask.filter(ImageFilter.GaussianBlur(.4)); m=np.asarray(mask,dtype=np.float32)/255
    yy=np.linspace(0,1,T)[:,None]; xx=np.linspace(0,1,T)[None,:]
    base=np.full((T,T,3),bgc,dtype=np.float32)*(1.0+0.05*np.sin(xx*3.0)[...,None])
    rngnp=np.random.default_rng(i*3+9); grain=rngnp.random((T,T)); arr[:,:,:3]=np.clip((base*(.88+.22*grain[...,None]))*255,0,255).astype(np.uint8)
    im=Image.fromarray(arr[:,:,:3],'RGB'); zd=ImageDraw.Draw(im)
    ink=tuple(int(v*255) for v in rng.choice([(.42,.21,.15),(.33,.24,.17),(.16,.14,.12),(.48,.33,.20)])); ink2=tuple(int(v*255) for v in rng.choice([(.30,.19,.14),(.22,.24,.13)]))
    # woodblock frame: double ruled border, corner rosettes, local registration off-register print
    for inset,w in [(30,rng.choice([4,5,6])),(42,2)]:
        zd.rectangle([inset+int(rng.uniform(-3,3)),inset+int(rng.uniform(-3,3)),T-inset+int(rng.uniform(-3,3)),T-inset+int(rng.uniform(-3,3))],outline=ink,width=w)
    # centre motifs: coiled cloud/ingot/peony medallion varied per sheet
    cx=T/2; cy=T/2
    for k in range(5+rng.randrange(4)):
        r=k*8+rng.randrange(8); th=rng.uniform(0,math.pi*2); sx=cx+math.cos(th)*r; sy=cy+math.sin(th)*r
        zd.ellipse([sx-r*.5,sy-r*.5,sx+r*.5,sy+r*.5],outline=ink,width=rng.choice([2,3,4]))
    # closed rosette / coin medallions (NO open C-arcs or isolated I-strokes: those accidentally read as stray Latin 'ICC')
    for k in range(3):
        x0=rng.randrange(90,410); y0=rng.randrange(90,400)
        for r in (18,30,42): zd.ellipse([x0-r,y0-r,x0+r,y0+r],outline=ink2,width=2)
        for a in range(8):
            th=a*math.pi/4
            zd.line([(x0+math.cos(th)*11,y0+math.sin(th)*11),(x0+math.cos(th)*16,y0+math.sin(th)*16)],fill=ink,width=2)
    # block-printed title in vermilion / black ink (no depictions of people or animals)
    txt=texts[i%len(texts)]; sz=rng.choice([44,48,52,56]); f=ImageFont.truetype(FONT,sz)
    xi=rng.choice([60,72,150]); yi=rng.choice([90,108]); zd.text((xi,yi),txt,font=f,fill=ink)
    # vermilion seal stamp with reversed-out character
    sx0=360+rng.randrange(18); sy0=350+rng.randrange(14); sw=88; sh=84; zd.rectangle([sx0,sy0,sx0+sw,sy0+sh],fill=(120,41,28))
    f2=ImageFont.truetype(FONT,42); zd.text((sx0+16,sy0+12),'記',font=f2,fill=(232,214,181))
    # thin vertical lines + ink smudges/stains to break clean vector look
    # only thin hatching strokes inside a bordered colophon block (no large solitary vertical strokes)
    xb=rng.randrange(280,390)
    for k in range(3):
        zd.line([(xb+k*7,120),(xb+k*7,180)],fill=ink,width=1)
    arr2=np.asarray(im,dtype=np.float32)/255.0
    # paper fold creases, damp tide stains and foxing, slightly uneven oil-based ink
    for k in range(rng.randrange(3,7)):
        px=rng.randrange(T); py=rng.randrange(T); rr=rng.randrange(20,70); g=np.exp(-(((np.arange(T)[:,None]-py)**2+(np.arange(T)[None,:]-px)**2)/(rr*rr*2))); arr2*= (1-.12*g[...,None])
    for k in range(rng.randrange(2,4)):
        yy0=rng.randrange(60,320); arr2[yy0:yy0+rng.randrange(1,3),:, :]*=.82
    arr[:,:,:3]=np.clip(arr2*255,0,255).astype(np.uint8)
    # alpha: near-solid paper interior with crumpled/frayed edge
    arr[:,:,3]=np.clip(m*252,0,255).astype(np.uint8)
    return Image.fromarray(arr,'RGBA')
atlas=Image.new('RGBA',(AS,AS),(0,0,0,0))
for i in range(N*N): atlas.paste(make_tile(i),((i%N)*T,(i//N)*T))
atlas.save(os.path.join(OUT,'paper_prints.png')); print('PAPER_ATLAS',os.path.join(OUT,'paper_prints.png'),os.path.getsize(os.path.join(OUT,'paper_prints.png')))
