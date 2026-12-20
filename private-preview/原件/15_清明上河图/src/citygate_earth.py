# citygate_earth.py -- historically corrected earthen Bianjing city wall + single-eave timber gatehouse (no barbican)
from common import *
from props import *
from architecture_a import add_hip_roof, add_lattice_window_y, _quad_up
from architecture_c import add_lattice_window_x
import math, random
from mathutils import Vector
GATE_X = 204.5
GATE_Y = 23.5
GATE_YSPAN = 95.0

def _rammed_face(acc, facex, y0, y1, wall_h, rng, thick, sign=1):
    # tamped-earth wall: low-relief adobe smears flush with the core, hairline damp cracks, no masonry-block grid
    yy=y0+.8
    while yy<y1-2.2:
        w=rng.uniform(2.0,4.6); hh=rng.uniform(.8,1.7); zc=rng.uniform(.75,wall_h-.85)
        if zc+hh*.5>wall_h-.13: hh=max(.4,(wall_h-.13-zc)*2.0)
        # low-relief irregular oval adobe smears flush with the wall (no pasted rectangular panels)
        acc.ellipsoid((facex+sign*(.012+rng.uniform(0,.018)), yy+w/2, zc+hh/2),(.016,w*.48,hh*.52),RAMMED if rng.random()<.88 else WEATH,nu=14,nv=8,seed=int(yy*17)+int(zc*11),wobble=.26)
        yy+=w+rng.uniform(.7,2.1)
    nc=max(2,int((y1-y0)/12.0))
    for k in range(nc):
        yc=y0+rng.uniform(1.0,max(1.01,(y1-y0)-1.0)); hc=rng.uniform(.55,1.7); zc=rng.uniform(.7,wall_h-.6)
        # irregular damp streak (oval silt stain, variable length) instead of crisp dark bar
        acc.ellipsoid((facex+sign*.012,yc,zc+.3),(.010,.25,hc*.55),DAMP,nu=12,nv=6,seed=int(yc*13)+int(zc*7)+5,wobble=.26)
    if facex<0:
        yy=y0+6.0
        while yy<y1-3.0:
            acc.ellipsoid((facex+sign*.016, yy, wall_h*.48),(.016,.68,wall_h*.40),RAMMED,nu=14,nv=8,seed=int(yy*3)+9,wobble=.24)
            acc.ellipsoid((facex+sign*.020, yy, wall_h*.79),(.016,.75,wall_h*.10),WEATH,nu=14,nv=8,seed=int(yy*5)+13,wobble=.24)
            yy+=rng.uniform(9.5,13.5)

def _rammed_crenels(acc, y0, y1, wall_h, thick, rng):
    # weathered earthen bank crest only: irregular low mud lip, no castellated merlons
    yy=y0+.25
    while yy<y1-.25:
        w=rng.uniform(1.2,2.2)
        if yy+w>y1-.15: w=max(.4,y1-.15-yy)
        zc=wall_h+.16+rng.uniform(-.04,.06)
        for sx in (-1,1):
            acc.ellipsoid((sx*(thick/2-.11), yy+w/2, zc),(.24,w*.48,.24+rng.uniform(-.04,.05)),RAMMED if rng.random()<.8 else WEATH,nu=12,nv=7,seed=int(yy*19)+sx,wobble=.22)
        yy+=w+rng.uniform(-.05,.08)

def build_city_gate(return_anchors=True):
    origin=(GATE_X,GATE_Y,0.0); rng=random.Random(50441)
    wall=MeshAcc('CITY_WallAndGate', origin, '06_CityCore', smooth=False)
    wall_h=6.15; thick=2.6; opening_half=3.62; segs=[(-10.5,-opening_half-.08),(opening_half+.08,GATE_YSPAN)]
    for y0,y1 in segs:
        ln=y1-y0; cy=(y0+y1)/2
        wall.box((0,cy,wall_h/2),(thick,ln,wall_h),mat=RAMMED)
        for facex,sign in [(-thick/2,-1),(thick/2,+1)]: _rammed_face(wall, facex, y0, y1, wall_h, rng, thick, sign)
        wall.box((0,cy,wall_h+.05),(thick+.16,ln+.06,.14),mat=RAMMED)
        wall.box((0,cy,wall_h+.135),(thick-.55,ln+.02,.05),mat=STONE_W)  # worn top walkway
        _rammed_crenels(wall, y0, y1, wall_h, thick, rng)
    # jamb shoulders: earth core + heavy timber portal posts on both sides of the 7.24m passage
    for sy in (-1,1):
        wall.box((0,sy*4.13,wall_h*.5),(thick+.12,1.06,wall_h),mat=RAMMED)
        wall.box((-.11,sy*4.24,wall_h*.5),(.30,1.30,wall_h),mat=WEATH)
        for xc in (-1.28,-.78,-.28,.22,.72,1.22):
            wall.cylinder((xc, sy*3.77, .30),(xc, sy*3.77, 4.72),.145,.125,14,mat=W_AGE_Z if xc%2==0 else W_RED_Z)
        wall.box((-1.36,sy*3.72,2.40),(.20,.19,4.55),mat=W_RED_X)
        wall.box((-1.36,sy*3.72,4.64),(.24,7.0,.24),mat=W_AGE_X)
    # earthen breastwork over the timber-linted passage (z=4.78..6.15), no stone facing
    wall.box((0,0,(4.86+wall_h)/2),(thick+.08,7.55,wall_h-4.86),mat=RAMMED)
    wall.box((-thick/2-.08,0,5.82),(.22,7.40,.16),mat=RAMMED)
    wall.box((thick/2+.08,0,5.80),(.22,7.40,.16),mat=RAMMED)
    # trapezoidal timber portal: three heavy lintel logs (front-heavier) + corbel pieces
    for xc in (-1.03,0.0,1.03):
        wall.box((xc,0,4.73),(.24,7.25,.44),mat=W_RED_X)
        wall.torus((xc,-.10,4.73),.24,.030,axis='Y',mat=BRONZE,major_seg=14,minor_seg=4)
    for sy in (-1,1):
        wall.box((-1.06,sy*3.25,4.47),(.30,.62,.43),mat=W_AGE_X)
        wall.box((0.98,sy*3.25,4.47),(.30,.62,.43),mat=W_AGE_X)
        wall.box((-1.14,sy*3.55,4.25),(.44,.28,.24),mat=W_RED_X)
    # dark carved frieze band over the opening, front-west face
    wall.box((GATE_X*0+ -1.43,0,4.78),(.16,3.30,.32),mat=W_DARK_Z)
    for k in range(7):
        wall.torus((GATE_X*0+ -1.53,-1.32+k*.44,4.78),.105,.028,axis='Y',mat=BRONZE if k%3==0 else W_AGE_X,major_seg=12,minor_seg=4)
    # inner passage lined with dark weathered timber and iron rings, worn stone slab floor
    for sy in (-1,1):
        wall.box((-.10,sy*3.63,2.55),(2.45,.12,4.45),mat=W_BOAT)
        wall.box((-1.30,sy*3.58,1.45),(.12,2.3,.72),mat=W_AGE_Z)
        wall.box((-1.30,sy*3.58,3.45),(.12,2.3,.25),mat=W_RED_Z)
        for xc in (-1.0,1.0): wall.torus((xc,sy*3.54,2.9),.15,.032,axis='X',mat=IRON,major_seg=12,minor_seg=4)
        for zc in (.8,1.8,2.8,3.8): wall.box((-.12,sy*3.60,zc),(2.45,.18,.10),mat=W_AGE_X)
    wall.box((0,0,.09),(2.17,7.22,.16),mat=PAVE)
    wall.box((0,0,.18),(.48,7.1,.08),mat=W_AGE_X)
    # weathered plank gate leaves hinged on iron barrel hinges at the jambs, swung outward toward the west road (local X<0); six real planks, iron strap hinges and irregular rusted studs
    doors=MeshAcc('CITY_GateOpenPlankDoors', origin, '06_CityCore', smooth=True); rdp=random.Random(50447)
    for sy in (-1,1):
        hx=-thick/2-.06; hy=sy*(opening_half+.03); theta=-(sy)*math.radians(61.0)
        Rz=Matrix.Rotation(theta,3,'Z'); dw=3.38; dh=4.18; zc=.28+dh/2
        for p in range(5):
            off=(p+.5)*dw/5; cvec=Rz@Vector((0,-sy*off,0)); c=Vector((hx,hy,zc))+cvec
            plankmat=(W_DARK_Z if p%2==0 else W_BOAT) if sy==1 else (W_BOAT if p%2==0 else W_DARK_Z)
            doors.box((c.x,c.y,zc),(.19+.015*rdp.uniform(-1,1),dw/5-.035,dh-.06+rdp.uniform(-.05,.05)),rot=(0,0,math.degrees(theta)+rdp.uniform(-1.2,1.2)),mat=plankmat)
            # slightly proud iron strap bands and rot-stained studs on each plank face
            for zz in (zc-dh*.40,zc+dh*.36):
                doors.box((c.x,c.y,zz),(.24,dw/5-.04,.09),rot=(0,0,math.degrees(theta)+rdp.uniform(-1.5,1.5)),mat=BRICK if rdp.random()<.6 else W_AGE_X)
            for q in range(2):
                # studs placed on the west-facing plank surface, staggered rows
                vv=Rz@Vector((0,-sy*(off+rdp.uniform(-.20,.20)),zz+rdp.uniform(-.24,.24)))
                doors.ellipsoid((hx+vv.x-.14,hy+vv.y,vc if False else vv.z),(.050,.043,.050),IRON if rdp.random()<.75 else BRONZE,nu=9,nv=5,seed=p*3+q+sy)
        # hinge barrel and strap arms at the jamb; hinge post does not hang free
        doors.cylinder((hx-.16,hy,.36),(hx-.16,hy,4.22),.085,.085,12,mat=IRON)
        doors.ellipsoid((hx-.16,hy,4.28),(.10,.10,.12),BRONZE,nu=12,nv=6,seed=sy+3)
        # door leaf ends rest on worn threshold stones, contact clear
        doors.box((hx-.22,hy,.16),(.55,.42,.16),mat=STONE_W)
    doors.build(bevel=.008,bevel_segments=1,bevel_angle=50.0)
    wall_ob=wall.build(bevel=.0)
    # warm lanterns in the gate passage (kept low and small, no neon glow)
    for i,sy in enumerate((-2.25,2.25)):
        anchor=(GATE_X-.08,GATE_Y+sy,4.48)
        make_lantern('LANTERN_GateTunnel_%d'%(i+1), anchor, drop=.46, body_r=.16, body_h=.25, mat=EM_AMB if i==0 else EM_RED, tassel=True, phase=i*1.2, sway_amp=1.0, light=(4.5,(1.0,.55,.24)))
    # ---------------- SINGLE-EAVE TIMBER GATEHOUSE: 5 bays / 6 facade columns / 7-layer bracket stacks ----------------
    floor_z=wall_h; origin_t=(GATE_X,GATE_Y,floor_z)
    tw=MeshAcc('CITY_Gatehouse_Timber', origin_t, '06_CityCore', smooth=True)
    W=7.40; D=4.55; H=3.74; EAVE=4.14; front=-2.30; back=2.30; cols=[-3.55,-2.13,-.71,.71,2.13,3.55]; bayc=[-2.84,-1.42,0.0,1.42,2.84]
    # raised timber deck platform on the wall-walk, with joist ends and stone column footings
    tw.box((0,0,.12),(W+.46,D+.48,.24),mat=W_DECK)
    tw.box((0,0,.03),(W+.38,D+.40,.15),mat=W_AGE_Z)
    for xc in (-3.5,-2.0,-.5,1.0,2.5,3.7): tw.box((xc,0,.02),(.22,D*.52,.22),mat=W_DARK_Z)
    # 12 columns (six across the west-facing facade; six rear), dark weathered vermilion rather than lacquer-bright
    for xc in cols:
        for yc in (front+.23,back-.23):
            tw.box((xc,yc,.27),(.43,.43,.23),mat=STONE_W)
            tw.cylinder((xc,yc,.34),(xc,yc,H-.19),.152,.132,16,mat=W_RED_Z if xc%3 else W_AGE_Z)
            tw.torus((xc,yc,.38),.155,.023,axis='Z',mat=W_AGE_Z if yc>0 else W_RED_Z,major_seg=12,minor_seg=4)
    # top lintel beams and carved receiving blocks
    tw.box((0,front+.08,H-.28),(W+.28,.28,.32),mat=W_RED_X)
    tw.box((0,back-.06,H-.30),(W+.18,.20,.26),mat=W_AGE_X)
    for sx in (-1,1): tw.box((sx*(W/2+.10),0,H-.30),(.26,D*.72,.30),mat=W_AGE_X)
    for xc in cols:
        tw.box((xc,front-.02,H-.46),(.36,.30,.14),mat=W_AGE_X)
        tw.box((xc,front-.08,H-.32),(.50,.36,.12),mat=W_AGE_Z)
    # seven stacked bracket layers (schematic 7-pu-zuo stacks) under the front eave at all six facade columns
    for xc in cols:
        for k in range(7):
            yc=front-(.16+.065*k); zc=H-.16+.045*(k-3)+.06
            tw.box((xc,yc,zc),(.62+.055*k,.25+.035*k,.065),mat=W_RED_X if k%3==0 else W_AGE_X)
            tw.box((xc+(-.31 if k%2 else .31),yc+.08,zc-.03),(.26,.26,.08),mat=W_AGE_X)
    # five bays of lattice windows + weathered timber dado, shutters and side/rear ventilation
    for sy in (-1,1):
        tw.box((0,sy*front*.88 + (0 if sy<0 else 0),1.13),(W-.28,.12,.74),mat=W_AGE_Z if sy<0 else W_AGE_X)
    tw.box((0,front-.05,.92),(W-.30,.10,.10),mat=W_RED_Z)
    for xc in bayc:
        add_lattice_window_y(tw,xc,front-.07,2.47,1.08,1.16,-1,W_DARK_Z,EM_WIN if xc==0 else OCHRE,bars_x=4,bars_z=4)
        tw.box((xc,front-.05,3.25),(1.03,.14,.12),mat=W_AGE_X)
        for sx in (-1,1): tw.box((xc+sx*.62,front-.10,2.43),(.20,.20,.18),mat=W_RED_X if xc%2==0 else W_AGE_Z)
    # rear wall with three windows; side walls with paired lattice windows
    tw.box((0,back-.10,(H+.15)/2),(W-.28,.17,H-.25),mat=OCHRE)
    for xc in (-1.75,0.0,1.75): add_lattice_window_y(tw,xc,back-.02,2.30,1.18,.95,1,W_DARK_Z,OCHRE,bars_x=4,bars_z=3)
    for sx in (-1,1):
        tw.box((sx*(W/2-.10),0,(H+.15)/2),(.18,D-.28,H-.25),mat=LIME)
        for yc in (-1.25,0.9): add_lattice_window_x(tw,sx*(W/2+.02),yc,2.42,.95,1.0,sx,W_DARK_Z,OCHRE,bars_y=4,bars_z=3)
    # gatehouse lime plaster turn: damp plinth, peeling plaster, exposed brick, soot streaks (camera-facing sides)
    grg=random.Random(50451)
    for sx in (-1,1):
        xf=sx*(W/2-.05)
        for k in range(2):
            yc=grg.uniform(-1.35,1.35); zc=.55+grg.uniform(0,.55); ww=grg.uniform(.45,.9); hh=grg.uniform(.25,.5)
            tw.box((xf,yc,zc),(.022,ww,hh),mat='H_MUDSTAIN' if grg.random()<.5 else 'WEATH',rot=(0,0,grg.uniform(-6,6)))
        for k in range(2):
            yc=grg.uniform(-1.2,1.2); zc=grg.uniform(1.3,2.2); ww=grg.uniform(.35,.7); hh=grg.uniform(.35,.7)
            tw.box((xf,yc,zc),(.020,ww,hh),mat='BRICK' if grg.random()<.45 else 'H_GRIME',rot=(0,0,grg.uniform(-8,8)))
        tw.box((xf+rng0 if False else xf,-.75,.52),(.018,.85,.22),mat='H_MUDSTAIN',rot=(0,0,3.0))
    for k in range(2):
        xc=grg.uniform(-2.6,2.6); tw.box((xc,front-.115,.62+grg.uniform(0,.15)),(.35,.020,.30),mat='H_MUDSTAIN',rot=(0,0,grg.uniform(-6,6)))
    # timber balustrade on the front deck edge (posts, top rail, double lower rail), modest and worn
    for k in range(11):
        xx=-W/2+.20+k*(W-.40)/10; tw.cylinder((xx,-(D/2+.26),.38),(xx,-(D/2+.26),1.13),.045,.035,10,mat=W_AGE_Z)
        tw.box((xx,-(D/2+.26),1.17),(.12,.13,.08),mat=W_RED_Z)
        tw.box((xx,-(D/2+.26),1.18),(.28,.22,.13),mat=W_DECK)
    for zr in (.84,1.04):
        tw.box((0,-(D/2+.26),zr),(W-.18,.10,.09),mat=W_AGE_Z)
        for sx in (-1,1): tw.box((sx*(W/2-.09),-(D/2+.26),zr),(.10,.10,.09),mat=W_AGE_Z)
    # single-eave hip (wu-dian) roof, ridge parallel to facade after the -90deg object rotation
    eave_beam_z=EAVE-.17
    tw.box((0,front-.04,eave_beam_z),(W+.32,.22,.26),mat=W_RED_X)
    # opaque backing under gatehouse eave closes remaining sky wedges between brackets and roof soffit
    tw.box((0,front-.28,(H+.16+EAVE-.08)/2),(W+.10,.10,EAVE-H-.24),mat=W_AGE_X)
    tw.box((0,back+.04,eave_beam_z),(W+.20,.22,.26),mat=W_AGE_X)
    for sx in (-1,1): tw.box((sx*(W/2+.02),0,eave_beam_z),(.22,D+.27,.26),mat=W_AGE_X)
    zR=EAVE+.36*(D+2*.86)
    add_hip_roof(tw,W,D,EAVE,zR,overhang=.86,tile=TILE,ornate=True,wall_mat=LIME,raft_mat=W_AGE_X,top_mat=W_RED_X)
    # upturned ridge-end ornament MUST start anchored at the true hip ridge ends (prevents floating shards in sky)
    gx_eX=W/2+.86*.92; gx_eY=D/2+.86; gx_R=max(.35,gx_eX-.65*gx_eY)
    for sx in (-1,1):
        tw.tube([Vector((sx*gx_R,0,zR+.09)),Vector((sx*(gx_R+.12),0,zR+.20)),Vector((sx*(gx_R+.27),0,zR+.38))],.11,mat=TILE_RIDGE,sides=8,radii=[.14,.10,.04])
        tw.box((sx*gx_R,0,zR+.11),(.24,.22,.17),mat=TILE_RIDGE)
    tw_ob=tw.build(bevel=.0); tw_ob.rotation_euler=(0,0,math.radians(-90)); tw_ob.location=(GATE_X,GATE_Y,floor_z)
    # anchors mapped from local facade coords to world after rotation: local (x,y)->world (GATE_X+y, GATE_Y-x)
    def L2W(xl,yl,zl): return (GATE_X+yl, GATE_Y-xl, floor_z+zl)
    eave_anchors=[L2W(xl,-(D/2+.50),EAVE-.10) for xl in (-3.25,-1.75,1.75,3.25)]
    # roof ridge-end world anchors are omitted; lanterns/streamers use the eave anchors
    anchors={'tier1_eaves':eave_anchors,'tier2_eaves':eave_anchors,'zR':floor_z+zR,'EAVE':floor_z+EAVE,'floor_z':floor_z,'local_roof_top':zR,'eaves_z':floor_z+EAVE}
    for i,(x,y,z) in enumerate(eave_anchors[:4]):
        make_lantern('LANTERN_Gatehouse_%d'%(i+1),(x,y,z-.15),drop=.48,body_r=.19,body_h=.29,mat=EM_AMB if i%2 else EM_RED,tassel=True,phase=i*1.3,sway_amp=1.3,light=None)
    return wall_ob, tw_ob, anchors

def _adobe_smears(acc, along_x, fc, lo, hi, wall_h, rng, sign):
    # low-relief mud-plaster smears on an east-west (along_x=True) or north-south wall face
    pos=lo+.8
    while pos<hi-2.0:
        w=rng.uniform(2.2,4.8); hh=rng.uniform(.8,1.8); zc=rng.uniform(.75,wall_h-.85)
        if zc+hh*.5>wall_h-.13: hh=max(.4,(wall_h-.13-zc)*2.0)
        if along_x: acc.box((pos+w/2,fc+sign*.05,zc+hh/2),(w,.20,hh),rot=(0,0,rng.uniform(-1.5,1.5)),mat=RAMMED if rng.random()<.9 else WEATH)
        else: acc.box((fc+sign*.05,pos+w/2,zc+hh/2),(.20,w,hh),rot=(0,0,rng.uniform(-1.5,1.5)),mat=RAMMED if rng.random()<.9 else WEATH)
        pos+=w+rng.uniform(.6,2.0)

def build_outer_city_wall():
    # flat swept-earth outer wall (north y=112.6, x=206..347.5; east x=347.2, y=-12..112.6), low eroded parapet
    acc=MeshAcc('CITY_OuterWalls',(0,0,0),'06_CityCore',smooth=False); rng=random.Random(7702); wall_h=5.8; thick=2.35
    x0,x1=206.0,347.5; yc=112.6; ln=x1-x0; xm=(x0+x1)/2
    acc.box((xm,yc,wall_h/2),(ln,thick,wall_h),mat=RAMMED)
    acc.box((xm,yc,wall_h+.05),(ln+.1,thick+.15,.14),mat=RAMMED)
    acc.box((xm,yc,wall_h+.135),(ln-.3,thick-.5,.05),mat=STONE_W)
    _adobe_smears(acc,True,yc-thick/2,x0,x1,wall_h,rng,-1)
    _adobe_smears(acc,True,yc+thick/2,x0,x1,wall_h,rng,+1)
    xx=x0+.3
    while xx<x1-.2:
        w=rng.uniform(1.3,2.3)
        if xx+w>x1-.15: w=max(.4,x1-.15-xx)
        for fy in (yc-thick/2-.08,yc+thick/2+.08): acc.box((xx+w/2,fy,wall_h+.14+rng.uniform(-.04,.05)),(w-.05,.30,.30+rng.uniform(-.06,.05)),mat=RAMMED if rng.random()<.8 else WEATH)
        xx+=w+rng.uniform(-.05,.08)
    xx=x0+8
    while xx<x1-2:
        for fy,sg in ((yc-thick/2,-1),(yc+thick/2,1)): acc.box((xx,fy+sg*.15,wall_h*.48),(1.05,.26,wall_h*.80),mat=RAMMED)
        xx+=rng.uniform(9,13)
    xe=347.2; y0,y1=-12.0,112.6; ln2=y1-y0; mid=(y0+y1)/2
    acc.box((xe,mid,wall_h/2),(thick,ln2,wall_h),mat=RAMMED)
    acc.box((xe,mid,wall_h+.05),(thick+.1,ln2+.1,.14),mat=RAMMED)
    acc.box((xe,mid,wall_h+.135),(thick-.5,ln2-.3,.05),mat=STONE_W)
    _adobe_smears(acc,False,xe-thick/2,y0,y1,wall_h,rng,-1)
    _adobe_smears(acc,False,xe+thick/2,y0,y1,wall_h,rng,+1)
    yy=y0+.3
    while yy<y1-.2:
        w=rng.uniform(1.3,2.3)
        if yy+w>y1-.15: w=max(.4,y1-.15-yy)
        for fx in (xe-thick/2-.08,xe+thick/2+.08): acc.box((fx,yy+w/2,wall_h+.14+rng.uniform(-.04,.05)),(.30,w-.05,.30+rng.uniform(-.06,.05)),mat=RAMMED if rng.random()<.8 else WEATH)
        yy+=w+rng.uniform(-.05,.08)
    yy=y0+8
    while yy<y1-2:
        for fx,sg in ((xe-thick/2,-1),(xe+thick/2,1)): acc.box((fx+sg*.15,yy,wall_h*.48),(.26,1.05,wall_h*.80),mat=RAMMED)
        yy+=rng.uniform(9,13)
    return acc.build(bevel=0.0)
