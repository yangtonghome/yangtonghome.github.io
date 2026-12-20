# -*- coding: utf-8 -*-
import os, numpy as np, random
from PIL import Image, ImageDraw, ImageFont
ROOT='/Users/yang/Downloads/清明上河图'; OUT=os.path.join(ROOT,'assets','signs'); BRUSH=os.path.join(ROOT,'assets','fonts','Bakudai-Regular.ttf'); KAI=os.path.join(ROOT,'assets','fonts','LXGWWenKaiTC-Regular.ttf')
def fbm(w,h,seed,octaves=5,base=4):
    rng=np.random.default_rng(seed); acc=np.zeros((h,w),dtype=np.float32); amp=1.0; norm=0.0
    for o in range(octaves):
        gw=max(2,int(base*(2**o))); gh=max(2,int(base*h/w*2**o)); sm=rng.normal(0,0.7,(gh,gw)).astype(np.float32)
        xi=np.linspace(0,gw-1,w); yi=np.linspace(0,gh-1,h); x0=np.floor(xi).astype(int); x1=np.minimum(x0+1,gw-1); tx=(xi-x0)[None,:]; y0=np.floor(yi).astype(int); y1=np.minimum(y0+1,gh-1); ty=(yi-y0)[:,None]
        r0=sm[y0,:]; r1=sm[y1,:]; b=r0[:,x0]*(1-tx)+r0[:,x1]*tx; t=r1[:,x0]*(1-tx)+r1[:,x1]*tx; layer=b*(1-ty)+t*ty; acc+=layer*amp; norm+=amp; amp*=0.55
    return acc/norm
def cscale(v,lo,hi):
    t=np.clip((v+1)*.5,0,1); return np.array(lo)[None,None,:]+(np.array(hi)-np.array(lo))[None,None,:]*t[...,None]
def wood(w,h,seed,pal):
    n1=fbm(w,h,seed,4,3); n2=fbm(w,h,seed+17,4,8); y=np.linspace(0,1,h)[:,None]; ph=2.4*np.sin(1.7*y+.4*n1)+7*y; g=.45*np.sin(ph*5+1.5*n2)+.18*np.sin(ph*13); v=.55*n1+.38*n2+.35*g
    palmap={'umber':((.045,.022,.013),(.30,.16,.075)),'dark':((.028,.018,.013),(.15,.085,.046)),'parchment':((.45,.39,.29),(.69,.60,.44))}
    lo,hi=palmap.get(pal,palmap['umber']); return np.clip(cscale(v,lo,hi),0,1)
def cloth(w,h,seed,pal):
    n=fbm(w,h,seed,4,5); n2=fbm(w,h,seed+7,3,12); yy=np.arange(h)[:,None]; xx=np.arange(w)[None,:]; wv=.5+.25*np.sin(xx*2.3)*np.sin(yy*2.3)+.2*np.sin((xx+yy)*.9)
    pm={'madder':((.22,.055,.032),(.43,.13,.075)),'indigo':((.025,.050,.085),(.12,.19,.26)),'ochre':((.35,.22,.095),(.62,.43,.21)),'hemp':((.35,.29,.20),(.58,.50,.36)),'jade':((.08,.17,.13),(.24,.36,.28)),'vermilion':((.33,.075,.04),(.55,.18,.085))}; lo,hi=pm.get(pal,pm['hemp']); t=np.clip(.65+.45*n+.25*(wv-.5)+.3*n2,0,1); return np.clip(np.array(lo)[None,None,:]+(np.array(hi)-np.array(lo))[None,None,:]*t[...,None],0,1)
def img(a): return Image.fromarray(np.clip(a*255,0,255).astype(np.uint8),'RGB')
def mask(text,w,h,fs,vertical=False,seed=0):
    m=Image.new('L',(w,h),0); d=ImageDraw.Draw(m); f=ImageFont.truetype(BRUSH,fs)
    if not vertical:
        b=d.textbbox((0,0),text,font=f); tw=b[2]-b[0];
        if tw>w*.9: fs=int(fs*w*.9/tw); f=ImageFont.truetype(BRUSH,fs); b=d.textbbox((0,0),text,font=f); tw=b[2]-b[0]
        th=b[3]-b[1]; d.text(((w-tw)//2-b[0],(h-th)//2-b[1]),text,font=f,fill=255)
    else:
        chars=list(text); n=len(chars); top=int(h*.10); bot=int(h*.10); cell=(h-top-bot)/n
        for i,c in enumerate(chars):
            fs=int(min(fs,cell*.88)); sub=ImageFont.truetype(BRUSH,fs); bb=sub.getbbox(c); cw=bb[2]-bb[0]; ch=bb[3]-bb[1]
            if cw>w*.78: fs=int(fs*w*.78/cw); sub=ImageFont.truetype(BRUSH,fs); bb=sub.getbbox(c); cw=bb[2]-bb[0]; ch=bb[3]-bb[1]
            d.text(((w-cw)//2-bb[0], int(top+i*cell+(cell-ch)/2)-bb[1]),c,font=sub,fill=255)
    a=np.array(m,dtype=np.float32)/255; e=fbm(w,h,4000+seed,4,7); a=np.clip(a*(.80+.30*np.clip(e+.4,0,1)),0,1); rng=np.random.default_rng(seed+91); a[rng.random((h,w))<.015]*=.3; return np.array(Image.fromarray(np.clip(a*255,0,255).astype(np.uint8)),dtype=np.float32)/255
def compose(bg,text,ink,vertical=False,fs=None,deco=True,seal=False,seed=0):
    h,w=bg.shape[:2]
    if fs is None: fs=int(h*.55) if not vertical else int(w*.7)
    m=mask(text,w,h,fs,vertical,seed); sh=np.roll(m,1,axis=0)*.20; ia=np.clip(m*.94+sh*.4,0,1); a=bg*(1-ia[...,None])+np.array(ink)[None,None,:]*ia[...,None]; im=img(a)
    d=ImageDraw.Draw(im,'RGBA')
    if deco:
        d.rectangle([int(w*.035),int(h*.07),int(w*.965),int(h*.93)],outline=(40,26,16,150),width=max(2,w//240)); d.rectangle([int(w*.05),int(h*.12),int(w*.95),int(h*.88)],outline=(120,78,35,80),width=max(1,w//420))
        for cx in(.07,.93):
            for cy in (.11,.89):
                px,py=int(w*cx),int(h*cy); r=max(3,min(w,h)//60); d.ellipse([px-r,py-r,px+r,py+r],fill=(65,48,32,190))
        if seal:
            sq=max(18,int(h*.15)); sx=int(w*.90)-sq; sy=int(h*.87)-sq; d.rectangle([sx,sy,sx+sq,sy+sq],fill=(150,45,26,210),outline=(90,24,14,200)); kf=ImageFont.truetype(KAI,max(8,int(sq*.42))); d.text((sx+sq//2,sy+sq//2),'印',font=kf,fill=(246,230,205,225),anchor='mm')
    a=np.array(im,dtype=np.float32)/255; sc=fbm(w,h,seed+1500,3,9); dust=np.clip((sc-.2)*.30,0,.22); a=a*(1-dust[...,None]*.5)+np.array([.25,.20,.14])[None,None,:]*dust[...,None]*.5; out=img(np.clip(a,0,1)); dd=ImageDraw.Draw(out,'RGBA'); rng=random.Random(seed)
    for _ in range(3 if not vertical else 4):
        x0=rng.randint(0,w-1); y0=rng.randint(0,h-1); pts=[(x0,y0)];
        for k in range(rng.randint(2,5)): pts.append((pts[-1][0]+rng.randint(-w//30,w//30),pts[-1][1]+rng.randint(-h//12,h//12)))
        dd.line(pts,fill=(20,14,10,110),width=max(1,w//500))
    return out
def hb(name,slug,pal,ink,seed,ratio=4.2,prefix='sign'):
    n=len(name); w=1024 if n<=4 else (1280 if n<=6 else 1536); h=int(w/ratio); bg=wood(w,h,seed,pal); im=compose(bg,name,ink,False,seed=seed); fn=os.path.join(OUT,f'{prefix}_{slug}.png'); im.save(fn); return fn
def vb(name,slug,pal,ink,seed):
    n=len(name); w=384; h=max(768,192*n); bg=wood(w,h,seed,pal); im=compose(bg,name,ink,True,fs=int(w*.64),deco=True,seal=True,seed=seed); fn=os.path.join(OUT,f'vsign_{slug}.png'); im.save(fn); return fn
def square(name,slug,pal,ink,seed):
    w=h=512; bg=wood(w,h,seed,pal); im=compose(bg,name,ink,False,fs=int(h*.74),deco=True,seal=False,seed=seed); fn=os.path.join(OUT,f'sq_{slug}.png'); im.save(fn); return fn
def flag(name,slug,seed,w=540,h=1600):
    n=5; band=w/n; base=np.empty((h,w,3),dtype=np.float32)
    for b in range(n):
        x0=int(b*band); x1=int((b+1)*band) if b<n-1 else w; cols=cloth(x1-x0,h,seed+40*b,'indigo' if b%2==0 else 'hemp');
        if b%2==1: cols=cols*.68+np.array([.55,.56,.52])[None,None,:]*.32
        base[:,x0:x1,:]=cols
    hem=np.array([.15,.12,.08])[None,None,:]; base[:int(h*.06)]=base[:int(h*.06)]*.75+hem*.25; base[int(h*.94):]=base[int(h*.94):]*.75+hem*.25
    im=compose(base,name,(.06,.05,.04),True,fs=int(w*.40),deco=False,seed=seed)
    d=ImageDraw.Draw(im,'RGBA')
    for x in (band,2*band,3*band,4*band): d.line([(x,0),(x,h)],fill=(20,16,12,90),width=2)
    d.ellipse([w*.08,h*.07,w*.14,h*.07+12],fill=(160,135,100,160));
    for kk in range(18): d.line([(w*.12+kk*10,int(h*.98)-kk*3),(w*.12+kk*10+4,int(h*.98)-kk*3+6)],fill=(20,15,10,90),width=1)
    fn=os.path.join(OUT,f'flag_{slug}.png'); im.save(fn); return fn
def banner(name,slug,pal,ink,seed,w=480,h=1300):
    base=cloth(w,h,seed,pal); im=compose(base,name,ink,True,fs=int(w*.65),deco=False,seed=seed); d=ImageDraw.Draw(im,'RGBA'); d.line([(w*.06,0),(w*.06,h)],fill=(15,10,8,80),width=3); d.line([(w*.94,0),(w*.94,h)],fill=(15,10,8,80),width=3); fn=os.path.join(OUT,f'banner_{slug}.png'); im.save(fn); return fn
AH=[('正店','zhengdian',('dark',(.90,.66,.30))),('孫記','sunji',('umber',(.88,.66,.30))),('香醪','xianglao',('dark',(.85,.64,.30))),('十千','shiqian',('dark',(.90,.67,.32))),('腳店','jiaodian',('umber',(.88,.75,.52))),('天之','tianzhi',('umber',(.85,.65,.30))),('美祿','meilu',('umber',(.85,.65,.30))),('沉檀丸散香鋪','liu_xiang',('dark',(.88,.75,.52))),('王家紙馬','wang_jiama',('umber',(.88,.75,.52))),('久住王員外家','wang_yuanwai_inn',('umber',(.88,.75,.52))),('久住曹二','caoer',('umber',(.88,.75,.52))),('楊家應症','yangyingzheng',('umber',(.88,.75,.52))),('解','jie',('dark',(.93,.72,.32))),('飲子','yinzi',('umber',(.88,.75,.52))),('香飲子','xiangyinzi',('dark',(.85,.64,.30))),('神課','shenke',('umber',(.88,.75,.52))),('看命','kanming',('umber',(.88,.75,.52))),('決疑','jueyi',('dark',(.85,.64,.30))),('胡餅','hubing',('umber',(.88,.75,.52))),('果子','guozi',('umber',(.88,.75,.52))),('鮮魚','xianyu',('dark',(.85,.64,.30))),('肉','rou',('umber',(.88,.75,.52)))]
for i,(nm,sl,(p,ik)) in enumerate(AH): hb(nm,sl,p,ik,500+i,5.8 if len(nm)>5 else 4.2)
AV=[('正店','zhengdian',(.86,.64,.28)),('香醪','xianglao',(.86,.64,.28)),('十千','shiqian',(.88,.66,.30)),('腳店','jiaodian',(.88,.66,.30)),('天之','tianzhi',(.88,.75,.52)),('美祿','meilu',(.88,.75,.52)),('劉家上色沉檀揀香','liu_incense',(.88,.75,.52)),('王家紙馬','wang_jiama',(.88,.75,.52)),('久住王員外家','wang_yuanwai_inn',(.88,.75,.52)),('治酒所傷真方集香丸','zhijiu',(.88,.75,.52)),('太醫出丸醫腸胃病','taimai',(.88,.75,.52)),('五勞七傷','wulao',(.88,.75,.52)),('楊家應症','yangyingzheng',(.88,.75,.52))]
for i,(nm,sl,ik) in enumerate(AV): vb(nm,sl,'umber' if i%2 else 'dark',ik,560+i)
for ch,roman in [('趙','zhao'),('太','tai'),('丞','cheng'),('家','jia')]: square(ch,'zhaotai_'+roman,'dark',(.90,.68,.30),600+ord(ch))
square('門','men_sq','dark',(.88,.66,.30),650)
flag('孫羊店','sunyangdian',701,540,1700); flag('新酒','xinjiu',702,520,1250); flag('小酒','xiaojiu',703,520,1250)
banner('飲子','yinzi','hemp',(.88,.75,.52),704,420,1100); banner('香飲子','xiangyinzi','ochre',(.88,.75,.52),705,420,1150); banner('解','jie','madder',(.94,.82,.60),706,420,1100)
print('AUTH FILES', len(os.listdir(OUT)))