#!/usr/bin/env python3
# film_grade.py -- restrained photographic lens finish for rendered frames: highlight halation, mild vignette, subtle desaturation, fine temporal grain; no heavy LUT/filters.
import os, sys, glob, argparse, time
import numpy as np
from PIL import Image, ImageFilter

def grade_image(src_path, dst_path, frame=0):
    im=Image.open(src_path).convert('RGB'); w,h=im.size
    a=np.asarray(im,dtype=np.float32)/255.0
    # mild photographic desaturation and warm-lens channel bias (keeps AgX tonal range)
    lum=a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
    a=a*.93+lum[...,None]*.07
    a[:,:,0]*=1.004; a[:,:,2]*=.994
    # mild radial lens chromatic fringe (~0.1% at corners) from per-channel scale/crop
    def _rscale(ch,s):
        ww,hh=ch.size; nw=int(round(ww*s)); nh=int(round(hh*s)); rch=ch.resize((nw,nh),Image.Resampling.BICUBIC)
        l=(nw-ww)//2; t=(nh-hh)//2; return np.asarray(rch.crop((l,t,l+ww,t+hh)),dtype=np.float32)/255.0
    ar=np.asarray(im,dtype=np.float32)/255.0
    a[:,:,0]=_rscale(Image.fromarray(np.clip(ar[:,:,0]*255,0,255).astype(np.uint8),'L'),1.0009)
    a[:,:,2]=_rscale(Image.fromarray(np.clip(ar[:,:,2]*255,0,255).astype(np.uint8),'L'),.9992)
    # highlight halation: thresholded, downsampled warm glow (bright lanterns/sky edge only)
    hi=np.clip((lum-.76)*4.2,0,1)
    s=8; mask=Image.fromarray((np.clip(hi*255,0,255)).astype(np.uint8),'L').resize((max(1,w//s),max(1,h//s)),Image.Resampling.BILINEAR)
    mask=mask.filter(ImageFilter.GaussianBlur(radius=6.0))
    m=np.asarray(mask.resize((w,h),Image.Resampling.BICUBIC),dtype=np.float32)/255.0
    warm=np.array([1.0,.60,.34],dtype=np.float32)
    a += m[...,None]*warm[None,None,:]*.11
    # subtle radial vignette from the lens barrel falloff
    x=np.linspace(-1,1,w,dtype=np.float32)[None,:]; y=np.linspace(-1,1,h,dtype=np.float32)[:,None]
    r2=x*x*.85+y*y*.85
    v=1-.16*np.clip(r2,0,1)**1.2
    a*=v[...,None]
    # fine film grain: per-frame Gaussian luminance + tiny chroma; 0.9-1.2% RMS (not a texture overlay)
    rng=np.random.default_rng(9400+frame)
    g=rng.normal(0,.0095,(h,w)).astype(np.float32)
    c1=rng.normal(0,.004,(h,w)).astype(np.float32); c2=rng.normal(0,.004,(h,w)).astype(np.float32)
    a[:,:,0]+=g+c1; a[:,:,1]+=g+c2; a[:,:,2]+=g-c1*.5
    a=np.clip(a,0,1)
    out=np.zeros((h,w,3),dtype=np.uint8); out[:]=np.clip(a*255+.5,0,255).astype(np.uint8)
    Image.fromarray(out,'RGB').save(dst_path,optimize=False,compress_level=3)
    return dst_path

def grade_dir(src_dir,dst_dir):
    os.makedirs(dst_dir,exist_ok=True); t0=time.time(); files=sorted(glob.glob(os.path.join(src_dir,'*.png'))); n=0
    for p in files:
        name=os.path.splitext(os.path.basename(p))[0]; frame=int(''.join(ch for ch in name[::-1] if ch.isdigit())[::-1]) if any(ch.isdigit() for ch in name) else n
        grade_image(p,os.path.join(dst_dir,os.path.basename(p)),frame); n+=1
        if n%8==0: print('GRADED',n,'of',len(files),round(time.time()-t0,1),flush=True)
    print('GRADE_DONE',n,'seconds',round(time.time()-t0,1))

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--src',required=True); ap.add_argument('--dst',required=True)
    a=ap.parse_args(); grade_dir(a.src,a.dst)
