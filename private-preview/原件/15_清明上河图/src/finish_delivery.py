#!/usr/bin/env python3
# finish_delivery.py -- verify 1440 frames, copy hero stills, build contact sheet, encode 4K 60s MP4, write QA ledger
import os, sys, json, time, subprocess, hashlib, shutil
from PIL import Image, ImageDraw, ImageFont
ROOT='/Users/yang/Downloads/清明上河图'
FRAMES=os.path.join(ROOT,'delivery','frames')
STILLS=os.path.join(ROOT,'delivery','stills')
OUT=os.path.join(ROOT,'delivery','qingming_bianjing_60s_4k.mp4')
FFMPEG='/Users/yang/Library/Python/3.9/lib/python/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1'

def verify_frames():
    missing=[]; small=[]; bad=[]; total=0
    for n in range(1,1441):
        p=os.path.join(FRAMES,'frame_%04d.png'%n)
        if not os.path.isfile(p): missing.append(n); continue
        sz=os.path.getsize(p); total+=sz
        if sz<2_000_000: small.append((n,sz))
    if missing:
        print('MISSING',missing[:30], 'count',len(missing)); raise SystemExit(2)
    # spot-check PNG dimensions on every 48th frame (plus endpoints)
    check=[1,45,132,133,276,277,432,433,588,589,780,781,936,937,1068,1069,1224,1225,1308,1309,1440]+list(range(48,1441,48))
    for n in sorted(set(check)):
        im=Image.open(os.path.join(FRAMES,'frame_%04d.png'%n))
        if im.size!=(3840,2160): bad.append((n,im.size))
    print('FRAMES_OK',1440,'total_GB',round(total/1e9,2),'small',len(small),'bad_dim',bad)
    return {'frames':1440,'missing':len(missing),'bad_dimensions':bad,'total_bytes':total}

def copy_stills():
    os.makedirs(STILLS,exist_ok=True)
    picks=[
      (45,'01_C1_晨雾春郊_王马纸店与炭车.png'),
      (250,'02_C2_汴河漕运码头_漕船与桥影.png'),
      (432,'03_C3_甲板生活痕迹_卷缆锅灶陶碗.png'),
      (530,'04_C4_虹桥显现_十千腳店与新酒幡.png'),
      (675,'05_C5_桥下放桅货船与桥市.png'),
      (840,'06_C6_北岸街市_蒸笼吊货伞棚与烟火.png'),
      (1040,'07_C7_夯土城垣与单檐木构门楼_門匾.png'),
      (1130,'08_C8_入城_孙羊正店彩楼欢门与正店牌.png'),
      (1224,'09_C8_赵太丞家四方牌与药方立牌.png'),
      (1268,'10_C9_午后暖阳_内城屋脊与夯土门楼.png'),
      (1440,'11_C10_高空全景_汴京一图.png'),
    ]
    for n,fn in picks:
        src=os.path.join(FRAMES,'frame_%04d.png'%n); dst=os.path.join(STILLS,fn); shutil.copyfile(src,dst)
    print('STILLS',len(picks))
    return picks

def contact_sheet(picks):
    W,H=1920,1280; cols=4; rows=3; margin=18; cap=46
    sheet=Image.new('RGB',(W,H),(22,18,14)); d=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype('/Users/yang/Downloads/清明上河图/assets/fonts/LXGWWenKaiTC-Regular.ttf',24)
    except Exception: font=ImageFont.load_default()
    # compute tiles equal
    tw=(W-2*margin-(cols-1)*8)//cols; th=(H-2*margin-(rows-1)*8-rows*cap)//rows
    for i,(n,fn) in enumerate(picks[:cols*rows]):
        r=i//cols; c=i%cols; x=margin+c*(tw+8); y=margin+r*(th+cap+8)
        im=Image.open(os.path.join(FRAMES,'frame_%04d.png'%n)).convert('RGB'); im.thumbnail((tw,th),Image.Resampling.LANCZOS)
        sheet.paste(im,(x,y))
        label=fn.split('.png')[0].replace('_',' · ',2)
        d.text((x+4,y+th+8),label,fill=(235,226,207),font=font)
    sheet.save(os.path.join(STILLS,'contact_sheet_1920.jpg'),quality=90,subsampling=0)
    print('CONTACT_SHEET',os.path.join(STILLS,'contact_sheet_1920.jpg'))

def encode():
    if not os.path.isfile(FFMPEG): raise SystemExit('ffmpeg missing: '+FFMPEG)
    cmd=[FFMPEG,'-hide_banner','-y','-framerate','24','-start_number','1','-i',os.path.join(FRAMES,'frame_%04d.png'),
         '-c:v','libx264','-preset','slow','-crf','16','-profile:v','high','-level','5.1','-pix_fmt','yuv420p','-r','24','-movflags','+faststart',OUT]
    print('ENCODING...',flush=True); t0=time.time()
    with open(os.path.join(ROOT,'logs','encode.log'),'w') as lg:
        rc=subprocess.call(cmd,stdout=lg,stderr=lg)
    print('ENCODE_EXIT',rc,'seconds',round(time.time()-t0,1),'size_MB',round(os.path.getsize(OUT)/1048576,2) if os.path.isfile(OUT) else None,flush=True)
    if rc!=0: print(open(os.path.join(ROOT,'logs','encode.log')).read()[-2000:]); raise SystemExit(rc)
    return rc

def verify_video():
    cmd=[FFMPEG,'-hide_banner','-i',OUT,'-map','0:v:0','-f','null','-']
    p=subprocess.run(cmd,capture_output=True,text=True)
    txt=p.stderr
    open(os.path.join(ROOT,'logs','ffmpeg_verify.log'),'w').write(txt)
    lines=[l for l in txt.splitlines() if any(k in l for k in ('Duration:','Stream #0:0','frame=','3840x2160','24 fps'))]
    print('VERIFY', ' | '.join(lines[-6:]))
    return lines

def main():
    qa=verify_frames(); picks=copy_stills(); contact_sheet(picks)
    enc=encode(); ver=verify_video()
    manifest=json.load(open(os.path.join(ROOT,'delivery','final_frames_manifest.json'))) if os.path.isfile(os.path.join(ROOT,'delivery','final_frames_manifest.json')) else {}
    ledger={'completed_at':time.strftime('%Y-%m-%d %H:%M:%S'),'finish':'graded frames via src/film_grade.py; raw render metadata is in renders/final_raw/w*/ (not in graded delivery/frames)','frames_manifest':manifest,'audit_gate':'docs/realism_audit/SUMMARY.md — R0..R4; latest R4: 0/5 REAL accepted (S1 4.3 FAKE, S2 5.1, S3 5.0, S4 6.3, S5 4.7) — NOT CERTIFIED PASS','master':os.path.join(ROOT,'delivery','qingming_bianjing_master.blend'),'master_bytes':os.path.getsize(os.path.join(ROOT,'delivery','qingming_bianjing_master.blend')),'frames':qa,'video':OUT,'video_bytes':os.path.getsize(OUT),'video_sha256':hashlib.sha256(open(OUT,'rb').read()).hexdigest(),'encode_exit':enc,'ffmpeg_verify_lines':ver,'stills':picks,'contact_sheet':os.path.join(STILLS,'contact_sheet_1920.jpg')}
    open(os.path.join(ROOT,'delivery','final_qa.json'),'w').write(json.dumps(ledger,ensure_ascii=False,indent=2))
    print('FINAL_QA_WRITTEN')

if __name__=='__main__': main()
