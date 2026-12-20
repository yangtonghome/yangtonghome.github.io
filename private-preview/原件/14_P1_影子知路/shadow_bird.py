#!/usr/bin/env python3
"""
SHADOW BIRD / 影子知路  —  a 12 s, 16:9, 24 fps Blender Cycles one-take.

A fixed camera looks over a dark walnut table scattered with 274 suspended black
paper shards.  A single bare bulb on a brass swing arm turns slowly around the
table's left side; its raking point light casts all 274 shards onto a plaster wall.
At frame 134 the light stands at exactly theta=180 deg, and every shard lies on its
own light-to-wall projection ray, so the union of the actual wall shadows is a
spread-winged bird silhouette (body, raised wings, feather fringe, fanned tail,
head and beak).  No wall texture, emissive bird layer or hidden bird object exists.

Projection geometry (alignment frame):
    q_i = L0 + u_i * (P_i - L0)                  (physical slab vertices, 3D)
    P_i                                         (wall cell polygon vertices)
    W_y = 2.25, L0 = (-1.40, 0.35, 1.52)
   If the back face of a thin slab occupies q_i, the ray from L0 through it hits the
wall exactly at P_i.  The slab is a closed 0.8 mm slab; both faces project to the
same wall cell from L0.  The cells are clipped-Voronoi pieces of a hand-designed
bird outline, grouped into wing sails, feather blades, torso, head, beak and tail.

Timeline (288 frames = 12.0 s @ 24 fps):
   frames   1..134 : bulb theta 152 deg -> 180 deg; shards flutter/twist around their
                     alignment centres and settle; wall shadows gather into the bird.
   frame    134    : exact projection alignment; bird silhouette complete.
   frames 134..288 : bulb theta 180 -> 220 deg; shards spin outward in-plane and slip
                     into a looser, nearer cloud; wall shadows shear and scatter, and
                     the bird disintegrates.  Camera never moves or cuts.

CLI:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python shadow_bird.py -- --mode all --outdir deliverables

Modes: build | preview | stills | animation | all
Defaults: preview 960x540 / 24 spp; deliverable stills 1920x1080 / 64 spp (OIDN);
MP4 animation 1280x720 / 16 spp (denoise off for throughput) -> H.264 24 fps, YUV 4:2:0.
Blender 5.3.1 in this environment exposes no usable FFMPEG file_format; animation mode therefore
writes PNG frames and invokes an external ffmpeg executable (static imageio_ffmpeg binary found
automatically or supplied with --ffmpeg PATH). If ffmpeg is unavailable, PNG frames remain.
"""

import bpy
import bmesh
import math
import random
import json
import os
import sys
import time
from mathutils import Vector, Matrix

# -----------------------------------------------------------------------------
# 1. CLI + scene constants
# -----------------------------------------------------------------------------
def parse_cli():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    here = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    opt = {
        'mode': 'all',
        'outdir': os.path.join(here, 'deliverables'),
        'width': None, 'height': None,
        'samples': None, 'anim_samples': None,
        'anim_width': None, 'anim_height': None, 'anim_denoise': None,
        'frames': '60,134,225,288',
        'anim_start': '', 'anim_end': '',
        'ffmpeg': '',
    }
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith('--'):
            key = a[2:]; val = argv[i+1] if i+1 < len(argv) else ''
            if key in opt: opt[key] = val
            i += 2
        else: i += 1
    mode = str(opt['mode']).lower(); opt['mode'] = mode
    # Still images: preview 960x540, deliverable stills 1920x1080 at 64 spp (denoised).
    opt['width'] = int(opt['width']) if opt['width'] else (960 if mode == 'preview' else RES_X)
    opt['height'] = int(opt['height']) if opt['height'] else (540 if mode == 'preview' else RES_Y)
    opt['samples'] = int(opt['samples']) if opt['samples'] else (24 if mode == 'preview' else 64)
    # Animation: 1280x720, 16 spp, denoise off by default (fast, clean at this scale).
    opt['anim_width'] = int(opt['anim_width']) if opt['anim_width'] else 1280
    opt['anim_height'] = int(opt['anim_height']) if opt['anim_height'] else 720
    opt['anim_samples'] = int(opt['anim_samples']) if opt['anim_samples'] else 16
    opt['anim_denoise'] = int(opt['anim_denoise']) if opt['anim_denoise'] is not None else 0
    return opt

RES_X, RES_Y = 1920, 1080
FPS = 24
FRAME_START, FRAME_END = 1, 288
FRAME_ALIGN = 134
FRAME_BEFORE = 60
FRAME_AFTER = 225

CAM_C = (0.70, -4.60, 1.85)
CAM_T = (0.35, 1.25, 1.55)
LENS_MM = 35.0
SENSOR_W = 36.0

WALL_Y = 2.25
WALL_X0, WALL_X1 = -4.60, 4.60
WALL_Z0, WALL_Z1 = 0.0, 3.85

LAMP_Z = 1.52
LAMP_PIVOT = (-0.85, 0.35)
LAMP_RADIUS = 0.55
THETA_START, THETA_ALIGN, THETA_END = 152.0, 180.0, 220.0
L0 = (LAMP_PIVOT[0] + LAMP_RADIUS * math.cos(math.pi), LAMP_PIVOT[1] + LAMP_RADIUS * math.sin(math.pi), LAMP_Z)

BIRD_CX, BIRD_CZ, BIRD_SCALE = 1.45, 1.82, 1.0
FLOCK_SCREEN_CAP = 0.360      # keeps the visible flock left of the wall-shadow field at alignment
U_MIN, U_MAX = 0.30, 0.92
SLAB_THICKNESS = 0.0008

TABLE_TOP = 0.80
TABLE_X0, TABLE_X1 = -1.15, 1.30
TABLE_Y0, TABLE_Y1 = -0.55, 1.44

LIGHT_WATTS = 300.0
LIGHT_COLOR = (1.0, 0.66, 0.40)
BLOOM_EMISSION_STRENGTH = 8.0

# -----------------------------------------------------------------------------
# 2. Bird geometry: 274 shard footprints (cut-paper eagle with spread wings)
# -----------------------------------------------------------------------------
def leaf_blade(base, tip, width=0.09, bulge=0.48):
    bx, by = base; tx, ty = tip
    dx, dy = tx - bx, ty - by; L = math.hypot(dx, dy)
    nx, ny = -dy / L * width, dx / L * width
    mx, my = bx + dx * bulge, by + dy * bulge
    b0 = (bx + dx * 0.06, by + dy * 0.06)
    return [(b0[0] - nx * 0.62, b0[1] - ny * 0.62), (mx - nx, my - ny), (tx, ty), (mx + nx, my + ny), (b0[0] + nx * 0.62, b0[1] + ny * 0.62)]

def poly_area(poly):
    s = 0.0; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * s

def ccw(poly):
    return list(poly) if poly_area(poly) > 0 else list(reversed(poly))

def poly_centroid(poly):
    A = poly_area(poly); cx = cy = 0.0; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        cr = x1 * y2 - x2 * y1
        cx += (x1 + x2) * cr; cy += (y1 + y2) * cr
    return (cx / (6.0 * A), cy / (6.0 * A))

def bird_pieces():
    # right-wing sail: a raised crescent; mirrored for the left wing
    r_sail = [(0.16, 0.34), (0.42, 0.48), (0.72, 0.62), (1.04, 0.73), (1.34, 0.80), (1.22, 0.60), (0.98, 0.48), (0.70, 0.32), (0.46, 0.22), (0.22, 0.18)]
    r_fringe = [
        leaf_blade((0.21, 0.18), (0.34, -0.24), 0.10),
        leaf_blade((0.32, 0.22), (0.55, -0.18), 0.11),
        leaf_blade((0.42, 0.25), (0.77, -0.09), 0.12),
        leaf_blade((0.55, 0.30), (0.98, 0.04), 0.12),
        leaf_blade((0.68, 0.36), (1.18, 0.18), 0.11),
        leaf_blade((0.82, 0.44), (1.34, 0.35), 0.10),
        leaf_blade((0.94, 0.52), (1.44, 0.55), 0.09),
    ]
    r_tips = [
        leaf_blade((1.06, 0.72), (1.32, 0.93), 0.07),
        leaf_blade((1.18, 0.76), (1.50, 0.78), 0.07),
        leaf_blade((1.09, 0.65), (1.40, 0.40), 0.07),
    ]
    tail_tips = [(0,-1.12),(0.24,-1.03),(-0.24,-1.03),(0.48,-0.90),(-0.48,-0.90),(0.68,-0.74),(-0.68,-0.74),(0.12,-1.14),(-0.12,-1.14)]
    tail = [leaf_blade((0.0, -0.30), tip, 0.11) for tip in tail_tips]
    body = [(-.18,.30),(-.27,.13),(-.30,-.10),(-.22,-.33),(-.10,-.50),(0,-.57),(.10,-.50),(.22,-.33),(.30,-.10),(.27,.13),(.18,.30)]
    neck_head = [(-.12,.29),(-.17,.45),(-.15,.62),(-.07,.78),(.04,.85),(.16,.83),(.23,.74),(.26,.63),(.19,.55),(.14,.40),(.08,.27)]
    beak = [(.20,.68),(.44,.64),(.19,.56)]
    # shoulder caps close any hairline gaps between head, torso and wing roots
    capR = [(0.06,0.28),(0.13,0.36),(0.27,0.36),(0.40,0.30),(0.40,0.18),(0.28,0.10),(0.12,0.12)]
    capL = [(-x, y) for x, y in capR]
    pieces = []
    pieces += [('body', ccw(body), 'body', 40), ('head', ccw(neck_head), 'head', 14), ('beak', ccw(beak), 'head', 2)]
    for p in tail: pieces.append(('tail', ccw(p), 'tail', 4))
    right_wing = [('sail', ccw(r_sail), 'wing', 42)]
    for p in r_fringe: right_wing.append(('fringe', ccw(p), 'wing', 5))
    for p in r_tips: right_wing.append(('tip', ccw(p), 'wing', 2))
    pieces += right_wing
    for nm, p, reg, n in right_wing:
        pieces.append((nm + 'L', ccw([(-x, y) for x, y in p]), reg, n))
    pieces.append(('cap', ccw(capR), 'joint', 8))
    pieces.append(('capL', ccw(capL), 'joint', 8))
    return pieces   # 274 Voronoi sites total -> 274 visible black shards

def sample_in_convex(poly, rng):
    tris = []; total = 0.0
    for i in range(1, len(poly) - 1):
        a = poly_area([poly[0], poly[i], poly[i + 1]])
        if a > 0: tris.append((poly[0], poly[i], poly[i + 1], a)); total += a
    r = rng.random() * total; acc = 0.0; chosen = tris[-1]
    for tr in tris:
        acc += tr[3]
        if r <= acc: chosen = tr; break
    u = rng.random(); v = rng.random()
    if u + v > 1: u = 1 - u; v = 1 - v
    a, b, c, _ = chosen; w = 1 - u - v
    return (w * a[0] + u * b[0] + v * c[0], w * a[1] + u * b[1] + v * c[1])

def clip_halfplane(poly, mx, my, nx, ny):
    out = []; n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        da = (a[0] - mx) * nx + (a[1] - my) * ny
        db = (b[0] - mx) * nx + (b[1] - my) * ny
        if da <= 1e-10: out.append(a)
        if (da > 1e-10 and db < -1e-10) or (da < -1e-10 and db > 1e-10):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    res = []
    for p in out:
        if not res or abs(p[0] - res[-1][0]) + abs(p[1] - res[-1][1]) > 1e-8: res.append(p)
    if len(res) > 1 and abs(res[0][0] - res[-1][0]) + abs(res[0][1] - res[-1][1]) < 1e-8: res.pop()
    return res

def voronoi_cells(poly, count, rng, minsep=0.045):
    sites = []; tries = 0
    while len(sites) < count and tries < count * 80:
        p = sample_in_convex(poly, rng); tries += 1
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= minsep for q in sites): sites.append(p)
    while len(sites) < count: sites.append(sample_in_convex(poly, rng))
    cells = []
    for i, (sx, sy) in enumerate(sites):
        cell = list(poly)
        for j, (qx, qy) in enumerate(sites):
            if j == i: continue
            cell = clip_halfplane(cell, (sx + qx) * 0.5, (sy + qy) * 0.5, qx - sx, qy - sy)
            if len(cell) < 3: break
        if len(cell) >= 3:
            A = poly_area(cell)
            if A > 1e-7:
                cells.append({'site': (sx, sy), 'poly': cell, 'area': A, 'centroid': poly_centroid(cell)})
    return cells

def build_bird_cells(seed=20261220):
    rng = random.Random(seed); cells = []; deficit = 0.0
    for pi, (nm, poly, reg, nsites) in enumerate(bird_pieces()):
        sub = voronoi_cells(poly, nsites, rng)
        deficit += abs(poly_area(poly) - sum(c['area'] for c in sub))
        for c in sub:
            c.update({'piece_idx': pi, 'piece': nm, 'region': reg})
        cells += sub
    return cells, deficit

# -----------------------------------------------------------------------------
# 3. Optics: camera, lamp arc, depth assignment, projection shadows
# -----------------------------------------------------------------------------
def theta_at(frame):
    """152 -> 180 at frame 134 -> 220, with smooth velocity at start, alignment and end."""
    if frame <= FRAME_ALIGN:
        t = max(0.0, min(1.0, (frame - FRAME_START) / (FRAME_ALIGN - FRAME_START)))
        return THETA_START + (THETA_ALIGN - THETA_START) * (t * t * (3.0 - 2.0 * t))
    t = max(0.0, min(1.0, (frame - FRAME_ALIGN) / (FRAME_END - FRAME_ALIGN)))
    return THETA_ALIGN + (THETA_END - THETA_ALIGN) * (t * t * (3.0 - 2.0 * t))

def lamp_at(theta_deg):
    th = math.radians(theta_deg)
    return (LAMP_PIVOT[0] + LAMP_RADIUS * math.cos(th), LAMP_PIVOT[1] + LAMP_RADIUS * math.sin(th), LAMP_Z)

def camera_model(res_x, res_y):
    cx, cy, cz = CAM_C; tx, ty, tz = CAM_T
    dx, dy, dz = tx - cx, ty - cy, tz - cz
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    fwd = (dx / n, dy / n, dz / n)
    rx, ry = fwd[1], -fwd[0]; rl = math.hypot(rx, ry)
    right = (rx / rl, ry / rl, 0.0)
    up = (right[1]*fwd[2] - right[2]*fwd[1], right[2]*fwd[0] - right[0]*fwd[2], right[0]*fwd[1] - right[1]*fwd[0])
    sensor_h = SENSOR_W * res_y / res_x
    return {'C': CAM_C, 'forward': fwd, 'right': right, 'up': up, 'sw': SENSOR_W, 'sh': sensor_h, 'lens': LENS_MM}

CAMERA = camera_model(RES_X, RES_Y)

def screen_xy(P):
    c = CAMERA['C']; fwd = CAMERA['forward']; right = CAMERA['right']; up = CAMERA['up']
    v = (P[0]-c[0], P[1]-c[1], P[2]-c[2])
    d = v[0]*fwd[0] + v[1]*fwd[1] + v[2]*fwd[2]
    xr = v[0]*right[0] + v[1]*right[1] + v[2]*right[2]
    yu = v[0]*up[0] + v[1]*up[1] + v[2]*up[2]
    return (0.5 + xr/d*CAMERA['lens']/CAMERA['sw'], 0.5 - yu/d*CAMERA['lens']/CAMERA['sh'], d)

def prepare_cells():
    cells, deficit = build_bird_cells()
    D = WALL_Y - L0[1]
    eps = SLAB_THICKNESS / D
    # choose depth u per shard: back face sits on its own L0->wall cone; the flake's
    # screen footprint is capped so the and the projected bird zone stay visually separate.
    rng = random.Random(9137)
    for c in cells:
        sx = BIRD_CX + BIRD_SCALE * c['centroid'][0]
        sz = BIRD_CZ + BIRD_SCALE * c['centroid'][1]
        def fx(u):
            q = (L0[0] + u*(sx - L0[0]), L0[1] + u*(WALL_Y - L0[1]), L0[2] + u*(sz - L0[2]))
            return screen_xy(q)[0]
        a, b = U_MIN, U_MAX
        if fx(a) > FLOCK_SCREEN_CAP: umax = U_MIN
        elif fx(b) <= FLOCK_SCREEN_CAP: umax = U_MAX
        else:
            for _ in range(40):
                mid = 0.5 * (a + b)
                if fx(mid) <= FLOCK_SCREEN_CAP: a = mid
                else: b = mid
            umax = a
        r = rng.random()
        u = U_MIN + (umax - U_MIN) * (r ** 1.45)  # more shards near the lamp; a few deep accents
        u = max(U_MIN, min(U_MAX, u))
        ub = u; uf = max(0.08, ub - eps)
        target = c['poly']
        Pw = [(BIRD_CX + BIRD_SCALE*x, WALL_Y, BIRD_CZ + BIRD_SCALE*y) for x, y in target]
        back = [tuple(L0[j] + ub*(p[j]-L0[j]) for j in range(3)) for p in Pw]
        front = [tuple(L0[j] + uf*(p[j]-L0[j]) for j in range(3)) for p in Pw]
        allv = front + back
        origin = tuple(sum(v[j] for v in allv) / len(allv) for j in range(3))
        c.update({
            'u': round(u, 4), 'u_max': round(umax, 4),
            'target_wall_xz': (round(sx, 4), round(sz, 4)),
            'target_vertices': Pw,
            'back_verts': back, 'front_verts': front,
            'origin_align': origin,
            'local_verts': [tuple(v[j]-origin[j] for j in range(3)) for v in allv],
            'phys_y': back[0][1],
        })
    return cells, deficit

def pose_verts(c, frame):
    """World vertices of the animated slab at a given frame."""
    b = blend_at(frame); o = c['origin_align']; nf = len(c['poly'])
    if frame <= FRAME_ALIGN:
        rx, ry, rz = 0.0, b * c['pre_spin'], 0.0
        loc = o
    else:
        rx, ry, rz = b * c['post_tilt_x'], b * c['post_spin'], b * c['post_tilt_z']
        loc = tuple(o[j] + b * c['post_drift'][j] for j in range(3))
    cx, sx = math.cos(rx), math.sin(rx); cy, sy = math.cos(ry), math.sin(ry); cz, sz = math.cos(rz), math.sin(rz)
    Rx = ((1,0,0),(0,cx,-sx),(0,sx,cx)); Ry = ((cy,0,sy),(0,1,0),(-sy,0,cy)); Rz = ((cz,-sz,0),(sz,cz,0),(0,0,1))
    def mm(A,B): return tuple(tuple(sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    M = mm(Rz, mm(Ry, Rx))
    out = []
    for r in c['local_verts']:
        w = tuple(loc[j] + sum(M[j][k]*r[k] for k in range(3)) for j in range(3))
        out.append(w)
    return out, nf

def blend_at(frame):
    if frame == FRAME_ALIGN: return 0.0
    if frame < FRAME_ALIGN:
        t = max(0.0, min(1.0, (FRAME_ALIGN - frame) / (FRAME_ALIGN - FRAME_START)))
        return t*t*(3.0 - 2.0*t)
    t = max(0.0, min(1.0, (frame - FRAME_ALIGN) / (FRAME_END - FRAME_ALIGN)))
    return t*t*(3.0 - 2.0*t)

def choreograph(cells):
    """PRE: spin in place (flutter -> settle). POST: release into a looser, nearer cloud + spin/tilt."""
    rng = random.Random(4471)
    box_x = (-0.55, 0.02); box_y = (0.85, 1.35); box_z = (1.15, 2.35)
    pts = []
    def sample():
        for _ in range(150):
            p = (rng.uniform(*box_x), rng.uniform(*box_y), rng.uniform(*box_z))
            if all((p[0]-q[0])**2 + (p[1]-q[1])**2 + (p[2]-q[2])**2 >= 0.085**2 for q in pts): return p
        return (rng.uniform(*box_x), rng.uniform(*box_y), rng.uniform(*box_z))
    for _ in range(len(cells)): pts.append(sample())
    for i, c in enumerate(cells):
        o = c['origin_align']
        c['pre_spin'] = math.radians(rng.uniform(-125, 125))
        c['post_spin'] = math.radians(rng.uniform(-152, 152))
        c['post_tilt_x'] = math.radians(rng.uniform(-13, 13))
        c['post_tilt_z'] = math.radians(rng.uniform(-13, 13))
        c['post_center'] = pts[i]
        c['post_drift'] = tuple(pts[i][j] - o[j] for j in range(3))
    return cells

def shadow_loop(loop, L):
    """Project a polygon loop from point L onto the wall plane y=WALL_Y."""
    out = []; behind = False
    for v in loop:
        den = v[1] - L[1]
        if den <= 1e-5: behind = True; continue
        k = (WALL_Y - L[1]) / den
        out.append((L[0] + k*(v[0]-L[0]), WALL_Y, L[2] + k*(v[2]-L[2])))
    return out, behind

# -----------------------------------------------------------------------------
# 4. Materials (Blender 3.6 .. 5.x safe socket helper)
# -----------------------------------------------------------------------------
def sock(node, value, *names):
    for n in names:
        s = node.inputs.get(n)
        if s is not None:
            s.default_value = value
            return True
    return False

def new_pbr(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (520, 0)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (220, 0)
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return mat, nt, b

def make_wall_mat():
    mat, nt, b = new_pbr('MAT_Wall_Aged_Plaster')
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-820, 0)
    macro = nt.nodes.new('ShaderNodeTexNoise'); macro.location = (-560, 160)
    sock(macro, 2.6, 'Scale'); sock(macro, 4.5, 'Detail'); sock(macro, 0.55, 'Roughness'); sock(macro, 0.25, 'Distortion')
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-260, 160); ramp.color_ramp.interpolation = 'EASE'
    ramp.color_ramp.elements[0].position = 0.26; ramp.color_ramp.elements[0].color = (0.43, 0.34, 0.26, 1.0)
    ramp.color_ramp.elements[1].position = 0.72; ramp.color_ramp.elements[1].color = (0.66, 0.54, 0.42, 1.0)
    nt.links.new(tc.outputs['Object'], macro.inputs['Vector'])
    nt.links.new(macro.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    fine = nt.nodes.new('ShaderNodeTexNoise'); fine.location = (-560, -250); fine.inputs['Scale'].default_value = 55.0; fine.inputs['Detail'].default_value = 4.0; fine.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], fine.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.location = (-40, -220); bump.inputs['Strength'].default_value = 0.11; bump.inputs['Distance'].default_value = 0.010
    nt.links.new(fine.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    sock(b, 0.84, 'Roughness'); sock(b, 0.28, 'Specular IOR Level', 'Specular'); sock(b, 1.47, 'IOR'); sock(b, 0.0, 'Metallic')
    return mat

def make_wood_mat(name, dark=False):
    mat, nt, b = new_pbr(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-900, 0)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-720, 0); mp.inputs['Scale'].default_value = (1.0, 22.0, 4.0)
    grain = nt.nodes.new('ShaderNodeTexNoise'); grain.location = (-470, 160); grain.inputs['Scale'].default_value = 3.4; grain.inputs['Detail'].default_value = 7.0; grain.inputs['Roughness'].default_value = 0.58; grain.inputs['Distortion'].default_value = 0.45
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-210, 160); ramp.color_ramp.interpolation = 'EASE'
    if dark:
        stops = [(0.24, (0.024, 0.017, 0.013, 1.0)), (0.5, (0.060, 0.043, 0.031, 1.0)), (0.76, (0.125, 0.087, 0.058, 1.0))]
    else:
        stops = [(0.24, (0.030, 0.014, 0.008, 1.0)), (0.5, (0.088, 0.043, 0.022, 1.0)), (0.77, (0.205, 0.100, 0.050, 1.0))]
    for i, (pos, col) in enumerate(stops):
        el = ramp.color_ramp.elements[i] if i < len(ramp.color_ramp.elements) else ramp.color_ramp.elements.new(pos)
        el.position = pos; el.color = col
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], grain.inputs['Vector'])
    nt.links.new(grain.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    # pores / micro grain bump
    fine = nt.nodes.new('ShaderNodeTexNoise'); fine.location = (-470, -220); fine.inputs['Scale'].default_value = 72.0; fine.inputs['Detail'].default_value = 3.0; fine.inputs['Roughness'].default_value = 0.55
    nt.links.new(tc.outputs['Object'], fine.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.location = (-60, -200); bump.inputs['Strength'].default_value = 0.10; bump.inputs['Distance'].default_value = 0.0025
    nt.links.new(fine.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    sock(b, 0.40 if not dark else 0.62, 'Roughness'); sock(b, 0.45 if not dark else 0.35, 'Specular IOR Level', 'Specular')
    sock(b, 0.0, 'Metallic'); sock(b, 1.48, 'IOR')
    sock(b, 0.12 if not dark else 0.0, 'Coat Weight', 'Clearcoat'); sock(b, 0.18, 'Coat Roughness', 'Clearcoat Roughness')
    return mat

def make_brass_mat():
    mat, nt, b = new_pbr('MAT_Brass_Aged')
    sock(b, (0.82, 0.62, 0.32, 1.0), 'Base Color'); sock(b, 1.0, 'Metallic')
    sock(b, 0.27, 'Roughness'); sock(b, 0.50, 'Anisotropic'); sock(b, 0.45, 'Specular IOR Level', 'Specular')
    # light patina variation
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-500, 0)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.location = (-300, 0); n.inputs['Scale'].default_value = 14.0; n.inputs['Detail'].default_value = 3.0
    mapr = nt.nodes.new('ShaderNodeMapRange'); mapr.location = (-80, 0); mapr.inputs['From Min'].default_value = 0.25; mapr.inputs['From Max'].default_value = 0.75; mapr.inputs['To Min'].default_value = 0.20; mapr.inputs['To Max'].default_value = 0.36
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], mapr.inputs['Value']); nt.links.new(mapr.outputs['Result'], b.inputs['Roughness'])
    return mat

def make_bakelite_mat():
    mat, nt, b = new_pbr('MAT_Bakelite_Socket')
    sock(b, (0.034, 0.027, 0.021, 1.0), 'Base Color'); sock(b, 0.0, 'Metallic'); sock(b, 0.46, 'Roughness'); sock(b, 0.35, 'Specular IOR Level', 'Specular')
    return mat

def make_flake_mat():
    mat, nt, b = new_pbr('MAT_Black_Cut_Paper')
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-780, 0)
    grit = nt.nodes.new('ShaderNodeTexNoise'); grit.location = (-540, 120); grit.inputs['Scale'].default_value = 30.0; grit.inputs['Detail'].default_value = 4.0; grit.inputs['Roughness'].default_value = 0.55
    nt.links.new(tc.outputs['Object'], grit.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-270, 120); ramp.color_ramp.interpolation = 'EASE'
    ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[0].color = (0.010, 0.009, 0.010, 1.0)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.027, 0.021, 0.017, 1.0)
    nt.links.new(grit.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-260, -80); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 1.0; mr.inputs['To Min'].default_value = 0.30; mr.inputs['To Max'].default_value = 0.52
    nt.links.new(grit.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.location = (-20, -220); bump.inputs['Strength'].default_value = 0.06; bump.inputs['Distance'].default_value = 0.0008
    nt.links.new(grit.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    sock(b, 0.0, 'Metallic'); sock(b, 1.45, 'IOR'); sock(b, 0.42, 'Specular IOR Level', 'Specular')
    return mat

def make_bulb_mat():
    """Glowing bare bulb surface.  The bulb object is made camera-visible only via Cycles
    ray-visibility flags, so it never blocks or perturbs the point light's shadow rays."""
    mat = bpy.data.materials.new('MAT_Bare_Bulb_Glow'); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (500, 0)
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (-120, 80); em.inputs['Color'].default_value = (1.0, 0.70, 0.43, 1.0); em.inputs['Strength'].default_value = BLOOM_EMISSION_STRENGTH
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return mat

# -----------------------------------------------------------------------------
# 5. Mesh helpers and scene construction
# -----------------------------------------------------------------------------
def ensure_col(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def add_obj(obj, col):
    col.objects.link(obj); return obj

def mesh_from_bmesh(name, bm, mat=None, smooth=False):
    me = bpy.data.meshes.new(name + '_Mesh')
    bm.to_mesh(me); bm.free(); me.update()
    if len(me.polygons): me.polygons.foreach_set('use_smooth', [bool(smooth)] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    if mat is not None: me.materials.append(mat)
    return ob

def make_plane(name, verts, face, mat, col):
    me = bpy.data.meshes.new(name + '_Mesh')
    me.from_pydata(verts, [], [face]); me.update()
    ob = bpy.data.objects.new(name, me); me.materials.append(mat); add_obj(ob, col)
    return ob

def make_box(name, sx, sy, sz, bevel=0.0, seg=3, mat=None, col=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, affect='EDGES', clamp_overlap=True, profile=0.5)
    bm.normal_update()
    ob = mesh_from_bmesh(name, bm, mat, smooth=(bevel > 0))
    if bevel > 0:
        wn = ob.modifiers.new('WeightedNormals', 'WEIGHTED_NORMAL')
        try: wn.keep_sharp = True
        except Exception: pass
    add_obj(ob, col)
    return ob

def make_cylinder(name, r1, r2, depth, seg=32, mat=None, col=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    bm.normal_update()
    ob = mesh_from_bmesh(name, bm, mat, smooth=True)
    add_obj(ob, col)
    return ob

def make_sphere(name, radius, mat=None, col=None, subdiv=3):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bm.normal_update()
    ob = mesh_from_bmesh(name, bm, mat, smooth=True)
    add_obj(ob, col)
    return ob

def make_ring(name, major, minor, mat=None, col=None):
    # simple torus for a tiny brass collar (optional detail)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, radius=major, segments=40)
    # not needed; skip complex torus
    return None

def make_torus(name, major, minor, mat=None, col=None, seg=40, ring=10):
    verts = []; faces = []
    for i in range(seg):
        a = 2.0*math.pi*i/seg; ca, sa = math.cos(a), math.sin(a)
        for k in range(ring):
            b = 2.0*math.pi*k/ring; cb, sb = math.cos(b), math.sin(b)
            verts.append(((major + minor*cb)*ca, (major + minor*cb)*sa, minor*sb))
    for i in range(seg):
        for k in range(ring):
            i2 = (i+1)%seg; k2 = (k+1)%ring
            faces.append((i*ring+k, i*ring+k2, i2*ring+k2, i2*ring+k))
    me = bpy.data.meshes.new(name + '_Mesh'); me.from_pydata(verts, [], faces); me.update()
    if len(me.polygons): me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    ob = bpy.data.objects.new(name, me);
    if mat is not None: me.materials.append(mat)
    add_obj(ob, col); return ob

def build_scene(opt):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1.0
    scene.render.fps = FPS; scene.render.fps_base = 1.0
    scene.frame_start = FRAME_START; scene.frame_end = FRAME_END
    scene.frame_current = FRAME_START
    scene.render.resolution_x = opt['width']; scene.render.resolution_y = opt['height']; scene.render.resolution_percentage = 100
    scene.render.engine = 'CYCLES'
    scene.render.use_file_extension = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 20
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.display_settings.display_device = 'sRGB'

    cyc = scene.cycles
    cyc.device = 'GPU'
    cyc.samples = opt['samples']
    cyc.use_adaptive_sampling = True; cyc.adaptive_threshold = 0.015; cyc.adaptive_min_samples = 12
    cyc.use_denoising = True; cyc.denoiser = 'OPENIMAGEDENOISE'; cyc.denoising_prefilter = 'ACCURATE'
    try: cyc.denoising_use_gpu = True
    except Exception: pass
    try: cyc.denoising_quality = 'HIGH'
    except Exception: pass
    cyc.max_bounces = 5; cyc.diffuse_bounces = 3; cyc.glossy_bounces = 2; cyc.transmission_bounces = 4; cyc.transparent_max_bounces = 8
    cyc.use_light_tree = False; cyc.use_fast_gi = False
    cyc.caustics_reflective = False; cyc.caustics_refractive = False
    cyc.sample_clamp_indirect = 8.0
    try: cyc.use_camera_cull = False
    except Exception: pass

    # collections
    col_stage = ensure_col('00_STAGE'); col_props = ensure_col('01_PROPS'); col_flakes = ensure_col('02_FLAKES')
    col_lamp = ensure_col('03_LAMP_RIG'); col_cam = ensure_col('04_CAMERA_AND_LIGHTS')

    # materials
    mat_wall = make_wall_mat(); mat_wood = make_wood_mat('MAT_Walnut_Table'); mat_floor = make_wood_mat('MAT_Floor_Dark_Oak', dark=True)
    mat_brass = make_brass_mat(); mat_socket = make_bakelite_mat(); mat_flake = make_flake_mat(); mat_bulb = make_bulb_mat()

    # wall plane (visible & shadow-catcher), floor plane
    wall = make_plane('STAGE_Plaster_Wall', [(WALL_X0, WALL_Y, WALL_Z0), (WALL_X1, WALL_Y, WALL_Z0), (WALL_X1, WALL_Y, WALL_Z1), (WALL_X0, WALL_Y, WALL_Z1)], (0,1,2,3), mat_wall, col_stage)
    floor = make_plane('STAGE_Dark_Floor', [(-8.0,-8.0,0.0),(8.0,-8.0,0.0),(8.0,WALL_Y,0.0),(-8.0,WALL_Y,0.0)], (0,1,2,3), mat_floor, col_stage)

    # table
    top_cx = (TABLE_X0 + TABLE_X1) * 0.5; top_cy = (TABLE_Y0 + TABLE_Y1) * 0.5
    top = make_box('PROP_Table_Top', TABLE_X1-TABLE_X0, TABLE_Y1-TABLE_Y0, 0.06, bevel=0.018, seg=3, mat=mat_wood, col=col_props)
    top.location = (top_cx, top_cy, TABLE_TOP - 0.03)
    # apron beams under the slab
    for nm, sx, sy, xc, yc in [('PROP_Table_ApronFront', 2.2, 0.08, top_cx, TABLE_Y0 + 0.10), ('PROP_Table_ApronBack', 2.2, 0.08, top_cx, TABLE_Y1 - 0.10), ('PROP_Table_ApronLeft', 0.08, 1.75, TABLE_X0 + 0.10, top_cy), ('PROP_Table_ApronRight', 0.08, 1.75, TABLE_X1 - 0.10, top_cy)]:
        ob = make_box(nm, sx, sy, 0.11, bevel=0.012, seg=2, mat=mat_wood, col=col_props); ob.location = (xc, yc, 0.688)
    # four tapered legs meeting the underside of the top slab (z=0.74)
    for nm, x, y in [('PROP_Table_Leg_FL', TABLE_X0+0.12, TABLE_Y0+0.12), ('PROP_Table_Leg_FR', TABLE_X1-0.12, TABLE_Y0+0.12), ('PROP_Table_Leg_BL', TABLE_X0+0.12, TABLE_Y1-0.12), ('PROP_Table_Leg_BR', TABLE_X1-0.12, TABLE_Y1-0.12)]:
        ob = make_cylinder(nm, 0.062, 0.048, 0.74, seg=40, mat=mat_wood, col=col_props); ob.location = (x, y, 0.37)

    # lamp stand: brass pedestal, tapered stem, spinning arm rig
    px, py = LAMP_PIVOT
    base = make_cylinder('LAMP_Brass_Base', 0.135, 0.090, 0.040, seg=52, mat=mat_brass, col=col_lamp); base.location = (px, py, TABLE_TOP + 0.020)
    collar = make_cylinder('LAMP_Stem_Collar', 0.080, 0.060, 0.050, seg=40, mat=mat_brass, col=col_lamp); collar.location = (px, py, TABLE_TOP + 0.065)
    stem = make_cylinder('LAMP_Brass_Stem', 0.045, 0.028, 0.68, seg=48, mat=mat_brass, col=col_lamp); stem.location = (px, py, 1.18)
    arm_rig = bpy.data.objects.new('CTL_Lamp_Swing_Arm', None); arm_rig.empty_display_type = 'ARROWS'; arm_rig.location = (px, py, LAMP_Z); add_obj(arm_rig, col_lamp)
    # brass pivot ball
    pivot_ball = make_sphere('LAMP_Pivot_Ball', 0.052, mat=mat_brass, col=col_lamp, subdiv=3); pivot_ball.parent = arm_rig; pivot_ball.location = (0.0, 0.0, 0.0)
    # horizontal brass arm rod along local +X
    rod = make_cylinder('LAMP_Swing_Arm_Rod', 0.017, 0.017, 0.47, seg=22, mat=mat_brass, col=col_lamp); rod.rotation_euler = (0.0, math.pi/2.0, 0.0); rod.parent = arm_rig; rod.location = (0.235, 0.0, 0.0)
    # bakelite bulb socket
    socket = make_cylinder('LAMP_Bulb_Socket', 0.045, 0.050, 0.070, seg=32, mat=mat_socket, col=col_lamp); socket.rotation_euler = (0.0, math.pi/2.0, 0.0); socket.parent = arm_rig; socket.location = (0.500, 0.0, 0.0)
    # small brass socket collar ring
    ring = make_torus('LAMP_Socket_Ring', 0.050, 0.007, mat=mat_brass, col=col_lamp, seg=32, ring=8); ring.rotation_euler = (0.0, math.pi/2.0, 0.0); ring.parent = arm_rig; ring.location = (0.465, 0.0, 0.0)
    # bare filament bulb (camera-visible glowing sphere at local x=radius)
    bulb = make_sphere('LAMP_Bare_Bulb', 0.064, mat=mat_bulb, col=col_lamp, subdiv=3); bulb.parent = arm_rig; bulb.location = (LAMP_RADIUS, 0.0, 0.0)
    # Cycles visibility: camera sees the glowing bulb; light / shadow rays ignore the bulb object
    # Lighting rig visibility: all brass stand / arm / socket meshes remain visible to the camera
    # and are shaded normally, but are ignored by light and shadow rays, so the bulb's socket and
    # boom (which sit between the bulb and the wall when the arm points left) cannot occlude the
    # point light's projection field.  The point light stays the sole shadow-casting source.
    for ob in col_lamp.objects:
        if ob.type == 'MESH':
            for attr, val in [('visible_camera', True), ('visible_diffuse', False), ('visible_glossy', False), ('visible_transmission', False), ('visible_shadow', False)]:
                try: setattr(ob, attr, val)
                except Exception: pass
    # one actual point light, co-located with the bulb; crisp, warm, tungsten
    ld = bpy.data.lights.new('LGT_Bare_Bulb_Point', 'POINT'); ld.energy = LIGHT_WATTS; ld.color = LIGHT_COLOR; ld.shadow_soft_size = 0.004; ld.use_shadow = True
    lgt = bpy.data.objects.new('LGT_Bare_Bulb_Point', ld); add_obj(lgt, col_cam); lgt.parent = arm_rig; lgt.location = (LAMP_RADIUS, 0.0, 0.0)

    # fixed camera aimed by direct look-at quaternion (never animated)
    camd = bpy.data.cameras.new('CAM_Fixed_35mm'); camd.lens = LENS_MM; camd.sensor_width = SENSOR_W; camd.sensor_fit = 'HORIZONTAL'; camd.clip_start = 0.10; camd.clip_end = 50.0
    camd.dof.use_dof = True; camd.dof.focus_distance = 6.0; camd.dof.aperture_fstop = 11.0; camd.dof.aperture_blades = 0
    cam = bpy.data.objects.new('CAM_Fixed_35mm', camd); add_obj(cam, col_cam); cam.location = CAM_C
    direction = Vector(CAM_T) - Vector(CAM_C)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam

    # ambient world fill (soft, shadowless diffuse fill; the bare bulb remains the only shadow-casting light)
    world = bpy.data.worlds.new('WORLD_ShadowStudio'); scene.world = world; world.use_nodes = True; wnt = world.node_tree; wnt.nodes.clear()
    bg = wnt.nodes.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (0.22, 0.19, 0.16, 1.0); bg.inputs['Strength'].default_value = 0.50
    wout = wnt.nodes.new('ShaderNodeOutputWorld'); wnt.links.new(bg.outputs['Background'], wout.inputs['Surface'])

    # physics of the flock: Voronoi paper shards + depth assignment + choreography
    cells, deficit = prepare_cells(); cells = choreograph(cells)
    for i, c in enumerate(cells):
        n = len(c['poly'])
        verts = c['local_verts']; front = verts[:n]; back = verts[n:]
        faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((j, j2, n + j2, n + j))
        me = bpy.data.meshes.new(f'GEO_Flake_{i:03d}_Mesh'); me.from_pydata(verts, [], faces); me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free(); me.update()
        me.materials.append(mat_flake)
        ob = bpy.data.objects.new(f'GEO_Flake_{i:03d}', me); add_obj(ob, col_flakes)
        ob.location = c['origin_align']; ob.rotation_euler = (0.0, 0.0, 0.0); ob.rotation_mode = 'XYZ'
        ob['flake_id'] = i; ob['depth_u'] = c['u']; ob['cell_area_m2'] = round(c['area'], 6); ob['column_region'] = c['region']; ob['wall_target_xz'] = [round(v, 4) for v in c['target_wall_xz']]

    # keyframing (linear between densely sampled keys keeps the alignment frame exact)
    try: bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except Exception: pass
    for f in range(FRAME_START, FRAME_END + 1):
        arm_rig.rotation_euler = (0.0, 0.0, math.radians(theta_at(f)))
        arm_rig.keyframe_insert(data_path='rotation_euler', index=2, frame=f)
    rot_keys = sorted(set(range(1, FRAME_ALIGN, 3)) | {FRAME_ALIGN} | set(range(FRAME_ALIGN + 1, FRAME_END + 1, 3)) | {FRAME_END})
    loc_keys = sorted({FRAME_START, FRAME_ALIGN} | set(range(FRAME_ALIGN + 1, FRAME_END + 1, 4)) | {FRAME_END})
    for i, c in enumerate(cells):
        ob = bpy.data.objects[f'GEO_Flake_{i:03d}']
        for f in rot_keys:
            b = blend_at(f)
            if f <= FRAME_ALIGN:
                ob.rotation_euler = (0.0, b * c['pre_spin'], 0.0)
            else:
                ob.rotation_euler = (b * c['post_tilt_x'], b * c['post_spin'], b * c['post_tilt_z'])
            ob.keyframe_insert(data_path='rotation_euler', frame=f)
        for f in loc_keys:
            if f <= FRAME_ALIGN: ob.location = c['origin_align']
            else:
                b = blend_at(f)
                ob.location = tuple(c['origin_align'][j] + b * c['post_drift'][j] for j in range(3))
            ob.keyframe_insert(data_path='location', frame=f)
    # camera never animated. Flakes all share the exact same objects that cast the wall shadows.
    scene.frame_set(FRAME_START)
    print(f'[build] objects={len(bpy.data.objects)} flakes={len(cells)} build_s={time.time()-t0:.1f} deficit={deficit:.3g}')
    return scene, cells, deficit, cam, arm_rig, lgt, bulb, wall, floor, top

# -----------------------------------------------------------------------------
# 6. Projection audit / metadata
# -----------------------------------------------------------------------------
def alignment_audit(cells, deficit):
    max_err = 0.0
    for c in cells:
        for p, q in zip(c['target_vertices'], c['back_verts']):
            s = (L0[0] + (WALL_Y - L0[1]) / (q[1] - L0[1]) * (q[0] - L0[0]), WALL_Y, L0[2] + (WALL_Y - L0[1]) / (q[1] - L0[1]) * (q[2] - L0[2]))
            err = math.sqrt((s[0]-p[0])**2 + (s[2]-p[2])**2)
            max_err = max(max_err, err)
    # screen layout at alignment
    fpts = [screen_xy(c['front_verts'][0])[:2] for c in cells]
    bpts = [screen_xy(p)[:2] for c in cells for p in c['target_vertices']]
    return {'max_backface_projection_error_m': round(max_err, 12), 'coverage_deficit_m2': deficit,
            'flock_screen_x': [round(min(p[0] for p in fpts),3), round(max(p[0] for p in fpts),3)],
            'flock_screen_y': [round(min(p[1] for p in fpts),3), round(max(p[1] for p in fpts),3)],
            'bird_screen_x': [round(min(p[0] for p in bpts),3), round(max(p[0] for p in bpts),3)],
            'bird_screen_y': [round(min(p[1] for p in bpts),3), round(max(p[1] for p in bpts),3)]}

def write_map(outdir, cells, deficit, opt):
    audit = alignment_audit(cells, deficit)
    for f in (FRAME_BEFORE, FRAME_ALIGN, FRAME_AFTER, FRAME_END):
        L = lamp_at(theta_at(f)); b = blend_at(f); bbox_fx = []; bbox_sx = []; inframe = 0; behind = 0; lo = 0
        for c in cells:
            vs, nf = pose_verts(c, f)
            for v in vs[:nf]:
                p = screen_xy(v); bbox_fx.append(p[:2])
            ok = True
            for loop in (vs[:nf], vs[nf:]):
                sh, bh = shadow_loop(loop, L)
                if bh or len(sh)<3: behind += 1; ok = False; continue
                for p in sh:
                    sp = screen_xy(p)[:2]; bbox_sx.append(sp)
                    if not (0 <= sp[0] <= 1 and 0 <= sp[1] <= 1): ok = False
            if ok: inframe += 1
        audit[f'frame_{f}'] = {
            'blend': round(b,4), 'theta_deg': round(theta_at(f),4), 'lamp': [round(v,4) for v in L],
            'flock_screen_bbox': [round(min(p[0] for p in bbox_fx),3), round(max(p[0] for p in bbox_fx),3), round(min(p[1] for p in bbox_fx),3), round(max(p[1] for p in bbox_fx),3)] if bbox_fx else None,
            'shadow_screen_bbox': [round(min(p[0] for p in bbox_sx),3), round(max(p[0] for p in bbox_sx),3), round(min(p[1] for p in bbox_sx),3), round(max(p[1] for p in bbox_sx),3)] if bbox_sx else None,
            'flakes_fully_in_frame_with_shadow': inframe, 'shadow_loops_with_lamp_side_issue': behind,
        }
    # Scene-level compliance audit: the bird is not a texture, emissive outline, or hidden model.
    flake_col = bpy.data.collections.get('02_FLAKES')
    wall_mat = bpy.data.materials.get('MAT_Wall_Aged_Plaster')
    wall_nodes = sorted({n.type for n in wall_mat.node_tree.nodes}) if wall_mat and wall_mat.use_nodes else []
    emissive_mats = []
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type in ('EMISSION', 'BSDF_EMISSION'): emissive_mats.append(m.name); break
    image_texture_nodes = 0
    for m in bpy.data.materials:
        if m.use_nodes: image_texture_nodes += sum(1 for n in m.node_tree.nodes if n.type == 'TEX_IMAGE')
    lights = [o.name for o in bpy.data.objects if o.type == 'LIGHT']
    flake_objs = sorted(o.name for o in flake_col.objects if o.type == 'MESH')
    scene_audit = {
        'flake_mesh_objects': len(flake_objs),
        'flake_objects_are_the_visible_shards': len(flake_objs) == len(cells),
        'shadow_casting_lights': lights,
        'wall_material_nodes': wall_nodes,
        'image_texture_nodes_in_all_materials': image_texture_nodes,
        'emissive_material_users': emissive_mats,
        'objects_with_bird_in_name': [o.name for o in bpy.data.objects if 'bird' in o.name.lower()],
        'wall_texture_contains_bird_image': image_texture_nodes > 0,
        'note': 'The 274 GEO_Flake_* slabs are the only objects whose silhouettes paint the bird on STAGE_Plaster_Wall; the only glowing object is LAMP_Bare_Bulb. Lamp arm/socket meshes are camera-visible only and do not participate in light transport.',
    }
    data = {
        'title': '影子知路 / Shadow Bird',
        'render_spec_used': {'still_px': [opt['width'], opt['height']], 'still_samples': opt['samples'], 'anim_px': [opt['anim_width'], opt['anim_height']], 'anim_samples': opt['anim_samples'], 'anim_denoise': bool(opt['anim_denoise'])},
        'anti_cheat_audit': scene_audit,
        'duration_seconds': round((FRAME_END - FRAME_START + 1) / FPS, 3), 'fps': FPS, 'frame_start': FRAME_START, 'frame_end': FRAME_END,
        'resolution': [RES_X, RES_Y], 'aspect': '16:9', 'engine': 'CYCLES',
        'delivery_frames': {'before': FRAME_BEFORE, 'alignment': FRAME_ALIGN, 'after': FRAME_AFTER, 'final': FRAME_END},
        'flakes': len(cells), 'visible_flakes': len(cells),
        'bird': {'wall_y': WALL_Y, 'bird_center_xz': [BIRD_CX, BIRD_CZ], 'scale': BIRD_SCALE, 'local_extent_x': [-1.5, 1.5], 'local_extent_z': [-1.14, 0.93], 'regions': {r: sum(1 for c in cells if c['region']==r) for r in ('wing','body','head','tail','joint')}},
        'optical_alignment': {
            'formula': 'q_i = L0 + u_i (P_i - L0); back-face vertices on ray L0->wall polygon P_i; slab thickness 0.0008 m',
            'lamp_at_alignment': [round(v,4) for v in L0], 'theta_alignment_deg': THETA_ALIGN,
            'flock_depth_u_range': [round(min(c['u'] for c in cells),4), round(max(c['u'] for c in cells),4)],
            'flock_screen_x_cap': FLOCK_SCREEN_CAP, 'slab_thickness_m': SLAB_THICKNESS,
        },
        'choreography': {
            'lamp_arc': {'theta_deg': [THETA_START, THETA_ALIGN, THETA_END], 'pivot_xy': list(LAMP_PIVOT), 'radius': LAMP_RADIUS, 'z': LAMP_Z},
            'echo': 'theta_at: smoothstep 152->180 over frames 1..134, then smoothstep 180->220 over 134..288; keyed every frame',
            'pre_alignment': 'in-plane spin about each shard alignment centre, blend = smoothstep((134-f)/133); zero at 134',
            'post_alignment': 'in-plane spin + small x/z tilt + drift into nearer left-source cloud, blend = smoothstep((f-134)/154); zero at 134',
            'alignment_camera': 'fixed 35 mm camera, no camera keys',
        },
        'audit': audit,
        'flakes_projection_map': []
    }
    for i, c in enumerate(cells):
        data['flakes_projection_map'].append({
            'id': i, 'piece': c['piece'], 'region': c['region'], 'area_m2': round(c['area'], 6),
            'u': c['u'], 'u_max': c['u_max'],
            'wall_target_center_xz': [round(v,4) for v in c['target_wall_xz']],
            'wall_polygon_xz': [[round(x,4), round(y,4)] for x, y in c['poly']],
            'physical_center_align': [round(v,4) for v in c['origin_align']],
            'pre_spin_deg': round(math.degrees(c['pre_spin']),2), 'post_spin_deg': round(math.degrees(c['post_spin']),2),
            'post_center': [round(v,4) for v in c['post_center']],
        })
    path = os.path.join(outdir, 'shadow_bird_projection_map.json')
    with open(path, 'w', encoding='utf-8') as fh: json.dump(data, fh, ensure_ascii=False, indent=1)
    print('[map] wrote', path)
    return data

# -----------------------------------------------------------------------------
# 7. Rendering
# -----------------------------------------------------------------------------
def setup_output(scene, width, height, samples, path, fmt='PNG'):
    scene.render.resolution_x = width; scene.render.resolution_y = height; scene.render.resolution_percentage = 100
    scene.render.fps = FPS; scene.render.fps_base = 1.0
    scene.cycles.samples = samples
    scene.render.image_settings.file_format = fmt
    scene.render.image_settings.color_mode = 'RGB'; scene.render.image_settings.color_depth = '8'; scene.render.image_settings.compression = 20
    scene.render.filepath = path

def render_still(scene, frame, path, width, height, samples):
    setup_output(scene, width, height, samples, path, 'PNG')
    scene.frame_set(frame)
    t = time.time(); bpy.ops.render.render(write_still=True)
    print(f'[still] frame {frame} -> {path} ({time.time()-t:.1f}s)'); sys.stdout.flush()

def render_animation_png(scene, frames_dir, prefix, width, height, samples, start=FRAME_START, end=FRAME_END, denoise=False):
    """Render the full animation as a PNG frame sequence (Blender 5.3.1 here has no usable FFMPEG file-format)."""
    os.makedirs(frames_dir, exist_ok=True)
    setup_output(scene, width, height, samples, os.path.join(frames_dir, prefix), 'PNG')
    scene.cycles.use_denoising = bool(denoise)
    scene.cycles.adaptive_min_samples = 8 if not denoise else 12
    scene.cycles.adaptive_threshold = 0.02 if not denoise else 0.015
    old_start, old_end = scene.frame_start, scene.frame_end
    scene.frame_start = int(start); scene.frame_end = int(end)
    scene.frame_set(int(start))
    t = time.time(); bpy.ops.render.render(animation=True)
    scene.frame_start, scene.frame_end = old_start, old_end
    print(f'[anim] PNG frames {start}-{end} -> {os.path.abspath(frames_dir)} ({time.time()-t:.1f}s)'); sys.stdout.flush()
    return frames_dir

def encode_mp4(frames_dir, prefix, start, end, fps, out_path, ffmpeg_arg=''):
    """Encode rendered PNG frames to H.264 MP4 using an external ffmpeg executable (optional)."""
    import shutil, subprocess
    candidates = []
    if ffmpeg_arg: candidates.append(ffmpeg_arg)
    w = shutil.which('ffmpeg')
    if w: candidates.append(w)
    for c in ('/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg', '/usr/bin/ffmpeg'): candidates.append(c)
    # imageio_ffmpeg ships a static ffmpeg binary under ~/Library/Python (present on this workstation).
    base = os.path.expanduser('~/Library/Python')
    if os.path.isdir(base):
        for root, dirs, files in os.walk(base):
            for fn in files:
                if fn == 'ffmpeg' or fn.startswith('ffmpeg-macos') or fn.startswith('ffmpeg-linux'):
                    candidates.append(os.path.join(root, fn))
    exe = next((c for c in candidates if c and os.path.isfile(c) and os.access(c, os.X_OK)), None)
    if not exe:
        print('[encode] no ffmpeg executable found; PNG frames are complete, encode skipped. Pass --ffmpeg PATH or run ffmpeg yourself.')
        return None
    pattern = os.path.join(frames_dir, prefix + '%04d.png')
    cmd = [exe, '-hide_banner', '-y', '-framerate', str(fps), '-start_number', str(int(start)), '-i', pattern,
           '-frames:v', str(int(end) - int(start) + 1), '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
           '-pix_fmt', 'yuv420p', '-r', str(fps), '-movflags', '+faststart', out_path]
    print('[encode]', ' '.join(cmd)); sys.stdout.flush()
    cp = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print('[encode] rc=', cp.returncode); print(cp.stdout[-1200:])
    if cp.returncode != 0: return None
    return out_path

def render_selected_preview(scene, frames, outdir, width, height, samples):
    pdir = os.path.join(outdir, f'preview_{width}x{height}_{samples}spp')
    os.makedirs(pdir, exist_ok=True)
    for f in frames:
        render_still(scene, f, os.path.join(pdir, f'preview_f{f:03d}.png'), width, height, samples)

def main():
    opt = parse_cli(); outdir = opt['outdir']; os.makedirs(outdir, exist_ok=True)
    mode = opt['mode']
    if mode == 'preview': os.makedirs(outdir, exist_ok=True)
    scene, cells, deficit, cam, arm_rig, lgt, bulb, wall, floor, top = build_scene(opt)
    if mode in ('build', 'preview', 'stills', 'animation', 'all'):
        write_map(outdir, cells, deficit, opt)
        if mode != 'preview':
            blend_path = os.path.join(outdir, 'shadow_bird.blend')
            scene.frame_set(FRAME_ALIGN)
            bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
            print('[blend]', blend_path); sys.stdout.flush()
    if mode == 'build': return
    if mode == 'preview':
        frames = [int(x) for x in str(opt['frames']).split(',') if x.strip()]
        render_selected_preview(scene, frames, outdir, opt['width'], opt['height'], opt['samples']); return
    if mode in ('stills', 'all'):
        still_dir = os.path.join(outdir, 'frames'); os.makedirs(still_dir, exist_ok=True)
        stills = {'before': FRAME_BEFORE, 'alignment': FRAME_ALIGN, 'after': FRAME_AFTER, 'final': FRAME_END}
        for label, f in stills.items():
            render_still(scene, f, os.path.join(still_dir, f'{label}_f{f:03d}.png'), opt['width'], opt['height'], opt['samples'])
        scene.frame_set(FRAME_ALIGN)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, 'shadow_bird.blend'), compress=True)
    if mode in ('animation', 'all'):
        a_start = int(opt['anim_start']) if opt['anim_start'] else FRAME_START
        a_end = int(opt['anim_end']) if opt['anim_end'] else FRAME_END
        frames_dir = os.path.join(outdir, 'animation_frames')
        render_animation_png(scene, frames_dir, 'snb_', opt['anim_width'], opt['anim_height'],
                             opt['anim_samples'], a_start, a_end, denoise=bool(opt['anim_denoise']))
        full_run = (a_start == FRAME_START and a_end == FRAME_END)
        mp4_name = 'shadow_bird_12s_24fps.mp4' if full_run else f'shadow_bird_test_f{a_start}-{a_end}.mp4'
        mp4_path = os.path.join(outdir, mp4_name)
        encode_mp4(frames_dir, 'snb_', a_start, a_end, FPS, mp4_path, opt['ffmpeg'])

if __name__ == '__main__':
    main()