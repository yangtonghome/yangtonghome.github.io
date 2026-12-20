#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
laundromat.py  —  《雨夜自助洗衣店》 / RAIN-NIGHT LAUNDROMAT
A complete, self-contained Blender Python scene. No external assets, no network access,
no manual UI steps. It builds geometry, procedural materials, practical lights, camera,
cloth/dryer animation, rain, glass rivulets, and render settings from an empty scene.


Target delivery: 10 s, 16:9, 24 fps, 1920x1080, frames 1-240, ONE continuous camera move.

Usage (from the folder containing this file):
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python laundromat.py -- --render-mp4
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python laundromat.py -- --preview --frames 1,120,240
Optional flags: --scale 50..100, --samples N, --engine eevee|cycles (default: eevee),
--gpu, --motion-blur 0|1 (restrained motion blur is ON by default for the final look)
Without --render-mp4 or --preview, the scene is built and saved to laundromat.blend only.
"""

import bpy
import bmesh
import math
import random
import sys
import os
import time
from mathutils import Vector, Matrix

# ----------------------------------------------------------------------------
# Global constants
# ----------------------------------------------------------------------------
SEED = 20261220
FRAME_START = 1
FRAME_END = 240
FPS = 24
RES_X = 1920
RES_Y = 1080

# Interior shell, metres. +X is the right machine bank, +Y runs down the aisle.
X_L = -3.50
X_R = 3.15
Y_FRONT = -1.35
Y_BACK = 10.35
Z_CEIL = 3.09
FRONT_X = 2.02        # machine faces look toward the aisle (-X)
BACK_X = 3.09         # backs sit just off the right wall
DRUM_CENTER_X = 2.60
HERO_COL_Y = 7.20     # stacked-dryer column A; its upper dryer is the lit one
HERO_DOOR_Z = 1.72
DRUM_RADIUS = 0.32
AISLE_START = Vector((0.15, -1.05, 1.60))

# Cycles physical animation constants (frame units).
ROTOR_TURNS = 1.5
ROTOR_OMEGA_DEG = 360.0 * ROTOR_TURNS / (FRAME_END - FRAME_START)
ROTOR_OMEGA_RAD = math.radians(ROTOR_OMEGA_DEG)
GRAVITY_PER_FRAME2 = 9.8 / (FPS * FPS)

RNG = random.Random(SEED)

# ----------------------------------------------------------------------------
# Command line
# ----------------------------------------------------------------------------
def parse_cli():
    raw = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    cfg = {
        'do_preview': False, 'do_mp4': False,
        'frames': [1, 120, 240], 'scale': 100,
        'samples': None, 'engine': None, 'gpu': False, 'motion_blur': None,
        'outdir': None, 'tag': 'q',
    }
    i = 0
    while i < len(raw):
        a = raw[i]
        if a == '--preview': cfg['do_preview'] = True; i += 1
        elif a == '--render-mp4': cfg['do_mp4'] = True; i += 1
        elif a == '--frames' and i + 1 < len(raw):
            val = raw[i + 1]
            if ',' in val:
                cfg['frames'] = [int(x) for x in val.split(',') if x.strip()]
            elif '-' in val:
                lo, hi = val.split('-', 1); cfg['frames'] = list(range(int(lo), int(hi) + 1))
            else: cfg['frames'] = [int(val)]
            i += 2
        elif a == '--scale' and i + 1 < len(raw): cfg['scale'] = int(raw[i + 1]); i += 2
        elif a == '--samples' and i + 1 < len(raw): cfg['samples'] = int(raw[i + 1]); i += 2
        elif a == '--engine' and i + 1 < len(raw): cfg['engine'] = raw[i + 1].lower(); i += 2
        elif a == '--gpu': cfg['gpu'] = True; i += 1
        elif a == '--motion-blur' and i + 1 < len(raw): cfg['motion_blur'] = int(raw[i + 1]); i += 2
        elif a == '--tag' and i + 1 < len(raw): cfg['tag'] = raw[i + 1]; i += 2
        elif a == '--outdir' and i + 1 < len(raw): cfg['outdir'] = raw[i + 1]; i += 2
        else: i += 1
    return cfg

CFG = parse_cli()
BASE_DIR = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
OUT_DIR = os.path.abspath(CFG['outdir']) if CFG.get('outdir') else os.path.join(BASE_DIR, 'renders')

# ----------------------------------------------------------------------------
# Scene reset and collections
# ----------------------------------------------------------------------------
def reset_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for group in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras,
                  bpy.data.materials, bpy.data.node_groups, bpy.data.actions,
                  bpy.data.images, bpy.data.worlds, bpy.data.fonts):
        for block in list(group):
            try:
                if block.users == 0:
                    group.remove(block)
            except Exception:
                pass
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc

SCENE = reset_scene()

def new_col(name):
    c = bpy.data.collections.new(name)
    SCENE.collection.children.link(c)
    return c

COL_ARCH = new_col('ARCH_Interior')
COL_GLASS = new_col('GLASS_Window')
COL_BENCH = new_col('BENCH_Metal')
COL_TABLE = new_col('TABLE_Folding')
COL_MACH = new_col('MACHINES')
COL_HERO = new_col('HERO_Dryer_Active')
COL_CLOTH = new_col('CLOTH_Tumbling')
COL_RAINFX = new_col('FX_GlassRivulets')
COL_EXT = new_col('EXT_Street')
COL_RAIN = new_col('EXT_RainStreaks')
COL_FIX = new_col('LIGHTS_Fluorescent')
COL_LIGHTS = new_col('LIGHTS_Practicals')
COL_CAM = new_col('CAMERA')

def link(ob, col):
    col.objects.link(ob)
    return ob

# ----------------------------------------------------------------------------
# Shader node helpers (work on Blender 3.6-5.x where possible)
# ----------------------------------------------------------------------------
def set_sock(node, value, *names):
    for nm in names:
        s = node.inputs.get(nm)
        if s is not None:
            s.default_value = value
            return True
    return False

def mat_new(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (820, 0)
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.location = (400, 0)
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m, nt, bs

def add_tc(nt, kind='Object'):
    n = nt.nodes.new('ShaderNodeTexCoord'); n.location = (-900, 0)
    return n.outputs[kind]

def add_map(nt, vec, loc=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0)):
    n = nt.nodes.new('ShaderNodeMapping'); n.location = (-760, 0)
    n.inputs['Location'].default_value = loc
    n.inputs['Scale'].default_value = scale
    n.inputs['Rotation'].default_value = rot
    if vec is not None: nt.links.new(vec, n.inputs['Vector'])
    return n.outputs['Vector']

def add_sep(nt, vec):
    n = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs[0], n.outputs[1], n.outputs[2]

def add_comb(nt, x, y, z):
    n = nt.nodes.new('ShaderNodeCombineXYZ')
    for idx, v in enumerate((x, y, z)):
        if isinstance(v, (int, float)): n.inputs[idx].default_value = float(v)
        elif v is not None: nt.links.new(v, n.inputs[idx])
    return n.outputs['Vector']

def mth(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for idx, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[idx].default_value = float(v)
        else: nt.links.new(v, n.inputs[idx])
    return n.outputs[0]

def maprange(nt, val, fmin, fmax, tmin, tmax, clamp=True):
    n = nt.nodes.new('ShaderNodeMapRange')
    if hasattr(n, 'clamp'): n.clamp = clamp
    elif hasattr(n, 'use_clamp'): n.use_clamp = clamp
    for idx, v in ((0, val), (1, fmin), (2, fmax), (3, tmin), (4, tmax)):
        if isinstance(v, (int, float)): n.inputs[idx].default_value = float(v)
        elif v is not None: nt.links.new(v, n.inputs[idx])
    return n.outputs[0]

def ramp(nt, scalar, stops, mode='LINEAR'):
    n = nt.nodes.new('ShaderNodeValToRGB'); n.color_ramp.interpolation = mode
    els = n.color_ramp.elements
    p0, c0 = stops[0]; p1, c1 = stops[1]
    els[0].position = p0; els[1].position = p1
    els[0].color = c0; els[1].color = c1
    for pos, col in stops[2:]:
        e = els.new(pos); e.color = col
    if isinstance(scalar, (int, float)): n.inputs[0].default_value = float(scalar)
    else: nt.links.new(scalar, n.inputs[0])
    return n.outputs[0]

def mix_rgba(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend
    if isinstance(fac, (int, float)): n.inputs[0].default_value = float(fac)
    elif fac is not None: nt.links.new(fac, n.inputs[0])
    sock_a, sock_b = n.inputs[6], n.inputs[7]      # RGBA A / B
    if isinstance(a, (tuple, list)): sock_a.default_value = a[:4]
    else: nt.links.new(a, sock_a)
    if isinstance(b, (tuple, list)): sock_b.default_value = b[:4]
    else: nt.links.new(b, sock_b)
    return n.outputs[2]                             # Result_Color

def mix_float(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'FLOAT'
    if isinstance(fac, (int, float)): n.inputs[0].default_value = float(fac)
    elif fac is not None: nt.links.new(fac, n.inputs[0])
    sa, sb = n.inputs[2], n.inputs[3]               # A_Float / B_Float
    if isinstance(a, (int, float)): sa.default_value = float(a)
    else: nt.links.new(a, sa)
    if isinstance(b, (int, float)): sb.default_value = float(b)
    else: nt.links.new(b, sb)
    return n.outputs[0]                              # Result_Float

def noise_fac(nt, vec=None, scale=5.0, detail=3.0, roughness=0.5, distortion=0.0,
              dimensions='3D', lacunarity=2.0, w=None):
    n = nt.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = dimensions
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = roughness
    n.inputs['Lacunarity'].default_value = lacunarity
    n.inputs['Distortion'].default_value = distortion
    if vec is not None: nt.links.new(vec, n.inputs['Vector'])
    if w is not None:
        if isinstance(w, (int, float)): n.inputs['W'].default_value = float(w)
        else: nt.links.new(w, n.inputs['W'])
    return n.outputs['Fac']

def add_bump(nt, height, strength=0.15, distance=0.008, normal_in=None):
    n = nt.nodes.new('ShaderNodeBump')
    n.inputs['Strength'].default_value = strength
    n.inputs['Distance'].default_value = distance
    if isinstance(height, (int, float)): n.inputs['Height'].default_value = float(height)
    else: nt.links.new(height, n.inputs['Height'])
    if normal_in is not None: nt.links.new(normal_in, n.inputs['Normal'])
    return n.outputs['Normal']

def connect_surface(nt, bs, base=None, rough=None, normal=None, extra=None):
    if base is not None:
        bs.inputs['Base Color'].default_value = base if isinstance(base, tuple) else bs.inputs['Base Color'].default_value
        if not isinstance(base, tuple): nt.links.new(base, bs.inputs['Base Color'])
    if rough is not None:
        if isinstance(rough, (int, float)): bs.inputs['Roughness'].default_value = float(rough)
        else: nt.links.new(rough, bs.inputs['Roughness'])
    if normal is not None: nt.links.new(normal, bs.inputs['Normal'])
    if extra:
        for name, val in extra.items(): set_sock(bs, val, name)

# ----------------------------------------------------------------------------
# MATERIALS — procedural PBR shaders
# ----------------------------------------------------------------------------
MATS = {}

def reg(m, name=None):
    MATS[m.name] = m
    return m

# --- aged floor tiles: rough ceramic + dark grout + dirt, never mirror-like ---
def make_tile_floor():
    m, nt, bs = mat_new('MAT_FloorTile')
    tc = add_tc(nt, 'Object')
    mv = add_map(nt, tc, loc=(3.50, 1.30, 0.0))
    x, y, z = add_sep(nt, mv)
    TW, TH = 0.46, 0.50
    u = mth(nt, 'DIVIDE', x, TW)
    v = mth(nt, 'DIVIDE', y, TH)
    iu = mth(nt, 'FLOOR', u); iv = mth(nt, 'FLOOR', v)
    fu = mth(nt, 'SUBTRACT', u, iu); fv = mth(nt, 'SUBTRACT', v, iv)
    e1 = mth(nt, 'MULTIPLY', mth(nt, 'MINIMUM', fu, mth(nt, 'SUBTRACT', 1.0, fu)), TW)
    e2 = mth(nt, 'MULTIPLY', mth(nt, 'MINIMUM', fv, mth(nt, 'SUBTRACT', 1.0, fv)), TH)
    edge = mth(nt, 'MINIMUM', e1, e2)
    grout = maprange(nt, edge, 0.009, 0.024, 1.0, 0.0, clamp=True)
    cellvec = add_comb(nt, iu, iv, 0.31)
    celln = noise_fac(nt, cellvec, scale=2.7, detail=2.3, roughness=0.55)
    tilecol = ramp(nt, celln, [
        (0.20, (0.38, 0.34, 0.28, 1.0)),
        (0.42, (0.50, 0.45, 0.37, 1.0)),
        (0.60, (0.58, 0.51, 0.42, 1.0)),
        (0.78, (0.48, 0.44, 0.38, 1.0)),
        (0.92, (0.42, 0.38, 0.33, 1.0)),
    ])
    dirt = noise_fac(nt, mv, scale=0.62, detail=4.0, roughness=0.62, distortion=0.35)
    dirtg = ramp(nt, dirt, [
        (0.34, (0.62, 0.62, 0.62, 1.0)),
        (0.55, (0.86, 0.86, 0.86, 1.0)),
        (0.80, (1.0, 1.0, 1.0, 1.0)),
    ])
    tile_dirty = mix_rgba(nt, 1.0, tilecol, dirtg, 'MULTIPLY')
    groutcol = (0.060, 0.052, 0.040, 1.0)
    base = mix_rgba(nt, grout, tile_dirty, groutcol)
    rough_tile = maprange(nt, celln, 0.28, 0.76, 0.60, 0.88, clamp=True)
    rough = mix_float(nt, grout, rough_tile, 0.94)
    micro = noise_fac(nt, add_map(nt, tc, scale=(1.0, 1.0, 1.0)), scale=42.0, detail=3.0, roughness=0.58)
    bump = add_bump(nt, micro, strength=0.18, distance=0.006)
    connect_surface(nt, bs, base=base, rough=rough, normal=bump, extra={
        'Specular IOR Level': 0.40, 'IOR': 1.50,
    })
    return reg(m)

# --- aged plaster walls / ceiling; irregular damp rising from the foot of walls ---
def make_plaster(name, palette, stain=True):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    x, y, z = add_sep(nt, tc)
    big = noise_fac(nt, tc, scale=0.62, detail=4.0, roughness=0.65, distortion=0.35)
    basecol = ramp(nt, big, palette)
    dampn = noise_fac(nt, add_map(nt, tc, loc=(0.31, 0.17, 0.42)), scale=2.1, detail=4.0, roughness=0.56, distortion=0.45)
    damp = maprange(nt, dampn, 0.45, 0.68, 0.0, 1.0, clamp=True)
    if stain:
        foot = maprange(nt, z, 0.0, 0.42, 1.0, 0.0, clamp=True)
        stainfac = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', foot, damp), 0.52)
        staincol = (0.33, 0.28, 0.22, 1.0)
        base = mix_rgba(nt, stainfac, basecol, staincol)
    else:
        base = basecol
    # a little uneven yellowing / grime dust layer
    grimen = noise_fac(nt, add_map(nt, tc, loc=(0.05, 0.6, 0.1)), scale=1.05, detail=3.0, roughness=0.6)
    gfac = maprange(nt, grimen, 0.58, 0.86, 0.0, 0.20, clamp=True)
    base = mix_rgba(nt, gfac, base, (0.36, 0.33, 0.27, 1.0))
    rough = maprange(nt, damp, 0.0, 1.0, 0.68, 0.93, clamp=True)
    grain = noise_fac(nt, add_map(nt, tc, loc=(0.05, 0.11, 0.14)), scale=36.0, detail=2.5, roughness=0.55)
    bump = add_bump(nt, grain, strength=0.28, distance=0.012)
    connect_surface(nt, bs, base=base, rough=rough, normal=bump, extra={
        'Specular IOR Level': 0.30, 'IOR': 1.50,
    })
    return reg(m)

make_tile_floor()
make_plaster('MAT_WallAged', [
    (0.18, (0.48, 0.43, 0.37, 1.0)),
    (0.45, (0.61, 0.55, 0.47, 1.0)),
    (0.62, (0.72, 0.65, 0.56, 1.0)),
    (0.82, (0.55, 0.50, 0.43, 1.0)),
], stain=True)
make_plaster('MAT_CeilingAged', [
    (0.20, (0.47, 0.44, 0.39, 1.0)),
    (0.48, (0.61, 0.58, 0.52, 1.0)),
    (0.70, (0.72, 0.69, 0.62, 1.0)),
    (0.86, (0.50, 0.48, 0.43, 1.0)),
], stain=False)

# --- enamel paint on machine cabinets, with subtle orange-peel bump & uneven sheen ---
def make_paint(name, dark, light, rlo=0.38, rhi=0.62, grime=0.35):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    n1 = noise_fac(nt, add_map(nt, tc, loc=(0.11, 0.37, 0.53)), scale=2.4, detail=3.0, roughness=0.62, distortion=0.25)
    coln = ramp(nt, n1, [(0.16, dark), (0.45, tuple((dark[i]*0.5+light[i]*0.5) for i in range(3))+(1.0,)), (0.78, light), (0.93, dark)])
    dirt = noise_fac(nt, add_map(nt, tc, loc=(0.7, 0.2, 0.4)), scale=0.95, detail=3.0, roughness=0.55)
    g = maprange(nt, dirt, 0.50, 0.80, 0.0, grime, clamp=True)
    col = mix_rgba(nt, g, coln, (0.055, 0.049, 0.042, 1.0))
    rough = maprange(nt, n1, 0.20, 0.85, rlo, rhi, clamp=True)
    micro = noise_fac(nt, tc, scale=55.0, detail=2.4, roughness=0.55)
    bump = add_bump(nt, micro, strength=0.12, distance=0.0035)
    connect_surface(nt, bs, base=col, rough=rough, normal=bump, extra={
        'Specular IOR Level': 0.45, 'Coat Weight': 0.20, 'Coat Roughness': 0.22, 'IOR': 1.50,
    })
    return reg(m)

make_paint('MAT_PaintCharcoal', (0.028, 0.036, 0.044, 1.0), (0.060, 0.072, 0.086, 1.0))
make_paint('MAT_PaintNavy', (0.022, 0.032, 0.050, 1.0), (0.050, 0.068, 0.095, 1.0))
make_paint('MAT_PaintSlate', (0.045, 0.050, 0.056, 1.0), (0.082, 0.090, 0.099, 1.0))
make_paint('MAT_PaintMoss', (0.026, 0.044, 0.038, 1.0), (0.060, 0.086, 0.073, 1.0))
make_paint('MAT_FasciaGraphite', (0.020, 0.022, 0.025, 1.0), (0.043, 0.045, 0.048, 1.0), rlo=0.30, rhi=0.48)
make_paint('MAT_FixtureEnamel', (0.43, 0.40, 0.33, 1.0), (0.70, 0.66, 0.55, 1.0), rlo=0.35, rhi=0.55, grime=0.25)

# --- brushed / aged steel for door rings, levers, trim ---
def make_steel(name, base_col=(0.62, 0.63, 0.65, 1.0), metallic=1.0, rlo=0.20, rhi=0.42, rough_scale=9.0, bump=0.10):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    grainvec = add_map(nt, tc, scale=(1.0, rough_scale, 1.0))
    n = noise_fac(nt, grainvec, scale=12.0, detail=4.0, roughness=0.62)
    rough = maprange(nt, n, 0.15, 0.85, rlo, rhi, clamp=True)
    col = ramp(nt, noise_fac(nt, tc, scale=3.0, detail=2.0, roughness=0.5), [
        (0.25, tuple(c*0.72 for c in base_col[:3]) + (1.0,)),
        (0.55, base_col),
        (0.85, tuple(min(1.0, c*1.12) for c in base_col[:3]) + (1.0,)),
    ])
    bumpn = noise_fac(nt, grainvec, scale=40.0, detail=2.0, roughness=0.5)
    norm = add_bump(nt, bumpn, strength=bump, distance=0.0025)
    connect_surface(nt, bs, base=col, rough=rough, normal=norm, extra={
        'Metallic': metallic, 'Specular IOR Level': 0.50, 'Anisotropic': 0.45,
    })
    return reg(m)

make_steel('MAT_BrushedSteel', base_col=(0.60, 0.61, 0.63, 1.0), rlo=0.22, rhi=0.40)
make_steel('MAT_AgedChrome', base_col=(0.55, 0.55, 0.56, 1.0), rlo=0.18, rhi=0.36)
make_steel('MAT_DrumMetal', base_col=(0.24, 0.25, 0.28, 1.0), metallic=0.85, rlo=0.28, rhi=0.52, rough_scale=4.0, bump=0.20)
make_steel('MAT_FinSteel', base_col=(0.20, 0.22, 0.25, 1.0), metallic=0.80, rlo=0.30, rhi=0.50, bump=0.14)
make_steel('MAT_FrameIron', base_col=(0.14, 0.15, 0.16, 1.0), metallic=0.35, rlo=0.38, rhi=0.68, bump=0.24)
make_steel('MAT_TableLegs', base_col=(0.13, 0.14, 0.15, 1.0), metallic=0.40, rlo=0.35, rhi=0.60, bump=0.18)

# --- old painted bench steel; worn green-blue paint ---
def make_bench_paint():
    m, nt, bs = mat_new('MAT_BenchPaint')
    tc = add_tc(nt, 'Object')
    n1 = noise_fac(nt, add_map(nt, tc, loc=(0.37, 0.13, 0.61)), scale=3.0, detail=4.0, roughness=0.66, distortion=0.35)
    col = ramp(nt, n1, [
        (0.18, (0.028, 0.058, 0.052, 1.0)),
        (0.42, (0.050, 0.088, 0.078, 1.0)),
        (0.60, (0.094, 0.128, 0.108, 1.0)),
        (0.80, (0.044, 0.074, 0.064, 1.0)),
    ])
    dirt = noise_fac(nt, add_map(nt, tc, loc=(0.05, 0.51, 0.22)), scale=1.35, detail=3.5, roughness=0.6)
    g = maprange(nt, dirt, 0.46, 0.78, 0.0, 0.42, clamp=True)
    col2 = mix_rgba(nt, g, col, (0.062, 0.054, 0.046, 1.0))
    rough = maprange(nt, n1, 0.2, 0.8, 0.33, 0.62, clamp=True)
    micro = noise_fac(nt, tc, scale=47.0, detail=2.5, roughness=0.6)
    norm = add_bump(nt, micro, strength=0.18, distance=0.004)
    connect_surface(nt, bs, base=col2, rough=rough, normal=norm, extra={
        'Specular IOR Level': 0.42, 'Coat Weight': 0.12, 'Coat Roughness': 0.3, 'IOR': 1.50,
    })
    return reg(m)
make_bench_paint()

def make_rusty_metal(name, dark=(0.19, 0.10, 0.055, 1.0), light=(0.38, 0.25, 0.16, 1.0)):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    n1 = noise_fac(nt, add_map(nt, tc, loc=(0.27, 0.43, 0.11)), scale=5.0, detail=4.0, roughness=0.7, distortion=0.45)
    col = ramp(nt, n1, [(0.24, dark), (0.58, tuple((dark[i]+light[i])*0.5 for i in range(3))+(1.0,)), (0.86, light)])
    rough = maprange(nt, n1, 0.25, 0.85, 0.52, 0.85, clamp=True)
    pitted = noise_fac(nt, tc, scale=80.0, detail=2.5, roughness=0.6)
    norm = add_bump(nt, pitted, strength=0.35, distance=0.006)
    connect_surface(nt, bs, base=col, rough=rough, normal=norm, extra={
        'Metallic': 0.25, 'Specular IOR Level': 0.42,
    })
    return reg(m)
make_rusty_metal('MAT_RustSteel')
make_rusty_metal('MAT_ExposedSeatMetal', dark=(0.10, 0.088, 0.070, 1.0), light=(0.29, 0.25, 0.20, 1.0))

# --- paper, ink, paint-chip / damp decal materials ---
def make_paper(name, tone=(0.70, 0.61, 0.45), yellowing=0.20):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    n = noise_fac(nt, add_map(nt, tc, loc=(0.13, 0.31, 0.47)), scale=4.2, detail=3.0, roughness=0.6)
    col = ramp(nt, n, [
        (0.20, tuple(c*0.86 for c in tone)+(1.0,)),
        (0.55, tuple(tone)+(1.0,)),
        (0.80, tuple(min(1.0, c*1.08) for c in tone)+(1.0,)),
    ])
    grime = maprange(nt, noise_fac(nt, add_map(nt, tc, loc=(0.6, 0.2, 0.8)), scale=1.4, detail=3.0, roughness=0.6), 0.55, 0.85, 0.0, yellowing, clamp=True)
    col2 = mix_rgba(nt, grime, col, (0.42, 0.34, 0.22, 1.0))
    fib = noise_fac(nt, tc, scale=150.0, detail=2.0, roughness=0.55)
    norm = add_bump(nt, fib, strength=0.14, distance=0.0012)
    connect_surface(nt, bs, base=col2, rough=0.86, normal=norm, extra={'Specular IOR Level': 0.25, 'IOR': 1.45})
    return reg(m)

make_paper('MAT_PaperCream', tone=(0.74, 0.64, 0.47))
make_paper('MAT_PaperYellow', tone=(0.70, 0.60, 0.38))
make_paper('MAT_PaperGrey', tone=(0.63, 0.60, 0.55), yellowing=0.12)
make_paper('MAT_PaperTan', tone=(0.66, 0.53, 0.39), yellowing=0.25)

def make_simple(name, color, rough=0.5, metallic=0.0, coat=0.0, bump=0.0):
    m, nt, bs = mat_new(name)
    bs.inputs['Base Color'].default_value = color
    bs.inputs['Metallic'].default_value = metallic
    bs.inputs['Roughness'].default_value = rough
    set_sock(bs, coat, 'Coat Weight', 'Clearcoat')
    if bump > 0:
        tc = add_tc(nt, 'Object'); compact = noise_fac(nt, tc, scale=60.0, detail=2.0, roughness=0.5)
        nt.links.new(add_bump(nt, compact, strength=bump, distance=0.0015), bs.inputs['Normal'])
    return reg(m)

make_simple('MAT_InkBlack', (0.020, 0.019, 0.018, 1.0), rough=0.72)
make_simple('MAT_InkRed', (0.22, 0.075, 0.050, 1.0), rough=0.72)
make_simple('MAT_InkBlue', (0.050, 0.085, 0.145, 1.0), rough=0.72)
make_simple('MAT_ChipPrimer', (0.40, 0.37, 0.31, 1.0), rough=0.65, bump=0.15)
make_simple('MAT_ChipRust', (0.20, 0.12, 0.075, 1.0), rough=0.72, bump=0.3)
make_simple('MAT_ScuffPale', (0.46, 0.45, 0.42, 1.0), rough=0.7)
make_simple('MAT_ButtonCream', (0.62, 0.55, 0.42, 1.0), rough=0.38, coat=0.3)
make_simple('MAT_ButtonOchre', (0.52, 0.34, 0.14, 1.0), rough=0.38, coat=0.3)
make_simple('MAT_ButtonRed', (0.45, 0.13, 0.10, 1.0), rough=0.38, coat=0.3)
make_simple('MAT_ButtonGreen', (0.20, 0.38, 0.25, 1.0), rough=0.38, coat=0.3)
make_simple('MAT_ButtonOff', (0.088, 0.085, 0.077, 1.0), rough=0.42, coat=0.3)
make_simple('MAT_RubberGasket', (0.022, 0.024, 0.026, 1.0), rough=0.62)
make_simple('MAT_TableLaminate', (0.42, 0.33, 0.23, 1.0), rough=0.53, coat=0.12, bump=0.18)
make_simple('MAT_CurbStone', (0.23, 0.25, 0.28, 1.0), rough=0.65, bump=0.35)
make_simple('MAT_StreetPole', (0.12, 0.14, 0.17, 1.0), rough=0.45, metallic=0.5)
make_simple('MAT_AwningCanvas', (0.055, 0.070, 0.082, 1.0), rough=0.82, bump=0.05)

# --- glass: thick clear window panes, tinted smoked machine doors, hero clear lens ---
def make_fresnel_clear_glass(name, tint=(0.93, 0.97, 1.0, 1.0), gloss=(0.88, 0.92, 0.96, 1.0),
                              ior=1.50, rlo=0.018, rhi=0.042, fresnel_gain=1.6, factor_cap=0.50,
                              rough_noise_scale=5.5):
    """Camera-transmitting clear glass: Fresnel-weighted glossy reflection + transparent pass-through.
    This keeps everything seen through the pane visible while still producing wet glass reflections."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (520, 0)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.location = (-320, -80)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.location = (-40, -40)
    fr = nt.nodes.new('ShaderNodeFresnel'); fr.location = (-300, 120)
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (300, 0)
    tr.inputs['Color'].default_value = tint
    gl.inputs['Color'].default_value = gloss
    fr.inputs['IOR'].default_value = ior
    tc = add_tc(nt, 'Object')
    n = noise_fac(nt, add_map(nt, tc, loc=(0.12, 0.27, 0.45)), scale=rough_noise_scale, detail=2.5, roughness=0.55)
    rough = maprange(nt, n, 0.20, 0.82, rlo, rhi, clamp=True)
    nt.links.new(rough, gl.inputs['Roughness'])
    # more reflective at grazing angles, never enough to hide the view through the glass
    gained = mth(nt, 'MULTIPLY', fr.outputs[0], fresnel_gain)
    fac = mth(nt, 'MINIMUM', gained, factor_cap)
    nt.links.new(fac, mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    try: m.surface_render_method = 'DITHERED'
    except Exception: pass
    return reg(m)

def make_window_glass():
    return make_fresnel_clear_glass('MAT_WindowGlass', tint=(0.94, 0.97, 0.99, 1.0),
        gloss=(0.86, 0.90, 0.96, 1.0), ior=1.50, rlo=0.022, rhi=0.050,
        fresnel_gain=1.9, factor_cap=0.55, rough_noise_scale=5.5)

def make_clear_door_glass():
    return make_fresnel_clear_glass('MAT_DoorGlassClearHero', tint=(0.95, 0.98, 1.0, 1.0),
        gloss=(0.90, 0.94, 0.98, 1.0), ior=1.50, rlo=0.016, rhi=0.035,
        fresnel_gain=1.8, factor_cap=0.55, rough_noise_scale=8.0)


def make_smoked_door_glass():
    m, nt, bs = mat_new('MAT_DoorGlassSmoked')
    tc = add_tc(nt, 'Object')
    n = noise_fac(nt, add_map(nt, tc, loc=(0.3, 0.1, 0.2)), scale=3.0, detail=2.0, roughness=0.5)
    base = ramp(nt, n, [(0.30, (0.026, 0.034, 0.044, 1.0)), (0.70, (0.060, 0.075, 0.092, 1.0))])
    rough = maprange(nt, n, 0.2, 0.8, 0.045, 0.075, clamp=True)
    connect_surface(nt, bs, base=base, rough=rough, extra={
        'IOR': 1.50, 'Specular IOR Level': 0.55, 'Coat Weight': 0.60, 'Coat Roughness': 0.030,
    })
    return reg(m)

make_window_glass()
make_clear_door_glass()
make_smoked_door_glass()

# --- water: interior shallow puddle, droplets, rivulets ---
def make_puddle():
    m, nt, bs = mat_new('MAT_PuddleWater')
    tc = add_tc(nt, 'Object')
    mv = add_map(nt, tc, loc=(0.37, 0.12, 0.3))
    ripple = noise_fac(nt, mv, scale=9.0, detail=3.0, roughness=0.55, distortion=0.3)
    norm = add_bump(nt, ripple, strength=0.10, distance=0.008)
    base = (0.013, 0.023, 0.034, 1.0)
    connect_surface(nt, bs, base=base, rough=0.018, normal=norm, extra={
        'IOR': 1.333, 'Specular IOR Level': 0.50, 'Transmission Weight': 0.16, 'Transmission': 0.16,
        'Coat Weight': 0.82, 'Coat Roughness': 0.012,
    })
    return reg(m)

def make_water():
    # Clear wet droplets/runoff: camera rays pass through while glossy Fresnel glints catch the lights.
    return make_fresnel_clear_glass('MAT_RainWater', tint=(0.86, 0.93, 0.98, 1.0),
        gloss=(0.90, 0.95, 1.0, 1.0), ior=1.333, rlo=0.035, rhi=0.095,
        fresnel_gain=2.6, factor_cap=0.65, rough_noise_scale=10.0)

make_puddle()
make_water()

# --- transparent greasy smudge for fingerprints (mix transparent + glossy film) ---
def make_smudge():
    m = bpy.data.materials.new('MAT_FingerGrease'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (500, 0)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.location = (-200, 0)
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.location = (0, 0)
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (260, 0)
    mix.inputs[0].default_value = 0.23
    bs.inputs['Base Color'].default_value = (0.15, 0.16, 0.17, 1.0)
    bs.inputs['Roughness'].default_value = 0.23
    bs.inputs['IOR'].default_value = 1.46
    bs.inputs['Specular IOR Level'].default_value = 0.50
    bs.inputs['Coat Weight'].default_value = 0.30
    bs.inputs['Coat Roughness'].default_value = 0.14
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(bs.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return reg(m)
make_smudge()

# --- soft cloth materials, sheen + micro weave bump ---
def make_cloth(name, dark, light):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    n = noise_fac(nt, add_map(nt, tc, loc=(0.15, 0.44, 0.27)), scale=3.2, detail=3.0, roughness=0.55)
    col = ramp(nt, n, [(0.18, dark), (0.50, tuple((dark[i]+light[i])*0.5 for i in range(3))+(1.0,)), (0.82, light)])
    weave = noise_fac(nt, add_map(nt, tc, scale=(1.4, 1.4, 2.2)), scale=120.0, detail=2.0, roughness=0.55)
    norm = add_bump(nt, weave, strength=0.20, distance=0.0018)
    connect_surface(nt, bs, base=col, rough=0.88, normal=norm, extra={
        'IOR': 1.45, 'Specular IOR Level': 0.25, 'Sheen Weight': 0.85, 'Sheen Roughness': 0.42,
    })
    return reg(m)

make_cloth('MAT_ClothCream', (0.58, 0.52, 0.40, 1.0), (0.82, 0.76, 0.62, 1.0))
make_cloth('MAT_ClothCoral', (0.35, 0.14, 0.10, 1.0), (0.61, 0.30, 0.22, 1.0))
make_cloth('MAT_ClothSage', (0.21, 0.30, 0.22, 1.0), (0.40, 0.49, 0.35, 1.0))
make_cloth('MAT_TowelBlue', (0.20, 0.26, 0.29, 1.0), (0.36, 0.45, 0.50, 1.0))

# --- blue polypropylene bucket plastic ---
def make_bucket_plastic():
    m, nt, bs = mat_new('MAT_BucketBlue')
    tc = add_tc(nt, 'Object')
    n = noise_fac(nt, add_map(nt, tc, loc=(0.2, 0.3, 0.1)), scale=4.0, detail=3.5, roughness=0.6)
    col = ramp(nt, n, [
        (0.20, (0.030, 0.095, 0.23, 1.0)),
        (0.50, (0.065, 0.190, 0.46, 1.0)),
        (0.74, (0.085, 0.245, 0.58, 1.0)),
        (0.92, (0.038, 0.115, 0.28, 1.0)),
    ])
    rough = maprange(nt, n, 0.25, 0.8, 0.28, 0.52, clamp=True)
    fine = noise_fac(nt, tc, scale=65.0, detail=2.5, roughness=0.55)
    norm = add_bump(nt, fine, strength=0.18, distance=0.0025)
    connect_surface(nt, bs, base=col, rough=rough, normal=norm, extra={
        'IOR': 1.49, 'Specular IOR Level': 0.48, 'Coat Weight': 0.12, 'Coat Roughness': 0.25,
    })
    return reg(m)
make_bucket_plastic()

# --- exterior wet pavement / asphalt / old brick facade ---
def make_wet_ground(name, dark, light, rlo, rhi, coat=0.25, bump=0.25):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    mv = add_map(nt, tc, loc=(0.4, 0.2, 0.3))
    big = noise_fac(nt, mv, scale=1.1, detail=4.0, roughness=0.6, distortion=0.4)
    col = ramp(nt, big, [(0.20, dark), (0.55, tuple((dark[i]+light[i])*0.5 for i in range(3))+(1.0,)), (0.85, light)])
    wetn = noise_fac(nt, add_map(nt, tc, loc=(0.1, 0.5, 0.2)), scale=3.2, detail=3.0, roughness=0.55)
    rough = maprange(nt, wetn, 0.25, 0.82, rlo, rhi, clamp=True)
    grain = noise_fac(nt, tc, scale=28.0, detail=2.5, roughness=0.6)
    norm = add_bump(nt, grain, strength=bump, distance=0.012)
    connect_surface(nt, bs, base=col, rough=rough, normal=norm, extra={
        'Specular IOR Level': 0.45, 'IOR': 1.46, 'Coat Weight': coat, 'Coat Roughness': 0.16,
    })
    return reg(m)

make_wet_ground('MAT_AsphaltWet', (0.022, 0.026, 0.034, 1.0), (0.090, 0.102, 0.120, 1.0), 0.17, 0.56, coat=0.35, bump=0.30)
make_wet_ground('MAT_SidewalkWet', (0.105, 0.115, 0.125, 1.0), (0.270, 0.280, 0.300, 1.0), 0.36, 0.72, coat=0.12, bump=0.28)

def make_brick(name, c1, c2, mortar):
    m, nt, bs = mat_new(name)
    tc = add_tc(nt, 'Object')
    x, y, z = add_sep(nt, tc)
    vec = add_comb(nt, y, z, 0.0)
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value = c1
    br.inputs['Color2'].default_value = c2
    br.inputs['Mortar'].default_value = mortar
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.028
    br.inputs['Mortar Smooth'].default_value = 0.25
    br.inputs['Bias'].default_value = 0.25
    br.inputs['Brick Width'].default_value = 0.48
    br.inputs['Row Height'].default_value = 0.24
    nt.links.new(vec, br.inputs['Vector'])
    col = br.outputs['Color']
    dirt = noise_fac(nt, add_map(nt, tc, loc=(0.3, 0.7, 0.2)), scale=1.3, detail=4.0, roughness=0.6, distortion=0.3)
    g = ramp(nt, dirt, [(0.25, (0.55, 0.55, 0.55, 1.0)), (0.55, (0.9, 0.9, 0.9, 1.0)), (0.80, (1.0, 1.0, 1.0, 1.0))])
    col2 = mix_rgba(nt, 1.0, col, g, 'MULTIPLY')
    wet = noise_fac(nt, tc, scale=4.2, detail=3.0, roughness=0.55)
    rough = maprange(nt, wet, 0.25, 0.8, 0.55, 0.88, clamp=True)
    norm = add_bump(nt, br.outputs['Fac'], strength=0.45, distance=0.03)
    connect_surface(nt, bs, base=col2, rough=rough, normal=norm, extra={'Specular IOR Level': 0.30})
    return reg(m)

make_brick('MAT_FacadeBrickA', (0.040, 0.049, 0.061, 1.0), (0.070, 0.081, 0.096, 1.0), (0.022, 0.024, 0.026, 1.0))
make_brick('MAT_FacadeBrickB', (0.032, 0.038, 0.054, 1.0), (0.061, 0.070, 0.084, 1.0), (0.018, 0.020, 0.024, 1.0))

# --- emissive practicals and windows ---
def make_emission(name, color, strength, roughness=0.4):
    m, nt, bs = mat_new(name)
    bs.inputs['Base Color'].default_value = tuple(c*0.6 for c in color[:3]) + (1.0,)
    bs.inputs['Roughness'].default_value = roughness
    set_sock(bs, color, 'Emission Color', 'Emission')
    set_sock(bs, strength, 'Emission Strength')
    return reg(m)

make_emission('MAT_TubeWarm', (1.0, 0.84, 0.63, 1.0), 11.0, 0.35)
# separate material for the ONE flickering tube (animated emission strength)
FLICKER_TUBE = make_emission('MAT_TubeFlicker', (1.0, 0.84, 0.63, 1.0), 11.0, 0.35)
make_emission('MAT_DrumLampGlow', (1.0, 0.63, 0.36, 1.0), 1.8, 0.5)
make_emission('MAT_LEDAmber', (1.0, 0.55, 0.14, 1.0), 2.4, 0.4)
make_simple('MAT_LEDOff', (0.008, 0.009, 0.009, 1.0), rough=0.25, coat=0.5)
make_emission('MAT_StreetBulb', (0.62, 0.80, 1.0, 1.0), 20.0, 0.25)
make_emission('MAT_WindowWarm', (0.48, 0.32, 0.19, 1.0), 1.05, 0.5)
make_emission('MAT_WindowWarmDim', (0.42, 0.34, 0.28, 1.0), 0.55, 0.5)
make_emission('MAT_WindowCool', (0.21, 0.33, 0.40, 1.0), 0.75, 0.5)
make_emission('MAT_WindowCoolDim', (0.18, 0.27, 0.33, 1.0), 0.33, 0.5)
make_emission('MAT_SignWarm', (0.50, 0.37, 0.25, 1.0), 0.75, 0.5)

# subtle water-stain / grease decal films (transparent mix, matte-ish) ---
def make_film_decal(name, color, opacity, rough=0.85):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = opacity
    bs.inputs['Base Color'].default_value = color
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Specular IOR Level'].default_value = 0.25
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(bs.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return reg(m)

make_film_decal('MAT_DampStainFilm', (0.23, 0.20, 0.14, 1.0), 0.32, rough=0.9)
make_film_decal('MAT_RustStreakFilm', (0.28, 0.16, 0.09, 1.0), 0.30, rough=0.75)

# --- translucent oblique rain streaks: transparent + faint cold-blue emission ---
def make_rain_streak(name, color, strength, opacity):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (400, 0)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.location = (-180, 0)
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (40, 0)
    em.inputs['Color'].default_value = color
    em.inputs['Strength'].default_value = strength
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (220, 0)
    mix.inputs[0].default_value = opacity
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return reg(m)

make_rain_streak('MAT_RainNearBright', (0.68, 0.82, 1.0, 1.0), 2.40, 0.70)
make_rain_streak('MAT_RainMid', (0.55, 0.70, 0.90, 1.0), 1.70, 0.55)
make_rain_streak('MAT_RainFar', (0.50, 0.66, 0.85, 1.0), 0.95, 0.40)

print('[laundromat] Materials ready:', len(MATS))

# @@END_PART1@@

# ----------------------------------------------------------------------------
# Mesh construction helpers (bmesh-first, headless safe)
# ----------------------------------------------------------------------------
def finish_bm(bm, name, smooth=True, sharp_angle=None, recalc=True):
    if recalc and len(bm.faces) > 0:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if smooth:
        for f in bm.faces: f.smooth = True
    if sharp_angle is not None:
        lim = math.radians(sharp_angle)
        for e in bm.edges:
            if len(e.link_faces) >= 2:
                try:
                    ang = e.calc_face_angle(0.0)
                except Exception:
                    continue
                if ang > lim: e.smooth = False
    me = bpy.data.meshes.new(name + '_mesh')
    bm.to_mesh(me); bm.free(); me.update()
    return me

def box_mesh(name, sx, sy, sz, bevel=0.0, segments=3, sharp_angle=24.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)), verts=list(bm.verts))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, 0.45 * min(sx, sy, sz)),
                        segments=segments, affect='EDGES', clamp_overlap=True, profile=0.5)
    return finish_bm(bm, name, smooth=True, sharp_angle=sharp_angle)

def make_box(name, size, loc, mat=None, col=None, bevel=0.0, seg=3, sharp_angle=24.0,
             rot=None, parent=None):
    me = box_mesh(name, size[0], size[1], size[2], bevel=bevel, segments=seg, sharp_angle=sharp_angle)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    if rot: ob.rotation_euler = rot
    if parent is not None: ob.parent = parent
    link(ob, col if col is not None else COL_ARCH)
    if mat is not None:
        if isinstance(mat, str): mat = MATS[mat]
        me.materials.append(mat)
    return ob

def revolve_z_mesh(name, profile, seg=48, smooth=True, sharp_angle=None):
    """Revolve a (radius, z) profile around world Z. r=0 entries become pole vertices."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if abs(r) < 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([bm.verts.new((r * math.sin(2*math.pi*i/seg), r * math.cos(2*math.pi*i/seg), z)) for i in range(seg)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i+1]
        if len(a) == 1 and len(b) > 1:
            for j in range(seg):
                bm.faces.new((a[0], b[j], b[(j+1) % seg]))
        elif len(a) > 1 and len(b) == 1:
            for j in range(seg):
                bm.faces.new((a[j], a[(j+1) % seg], b[0]))
        elif len(a) > 1 and len(b) > 1:
            for j in range(seg):
                bm.faces.new((a[j], a[(j+1) % seg], b[(j+1) % seg], b[j]))
    return finish_bm(bm, name, smooth=smooth, sharp_angle=sharp_angle)

def revolve_x_mesh(name, profile, seg=48, smooth=True, sharp_angle=None):
    """Revolve a (radius, x) profile around world X (poles supported)."""
    bm = bmesh.new()
    rings = []
    for r, x in profile:
        if abs(r) < 1e-5:
            rings.append([bm.verts.new((x, 0.0, 0.0))])
        else:
            rings.append([bm.verts.new((x, r * math.sin(2*math.pi*i/seg), r * math.cos(2*math.pi*i/seg))) for i in range(seg)])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i+1]
        if len(a) == 1 and len(b) > 1:
            for j in range(seg):
                bm.faces.new((a[0], b[j], b[(j+1) % seg]))
        elif len(a) > 1 and len(b) == 1:
            for j in range(seg):
                bm.faces.new((a[j], a[(j+1) % seg], b[0]))
        elif len(a) > 1 and len(b) > 1:
            for j in range(seg):
                bm.faces.new((a[j], a[(j+1) % seg], b[(j+1) % seg], b[j]))
    return finish_bm(bm, name, smooth=smooth, sharp_angle=sharp_angle)

def make_rev_z(name, profile, loc=(0,0,0), mat=None, col=None, rot=None, seg=48, smooth=True):
    me = revolve_z_mesh(name, profile, seg=seg, smooth=smooth)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if rot: ob.rotation_euler = rot
    link(ob, col or COL_BENCH)
    if mat is not None:
        me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def make_rev_x(name, profile, loc=(0,0,0), mat=None, col=None, rot=None, seg=48, smooth=True):
    me = revolve_x_mesh(name, profile, seg=seg, smooth=smooth)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if rot: ob.rotation_euler = rot
    link(ob, col or COL_BENCH)
    if mat is not None:
        me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def torus_x_mesh(name, major, minor, x_center=0.0, seg=64, tube_seg=12, smooth=True):
    bm = bmesh.new(); rings = []
    for i in range(seg):
        th = 2.0*math.pi*i/seg
        ring = []
        for j in range(tube_seg):
            ph = 2.0*math.pi*j/tube_seg
            rr = major + minor*math.cos(ph)
            ring.append(bm.verts.new((x_center + minor*math.sin(ph), rr*math.sin(th), rr*math.cos(th))))
        rings.append(ring)
    for i in range(seg):
        a = rings[i]; b = rings[(i+1) % seg]
        for j in range(tube_seg):
            bm.faces.new((a[j], a[(j+1) % tube_seg], b[(j+1) % tube_seg], b[j]))
    return finish_bm(bm, name, smooth=smooth)

def torus_z_mesh(name, major, minor, z_center=0.0, seg=48, tube_seg=8, smooth=True):
    bm = bmesh.new(); rings = []
    for i in range(seg):
        th = 2.0*math.pi*i/seg
        ring = []
        for j in range(tube_seg):
            ph = 2.0*math.pi*j/tube_seg
            rr = major + minor*math.cos(ph)
            ring.append(bm.verts.new((rr*math.sin(th), rr*math.cos(th), z_center + minor*math.sin(ph))))
        rings.append(ring)
    for i in range(seg):
        a = rings[i]; b = rings[(i+1) % seg]
        for j in range(tube_seg):
            bm.faces.new((a[j], a[(j+1) % tube_seg], b[(j+1) % tube_seg], b[j]))
    return finish_bm(bm, name, smooth=smooth)

def make_torus_x(name, major, minor, loc, mat, col, seg=64, tube_seg=12, parent=None):
    me = torus_x_mesh(name, major, minor, 0.0, seg, tube_seg)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if parent is not None: ob.parent = parent
    link(ob, col); me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def make_torus_z(name, major, minor, loc, mat, col, seg=48, tube_seg=8):
    me = torus_z_mesh(name, major, minor, 0.0, seg, tube_seg)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    link(ob, col); me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def swept_tube_mesh(name, pts, radius, seg=12, smooth=True, sharp_angle=None):
    bm = bmesh.new()
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if n < 2: raise ValueError('tube needs at least 2 points')
    rings = []
    for i in range(n):
        if i == 0: t = pts[1] - pts[0]
        elif i == n-1: t = pts[-1] - pts[-2]
        else: t = pts[i+1] - pts[i-1]
        t = t.normalized() if t.length > 1e-9 else Vector((0.0, 0.0, 1.0))
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        e1 = t.cross(ref)
        if e1.length < 1e-7: e1 = Vector((1.0, 0.0, 0.0))
        e1.normalize()
        e2 = t.cross(e1).normalized()
        ring = []
        for j in range(seg):
            a = 2.0*math.pi*j/seg
            ring.append(bm.verts.new(pts[i] + radius*(math.cos(a)*e1 + math.sin(a)*e2)))
        rings.append(ring)
    for i in range(n-1):
        a, b = rings[i], rings[i+1]
        for j in range(seg):
            bm.faces.new((a[j], a[(j+1) % seg], b[(j+1) % seg], b[j]))
    # end caps (ngons)
    bm.faces.new(list(rings[0]))
    bm.faces.new(list(reversed(rings[-1])))
    return finish_bm(bm, name, smooth=smooth, sharp_angle=sharp_angle)

def make_tube(name, pts, radius, mat, col, loc=(0,0,0), parent=None, seg=12, rot=None):
    me = swept_tube_mesh(name, pts, radius, seg=seg)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if rot: ob.rotation_euler = rot
    if parent is not None: ob.parent = parent
    link(ob, col); me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def dome_mesh(name, R=0.305, bulge=0.034, thickness=0.012, seg=64, rings=12, sharp_angle=None):
    """Thick convex porthole lens, local origin at rim plane, apex toward -X (camera side)."""
    bm = bmesh.new()
    def ring_verts(rad, xoff):
        return [bm.verts.new((xoff, rad*math.sin(2*math.pi*i/seg), rad*math.cos(2*math.pi*i/seg))) for i in range(seg)]
    outer_c = bm.verts.new((-bulge, 0.0, 0.0))
    inner_c = bm.verts.new((-bulge + thickness, 0.0, 0.0))
    outer_rings = []; inner_rings = []
    for k in range(1, rings + 1):
        r = R * k / rings
        xo = -bulge * (1.0 - (r / R) ** 2)
        xi = xo + thickness
        outer_rings.append(ring_verts(r, xo)); inner_rings.append(ring_verts(r, xi))
    # outer surface
    for j in range(seg): bm.faces.new((outer_c, outer_rings[0][j], outer_rings[0][(j+1) % seg]))
    for k in range(rings - 1):
        a, b = outer_rings[k], outer_rings[k+1]
        for j in range(seg): bm.faces.new((a[j], a[(j+1) % seg], b[(j+1) % seg], b[j]))
    # inner surface
    for j in range(seg): bm.faces.new((inner_c, inner_rings[0][(j+1) % seg], inner_rings[0][j]))
    for k in range(rings - 1):
        a, b = inner_rings[k], inner_rings[k+1]
        for j in range(seg): bm.faces.new((a[j], b[j], b[(j+1) % seg], a[(j+1) % seg]))
    # rim between the two edge rings
    a = outer_rings[-1]; b = inner_rings[-1]
    for j in range(seg): bm.faces.new((a[j], a[(j+1) % seg], b[(j+1) % seg], b[j]))
    return finish_bm(bm, name, smooth=True, sharp_angle=sharp_angle)

def annulus_mesh(name, r_in, r_out, thickness, seg=72, smooth=True, sharp_angle=28.0):
    """Flat door bezel ring: yz-plane annulus extruded from x=0 toward +X."""
    bm = bmesh.new()
    def ring(r, x):
        return [bm.verts.new((x, r*math.sin(2*math.pi*i/seg), r*math.cos(2*math.pi*i/seg))) for i in range(seg)]
    fi = ring(r_in, 0.0); fo = ring(r_out, 0.0)
    bi = ring(r_in, thickness); bo = ring(r_out, thickness)
    for j in range(seg):
        jn = (j+1) % seg
        # front face toward camera (-X side) at x=0; back face at x=thickness
        bm.faces.new((fi[j], fo[j], fo[jn], fi[jn]))
        bm.faces.new((bi[jn], bo[jn], bo[j], bi[j]))
        bm.faces.new((fo[j], bo[j], bo[jn], fo[jn]))
        bm.faces.new((fi[jn], bi[jn], bi[j], fi[j]))
    return finish_bm(bm, name, smooth=smooth, sharp_angle=sharp_angle)

def make_annulus(name, r_in, r_out, thickness, loc, mat, col, seg=72, parent=None, rot=None):
    me = annulus_mesh(name, r_in, r_out, thickness, seg=seg)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if rot: ob.rotation_euler = rot
    if parent is not None: ob.parent = parent
    link(ob, col); me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def quad_yz_mesh(name, x, yc, zc, w, h):
    verts = [(x, yc - w/2, zc - h/2), (x, yc + w/2, zc - h/2), (x, yc + w/2, zc + h/2), (x, yc - w/2, zc + h/2)]
    faces = [(0, 1, 2, 3)]
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], faces); me.update()
    return me

def quad_xz_mesh(name, x1, x2, y, z1, z2):
    verts = [(x1, y, z1), (x1, y, z2), (x2, y, z2), (x2, y, z1)]
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
    return me

def quad_xy_mesh(name, xc, yc, z, sx, sy):
    verts = [(xc - sx/2, yc - sy/2, z), (xc + sx/2, yc - sy/2, z), (xc + sx/2, yc + sy/2, z), (xc - sx/2, yc + sy/2, z)]
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
    return me

def make_quad_yz(name, x, yc, zc, w, h, mat, col, parent=None, rot=None):
    me = quad_yz_mesh(name, x, yc, zc, w, h)
    ob = bpy.data.objects.new(name, me); ob.location = (0, 0, 0)
    if rot: ob.rotation_euler = rot
    if parent is not None: ob.parent = parent
    link(ob, col); me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def blob_pts_yz(yc, zc, w, h, seed, n=14, rough=0.38):
    rng = local_rng(seed)
    pts = []
    for i in range(n):
        a = 2.0*math.pi*i/n + rng.uniform(-0.12, 0.12)
        rr = 1.0 + rng.uniform(-rough, rough)
        # small scalloped edge to read as flaked paint / worn patch
        scallop = 1.0 + 0.15*math.sin(3.0*a + rng.uniform(0, 2.0))
        pts.append((yc + (w/2)*rr*scallop*math.cos(a), zc + (h/2)*rr*scallop*math.sin(a)))
    return pts

def local_rng(seed):
    return random.Random(seed)

def blob_yz_mesh(name, x, pts):
    verts = [(x, y, z) for (y, z) in pts]
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], [tuple(range(len(verts)))]); me.update()
    return me

def blob_xy_mesh(name, z, pts):
    verts = [(x, y, z) for (x, y) in pts]
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], [tuple(range(len(verts)))]); me.update()
    return me

def make_blob_yz(name, x, yc, zc, w, h, mat, col, seed=0, n=14, rough=0.38, parent=None):
    pts = blob_pts_yz(yc, zc, w, h, seed, n=n, rough=rough)
    me = blob_yz_mesh(name, x, pts)
    ob = bpy.data.objects.new(name, me); link(ob, col)
    if parent is not None: ob.parent = parent
    me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def make_blob_xy(name, xc, yc, z, w, h, mat, col, seed=0, n=14, rough=0.38):
    rng = local_rng(seed); pts = []
    for i in range(n):
        a = 2.0*math.pi*i/n + rng.uniform(-0.10, 0.10)
        rr = 1.0 + rng.uniform(-rough, rough)
        pts.append((xc + (w/2)*rr*math.cos(a), yc + (h/2)*rr*math.sin(a)))
    me = blob_xy_mesh(name, z, pts)
    ob = bpy.data.objects.new(name, me); link(ob, col)
    me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def cloth_mesh_builder(name, w, h, nu=30, nv=21, amp=0.024, phase=0.4,
                       wave1=1.8, wave2=0.6, twist=0.11, pinch=0.02):
    """Wrinkled, folded fabric sheet lying mostly in YZ, folds displaced along X."""
    verts = []
    for j in range(nv):
        v = -h/2 + h * j / (nv - 1)
        for i in range(nu):
            u = -w/2 + w * i / (nu - 1)
            foldx = amp * (0.62*math.sin(2*math.pi*(wave1*u/w + wave2*v/h) + phase) +
                           0.38*math.sin(2*math.pi*(1.7*v/h - 0.72*u/w) + phase*1.9 + 0.8))
            # gentle cloth drape: edges curl a touch, whole sheet slightly skewed
            yy = u + twist*v + 0.012*math.sin(2*math.pi*v/h + phase)
            zz = v + pinch*math.sin(2*math.pi*u/w + phase*0.7) * (0.5 + v/h)
            verts.append((foldx, yy, zz))
    faces = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a = j*nu + i
            faces.append((a, a+1, a+nu+1, a+nu))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    return me

def make_cloth_obj(name, w, h, mat, col, nu=30, nv=21, amp=0.024, phase=0.4,
                   wave1=1.8, wave2=0.6, twist=0.11, pinch=0.02):
    me = cloth_mesh_builder(name, w, h, nu=nu, nv=nv, amp=amp, phase=phase,
                            wave1=wave1, wave2=wave2, twist=twist, pinch=pinch)
    ob = bpy.data.objects.new(name, me); link(ob, col)
    me.materials.append(MATS[mat])
    # A little thickness so cloth has a soft hem and catches rim light.
    mod = ob.modifiers.new('ClothThickness', 'SOLIDIFY')
    mod.thickness = 0.0075; mod.offset = 0.0; mod.use_even_offset = True
    ob.rotation_mode = 'XYZ'
    return ob

print('[laundromat] Mesh helpers ready')

def make_text(name, body, size, ink_mat, col, loc, rot=(math.pi/2, 0.0, -math.pi/2),
              align_x='CENTER', align_y='CENTER', line_spacing=1.15, extrude=0.0):
    """Flat FONT object (built-in Bfont, zero extrusion) used as printed ink on paper."""
    cu = bpy.data.curves.new(name + '_curve', 'FONT')
    cu.body = body
    cu.size = float(size)
    cu.align_x = align_x; cu.align_y = align_y
    cu.space_line = line_spacing; cu.space_character = 1.0
    cu.extrude = extrude
    cu.materials.append(MATS[ink_mat])
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc; ob.rotation_euler = rot
    link(ob, col)
    return ob

# @@END_PART2@@
# ----------------------------------------------------------------------------
# ARCHITECTURE — floor, plaster walls/ceiling, full-height left glass wall
# ----------------------------------------------------------------------------
GLASS_BOUNDS = [-1.30, 0.85, 2.80, 4.85, 7.15, 9.15, 10.35]
GLASS_PANE_X = -3.490
GLASS_INNER_FACE_X = GLASS_PANE_X + 0.006   # pane thickness 0.012

def build_architecture():
    # Tile floor. Object origin at world origin so Procedural Object coordinates equal world coords.
    me = quad_xy_mesh('Floor_Tiles', -0.175, 4.50, 0.0, 6.70, 11.72)
    ob = bpy.data.objects.new('Floor_Tiles', me); link(ob, COL_ARCH); me.materials.append(MATS['MAT_FloorTile'])
    # Back, right and front walls: thick plaster slabs. Front wall closes the room behind camera.
    make_box('Wall_Back', (6.70, 0.06, 3.09), (-0.175, Y_BACK + 0.03, 1.545), mat='MAT_WallAged', col=COL_ARCH)
    make_box('Wall_Right', (0.06, 11.72, 3.09), (X_R + 0.034, 4.50, 1.545), mat='MAT_WallAged', col=COL_ARCH)
    make_box('Wall_Front', (6.70, 0.06, 3.09), (-0.175, Y_FRONT - 0.03, 1.545), mat='MAT_WallAged', col=COL_ARCH)
    make_box('Ceiling', (6.70, 11.76, 0.06), (-0.175, 4.50, Z_CEIL + 0.03), mat='MAT_CeilingAged', col=COL_ARCH)
    # A little old skirting on the right wall and back wall, damp-darkened wood/plaster
    make_box('Skirting_Back', (6.70, 0.035, 0.12), (-0.175, Y_BACK - 0.018, 0.10), mat='MAT_PaintCharcoal', col=COL_ARCH, bevel=0.006)
    make_box('Skirting_Right', (0.035, 11.72, 0.12), (X_R - 0.018, 4.50, 0.10), mat='MAT_PaintCharcoal', col=COL_ARCH, bevel=0.006)
    print('[laundromat] Architecture built')

build_architecture()

# ----------------------------------------------------------------------------
# LEFT GLASS WALL — floor-to-ceiling panes, iron mullions, glass entrance door
# ----------------------------------------------------------------------------
def build_glass_wall():
    # Panes: thick clear glass slabs so Cycles transmits & refracts the rainy street.
    for i in range(len(GLASS_BOUNDS) - 1):
        a, b = GLASS_BOUNDS[i], GLASS_BOUNDS[i + 1]
        cy = 0.5 * (a + b); w = (b - a) - 0.065
        pane = make_box(f'WindowPane_{i+1}', (0.012, w, 2.84), (GLASS_PANE_X, cy, 1.56),
                        mat='MAT_WindowGlass', col=COL_GLASS)
        pane['pane_center_y'] = cy; pane['pane_width'] = w
    # Floor sill and ceiling header, aged dark iron
    make_box('WindowSill', (0.11, 11.65, 0.07), (-3.46, 4.52, 0.105), mat='MAT_FrameIron', col=COL_GLASS, bevel=0.008)
    make_box('WindowHeader', (0.11, 11.65, 0.08), (-3.46, 4.52, 3.035), mat='MAT_FrameIron', col=COL_GLASS, bevel=0.008)
    # Vertical iron mullions at bay boundaries
    for i, yb in enumerate(GLASS_BOUNDS):
        make_box(f'WindowMullion_{i+1}', (0.085, 0.075, 2.94), (-3.46, yb, 1.56),
                 mat='MAT_FrameIron', col=COL_GLASS, bevel=0.010)
        # small rust flakes at the foot of each mullion, close to the sill
        make_blob_yz(f'MullionRust_{i+1}', -3.414, yb, 0.27, 0.060, 0.14, 'MAT_RustSteel', COL_GLASS, seed=310+i, n=10, rough=0.45)
    # First bay is the glazed entrance door (the camera starts just inside it).
    # Reinforced kick rail, lock plate and an aged vertical pull handle for the entry door.
    make_box('DoorKickRail', (0.075, 2.10, 0.075), (-3.445, -0.225, 0.24), mat='MAT_FrameIron', col=COL_GLASS, bevel=0.008)
    make_box('DoorLockPlate', (0.026, 0.13, 0.25), (-3.432, -0.19, 1.15), mat='MAT_BrushedSteel', col=COL_GLASS, bevel=0.012)
    make_tube('DoorPullHandle', [(-3.430, -0.24, 1.02), (-3.365, -0.26, 1.10), (-3.345, -0.24, 1.24), (-3.365, -0.20, 1.38), (-3.425, -0.20, 1.42)], 0.0115, 'MAT_AgedChrome', COL_GLASS, seg=12)
    make_box('DoorHandleBracketA', (0.028, 0.045, 0.06), (-3.438, -0.24, 1.04), mat='MAT_BrushedSteel', col=COL_GLASS, bevel=0.006)
    make_box('DoorHandleBracketB', (0.028, 0.045, 0.06), (-3.438, -0.20, 1.40), mat='MAT_BrushedSteel', col=COL_GLASS, bevel=0.006)
    # Fingerprints around the entry pull handle — greasy films on the inside of the glass pane.
    fp_x = GLASS_INNER_FACE_X + 0.0025
    make_blob_yz('Fingerprint_Door_A', fp_x, -0.12, 1.28, 0.070, 0.085, 'MAT_FingerGrease', COL_GLASS, seed=701, n=12)
    make_blob_yz('Fingerprint_Door_B', fp_x, -0.20, 1.18, 0.060, 0.095, 'MAT_FingerGrease', COL_GLASS, seed=702, n=12)
    make_blob_yz('Fingerprint_Door_C', fp_x, -0.32, 1.30, 0.055, 0.070, 'MAT_FingerGrease', COL_GLASS, seed=703, n=11)
    make_blob_yz('Smudge_Door_Palm', fp_x, -0.19, 1.32, 0.120, 0.095, 'MAT_FingerGrease', COL_GLASS, seed=704, n=14, rough=0.25)
    # A small paper card on the entry glass, taped at the corners, facing the interior.
    make_box('DoorPriceCard', (0.0018, 0.44, 0.20), (GLASS_INNER_FACE_X + 0.0035, 0.16, 1.83), mat='MAT_PaperGrey', col=COL_GLASS)
    make_text('DoorPriceCard_Text1', 'OPEN 7AM - 10:30PM', 0.042, 'MAT_InkBlack', COL_GLASS, (-3.4786, 0.16, 1.865), rot=(math.pi/2, 0, math.pi/2))
    make_text('DoorPriceCard_Text2', 'LAST WASH 10:00 PM', 0.036, 'MAT_InkBlack', COL_GLASS, (-3.4787, 0.16, 1.790), rot=(math.pi/2, 0, math.pi/2))
    # Hand-lettered paper sign on a pane that appears in the opening frame (left third of shot).
    card_y, card_z = 6.85, 2.16
    make_box('WindowNoticePaper', (0.0018, 0.52, 0.22), (GLASS_INNER_FACE_X + 0.0038, card_y, card_z), mat='MAT_PaperYellow', col=COL_GLASS)
    make_text('WindowNotice_T1', 'LAST WASH 10:30 PM', 0.046, 'MAT_InkBlack', COL_GLASS, (-3.4784, card_y, card_z + 0.036), rot=(math.pi/2, 0, math.pi/2))
    make_text('WindowNotice_T2', 'Thank you for keeping\nthe machines clean.', 0.029, 'MAT_InkBlue', COL_GLASS, (-3.4785, card_y, card_z - 0.050), rot=(math.pi/2, 0, math.pi/2), line_spacing=1.12)
    # two strips of old yellowed tape at the top corners of the notice
    make_box('WindowNoticeTapeA', (0.0016, 0.07, 0.045), (GLASS_INNER_FACE_X + 0.0052, card_y - 0.19, card_z + 0.085), mat='MAT_PaperTan', col=COL_GLASS, rot=(math.radians(-12), 0, 0))
    make_box('WindowNoticeTapeB', (0.0016, 0.07, 0.045), (GLASS_INNER_FACE_X + 0.0052, card_y + 0.19, card_z + 0.085), mat='MAT_PaperTan', col=COL_GLASS, rot=(math.radians(9), 0, 0))
    # Water-stain film near the back-left glass foot / lower mullion, subtle rusty trickle
    make_blob_yz('WindowFootTrickle', -3.44, 9.11, 0.38, 0.09, 0.55, 'MAT_RustStreakFilm', COL_GLASS, seed=321, n=12, rough=0.45)
    print('[laundromat] Glass wall built')

build_glass_wall()

# ----------------------------------------------------------------------------
# EXTERIOR — wet sidewalk/road, brick facades with lit windows, two street lamps
# ----------------------------------------------------------------------------
make_simple('MAT_WindowDarkGlass', (0.018, 0.026, 0.034, 1.0), rough=0.08, metallic=0.15, coat=0.55)

STREET_LAMPS = [
    {'name': 'StreetLamp_A', 'pole': (-5.65, 13.6), 'bulb': (-6.25, 13.6, 3.72)},
    {'name': 'StreetLamp_B', 'pole': (-5.65, 17.5), 'bulb': (-6.25, 17.5, 3.72)},
]

def build_exterior():
    # Ground layers: sidewalk beside our window, curb, wet asphalt, opposite sidewalk.
    make_box('Sidewalk_Near', (2.07, 31.0, 0.07), (-4.535, 12.5, 0.025), mat='MAT_SidewalkWet', col=COL_EXT)
    make_box('Curb_Edge', (0.22, 31.0, 0.24), (-5.68, 12.5, 0.026), mat='MAT_CurbStone', col=COL_EXT, bevel=0.012)
    make_box('Road_Wet', (2.76, 31.0, 0.05), (-7.17, 12.5, -0.075), mat='MAT_AsphaltWet', col=COL_EXT)
    make_box('Sidewalk_Far', (0.30, 31.0, 0.12), (-8.70, 12.5, 0.0), mat='MAT_SidewalkWet', col=COL_EXT)
    # Two tired brick buildings across the street. Front face plane is x=-8.85.
    make_box('Facade_BuildingA', (0.15, 18.0, 6.3), (-8.925, 7.0, 3.15), mat='MAT_FacadeBrickA', col=COL_EXT)
    make_box('Facade_BuildingB', (0.15, 14.0, 8.5), (-8.925, 23.0, 4.25), mat='MAT_FacadeBrickB', col=COL_EXT)
    # Parapets / cornice lips for silhouette detail
    make_box('Cornice_A', (0.28, 18.06, 0.22), (-8.72, 7.0, 6.32), mat='MAT_FrameIron', col=COL_EXT, bevel=0.015)
    make_box('Cornice_B', (0.28, 14.06, 0.24), (-8.72, 23.0, 8.52), mat='MAT_FrameIron', col=COL_EXT, bevel=0.015)
    # A vertical downpipe, slightly rusted
    make_tube('Facade_Downpipe_A', [(-8.79, 15.72, 0.05), (-8.79, 15.72, 2.6), (-8.79, 15.72, 6.26)], 0.045, 'MAT_FrameIron', COL_EXT, seg=10)
    make_tube('Facade_Downpipe_B', [(-8.79, 27.1, 0.05), (-8.79, 27.1, 4.3), (-8.79, 27.1, 8.45)], 0.045, 'MAT_FrameIron', COL_EXT, seg=10)

    def add_window(w, yc, zc, width, height, mat, blinds=False):
        # glass/emissive plane slightly in front of the brick
        make_quad_yz(w['glow'], -8.844, yc, zc, width, height, mat, COL_EXT)
        # dark iron frame
        fx = -8.83
        for nm, yy, zz, sx, sy, sz in (
            (w['glow']+'_frame_top', yc, zc + height/2 + 0.035, 0.05, width + 0.14, 0.07),
            (w['glow']+'_frame_bot', yc, zc - height/2 - 0.035, 0.05, width + 0.14, 0.07),
            (w['glow']+'_frame_L', yc - width/2 - 0.035, zc, 0.05, 0.07, height + 0.14),
            (w['glow']+'_frame_R', yc + width/2 + 0.035, zc, 0.05, 0.07, height + 0.14),
            (w['glow']+'_sill', yc, zc - height/2 - 0.08, 0.07, width + 0.20, 0.06),
        ):
            make_box(nm, (sx, sy, sz), (fx, yy, zz), mat='MAT_FrameIron', col=COL_EXT, bevel=0.007)
        if blinds:
            # a couple of tilted, dusty blinds covering the upper part only; glow still leaks below
            for k in range(4):
                zz = zc + height/2 - 0.15 - k*0.14
                make_box(w['glow']+f'_blind_{k}', (0.016, width*0.92, 0.045), (-8.834, yc, zz), mat='MAT_AwningCanvas', col=COL_EXT)
            make_box(w['glow']+'_blind_valance', (0.05, width + 0.10, 0.10), (-8.815, yc, zc + height/2 - 1.05), mat='MAT_FrameIron', col=COL_EXT, bevel=0.008)

    # Building A — only its last storefront & a couple of upper windows enter the opening frame.
    add_window({'glow': 'Win_ShopA_Warm'}, 14.15, 1.55, 2.45, 2.10, 'MAT_WindowWarm', blinds=True)
    add_window({'glow': 'Win_A_Upper1'}, 9.0, 3.85, 1.8, 1.4, 'MAT_WindowWarmDim')
    add_window({'glow': 'Win_A_Upper2'}, 12.3, 4.1, 1.8, 1.4, 'MAT_WindowCoolDim')
    add_window({'glow': 'Win_A_Upper3'}, 15.15, 4.6, 1.5, 1.2, 'MAT_WindowCool')
    # awning over Building A's shopfront
    make_box('Awning_A', (0.55, 2.85, 0.08), (-8.55, 14.15, 2.84), mat='MAT_AwningCanvas', col=COL_EXT, bevel=0.020)
    make_box('Awning_A_Valance', (0.04, 2.85, 0.22), (-8.275, 14.15, 2.72), mat='MAT_AwningCanvas', col=COL_EXT, bevel=0.010)

    # Building B — main facade seen at the left third of the opening frames.
    add_window({'glow': 'Win_ShopB_Amber'}, 19.8, 1.55, 3.35, 2.20, 'MAT_WindowWarm', blinds=True)
    add_window({'glow': 'Win_ShopC_Cool'}, 24.25, 1.60, 2.80, 2.05, 'MAT_WindowCool', blinds=False)
    add_window({'glow': 'Win_DoorB'}, 26.45, 1.35, 1.05, 2.30, 'MAT_WindowDarkGlass', blinds=False)
    add_window({'glow': 'Win_B_Upper1'}, 17.5, 4.15, 1.9, 1.5, 'MAT_WindowCoolDim')
    add_window({'glow': 'Win_B_Upper2'}, 20.6, 4.35, 1.8, 1.4, 'MAT_WindowWarmDim')
    add_window({'glow': 'Win_B_Upper3'}, 23.6, 5.15, 2.0, 1.5, 'MAT_WindowDarkGlass')
    add_window({'glow': 'Win_B_Upper4'}, 26.7, 4.30, 1.7, 1.4, 'MAT_WindowWarmDim')
    add_window({'glow': 'Win_B_Top1'}, 21.6, 6.9, 1.6, 1.2, 'MAT_WindowCoolDim')
    add_window({'glow': 'Win_B_Top2'}, 25.3, 7.0, 1.8, 1.3, 'MAT_WindowDarkGlass')
    # awnings for Building B shops
    make_box('Awning_B_Amber', (0.55, 3.55, 0.08), (-8.55, 19.8, 2.82), mat='MAT_AwningCanvas', col=COL_EXT, bevel=0.020)
    make_box('Awning_B_AmberValance', (0.04, 3.55, 0.22), (-8.275, 19.8, 2.70), mat='MAT_AwningCanvas', col=COL_EXT, bevel=0.010)
    make_box('Awning_B_Cool', (0.55, 3.0, 0.08), (-8.55, 24.25, 2.78), mat='MAT_AwningCanvas', col=COL_EXT, bevel=0.020)
    make_box('Awning_B_CoolValance', (0.04, 3.0, 0.20), (-8.275, 24.25, 2.66), mat='MAT_AwningCanvas', col=COL_EXT, bevel=0.010)
    # a faded old painted sign strip above the amber shop window (paper-like, non-neon)
    make_box('ShopB_SignPlate', (0.05, 2.40, 0.28), (-8.805, 19.8, 3.22), mat='MAT_PaintCharcoal', col=COL_EXT, bevel=0.015)
    make_text('ShopB_SignText', 'CORNER  CAFE', 0.085, 'MAT_PaperCream', COL_EXT, (-8.776, 19.8, 3.22), rot=(math.pi/2, 0, math.pi/2))

    # Street lamps: dark iron poles on the curb, curved arms out over the wet road, frosted blue-white bulbs.
    for lamp in STREET_LAMPS:
        px, py = lamp['pole']; bx, by, bz = lamp['bulb']
        make_tube(lamp['name'] + '_Pole', [(px, py, 0.05), (px, py, 1.9), (px, py, 3.82)], 0.065, 'MAT_StreetPole', COL_EXT, seg=12)
        make_tube(lamp['name'] + '_Arm', [(px, py, 3.82), (px-0.12, py, 3.89), (px-0.36, py, 3.82), (px-0.58, py, 3.74)], 0.035, 'MAT_StreetPole', COL_EXT, seg=10)
        make_box(lamp['name'] + '_Hood', (0.22, 0.40, 0.10), (px-0.48, py, 3.77), mat='MAT_StreetPole', col=COL_EXT, bevel=0.018)
        bulb_prof = [(0.0, -0.12), (0.060, -0.105), (0.100, -0.065), (0.115, 0.0), (0.100, 0.065), (0.060, 0.105), (0.0, 0.12)]
        make_rev_z(lamp['name'] + '_Bulb', bulb_prof, (bx, by, bz), mat='MAT_StreetBulb', col=COL_EXT, seg=24, smooth=True)
        # wet drip line near the pole foot
        make_blob_yz(lamp['name'] + '_WetPatch', -5.49, py, 0.22, 0.12, 0.32, 'MAT_DampStainFilm', COL_EXT, seed=881, n=12, rough=0.35)
    print('[laundromat] Exterior built')

build_exterior()

# @@END_PART3@@
# ----------------------------------------------------------------------------
# QUAD / DECAL HELPERS for walls and floors
# ----------------------------------------------------------------------------
def make_quad_xz(name, xc, y, zc, w, h, mat, col):
    me = quad_xz_mesh(name, xc - w/2, xc + w/2, y, zc - h/2, zc + h/2)
    ob = bpy.data.objects.new(name, me); link(ob, col)
    me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def make_blob_xz(name, y, xc, zc, w, h, mat, col, seed=0, n=14, rough=0.35):
    rng = local_rng(seed); pts = []
    for i in range(n):
        a = 2.0*math.pi*i/n + rng.uniform(-0.12, 0.12)
        rr = 1.0 + rng.uniform(-rough, rough)
        pts.append((xc + (w/2)*rr*math.cos(a), zc + (h/2)*rr*math.sin(a)))
    verts = [(x, y, z) for (x, z) in pts]
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], [tuple(range(len(verts)))]); me.update()
    ob = bpy.data.objects.new(name, me); link(ob, col)
    me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

# ----------------------------------------------------------------------------
# OLD METAL BENCH — four worn slats, iron frame, tubular cage backrest, armrests
# ----------------------------------------------------------------------------
BENCH_YC = 5.575
BENCH_L = 4.45

def build_bench():
    # Worn painted steel seat slats (top surface at z=0.481)
    slat_x = [-2.9525, -2.8195, -2.6865, -2.5535]
    for i, sx in enumerate(slat_x):
        make_box(f'BenchSeatSlat_{i+1}', (0.105, BENCH_L - 0.02, 0.038), (sx, BENCH_YC, 0.462),
                 mat='MAT_BenchPaint', col=COL_BENCH, bevel=0.016, seg=4)
    # Bare oxidized metal patches where thousands of hands and hips wore the paint through
    make_blob_xy('BenchWear_Center', -2.6865, 5.20, 0.4828, 0.17, 1.25, 'MAT_ExposedSeatMetal', COL_BENCH, seed=501, n=20, rough=0.20)
    make_blob_xy('BenchWear_Left', -2.8200, 6.10, 0.4829, 0.12, 0.90, 'MAT_ExposedSeatMetal', COL_BENCH, seed=502, n=16, rough=0.22)
    make_blob_xy('BenchWear_Front', -2.5535, 4.35, 0.4829, 0.10, 0.80, 'MAT_ExposedSeatMetal', COL_BENCH, seed=503, n=14, rough=0.22)
    # chipped primer & rust flecks along the front edges and slat ends
    chip_sites = [(4.37, 0.4828), (5.42, 0.4828), (6.72, 0.4828), (7.48, 0.4828)]
    for k, (yy, zz) in enumerate(chip_sites):
        make_blob_xy(f'BenchChip_{k+1}', -2.5420, yy, zz + 0.0015, 0.060, 0.16, 'MAT_ChipPrimer', COL_BENCH, seed=510+k, n=11, rough=0.45)
        make_blob_xy(f'BenchRust_{k+1}', -2.5450, yy + 0.02, zz + 0.0018, 0.028, 0.07, 'MAT_ChipRust', COL_BENCH, seed=520+k, n=9, rough=0.45)

    # Tubular steel rails under the seat
    make_box('BenchRail_A', (0.040, BENCH_L - 0.08, 0.040), (-2.96, BENCH_YC, 0.405), mat='MAT_FrameIron', col=COL_BENCH, bevel=0.010)
    make_box('BenchRail_B', (0.040, BENCH_L - 0.08, 0.040), (-2.56, BENCH_YC, 0.405), mat='MAT_FrameIron', col=COL_BENCH, bevel=0.010)
    # Six stout legs, feet planted on tiles
    for yy in (3.50, BENCH_YC, 7.68):
        for xx in (-2.95, -2.57):
            make_box(f'BenchLeg_{yy:.2f}_{xx:.2f}', (0.050, 0.050, 0.45), (xx, yy, 0.225),
                     mat='MAT_FrameIron', col=COL_BENCH, bevel=0.010)
    # Under-seat cross braces at both ends
    for yy in (3.43, 7.72):
        make_box(f'BenchCrossBrace_{yy:.2f}', (0.52, 0.040, 0.045), (-2.76, yy, 0.22), mat='MAT_FrameIron', col=COL_BENCH, bevel=0.009)
    # Rust and old scuffs on the front leg faces
    make_blob_yz('BenchLegRust_A', -2.5225, 3.51, 0.14, 0.04, 0.13, 'MAT_ChipRust', COL_BENCH, seed=531, n=9, rough=0.45)
    make_blob_yz('BenchLegRust_B', -2.5225, 7.69, 0.12, 0.04, 0.14, 'MAT_ChipRust', COL_BENCH, seed=532, n=9, rough=0.45)
    make_blob_yz('BenchPaintChip_A', -2.5225, 5.56, 0.29, 0.045, 0.09, 'MAT_ChipPrimer', COL_BENCH, seed=533, n=10, rough=0.42)

    # Backrest: three long tubular rails + arched vertical bars create an old industrial cage
    for j, zz in enumerate((0.63, 0.82, 1.01)):
        xrail = -3.09 - 0.015*(j/2)
        make_tube(f'BenchBackRail_{j+1}', [(xrail, 3.40, zz), (xrail, 7.75, zz)], 0.015, 'MAT_BenchPaint', COL_BENCH, seg=12)
    for k, yy in enumerate((3.48, 4.18, 4.88, 5.58, 6.28, 6.98, 7.68)):
        pts = [(-3.085, yy, 0.465), (-3.105, yy, 0.61), (-3.123, yy, 0.84), (-3.122, yy, 1.03), (-3.095, yy, 1.12), (-3.065, yy, 1.14)]
        make_tube(f'BenchBackBar_{k+1}', pts, 0.0135, 'MAT_BenchPaint', COL_BENCH, seg=10)
        # small rust collars at rail joints
        if k in (1, 3, 5):
            make_torus_z(f'BenchJointRust_{k+1}', 0.018, 0.006, (-3.10, yy, 0.82), 'MAT_ChipRust', COL_BENCH, seg=20, tube_seg=6)
    # Curved tubular armrests at both ends
    for arm_y in (3.44, 7.74):
        pts = [(-2.555, arm_y, 0.48), (-2.550, arm_y, 0.60), (-2.640, arm_y, 0.72), (-2.800, arm_y, 0.72), (-2.970, arm_y, 0.67), (-3.090, arm_y, 0.58)]
        make_tube(f'BenchArmrest_{arm_y:.2f}', pts, 0.0185, 'MAT_BenchPaint', COL_BENCH, seg=12)
        # worn-in patch on top of each armrest, where palms rest
        make_blob_xy(f'BenchArmWear_{arm_y:.2f}', -2.68, arm_y, 0.741, 0.22, 0.075, 'MAT_ExposedSeatMetal', COL_BENCH, seed=550, n=12, rough=0.25)
    # A scuffed end cap / small peeled paint flake on the seat's back right corner
    make_blob_xy('BenchCornerFlake', -2.60, 7.70, 0.4831, 0.12, 0.10, 'MAT_ChipPrimer', COL_BENCH, seed=560, n=11, rough=0.45)
    print('[laundromat] Bench built')

build_bench()

# ----------------------------------------------------------------------------
# BLUE PLASTIC BUCKET & SHALLOW PUDDLE at the left foreground edge of the shot
# ----------------------------------------------------------------------------
BUCKET_POS = Vector((-1.42, 3.52, 0.0))
PUDDLE_CENTER = (-0.82, 3.08)

def build_bucket():
    x, y, _ = BUCKET_POS
    # Hollow, tapered polypropylene bucket with a rolled rim (continuous revolved shell).
    profile = [
        (0.001, 0.007), (0.128, 0.007), (0.142, 0.025), (0.153, 0.085), (0.164, 0.215),
        (0.175, 0.300), (0.183, 0.326), (0.180, 0.340), (0.172, 0.348), (0.161, 0.346),
        (0.158, 0.338), (0.153, 0.300), (0.143, 0.200), (0.135, 0.080), (0.126, 0.044), (0.001, 0.040),
    ]
    make_rev_z('Bucket_BlueBody', profile, (x, y, 0.0), mat='MAT_BucketBlue', col=COL_BENCH, seg=48, smooth=True)
    # Moulded reinforcing ribs and a rolled rim ring catch highlights
    make_torus_z('Bucket_Rib_Upper', 0.1710, 0.0033, (x, y, 0.268), 'MAT_BucketBlue', COL_BENCH, seg=48, tube_seg=8)
    make_torus_z('Bucket_Rib_Lower', 0.1595, 0.0033, (x, y, 0.115), 'MAT_BucketBlue', COL_BENCH, seg=48, tube_seg=8)
    make_torus_z('Bucket_RimRing', 0.1745, 0.0045, (x, y, 0.343), 'MAT_BucketBlue', COL_BENCH, seg=48, tube_seg=8)
    # Scuffed, slightly whitened rim marks and small pale polymer scrapes
    make_blob_xy('BucketScuff_A', x + 0.055, y - 0.110, 0.3502, 0.050, 0.060, 'MAT_ScuffPale', COL_BENCH, seed=801, n=10, rough=0.45)
    make_blob_xy('BucketScuff_B', x - 0.085, y + 0.045, 0.3501, 0.045, 0.05, 'MAT_ScuffPale', COL_BENCH, seed=802, n=10, rough=0.45)
    # Plastic bail handle hanging over the front of the bucket, pivoting on moulded ears
    pts = [
        (x + 0.163, y + 0.018, 0.333), (x + 0.205, y - 0.030, 0.305),
        (x + 0.190, y - 0.135, 0.250), (x + 0.075, y - 0.218, 0.198),
        (x - 0.080, y - 0.205, 0.205), (x - 0.185, y - 0.095, 0.264),
        (x - 0.165, y + 0.018, 0.334),
    ]
    make_tube('Bucket_HandleBail', pts, 0.0085, 'MAT_BucketBlue', COL_BENCH, seg=10)
    make_box('Bucket_Ear_A', (0.035, 0.036, 0.060), (x + 0.161, y + 0.018, 0.332), mat='MAT_BucketBlue', col=COL_BENCH, bevel=0.012, seg=3)
    make_box('Bucket_Ear_B', (0.035, 0.036, 0.060), (x - 0.161, y + 0.018, 0.332), mat='MAT_BucketBlue', col=COL_BENCH, bevel=0.012, seg=3)
    print('[laundromat] Bucket built')

build_bucket()

def build_puddle():
    cx, cy = PUDDLE_CENTER
    a, b = 0.66, 0.42
    rot = math.radians(-7.0)
    vt = []
    n = 64
    for i in range(n):
        th = 2.0*math.pi*i/n
        rr = 1.0 + 0.10*math.sin(3*th + 0.7) + 0.055*math.sin(5*th + 2.1) + 0.03*math.cos(8*th + 0.2)
        ex = a*rr*math.cos(th); ey = b*rr*math.sin(th)
        xr = cx + ex*math.cos(rot) - ey*math.sin(rot)
        yr = cy + ex*math.sin(rot) + ey*math.cos(rot)
        vt.append((xr, yr, 0.006))
    # fan triangulation from a centre vertex so reflections and bump vary across the water surface
    idx_c = n
    verts = vt + [(cx, cy, 0.006)]
    faces = [(i, (i+1) % n, idx_c) for i in range(n)]
    me = bpy.data.meshes.new('Puddle_Shallow_mesh'); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new('Puddle_Shallow', me); link(ob, COL_ARCH); me.materials.append(MATS['MAT_PuddleWater'])
    # damp overlay ring just around the puddle edge — most surrounding tiles stay rough
    make_blob_xy('PuddleDampHalo', cx + 0.03, cy - 0.02, 0.0018, 1.50, 0.98, 'MAT_DampStainFilm', COL_ARCH, seed=911, n=22, rough=0.12)
    print('[laundromat] Puddle built')

build_puddle()

# ----------------------------------------------------------------------------
# FOLDING TABLE at the rear, folded laundry stacks, paper notices, wall-foot water marks
# ----------------------------------------------------------------------------
TABLE_CENTER = Vector((-1.10, 9.80, 0.0))
TABLE_TOP_Z = 0.9625

def build_table_and_wall_details():
    tx, ty, _ = TABLE_CENTER
    # Worn laminate folding table top, steel legs and apron rails
    make_box('FoldingTable_Top', (2.15, 0.82, 0.045), (tx, ty, 0.940), mat='MAT_TableLaminate', col=COL_TABLE, bevel=0.028, seg=4)
    for xx in (tx - 0.96, tx + 0.96):
        for yy in (ty - 0.38, ty + 0.38):
            make_box(f'FoldingTable_Leg_{xx:.2f}_{yy:.2f}', (0.050, 0.050, 0.92), (xx, yy, 0.46), mat='MAT_TableLegs', col=COL_TABLE, bevel=0.010)
    make_box('FoldingTable_ApronFront', (2.08, 0.038, 0.075), (tx, ty - 0.38, 0.89), mat='MAT_FrameIron', col=COL_TABLE, bevel=0.010)
    make_box('FoldingTable_ApronBack', (2.08, 0.038, 0.075), (tx, ty + 0.38, 0.89), mat='MAT_FrameIron', col=COL_TABLE, bevel=0.010)
    make_box('FoldingTable_Brace', (2.05, 0.040, 0.040), (tx, ty, 0.32), mat='MAT_FrameIron', col=COL_TABLE, bevel=0.008)
    # Worn laminate edge chips / scuffs
    make_blob_xy('TableTopChip_A', tx - 0.99, ty - 0.41, 0.9642, 0.09, 0.07, 'MAT_ChipPrimer', COL_TABLE, seed=611, n=11, rough=0.45)
    make_blob_xy('TableTopChip_B', tx - 0.98, ty - 0.36, 0.9643, 0.05, 0.10, 'MAT_ChipRust', COL_TABLE, seed=612, n=10, rough=0.45)
    make_blob_xy('TableTopScuff_C', tx + 0.67, ty + 0.21, 0.9642, 0.12, 0.07, 'MAT_ScuffPale', COL_TABLE, seed=613, n=12, rough=0.35)
    # Two neat stacks of folded laundry (left by the last customer; nobody is in the room)
    stack_a_x, stack_a_y = tx - 0.42, ty
    mats = ['MAT_ClothCream', 'MAT_ClothCoral', 'MAT_ClothCream', 'MAT_ClothSage']
    for k in range(4):
        zz = TABLE_TOP_Z + 0.0285 + k*0.058
        xx = stack_a_x + (-0.006 if k % 2 == 0 else 0.008)
        yy = stack_a_y + (0.004 if k % 2 else -0.006)
        make_box(f'FoldedStackA_{k+1}', (0.30 + 0.004*((k*7)%3), 0.35 - 0.007*(k%2), 0.056),
                 (xx, yy, zz), mat=mats[k], col=COL_TABLE, bevel=0.027, seg=4, rot=(0, 0, (-0.035 if k%2 else 0.025)))
    stack_b_x, stack_b_y = tx + 0.52, ty + 0.03
    mats_b = ['MAT_TowelBlue', 'MAT_ClothCream', 'MAT_ClothCoral']
    for k in range(3):
        zz = TABLE_TOP_Z + 0.026 + k*0.052
        make_box(f'FoldedStackB_{k+1}', (0.24 + 0.008*(k%2), 0.29 - 0.005*k, 0.050),
                 (stack_b_x + (0.006 if k%2 else -0.006), stack_b_y + (0.005 if k==1 else 0.0), zz),
                 mat=mats_b[k], col=COL_TABLE, bevel=0.026, seg=4, rot=(0, 0, (0.045 if k%2 else -0.03)))
    # A single folded tea towel on the left corner of the table, slightly rotated
    make_box('FoldedSingleTowel', (0.20, 0.26, 0.052), (tx - 0.91, ty + 0.26, TABLE_TOP_Z + 0.027), mat='MAT_TowelBlue', col=COL_TABLE, bevel=0.025, seg=4, rot=(0, 0, -0.12))

    # Paper notices taped to the back plaster wall. Printed ink sits just in front of the paper card.
    wall_sign_y = 10.344; text_y = 10.3418
    # Folding-table notice above the table
    make_box('WallSign_Fold', (0.76, 0.0018, 0.28), (tx, wall_sign_y, 1.80), mat='MAT_PaperYellow', col=COL_TABLE)
    make_text('WallSign_Fold_Title', 'FOLDING TABLE', 0.078, 'MAT_InkBlack', COL_TABLE, (tx, text_y, 1.873), rot=(math.pi/2, 0, 0.0))
    make_text('WallSign_Fold_Line2', 'Please keep this space clear.', 0.043, 'MAT_InkBlack', COL_TABLE, (tx, text_y - 0.0002, 1.780), rot=(math.pi/2, 0, 0.0))
    make_text('WallSign_Fold_Line3', 'Thank you.', 0.030, 'MAT_InkBlue', COL_TABLE, (tx, text_y - 0.0004, 1.695), rot=(math.pi/2, 0, 0.0))
    for k, dx in enumerate((-0.35, 0.35)):
        make_box(f'WallSign_Fold_Tape_{k+1}', (0.070, 0.0016, 0.042), (tx + dx, 10.3425, 1.919), mat='MAT_PaperTan', col=COL_TABLE, rot=(0, math.radians(-9 if k==0 else 8), 0))

    # Price list card on the back wall, near the row of dryers — paper, not glowing signage
    px = 0.86
    make_box('WallPriceCard', (0.60, 0.0018, 0.39), (px, wall_sign_y, 1.87), mat='MAT_PaperCream', col=COL_TABLE)
    make_text('WallPrice_Title', 'SELF-SERVICE', 0.064, 'MAT_InkBlack', COL_TABLE, (px, text_y, 1.985), rot=(math.pi/2, 0, 0.0))
    make_text('WallPrice_Row1', 'WASH  $6.00', 0.050, 'MAT_InkBlack', COL_TABLE, (px, text_y - 0.0002, 1.885), rot=(math.pi/2, 0, 0.0))
    make_text('WallPrice_Row2', 'DRY   $5.00  /  30 MIN', 0.050, 'MAT_InkBlack', COL_TABLE, (px, text_y - 0.0004, 1.800), rot=(math.pi/2, 0, 0.0))
    make_text('WallPrice_Row3', 'Last wash starts 10:30 PM', 0.030, 'MAT_InkBlue', COL_TABLE, (px, text_y - 0.0006, 1.705), rot=(math.pi/2, 0, 0.0))
    for k, dx in enumerate((-0.28, 0.28)):
        make_box(f'WallPriceCard_Tape_{k+1}', (0.065, 0.0016, 0.040), (px + dx, 10.3425, 2.035), mat='MAT_PaperTan', col=COL_TABLE, rot=(0, math.radians(8 if k==0 else -10), 0))

    # Old water stains creeping up the foot of the back wall and the corner behind the machine row.
    stain_sites = [(0.55, 0.42, 0.20, 0.62, 921), (1.43, 0.36, 0.17, 0.72, 922), (-2.72, 0.44, 0.26, 0.75, 923), (0.10, 0.23, 0.15, 0.32, 924)]
    for k, (sx, sz, sw, sh, seed) in enumerate(stain_sites):
        make_blob_xz(f'BackWall_Stain_{k+1}', Y_BACK - 0.005, sx, sz, sw, sh, 'MAT_DampStainFilm', COL_ARCH, seed=seed, n=16, rough=0.38)
    # a couple of subtle damp streaks on the right plaster wall in the gap between stacks
    make_blob_yz('RightWall_Stain_A', X_R - 0.006, 8.82, 0.40, 0.22, 0.72, 'MAT_DampStainFilm', COL_ARCH, seed=931, n=16, rough=0.38)
    make_blob_yz('RightWall_Stain_B', X_R - 0.006, 6.68, 0.32, 0.18, 0.55, 'MAT_DampStainFilm', COL_ARCH, seed=932, n=14, rough=0.38)
    # thin rusty streaks running down from an old roof leak near the table
    make_blob_xz('BackWall_RustTrickle', Y_BACK - 0.004, -2.94, 1.20, 0.06, 0.90, 'MAT_RustStreakFilm', COL_ARCH, seed=933, n=12, rough=0.32)
    print('[laundromat] Table, paper signs and wall stains built')

build_table_and_wall_details()

# ----------------------------------------------------------------------------
# CEILING CONDUITS and old twin-tube fluorescent battens
# ----------------------------------------------------------------------------
FIXTURE_SPECS = [
    {'id': 'F_L1', 'xc': -2.55, 'yf': 1.45},
    {'id': 'F_L2', 'xc': -2.55, 'yf': 4.10},
    {'id': 'F_L3', 'xc': -2.55, 'yf': 5.80},   # reflection lands in the foreground puddle
    {'id': 'F_L4', 'xc': -2.55, 'yf': 9.55},
    {'id': 'F_R1', 'xc': 0.85, 'yf': 1.75},
    {'id': 'F_R2', 'xc': 0.85, 'yf': 4.75},
    {'id': 'F_R3', 'xc': 0.85, 'yf': 8.55},    # one tube in this fixture flickers
]
FLICKER_FIXTURE_ID = 'F_R3'
FLICKER_TUBE_INDEX = 0
FIXTURE_INFO = []
TUBE_Z = 2.82
HOUSING_Z = 2.94

def build_fixtures():
    # two old galvanised conduits on the ceiling, plus a junction box and clips
    make_tube('Ceiling_Conduit_A', [(0.42, -1.25, 3.005), (0.42, 4.5, 3.005), (0.42, 10.3, 3.005)], 0.023, 'MAT_FrameIron', COL_ARCH, seg=10)
    make_tube('Ceiling_Conduit_B', [(1.80, -1.25, 3.006), (1.80, 4.5, 3.006), (1.80, 10.3, 3.006)], 0.020, 'MAT_FrameIron', COL_ARCH, seg=10)
    make_box('JunctionBox', (0.20, 0.24, 0.09), (0.42, 3.22, 2.99), mat='MAT_FrameIron', col=COL_ARCH, bevel=0.016)
    for yy in (1.4, 4.5, 7.6, 9.9):
        make_box(f'ConduitClip_{yy:.1f}', (0.10, 0.08, 0.055), (0.42, yy, 3.012), mat='MAT_FrameIron', col=COL_ARCH, bevel=0.008)
        make_box(f'ConduitClipB_{yy:.1f}', (0.09, 0.07, 0.05), (1.80, yy, 3.014), mat='MAT_FrameIron', col=COL_ARCH, bevel=0.008)

    for spec in FIXTURE_SPECS:
        fid, xc, yf = spec['id'], spec['xc'], spec['yf']
        # cream enamel twin-tube batten housing
        make_box(f'Fixture_{fid}_Housing', (0.46, 1.52, 0.075), (xc, yf, HOUSING_Z),
                 mat='MAT_FixtureEnamel', col=COL_FIX, bevel=0.020, seg=4)
        # thin dark lip under the housing
        make_box(f'Fixture_{fid}_Lip', (0.50, 1.56, 0.018), (xc, yf, 2.97), mat='MAT_FrameIron', col=COL_FIX, bevel=0.006)
        for yy in (yf - 0.60, yf + 0.60):
            make_tube(f'Fixture_{fid}_Rod_{yy:.2f}', [(xc, yy, 3.09), (xc, yy, 2.982)], 0.0085, 'MAT_FrameIron', COL_FIX, seg=8)
        # two parallel fluorescent tubes along the aisle direction
        for idx, xoff in enumerate((-0.115, 0.115)):
            tube_x = xc + xoff
            is_flicker = (fid == FLICKER_FIXTURE_ID and idx == FLICKER_TUBE_INDEX)
            tmat = 'MAT_TubeFlicker' if is_flicker else 'MAT_TubeWarm'
            side_letter = 'A' if idx == 0 else 'B'
            tname = f'Tube_{fid}_{side_letter}'
            make_tube(tname, [(tube_x, yf - 0.68, TUBE_Z), (tube_x, yf + 0.68, TUBE_Z)], 0.0165, tmat, COL_FIX, seg=16)
            # dirty ceramic end sockets at each tube end
            for yy, side in ((yf - 0.70, 'L'), (yf + 0.70, 'R')):
                make_box(f'Socket_{fid}_{idx}_{side}', (0.070, 0.060, 0.085), (tube_x, yy, TUBE_Z + 0.002),
                         mat='MAT_FixtureEnamel', col=COL_FIX, bevel=0.014)
            # one small dark end clip so the tubes do not read as floating rods
            make_torus_z(f'TubeClip_{fid}_{idx}', 0.022, 0.006, (tube_x, yf - 0.55, TUBE_Z), 'MAT_FrameIron', COL_FIX, seg=12, tube_seg=6)
            FIXTURE_INFO.append({
                'fixture': fid, 'index': idx, 'name': tname, 'mat': tmat, 'flicker': is_flicker,
                'tube_x': tube_x, 'tube_y': yf, 'tube_z': TUBE_Z, 'energy_base': 25.0,
            })
    print('[laundromat] Ceiling conduits and', len(FIXTURE_INFO), 'fluorescent tubes built')

build_fixtures()

# @@END_PART4@@
# ----------------------------------------------------------------------------
# DOOR LENS / PUCK HELPERS and layered depth constants for machine fronts
# ----------------------------------------------------------------------------
DOOR_RING_RIN = 0.250
DOOR_RING_ROUT = 0.365
DOOR_GLASS_R = 0.265
APERTURE_HALF = 0.250
HERO_DOOR_Z = 1.74
FASCIA_X = FRONT_X - 0.006          # fascia slab centre; front surface at FRONT_X - 0.012
FASCIA_FRONT = FASCIA_X - 0.006
PAPER_CENTER_X = FRONT_X - 0.0175   # apples to machine-front stickers; front surface = FRONT_X - 0.0184
PAPER_FRONT_X = PAPER_CENTER_X - 0.0009
INK_X = FRONT_X - 0.0194

def make_dome(name, R, bulge, thickness, loc, mat, col, seg=64, rings=12, parent=None, sharp_angle=38.0):
    me = dome_mesh(name + '_mesh', R=R, bulge=bulge, thickness=thickness, seg=seg, rings=rings, sharp_angle=sharp_angle)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if parent is not None: ob.parent = parent
    link(ob, col); me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def make_puck(name, radius, thickness, loc, mat, col, seg=24, parent=None):
    t = thickness
    prof = [
        (0.001, -t/2), (radius*0.84, -t/2), (radius, -t*0.25),
        (radius, t*0.32), (radius*0.92, t/2), (0.001, t/2),
    ]
    me = revolve_x_mesh(name + '_mesh', prof, seg=seg, smooth=True, sharp_angle=30)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if parent is not None: ob.parent = parent
    link(ob, col); me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def add_fingerprint_cluster(name, y0, zc, xplane, col, seed=0, strength=1.0):
    """Oily prints clustered around the door latch lever, on the protruding bezel face."""
    sites = [
        (y0 + 0.312, zc + 0.118, 0.050, 0.070, 0.10),
        (y0 + 0.268, zc + 0.185, 0.040, 0.056, -0.22),
        (y0 + 0.282, zc + 0.065, 0.042, 0.060, 0.05),
        (y0 + 0.268, zc + 0.165, 0.036, 0.050, -0.15),
        (y0 + 0.300, zc + 0.118, 0.095, 0.072, 0.03),
    ]
    for k, (yy, zz, w, h, ang) in enumerate(sites):
        # rotated irregular greasy oval around (yy,zz)
        rng = local_rng(seed*17 + k*131)
        n = 11
        pts = []
        ca, sa = math.cos(ang), math.sin(ang)
        for i in range(n):
            a = 2.0*math.pi*i/n + rng.uniform(-0.08, 0.08)
            rr = 1.0 + rng.uniform(-0.16, 0.16)
            ex = (w/2)*rr*math.cos(a); ez = (h/2)*rr*math.sin(a)
            pts.append((yy + ex*ca - ez*sa, zz + ex*sa + ez*ca))
        me = blob_yz_mesh(name + f'_Fingerprint_{k+1}', xplane, pts)
        ob = bpy.data.objects.new(name + f'_Fingerprint_{k+1}', me); link(ob, col)
        me.materials.append(MATS['MAT_FingerGrease'])
        # For the first three prints, add faint concentric ridge arcs so they read as whorled fingerprints.
        if k <= 2:
            rng2 = local_rng(seed*53 + k*197)
            tee = 0.0014
            for r_scale in (0.34, 0.50, 0.66, 0.82):
                a0 = rng2.uniform(-1.4, 0.2)
                span = rng2.uniform(2.3, 4.2)
                npts = 13
                outer = []; inner = []
                for jp in range(npts):
                    aa = a0 + span * jp / (npts - 1)
                    ex = (w/2) * r_scale * math.cos(aa)
                    ez = (h/2) * r_scale * math.sin(aa)
                    for arr, extra in ((outer, tee), (inner, -tee)):
                        px = ex + extra * math.cos(aa); pz = ez + extra * math.sin(aa)
                        arr.append((yy + px*ca - pz*sa, zz + px*sa + pz*ca))
                pts2 = outer + list(reversed(inner))
                me2 = blob_yz_mesh(name + f'_Ridge_{k+1}_{r_scale:.2f}', xplane - 0.0004, pts2)
                ob2 = bpy.data.objects.new(name + f'_Ridge_{k+1}_{r_scale:.2f}', me2); link(ob2, col)
                me2.materials.append(MATS['MAT_FingerGrease'])
    return

def add_door_assembly(name, y0, zc, col, active=False, seed=0):
    ring_x = FRONT_X - 0.028
    make_annulus(name + '_DoorBezel', DOOR_RING_RIN, DOOR_RING_ROUT, 0.038, (ring_x, y0, zc),
                 'MAT_BrushedSteel', col, seg=72)
    make_torus_x(name + '_DoorGasket', 0.292, 0.009, (FRONT_X - 0.020, y0, zc),
                 'MAT_RubberGasket', col, seg=64, tube_seg=10)
    make_dome(name + '_DoorGlass', DOOR_GLASS_R, 0.040, 0.012, (FRONT_X + 0.014, y0, zc),
              'MAT_DoorGlassClearHero' if active else 'MAT_DoorGlassSmoked', col)
    # latch base plate and a worn chrome lever protruding toward the aisle
    make_box(name + '_LatchBase', (0.014, 0.125, 0.045), (FRONT_X - 0.032, y0 + 0.335, zc + 0.10),
             mat='MAT_BrushedSteel', col=col, bevel=0.008)
    make_tube(name + '_DoorLever', [
        (FRONT_X - 0.024, y0 + 0.335, zc + 0.125),
        (FRONT_X - 0.064, y0 + 0.335, zc + 0.125),
        (FRONT_X - 0.088, y0 + 0.330, zc + 0.095),
        (FRONT_X - 0.076, y0 + 0.326, zc + 0.070),
    ], 0.0105, 'MAT_AgedChrome', col, seg=12)
    # hinge tab at the other side of the bezel
    make_box(name + '_DoorHinge', (0.020, 0.060, 0.11), (FRONT_X - 0.030, y0 - 0.335, zc - 0.02),
             mat='MAT_FrameIron', col=col, bevel=0.007)
    # greasy fingerprints around the latch (and a small paint/rust flake on the bezel rim)
    add_fingerprint_cluster(name, y0, zc, FRONT_X - 0.0294, col, seed=seed + 400)
    make_blob_yz(name + '_BezelChipPrimer', FRONT_X - 0.0300, y0 - 0.285, zc - 0.22, 0.038, 0.034,
                 'MAT_ChipPrimer', col, seed=seed + 71, n=9, rough=0.45)
    make_blob_yz(name + '_BezelChipRust', FRONT_X - 0.0305, y0 - 0.287, zc - 0.224, 0.020, 0.018,
                 'MAT_ChipRust', col, seed=seed + 72, n=8, rough=0.45)

def add_front_paint_chips(name, y0, zc, z0, ztop, cw, col, seed=0):
    """Flaked primer and exposed rust at the cabinet front corners, where people brush past them."""
    xbase = FRONT_X - 0.0042
    sites = [
        (y0 - cw/2 + 0.036, ztop - 0.050, 0.075, 0.050),
        (y0 + cw/2 - 0.030, ztop - 0.035, 0.065, 0.046),
        (y0 - cw/2 + 0.040, z0 + 0.070, 0.070, 0.055),
        (y0 + cw/2 - 0.028, z0 + 0.105, 0.055, 0.060),
        (y0 + cw/2 - 0.062, zc - 0.275, 0.048, 0.055),
    ]
    for k, (yy, zz, ww, hh) in enumerate(sites):
        make_blob_yz(name + f'_PaintChip_{k+1}', xbase, yy, zz, ww, hh, 'MAT_ChipPrimer', col,
                     seed=seed*23 + k*37 + 5, n=12, rough=0.44)
        # exposed darker steel/rust inside the larger flake, slightly closer to the viewer
        make_blob_yz(name + f'_PaintChipCore_{k+1}', xbase - 0.0009, yy + ww*0.22, zz - hh*0.10,
                     ww*0.42, hh*0.35, 'MAT_ChipRust', col, seed=seed*23 + k*37 + 77, n=8, rough=0.42)
    # a little scuff/rub mark along the lower front corner
    make_blob_yz(name + '_CabinetScuff', xbase - 0.0004, y0 + cw/2 - 0.085, z0 + 0.19, 0.035, 0.18,
                 'MAT_ScuffPale', col, seed=seed + 505, n=10, rough=0.35)

def add_machine_fascia(name, y0, zc, ztop, cw, z0, paper_mat, main_line, sub_line,
                       ink_main='MAT_InkBlack', ink_sub='MAT_InkBlack', button_mats=None,
                       active=False, col=None, seed=0, tape=True):
    """Control fascia plate, matte paper sticker with flat printed ink, physical buttons, coin slot, LED."""
    wp = cw - 0.12
    band_h = ztop - (zc + APERTURE_HALF)
    band_mid = zc + APERTURE_HALF + band_h * 0.5
    ph = min(0.24, max(0.13, band_h - 0.045))
    make_box(name + '_FasciaPlate', (0.012, wp, ph), (FASCIA_X, y0, band_mid),
             mat='MAT_FasciaGraphite', col=col, bevel=0.008, seg=3)
    # paper price/instruction sticker; ink is a separate flat FONT geometry a hair in front of paper
    label_w = 0.36
    label_h = min(0.14, max(0.105, ph - 0.055))
    label_cx = y0 - wp/2 + 0.022 + label_w/2
    # On lower dryers the bezel rises close to the top band; nudge the sticker higher there.
    sticker_z = band_mid + (0.030 if (band_h <= 0.26 and z0 < 1.0) else 0.006)
    make_box(name + '_StickerPaper', (0.0018, label_w, label_h), (PAPER_CENTER_X, label_cx, sticker_z),
             mat=paper_mat, col=col)
    if label_h >= 0.13:
        head_sz, sub_sz, head_dz, sub_dz = 0.057, 0.030, 0.034, -0.042
    elif label_h >= 0.11:
        head_sz, sub_sz, head_dz, sub_dz = 0.050, 0.028, 0.030, -0.036
    else:
        head_sz, sub_sz, head_dz, sub_dz = 0.043, 0.025, 0.024, -0.031
    make_text(name + '_StickerHeadline', main_line, head_sz, ink_main, col,
              (INK_X, label_cx, sticker_z + head_dz), rot=(math.pi/2, 0, -math.pi/2))
    make_text(name + '_StickerSubline', sub_line, sub_sz, ink_sub, col,
              (INK_X, label_cx, sticker_z + sub_dz), rot=(math.pi/2, 0, -math.pi/2))
    # two little yellowed tape scraps at the sticker's upper corners
    if tape:
        for k, dx in enumerate((-label_w/2 + 0.010, label_w/2 - 0.010)):
            tx = FRONT_X - 0.0208
            ang = math.radians(-11 if k == 0 else 9)
            make_box(name + f'_StickerTape_{k+1}', (0.0015, 0.050, 0.036),
                     (tx, label_cx + dx, sticker_z + label_h/2 - 0.006),
                     mat='MAT_PaperTan', col=col, rot=(ang, 0, 0))
    # controls on the right half of the fascia
    yb = y0 + wp/2 - 0.12
    if button_mats is None: button_mats = ('MAT_ButtonCream', 'MAT_ButtonOchre', 'MAT_ButtonGreen')
    for j, yoff in enumerate((-0.06, 0.00, 0.06)):
        make_puck(name + f'_PushButton_{j+1}', 0.0195, 0.011, (FRONT_X - 0.017, yb + yoff, band_mid + 0.045),
                  button_mats[j % len(button_mats)], col, seg=24)
    # coin slot: brushed plate with a dark inset opening
    make_box(name + '_CoinSlotPlate', (0.012, 0.135, 0.048), (FRONT_X - 0.016, yb - 0.02, band_mid - 0.045),
             mat='MAT_BrushedSteel', col=col, bevel=0.006)
    make_box(name + '_CoinSlotOpening', (0.0024, 0.082, 0.013), (FRONT_X - 0.0235, yb - 0.02, band_mid - 0.045),
             mat='MAT_LEDOff', col=col)
    # status lamp: only the lit dryer has an amber LED; every other machine is dark/off
    make_puck(name + '_StatusLED', 0.0115, 0.008, (FRONT_X - 0.022, yb + 0.095, band_mid + 0.006),
              'MAT_LEDAmber' if active else 'MAT_LEDOff', col, seg=24)
    # tiny printed status slip under the LED for the active machine only (paper, no glow)
    if active:
        sx_y = yb + 0.055; sy = 0.18
        make_box(name + '_ActiveSlip', (0.0016, sy, 0.036), (FRONT_X - 0.0203, sx_y, band_mid - 0.098),
                 mat='MAT_PaperCream', col=col)
        make_text(name + '_ActiveSlipText', 'IN USE - 32 MIN LEFT', 0.0185, 'MAT_InkRed', col,
                  (FRONT_X - 0.0220, sx_y, band_mid - 0.098), rot=(math.pi/2, 0, -math.pi/2))

def build_sealed_machine(name, y0, z0, ztop, zc, cw, paint_mat, paper_mat, main_line, sub_line,
                         ink_main='MAT_InkBlack', ink_sub='MAT_InkBlack', button_mats=None,
                         col=COL_MACH, add_plinth=True, seed=100, kind='washer'):
    cx = 0.5 * (FRONT_X + BACK_X)
    h = ztop - z0
    make_box(name + '_Cabinet', (BACK_X - FRONT_X, cw, h), (cx, y0, z0 + h/2),
             mat=paint_mat, col=col, bevel=0.024, seg=4)
    if add_plinth:
        make_box(name + '_Plinth', (0.95, cw - 0.13, z0), (2.54, y0, z0/2),
                 mat='MAT_PaintCharcoal', col=col, bevel=0.012)
        # two tiny foot-scuff marks on the plinth front
        make_blob_yz(name + '_PlinthScuff', 2.045, y0 + 0.15, z0*0.55, 0.04, 0.045,
                     'MAT_ScuffPale', col, seed=seed + 88, n=9, rough=0.4)
    # dark shadow gap strip just under the fascia (keeps door ring and fascia visually separate)
    add_door_assembly(name, y0, zc, col, active=False, seed=seed)
    add_machine_fascia(name, y0, zc, ztop, cw, z0, paper_mat, main_line, sub_line,
                       ink_main=ink_main, ink_sub=ink_sub, button_mats=None, active=False, col=col, seed=seed)
    add_front_paint_chips(name, y0, zc, z0, ztop, cw, col, seed=seed)
    # a slim recessed vent grille on the lower front of dryers, plus a small service sticker on washers
    if kind == 'washer':
        make_box(name + '_LowerVentPlate', (0.006, cw - 0.36, 0.11), (FRONT_X - 0.0025, y0, z0 + 0.20),
                 mat='MAT_FasciaGraphite', col=col, bevel=0.008)
        make_text(name + '_ServiceSticker', 'SERVICE  555-0142', 0.030, 'MAT_InkBlue', col,
                  (FRONT_X - 0.0065, y0, z0 + 0.20), rot=(math.pi/2, 0, -math.pi/2))
    else:
        make_box(name + '_LintGrille', (0.008, 0.38, 0.07), (FRONT_X - 0.0035, y0 - 0.08, z0 + 0.15),
                 mat='MAT_FasciaGraphite', col=col, bevel=0.006)
        for j in range(4):
            make_box(name + f'_LintSlot_{j+1}', (0.003, 0.24, 0.012),
                     (FRONT_X - 0.0085, y0 - 0.08, z0 + 0.122 + j*0.016), mat='MAT_LEDOff', col=col)
    return

# ----------------------------------------------------------------------------
# SIX front-load washers — all static, dark enamel cabinets, prices on paper
# ----------------------------------------------------------------------------
WASHER_SPECS = [
    {'id': 'W1', 'y': 1.22, 'paint': 'MAT_PaintCharcoal', 'paper': 'MAT_PaperCream',
     'main': 'WASH  $6.00', 'sub': '30 MIN / COLD', 'ink_sub': 'MAT_InkBlack',
     'buttons': ('MAT_ButtonCream', 'MAT_ButtonOchre', 'MAT_ButtonGreen'), 'seed': 11},
    {'id': 'W2', 'y': 2.14, 'paint': 'MAT_PaintNavy', 'paper': 'MAT_PaperYellow',
     'main': 'WASH  $6.00', 'sub': '30 MIN / DELICATE', 'ink_sub': 'MAT_InkBlack',
     'buttons': ('MAT_ButtonGreen', 'MAT_ButtonCream', 'MAT_ButtonRed'), 'seed': 12},
    {'id': 'W3', 'y': 3.06, 'paint': 'MAT_PaintSlate', 'paper': 'MAT_PaperGrey',
     'main': 'OUT OF ORDER', 'sub': 'SEE ATTENDANT', 'ink_main': 'MAT_InkRed',
     'ink_sub': 'MAT_InkBlue',
     'buttons': ('MAT_ButtonOff', 'MAT_ButtonOff', 'MAT_ButtonOff'), 'seed': 13},
    {'id': 'W4', 'y': 3.98, 'paint': 'MAT_PaintCharcoal', 'paper': 'MAT_PaperCream',
     'main': 'WASH  $6.00', 'sub': '30 MIN / WARM', 'ink_sub': 'MAT_InkBlack',
     'buttons': ('MAT_ButtonOchre', 'MAT_ButtonGreen', 'MAT_ButtonCream'), 'seed': 14},
    {'id': 'W5', 'y': 4.90, 'paint': 'MAT_PaintMoss', 'paper': 'MAT_PaperTan',
     'main': 'WASH  $6.50', 'sub': 'ONE EXTRA RINSE', 'ink_sub': 'MAT_InkBlack',
     'buttons': ('MAT_ButtonCream', 'MAT_ButtonRed', 'MAT_ButtonGreen'), 'seed': 15},
    {'id': 'W6', 'y': 5.82, 'paint': 'MAT_PaintNavy', 'paper': 'MAT_PaperYellow',
     'main': 'WASH  $6.00', 'sub': 'PLEASE DO NOT OVERLOAD', 'ink_sub': 'MAT_InkBlack',
     'buttons': ('MAT_ButtonGreen', 'MAT_ButtonOchre', 'MAT_ButtonCream'), 'seed': 16},
]

def build_washers():
    for s in WASHER_SPECS:
        build_sealed_machine(
            'Washer_' + s['id'], s['y'], 0.10, 1.28, 0.70, 0.88,
            s['paint'], s['paper'], s['main'], s['sub'],
            ink_main=s.get('ink_main', 'MAT_InkBlack'), ink_sub=s.get('ink_sub', 'MAT_InkBlack'),
            button_mats=s['buttons'], col=COL_MACH, add_plinth=True, seed=s['seed'], kind='washer',
        )
    print('[laundromat] Six washers built')

build_washers()

# ----------------------------------------------------------------------------
# THREE stacked-dryer columns (lower units here; upper units B/C sealed, upper A is the hero)
# ----------------------------------------------------------------------------
STACK_COLS = [
    {'id': 'A', 'y': 7.20, 'lower_paint': 'MAT_PaintCharcoal', 'lower_paper': 'MAT_PaperCream',
     'lower_main': 'DRY  $5.00', 'lower_sub': '30 MIN / LOW HEAT',
     'upper_paint': 'MAT_PaintCharcoal', 'upper_paper': 'MAT_PaperYellow',
     'upper_main': 'DRY  $5.00', 'upper_sub': '30 MIN / LOW HEAT',
     'lower_buttons': ('MAT_ButtonCream', 'MAT_ButtonOchre', 'MAT_ButtonGreen'),
     'upper_buttons': ('MAT_ButtonOchre', 'MAT_ButtonCream', 'MAT_ButtonGreen'), 'seed': 31},
    {'id': 'B', 'y': 8.34, 'lower_paint': 'MAT_PaintNavy', 'lower_paper': 'MAT_PaperYellow',
     'lower_main': 'DRY  $5.00', 'lower_sub': '30 MIN / MED HEAT',
     'upper_paint': 'MAT_PaintSlate', 'upper_paper': 'MAT_PaperCream',
     'upper_main': 'DRY  $5.00', 'upper_sub': '30 MIN / MED HEAT',
     'lower_buttons': ('MAT_ButtonGreen', 'MAT_ButtonCream', 'MAT_ButtonOchre'),
     'upper_buttons': ('MAT_ButtonCream', 'MAT_ButtonRed', 'MAT_ButtonGreen'), 'seed': 32},
    {'id': 'C', 'y': 9.55, 'lower_paint': 'MAT_PaintMoss', 'lower_paper': 'MAT_PaperTan',
     'lower_main': 'DRY  $5.00', 'lower_sub': '30 MIN / LOW HEAT',
     'upper_paint': 'MAT_PaintNavy', 'upper_paper': 'MAT_PaperGrey',
     'upper_main': 'DRY  $5.00', 'upper_sub': '30 MIN / HIGH HEAT',
     'lower_buttons': ('MAT_ButtonCream', 'MAT_ButtonGreen', 'MAT_ButtonOff'),
     'upper_buttons': ('MAT_ButtonOchre', 'MAT_ButtonCream', 'MAT_ButtonRed'), 'seed': 33},
]

def build_dryer_stacks_common():
    for s in STACK_COLS:
        y = s['y']
        # Lower dryer of every column is sealed/static; upper units B and C are handled below.
        build_sealed_machine(
            'Dryer_' + s['id'] + '_Lower', y, 0.10, 1.15, 0.65, 0.92,
            s['lower_paint'], s['lower_paper'], s['lower_main'], s['lower_sub'],
            ink_main='MAT_InkBlack', ink_sub='MAT_InkBlack',
            button_mats=s['lower_buttons'], col=COL_MACH, add_plinth=True, seed=s['seed'] + 10, kind='dryer',
        )
        # heavy dark steel shelf linking the stacked pair
        make_box('Stack_' + s['id'] + '_Connector', (1.09, 0.96, 0.11), (2.555, y, 1.205),
                 mat='MAT_FrameIron', col=COL_MACH, bevel=0.015, seg=3)
        # a little scuffed brushed lip across the shelf front
        make_box('Stack_' + s['id'] + '_Lip', (0.022, 0.92, 0.026), (FRONT_X - 0.014, y, 1.240),
                 mat='MAT_AgedChrome', col=COL_MACH, bevel=0.008)
        # small paper label on the shelf lip edge, taped askew on one column
        if s['id'] == 'B':
            make_box('Stack_B_LipNotice', (0.0016, 0.28, 0.045), (FRONT_X - 0.022, y, 1.208),
                     mat='MAT_PaperCream', col=COL_MACH)
            make_text('Stack_B_LipNoticeText', 'CLEAN LINT TRAP DAILY', 0.029, 'MAT_InkBlack', COL_MACH,
                      (FRONT_X - 0.0238, y, 1.208), rot=(math.pi/2, 0, -math.pi/2))

    # upper units of columns B and C (both dark, static, smoked glass doors)
    for s in STACK_COLS:
        if s['id'] == 'A':
            continue
        build_sealed_machine(
            'Dryer_' + s['id'] + '_Upper', s['y'], 1.26, 2.28, HERO_DOOR_Z, 0.92,
            s['upper_paint'], s['upper_paper'], s['upper_main'], s['upper_sub'],
            ink_main='MAT_InkBlack', ink_sub='MAT_InkBlack',
            button_mats=s['upper_buttons'], col=COL_MACH, add_plinth=False, seed=s['seed'] + 20, kind='dryer',
        )
    print('[laundromat] Stacked dryer bank built (columns A, B, C; hero upper unit pending)')

build_dryer_stacks_common()

# @@END_PART5@@
# ----------------------------------------------------------------------------
# F-CURVE helpers (Blender 3.6 legacy actions / 4.4+ layered actions)
# ----------------------------------------------------------------------------
def iter_fcurves(idblock):
    ad = getattr(idblock, 'animation_data', None)
    if ad is None or ad.action is None:
        return []
    action = ad.action
    if hasattr(action, 'fcurves') and len(action.fcurves) > 0:
        return list(action.fcurves)
    curves = []
    slot = getattr(ad, 'action_slot', None)
    if hasattr(action, 'layers'):
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, 'channelbag'):
                    bag = strip.channelbag(slot) if slot is not None else None
                    if bag is not None: curves.extend(bag.fcurves)
                elif hasattr(strip, 'channelbags'):
                    for bag in strip.channelbags: curves.extend(bag.fcurves)
    return curves

def linearize(idblock):
    for fc in iter_fcurves(idblock):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

# ----------------------------------------------------------------------------
# HERO DRYER — open-front cabinet, warm drum lamp, rotor, ribs, 3 lifter fins
# ----------------------------------------------------------------------------
DRUM_CENTER = Vector((DRUM_CENTER_X, HERO_COL_Y, HERO_DOOR_Z))
DRUM_RADIUS = 0.30
DRUM_X_FRONT = -0.50       # local to rotor centre; world x = 2.10
DRUM_X_BACK = 0.42         # world x = 3.02
FIN_LOCAL_BETAS = [math.radians(180.0), math.radians(60.0), math.radians(300.0)]
FIN_X0, FIN_X1 = -0.46, -0.14
FIN_RIN, FIN_ROUT = 0.252, 0.300

def drum_shell_mesh(name, R, xf, xb, segs=64, steps=8):
    bm = bmesh.new(); rings = []
    for i in range(steps + 1):
        x = xf + (xb - xf) * i / steps
        rings.append([bm.verts.new((x, R*math.sin(2*math.pi*j/segs), R*math.cos(2*math.pi*j/segs))) for j in range(segs)])
    for i in range(steps):
        a, b = rings[i], rings[i+1]
        for j in range(segs):
            bm.faces.new((a[j], a[(j+1) % segs], b[(j+1) % segs], b[j]))
    ctr = bm.verts.new((xb, 0.0, 0.0))
    last = rings[-1]
    for j in range(segs):
        bm.faces.new((last[j], last[(j+1) % segs], ctr))
    return finish_bm(bm, name, smooth=True, sharp_angle=None)

def fin_mesh(name, beta, half_ang=0.095, x0=FIN_X0, x1=FIN_X1, rin=FIN_RIN, rout=FIN_ROUT):
    bm = bmesh.new()
    corners = []
    for a, r in ((beta - half_ang, rin), (beta - half_ang, rout), (beta + half_ang, rout), (beta + half_ang, rin)):
        corners.append((r*math.sin(a), r*math.cos(a)))
    # cross-section outline order: inner-left, outer-left, outer-right, inner-right
    fv = [bm.verts.new((x0, cy, cz)) for cy, cz in corners]
    bv = [bm.verts.new((x1, cy, cz)) for cy, cz in corners]
    bm.faces.new((fv[0], fv[1], fv[2], fv[3]))
    bm.faces.new((bv[3], bv[2], bv[1], bv[0]))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((fv[i], fv[j], bv[j], bv[i]))
    return finish_bm(bm, name, smooth=True, sharp_angle=30.0)

def build_hero_dryer():
    y0, yc, cw = HERO_COL_Y, HERO_COL_Y, 0.92
    z0, ztop = 1.26, 2.28
    cx = 0.5 * (FRONT_X + BACK_X)
    # open cabinet shell: top, bottom, sides and back panels; front stays open for the drum cavity
    make_box('HeroA_TopDeck', (1.07, cw, 0.045), (cx, y0, 2.2575), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.020, seg=4)
    make_box('HeroA_BottomDeck', (1.07, cw, 0.045), (cx, y0, 1.2825), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.020, seg=4)
    make_box('HeroA_SideLeft', (1.07, 0.045, 1.02), (cx, y0 - 0.4375, 1.77), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.018, seg=4)
    make_box('HeroA_SideRight', (1.07, 0.045, 1.02), (cx, y0 + 0.4375, 1.77), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.018, seg=4)
    make_box('HeroA_BackPanel', (0.05, cw, 1.02), (3.065, y0, 1.77), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.018, seg=4)
    # front frame slabs around the square aperture; the protruding circular bezel covers the corners
    make_box('HeroA_FrontTop', (0.06, cw, 0.25), (2.05, y0, 2.155), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.014, seg=3)
    make_box('HeroA_FrontBottom', (0.06, cw, 0.23), (2.05, y0, 1.375), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.014, seg=3)
    make_box('HeroA_FrontLeft', (0.06, 0.21, 0.55), (2.05, y0 - 0.355, 1.76), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.014, seg=3)
    make_box('HeroA_FrontRight', (0.06, 0.21, 0.55), (2.05, y0 + 0.355, 1.76), mat='MAT_PaintCharcoal', col=COL_HERO, bevel=0.014, seg=3)
    # Stamped service / vent panel on the visible -Y side face of the cabinet (detail on the oblique side slab)
    side_y = y0 - 0.460 - 0.0025
    make_box('HeroA_SideServicePanel', (0.42, 0.006, 0.38), (2.58, side_y, 1.78), mat='MAT_FasciaGraphite', col=COL_HERO, bevel=0.008, seg=3)
    for j in range(5):
        make_box(f'HeroA_SideLouver_{j+1}', (0.30, 0.0028, 0.024), (2.58, side_y - 0.0042, 1.63 + j*0.062),
                 mat='MAT_LEDOff', col=COL_HERO, bevel=0.005, seg=2)
    make_box('HeroA_SideLatch', (0.070, 0.005, 0.040), (2.80, side_y - 0.0040, 1.80), mat='MAT_AgedChrome', col=COL_HERO, bevel=0.006)

    # clear glass porthole lens, steel bezel, rubber gasket, latch + fingerprints
    add_door_assembly('Dryer_A_Upper', y0, HERO_DOOR_Z, COL_HERO, active=True, seed=30)
    # fascia, price sticker, active amber LED, status slip and buttons
    add_machine_fascia(
        'Dryer_A_Upper', y0, HERO_DOOR_Z, ztop, cw, z0,
        'MAT_PaperCream', 'DRY  $5.00', '30 MIN / LOW HEAT',
        ink_main='MAT_InkBlack', ink_sub='MAT_InkBlack',
        button_mats=('MAT_ButtonOchre', 'MAT_ButtonCream', 'MAT_ButtonGreen'),
        active=True, col=COL_HERO, seed=30,
    )
    add_front_paint_chips('Dryer_A_Upper', y0, HERO_DOOR_Z, z0, ztop, cw, COL_HERO, seed=30)

    # --- rotor assembly parented to an animated empty at the drum axis ---
    rotor = bpy.data.objects.new('CTL_DrumRotor', None)
    rotor.empty_display_type = 'PLAIN_AXES'; rotor.empty_display_size = 0.35
    rotor.location = DRUM_CENTER
    link(rotor, COL_HERO)

    # Drum interior: brushed dark steel cylindrical shell, open at the lens end, capped at rear.
    me = drum_shell_mesh('HeroA_DrumShell', DRUM_RADIUS, DRUM_X_FRONT, DRUM_X_BACK, segs=64, steps=8)
    shell = bpy.data.objects.new('HeroA_DrumShell', me); shell.parent = rotor; link(shell, COL_HERO)
    me.materials.append(MATS['MAT_DrumMetal'])
    # Additional inner wall variation: brushed steel rings around the drum
    for j, xr in enumerate((-0.40, -0.22, -0.02, 0.18)):
        make_torus_x(f'Drum_Hoop_{j+1}', DRUM_RADIUS - 0.006, 0.007, (xr, 0.0, 0.0),
                     'MAT_DrumMetal', COL_HERO, seg=64, tube_seg=8, parent=rotor)
    # Three raised lifter ribs. They are phase-aligned with the cloth contact schedule below.
    for i, beta in enumerate(FIN_LOCAL_BETAS):
        me_fin = fin_mesh(f'Drum_LifterFin_{i+1}', beta)
        ob_fin = bpy.data.objects.new(f'Drum_LifterFin_{i+1}', me_fin)
        ob_fin.parent = rotor; link(ob_fin, COL_HERO); me_fin.materials.append(MATS['MAT_FinSteel'])

    # Fixed warm lamp at the inner rear wall of the drum (point light added later).
    lamp_z = HERO_DOOR_Z + 0.09
    make_torus_x('HeroA_DrumLampBezel', 0.112, 0.010, (2.948, y0, lamp_z), 'MAT_FinSteel', COL_HERO, seg=48, tube_seg=8)
    make_puck('HeroA_DrumLampDisc', 0.100, 0.014, (2.992, y0, lamp_z), 'MAT_DrumLampGlow', COL_HERO, seg=24)

    # --- rotor animation: 1.5 gentle revolutions over 10 s, keyed on every frame ---
    for f in range(FRAME_START, FRAME_END + 1):
        rotor.rotation_euler[0] = ROTOR_OMEGA_RAD * (f - 1)
        rotor.keyframe_insert('rotation_euler', index=0, frame=f)
    rotor.rotation_euler[0] = ROTOR_OMEGA_RAD * (FRAME_END - 1)
    linearize(rotor)
    print('[laundromat] Hero dryer built; rotor completed 1.5 rev / 10 s')

build_hero_dryer()

# ----------------------------------------------------------------------------
# CLOTH TUMBLING — independent lift → release → ballistic fall → bounce → rest
# Contacts occur when one lifter reaches bottom: 120° apart, omega=540°/239 frames.
# ----------------------------------------------------------------------------
CONTACTS = [FRAME_START + (120.0 * k) / ROTOR_OMEGA_DEG for k in range(6)]
ATTACH_FRAMES = 3.6
BOUNCE_FRAMES = 3.0
CLOTH_ATTACH_DUR = ATTACH_FRAMES
REST_Z = -0.205
LIFT_R = 0.085        # cloth centre rides just inside the fin tips
CLOTH_VZ0 = -0.002

def _sstep(x):
    x = max(0.0, min(1.0, x))
    return x*x*(3.0 - 2.0*x)

def _lerp(a, b, s):
    return a + (b - a)*s

CLOTH_SPECS = [
    {
        'key': 'A', 'name': 'Cloth_Towel_Cream', 'mat': 'MAT_ClothCream',
        'w': 0.25, 'h': 0.18, 'nu': 30, 'nv': 20, 'amp': 0.029, 'phase': 0.65,
        'wave1': 1.70, 'wave2': 0.55, 'twist': 0.10, 'pinch': 0.022,
        'x_axis': -0.42, 'x_wobble': 0.020, 'rest_y': 0.00, 'rest_phi': -0.12,
        'rest_tilt_y': 0.95, 'rest_tilt_z': 0.12,
        'lift_tilt_y': 0.28, 'lift_tilt_z': 0.06,
        'air_bulge': 0.018, 'air_flutter': 0.22, 'air_flutter_z': 0.16,
        'spin_air': 0.16, 'lift_spin': 0.08, 'bounce_amp': 0.022,
        'cycles': [{'k': 0, 'L': 44.0}, {'k': 1, 'L': 42.0}, {'k': 2, 'L': 34.0}, {'k': 3, 'L': 76.0}],
    },
    {
        'key': 'B', 'name': 'Cloth_Towel_Coral', 'mat': 'MAT_ClothCoral',
        'w': 0.20, 'h': 0.14, 'nu': 26, 'nv': 17, 'amp': 0.024, 'phase': 1.27,
        'wave1': 2.10, 'wave2': 0.45, 'twist': 0.13, 'pinch': 0.018,
        'x_axis': -0.28, 'x_wobble': 0.018, 'rest_y': -0.03, 'rest_phi': 0.18,
        'rest_tilt_y': 0.92, 'rest_tilt_z': 0.11,
        'lift_tilt_y': 0.32, 'lift_tilt_z': 0.05,
        'air_bulge': 0.014, 'air_flutter': 0.20, 'air_flutter_z': 0.13,
        'spin_air': -0.14, 'lift_spin': -0.06, 'bounce_amp': 0.018,
        'cycles': [{'k': 0, 'L': 26.0}, {'k': 1, 'L': 36.0}, {'k': 2, 'L': 28.0}, {'k': 3, 'L': 44.0}, {'k': 4, 'L': 35.0}],
    },
    {
        'key': 'C', 'name': 'Cloth_Tee_Sage', 'mat': 'MAT_ClothSage',
        'w': 0.17, 'h': 0.12, 'nu': 24, 'nv': 15, 'amp': 0.021, 'phase': 2.10,
        'wave1': 2.35, 'wave2': 0.65, 'twist': 0.15, 'pinch': 0.016,
        'x_axis': -0.16, 'x_wobble': 0.015, 'rest_y': 0.04, 'rest_phi': -0.21,
        'rest_tilt_y': 0.96, 'rest_tilt_z': 0.12,
        'lift_tilt_y': 0.25, 'lift_tilt_z': 0.06,
        'air_bulge': 0.010, 'air_flutter': 0.18, 'air_flutter_z': 0.11,
        'spin_air': 0.11, 'lift_spin': 0.05, 'bounce_amp': 0.014,
        'cycles': [{'k': 0, 'L': 20.0}, {'k': 1, 'L': 31.0}, {'k': 2, 'L': 24.0}, {'k': 3, 'L': 46.0}],
    },
]

# ----------------------------------------------------------------------------
# Prepare idealised per-cycle kinematics for each cloth piece.
# On a fin: beta = pi + omega*(t-c), centre radius LIFT_R.
# Release: z_r = LIFT_R cos(beta_r); free flight: z = z_r + vz0*dt - g/2*dt^2 (until REST_Z).
# Land: 3-frame soft bounce settling to REST_Z, then rest until the next already-scheduled catch.
# ----------------------------------------------------------------------------
def prepare_cloth_kinematics(spec):
    prev_phi = spec['rest_phi']
    cyc = []
    for ev in spec['cycles']:
        k = ev['k']; c = CONTACTS[k]; L = ev['L']; rel = c + L
        beta_r = math.pi + ROTOR_OMEGA_RAD * L
        yr = LIFT_R * math.sin(beta_r)
        zr = LIFT_R * math.cos(beta_r)
        drop = zr - REST_Z
        tfall = (CLOTH_VZ0 + math.sqrt(CLOTH_VZ0*CLOTH_VZ0 + 2.0*GRAVITY_PER_FRAME2*drop)) / GRAVITY_PER_FRAME2
        hit = rel + tfall
        settle = hit + BOUNCE_FRAMES
        phi_start = prev_phi
        phi_r = phi_start + (beta_r - math.pi) + spec['lift_spin']
        phi_hit = phi_r + spec['spin_air'] * tfall
        # choose the 2*pi-equivalent rest angle closest to the airborne orientation
        n = round((phi_hit - spec['rest_phi']) / (2.0*math.pi))
        phi_rest = spec['rest_phi'] + 2.0*math.pi*n
        xr = spec['x_axis'] + spec['x_wobble'] * math.sin(L * 0.37 + spec['phase'])
        cyc.append({
            'k': k, 'c': c, 'L': L, 'rel': rel, 'beta_r': beta_r, 'yr': yr, 'zr': zr,
            'tfall': tfall, 'hit': hit, 'settle': settle,
            'phi_start': phi_start, 'phi_r': phi_r, 'phi_hit': phi_hit, 'phi_rest': phi_rest,
            'x_release': xr,
        })
        prev_phi = phi_rest
    spec['_cycles_calc'] = cyc
    return cyc

def cloth_state_at(spec, t):
    """Return (world-relative position Vec, rotation euler tuple, state label) at frame time t=f-1."""
    rest_pos = Vector((spec['x_axis'], spec['rest_y'], REST_Z))
    rest_tilt = (spec['rest_tilt_y'], spec['rest_tilt_z'])
    prev_phi = spec['rest_phi']
    cycles = spec['_cycles_calc']
    for idx, cy in enumerate(cycles):
        c, rel, hit, settle = cy['c'], cy['rel'], cy['hit'], cy['settle']
        if t < c:
            return rest_pos.copy(), (prev_phi, rest_tilt[0], rest_tilt[1]), 'rest'
        if t <= rel:
            # On the lifter rib; first ~3.6 frames ease from the resting bottom pose onto the fin side.
            prog = (t - c) / cy['L']
            beta = math.pi + ROTOR_OMEGA_RAD * (t - c)
            onfin = Vector((spec['x_axis'] + spec['x_wobble']*math.sin((t-c)*0.48 + spec['phase']),
                            LIFT_R*math.sin(beta), LIFT_R*math.cos(beta)))
            sa = _sstep(min(1.0, (t - c) / CLOTH_ATTACH_DUR))
            pos = rest_pos + (onfin - rest_pos) * sa
            phi = cy['phi_start'] + (beta - math.pi) + spec['lift_spin'] * (prog*prog)
            ty = _lerp(spec['rest_tilt_y'], spec['lift_tilt_y'], sa) + 0.06*math.sin(math.pi*prog)*(1.0 - sa)
            tz = _lerp(spec['rest_tilt_z'], spec['lift_tilt_z'], sa) + 0.04*math.sin(math.pi*prog)*(1.0 - sa)
            return pos, (phi, ty, tz), 'lift'
        if t <= hit:
            # Released: independent ballistic arc under gravity, drifting inward toward the drum centre.
            dt = t - rel; s = dt / cy['tfall']
            x = _lerp(cy['x_release'], spec['x_axis'], s)
            y = cy['yr'] + (spec['rest_y'] - cy['yr'])*s + spec['air_bulge']*math.sin(math.pi*s)*math.sin(spec['phase'] + 0.9)
            z = cy['zr'] + CLOTH_VZ0*dt - 0.5*GRAVITY_PER_FRAME2*dt*dt
            phi = cy['phi_r'] + spec['spin_air']*dt
            ty = _lerp(spec['lift_tilt_y'], spec['rest_tilt_y'], s) + spec['air_flutter']*math.sin(2.0*math.pi*s)
            tz = _lerp(spec['lift_tilt_z'], spec['rest_tilt_z'], s) + spec['air_flutter_z']*math.sin(2.0*math.pi*s)
            return Vector((x, y, z)), (phi, ty, tz), 'air'
        if t <= settle:
            # Soft impact + settling: small bounce, rotation eased into a resting crumple pose.
            kb = (t - hit) / (settle - hit)
            z = REST_Z + spec['bounce_amp']*math.sin(math.pi*kb)*(1.0 - 0.55*kb)
            y = spec['rest_y'] + spec['bounce_amp']*0.75*math.sin(math.pi*kb)*math.cos(spec['phase'] + 0.4)
            x = spec['x_axis']
            phi = cy['phi_hit'] + (cy['phi_rest'] - cy['phi_hit']) * _sstep(kb)
            ty = _lerp(spec['rest_tilt_y'], spec['rest_tilt_y'], kb)
            tz = _lerp(spec['rest_tilt_z'], spec['rest_tilt_z'], kb)
            return Vector((x, y, z)), (phi, ty, tz), 'bounce'
        prev_phi = cy['phi_rest']
    return rest_pos.copy(), (prev_phi, rest_tilt[0], rest_tilt[1]), 'rest'

CLOTH_OBJECTS = {}

def build_cloth_and_animation():
    for spec in CLOTH_SPECS:
        cycles = prepare_cloth_kinematics(spec)
        print('[laundromat] cloth', spec['key'], 'cycles:', ', '.join(f"c={cy['c']:.2f} L={cy['L']:.0f} rel={cy['rel']:.2f} hit={cy['hit']:.2f} settle={cy['settle']:.2f}" for cy in cycles))
        ob = make_cloth_obj(spec['name'], spec['w'], spec['h'], spec['mat'], COL_CLOTH,
                            nu=spec['nu'], nv=spec['nv'], amp=spec['amp'], phase=spec['phase'],
                            wave1=spec['wave1'], wave2=spec['wave2'], twist=spec['twist'], pinch=spec['pinch'])
        ob['tumbling_piece'] = spec['key']
        ob['cloth_thickness'] = 0.0075
        CLOTH_OBJECTS[spec['key']] = ob

        # Key every frame so the ballistic drop and the release/settle poses are exact at 24 fps.
        for f in range(FRAME_START, FRAME_END + 1):
            t = f - 1.0
            rel_pos, rot, label = cloth_state_at(spec, t)
            ob.location = DRUM_CENTER + rel_pos
            ob.rotation_euler = rot
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('rotation_euler', frame=f)
        linearize(ob)

    # Console QC: report the tumbling state at the sample-check frames.
    summary = []
    for f in (1, 30, 60, 100, 120, 180, 220, 240):
        bits = []
        for spec in CLOTH_SPECS:
            rel_pos, rot, label = cloth_state_at(spec, f - 1.0)
            bits.append(f"{spec['key']}:{label} (y={rel_pos.y:.2f}, z={rel_pos.z:.2f})")
        summary.append(f'f{f}: ' + ' | '.join(bits))
    print('[laundromat] cloth state check:\n' + '\n'.join(summary))

build_cloth_and_animation()

# @@END_PART6@@
# ----------------------------------------------------------------------------
# GLASS WATER — static condensation beads + independently scheduled sliding droplets
# ----------------------------------------------------------------------------
def ellipsoid_add(verts, faces, center, rx, ry, rz, seg=14, lat_rows=5):
    cx, cyy, czz = center
    base = len(verts)
    verts.append((cx, cyy, czz + rz))                 # north pole
    rows = []
    for i in range(1, lat_rows + 1):
        phi = math.pi/2 - math.pi * i / (lat_rows + 1)
        ring = []
        for j in range(seg):
            th = 2.0*math.pi*j/seg
            ring.append(len(verts))
            verts.append((cx + rx*math.cos(phi)*math.cos(th), cyy + ry*math.cos(phi)*math.sin(th), czz + rz*math.sin(phi)))
        rows.append(ring)
    south = len(verts); verts.append((cx, cyy, czz - rz))
    for j in range(seg):
        jn = (j+1) % seg
        faces.append((base, rows[0][j], rows[0][jn]))
        for r in range(len(rows) - 1):
            faces.append((rows[r][j], rows[r+1][j], rows[r+1][jn], rows[r][jn]))
        faces.append((south, rows[-1][jn], rows[-1][j]))
    return

def make_ellipsoid_obj(name, rx, ry, rz, mat, col, seg=16, lat_rows=6):
    verts = []; faces = []
    ellipsoid_add(verts, faces, (0.0, 0.0, 0.0), rx, ry, rz, seg=seg, lat_rows=lat_rows)
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); link(ob, col)
    me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    return ob

def tapered_tube_mesh(name, pts, radii, seg=8, smooth=True):
    bm = bmesh.new(); P = [Vector(p) for p in pts]; n = len(P); rings = []
    for i in range(n):
        if i == 0: t = P[1] - P[0]
        elif i == n - 1: t = P[-1] - P[-2]
        else: t = P[i+1] - P[i-1]
        t = t.normalized() if t.length > 1e-8 else Vector((0.0, 0.0, 1.0))
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        e1 = t.cross(ref)
        if e1.length < 1e-7: e1 = Vector((1.0, 0.0, 0.0))
        e1.normalize(); e2 = t.cross(e1).normalized()
        r = radii[i]
        rings.append([bm.verts.new(P[i] + r*(math.cos(2*math.pi*j/seg)*e1 + math.sin(2*math.pi*j/seg)*e2)) for j in range(seg)])
    for i in range(n-1):
        a, b = rings[i], rings[i+1]
        for j in range(seg):
            bm.faces.new((a[j], a[(j+1) % seg], b[(j+1) % seg], b[j]))
    bm.faces.new(list(rings[0])); bm.faces.new(list(reversed(rings[-1])))
    return finish_bm(bm, name, smooth=smooth)

def build_static_glass_beads():
    rng = local_rng(6171)
    verts = []; faces = []
    per_bay = [2, 3, 4, 5, 7, 5]
    for bi, count in enumerate(per_bay):
        a, b = GLASS_BOUNDS[bi], GLASS_BOUNDS[bi+1]
        lo, hi = a + 0.13, b - 0.13
        for k in range(count):
            yy = rng.uniform(lo, hi)
            zz = rng.uniform(0.50, 2.82)
            r = rng.uniform(0.008, 0.026)
            rx = r * 0.42
            xc = GLASS_INNER_FACE_X + rx * 0.18
            ellipsoid_add(verts, faces, (xc, yy, zz), rx, r*0.95, r*1.18, seg=12, lat_rows=5)
    # extra small clusters on the right-hand glass bays visible in the opening frames
    for k in range(10):
        bay = rng.choice([3, 4, 5])
        a, b = GLASS_BOUNDS[bay], GLASS_BOUNDS[bay+1]
        yy = rng.uniform(a + 0.20, b - 0.20)
        zz = rng.uniform(1.0, 2.55)
        r = rng.uniform(0.010, 0.030)
        rx = r * 0.42; xc = GLASS_INNER_FACE_X + rx * 0.18
        ellipsoid_add(verts, faces, (xc, yy, zz), rx, r*0.95, r*1.18, seg=12, lat_rows=5)
    me = bpy.data.meshes.new('Glass_StaticBeads_mesh'); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('Glass_StaticBeads', me); link(ob, COL_RAINFX)
    me.materials.append(MATS['MAT_RainWater'])
    print('[laundromat] Static glass condensation beads:', len(verts), 'verts')

build_static_glass_beads()

# ----------------------------------------------------------------------------
# Slow rivulets on the inside of the glass. Each has its own start, stalls, pace,
# lateral drift and trail length; none share a common speed, direction or clock.
# ----------------------------------------------------------------------------
DROPLET_X = GLASS_INNER_FACE_X + 0.0038

def _droplet_progress(t, spec):
    prev = 0.0
    for f0, f1, p0, p1, mode in spec['segments']:
        if t < f0:
            return prev
        if t <= f1:
            s = (t - f0) / (f1 - f0) if f1 > f0 else 1.0
            e = _sstep(s) if mode == 'smooth' else s
            return p0 + (p1 - p0) * e
        prev = p1
    return prev

def _droplet_pos(t, spec):
    p = _droplet_progress(t, spec)
    yy = spec['y0'] + spec['dy']*p + spec['sway']*math.sin(math.pi*p*1.6 + spec['phase'])*math.sin(math.pi*p)
    zz = spec['z0'] - spec['drop']*p
    return yy, zz, p

def make_droplet_specs(n=18):
    rng = local_rng(8842)
    bay_choice = [3, 3, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 3, 4, 4, 4, 5, 4]
    specs = []
    for i in range(n):
        bi = bay_choice[i]
        a, b = GLASS_BOUNDS[bi], GLASS_BOUNDS[bi+1]
        lo, hi = a + 0.12, b - 0.12
        dy = rng.uniform(-0.30, 0.30)
        if abs(dy) < 0.08: dy = math.copysign(rng.uniform(0.10, 0.25), dy if abs(dy) > 1e-4 else rng.choice([-1, 1]))
        sway = rng.uniform(0.012, 0.055) * rng.choice([-1, 1])
        margin = 0.08 + abs(sway)
        low = lo + margin + (-dy if dy < 0 else 0.0)
        high = hi - margin - (dy if dy > 0 else 0.0)
        if low > high:
            dy *= 0.7
            low = lo + margin + (-dy if dy < 0 else 0.0)
            high = hi - margin - (dy if dy > 0 else 0.0)
        y0 = rng.uniform(low, high)
        z0 = rng.uniform(1.40, 2.68)
        drop = rng.uniform(0.48, 1.18)
        drop = max(0.38, min(drop, z0 - 0.45))
        trail = min(max(drop * rng.uniform(0.28, 0.58), 0.18), 0.72, 2.90 - z0)
        trail = max(0.15, trail)
        r = rng.uniform(0.014, 0.031)
        bend = rng.uniform(-0.055, 0.055)
        start = rng.randint(1, 92)
        duration = rng.randint(62, 158)
        if start + duration > 238: duration = 238 - start
        nseg = rng.choice([2, 3, 3, 3, 4])
        active = float(duration) * rng.uniform(0.68, 0.90)
        pause = float(duration) - active
        segweights = [rng.uniform(0.75, 1.35) for _ in range(nseg)]
        segdurs = [active * x / sum(segweights) for x in segweights]
        gapweights = [rng.uniform(0.5, 1.4) for _ in range(max(0, nseg - 1))]
        if nseg > 1 and pause > 0.0:
            gapdurs = [pause * x / sum(gapweights) for x in gapweights]
        else:
            gapdurs = [0.0] * max(0, nseg - 1)
        f0 = float(start); p0 = 0.0; segments = []
        for j in range(nseg):
            f1 = f0 + segdurs[j]
            if j == nseg - 1:
                p1 = 1.0
            else:
                p1 = p0 + rng.uniform(0.22, 0.50)
                p1 = min(p1, 0.86)
            segments.append((f0, f1, p0, p1, rng.choice(['smooth', 'smooth', 'lin'])))
            p0 = p1
            if j < nseg - 1:
                f0 = f1 + gapdurs[j]
        specs.append({
            'name': f'Rivulet_{i+1:02d}', 'bay': bi, 'y0': y0, 'z0': z0, 'dy': dy, 'sway': sway,
            'drop': drop, 'trail': trail, 'r': r, 'bend': bend, 'phase': rng.uniform(0.0, 6.28),
            'start': start, 'duration': duration, 'segments': segments,
        })
    return specs

DROPLET_SPECS = make_droplet_specs(18)

def build_sliding_rivulets():
    for spec in DROPLET_SPECS:
        name, r, trail = spec['name'], spec['r'], spec['trail']
        # water bead attached to the glass
        head = make_ellipsoid_obj(name + '_Bead', r*0.42, r*0.95, r*1.18, 'MAT_RainWater', COL_RAINFX, seg=16, lat_rows=6)
        head.location = (DROPLET_X, spec['y0'], spec['z0'])
        head.rotation_mode = 'XYZ'
        # thin tapering wet trail rising behind the bead, bent toward the direction it slid from
        pts = []
        radii = []
        for k in range(7):
            s = k / 6.0
            lz = r*0.66 + (trail - r*0.44) * s
            ly = -spec['dy'] * (trail / spec['drop']) * 0.82 * s + spec['bend'] * math.sin(math.pi*s*1.05)
            pts.append((0.0, ly, lz))
            radii.append(r * (0.54 - 0.45*s))
        tme = tapered_tube_mesh(name + '_Trail', pts, radii, seg=8)
        trail_ob = bpy.data.objects.new(name + '_Trail', tme)
        trail_ob.parent = head; trail_ob.location = (0.0, 0.0, 0.0)
        link(trail_ob, COL_RAINFX); tme.materials.append(MATS['MAT_RainWater'])
        # Head animation only; the trail follows as a child. No uniform clock is assumed.
        for f in range(FRAME_START, FRAME_END + 1):
            t = f - 1.0
            yy, zz, _ = _droplet_pos(t, spec)
            head.location = (DROPLET_X, yy, zz)
            head.keyframe_insert('location', frame=f)
        linearize(head)
    print('[laundromat] Sliding glass rivulets built:', len(DROPLET_SPECS))
    for s in DROPLET_SPECS[:4]:
        print('  ', s['name'], f"start={s['start']} end={s['start']+s['duration']} dy={s['dy']:.2f} drop={s['drop']:.2f} trail={s['trail']:.2f} r={s['r']:.3f} segs={len(s['segments'])}")

build_sliding_rivulets()

# ----------------------------------------------------------------------------
# OBLIQUE RAIN beyond the glass — translucent luminous streak ribbons
# falling fast along slanted trajectories, distinct from the slow glass rivulets.
# ----------------------------------------------------------------------------
RAIN_DIR_BASE = Vector((-0.27, 0.12, -1.0)).normalized()

def streak_mesh_builder(name, length, width_top, width_bot, d):
    d = Vector(d).normalized()
    u = Vector((d.y, -d.x, 0.0))
    if u.length < 1e-6: u = Vector((1.0, 0.0, 0.0))
    u.normalize()
    top = -d * (length * 0.5); bot = d * (length * 0.5)
    verts = [tuple(top + u*width_top), tuple(top - u*width_top), tuple(bot - u*width_bot), tuple(bot + u*width_bot)]
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
    return me

def make_rain_specs():
    rng = local_rng(5521)
    specs = []
    c0 = Vector((0.15, -1.05, 1.60))
    def dir_varied():
        return Vector((-0.27 + rng.uniform(-0.05, 0.05), 0.12 + rng.uniform(-0.06, 0.08), -1.0)).normalized()
    # 14 streaks right outside the glass panes — brightest, quickly readable as rain
    for i in range(14):
        x0 = rng.uniform(-4.35, -3.72)
        y0 = rng.uniform(6.1, 10.5)
        z0 = rng.uniform(3.0, 4.2)
        zd = rng.uniform(1.7, min(2.7, z0 - 0.9))
        specs.append({'zone': 'near_window', 'P0': Vector((x0, y0, z0)), 'zd': zd, 'phase': rng.random(),
                      'T': rng.uniform(13.0, 19.0), 'mat': 'MAT_RainNearBright', 'len': rng.uniform(0.14, 0.32),
                      'wtop': rng.uniform(0.003, 0.006), 'wbot': rng.uniform(0.0012, 0.0025), 'd': dir_varied()})
    # 20 streaks in the visible mid-distance wedge outside
    made = 0
    guard = 0
    while made < 20 and guard < 2000:
        guard += 1
        az = rng.uniform(math.radians(-30.0), math.radians(-17.2))
        rho = rng.uniform(8.0, 14.8)
        x0 = 0.15 + rho*math.sin(az); y0 = -1.05 + rho*math.cos(az)
        if not (-6.8 <= x0 <= -3.76 and 5.8 <= y0 <= 15.5): continue
        z0 = rng.uniform(4.5, 5.45); zd = rng.uniform(2.5, min(3.25, z0 - 1.1))
        specs.append({'zone': 'mid', 'P0': Vector((x0, y0, z0)), 'zd': zd, 'phase': rng.random(),
                      'T': rng.uniform(15.0, 22.0), 'mat': 'MAT_RainMid', 'len': rng.uniform(0.22, 0.48),
                      'wtop': rng.uniform(0.004, 0.009), 'wbot': rng.uniform(0.0016, 0.0032), 'd': dir_varied()})
        made += 1
    # 16 farther/fainter streaks beyond the sidewalk, still in front of the brick facade
    made = 0; guard = 0
    while made < 16 and guard < 2000:
        guard += 1
        az = rng.uniform(math.radians(-30.5), math.radians(-17.0))
        rho = rng.uniform(10.5, 18.5)
        x0 = 0.15 + rho*math.sin(az); y0 = -1.05 + rho*math.cos(az)
        if not (-7.55 <= x0 <= -6.25 and 8.0 <= y0 <= 23.5): continue
        z0 = rng.uniform(5.2, 6.6); zd = rng.uniform(2.8, min(3.7, z0 - 1.2))
        specs.append({'zone': 'far', 'P0': Vector((x0, y0, z0)), 'zd': zd, 'phase': rng.random(),
                      'T': rng.uniform(19.0, 27.0), 'mat': 'MAT_RainFar', 'len': rng.uniform(0.32, 0.72),
                      'wtop': rng.uniform(0.006, 0.012), 'wbot': rng.uniform(0.0020, 0.0040), 'd': dir_varied()})
        made += 1
    return specs

RAIN_SPECS = make_rain_specs()

def _rain_pos(spec, t):
    q = (spec['phase'] + t / spec['T']) % 1.0
    dist = spec['zd'] / abs(spec['d'].z)
    return spec['P0'] + spec['d'] * (dist * q)

def build_rain_streaks():
    rng = local_rng(7731)
    for i, spec in enumerate(RAIN_SPECS):
        name = f"RainStreak_{spec['zone']}_{i+1:02d}"
        me = streak_mesh_builder(name, spec['len'], spec['wtop'], spec['wbot'], spec['d'])
        ob = bpy.data.objects.new(name, me); link(ob, COL_RAIN)
        me.materials.append(MATS[spec['mat']])
        # Keyframes: regular 4-frame sampling plus extra frames around each wrap from bottom back to top.
        keys = set(range(FRAME_START, FRAME_END + 1, 4))
        kmax = int(FRAME_END / spec['T']) + 3
        for kk in range(0, kmax + 1):
            tw = spec['T'] * (kk - spec['phase'])
            if 0.2 < tw < FRAME_END - 1.5:
                fw = int(math.floor(tw)) + 1
                for ff in range(max(FRAME_START, fw - 1), min(FRAME_END, fw + 2) + 1):
                    keys.add(ff)
        keys = sorted(keys)
        for f in keys:
            ob.location = _rain_pos(spec, f - 1.0)
            ob.keyframe_insert('location', frame=f)
        linearize(ob)
    print('[laundromat] Oblique background rain streaks built:', len(RAIN_SPECS))
    print('  zones:', {z: sum(1 for s in RAIN_SPECS if s['zone'] == z) for z in ('near_window', 'mid', 'far')})

build_rain_streaks()

# @@END_PART7@@
# ----------------------------------------------------------------------------
# WORLD, PRACTICAL LIGHTS and the ONE irregular fluorescent flicker
# ----------------------------------------------------------------------------
TUBE_LIGHT_COLOR = (1.0, 0.835, 0.62)
TUBE_EMISSION_BASE = 11.0
HERO_INNER_LIGHT_ENERGY = 3.4
HERO_INNER_LIGHT_COLOR = (1.0, 0.85, 0.66)
HERO_INNER_LIGHT_XYZZ = (2.17, HERO_COL_Y, HERO_DOOR_Z + 0.24)
STREET_SPOT_ENERGY = 900.0
STREET_SPECULAR_COLOR = (0.56, 0.76, 1.0)
WORLD_COLOR = (0.012, 0.022, 0.046, 1.0)
WORLD_STRENGTH = 0.80

FLICKER_KEYS = [
    (1, 1.0), (108, 1.0),
    (109, 0.10), (110, 0.08), (111, 0.42), (112, 0.88),
    (113, 0.16), (114, 0.10), (115, 0.82), (116, 0.95),
    (117, 0.12), (118, 0.09), (119, 0.16), (120, 0.11),
    (121, 0.70), (122, 0.92), (123, 0.20), (124, 0.74),
    (125, 0.93), (126, 1.0), (127, 1.0), (240, 1.0),
]

FLICKER_LIGHT_OBJ = None
FLICKER_TUBE_OBJ = None

def setup_world():
    w = bpy.data.worlds.new('World_RainNight')
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground'); bg.location = (-260, 0)
    bg.inputs['Color'].default_value = WORLD_COLOR
    bg.inputs['Strength'].default_value = WORLD_STRENGTH
    out = nt.nodes.new('ShaderNodeOutputWorld'); out.location = (60, 0)
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    SCENE.world = w
    print('[laundromat] World set: low-saturation blue-grey rainy night')

def _lights_do_not_render_as_objects(ob):
    # Important for Blender 5.x Cycles: light objects otherwise show up as bright spheres in
    # glossy/transmissive rays (e.g. inside the clear porthole lens or puddle reflections).
    ob.visible_camera = False       # light objects themselves never render as camera-visible geometry
    ob.visible_diffuse = True       # keep their real illumination
    ob.visible_glossy = True        # metallic door rings and wet surfaces need glossy light transport
    ob.visible_transmission = False # stops light spheres appearing inside the clear porthole glass
    ob.visible_shadow = True
    ob.visible_raycast = True

def build_lights():
    global FLICKER_LIGHT_OBJ, FLICKER_TUBE_OBJ
    # Seven twin-tube battens → one physical rectangular area light per tube.
    for info in FIXTURE_INFO:
        ld = bpy.data.lights.new('LGT_' + info['name'] + '_data', 'AREA')
        ld.shape = 'RECTANGLE'
        if hasattr(ld, 'size_x'): ld.size_x = 0.105
        else: ld.size = 0.105
        ld.size_y = 1.34
        ld.energy = info['energy_base']
        ld.color = TUBE_LIGHT_COLOR
        ld.shadow_maximum_resolution = 0.020   # coarser shadow maps avoid overflowing EEVEE's VSM shadow pool
        ob = bpy.data.objects.new('LGT_' + info['name'], ld)
        # Area light default orientation emits along local -Z, i.e. straight down from the ceiling.
        ob.location = (info['tube_x'], info['tube_y'], info['tube_z'] - 0.025)
        link(ob, COL_LIGHTS)
        _lights_do_not_render_as_objects(ob)
        if info['flicker']:
            FLICKER_LIGHT_OBJ = ob
            FLICKER_TUBE_OBJ = bpy.data.objects[info['name']]

    # Warm point light buried in the hero drum, making the cream towel / coral cloth / sage tee readable.
    pd = bpy.data.lights.new('LGT_HeroDrumInside_data', 'POINT')
    pd.energy = HERO_INNER_LIGHT_ENERGY
    pd.color = HERO_INNER_LIGHT_COLOR
    pd.shadow_soft_size = 0.16
    pd.shadow_maximum_resolution = 0.008
    po = bpy.data.objects.new('LGT_HeroDrumInside', pd)
    po.location = HERO_INNER_LIGHT_XYZZ
    link(po, COL_LIGHTS)
    _lights_do_not_render_as_objects(po)

    # Two cool street-lamp spotlights mounted at the visible frosted bulbs, aimed down at the wet road/curb.
    for lamp in STREET_LAMPS:
        bx, by, bz = lamp['bulb']
        sd = bpy.data.lights.new('LGT_' + lamp['name'] + '_data', 'SPOT')
        sd.energy = STREET_SPOT_ENERGY
        sd.color = STREET_SPECULAR_COLOR
        sd.spot_size = math.radians(105.0); sd.spot_blend = 0.65
        sd.shadow_soft_size = 0.16
        sd.shadow_maximum_resolution = 0.040
        so = bpy.data.objects.new('LGT_' + lamp['name'], sd)
        so.location = (bx, by, bz)
        target = Vector((bx - 0.35, by, 0.06))
        so.rotation_euler = (target - Vector(so.location)).to_track_quat('-Z', 'Y').to_euler()
        link(so, COL_LIGHTS)
        _lights_do_not_render_as_objects(so)
        # the frosted lamp also throws a soft blue halo over the wet road and across-street brickwork
        pm = bpy.data.lights.new('LGT_' + lamp['name'] + '_Halo_data', 'POINT')
        pm.energy = 310.0; pm.color = STREET_SPECULAR_COLOR; pm.shadow_soft_size = 0.20
        pm.use_shadow = False   # soft blue halo does not need to compete for EEVEE shadow maps
        pm_ob = bpy.data.objects.new('LGT_' + lamp['name'] + '_Halo', pm)
        pm_ob.location = (bx, by, bz - 0.05); link(pm_ob, COL_LIGHTS)
        _lights_do_not_render_as_objects(pm_ob)
    print('[laundromat] Lights built:', len(FIXTURE_INFO), 'tube area lights + hero point + 2 street spots')

def animate_one_tube_flicker():
    """Only the left tube of ceiling fixture F_R3 dims. Its twin stays steady and the rest of the room does not blink."""
    if FLICKER_LIGHT_OBJ is None:
        raise RuntimeError('flicker light missing')
    mat = MATS['MAT_TubeFlicker']; nt = mat.node_tree
    bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bs is None:
        raise RuntimeError('flicker tube shader node missing')
    em_sock = bs.inputs.get('Emission Strength')
    if em_sock is None:
        em_sock = bs.inputs.get('Emission')
    em_sock.default_value = TUBE_EMISSION_BASE
    for f, mult in FLICKER_KEYS:
        em_sock.default_value = TUBE_EMISSION_BASE * mult
        em_sock.keyframe_insert('default_value', frame=f)
    em_sock.default_value = TUBE_EMISSION_BASE
    linearize(nt)

    ld = FLICKER_LIGHT_OBJ.data
    base = next(i['energy_base'] for i in FIXTURE_INFO if i['flicker'])
    for f, mult in FLICKER_KEYS:
        ld.energy = base * mult
        ld.keyframe_insert('energy', frame=f)
    ld.energy = base
    linearize(ld)

    # QC values at a few frames
    for f in (108, 109, 120, 122, 127):
        m = dict(FLICKER_KEYS).get(f, 1.0)
        print(f'[laundromat] flicker tube f{f}: {m:.2f} × base (flicker-isolated)')

setup_world()
build_lights()
animate_one_tube_flicker()

# ----------------------------------------------------------------------------
# CAMERA — ONE continuous move, fixed 35 mm lens, eye height → near the lit dryer.
# Camera + aim are evaluated analytically every frame and keyed LINEAR (no speed spikes).
# ----------------------------------------------------------------------------
CAM_LENS_MM = 35.0
CAM_FSTOP = 3.2
CAM_START = Vector((0.15, -1.05, 1.60))
CAM_END = Vector((0.70, 6.85, 1.56))

def camera_state(f):
    u = (f - FRAME_START) / float(FRAME_END - FRAME_START)
    ss = u*u*(3.0 - 2.0*u)
    C = Vector((0.15 + 0.55*ss,
                -1.05 + 7.90*(0.5 - 0.5*math.cos(math.pi*u)),
                1.60 - 0.04*u))
    T = Vector((-0.05 + 2.07*ss,
                5.40 + 1.80*u + 0.85*math.sin(math.pi*u),
                0.80 + 1.04*(ss**0.60)))
    fd = 5.60 - 4.205*(u*u)         # gentle focus pull toward the glowing dryer; lens never changes
    return C, T, fd

def build_camera():
    cd = bpy.data.cameras.new('CAM_35mm_data')
    cd.lens = CAM_LENS_MM; cd.lens_unit = 'MILLIMETERS'
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0
    cd.clip_start = 0.12; cd.clip_end = 160.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = CAM_FSTOP
    cd.dof.focus_distance = 5.60
    cam = bpy.data.objects.new('CAM_35mm_OneShot', cd)
    link(cam, COL_CAM)
    SCENE.camera = cam

    aim = bpy.data.objects.new('CTL_CameraAim', None)
    aim.empty_display_type = 'PLAIN_AXES'; aim.empty_display_size = 0.4
    link(aim, COL_CAM)
    cam_data_target = aim
    track = cam.constraints.new(type='TRACK_TO')
    track.target = aim
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    for f in range(FRAME_START, FRAME_END + 1):
        C, T, fd = camera_state(f)
        cam.location = C; aim.location = T; cd.dof.focus_distance = fd
        cam.keyframe_insert('location', frame=f)
        aim.keyframe_insert('location', frame=f)
        cd.keyframe_insert('dof.focus_distance', frame=f)
    linearize(cam); linearize(aim); linearize(cd)
    print('[laundromat] Camera built: 35 mm, f/3.2, single move (gentle tilt-up and pan to face the lit dryer window)')
    for f in (1, 60, 100, 120, 160, 200, 240):
        C, T, fd = camera_state(f)
        print(f'  f{f}: cam=({C.x:.3f},{C.y:.3f},{C.z:.3f}) aim=({T.x:.3f},{T.y:.3f},{T.z:.3f}) focus={fd:.2f} m')

build_camera()

# ----------------------------------------------------------------------------
# RENDER SETTINGS + headless output
# ----------------------------------------------------------------------------
FINAL_CYCLES_SAMPLES = 40
PREVIEW_CYCLES_SAMPLES = 24
EXPOSURE = 0.25

def resolve_engine(prefer='cycles'):
    # RNA enum_items does not reliably list add-on engines in headless factory-startup builds;
    # probe by assigning the engine directly instead.
    want = (prefer or 'cycles').lower()
    if want == 'eevee':
        for name in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
            try:
                SCENE.render.engine = name
                return name
            except TypeError:
                pass
        return SCENE.render.engine
    try:
        SCENE.render.engine = 'CYCLES'
        return 'CYCLES'
    except TypeError as exc:
        print('[laundromat] Cycles unavailable, falling back to EEVEE:', exc)
        for name in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
            try:
                SCENE.render.engine = name
                return name
            except TypeError:
                pass
        return SCENE.render.engine

def setup_cycles(device_cpu=True, samples=24):
    c = SCENE.cycles
    if not device_cpu:
        try:
            prefs = bpy.context.preferences.addons.get('cycles')
            cp = prefs.preferences if prefs else None
            if cp is not None:
                cp.compute_device_type = 'METAL'
                cp.refresh_devices()
                for d in cp.devices:
                    d.use = (d.type == 'METAL')
        except Exception as exc:
            print('[laundromat] GPU device setup failed; falling back to CPU:', exc)
            device_cpu = True
    c.device = 'CPU' if device_cpu else 'GPU'
    c.samples = int(samples)
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.018
    c.adaptive_min_samples = max(6, int(samples * 0.25))
    c.use_denoising = True
    try: c.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    try:
        c.denoising_prefilter = 'ACCURATE'
        c.denoising_quality = 'HIGH'
    except Exception: pass
    c.max_bounces = 8
    c.diffuse_bounces = 4
    c.glossy_bounces = 4
    c.transmission_bounces = 8
    c.transparent_max_bounces = 12
    c.sample_clamp_indirect = 10.0
    try: c.caustics_reflective = False; c.caustics_refractive = False
    except Exception: pass
    SCENE.render.use_persistent_data = True
    SCENE.render.threads_mode = 'AUTO'

def setup_eevee(samples=48):
    e = SCENE.eevee
    if hasattr(e, 'taa_render_samples'): e.taa_render_samples = samples
    if hasattr(e, 'use_raytracing'): e.use_raytracing = True
    if hasattr(e, 'use_fast_gi'): e.use_fast_gi = True
    if hasattr(e, 'use_shadows'): e.use_shadows = True
    e.shadow_ray_count = 2; e.shadow_step_count = 8
    try: e.shadow_pool_size = '1024'
    except Exception as exc: print('[laundromat] shadow pool set failed:', exc)
    try: e.gi_irradiance_pool_size = '64'
    except Exception: pass
    e.volumetric_tile_size = '4'; e.volumetric_samples = 64
    try: MATS['MAT_WindowGlass'].surface_render_method = 'DITHERED'
    except Exception: pass

def configure_render(engine_arg=None, samples=24, scale=100, motion_blur=False, use_gpu=False):
    r = SCENE.render
    r.resolution_x = RES_X; r.resolution_y = RES_Y
    r.resolution_percentage = int(scale)
    r.fps = FPS; r.fps_base = 1.0
    r.pixel_aspect_x = 1.0; r.pixel_aspect_y = 1.0
    r.filter_size = 1.20
    SCENE.frame_start = FRAME_START; SCENE.frame_end = FRAME_END
    engine_arg = (engine_arg or 'eevee').lower()
    eng = resolve_engine(engine_arg)
    r.engine = eng
    if eng == 'CYCLES':
        setup_cycles(device_cpu=not use_gpu, samples=samples)
    else:
        setup_eevee(samples=max(32, samples))
        try: SCENE.eevee.use_volumetric_shadows = True
        except Exception: pass
    # Color management: AgX gives clean highlight roll-off for warm fluorescent tubes and cool street bulbs.
    SCENE.display_settings.display_device = 'sRGB'
    vs = SCENE.view_settings
    vs.view_transform = 'AgX'
    for lk in ('AgX - Medium High Contrast', 'Medium High Contrast', 'None'):
        try:
            vs.look = lk; break
        except Exception: continue
    vs.exposure = EXPOSURE
    vs.gamma = 1.0
    vs.use_curve_mapping = False
    # Optional restrained motion blur (shutter fraction of one frame at 24 fps)
    r.use_motion_blur = bool(motion_blur)
    r.motion_blur_shutter = 0.32
    if eng != 'CYCLES' and motion_blur:
        try: SCENE.eevee.motion_blur_steps = 1
        except Exception: pass
    # (Blender 5.3 removed the legacy simulation-fps toggle; frame range above governs timing.)

def save_blend(path):
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
        print('[laundromat] Saved blend:', path)
    except Exception as exc:
        print('[laundromat] Blend save failed:', exc)

def render_preview_stills(frames, tag, outdir):
    os.makedirs(outdir, exist_ok=True)
    r = SCENE.render
    try: r.image_settings.media_type = 'IMAGE'
    except Exception: pass
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 25
    for f in frames:
        SCENE.frame_set(f)
        path = os.path.join(outdir, f'preview_{tag}_{int(f):04d}.png')
        r.filepath = path
        t0 = time.time()
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        print(f'[laundromat] rendered preview f{f:04d} -> {path} ({time.time()-t0:.1f}s)')

def render_mp4(outdir):
    os.makedirs(outdir, exist_ok=True)
    r = SCENE.render
    # Blender 5.x first switches the output media type; only then FFMPEG is accepted as a file format.
    try:
        r.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    r.image_settings.file_format = 'FFMPEG'
    r.image_settings.color_mode = 'RGB'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'HIGH'
    r.ffmpeg.ffmpeg_preset = 'GOOD'
    r.ffmpeg.gopsize = 12
    r.ffmpeg.audio_codec = 'NONE'
    try:
        r.ffmpeg.use_max_b_frames = True; r.ffmpeg.max_b_frames = 2
    except Exception:
        pass
    movie_path = os.path.join(outdir, 'laundromat.mp4')
    r.filepath = movie_path
    r.use_file_extension = True
    save_blend(os.path.join(BASE_DIR, 'laundromat.blend'))
    SCENE.frame_set(FRAME_START)
    t0 = time.time()
    print('[laundromat] Starting MP4 animation render: 240 frames, 24 fps, 1920x1080 ->', movie_path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(animation=True)
    print(f'[laundromat] MP4 render completed in {time.time()-t0:.1f}s -> {movie_path}')

# ----------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------
os.makedirs(OUT_DIR, exist_ok=True)
print('[laundromat] Scene object count:', len(bpy.data.objects), 'materials:', len(bpy.data.materials), 'curves:', len(bpy.data.curves))

if CFG['do_preview']:
    configure_render(engine_arg=CFG['engine'] or 'eevee', samples=CFG['samples'] or PREVIEW_CYCLES_SAMPLES,
                     scale=CFG['scale'],
                     motion_blur=(True if CFG['motion_blur'] is None else bool(CFG['motion_blur'])),
                     use_gpu=CFG['gpu'])
    save_blend(os.path.join(BASE_DIR, 'laundromat.blend'))
    render_preview_stills(CFG['frames'], CFG['tag'], OUT_DIR)
elif CFG['do_mp4']:
    configure_render(engine_arg=CFG['engine'] or 'eevee', samples=CFG['samples'] or FINAL_CYCLES_SAMPLES,
                     scale=CFG['scale'],
                     motion_blur=(True if CFG['motion_blur'] is None else bool(CFG['motion_blur'])),
                     use_gpu=CFG['gpu'])
    render_mp4(OUT_DIR)
else:
    configure_render(engine_arg=CFG['engine'] or 'eevee', samples=CFG['samples'] or FINAL_CYCLES_SAMPLES,
                     scale=CFG['scale'],
                     motion_blur=(True if CFG['motion_blur'] is None else bool(CFG['motion_blur'])),
                     use_gpu=CFG['gpu'])
    save_blend(os.path.join(BASE_DIR, 'laundromat.blend'))
    print('[laundromat] Scene built (EEVEE default). Add --preview --frames 1,120,240 or --render-mp4 after the script.')

# @@END_PARTS@@
