# market_a.py -- rural edge, Wang Jiama paper-goods yard, outside-market north-bank shop rows
from common import *
from props import *
from props_extra import *
from architecture_a import _quad_up
from architecture_b import place_sign_board, build_shop
from architecture_c import build_house, build_rural_hut, build_tavern, build_tavern_gate
import math, random
from mathutils import Vector

def _aspect(path):
    im=bpy.data.images.load(path, check_existing=True); return im.size[0]/max(1,im.size[1])

def hang_cloth_flag(shopname, filename, cx, cy, facing, D, H, xoff, width, sup, amp=.065, speed=.75, phase=0.0):
    path=os.path.join(SIGN_DIR, filename)
    if not os.path.isfile(path): return None
    h=max(.40,width/_aspect(path)); fr=cy+facing*D/2
    anchor=(cx+xoff, cy+fr+facing*.34, H+.15)
    ob=make_cloth_panel(shopname+'_Flag', path, anchor, width, h, facing='S' if facing==-1 else 'N', amp=amp, speed=speed, phase=phase)
    sup.tube([Vector(anchor),Vector((cx+xoff,cy+fr+facing*.06,H+.22))],.018,mat=ROPE,sides=4)
    sup.tube([Vector((anchor[0]-width*.38,anchor[1]+facing*.02,anchor[2]+.03)),Vector((anchor[0]+width*.38,anchor[1]+facing*.02,anchor[2]+.03))],.022,mat=W_AGE_Z,sides=5)
    return ob

def charcoal_mat():
    return noise_mat('MAT_CharcoalLumps', [(0,(.014,.013,.012)),(.45,(.045,.040,.036)),(.85,(.095,.080,.060)),(1,(.025,.022,.019))], nscale=6, rlo=.55,rhi=.95, bscale=28,bstr=.35,bdist=.012, spec=.25)

def build_market_a():
    rng=random.Random(8801); sup=MeshAcc('STREET_SupportBars', (0,0,0), '04_Signage', smooth=False)
    char_mat=charcoal_mat()
    # ---------------- rural approach ----------------
    h1,info1=build_rural_hut('HUT_Rural_01', -277.0, -27.5, W=6.4, D=5.2, H=2.50, facing=1, seed=101, wall_mat=DAUB, door_x=0.45, chimney=True)
    h2,info2=build_rural_hut('HUT_Rural_02', -260.0, -29.0, W=6.0, D=4.9, H=2.35, facing=1, seed=102, wall_mat=DAUB, door_x=-0.35, chimney=True)
    h3,info3=build_rural_hut('HUT_Rural_03_North', -148.0, 26.6, W=5.4, D=4.2, H=2.25, facing=-1, seed=103, wall_mat=DAUB, door_x=0.20, chimney=True)
    # a few more thatched farmsteads around the field plots so the rural opening and final panorama read as worked farmland, not a dead plain
    h4,info4=build_rural_hut('HUT_Rural_04_SouthWest', -297.5, -24.5, W=5.8, D=4.6, H=2.40, facing=1, seed=104, wall_mat=DAUB, door_x=0.35, chimney=True)
    h5,info5=build_rural_hut('HUT_Rural_05_FarSouth', -335.0, -27.5, W=5.5, D=4.4, H=2.30, facing=1, seed=105, wall_mat=DAUB, door_x=-0.25, chimney=True)
    h6,info6=build_rural_hut('HUT_Rural_06_NorthFar', -331.0, 24.0, W=5.6, D=4.4, H=2.35, facing=-1, seed=106, wall_mat=DAUB, door_x=0.30, chimney=True)
    h7,info7=build_rural_hut('HUT_Rural_07_NorthNear', -296.0, 24.5, W=5.8, D=4.6, H=2.45, facing=-1, seed=107, wall_mat=DAUB, door_x=-0.20, chimney=True)
    h8,info8=build_rural_hut('HUT_Rural_08_SouthInfield', -215.0, -26.3, W=5.0, D=4.2, H=2.20, facing=1, seed=108, wall_mat=DAUB, door_x=0.15, chimney=True)
    # scattered farmsteads on outer plots so the aerial/opening read as worked countryside, not empty pasture
    for i,(bx,by,face,ww,dd,hh) in enumerate([(-312.0,-60.0,1,5.2,4.2,2.35),(-280.0,-72.0,1,5.8,4.6,2.50),(-240.0,-72.0,1,5.5,4.4,2.40),(-190.0,-68.0,1,5.6,4.5,2.35),(-329.0,60.0,-1,5.6,4.4,2.40),(-270.0,68.0,-1,6.0,4.8,2.52),(-205.0,70.0,-1,5.2,4.2,2.32),(-160.0,70.0,-1,5.8,4.5,2.44)]):
        build_rural_hut('HUT_Farmstead_%02d'%(i+1), bx, by, W=ww, D=dd, H=hh, facing=face, seed=120+i, wall_mat=DAUB, door_x=(-.2 if i%2 else .3), chimney=True)
    hay=MeshAcc('FARMLAND_Haystacks_Stacks', (0,0,0), '00_Terrain', smooth=True); rh=random.Random(9341)
    for k,(hx,hy) in enumerate([(-307.0,-67.0),(-282.0,-79.0),(-239.0,-80.0),(-191.0,-75.0),(-327.0,66.0),(-268.0,76.0),(-203.0,78.0),(-157.0,77.0)]):
        hay.ellipsoid((hx,hy,.52),(1.42,.92,.58),THATCH,nu=18,nv=8,seed=k+3,wobble=.12)
        hay.torus((hx,hy,.25),1.52,.055,axis='Z',mat=ROPE,major_seg=18,minor_seg=5)
        hay.box((hx-.6,hy-.9,.08),(1.1,.25,.13),mat=W_AGE_X)
        hay.ellipsoid((hx+rh.uniform(.7,1.4),hy+rh.uniform(-.4,.4),.20),(rh.uniform(.25,.38),rh.uniform(.22,.30),.24),DAMP,nu=10,nv=5,seed=k+11,wobble=.07)
    hay.build(bevel=.010,bevel_segments=1,bevel_angle=45.0)
    # haystack + stone grain mill in the first farmyard
    yard=MeshAcc('PROP_Farmyard_HayAndMill', (0,0,0), '06_Props', smooth=True)
    yard.ellipsoid((-267.0,-29.2,.55),(1.45,.9,.55),THATCH,nu=18,nv=8,wobble=.12,seed=9)
    yard.torus((-267.0,-29.2,.30),1.55,.06,axis='Z',mat=ROPE,major_seg=20,minor_seg=4)
    yard.box((-267.0,-28.3,.06),(1.15,.26,.14),mat=W_AGE_X)
    yard.cylinder((-271.3,-26.30,.12),(-271.3,-26.30,.22),.60,.60,26,STONE_W)
    yard.torus((-271.3,-26.30,.11),.63,.05,axis='Z',mat=STONE_MOSS,major_seg=26,minor_seg=4)
    yard.ellipsoid((-271.3,-26.30,.25),(.53,.53,.05),STONE,nu=22,nv=6)
    yard.cylinder((-271.3,-26.30,.27),(-271.3,-26.30,1.04),.12,.11,10,mat=W_AGE_X)
    yard.box((-270.2,-26.30,.24),(1.1,.20,.12),mat=W_AGE_X)
    yard.box((-272.7,-26.30,.24),(1.1,.20,.12),mat=W_AGE_X)
    yard.ellipsoid((-270.0,-26.30,.12),(.18,.18,.16),STONE_MOSS,nu=12,nv=6)
    for k in range(4): add_basket(yard,(-269.3+k*.26,-27.5,.06),r=.15,h=.18,fill=FD_GRAIN if k%2==0 else FD_RICE,seed=k)
    yard.build(bevel=.009,bevel_segments=2,bevel_angle=45.0)
    # charcoal-load wagon settled at the roadside; charcoal baskets on the verge
    build_wagon('PROP_Wagon_Charcoal_Rural', -255.5, -16.95, rot_deg=-3.0, canopy=True, load='sacks', seed=7)
    ca=MeshAcc('PROP_CharcoalBaskets_Rural', (0,0,0), '06_Props', smooth=False)
    for k in range(5):
        xx=-253.6+k*.40; yy=-17.15+(k%2)*.28; zz=.07
        add_basket(ca,(xx,yy,zz),r=.19,h=.22,fill=None,seed=k)
        for j in range(7): ca.ellipsoid((xx+rng.uniform(-.10,.10),yy+rng.uniform(-.08,.08),zz+.07+j*.032),(.12,.075,.10),char_mat,nu=8,nv=4,seed=k*7+j)
    ca.box((-251.6,-17.0,.04),(.90,.45,.10),mat=W_DECK)
    ca.build(bevel=.008,bevel_segments=1,bevel_angle=50.0)
    # roadside Wang Jiama paper-goods shop, its tower of folded paper spirit goods
    WJ_CX=-238.0; WJ_CY=-25.9; WJ_D=6.2; WJ_W=7.0; WJ_H=3.05;
    build_shop('SHOP_WangJiama_PaperGoods', WJ_CX, WJ_CY, W=WJ_W, D=WJ_D, H=WJ_H, facing=1, kind='paper', wall_mat=OCHRE, roof_mat=TILE_OLD, roof_style='hip', roof_overhang=.60, seed=141, open_ratio=.95)
    place_sign_board('SIGN_WangJiama_Hoard', 'wang_jiama', 'sign', WJ_CX, WJ_CY, 1, WJ_D, 0.0, WJ_H-.58, 2.35, board_mat=W_DARK_X)
    place_standing_sign('SIGN_WangJiama_TrapezoidBoard', 'wang_jiama', 'vsign', -239.9, -22.25, 1, width_m=.86, z_center=1.08, vertical=True, board_mat=W_DARK_X, base_style='trapezoid', seed=3)
    build_paper_tower('PROP_PaperHorseTower_WangJiama', -235.70, -22.35, base_z=.075, H=2.15, seed=7)
    # threshold stock beside the display: a worn low bench with three tied, uneven printed-paper stacks (not candy-coloured strips)
    pa=MeshAcc('PROP_PaperGoodsAtWangJiama', (WJ_CX,-22.25,0), '06_Props', smooth=True); rp=random.Random(147)
    pa.box((0,-.20,.08),(1.75,.30,.12),mat=W_AGE_X); pa.box((0,-.20,.15),(1.62,.28,.05),rot=(0,0,.4),mat=W_DECK)
    stocks=['PAP_StockCream','PAP_StockOchre','PAP_StockGrey']
    for k in range(3):
        px=-.65+k*.50
        for j in range(5):
            pa.box((px+rp.uniform(-.03,.03),-.20+rp.uniform(-.03,.03),.18+j*.034),(.39,.30,.030),rot=(rp.uniform(-3,3),0,rp.uniform(-9,9)),mat=stocks[(j+k)%3])
        add_print_card(pa,(px+rp.uniform(-.04,.04),-.20, .18+4*.034+.022),.27,.21,plane='Z',tile=k*4+2,rot=(rp.uniform(-5,5),rp.uniform(-4,4),rp.uniform(-25,25)))
        pa.tube([Vector((px-.24,-.20,.20)),Vector((px,.20,.19)),Vector((px+.24,-.20,.19))],.018,mat=ROPE,sides=5)
    add_crate(pa,(.95,-.20,.17),(.34,.28,.24),mat=W_PALE_X,rope=True)
    add_print_card(pa,(.95,-.19,.30),.24,.19,plane='Z',tile=5,rot=(-4,0,12))
    # two worn hemp cords coiled on the bench edge with a carved stamp block
    for k in range(2): pa.torus((-.86+k*.12,-.36,.22),.12,.023,axis='Z',mat=ROPE,major_seg=16,minor_seg=6)
    pa.box((.85,-.36,.23),(.16,.12,.09),mat=BRICK); pa.box((.85,-.36,.29),(.09,.07,.04),mat=W_DARK_X)
    pa.build(bevel=.010,bevel_segments=2,bevel_angle=45.0)
    # small roadside wine tavern beside the paper yard
    RW_CX=-222.0; RW_D=3.8; RW_H=2.85; RW_F=-16.6; RW_CY=RW_F+RW_D/2;
    build_shop('SHOP_RuralWineStall', RW_CX, RW_CY, W=4.6, D=RW_D, H=RW_H, facing=-1, kind='wine', wall_mat=OCHRE, roof_mat=TILE_OLD, roof_style='gable', roof_overhang=.55, seed=142, open_ratio=1.0)
    place_sign_board('SIGN_RuralWine_Hoard', 'wine', 'gsign', RW_CX, RW_CY, -1, RW_D, 0.0, RW_H-.80, 2.0, board_mat=W_DARK_X)
    hang_cloth_flag('SHOP_RuralWineStall', 'flag_xiaojiu.png', RW_CX, RW_CY, -1, RW_D, RW_H, -1.30, .55, sup, amp=.10, speed=.85, phase=.8)
    # ---------------- outside-market NORTH-BANK street, city-side shops (facade y=28, facing south) ----------------
    ns_widths=[6.0,5.4,5.8,6.0,5.6,5.4,6.0,5.6,5.8,5.9,5.8,5.5,5.8,6.0,6.0,5.9,5.8,6.2,6.2,6.0,5.8,5.8,6.0,5.6,5.8,5.6,5.8]
    ns_kinds=[('tea','gsign','tea',2.2),('food','sign','hubing',2.0),('wine','gsign','wine',2.0),('cloth','gsign','cloth',2.2),('medicine','gsign','medicine',2.1),('food','gsign','steamcake',2.0),('generic','gsign','sundry',2.0),('incense','gsign','incense',2.0),('food','gsign','oilcake',2.0),('tea','gsign','teahouse',2.3),('wine','gsign','brewery',2.0),('generic','gsign','fruit',2.0),('cloth','gsign','tailor',2.0),('food','gsign','meat',1.5),('generic','gsign','paper',2.0),('generic','gsign','bookshop',2.0),('tea','gsign','tea',2.2),('warehouse','gsign','grain',2.0),('cloth','gsign','cloth',2.2),('food','gsign','noodle',2.0),('generic','gsign','pottery',2.0),('generic','gsign','ironware',2.0),('wine','gsign','wine2',2.0),('generic','gsign','bamboo',2.0),('food','gsign','flour',2.0),('cloth','gsign','felt',2.0),('generic','gsign','rope',2.0)]
    ns_walls=[LIME,OCHRE,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL,LIME,OCHRE,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL,LIME,OCHRE,LIME,GREYPL,OCHRE,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL]
    gaps=[.62,.75,.70,.85,.68,.78,.64,.72,.80,.66,.74,.62,.82,.70,.76,.68,.62,.84,.72,.66,.78,.70,.64,.80,.68,.74,.62]
    xedge=12.6
    for i,W in enumerate(ns_widths):
        kind,prefix,slug,sw=ns_kinds[i]; wall=ns_walls[i]
        D=5.25+((i*7)%5)*.16; H=3.30+((i*3)%5)*.07; cx=xedge+W/2; cy=28.0+D/2;
        roof=TILE_OLD if i%4==2 else TILE; style='hip' if i%4!=1 else 'gable';
        smoke=(kind in ('food','tea','wine') and (i%2==1 or i%7==0)); openr=1.0 if kind in ('food','tea','wine') else .80;
        bname='SHOP_NorthStreet_CitySide_%02d'%(i+1)
        build_shop(bname,cx,cy,W=W,D=D,H=H,facing=-1,kind=kind,wall_mat=wall,roof_mat=roof,roof_style=style,roof_overhang=.60,seed=200+i,open_ratio=openr,ajar=(i%6==2),smoke=smoke,smoke_density=.55)
        place_sign_board('SIGN_'+bname+'_Hoard',slug,prefix,cx,cy,-1,D,0.0,H-.82,sw,board_mat=W_DARK_X)
        if kind=='wine':
            fn='flag_xiaojiu.png' if i==2 else 'flag_xinjiu.png';
            hang_cloth_flag(bname,fn,cx,cy,-1,D,H,-W*.30,.55,sup,amp=.075,speed=.8,phase=i*.7)
        xedge=cx+W/2+gaps[i]
    print('NORTH_SIDE_END', round(xedge,2))
    # ---------------- outside-market NORTH-BANK street, river-side shops (facade y=20.2, facing north) ----------------
    rk=[('tea','gsign','tea',1.9),('food','gsign','oilcake',1.8),('tea','gsign','teahouse',2.0),('cloth','gsign','cloth',1.9),('generic','gsign','fruit',1.8),('wine','gsign','wine',1.8),('food','gsign','steamcake',1.8),('generic','gsign','ironware',1.8),('tea','gsign','tea',1.9),('cloth','gsign','cloth',1.9),('food','gsign','noodle',1.8),('generic','gsign','sundry',1.8),('tea','gsign','tea',1.9),('food','gsign','meat',1.5),('cloth','gsign','tailor',1.8),('generic','gsign','bamboo',1.8),('warehouse','gsign','grain',1.8),('tea','gsign','teahouse',1.9),('food','gsign','hubing',1.8),('generic','gsign','paper',1.8),('cloth','gsign','felt',1.8),('generic','gsign','pottery',1.8),('wine','gsign','brewery',1.8)]
    rw=[5.2,5.0,5.4,5.0,5.2,5.0,5.4,5.2,5.4,5.2,5.4,5.0,5.4,5.2,5.2,5.0,5.5,4.8,5.2,5.4,5.0,5.4,5.2,5.4,5.6,5.0,5.4,5.2]
    rwalls=[LIME,OCHRE,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL,LIME,OCHRE,LIME,GREYPL,OCHRE,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL,LIME,OCHRE,GREYPL]
    xedge=13.4; gaps2=[.60,.72,.68,.78,.62,.76,.70,.64,.82,.68,.74,.60,.72,.80,.66,.70,.78,.62,.82,.68,.74,.66,.80,.70,.64,.76,.68,.64]
    for i,W in enumerate(rw):
        kind,prefix,slug,sw=rk[i%len(rk)]; wall=rwalls[i];
        D=4.25+((i*5)%4)*.12; H=3.12+((i%5)*.06); cx=xedge+W/2; cy=20.2-D/2;
        roof=TILE_OLD if i%3==2 else TILE; style='hip' if i%4!=1 else 'gable';
        smoke=(kind in ('food','tea','wine') and (i%2==1 or i%6==0)); openr=1.0 if kind in ('food','tea','wine') else .85;
        bname='SHOP_NorthStreet_RiverSide_%02d'%(i+1)
        build_shop(bname,cx,cy,W=W,D=D,H=H,facing=1,kind=kind,wall_mat=wall,roof_mat=roof,roof_style=style,roof_overhang=.52,seed=240+i,open_ratio=openr,ajar=(i%8==3),smoke=smoke,smoke_density=.55)
        place_sign_board('SIGN_'+bname+'_Hoard',slug,prefix,cx,cy,1,D,0.0,H-.80,sw,board_mat=W_DARK_X)
        if kind=='wine' and i in (5,22):
            hang_cloth_flag(bname,'flag_xinjiu.png',cx,cy,1,D,H,-W*.30,.55,sup,amp=.07,speed=.8,phase=i*0.6)
        xedge=cx+W/2+gaps2[i%len(gaps2)]
    print('NORTH_RIVER_END', round(xedge,2))
    # tighten the steel support bar group
    sup.build(bevel=.008,bevel_segments=1,bevel_angle=50.0)
    return sup
