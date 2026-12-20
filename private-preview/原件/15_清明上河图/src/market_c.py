# market_c.py -- south-bank market, Ten Thousand foot-shop, parasol/awning stalls, Rainbow Bridge, cargo fleet, quays
from common import *
from props import *
from props_extra import *
from architecture_b import place_sign_board, build_shop
from architecture_c import build_house, build_rural_hut, build_tavern, build_tavern_gate
from bridge import build_bridge, deck_z, arch_z
from boats import build_ship, add_gangplank, rope_coil
from landscape import build_willow
import math, random
from mathutils import Vector, Matrix

def _aspect(path):
    im=bpy.data.images.load(path, check_existing=True); return im.size[0]/max(1,im.size[1])

def add_quay_pile(acc, cx, cy, rows=2, cols=3, seed=1, zbase=.11):
    rng=random.Random(seed+3)
    for r in range(rows):
        for c in range(cols):
            xx=cx+(c-(cols-1)/2)*.84+rng.uniform(-.10,.10); yy=cy+rng.uniform(-.28,.28); zz=zbase+rng.uniform(.12,.18)
            add_sack(acc,(xx,yy,zz),(rng.uniform(.31,.38),rng.uniform(.23,.28),rng.uniform(.26,.34)),seed=seed*10+r*3+c,wobble=.08)
            if rng.random()<.58: add_sack(acc,(xx+rng.uniform(-.12,.12),yy+rng.uniform(-.10,.10),zz+.56),(.30,.24,.28),seed=seed*10+r*3+c+70,wobble=.08)
        xc=cx+rng.uniform(.7,1.1); add_crate(acc,(xc,cy+rng.uniform(-.35,.35),zbase+.02),(.52,.40,.40),mat=W_PALE_X,rope=rng.random()<.5)
    for k in range(3):
        xx=cx+rng.uniform(-1.3,1.3); yy=cy+.65*rng.choice((-1,1));
        if rng.random()<.5: add_jar(acc,(xx,yy,zbase),r=.16,h=.36,mat=rng.choice((CSTONE,CSEAL,CRED)),lid=True)
        else: add_basket(acc,(xx,yy,zbase+.02),r=.22,h=.24,fill=rng.choice((FD_GRAIN,FD_RICE,FD_ORANGE)))
    rope_coil(acc,(cx-cols*.45,cy-.85,zbase+.02),r=.27,loops=3,rng=rng)

def tie_boat(acc, info, local_xs, rng, side=1, bank_sign=1):
    cx,cy,_=info['center']; B=info['B']; dh=info['deck_h']; rot=info['rot_deg']; D=Matrix.Rotation(math.radians(rot),3,'Z')
    for lx in local_xs:
        sw=Vector((cx,cy,WATER_Z))+D@Vector((lx,side*B*.42,dh+.17))
        post=Vector((sw.x+rng.uniform(-1.2,1.2), bank_sign*(RIVER_HALF+.56), .90))
        acc.box((post.x,post.y,.14),(.46,.46,.20),mat=STONE_W)
        acc.cylinder((post.x,post.y,.24),(post.x,post.y,1.18),.115,.085,12,mat=W_AGE_Z)
        acc.ellipsoid((post.x,post.y,1.24),(.13,.13,.16),W_AGE_X,nu=10,nv=5)
        # continuous helical hemp wrap around the bollard (replaces stacked circular hoops)
        phase=rng.uniform(0,2*PI); wp=[]
        for j in range(16):
            t=j/15; ang=phase+2*PI*1.65*t; rad=.182+.012*math.sin(t*7.0); zz=.78+.26*t
            wp.append(Vector((post.x+rad*math.cos(ang),post.y+rad*math.sin(ang),zz)))
        acc.tube(wp,.038,mat=ROPE,sides=7,radii=None)
        acc.tube([wp[-1],wp[-1]+Vector((.16,.10,-.05)),wp[-1]+Vector((.32,.18,-.04))],.034,mat=ROPE,sides=6)
        for rope,zoff in [(.022,0.0),(.030,.12)]:
            p0=sw+Vector((0,0,.06)); p1=(sw+post)*.5+Vector((0,0,-.16-.08*zoff)); p2=post+Vector((0,0,.07+zoff*.4))
            acc.tube([p0,p1,p2],rope,mat=ROPE,sides=6)

def build_market_c():
    rng=random.Random(9302); sup=MeshAcc('STREET_SupportBarsSouth',(0,0,0),'04_Signage',smooth=False)
    quay=MeshAcc('HARBOR_QuayCargo_Gear',(0,0,0),'01_Ships',smooth=True)
    boll=MeshAcc('HARBOR_BollardsAndTieRopes',(0,0,0),'01_Ships',smooth=False)
    # one small shop west of Ten Thousand foot-shop
    build_shop('SHOP_SouthRiverWest_Cloth',-35.0,-18.0,W=5.2,D=4.4,H=3.20,facing=-1,kind='cloth',wall_mat=LIME,roof_mat=TILE_OLD,roof_style='hip',roof_overhang=.55,seed=301,open_ratio=.95)
    place_sign_board('SIGN_SHOP_SouthRiverWest_Cloth', 'cloth', 'gsign', -35.0, -18.0, -1, 4.4, 0.0, 2.40, 2.0, board_mat=W_DARK_X)
    # ---------------- TEN THOUSAND FOOT-SHOP at the south bridge foot (main historic bridgehead tavern) ----------------
    TT_CX=-20.0; TT_W=11.2; TT_D=7.0; TT_H1=3.22; TT_FRONT=-20.2; TT_CY=TT_FRONT+TT_D/2; TT_GY=TT_FRONT-.86;
    tt_ob,tt_info,tt_int,tt_met=build_tavern('SHOP_TenThousand_FootShop', TT_CX, TT_CY, W=TT_W, D=TT_D, H1=TT_H1, facing=-1, kind='wine', wall_mat=LIME, wall_mat2=OCHRE, roof_mat=TILE, seed=273, ornate=True, roof_overhang=.88, open_ratio=1.0, smoke=True, smoke_density=.50, collection='05_SouthBank')
    tt_gw,tt_anc=build_tavern_gate('SHOP_TenThousand_FootShop', TT_CX, TT_GY, W=5.4, Ht=5.9, facing=-1, collection='05_SouthBank')
    place_standing_sign('SIGN_TenThousand_Shiqian', 'shiqian', 'vsign', TT_CX-4.30, TT_GY-.24, -1, width_m=.84, z_center=1.24, vertical=True, board_mat=W_DARK_X, base_style='camel', seed=11)
    place_standing_sign('SIGN_TenThousand_Jiaodian', 'jiaodian', 'vsign', TT_CX+4.35, TT_GY-.24, -1, width_m=.84, z_center=1.24, vertical=True, board_mat=W_DARK_X, base_style='camel', seed=12)
    place_sign_board('SIGN_TenThousand_Tianzhi', 'tianzhi', 'vsign', 0.0, TT_GY+.10, -1, 0.0, TT_CX-1.485, 4.28, .36, board_mat=W_DARK_X, vertical=True)
    place_sign_board('SIGN_TenThousand_Meilu', 'meilu', 'vsign', 0.0, TT_GY+.10, -1, 0.0, TT_CX+1.485, 4.28, .36, board_mat=W_DARK_X, vertical=True)
    xw=os.path.join(SIGN_DIR,'flag_xinjiu.png'); anc=(TT_CX+1.48, TT_GY-.24, 4.82); h=.60/_aspect(xw);
    make_cloth_panel('FLAG_TenThousand_NewWine', xw, anc, .60, h, facing='S', amp=.10, speed=.85, phase=.9)
    sup.tube([Vector(anc),Vector((TT_CX+1.48,TT_GY-.08,5.02))],.020,mat=ROPE,sides=4)
    sup.tube([Vector((anc[0]-.30,anc[1]+.02,anc[2]+.02)),Vector((anc[0]+.30,anc[1]+.02,anc[2]+.02))],.022,mat=W_AGE_Z,sides=5)
    # gateway lanterns + warm points
    for i,a in enumerate(tt_anc['lanterns']):
        make_lantern('LANTERN_TenThousand_Gateway_%d'%(i+1),a,drop=.50,body_r=.21,body_h=.31,mat=EM_RED if i%2==0 else EM_AMB,tassel=True,phase=i*1.1+.2,sway_amp=1.5,light=(4.0 if i in (0,3) else None))
    for i,a in enumerate(tt_anc['lanterns_top']):
        make_lantern('LANTERN_TenThousand_Top_%d'%(i+1),a,drop=.55,body_r=.18,body_h=.28,mat=EM_AMB if i%2 else EM_RED,tassel=True,phase=i*1.25+.7,sway_amp=1.6)
    # ---------------- south river-side and inland shop rows after the bridgehead ----------------
    srk=[('tea','gsign','tea',1.8,LIME,TILE),('food','gsign','steamcake',1.8,OCHRE,TILE_OLD),('wine','gsign','wine2',1.8,LIME,TILE),('cloth','gsign','cloth',1.9,GREYPL,TILE_OLD),('generic','gsign','fruit',1.8,OCHRE,TILE),('tea','gsign','teahouse',1.8,LIME,TILE_OLD),('food','gsign','hubing',1.8,GREYPL,TILE),('generic','gsign','sundry',1.8,OCHRE,TILE_OLD),('cloth','gsign','felt',1.8,LIME,TILE)]
    srw=[5.0,5.3,5.6,5.2,5.4,5.5,5.3,5.0,5.4]; sr_gaps=[.70,.62,.78,.68,.80,.62,.72,.66,.64]
    x=13.7
    for i,W in enumerate(srw):
        kind,prefix,slug,sw,wall,roof=srk[i]; D=4.24+((i*3)%4)*.11; H=3.12+((i%5)*.06); cx=x+W/2; cy=-20.2+D/2;
        bname='SHOP_SouthRiver_%02d'%(i+1)
        build_shop(bname,cx,cy,W=W,D=D,H=H,facing=-1,kind=kind,wall_mat=wall,roof_mat=roof,roof_style='hip' if i%3!=1 else 'gable',roof_overhang=.52,seed=290+i,open_ratio=.95 if kind in ('food','tea','cloth','paper','medicine') else .88,ajar=(i%7==2),smoke=(i in (1,6)),smoke_density=.55)
        place_sign_board('SIGN_'+bname+'_Hoard',slug,prefix,cx,cy,-1,D,0.0,H-.80,sw,board_mat=W_DARK_X)
        x=cx+W/2+sr_gaps[i]
    sik=[('paper','gsign','paper',1.9,LIME,TILE),('medicine','gsign','medicine',1.8,OCHRE,TILE_OLD),('tea','gsign','teahouse',1.8,GREYPL,TILE),('cloth','gsign','cloth',1.9,LIME,TILE_OLD),('generic','gsign','fruit',1.8,OCHRE,TILE),('wine','gsign','wine2',1.8,GREYPL,TILE_OLD),('food','gsign','hubing',1.8,LIME,TILE),('generic','gsign','pottery',1.8,OCHRE,TILE_OLD),('cloth','gsign','felt',1.8,LIME,TILE)]
    siw=[5.0,5.4,5.3,5.6,5.0,5.4,5.6,5.4,5.2]; si_gaps=[.72,.65,.80,.70,.65,.78,.60,.73,.66]
    x=13.6
    for i,W in enumerate(siw):
        kind,prefix,slug,sw,wall,roof=sik[i]; D=5.20+((i*4)%4)*.14; H=3.25+((i%4)*.06); cx=x+W/2; cy=-28.0-D/2;
        bname='SHOP_SouthInland_%02d'%(i+1)
        build_shop(bname,cx,cy,W=W,D=D,H=H,facing=1,kind=kind,wall_mat=wall,roof_mat=roof,roof_style='hip' if i%3!=1 else 'gable',roof_overhang=.58,seed=310+i,open_ratio=.95 if kind in ('food','tea','paper','cloth') else .88,ajar=(i%6==1),smoke=(i in (2,6)),smoke_density=.55)
        place_sign_board('SIGN_'+bname+'_Hoard',slug,prefix,cx,cy,1,D,0.0,H-.82,sw,board_mat=W_DARK_X)
        x=cx+W/2+si_gaps[i]
    # ---------------- sundry market stalls and large parasols on the north-bank street ----------------
    stalls=[
        ('STALL_Street_Food_A',18.2,26.55,.03,1.85,1.35,2.10,'awning_ochre.png','food',51,-.15,-1,'hubing'),
        ('STALL_Street_Food_B',24.9,26.45,.03,1.75,1.30,2.08,'awning_hemp.png','food',52,-.10,-1,None),
        ('STALL_Street_RiverDrink_A',22.0,20.82,.03,1.85,1.35,2.15,'awning_striped.png','drink',53,-.10,1,None),
        ('STALL_Street_RiverFood_A',31.6,20.80,.03,1.80,1.35,2.10,'awning_madder.png','food',54,-.08,1,None),
        ('STALL_Street_Cloth_A',45.8,26.50,.03,1.80,1.30,2.10,'awning_indigo.png','cloth',55,-.05,-1,None),
        ('STALL_Inner_Snack_A',234.9,20.82,.03,1.80,1.35,2.12,'awning_ochre.png','food',61,-.10,1,'hubing'),
        ('STALL_Inner_Snack_B',245.9,20.85,.03,1.75,1.30,2.08,'awning_hemp.png','food',62,-.08,1,None),
        ('STALL_Inner_Cloth_A',268.5,20.90,.03,1.80,1.30,2.10,'awning_indigo.png','cloth',63,-.05,1,None),
    ]
    for idx,(name,sx,sy,bz,w,d,ph,awn,kind,seed,tside,facing,label) in enumerate(stalls):
        ob,aw=build_market_stall(name,sx,sy,base_z=bz,width=w,depth=d,pole_h=ph,awning_png=awn,kind=kind,seed=seed,table_side=tside)
        if label is not None:
            cy=sy+(.25 if facing==1 else -.25); z=bz+1.62;
            place_sign_board('SIGN_'+name+'_Label',label,'sign',0.0,cy,facing,0.0,sx+w*.05,z,.86,board_mat=W_DARK_X)
        if kind=='food':
            make_smoke_column('STEAM_'+name,(sx+w*.10+tside-.08,sy-d*.12,bz+1.32),size=(.68,.68,1.7),density=.50,speed=.62,phase=(seed*.31)%6.28,color=(.84,.80,.74))
        # fluttering ribbon tied at the canopy corner
        rx=sx+(0.58 if sx>=0 else -0.58); ry=sy+d*.42; rz=bz+ph-.10;
        make_streamer(name+'_Ribbon',(rx,ry,rz),length=.74,width=.13,mat=CL_VERM if idx%3==0 else (CL_OCHRE if idx%3==1 else CL_INDIGO),facing='S',amp=.10,speed=1.45,phase=(seed*.43)%6.28)
    # ---------------- large parasol (summer-drink) stalls ----------------
    umbs=[
        ('UMB_Street_Yinzi_A',37.4,20.78,.03,1.08,2.12,CL_HEMP,'drink',71,'yinzi',37.45,21.55,.98,.90,1),
        ('UMB_Street_Food_B',71.2,26.55,.03,1.05,2.10,CL_OCHRE,'food',72,None,None,None,None,None,None),
        ('UMB_South_Yinzi_OppositeTenThousand',-20.4,-29.25,.05,1.12,2.22,CL_OCHRE,'drink',73,'yinzi',-20.9,-28.70,.98,1.00,1),
        ('UMB_Inner_XiangYinzi',221.8,20.80,.05,1.08,2.12,CL_OCHRE,'drink',74,'xiangyinzi',221.8,21.55,1.00,1.05,1),
        ('UMB_Inner_River_Drink',247.8,20.82,.05,1.05,2.15,CL_HEMP,'drink',75,None,None,None,None,None,None),
        ('UMB_Inner_City_Food',229.9,26.48,.03,1.05,2.12,CL_HEMP,'food',76,None,None,None,None,None,None),
    ]
    for (name,ux,uy,bz,rad,ph,mat,kind,seed,slug,sgnx,sgny,sgz,sgw,sface) in umbs:
        make_umbrella(name,ux,uy,base_z=bz,radius=rad,pole_h=ph,mat=mat,kind=kind,seed=seed)
        if slug is not None:
            place_standing_sign('SIGN_'+name+'_Label',slug,'sign',sgnx,sgny,sface,width_m=sgw,z_center=sgz,vertical=False,board_mat=W_DARK_X,base_style='square',seed=seed)
        if kind=='food':
            make_smoke_column('STEAM_'+name,(ux+.50,uy-.10,bz+ph-.45),size=(.65,.65,1.5),density=.45,speed=.55,phase=(seed*.27)%6.28,color=(.84,.80,.74))
    # ---------------- Rainbow Bridge, its woven timber arch, plank deck and bridge-market stalls ----------------
    bridge=build_bridge()
    bstalls=[
        ('STALL_Bridge_Food_A',-3.05,-11.5,'food','awning_ochre.png','hubing',81),
        ('STALL_Bridge_Drink_B',3.05,-12.0,'drink','awning_striped.png','yinzi',82),
        ('STALL_Bridge_Produce_C',-3.05,-7.0,'produce','awning_hemp.png','guozi',83),
        ('STALL_Bridge_Food_D',3.05,-8.0,'food','awning_madder.png','hubing',84),
        ('STALL_Bridge_Food_E',-3.05,-2.5,'food','awning_vermilion.png',None,85),
        ('STALL_Bridge_Drink_F',3.05,-3.5,'drink','awning_hemp.png',None,86),
        ('STALL_Bridge_Produce_G',-3.05,2.0,'produce','awning_ochre.png','guozi',87),
        ('STALL_Bridge_Cloth_H',3.05,1.0,'cloth','awning_indigo.png',None,88),
        ('STALL_Bridge_Food_I',-3.05,6.8,'food','awning_hemp.png','hubing',89),
        ('STALL_Bridge_Food_J',3.05,5.5,'food','awning_madder.png',None,90),
        ('STALL_Bridge_Drink_K',-3.05,11.0,'drink','awning_striped.png','yinzi',91),
        ('STALL_Bridge_Produce_L',3.05,9.8,'produce','awning_ochre.png','guozi',92),
        ('STALL_Bridge_Food_M',3.05,13.2,'food','awning_hemp.png',None,93),
    ]
    for idx,(name,sx,yy,kind,awn,label,seed) in enumerate(bstalls):
        bz=deck_z(yy)
        ob,aw=build_market_stall(name,sx,yy,base_z=bz,width=1.20,depth=1.30,pole_h=1.95,awning_png=awn,kind=kind,seed=seed,table_side=-.05,collection='02_Hongqiao')
        if label is not None:
            place_sign_board('SIGN_'+name+'_Label',label,'sign',0.0,yy-.30,-1,0.0,sx,bz+1.70,.80,board_mat=W_DARK_X)
        if kind=='food':
            make_smoke_column('STEAM_'+name,(sx+.06,yy-.18,bz+1.29),size=(.55,.55,1.55),density=.48,speed=.60,phase=(seed*.29)%6.28,color=(.84,.80,.73))
        rx=sx+(.55 if sx>0 else -.55); ry=yy+.50; rz=bz+1.78;
        make_streamer(name+'_Ribbon',(rx,ry,rz),length=.66,width=.12,mat=CL_VERM if idx%3==0 else (CL_OCHRE if idx%3==1 else CL_INDIGO),facing='S',amp=.10,speed=1.5,phase=(seed*.41)%6.28)
    # ---------------- cargo fleet, sampans and distant shipping ----------------
    ship_specs=[
        dict(name='SHIP_Cargo_NorthWest_01',x=-36.0,y=7.55,rot=0.0,L=21.0,B=4.9,profile='grain',mast='up',mast_len=10.6,cabin=True,cabin_len=5.2,cabin_wid=3.3,cabin_h=1.72,quay_side=1,seed=11,hero=True,smoke=True,gp=True,gpx=-5.35,ties=True),
        dict(name='SHIP_Cargo_BridgeApproach_02',x=-7.3,y=7.15,rot=0.0,L=17.5,B=4.5,profile='mixed',mast='lowered',mast_len=7.4,tilt_deg=76.0,cabin=True,cabin_len=4.4,cabin_wid=3.0,cabin_h=1.55,quay_side=1,seed=12,hero=False,smoke=False,gp=False,gpx=0.0,ties=False),
        dict(name='SHIP_Cargo_NorthEast_03',x=27.0,y=7.55,rot=0.0,L=19.0,B=4.7,profile='cloth',mast='up',mast_len=9.9,cabin=True,cabin_len=4.6,cabin_wid=3.1,cabin_h=1.62,quay_side=1,seed=13,hero=False,smoke=False,gp=True,gpx=-5.1,ties=True),
        dict(name='SHIP_Cargo_NorthWharf_04',x=55.0,y=7.55,rot=0.0,L=18.0,B=4.6,profile='grain',mast='up',mast_len=9.2,cabin=True,cabin_len=4.4,cabin_wid=3.0,cabin_h=1.60,quay_side=1,seed=14,hero=True,smoke=True,gp=True,gpx=-5.0,ties=True),
        dict(name='SHIP_Cargo_SouthFlagship_05',x=-33.0,y=-7.45,rot=0.0,L=22.0,B=4.9,profile='mixed',mast='up',mast_len=10.5,cabin=True,cabin_len=5.2,cabin_wid=3.3,cabin_h=1.72,quay_side=-1,seed=21,hero=True,smoke=True,gp=True,gpx=-5.35,ties=True),
        dict(name='SHIP_Cargo_SouthEast_06',x=15.0,y=-7.55,rot=0.0,L=20.0,B=4.8,profile='timber',mast='up',mast_len=9.6,cabin=True,cabin_len=4.6,cabin_wid=3.2,cabin_h=1.62,quay_side=-1,seed=22,hero=False,smoke=False,gp=True,gpx=-5.2,ties=True),
        dict(name='SHIP_Cargo_SouthWharf_07',x=38.0,y=-7.55,rot=0.0,L=19.0,B=4.7,profile='ceramic',mast='up',mast_len=9.3,cabin=True,cabin_len=4.5,cabin_wid=3.1,cabin_h=1.60,quay_side=-1,seed=23,hero=False,smoke=False,gp=True,gpx=-5.0,ties=True),
        dict(name='SHIP_Sampan_SouthDock',x=-57.0,y=-7.7,rot=0.0,L=7.0,B=2.5,profile='mixed',mast='none',mast_len=0.0,cabin=False,cabin_len=0.0,cabin_wid=0.0,cabin_h=0.0,quay_side=-1,seed=31,hero=False,smoke=False,gp=False,gpx=0.0,ties=True),
        dict(name='SHIP_Sampan_NorthDock',x=-88.0,y=8.0,rot=0.0,L=5.8,B=2.1,profile='mixed',mast='none',mast_len=0.0,cabin=False,cabin_len=0.0,cabin_wid=0.0,cabin_h=0.0,quay_side=1,seed=32,hero=False,smoke=False,gp=False,gpx=0.0,ties=True),
        dict(name='SHIP_Sampan_SouthEast',x=51.0,y=-8.3,rot=0.0,L=5.5,B=2.1,profile='cloth',mast='none',mast_len=0.0,cabin=False,cabin_len=0.0,cabin_wid=0.0,cabin_h=0.0,quay_side=-1,seed=33,hero=False,smoke=False,gp=False,gpx=0.0,ties=True),
        dict(name='SHIP_Cargo_East_08',x=120.0,y=6.6,rot=0.0,L=18.0,B=4.4,profile='grain',mast='up',mast_len=8.6,cabin=True,cabin_len=4.4,cabin_wid=2.9,cabin_h=1.58,quay_side=1,seed=41,hero=False,smoke=False,gp=False,gpx=0.0,ties=True),
        dict(name='SHIP_Cargo_East_09',x=158.0,y=-6.4,rot=180.0,L=17.0,B=4.3,profile='cloth',mast='up',mast_len=8.3,cabin=True,cabin_len=4.2,cabin_wid=2.8,cabin_h=1.50,quay_side=1,seed=42,hero=False,smoke=False,gp=False,gpx=0.0,ties=True),
    ]
    infos={}
    for sp in ship_specs:
        info=build_ship(sp['name'],sp['x'],sp['y'],rot_deg=sp['rot'],L=sp['L'],B=sp['B'],profile=sp['profile'],mast=sp['mast'],mast_len=sp['mast_len'],tilt_deg=sp.get('tilt_deg',0.0),cabin=sp['cabin'],cabin_len=sp['cabin_len'],cabin_wid=sp['cabin_wid'],cabin_h=sp['cabin_h'],quay_side=sp['quay_side'],seed=sp['seed'],hero=sp['hero'],smoke=sp['smoke'],collection='01_Ships')
        infos[sp['name']]=info
        bank_sign=1 if sp['y']>0 else -1
        if sp['gp']:
            gp=add_gangplank('GANGPLANK_'+sp['name'],info['center'],sp['rot'],info['B'],info['deck_h'],sp['gpx'],side=info['quay_side'],bank_y=bank_sign*14.85,gang_z=.09,collection='01_Ships')
        if sp['ties']:
            tie_boat(boll,info,[sp['L']*.24,sp['L']*.46],rng,side=info['quay_side'],bank_sign=bank_sign)
    boll.build(bevel=.009,bevel_segments=1,bevel_angle=50.0)
    # quay cargo: partly unloaded piles, crates and baskets at both wharves
    quay_piles=[(-42.5,14.6,901),(-29.1,14.5,902),(25.3,14.8,903),(53.7,15.2,904),(-40.5,-15.35,905),(-29.2,-15.25,906),(13.2,-15.2,907),(36.3,-15.3,908)]
    for k,(qx,qy,sd) in enumerate(quay_piles): add_quay_pile(quay,qx,qy,2,3,sd,zbase=.09+.02*(k%2))
    quay.build(bevel=.011,bevel_segments=1,bevel_angle=50.0)
    sup.build(bevel=.008,bevel_segments=1,bevel_angle=50.0)
    return {'bridge':bridge,'ships':infos}
