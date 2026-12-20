# bridge.py -- Bian River Rainbow Bridge (贯木拱): woven timber arches, plank deck, rail, stone abutments, Huabiao
from common import *
from props import *
import math, random
from mathutils import Vector
BRIDGE_HALF_W = 3.9
BRIDGE_Y0 = 11.60
BRIDGE_Y1 = 18.40

def deck_z(y):
    y=abs(y)
    if y <= BRIDGE_Y0:
        return 0.28 + 4.15*(1.0-(y/BRIDGE_Y0)**2)
    if y <= BRIDGE_Y1:
        t=(y-BRIDGE_Y0)/(BRIDGE_Y1-BRIDGE_Y0)
        return 0.28 + (0.10-0.28)*t
    return 0.10

def arch_z(y):
    y=abs(y)
    if y>=12.20: return 0.15
    return 0.15 + 3.90*(1.0-(y/12.20)**2)

def deck_slope(y):
    return (deck_z(y+0.02)-deck_z(y-0.02))/0.04

def build_bridge():
    rng=random.Random(8044); col='02_Hongqiao'
    acc=MeshAcc('BRIDGE_DeckPlanking', (0,0,0), col, smooth=False)
    n=130; y0=-18.32; dy=.282
    for i in range(n):
        yy=y0+i*dy+rng.uniform(-.018,.018); zz=deck_z(yy)-.045+rng.uniform(-.008,.008); ang=math.degrees(math.atan(deck_slope(yy)))
        mat=W_DECK if rng.random()<.72 else (W_AGE_X if rng.random()<.6 else W_BOAT)
        acc.box((rng.uniform(-.02,.02),yy,zz),(7.68,.275-rng.uniform(0,.035),.09),rot=(ang,0,rng.uniform(-.4,.4)),mat=mat)
    pts_y=[-18.35,-16.8,-14.8,-12.6,-10.5,-8.2,-5.8,-3.4,-1.7,0.0,1.7,3.4,5.8,8.2,10.5,12.6,14.8,16.8,18.35]
    for sx in (-1,1):
        acc.tube([Vector((sx*3.66,y,deck_z(y)+.12)) for y in pts_y],.10,mat=W_AGE_X,sides=8)
        acc.tube([Vector((sx*.86,y,deck_z(y)+.028)) for y in pts_y],.035,mat=W_BOAT,sides=5)
    acc.box((0,-18.35,.08),(7.8,.30,.10),mat=W_DECK); acc.box((0,18.35,.08),(7.8,.30,.10),mat=W_DECK)
    deck=acc.build(bevel=.010,bevel_segments=1,bevel_angle=55.0)
    acc=MeshAcc('BRIDGE_Railing', (0,0,0), col, smooth=True)
    ys=[-18.0+i*(36.0/23.0) for i in range(24)]
    for sx in (-1,1):
        xe=sx*3.80
        for yy in ys:
            z=deck_z(yy)+.10; h=1.15+rng.uniform(-.03,.04)
            acc.cylinder((xe,yy,z),(xe,yy,z+h),.085,.070,10,mat=W_AGE_Z)
            acc.torus((xe,yy,z+.06),.10,.022,axis='Z',mat=W_AGE_Z if rng.random()<.5 else W_RED_Z,major_seg=10,minor_seg=4)
            acc.ellipsoid((xe,yy,z+h+.11),(.115,.115,.14),W_AGE_X if rng.random()<.6 else W_RED_X,nu=12,nv=7,seed=int(yy*10))
            acc.box((xe,yy,z+h+.03),(.18,.18,.07),mat=W_AGE_X)
        acc.tube([Vector((xe,y,deck_z(y)+.96)) for y in ys],.058,mat=W_AGE_Z,sides=7)
        acc.tube([Vector((xe,y,deck_z(y)+.52)) for y in ys],.050,mat=W_AGE_X,sides=7)
        for i in range(0,len(ys)-1):
            ya=ys[i]; yb=ys[i+1]
            acc.tube([Vector((xe,ya,deck_z(ya)+.18)),Vector((xe,yb,deck_z(yb)+.90))],.032,mat=W_AGE_Z,sides=5)
            acc.tube([Vector((xe,ya,deck_z(ya)+.90)),Vector((xe,yb,deck_z(yb)+.18))],.032,mat=W_AGE_Z,sides=5)
        for yy in (-13.0,-4.6,5.6,14.0):
            anc=(xe+sx*.30,yy,deck_z(yy)+1.22)
            make_lantern(f'LANTERN_Bridge_{sx:+d}_{int(yy*10)}',anc,drop=.52,body_r=.16,body_h=.27,mat=EM_RED if yy<-2 else EM_AMB,tassel=True,phase=(yy*.11)%6.28,sway_amp=1.2)
    rail=acc.build(bevel=.0)
    arch=MeshAcc('BRIDGE_WovenTimberArch', (0,0,0), col, smooth=True)
    lanes=[-2.95,-1.48,0.0,1.48,2.95]
    # woven polygonal ribs: staggered overlapping courses, mortised into springing abutments, hemp lashings instead of iron pipe clamps
    for li,xx in enumerate(lanes):
        for layer,zoff,rad,step,start in [(0,-.25,.26,1.72,0.0),(1,.02,.22,1.47,.63)]:
            ys2=[-12.20+start+k*step for k in range(int((24.4-start)/step)+1)]
            ys2=[y for y in ys2 if -12.19<y<12.19]
            pts=[Vector((xx+(0.10 if layer else 0.0),y,arch_z(y)+zoff)) for y in ys2]
            # mortise root blocks at both springings (no hanging blunt ends in air)
            for endy,sy in [(-12.62,-1),(12.62,1)]:
                zb=arch_z(endy)+zoff; x0=xx+(0.10 if layer else 0.0)
                arch.box((x0,endy+.20*sy,zb+.02),(.52,.62,.55),rot=(0,0,rng.uniform(-3,3)),mat=W_AGE_X)
                rr=rng.uniform(rad*.98,rad*1.08)
                arch.cylinder((x0,endy+sy*.90,zb+.01),(pts[0 if sy<0 else -1].x,pts[0 if sy<0 else -1].y,pts[0 if sy<0 else -1].z),rr*.98,rr*.90,12,mat=W_BOAT if layer==0 else W_AGE_Z)
            for ia in range(len(pts)-1):
                a=pts[ia]; b=pts[ia+1]; r=rng.uniform(rad*.88,rad*1.12)
                arch.cylinder(a,b,r,r*.93,12,mat=W_BOAT if layer==0 else W_AGE_Z)
                # timber mortise cheek-blocks and hemp lashings at bay joints
                mid=(a+b)*.5; xs=mid.x
                if ia%4==0:
                    arch.torus((mid.x,mid.y,mid.z+.03),r+.022,.019,axis='X',mat=ROPE,major_seg=12,minor_seg=5)
                    arch.ellipsoid((mid.x+.075,mid.y,mid.z+.05),(.05,.06,.05),ROPE,nu=8,nv=4,seed=ia+li)
                for sx in (-1,1):
                    arch.box((xs+sx*(.18+layer*.10),mid.y,mid.z-.03),(.14,.22,.18),rot=(0,0,rng.uniform(-8,8)),mat=W_AGE_X)
    for yy in [-11.8,-10.7,-9.6,-8.5,-7.4,-6.3,-5.2,-4.1,-3.0,-1.9,-0.8,0.3,1.4,2.5,3.6,4.7,5.8,6.9,8.0,9.1,10.2,11.3]:
        z=arch_z(yy)-.46
        arch.box((0,yy,z),(7.0,.20,.16),rot=(0,0,rng.uniform(-1.2,1.2)),mat=W_AGE_X)
        arch.box((0,yy,z-.21),(6.2,.16,.12),mat=W_DARK_X)
        for sx in (-1,1): arch.torus((sx*3.45,yy,z),.12,.020,axis='X',mat=ROPE,major_seg=10,minor_seg=5)
    for yy in [-8.6,-5.4,-2.3,0.0,2.3,5.4,8.6]:
        ztop=deck_z(yy)-.14; zbot=arch_z(yy)+.24
        if ztop-zbot>.07:
            arch.cylinder((0,yy,zbot),(0,yy,ztop),.095,.075,10,mat=W_AGE_Z)
            arch.box((0,yy,ztop-.03),(1.2,.20,.14),mat=W_AGE_X)
        for sx in (-1,1): arch.torus((sx*2.0,yy,arch_z(yy)+.26),.11,.020,axis='Y',mat=ROPE,major_seg=10,minor_seg=5)
    for yy in [-7.6,-3.8,0.0,3.8,7.6]:
        for sx in (-1,1):
            arch.tube([Vector((sx*2.9,yy-1.0,arch_z(yy-1.0)+.04)),Vector((sx*.8,yy+1.0,arch_z(yy+1.0)+.08))],.065,mat=W_AGE_X,sides=6)
    woven=arch.build(bevel=.0)
    ab=MeshAcc('BRIDGE_StoneAbutments', (0,0,0), col, smooth=False)
    for sy in (-1,1):
        cy=sy*12.70; face_y=sy*11.0
        ab.box((0,cy,.26),(8.9,3.65,1.40),mat=STONE_MOSS)
        for course in range(3):
            zc=.18+course*.36; xx=-4.30
            while xx<4.3:
                L=rng.uniform(.9,1.7)
                if xx+L>4.3: L=4.3-xx
                ab.box((xx+L/2,face_y+sy*(-.08),zc+.18),(L-.06,.28,.33),rot=(0,0,rng.uniform(-.8,.8)),mat=STONE_W if (course+int(xx*10))%3 else STONE_MOSS if (course+int(xx*10))%5==0 else STONE)
                xx+=L+.02
        ab.box((0,cy+sy*.15,1.08),(9.0,3.8,.16),mat=STONE_W)
        for yy in ([15.6,16.7,17.8] if sy==1 else [-15.6,-16.7,-17.8]):
            for sx in (-2.9,2.9):
                ab.box((sx,yy,deck_z(yy)-.22),(.28,.28,.24),mat=W_BOAT)
                ab.cylinder((sx,yy,.12),(sx,yy,deck_z(yy)-.22),.17,.15,10,mat=W_BOAT)
        for sx in (-4.35,4.35):
            ab.cylinder((sx,face_y+sy*.45,.5),(sx,face_y+sy*.45,2.9),.15,.11,12,mat=W_RED_Z)
            ab.ellipsoid((sx,face_y+sy*.45,3.02),(.16,.16,.20),W_AGE_X,nu=10,nv=6)
            ab.torus((sx,face_y+sy*.45,.9),.18,.03,axis='Z',mat=IRON,major_seg=12,minor_seg=4)
    abut=ab.build(bevel=.010,bevel_segments=1,bevel_angle=50.0)
    for sy in (-1,1):
        x0=-5.35; yy=sy*14.80; lab='S' if sy<0 else 'N'
        accs=MeshAcc(f'BRIDGE_Huabiao_{lab}', (x0,yy,0), col, smooth=True)
        accs.box((0,0,.38),(.95,.95,.70),mat=STONE_W); accs.box((0,0,.08),(1.35,1.35,.18),mat=STONE)
        accs.cylinder((0,0,.72),(0,0,8.15),.24,.15,18,mat=W_RED_Z)
        for z in (.8,1.5): accs.cylinder((0,0,z-.05),(0,0,z+.05),.275,.275,16,mat=W_RED_Z)  # carved timber collars, not gold ring stacks
        for z in (3.4,4.5,5.5): accs.cylinder((0,0,z-.035),(0,0,z+.035),.225,.22,16,mat=W_AGE_Z)
        accs.box((0,0,6.30),(3.05,.17,.17),mat=W_RED_X); accs.box((0,.15,6.38),(.17,2.35,.17),mat=W_RED_X)
        for sx in (-1,1):
            accs.tube([Vector((sx*1.50,0,6.28)),Vector((sx*1.75,0,6.42)),Vector((sx*2.02,0,6.62))],.075,mat=W_RED_X,sides=6,radii=[.11,.08,.03])
            accs.tube([Vector((0,sx*1.20,6.36)),Vector((0,sx*1.50,6.50)),Vector((0,sx*1.82,6.72))],.065,mat=W_RED_X,sides=6,radii=[.10,.07,.03])
        accs.ellipsoid((0,0,7.0),(.20,.20,.28),W_AGE_X,nu=14,nv=8); accs.cylinder((0,0,7.11),(0,0,7.22),.27,.27,16,mat=W_AGE_Z)  # carved timber collar, no shiny metal hoop
        accs.tube([Vector((0,0,7.15)),Vector((0,0,7.55)),Vector((0,0,8.02))],.09,mat=W_RED_Z,sides=8,radii=[.11,.07,.045]); accs.ellipsoid((0,0,8.10),(.13,.13,.18),STONE_W,nu=12,nv=7)
        # hemp cord loop + knot where the huabiao banner hangs (rope, not gold hook)
        accs.torus((.7,0,6.12),.13,.018,axis='X',mat=ROPE,major_seg=16,minor_seg=5); accs.ellipsoid((.7,0,6.07),(.12,.12,.10),ROPE,nu=12,nv=6)
        accs.build(bevel=.012,bevel_segments=2,bevel_angle=45.0)
        for k,sx in enumerate((-0.95,0.95)):
            top=(x0+sx,yy+0.14,6.15)
            make_streamer(f'BRIDGE_Huabiao_Streamer_{k+1}_{lab}', top, length=2.15, width=.19, mat=CL_VERM if k==0 else CL_OCHRE, facing='S', amp=.18, speed=1.3, phase=(k*1.1+sy*0.8)%6.28)
        make_lantern(f'LANTERN_Huabiao_{lab}',(x0,yy-.22,5.92),drop=.52,body_r=.22,body_h=.30,mat=EM_RED,tassel=True,phase=(sy*.5)%6.28,sway_amp=1.6)
    return {'deck':deck,'rail':rail,'arches':woven,'abutments':abut,'deck_z':deck_z,'arch_z':arch_z,'huabiao_S':(-5.35,-14.8),'huabiao_N':(-5.35,14.8)}
