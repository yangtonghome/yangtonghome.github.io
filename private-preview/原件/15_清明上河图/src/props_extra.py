# props_extra.py -- standing signboards, parasol drink stalls, awning stalls, paper-horse tower, carts and wheelbarrows
from common import *
from props import *
from architecture_a import _quad_up
import math, random
from mathutils import Vector, Matrix

def _img_aspect(path):
    im=bpy.data.images.load(path, check_existing=True); return im.size[0]/max(1,im.size[1])

def place_standing_sign(name, slug, prefix, x, y, facing, width_m=0.9, z_center=1.3, vertical=False, board_mat=W_DARK_X, base_style='camel', seed=0, tilt=0.0, collection='04_Signage'):
    path=os.path.join(SIGN_DIR,f'{prefix}_{slug}.png')
    if not os.path.isfile(path): return None
    h=width_m/_img_aspect(path); bottom=z_center-h/2;
    acc=MeshAcc(name+'_StandingBoard',(x,y,0),collection,smooth=False)
    acc.box((0,0,z_center),(width_m+.16,.10,h+.16),mat=board_mat)
    for sx in (-1,1):
        for sz in (-1,1): acc.ellipsoid((sx*(width_m/2+.095),0,sz*(h/2+.085)),(.032,.024,.032),BRONZE,nu=8,nv=4,seed=1)
    # carved base: curved 'camel' legs, square pedestal, or trapezoid shoulder supports
    btm=max(.10,bottom-.05);
    if base_style=='square':
        acc.box((0,0,btm/2),(width_m*.62,.40,btm),mat=W_DARK_Z)
        acc.box((0,0,btm+.01),(width_m*.72,.46,.08),mat=W_RED_X)
    elif base_style=='trapezoid':
        acc.box((0,0,btm/2),(width_m*.55,.42,btm),mat=W_AGE_Z)
        for sx in (-1,1):
            acc.tube([Vector((sx*width_m*.30,0,btm+.03)),Vector((sx*width_m*.42,0,btm*.55)),Vector((sx*width_m*.52,0,.03))],.055,mat=W_AGE_Z,sides=6,radii=[.08,.07,.10])
        acc.box((0,0,btm+.03),(width_m*.72,.42,.07),mat=W_RED_X)
    else:
        for sx in (-1,1):
            # carved outward-bowed legs (瓜墩式 base variation)
            acc.tube([Vector((sx*width_m*.22,0,btm-.05)),Vector((sx*width_m*.34,0,btm*.5)),Vector((sx*width_m*.43,0,.04))],.065,mat=W_RED_Z if seed%2 else W_DARK_Z,sides=7,radii=[.09,.07,.12])
            acc.ellipsoid((sx*width_m*.43,0,.06),(.12,.10,.09),W_AGE_X,nu=10,nv=5)
            acc.torus((sx*width_m*.32,0,btm*.45),.10,.025,axis='X',mat=BRONZE,major_seg=12,minor_seg=4)
        acc.box((0,0,btm-.02),(width_m*.58,.28,.08),mat=W_RED_X)
        acc.tube([Vector((-width_m*.38,0,.22)),Vector((0,0,.16)),Vector((width_m*.38,0,.22))],.035,mat=ROPE,sides=5)
    # hanging rope/chain tie from board shoulders, iron caps
    acc.cylinder((0,0,z_center+h/2+.15),(0,0,z_center+h/2+.05),(.11),(.09),10,mat=W_AGE_X) if base_style=='trapezoid' else None
    ob=acc.build(bevel=.011,bevel_segments=1,bevel_angle=50.0)
    plane=make_uv_plane(name+'_Face',path,(x,y+facing*0.085,z_center),width_m,facing='S' if facing==-1 else 'N',collection=collection,mat_name='SIGNSTAND_'+slug+('_v' if vertical else ''),rot_extra=(tilt,0,0))
    return ob, plane

def make_umbrella(name, x, y, base_z=0.0, radius=1.25, pole_h=2.20, mat=CL_HEMP, table=True, kind='drink', seed=1, collection='06_Props', awning_texture=None):
    acc=MeshAcc(name,(x,y,base_z),collection,smooth=True); rng=random.Random(seed+33); r=radius; H=pole_h;
    # central pole, base stones, top finial
    acc.box((0,0,.12),(.52,.52,.24),mat=STONE_W)
    acc.cylinder((0,0,.16),(0,0,H-.05),.075,.060,12,mat=W_AGE_Z if seed%2 else W_RED_Z)
    acc.torus((0,0,.34),.15,.035,axis='Z',mat=BRONZE,major_seg=14,minor_seg=4)
    acc.ellipsoid((0,0,H+.06),(.11,.11,.17),W_AGE_X,nu=12,nv=6)
    # ribbed parasol canopy: domed spun cloth with scalloped hem and radial bamboo ribs
    nsec=28
    rho=[0.0,.14,.30,.48,.68,.85,1.02]; rings=[];
    for rr in rho:
        ring=[]
        f=rr/r; zc=H-.34*(rr**1.35)-.04*math.sin(rr*5.5);
        for j in range(nsec):
            th=2*PI*j/nsec; edge=(1.0+.035*math.cos(4*th))*rr;
            ring.append((edge*r*math.cos(th), edge*r*math.sin(th), zc+.008*math.sin(4*th)))
        rings.append(ring)
    for i,rr in enumerate(rings): acc.verts.extend(rr)
    mi=acc._m(mat); base=len(acc.verts)-len(rings)*nsec
    for i in range(len(rings)-1):
        for j in range(nsec):
            j2=(j+1)%nsec; a=base+i*nsec+j; b=base+i*nsec+j2; c=base+(i+1)*nsec+j2; d=base+(i+1)*nsec+j;
            # outward/up quads for canopy
            pts=[acc.verts[a],acc.verts[b],acc.verts[c],acc.verts[d]];
            _quad_up(acc,pts,mat,True)
    # subtle dark rim binding (rope/hem band)
    for j in range(nsec):
        th=2*PI*j/nsec; edge=(1.0+.035*math.cos(4*th)); p=Vector((edge*r*math.cos(th),edge*r*math.sin(th),H-.34*(1.02**1.35)));
        if j%4==0: acc.ellipsoid((p.x,p.y,p.z+.04),(.05,.05,.04),ROPE,nu=8,nv=4)
    # radial bamboo ribs underneath
    for j in range(12):
        th=2*PI*j/12; end=Vector((r*math.cos(th),r*math.sin(th),H-.30)); start=Vector((0,0,H-.10));
        acc.tube([start,(start+end)*.5+Vector((0,0,-.06)),end],.028,mat=W_BAMB,sides=6)
        acc.ellipsoid((end.x,end.y,end.z-.02),(.04,.04,.07),W_BAMB,nu=8,nv=4)
    # hanging little ropes/cloth ties at hem corners
    for j in (2,8,15,22):
        th=2*PI*j/nsec; p=(r*.95*math.cos(th),r*.95*math.sin(th),H-.34)
        for k in range(2): acc.tube([Vector((p[0],p[1],p[2])),Vector((p[0]+.03,p[1]+.02,p[2]-.22+k*.04))],.012,mat=ROPE,sides=4)
    # stall table & stools beneath umbrella, kettle/jars/cups
    if table:
        tcx=.62; add_table(acc,tcx,.05,.06,1.45,.66,.78,mat=W_AGE_X,apron=True);
        add_stool(acc,-.45,.15,.06,height=.42,mat=W_DARK_X); add_bench(acc,.65,-.60,.06,length=1.15,width=.30,height=.44,mat=W_AGE_X)
        add_iron_pot(acc,(tcx-.28,.05,.91),radius=.23,height=.20,mat=BRONZE,lid=True)
        for k in range(5): add_bowl(acc,(tcx-.05+k*.25,.05+(k%2)*.10,.86),r=.10,mat=rng.choice((CWHT,CELADON,CSTONE)),soup=FD_SOUP if k%2==0 else None)
        add_basket(acc,(tcx+.45,-.25,.07),r=.18,h=.22,fill=FD_ORANGE if kind=='drink' else FD_GRAIN)
        add_jar(acc,(tcx-.65,.12,.07),r=.15,h=.30,mat=CSTONE,lid=True)
        acc.box((tcx+.25,.25,.88),(.34,.26,.05),mat=CL_WHT)
        acc.tube([Vector((tcx-.05,.12,.90)),Vector((tcx+.12,.12,.95)),Vector((tcx+.24,.12,.93))],.012,mat=W_PALE_X,sides=5)
    ob=acc.build(bevel=.012,bevel_segments=2,bevel_angle=45.0)
    return ob, {'table_local':(.62,.05,.86),'pole':(x,y,base_z+H)}

def build_market_stall(name, x, y, base_z=0.0, width=2.0, depth=1.5, pole_h=2.12, awning_png='awning_hemp.png', kind='food', seed=1, collection='06_Props', banner_slug=None, sign_slug=None, sign_prefix='sign', facing_rot=0.0, table_side=0.0, extra_texture=None):
    acc=MeshAcc(name,(x,y,base_z),collection,smooth=True); rng=random.Random(seed+88);
    # four timber/bamboo poles at canopy corners, crossbars and lashings
    corners=[(-width/2,-depth/2),(width/2,-depth/2),(-width/2,depth/2),(width/2,depth/2)]
    for i,(cx,cy) in enumerate(corners):
        acc.cylinder((cx,cy,.05),(cx,cy,pole_h-.04),.065,.050,10,mat=W_BAMB if i%2 else W_PALE_Z)
        acc.box((cx,cy,.08),(.28,.28,.14),mat=STONE_W if i%2==0 else W_DECK)
        acc.torus((cx,cy,pole_h*.55),.075,.022,axis='Z',mat=ROPE,major_seg=10,minor_seg=4)
        acc.ellipsoid((cx,cy,pole_h-.03),(.08,.08,.10),W_AGE_X,nu=8,nv=4)
    for sy in (-depth/2,depth/2):
        acc.tube([Vector((-width/2-.12,sy,pole_h-.10)),Vector((width/2+.12,sy,pole_h-.10))],.050,mat=W_AGE_Z,sides=7)
    for sx in (-width/2-.12,width/2+.12):
        acc.tube([Vector((sx,-depth/2,pole_h*.68)),Vector((sx,depth/2,pole_h*.68))],.045,mat=W_BAMB,sides=7)
    for i in range(4):
        a=Vector((corners[i][0],corners[i][1],pole_h-.08)); b=Vector((corners[(i+1)%4][0],corners[(i+1)%4][1],pole_h-.75)); acc.tube([a,(a+b)*.5,b],.020,mat=ROPE,sides=4)
    # stall table, stools/bench, goods and cookware under the awning
    tc_x=width*.10+table_side; tc_y=-depth*.12; tlen=min(width*.62,1.45); tw=.62; th=.76;
    add_table(acc,tc_x,tc_y,.05,tlen,tw,th,mat=W_AGE_X if seed%2 else W_DARK_X)
    add_stool(acc,-width*.30,-depth*.28,.05,.42,mat=W_DARK_X); add_stool(acc,width*.28,-depth*.30,.05,.40,mat=W_AGE_X) if width>1.7 else None
    top=.05+th+.02;
    if kind=='food':
        add_clay_stove(acc,tc_x-tlen*.28,-depth*.30,.05,w=.50,d=.40,h=.38)
        ztop=add_bamboo_steamer(acc,(tc_x-tlen*.20,tc_y-.18,.05+.38+.07),radius=.27,levels=3)  # sits on clay stove hearth lip (top .50), not floating
        for k in range(5): add_bowl(acc,(tc_x-.15+k*.22,tc_y+.05,top+.01),r=.10,mat=rng.choice((CWHT,CELADON,CSTONE)),soup=FD_SOUP if k%2==0 else FD_PASTE)
        add_basket(acc,(tc_x+tlen*.36,tc_y-.12,.06),r=.20,h=.22,fill=FD_BREAD)
        add_basket(acc,(tc_x-tlen*.42,tc_y-.12,.06),r=.17,h=.20,fill=FD_GRAIN)
        for k in range(3): acc.box((tc_x+tlen*.15+k*.26,tc_y+.10,top+.06),(.22,.28,.07),mat=FD_BREAD)
        add_jar(acc,(tc_x+tlen*.38,tc_y+.20,.05),r=.15,h=.30,mat=CSTONE,lid=True)
    elif kind=='drink':
        add_iron_pot(acc,(tc_x-.28,tc_y,.05+.81),radius=.24,height=.20,mat=BRONZE,lid=True)
        for k in range(6): add_bowl(acc,(tc_x-.1+k*.24,tc_y+.05,top+.01),r=.10,mat=rng.choice((CWHT,CELADON,CSTONE)),soup=FD_SOUP if k%2==0 else None)
        for k in range(3): add_jar(acc,(tc_x+tlen*.35-k*.18,tc_y+.22,.06),r=.14,h=.30,mat=rng.choice((CSTONE,CELADON,CWHT)),lid=True)
        add_basket(acc,(tc_x+tlen*.45,tc_y-.18,.06),r=.16,h=.20,fill=FD_ORANGE)
    elif kind=='produce':
        for k in range(4): add_basket(acc,(tc_x-.45+k*.28,tc_y,.07),r=.22,h=.22,fill=[FD_ORANGE,FD_GREEN,FD_GRAIN,FD_RICE][k%4])
        add_jar(acc,(tc_x+tlen*.40,tc_y+.12,.05),r=.16,h=.34,mat=CSTONE,lid=True)
    elif kind=='cloth':
        for k in range(4): add_bundle_roll(acc,(tc_x-.40+k*.26,tc_y,top+.11),length=.55,radius=.11,axis='Y',mat=rng.choice((CL_INDIGO,CL_RED,CL_OCHRE,CL_FADED,CL_WHT)))
    else:
        for k in range(4): add_bowl(acc,(tc_x-.15+k*.23,tc_y,top+.01),r=rng.uniform(.09,.13),mat=rng.choice((CWHT,CELADON,CSTONE)),soup=FD_SOUP if k%2 else None)
        add_crate(acc,(tc_x+tlen*.36,tc_y+.10,.06),(.42,.32,.30),mat=W_PALE_X); add_basket(acc,(tc_x-tlen*.40,tc_y+.10,.06),r=.17,h=.20,fill=FD_GRAIN)
    # hanging cloth wares / bundles on pole (keeps stall looking inhabited)
    if banner_slug:
        pass
    awning=make_awning(name+'_Awning',awning_png,(x,y,base_z+pole_h-.05),width,depth,sag=.20,amp=.045,speed=.55,phase=(seed*.52)%6.28,collection=collection,facing_rot_deg=facing_rot)
    return acc.build(bevel=.010,bevel_segments=2,bevel_angle=45.0), awning

def build_paper_tower(name, x, y, base_z=0.09, H=2.15, seed=1, collection='06_Props'):
    # Wang Jiama paper yard: trestle display table piled with folded PRINTED paper stock, drying rack of hanging printed sheets, ink block and tied bundles.
    # No candy pagoda; the evidence of life is torn paper edges, woodblock ink, twine and uneven hand-stacked stock.
    acc=MeshAcc(name,(x,y,base_z),collection,smooth=True); rng=random.Random(seed+61); top=.74
    # trestle table with three mismatched worn planks, apron and four braced legs
    for k in range(3):
        acc.box((rng.uniform(-.02,.02),(k-1)*.27,top),(2.40,.25,.052),rot=(0,0,rng.uniform(-.6,.6)),mat=W_DECK if k!=1 else W_AGE_X)
    for sx in (-1,1):
        for sy in (-.33,.33):
            acc.box((sx*1.12, sy, .37),(.11,.10,.68),mat=W_AGE_X,rot=(0,0,rng.uniform(-1.2,1.2)))
            acc.box((sx*1.12, sy, .04),(.18,.16,.08),mat=STONE_W)
        acc.box((sx*1.08, .0, .27),(.07,.72,.07),mat=W_AGE_X)
    acc.box((0,.40,.70),(2.30,.06,.10),mat=W_AGE_X); acc.box((0,-.39,.69),(2.30,.06,.11),mat=W_AGE_X)
    # uneven hand-stacked folded-paper stock bundles on the tabletop (cream/ochre/grey parchment papers, not pastel fabric)
    plist=[(-1.00,-.12,.15),(-.55,.12,.22),(-.10,-.13,.28),(.35,.10,.19),(.82,-.12,.24),(1.03,.14,.13)]
    stocks=['PAP_StockCream','PAP_StockOchre','PAP_StockGrey']
    for k,(px,py,hh) in enumerate(plist):
        sm=stocks[(k+seed)%3];
        for j in range(4):
            w=rng.uniform(.34,.48); dpth=rng.uniform(.29,.38); th=.009+rng.uniform(0,.007)
            acc.box((px+rng.uniform(-.035,.035),py+rng.uniform(-.035,.035),top+.035+j*(hh/4)+th/2),(w,dpth,th),rot=(rng.uniform(-2.5,2.5),0,rng.uniform(-5,5)),mat=sm)
        # top printed sheet laid askew on the pile; a second sheet fanned/projecting over the table edge
        add_print_card(acc,(px+rng.uniform(-.05,.05),py+rng.uniform(-.08,.10)+.055,top+hh*.56+.020),rng.uniform(.30,.42),rng.uniform(.24,.33),plane='Z',tile=k*3,rot=(rng.uniform(-5,5),rng.uniform(-4,4),rng.uniform(-22,22)))
        if k%2==0:
            add_print_card(acc,(px+rng.uniform(-.08,.08),py+.18,top+hh*.72+.026),rng.uniform(.24,.34),rng.uniform(.20,.27),plane='Z',tile=k*3+1,rot=(rng.uniform(-7,-2),rng.uniform(-6,6),rng.uniform(-34,30)))
    for k in (0,3):
        px,py,hh=plist[k]; acc.tube([Vector((px-.26,py,top+hh*.60)),Vector((px+-.02,py,top+hh*.56)),Vector((px+.26,py,top+hh*.52))],.018,mat=ROPE,sides=6)
    # bamboo drying rack: two pairs of hand-cut poles with irregular top, cords and hanging printed sheets (frayed, slightly twisted)
    for sx in (-1.16,1.16):
        for yy in (-.10,.06):
            acc.tube([Vector((sx,yy,top+.02)),Vector((sx+rng.uniform(-.04,.04),yy+rng.uniform(-.05,.05),2.35))],.055,mat=W_BAMB,sides=10,radii=[.075,.055,.048])
        acc.ellipsoid((sx,-.08,.06),(.11,.10,.12),STONE_W,nu=10,nv=5,seed=k+2)
    acc.tube([Vector((-1.18,-.08,2.17)),Vector((0,-.08,2.13)),Vector((1.18,-.08,2.17))],.042,mat=W_BAMB,sides=8)
    acc.tube([Vector((0,-.08,2.16)),Vector((.20,-.08,2.20))],.015,mat=ROPE,sides=5)
    acc.tube([Vector((-1.16,-.08,1.84)),Vector((0,-.08,1.96)),Vector((1.16,-.08,1.86))],.028,mat=ROPE,sides=6)
    for k in range(10):
        xx=-1.08+k*.232+rng.uniform(-.045,.045); w=rng.uniform(.25,.38); h=rng.uniform(.45,.71); yy=-.08+rng.uniform(-.04,.04); ztop=1.91+rng.uniform(-.07,.06); zc=ztop-h/2-.10
        tile=(k*2+seed)%16
        add_print_card(acc,(xx,yy,zc),w,h,plane='Y',tile=tile,rot=(rng.uniform(-6,6),rng.uniform(-22,22),rng.uniform(-5,5)))
        acc.tube([Vector((xx,yy,ztop+.12)),Vector((xx+rng.uniform(-.02,.02),yy,ztop-.03)),Vector((xx,yy,zc+h*.5-.02))],.010,mat=ROPE,sides=4)
        if k%3==1:
            add_print_card(acc,(xx+rng.uniform(-.18,.18),yy+rng.uniform(-.12,.05),zc+rng.uniform(-.14,.12)),w*rng.uniform(.85,1.05),h*rng.uniform(.9,1.15),plane='Y',tile=(tile+5)%16,rot=(rng.uniform(-8,8),rng.uniform(-25,25),rng.uniform(-8,8)))
    # floor stock: tied folded bundles resting beside table legs, with hemp cord; printed sheet laid on top
    for k,(px,py) in enumerate([(-1.46,-.20),(1.46,-.29)]):
        for j in range(5):
            acc.box((px+rng.uniform(-.025,.025),py+rng.uniform(-.04,.04),.08+j*.034),(.46,.36,.030),rot=(rng.uniform(-3,3),0,rng.uniform(-8,8)),mat=stocks[(j+k)%3])
        add_print_card(acc,(px,py,.08+4*.034+.20),.36,.28,plane='Z',tile=k*5+3,rot=(rng.uniform(-6,6),rng.uniform(-4,4),rng.uniform(-24,24)))
        for zz in(.11,.21): acc.tube([Vector((px-rng.uniform(.24,.34),py,zz)),Vector((px+rng.uniform(.24,.34),py+rng.uniform(-.05,.05),zz))],.017,mat=ROPE,sides=5)
    # carved woodblock stamp + ink dish at the table end, cloth rag beside it
    acc.box((.88,-.29,top+.07),(.22,.16,.12),mat=BRICK)
    acc.cyl((.90,-.28,top+.125),(.90,-.28,top+.165),.045,.042,10,mat=W_DARK_X) if False else acc.box((.90,-.28,top+.14),(.10,.08,.06),mat=W_DARK_X)
    acc.ellipsoid((.56,-.32,top+.05),(.09,.08,.04),CRED,nu=12,nv=5,seed=5,wobble=.03)
    acc.box((.12,-.30,top+.05),(.35,.24,.02),rot=(0,0,6),mat=CL_GREY)
    return acc.build(bevel=.010,bevel_segments=2,bevel_angle=45.0)

def build_wheelbarrow(name, x, y, rot_deg=0.0, load='cloth', seed=1, collection='06_Props'):
    acc=MeshAcc(name,(x,y,0),collection,smooth=True); rng=random.Random(seed+37);
    # one large spoked wooden wheel in local YZ plane (axis X), hub + rim + iron tyre bands
    wc=(0,0,.57); r=.47;
    acc.torus(wc,r,.055,axis='X',mat=W_BOAT,major_seg=28,minor_seg=6)
    acc.torus(wc,r-.08,.018,axis='X',mat=IRON,major_seg=28,minor_seg=4)
    acc.ellipsoid((0,0,.57),(.11,.11,.11),W_AGE_X,nu=12,nv=6)
    for k in range(14):
        th=2*PI*k/14; p=Vector((0,r*.96*math.cos(th),.57+r*.96*math.sin(th))); acc.tube([Vector((0,0,.57)),Vector((0,.05*r*math.cos(th),.57+.05*r*math.sin(th))),p],.028,mat=W_BOAT,sides=5,radii=[.05,.045,.025])
    acc.cylinder((-0.25,0,.57),(0.25,0,.57),.06,.06,10,mat=IRON)
    # wooden frame bed above wheel, rear support legs, hand shafts toward front
    acc.box((.05,0,.88),(1.22,.72,.10),mat=W_DECK)
    acc.box((.05,0,.77),(1.10,.62,.07),mat=W_AGE_X)
    for sx in (-1,1):
        acc.box((0,sx*.35,.60),(1.25,.12,.10),mat=W_AGE_Z);
        acc.tube([Vector((-1.62,sx*.32,.62)),Vector((-.15,sx*.32,.75))],.055,mat=W_AGE_X,sides=6)
        acc.tube([Vector((-1.80,sx*.38,.66)),Vector((-.30,sx*.38,.80))],.045,mat=W_AGE_X,sides=6)
        acc.box((.72,sx*.32,.78),(.25,.12,.20),mat=W_AGE_X)
    acc.tube([Vector((-1.55,-.16,.44)),Vector((-.25,-.16,.60))],.028,mat=ROPE,sides=4)
    acc.tube([Vector((-.30,0,.22)),Vector((-.30,0,.75))],.045,mat=W_AGE_Z,sides=6)
    # cargo load on bed
    if load=='cloth':
        for k in range(3): add_bundle_roll(acc,(-.20+k*.28,0,.98),length=.60,radius=.13,axis='Y',mat=rng.choice((CL_INDIGO,CL_RED,CL_OCHRE,CL_INDIGO)))
        add_bundle_roll(acc,(.32,0,1.08),length=.55,radius=.13,axis='X',mat=CL_RED)
        acc.tube([Vector((-.55,-.32,1.01)),Vector((.62,0,1.13)),Vector((.68,.35,1.02))],.025,mat=ROPE,sides=5)
    elif load=='sacks':
        add_sack(acc,(-.25,0,1.12),(.28,.22,.28),seed=seed+1); add_sack(acc,(.24,.04,1.12),(.26,.22,.25),seed=seed+2); add_sack(acc,(0,-.16,1.32),(.24,.20,.22),seed=seed+3)
    else:
        add_crate(acc,(-.15,0,1.00),(.55,.46,.35),mat=W_PALE_X,rope=True); add_basket(acc,(.38,0,1.02),r=.20,h=.22,fill=FD_GRAIN)
    return acc.build(bevel=.010,bevel_segments=2,bevel_angle=45.0)

def build_wagon(name, x, y, rot_deg=0.0, canopy=True, load='barrels', seed=1, collection='06_Props'):
    acc=MeshAcc(name,(x,y,0),collection,smooth=True); rng=random.Random(seed+53);
    # heavy two-wheeled Northern Song cart: wide bed, two spoked wheels, forward shafts, optional reed canopy
    bed=(0,0,.92);
    acc.box((0,0,.92),(2.35,1.35,.13),mat=W_DECK); acc.box((0,0,.82),(2.15,1.25,.08),mat=W_AGE_X)
    for sy in (-1,1):
        wc=(-.42,sy*1.05,.58); r=.52;
        acc.torus(wc,r,.075,axis='Y',mat=W_BOAT,major_seg=26,minor_seg=7); acc.torus(wc,r-.11,.022,axis='Y',mat=IRON,major_seg=26,minor_seg=4);
        acc.ellipsoid((wc[0],wc[1],wc[2]),(.13,.13,.13),W_AGE_X,nu=12,nv=6);
        for k in range(12):
            th=2*PI*k/12; p=Vector((wc[0]+r*.93*math.cos(th),wc[1],wc[2]+r*.93*math.sin(th))); acc.tube([Vector(wc),Vector((wc[0]+.05*r*math.cos(th),wc[1],wc[2]+.05*r*math.sin(th))),p],.032,mat=W_BOAT,sides=5,radii=[.055,.05,.025])
        acc.cylinder((-1.25,sy*1.02,.58),(0.45,sy*1.02,.58),.07,.07,10,mat=IRON)
        # rear support & front shafts
        acc.box((1.05,sy*.50,.50),(.20,.20,.45),mat=W_AGE_Z)
        acc.tube([Vector((-2.4,sy*.42,.80)),Vector((-.24,sy*.42,.92))],.065,mat=W_AGE_X,sides=7)
        acc.tube([Vector((-2.55,sy*.45,.84)),Vector((-.10,sy*.45,.98))],.055,mat=W_AGE_X,sides=7)
        acc.tube([Vector((-.15,sy*.52,.98)),Vector((-.15,sy*.55,1.55))],.06,mat=W_AGE_Z,sides=6)
    acc.tube([Vector((1.95,-.45,.83)),Vector((2.40,0,.84)),Vector((1.95,.45,.83))],.055,mat=W_AGE_X,sides=6)  # cross yoke
    acc.ellipsoid((1.95,0,.90),(.16,.16,.18),W_AGE_X,nu=10,nv=5)
    # cargo: wine barrels / grain sacks / vegetables
    if load=='barrels':
        for k in range(4):
            xx=-.75+k*.45; acc.cylinder((xx+rng.uniform(-.1,.1),rng.uniform(-.35,.35),.98),(xx,rng.uniform(-.2,.25),1.74),.20,.23,18,mat=W_AGE_Z if k%2 else W_DECK);
            for zr in (1.06,1.43,1.67): acc.torus((xx,0,zr),.215,.028,axis='Z',mat=IRON,major_seg=16,minor_seg=5)
    elif load=='sacks':
        for k in range(5): add_sack(acc,(-.8+k*.38,rng.uniform(-.25,.25),1.30),(.30,.24,.30),seed=seed+k)
    else: add_basket(acc,(.2,-.2,1.09),r=.26,h=.26,fill=FD_GRAIN); add_basket(acc,(.55,.12,1.09),r=.26,h=.26,fill=FD_GREEN)
    if canopy:
        # pole frame and woven-mat arched cover over the bed, plus back cloth curtain
        for sx in (-1,1):
            for sy in (-1,1): acc.cylinder((sx*1.08,sy*.60,.94),(sx*1.08,sy*.60,1.95),.065,.045,10,mat=W_BAMB)
        for sy in (-1,1): acc.tube([Vector((-1.05,sy*.61,1.94)),Vector((0,sy*.63,2.15)),Vector((1.05,sy*.61,1.94))],.06,mat=W_BAMB,sides=7)
        # arched reed mat canopy: curved quads following the arc
        rings=[];
        for i in range(9):
            a=-1.15+2.3*i/8; h=1.95+.25*math.sin(PI*i/8); rings.append([(a,-.65,1.95+.10*math.sin(PI*i/8)),(a,-.36,h+.03),(a,0,h+.10),(a,.36,h+.03),(a,.65,1.95+.10*math.sin(PI*i/8))])
        base=len(acc.verts);
        for rr in rings: acc.verts.extend(rr)
        mi=acc._m(REED);
        for i in range(8):
            for k in range(4):
                pts=[acc.verts[base+i*5+k],acc.verts[base+i*5+k+1],acc.verts[base+(i+1)*5+k+1],acc.verts[base+(i+1)*5+k]];
                _quad_up(acc,pts,REED if k%2 else REED_CLOTH,True)
        # rear cloth curtain hanging from frame to bed, slightly parted
        acc.box((-1.08,0,1.52),(.06,1.05,.75),rot=(0,0,6),mat=CL_HEMP)
        # hanging bundle and ropes on canopy frame
        for sx in (-.55,.45): acc.tube([Vector((sx,0,2.12)),Vector((sx,-.15,2.2)),Vector((sx,-.35,2.0))],.025,mat=ROPE,sides=4)
    return acc.build(bevel=.011,bevel_segments=2,bevel_angle=45.0)
