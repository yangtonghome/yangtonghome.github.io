# citygate.py -- Kaifeng wall, timber-lintel gate passage, open studded doors, multi-tier gate tower, outer wall ring
from common import *
from props import *
from architecture_a import add_hip_roof, add_lattice_window_y, _quad_up
from architecture_c import add_lattice_window_x
import math, random
from mathutils import Vector
GATE_X = 204.5
GATE_Y = 23.5
GATE_YSPAN = 95.0

def build_city_gate(return_anchors=True):
    origin=(GATE_X,GATE_Y,0.0); rng=random.Random(50441)
    wall=MeshAcc('CITY_WallAndGate', origin, '06_CityCore', smooth=False)
    # rammed-earth / brick-faced curtain wall: two segments flanking a timber-linted passage
    wall_h=8.2; thick=2.9; opening_half=3.85; segs=[(-10.5,-4.55),(4.55,GATE_YSPAN)]
    for y0,y1 in segs:
        ln=y1-y0; cy=(y0+y1)/2
        wall.box((0,cy,wall_h/2),(thick+.12,ln,wall_h),mat=GREYPL)
        # stone/brick courses on west and east faces, many irregular ashlar blocks
        for facex in (-thick/2-.06, thick/2+.06):
            z=.45
            while z<wall_h-.1:
                row_h=rng.uniform(.58,.75); yy=y0+rng.uniform(.0,.3)
                while yy<y1-.15:
                    blen=rng.uniform(1.15,2.4)
                    if yy+blen>y1: blen=y1-yy
                    wall.box((facex+rng.uniform(-.03,.03),yy+blen/2,z+row_h/2),(.34,blen-.07,row_h-.06),rot=(0,0,rng.uniform(-.8,.8)),mat=STONE_MOSS if rng.random()<.18 else (STONE if rng.random()<.6 else STONE_W))
                    yy+=blen+rng.uniform(.01,.04)
                z+=row_h+.02
        # top walkway coping + merlons along both parapets
        wall.box((0,cy,wall_h+.05),(thick+.2,ln,.12),mat=STONE_W)
        yy=y0+.8
        while yy<y1-1.0:
            for sx in (-1,1):
                wall.box((sx*(thick/2+.05),yy+0.55,wall_h+.55),(.62,1.10,.95),mat=STONE_W if (int(yy*3)%3) else STONE_MOSS)
            yy+=1.65
        # buttress pilasters every ~9m on both faces
        yy=y0+3.0
        while yy<y1-1.0:
            for sx in (-1,1):
                wall.box((sx*(thick/2+.30),yy,wall_h*.5+.1),(.55,.9,wall_h*.8),mat=STONE_W)
            yy+=9.0
    # jamb piers at passage sides (fill from z0 to 8.2, x thickness 2.9)
    for sy in (-1,1):
        wall.box((0,sy*4.25,wall_h*.5),(thick+.20,1.20,wall_h),mat=STONE_W)
        for zc in (.72,2.35,4.0,5.5,7.0):
            wall.box((0,sy*3.86,zc),(thick+.30,.16,1.45),mat=STONE_MOSS if rng.random()<.3 else STONE_W)
    # masonry over the passage from 5.82 to 8.2
    wall.box((0,0,(5.82+wall_h)/2),(thick+.14,9.6,wall_h-5.82),mat=GREYPL)
    wall.box((0,0,5.80),(thick+.12,8.0,.12),mat=W_DARK_X)  # dark paired-ceiling boards
    # timber lintels reaching across the opening below the masonry, plus corbels
    for xc in (-1.12,0.0,1.12):
        wall.box((xc,0,5.68),(.26,7.80,.42),mat=W_RED_X)
        wall.torus((xc,0,5.68),.26,.03,axis='Y',mat=BRONZE,major_seg=12,minor_seg=4)
    for sy in (-1,1):
        for xc in (-1.12,0.0,1.12):
            wall.box((xc,sy*3.80,5.55),(.32,.18,.20),mat=W_AGE_X)
            wall.box((xc,sy*3.78,5.49),(.50,.20,.12),mat=W_RED_X)
    # carved lintel frieze facing west above opening
    wall.box((0,-1.51,5.72),(2.4,.14,.55),mat=W_RED_X)
    for k in range(5):
        wall.torus((-.95+k*.475,-1.59,5.73),.14,.035,axis='Y',mat=BRONZE,major_seg=12,minor_seg=4)
    # inner tunnel side faces: dark timber/plaster panels with iron rings
    for sy in (-1,1):
        wall.box((0,sy*3.82,2.7),(2.5,.10,5.1),mat=W_DARK_Z if False else W_BOAT)
        wall.box((0,sy*3.78,1.6),(2.4,.06,.9),mat=W_AGE_Z)
        for xc in (-1.0,1.0):
            wall.torus((xc,sy*3.74,3.3),.15,.03,axis='X',mat=IRON,major_seg=12,minor_seg=4)
    # stone threshold / worn floor through tunnel
    wall.box((0,0,.07),(2.85,7.70,.18),mat=PAVE)
    # open doors: swung outward west, lying along the road edges, studded with iron
    for sy in (-1,1):
        hinge_y=sy*3.82; ydoor=sy*3.73
        dc=( -3.15, ydoor, 2.92)
        wall.box(dc,(3.38,.25,5.20),mat=W_AGE_Z)
        wall.box((dc[0],ydoor,2.82),(3.42,.06,0.16),mat=BRICK)
        wall.box((dc[0],ydoor,4.55),(3.42,.07,.18),mat=BRICK)
        # iron studs on both door faces
        for face in (-1,1):
            for ix in range(7):
                for iz in range(5):
                    wall.ellipsoid((dc[0]-1.42+ix*.47, ydoor+face*.135, 1.18+iz*.94),(.070,.050,.070),IRON if (ix+iz)%3 else BRONZE,nu=8,nv=4,seed=1)
        # iron hinge bands at wall side and knocker ring
        wall.box((dc[0]+1.48,ydoor,2.6),(.20,.36,1.2),mat=IRON)
        wall.box((dc[0]+1.62,ydoor,4.35),(.50,.28,.15),mat=IRON)
        wall.torus((dc[0]+1.30,ydoor+sy*.20,3.10),.24,.045,axis='Y',mat=BRONZE,major_seg=18,minor_seg=5)
        # door braces / hinge bolts
        for zc in (1.1,4.6): wall.torus((dc[0]+1.72,ydoor,zc),.09,.032,axis='Y',mat=IRON,major_seg=12,minor_seg=5)
    wall_ob=wall.build(bevel=.009,bevel_segments=1,bevel_angle=50.0)
    # lanterns inside tunnel hanging from lintels (warm exit glow for camera through gate)
    for i,sy in enumerate((-2.1,2.1)):
        anchor=(GATE_X-.10, GATE_Y+sy, 5.18)
        make_lantern(f'LANTERN_GateTunnel_{i+1}', anchor, drop=.48, body_r=.17, body_h=.27, mat=EM_AMB if i==0 else EM_RED, tassel=True, phase=i*1.2, sway_amp=1.0, light=(6.0,(1.0,.52,.22)))
    # ---------------- gate tower above the wall ----------------
    tw=MeshAcc('CITY_GateTower', origin, '06_CityCore', smooth=True)
    # stone terrace/podium on wall top, wide balcony ring with parapet
    base_z=wall_h; pod_top=wall_h+1.12;
    tw.box((0,0,wall_h+.60),(6.2,9.8,.95),mat=STONE_W)
    for sx in (-1,1):
        for k in range(8):
            yc=-4.65+k*1.15; tw.box((sx*2.95,yc,wall_h+1.20),(.38,.70,.28),mat=STONE if k%3 else STONE_W)
    for sy in (-1,1):
        for k in range(6):
            xc=-2.55+k*.95; tw.box((xc,sy*4.75,wall_h+1.20),(.66,.38,.28),mat=STONE_W)
    # lower tier timber pavilion: columns, lintels, lattice screens on all four sides
    W1=5.3; D1=8.2; z1a=pod_top; z1b=z1a+3.30; EAVE1T=z1b+.35;
    cols1=[]
    for sx in (-1,1):
        for sy in (-1,1): cols1.append((sx*(W1/2-.18),sy*(D1/2-.18)))
    for yc in (-2.0,0.0,2.0): cols1.extend([(-(W1/2-.18),yc),(W1/2-.18,yc)])
    for xc in (-1.3,1.3): cols1.extend([(xc,-(D1/2-.18)),(xc,D1/2-.18)])
    for xc,yc in cols1:
        tw.box((xc,yc,z1a+.18),(.46,.46,.28),mat=STONE_W)
        tw.cylinder((xc,yc,z1a+.28),(xc,yc,z1b-.22),.17,.14,16,mat=W_RED_Z)
        # bracket stacks under eaves of tier 1 (project around sides)
        for dirv in [(0,1),(0,-1),(1,0),(-1,0)]:
            bx=xc+dirv[0]*.28; by=yc+dirv[1]*.28; zt=EAVE1T-.18
            tw.box((bx,by,zt-.36),(.28 if dirv[1] else .44,.24 if dirv[0] else .40,.12),mat=W_AGE_X)
            tw.box((bx,by,zt-.20),(.34 if dirv[1] else .58,.30 if dirv[0] else .48,.11),mat=W_RED_X)
    zmid=(z1a+z1b)/2; zcwin=z1a+1.70
    # four plaster walls with timber wainscot
    for sx in (-1,1):
        tw.box((sx*(W1/2-.10),0,zmid),(.20,D1-.28,z1b-z1a),mat=OCHRE)
        tw.box((sx*(W1/2-.03),0,z1a+.65),(.14,D1*.56,.85),mat=W_RED_Z)
        for yc in (-2.1,0.0,2.1):
            add_lattice_window_x(tw,sx*(W1/2+.02),yc,zcwin,1.55,1.35,sx,W_DARK_Z,EM_WIN if (yc==0 and sx<0) else OCHRE,bars_y=5,bars_z=3)
    for sy in (-1,1):
        tw.box((0,sy*(D1/2-.10),zmid),(W1-.24,.20,z1b-z1a),mat=OCHRE)
        tw.box((0,sy*(D1/2-.03),z1a+.65),(W1*.5,.14,.85),mat=W_RED_Z)
        for xc in (-1.5,0.0,1.5):
            add_lattice_window_y(tw,xc,sy*(D1/2+.02),zcwin,1.25,1.15,sy,W_DARK_Z,EM_WIN if (xc==0 and sy<0) else OCHRE,bars_x=4,bars_z=3)
    # lintel beams around tier 1, carved frieze and corner lantern brackets
    for sx in (-1,1):
        tw.box((sx*(W1/2+.15),0,z1b-.12),(.32,D1+.25,.30),mat=W_RED_X)
    for sy in (-1,1):
        tw.box((0,sy*(D1/2+.15),z1b-.12),(W1+.25,.30,.30),mat=W_RED_X)
    for sx in (-1,1):
        for sy in (-1,1):
            x=sx*(W1/2+.12); y=sy*(D1/2+.12)
            tw.box((x,y,z1b+.25),(.44,.44,.35),mat=W_AGE_X)
            for rr in (1,):
                tw.tube([Vector((x,y,z1b+.42)),Vector((x+sx*.24,y+sy*.24,z1b+.28)),Vector((x+sx*.48,y+sy*.48,z1b+.10))],.10,mat=W_RED_X,sides=7,radii=[.14,.11,.04])
    # tier2 balcony slab & railing
    z2a=z1b+.18; EAVE2T=z2a+2.45+.44; W2=4.45; D2=6.50;
    tw.box((0,0,z2a-.06),(W1+.45,D1+.45,.16),mat=W_DECK)
    tw.box((0,0,z2a-.20),(W1+.45,D1+.45,.18),mat=W_RED_X)
    # balustrade around slab perimeter
    rx=W1/2+.18; ry=D1/2+.18;
    for i in range(9):
        yy=-ry+i*2*ry/8
        for sx in (-1,1):
            tw.cylinder((sx*rx,yy,z2a+.14),(sx*rx,yy,z2a+.82),.07,.055,10,mat=W_RED_Z)
            tw.box((sx*rx,yy,z2a+.88),(.14,.16,.11),mat=W_AGE_X)
    for zr in (z2a+.42,z2a+.72):
        for sx in (-1,1): tw.box((sx*rx,0,zr),(.12,2*ry,.10),mat=W_AGE_X)
    for i in range(10):
        xx=-rx+i*2*rx/9
        for sy in (-1,1):
            tw.cylinder((xx,sy*ry,z2a+.14),(xx,sy*ry,z2a+.82),.07,.055,10,mat=W_RED_Z)
            tw.box((xx,sy*ry,z2a+.88),(.16,.14,.11),mat=W_AGE_X)
    for zr in (z2a+.42,z2a+.72):
        for sy in (-1,1): tw.box((0,sy*ry,zr),(2*rx,.12,.10),mat=W_AGE_X)
    # tier 2 walls, columns, lattice windows glowing faintly
    z2b=z2a+2.45; zc2=z2a+1.55
    for sx in (-1,1):
        tw.box((sx*(W2/2-.10),0,(z2a+z2b)/2),(.20,D2-.22,z2b-z2a),mat=LIME)
        tw.box((sx*(W2/2-.03),0,z2a+.58),(.14,D2*.5,.7),mat=W_RED_Z)
        for yc in (-1.7,0.0,1.7):
            add_lattice_window_x(tw,sx*(W2/2+.02),yc,zc2,1.25,1.25,sx,W_DARK_Z,EM_WIN if (yc==0 and sx<0) else OCHRE,bars_y=4,bars_z=3)
    for sy in (-1,1):
        tw.box((0,sy*(D2/2-.10),(z2a+z2b)/2),(W2-.2,.20,z2b-z2a),mat=LIME)
        for xc in (-1.2,0.0,1.2):
            add_lattice_window_y(tw,xc,sy*(D2/2+.02),zc2,1.05,1.15,sy,W_DARK_Z,EM_WIN if (xc==0 and sy<0) else OCHRE,bars_x=4,bars_z=2)
    cols2=[(-W2/2+.10,-D2/2+.10),(W2/2-.10,-D2/2+.10),(-W2/2+.10,D2/2-.10),(W2/2-.10,D2/2-.10)]
    for xc,yc in cols2:
        tw.cylinder((xc,yc,z2a+.12),(xc,yc,z2b-.18),.16,.13,16,mat=W_RED_Z)
        tw.box((xc,yc,z2a+.16),(.32,.32,.22),mat=STONE_W)
    for sx in (-1,1):
        for sy in (-1,1):
            x=sx*(W2/2+.10); y=sy*(D2/2+.10); zt=EAVE2T-.20
            tw.box((x,y,zt-.36),(.32,.26,.14),mat=W_AGE_X)
            tw.box((x,y,zt-.20),(.48,.34,.12),mat=W_RED_X)
            tw.box((x,y,zt-.06),(.72,.40,.12),mat=W_AGE_X)
    tw.box((0,0,z2b-.22),(W2+.35,.35,.30),mat=W_RED_X)
    # top hip roof with upturned ridges and corner eaves (grand silhouette)
    zR=EAVE2T+.34*(D2+2*1.10)
    add_hip_roof(tw,W2,D2,EAVE2T,zR,overhang=1.10,tile=TILE,ornate=True,wall_mat=LIME,raft_mat=W_AGE_X,top_mat=W_RED_X)
    # corner lanterns hanging from tier1 eaves and tier2 balcony, plus tall silk streamers
    ob=tw.build(bevel=.012,bevel_segments=2,bevel_angle=45.0)
    anchors={'lower':[(GATE_X, GATE_Y, 0)], 'tier1_eaves':[(GATE_X+sx*(W1/2+.25),GATE_Y+sy*(D1/2+.25),z1b+.10) for sx in (-1,1) for sy in (-1,1)], 'tier2_eaves':[(GATE_X+sx*(W2/2+.7),GATE_Y+sy*(D2/2+.7),EAVE2T-.10) for sx in (-1,1) for sy in (-1,1)],'zR':zR,'z1b':z1b,'z2a':z2a,'z2b':z2b,'EAVE2T':EAVE2T}
    for i,(x,y,z) in enumerate(anchors['tier1_eaves']):
        make_lantern(f'LANTERN_GateTower_{i+1}',(x,y,z),drop=.62,body_r=.21,body_h=.32,mat=EM_AMB if i%2 else EM_RED,tassel=True,phase=i*1.3,sway_amp=1.4)
    return wall_ob, ob, anchors

def build_outer_city_wall():
    acc=MeshAcc('CITY_OuterWalls', (0,0,0), '06_CityCore', smooth=False); rng=random.Random(7702)
    wall_h=8.2; ztop=wall_h
    # north wall along y=112.6 from x=202.8..347.5
    x0,x1=202.8,347.5; yc=112.6; thick=2.8; ln=x1-x0;
    acc.box(((x0+x1)/2,yc,wall_h/2),(ln,thick,wall_h),mat=GREYPL)
    acc.box(((x0+x1)/2,yc,wall_h+.06),(ln+.1,thick+.15,.12),mat=STONE_W)
    xx=x0; rng2=random.Random(553)
    while xx<x1-1.2:
        blen=rng2.uniform(1.6,2.6)
        acc.box((xx+blen/2,yc-thick/2-.08,wall_h*.5+.08),(blen-.08,.34,wall_h*.6),mat=STONE if rng2.random()<.5 else STONE_MOSS)
        xx+=blen+.05
    for facey in (yc-thick/2-.10,yc+thick/2+.10):
        xx=x0
        while xx<x1-1.0:
            blen=rng2.uniform(1.5,2.7); acc.box((xx+blen/2,facey,4.1),(blen-.08,.25,7.7),mat=STONE_W if rng2.random()<.5 else STONE)
            xx+=blen+.04
    xx=x0+.8
    while xx<x1-1.0:
        for facey in (yc-thick/2+.35,yc+thick/2-.35):
            acc.box((xx+0.65,facey,wall_h+.52),(1.20,.55,.95),mat=STONE_W if int(xx*2)%3 else STONE_MOSS)
        xx+=1.8
    # east wall x=347.2, y from -12 to112.6
    xe=347.2; y0,y1=-12.0,112.6; ln2=y1-y0; mid=(y0+y1)/2;
    acc.box((xe,mid,wall_h/2),(thick,ln2,wall_h),mat=GREYPL)
    acc.box((xe,mid,wall_h+.06),(thick+.15,ln2+.1,.12),mat=STONE_W)
    for facex in (xe-thick/2-.10,xe+thick/2+.10):
        yy=y0
        while yy<y1-1.0:
            blen=rng2.uniform(1.5,2.7); acc.box((facex,yy+blen/2,4.1),(.25,blen-.08,7.7),mat=STONE if rng2.random()<.5 else STONE_W)
            yy+=blen+.04
    yy=y0+.8
    while yy<y1-1.0:
        for facex in (xe-thick/2+.35,xe+thick/2-.35):
            acc.box((facex,yy+.65,wall_h+.52),(.55,1.20,.95),mat=STONE_W if int(yy*2)%3 else STONE_MOSS)
        yy+=1.8
    # corner bastions/wall towers with simple hip roofs at north-west and north-east corners
    for (cx,cy) in [(205.2,112.6),(347.2,112.6),(347.2,-12.0)]:
        acc.box((cx,cy,wall_h+.6),(3.4,3.4,1.2),mat=STONE_W)
    return acc.build(bevel=.0)