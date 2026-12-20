#!/usr/bin/env python3
import os
from PIL import Image, ImageDraw, ImageFont
ROOT='/Users/yang/Downloads/清明上河图'; SRC=os.path.join(ROOT,'renders','realism_r5_eval_graded'); OUT=os.path.join(ROOT,'renders','audit_r4','round4'); os.makedirs(OUT,exist_ok=True)
font=os.path.join(ROOT,'assets','fonts','LXGWWenKaiTC-Regular.ttf')
segments=[
 ('segment_1_rural_convoy','R4 乡郊—漕运码头（C1–C2，候选帧15–270）',[15,45,105,150,205,250,270]),
 ('segment_2_boat_bridge','R4 甲板—虹桥—桥下货船（C3–C5，候选帧300–775）',[300,360,405,432,480,530,575,665,700,750,775]),
 ('segment_3_north_market','R4 北岸街市—摊位—店面（C6，候选帧790–935）',[790,810,840,865,900,920,935]),
 ('segment_4_gate_city_clinics','R4 城门—入城—孙羊—药铺（C7–C8，候选帧960–1224）',[960,1000,1040,1068,1090,1130,1160,1205,1224]),
 ('segment_5_aerial_panorama','R4 午后升镜—高空全景（C9–C10，候选帧1250–1440）',[1250,1280,1300,1330,1370,1410,1440]),
]
def sheet(name,title,frames):
    cols=4; rows=(len(frames)+cols-1)//cols; tw=480; th=270; cap=34; m=14; W=cols*(tw+8)+2*m; H=rows*(th+cap+8)+2*m+30
    im=Image.new('RGB',(W,H),(20,17,12)); d=ImageDraw.Draw(im); f=ImageFont.truetype(font,22); ft=ImageFont.truetype(font,28)
    d.text((m,8),title,fill=(236,221,190),font=ft)
    for i,fr in enumerate(frames):
        r=i//cols;c=i%cols; x=m+c*(tw+8); y=30+m+r*(th+cap+8)
        ic=Image.open(os.path.join(SRC,'ev_%04d.png'%fr)).convert('RGB'); ic.thumbnail((tw,th),Image.Resampling.LANCZOS); im.paste(ic,(x,y))
        d.text((x+4,y+th+5),'ev f%04d'%fr,fill=(228,216,190),font=f)
    path=os.path.join(OUT,name+'.jpg'); im.save(path,quality=92,subsampling=0); print(path,W,H,len(frames))
for n,t,fs in segments: sheet(n,t,fs)
