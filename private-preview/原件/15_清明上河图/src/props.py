# props.py -- lanterns, banners, awnings, goods, shelving, steam and smoke
from common import *
from common import _new_pbr, _bsdf_set, _rgba
import math, random
from mathutils import Vector

# ---------- small wares ----------
def add_jar(acc, center, r=0.16, h=0.32, mat=CSTONE, lid=False, rope=False, seed=0):
    cx,cy,cz=center; rng=random.Random(seed); mi=acc._m(mat); base=len(acc.verts); n=14
    prof=[(0.03,0.62),(0.12,0.85),(0.38,1.0),(0.66,0.94),(0.84,0.72),(0.96,0.50),(1.0,0.54)]
    for zf,rf in prof:
        for k in range(n):
            th=2*PI*k/n+rng.uniform(-.05,.05); rr=r*rf*(1+rng.uniform(-.01,.01));
            acc.verts.append((cx+rr*math.cos(th), cy+rr*math.sin(th), cz+h*zf))
    for s in range(len(prof)-1):
        a=base+s*n; b=a+n
        for k in range(n):
            k2=(k+1)%n; f=(a+k,a+k2,b+k2,b+k); acc.faces.append(f); acc.fmat.append(mi); acc.sm.append(True)
    # bottom cap fan (order for downward normal not vital to closed silhouette)
    ci=len(acc.verts); acc.verts.append((cx,cy,cz+0.0))
    for k in range(n):
        acc.faces.append((ci,base+(k+1)%n,base+k)); acc.fmat.append(mi); acc.sm.append(True)
    # top cap/lid
    if lid:
        topz=cz+h*0.99; rl=r*0.55;
        acc.ellipsoid((cx,cy,topz+0.015),(rl,0.55*rl,0.03),mat,nu=14,nv=4,seed=seed+2)
    else:
        ci2=len(acc.verts); acc.verts.append((cx,cy,cz+h*.93));
        a=base+len(prof)*n-n;
        for k in range(n):
            acc.faces.append((ci2,a+(k+1)%n,a+k)); acc.fmat.append(mi); acc.sm.append(True)
    if rope:
        acc.torus((cx,cy,cz+h*.62),r*1.02,0.016,axis='Z',mat=ROPE,major_seg=14,minor_seg=4)

def add_bowl(acc, center, r=0.12, mat=CWHT, soup=None, depth=0.55, seed=0):
    cx,cy,cz=center; mi=acc._m(mat); base=len(acc.verts); n=14; hh=r*depth*1.1
    prof=[(0.0,0.35),(0.12,0.62),(0.45,0.92),(0.85,1.0),(1.0,0.97)]
    for zf,rf in prof:
        for k in range(n):
            th=2*PI*k/n; acc.verts.append((cx+r*rf*math.cos(th), cy+r*rf*math.sin(th), cz+hh*zf))
    for s in range(len(prof)-1):
        a=base+s*n; b=a+n
        for k in range(n):
            k2=(k+1)%n; f=(a+k,a+k2,b+k2,b+k); acc.faces.append(f); acc.fmat.append(mi); acc.sm.append(True)
    # bottom
    ci=len(acc.verts); acc.verts.append((cx,cy,cz));
    for k in range(n): acc.faces.append((ci,base+(k+1)%n,base+k)); acc.fmat.append(mi); acc.sm.append(True)
    if soup:
        ms=acc._m(soup); sm=len(acc.verts); smi=len(acc.faces)
        spts=[(cx,cy,cz+hh*0.88)] + [(cx+r*0.86*math.cos(2*PI*k/n), cy+r*0.86*math.sin(2*PI*k/n), cz+hh*0.78) for k in range(n)]
        bs=len(acc.verts); acc.verts.extend(spts)
        for k in range(n):
            acc.faces.append((bs, bs+1+k, bs+1+(k+1)%n)); acc.fmat.append(ms); acc.sm.append(True)

def add_sack(acc, center, radii=(0.36,0.26,0.34), mat=SACK, rot=(0,0,0), rope=True, seed=0, wobble=0.06):
    # lumpy tied sack; optional rope belt; rotation applied by caller via center/orientation omitted
    acc.ellipsoid(center,radii,mat,nu=14,nv=8,wobble=wobble,seed=seed)
    if rope:
        # two rope rings around middle of the sack; horizontal belt
        acc.torus((center[0],center[1],center[2]),max(radii[0],radii[1])*0.94,0.018,axis='Z',mat=ROPE,major_seg=12,minor_seg=4)
        acc.torus((center[0],center[1],center[2]+radii[2]*0.34),radii[0]*0.72,0.016,axis='Z',mat=ROPE,major_seg=12,minor_seg=4)

def add_basket(acc, center, r=0.22, h=0.26, mat=REED, fill=None, seed=0):
    cx,cy,cz=center; mi=acc._m(mat); base=len(acc.verts); n=12
    # open woven tapered basket
    prof=[(0.0,0.55),(0.15,0.78),(0.45,0.93),(0.8,1.0),(1.0,0.98)]
    for zf,rf in prof:
        for k in range(n):
            th=2*PI*k/n; acc.verts.append((cx+r*rf*math.cos(th),cy+r*rf*math.sin(th),cz+h*zf))
    for s in range(len(prof)-1):
        a=base+s*n; b=a+n
        for k in range(n):
            k2=(k+1)%n; f=(a+k,a+k2,b+k2,b+k); acc.faces.append(f); acc.fmat.append(mi); acc.sm.append(True)
    ci=len(acc.verts); acc.verts.append((cx,cy,cz));
    for k in range(n): acc.faces.append((ci,base+(k+1)%n,base+k)); acc.fmat.append(mi); acc.sm.append(True)
    acc.torus((cx,cy,cz+h*.9),r*.90,0.022,axis='Z',mat=W_BAMB,major_seg=14,minor_seg=5)
    if fill: acc.ellipsoid((cx,cy,cz+h*.78),(r*.82,r*.82,r*.16),fill,nu=14,nv=6,seed=seed)

def add_bundle_roll(acc, center, length=0.7, radius=0.13, axis='X', mat=CL_INDIGO, bands=True):
    # rolled dyed cloth bolt as overlapping soft fabric lobes with twisted ends + slight lumpy variation (not a smooth plastic cylinder)
    cx,cy,cz=center; rng=random.Random(int(cx*47+cy*73+cz*101+length*1000+radius*10000))
    n=5
    for k in range(n):
        t=(k/(n-1)-.5)*length*.92; rad_axis=length/n*.72
        dx=rng.uniform(-.023,.023); dy=rng.uniform(-.018,.018); dz=rng.uniform(-.012,.012)
        r1=radius*rng.uniform(.85,1.12); r2=radius*rng.uniform(.80,1.02)
        if axis=='X': acc.ellipsoid((cx+t,cy+dy,cz+dz),(rad_axis,r2,r1),mat,nu=12,nv=7,wobble=.16,seed=k+int(cx*90)+19)
        elif axis=='Y': acc.ellipsoid((cx+dx,cy+t,cz+dz),(r1,rad_axis,r2),mat,nu=12,nv=7,wobble=.16,seed=k+int(cy*90)+23)
        else: acc.ellipsoid((cx+dx,cy+dy,cz+t),(r1,r2,rad_axis),mat,nu=12,nv=7,wobble=.15,seed=k+int(cz*90)+29)
    # frayed cloth ends tied with a thin hemp band (cord contact, narrower than old fat torus bands)
    if bands:
        for off in (-length*.30, length*.30):
            if axis=='X': acc.torus((cx+off,cy,cz),radius+0.004,0.011,axis='X',mat=ROPE,major_seg=12,minor_seg=4)
            elif axis=='Y': acc.torus((cx,cy+off,cz),radius+0.004,0.011,axis='Y',mat=ROPE,major_seg=12,minor_seg=4)
            else: acc.torus((cx,cy,cz+off),radius+0.004,0.011,axis='Z',mat=ROPE,major_seg=12,minor_seg=4)
            acc.ellipsoid((cx+(off if axis=='X' else 0),cy+(off if axis=='Y' else 0),cz+(off if axis=='Z' else 0)),(.035,.035,.045),ROPE,nu=8,nv=4,seed=k+9)

def add_table(acc, cx,cy,z0, length, width, height=0.80, mat=W_AGE_X, apron=True):
    topz=z0+height; acc.box((cx,cy,topz),(length,width,0.075),mat=mat)
    # four legs
    for sx in (-1,1):
        for sy in (-1,1):
            x=cx+sx*(length/2-.12); y=cy+sy*(width/2-.09)
            acc.box((x,y,z0+height/2-.05),(0.10,0.10,height-.07),mat=mat)
    if apron:
        acc.box((cx,cy,topz-.16),(length-.35,0.025,0.09),mat=W_DARK_X)
        acc.box((cx,cy-width/2+.12,topz-.16),(length-.35,0.035,0.09),mat=W_DARK_X)

def add_bench(acc, cx,cy,z0,length=1.6,width=0.32,height=0.48, mat=W_AGE_X):
    acc.box((cx,cy,z0+height),(length,width,0.08),mat=mat)
    for sx in (-1,1):
        acc.box((cx+sx*(length/2-.18),cy,z0+height/2-.04),(0.14,width-.05,height-.09),mat=mat)

def add_stool(acc,cx,cy,z0,height=0.42,mat=W_DARK_X):
    acc.box((cx,cy,z0+height/2-.02),(0.30,0.30,height-.04),mat=mat)
    for sx,sy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        acc.box((cx+sx*.12,cy+sy*.12,z0+height/2-.06),(0.12,0.12,height-.10),mat=W_DARK_X)

def add_crate(acc, center, size=(0.6,0.5,0.45), mat=W_PALE_X, rot=(0,0,0), rope=False):
    x,y,z=center; acc.box((x,y,z+size[2]/2),size,rot=rot,mat=mat)
    # iron corner straps as slim darker cross-bands on top
    acc.box((x,y-size[1]/2-.012,z+size[2]*(.55)),(size[0]*.92,0.024,0.09),mat=W_DARK_X)
    acc.box((x,y+size[1]/2+.012,z+size[2]*(.55)),(size[0]*.92,0.024,0.09),mat=W_DARK_X)
    if rope:
        w=min(size[0],size[1])+0.10; acc.torus((x,y,z+size[2]*.5),w*.52,0.015,axis='Z',mat=ROPE,major_seg=12,minor_seg=4)

def add_bucket(acc, center, r=0.18, h=0.3, mat=W_BOAT, hoops=True, water=False):
    cx,cy,cz=center; acc.cylinder((cx,cy,cz),(cx,cy,cz+h),r*.85,r,14,mat,caps=True)
    if hoops:
        for z in (cz+h*.25,cz+h*.75): acc.torus((cx,cy,z),r*.98,0.012,axis='Z',mat=IRON,major_seg=14,minor_seg=4)
    if water: acc.ellipsoid((cx,cy,cz+h*.92),(r*.83,r*.83,0.03),WATER,nu=12,nv=4)

def add_iron_pot(acc, center, radius=.26, height=.22, mat=IRON, lid=False):
    cx,cy,cz=center; mi=acc._m(mat); base=len(acc.verts); n=16
    prof=[(0.0,0.34),(0.08,0.70),(0.35,0.96),(0.7,1.0),(0.9,0.86),(1.0,0.78)]
    for zf,rf in prof:
        for k in range(n):
            th=2*PI*k/n; acc.verts.append((cx+radius*rf*math.cos(th),cy+radius*rf*math.sin(th),cz+height*zf))
    for s in range(len(prof)-1):
        a=base+s*n; b=a+n
        for k in range(n):
            k2=(k+1)%n; acc.faces.append((a+k,a+k2,b+k2,b+k)); acc.fmat.append(mi); acc.sm.append(True)
    ci=len(acc.verts); acc.verts.append((cx,cy,cz));
    for k in range(n): acc.faces.append((ci,base+(k+1)%n,base+k)); acc.fmat.append(mi); acc.sm.append(True)
    # loop handles
    for ax in ('X',):
        acc.torus((cx-radius*.94,cy,cz+height*.82),0.07,0.022,axis='Y',mat=mat,major_seg=12,minor_seg=5)
        acc.torus((cx+radius*.94,cy,cz+height*.82),0.07,0.022,axis='Y',mat=mat,major_seg=12,minor_seg=5)
    if lid:
        acc.cylinder((cx,cy,cz+height*.98),(cx,cy,cz+height*1.04),radius*.80,radius*.80,16,mat)
        acc.ellipsoid((cx,cy,cz+height*1.08),(radius*.32,radius*.32,.05),mat,nu=10,nv=4)

def add_bamboo_steamer(acc, center, radius=.32, base_h=.16, levels=3):
    cx,cy,cz=center;
    z=cz
    for l in range(levels):
        acc.cylinder((cx,cy,z),(cx,cy,z+base_h),radius*.96,radius,18,W_BAMB)
        acc.torus((cx,cy,z+base_h*.93),radius*.99,0.022,axis='Z',mat=W_BAMB,major_seg=18,minor_seg=4)
        z+=base_h
    # dome lid, woven conical cover
    acc.ellipsoid((cx,cy,z+0.06),(radius*.84,radius*.84,.11),REED_CLOTH,nu=18,nv=6)
    acc.torus((cx,cy,z),radius*.95,.03,axis='Z',mat=W_BAMB,major_seg=18,minor_seg=4)
    return z+0.12

def add_clay_stove(acc, cx, cy, z0=0.0, w=0.8,d=0.7,h=0.65):
    acc.box((cx,cy,z0+h/2),(w,d,h),mat=DAUB)
    # brick front mouth, arched-ish opening with soot and embers
    acc.box((cx,cy-d/2-.01,z0+h*.45),(w*.66,0.045,h*.52),mat=BRICK)
    acc.box((cx,cy-d/2-.02,z0+h*.45),(w*.42,0.06,h*.30),mat=DAMP)
    for k in range(9):
        acc.ellipsoid((cx+random.Random(k).uniform(-w*.16,w*.16), cy-d/2-.06, z0+h*.36+random.Random(k+3).uniform(-.06,.06)),(.07,.04,.06),EM_EMBER if k%2==0 else IRON,nu=8,nv=5,seed=90+k)
    # flat stone hearth lip
    acc.box((cx,cy-d/2+.1,z0+h+.04),(w*.92,d*.25,0.06),mat=STONE_W)

# ---------- stock shelves ----------
def stock_shelf(acc, xc, yc, z_base, width, depth=0.42, levels=4, height=2.15, kind='generic', seed=0, frame_mat=W_AGE_X, facing='front'):
    """Wooden shelving unit along X, back at y=yc. Returns top z used."""
    rng=random.Random(seed); half=width/2
    # side uprights + top rail + rear braces
    for sx in (-1,1):
        acc.box((xc+sx*(half-.05), yc, z_base+height/2),(0.10, depth, height),mat=frame_mat)
    acc.box((xc, yc, z_base+height),(width-.12, depth, 0.07),mat=frame_mat)
    zlev=[]
    for l in range(levels): zlev.append(z_base+0.34 + l*(height-0.48)/(levels-1))
    for z in zlev:
        acc.box((xc, yc, z),(width-.10, depth, 0.055),mat=frame_mat)
    # wares
    for zi,z in enumerate(zlev):
        x=xc-half+.23;
        while x < xc+half-.20:
            step=rng.uniform(.23,.44); pos=x+step*.5; x+=step
            if rng.random()<0.14: continue
            kchoice=rng.random()
            if kind=='cloth':
                if kchoice<.70: add_bundle_roll(acc,(pos,yc+rng.uniform(-.05,.05),z+0.055+rng.uniform(.05,.18)),length=rng.uniform(.38,.75),radius=rng.uniform(.09,.16),axis=rng.choice(('X','Y')),mat=rng.choice((CL_INDIGO,CL_RED,CL_OCHRE,CL_FADED,CL_JADE,CL_OFFWHITE if False else CL_WHT)))
                elif kchoice<.9: add_crate(acc,(pos,yc,z+.06),(rng.uniform(.2,.32),depth*.6,rng.uniform(.12,.22)),mat=W_PALE_X)
                else: add_basket(acc,(pos,yc,z+.06),r=.14,h=.18,fill=rng.choice((CL_RED,CL_INDIGO,CL_OCHRE)))
            elif kind=='medicine':
                if kchoice<.6: add_jar(acc,(pos,yc+rng.uniform(-.04,.04),z+.055),r=rng.uniform(.07,.12),h=rng.uniform(.16,.26),mat=rng.choice((CSTONE,CSEAL,CWHT,CER_REDCLAY if False else CRED)),lid=rng.random()<.5)
                elif kchoice<.82: add_bowl(acc,(pos,yc,z+.06),r=rng.uniform(.08,.13),mat=CWHT)
                else: add_crate(acc,(pos,yc,z+.06),(0.20,.22,.12),mat=W_PALE_X)
            elif kind=='incense':
                if kchoice<.65: add_jar(acc,(pos,yc+rng.uniform(-.04,.04),z+.055),r=rng.uniform(.09,.15),h=rng.uniform(.18,.30),mat=rng.choice((CSEAL,CRED,CSTONE)),lid=True)
                elif kchoice<.85: add_crate(acc,(pos,yc,z+.06),(rng.uniform(.22,.35),.25,rng.uniform(.10,.16)),mat=W_DARK_X,rope=rng.random()<.5)
                else: add_bundle_roll(acc,(pos,yc,z+.07),length=.35,radius=.07,axis='Y',mat=CL_OCHRE,bands=False)
            elif kind=='tea':
                if kchoice<.55: add_jar(acc,(pos,yc+rng.uniform(-.04,.04),z+.055),r=rng.uniform(.08,.14),h=rng.uniform(.16,.26),mat=rng.choice((CELADON,CWHT,CSTONE,CRED)),lid=rng.random()<.4)
                elif kchoice<.78: add_bowl(acc,(pos,yc,z+.07),r=rng.uniform(.08,.14),mat=rng.choice((CELADON,CWHT,CSTONE)))
                else: add_crate(acc,(pos,yc,z+.06),(rng.uniform(.22,.32),.26,.15),mat=W_PALE_X)
            elif kind=='food':
                if kchoice<.35: add_basket(acc,(pos,yc,z+.05),r=rng.uniform(.14,.20),h=.20,fill=rng.choice((FD_GRAIN,FD_RICE,FD_ORANGE,FD_GREEN)))
                elif kchoice<.65: add_jar(acc,(pos,yc,z+.055),r=rng.uniform(.10,.16),h=rng.uniform(.22,.32),mat=rng.choice((CSTONE,CRED,CSEAL)),lid=True)
                elif kchoice<.85: add_sack(acc,(pos,yc,z+.17),(rng.uniform(.18,.26),.18,rng.uniform(.15,.22)),seed=zi*7+int(pos*10))
                else: add_bowl(acc,(pos,yc,z+.07),r=rng.uniform(.10,.15),mat=rng.choice((CWHT,CELADON,CSTONE)),soup=rng.choice((FD_SOUP,FD_PASTE)))
            elif kind=='paper':
                if kchoice<.5: add_crate(acc,(pos,yc,z+.06),(rng.uniform(.26,.42),.28,rng.uniform(.12,.20)),mat=W_PALE_X)
                elif kchoice<.8: add_bundle_roll(acc,(pos,yc,z+.10),length=rng.uniform(.25,.4),radius=.11,axis='Y',mat=CL_OCHRE if rng.random()<.5 else CL_FADED,bands=False)
                else: acc.box((pos,yc,z+.07),(0.24,0.3,0.08),mat=CL_FADED)
            elif kind=='warehouse':
                if kchoice<.45: add_sack(acc,(pos,yc+rng.uniform(-.03,.03),z+.19),(rng.uniform(.22,.30),.20,rng.uniform(.18,.25)),seed=zi*100+int(pos*100))
                elif kchoice<.75: add_crate(acc,(pos,yc,z+.05),(rng.uniform(.30,.48),.33,rng.uniform(.20,.30)),mat=W_PALE_X if rng.random()<.7 else W_AGE_X)
                else: add_jar(acc,(pos,yc,z+.055),r=rng.uniform(.12,.18),h=rng.uniform(.28,.42),mat=rng.choice((CSTONE,CRED,CSEAL)),lid=True)
            else:
                r=rng.random()
                if r<.28: add_jar(acc,(pos,yc,z+.055),r=rng.uniform(.08,.15),h=rng.uniform(.18,.34),mat=rng.choice((CSTONE,CRED,CSEAL,CWHT)),lid=rng.random())
                elif r<.50: add_basket(acc,(pos,yc,z+.05),r=rng.uniform(.12,.19),h=.20,fill=rng.choice((FD_GRAIN,FD_RICE,FD_ORANGE,FD_GREEN)))
                elif r<.66: add_bowl(acc,(pos,yc,z+.07),r=rng.uniform(.08,.13),mat=rng.choice((CWHT,CELADON,CSTONE)),soup=rng.choice((None,FD_PASTE,FD_SOUP)))
                elif r<.80: add_bundle_roll(acc,(pos,yc,z+.08),length=rng.uniform(.3,.5),radius=rng.uniform(.08,.12),axis='Y',mat=rng.choice((CL_RED,CL_INDIGO,CL_OCHRE)),bands=False)
                else: add_crate(acc,(pos,yc,z+.06),(rng.uniform(.22,.32),.24,rng.uniform(.12,.20)),mat=W_PALE_X)
    return z_base+height

def add_print_card(acc, center, w, h, plane='Y', tile=0, rot=(0,0,0), mat=None):
    """A real woodblock-printed paper sheet card (UV tile from assets/paper/paper_prints.png); local coords relative acc origin."""
    if mat is None: mat=printed_mat('PAP_PrintedSheet', os.path.join(ASSET_DIR,'paper','paper_prints.png'))
    pol=(center[0],center[1],center[2]); R=Euler((math.radians(rot[0]),math.radians(rot[1]),math.radians(rot[2])),'XYZ').to_matrix()
    if plane=='Y': local=[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)]
    elif plane=='X': local=[(0,-w/2,-h/2),(0,w/2,-h/2),(0,w/2,h/2),(0,-w/2,h/2)]
    else: local=[(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,-h/2,0)]  # Z-plane is replaced just below
    if plane=='Z': local=[(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)]
    pts=[tuple(Vector(pol)+R@Vector(p)) for p in local]
    col=tile%4; row=tile//4; m=.009; u0=col/4+m; u1=(col+1)/4-m; v0=row/4+m; v1=(row+1)/4-m
    acc.add(pts,[(0,1,2,3)],mat,smooth=True,uvs=[[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]])

def add_hanging_goods(acc, x0, x1, y, z_top, kind='meat', seed=0, spacing=.42):
    rng=random.Random(seed); x=x0
    while x<x1:
        drop=rng.uniform(.35,.95); zmid=z_top-drop*.85
        if kind=='meat':
            topz=zmid+.17
            acc.tube([Vector((x,y,z_top)),Vector((x,y,z_top-.12)),Vector((x,y,topz+.07))],.010,mat=ROPE,sides=5,radii=[.017,.013,.011,.010])
            # hanging cured-meat strips: tapered lobes with fat marbling, hemp tie loop drawn as rope (not a dark donut), irregular sag
            for f in range(rng.randint(1,2)):
                ww=rng.uniform(.085,.145); L=rng.uniform(.30,.44); zz=zmid-rng.uniform(0,.12)+.02*f
                acc.ellipsoid((x+rng.uniform(-.04,.04),y+rng.uniform(-.03,.03)+.020*f,zz),(ww,.052+rng.uniform(-.008,.012),L*.52),'FD_CUREDMEAT',nu=12,nv=7,wobble=.16,seed=f+int(x*100)+seed)
                acc.tube([Vector((x-ww*.50,y-ww*.28,zz+L*.40)),Vector((x+rng.uniform(-.02,.02),y,zz+L*.50)),Vector((x+ww*.50,y+ww*.28,zz+L*.40))],.018,mat=ROPE,sides=5,radii=[.021,.022,.019])
                acc.ellipsoid((x,y,zz+L*.50),(.032,.032,.042),ROPE,nu=8,nv=4)
        elif kind=='fish':
            topz=zmid+.18
            acc.tube([Vector((x,y,z_top)),Vector((x,y,z_top-.12)),Vector((x,y,topz+.03))],.011,mat=ROPE,sides=5,radii=[.017,.014,.011,.010])
            # whole small silver fish: tapered body, soft tail lobes, hemp cord through the heads; no arrowhead triangles or donut hoops
            for f in range(2):
                zz=zmid-rng.uniform(0,.18); dy=rng.uniform(-.028,.028)
                acc.ellipsoid((x+rng.uniform(-.03,.03),y+dy,zz),(.060,.026,.205),'FD_HANGFISH',nu=12,nv=7,wobble=.11,seed=f+int(x*77)+seed)
                acc.ellipsoid((x+rng.uniform(-.025,.025),y+dy,zz-.17),(.017,.031,.10),'FD_HANGFISH',nu=10,nv=5,wobble=.10,seed=f+5)
                acc.tube([Vector((x,y+dy,zz+.15)),Vector((x+rng.uniform(-.02,.02),y+dy,zz+.24))],.013,mat=ROPE,sides=5)
            acc.tube([Vector((x-.07,y,zmid+.09)),Vector((x+rng.uniform(-.02,.02),y,zmid+.13)),Vector((x+.07,y,zmid+.09))],.017,mat=ROPE,sides=5)
        elif kind=='cloth':
            topz=zmid+.20
            acc.tube([Vector((x,y,z_top)),Vector((x,y,z_top-.12)),Vector((x,y,topz+.03))],.011,mat=ROPE,sides=5,radii=[.017,.014,.011,.010])
            # draped dyed cloth strips as wavy multi-row panels with folds and sagging hems (not stiff flat parallelograms)
            for l in range(2):
                xc=x+(l-.5)*.18; mat=rng.choice((CL_INDIGO,CL_RED,CL_OCHRE,CL_VERM)); nv=6; verts=[]
                for j in range(nv):
                    t=j/(nv-1); z=topz-.80*t; ww=.085+.035*math.sin(t*2.3+.4*l); sag=rng.uniform(-.01,.045)
                    for u in (-1,1):
                        xx=xc+u*ww*(.90+.10*math.sin(t*3.1+l))+0.035*math.sin(t*6.1+l*1.7)
                        yy=y+sag*t+u*ww*.26*math.sin(t*2.8+l*.7)
                        verts.append((xx,yy,z+.012*math.sin(t*4.0+u)))
                faces=[(2*j,2*j+1,2*j+3,2*j+2) for j in range(nv-1)]
                acc.add(verts,faces,mat,smooth=True)
        elif kind=='paper':
            # hanging printed paper sheets (RGBA woodblock atlas, frayed/torn edges, slight twist)
            w=rng.uniform(.26,.42); h=rng.uniform(.46,.68); tile=rng.randrange(16)
            add_print_card(acc,(x+rng.uniform(-.03,.03),y,zmid),w,h,plane='Y',tile=tile,rot=(rng.uniform(-5,5),rng.uniform(-18,18),rng.uniform(-5,5)))
            acc.tube([Vector((x,y,z_top)),Vector((x,y,zmid+h*.5+.06))],.009,mat=ROPE,sides=4)
        x+=spacing+rng.uniform(-.08,.12)

# ---------- cloth, banners and awnings ----------
def _add_wind_shape_keys(mesh, W,H, amp, speed, phase, kind='banner'):
    obj=bpy.data.objects.new(mesh.name.replace('_mesh',''), mesh)
    # caller links object; handled below
    return obj

def make_cloth_panel(name, path, loc, width, height, facing='S', nu=8, nv=22, amp=0.075, speed=0.7, phase=0.0, collection='04_Signage', sheen=.36):
    mat=image_mat('IMG_CLOTH_'+os.path.basename(path), path, cloth=True, sheen=sheen, spec=.25, bump=.10, tint_rough=(.58,.9))
    mesh=bpy.data.meshes.new(name+'_mesh')
    verts=[]; xvals=[]; zvals=[];
    for j in range(nv+1):
        t=j/nv; z=-height*t
        for i in range(nu+1):
            u=i/nu; x=-width/2+width*u
            # base drape: slight billow and crease/irregular hem
            yb = -0.015*math.sin(u*2*PI)*t*math.sin(t*PI*1.3) - 0.004*math.sin(t*5*PI+u*PI)
            zz = z + 0.004*math.sin(u*3*PI)*t
            verts.append((x, yb, zz)); xvals.append(x); zvals.append(z)
    faces=[]
    for j in range(nv):
        for i in range(nu):
            a=j*(nu+1)+i; b=a+1; c=a+nu+2; d=a+nu+1
            faces.append((a, d, c, b))  # normal toward -Y
    mesh.from_pydata(verts, [], faces); mesh.update(); mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons)); mesh.update()
    uvl=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vid=mesh.loops[li].vertex_index; u=(xvals[vid]+width/2)/width; vv=zvals[vid]/(-height)  # top z0 -> v0
            uvl.data[li].uv=(u, 1.0-vv)
    ob=bpy.data.objects.new(name, mesh); coll(collection).objects.link(ob); ob.location=Vector(loc)
    rz={'S':0.0,'N':180.0,'E':90.0,'W':-90.0}[facing]
    ob.rotation_euler=(0.0,0.0,math.radians(rz))
    # animated traveling flutter via paired shape keys
    ob.shape_key_add(name='Basis', from_mix=False)
    for nm, phoff in [('WindA',0.0),('WindB',PI/2),('Gust',0.0)]:
        kb=ob.shape_key_add(name=nm, from_mix=False)
        for vid,vt in enumerate(mesh.vertices):
            co=vt.co
            i=vid%(nu+1); j=vid//(nu+1); u=i/nu; t=j/nv
            if nm=='Gust':
                dx=amp*1.25*t**0.9*math.cos(0.7*u*PI+t*2.0)
                dy=-amp*0.16*t*math.sin(t*PI*1.4)
                dz=amp*0.30*t*math.sin(0.5*u*PI+t*1.8)
            else:
                phi=2.3*t + 1.5*u*PI + phoff + phase
                dx=amp*(t**1.12)*math.cos(phi)
                dy=-amp*0.22*(t**1.1)*math.sin(phi+0.7)
                dz=amp*0.18*(t**1.1)*math.sin(phi*1.2)
            kb.data[vid].co=(co.x+dx, co.y+dy, co.z+dz)
        kb.value=0.0
    ANIM_STATE['cloths'].append({'obj':ob,'amp':amp,'speed':speed,'phase':phase,'kind':'banner','windA':ob.shape_key_add if False else 'WindA'})
    return ob

def make_plain_cloth_strip(name, loc, width, height, facing='S', mat=CL_VERM, amp=0.12, speed=1.1, phase=0.0, collection='04_Signage', nu=4, nv=18, stripes=False):
    mesh=bpy.data.meshes.new(name+'_mesh'); verts=[]; xvals=[]; zvals=[]
    for j in range(nv+1):
        t=j/nv; z=-height*t
        for i in range(nu+1):
            u=i/nu; x=-width/2+width*u
            verts.append((x, -0.02*math.sin(u*PI)*t, z+0.002*math.sin(u*2*PI)*t)); xvals.append(x); zvals.append(z)
    faces=[]
    for j in range(nv):
        for i in range(nu):
            a=j*(nu+1)+i; faces.append((a, a+nu+1, a+nu+2, a+1))
    mesh.from_pydata(verts,[],faces); mesh.update(); mesh.materials.append(M(mat))
    mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons)); mesh.update()
    ob=bpy.data.objects.new(name,mesh); coll(collection).objects.link(ob); ob.location=Vector(loc)
    rz={'S':0.0,'N':180.0,'E':90.0,'W':-90.0}[facing]; ob.rotation_euler=(0.0,0.0,math.radians(rz))
    ob.shape_key_add(name='Basis', from_mix=False)
    for nm,phoff in [('WindA',0.0),('WindB',PI/2)]:
        kb=ob.shape_key_add(name=nm, from_mix=False)
        for vid,vt in enumerate(mesh.vertices):
            co=vt.co
            i=vid%(nu+1); j=vid//(nu+1); u=i/nu; t=j/nv
            phi=2.6*t+1.6*u*PI+phoff+phase
            kb.data[vid].co=(co.x + amp*(t**1.1)*math.cos(phi), co.y - amp*.3*t*math.sin(phi), co.z + amp*.25*t*math.sin(phi*1.3))
        kb.value=0.0
    ANIM_STATE['cloths'].append({'obj':ob,'amp':amp,'speed':speed,'phase':phase,'kind':'strip'})
    return ob

def make_awning(name, png_name, center, width, depth, sag=0.26, amp=0.04, speed=.45, phase=0.0, nu=8, nv=5, collection='06_Props', facing_rot_deg=0.0, loc_z=0.0):
    path=os.path.join(SIGN_DIR,png_name); mat=image_mat('IMG_AWN_'+png_name, path, cloth=True, sheen=.35, spec=.25, bump=.12, tint_rough=(.70,.95))
    mesh=bpy.data.meshes.new(name+'_mesh'); verts=[]; coords=[]
    for j in range(nv+1):
        v=j/nv; yy=-depth/2+depth*v
        for i in range(nu+1):
            u=i/nu; xx=-width/2+width*u
            edge=min(u,1-u,v,1-v)*2.0; edge=max(0.0,min(1.0,edge))
            zz=-(sag)*(1-edge) + 0.025*math.sin(u*PI*2)*math.sin(v*PI*2)+0.012*math.sin((u+v)*PI*3)
            verts.append((xx,yy,zz)); coords.append((u,v))
    faces=[]
    for j in range(nv):
        for i in range(nu):
            a=j*(nu+1)+i; c=a+nu+1; d=c+1; b=a+1; faces.append((a,b,d,c))  # +Z normal
    mesh.from_pydata(verts,[],faces); mesh.update(); mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons)); mesh.update()
    uvl=mesh.uv_layers.new(name='UVMap');
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vid=mesh.loops[li].vertex_index; u=vid%(nu+1)/nu; v=vid//(nu+1)/nv; uvl.data[li].uv=(u,1.0-v)
    ob=bpy.data.objects.new(name,mesh); coll(collection).objects.link(ob); ob.location=Vector(center); ob.rotation_euler=(0,0,math.radians(facing_rot_deg))
    ob.shape_key_add(name='Basis', from_mix=False)
    for nm,phoff in [('WindA',0.0),('WindB',PI/2)]:
        kb=ob.shape_key_add(name=nm, from_mix=False)
        for vid,vt in enumerate(mesh.vertices):
            co=vt.co
            i=vid%(nu+1); j=vid//(nu+1); u=i/nu; t=j/nv; phi=0.9*u*PI+1.3*t*PI+phoff+phase
            kb.data[vid].co=(co.x + amp*math.cos(phi), co.y + amp*.6*math.sin(phi*0.8), co.z + amp*1.5*math.sin(phi))
        kb.value=0.0
    ANIM_STATE['cloths'].append({'obj':ob,'amp':amp,'speed':speed,'phase':phase,'kind':'awning'})
    return ob

def make_streamer(name, loc, length=1.4, width=.15, mat=CL_VERM, facing='S', amp=.14, speed=1.4, phase=0.0, collection='04_Signage'):
    return make_plain_cloth_strip(name, loc, width, length, facing=facing, mat=mat, amp=amp, speed=speed, phase=phase, collection=collection, nu=3, nv=20)

# ---------- lanterns ----------
def make_lantern(name, anchor, drop=0.75, body_r=0.24, body_h=0.34, mat=EM_AMB, cord_len=None, tassel=True, collection='06_Props', light=None, capmat=W_DARK_Z, ribmat=BARK, phase=0.0, sway_amp=1.5):
    acc=MeshAcc(name, anchor, collection, smooth=True)
    if cord_len is None: cord_len=drop
    # cord split around body; anchor at top
    bodyc=(0,0,-cord_len-body_h*.5)
    # cord upper
    acc.tube([Vector((0,0,0)),Vector((0,0,-cord_len*.55)),Vector((0,0,-cord_len-body_h*.34))],0.012,mat=ROPE,sides=5)
    # paper lantern body (rounded barrel shape)
    acc.ellipsoid(bodyc,(body_r,body_r,body_h*.62),mat,nu=20,nv=12,wobble=0.0)
    # top/bottom caps only (dark timber/rope-colored fittings, no stacked metal rings)
    topz=bodyc[2]+body_h*.62; botz=bodyc[2]-body_h*.62
    acc.cylinder((0,0,topz-0.012),(0,0,topz+0.030),body_r*.52,body_r*.57,14,capmat)
    acc.cylinder((0,0,botz-.030),(0,0,botz+0.01),body_r*.50,body_r*.60,14,capmat)
    # no stacked brass torus 'rings': dark wooden end caps + a single tied hemp cord at the crown read as paper lantern fittings
    acc.tube([Vector((0,0,topz+.05)),Vector((0,0,topz+.14)),Vector((0,0,topz+.25))],.016,mat=ROPE,sides=5,radii=[.025,.018,.014])
    if tassel:
        knotz=botz-0.05
        acc.ellipsoid((0,0,knotz),(.035,.035,.05),BRONZE,nu=10,nv=5)
        for k in range(6):
            ang=2*PI*k/6; rr=.03+random.Random(k).uniform(0,.03);
            end=(rr*math.cos(ang),rr*math.sin(ang),knotz-0.22-random.Random(k+5).uniform(0,.08))
            acc.tube([Vector((0,0,knotz)),Vector((rr*.6*math.cos(ang),rr*.6*math.sin(ang),knotz-.10)),Vector(end)],0.013,mat=CL_RED if k%2 else CL_FADED,sides=5,radii=[.05,.035,.018])
    ob=acc.build(bevel=0.0)
    ANIM_STATE['lamps'].append({'obj':ob,'phase':phase,'amp':sway_amp,'kind':'lantern'})
    if light is not None:
        # world-space body center for point light; accept scalar Watts or (Watts, colour)
        lp=Vector(anchor)+Vector((0,0,-cord_len-body_h*.5))
        if isinstance(light,(tuple,list)):
            en=float(light[0]); col=light[1] if len(light)>1 else (1.0,.55,.24)
        else:
            en=float(light); col=(1.0,.55,.24)
        add_point_light(name+'_Light', tuple(lp), en, color=col, radius=body_r*.6)
    return ob

# ---------- steam / smoke volumes ----------
def _add_alpha_quad(acc, tile, colgrid, pts, mat):
    col=tile%colgrid; row=tile//colgrid; m=0.008; u0=col/colgrid+m; u1=(col+1)/colgrid-m; v0=row/colgrid+m; v1=(row+1)/colgrid-m
    acc.add(pts, [(0,1,2,3)], mat, smooth=True, uvs=[[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]])

def _make_wisp_sprites(name, center, size, density, color):
    # The EEVEE volumes never showed visibly; also lay RGBA photographic wisps as crossed alpha cards around the same source.
    steam = name.startswith('STEAM')
    mat = atmo_mat('ATMO_SteamWisps' if steam else 'ATMO_SmokeWisps', os.path.join(ASSET_DIR,'atmo','atlas_wisp_white.png' if steam else 'atlas_wisp_smoke.png'), emit_strength=.13 if steam else .07)
    sx,sy,sz=size; rng=random.Random(int(abs(center[0])*31+abs(center[1])*17+abs(center[2])*13+sum(ord(ch) for ch in name)))
    acc=MeshAcc(name+'_Wisps', origin=tuple(center), collection='09_Atmosphere', smooth=True)
    nlev=max(4,min(7,int(sz*2.5)))
    for j in range(nlev):
        t=j/(nlev-1); base=max(sx,.35)
        z=(-.52+.99*t)*sz+rng.uniform(-.07,.07)*sz
        dx=rng.uniform(-.30,.30)*base*(0.3+.8*t); dy=rng.uniform(-.22,.22)*base*(0.3+.7*t)
        w=base*(.42+1.25*t)+.12*sz*t; h=max(.25,w*rng.uniform(.65,.95))
        w=max(w,.30); tiles=[rng.randrange(16), rng.randrange(16)]
        _add_alpha_quad(acc,tiles[0],4,[(dx,dy-w*.5,z-h*.5),(dx,dy+w*.5,z-h*.5),(dx,dy+w*.5,z+h*.5),(dx,dy-w*.5,z+h*.5)],mat)
        _add_alpha_quad(acc,tiles[1],4,[(dx-w*.5,dy,z-h*.5),(dx+w*.5,dy,z-h*.5),(dx+w*.5,dy,z+h*.5),(dx-w*.5,dy,z+h*.5)],mat)
    return acc.build(bevel=0.0)

def make_smoke_column(name, center, size=(1.0,1.0,3.0), density=1.0, speed=0.6, phase=0.0, color=(.74,.68,.60), aniso=.5, collection='09_Atmosphere', drift=0.0):
    """Visible photographic steam/smoke: crossed RGBA wisp cards (EEVEE volumes silently produced no plume; cards now carry every emitter)."""
    ob=_make_wisp_sprites(name, center, size, density, color)
    ANIM_STATE['smoke'].append({'obj':ob,'noise':None,'gain':None,'density':density,'speed':speed*1.25,'phase':phase,'drift':drift+0.10*float(density)})
    return ob

def build_atmo_haze():
    """Soft alpha photographic haze banks: roadside fog curtains, low field/street mist and aerial haze sheets (EEVEE-visible)."""
    mat=atmo_mat('ATMO_HazeBanks', os.path.join(ASSET_DIR,'atmo','atlas_haze.png'), emit_strength=.035)
    acc=MeshAcc('ATMOS_HazeBanks',(0,0,0),'09_Atmosphere',smooth=True)
    def cardY(cx,cy,cz,w,h,tile):
        _add_alpha_quad(acc,tile,2,[(cx-w*.5,cy,cz-h*.5),(cx+w*.5,cy,cz-h*.5),(cx+w*.5,cy,cz+h*.5),(cx-w*.5,cy,cz+h*.5)],mat)
    def cardX(cy,cz,cx,w,h,tile):
        _add_alpha_quad(acc,tile,2,[(cx,cy-w*.5,cz-h*.5),(cx,cy+w*.5,cz-h*.5),(cx,cy+w*.5,cz+h*.5),(cx,cy-w*.5,cz+h*.5)],mat)
    def cardZ(cx,cy,cz,w,h,tile):
        _add_alpha_quad(acc,tile,2,[(cx-w*.5,cy-h*.5,cz),(cx+w*.5,cy-h*.5,cz),(cx+w*.5,cy+h*.5,cz),(cx-w*.5,cy+h*.5,cz)],mat)
    # morning fog curtains beside the rural road and outer farm fields (never across the camera path)
    for (cx,cy,cz,w,h,t) in [(-267,-4.6,2.8,28,10,0),(-251,-4.2,2.5,22,9,1),(-232,-5.0,2.9,24,10,2),(-267,-30.0,2.5,28,10,3),(-241,-30.6,2.7,25,9,0),(-215,-30.2,2.3,22,8,1),(-184,-12.4,3.3,24,8,2)]:
        cardY(cx,cy,cz,w,h,t)
    # river valley mist on the Bian banks (clear of the C5 dive corridor)
    for (cx,cy,cz,w,h,t) in [(-82,-5.4,2.7,65,11,2),(-163,-5.2,2.4,42,9,3),(58,-5.6,2.9,80,11,0),(112,-5.1,2.6,70,10,1)]:
        cardY(cx,cy,cz,w,h,t)
    # far horizon haze curtains
    cardY(180,120,5.2,300,15,2); cardY(170,-140,4.0,300,15,3); cardX(16,5.1,360,120,15,0)
    # low mist sheets over quay/fields/city streets (above ground; cameras stay above or outside)
    for (cx,cy,cz,w,h,t) in [(-75,8,.7,90,32,0),(-210,-52,.7,140,55,1),(205,25,.85,155,55,2),(300,70,1.0,100,45,3),(-250,60,1.2,100,40,0)]:
        cardZ(cx,cy,cz,w,h,t)
    # aerial haze banks over inner city roofs, visible in C9/C10 aerial recession
    cardZ(250,25,3.2,130,75,3); cardZ(270,30,5.2,150,80,0)
    return acc.build(bevel=0.0)
