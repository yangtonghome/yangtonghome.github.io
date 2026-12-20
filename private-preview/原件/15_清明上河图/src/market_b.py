# market_b.py -- inner-city street: Sun Yang tavern & cailou gateway, Wang inn, Liu incense, Zhao clinic, shops
from common import *
from props import *
from props_extra import *
from architecture_a import _quad_up
from architecture_b import place_sign_board, build_shop
from architecture_c import build_house, build_rural_hut, build_tavern, build_tavern_gate, add_lattice_window_x
from landscape import build_willow
import math, random
from mathutils import Vector

def _aspect(path):
    im=bpy.data.images.load(path, check_existing=True); return im.size[0]/max(1,im.size[1])

def hang_inner_flag(shopname, filename, anchor, width, sup, facing='S', amp=.08, speed=.75, phase=0.0):
    path=os.path.join(SIGN_DIR, filename)
    if not os.path.isfile(path): return None
    h=width/_aspect(path); ob=make_cloth_panel(shopname, path, anchor, width, h, facing=facing, amp=amp, speed=speed, phase=phase)
    return ob

def build_crossroad(name, xc, y0, y1, width, z0=.032, collection='00_Terrain'):
    acc=MeshAcc(name,(0,0,0),collection,smooth=True); verts=[]; faces=[]; n=12; cols=5;
    ys=[y0+(y1-y0)*i/(n-1) for i in range(n)]; xs=[xc-width/2+(width)*j/(cols-1) for j in range(cols)];
    for i,xx in enumerate(xs):
        for j,yy in enumerate(ys): verts.append((xx,yy,z0+.012*math.sin(yy*.21)+.006*math.sin(xx*1.7)))
    for i in range(cols-1):
        for j in range(n-1): a=j*cols+i; faces.append((a,a+1,a+cols+1,a+cols))
    acc.add(verts,faces,EARTH,True); return acc.build(bevel=0.0)

def add_red_lattice_fence(acc, x0, x1, y, z0=.06, h=1.18, spacing=1.05):
    x=x0; posts=0
    while x<x1+0.01:
        acc.box((x,y,z0+h/2),(.14,.16,h),mat=W_RED_Z)
        acc.ellipsoid((x,y,z0+h+.06),(.10,.10,.12),W_RED_X,nu=8,nv=4)
        acc.torus((x,y,z0+.12),.11,.024,axis='Z',mat=W_RED_Z,major_seg=10,minor_seg=4)
        x+=spacing; posts+=1
    ln=x1-x0; mid=(x0+x1)/2;
    for zz in (z0+.35,z0+.70,z0+.95): acc.tube([Vector((x0,y,zz)),Vector((mid,y,zz+.01)),Vector((x1,y,zz))],.035,mat=W_RED_X if zz<.8 else W_AGE_Z,sides=5)
    # diagonal lattice boards between the rails, like the red '叉子' rails at tavern doorways
    for k in range(max(1,int(ln/1.2))):
        xa=x0+.5+k*1.15; xb=min(x1-.3,xa+.95);
        acc.tube([Vector((xa,y,z0+.30)),Vector((xb,y,z0+.94))],.025,mat=W_RED_X,sides=4)
        acc.tube([Vector((xa,y,z0+.94)),Vector((xb,y,z0+.30))],.025,mat=W_AGE_Z,sides=4)
    return

def build_market_b():
    sup=MeshAcc('MARKET_InnerSignSupports', (0,0,0), '04_Signage', smooth=False)
    # crossroad north from main street between Sun Yang block and Liu incense block
    build_crossroad('ROAD_InnerCity_CrossRoad', 249.8, 28.0, 96.0, 4.2)
    # ---------------- inner city north-side ordinary shops before Sun Yang ----------------
    ia_cx=214.7; ia_cy=28.0+5.4/2; ia_H=3.32; ia_W=5.0; ia_D=5.4;
    build_shop('SHOP_InnerNorth_Tea', ia_cx, ia_cy, W=ia_W, D=ia_D, H=ia_H, facing=-1, kind='tea', wall_mat=LIME, roof_mat=TILE, roof_style='hip', roof_overhang=.58, seed=351, open_ratio=.95)
    place_sign_board('SIGN_InnerNorth_Tea_Hoard', 'tea', 'gsign', ia_cx, ia_cy, -1, ia_D, 0.0, ia_H-.82, 2.1, board_mat=W_DARK_X)
    ib_cx=220.9; ib_D=5.6; ib_H=3.35; ib_W=5.4; ib_cy=28.0+ib_D/2;
    build_shop('SHOP_InnerNorth_Jie', ib_cx, ib_cy, W=ib_W, D=ib_D, H=ib_H, facing=-1, kind='generic', wall_mat=OCHRE, roof_mat=TILE_OLD, roof_style='hip', roof_overhang=.60, seed=352, open_ratio=.95)
    place_sign_board('SIGN_InnerNorth_Jie_Hoard', 'jie', 'sign', ib_cx, ib_cy, -1, ib_D, 0.0, ib_H-.84, 2.2, board_mat=W_DARK_X)
    anc=(ib_cx-ib_W*.30, ib_cy-ib_D/2-.34, ib_H+.15); flag=hang_inner_flag('FLAG_InnerStreet_Jie', 'banner_jie.png', anc, .62, sup, facing='S', amp=.09, speed=.85, phase=.5)
    sup.tube([Vector(anc),Vector((anc[0],ib_cy-ib_D/2-.06,ib_H+.22))],.018,mat=ROPE,sides=4)
    sup.tube([Vector((anc[0]-.25,anc[1]+.02,anc[2]+.03)),Vector((anc[0]+.25,anc[1]+.02,anc[2]+.03))],.022,mat=W_AGE_Z,sides=5)
    # ---------------- SUN YANG ZHENGDIAN: grand tavern, lantern-gateway, wine flag, sitting signs ----------------
    SY_CX=238.5; SY_W=15.0; SY_D=8.6; SY_H1=3.50; SY_FRONT=28.0; SY_CY=SY_FRONT+SY_D/2;
    sy_gx=238.5; sy_gy=SY_FRONT-1.08;
    sy_ob, sy_info, sy_int, sy_met=build_tavern('SHOP_SunYang_Zhengdian', SY_CX, SY_CY, W=SY_W, D=SY_D, H1=SY_H1, facing=-1, kind='wine', wall_mat=LIME, wall_mat2=OCHRE, roof_mat=TILE, seed=311, ornate=True, roof_overhang=1.30, open_ratio=1.0, smoke=False, collection='06_CityCore')
    gw_ob, gw_anc=build_tavern_gate('SHOP_SunYang_Zhengdian', sy_gx, sy_gy, W=5.8, Ht=6.35, facing=-1, collection='06_CityCore')
    # signature sitting signboards (historically separate: 正店 / 孫記 / 香醪), placed in front of the gateway
    place_standing_sign('SIGN_SunYang_Zhengdian', 'zhengdian', 'vsign', SY_CX-4.35, sy_gy-.24, -1, width_m=.84, z_center=1.32, vertical=True, board_mat=W_DARK_X, base_style='camel', seed=11)
    place_standing_sign('SIGN_SunYang_Sunji', 'sunji', 'vsign', SY_CX-3.15, sy_gy-.24, -1, width_m=.84, z_center=1.32, vertical=True, board_mat=W_DARK_X, base_style='camel', seed=12)
    place_standing_sign('SIGN_SunYang_Xianglao', 'xianglao', 'vsign', SY_CX+4.45, sy_gy-.24, -1, width_m=.86, z_center=1.32, vertical=True, board_mat=W_DARK_X, base_style='camel', seed=13)
    # pillar/lamp-style hanging boards '正店' & '香醪' hung on the gateway inner posts
    place_sign_board('SIGN_SunYang_PostZhengdian', 'zhengdian', 'vsign', 0.0, sy_gy+.10, -1, 0.0, sy_gx-1.60, 4.22, .36, board_mat=W_DARK_X, vertical=True)
    place_sign_board('SIGN_SunYang_PostXianglao', 'xianglao', 'vsign', 0.0, sy_gy+.10, -1, 0.0, sy_gx+1.60, 4.22, .36, board_mat=W_DARK_X, vertical=True)
    # the great blue-and-white striped wine flag reading 孫羊店, hung above the gateway crown
    flag_a=(sy_gx-1.12, sy_gy-.22, 6.23)
    hang_inner_flag('FLAG_SunYang_SunYangDian', 'flag_sunyangdian.png', flag_a, .85, sup, facing='S', amp=.12, speed=.70, phase=1.2)
    sup.tube([Vector(flag_a),Vector((sy_gx-1.05,sy_gy-.05,6.55))],.020,mat=ROPE,sides=4)
    sup.tube([Vector((flag_a[0]-.42,flag_a[1]+.02,flag_a[2]+.03)),Vector((flag_a[0]+.42,flag_a[1]+.02,flag_a[2]+.03))],.024,mat=W_AGE_Z,sides=5)
    # a second lighter pennant-streamer at the gateway right post
    anc2=(sy_gx+1.65, sy_gy-.25, 4.85); make_cloth_panel('FLAG_SunYang_SidePennant', os.path.join(SIGN_DIR,'flag_xinjiu.png'), anc2, .38, .38/_aspect(os.path.join(SIGN_DIR,'flag_xinjiu.png')), facing='S', amp=.11, speed=.95, phase=2.0)
    # red lattice '叉子' railings flanking the gateway forecourt
    rf=MeshAcc('PROP_SunYang_RedChars', (0,0,0), '06_CityCore', smooth=False)
    add_red_lattice_fence(rf, SY_CX-8.15, SY_CX-4.62, sy_gy-.02, z0=.06, h=1.20, spacing=1.08)
    add_red_lattice_fence(rf, SY_CX+4.72, SY_CX+8.15, sy_gy-.02, z0=.06, h=1.20, spacing=1.08)
    rf.build(bevel=.010,bevel_segments=1,bevel_angle=50.0)
    # gateway lanterns, warm-lit red gardenia-style lanterns under the projecting eave and four on the gateway
    for i,anc in enumerate(gw_anc['lanterns']):
        make_lantern('LANTERN_SunYang_Gateway_%d'%(i+1), anc, drop=.50, body_r=.21, body_h=.31, mat=EM_RED if i%2==0 else EM_AMB, tassel=True, phase=i*1.15+0.5, sway_amp=1.6, light=(4.5 if i in (0,3) else None))
    for i,anc in enumerate(gw_anc['lanterns_top']):
        make_lantern('LANTERN_SunYang_GatewayTop_%d'%(i+1), anc, drop=.58, body_r=.18, body_h=.28, mat=EM_AMB if i%2 else EM_RED, tassel=True, phase=i*1.3+1.0, sway_amp=1.8)
    # four large warm red lanterns under the projecting skirt eave (栀子灯)
    for i,sx in enumerate((-5.3,-2.2,2.2,5.3)):
        make_lantern('LANTERN_SunYang_Gardenia_%d'%(i+1), (SY_CX+sx, SY_FRONT-.90, SY_H1+.75-0.04), drop=.60, body_r=.24, body_h=.35, mat=EM_RED, tassel=True, phase=i*1.2+.3, sway_amp=1.5, light=(4.0 if i in (1,2) else None))
    # rear garden wine-jar yard: stacked sealed wine jars and wooden barrels behind the tavern
    wj=MeshAcc('PROP_SunYang_RearWineYard', (0,0,0), '06_CityCore', smooth=True); rng=random.Random(701)
    for row in range(4):
        yy=37.3+row*.88
        for k in range(7):
            xx=SY_CX-5.2+k*1.45+rng.uniform(-.12,.12); r=rng.uniform(.26,.31); h=rng.uniform(.46,.56);
            add_jar(wj,(xx,yy,.12+row*.04),r,h,mat=rng.choice((CSTONE,CSEAL,CRED)),lid=True,rope=True,seed=row*10+k)
            if row%2==0 and rng.random()<.55: add_jar(wj,(xx+rng.uniform(-.08,.08),yy+.02,.12+h+.02),r,h*.9,mat=rng.choice((CSEAL,CSTONE)),lid=True,seed=row*10+k+50)
    for k in range(4):
        xx=SY_CX-4.8+k*1.3; yy=40.7;
        wj.cylinder((xx,yy,.10),(xx+rng.uniform(-.06,.06),yy+.04,1.17),.25,.28,18,mat=W_BOAT);
        for zr in (.35,.70,.98): wj.torus((xx,yy,zr),.29,.03,axis='Z',mat=IRON,major_seg=18,minor_seg=4)
    add_sack(wj,(SY_CX+5.5,38.2,.2),(.35,.27,.25),seed=44); add_basket(wj,(SY_CX-5.8,39.6,.12),r=.28,h=.28,fill=FD_GRAIN)
    wj.build(bevel=.010,bevel_segments=1,bevel_angle=50.0)
    # ---------------- opposite Sun Yang: modest two-storey Wang Yuanwai inn (dark grey timber) ----------------
    WI_CX=224.0; WI_W=7.6; WI_D=5.6; WI_H1=3.12; WI_FRONT=20.2; WI_CY=WI_FRONT-WI_D/2;
    wi_ob, wi_info, wi_int, wi_met=build_tavern('SHOP_WangYuanwai_Inn', WI_CX, WI_CY, W=WI_W, D=WI_D, H1=WI_H1, facing=1, kind='generic', wall_mat=GREYPL, wall_mat2=GREYPL, roof_mat=TILE_OLD, seed=321, ornate=False, roof_overhang=.78, open_ratio=.92, collection='06_CityCore')
    place_sign_board('SIGN_WangYuanwai_Hoard', 'wang_yuanwai_inn', 'sign', WI_CX, WI_CY, 1, WI_D, 0.0, WI_H1-.88, 3.15, board_mat=W_DARK_X)
    place_standing_sign('SIGN_WangYuanwai_Standing', 'wang_yuanwai_inn', 'vsign', WI_CX-.55, WI_FRONT+.52, 1, width_m=.66, z_center=1.32, vertical=True, board_mat=W_DARK_X, base_style='camel', seed=21)
    # Cao Er inn right next door (second patron lodging, attested neighbour)
    CE_CX=231.5; CE_W=4.6; CE_D=4.8; CE_H=3.20; CE_CY=WI_FRONT-CE_D/2;
    build_shop('SHOP_CaoEr_Inn', CE_CX, CE_CY, W=CE_W, D=CE_D, H=CE_H, facing=1, kind='generic', wall_mat=GREYPL, roof_mat=TILE_OLD, roof_style='hip', roof_overhang=.55, seed=322, open_ratio=.85, ajar=True)
    place_sign_board('SIGN_CaoEr_Hoard', 'caoer', 'sign', CE_CX, CE_CY, 1, CE_D, 0.0, CE_H-.80, 2.0, board_mat=W_DARK_X)
    # ---------------- Liu incense & medicine shop at the crossroads, tall eroded upright sign ----------------
    LIU_CX=256.8; LIU_W=6.5; LIU_D=5.8; LIU_H=3.52; LIU_CY=28.0+LIU_D/2;
    build_shop('SHOP_Liu_IncenseMedicine', LIU_CX, LIU_CY, W=LIU_W, D=LIU_D, H=LIU_H, facing=-1, kind='incense', wall_mat=OCHRE, roof_mat=TILE_OLD, roof_style='hip', roof_overhang=.62, seed=361, open_ratio=1.0, ajar=False)
    place_sign_board('SIGN_Liu_Hoard', 'liu_xiang', 'sign', LIU_CX, LIU_CY, -1, LIU_D, 0.0, LIU_H-.88, 2.35, board_mat=W_DARK_X)
    place_standing_sign('SIGN_Liu_TallUpright', 'liu_incense', 'vsign', LIU_CX-.42, 27.34, -1, width_m=.72, z_center=1.66, vertical=True, board_mat=W_DARK_X, base_style='camel', seed=31)
    # wheelbarrow parked just in front so it hides the lowest part of the tall sign (as in the scroll)
    build_wheelbarrow('PROP_Liu_Wheelbarrow', LIU_CX+.28, 26.55, rot_deg=9.0, load='cloth', seed=33)
    # loose incense goods / bowls on a small low bench beside the door
    bg=MeshAcc('PROP_Liu_GoodsBench', (LIU_CX-1.9, 27.45, 0), '06_Props', smooth=True)
    add_basket(bg,(.0,0,.05),r=.20,h=.22,fill=FD_SPICE); add_basket(bg,(.45,0,.05),r=.18,h=.20,fill=FD_GRAIN); add_jar(bg,(.85,.05,.05),r=.12,h=.26,mat=CSEAL,lid=True); add_crate(bg,(-.5,.05,.05),(.4,.33,.30),mat=W_DARK_X)
    bg.build(bevel=.010,bevel_segments=2,bevel_angle=45.0)
    # ---------------- Yang family doctor's shop (secondary attested sign) ----------------
    YA_CX=263.8; YA_W=5.6; YA_D=5.4; YA_H=3.36; YA_CY=28.0+YA_D/2;
    build_shop('SHOP_Yang_Clinic', YA_CX, YA_CY, W=YA_W, D=YA_D, H=YA_H, facing=-1, kind='medicine', wall_mat=GREYPL, roof_mat=TILE_OLD, roof_style='hip', roof_overhang=.58, seed=362, open_ratio=1.0)
    place_sign_board('SIGN_YangClinic_Hoard', 'yangyingzheng', 'sign', YA_CX, YA_CY, -1, YA_D, 0.0, YA_H-.83, 2.1, board_mat=W_DARK_X)
    # ---------------- Zhao Taicheng clinic at the end of the street: four square eave plaques + tall prescription boards ----------------
    ZT_CX=277.8; ZT_W=9.0; ZT_D=6.8; ZT_H=3.62; ZT_CY=28.0+ZT_D/2;
    build_shop('SHOP_ZhaoTaicheng_Clinic', ZT_CX, ZT_CY, W=ZT_W, D=ZT_D, H=ZT_H, facing=-1, kind='medicine', wall_mat=LIME, roof_mat=TILE, roof_style='hip', roof_overhang=.68, ornate=True, seed=371, open_ratio=1.0)
    # the four square plaques above the door: reading right-to-left 趙太丞家 => screen left-to-right 家 丞 太 趙
    for sxoff,slug in [(-1.18,'zhaotai_jia'),(-.39,'zhaotai_cheng'),(.39,'zhaotai_tai'),(1.18,'zhaotai_zhao')]:
        # evenly spaced wider-interval plaques (0.79 m pitch vs 0.76 m framed).z, gap >0, above bracket tops, below eave beam
        place_sign_board('SIGN_ZhaoTaicheng_Plaque_'+slug, slug, 'sq', ZT_CX, ZT_CY, -1, ZT_D, sxoff, 3.08, .60, board_mat=W_DARK_X)
    # three tall prescription / medicine boards flanking the doorway, carved pedestal legs
    place_standing_sign('SIGN_Zhao_Prescription_Jiu', 'zhijiu', 'vsign', ZT_CX-3.20, 27.52, -1, width_m=.50, z_center=1.50, vertical=True, board_mat=W_DARK_X, base_style='trapezoid', seed=41)
    place_standing_sign('SIGN_Zhao_Prescription_Taimai', 'taimai', 'vsign', ZT_CX-2.10, 27.52, -1, width_m=.50, z_center=1.50, vertical=True, board_mat=W_DARK_X, base_style='trapezoid', seed=42)
    place_standing_sign('SIGN_Zhao_Prescription_Wulao', 'wulao', 'vsign', ZT_CX+3.35, 27.52, -1, width_m=.50, z_center=1.50, vertical=True, board_mat=W_DARK_X, base_style='trapezoid', seed=43)
    # benches and medicine jars outside / in front of clinic (recently used waiting spot, no people)
    cz=MeshAcc('PROP_ZhaoClinic_Front', (ZT_CX-1.6,27.25,0), '06_Props', smooth=True)
    add_bench(cz,.10,-.30,.05,length=1.55,width=.32,height=.46,mat=W_AGE_X)
    add_bench(cz,.90,.50,.05,length=1.25,width=.30,height=.44,mat=W_DARK_X)
    add_table(cz,-.85,.15,.05,1.0,.55,.78,mat=W_DARK_X)
    add_jar(cz,(-.85,.15,.84),r=.11,h=.21,mat=CSEAL,lid=True)
    add_bowl(cz,(-.55,.15,.86),r=.12,mat=CWHT,soup=FD_PASTE)
    cz.build(bevel=.009,bevel_segments=2,bevel_angle=45.0)
    # willow by the clinic, per the scroll
    build_willow('VEG_Willow_ZhaoClinic', 289.2, 28.5, height=7.4, scale=.72, seed=656)
    # ---------------- inner city north-side shops after the clinic ----------------
    zt_k=[('cloth','gsign','cloth',1.9,LIME,TILE),('tea','gsign','tea',1.8,OCHRE,TILE_OLD),('generic','gsign','sundry',1.8,GREYPL,TILE),('warehouse','gsign','grain',1.8,LIME,TILE_OLD),('generic','gsign','paper',1.8,OCHRE,TILE)]
    zt_w=[5.6,5.8,5.4,5.8,5.4]; zt_e=296.0; zt_gaps=[.80,.68,.82,.70,.66];
    for i,W in enumerate(zt_w):
        kind,prefix,slug,sw,wall,roof=zt_k[i]; D=5.2+((i*2)%3)*.15; H=3.28+((i*4)%5)*.07; cx=zt_e+W/2; cy=28.0+D/2;
        bname='SHOP_InnerNorth_East_%02d'%(i+1)
        build_shop(bname,cx,cy,W=W,D=D,H=H,facing=-1,kind=kind,wall_mat=wall,roof_mat=roof,roof_style='hip' if i%3!=2 else 'gable',roof_overhang=.55,seed=380+i,open_ratio=.95,ajar=(i==2),smoke=False)
        place_sign_board('SIGN_'+bname+'_Hoard',slug,prefix,cx,cy,-1,D,0.0,H-.82,sw,board_mat=W_DARK_X)
        zt_e=cx+W/2+zt_gaps[i]
    # ---------------- inner-city river-side row (front y=20.2, facing north) ----------------
    ir_k=[('tea','gsign','tea',1.8),('food','gsign','oilcake',1.7),('cloth','gsign','cloth',1.8),('medicine','gsign','medicine',1.8),('generic','gsign','fruit',1.7),('tea','gsign','teahouse',1.8),('food','gsign','hubing',1.7),('generic','gsign','sundry',1.7),('cloth','gsign','felt',1.7),('generic','gsign','pottery',1.7),('tea','gsign','tea',1.8),('warehouse','gsign','grain',1.7),('food','gsign','noodle',1.7),('cloth','gsign','tailor',1.7)]
    ir_w=[5.0,5.4,5.2,5.6,5.4,5.4,5.6,5.4,5.6,5.8,5.6,5.8,5.6,5.4]; ir_gaps=[.65,.72,.68,.78,.64,.70,.75,.66,.80,.68,.72,.64,.78,.65]
    ie=235.5
    for i,W in enumerate(ir_w):
        kind,prefix,slug,sw=ir_k[i]; wall=[LIME,OCHRE,GREYPL][i%3]; roof=TILE_OLD if i%3==1 else TILE; D=4.28+((i*3)%4)*.11; H=3.12+((i%5)*.06); cx=ie+W/2; cy=20.2-D/2;
        bname='SHOP_InnerRiver_%02d'%(i+1)
        build_shop(bname,cx,cy,W=W,D=D,H=H,facing=1,kind=kind,wall_mat=wall,roof_mat=roof,roof_style='hip' if i%4!=1 else 'gable',roof_overhang=.50,seed=400+i,open_ratio=.95 if kind in ('food','tea','paper','medicine') else .88,ajar=(i%8==3),smoke=(i in (1,6)),smoke_density=.58)
        place_sign_board('SIGN_'+bname+'_Hoard',slug,prefix,cx,cy,1,D,0.0,H-.80,sw,board_mat=W_DARK_X)
        ie=cx+W/2+ir_gaps[i]
    print('INNER_RIVER_END', round(ie,2))
    # south bank / bridge / houses / city wall are built in market_c.py
    sup.build(bevel=.008,bevel_segments=1,bevel_angle=50.0)
    return {'sunyang':sy_met,'wanginn':wi_met,'zhao':None}
