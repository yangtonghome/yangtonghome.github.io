# make_audit_sheets.py -- extract segment evidence sheets from the first delivered 4K film frames for independent authenticity judges
import os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT='/Users/yang/Downloads/清明上河图'; FR=os.path.join(ROOT,'delivery','frames'); OUT=os.path.join(ROOT,'renders','audit_r1'); os.makedirs(OUT,exist_ok=True)
font='/Users/yang/Downloads/清明上河图/assets/fonts/LXGWWenKaiTC-Regular.ttf'
segments=[
 ('segment_1_rural_convoy','S1 乡郊—漕运码头 (C1–C2, f1–276)',[45,100,130,160,200,240,260,276]),
 ('segment_2_boat_bridge','S2 甲板—虹桥—桥下货船 (C3–C5, f277–780)',[300,360,405,432,470,530,588,618,665,705,760,780]),
 ('segment_3_north_market','S3 北岸街市—摊位—店面 (C6, f781–936)',[781,800,815,835,860,885,910,936]),
 ('segment_4_gate_city_clinics','S4 城门—入城—孙羊—药铺 (C7–C8, f937–1224)',[950,1000,1040,1068,1085,1115,1130,1160,1200,1224]),
 ('segment_5_aerial_panorama','S5 午后升镜—高空全景 (C9–C10, f1225–1440)',[1235,1255,1270,1290,1310,1340,1380,1410,1440]),
]
def sheet(name,title,frames):
    cols=4; rows=(len(frames)+cols-1)//cols; tw=480; th=270; cap=34; m=14; W=cols*(tw+8)+2*m; H=rows*(th+cap+8)+2*m+26
    im=Image.new('RGB',(W,H),(20,17,12)); d=ImageDraw.Draw(im); f=ImageFont.truetype(font,22); ft=ImageFont.truetype(font,30)
    d.text((m,8),title,fill=(236,221,190),font=ft)
    for i,fr in enumerate(frames):
        r=i//cols;c=i%cols; x=m+c*(tw+8); y=26+m+r*(th+cap+8)
        ic=Image.open(os.path.join(FR,'frame_%04d.png'%fr)).convert('RGB'); ic.thumbnail((tw,th),Image.Resampling.LANCZOS); im.paste(ic,(x,y))
        d.text((x+4,y+th+5),'f%04d'%fr,fill=(228,216,190),font=f)
    path=os.path.join(OUT,name+'.jpg'); im.save(path,quality=92,subsampling=0); print(path,W,H,len(frames))
for n,t,fs in segments: sheet(n,t,fs)
