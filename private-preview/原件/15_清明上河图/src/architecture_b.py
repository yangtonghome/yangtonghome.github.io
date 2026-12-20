# architecture_b.py -- timber shop shells, interiors, signage helpers
from common import *
from props import *
from architecture_a import add_lattice_window_y, add_gable_roof, add_hip_roof, _quad_up

def _add_shell_patina(acc, W, D, H, EAVE, facing, rng, seed=0):
    """Usage-driven weathering on shop side walls/fascia: damp plinth bands, peeling plaster, cracks, soot streaks under eaves."""
    for sx in (-1,1):
        xf=sx*(W/2+.010)
        # damp/dirty plinth band broken into overlapping irregular runs (not a clean horizontal stripe)
        for k in range(3):
            yc=rng.uniform(-D*.36,D*.36); w=rng.uniform(.35,1.15); hh=rng.uniform(.16,.42); zc=.12+hh/2+rng.uniform(0,.14)
            m='WEATH' if rng.random()<.55 else ('H_MOSS' if rng.random()<.70 else DAMP)
            acc.ellipsoid((xf+sx*.006,yc,zc),(.014,w*.44,hh*.55),m,nu=12,nv=6,seed=int(abs(yc*17)+abs(zc*11)+seed),wobble=.22)
        # peeling plaster / exposed brick / grime patches lower-to-mid side wall
        for k in range(3):
            yc=rng.uniform(-D*.43,D*.43); w=rng.uniform(.35,.9); hh=rng.uniform(.30,.82); zc=rng.uniform(.42,min(1.35,H-.8))
            m=('WEATH' if rng.random()<.72 else ('BRICK' if rng.random()<.38 else 'H_GRIME'))
            acc.ellipsoid((xf+sx*.004,yc,zc),(.013,w*.43,hh*.52),m,nu=12,nv=6,seed=int(abs(yc*23)+abs(zc*7)+seed+9),wobble=.24)
        # hairline cracks and soot drips from eave/bracket junctions
        for k in range(0):
            yc=rng.uniform(-D*.32,D*.32); zc=rng.uniform(.60,H-1.0); ln=rng.uniform(.35,.75)
            acc.box((xf+sx*.003,yc,zc),(.008,.017,ln),mat='WEATH' if rng.random()<.55 else 'H_MUDSTAIN',rot=(rng.uniform(-52,52),0,rng.uniform(-6,6)))
        for k in range(0):
            yc=rng.uniform(-D*.28,D*.28); zc=rng.uniform(H*.82,H-.25); hh=rng.uniform(.22,.48); ww=rng.uniform(.04,.10)
            acc.box((xf+sx*.005,yc,zc),(.010,ww,hh),mat='H_MUDSTAIN',rot=(rng.uniform(-4,4),0,rng.uniform(-2,2)))
        # moss/weed clump against plinth on one side only (irregular growth, not repeating per shop)
        if rng.random()<.65:
            yy=rng.uniform(-D*.30,D*.30)
            acc.ellipsoid((sx*(W/2+.18),yy,.10),(rng.uniform(.10,.20),rng.uniform(.18,.30),.09),'H_MOSS',nu=10,nv=5,seed=seed+rng.randint(1,999),wobble=.10)
    # subdued damp/stain streaks on the short fascia band under the eave (front); no crisp black bars
    yf=facing*D/2
    for k in range(3):
        xc=rng.uniform(-W*.38,W*.38); zc=rng.uniform(H+.31,EAVE-.22); ww=rng.uniform(.14,.40); hh=rng.uniform(.12,.24)
        if zc-hh*.5<H+.10: zc=H+.22
        acc.ellipsoid((xc,yf+facing*.004,zc),(ww*.5,.013,hh*.5),'WEATH' if rng.random()<.80 else 'H_MUDSTAIN',nu=12,nv=6,seed=int(xc*19)+k+41,wobble=.22)

def build_shell(acc, W, D, H, facing, EAVE, seed=0, wall_mat=LIME, wood_mat=W_AGE_Z, beam_mat=W_AGE_X, frame_mat=W_AGE_X, open_ratio=.7, force_open=True, ajar=False, transom_back=OCHRE, door_mat=W_AGE_Z, open_mask=None, base_mat=STONE_W):
    rng=random.Random(seed); front=facing*D/2; back=-front
    base_nb=max(2,int(round(W/3.1)))
    # facade bay count varies: some wider shops get 3 bays instead of the same two-bay clone module
    nb=base_nb + (1 if base_nb==2 and W>=6.3 and (seed%7 in (0,1)) else 0)
    bay_w=W/nb; colx=[-W/2+.16+i*(W-.32)/nb for i in range(nb+1)]; bay_c=[(colx[i]+colx[i+1])/2 for i in range(nb)]
    if open_mask is not None: opens=list(open_mask)
    else:
        opens=[]
        for i in range(nb):
            if force_open and i in (0,1): opens.append(True)
            else: opens.append(rng.random()<open_ratio)
    acc.box((0,0,.10),(W+.40,D+.14,.22),mat=base_mat)
    for xc in colx:
        acc.box((xc,front+facing*.05,.24),(rng.uniform(.36,.48),rng.uniform(.37,.47),rng.uniform(.22,.30)),rot=(0,0,rng.uniform(-2,2)),mat=base_mat)
        rr0=rng.uniform(.136,.168); rr1=rng.uniform(.104,.138)
        acc.cylinder((xc,front,.32),(xc,front,H-.20),rr0,rr1,16,mat=wood_mat)
        acc.torus((xc,front,.36),rr0*.94,.023,axis='Z',mat=W_AGE_Z if rng.random()<.3 else wood_mat,major_seg=12,minor_seg=4)
        yb=front+facing*.28; ztop=EAVE-.18
        jj=rng.uniform(.88,1.14); tilt=rng.uniform(-2.4,2.4)
        acc.box((xc+rng.uniform(-.03,.03),yb,ztop-.42),(.32*jj,.27,.14),rot=(0,tilt*.5,0),mat=frame_mat)
        acc.box((xc,yb,ztop-.27),(.46*jj,.34,.12),rot=(0,tilt,0),mat=frame_mat if rng.random()<.6 else beam_mat)
        acc.box((xc+rng.uniform(-.04,.04),yb,ztop-.13),(.70*jj+rng.uniform(-.08,.10),.40,.12),rot=(0,rng.uniform(-1.5,1.5),0),mat=wood_mat if rng.random()<.5 else beam_mat)
        acc.box((xc-rng.uniform(.27,.34),yb,ztop-.27+rng.uniform(-.02,.02)),(.22,.26,.10),rot=(0,rng.uniform(-4,4),0),mat=frame_mat)
        acc.box((xc+rng.uniform(.27,.35),yb,ztop-.27+rng.uniform(-.02,.02)),(.22,.26,.10),rot=(0,rng.uniform(-4,4),0),mat=frame_mat)
    for i in range(nb):
        xc=bay_c[i]; xl=colx[i]; xr=colx[i+1]; bw=xr-xl
        acc.box((xc,front,H-1.05),(bw+.30,.24,.25),mat=beam_mat)
        acc.box((xc-.24,front+facing*.16,H-1.13),(.16,.18,.18),mat=frame_mat)
        acc.box((xc+.24,front+facing*.16,H-1.13),(.16,.18,.18),mat=frame_mat)
        for sx in (-1,1):
            acc.box((xc+sx*(bw/2-.24),front+facing*.12,H-.92),(.30,.12,.16),rot=(0,sx*18,0),mat=frame_mat)
        add_lattice_window_y(acc, xc, front, H-.71, bw-.32, .50, facing, frame_mat, transom_back, bars_x=5 if bw>2.0 else 4, bars_z=2)
        if opens[i]:
            acc.box((xc,front+facing*.14,.19),(bw-.28,.45,.11),mat=base_mat)
            dh=H-1.16-.23-.12
            for sx in (-1,1):
                # folding shutter leaves are stacked and folded back against the posts, leaving the bay genuinely open to the street
                acc.box((xc+sx*bw*.44,front+facing*.22,.24+dh/2),(bw*.11,.13,dh),rot=(0,0,sx*rng.uniform(4,10)),mat=door_mat)
                acc.box((xc+sx*bw*.45,front+facing*.26,.24+dh*.82),(.12,.05,.10),mat=BRONZE)
                acc.box((xc+sx*bw*.45,front+facing*.26,1.16),(.10,.05,.10),mat=IRON)
        else:
            dh=H-1.16-.23-.08; zc=.23+dh/2; leaf=(bw-.22)/2
            for sx in (-1,1):
                xpos=xc+sx*leaf*.52
                if ajar and sx==1:
                    acc.box((xpos+facing*.12,front+facing*.20,zc),(leaf-.03,.062,dh),rot=(0,0,-facing*7),mat=door_mat)
                else:
                    acc.box((xpos,front+facing*.02,zc),(leaf-.03,.07,dh),mat=door_mat)
                acc.box((xc+sx*(leaf+.23),front+facing*.05,H-1.46),(.10,.07,.15),mat=IRON)
            acc.box((xc,front+facing*.07,1.15),(bw*.55,.055,.07),mat=BRONZE if rng.random()<.5 else IRON)
            acc.box((xc,front+facing*.08,.23+.60),(bw*.22,.05,.07),mat=IRON)
    acc.box((0,front,H-.20),(W+.32,.26,.36),mat=beam_mat)
    acc.box((0,front+facing*.05,H-.02),(W-.12,.12,.16),mat=frame_mat)
    fh=EAVE-.20-(H+.10); fc=(H+.10+EAVE-.20)/2
    if fh>.12: acc.box((0,front+facing*.04,fc),(W-.10,.13,fh),mat=wall_mat)
    # solid timber under-eave backing board across the full facade: closes all sky-leak wedges behind bracket/soffit gaps
    if fh>.12: acc.box((0,front+facing*.25,fc-.02),(W-.08,.11,fh),mat=W_AGE_X if rng.random()<.5 else wall_mat)
    for sx in (-1,1):
        acc.box((sx*(W/2-.10),0,.12+(H-.26)/2),(.20,D-.26,H-.26),mat=wall_mat)
        acc.box((sx*(W/2-.04),facing*D*.08,.55),(.14,D*.42,.72),mat=wood_mat if rng.random()<.4 else W_AGE_Z)
        acc.box((sx*(W/2-.04),front-(facing*D*.18),.70),(.16,.32,.12),mat=W_AGE_X)
    for sx in (-1,1):
        yc=-facing*(D/2-.15)
        acc.box((sx*(W/2-.17),yc,.24),(.40,.40,.26),mat=base_mat)
        acc.cylinder((sx*(W/2-.17),yc,.32),(sx*(W/2-.17),yc,H-.20),.155,.13,14,mat=wood_mat)
    acc.box((0,back,.12+(H-.26)/2),(W-.28,.20,H-.26),mat=wall_mat)
    add_lattice_window_y(acc, 0, back+facing*.10, H-1.15, W*.44, .72, facing, frame_mat, wall_mat if rng.random()<.5 else (OCHRE if wall_mat==LIME else LIME), bars_x=5, bars_z=2)
    npl=5
    for j in range(npl):
        yy=back+(front-back)*(j+.5)/npl; ww=(front-back)/npl-.06
        acc.box((0,yy,.20),(W-.58,ww,.05),mat=W_DECK,rot=(0,rng.uniform(-.5,.5),0))
    ntbeam=max(2,int(W/2.4))
    for k in range(ntbeam):
        xx=-W*.42+k*W*.84/max(1,ntbeam-1)
        acc.box((xx,(back+front)*.5,H-.55),(.18,(front-back)*.92,.25),mat=W_AGE_X if rng.random()<.5 else W_DARK_X)
    _add_shell_patina(acc,W,D,H,EAVE,facing,rng,seed=seed)
    return {'front':front,'back':back,'nb':nb,'bay_c':bay_c,'opens':opens,'colx':colx,'bay_w':bay_w,'top':H,'EAVE':EAVE}

def _counter_goods(acc, cx, cy, z_top, length, kind, seed=0):
    rng=random.Random(seed); x=cx-length/2+.24
    while x<cx+length/2-.2:
        step=rng.uniform(.24,.42); pos=x+step*.5; x+=step
        if kind in ('tea','food','wine'):
            if rng.random()<.65: add_bowl(acc,(pos,cy,z_top+.01),r=rng.uniform(.09,.14),mat=rng.choice((CWHT,CELADON,CSTONE)),soup=FD_SOUP if rng.random()<.5 else None)
            else: add_jar(acc,(pos,cy,z_top+.01),r=rng.uniform(.07,.11),h=rng.uniform(.16,.24),mat=rng.choice((CSTONE,CSEAL,CWHT)),lid=rng.random()<.4)
        elif kind=='medicine':
            if rng.random()<.5: add_bowl(acc,(pos,cy,z_top+.01),r=rng.uniform(.08,.12),mat=CWHT)
            else: add_jar(acc,(pos,cy,z_top+.01),r=rng.uniform(.06,.10),h=rng.uniform(.14,.22),mat=rng.choice((CSEAL,CSTONE,CWHT)),lid=rng.random()<.4)
        elif kind=='cloth':
            if rng.random()<.65: add_bundle_roll(acc,(pos,cy,z_top+.10),length=rng.uniform(.30,.48),radius=.10,axis='Y',mat=rng.choice((CL_INDIGO,CL_RED,CL_OCHRE,CL_FADED,CL_WHT)))
            else: add_jar(acc,(pos,cy,z_top+.01),r=.09,h=.18,mat=CSTONE)
        elif kind=='incense':
            if rng.random()<.5: add_crate(acc,(pos,cy,z_top+.02),(.25,.25,.12),mat=W_DARK_X,rope=rng.random()<.5)
            else: add_jar(acc,(pos,cy,z_top+.01),r=.10,h=.22,mat=rng.choice((CSEAL,CRED,CSTONE)),lid=True)
        elif kind=='paper':
            if rng.random()<.6: acc.box((pos,cy,z_top+.05),(.26,.30,.07),mat=CL_FADED if rng.random()<.4 else CL_OCHRE)
            else: add_bundle_roll(acc,(pos,cy,z_top+.10),length=.30,radius=.09,axis='Y',mat=CL_OCHRE,bands=False)
        else:
            r=rng.random()
            if r<.35: add_bowl(acc,(pos,cy,z_top+.01),r=rng.uniform(.10,.15),mat=rng.choice((CWHT,CELADON,CSTONE)),soup=FD_PASTE if rng.random()<.6 else None)
            elif r<.65: add_basket(acc,(pos,cy,z_top+.01),r=rng.uniform(.13,.18),h=.17,fill=rng.choice((FD_GRAIN,FD_RICE,FD_ORANGE,FD_GREEN)))
            else: add_jar(acc,(pos,cy,z_top+.01),r=rng.uniform(.09,.14),h=rng.uniform(.18,.28),mat=rng.choice((CSTONE,CRED,CSEAL,CWHT)),lid=rng.random()<.5)

def fill_shop_interior(acc, W, D, H, facing, kind, seed=0, hero=False):
    front=facing*D/2; back=-front; rng=random.Random(seed+19)
    shelf_y=back+facing*.36; shelf_w=max(2.4,W-.80); shelf_h=min(2.20,H-.92)
    stock_shelf(acc, 0, shelf_y, .34, shelf_w, depth=.44, levels=4, height=shelf_h, kind=kind, seed=seed+31)
    if kind=='medicine':
        cx=-W*.30; cw=min(1.9,W*.40)
        acc.box((cx,back+facing*.15,1.25),(cw,.38,2.10),mat=W_DARK_X)
        acc.box((cx,back+facing*.18,2.26),(cw+.08,.44,.08),mat=W_RED_X)
        cols=max(2,int(cw/.32)); rows=5
        for i in range(cols):
            for j in range(rows):
                px=cx-cw/2+(i+.5)*cw/cols; pz=.62+j*.38
                acc.box((px,back+facing*.39,pz),(cw/cols-.12,.08,.22),mat=W_AGE_X)
                acc.box((px,back+facing*.43,pz),(.10,.03,.05),mat=BRONZE)
        for i in range(2): add_jar(acc,(cx-(cw*.25)+i*cw*.5,back+facing*.28,2.33),r=.09,h=.22,mat=CSEAL,lid=True)
    if kind in ('tea','food'):
        xs=W*.29; ys=facing*(D/2-.78); zs=.14
        add_clay_stove(acc,xs,ys,zs,w=.78,d=.62,h=.64,mat_stove=None) if False else add_clay_stove(acc,xs,ys,zs,w=.78,d=.62,h=.64)
        if kind=='food':
            # sits on clay stove hearth lip (z0 .14 + body .64 + lip .07 => .85), no floating gap
            add_bamboo_steamer(acc,(xs,ys,zs+.71),radius=.30,levels=3)
            add_bowl(acc,(xs-.34,ys,zs+.64),r=.14,mat=CSTONE,soup=FD_SOUP)
            add_basket(acc,(xs+.32,ys,zs+.18),r=.18,h=.22,fill=FD_GRAIN)
        else:
            add_iron_pot(acc,(xs,ys,zs+.80),radius=.25,height=.22,mat=IRON,lid=True)
            acc.torus((xs,ys,zs+.86),.30,.025,axis='Z',mat=W_BAMB,major_seg=12,minor_seg=4)
    if kind=='wine':
        for i in range(5):
            add_jar(acc,(-W*.30+i*.36, front+(-facing)*.55 - .05, .26+.02*(i%3)),.19,.36,mat=rng.choice((CSTONE,CSEAL,CRED)),lid=True)
        add_iron_pot(acc,(W*.27,front+(-facing)*.65,.30),.28,.25,mat=IRON,lid=False)
        acc.tube([Vector((W*.27-.25,.9,1.03)),Vector((W*.20,.8,1.06)),Vector((W*.12,.6,1.02))],.035,mat=BRONZE,sides=6)
    if kind=='cloth':
        for i in range(4): add_sack(acc,(-W*.28+i*.24,front+(-facing)*.60,.46),(.27,.22,.22),mat=SACK,seed=seed+i)
    if kind=='incense':
        add_clay_stove(acc,W*.28,front+(-facing)*.75,.14,w=.55,d=.5,h=.45)
        add_iron_pot(acc,(W*.28,front+(-facing)*.75,.64),radius=.15,height=.14,mat=BRONZE,lid=False)
    if kind=='paper':
        for i in range(4): acc.box((-W*.30+i*.23,front+(-facing)*.85,.35),(.34,.50,.12),mat=CL_FADED if i%2 else CL_OCHRE)
    if kind=='warehouse':
        for i in range(4): add_sack(acc,(W*.25-rng.uniform(-.1,.1), back+facing*.85, .30+i*.20),(.27,.21,.23),seed=seed+70+i)
        add_crate(acc,(W*.13, front+(-facing)*.65, .14),(.65,.52,.52),mat=W_PALE_X,rope=True)
        add_basket(acc,(W*.18, front+(-facing)*.85, .10),r=.30,h=.28,fill=FD_GRAIN)
    clen=min(3.15,max(2.2,W*.52)); cx=-W*.12; cy=facing*(D/2-1.58); ctop=.18+.92
    add_table(acc,cx,cy,.18,clen,.66,.92,mat=W_AGE_X if rng.random()<.5 else W_DARK_X)
    _counter_goods(acc,cx,cy,ctop,clen,kind,seed+77)
    lx=cx+clen*.28; lz=ctop+.06
    acc.cylinder((lx,cy,lz),(lx,cy,lz+.10),.06,.05,10,BRONZE)
    acc.ellipsoid((lx,cy,lz+.13),(.045,.045,.075),EM_CANDLE,nu=10,nv=6)
    add_bench(acc,cx+clen*.25,cy+facing*.75,.18,length=1.1,width=.30,height=.45,mat=W_AGE_X) if kind in ('tea','food','wine') else None
    if kind in ('food','tea','cloth'):
        acc.box((-W*.40,back+facing*.22,1.0),(.32,.10,.82),rot=(0,0,6),mat=CL_WHT)
    # --- floor-level clutter and used objects beside the counter/shelving (gives the room a lived-in middle ground)
    for side in (-1,1):
        bx=(W*.34 if side>0 else -W*.43); by=shelf_y-facing*rng.uniform(.18,.55)
        if rng.random()<.75:
            add_crate(acc,(bx+rng.uniform(-.06,.06),by,.26),(rng.uniform(.42,.60),rng.uniform(.30,.42),rng.uniform(.28,.44)),rot=(0,0,rng.uniform(-12,12)),mat=(W_AGE_X if rng.random()<.55 else W_PALE_X),rope=(rng.random()<.6))
        if rng.random()<.8:
            add_sack(acc,(bx+side*rng.uniform(.08,.22),by+facing*rng.uniform(-.30,.15),.34),(rng.uniform(.24,.33),.21,rng.uniform(.20,.29)),seed=seed+91+side+int(bx*10),rope=(rng.random()<.6))
        if rng.random()<.6:
            add_basket(acc,(bx+side*rng.uniform(-.2,.1),by+facing*.28,.12),r=.22,h=.25,fill=rng.choice((FD_GRAIN,FD_RICE,FD_ORANGE,FD_GREEN,None)),seed=seed+side+80)
        if rng.random()<.5:
            add_jar(acc,(bx-side*.12,by-facing*.25,.36),.13,.28,mat=rng.choice((CSTONE,CER_REDCLAY if False else CRED,CSEAL)),lid=(rng.random()<.5),rope=(rng.random()<.4),seed=seed+side+14)
    # used/tipped wares near the counter edge: stray bowl, spilled shallow dish, cloth rag
    for k in range(2):
        add_bowl(acc,(cx+clen*(.46+(.08 if k else 0)) if False else cx+clen*.46+.11*k, cy+facing*.17,.92),r=.07,mat=CSTONE,depth=.45,seed=seed+30+k)
    acc.box((cx+clen*.24,cy-facing*.05,.92),(.28,.22,.012),rot=(0,0,rng.uniform(-15,15)),mat=CL_GREY)
    # hanging strings of dried produce/cloth rags under the shelf header (local evidence of use, not staged)
    hz=shelf_y-facing*.30; ztop=.34+shelf_h-.18
    if kind in ('food','tea','cloth','generic'):
        for k in range(3):
            xh=rng.uniform(-W*.24,W*.24); add_hanging_goods(acc,xh-.05,xh+.08,hz,ztop,kind=('cloth' if kind=='cloth' else 'meat'),seed=seed+60+k,spacing=.15) if False else None
    # interior wear visible behind shelves/walls: irregular damp/peeling patches and soot streaks (not black bars)
    irp=random.Random(seed+511)
    for k in range(3):
        xc=irp.uniform(-W*.32,W*.32); zc=irp.uniform(.45,min(1.45,H-.9)); ww=irp.uniform(.25,.65); hh=irp.uniform(.20,.55)
        acc.box((xc,back+facing*.105,zc),(ww,.016,hh),mat='H_MUDSTAIN' if irp.random()<.62 else 'WEATH',rot=(0,0,irp.uniform(-7,7)))
    for sx in (-1,1):
        yc=back+facing*irp.uniform(.25,.55); zc=irp.uniform(.45,1.15)
        acc.box((sx*(W/2+.005),yc,zc),(.016,irp.uniform(.3,.6),irp.uniform(.2,.4)),mat='H_MUDSTAIN' if irp.random()<.7 else 'WEATH',rot=(0,0,irp.uniform(-8,8)))
    if kind in ('tea','food'):
        # soot/damp streak directly above the stove on the inner wall plane
        acc.box((xs-.15, back+facing*.10, .94),(.45,.014,.42),mat='H_MUDSTAIN',rot=(0,0,3.0))
    return {'shelf_y':shelf_y,'counter_y':cy,'counter_x':cx,'counter_top':ctop,'sx': W*.29 if kind in ('tea','food') else None,'sy': facing*(D/2-.78) if kind in ('tea','food') else None}

def build_shop(bname, cx, cy, W, D, H=3.36, facing=-1, kind='generic', wall_mat=LIME, roof_mat=TILE, roof_style='gable', roof_overhang=.62, ornate=False, seed=1, open_ratio=.7, open_mask=None, ajar=False, smoke=False, smoke_density=.65, ground_z=0.0, bevel=.012, raft_mat=W_AGE_X, wood_mat=W_AGE_Z, beam_mat=W_AGE_X, roof_rise=None):
    acc=MeshAcc(bname, (cx,cy,ground_z), '03_NorthBank' if cy>0 else '05_SouthBank', smooth=True)
    EAVE=H+.38; front=facing*D/2; back=-front
    info=build_shell(acc,W,D,H,facing,EAVE,seed=seed,wall_mat=wall_mat,wood_mat=wood_mat,beam_mat=beam_mat,open_ratio=open_ratio,force_open=(open_mask is None),ajar=ajar,open_mask=open_mask)
    ov=roof_overhang; h=(roof_rise if roof_rise is not None else .36*(D+2*ov)); zR=EAVE+h
    if roof_style=='hip': add_hip_roof(acc,W,D,EAVE,zR,overhang=ov,tile=roof_mat,ornate=ornate,wall_mat=wall_mat,raft_mat=raft_mat,top_mat=beam_mat)
    else: add_gable_roof(acc,W,D,EAVE,zR,overhang=ov,tile=roof_mat,ornate=ornate,wall_mat=wall_mat,raft_mat=raft_mat,top_mat=beam_mat)
    intinfo=fill_shop_interior(acc,W,D,H,facing,kind,seed=seed,hero=ornate)
    # actual warm practical lamps inside the recess (not only tiny emissive windows): counter oil lamp + stove/cabinet lamp
    clx=-W*.12+min(3.15,max(2.2,W*.52))*.28; cly=facing*(D/2-1.58); clz=1.34
    pl=add_point_light('LIGHT_'+bname+'_Counter',(cx+clx,cy+cly,ground_z+clz),4.6+(seed%5)*.4,color=(1.0,.57,.27),radius=.20)
    try: pl.data.use_shadow=False
    except Exception: pass
    if kind in ('tea','food'):
        xs=W*.29; ys=facing*(D/2-.78); zs=.50
        pl2=add_point_light('LIGHT_'+bname+'_Stove',(cx+xs,cy+ys,ground_z+zs+.25),3.8+(seed%3)*.45,color=(1.0,.48,.22),radius=.16)
    elif kind=='medicine':
        pl2=add_point_light('LIGHT_'+bname+'_Cabinet',(cx-W*.30,cy+back+facing*.35,ground_z+1.55),3.4,color=(1.0,.56,.30),radius=.18)
    elif kind=='wine':
        pl2=add_point_light('LIGHT_'+bname+'_Tavern',(cx+W*.27,cy+front+(-facing)*.65,ground_z+.85),3.8,color=(1.0,.50,.22),radius=.18)
    else:
        pl2=None
    if pl2 is not None:
        try: pl2.data.use_shadow=False
        except Exception: pass
    hy=front+facing*.32; hz=EAVE-.34
    if kind=='food': add_hanging_goods(acc,-W*.35,W*.35,hy,hz,kind='meat',seed=seed+5,spacing=.44)
    elif kind=='tea': add_hanging_goods(acc,-W*.16,W*.16,hy,hz,kind='fish',seed=seed+9,spacing=.4)
    elif kind=='cloth': add_hanging_goods(acc,-W*.47,-W*.17,hy,hz,kind='cloth',seed=seed+12,spacing=.34)  # left-side drape only, leaves the 布帛 hoard sign visible
    elif kind=='paper': add_hanging_goods(acc,-W*.30,W*.30,hy,hz,kind='paper',seed=seed+15,spacing=.38)
    ob=acc.build(bevel=bevel,bevel_segments=2,bevel_angle=45.0)
    nb=info['nb']; bays=info['bay_c']
    lmat={'tea':EM_IVORY,'food':EM_AMB,'wine':EM_RED,'medicine':EM_IVORY,'incense':EM_AMB,'cloth':EM_RED,'paper':EM_IVORY,'warehouse':EM_AMB}.get(kind,EM_AMB)
    for i,xc in enumerate(bays):
        if i%2==1 and nb>2: continue
        anchor=(cx+xc, cy+front+facing*.42, ground_z+EAVE-.28-.82)
        lb=0.82 if i%2==0 else 0.55
        make_lantern(f'LANTERN_{bname}_{i+1}', anchor, drop=lb, body_r=.17, body_h=.28, mat=lmat, tassel=True, phase=(seed*.7+i*.9)%6.28, sway_amp=1.0)
    if smoke and intinfo.get('sx') is not None:
        sx=intinfo['sx']; sy=intinfo['sy']; center=(cx+sx, cy+sy+facing*.15, ground_z+1.85)
        make_smoke_column('SMOKE_'+bname, center, size=(1.0,1.0,3.1), density=smoke_density, speed=.6, phase=(seed*.3)%6.28, color=(.78,.73,.66))
    return ob, info, intinfo

def sign_aspect(path):
    img=bpy.data.images.load(path, check_existing=True); return img.size[0]/max(1,img.size[1])

def place_sign_board(name, slug, prefix, cx, cy, facing, D, xoff, z, width_m, board_mat=W_DARK_X, vertical=False, collection='04_Signage', tilt=0.0, mat_prefix='SIGNIMG'):
    path=os.path.join(SIGN_DIR, f'{prefix}_{slug}.png')
    if not os.path.isfile(path): return None
    aspect=sign_aspect(path); h=width_m/aspect; fr=facing*D/2
    board=MeshAcc(name+'_board', (cx+xoff, cy+fr+facing*.10, z), collection, smooth=False)
    board.box((0,0,0),(width_m+.16,.10,h+.16),mat=board_mat)
    for sx in (-1,1):
        for sz in (-1,1):
            board.ellipsoid((sx*(width_m/2+.095),0,sz*(h/2+.085)),(.030,.022,.030),BRONZE,nu=8,nv=4,seed=1)
    if vertical:
        board.tube([Vector((0,0,h/2+.05)),Vector((0,0,h/2+.70))],.030,mat=ROPE,sides=5)
        board.torus((0,0,h/2+.74),.075,.020,axis='Y',mat=BRONZE,major_seg=12,minor_seg=4)
    else:
        for sx in (-1,1):
            board.tube([Vector((sx*width_m*.34,0,h/2+.02)),Vector((sx*width_m*.34,.03,h/2+.38))],.018,mat=IRON,sides=5)
    board.build(bevel=.012,bevel_segments=1,bevel_angle=50)
    plane=make_uv_plane(name+'_face', path, (cx+xoff, cy+fr+facing*.175, z), width_m, facing='S' if facing==-1 else 'N', collection=collection, mat_name=mat_prefix+'_'+slug+('_v' if vertical else ''), rot_extra=(tilt,0,0))
    return plane
