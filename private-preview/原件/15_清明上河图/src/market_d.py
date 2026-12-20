# market_d.py -- Chengmen gate & outer walls, gate plaque, tax checkpoint, residential roofscape and courtyards
from common import *
from props import *
from props_extra import *
from architecture_b import place_sign_board
from architecture_c import build_house
from citygate_earth import build_city_gate, build_outer_city_wall, GATE_X, GATE_Y
from landscape import build_willow
import math, random
from mathutils import Vector

def _aspect(path):
    im=bpy.data.images.load(path, check_existing=True); return im.size[0]/max(1,im.size[1])

def build_house_row(prefix, cxs, cy, W, D, H, facing, walls, roofs, seed0):
    # no clone-stamp houses: per-house footprint/height/depth jitter, mixed hip/gable roofs, varied wall/roof provenance, chimneys, open doors, side yards
    rp=random.Random(seed0+77); doorcycle=(-.22,.18,.0,.10); n=0
    for i,cx in enumerate(cxs):
        jx=rp.uniform(-1.15,1.15); jy=rp.uniform(-.55,.55)
        w=max(4.9,min(8.2,W*rp.uniform(.80,1.16))); dd=max(4.2,min(7.0,D*rp.uniform(.88,1.16))); h=max(2.35,min(3.45,H*rp.uniform(.84,1.13)))
        hip=(rp.random()<.38) or (i%4==1)
        yard=(rp.random()<.68); chimney=(rp.random()<.55)
        wm=walls[(i+rp.randrange(len(walls)))%len(walls)]; rm=roofs[(i+rp.randrange(len(roofs)))%len(roofs)]
        name='%s_%02d'%(prefix,i+1)
        build_house(name,cx+jx,cy+jy,W=w,D=dd,H=h,facing=facing,wall_mat=wm,roof_mat=rm,thatch=False,seed=seed0+i*17+3,ajar=(rp.random()<.82),door_x=w*doorcycle[i%4]+rp.uniform(-.08,.08),chimney=chimney,hip=hip,yard=yard,green=(rp.random()<.18))
        n+=1
    return n

def build_tax_checkpoint():
    acc=MeshAcc('PROP_GateTax_Checkpoint',(195.9,26.9,.03),'06_CityCore',smooth=True); rng=random.Random(7421)
    add_table(acc,0,0,.04,1.8,.60,.78,mat=W_AGE_X,apron=True)
    # steelyard balance with two shallow brass pans on cords
    beam_z=1.50; add_table_scale=0.0
    acc.cylinder((.15,.12,.88),(.15,.12,1.62),.055,.045,8,mat=W_RED_Z)
    acc.tube([Vector((-.35,.12,1.58)),Vector((.15,.12,1.60)),Vector((.65,.12,1.56))],.035,mat=W_AGE_X,sides=6)
    for px in (-.34,.63):
        for k in range(3):
            dx=(-.08,0.0,.08)[k]; acc.tube([Vector((px,.12,1.56)),Vector((px+dx*.5,.12,1.16)),Vector((px+dx,.12,.94))],.014,mat=ROPE,sides=4)
        acc.torus((px,.12,.94),.13,.028,axis='Y',mat=BRONZE,major_seg=16,minor_seg=5)
        acc.ellipsoid((px,.12,.91),(.15,.15,.035),BRONZE,nu=14,nv=5)
        acc.ellipsoid((px+(-.11 if px<0 else .11),.12,.72),(.09,.09,.07),STONE_W,nu=10,nv=5)
    # ledger tablets, ink stone and a brush left on the tabletop
    for k in range(3): acc.box((.35+k*.13,-.10,.84),(.22,.32,.04),mat=CL_FADED if k%2 else CL_OCHRE)
    acc.box((-.25,-.28,.89),(.26,.24,.05),mat=W_DARK_Z); acc.ellipsoid((-.14,-.27,.90),(.11,.09,.035),W_DARK_Z,nu=12,nv=5)
    acc.tube([Vector((-.22,-.10,.85)),Vector((-.16,-.20,.91)),Vector((-.09,-.25,.96))],.012,mat=W_PALE_X,sides=4)
    add_jar(acc,(.80,.15,.84),r=.10,h=.21,mat=CSTONE,lid=True); add_bowl(acc,(.48,-.22,.84),r=.11,mat=CWHT,soup=FD_SOUP)
    # checked cloth sacks + report slip near the checkpoint
    for k in range(4): add_sack(acc,(-1.5+k*.36,-.80,.26+(k%2)*.08),(.32,.24,.29),seed=800+k)
    add_crate(acc,(1.05,-.35,.03),(.52,.42,.42),mat=W_PALE_X,rope=True)
    acc.box((-.55,-.62,.10),(.26,.34,.025),mat=CL_FADED,rot=(0,0,12))
    return acc.build(bevel=.010,bevel_segments=2,bevel_angle=45.0)

def build_market_d():
    rng=random.Random(6403)
    # ---------------- city gate, timber-lined passage, open iron-studded doors, multi-tier gate tower ----------------
    wall_ob, tower_ob, ganc=build_city_gate()
    outer_ob=build_outer_city_wall()
    # single-character gate plaque 門 (the scroll leaves the gaol-name blank); rotated to face west, toward arrivals
    gp=MeshAcc('SIGN_GatePlaque_Stand',(GATE_X-1.72,GATE_Y,5.38),'04_Signage',smooth=False)
    gp.box((0,0,0),(.12,1.05,1.05),mat=W_DARK_X)
    gp.box((.13,0,0),(.20,1.16,1.16),mat=W_AGE_Z)  # timber backing frame bridging the eroded adobe lifts
    for sy in (-.47,.47):
        for sz in (-.47,.47): gp.ellipsoid((-.068,sy,sz),(.032,.032,.032),BRONZE,nu=8,nv=4,seed=1)
    gp.build(bevel=.0)
    make_uv_plane('SIGN_GatePlaque_Men_Face', os.path.join(SIGN_DIR,'sq_men_kai.png'), (GATE_X-1.80,GATE_Y,5.38), 1.0, facing='W', collection='04_Signage', mat_name='SQ_Men_Kai_Face')
    # tall fluttering silk streamers from the great tower eaves (seen from the approach)
    ropes=MeshAcc('CITY_GateTower_EaveRopes',(0,0,0),'06_CityCore',smooth=False)
    for i,(x,y,z) in enumerate(ganc['tier2_eaves']):
        top=(x,y,z-.10); L=1.55 if i%2==0 else 1.25;
        make_streamer('STREAM_GateTower_%d'%(i+1),top,length=L,width=.16,mat=[CL_VERM,CL_OCHRE,CL_INDIGO,CL_JADE][i%4],facing='W',amp=.14,speed=1.3,phase=i*.8+.3)
        ropes.tube([Vector(top),Vector((x,y,z+.38))],.018,mat=ROPE,sides=4)
    ropes.tube([Vector((GATE_X-1.8,GATE_Y-1.4,9.2)),Vector((GATE_X-2.0,GATE_Y-1.4,9.2))],.02,mat=ROPE,sides=4)
    ropes.build(bevel=0.0)
    # ---------------- gate-side toll/checkpoint ----------------
    build_tax_checkpoint()
    # ---------------- residential backblocks: tiled gable roofs, plaster walls, timber lattice windows, ajar plank doors ----------------
    nhouse=0
    nhouse+=build_house_row('HOUSE_BackNorth_A',[30.0,58.0,88.0,120.0,150.0,181.0],42.7,6.0,5.2,2.85,-1,[LIME,OCHRE,GREYPL],[TILE,TILE_OLD],500)
    nhouse+=build_house_row('HOUSE_BackNorth_B',[15.0,42.0,66.0,96.0,126.0,156.0,186.0],52.5,6.2,5.4,2.80,-1,[GREYPL,LIME,OCHRE],[TILE_OLD,TILE],510)
    nhouse+=build_house_row('HOUSE_BackNorth_C',[24.0,54.0,85.0,115.0,146.0,176.0],64.8,5.8,5.2,2.70,-1,[OCHRE,GREYPL,LIME],[TILE,TILE_OLD],520)
    nhouse+=build_house_row('HOUSE_BackNorth_D',[48.0,96.0,144.0,181.0],82.0,6.0,5.2,2.75,-1,[LIME,OCHRE,GREYPL],[TILE,TILE_OLD],530)
    nhouse+=build_house_row('HOUSE_Inner_A',[214.0,258.0,282.0,309.0,333.0],46.7,6.0,5.2,2.85,-1,[OCHRE,LIME,GREYPL],[TILE_OLD,TILE],540)
    nhouse+=build_house_row('HOUSE_Inner_B',[218.0,257.0,281.0,311.0,334.0],59.2,6.2,5.4,2.80,-1,[GREYPL,OCHRE,LIME],[TILE,TILE_OLD],550)
    nhouse+=build_house_row('HOUSE_Inner_C',[222.0,262.0,291.0,318.0],75.0,5.8,5.2,2.70,-1,[LIME,GREYPL,OCHRE],[TILE_OLD,TILE],560)
    nhouse+=build_house_row('HOUSE_Inner_D',[230.0,269.0,300.0,333.0],92.5,6.0,5.2,2.75,-1,[OCHRE,LIME,GREYPL],[TILE,TILE_OLD],570)
    nhouse+=build_house_row('HOUSE_South_A',[20.0,38.0,72.0,90.0,124.0,164.0,197.0],-42.6,6.0,5.2,2.85,1,[LIME,OCHRE,GREYPL],[TILE,TILE_OLD],580)
    nhouse+=build_house_row('HOUSE_South_B',[25.0,50.0,80.0,112.0,142.0,170.0,198.0],-55.0,6.2,5.4,2.80,1,[GREYPL,LIME,OCHRE],[TILE_OLD,TILE],590)
    nhouse+=build_house_row('HOUSE_South_C',[18.0,54.0,90.0,126.0,162.0,195.0],-68.5,5.8,5.2,2.70,1,[OCHRE,GREYPL,LIME],[TILE,TILE_OLD],600)
    nhouse+=build_house_row('HOUSE_South_D',[28.0,65.0,100.0,140.0,180.0],-83.0,6.0,5.0,2.75,1,[LIME,GREYPL,OCHRE],[TILE,TILE_OLD],610)
    nhouse+=build_house_row('HOUSE_SouthEast',[218.0,252.0,286.0],-56.5,6.0,5.2,2.80,1,[GREYPL,LIME,OCHRE],[TILE_OLD,TILE],620)
    # outer/eastern districts: more courtyard clusters behind the south-eastern road and along the north wall, so the final aerial reads as a lived-in capital rather than scattered hamlets
    nhouse+=build_house_row('HOUSE_BackNorth_E',[19.0,48.0,80.0,111.0,143.0,174.0,215.0],97.5,5.8,5.0,2.70,-1,[LIME,GREYPL,OCHRE],[TILE_OLD,TILE],630)
    nhouse+=build_house_row('HOUSE_SouthEast_Mid_1',[210.0,245.0,278.0,310.0,333.0],-42.4,5.8,5.2,2.75,1,[OCHRE,GREYPL,LIME],[TILE,TILE_OLD],640)
    nhouse+=build_house_row('HOUSE_SouthEast_Mid_2',[222.0,255.0,287.0,320.0],-70.5,6.0,5.2,2.80,1,[LIME,OCHRE,GREYPL],[TILE_OLD,TILE],650)
    nhouse+=build_house_row('HOUSE_SouthEast_D',[230.0,266.0,300.0,333.0],-86.0,5.8,5.0,2.78,1,[GREYPL,LIME,OCHRE],[TILE,TILE_OLD],660)
    # interleaved infill lanes so residential blocks read as crowded alley districts rather than neat clone grids
    nhouse+=build_house_row('HOUSE_South_Infill_Lane_A',[6.0,28.0,55.0,84.0,114.0,136.0,158.0,185.0],-48.0,5.6,4.8,2.65,1,[LIME,GREYPL,OCHRE],[TILE_OLD,TILE],670)
    nhouse+=build_house_row('HOUSE_SouthEast_Infill_Lane',[206.0,240.0,268.0,294.0],-61.9,5.4,4.4,2.62,1,[OCHRE,LIME,GREYPL],[TILE,TILE_OLD],680)
    nhouse+=build_house_row('HOUSE_South_Infill_Lane_B',[240.0,275.0,305.0,330.0],-49.2,5.4,4.5,2.62,1,[LIME,OCHRE,GREYPL],[TILE_OLD,TILE],690)
    print('HOUSES', nhouse)
    return {'gate':ganc,'houses':nhouse}
