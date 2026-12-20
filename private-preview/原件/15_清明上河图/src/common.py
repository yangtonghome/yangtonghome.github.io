# common.py -- geometry, PBR material, sign & rig helpers for the Bianjing world
import bpy, bmesh, math, os, json, random, time
from mathutils import Vector, Matrix, Euler
PI = math.pi
PROJECT_DIR = '/Users/yang/Downloads/清明上河图'
ASSET_DIR = os.path.join(PROJECT_DIR, 'assets')
SIGN_DIR = os.path.join(ASSET_DIR, 'signs')
FPS = 24
FRAME_START = 1
FRAME_END = 1440
RIVER_HALF = 10.5
WATER_Z = -0.85

COLLS = {}
ENABLE_BEVEL = False  # BM_mesh_bevel in Blender 5.3 crashes on our dense multi-shell procedural meshes; chamfers handled by geometry/optics instead
ANIM_STATE = {'cloths': [], 'boats': [], 'smoke': [], 'leaves': [], 'lamps': [], 'water': None, 'clouds': None}
SG_EVENTS = []
def coll(name):
    if name in COLLS: return COLLS[name]
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    COLLS[name] = c
    return c

def root_scene():
    return bpy.context.scene

def _new_pbr(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location=(420,0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location=(120,0)
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m, nt, bsdf

def _bsdf_set(bsdf, key, val):
    if key in bsdf.inputs:
        try: bsdf.inputs[key].default_value = val
        except Exception: pass

def _rgba(c):
    if len(c)==3: return (c[0],c[1],c[2],1.0)
    return tuple(c)

def noise_mat(name, stops, sc=(1.0,1.0,1.0), nscale=5.0, detail=5.0, nrough=0.55, distortion=0.0,
              rlo=0.5, rhi=0.9, rsc=4.0, bscale=24.0, bstr=0.22, bdist=0.01, bsc=(1.0,1.0,1.0),
              mscale=None, mstr=None, mdist=None, metallic=0.0, coat=0.0, sheen=0.0, ior=1.45, spec=0.5,
              aniso=0.0, coat_rough=0.12, noise_dimensions='3D'):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, bsdf = _new_pbr(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location=(-900,150)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location=(-720,150)
    mp.inputs['Scale'].default_value = sc
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.location=(-520,260)
    n1.noise_dimensions = noise_dimensions
    n1.inputs['Scale'].default_value = nscale
    n1.inputs['Detail'].default_value = detail
    n1.inputs['Roughness'].default_value = nrough
    n1.inputs['Distortion'].default_value = distortion
    nt.links.new(mp.outputs['Vector'], n1.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location=(-300,260)
    cr = ramp.color_ramp; cr.interpolation = 'LINEAR'
    cr.elements[0].position = stops[0][0]; cr.elements[0].color = _rgba(stops[0][1])
    cr.elements[1].position = stops[-1][0]; cr.elements[1].color = _rgba(stops[-1][1])
    for pos, col in stops[1:-1]:
        e = cr.elements.new(pos); e.color = _rgba(col)
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    # --- aging overlay: large-scale grime, soot and damp staining breaking the clean procedural ramp
    gm = nt.nodes.new('ShaderNodeMapping'); gm.location=(-720,90); gm.inputs['Scale'].default_value=(sc[0]*2.15,sc[1]*2.15,sc[2]*2.15)
    nt.links.new(tc.outputs['Object'], gm.inputs['Vector'])
    gn = nt.nodes.new('ShaderNodeTexNoise'); gn.location=(-540,110); gn.noise_dimensions='3D'; gn.inputs['Scale'].default_value=nscale*1.65; gn.inputs['Detail'].default_value=6.5; gn.inputs['Roughness'].default_value=.72; gn.inputs['Distortion'].default_value=.55
    nt.links.new(gm.outputs['Vector'], gn.inputs['Vector'])
    gmap = nt.nodes.new('ShaderNodeMapRange'); gmap.location=(-320,110); gmap.inputs['From Min'].default_value=.46; gmap.inputs['From Max'].default_value=.86; gmap.inputs['To Min'].default_value=0.0; gmap.inputs['To Max'].default_value=1.0; gmap.clamp=True
    nt.links.new(gn.outputs['Fac'], gmap.inputs['Value'])
    gmul = nt.nodes.new('ShaderNodeMath'); gmul.location=(-150,110); gmul.operation='MULTIPLY'; gmul.inputs[1].default_value=.42
    nt.links.new(gmap.outputs['Result'], gmul.inputs[0])
    dbase=stops[0][1]; pat=tuple(max(.0,min(.25,c*.55+.022)) for c in dbase)+ (1.0,)
    patina = nt.nodes.new('ShaderNodeMixRGB'); patina.location=(-70,210); patina.blend_type='MIX'; patina.inputs['Color2'].default_value=_rgba(pat)
    nt.links.new(ramp.outputs['Color'], patina.inputs['Color1']); nt.links.new(gmul.outputs[0], patina.inputs['Fac'])
    nt.links.new(patina.outputs['Color'], bsdf.inputs['Base Color'])
    # roughness variation
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.location=(-520,40)
    n2.noise_dimensions = '3D'; n2.inputs['Scale'].default_value = nscale*rsc
    n2.inputs['Detail'].default_value = 3.0; n2.inputs['Roughness'].default_value = 0.55
    nt.links.new(mp.outputs['Vector'], n2.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location=(-150,40)
    mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 1.0
    mr.inputs['To Min'].default_value = rlo; mr.inputs['To Max'].default_value = rhi
    nt.links.new(n2.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    # bump chain (coarse then micro)
    m_b = nt.nodes.new('ShaderNodeMapping'); m_b.location=(-700,-180)
    m_b.inputs['Scale'].default_value = bsc
    nt.links.new(tc.outputs['Object'], m_b.inputs['Vector'])
    nb = nt.nodes.new('ShaderNodeTexNoise'); nb.location=(-500,-180)
    nb.noise_dimensions = '3D'; nb.inputs['Scale'].default_value = bscale
    nb.inputs['Detail'].default_value = 4.0; nb.inputs['Roughness'].default_value = 0.62
    nt.links.new(m_b.outputs['Vector'], nb.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.location=(-80,-160)
    bump.inputs['Strength'].default_value = bstr; bump.inputs['Distance'].default_value = bdist
    nt.links.new(nb.outputs['Fac'], bump.inputs['Height'])
    prev_norm = bump.outputs['Normal']
    if mscale is not None and mstr is not None:
        m_m = nt.nodes.new('ShaderNodeMapping'); m_m.location=(-700,-360)
        m_m.inputs['Scale'].default_value = tuple(mscale)
        nt.links.new(tc.outputs['Object'], m_m.inputs['Vector'])
        nm = nt.nodes.new('ShaderNodeTexNoise'); nm.location=(-500,-360)
        nm.noise_dimensions = '3D'; nm.inputs['Scale'].default_value = 1.0
        nm.inputs['Detail'].default_value = 3.0; nm.inputs['Roughness'].default_value = 0.6
        nt.links.new(m_m.outputs['Vector'], nm.inputs['Vector'])
        bump2 = nt.nodes.new('ShaderNodeBump'); bump2.location=(20,-340)
        bump2.inputs['Strength'].default_value = mstr; bump2.inputs['Distance'].default_value = mdist or 0.002
        nt.links.new(nm.outputs['Fac'], bump2.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bump2.inputs['Normal'])
        prev_norm = bump2.outputs['Normal']
    # --- fine-grain micro bump layer: pores, hairline scratches and spalled surface grain visible at 4K grazing light
    fm = nt.nodes.new('ShaderNodeMapping'); fm.location=(-700,-520)
    fm.inputs['Scale'].default_value = tuple(float(x)*5.6 for x in bsc)
    nt.links.new(tc.outputs['Object'], fm.inputs['Vector'])
    fn = nt.nodes.new('ShaderNodeTexNoise'); fn.location=(-500,-520)
    fn.noise_dimensions='3D'; fn.inputs['Scale'].default_value=bscale*2.8; fn.inputs['Detail'].default_value=5.0; fn.inputs['Roughness'].default_value=.68; fn.inputs['Distortion'].default_value=.25
    nt.links.new(fm.outputs['Vector'], fn.inputs['Vector'])
    fb = nt.nodes.new('ShaderNodeBump'); fb.location=(140,-500)
    fb.inputs['Strength'].default_value=.19; fb.inputs['Distance'].default_value=.0035
    nt.links.new(fn.outputs['Fac'], fb.inputs['Height']); nt.links.new(prev_norm, fb.inputs['Normal']); nt.links.new(fb.outputs['Normal'], bsdf.inputs['Normal'])
    _bsdf_set(bsdf, 'Metallic', metallic); _bsdf_set(bsdf, 'IOR', ior); _bsdf_set(bsdf, 'Specular IOR Level', spec)
    _bsdf_set(bsdf, 'Coat Weight', coat); _bsdf_set(bsdf, 'Coat Roughness', coat_rough)
    _bsdf_set(bsdf, 'Sheen Weight', sheen); _bsdf_set(bsdf, 'Anisotropic', aniso)
    return m

def cloth_mat(name, stops, sc=(1.0,1.0,1.0), nscale=4.0, rlo=0.72, rhi=0.92, sheen=0.45, spec=0.35,
              weave_scale=36.0, weave_str=0.28, weave_dist=0.0022, weave_rough=0.45, detail=5, distortion=0.5,
              coat=0.0, ior=1.45):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, bsdf = _new_pbr(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location=(-950,140)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location=(-770,140); mp.inputs['Scale'].default_value=sc
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.location=(-560,280)
    n1.noise_dimensions='3D'; n1.inputs['Scale'].default_value=nscale; n1.inputs['Detail'].default_value=detail; n1.inputs['Roughness'].default_value=0.6; n1.inputs['Distortion'].default_value=distortion
    nt.links.new(mp.outputs['Vector'], n1.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location=(-330,280); cr=ramp.color_ramp; cr.interpolation='LINEAR'
    cr.elements[0].position=stops[0][0]; cr.elements[0].color=_rgba(stops[0][1]); cr.elements[1].position=stops[-1][0]; cr.elements[1].color=_rgba(stops[-1][1])
    for pos,col in stops[1:-1]: e=cr.elements.new(pos); e.color=_rgba(col)
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.location=(-560,70); n2.noise_dimensions='3D'; n2.inputs['Scale'].default_value=nscale*5; n2.inputs['Detail'].default_value=3.0
    nt.links.new(mp.outputs['Vector'], n2.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location=(-180,70); mr.inputs['To Min'].default_value=rlo; mr.inputs['To Max'].default_value=rhi; nt.links.new(n2.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    # woven warp/weft bump: Voronoi cellular + wave diagonal, combined via Math ADD
    mw = nt.nodes.new('ShaderNodeMapping'); mw.location=(-760,-200); mw.inputs['Scale'].default_value=(weave_scale, weave_scale, weave_scale); nt.links.new(tc.outputs['Object'], mw.inputs['Vector'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.location=(-560,-200); vor.voronoi_dimensions='3D'; vor.feature='DISTANCE_TO_EDGE'; vor.distance='EUCLIDEAN'; vor.inputs['Scale'].default_value=1.0; vor.inputs['Randomness'].default_value=0.35; nt.links.new(mw.outputs['Vector'], vor.inputs['Vector'])
    bw = nt.nodes.new('ShaderNodeTexWave'); bw.location=(-560,-420); bw.wave_type='BANDS'; bw.bands_direction='DIAGONAL'; bw.wave_profile='SIN'; bw.inputs['Scale'].default_value=1.0; bw.inputs['Distortion'].default_value=1.2; bw.inputs['Detail'].default_value=2.5; bw.inputs['Detail Scale'].default_value=2.2; nt.links.new(mw.outputs['Vector'], bw.inputs['Vector'])
    addh = nt.nodes.new('ShaderNodeMath'); addh.location=(-340,-270); addh.operation='ADD'; addh.inputs[1].default_value=0.55; nt.links.new(vor.outputs['Distance'], addh.inputs[0]); nt.links.new(bw.outputs['Fac'], addh.inputs[1])
    wscale = nt.nodes.new('ShaderNodeMath'); wscale.location=(-200,-270); wscale.operation='MULTIPLY'; wscale.inputs[1].default_value=0.5; nt.links.new(addh.outputs[0], wscale.inputs[0])
    bump = nt.nodes.new('ShaderNodeBump'); bump.location=(-30,-230); bump.inputs['Strength'].default_value=weave_str; bump.inputs['Distance'].default_value=weave_dist; nt.links.new(wscale.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    _bsdf_set(bsdf,'Sheen Weight',sheen); _bsdf_set(bsdf,'Sheen Roughness',0.45); _bsdf_set(bsdf,'Specular IOR Level',spec); _bsdf_set(bsdf,'Coat Weight',coat); _bsdf_set(bsdf,'IOR',ior)
    return m

def emissive_mat(name, base, color, strength, rough=0.45, metallic=0.0):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, bsdf = _new_pbr(name)
    bsdf.inputs['Base Color'].default_value = _rgba(base); bsdf.inputs['Roughness'].default_value=rough
    _bsdf_set(bsdf,'Emission Color', _rgba(color)); _bsdf_set(bsdf,'Emission Strength', strength); _bsdf_set(bsdf,'Metallic', metallic)
    return m

def image_mat(name, path, cloth=False, sheen=0.20, spec=0.35, bump=0.15, tint_rough=(0.45,0.75)):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, bsdf = _new_pbr(name)
    img = bpy.data.images.load(path, check_existing=True)
    try: img.colorspace_settings.name = 'sRGB'
    except Exception: pass
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.location=(-520,240); tex.image=img; tex.interpolation='Linear'; tex.extension='EXTEND'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bw = nt.nodes.new('ShaderNodeRGBToBW'); bw.location=(-280,240); nt.links.new(tex.outputs['Color'], bw.inputs['Color'])
    bumpn = nt.nodes.new('ShaderNodeBump'); bumpn.location=(-80,200); bumpn.inputs['Strength'].default_value=bump; bumpn.inputs['Distance'].default_value=0.0025; nt.links.new(bw.outputs[0], bumpn.inputs['Height']); nt.links.new(bumpn.outputs['Normal'], bsdf.inputs['Normal'])
    # roughness variation via UV-space noise
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location=(-700,-60)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.location=(-510,-60); n.inputs['Scale'].default_value=12.0; n.inputs['Detail'].default_value=4.0; n.inputs['Roughness'].default_value=0.6; nt.links.new(tc.outputs['UV'], n.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location=(-190,-50); mr.inputs['To Min'].default_value=tint_rough[0]; mr.inputs['To Max'].default_value=tint_rough[1]; nt.links.new(n.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    _bsdf_set(bsdf,'Sheen Weight', sheen if cloth else 0.0); _bsdf_set(bsdf,'Sheen Roughness',0.4); _bsdf_set(bsdf,'Specular IOR Level', spec)
    return m

def atmo_mat(name, path, emit_strength=0.10):
    """Alpha-hashed photographic billboard material for steam/smoke wisps and haze banks (not a volume)."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, bsdf = _new_pbr(name)
    img = bpy.data.images.load(path, check_existing=True)
    try: img.colorspace_settings.name='sRGB'
    except Exception: pass
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image=img; tex.interpolation='Linear'; tex.extension='CLIP'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if 'Alpha' in bsdf.inputs: nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    _bsdf_set(bsdf,'Roughness',.96); _bsdf_set(bsdf,'Specular IOR Level',.0); _bsdf_set(bsdf,'Sheen Weight',.0)
    _bsdf_set(bsdf,'Emission Color',(1.0,1.0,1.0,1.0)); _bsdf_set(bsdf,'Emission Strength',emit_strength)
    try: m.surface_render_method='BLENDED'
    except Exception: pass
    try: m.blend_method='BLENDED'; m.use_transparency_overlap=True
    except Exception: pass
    try: m.alpha_threshold=.05
    except Exception: pass
    return m

def foliage_mat(name, path):
    """RGBA cutout cards for leaves/reeds/grass: atlas tile mapped by UVs, alpha shadowing, muted PBR foliage."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, bsdf = _new_pbr(name)
    img = bpy.data.images.load(path, check_existing=True)
    try: img.colorspace_settings.name='sRGB'
    except Exception: pass
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.location=(-480,180); tex.image=img; tex.interpolation='Linear'; tex.extension='CLIP'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if 'Alpha' in bsdf.inputs:
        nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    _bsdf_set(bsdf,'Roughness',.62); _bsdf_set(bsdf,'Specular IOR Level',.22); _bsdf_set(bsdf,'Sheen Weight',.22); _bsdf_set(bsdf,'Sheen Roughness',.45)
    # soft backlit-leaf translucency: leaf albedo also feeds weak emission so shaded foliage keeps muted green/pink colour rather than black sticks
    try:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color']); _bsdf_set(bsdf,'Emission Strength',.32)
    except Exception: pass
    # EEVEE/Cycles alpha cutout setup (Blender 5.3 uses surface_render_method DITHERED for alpha hash)
    try: m.surface_render_method='BLENDED'
    except Exception: pass
    try: m.blend_method='BLENDED'; m.use_transparency_overlap=False
    except Exception: pass
    try: m.alpha_threshold=.35
    except Exception: pass
    return m

def printed_mat(name, path):
    """RGBA woodblock-print cutout for hanging/folded paper goods: photographic sheet albedo + frayed alpha edges."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, bsdf = _new_pbr(name)
    img = bpy.data.images.load(path, check_existing=True)
    try: img.colorspace_settings.name='sRGB'
    except Exception: pass
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image=img; tex.interpolation='Linear'; tex.extension='CLIP'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if 'Alpha' in bsdf.inputs: nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    _bsdf_set(bsdf,'Roughness',.78); _bsdf_set(bsdf,'Specular IOR Level',.22); _bsdf_set(bsdf,'Sheen Weight',.10)
    try: m.surface_render_method='BLENDED'
    except Exception: pass
    try: m.blend_method='BLENDED'; m.use_transparency_overlap=False
    except Exception: pass
    return m

# ---- material palette ----
W_DARK_X = 'W_DarkGrainX'; W_DARK_Z = 'W_DarkGrainZ'; W_AGE_X = 'W_WeatheredX'; W_AGE_Z = 'W_WeatheredZ'
W_RED_X = 'W_RedLacquerX'; W_RED_Z = 'W_RedLacquerZ'; W_PALE_X = 'W_PaleTimberX'; W_PALE_Z = 'W_PaleTimberZ'
W_BAMB = 'W_Bamboo'; W_BOAT = 'W_BoatTimber'; W_DECK = 'W_DeckPlanking'; W_FENCE = 'W_FenceRails'
TILE = 'TILE_GREY'; TILE_OLD = 'TILE_OLD'; TILE_RIDGE = 'TILE_RIDGECAP'; TILE_MOSS = 'TILE_MOSSY'; THATCH = 'THATCH_Straw'; REED = 'REED_WovenMat'
STONE = 'ST_StoneBlocks'; STONE_W = 'ST_StoneWarm'; STONE_MOSS = 'ST_MossyStone'; PAVE = 'ST_PavingSlabs'; BRICK = 'BR_FiredBrick'; MORTAR = 'BR_Mortar'; GRAVEL = 'ST_Gravel'
EARTH = 'EAR_EarthRoad'; FIELD = 'EAR_EarthField'; DAMP = 'EAR_DampMud'; DAUB = 'EAR_ClayDaub'; CROP = 'EAR_CROP_ROWS'; GRASS = 'EAR_GrassGround'; RAMMED = 'PL_RammedEarth'
LIME = 'PL_WhiteLime'; OCHRE = 'PL_OchrePlaster'; WEATH = 'PL_Weathered'; GREYPL = 'PL_GreyPlaster'; REDWASH = 'PL_RedWash'; FRESHL = 'PL_FreshLime'
IRON = 'MET_IronDark'; RUST = 'MET_IronRust'; BRONZE = 'MET_Bronze'; BRASS = 'MET_BrassDull'; PEWTER = 'MET_Pewter'
CELADON = 'CER_Celadon'; CWHT = 'CER_WhiteGlaze'; CSTONE = 'CER_Stoneware'; CRED = 'CER_RedClay'; CBLUE = 'CER_BlueGlaze'; CSEAL = 'CER_SealBrown'
FD_BUN = 'FD_Bun'; FD_BREAD = 'FD_Bread'; FD_MEAT = 'FD_Meat'; FD_FISH = 'FD_Fish'; FD_ORANGE = 'FD_FruitOrange'; FD_GREEN = 'FD_GreenVeg'; FD_RICE='FD_Rice'; FD_GRAIN='FD_GrainPile'; FD_SPICE='FD_Spice'; FD_SOUP='FD_Soup'; FD_PASTE='FD_Paste'
CL_RED = 'CL_MADDER'; CL_INDIGO = 'CL_Indigo'; CL_OCHRE = 'CL_Ochre'; CL_HEMP = 'CL_Hemp'; CL_JADE = 'CL_Jade'; CL_VERM = 'CL_Vermilion'; CL_FADED = 'CL_FadedRose'; CL_WHT = 'CL_Offwhite'; CL_DARK = 'CL_DarkBlue'; CL_GREY = 'CL_GreyLinen'
SAIL = 'CL_SailCanvas'; SACK = 'CL_BurlapSack'; ROPE = 'CL_HempRope'; LEATHER = 'LE_MaterialBrown'; REED_CLOTH='CL_ReedCloth'
EM_AMB = 'EM_LanternAmber'; EM_RED = 'EM_LanternRed'; EM_IVORY = 'EM_LanternIvory'; EM_WIN = 'EM_InteriorWarm'; EM_EMBER = 'EM_GlowingEmbers'; EM_CANDLE = 'EM_CandleFlame'
BARK = 'VEG_Bark'; LEAF_W = 'VEG_WillowLeaf'; LEAF_G = 'VEG_GreenLeaf'; LEAF_B = 'VEG_BambooLeaf'; BLOSSOM = 'VEG_PeachBlossom'; REEDPL = 'VEG_ReedStem'; REED_BLADE = 'VEG_ReedBlade'; GRASS_V = 'VEG_GrassBlade'; WATER = 'WATER_BianRiver'; FOG = 'ATMOS_MistVolume'; SKY = 'World'

MAT_ALIASES = {
 'CL_FADED':'CL_FADEDROSE','CL_RED':'CL_MADDER','CL_WHT':'CL_OFFWHITE','CL_DARK':'CL_DARKBLUE','CL_VERM':'CL_VERMILION','CL_GREY':'CL_GREYLINEN',
 'SACK':'CL_BURLAPSACK','ROPE':'CL_HEMPROPE','SAIL':'CL_SAILCANVAS','REED_CLOTH':'CL_REEDCLOTH','REED':'REED_WOVENMAT','THATCH':'THATCH_STRAW',
 'STONE':'ST_STONEBLOCKS','STONE_W':'ST_STONEWARM','STONE_MOSS':'ST_MOSSYSTONE','PAVE':'ST_PAVINGSLABS','BRICK':'BR_FIREDBRICK','MORTAR':'BR_MORTAR','GRAVEL':'ST_GRAVEL',
 'EARTH':'EAR_EARTHROAD','FIELD':'EAR_EARTHFIELD','DAMP':'EAR_DAMPMUD','DAUB':'EAR_CLAYDAUB','CROP':'EAR_CROP_ROWS','GRASS':'EAR_GRASSGROUND',
 'LIME':'PL_WHITELIME','OCHRE':'PL_OCHREPLASTER','WEATH':'PL_WEATHERED','GREYPL':'PL_GREYPLASTER','REDWASH':'PL_REDWASH','FRESHL':'PL_FRESHLIME',
 'IRON':'MET_IRONDARK','RUST':'MET_IRONRUST','BRONZE':'MET_BRONZE','BRASS':'MET_BRASSDULL','PEWTER':'MET_PEWTER',
 'CELADON':'CER_CELADON','CWHT':'CER_WHITEGLAZE','CSTONE':'CER_STONEWARE','CRED':'CER_REDCLAY','CBLUE':'CER_BLUEGLAZE','CSEAL':'CER_SEALBROWN',
 'FD_ORANGE':'FD_FRUITORANGE','FD_GREEN':'FD_GREENVEG','FD_GRAIN':'FD_GRAINPILE','EM_AMB':'EM_LANTERNAMBER','EM_RED':'EM_LANTERNRED','EM_IVORY':'EM_LANTERNIVORY','EM_WIN':'EM_INTERIORWARM','EM_EMBER':'EM_GLOWINGEMBERS','EM_CANDLE':'EM_CANDLEFLAME',
 'BARK':'VEG_BARK','LEAF_W':'VEG_WILLOWLEAF','LEAF_G':'VEG_GREENLEAF','LEAF_B':'VEG_BAMBOOLEAF','BLOSSOM':'VEG_PEACHBLOSSOM','REEDPL':'VEG_REEDSTEM','GRASS_V':'VEG_GRASSBLADE',
 'W_BAMB':'W_BAMBOO','W_BOAT':'W_BOATTIMBER','W_DECK':'W_DECKPLANKING','W_FENCE':'W_FENCERAILS','TILE':'TILE_GREY','TILE_RIDGE':'TILE_RIDGECAP','TILE_MOSS':'TILE_MOSSY',
 'WATER':'WATER_BIANRIVER','W_RED_X':'W_REDLACQUERX','W_RED_Z':'W_REDLACQUERZ','W_AGE_X':'W_WEATHEREDX','W_AGE_Z':'W_WEATHEREDZ','W_DARK_X':'W_DARKGRAINX','W_DARK_Z':'W_DARKGRAINZ','W_PALE_X':'W_PALETIMBERX','W_PALE_Z':'W_PALETIMBERZ',
}
def M(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    canon = MAT_ALIASES.get(name.upper(), name.upper())
    if canon in bpy.data.materials:
        return bpy.data.materials[canon]
    name = canon
    n = canon
    # grain-aligned wood
    if n == 'W_DARKGRAINX': return noise_mat(name, [(0,(.032,.019,.012)),(.35,(.075,.044,.024)),(.7,(.16,.095,.050)),(1,(.25,.16,.09))], sc=(.35,4.6,4.6), nscale=3.6, nrough=.5, rlo=.42,rhi=.72, bscale=12,bstr=.22,bdist=.01,bsc=(.6,6,6), mscale=(.7,26,26),mstr=.16,mdist=.003, aniso=.25)
    if n == 'W_DARKGRAINZ': return noise_mat(name, [(0,(.032,.019,.012)),(.35,(.075,.044,.024)),(.7,(.16,.095,.050)),(1,(.25,.16,.09))], sc=(4.6,4.6,.35), nscale=3.6, nrough=.5, rlo=.42,rhi=.72, bscale=12,bstr=.22,bdist=.01,bsc=(6,6,.6), mscale=(26,26,.7),mstr=.16,mdist=.003, aniso=.25)
    if n == 'W_WEATHEREDX': return noise_mat(name, [(0,(.075,.050,.032)),(.4,(.16,.115,.078)),(.8,(.29,.23,.16)),(1,(.38,.33,.25))], sc=(.5,5.0,5.0), nscale=3.8, nrough=.55, distortion=.3, rlo=.52,rhi=.9, bscale=16,bstr=.26,bdist=.012,bsc=(.8,6,6), mscale=(1,30,30),mstr=.18,mdist=.0035)
    if n == 'W_WEATHEREDZ': return noise_mat(name, [(0,(.075,.050,.032)),(.4,(.16,.115,.078)),(.8,(.29,.23,.16)),(1,(.38,.33,.25))], sc=(5.0,5.0,.5), nscale=3.8, nrough=.55, distortion=.3, rlo=.52,rhi=.9, bscale=16,bstr=.26,bdist=.012,bsc=(6,6,.8), mscale=(30,30,1),mstr=.18,mdist=.0035)
    if n == 'W_REDLACQUERX': return noise_mat(name, [(0,(.025,.014,.010)),(.35,(.065,.035,.023)),(.7,(.12,.062,.038)),(.9,(.19,.095,.054)),(1,(.10,.065,.05))], sc=(.6,5.5,5.5), nscale=4.0, nrough=.55, distortion=.3, rlo=.5,rhi=.82, bscale=14,bstr=.25,bdist=.009,bsc=(1,30,30), coat=.05, spec=.28)
    if n == 'W_REDLACQUERZ': return noise_mat(name, [(0,(.025,.014,.010)),(.35,(.065,.035,.023)),(.7,(.12,.062,.038)),(.9,(.19,.095,.054)),(1,(.10,.065,.05))], sc=(5.5,5.5,.6), nscale=4.0, nrough=.55, distortion=.3, rlo=.5,rhi=.82, bscale=14,bstr=.25,bdist=.009,bsc=(30,30,1), coat=.05, spec=.28)
    if n == 'W_PALETIMBERX': return noise_mat(name, [(0,(.11,.08,.050)),(.35,(.21,.155,.095)),(.75,(.34,.255,.155)),(1,(.22,.19,.14))], sc=(.5,4.5,4.5), nscale=3.4, rlo=.55,rhi=.85, bscale=14,bstr=.22,bdist=.008, bsc=(1,30,30), mstr=.14)
    if n == 'W_PALETIMBERZ': return noise_mat(name, [(0,(.11,.08,.050)),(.35,(.21,.155,.095)),(.75,(.34,.255,.155)),(1,(.22,.19,.14))], sc=(4.5,4.5,.5), nscale=3.4, rlo=.55,rhi=.85, bscale=14,bstr=.22,bdist=.008, bsc=(30,30,1), mstr=.14)
    if n == 'W_BAMBOO': return noise_mat(name, [(0,(.13,.11,.045)),(.4,(.27,.24,.10)),(.8,(.45,.37,.18)),(1,(.30,.28,.20))], sc=(3.5,3.5,.55), nscale=4, rlo=.45,rhi=.75, bscale=25,bstr=.22,bdist=.008, bsc=(10,10,2), mstr=.12, sheen=.10)
    if n == 'W_BOATTIMBER': return noise_mat(name, [(0,(.045,.030,.018)),(.4,(.12,.078,.045)),(.8,(.21,.14,.08)),(1,(.36,.27,.17))], sc=(.55,4.8,4.8), nscale=4.1, distortion=.5, rlo=.45,rhi=.9, bscale=18,bstr=.28,bdist=.014, bsc=(1,8,8), mstr=.18, coat=.10)
    if n == 'W_DECKPLANKING': return noise_mat(name, [(0,(.065,.045,.026)),(.35,(.16,.115,.07)),(.7,(.27,.20,.12)),(1,(.39,.31,.21))], sc=(.45,4.4,4.4), nscale=4.2, distortion=.4, rlo=.5,rhi=.9, bscale=18,bstr=.25,bdist=.012, mscale=(1,28,28),mstr=.18,mdist=.004)
    if n == 'W_FENCERAILS': return noise_mat(name, [(0,(.06,.045,.03)),(.5,(.18,.14,.09)),(.85,(.31,.25,.18)),(1,(.26,.23,.16))], sc=(.5,5,5), nscale=4, rlo=.6,rhi=.9, bscale=18,bstr=.25,bdist=.012)
    if n == 'TILE_GREY': return noise_mat(name, [(0,(.055,.055,.052)),(.3,(.125,.12,.105)),(.62,(.22,.205,.175)),(.85,(.31,.275,.23)),(1,(.18,.18,.16))], sc=(1,1,1), nscale=4.5, detail=6, nrough=.6, distortion=.3, rlo=.70,rhi=.95, bscale=30,bstr=.50,bdist=.025, bsc=(1.2,1.2,1.5), mscale=(16,16,14),mstr=.22,mdist=.006, spec=.24)
    if n == 'TILE_OLD': return noise_mat(name, [(0,(.058,.050,.040)),(.35,(.16,.13,.095)),(.7,(.29,.23,.17)),(.9,(.35,.29,.22)),(1,(.18,.17,.13))], sc=(1,1,1), nscale=4.5, rlo=.68,rhi=.96, bscale=30,bstr=.45,bdist=.023, mscale=(16,16,14),mstr=.20,mdist=.006)
    if n == 'TILE_RIDGECAP': return noise_mat(name, [(0,(.038,.043,.047)),(.5,(.10,.11,.12)),(.85,(.21,.20,.18)),(1,(.075,.10,.06))], sc=(1,1,1), nscale=5, rlo=.50,rhi=.84, bscale=22,bstr=.3,bdist=.015, coat=.12)
    if n == 'TILE_MOSSY': return noise_mat(name, [(0,(.055,.058,.045)),(.4,(.14,.145,.105)),(.75,(.23,.21,.16)),(1,(.16,.17,.12))], sc=(1,1,1), nscale=4, rlo=.72,rhi=.97, bscale=28,bstr=.45,bdist=.022)
    if n == 'THATCH_STRAW': return noise_mat(name, [(0,(.12,.095,.042)),(.35,(.30,.22,.10)),(.7,(.50,.39,.19)),(1,(.28,.26,.17))], sc=(4.5,4.5,.35), nscale=3.5, distortion=.8, rlo=.78,rhi=.98, bscale=45,bstr=.55,bdist=.03, mscale=(15,15,2),mstr=.25,mdist=.008, sheen=.15)
    if n == 'REED_WOVENMAT': return cloth_mat(name, [(0,(.12,.11,.05)),(.45,(.26,.22,.10)),(.8,(.43,.34,.17)),(1,(.29,.27,.16))], nscale=4, rlo=.65,rhi=.9, sheen=.2, weave_scale=28, weave_str=.45, weave_dist=.005)
    if n == 'ST_STONEBLOCKS': return noise_mat(name, [(0,(.14,.13,.115)),(.35,(.27,.24,.20)),(.7,(.42,.37,.31)),(1,(.24,.23,.22))], sc=(1.6,1.6,1.6), nscale=3.2, detail=6, distortion=.4, rlo=.42,rhi=.85, bscale=20,bstr=.5,bdist=.035, bsc=(2,2,2), mscale=(12,12,12),mstr=.25,mdist=.01, spec=.35)
    if n == 'ST_STONEWARM': return noise_mat(name, [(0,(.17,.13,.095)),(.4,(.34,.26,.18)),(.8,(.52,.40,.27)),(1,(.25,.22,.18))], sc=(1.5,1.5,1.5), nscale=3.5, rlo=.48,rhi=.9, bscale=22,bstr=.48,bdist=.032, mscale=(10,10,10),mstr=.22,mdist=.008)
    if n == 'ST_MOSSYSTONE': return noise_mat(name, [(0,(.11,.12,.07)),(.35,(.22,.20,.14)),(.65,(.35,.30,.22)),(.85,(.16,.24,.10)),(1,(.24,.28,.15))], sc=(1.4,1.5,1.2), nscale=4, distortion=.5, rlo=.5,rhi=.95, bscale=22,bstr=.5,bdist=.035, mscale=(10,10,10),mstr=.22,mdist=.008)
    if n == 'ST_PAVINGSLABS': return noise_mat(name, [(0,(.10,.085,.065)),(.4,(.25,.20,.15)),(.75,(.40,.33,.24)),(1,(.21,.19,.16))], sc=(1.2,1.2,1.2), nscale=4.5, rlo=.48,rhi=.9, bscale=18,bstr=.4,bdist=.03, mscale=(9,9,9),mstr=.24,mdist=.008)
    if n == 'BR_FIREDBRICK': return noise_mat(name, [(0,(.16,.085,.058)),(.35,(.31,.16,.10)),(.7,(.45,.27,.17)),(.9,(.53,.34,.22)),(1,(.20,.17,.14))], sc=(1.4,1.4,1.4), nscale=7, rlo=.6,rhi=.95, bscale=22,bstr=.4,bdist=.025, mscale=(12,12,12),mstr=.22,mdist=.008)
    if n == 'BR_MORTAR': return noise_mat(name, [(0,(.35,.32,.26)),(.5,(.56,.51,.41)),(.9,(.64,.57,.45)),(1,(.30,.27,.21))], nscale=6, rlo=.72,rhi=.96, bscale=25,bstr=.35,bdist=.02, mscale=(14,14,14),mstr=.22,mdist=.006)
    if n == 'ST_GRAVEL': return noise_mat(name, [(0,(.10,.09,.07)),(.5,(.29,.25,.19)),(.8,(.46,.38,.27)),(1,(.18,.17,.14))], nscale=9, detail=7, rlo=.65,rhi=.95, bscale=55,bstr=.5,bdist=.025)
    if n == 'EAR_EARTHROAD': return noise_mat(name, [(0,(.085,.065,.040)),(.35,(.21,.15,.09)),(.7,(.36,.27,.16)),(.9,(.28,.22,.15)),(1,(.13,.11,.08))], sc=(1,1,1), nscale=5, detail=7, distortion=.6, rlo=.68,rhi=.98, bscale=45,bstr=.4,bdist=.035, mscale=(2.2,2.2,2.2),mstr=.18,mdist=.012)
    if n == 'EAR_EARTHFIELD': return noise_mat(name, [(0,(.060,.050,.035)),(.4,(.17,.135,.082)),(.8,(.29,.23,.13)),(1,(.12,.15,.065))], sc=(1.2,1.2,1.2), nscale=3.5, rlo=.72,rhi=.98, bscale=32,bstr=.45,bdist=.04, mscale=(1.5,1.5,1.5),mstr=.2,mdist=.012)
    if n == 'EAR_DAMPMUD': return noise_mat(name, [(0,(.035,.026,.018)),(.5,(.10,.075,.05)),(.9,(.18,.13,.085)),(1,(.05,.05,.035))], nscale=4, rlo=.22,rhi=.6, bscale=30,bstr=.35,bdist=.02, coat=.15)
    if n == 'EAR_CLAYDAUB': return noise_mat(name, [(0,(.14,.10,.065)),(.45,(.30,.22,.14)),(.8,(.46,.34,.22)),(1,(.22,.18,.12))], sc=(1.1,1.1,1.1), nscale=4, rlo=.65,rhi=.95, bscale=28,bstr=.5,bdist=.03, mscale=(8,8,8),mstr=.22,mdist=.007)
    if n == 'EAR_CROP_ROWS': return noise_mat(name, [(0,(.06,.075,.035)),(.4,(.16,.18,.08)),(.75,(.28,.26,.12)),(1,(.10,.13,.05))], sc=(3,3,.5), nscale=4, rlo=.6,rhi=.9, bscale=30,bstr=.5,bdist=.04)
    if n == 'EAR_GRASSGROUND': return noise_mat(name, [(0,(.07,.08,.035)),(.45,(.17,.19,.08)),(.8,(.28,.26,.12)),(1,(.12,.14,.06))], nscale=5, rlo=.7,rhi=.95, bscale=40,bstr=.5,bdist=.03)
    if n == 'PL_WHITELIME': return noise_mat(name, [(0,(.38,.35,.29)),(.35,(.58,.54,.44)),(.72,(.80,.75,.64)),(1,(.43,.39,.31))], sc=(1.0,1.0,1.0), nscale=4.5, detail=7, distortion=.6, rlo=.60,rhi=.90, bscale=30,bstr=.55,bdist=.030, mscale=(9,9,9),mstr=.30,mdist=.008)
    if n == 'PL_OCHREPLASTER': return noise_mat(name, [(0,(.22,.16,.10)),(.4,(.47,.34,.20)),(.75,(.70,.53,.32)),(1,(.36,.27,.18))], sc=(1,1,1), nscale=4.5, detail=7, distortion=.6, rlo=.62,rhi=.92, bscale=30,bstr=.55,bdist=.030, mscale=(9,9,9),mstr=.29,mdist=.008)
    if n == 'PL_WEATHERED': return noise_mat(name, [(0,(.18,.16,.12)),(.35,(.38,.34,.26)),(.7,(.56,.49,.38)),(1,(.24,.22,.17))], nscale=5, detail=7, distortion=.7, rlo=.65,rhi=.93, bscale=28,bstr=.60,bdist=.030, mscale=(9,9,9),mstr=.28,mdist=.008)
    if n == 'PL_GREYPLASTER': return noise_mat(name, [(0,(.22,.22,.20)),(.4,(.44,.43,.38)),(.8,(.62,.58,.50)),(1,(.30,.30,.27))], nscale=5, detail=7, distortion=.6, rlo=.60,rhi=.90, bscale=30,bstr=.58,bdist=.030, mscale=(9,9,9),mstr=.28,mdist=.008)
    if n == 'PL_RAMMEDEARTH': return noise_mat(name, [(0,(.09,.060,.035)),(.22,(.23,.17,.11)),(.48,(.34,.26,.17)),(.72,(.42,.33,.22)),(.9,(.31,.26,.19)),(1,(.15,.12,.09))], sc=(1.6,1.3,.8), nscale=3.6, detail=7, distortion=.9, rlo=.82,rhi=.99, bscale=26,bstr=.55,bdist=.055, bsc=(1.2,1.2,2.0), mscale=(8,8,10),mstr=.3,mdist=.015, spec=.10)
    if n == 'LAND_SOILMIX': return noise_mat(name, [(0,(.15,.11,.07)),(.21,(.32,.23,.14)),(.37,(.26,.23,.13)),(.51,(.22,.27,.15)),(.63,(.35,.28,.18)),(.75,(.21,.24,.13)),(.87,(.32,.25,.16)),(.96,(.29,.21,.14)),(1,(.17,.13,.09))], sc=(1.0,1.0,.55), nscale=.19, detail=7, distortion=.8, rlo=.78,rhi=.97, bscale=1.5, bstr=.55, bdist=.06, bsc=(1,1,1), mscale=(4,.4,3),mstr=.35,mdist=.03, spec=.12)
    if n == 'PL_REDWASH': return noise_mat(name, [(0,(.20,.08,.055)),(.4,(.39,.16,.09)),(.75,(.55,.28,.16)),(1,(.28,.12,.08))], nscale=4.5, rlo=.68,rhi=.93, bscale=24,bstr=.35,bdist=.02)
    if n == 'PL_FRESHLIME': return noise_mat(name, [(0,(.38,.34,.27)),(.5,(.62,.56,.44)),(.85,(.78,.70,.54)),(1,(.42,.38,.29))], nscale=4.5, rlo=.65,rhi=.9, bscale=26,bstr=.35,bdist=.022)
    if n == 'MET_IRONDARK': return noise_mat(name, [(0,(.055,.058,.055)),(.5,(.12,.12,.105)),(.9,(.23,.19,.15)),(1,(.15,.11,.08))], nscale=5, rlo=.35,rhi=.78, bscale=20,bstr=.25,bdist=.008, metallic=.85, coat=.0)
    if n == 'MET_IRONRUST': return noise_mat(name, [(0,(.065,.045,.035)),(.35,(.21,.11,.065)),(.65,(.42,.21,.09)),(.9,(.29,.17,.10)),(1,(.14,.11,.08))], nscale=5, rlo=.55,rhi=.95, bscale=22,bstr=.35,bdist=.01, metallic=.6)
    if n == 'MET_BRONZE': return noise_mat(name, [(0,(.16,.10,.045)),(.45,(.42,.28,.11)),(.8,(.66,.50,.22)),(1,(.26,.25,.15))], nscale=5, rlo=.26,rhi=.55, bscale=18,bstr=.2,bdist=.006, metallic=1.0, coat=.08)
    if n == 'MET_BRASSDULL': return noise_mat(name, [(0,(.28,.20,.08)),(.5,(.55,.42,.16)),(.85,(.72,.56,.27)),(1,(.32,.28,.16))], nscale=5, rlo=.35,rhi=.65, bscale=18,bstr=.18,bdist=.005, metallic=1.0)
    if n == 'MET_PEWTER': return noise_mat(name, [(0,(.20,.22,.23)),(.5,(.42,.45,.47)),(.85,(.60,.62,.62)),(1,(.28,.30,.30))], nscale=5, rlo=.30,rhi=.6, metallic=1.0, coat=.08)
    if n == 'CER_CELADON': return noise_mat(name, [(0,(.18,.24,.18)),(.45,(.39,.48,.36)),(.8,(.60,.69,.52)),(1,(.27,.33,.25))], nscale=6, rlo=.12,rhi=.34, bscale=15,bstr=.12,bdist=.004, mscale=(14,14,14),mstr=.12,mdist=.003, coat=.28, ior=1.52, spec=.45)
    if n == 'CER_WHITEGLAZE': return noise_mat(name, [(0,(.32,.29,.22)),(.45,(.58,.52,.40)),(.8,(.78,.71,.55)),(1,(.40,.35,.27))], nscale=6, rlo=.10,rhi=.24, bscale=15,bstr=.10,bdist=.003, coat=.30, ior=1.52)
    if n == 'CER_STONEWARE': return noise_mat(name, [(0,(.11,.08,.052)),(.4,(.27,.19,.11)),(.8,(.46,.33,.19)),(1,(.22,.17,.12))], nscale=6, rlo=.38,rhi=.70, bscale=18,bstr=.20,bdist=.006, mscale=(12,12,12),mstr=.12,mdist=.004, spec=.4)
    if n == 'CER_REDCLAY': return noise_mat(name, [(0,(.15,.07,.045)),(.4,(.31,.14,.085)),(.8,(.48,.24,.14)),(1,(.25,.12,.08))], nscale=5, rlo=.45,rhi=.82, bscale=20,bstr=.25,bdist=.007, spec=.4)
    if n == 'CER_BLUEGLAZE': return noise_mat(name, [(0,(.055,.075,.10)),(.5,(.13,.20,.27)),(.85,(.24,.35,.42)),(1,(.08,.11,.15))], nscale=6, rlo=.12,rhi=.32, coat=.35, ior=1.52)
    if n == 'CER_SEALBROWN': return noise_mat(name, [(0,(.09,.055,.035)),(.5,(.20,.13,.08)),(.9,(.35,.24,.15)),(1,(.11,.08,.06))], nscale=6, rlo=.35,rhi=.7, coat=.15)
    if n == 'FD_BUN': return noise_mat(name, [(0,(.44,.38,.26)),(.5,(.64,.56,.38)),(.85,(.80,.70,.48)),(1,(.48,.42,.30))], nscale=7, rlo=.72,rhi=.92, bscale=35,bstr=.22,bdist=.015, sheen=.12)
    if n == 'FD_BREAD': return noise_mat(name, [(0,(.28,.17,.075)),(.5,(.50,.33,.15)),(.85,(.69,.48,.22)),(1,(.31,.20,.10))], nscale=7, rlo=.65,rhi=.9, bscale=35,bstr=.25,bdist=.015)
    if n == 'FD_MEAT': return noise_mat(name, [(0,(.17,.06,.045)),(.5,(.35,.14,.10)),(.8,(.55,.27,.20)),(1,(.23,.16,.12))], nscale=6, rlo=.35,rhi=.7, bscale=24,bstr=.2,bdist=.01, coat=.15)
    if n == 'FD_FISH': return noise_mat(name, [(0,(.13,.14,.13)),(.4,(.35,.37,.36)),(.8,(.55,.55,.48)),(1,(.20,.22,.22))], nscale=6, rlo=.20,rhi=.45, bscale=22,bstr=.15,bdist=.006, metallic=.12, sheen=.15)
    if n == 'FD_CUREDMEAT': return noise_mat(name, [(0,(.15,.058,.042)),(.35,(.28,.105,.070)),(.65,(.44,.20,.14)),(.8,(.55,.31,.24)),(1,(.20,.13,.10))], sc=(1.3,1.5,.6), nscale=7, detail=7, distortion=.6, rlo=.38,rhi=.72, bscale=36,bstr=.28,bdist=.013, metallic=.04, coat=.12)
    if n == 'FD_HANGFISH': return noise_mat(name, [(0,(.12,.14,.15)),(.35,(.30,.33,.34)),(.7,(.48,.50,.49)),(.9,(.62,.61,.56)),(1,(.22,.25,.26))], sc=(3,1.2,.6), nscale=8, detail=6, distortion=.5, rlo=.22,rhi=.52, bscale=34,bstr=.20,bdist=.010, metallic=.16, spec=.42)
    if n == 'FD_FRUITORANGE': return noise_mat(name, [(0,(.36,.15,.04)),(.5,(.58,.31,.07)),(.8,(.72,.48,.15)),(1,(.37,.24,.09))], nscale=7, rlo=.35,rhi=.65, bscale=25,bstr=.2,bdist=.007, coat=.1)
    if n == 'FD_GREENVEG': return noise_mat(name, [(0,(.07,.11,.04)),(.5,(.17,.25,.08)),(.85,(.29,.36,.13)),(1,(.11,.16,.06))], nscale=7, rlo=.6,rhi=.9, bscale=24,bstr=.2,bdist=.006, sheen=.15)
    if n == 'FD_RICE': return noise_mat(name, [(0,(.38,.34,.26)),(.5,(.58,.52,.40)),(.9,(.77,.68,.51)),(1,(.44,.38,.27))], nscale=10, detail=7, rlo=.55,rhi=.8, bscale=60,bstr=.25,bdist=.006)
    if n == 'FD_GRAINPILE': return noise_mat(name, [(0,(.23,.17,.07)),(.5,(.44,.34,.13)),(.85,(.62,.50,.23)),(1,(.24,.22,.12))], nscale=9, detail=7, rlo=.65,rhi=.9, bscale=55,bstr=.35,bdist=.015)
    if n == 'FD_SPICE': return noise_mat(name, [(0,(.18,.07,.035)),(.5,(.36,.15,.07)),(.85,(.55,.29,.13)),(1,(.24,.12,.07))], nscale=12, detail=8, rlo=.7,rhi=.9, bscale=60,bstr=.35,bdist=.01)
    if n == 'FD_SOUP': return noise_mat(name, [(0,(.22,.16,.09)),(.5,(.38,.28,.14)),(.8,(.55,.44,.24)),(1,(.20,.18,.12))], nscale=5, rlo=.18,rhi=.35, coat=.2, spec=.5)
    if n == 'FD_PASTE': return noise_mat(name, [(0,(.25,.21,.15)),(.5,(.42,.34,.23)),(.9,(.60,.48,.31)),(1,(.29,.24,.17))], nscale=8, rlo=.75,rhi=.9, bscale=40,bstr=.25,bdist=.01)
    if n == 'CL_MADDER': return cloth_mat(name, [(0,(.20,.045,.025)),(.45,(.36,.10,.055)),(.8,(.48,.18,.10)),(1,(.28,.08,.045))], nscale=4, rlo=.75,rhi=.95, weave_str=.32, weave_dist=.003)
    if n == 'CL_INDIGO': return cloth_mat(name, [(0,(.022,.045,.075)),(.45,(.085,.14,.20)),(.8,(.15,.24,.32)),(1,(.035,.06,.10))], nscale=4, rlo=.75,rhi=.95, weave_str=.32)
    if n == 'CL_OCHRE': return cloth_mat(name, [(0,(.30,.18,.07)),(.5,(.52,.35,.15)),(.85,(.65,.47,.24)),(1,(.34,.22,.10))], rlo=.72,rhi=.93)
    if n == 'CL_HEMP': return cloth_mat(name, [(0,(.26,.21,.14)),(.5,(.48,.40,.26)),(.85,(.62,.53,.36)),(1,(.32,.27,.19))], rlo=.78,rhi=.95, sheen=.35)
    if n == 'CL_JADE': return cloth_mat(name, [(0,(.06,.13,.10)),(.5,(.17,.28,.20)),(.85,(.30,.42,.30)),(1,(.10,.18,.13))], rlo=.75,rhi=.93)
    if n == 'CL_VERMILION': return cloth_mat(name, [(0,(.30,.06,.035)),(.5,(.52,.15,.07)),(.85,(.66,.26,.11)),(1,(.35,.09,.05))], rlo=.72,rhi=.9)
    if n == 'CL_FADEDROSE': return cloth_mat(name, [(0,(.26,.12,.10)),(.5,(.46,.24,.20)),(.85,(.61,.37,.30)),(1,(.31,.17,.14))], rlo=.8,rhi=.97, sheen=.42)
    if n == 'CL_OFFWHITE': return cloth_mat(name, [(0,(.28,.25,.19)),(.5,(.50,.45,.34)),(.9,(.69,.62,.46)),(1,(.35,.30,.23))], rlo=.8,rhi=.95, sheen=.35)
    if n == 'CL_DARKBLUE': return cloth_mat(name, [(0,(.018,.025,.045)),(.5,(.06,.09,.15)),(.9,(.12,.16,.24)),(1,(.028,.04,.07))], rlo=.75,rhi=.95)
    if n == 'CL_GREYLINEN': return cloth_mat(name, [(0,(.20,.19,.17)),(.5,(.40,.37,.31)),(.9,(.62,.57,.46)),(1,(.27,.24,.20))], rlo=.8,rhi=.95)
    if n == 'CL_SAILCANVAS': return cloth_mat(name, [(0,(.25,.22,.14)),(.45,(.46,.41,.27)),(.8,(.66,.58,.40)),(1,(.29,.26,.18))], sc=(1,1,1), nscale=3, rlo=.8,rhi=.98, sheen=.25, spec=.25, weave_scale=22, weave_str=.38, weave_dist=.004)
    if n == 'CL_BURLAPSACK': return cloth_mat(name, [(0,(.18,.14,.075)),(.45,(.38,.30,.15)),(.8,(.55,.45,.24)),(1,(.26,.22,.14))], nscale=7, rlo=.78,rhi=.98, sheen=.2, spec=.25, weave_scale=42, weave_str=.5, weave_dist=.004)
    if n == 'CL_HEMPROPE': return cloth_mat(name, [(0,(.075,.065,.050)),(.45,(.24,.205,.155)),(.8,(.40,.33,.23)),(1,(.14,.125,.09))], nscale=6, rlo=.82,rhi=.97, sheen=.02, spec=.14, weave_scale=18, weave_str=.65, weave_dist=.005, coat=.0)
    if n == 'LE_MATERIALBROWN': return noise_mat(name, [(0,(.09,.05,.03)),(.5,(.24,.14,.075)),(.9,(.39,.24,.13)),(1,(.14,.10,.07))], nscale=6, rlo=.45,rhi=.85, bscale=30,bstr=.35,bdist=.018, sheen=.2)
    if n == 'CL_REEDCLOTH': return cloth_mat(name, [(0,(.14,.13,.06)),(.5,(.31,.27,.12)),(.9,(.48,.39,.21)),(1,(.22,.20,.12))], nscale=5, rlo=.75,rhi=.95, sheen=.25, weave_scale=30, weave_str=.45, weave_dist=.004)
    if n == 'EM_LANTERNAMBER': return emissive_mat(name, (.62,.30,.11), (1.0,.42,.10), 2.2, rough=.55)
    if n == 'EM_LANTERNRED': return emissive_mat(name, (.45,.08,.05), (1.0,.24,.08), 1.8, rough=.55)
    if n == 'EM_LANTERNIVORY': return emissive_mat(name, (.74,.60,.38), (1.0,.78,.42), 1.7, rough=.5)
    if n == 'EM_INTERIORWARM': return emissive_mat(name, (.32,.22,.14), (1.0,.55,.22), .50, rough=.8)
    if n == 'EM_GLOWINGEMBERS': return emissive_mat(name, (.25,.06,.02), (1.0,.22,.035), 5.5, rough=.7)
    if n == 'EM_CANDLEFLAME': return emissive_mat(name, (.7,.4,.12), (1.0,.55,.18), 3.0, rough=.5)
    if n == 'VEG_BARK': return noise_mat(name, [(0,(.055,.042,.029)),(.45,(.15,.11,.07)),(.8,(.27,.20,.13)),(1,(.18,.16,.12))], sc=(3,3,.45), nscale=4, distortion=.6, rlo=.55,rhi=.95, bscale=22,bstr=.55,bdist=.03, mscale=(10,10,3),mstr=.25,mdist=.008)
    if n == 'H_SOOT': return noise_mat(name, [(0,(.022,.020,.016)),(.35,(.050,.044,.034)),(.7,(.095,.075,.055)),(.9,(.14,.105,.075)),(1,(.035,.031,.025))], nscale=7, detail=6, distortion=.5, rlo=.86,rhi=.99, bscale=42,bstr=.32,bdist=.013, spec=.10)
    if n == 'H_MUDSTAIN': return noise_mat(name, [(0,(.058,.045,.028)),(.4,(.135,.108,.070)),(.75,(.235,.185,.115)),(1,(.085,.075,.055))], sc=(1.2,1.4,.45), nscale=5.5, detail=6, distortion=.6, rlo=.78,rhi=.97, bscale=34,bstr=.38,bdist=.015, spec=.18)
    if n == 'H_MOSS': return noise_mat(name, [(0,(.04,.055,.026)),(.35,(.105,.15,.062)),(.7,(.20,.22,.10)),(1,(.075,.11,.045))], nscale=8, detail=6, distortion=.7, rlo=.90,rhi=.99, bscale=36,bstr=.45,bdist=.013, spec=.12, sheen=.12)
    if n == 'H_GRIME': return noise_mat(name, [(0,(.035,.028,.022)),(.4,(.085,.070,.050)),(.7,(.16,.13,.09)),(1,(.045,.037,.028))], nscale=6, detail=6, distortion=.6, rlo=.78,rhi=.98, bscale=40,bstr=.35,bdist=.012, spec=.15)
    if n == 'WATER_PUDDLE': return noise_mat(name, [(0,(.032,.028,.022)),(.4,(.055,.048,.035)),(.8,(.080,.068,.048)),(1,(.043,.039,.030))], sc=(2.6,1.4,1), nscale=5, detail=6, distortion=.5, rlo=.14,rhi=.30, bscale=20,bstr=.16,bdist=.006, coat=.12, coat_rough=.08, spec=.38)
    if n == 'WATER_FOAM': return noise_mat(name, [(0,(.22,.25,.22)),(.4,(.37,.40,.36)),(.75,(.52,.53,.47)),(1,(.30,.33,.28))], sc=(3,5,.7), nscale=12, detail=6, distortion=.7, rlo=.35,rhi=.75, bscale=40,bstr=.35,bdist=.008, spec=.35, sheen=.12)
    if n == 'PAP_STOCKCREAM': return noise_mat(name, [(0,(.42,.35,.25)),(.30,(.62,.54,.40)),(.65,(.80,.72,.56)),(.9,(.69,.60,.46)),(1,(.47,.40,.30))], sc=(2.2,2.2,4.2), nscale=9, detail=7, distortion=.4, rlo=.70,rhi=.96, bscale=44,bstr=.50,bdist=.015, bsc=(1.0,1.0,3.0), spec=.16)
    if n == 'PAP_STOCKOCHRE': return noise_mat(name, [(0,(.28,.20,.12)),(.30,(.44,.33,.20)),(.65,(.62,.48,.30)),(.9,(.48,.37,.23)),(1,(.32,.24,.15))], sc=(2.2,2.2,4.2), nscale=9, detail=7, distortion=.4, rlo=.72,rhi=.97, bscale=44,bstr=.51,bdist=.015, bsc=(1.0,1.0,3.0), spec=.15)
    if n == 'PAP_STOCKGREY': return noise_mat(name, [(0,(.28,.27,.24)),(.35,(.46,.44,.39)),(.7,(.64,.61,.54)),(.9,(.50,.47,.41)),(1,(.34,.32,.27))], sc=(2.2,2.2,4.2), nscale=9, detail=7, distortion=.4, rlo=.72,rhi=.97, bscale=44,bstr=.50,bdist=.015, bsc=(1.0,1.0,3.0), spec=.15)
    if n == 'VEG_WILLOWLEAF': return foliage_mat(name, os.path.join(ASSET_DIR,'veg','atlas_willow.png'))
    if n == 'VEG_GREENLEAF': return foliage_mat(name, os.path.join(ASSET_DIR,'veg','atlas_broadleaf.png'))
    if n == 'VEG_BAMBOOLEAF': return foliage_mat(name, os.path.join(ASSET_DIR,'veg','atlas_bamboo.png'))
    if n == 'VEG_PEACHBLOSSOM': return foliage_mat(name, os.path.join(ASSET_DIR,'veg','atlas_peach.png'))
    if n == 'VEG_REEDSTEM': return noise_mat(name, [(0,(.10,.12,.055)),(.5,(.22,.25,.12)),(.9,(.38,.36,.20)),(1,(.14,.16,.08))], sc=(4,4,.5), nscale=4, rlo=.6,rhi=.9, bscale=30,bstr=.15,bdist=.006, sheen=.15, spec=.3)
    if n == 'VEG_REEDBLADE': return foliage_mat(name, os.path.join(ASSET_DIR,'veg','atlas_reed.png'))
    if n == 'VEG_GRASSBLADE': return foliage_mat(name, os.path.join(ASSET_DIR,'veg','atlas_grass.png'))
    raise KeyError('Unknown material '+name)

# ---- world & lighting ----
def setup_world(sun_dir_to_sun=(0.70,-0.42,0.35)):
    w = bpy.data.worlds.get('World_Bianjing')
    if w is None:
        w = bpy.data.worlds.new('World_Bianjing')
    bpy.context.scene.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    sd = Vector(sun_dir_to_sun); sd.normalize()
    out = nt.nodes.new('ShaderNodeOutputWorld'); out.location=(700,0)
    mixcam = nt.nodes.new('ShaderNodeMixShader'); mixcam.location=(500,0)
    lp = nt.nodes.new('ShaderNodeLightPath'); lp.location=(300,120)
    # camera sky: direction gradient, clouds, sun glow
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location=(-900,200)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location=(-740,220); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    grad = nt.nodes.new('ShaderNodeValToRGB'); grad.location=(-480,280); g=grad.color_ramp; g.interpolation='EASE'
    # horizon/zenith palette (linear RGB)
    positions = [(0.0,(.52,.38,.25)),(0.08,(.64,.45,.30)),(0.22,(.40,.47,.55)),(0.48,(.20,.33,.50)),(0.8,(.11,.22,.42)),(1.0,(.07,.14,.29))]
    g.elements[0].position=positions[0][0]; g.elements[0].color=_rgba(positions[0][1]); g.elements[1].position=positions[-1][0]; g.elements[1].color=_rgba(positions[-1][1])
    for pos,col in positions[1:-1]: e=g.elements.new(pos); e.color=_rgba(col)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location=(-580,160); mr.inputs['From Min'].default_value=-0.12; mr.inputs['From Max'].default_value=1.0; mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0; mr.clamp=True; nt.links.new(sep.outputs[2], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], grad.inputs['Fac'])
    # cloud layer from directional noise + altitude mask
    cmap = nt.nodes.new('ShaderNodeMapping'); cmap.location=(-760,300); cmap.inputs['Scale'].default_value=(4.2,4.2,7.8); nt.links.new(tc.outputs['Generated'], cmap.inputs['Vector'])
    cn = nt.nodes.new('ShaderNodeTexNoise'); cn.location=(-560,320); cn.noise_dimensions='3D'; cn.inputs['Scale'].default_value=3.0; cn.inputs['Detail'].default_value=8.0; cn.inputs['Roughness'].default_value=0.58; cn.inputs['Distortion'].default_value=0.9; nt.links.new(cmap.outputs['Vector'], cn.inputs['Vector'])
    cramp = nt.nodes.new('ShaderNodeValToRGB'); cramp.location=(-360,360); cc=cramp.color_ramp; cc.interpolation='EASE'
    cc.elements[0].position=0.54; cc.elements[0].color=(0.0,0.0,0.0,1); cc.elements[1].position=0.80; cc.elements[1].color=(1.0,1.0,1.0,1)
    nt.links.new(cn.outputs['Fac'], cramp.inputs['Fac'])
    # fade clouds below horizon / near zenith softly
    cmask = nt.nodes.new('ShaderNodeMapRange'); cmask.location=(-360,180); cmask.inputs['From Min'].default_value=0.09; cmask.inputs['From Max'].default_value=0.32; cmask.inputs['To Min'].default_value=0.0; cmask.inputs['To Max'].default_value=1.0; nt.links.new(sep.outputs[2], cmask.inputs['Value'])
    cmul = nt.nodes.new('ShaderNodeMath'); cmul.location=(-180,300); cmul.operation='MULTIPLY'; nt.links.new(cramp.outputs['Color'], cmul.inputs[0]); nt.links.new(cmask.outputs['Result'], cmul.inputs[1])
    csoft = nt.nodes.new('ShaderNodeMath'); csoft.location=(-80,200); csoft.operation='MULTIPLY'; csoft.inputs[1].default_value=.34; nt.links.new(cmul.outputs[0], csoft.inputs[0])
    cloudcol = nt.nodes.new('ShaderNodeMixRGB'); cloudcol.location=(20,280); cloudcol.blend_type='MIX'; cloudcol.inputs['Color2'].default_value=(.74,.77,.80,1); nt.links.new(csoft.outputs[0], cloudcol.inputs['Fac']); nt.links.new(grad.outputs['Color'], cloudcol.inputs['Color1'])
    # sun disc and halo via dot product direction with sun direction
    sunvec = nt.nodes.new('ShaderNodeCombineXYZ'); sunvec.location=(-740,80); sunvec.inputs[0].default_value=sd.x; sunvec.inputs[1].default_value=sd.y; sunvec.inputs[2].default_value=sd.z
    gennorm = nt.nodes.new('ShaderNodeVectorMath'); gennorm.location=(-700,60); gennorm.operation='NORMALIZE'; nt.links.new(tc.outputs['Generated'], gennorm.inputs[0])
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.location=(-540,60); dot.operation='DOT_PRODUCT'; nt.links.new(gennorm.outputs['Vector'], dot.inputs[0]); nt.links.new(sunvec.outputs[0], dot.inputs[1])
    sramp = nt.nodes.new('ShaderNodeValToRGB'); sramp.location=(-300,60); sc=sramp.color_ramp; sc.interpolation='EASE'
    # EEVEE's world direction sampling makes a high-threshold 'sun disc' explode into a clipped white blob; keep the dot-driven ramp black and rely on the warm sky gradient + soft halo instead.
    sc.elements[0].position=0.99975; sc.elements[0].color=(0.0,0.0,0.0,1); sc.elements[1].position=0.99996; sc.elements[1].color=(0.0,0.0,0.0,1)
    # add smaller warm halo stop
    e=sc.elements.new(0.93); e.color=(0.0,0.0,0.0,1)
    # need halo values explicit: build separate halo factor using MapRange
    nt.links.new(dot.outputs['Value'], sramp.inputs['Fac'])
    halo = nt.nodes.new('ShaderNodeMapRange'); halo.location=(-520,-80); halo.inputs['From Min'].default_value=0.997; halo.inputs['From Max'].default_value=1.0; halo.inputs['To Min'].default_value=0.0; halo.inputs['To Max'].default_value=0.020; halo.clamp=True; nt.links.new(dot.outputs['Value'], halo.inputs['Value'])
    addglow = nt.nodes.new('ShaderNodeMixRGB'); addglow.location=(220,120); addglow.blend_type='ADD'; addglow.inputs['Color2'].default_value=(1.0,.60,.25,1); addglow.inputs['Fac'].default_value=1.0; nt.links.new(cloudcol.outputs['Color'], addglow.inputs['Color1']); nt.links.new(halo.outputs['Result'], addglow.inputs['Color2']) # will fix via color mix below
    # Correct glow: MixRGB MULTIPLY halo factor by glow color then ADD to sky
    glow = nt.nodes.new('ShaderNodeMixRGB'); glow.location=(20,40); glow.blend_type='MULTIPLY'; glow.inputs['Fac'].default_value=1.0; glow.inputs['Color1'].default_value=(.90,.55,.24,1); nt.links.new(halo.outputs['Result'], glow.inputs['Color2'])
    addglow2 = nt.nodes.new('ShaderNodeMixRGB'); addglow2.location=(250,140); addglow2.blend_type='ADD'; addglow2.inputs['Fac'].default_value=1.0; nt.links.new(cloudcol.outputs['Color'], addglow2.inputs['Color1']); nt.links.new(glow.outputs['Color'], addglow2.inputs['Color2'])
    # combine sun disc via ADD of sramp color
    add_disc = nt.nodes.new('ShaderNodeMixRGB'); add_disc.location=(380,100); add_disc.blend_type='ADD'; add_disc.inputs['Fac'].default_value=1.0; nt.links.new(addglow2.outputs['Color'], add_disc.inputs['Color1']); nt.links.new(sramp.outputs['Color'], add_disc.inputs['Color2'])
    bgcam = nt.nodes.new('ShaderNodeBackground'); bgcam.location=(470,180); bgcam.inputs['Strength'].default_value=1.0; nt.links.new(add_disc.outputs['Color'], bgcam.inputs['Color'])
    # photographic equirectangular sky on camera rays (layered clouds, horizon haze, diffused sun glow); lighting background stays clean gradient
    # REAL photographic equirectangular sunrise sky (CC0 Poly Haven HDRI, bloem_field_sunrise 2k) for authentic cloud/horizon/sun behaviour; no synthetic gradient
    env_img=bpy.data.images.load(os.path.join(ASSET_DIR,'sky','wasteland_clouds_puresky_2k.hdr'),check_existing=True)
    try: env_img.colorspace_settings.name='Linear Rec.709'
    except Exception: pass
    env=nt.nodes.new('ShaderNodeTexEnvironment'); env.location=(320,300); env.image=env_img
    etc=nt.nodes.new('ShaderNodeTexCoord'); etc.location=(-820,430)
    emap=nt.nodes.new('ShaderNodeMapping'); emap.location=(-620,430); emap.inputs['Rotation'].default_value=(0.0,0.0,0.0)  # real cumulus sunrise dome faces the east/north shots (C1–C8); no rotation seam
    nt.links.new(etc.outputs['Generated'], emap.inputs['Vector']); nt.links.new(emap.outputs['Vector'], env.inputs['Vector'])
    bgenv=nt.nodes.new('ShaderNodeBackground'); bgenv.location=(500,300); bgenv.inputs['Strength'].default_value=0.35  # linear HDR values kept unclipped so cumulus edges, sun disc and halo read photographically
    nt.links.new(env.outputs['Color'], bgenv.inputs['Color'])
    nt.links.new(bgenv.outputs[0], mixcam.inputs[2])
    # lighting background: clean gradient only, no clouds/sun disc to avoid double sun
    bgL = nt.nodes.new('ShaderNodeBackground'); bgL.location=(470,-140); bgL.inputs['Strength'].default_value=0.72
    lbgrad = nt.nodes.new('ShaderNodeValToRGB'); lbgrad.location=(120,-240); lg=lbgrad.color_ramp; lg.interpolation='EASE'; lg.elements[0].position=0.0; lg.elements[0].color=(.47,.48,.46,1); lg.elements[1].position=1.0; lg.elements[1].color=(.20,.30,.45,1)
    e=lg.elements.new(0.28); e.color=(.49,.54,.60,1)
    nt.links.new(mr.outputs['Result'], lbgrad.inputs['Fac']); nt.links.new(lbgrad.outputs['Color'], bgL.inputs['Color'])
    nt.links.new(lp.outputs['Is Camera Ray'], mixcam.inputs['Fac'])
    nt.links.new(bgL.outputs[0], mixcam.inputs[1]); nt.links.new(bgenv.outputs[0], mixcam.inputs[2])
    nt.links.new(mixcam.outputs[0], out.inputs[0])
    return w

def add_sun_light(energy=3.5, color=(1.0,.86,.66), angle_deg=2.2):
    ld = bpy.data.lights.new('LIGHT_Sun_SpringAfternoon','SUN'); ld.energy=energy; ld.angle=math.radians(angle_deg); ld.color=color; ld.use_shadow=True
    ob = bpy.data.objects.new('LIGHT_Sun_SpringAfternoon', ld); coll('08_Lighting').objects.link(ob)
    # conceptual sun position at (-320,-180,220); rays travel to origin
    ray_dir = Vector((-0.70,0.42,-0.35)).normalized()
    ob.rotation_euler = ray_dir.to_track_quat('-Z','Y').to_euler()
    ld.angle=math.radians(0.95)
    ob.location=(0,0,140)  # only direction matters
    return ob

def add_area_fill(center, energy=300, color=(.75,.85,1.0), size=(120,40)):
    ld=bpy.data.lights.new('LIGHT_SkyFill_Bounce','AREA'); ld.energy=energy; ld.color=color; ld.shape='RECTANGLE'; ld.size=size[0]; ld.size_y=size[1]
    ob=bpy.data.objects.new('LIGHT_SkyFill_Bounce', ld); coll('08_Lighting').objects.link(ob); ob.location=(center[0],center[1],center[2])
    return ob

def add_point_light(name, loc, energy, color=(1.0,.55,.25), radius=0.15):
    ld=bpy.data.lights.new(name,'POINT'); ld.energy=energy; ld.color=color; ld.shadow_soft_size=radius
    ob=bpy.data.objects.new(name, ld); coll('08_Lighting').objects.link(ob); ob.location=loc; return ob

def apply_scene_profile(engine='CYCLES', samples=64, exposure=None):
    s=bpy.context.scene
    s.unit_settings.system='METRIC'; s.unit_settings.scale_length=1.0
    try: s.render.engine=engine
    except Exception: s.render.engine='BLENDER_EEVEE'
    s.render.resolution_x=3840; s.render.resolution_y=2160; s.render.resolution_percentage=100
    s.render.fps=24; s.render.fps_base=1.0; s.frame_start=1; s.frame_end=1440
    s.render.film_transparent=False
    try: s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='8'
    except Exception: pass
    try: s.view_settings.view_transform='AgX'
    except Exception: pass
    if exposure is not None: s.view_settings.exposure=exposure
    s.view_settings.gamma=1.0
    try: s.view_settings.look='AgX - Medium High Contrast'
    except Exception: pass
    s.display_settings.display_device='sRGB'
    if engine=='CYCLES':
        c=s.cycles; c.samples=samples; c.use_adaptive_sampling=True; c.adaptive_threshold=0.02; c.use_denoising=True
        dn = {i.identifier for i in c.bl_rna.properties['denoiser'].enum_items} if 'denoiser' in c.bl_rna.properties else set()
        if 'OPENIMAGEDENOISE' in dn: c.denoiser='OPENIMAGEDENOISE'
        c.max_bounces=8; c.diffuse_bounces=4; c.glossy_bounces=4; c.transmission_bounces=6; c.transparent_max_bounces=4
        c.sample_clamp_indirect=8.0; c.sample_clamp_direct=0.0
        c.use_fast_gi=False
        try: c.device='GPU'
        except Exception: pass
    else:
        # Production-selected P-Balanced EEVEE budget: low-cost screen RT + global illumination retained, volumes and shadows throttled for 1440-frame 4K delivery.
        e=s.eevee; e.taa_render_samples=samples
        e.use_raytracing=True; e.ray_tracing_method='SCREEN'; e.use_shadows=True
        # Cine-Realism tier: denser screen RT, denoised bounce, better contact/GI and shadow sampling (still EEVEE, for 1440 frames)
        rt=e.ray_tracing_options; rt.resolution_scale='1'; rt.screen_trace_quality=.35; rt.use_denoise=True; rt.screen_trace_thickness=.16; rt.trace_max_roughness=.6
        e.use_fast_gi=True; e.fast_gi_method='GLOBAL_ILLUMINATION'; e.fast_gi_quality=.55; e.fast_gi_distance=3.0; e.fast_gi_ray_count=2; e.fast_gi_step_count=6
        e.use_volumetric_shadows=False; e.volumetric_samples=24; e.volumetric_tile_size='16'
        e.shadow_resolution_scale=.8; e.shadow_ray_count=2; e.shadow_step_count=6
        e.use_overscan=False; e.bokeh_max_size=96; e.use_taa_reprojection=False
        e.use_volume_custom_range=True; e.volumetric_start=0.05; e.volumetric_end=80.0
        e.use_taa_reprojection=False
    s.render.use_motion_blur=False
    return s

def setup_post_compositor():
    """Blender 5.3 compositor group: depth-based mist haze + restrained Fog Glow halation on highlights. Grain/vignette handled in final encode pass."""
    s=bpy.context.scene
    for ng in list(bpy.data.node_groups):
        if ng.name=='QG_Realism_Post': bpy.data.node_groups.remove(ng)
    vl=s.view_layers[0]
    try: vl.use_pass_mist=True; vl.use_pass_z=True
    except Exception as ex: print('POST_PASS_WARN',repr(ex))
    w=s.world
    try:
        w.mist_settings.start=5.0; w.mist_settings.depth=95.0; w.mist_settings.falloff='QUADRATIC'
    except Exception as ex: print('POST_MIST_WARN',repr(ex))
    ng=bpy.data.node_groups.new('QG_Realism_Post','CompositorNodeTree')
    ng.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    rl=ng.nodes.new('CompositorNodeRLayers'); rl.location=(-600,0)
    try: rl.scene=s
    except Exception: pass
    mr=ng.nodes.new('ShaderNodeMapRange'); mr.location=(-380,120)
    for i,v in enumerate([0.0, .22, .92, 0.0, .30]): mr.inputs[i].default_value=v
    mist_out=rl.outputs.get('Mist')
    if mist_out is None:
        print('POST_NO_MIST_PASS'); scene_out=rl.outputs.get('Image')
    else:
        ng.links.new(mist_out,mr.inputs[0])
    col=ng.nodes.new('CompositorNodeRGB'); col.location=(-380,-80); col.outputs[0].default_value=(.42,.44,.45,1.0)  # restrained cool-neutral haze fading far ground into sky tone
    mix=ng.nodes.new('ShaderNodeMix'); mix.location=(-150,80); mix.data_type='RGBA'; mix.blend_type='MIX'
    ng.links.new(mr.outputs[0],mix.inputs[0]); ng.links.new(rl.outputs['Image'],mix.inputs[6]); ng.links.new(col.outputs[0],mix.inputs[7])
    gl=ng.nodes.new('CompositorNodeGlare'); gl.location=(100,80)
    try:
        gl.inputs['Type'].default_value='Fog Glow'; gl.inputs['Quality'].default_value='Medium'
    except Exception:
        try: gl.inputs['Type'].default_value='FOG_GLOW'; gl.inputs['Quality'].default_value='MEDIUM'
        except Exception as ex: print('POST_GLARE_WARN',repr(ex))
    for k,v in [('Threshold',.82),('Strength',.09),('Size',8)]:
        try: gl.inputs[k].default_value=v
        except Exception: pass
    try: ng.links.new(mix.outputs[2],gl.inputs['Image'])
    except Exception: ng.links.new(mix.outputs[2],gl.inputs[0])
    out=ng.nodes.new('NodeGroupOutput'); out.location=(360,80)
    try: ng.links.new(gl.outputs['Image'],out.inputs[0])
    except Exception:
        try: ng.links.new(gl.outputs[0],out.inputs[0])
        except Exception as ex: print('POST_OUT_WARN',repr(ex)); ng.links.new(mix.outputs[2],out.inputs[0])
    s.compositing_node_group=ng
    try: s.render.use_compositing=True
    except Exception: pass
    print('POST_COMPOSITOR_WIRED')

def setup_render_layers():
    s=bpy.context.scene
    vl=s.view_layers[0]
    try: vl.use_pass_z=True; vl.use_pass_mist=True
    except Exception: pass

# ---- geometry helpers ----
class MeshAcc:
    """Accumulates hard-surface geometry in local coordinates for one mesh object."""
    def __init__(self, name, origin=(0.0,0.0,0.0), collection='World', smooth=False):
        self.name=name; self.origin=Vector(origin); self.collection=collection
        self.verts=[]; self.faces=[]; self.fmat=[]; self.mats=[]; self.sm=[]
        self.uvs=None; self.face_uvs=[]; self.uv_by_face={}; self.has_uv=False
    def midx(self, mat_name):
        mat = M(mat_name) if isinstance(mat_name,str) else mat_name
        if mat.name not in self.mats: self.mats.append(mat)
        return self.mats.index(mat.name) if hasattr(self.mats,'index') else next(i for i,m in enumerate(self.mats) if m.name==mat.name)
    def _m(self, mat_name):
        mat = M(mat_name) if isinstance(mat_name,str) else mat_name
        for i,m in enumerate(self.mats):
            if m.name==mat.name: return i
        self.mats.append(mat); return len(self.mats)-1
    def add(self, verts, faces, mat, smooth=None, uvs=None):
        base=len(self.verts); mi=self._m(mat)
        self.verts.extend([tuple(v) for v in verts])
        for ni,f in enumerate(faces):
            fi=len(self.faces)
            self.faces.append(tuple(base+i for i in f)); self.fmat.append(mi)
            self.sm.append(self.smooth if smooth is None else smooth)
            if uvs is not None and ni < len(uvs):
                self.uv_by_face[fi]=tuple(tuple(uv) for uv in uvs[ni]); self.has_uv=True
    def box(self, center, size, rot=(0,0,0), mat=W_AGE_X, smooth=False, force_bevel=False):
        cx,cy,cz = center; sx,sy,sz = size; hx=sx*.5; hy=sy*.5; hz=sz*.5
        R=Euler((rot[0]*PI/180, rot[1]*PI/180, rot[2]*PI/180),'XYZ').to_matrix()
        mn=min(sx,sy,sz); mx=max(sx,sy,sz)
        # Real timber/plaster members have chamfered, worn edges; only primitive boxes => no crash-prone Bevel modifier.
        if force_bevel or (mn>=.11 and mx>=.25):
            b=min(.012,.10*mn); pt={}; vs3=[]
            for sxx in (-1,1):
                for syy in (-1,1):
                    for szz in (-1,1):
                        key=(sxx,syy,szz)
                        pt[(key,0)]=(sxx*hx, syy*(hy-b), szz*(hz-b))
                        pt[(key,1)]=(sxx*(hx-b), syy*hy, szz*(hz-b))
                        pt[(key,2)]=(sxx*(hx-b), syy*(hy-b), szz*hz)
                        vs3 += [pt[(key,0)],pt[(key,1)],pt[(key,2)]]
            ix={k:i for i,k in enumerate(pt)}
            closed=[]
            def orient(ids,out):
                v0=Vector(vs3[ids[0]]); v1=Vector(vs3[ids[1]]); v2=Vector(vs3[ids[2]]); n=(v1-v0).cross(v2-v0)
                return ids if n.dot(Vector(out))>=0 else [ids[0]]+list(reversed(ids[1:]))
            # 6 shrunken main faces (octagonal chamfer corners are triangles; edges quads)
            for sxx in (-1,1): closed.append(orient([ix[(sxx,-1,-1),0],ix[(sxx,1,-1),0],ix[(sxx,1,1),0],ix[(sxx,-1,1),0]],(sxx,0,0)))
            for syy in (-1,1): closed.append(orient([ix[(-1,syy,-1),1],ix[(1,syy,-1),1],ix[(1,syy,1),1],ix[(-1,syy,1),1]],(0,syy,0)))
            for szz in (-1,1): closed.append(orient([ix[(-1,-1,szz),2],ix[(1,-1,szz),2],ix[(1,1,szz),2],ix[(-1,1,szz),2]],(0,0,szz)))
            # 12 edge chamfers
            for sxx in (-1,1):
                for syy in (-1,1):
                    closed.append(orient([ix[(sxx,syy,-1),0],ix[(sxx,syy,1),0],ix[(sxx,syy,1),1],ix[(sxx,syy,-1),1]],(sxx,syy,0)))
                    for szz in (-1,1):
                        closed.append(orient([ix[(sxx,-1,szz),0],ix[(sxx,1,szz),0],ix[(sxx,1,szz),2],ix[(sxx,-1,szz),2]],(sxx,0,szz)))
                        closed.append(orient([ix[(-1,syy,szz),1],ix[(1,syy,szz),1],ix[(1,syy,szz),2],ix[(-1,syy,szz),2]],(0,syy,szz)))
            # 8 corner triangles
            for sxx in (-1,1):
                for syy in (-1,1):
                    for szz in (-1,1):
                        closed.append(orient([ix[(sxx,syy,szz),0],ix[(sxx,syy,szz),1],ix[(sxx,syy,szz),2]],(sxx,syy,szz)))
            vs=[R @ Vector(p) + Vector((cx,cy,cz)) for p in vs3]
            self.add(vs,closed,mat,smooth)
            return
        pts=[(-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),(-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz)]
        vs=[R @ Vector(p) + Vector((cx,cy,cz)) for p in pts]
        fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]
        self.add(vs,fs,mat,smooth)
    def quad(self, p0,p1,p2,p3, mat, smooth=False):
        pts=[p0,p1,p2,p3]; self.add(pts, [(0,1,2,3)], mat, smooth)
    def tri(self, p0,p1,p2, mat, smooth=False):
        self.add([p0,p1,p2], [(0,1,2)], mat, smooth)
    def cylinder(self, p0, p1, r0, r1=None, sides=12, mat=W_BOAT, smooth=True, caps=True):
        if r1 is None: r1=r0
        p0=Vector(p0); p1=Vector(p1); axis=p1-p0; L=axis.length
        if L<1e-5: return
        a=axis.normalized()
        if abs(a.z) > 0.92: u=Vector((1,0,0))
        else: u=a.cross(Vector((0,0,1))).normalized()
        w=a.cross(u).normalized()
        base=len(self.verts); mi=self._m(mat)
        n=sides
        for (cen,rad) in [(p0,r0),(p1,r1)]:
            for k in range(n):
                ang=2*PI*k/n; self.verts.append(tuple(cen + rad*(u*math.cos(ang)+w*math.sin(ang))))
        for k in range(n):
            k2=(k+1)%n; f=(base+k, base+k2, base+n+k2, base+n+k)
            self.faces.append(f); self.fmat.append(mi); self.sm.append(self.smooth if smooth is None else smooth)
        if caps:
            for cen,rad,off in [(p0,r0,0),(p1,r1,n)]:
                ci=len(self.verts); self.verts.append(tuple(cen))
                for k in range(n):
                    k2=(k+1)%n
                    f=(ci, base+off+k, base+off+k2) if off==0 else (ci, base+off+k2, base+off+k)
                    self.faces.append(f); self.fmat.append(mi); self.sm.append(self.smooth if smooth is None else smooth)
    def ellipsoid(self, center, radii, mat, nu=16, nv=10, smooth=True, wobble=0.0, seed=3):
        c=Vector(center); rx,ry,rz=radii; rng=random.Random(seed); base=len(self.verts); mi=self._m(mat)
        # rings from top to bottom
        rings=[]
        for iv in range(nv+1):
            phi=PI*(iv/nv) # 0 top, pi bottom
            z=math.cos(phi); rr=math.sin(phi)
            ring=[]
            for iu in range(nu):
                th=2*PI*iu/nu; wob = (1.0 + wobble*(rng.random()-0.5)) if wobble else 1.0
                v=(c.x+rx*rr*math.cos(th)*wob, c.y+ry*rr*math.sin(th)*wob, c.z+rz*z*wob)
                self.verts.append(tuple(v)); ring.append(base+iv*nu+iu)
            rings.append(ring)
        for iv in range(nv):
            a=rings[iv]; b=rings[iv+1]
            for iu in range(nu):
                iu2=(iu+1)%nu
                f=(a[iu], a[iu2], b[iu2], b[iu])
                self.faces.append(f); self.fmat.append(mi); self.sm.append(smooth)
    def torus(self, center, major, minor, axis='Z', mat=BRONZE, major_seg=20, minor_seg=6, smooth=True):
        c=Vector(center); base=len(self.verts); mi=self._m(mat)
        # axis Z default in XY plane; support X/Y by permutation
        n1=major_seg; n2=minor_seg
        for i in range(n1):
            th=2*PI*i/n1; cth=math.cos(th); sth=math.sin(th)
            for j in range(n2):
                ph=2*PI*j/n2; rr=major+minor*math.cos(ph)
                if axis=='Z': v=(c.x+rr*cth, c.y+rr*sth, c.z+minor*math.sin(ph))
                elif axis=='X': v=(c.x+minor*math.sin(ph), c.y+rr*cth, c.z+rr*sth)
                else: v=(c.x+rr*sth, c.y+minor*math.sin(ph), c.z+rr*cth)
                self.verts.append(tuple(v))
        for i in range(n1):
            i2=(i+1)%n1
            for j in range(n2):
                j2=(j+1)%n2; f=(base+i*n2+j, base+i2*n2+j, base+i2*n2+j2, base+i*n2+j2)
                self.faces.append(f); self.fmat.append(mi); self.sm.append(smooth)
    def tube(self, pts, radius, mat=ROPE, sides=6, smooth=True, radii=None):
        pts=[Vector(p) for p in pts]
        if len(pts)<2: return
        base=len(self.verts); mi=self._m(mat); rings=[]
        for i,p in enumerate(pts):
            if i==0: t=(pts[1]-pts[0]).normalized()
            elif i==len(pts)-1: t=(pts[-1]-pts[-2]).normalized()
            else: t=(pts[i+1]-pts[i-1]).normalized()
            if abs(t.z)>0.92:
                u=Vector((1,0,0))
            else:
                u=t.cross(Vector((0,0,1))).normalized()
            w=t.cross(u).normalized()
            rr = radii[i] if radii else radius
            ring=[]
            for k in range(sides):
                a=2*PI*k/sides; self.verts.append(tuple(p + rr*(u*math.cos(a)+w*math.sin(a)))); ring.append(base+i*sides+k)
            rings.append(ring)
        for i in range(len(pts)-1):
            a=rings[i]; b=rings[i+1]
            for k in range(sides):
                k2=(k+1)%sides; f=(a[k], a[k2], b[k2], b[k])
                self.faces.append(f); self.fmat.append(mi); self.sm.append(smooth)
        # caps with tiny fans
        for ring, cen, order in [(rings[0],pts[0],False),(rings[-1],pts[-1],True)]:
            ci=len(self.verts); self.verts.append(tuple(cen))
            for k in range(sides):
                k2=(k+1)%sides; f=(ci,ring[k],ring[k2]) if not order else (ci,ring[k2],ring[k])
                self.faces.append(f); self.fmat.append(mi); self.sm.append(smooth)
    def grid(self, xs, ys, zs, mat, smooth=True):
        # xs list rows, ys columns? Build quads for matrix; not needed except roofs
        pass
    def build(self, bevel=0.0, bevel_segments=2, bevel_angle=45.0):
        mesh=bpy.data.meshes.new(self.name+'_mesh')
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        for m in self.mats: mesh.materials.append(m)
        if self.fmat: mesh.polygons.foreach_set('material_index', self.fmat)
        if self.sm: mesh.polygons.foreach_set('use_smooth', self.sm)
        if self.has_uv:
            uv_layer = mesh.uv_layers.new(name='UVMap')
            flat=[]
            for fi,f in enumerate(self.faces):
                fuv=self.uv_by_face.get(fi, tuple((0.0,0.0) for _ in f))
                for (u,v) in fuv: flat.extend((float(u),float(v)))
            uv_layer.data.foreach_set('uv', flat)
        mesh.update()
        ob=bpy.data.objects.new(self.name, mesh); ob.location=self.origin
        coll(self.collection).objects.link(ob)
        if bevel>0 and ENABLE_BEVEL and len(self.faces)<=2200:
            md=ob.modifiers.new('EdgeChamfer','BEVEL'); md.width=bevel; md.segments=min(2,bevel_segments); md.limit_method='ANGLE'; md.angle_limit=math.radians(bevel_angle); md.harden_normals=True; md.use_clamp_overlap=False
        return ob
    def polycount(self): return len(self.faces)

def make_uv_plane(name, path, center, width, facing='S', collection='04_Signage', mat_name=None, rot_extra=(0,0,0), offset=0.012):
    img = bpy.data.images.load(path, check_existing=True)
    aspect = img.size[0]/max(1,img.size[1]); height=width/aspect
    rz_map={'S':0.0,'N':180.0,'E':90.0,'W':-90.0}
    rz=rz_map[facing]+rot_extra[2]
    c=Vector(center)
    # local quad coordinates: face toward -Y at rot0
    pts=[(-width/2,-height/2),(width/2,-height/2),(width/2,height/2),(-width/2,height/2)]
    verts=[(x, 0.0, z) for x,z in pts]
    uv=[(0,0),(1,0),(1,1),(0,1)]
    mesh=bpy.data.meshes.new(name+'_mesh'); mesh.from_pydata(verts, [], [(0,1,2,3)]); mesh.update()
    uvl=mesh.uv_layers.new(name='UVMap')
    for loop_idx, uv in enumerate(uv): uvl.data[loop_idx].uv=uv
    mat=image_mat(mat_name or ('IMG_'+os.path.basename(path)), path, cloth=False, bump=0.10, sheen=0.0, spec=0.35, tint_rough=(0.45,0.78))
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(name, mesh); coll(collection).objects.link(ob); ob.location=c
    ob.rotation_euler=(rot_extra[0]*PI/180, rot_extra[1]*PI/180, rz*PI/180)
    return ob

def load_fonts():
    # optional: fonts are included in project assets for documented provenance; signage itself is baked textures
    pass

def prop(name, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1)):
    ob=bpy.data.objects.new(name, None); coll('11_Controls').objects.link(ob); ob.location=loc; ob.rotation_euler=tuple(r*PI/180 for r in rot); ob.scale=scale; return ob

def set_obj_origin(ob, loc):
    ob.location=loc
    return ob

if __name__ == '__main__':
    print('common.py loaded')
