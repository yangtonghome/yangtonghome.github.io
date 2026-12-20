# architecture_a.py -- Song roofs, timber shell, lattice windows and interiors
from common import *
from props import *
import math, random
from mathutils import Vector

def _quad_up(acc, pts, mat, smooth=True):
    v=[Vector(p) for p in pts]; n=(v[1]-v[0]).cross(v[2]-v[0])
    if n.z<0:
        v=[v[0],v[3],v[2],v[1]]
    acc.add([tuple(p) for p in v],[(0,1,2,3)],mat,smooth)

def _tri_up(acc, pts, mat, smooth=True):
    v=[Vector(p) for p in pts]; n=(v[1]-v[0]).cross(v[2]-v[0])
    if n.z<0:
        v=[v[0],v[2],v[1]]
    acc.add([tuple(p) for p in v],[(0,1,2)],mat,smooth)

def add_eave_rafters(acc, xspan, eY, h, zE, mat=W_AGE_X, spacing=.42, sizes=(.085,.11)):
    L=math.hypot(eY,h)
    for side in (-1,1):
        ang=math.atan2(-h,side*eY)
        n=max(5,int(xspan/spacing))
        for i in range(n):
            xc=-xspan/2+(i+.5)*xspan/n
            cy=side*eY*.5; cz=zE+h*.5-.13
            acc.box((xc,cy,cz),(sizes[0],L*1.075,sizes[1]),rot=(math.degrees(ang),0,0),mat=mat)

def add_gable_roof(acc, W, D, zE, zR, overhang=.62, tile=TILE, ridge_mat=TILE_RIDGE, base_mat=None, top_mat=W_RED_X, ornate=False, wall_mat=OCHRE, sag=.032, raft_mat=W_AGE_X):
    eX=W/2+.10; eY=D/2+overhang; h=max(.6,zR-zE); zR=zE+h
    base=base_mat or tile
    Nx=max(4,int(2*eX/0.9)+1); nt=5
    def zline(t): return zE+h*t - sag*math.sin(PI*t)
    for side in (-1,1):
        for i in range(Nx-1):
            x0=-eX+2*eX*i/(Nx-1); x1=-eX+2*eX*(i+1)/(Nx-1)
            for k in range(nt):
                t0=k/nt; t1=(k+1)/nt; y0=side*eY*(1-t0); y1=side*eY*(1-t1)
                _quad_up(acc,[(x0,y0,zline(t0)),(x1,y0,zline(t0)),(x1,y1,zline(t1)),(x0,y1,zline(t1))],base,True)
    N=max(9,int(2*eX/.23)); seg=7
    for side in (-1,1):
        for c in range(N):
            xc=-eX+(c+.5)*(2*eX/N)
            for k in range(seg):
                rrr=random.Random(int(W*911+D*53+side*17+c*101+k*37))
                mat=TILE_MOSS if rrr.random()<.012 else (TILE_OLD if rrr.random()<.11 else tile)
                t0=k/seg; t1=min(1.0,(k+1.10)/seg)
                prof=[]
                for t in (t0,t1):
                    zb=zline(t); hw=(2*eX/N)*.47*(1-.25*t); y=side*eY*(1-t)
                    prof.append([(xc-hw,y,zb+.022),(xc-.48*hw,y,zb+.058),(xc,y,zb+.086),(xc+.48*hw,y,zb+.058),(xc+hw,y,zb+.022)])
                a=prof[0]; b=prof[1]
                # overlapping four-facet rounded barrel-tile shingles (ridge crest + shoulders + pan edges)
                for j in range(4): _quad_up(acc,[a[j],b[j],b[j+1],a[j+1]],mat,True)
    # scalloped round tile-end caps (瓦当) along both eaves
    for side in (-1,1):
        for c in range(N):
            xc=-eX+(c+.5)*(2*eX/N); rr=random.Random(c*91+side*13)
            m=TILE_RIDGE if rr.random()<.14 else tile
            # true round eave tile-end (wadang) projecting as a short circular disc, hiding pointed ridge-row ends
            acc.cylinder((xc,side*eY,zE+.055),(xc,side*(eY+.17),zE+.058),.103,.099,15,mat=m)
    for sx in (-1,1):
        x=sx*(W/2-.04)
        acc.tri((x,-D/2,zE-.10),(x,D/2,zE-.10),(x,0,zR-.08),wall_mat,False)
        acc.tri((x,D/2,zE-.10),(x,-D/2,zE-.10),(x,0,zR-.08),wall_mat,False)
    # timber grille vents on plaster gable ends (breaks the blank triangular-wall read on oblique views)
    hv=h*.30; zv=zE+h*.26; wv=min(1.10,max(.60,D*.28))
    for sx in (-1,1):
        xg=sx*(W/2+.005)
        acc.box((xg,0,zv),(.07,wv+.20,hv+.16),mat=W_AGE_X)
        acc.box((xg+sx*.025,0,zv),(.05,wv,hv),mat=W_DARK_Z)
        for k in range(4):
            yb=-wv*.45+k*wv*.30
            acc.box((xg+sx*.03,yb,zv),(.045,.045,hv*.92),mat=W_AGE_Z)
        for zbv in (zv+hv*.55,zv-hv*.55):
            acc.box((xg+sx*.03,0,zbv),(.045,wv*.85,.045),mat=W_AGE_Z)
    # ridge cap is a chain of overlapping half-round ridge tiles (no smooth pipe / square finials)
    rn=max(4,int(2*eX/.34))
    for i in range(rn):
        xx=-eX+.10+(i+.5)*(2*eX-.20)/rn; rseed=random.Random(i*37+int(W*13))
        acc.ellipsoid((xx,rseed.uniform(-.022,.022),zR+.155+rseed.uniform(0,.008)),(min(.25,(2*eX-.20)/rn*.76),.132+rseed.uniform(-.015,.022),.105),ridge_mat,nu=14,nv=7,seed=i+3,wobble=.12)
    for sx in (-1,1):
        acc.ellipsoid((sx*(eX-.03),0,zR+.16),(.19,.145,.125),ridge_mat,nu=12,nv=6,seed=int(W*7)+sx+4,wobble=.10)
    if ornate:
        for sx in (-1,1):
            acc.tube([Vector((sx*eX,0,zR+.08)),Vector((sx*(eX+.12),0,zR+.20)),Vector((sx*(eX+.26),0,zR+.36))],.09,mat=ridge_mat,sides=7,radii=[.12,.09,.035])
            acc.tube([Vector((sx*eX,0,zR+.08)),Vector((sx*(eX+.12),0,zR+.20)),Vector((sx*(eX+.26),0,zR+.36))],.09,mat=ridge_mat,sides=7,radii=[.12,.09,.035])
    for side in (-1,1):
        acc.box((0,side*eY,zE-.16),(2*eX,.18,.22),mat=top_mat if side<0 else (top_mat if top_mat!=W_RED_X else W_DARK_X))
    add_eave_rafters(acc,2*eX,eY,h,zE,raft_mat)
    if ornate:
        for sx in (-1,1):
            for sy in (-1,1):
                acc.tube([Vector((sx*eX,sy*eY,zE-.12)),Vector((sx*(eX+.22),sy*(eY+.08),zE+.03)),Vector((sx*(eX+.40),sy*(eY+.14),zE+.20))],.075,mat=top_mat,sides=6,radii=[.10,.08,.03])

def add_hip_roof(acc, W, D, zE, zR, overhang=.70, tile=TILE, ridge_mat=TILE_RIDGE, base_mat=None, top_mat=W_RED_X, ornate=False, wall_mat=OCHRE, sag=.035, raft_mat=W_AGE_X):
    eX=W/2+overhang*.92; eY=D/2+overhang; h=max(.7,zR-zE); zR=zE+h
    R=max(.35,eX-.65*eY); base=base_mat or tile
    def zline(t): return zE+h*t - sag*math.sin(PI*t)
    Nx=max(5,int(2*eX/0.9)+1); nt=5
    for side in (-1,1):
        for i in range(Nx-1):
            xc0=-eX+2*eX*i/(Nx-1); xc1=-eX+2*eX*(i+1)/(Nx-1)
            for k in range(nt):
                t0=k/nt; t1=(k+1)/nt
                def mapx(xc,t): return xc*(1-t)+xc*(R/eX)*t
                pts=[(mapx(xc0,t0),side*eY*(1-t0),zline(t0)),(mapx(xc1,t0),side*eY*(1-t0),zline(t0)),(mapx(xc1,t1),side*eY*(1-t1),zline(t1)),(mapx(xc0,t1),side*eY*(1-t1),zline(t1))]
                _quad_up(acc,pts,base,True)
    _tri_up(acc,[(-eX,eY,zE),(-eX,-eY,zE),(-R,0,zR-.01)],base,True)
    _tri_up(acc,[(eX,-eY,zE),(eX,eY,zE),(R,0,zR-.01)],base,True)
    N=max(10,int(2*eX/.23)); seg=7
    for side in (-1,1):
        for c in range(N):
            xc=-eX+(c+.5)*(2*eX/N); xt=xc*(R/eX)
            for k in range(seg):
                rrr=random.Random(int(W*811+D*61+side*17+c*103+k*41))
                mat=TILE_MOSS if rrr.random()<.012 else (TILE_OLD if rrr.random()<.11 else tile)
                t0=k/seg; t1=min(1.0,(k+1.10)/seg); prof=[]
                for t in (t0,t1):
                    zb=zline(t); hw=(2*eX/N)*.44*(1-.32*t); y=side*eY*(1-t); xx=xc*(1-t)+xt*t
                    prof.append([(xx-hw,y,zb+.022),(xx-.48*hw,y,zb+.058),(xx,y,zb+.086),(xx+.48*hw,y,zb+.058),(xx+hw,y,zb+.022)])
                a=prof[0]; b=prof[1]
                for j in range(4): _quad_up(acc,[a[j],b[j],b[j+1],a[j+1]],mat,True)
    Ns=max(7,int(2*eY/.23))
    for sx in (-1,1):
        for c in range(Ns):
            yc=-eY+(c+.5)*(2*eY/Ns)
            lat=Vector((yc,sx*(R-eX),0.0))
            if lat.length<1e-4: lat=Vector((0,1,0))
            lat.normalize()
            for k in range(seg):
                rrr=random.Random(int(W*733+D*59+sx*17+c*103+k*31))
                mat=TILE_MOSS if rrr.random()<.012 else (TILE_OLD if rrr.random()<.11 else tile)
                t0=k/seg; t1=min(1.0,(k+1.10)/seg); prof=[]
                for t in (t0,t1):
                    zb=zline(t); hw=(2*eY/Ns)*.42*(1-.5*t); cx=sx*(eX+(R-eX)*t); cy=yc*(1-t)
                    cbase=Vector((cx,cy,zb)); pl=[]
                    for u,dz in [(-1,.022),(-.48,.058),(0,.086),(.48,.058),(1,.022)]:
                        q=cbase+lat*(hw*u); pl.append((q.x,q.y,zb+dz))
                    prof.append(pl)
                a=prof[0]; b=prof[1]
                for j in range(4): _quad_up(acc,[a[j],b[j],b[j+1],a[j+1]],mat,True)
    # scalloped tile-end caps on all four eaves
    for side in (-1,1):
        for c in range(N):
            xc=-eX+(c+.5)*(2*eX/N); rr=random.Random(c*71+side*13)
            m=TILE_RIDGE if rr.random()<.14 else tile
            acc.cylinder((xc,side*eY,zE+.055),(xc,side*(eY+.17),zE+.058),.101,.097,15,mat=m)
    for sx in (-1,1):
        for c in range(Ns):
            yc=-eY+(c+.5)*(2*eY/Ns); rr=random.Random(c*67+sx*13)
            m=TILE_RIDGE if rr.random()<.14 else tile
            acc.cylinder((sx*eX,yc,zE+.055),(sx*(eX+.17),yc,zE+.058),.096,.092,14,mat=m)
    # ridge cap chain of overlapping rounded ridge tiles, replacing the pipe + square block ends
    rn=max(5,int(2*R/.34))
    for i in range(rn):
        xx=-R+.08+(i+.5)*(2*R-.16)/rn; rs=random.Random(i*41+int(W*17))
        acc.ellipsoid((xx,rs.uniform(-.022,.022),zR+.155+rs.uniform(0,.008)),(min(.25,(2*R-.16)/rn*.76),.135+rs.uniform(-.015,.022),.106),ridge_mat,nu=14,nv=7,seed=i+5,wobble=.12)
    for sx in (-1,1):
        acc.ellipsoid((sx*(R-.03),0,zR+.16),(.19,.145,.125),ridge_mat,nu=12,nv=6,seed=int(W*9)+sx+5,wobble=.10)
        if ornate:
            acc.tube([Vector((sx*R,0,zR+.08)),Vector((sx*(R+.20),0,zR+.20)),Vector((sx*(R+.45),0,zR+.40))],.10,mat=ridge_mat,sides=8,radii=[.13,.10,.035])
    acc.box((0,-eY,zE-.16),(2*eX,.18,.22),mat=top_mat)
    acc.box((0,eY,zE-.16),(2*eX,.18,.22),mat=top_mat if top_mat!=W_RED_X else W_DARK_X)
    acc.box((eX,0,zE-.16),(.18,2*eY,.22),mat=top_mat)
    acc.box((-eX,0,zE-.16),(.18,2*eY,.22),mat=top_mat)
    # plank soffit closing underside of eaves so sky cannot show through corner gaps
    for sy in (-1,1): acc.box((0,sy*(eY-.20),zE-.05),(2*eX-.10,.50,.07),mat=W_DARK_X if top_mat==W_RED_X else W_AGE_X)
    # No straight full-width eave rafters on a hip roof: they would poke past the cut hip slopes as fake sunburst trusses.
    # The eave fascia beams, bracket stacks and corner upturns carry the under-eave detail instead.
    if ornate:
        for sx in (-1,1):
            for sy in (-1,1):
                acc.tube([Vector((sx*eX,sy*eY,zE-.12)),Vector((sx*(eX+.22),sy*(eY+.08),zE+.02)),Vector((sx*(eX+.40),sy*(eY+.14),zE+.18))],.072,mat=top_mat,sides=6,radii=[.10,.08,.03])

def add_thatch_roof(acc, W, D, zE, zR, overhang=.7, top_mat=W_AGE_X, sag=.07):
    eX=W/2+.12; eY=D/2+overhang; h=max(.5,zR-zE); zR=zE+h
    Nx=max(5,int(2*eX/.75)+1); nt=7
    for side in (-1,1):
        for i in range(Nx-1):
            x0=-eX+2*eX*i/(Nx-1); x1=-eX+2*eX*(i+1)/(Nx-1)
            for k in range(nt):
                t0=k/nt; t1=(k+1)/nt; y0=side*eY*(1-t0); y1=side*eY*(1-t1)
                j=lambda t: random.Random(int(t*97)+i*31+side*17).uniform(-.035,.045)
                z0=zE+h*t0-sag*math.sin(PI*t0)+j(t0); z1=zE+h*t1-sag*math.sin(PI*t1)+j(t1)
                _quad_up(acc,[(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)],THATCH,True)
    pts=[Vector((-eX,0,zR+.10)),Vector((-eX*.5,0,zR+.14)),Vector((0,0,zR+.17)),Vector((eX*.5,0,zR+.12)),Vector((eX,0,zR+.10))]
    acc.tube(pts,.20,mat=THATCH,sides=12,radii=[.15,.21,.24,.22,.16])
    rng=random.Random(780+int(W*13))
    for side in (-1,1):
        for k in range(int(2*eX/.22)):
            x=-eX+rng.uniform(0,2*eX); y=side*(eY+rng.uniform(-.05,.1)); z=zE-rng.uniform(.05,.2)
            for m in range(rng.randint(2,4)):
                dx=rng.uniform(-.06,.06); dz=-rng.uniform(.10,.28); acc.tri((x,y,z),(x+dx,y+side*.03,z+dz),(x+dx*2,y+side*.01,z+dz*.85),THATCH)
    for side in (-1,1): acc.box((0,side*eY,zE-.17),(2*eX,.15,.17),mat=top_mat)
    for sx in (-1,1): acc.tri((sx*(W/2-.04),-D/2,zE-.12),(sx*(W/2-.04),D/2,zE-.12),(sx*(W/2-.08),0,zR-.10),DAUB)

def add_skirt_eave(acc, W, front_y, facing, zwall, zeave, out_depth=1.18, tile=TILE, top_mat=W_RED_X, raft_mat=W_AGE_X):
    inner_y=front_y - facing*.12; outer_y=front_y+facing*out_depth; xspan=W+1.25; h=zwall-zeave
    nx=max(6,int(xspan/.8)+1); nt=4
    for i in range(nx-1):
        x0=-xspan/2+xspan*i/(nx-1); x1=-xspan/2+xspan*(i+1)/(nx-1)
        for k in range(nt):
            t0=k/nt; t1=(k+1)/nt
            z0=zeave+h*t0-.02*math.sin(PI*t0); z1=zeave+h*t1-.02*math.sin(PI*t1)
            y0=outer_y+(inner_y-outer_y)*t0; y1=outer_y+(inner_y-outer_y)*t1
            _quad_up(acc,[(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)],tile,True)
    N=max(10,int(xspan/.30)); seg=5
    for c in range(N):
        xc=-xspan/2+(c+.5)*(xspan/N); mat=TILE_OLD if c%9==4 else tile
        for k in range(seg):
            t0=k/seg; t1=(k+1)/seg; pts=[]
            for t in (t0,t1):
                zb=zeave+h*t-.02*math.sin(PI*t); hw=(xspan/N)*.36*(1-.2*t); y=outer_y+(inner_y-outer_y)*t
                pts.append((xc-hw,y,zb+.018,xc,y,zb+.058,xc+hw,y,zb+.018))
            a=pts[0]; b=pts[1]
            _quad_up(acc,[(a[0],a[1],a[2]),(b[0],b[1],b[2]),(b[3],b[4],b[5]),(a[3],a[4],a[5])],mat,True)
            _quad_up(acc,[(a[3],a[4],a[5]),(b[3],b[4],b[5]),(b[6],b[7],b[8]),(a[6],a[7],a[8])],mat,True)
    acc.box((0,outer_y,zeave-.14),(xspan-.1,.16,.20),mat=top_mat)
    L=math.hypot(inner_y-outer_y,h); ang=math.atan2(h,inner_y-outer_y)
    n=max(5,int(xspan/.45))
    for i in range(n):
        xc=-xspan/2+(i+.5)*xspan/n; cy=(outer_y+inner_y)/2; cz=(zeave+zwall)/2-.11
        acc.box((xc,cy,cz),(.075,L*1.07,.10),rot=(math.degrees(ang),0,0),mat=raft_mat)
    for sx in (-1,1):
        acc.tube([Vector((sx*xspan/2,outer_y,zeave-.06)),Vector((sx*(xspan/2+.22),outer_y+facing*.05,zeave+.08)),Vector((sx*(xspan/2+.42),outer_y+facing*.12,zeave+.22))],.07,mat=top_mat,sides=6,radii=[.10,.08,.025])

def add_lattice_window_y(acc, xc, y, zc, w, h, facing, frame_mat=W_DARK_Z, backing_mat=OCHRE, bars_x=5, bars_z=2):
    f=facing
    acc.box((xc,y-f*.05,zc),(w+.10,h+.10,.04),mat=backing_mat)
    hh=h/2; half=w/2
    acc.box((xc,y+f*.03,zc+hh),(w+.18,.07,.07),mat=frame_mat)
    acc.box((xc,y+f*.03,zc-hh),(w+.18,.07,.07),mat=frame_mat)
    acc.box((xc-half,y+f*.03,zc),(.07,.07,h+.10),mat=frame_mat)
    acc.box((xc+half,y+f*.03,zc),(.07,.07,h+.10),mat=frame_mat)
    for i in range(bars_x):
        xi=xc-w/2+(i+1)*w/(bars_x+1); acc.box((xi,y+f*.04,zc),(.050,.050,h-.06),mat=frame_mat)
    for j in range(bars_z):
        zj=zc-h/2+(j+1)*h/(bars_z+1); acc.box((xc,y+f*.04,zj),(w-.08,.050,.050),mat=frame_mat)
