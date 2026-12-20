# landscape.py -- Bian River, terrain, roads, quays, fields, willows and reeds
from common import *
from common import _new_pbr, _bsdf_set, _rgba
import math, random
from mathutils import Vector
RCR = random.Random(2401138)

def ss(a,b,t):
    t=max(0.0,min(1.0,t)); t=t*t*(3-2*t); return a+(b-a)*t

def terrain_z(x,y):
    ay=abs(y)
    # flat downtown / built corridor; gentle rolling outskirts plus distant ridge silhouettes beyond the city
    if -130<=x<=450 and ay<=115:
        return 0.0
    if -130<=x<=450:
        k=min(1.0,(ay-115)/75.0)
    elif ay<=30:
        k=0.0
    else:
        k=min(1.0,(ay-30)/80.0 + abs(x-(-130))/90.0*0.4)
    h=k*(0.64+0.30*math.sin(x*0.041+0.7)+0.18*math.sin(y*0.055+0.3)+0.11*math.sin((x+y)*0.021))
    # far background ridge ranges (several km out): low misty silhouettes break the flat ruler horizon in aerial shots
    far=0.0
    if abs(x)>900 or ay>650:
        kf=min(1.0,max((abs(x)-900)/900.0,(ay-650)/650.0))
        ridge=6.0+2.8*math.sin(x*0.0041+0.6)+1.6*math.sin(x*0.011+y*0.0029+1.1)+1.1*math.sin(y*0.0051)
        far=max(0.0,kf*ridge)
    return max(0.0,h,far)

def make_water_material():
    name=WATER
    if name in bpy.data.materials: return bpy.data.materials[name], None
    m, nt, bsdf = _new_pbr(name)
    tc=nt.nodes.new('ShaderNodeTexCoord'); tc.location=(-900,100)
    var=nt.nodes.new('ShaderNodeTexVoronoi'); var.location=(-720,-320); var.voronoi_dimensions='3D'; var.feature='DISTANCE_TO_EDGE'; var.distance='EUCLIDEAN'; var.inputs['Scale'].default_value=35.0; var.inputs['Randomness'].default_value=0.8; nt.links.new(tc.outputs['Object'], var.inputs['Vector'])
    ncol=nt.nodes.new('ShaderNodeTexNoise'); ncol.location=(-700,260); ncol.noise_dimensions='3D'; ncol.inputs['Scale'].default_value=2.4; ncol.inputs['Detail'].default_value=5.0; ncol.inputs['Roughness'].default_value=0.6; ncol.inputs['Distortion'].default_value=0.7; nt.links.new(tc.outputs['Object'], ncol.inputs['Vector'])
    rcol=nt.nodes.new('ShaderNodeValToRGB'); rcol.location=(-460,260); rc=rcol.color_ramp; rc.interpolation='EASE'
    rc.elements[0].position=0.0; rc.elements[0].color=(.026,.038,.028,1); rc.elements[1].position=1.0; rc.elements[1].color=(.085,.100,.070,1)
    e=rc.elements.new(0.55); e.color=(.048,.066,.047,1)
    nt.links.new(ncol.outputs['Fac'], rcol.inputs['Fac'])
    # subtle warm turbid streak (Bian River carried yellow silt), low saturation
    wcol=nt.nodes.new('ShaderNodeMixRGB'); wcol.location=(-220,260); wcol.blend_type='MIX'; wcol.inputs['Color2'].default_value=(.12,.085,.048,1); nt.links.new(ncol.outputs['Fac'], wcol.inputs['Fac']); nt.links.new(rcol.outputs['Color'], wcol.inputs['Color1'])
    # keep silt streaks low: multiply fac by .25 via Math
    turd=nt.nodes.new('ShaderNodeMath'); turd.location=(-340,160); turd.operation='MULTIPLY'; turd.inputs[1].default_value=.32; nt.links.new(ncol.outputs['Fac'], turd.inputs[0]); nt.links.new(turd.outputs[0], wcol.inputs['Fac'])
    nt.links.new(wcol.outputs['Color'], bsdf.inputs['Base Color'])
    # 4D animated ripple noise for moving specular glints
    rip=nt.nodes.new('ShaderNodeTexNoise'); rip.location=(-700,-40); rip.noise_dimensions='4D'; rip.inputs['Scale'].default_value=70.0; rip.inputs['Detail'].default_value=4.0; rip.inputs['Roughness'].default_value=0.65; rip.inputs['Distortion'].default_value=0.65; rip.inputs['W'].default_value=0.0
    rmap=nt.nodes.new('ShaderNodeMapping'); rmap.location=(-880,-40); rmap.inputs['Scale'].default_value=(0.55,1.7,1.0); nt.links.new(tc.outputs['Object'], rmap.inputs['Vector']); nt.links.new(rmap.outputs['Vector'], rip.inputs['Vector'])
    bump=nt.nodes.new('ShaderNodeBump'); bump.location=(-350,-120); bump.inputs['Strength'].default_value=.20; bump.inputs['Distance'].default_value=.050; nt.links.new(rip.outputs['Fac'], bump.inputs['Height'])
    micro=nt.nodes.new('ShaderNodeTexNoise'); micro.location=(-700,-220); micro.noise_dimensions='4D'; micro.inputs['Scale'].default_value=180.0; micro.inputs['Detail'].default_value=3.0; micro.inputs['Roughness'].default_value=0.6; micro.inputs['W'].default_value=0.0; nt.links.new(tc.outputs['Object'], micro.inputs['Vector'])
    bump2=nt.nodes.new('ShaderNodeBump'); bump2.location=(-120,-170); bump2.inputs['Strength'].default_value=.055; bump2.inputs['Distance'].default_value=.012; nt.links.new(micro.outputs['Fac'], bump2.inputs['Height']); nt.links.new(bump.outputs['Normal'], bump2.inputs['Normal']); nt.links.new(bump2.outputs['Normal'], bsdf.inputs['Normal'])
    rr=nt.nodes.new('ShaderNodeMapRange'); rr.location=(-220,-260); rr.inputs['From Min'].default_value=.2; rr.inputs['From Max'].default_value=.85; rr.inputs['To Min'].default_value=.035; rr.inputs['To Max'].default_value=.15; rr.clamp=True; nt.links.new(rip.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bsdf.inputs['Roughness'])
    _bsdf_set(bsdf,'IOR',1.333); _bsdf_set(bsdf,'Specular IOR Level',0.62); _bsdf_set(bsdf,'Coat Weight',.28); _bsdf_set(bsdf,'Coat Roughness',.045); _bsdf_set(bsdf,'Metallic',0.0)
    # faint foam edge glints from Voronoi cells blended into colour near high roughness
    foam=nt.nodes.new('ShaderNodeMixRGB'); foam.location=(-120,120); foam.blend_type='MIX'; foam.inputs['Color2'].default_value=(.16,.19,.14,1); fm=nt.nodes.new('ShaderNodeMath'); fm.location=(-330,60); fm.operation='MULTIPLY'; fm.inputs[1].default_value=.045; nt.links.new(var.outputs['Distance'], fm.inputs[0]); nt.links.new(fm.outputs[0], foam.inputs['Fac'])
    nt.links.new(wcol.outputs['Color'], foam.inputs['Color1']); nt.links.new(foam.outputs['Color'], bsdf.inputs['Base Color'])
    ANIM_STATE['water'] = {'noise4d': rip, 'micro4d': micro, 'mat': m}
    return m, rip

def build_water_surface():
    mat, rip = make_water_material()
    xs = [-800.0,-760.0,-720.0,-680.0,-640.0,-600.0,-560.0,-520.0,-480.0,-440.0,-400.0,-360.0,-320.0]
    x = -320.0
    while x < 380.0:
        xs.append(x); x += 2.0
    xs.extend([400.0,440.0,480.0,520.0,560.0,600.0,640.0,680.0,720.0,760.0,800.0])
    ys = [-11.65,-11.0,-10.35,-9.6,-8.7,-7.7,-6.5,-5.3,-4.0,-2.7,-1.4,-0.7,0.0,0.7,1.4,2.7,4.0,5.3,6.5,7.7,8.7,9.6,10.35,11.0,11.65]
    nx=len(xs); ny=len(ys)
    verts=[(xs[i], ys[j], WATER_Z) for j in range(ny) for i in range(nx)]
    faces=[]
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i; faces.append((a,a+1,a+nx+1,a+nx))
    mesh=bpy.data.meshes.new('WATER_BianRiver_mesh'); mesh.from_pydata(verts, [], faces); mesh.update()
    mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons)); mesh.materials.append(mat); mesh.update()
    ob=bpy.data.objects.new('WATER_BianRiver', mesh); coll('02_BianRiver').objects.link(ob)
    ob.shape_key_add(name='Basis', from_mix=False)
    modes=[('Wave1_C', 1),('Wave1_S', -1),('Wave2_C', 2),('Wave2_S', -2),('WaveChop_C',3),('WaveChop_S', -3)]
    for nm,kind in modes:
        kb=ob.shape_key_add(name=nm, from_mix=False)
        for k,v in enumerate(mesh.vertices):
            x=v.co.x; y=v.co.y
            env=max(0.0,min(1.0,(RIVER_HALF+1.1-abs(y))/1.7))
            # stronger chop near bridge / wharves
            loc=1.0 + 0.25*math.exp(-((x-4.0)/60.0)**2)
            if abs(kind)==1:
                phi=1.85*x + 2.35*y + 0.5*math.sin(0.17*y)
                amp=0.042
                d=(math.cos(phi) if kind>0 else math.sin(phi))*amp*env*loc
            elif abs(kind)==2:
                phi=3.3*x - 1.5*y + 0.8*math.sin(0.11*x)
                amp=0.027
                d=(math.cos(phi) if kind>0 else math.sin(phi))*amp*env*loc
            else:
                phi=6.8*x + 4.3*y + 0.5*math.sin(0.07*x+0.9*y)
                amp=0.011
                d=(math.cos(phi) if kind>0 else math.sin(phi))*amp*env*loc
            kb.data[k].co=(x,y,WATER_Z+d)
        kb.value=0.0
    ob.data.shape_keys.key_blocks['Wave1_C'].value=0.0
    ANIM_STATE['water']['object']=ob
    return ob

def build_water_surface_detail():
    """Partial ripple arcs and small foam patches at moored hulls/abutments/quay piles: breaks the flat olive sheet without full ring symbols."""
    acc=MeshAcc('WATER_RippleArcsAndFoam',(0,0,0),'02_BianRiver',smooth=True); rng=random.Random(8113)
    boats=[(-36,7.55,4.9),(-7.3,7.15,4.5),(27,7.55,4.7),(55,7.55,4.6),(-33,-7.45,4.9),(15,-7.55,4.8),(38,-7.55,4.7),(-57,-7.7,2.5),(-88,8.0,2.1),(51,-8.3,2.1)]
    for k,(bx,by,B) in enumerate(boats):
        for j in range(3):
            rr=rng.uniform(B*.82,B*1.42); st=rng.uniform(0,2*PI); span=rng.uniform(.60,1.35); n=6+int(span*5)
            pts=[]
            for q in range(n):
                th=st+span*q/(n-1); rad=rr*(1+.055*math.sin(th*2.1+j))
                pts.append(Vector((bx+rad*math.cos(th)*1.12, by+rad*math.sin(th)*.72, WATER_Z+.048+.004*math.sin(th*3+j))))
            acc.tube(pts,.014,mat='WATER_FOAM',sides=4,radii=[.018]*len(pts))
        for j in range(4):
            x=bx+rng.uniform(-B*1.1,B*1.1); y=by+rng.uniform(-B*.83,B*.83)
            acc.ellipsoid((x,y,WATER_Z+.052),(rng.uniform(.17,.48),rng.uniform(.05,.15),.008),'WATER_FOAM',nu=12,nv=4,seed=k*7+j+5,wobble=.12)
    for k,(x,y) in enumerate([(-4.9,-11.1),(-4.9,11.1),(4.9,-11.1),(4.9,11.1),(-61,-10.2),(22,10.2),(99,10.2),(-67,-10.2),(146,10.2),(180,-10.2)]):
        for j in range(3):
            acc.ellipsoid((x+rng.uniform(-.9,.9),y+rng.uniform(-.25,.25),WATER_Z+.055),(rng.uniform(.3,.8),rng.uniform(.10,.22),.008),'WATER_FOAM',nu=14,nv=5,seed=k*5+j+17,wobble=.15)
    return acc.build(bevel=0.0)

def build_terrain():
    xs=[-52000.0,-32000.0,-20000.0,-13000.0,-8000.0,-4800.0,-3600.0,-2600.0,-1800.0,-1300.0,-1000.0,-800.0,-760.0,-720.0,-680.0,-640.0,-600.0,-560.0,-520.0,-480.0,-440.0,-400.0,-360.0,-320.0]
    x=-320.0
    while x < 430.0:
        xs.append(x); x += 2.8
    for xx in (450,480,520,560,610,670,740,800,1000,1300,1800,2600,3600,4800,8000,13000,20000,32000,52000): xs.append(float(xx))
    ys=[10.6,11.6,13.0,15.0,17.0,19.5,22.0,25.0,28.0,31.0,35.0,40.0,46.0,54.0,64.0,78.0,100.0,130.0,170.0,220.0,280.0,350.0,430.0,530.0,650.0,800.0,1000.0,1300.0,1800.0,2600.0,3600.0,4800.0,8000.0,13000.0,20000.0,32000.0,52000.0]
    for side in (1,-1):
        ny=len(ys)
        verts=[]
        for yy in ys:
            w=side*yy
            for xx in xs:
                verts.append((xx,w,terrain_z(xx,w)))
        faces=[]; fmats=[]; sm=[]; mats=[]
        def idx(mname):
            mat=M(mname)
            for i,mm in enumerate(mats):
                if mm.name==mat.name: return i
            mats.append(mat); return len(mats)-1
        nx=len(xs)
        for jj in range(ny-1):
            for ii in range(nx-1):
                xc=(xs[ii]+xs[ii+1])*0.5; yc=side*(ys[jj]+ys[jj+1])*0.5; ay=abs(yc)
                rp=RCR.random()
                if ay<18.5: mname=EARTH
                elif xc<-100:
                    if ay<28: mname=GRASS if rp<.26 else EARTH
                    else: mname=FIELD if rp<.74 else (CROP if rp<.93 else GRASS)
                elif ay<36: mname=EARTH if rp<.72 else (GRASS if rp<.88 else FIELD)
                elif ay<70: mname=FIELD if rp<.63 else (CROP if rp<.80 else GRASS)
                elif ay<115: mname=FIELD if rp<.70 else (CROP if rp<.85 else GRASS)
                else: mname=FIELD if rp<.62 else (CROP if rp<.84 else GRASS)
                a=jj*nx+ii; faces.append((a,a+1,a+nx+1,a+nx)); fmats.append(0); sm.append(True)
        # unified photographic soil/grass mixture: one continuous material field instead of checkerboard cell palette
        mats=[M('LAND_SoilMix')]
        mesh=bpy.data.meshes.new('LAND_Terrain_'+('North' if side>0 else 'South')+'_mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
        for mm in mats: mesh.materials.append(mm)
        mesh.polygons.foreach_set('material_index', fmats); mesh.polygons.foreach_set('use_smooth', sm); mesh.update()
        ob=bpy.data.objects.new('LAND_Terrain_'+('North' if side>0 else 'South'), mesh); coll('00_Terrain').objects.link(ob)
    return True

def build_road_strip(name, x0, x1, yc, width, z0=0.032, ruts=True, collection='00_Terrain'):
    acc=MeshAcc(name, (0,0,0), collection)
    n=max(2,int((x1-x0)/2.4)+1); cols=5
    # top ribbon quads
    verts=[]; faces=[]
    xs=[x0+(x1-x0)*i/(n-1) for i in range(n)]
    ylo=yc-width/2; yhi=yc+width/2
    ys=[ylo+(yhi-ylo)*j/(cols-1) for j in range(cols)]
    for i,xx in enumerate(xs):
        for j,yy in enumerate(ys):
            bump=0.018*math.sin(xx*0.13+yy*0.7)+0.012*math.sin(xx*0.37-yy*0.2)
            zz=z0+bump + 0.010*math.sin(i*2.4+j*1.7)
            verts.append((xx,yy,zz))
    for i in range(n-1):
        for j in range(cols-1):
            a=i*cols+j; faces.append((a,a+1,a+cols+1,a+cols))
    acc.add(verts,faces,EARTH_OR('EAR_EarthRoad'),True)
    # broken, wandering cart-wheel ruts and mud slicks: only two tracks, discontinuous and wavering, never ruler rails.
    for off,w0,mm in [(-.80,.13,'DAMP'),(.82,.16,'DAMP')]:
        rng2=random.Random(int(abs(x0)*71+abs(yc)*13+off*9));
        start=x0+rng2.uniform(.4,1.8); kk=0
        while start<x1-5.5:
            segL=rng2.uniform(5.5,18.0); gap=rng2.uniform(.8,4.2)
            seglen=min(segL,x1-1.5-start); nmax=max(3,int(segL/2.2)+1)
            pts=[]; fs=[]; m=min(nmax,max(3,int(seglen/2.4)+1))
            for i in range(m):
                frac=i/(m-1); xx=start+frac*seglen
                yy=yc+off+rng2.uniform(-.18,.18)+0.22*math.sin(xx*.055+kk*1.1)+.12*math.sin(xx*.14+off*2.3)
                ww=max(.07,w0*math.exp(-((frac-.5)**2)*.10)+rng2.uniform(-.025,.035))
                zz=z0+.004+max(0,.006*math.sin(xx*.25+off*2.3+kk))
                pts.append((xx,yy-ww/2,zz)); pts.append((xx,yy+ww/2,zz+.001))
            for i in range(m-1): fs.append((2*i,2*i+1,2*i+3,2*i+2))
            acc.add(pts,fs,mm,True); start+=segL+gap; kk+=1
    # wet/damp mud patches lying across the carriageway (irregular flattened ellipsoids, contact shadows from geometry)
    rng3=random.Random(int(abs(x0)*31+abs(yc)*47));
    for k in range(max(6,int((x1-x0)*.16))):
        xx=rng3.uniform(x0+2,x1-2); yy=yc+rng3.choice([rng3.uniform(-.7,.7),rng3.uniform(-width/2+.4,width/2-.4)])
        rr=rng3.uniform(.22,.62); acc.ellipsoid((xx,yy,z0+.008),(rr,rng3.uniform(.14,.32),.009),'H_MUDSTAIN',nu=12,nv=5,seed=k+3,wobble=.10)
    # small pebbles and grit on shoulders
    rng=random.Random(sum(map(ord,name)))
    for k in range(30):
        xx=rng.uniform(x0,x1); yy=yc + (width/2+0.2)*rng.choice((-1,1)) + rng.uniform(-0.3,0.3)
        r=rng.uniform(.05,.13); acc.ellipsoid((xx,yy,z0+0.02),(r,r*.7,r*.45),GRAVEL,nu=8,nv=4,seed=k)
    return acc.build(bevel=0.0)

def EARTH_OR(nm): return nm

def build_stone_paving(name, x0, x1, y0, y1, z0=0.048, slab=(0.62,0.78), collection='00_Terrain'):
    acc=MeshAcc(name, (0,0,0), collection, smooth=False)
    rng=random.Random(sum(map(ord,name))+7)
    # rows along y, irregular slabs along x, slightly worn
    yy=y0; row=0
    while yy<y1:
        row_h=slab[1]*rng.uniform(.82,1.15);
        if yy+row_h>y1: row_h=y1-yy
        xx=x0; row+=1
        while xx<x1:
            w=slab[0]*rng.uniform(.72,1.32);
            if xx+w>x1: w=x1-xx
            # stagger joints and tiny height jitter
            dz=rng.uniform(-0.010,0.012); gap=rng.uniform(.004,.018)
            mat=PAVE if rng.random()>0.22 else (STONE_W if rng.random()>0.5 else STONE_MOSS)
            # chamfered, unevenly seated and slightly twisted slabs with real joints and worn edges
            acc.box((xx+w/2+rng.uniform(-.008,.008), yy+row_h/2+rng.uniform(-.008,.008), z0 + dz - 0.025),(w-gap, row_h-gap, 0.06), rot=(rng.uniform(-1.6,1.6),rng.uniform(-1.4,1.4),rng.uniform(-.7,.7)), mat=mat, smooth=True, force_bevel=True)
            xx+=w
        yy+=row_h
    return acc.build(bevel=0.011, bevel_segments=1, bevel_angle=55.0)

def build_shore_embankment():
    # stone revetment running along the river edge on both banks + timber piling at wharves
    acc_n=MeshAcc('SHORE_StoneEmbankment_North', (0,0,0), '02_BianRiver', smooth=False)
    acc_s=MeshAcc('SHORE_StoneEmbankment_South', (0,0,0), '02_BianRiver', smooth=False)
    rng=random.Random(9301)
    for acc,sgn in [(acc_n,1),(acc_s,-1)]:
        x=-330.0; k=0
        while x<360.0:
            L=rng.uniform(1.9,3.8);
            yy=sgn*(RIVER_HALF+.30+rng.uniform(-.05,.08));
            h=rng.uniform(.55,.9);
            acc.box((x+L/2, yy, .08 + rng.uniform(-.04,.04)), (L-.06, .55, h), rot=(0,0,rng.uniform(-1.5,1.5)), mat=STONE_MOSS if rng.random()<.55 else STONE)
            # cap stone / coping slab
            acc.box((x+L/2, yy, .08+h/2+.03), (L-.08, .62, .10), rot=(0,0,rng.uniform(-1.0,1.0)), mat=STONE_W if rng.random()<.3 else STONE)
            x+=L+rng.uniform(.02,.12); k+=1
        # timber piling at selected wharf stretches
        for start,end in [(-68,-30),(20,55),(96,132)] if sgn==1 else [(-62,-28),(20,50),(80,112)]:
            xx=start
            while xx<end:
                hh=rng.uniform(.9,1.6); r=rng.uniform(.10,.16); yy=sgn*(RIVER_HALF+.35)
                acc.cylinder((xx, yy, WATER_Z-0.6),(xx+rng.uniform(-.16,.16), yy+rng.uniform(-.08,.08), WATER_Z-0.6+hh), r, r*.82, sides=10, mat=W_BOAT)
                xx+=rng.uniform(1.2,2.0)
    acc_n.build(bevel=0.012, bevel_segments=1, bevel_angle=50.0)
    acc_s.build(bevel=0.012, bevel_segments=1, bevel_angle=50.0)

def build_field(name, x0, x1, y0, y1, seed=1):
    acc=MeshAcc(name, (0,0,0), '00_Terrain'); rng=random.Random(seed)
    # Shallow hand-tilled furrow strips flush with the soil (bottom at z=.004, 12-30 mm high): no levitating lumber bars or dark gaps.
    yy=y0+rng.uniform(.4,1.0)
    while yy<y1-0.6:
        xseg=x0+rng.uniform(.4,1.6)
        while xseg<x1-0.5:
            segL=min(rng.uniform(2.3,5.8),x1-xseg-.2)
            if segL<.7: break
            h=rng.uniform(.012,.030); w=rng.uniform(.16,.30)
            if rng.random()<.86:
                acc.box((xseg+segL/2, yy+rng.uniform(-.10,.10), .003+h*.5),(segL,w,h),rot=(rng.uniform(-1.2,.6),0,rng.uniform(-2.5,2.5)),mat=EARTH if rng.random()<.8 else DAMP)
            xseg+=segL+rng.uniform(.25,1.2)
        yy+=rng.uniform(2.2,3.9)
    # small low soil clods roughly flush to the ground, irregular density
    for i in range(int((x1-x0)*(y1-y0)*.035)+3):
        xx=rng.uniform(x0,x1); yv=rng.uniform(y0,y1); h=rng.uniform(.018,.045)
        acc.ellipsoid((xx,yv,.003+h*.45),(rng.uniform(.18,.37),rng.uniform(.15,.28),h*.5),DAMP if rng.random()<.35 else EARTH,nu=10,nv=4,seed=i+seed,wobble=.12)
    return acc.build(bevel=0.0)

# ----------------- vegetation -----------------
def leaf_quad(acc, p, dirv, length, width, mat, tilt=0.0, curl=0.0):
    # RGBA leaf-card rectangle mapped to one 4x4 atlas tile; atlas shape provides the leaf silhouette, not a solid shard.
    p=Vector(p); d=Vector(dirv).normalized()
    side=Vector((0,0,1)).cross(d)
    if side.length<0.03: side=Vector((1,0,0))
    side.normalize()
    nrm=d.cross(side).normalized()
    a=p-d*(length*.5); b=p+d*(length*.5); s=side*(width*.5)
    # choose a tile deterministically from position+azimuth (avoids repeating identical cards)
    h=(abs(int(p.x*97))+abs(int(p.y*131))+abs(int(p.z*53))+abs(int(sum(d)*41)))%16
    col=h%4; row=h//4; u0=col/4+.010; u1=(col+1)/4-.010; v0=row/4+.010; v1=(row+1)/4-.010
    # slight bend: keep planar card, bow only in width direction so silhouette is not a hard rectangle
    a2=a+nrm*curl*.55; b2=b-nrm*curl*.55
    pts=[a2+s, b2+s, b-s, a-s]; uvs=[(u0,v1),(u1,v1),(u1,v0),(u0,v0)]
    acc.add([tuple(v) for v in pts], [(0,1,2,3)], mat, smooth=True, uvs=[uvs])


def build_willow(name, x, y, height=9.0, scale=1.0, seed=1, collection='07_Vegetation'):
    # Weeping willow: branched from multiple heights (not one starburst fork); fine drooping twig hierarchy carries dense RGBA leaf cards.
    rng=random.Random(seed); zbase=terrain_z(x,y); acc=MeshAcc(name, (x,y,zbase), collection, smooth=True)
    H=height*scale; trunk_top=H*rng.uniform(0.34,0.44)
    bend=rng.uniform(-0.35,0.35); bend2=rng.uniform(-0.25,0.25)
    p0=Vector((0,0,0)); p1=Vector((bend*.12, bend2*.10, trunk_top*0.40)); p2=Vector((bend*.28, bend2*.25, trunk_top*.82)); p3=Vector((bend*.45, bend2*.38, trunk_top*1.15))
    acc.tube([p0,p1,p2,p3],0.22*scale,mat=BARK,sides=12,radii=[0.42*scale,0.34*scale,0.27*scale,0.21*scale])
    for k in range(5):
        ang=rng.uniform(0,2*PI); r=0.7*scale
        acc.tube([Vector((0,0,.05)),Vector((math.cos(ang)*r*.55,math.sin(ang)*r*.55,.0)),Vector((math.cos(ang)*r,math.sin(ang)*r,.0))],.10*scale,mat=BARK,sides=8,radii=[.20*scale,.14*scale,.09*scale])
    # main limbs fork at different trunk heights and arcs (spreads canopy without visible straight spokes)
    n_limbs=rng.randint(11,15); limbs=[]
    for li in range(n_limbs):
        ang=2*PI*(li/n_limbs)+rng.uniform(-0.28,0.28)
        Rmax=rng.uniform(2.2,4.2)*scale; rise=rng.uniform(.8,1.8)*scale; droop=rng.uniform(1.2,2.4)*scale
        startz=trunk_top*rng.uniform(.78,1.12) + rng.uniform(-.12,.12)*scale
        startr=rng.uniform(.08,.20)*scale
        start=Vector((math.cos(ang)*startr,math.sin(ang)*startr,startz))
        npts=8; lpts=[]
        for k in range(npts):
            t=k/(npts-1); rr=.10*scale+(Rmax-.10*scale)*t**.72
            zz=startz + rise*math.sin(t*PI*.55)+rng.uniform(-.12,.12)*scale - droop*(t**1.75)
            wob=rng.uniform(-.28,.28)*scale*math.sin(t*3.1+li*1.3)
            lpts.append(Vector((math.cos(ang)*rr+wob*math.sin(ang)*.35, math.sin(ang)*rr-wob*math.cos(ang)*.35, zz)))
        rads=[.072*scale*(1-t*.90) for t in [k/(npts-1) for k in range(npts)]]
        acc.tube(lpts,.065*scale,mat=BARK,sides=8,radii=rads)
        limbs.append((lpts,ang))
        # fine hanging twigs physically attached to limbs; each bears 3-5 small alpha leaves at its nodes
        for k in range(2,npts):
            pp=lpts[k]; frac=k/(npts-1)
            for h in range(rng.randint(2,4)):
                th=rng.uniform(0,2*PI); out=rng.uniform(.18,.75)*scale*(.35+.65*frac)
                basep=pp+Vector((math.cos(th)*out*.30,math.sin(th)*out*.30,rng.uniform(-.10,.14)))
                twpts=[basep]
                for j in range(1,5):
                    twpts.append(basep+Vector((math.cos(th)*j*.09*scale+rng.uniform(-.07,.07), math.sin(th)*j*.09*scale+rng.uniform(-.07,.07), -j*rng.uniform(.16,.28)*scale)))
                acc.tube(twpts,.006*scale,mat=BARK,sides=4,radii=[.012*scale,.008*scale,.005*scale,.003*scale,.002*scale])
                for j in range(1,len(twpts)):
                    for m in range(rng.randint(5,8)):
                        # leaves sit directly on the twig node (tiny offset) so they read as foliage carried by real branches, not floating decals
                        p=twpts[j]+Vector((rng.uniform(-.07,.07)*scale,rng.uniform(-.07,.07)*scale,rng.uniform(-.04,.04)*scale))
                        dirv=Vector((math.cos(th)*rng.uniform(.20,.75)+rng.uniform(-.35,.35), math.sin(th)*rng.uniform(.20,.75)+rng.uniform(-.35,.35), -rng.uniform(.50,1.0)))
                        leaf_quad(acc,p,dirv,rng.uniform(.10,.20)*scale,rng.uniform(.060,.110)*scale,LEAF_W if rng.random()<.84 else LEAF_G,curl=rng.uniform(-.02,.02))
    # leafy crown around the trunk fork itself, attached to short twigs
    for k in range(17):
        th=2*PI*k/17+rng.uniform(-.2,.2); rr0=rng.uniform(.12,.55)*scale; z0=trunk_top*rng.uniform(.92,1.12)
        start=Vector((rr0*math.cos(th),rr0*math.sin(th),z0))
        tw=[start,start+Vector((.22*math.cos(th),.22*math.sin(th),.14)),start+Vector((.42*math.cos(th),.42*math.sin(th),.02))]
        acc.tube(tw,.010*scale,mat=BARK,sides=4)
        for j in range(1,3):
            for m in range(3):
                leaf_quad(acc,tw[j]+Vector((rng.uniform(-.14,.14)*scale,rng.uniform(-.14,.14)*scale,rng.uniform(-.08,.08)*scale)),Vector((math.cos(th)*.9+rng.uniform(-.5,.5),math.sin(th)*.9+rng.uniform(-.5,.5),-rng.uniform(.1,.7))),rng.uniform(.09,.18)*scale,rng.uniform(.055,.10)*scale,LEAF_W,curl=rng.uniform(-.02,.02))
    return acc.build(bevel=0.0)

def build_broadleaf(name, x, y, height=7.5, scale=1.0, seed=2, kind='broad', collection='07_Vegetation'):
    # Broadleaf/peach courtyard tree: layered twig sprays carry dense small RGBA leaf cards (no floating confetti fans).
    rng=random.Random(seed); zbase=terrain_z(x,y); acc=MeshAcc(name,(x,y,zbase),collection,smooth=True)
    leafmat=BLOSSOM if kind=='peach' else LEAF_G
    H=height*scale; trunk_top=H*rng.uniform(.30,.40)
    b1=rng.uniform(-.12,.12)
    acc.tube([Vector((0,0,0)),Vector((b1*.25,.05,trunk_top*.45)),Vector((b1*.7,-.04,trunk_top*.9)),Vector((b1,-.02,trunk_top*1.08))],0.15*scale,mat=BARK,sides=11,radii=[.36*scale,.25*scale,.18*scale,.14*scale])
    for k in range(5):
        ang=rng.uniform(0,2*PI); acc.tube([Vector((0,0,.05)),Vector((math.cos(ang)*.5*scale,math.sin(ang)*.5*scale,0)),Vector((math.cos(ang)*.85*scale,math.sin(ang)*.85*scale,0))],.07*scale,mat=BARK,sides=8)
    nb=rng.randint(7,10); clusters=[]
    for li in range(nb):
        ang=2*PI*li/nb+rng.uniform(-.28,.28); Rmax=rng.uniform(1.7,3.2)*scale; rise=rng.uniform(.7,1.8)*scale
        lpts=[]
        for k in range(7):
            t=k/6; rr=.10*scale+(Rmax-.10*scale)*t; zz=trunk_top+rng.uniform(.04,.30)*scale+rise*(.8*t+.2*math.sin(t*PI)) + rng.uniform(-.14,.14)*scale
            lpts.append(Vector((rr*math.cos(ang)+rng.uniform(-.18,.18)*scale,rr*math.sin(ang)+rng.uniform(-.18,.18)*scale,zz)))
        acc.tube(lpts,.045*scale,mat=BARK,sides=8,radii=[.055*scale,.042*scale,.034*scale,.026*scale,.020*scale,.014*scale,.008*scale])
        clusters.append((lpts[-1],ang,lpts[4]))
    # for every branch tip and mid-branch node, fork several short twigs; leaves attach along them in overlapping sprays
    for cen,ang,mid in clusters:
        for t1,(anchor,aa) in enumerate([(cen,ang),(cen,ang+PI)]):
            for tw in range(rng.randint(4,6)):
                th=aa+rng.uniform(-.85,.85); length=rng.uniform(.55,1.15)*scale
                start=anchor+Vector((rng.uniform(-.16,.16)*scale,rng.uniform(-.16,.16)*scale,rng.uniform(-.12,.12)*scale))
                pts=[start]
                for j in range(1,6):
                    f=j/5; pts.append(start+Vector((math.cos(th)*length*f,math.sin(th)*length*f, -.25*f*scale+.35*math.sin(f*PI)*rng.uniform(.4,.9)*scale)))
                acc.tube(pts,.012*scale,mat=BARK,sides=4,radii=[.016*scale,.012*scale,.008*scale,.005*scale,.003*scale,.002*scale])
                for j in range(1,len(pts)):
                    for m in range(rng.randint(6,9)):
                        p=pts[j]+Vector((rng.uniform(-.08,.08)*scale,rng.uniform(-.08,.08)*scale,rng.uniform(-.05,.05)*scale))
                        dirv=Vector((math.cos(th)*rng.uniform(.1,.6)+rng.uniform(-.5,.5), math.sin(th)*rng.uniform(.1,.6)+rng.uniform(-.5,.5), rng.uniform(-.45,.6)))
                        leaf_quad(acc,p,dirv,rng.uniform(.10,.20)*scale,rng.uniform(.070,.115)*scale,leafmat,curl=rng.uniform(-.02,.02))
        # inner canopy spray around mid-branch node to thicken crown
        for sw in range(rng.randint(4,6)):
            th=rng.uniform(0,2*PI); anchor=mid+Vector((rng.uniform(-.25,.25)*scale,rng.uniform(-.25,.25)*scale,rng.uniform(.0,.28)*scale))
            pts=[anchor,anchor+Vector((math.cos(th)*.28*scale,math.sin(th)*.28*scale,.16*scale)),anchor+Vector((math.cos(th)*.55*scale,math.sin(th)*.55*scale,.20*scale))]
            acc.tube(pts,.008*scale,mat=BARK,sides=4,radii=[.012*scale,.009*scale,.006*scale])
            for j in range(1,3):
                for m in range(4):
                    leaf_quad(acc,pts[j]+Vector((rng.uniform(-.08,.08)*scale,rng.uniform(-.08,.08)*scale,rng.uniform(-.05,.05)*scale)),Vector((math.cos(th)*.9+rng.uniform(-.5,.5),math.sin(th)*.9+rng.uniform(-.5,.5),rng.uniform(-.35,.5))),rng.uniform(.10,.20)*scale,rng.uniform(.070,.115)*scale,leafmat)
    return acc.build(bevel=0.0)

def build_bamboo(name, x, y, n=14, height=6.5, seed=5, collection='07_Vegetation'):
    rng=random.Random(seed); acc=MeshAcc(name,(x,y,terrain_z(x,y)),collection,smooth=True)
    for i in range(n):
        bx=rng.uniform(-1.2,1.2); by=rng.uniform(-1.0,1.0); H=rng.uniform(height*.65,height);
        leanx=rng.uniform(-.6,.8); leany=rng.uniform(-.5,.6);
        pts=[];
        for k in range(7):
            t=k/6; pts.append(Vector((bx+leanx*t*t*.6,by+leany*t*t*.55,H*t)))
        acc.tube(pts,0.06,mat=W_BAMB,sides=6,radii=[.075,.07,.06,.055,.05,.042,.035])
        # simple node rings along stalk (little bulges)
        for k in (2,4,5):
            p=pts[k]; acc.torus((p.x,p.y,p.z),.06,.014,axis='Z',mat=W_BAMB,major_seg=8,minor_seg=4)
        # leaf sprays near upper half, fanning diagonally
        for k in range(2,7):
            for s in range(rng.randint(2,4)):
                p=pts[k]+Vector((rng.uniform(-.3,.3),rng.uniform(-.3,.3),rng.uniform(-.15,.1)))
                d=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-.9,-.15))).normalized()
                leaf_quad(acc,p,d,rng.uniform(.26,.46),rng.uniform(.07,.12),LEAF_B,curl=.02)
    return acc.build(bevel=0.0)

def build_reeds(name, x0,x1,y0,y1,count=60,side=1,seed=1,collection='07_Vegetation'):
    rng=random.Random(seed); acc=MeshAcc(name,(0,0,0),collection,smooth=True)
    for i in range(count):
        xx=rng.uniform(x0,x1); yy=side*(abs(y0)+rng.uniform(0,abs(y1-y0))); z=terrain_z(xx,yy)+rng.uniform(-.02,.04)
        h=rng.uniform(.8,1.9); lean=rng.uniform(-.35,.35);
        pts=[];
        for k in range(5):
            t=k/4; pts.append(Vector((xx+lean*t*t*.6+rng.uniform(-.03,.03), yy+rng.uniform(-.05,.05), z+h*t)))
        acc.tube(pts,0.035,mat=REEDPL,sides=5,radii=[.045,.04,.035,.028,.018])
        for k in (2,3,4):
            p=pts[k];
            for m in range(rng.randint(2,3)):
                d=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-.7,.1))).normalized();
                leaf_quad(acc,p+Vector((rng.uniform(-.15,.15),rng.uniform(-.15,.15),0)),d,rng.uniform(.3,.62),rng.uniform(.04,.075),REED_BLADE)
    return acc.build(bevel=0.0)

def build_grass_tufts(name, x0,x1,y0,y1,count=160,seed=1,collection='07_Vegetation'):
    rng=random.Random(seed); acc=MeshAcc(name,(0,0,0),collection,smooth=True)
    for i in range(count):
        cx=rng.uniform(x0,x1); cy=rng.uniform(y0,y1); z=terrain_z(cx,cy);
        for b in range(rng.randint(5,10)):
            ang=rng.uniform(0,2*PI); off=rng.uniform(0,.22); h=rng.uniform(.14,.42);
            p0=(cx+off*math.cos(ang), cy+off*math.sin(ang), z+0.01)
            d=Vector((math.cos(ang)*rng.uniform(.1,.5), math.sin(ang)*rng.uniform(.1,.5), 1.0)).normalized()
            leaf_quad(acc,Vector(p0)+d*h*.5,d,h,rng.uniform(.02,.055)*1.55,GRASS_V,curl=rng.uniform(-.04,.04))
    return acc.build(bevel=0.0)

def build_ground_wear():
    """Puddles/mud slicks and straw/sherd/twig litter on roads, plazas and thresholds: breaks pristine game surfaces."""
    pud=MeshAcc('GROUND_Puddles_MudSlicks',(0,0,0),'00_Terrain',smooth=True); rg=random.Random(9721)
    places=[(-274,-19.05,.55,.28,.040),(-261,-19.35,.72,.34,.042),(-251,-19.05,.40,.22,.040),(-236,-19.46,.62,.30,.041),(-205,-19.0,.58,.25,.040),
            (-39,-23.2,.55,.30,.041),(-33,-23.8,.42,.24,.040),(-25,-23.3,.65,.36,.042),(-19.7,-23.6,.35,.18,.040),
            (16,22.4,.55,.30,.041),(29,22.8,.60,.28,.041),(41,22.3,.45,.24,.041),(52,22.9,.5,.25,.040),(73,22.8,.6,.3,.041),(90,23.3,.4,.2,.041),
            (112,22.6,.65,.32,.041),(128,22.9,.45,.21,.041),(146,22.5,.55,.27,.040),(174,24.5,.5,.22,.040),(195,22.9,.65,.30,.041),
            (222,22.7,.55,.25,.067),(242,23.4,.5,.22,.067),(258,23.9,.45,.22,.067),
            (-17,-24.8,.6,.28,.051),(4,-24.2,.5,.25,.051),(28,-24.0,.6,.3,.051),(50,-24.8,.7,.32,.052),(5,-29.0,.5,.2,.060),(-22,-27.7,.4,.17,.060),(33,-28.5,.5,.22,.060),
            (-185,-17.0,.5,.22,.038),(-150,24.8,.6,.25,.041),(-100,-18.2,.5,.22,.038)]
    for k,(x,y,rx,ry,zz) in enumerate(places):
        pud.ellipsoid((x,y,zz),(rx,ry,.0075),'WATER_PUDDLE',nu=16,nv=5,seed=k+5,wobble=.11)
        # shallow rim of wet mud around each puddle (no perfect round edge)
        pud.ellipsoid((x,y,zz-.003),(rx*1.25,ry*1.25,.006),'H_MUDSTAIN',nu=12,nv=4,seed=k+91,wobble=.12)
    for k in range(34):
        if k<20: x=rg.uniform(-318,-185); y=-19.1+rg.uniform(-2.4,2.4)
        elif k<28: x=rg.uniform(-44,198); y=-23.5+rg.uniform(-2.6,2.6)
        else: x=rg.uniform(12,198); y=23.5+rg.uniform(-2.6,2.6)
        pud.ellipsoid((x,y,.039),(rg.uniform(.25,.85),rg.uniform(.12,.38),.006),'H_MUDSTAIN' if rg.random()<.6 else DAMP,nu=12,nv=4,seed=k+40,wobble=.12)
    pud.build(bevel=0.0)
    lit=MeshAcc('GROUND_StrawAndDebris',(0,0,0),'00_Terrain',smooth=True); rg2=random.Random(9743)
    spots=[(-35,-22.4),(-23,-21.7),(-19,-20.4),(13.6,22.6),(23,22.1),(29,21.9),(44,22.2),(112,22.6),(150,22.4),(188,22.3),(-12,-18.8),(4,-21.9),(30,-22.2),(4,-34.6)]
    for k,(x,y) in enumerate(spots):
        for j in range(rg2.randint(4,7)):
            xx=x+rg2.uniform(-.8,.8); yy=y+rg2.uniform(-.7,.7); kind=rg2.random()
            if kind<.45:
                ang=rg2.uniform(-PI,PI); L=rg2.uniform(.12,.34)
                lit.tube([Vector((xx-L*.5*math.cos(ang),yy-L*.5*math.sin(ang),.048)),Vector((xx+L*.5*math.cos(ang),yy+L*.5*math.sin(ang),.050))],.006,mat=THATCH,sides=4)
            elif kind<.75:
                lit.box((xx,yy,.049),(rg2.uniform(.05,.14),rg2.uniform(.03,.08),.012),rot=(0,0,rg2.uniform(-70,70)),mat=CRED if rg2.random()<.6 else CWHT)
            else:
                lit.box((xx,yy,.047),(rg2.uniform(.18,.42),.025,.010),rot=(0,0,rg2.uniform(-70,70)),mat=BARK if rg2.random()<.5 else W_AGE_X)
    lit.build(bevel=0.0)

def build_landscape():
    print('LANDSCAPE: terrain, river, roads, shores, fields, vegetation')
    build_terrain()
    build_water_surface()
    # explicit foam/ripple plates removed: they read as glowing cyan rectangular slabs on the waterline; wet reflections now come from the water shader alone
    build_shore_embankment()
    # primary road ribbons (packed-earth carriage/cart streets)
    build_road_strip('ROAD_RuralSouth', -330.0, -48.0, -19.1, 5.8, z0=0.034)
    build_road_strip('ROAD_SouthMarket', -48.0, 203.0, -23.5, 8.5, z0=0.034)
    build_road_strip('ROAD_NorthMarket', 10.0, 203.0, 23.5, 8.5, z0=0.034)
    build_road_strip('ROAD_GateApproach', 203.0, 206.0, 23.5, 8.2, z0=0.040, ruts=False)
    build_road_strip('ROAD_InnerCity', 206.0, 345.0, 23.5, 8.5, z0=0.034)
    build_road_strip('ROAD_SouthEast', 203.0, 335.0, -23.5, 8.2, z0=0.034)
    build_road_strip('ROAD_RuralNorthPath', -260.0, -90.0, 18.2, 3.4, z0=0.034)
    # stone-paved bridgehead plazas and wharves
    build_stone_paving('PLAZA_BridgeNorth', -11.5, 11.5, 14.0, 29.5, z0=0.055)
    build_stone_paving('PLAZA_BridgeSouth', -11.5, 11.5, -29.5, -14.0, z0=0.055)
    build_stone_paving('QUAY_NorthWharf', -72.0, 58.0, 10.9, 16.35, z0=0.062, slab=(.75,.95))
    build_stone_paving('QUAY_SouthWharf', -70.0, 56.0, -16.35, -10.9, z0=0.062, slab=(.75,.95))
    build_stone_paving('PAVE_GateStreet', 186.0, 218.0, 19.8, 27.2, z0=0.052, slab=(.70,.8))
    build_stone_paving('PAVE_InnerPlaza', 220.0, 238.0, 19.8, 27.2, z0=0.052, slab=(.62,.75))
    # rural field plots
    build_field('FIELD_South_01', -300.0, -272.0, -56.0, -36.0, 21)
    build_field('FIELD_South_02', -252.0, -226.0, -68.0, -44.0, 22)
    build_field('FIELD_South_03', -218.0, -190.0, -64.0, -42.0, 23)
    build_field('FIELD_North_01', -292.0, -248.0, 34.0, 60.0, 24)
    build_field('FIELD_North_02', -232.0, -190.0, 34.0, 60.0, 25)
    build_field('FIELD_SouthEast_01', 242.0, 322.0, -116.0, -93.0, 26)
    # vegetation: willows dominating the river corridor, orchard trees, bamboo, reeds, grass
    willow_places=[
        (-282,-15.6,9.2),(-262,16.2,8.2),(-246,-15.2,10.2),(-230,16.4,8.4),(-212,-15.3,9.6),(-196,16.3,7.9),
        (-178,-15.4,9.8),(-162,16.2,8.5),(-146,-15.2,9.4),(-128,16.0,8.2),(-112,-15.4,9.4),(-96,16.0,8.9),
        (-73,-16.3,9.2),(-62,16.4,8.3),(-34,11.9,8.8),(-21.0,-13.8,8.8),(12.5,11.9,9.2),(24,11.9,8.0),
        (56,11.9,7.6),(86,-11.9,7.8),(118,11.9,8.2),(152,-11.9,8.4),(176,11.9,7.6),(194,-11.9,8.0),
    ]
    for i,(xx,yy,hh) in enumerate(willow_places):
        # keep trees clear of the bridge ramp corridor
        # south-bank roadside willows are smaller/narrower: prevents giant foreground leaf cards at C1/C2 camera height
        build_willow('VEG_Willow_%02d'%(i+1), xx, yy, height=hh, scale=(.64 if yy<0 else .88), seed=300+i)
    # farmstead orchard / peach and broadleaf trees
    for i,(xx,yy,hh,kind) in enumerate([(-248,-29.5,6.2,'peach'),(-226,-36.0,6.8,'peach'),(-198,-31.0,7.4,'broad'),(-118,-26.5,7.0,'broad'),(-125,26.0,7.4,'broad'),(-240,30.0,5.6,'peach'),(-285,28.5,6.4,'broad')]):
        build_broadleaf('VEG_Orchard_%02d'%(i+1), xx, yy, height=hh, scale=1.0, seed=410+i, kind=kind)
    # courtyard/backblock trees in the city and residential lanes
    for i,(xx,yy,hh) in enumerate([(23,43,6.5),(49,45,7.2),(78,47,6.8),(108,42,7.0),(137,49,6.4),(168,45,6.8),(198,44,6.4),(236,45,7.4),(265,49,6.7),(300,42,7.2),(322,53,6.5),(58,-38,6.6),(105,-39,7.0),(146,-42,6.8),(185,-38,6.7),(230,-41,7.2),(285,-36,6.8),(35,75,6.0),(62,73,6.4),(135,72,6.6),(155,86,6.2),(95,91,6.5),(185,88,6.3),(260,-48,6.5),(297,-48,6.8),(225,-62,6.2),(320,-60,6.0),(255,-80,6.4),(312,-80,6.5)]):
        build_broadleaf('VEG_Courtyard_%02d'%(i+1), xx, yy, height=hh, scale=1.0, seed=520+i, kind='green')
    for i,(xx,yy,n,hh) in enumerate([(-212,-26.0,11,5.3),(-166,24.5,14,6.2),(36.5,47.4,10,4.6),(124.5,47.3,14,5.6),(242.8,47.6,12,5.2)]):
        build_bamboo('VEG_Bamboo_%02d'%(i+1), xx, yy, n=n, height=hh, seed=600+i)
    # outer-field tree cover: orchards, hedgerow trees and scrub groves break the bare-pasture read in wide shots
    outer_trees=[(-321,40,7.2),(-312,55,6.8),(-288,47,7.5),(-269,41,6.4),(-251,56,7.0),(-232,42,6.6),(-213,48,8.0),(-171,44,7.5),(-142,38,6.5),(-112,32,7.8),(-84,38,6.2),(-67,38,9.2),(-48,39,7.0),(-28,39,6.5),(4,38,7.2),
            (-314,-46,6.2),(-296,-48,7.4),(-277,-48,6.8),(-257,-38,6.3),(-236,-46,7.6),(-217,-52,6.5),(-199,-52,7.1),(-176,-44,6.4),(-153,-39,7.5),(-128,-36,6.2),(-100,-43,7.0),(-76,-36,6.6),(-49,-42,7.4),
            (212,100,7.2),(240,101,6.8),(268,102,7.6),(298,98,6.4),(335,34,6.0),(288,35,6.8),(210,-33,6.4),(246,-32,7.0),(282,-32,6.3),(318,-30,6.8),(252,-100,6.8),(288,-104,7.5),(322,-98,6.2)]
    for i,(xx,yy,hh) in enumerate(outer_trees):
        build_broadleaf('VEG_Outskirts_%02d'%(i+1), xx, yy, height=hh, scale=1.0, seed=770+i, kind='green')
    # hedgerow / scrub cover along field margins so wide farmland has real irregular tree cover, not bare swathes
    for i,(xx,yy,hh) in enumerate([(-305,-32,5.2),(-288,-34,5.6),(-275,-32,5.1),(-262,-36,5.4),(-248,-32,4.9),(-228,-34,5.3),(-210,-34,5.0),(-185,-36,5.5),(-350,28,6.2),(-345,52,5.6),(-300,70,5.2),(-230,72,5.8),(-198,86,5.4),(-160,90,5.2),(-130,102,5.6),(-100,94,5.0),(236,116,5.4),(278,120,5.0),(316,118,5.6),(340,108,4.9),(236,-116,5.3),(268,-118,5.0),(305,-120,5.5),(340,-108,5.1)]):
        build_broadleaf('VEG_Hedgerow_%02d'%(i+1), xx, yy, height=hh, scale=1.0, seed=880+i, kind='green')
    for i,(xx,yy,n,hh) in enumerate([(-316,35,10,5.0),(-245,-58,13,5.8),(65,-32,9,4.8),(268,-108,14,5.8),(185,102,11,5.4)]):
        build_bamboo('VEG_BambooGrove_%02d'%(i+1), xx, yy, n=n, height=hh, seed=720+i)
    # small orchard rows on outer farm plots
    for i,(xx,yy,hh) in enumerate([(-305,39,5.4),(-293,42,5.8),(-281,39,5.2),(-267,46,5.6),(-252,49,5.3),(-225,-53,5.2),(-212,-56,5.6),(-199,-58,5.1),(-182,-55,5.5),(-160,-50,5.4)]):
        build_broadleaf('VEG_OrchardRow_%02d'%(i+1), xx, yy, height=hh, scale=1.0, seed=810+i, kind='peach' if i%3==0 else 'green')
    build_reeds('VEG_Reeds_SouthRural', -200,-112,-11.0,-10.45,34,side=-1,seed=701)
    build_reeds('VEG_Reeds_NorthRural', -180,-92,-10.45,-11.0,28,side=1,seed=702)
    build_reeds('VEG_Reeds_SouthDock', -60,-48,-11.05,-10.5,12,side=-1,seed=703)
    build_reeds('VEG_Reeds_NorthEast', 96,132,10.5,11.05,24,side=1,seed=704)
    build_grass_tufts('VEG_Grass_RuralRoad', -310,-150,-24.0,-15.5,360,seed=811)
    build_grass_tufts('VEG_Grass_NorthFields', -150,-86,20.0,36.5,180,seed=812)
    build_grass_tufts('VEG_Grass_SouthFields', 18,120,-35.0,-16.8,220,seed=813)
    build_grass_tufts('VEG_Grass_InnerCity', 240,338,-34.0,-5.0,200,seed=814)
    build_grass_tufts('VEG_Grass_SouthEast', 205,338,-102.0,-30.0,240,seed=815)
    build_grass_tufts('VEG_Grass_BackNorthEast', 190,215,40.0,100.0,120,seed=816)
    build_grass_tufts('VEG_Grass_EastFields', 215,360,18.0,108.0,140,seed=817)
    build_grass_tufts('VEG_Grass_Wild_Fields', -335,-160,22.0,64.0,280,seed=818)
    build_grass_tufts('VEG_Grass_Wild_South', -335,-150,-110.0,-30.0,320,seed=819)
    build_grass_tufts('VEG_Grass_Wild_East', 180,360,-110.0,-28.0,260,820)
    build_ground_wear()
    for i,(x0,x1,y0,y1,ct,sd,side) in enumerate([(-350,-230,-11.05,-9.8,34,851,-1),(-350,-230,9.8,11.05,30,852,1),(140,235,-11.05,-9.8,26,853,-1),(140,235,9.8,11.05,24,854,1)]):
        build_reeds('VEG_ReedsOuter_%02d'%(i+1),x0,x1,y0,y1,ct,side=side,seed=sd)
    print('LANDSCAPE DONE')
