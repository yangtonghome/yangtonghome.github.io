# architecture_c.py -- two-tier tavern, cailou gateway, courtyard houses and thatched rural huts
from common import *
from props import *
from props_extra import *
from architecture_a import add_gable_roof, add_hip_roof, add_skirt_eave, add_thatch_roof, add_lattice_window_y, _quad_up
from architecture_b import build_shell, fill_shop_interior, place_sign_board

def build_tavern(bname, cx, cy, W, D, H1=3.42, facing=-1, kind='wine', wall_mat=LIME, wall_mat2=OCHRE, roof_mat=TILE, seed=3, ornate=True, roof_overhang=1.25, open_ratio=1.0, open_mask=None, ajar=False, smoke=False, smoke_density=.6, ground_z=0.0, bevel=.012, collection=None):
    col = collection or ('03_NorthBank' if cy>0 else '06_CityCore')
    acc=MeshAcc(bname, (cx,cy,ground_z), col, smooth=True)
    front=facing*D/2; EAVE1=H1+.40
    info=build_shell(acc,W,D,H1,facing,EAVE1,seed=seed,wall_mat=wall_mat,wood_mat=W_RED_Z,beam_mat=W_RED_X,open_ratio=open_ratio,force_open=(open_mask is None),ajar=ajar,open_mask=open_mask,base_mat=STONE_W)
    intinfo=fill_shop_interior(acc,W,D,H1,facing,kind,seed=seed+2,hero=True)
    for k in range(3):
        acc.box((0,front+facing*(.16+k*.22),.12-k*.035),(W*.62,.44,.10),mat=STONE_W)
    zsk_wall=H1+.75; zeave=H1+.07
    add_skirt_eave(acc, W, front, facing, zsk_wall, zeave, out_depth=1.12, tile=roof_mat, top_mat=W_RED_X)
    for xc in info['colx']:
        yb=front+facing*.30; zt=zsk_wall-.16
        acc.box((xc,yb,zt-.34),(.32,.28,.14),mat=W_AGE_X)
        acc.box((xc,yb,zt-.18),(.50,.36,.12),mat=W_RED_X)
        acc.box((xc,yb,zt-.02),(.72,.42,.11),mat=W_AGE_X)
    bal_z=zsk_wall+.12; bal_y=front+facing*.95; bal_d=.95
    acc.box((0,front+facing*.47,bal_z),(W+.45,bal_d,.15),mat=W_DECK)
    acc.box((0,bal_y-facing*.02,bal_z-.17),(W+.45,.18,.22),mat=W_RED_X)
    narm=max(2,int(W/2.1))
    for i in range(narm):
        xx=-W*.46+i*W*.92/max(1,narm-1)
        acc.box((xx,front+facing*.35,bal_z-.30),(.24,.72,.22),rot=(facing*10,0,0),mat=W_RED_X)
    rail_len=W+.25; nr=max(5,int(rail_len/1.35))
    for i in range(nr+1):
        xx=-rail_len/2+i*rail_len/nr; yy=bal_y
        acc.cylinder((xx,yy,bal_z+.15),(xx,yy,bal_z+.86),.075,.060,10,mat=W_RED_Z)
        acc.box((xx,yy,bal_z+.93),(.14,.16,.12),mat=W_AGE_X)
    for zr in (bal_z+.40,bal_z+.75):
        acc.box((0,bal_y,zr),(rail_len,.12,.10),mat=W_AGE_X)
    for i in range(nr):
        xa=-rail_len/2+(i+.5)*rail_len/nr; acc.box((xa,bal_y,bal_z+.57),(rail_len/nr-.30,.035,.05),mat=W_DARK_X)
    W2=W-.30; D2=D-.90; zU0=bal_z+.14; zU1=zU0+2.82; EAVE2=zU1+.42; ufront=facing*D2/2
    acc.box((0,0,zU0+.05),(W2+.20,D2+.12,.16),mat=W_DECK)
    for sx in (-1,1):
        acc.box((sx*(W2/2-.10),0,(zU0+zU1)/2),(.20,D2-.16,zU1-zU0),mat=wall_mat2)
        acc.box((sx*(W2/2-.04),facing*D2*.12,zU0+.62),(.14,D2*.40,.80),mat=W_RED_Z)
        acc.box((sx*(W2/2-.05),facing*D2*.30,zU0+.22),(.15,.28,.15),mat=W_AGE_X)
    acc.box((0,-facing*(D2/2-.02),(zU0+zU1)/2),(W2-.20,.20,zU1-zU0),mat=wall_mat2)
    ubays=max(3,int(round(W2/3.0))); ubw=W2/ubays; ucols=[-W2/2+.14+i*(W2-.28)/ubays for i in range(ubays+1)]
    for xc in ucols:
        acc.cylinder((xc,ufront,zU0+.12),(xc,ufront,zU1-.10),.155,.125,16,mat=W_RED_Z)
        acc.box((xc,ufront+facing*.24,zU1-.26),(.34,.26,.14),mat=W_AGE_X)
        acc.box((xc,ufront+facing*.24,zU1-.10),(.56,.34,.12),mat=W_AGE_X)
    for i in range(ubays):
        xc=(ucols[i]+ucols[i+1])/2; bw=ucols[i+1]-ucols[i]-.25
        acc.box((xc,ufront,zU1-.30),(bw+.30,.22,.26),mat=W_RED_X)
        wh=min(1.95,zU1-zU0-1.0); wz=zU0+.45+wh/2+0.95
        if i%2==0 or (i==ubays-1 and W>9):
            add_lattice_window_y(acc,xc,ufront,wz,bw-.30,wh,facing,W_DARK_Z,EM_WIN if i%2==0 else OCHRE,bars_x=6,bars_z=3)
            for sx in (-1,1):
                acc.torus((xc+sx*bw*.38,ufront+facing*.16,wz),.12,.032,axis='Y',mat=BRONZE,major_seg=14,minor_seg=4)
                acc.ellipsoid((xc+sx*bw*.38,ufront+facing*.16,wz),(.06,.035,.06),BRONZE,nu=8,nv=4)
        else:
            add_lattice_window_y(acc,xc,ufront,wz,bw-.30,wh,facing,W_DARK_Z,OCHRE,bars_x=5,bars_z=2)
            for sx in (-1,1):
                acc.box((xc+sx*bw*.40,ufront+facing*.16,zU0+.45+wh/2),(bw*.13,.06,wh),rot=(0,0,sx*4),mat=W_RED_Z)
    acc.box((0,ufront,zU1-.17),(W2+.34,.26,.32),mat=W_RED_X)
    fh2=EAVE2-.20-(zU1+.08); fc2=(zU1+.08+EAVE2-.20)/2
    if fh2>.10: acc.box((0,ufront+facing*.04,fc2),(W2-.12,.13,fh2),mat=wall_mat2)
    # carved horizontal rail & balustrade fascia below upper windows
    acc.box((0,ufront+facing*.10,zU0+.22),(W2-.28,.12,.16),mat=W_RED_X)
    h2=max(1.8,.34*(D2+2*roof_overhang)); zR2=EAVE2+h2
    add_hip_roof(acc,W2,D2,EAVE2,zR2,overhang=roof_overhang,tile=roof_mat,ornate=ornate,wall_mat=wall_mat2,raft_mat=W_AGE_X,top_mat=W_RED_X)
    if kind=='wine':
        rng=random.Random(seed+11)
        for i in range(6):
            xx=-W*.42+i*W*.14/6; yy=front+(-facing)*1.15; add_jar(acc,(xx+rng.uniform(-.05,.05),yy,.26),r=.19,h=.36,mat=CSEAL if i%2==0 else CSTONE,lid=True)
    if smoke and intinfo.get('sx') is not None:
        center=(cx+intinfo['sx'], cy+intinfo['sy']+facing*.15, ground_z+1.8)
        make_smoke_column('SMOKE_'+bname, center, size=(1.1,1.1,3.4), density=smoke_density, speed=.55, phase=(seed*.4)%6.28, color=(.80,.74,.65))
    ob=acc.build(bevel=bevel,bevel_segments=2,bevel_angle=45.0)
    nb=info['nb']; bays=info['bay_c']
    for i,xc in enumerate(bays):
        anchor=(cx+xc, cy+front+facing*.62, ground_z+zeave-.10)
        make_lantern(f'LANTERN_{bname}_{i+1}', anchor, drop=.48, body_r=.20, body_h=.32, mat=EM_RED if i%3==1 else EM_AMB, tassel=True, phase=(i*1.7+seed)%6.28, sway_amp=1.3)
    return ob, info, intinfo, {'front':front,'zsk_wall':zsk_wall,'zeave':zeave,'bal_z':bal_z,'bal_y':bal_y,'zU1':zU1,'EAVE2':EAVE2,'zR2':zR2,'W2':W2,'D2':D2,'ufront':ufront}

def build_tavern_gate(bname, gx, gy, W=5.2, Ht=6.1, facing=-1, collection=None):
    col = collection or ('03_NorthBank' if gy>0 else '06_CityCore')
    acc=MeshAcc('GATE_'+bname, (gx,gy,0.0), col, smooth=True)
    half=W/2; rng=random.Random(881+int(abs(gx)*10))
    postx=[-half,-half*.55,0.0,half*.55,half]
    heights=[Ht,Ht-.05,Ht+.15,Ht-.05,Ht]
    for x,h in zip(postx,heights):
        acc.box((x,0,.25),(.50,.50,.30),mat=STONE_W)
        acc.cylinder((x,0,.36),(x,0,h-.25),.18 if abs(x)==half else .12,.15 if abs(x)==half else .10,18,mat=W_RED_Z)
        acc.torus((x,0,.44),.20,.030,axis='Z',mat=W_AGE_Z if rng.random()<.3 else W_RED_Z,major_seg=14,minor_seg=4)
    beams=[(2.75,W+1.1,.16,W_RED_X),(3.55,W+.8,.15,W_RED_X),(4.15,W+.75,.14,W_RED_X),(4.85,W+.55,.14,W_RED_X),(5.45,W+.35,.13,W_RED_X)]
    for z,ln,ht,mat in beams:
        acc.box((0,0,z),(ln,.20,ht),mat=mat)
        for sx in (-1,1):
            acc.tube([Vector((sx*ln/2,0,z)),Vector((sx*(ln/2+.18),0,z+.10)),Vector((sx*(ln/2+.38),0,z+.27))],.075,mat=mat,sides=6,radii=[.11,.08,.03])
            acc.tube([Vector((sx*ln/2,0,z)),Vector((sx*(ln/2+.10),0,z-.12)),Vector((sx*(ln/2+.22),0,z-.27))],.065,mat=mat,sides=6,radii=[.10,.07,.03])
    for xg in [-half*.78,-half*.28,half*.28,half*.78]:
        for z in (3.65,4.40):
            acc.torus((float(xg),.12,float(z)),.26,.045,axis='Y',mat=BRONZE,major_seg=16,minor_seg=4)
            acc.torus((float(xg),.12,float(z)),.14,.035,axis='Y',mat=W_RED_X,major_seg=12,minor_seg=4)
            acc.ellipsoid((float(xg),.12,float(z)),(.07,.05,.07),BRONZE,nu=8,nv=4)
    for z0,z1 in [(2.96,3.81),(3.70,4.65),(4.30,5.25)]:
        for sx in (-1,1):
            for k in range(3):
                xi=half*.18+k*half*.31
                acc.box((sx*xi,0,(z0+z1)/2),(.045,.11,z1-z0),mat=W_BAMB if k%2 else W_RED_X,rot=(0,0,sx*9 if k%2 else 0))
    for sx in (-1,1):
        for k in range(2):
            a=Vector((sx*half*.30,0,3.0)); b=Vector((sx*half*.92,0,4.55))
            acc.tube([a,(a+b)*.5,b],.07,mat=W_RED_X,sides=6)
            acc.torus((a+b)*.5,.08,.022,axis='Y',mat=BRONZE,major_seg=12,minor_seg=4)
    # small crown tiled roof
    eX=half+.55; eY=.62; zE=5.65; hc=.85; zR=zE+hc
    for side in (-1,1):
        for i in range(5):
            x0=-eX+2*eX*i/5; x1=-eX+2*eX*(i+1)/5
            _quad_up(acc,[(x0,side*eY,zE),(x1,side*eY,zE),(x1,0,zR),(x0,0,zR)],TILE_MOSS if i%2 else TILE,True)
    Nc=int(2*eX/.30)
    for side in (-1,1):
        for c in range(Nc):
            xc=-eX+(c+.5)*(2*eX/Nc)
            for k in range(4):
                t0=k/4; t1=(k+1)/4; pts=[]
                for t in (t0,t1):
                    y=side*eY*(1-t); z=zE+hc*t; hw=(2*eX/Nc)*.36*(1-.25*t)
                    pts.append((xc-hw,y,z+.015,xc,y,z+.055,xc+hw,y,z+.015))
                a=pts[0]; b=pts[1]
                _quad_up(acc,[(a[0],a[1],a[2]),(b[0],b[1],b[2]),(b[3],b[4],b[5]),(a[3],a[4],a[5])],TILE,True)
                _quad_up(acc,[(a[3],a[4],a[5]),(b[3],b[4],b[5]),(b[6],b[7],b[8]),(a[6],a[7],a[8])],TILE,True)
    # overlapping rounded ridge-tile chain, no smooth tube pipe and no pointed cone horns
    nridge=max(3,int(2*eX/.36))
    for k in range(nridge):
        xc=-eX+(k+.5)*(2*eX/nridge); rr=max(.22,.30*eX/max(1,nridge))
        acc.ellipsoid((xc,0,zR+.055),(rr*1.25,.26,.16),TILE_RIDGE if k%3 else TILE_OLD,nu=12,nv=6,seed=int(xc*17)+19,wobble=.10)
    for sx in (-1,1):
        # rounded barrel tile caps at the ridge ends (no horn spikes)
        acc.ellipsoid((sx*(eX+.10),0,zR+.09),(.20,.19,.20),TILE_RIDGE,nu=12,nv=6,seed=int(sx*77)+31,wobble=.08)
        acc.ellipsoid((sx*(eX+.20),0,zR+.05),(.17,.17,.16),TILE_OLD,nu=12,nv=6,seed=int(sx*88)+37,wobble=.08)
    acc.box((0,.15,zE-.12),(eX-.1,.12,.14),mat=W_RED_X)
    acc.box((-eX,0,zE-.30),(.14,.5,.18),mat=W_RED_X); acc.box((eX,0,zE-.30),(.14,.5,.18),mat=W_RED_X)
    ob=acc.build(bevel=.010,bevel_segments=2,bevel_angle=45.0)
    anchors={'lanterns':[(gx+x, gy+facing*.10, 2.92) for x in (-half*.72,-half*.24,half*.24,half*.72)],'lanterns_top':[(gx+x, gy+facing*.10, 4.32) for x in (-half*.7,0.0,half*.7)],'banners':[(gx-half*.78,gy+facing*.18,4.55),(gx+half*.78,gy+facing*.18,4.55)],'center_banner':(gx,gy+facing*.18,5.30)}
    return ob, anchors

def add_lattice_window_x(acc, x, yc, zc, w, h, facing_x, frame_mat=W_DARK_Z, backing_mat=OCHRE, bars_y=4, bars_z=2):
    f=facing_x
    acc.box((x-f*.05,yc,zc),(.04,w+.10,h+.10),mat=backing_mat)
    hh=h/2; half=w/2
    acc.box((x+f*.03,yc,zc+hh),(.07,w+.18,.07),mat=frame_mat)
    acc.box((x+f*.03,yc,zc-hh),(.07,w+.18,.07),mat=frame_mat)
    acc.box((x+f*.03,yc-half,zc),(.07,.07,h+.10),mat=frame_mat)
    acc.box((x+f*.03,yc+half,zc),(.07,.07,h+.10),mat=frame_mat)
    for i in range(bars_y):
        yi=yc-w/2+(i+1)*w/(bars_y+1); acc.box((x+f*.04,yi,zc),(.050,.050,h-.06),mat=frame_mat)
    for j in range(bars_z):
        zj=zc-h/2+(j+1)*h/(bars_z+1); acc.box((x+f*.04,yc,zj),(.050,w-.08,.050),mat=frame_mat)

def _house_yard(acc, rng, W, D, H, facing):
    # lived-in side yard: lean-to tool store with sagging plank thatch, split firewood, earthen jars and grain basket
    side=(1 if rng.random()<.5 else -1); xb=side*(W/2+.62); yb=-facing*D*.18
    # low irregular courtyard compound wall behind the house: rear wall with gateway gap, side boundary returns, timber gate posts and worn threshold stones
    back=-facing*D/2; rb=back-facing*.95; wm=RAMMED if rng.random()<.55 else DAUB
    for sx in (-1,1):
        # side return from rear of house to back-yard boundary (short, slightly bowed wall with mud cap)
        acc.box((sx*(W/2+1.0), back-facing*.47, .52),(.22,.92,.98),rot=(0,0,rng.uniform(-1.5,1.5)),mat=wm)
        acc.ellipsoid((sx*(W/2+1.0),rb-facing*.04,1.02),(.28,.26,.16),'H_MUDSTAIN' if rng.random()<.6 else 'DAMP',nu=10,nv=5,seed=rng.randrange(91),wobble=.12)
    for sx in (-1,1):
        # split rear wall either side of the 1.25m lane opening (never a continuous fortress ring)
        acc.box((sx*(W/4+.47), rb, .46),(W/2+.30,.20,.88),rot=(0,0,rng.uniform(-1.2,1.2)),mat=wm)
        acc.box((sx*(W/4+.45), rb, .94),(W/2+.28,.23,.10),mat='H_MUDSTAIN' if rng.random()<.5 else 'WEATH')
    for sx in (-1,1):
        acc.tube([Vector((sx*.64,rb,0.0)),Vector((sx*.73+rng.uniform(-.04,.04),rb,1.25))],.045,mat=W_AGE_Z,sides=6,radii=[.065,.05])
        acc.ellipsoid((sx*.64,rb,.12),(.28,.28,.16),STONE_W,nu=10,nv=5,wobble=.10,seed=3+sx)
    acc.box((.64, rb,1.32),(1.28,.10,.11),mat=W_AGE_X,rot=(0,0,rng.uniform(-3,3)))
    for k in range(4):
        acc.box((rng.uniform(-.65,.65),rb+rng.uniform(-.18,.18),.05),(.25,.28,.09),rot=(0,0,rng.uniform(-15,15)),mat=PAVE if k%2 else STONE_MOSS)
    for px,py in [(xb-.42,yb-.48),(xb+.42,yb-.48),(xb-.42,yb+.48),(xb+.42,yb+.48)]:
        acc.tube([Vector((px,py,0.02)),Vector((px+rng.uniform(-.04,.04),py+rng.uniform(-.04,.04),1.55))],.040,mat=W_AGE_X,sides=8,radii=[.068,.046,.038])
    for k in range(3):
        acc.box((xb+rng.uniform(-.04,.04),yb+(k-.5)*.29,1.61-rng.uniform(0,.09)),(.98,.30,.055),rot=(0,rng.uniform(-11,11),rng.uniform(-5,5)),mat=THATCH if rng.random()<.5 else W_AGE_X)
    # split firewood crouched under the lean-to
    for k in range(6):
        yy=yb-.28+rng.uniform(-.14,.14); zz=.11+rng.uniform(0,.24); rr=rng.uniform(.065,.115)
        acc.tube([Vector((xb-.36,yy,zz+rr)),Vector((xb+rng.uniform(-.1,.1)+.36*(k%2),yy+rng.uniform(-.04,.04),zz+rr+rng.uniform(-.05,.05)))],rr,mat=BARK if rng.random()<.52 else W_AGE_Z,sides=7,radii=[rr,rng.uniform(rr*.55,rr*.85)])
    add_basket(acc,(xb+rng.uniform(-.1,.2),yb+.28+rng.uniform(-.05,.05),.08),r=rng.uniform(.16,.22),h=rng.uniform(.18,.25),fill=rng.choice((FD_GRAIN,FD_RICE,None)),seed=rng.randrange(97))
    add_jar(acc,(xb+rng.uniform(-.2,.25),yb-.18,.08),r=rng.uniform(.12,.17),h=rng.uniform(.24,.35),mat=rng.choice((CSTONE,CRED,CSEAL)),lid=rng.random()<.5,seed=rng.randrange(97))
    add_bowl(acc,(xb+rng.uniform(-.25,.25),yb+facing*rng.uniform(.05,.25),.10),r=rng.uniform(.08,.12),mat=rng.choice((CSTONE,CWHT)),seed=rng.randrange(97))
    # low irregular wattle fence posts at the yard's rear edge
    for k in range(3):
        px=side*(W/2+.35+k*.35); py=-facing*(D/2+.15+rng.uniform(0,.1))
        acc.tube([Vector((px,py,0.03)),Vector((px+rng.uniform(-.05,.05),py,1.05+rng.uniform(-.08,.08)))],.028,mat=W_AGE_Z,sides=6,radii=[.045,.030])

def build_house(bname, cx, cy, W=6.2, D=5.4, H=2.75, facing=-1, wall_mat=LIME, roof_mat=TILE, thatch=False, seed=1, ground_z=0.0, ajar=True, door_x=0.0, chimney=False, green=False, hip=False, yard=False):
    rng=random.Random(seed); col='03_NorthBank' if cy>0 else '05_SouthBank'
    acc=MeshAcc(bname,(cx,cy,ground_z),col,smooth=True); front=facing*D/2; back=-front; EAVE=H+.40
    acc.box((0,0,.10),(W+.35,D+.18,.22),mat=STONE_W if not thatch else DAUB)
    # facade wall pieces around an open/ajar timber door, with paper-lattice windows
    dw=1.35 if W>5.2 else 1.05; dh=min(2.05,H-0.45);
    dx=door_x; left0=-W/2+.12; right1=W/2-.12; dleft=dx-dw/2; dright=dx+dw/2
    for xa,xb,zlo,zhi,mat in [(left0,dleft,.10,H-.10,wall_mat),(dright,right1,.10,H-.10,wall_mat),(dleft,dright,H-.10-dh,H-.10,wall_mat)]:
        if xb-xa>.1 and zhi-zlo>.05:
            acc.box(((xa+xb)/2,front,(zlo+zhi)/2),(xb-xa,.22,zhi-zlo),mat=mat)
    # door frame posts / lintel eave-entry
    for xa in (dleft,dright):
        acc.box((xa,front+facing*.08,.12+dh/2),(.16,.26,dh+.05),mat=W_DARK_Z)
    acc.box((dx,front+facing*.08,.12+dh+.05),(dw+.35,.26,.20),mat=W_AGE_X if thatch else W_RED_X)
    # dark interior backing & open plank door swung outward (evidence of recent leaving/entering)
    acc.box((dx,front-facing*.22,.12+dh/2),(dw*.82,.06,dh-.15),mat=W_DARK_X if not thatch else DAMP)
    # small interior glimpse: stool, pot, lit window core
    acc.box((dx-dw*.25,front-facting*.25 if False else front+.45*(1 if facing<0 else -1),.36),(.45,.35,.22),mat=DAUB)
    # door leaf, hinged at right jamb and swung outward ~35 deg
    hinge=Vector((dright,front+facing*.12,.12)); yaw=-facing*32
    ang=math.radians(yaw); dv=Vector((math.cos(ang),math.sin(ang),0))*(-dw*.9);
    cen=hinge+dv*.5+Vector((0,0,dh*.5));
    acc.box((cen.x,cen.y,cen.z),(dw*.9,.07,dh-.06),rot=(0,0,yaw),mat=W_AGE_Z if not thatch else DAUB)
    acc.cylinder((dright,front+facing*.16,.22),(dright,front+facing*.16,dh+.05),.055,.05,10,mat=W_DARK_Z) if False else None
    # windows on facade, lattice + paper backing, one lit with warm lamp inside
    bays=[(left0,dleft,0.55),(dright,right1,0.7)]
    for xa,xb,zp in bays:
        ww=xb-xa-.22;
        if ww>.6:
            add_lattice_window_y(acc,(xa+xb)/2,front,zp+1.62,min(ww,1.5),.68,facing,W_DARK_Z,EM_WIN if (rng.random()<.25 or green) else OCHRE,bars_x=4,bars_z=2)
    # timber frame posts at facade, corner columns & beams
    for xc in (-W/2+.17, W/2-.17):
        acc.cylinder((xc,front,.28),(xc,front,H-.20),.14,.12,14,mat=W_AGE_Z if thatch else W_RED_Z)
        acc.box((xc,front+facing*.04,.24),(.38,.38,.24),mat=STONE_W if not thatch else DAUB)
    acc.box((0,front,H-.15),(W+.25,.22,.28),mat=W_AGE_X if thatch else W_RED_X)
    acc.box((0,front+facing*.03,.90),(W-.15,.10,.18),mat=W_AGE_X)
    # side and back plaster walls
    for sx in (-1,1):
        acc.box((sx*(W/2-.10),0,.12+(H-.26)/2),(.20,D-.24,H-.26),mat=wall_mat)
        acc.box((sx*(W/2-.04),facing*D*.12,.55),(.14,D*.35,.65),mat=W_AGE_Z if thatch else W_RED_Z)
        if not thatch: add_lattice_window_x(acc,sx*(W/2+.02),facing*D*.12,H-1.1,1.0,.62,sx,W_DARK_Z,OCHRE,bars_y=3,bars_z=2)
    acc.box((0,back,.12+(H-.26)/2),(W-.28,.20,H-.26),mat=wall_mat)
    acc.box((0,back+facing*.10,H-1.15),(W*.34,.10,.55),mat=W_AGE_X)
    npl=4
    for j in range(npl):
        yy=back+(front-back)*(j+.5)/npl; acc.box((0,yy,.21),(W-.6,(front-back)/npl-.07,.05),mat=W_DECK)
    # roof
    ov=.55; h=(.34 if not thatch else .45)*(D+2*ov); zR=EAVE+h
    if thatch: add_thatch_roof(acc,W,D,EAVE,zR,overhang=ov,top_mat=W_AGE_X)
    elif hip: add_hip_roof(acc,W,D,EAVE,zR,overhang=ov,tile=roof_mat,ornate=False,wall_mat=wall_mat,raft_mat=W_AGE_X)
    else: add_gable_roof(acc,W,D,EAVE,zR,overhang=ov,tile=roof_mat,wall_mat=wall_mat,raft_mat=W_AGE_X)
    # --- usage-driven age on the house: damp plinth, peeling plaster, exposed brick, cracks, soot drips, moss and facade grime ---
    rp=random.Random(seed+407)
    for sx in (-1,1):
        xf=sx*(W/2+.010)
        for k in range(3):
            yc=rp.uniform(-D*.35,D*.35); w=rp.uniform(.32,1.05); hh=rp.uniform(.15,.34); zc=.12+hh/2+rp.uniform(0,.11)
            mm='WEATH' if rp.random()<.55 else ('H_MOSS' if rp.random()<.70 else DAMP)
            acc.ellipsoid((xf+sx*.006,yc,zc),(.014,w*.44,hh*.55),mm,nu=12,nv=6,seed=int(abs(yc*17)+abs(zc*11)+seed),wobble=.22)
        for k in range(3):
            yc=rp.uniform(-D*.40,D*.40); w=rp.uniform(.30,.8); hh=rp.uniform(.25,.7); zc=rp.uniform(.42,min(1.3,H-.8))
            mm=('WEATH' if rp.random()<.72 else ('BRICK' if rp.random()<.38 else 'H_GRIME'))
            acc.ellipsoid((xf+sx*.004,yc,zc),(.013,w*.43,hh*.52),mm,nu=12,nv=6,seed=int(abs(yc*23)+abs(zc*7)+seed+9),wobble=.24)
        for k in range(0):
            yc=rp.uniform(-D*.30,D*.30); zc=rp.uniform(.65,H-.9); ln=rp.uniform(.4,.8)
            acc.box((xf+sx*.003,yc,zc),(.008,.017,ln),mat='WEATH' if rp.random()<.55 else 'H_MUDSTAIN',rot=(rp.uniform(-52,52),0,rp.uniform(-6,6)))
        for k in range(0):
            yc=rp.uniform(-D*.26,D*.26); zc=rp.uniform(H*.8,H-.26); hh=rp.uniform(.3,.65); ww=rp.uniform(.06,.15)
            acc.box((xf+sx*.005,yc,zc),(.010,ww*.45,hh*.55),mat='H_MUDSTAIN',rot=(rp.uniform(-5,5),0,rp.uniform(-2,2)))
        if rp.random()<.7:
            yy=rp.uniform(-D*.28,D*.28); acc.ellipsoid((sx*(W/2+.17),yy,.11),(rp.uniform(.10,.19),rp.uniform(.18,.28),.09),'H_MOSS',nu=10,nv=5,seed=seed+rp.randrange(97),wobble=.10)
    # front facade: dark damp/peel patches only where solid wall strips flank the door (never over the opening)
    yf=front+facing*.116
    for (xa,xb) in [(left0,dleft),(dright,right1)]:
        ww=min(.50,max(.22,(xb-xa)*.64))
        if (xb-xa)>.25:
            xc=(xa+xb)*.5
            acc.ellipsoid((xc,yf+facing*.004,.38),(ww*.5,.013,.16),'WEATH' if rp.random()<.80 else 'DAMP',nu=12,nv=6,seed=int(xc*13)+7,wobble=.22)
            acc.ellipsoid((xc+rp.uniform(-.08,.08),yf+facing*.004,.76),(min(ww,.36)*.5,.012,rp.uniform(.13,.22)),'WEATH',nu=12,nv=6,seed=int(xc*17)+8,wobble=.24)
            acc.ellipsoid((xc+rp.uniform(-.08,.08),yf+facing*.004,min(H-.5,1.47)),(min(ww,.28)*.5,.012,rp.uniform(.11,.22)),'WEATH',nu=12,nv=6,seed=int(xc*21)+11,wobble=.21)
    # threshold stain/trodden mud at the foot of the door
    for xc in (dleft,dright):
        acc.box((xc,front+facing*.20,.10),(.30,.22,.018),mat='H_MUDSTAIN',rot=(0,0,rp.uniform(-10,10)))
    if yard:
        _house_yard(acc,rp,W,D,H,facing)
    if chimney:
        # chimney planted on the real ridge axis inside ridge span; old W*.28 hip stacks floated off the short hip ridge
        if hip:
            rh_eX=W/2+ov*.92; rh_eY=D/2+ov; rh_R=max(.35,rh_eX-.65*rh_eY); chim_x=min(W*.24,rh_R*.55)
        else:
            chim_x=min(W*.24,W/2+.10)
        chim_y=0.0
        acc.box((chim_x,chim_y,zR+.02),(.55,.55,1.20),mat=BRICK)
        acc.box((chim_x,chim_y,zR+.68),(.75,.75,.16),mat=STONE_W)
        acc.box((chim_x,chim_y-.30,zR+.02),(.7,.15,.8),mat=DAUB)
        acc.ellipsoid((chim_x,chim_y,zR+.80),(.38,.42,.33),THATCH if thatch else TILE_OLD,nu=10,nv=5,seed=seed+55,wobble=.08)
    ob=acc.build(bevel=.012,bevel_segments=2,bevel_angle=45.0)
    # a small exterior hanging oil lamp near door for occupied-house feel
    anchor=(cx+dx+dw*.55, cy+front+facing*.38, ground_z+H+.05)
    make_lantern(f'LANTERN_{bname}_door', anchor, drop=.48, body_r=.14, body_h=.24, mat=EM_IVORY if not thatch else EM_AMB, tassel=False, phase=(seed*0.6)%6.28, sway_amp=.8)
    if chimney:
        make_smoke_column('SMOKE_'+bname, (cx+chim_x, cy, ground_z+zR+1.10), size=(.50,.50,1.9), density=.40, speed=.45, phase=(seed*.5)%6.28, color=(.74,.70,.64))
    return ob, {'front':front,'EAVE':EAVE,'zR':zR}

def build_rural_hut(bname, cx, cy, W=5.6, D=4.5, H=2.45, facing=-1, seed=1, wall_mat=DAUB, thatch=True, door_x=None, ground_z=0.0, chimney=True):
    if door_x is None: door_x=W*.15
    return build_house(bname,cx,cy,W=W,D=D,H=H,facing=facing,wall_mat=wall_mat,thatch=thatch,seed=seed,door_x=door_x,ground_z=ground_z,ajar=True,chimney=chimney)
