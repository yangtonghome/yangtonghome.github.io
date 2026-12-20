# boats.py -- Bian River cargo barges, passenger boats, sampans: wet timber hulls, deckhouses, masts, cargo, ropes
from common import *
from props import *
from architecture_a import add_gable_roof, add_eave_rafters, add_lattice_window_y
from architecture_c import add_lattice_window_x
import math, random
from mathutils import Vector, Matrix

def half_width(t,B):
    if t<=.55:
        f=.84+.16*(t/.55)**.8
    else:
        f=1.0-.84*((t-.55)/.45)**1.7
    return B*.5*f

def add_hull(acc,L,B,deck_h=.70,rng=None,mat=W_BOAT):
    rng=rng or random.Random(1); nst=17; mi=acc._m(mat)
    dz=[0,.26,.56,.88,1.20,1.50,1.75,1.95]; wf=[1.0,.90,.80,.63,.42,.20,.06,0.0]; rings=[]
    for i in range(nst):
        t=i/(nst-1); x=-L/2+L*t; fw=half_width(t,B); gun=deck_h+.20*t*t+.10*(1-t)*(1-t); ring=[]
        for k in range(8): ring.append((x,-fw*wf[k],gun-dz[k]))
        for k in range(7,0,-1): ring.append((x,fw*wf[k],gun-dz[k]))
        rings.append(ring)
    for i in range(nst):
        st=len(acc.verts); acc.verts.extend(rings[i])
        if i<nst-1:
            for k in range(14):
                acc.faces.append((st+k,st+k+1,st+15+k+1,st+15+k)); acc.fmat.append(mi); acc.sm.append(True)
    for i,rev in [(0,True),(nst-1,False)]:
        st=i*15; ci=len(acc.verts); acc.verts.append((rings[i][0][0],0,sum(p[2] for p in rings[i])/len(rings[i])))
        for k in range(14):
            f=(ci,st+k+1,st+k) if rev else (ci,st+k,st+k+1)
            acc.faces.append(f); acc.fmat.append(mi); acc.sm.append(True)
    # strake seams / caulking raised moldings follow the lofted shell (six plank seams per side), reading as a framed planked hull
    for sgn,idx,ss in [(1,14,.022),(1,13,.025),(1,12,.024),(1,11,.030),(1,10,.028),(-1,1,.022),(-1,2,.025),(-1,3,.024),(-1,4,.030),(-1,5,.028)]:
        pts=[Vector((r[idx][0],sgn*(abs(r[idx][1])+ss),r[idx][2]+.007)) for r in rings]
        acc.tube(pts,ss,mat=W_AGE_X if (idx%2) else W_DARK_X,sides=6,radii=[ss]*len(pts))
    # butt joints / iron fasteners every few stations: vertical seam pieces and rusted nail heads
    for i in range(1,nst-1,3):
        for sgn,(ia,ib) in [(1,(14,12)),(-1,(1,3))]:
            pa=rings[i][ia]; pb=rings[i][ib]
            acc.tube([Vector((pa[0],sgn*(abs(pa[1])+.028),pa[2]+.008)),Vector((pb[0],sgn*(abs(pb[1])+.028),pb[2]+.008))],.014,mat=W_DARK_X,sides=5)
            acc.ellipsoid((pa[0],sgn*(abs(pa[1])+.040),pa[2]+.018),(.034,.020,.034),RUST if i%2 else IRON,nu=10,nv=5,seed=i+sgn)
    return nst,rings

def add_deck_and_trim(acc,L,B,deck_h,rng):
    n=int(L/.55)
    for i in range(n):
        x=-L/2+.25+i*L/n; t=(x+L/2)/L; w=2*half_width(t,B)*.89; mat=W_DECK if rng.random()<.65 else (W_AGE_X if rng.random()<.6 else W_BOAT)
        acc.box((x,0,deck_h-.035),(.50,w,.06),mat=mat)
    for sx in (-1,1):
        gpts=[]; spts0=[]; spts1=[]
        for i in range(17):
            t=i/16; x=-L/2+L*t; fw=half_width(t,B); gun=deck_h+.20*t*t+.10*(1-t)*(1-t)
            gpts.append(Vector((x,sx*fw*.98,gun+.04))); spts0.append(Vector((x,sx*fw*.90,gun-.30))); spts1.append(Vector((x,sx*fw*.78,gun-.62)))
        acc.tube(gpts,.075,mat=W_RED_X if sx<0 else W_AGE_X,sides=7)
        acc.tube(spts0,.024,mat=W_DARK_X,sides=5); acc.tube(spts1,.022,mat=W_DARK_X,sides=5)
        for k in range(5):
            t=.12+.18*k; x=-L/2+L*t; fw=half_width(t,B); gun=deck_h+.20*t*t+.10*(1-t)*(1-t)
            acc.cylinder((x,sx*fw*.94,gun-.16),(x,sx*fw*.94,gun+.18),.055,.045,8,mat=W_AGE_Z)
            acc.torus((x,sx*fw*.94,gun+.14),.07,.020,axis='Z',mat=ROPE,major_seg=10,minor_seg=4)
    acc.tube([Vector((L/2-.55,0,deck_h+.05)),Vector((L/2-.15,0,deck_h+.45)),Vector((L/2+.05,0,deck_h+.85))],.15,mat=W_BOAT,sides=10,radii=[.20,.15,.10])
    acc.ellipsoid((L/2+.05,0,deck_h+.89),(.10,.14,.10),W_AGE_X,nu=10,nv=5)
    acc.tube([Vector((-L/2+.4,0,deck_h+.05)),Vector((-L/2+.15,0,deck_h+.45)),Vector((-L/2,0,deck_h+.75))],.14,mat=W_BOAT,sides=10,radii=[.19,.14,.09])
    acc.cylinder((L*.34,0,deck_h+.05),(L*.34,0,deck_h+.50),.11,.09,10,mat=W_RED_Z)
    acc.torus((L*.34,0,deck_h+.26),.18,.035,axis='Z',mat=W_AGE_X,major_seg=14,minor_seg=5)
    acc.ellipsoid((L*.34,0,deck_h+.55),(.12,.12,.12),W_AGE_X,nu=10,nv=5)

def rope_coil(acc, center, r=.27, loops=4, tails=True, rng=None):
    # One continuous helical hemp hank contacting the deck: turns step inward and rise one rope diameter so coils stack and touch (no floating tori).
    rng=rng or random.Random(1); cx,cy,z=center; ph=rng.uniform(0,2*PI); nt=int(max(2,loops)); per=14
    lead_end=Vector((cx+rng.uniform(.55,1.15),cy+rng.uniform(-.35,.35),z+.042)); lead_mid=Vector((cx+r*.85,cy,z+.055))
    acc.tube([lead_end,lead_mid],.040,mat=ROPE,sides=7,radii=[.030,.045])
    pts=[]
    for j in range(nt*per+2):
        t=j/per; ang=2*PI*t+ph; rad=max(.06,r*(1-.13*t)+.012*math.sin(t*3.1))
        zz=z+.045+.088*t+.008*math.sin(ang*2+ph)
        pts.append(Vector((cx+rad*math.cos(ang)+.012*math.sin(t*2), cy+rad*math.sin(ang)+.012*math.cos(t*3), zz)))
    acc.tube(pts,.047,mat=ROPE,sides=8)
    endp=pts[-1]; tail=[endp,Vector((cx+rng.uniform(.4,.8),cy+rng.uniform(-.25,.25),z+.06)),Vector((cx+rng.uniform(.9,1.5),cy+rng.uniform(-.4,.4),z+.04))]
    acc.tube(tail,.038,mat=ROPE,sides=7,radii=[.046,.040,.030])
    acc.ellipsoid((cx,cy,z+.05),(.07,.05,.06),ROPE,nu=10,nv=5,seed=7,wobble=.14)

def add_oar(acc, base, tip, shaft_mat=W_PALE_X, blade_mat=W_AGE_X, radius=.050):
    p0=Vector(base); p1=Vector(tip); acc.tube([p0,(p0+p1)*.5,p1],radius,mat=shaft_mat,sides=7,radii=[radius*1.15,radius,radius*.8])
    d=(p1-p0).normalized(); c=p1+d*.15; acc.ellipsoid((c.x,c.y,c.z),(.19,.09,.025),blade_mat,nu=12,nv=6)

def add_oars(acc,L,B,deck_h,quay_side,rng):
    for sx in (-1,1):
        for k in range(2):
            t=.12+.22*k; x=-L/2+L*t+1.0; y=sx*(B*.42); base=(x,y,deck_h+.13); tip=(x-rng.uniform(.8,1.25),sx*(B*.48+rng.uniform(.15,.35)),-0.18-rng.uniform(0,.12))
            add_oar(acc,base,tip,radius=.055)
    base=(-L/2+.65,quay_side*B*.30,deck_h+.35); tip=(-L/2-.75,quay_side*B*.36,-0.45)
    add_oar(acc,base,tip,shaft_mat=W_AGE_Z,radius=.085)
    acc.ellipsoid((base[0],base[1],base[2]+.12),(.08,.08,.12),IRON,nu=10,nv=5)

def furled_canvas(acc, cx, yy, ztop, ylen, rng, seed=0):
    """Tied bundle of furled sail canvas under yard: overlapping plicated lobes + ragged hanging flaps + hemp bands (not rolled sausage cylinders)."""
    n=9
    for i in range(n):
        t=i/(n-1); x=cx+(t-.5)*ylen*.92+rng.uniform(-.05,.05)
        rx=rng.uniform(.12,.24); ry=rng.uniform(.11,.17); rz=rng.uniform(.07,.13)
        zc=ztop-.12-rng.uniform(.0,.16)+.06*math.sin(t*PI)
        acc.ellipsoid((x, yy+rng.uniform(-.03,.03),zc),(rx,ry,rz),SAIL,nu=14,nv=8,wobble=.14,seed=seed+i*3+1)
    for k in range(7):
        x=cx+rng.uniform(-.42,.42)*ylen; yw=yy+rng.uniform(-.05,.05); zt=ztop-.17+rng.uniform(-.08,.02)
        w=rng.uniform(.12,.28); drop=rng.uniform(.20,.55); skew=rng.uniform(-.05,.05)
        pts=[(x-w/2,yw,zt),(x+w/2,yw,zt),(x+w*.35+skew,yw+skew,zt-drop),(x-w*.55+skew,yw+skew,zt-drop*.85)]
        acc.add(pts,[(0,1,2,3)],SAIL,True)
    for xf in (-.36,-.06,.28):
        xf2=cx+xf*ylen; rb=.24
        acc.torus((xf2,yy,ztop-.14),rb,.023,axis='X',mat=ROPE,major_seg=14,minor_seg=5)
        acc.ellipsoid((xf2+rng.uniform(-.04,.04),yy+rng.uniform(-.04,.04),ztop-.02),(.07,.06,.08),ROPE,nu=8,nv=4,seed=seed+5)

def add_mast(acc, pivot_x, deck_h, mast_len, tilt_deg=0.0, collapsed=False, L=20.0, B=5.0, quay_side=1, rng=None):
    rng=rng or random.Random(7); dirv=Vector((.04,0,1)).normalized() if tilt_deg<=0 else Vector((math.sin(math.radians(tilt_deg)),0,math.cos(math.radians(tilt_deg)))).normalized()
    base=Vector((pivot_x,0,deck_h+.15)); ptop=base+dirv*mast_len
    acc.tube([base,base+dirv*mast_len*.45,base+dirv*mast_len*.78,ptop],.22,mat=W_BOAT,sides=12,radii=[.28,.21,.16,.10]); acc.ellipsoid((ptop.x,ptop.y,ptop.z+.10),(.11,.11,.16),W_AGE_X,nu=10,nv=6); acc.torus((ptop.x,ptop.y,ptop.z+.20),.06,.025,axis='Z',mat=BRONZE,major_seg=12,minor_seg=4)
    if not collapsed:
        # only two hemp mast lashings (no periodic iron pipe clamps)
        for z in (deck_h+2.0,deck_h+4.5): acc.torus((pivot_x,0,z),.25,.022,axis='Z',mat=ROPE,major_seg=14,minor_seg=5)
        anchors=[Vector((min(L*.42,pivot_x+3.1),quay_side*.45,deck_h+.12)),Vector((max(-L*.38,pivot_x-3.6),quay_side*.2,deck_h+.14)),Vector((min(L*.30,pivot_x+2.3),-quay_side*.42,deck_h+.12)),Vector((max(-L*.28,pivot_x-2.4),-quay_side*.30,deck_h+.13))]
        for a in anchors:
            mid=(ptop+a)*.5+Vector((rng.uniform(-.12,.12),rng.uniform(-.12,.12),-rng.uniform(.35,.75))); acc.tube([ptop,mid,a],.019,mat=ROPE,sides=5,radii=[.025,.020,.028]); acc.ellipsoid((a.x,a.y,a.z+.04),(.06,.05,.07),W_DECK,nu=9,nv=5,seed=int(a.x*10)+2)
        for k in range(5):
            zz=deck_h+1.45+k*.95; acc.box((pivot_x+.18+rng.uniform(-.02,.02),0,zz),(.34,.04+rng.uniform(0,.02),.032),rot=(0,0,rng.uniform(-3,3)),mat=ROPE)
        yard_z=deck_h+mast_len*.72; ylen=min(5.2,L*.28)
        acc.tube([Vector((pivot_x-ylen/2,0,yard_z)),Vector((pivot_x,0,yard_z+.02)),Vector((pivot_x+ylen/2,0,yard_z))],.085,mat=W_RED_X,sides=9)
        # furled sail tied under the yard: irregular folded canvas lobes with ragged hanging flaps and hemp bands
        furled_canvas(acc,pivot_x,0.05,yard_z-.05,ylen*.93,rng,seed=int(pivot_x*10)+3)
        for off in (-.45,.42): acc.tube([Vector((pivot_x+off*ylen,0,yard_z+.10)),Vector((pivot_x+off*ylen*.9,0,yard_z-.10))],.014,mat=ROPE,sides=4)
    else:
        for k in (1,3):
            pp=base+dirv*(mast_len*(.20+.30*k)); acc.torus((pp.x,pp.y,pp.z),.24,.022,axis='X',mat=ROPE,major_seg=12,minor_seg=4)
        # lowered mast rests on deck; furled canvas bundled alongside it, tied with hemp lashings and frayed flaps
        furled_canvas(acc,pivot_x,quay_side*B*.30,deck_h+.30,1.9,rng,seed=int(pivot_x*10)+7)
        acc.tube([ptop,ptop+Vector((0,0,-.35)),ptop+Vector((0,0,-.75))],.02,mat=ROPE,sides=5)
    return ptop

def add_cabin(name, root, cx_cab, deck_h, clen, cwid, Hc=1.62, quay_side=1, seed=3, roof_mat=TILE_OLD):
    cab=MeshAcc(name+'_Cabin', (cx_cab,0,deck_h), '01_Ships', smooth=True); rng=random.Random(seed+71)
    cab.box((0,0,.04),(clen+.15,cwid+.15,.13),mat=W_DECK)
    EAVE=Hc+.32; door_x=clen*.10; dw=.95; dh=min(1.12,Hc-.35)
    for sy in (-1,1):
        yw=sy*(cwid/2-.08); l0=-clen/2+.12; l1=door_x-dw/2; r0=door_x+dw/2; r1=clen/2-.12
        for xa,xb in [(l0,l1),(r0,r1)]:
            if xb-xa>.1: cab.box(((xa+xb)/2,yw,Hc/2),(xb-xa,.19,Hc-.12),mat=W_AGE_Z if sy==quay_side else W_BOAT)
        if Hc-.12-(dh+.10)>0.04: cab.box((door_x,yw,(dh+.10+Hc-.12)/2),(dw,.19,Hc-.12-dh-.10),mat=W_AGE_Z)
        cab.box((door_x-dw/2-.06,yw+sy*.07,dh*.5+.06),(.12,.22,dh+.08),mat=W_DARK_Z)
        cab.box((door_x+dw/2+.06,yw+sy*.07,dh*.5+.06),(.12,.22,dh+.08),mat=W_DARK_Z)
        cab.box((door_x,yw+sy*.09,dh+.10),(dw+.30,.24,.18),mat=W_AGE_X)
        cab.box((door_x,yw-sy*.22,.08+dh*.5),(dw*.85,.06,dh-.10),mat=DAMP)
        hinge=Vector((r0,yw+sy*.16,.08)); yaw=-sy*30 if sy==quay_side else -sy*17; dv=Vector((-math.cos(math.radians(yaw)),-math.sin(math.radians(yaw)),0))*dw*.88
        cen=hinge+dv*.5+Vector((0,0,dh*.5)); cab.box((cen.x,cen.y,cen.z),(dw*.88,.07,dh-.08),rot=(0,0,yaw),mat=W_AGE_Z if sy==quay_side else W_BOAT)
        cab.torus((r0,yw+sy*.23,.24),.06,.020,axis='X',mat=IRON,major_seg=10,minor_seg=4)
        wl=min(.68,(l1-l0)*.8); wr=min(.68,(r1-r0)*.8)
        if wl>.35: add_lattice_window_y(cab,l0+(l1-l0)*.55,yw,Hc*.65,wl,.50,sy,W_DARK_Z,EM_WIN if sy==quay_side else OCHRE,bars_x=4,bars_z=2)
        if wr>.35: add_lattice_window_y(cab,r0+(r1-r0)*.55,yw,Hc*.65,wr,.50,sy,W_DARK_Z,EM_WIN if sy==quay_side else OCHRE,bars_x=4,bars_z=2)
        cab.box((0,yw,Hc*.36),(clen,.10,Hc*.66),mat=W_AGE_Z if sy==quay_side else W_BOAT)
    for sx in (-1,1):
        xw=sx*(clen/2-.09); cab.box((xw,0,Hc/2),(.19,cwid-.16,Hc-.12),mat=W_BOAT)
        add_lattice_window_x(cab,sx*(clen/2+.02),0,Hc*.64,min(.8,cwid*.42),.48,sx,W_DARK_Z,EM_WIN if sx>0 else OCHRE,bars_y=4,bars_z=2)
        for sy in (-1,1): cab.cylinder((xw,sy*(cwid*.43-.04),.12),(xw,sy*(cwid*.43-.04),Hc+.08),.12,.10,12,mat=W_RED_Z)
    cab.box((0,0,Hc-.12),(clen+.20,.28,.24),mat=W_RED_X); cab.box((0,0,Hc+.14),(clen+.15,.16,.14),mat=W_AGE_X)
    ov=.32; zR=EAVE+.38*(cwid+2*ov); add_gable_roof(cab,clen,cwid,EAVE,zR,overhang=ov,tile=roof_mat,ridge_mat=TILE_RIDGE,top_mat=W_RED_X,wall_mat=W_BOAT,raft_mat=W_AGE_X,sag=.022)
    cab.box((0,quay_side*(cwid/2+.12),.03),(clen*.32,.55,.10),mat=W_DECK)
    ob=cab.build(bevel=.008,bevel_segments=1,bevel_angle=55.0); ob.parent=root; ob.location=Vector((cx_cab,0,deck_h))
    return ob, {'cab_cx':cx_cab,'clen':clen,'cwid':cwid,'Hc':Hc,'door_local':(door_x,quay_side*(cwid/2+.32),deck_h+dh*.55)}

def add_cargo(acc, L, B, deck_h, profile='grain', zone=None, pivot_x=None, seed=1, quay_side=1):
    rng=random.Random(seed+400); z0=deck_h+.03
    if zone is None: zone=(max(-L*.28+1.2,-L*.36),min(L*.40,L*.5-1.0))
    x0,x1=zone
    if profile=='grain':
        x=x0+.3; row=0
        while x<x1-.25:
            for yi,yoff in enumerate((-B*.27,0.0,B*.27)):
                if pivot_x is not None and abs(x-pivot_x)<.60 and yi==1: continue
                if rng.random()<.10: continue
                zz=z0+rng.uniform(.14,.19); add_sack(acc,(x+rng.uniform(-.08,.08),yoff+rng.uniform(-.10,.10),zz),(rng.uniform(.30,.37),rng.uniform(.22,.28),rng.uniform(.25,.34)),seed=row*5+yi,wobble=.07)
                if rng.random()<.72 and yi!=1: add_sack(acc,(x+rng.uniform(-.12,.12),yoff+rng.uniform(-.10,.10),zz+.56),(rng.uniform(.28,.34),rng.uniform(.20,.26),rng.uniform(.24,.30)),seed=row*5+yi+31,wobble=.07)
            if row%3==2: add_crate(acc,(x+B*.14+rng.uniform(-.1,.1),rng.uniform(-.35,.35),z0),(.42,.34,.38),mat=W_PALE_X)
            if row%4==1: add_jar(acc,(x-B*.26+rng.uniform(-.1,.1),rng.uniform(-.25,.25),z0),r=.15,h=.34,mat=CSTONE,lid=True)
            x+=rng.uniform(.92,1.15); row+=1
    elif profile=='mixed':
        x=x0+.2; row=0
        while x<x1-.3:
            r=rng.random()
            if r<.40:
                for yi,yoff in enumerate((-B*.27,B*.27)):
                    if pivot_x is not None and abs(x-pivot_x)<.55 and yi==1: continue
                    add_sack(acc,(x+rng.uniform(-.1,.1),yoff+rng.uniform(-.08,.08),z0+.42),(.32,.23,.30),seed=row*9+yi,wobble=.07)
            elif r<.65: add_crate(acc,(x+rng.uniform(-.2,.2),rng.uniform(-.55,.55),z0+.04),(rng.uniform(.48,.72),rng.uniform(.38,.52),rng.uniform(.32,.48)),mat=W_PALE_X if rng.random()<.5 else W_AGE_X,rope=rng.random()<.4)
            elif r<.80: add_bundle_roll(acc,(x,rng.uniform(-.7,.7),z0+.22),length=rng.uniform(.8,1.3),radius=.18,axis='Y',mat=rng.choice((CL_INDIGO,CL_RED,CL_OCHRE,CL_WHT)))
            elif r<.92: add_jar(acc,(x+rng.uniform(-.3,.3),rng.uniform(-.7,.7),z0),r=.16,h=.36,mat=rng.choice((CSTONE,CSEAL,CRED)),lid=True)
            else: add_basket(acc,(x,rng.uniform(-.5,.5),z0+.05),r=.23,h=.27,fill=FD_GRAIN)
            x+=rng.uniform(.85,1.15); row+=1
    elif profile=='ceramic':
        x=x0+.35; row=0
        while x<x1-.25:
            for k in range(4):
                yy=-B*.30+k*.17
                if k%2==0: add_jar(acc,(x+rng.uniform(-.08,.08),yy,z0),r=.15,h=.32,mat=rng.choice((CSTONE,CELADON,CWHT,CRED,CSEAL)),lid=True)
                else: add_bowl(acc,(x+rng.uniform(-.05,.05),yy,z0+.02),r=rng.uniform(.12,.18),mat=rng.choice((CWHT,CELADON,CSTONE)))
            if row%2==0: add_crate(acc,(x,rng.uniform(-.12,.12),z0+.04),(.55,.42,.28),mat=W_AGE_X)
            x+=rng.uniform(.72,.92); row+=1
        for k in range(3): add_crate(acc,(x0+.45+k*.55,B*.15+rng.uniform(-.1,.1),z0+.03),(.5,.40,.30),mat=W_AGE_X)
    elif profile=='timber':
        for lane,yoff in enumerate((-B*.32,-B*.11,B*.11,B*.32)):
            for tier in range(2):
                for k in range(5):
                    x=x0+.25+k*(x1-x0-.6)/4; xx=x+rng.uniform(-.15,.15);
                    acc.cylinder((xx-.4,yoff,z0+.10+tier*.28),(xx+1.5,yoff,z0+.10+tier*.28),.12,.10,10,mat=W_BOAT if k%2 else W_PALE_X)
                acc.tube([Vector((x0-.1,yoff,z0+.40+tier*.25)),Vector((x1*.55,yoff,z0+.40+tier*.25))],.015,mat=ROPE,sides=5)
        add_basket(acc,(x1-.7,-B*.25,z0+.05),r=.23,h=.25,fill=FD_GRAIN)
    elif profile=='cloth':
        x=x0+.3; row=0
        while x<x1-.3:
            for k in range(3):
                yy=-B*.27+k*.22; add_bundle_roll(acc,(x+rng.uniform(-.05,.05),yy,z0+.22+rng.uniform(-.02,.03)),length=rng.uniform(.9,1.25),radius=rng.uniform(.15,.20),axis='Y',mat=rng.choice((CL_INDIGO,CL_RED,CL_OCHRE,CL_WHT,CL_JADE)))
                if rng.random()<.5: add_bundle_roll(acc,(x+rng.uniform(-.05,.05),yy,z0+.49),length=.9,radius=.16,axis='Y',mat=rng.choice((CL_FADED,CL_HEMP,CL_INDIGO)))
            x+=rng.uniform(.9,1.15); row+=1
    rope_coil(acc,(x0-.15,quay_side*(B*.34),z0+.08),r=.30,loops=4,rng=rng)
    rope_coil(acc,(x1-.35,-quay_side*(B*.34),z0+.08),r=.21,loops=3,rng=rng)
    add_bucket(acc,(x0+.2,-quay_side*(B*.36),z0+.02),r=.18,h=.30,water=True)
    add_bowl(acc,(x0+.7,quay_side*(B*.37),z0+.02),r=.13,mat=CWHT,soup=FD_SOUP)
    add_sack(acc,(x1-.3,quay_side*(B*.34),z0+.05),(.30,.25,.20),seed=seed+9)
    acc.box((x1-.6,-quay_side*(B*.34),z0+.01),(.35,.26,.04),mat=CL_WHT,rot=(0,0,17))

def build_ship(name, x, y, rot_deg=0.0, L=20.0, B=5.0, profile='grain', mast='up', mast_len=10.3, tilt_deg=0.0, cabin=True, cabin_len=4.8, cabin_wid=3.2, cabin_h=1.62, quay_side=1, seed=1, hero=False, smoke=False, collection='01_Ships', bevel=0.0):
    rng=random.Random(seed+911); deck_h=.70; acc=MeshAcc(name, (0,0,0), collection, smooth=True)
    add_hull(acc,L,B,deck_h,rng); add_deck_and_trim(acc,L,B,deck_h,rng); add_oars(acc,L,B,deck_h,quay_side,rng)
    cx_cab=-L*.27 if cabin else None; clen=min(cabin_len,L*.30); cwid=min(cabin_wid,B*.76); Hc=cabin_h; pivot_x=L*.10
    z_start=(cx_cab+clen/2+.45) if cabin else -L*.15; z_end=min(L*.42,L*.5-1.0)
    add_cargo(acc,L,B,deck_h,profile=profile,zone=(z_start,z_end),pivot_x=(pivot_x if mast!='none' else None),seed=seed,quay_side=quay_side)
    top_local=None
    if mast!='none': top_local=add_mast(acc,pivot_x,deck_h,mast_len,tilt_deg=(tilt_deg if mast=='lowered' else 0.0),collapsed=(mast=='lowered'),L=L,B=B,quay_side=quay_side,rng=rng)
    stx=(cx_cab+clen/2+.60) if cabin else pivot_x+.8; sty=quay_side*B*.30
    add_clay_stove(acc,stx,sty,deck_h+.04,w=.52,d=.42,h=.44); add_iron_pot(acc,(stx,sty,deck_h+.60),radius=.16,height=.16,mat=IRON,lid=False); add_bowl(acc,(stx-.26,sty+.13,deck_h+.05),r=.10,mat=CSTONE,soup=FD_SOUP); add_bucket(acc,(stx+.35,sty+.18,deck_h+.02),r=.14,h=.24,mat=W_BOAT)
    root=acc.build(bevel=bevel,bevel_segments=0,bevel_angle=45); root.location=Vector((x,y,WATER_Z)); root.rotation_euler=(0.0,0.0,math.radians(rot_deg))
    cab_ob=None; cabinfo=None
    if cabin: cab_ob,cabinfo=add_cabin(name,root,cx_cab,deck_h,clen,cwid,Hc,quay_side=quay_side,seed=seed)
    if mast=='up' and top_local is not None:
        pl=make_plain_cloth_strip(name+'_Pennant',(0,0,0),.22,1.15,facing='S',mat=CL_VERM if seed%2 else CL_INDIGO,amp=.12,speed=1.6,phase=(seed*.7)%6.28,nu=3,nv=14)
        pl.parent=root; pl.location=top_local+Vector((.04,.02,.22))
    if cabin and hero:
        lon=(cx_cab+clen*.28,quay_side*(cwid/2+.14),deck_h+Hc+.10); lob=make_lantern(name+'_Lantern',(0,0,0),drop=.38,body_r=.17,body_h=.27,mat=EM_AMB,tassel=True,phase=(seed*.4)%6.28,sway_amp=1.0); lob.parent=root; lob.location=Vector(lon)
    if smoke:
        D=Matrix.Rotation(math.radians(rot_deg),3,'Z'); wrig=Vector((x,y,WATER_Z))+D@Vector((stx,sty,deck_h+.91)); make_smoke_column('SMOKE_'+name,wrig+Vector((0,0,1.35)),size=(.75,.75,2.7),density=.52,speed=.55,phase=(seed*.33)%6.28,color=(.80,.75,.68))
    ANIM_STATE['boats'].append({'obj':root,'x':x,'y':y,'z':WATER_Z,'rot':rot_deg,'bob':.022 if L>12 else .035,'roll':1.4 if L>12 else 2.3,'pitch':.55 if L>12 else .9,'phase':(seed*.37)%6.28,'speed':.55 if hero else rng.uniform(.6,.9),'mast':mast})
    return {'root':root,'cabin':cab_ob,'center':(x,y,WATER_Z),'deck_h':deck_h,'pivot_x':pivot_x,'local_deck':(stx,sty,deck_h),'cab_cx':cx_cab,'cabin_len':clen,'cabin_wid':cwid,'quay_side':quay_side,'top_local':top_local,'rot_deg':rot_deg,'L':L,'B':B}

def add_gangplank(name, boat_center, rot_deg, B, deck_h, local_x, side=1, bank_y=14.8, gang_z=0.09, collection='01_Ships'):
    cx,cy,_=boat_center; D=Matrix.Rotation(math.radians(rot_deg),3,'Z'); sw=Vector((cx,cy,WATER_Z))+D@Vector((local_x,side*(B*.42),deck_h+.18)); ew=Vector((sw.x+1.4,bank_y,gang_z))
    acc=MeshAcc(name,(0,0,0),collection,smooth=False); dv=ew-sw; ln=dv.length; mid=(sw+ew)*.5+Vector((0,0,-.06)); rz=math.degrees(math.atan2(-dv.x,dv.y))
    for off in (-.32,0.0,.32):
        for a,b in [(sw,mid),(mid,ew)]:
            c=(a+b)*.5; d=b-a; l=d.length; ang=math.degrees(math.atan2(-d.x,d.y));
            acc.box((c.x+off,c.y,c.z+.05),(.30,l+.05,.065),rot=(0,0,ang),mat=W_DECK if off!=0 else W_AGE_X)
    for k in range(10):
        t=k/9; q=sw+(ew-sw)*t+Vector((0,0,-.07*math.sin(PI*t)));
        acc.box((q.x,q.y,q.z+.11),(.90,.075,.05),rot=(0,0,rz*.7),mat=W_DARK_X)
    for off in (-.55,.55):
        pts=[sw+Vector((off,0,.40)),mid+Vector((off,0,.42)),ew+Vector((off,0,.44))]; acc.tube(pts,.025,mat=ROPE,sides=5)
        for t in (.1,.5,.9):
            q=sw+(ew-sw)*t+Vector((off,0,.06)); acc.cylinder((q.x,q.y,q.z),(q.x,q.y,q.z+.45),.035,.025,7,mat=W_AGE_Z)
    acc.box((ew.x,ew.y,ew.z-.06),(.95,.55,.12),mat=STONE_W)
    acc.build(bevel=.008,bevel_segments=1,bevel_angle=50)
    return {'world_start':tuple(sw),'world_end':tuple(ew)}
