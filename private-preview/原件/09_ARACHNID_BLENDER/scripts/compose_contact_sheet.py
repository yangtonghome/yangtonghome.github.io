from PIL import Image, ImageDraw, ImageFont
import os
d='/Users/yang/Downloads/blender测试/spider_run/checks'
names=[('qc_tile_hero3q','01  HERO 3/4 — final studio framing'),('qc_tile_front','02  FRONT ELEVATION — symmetry & grounding'),('qc_tile_rear3q','03  REAR 3/4 — cowl, arms, hub mechanics'),('qc_tile_top','04  TOP PLAN — six-limb layout & clearance')]
canvas=Image.new('RGB',(1920,1080),(18,15,12))
for i,(nm,label) in enumerate(names):
    im=Image.open(os.path.join(d,nm+'.png')).convert('RGB').resize((960,540),Image.Resampling.LANCZOS)
    x=(i%2)*960; y=(i//2)*540
    canvas.paste(im,(x,y))
    dr=ImageDraw.Draw(canvas,'RGBA')
    try: font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',18)
    except Exception: font=ImageFont.load_default()
    tb=dr.textbbox((0,0),label,font=font); tw=tb[2]-tb[0]; th=tb[3]-tb[1]
    px=x+22; py=y+540-34-th-10
    dr.rectangle([px-10,py-7,px+tw+12,py+th+7], fill=(12,10,8,168))
    dr.text((px,py),label,font=font,fill=(255,236,210,235))
# subtle internal dividers
dr=ImageDraw.Draw(canvas)
dr.line([(0,540),(1920,540)], fill=(20,17,14), width=4)
dr.line([(960,0),(960,1080)], fill=(20,17,14), width=4)
out='/Users/yang/Downloads/blender测试/spider_run/renders/arachnid_qc_contact_sheet.png'
canvas.save(out, optimize=True)
print('COMPOSED',out,canvas.size,os.path.getsize(out))