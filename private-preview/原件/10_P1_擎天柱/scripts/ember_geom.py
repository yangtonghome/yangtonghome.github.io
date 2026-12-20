#!/usr/bin/env python3
"""Geometry, material and animation-curve helpers for EMBER SIGNAL (Blender 4.5.4 LTS)."""
import os, math, json
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

PI = math.pi; PI2 = PI / 2.0; TAU = 2.0 * PI
ROOT = os.getcwd()

COLL = {}

def ensure_collection(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c

def reset_scene():
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    for group in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras, bpy.data.materials, bpy.data.node_groups, bpy.data.actions, bpy.data.images, bpy.data.worlds, bpy.data.node_groups):
        for b in list(group):
            try:
                if b.users == 0: group.remove(b)
            except Exception: pass
    for name in ('HERO_OPTIMUS', 'JOINT_CONTROLS', 'ENV_TERMINAL', 'LIGHTS_RIG', 'CAMERA_RIG', 'FX_ATMOSPHERE', 'POST_CTRL'):
        COLL[name] = ensure_collection(name)
    return sc

def make_empty(name, coll, parent=None, display='PLAIN_AXES', size=0.4):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = display; e.empty_display_size = size
    COLL[coll].objects.link(e)
    if parent is not None:
        e.parent = parent
        e.matrix_parent_inverse = Matrix.Identity(4)
    return e

def add_obj(name, bm, mat, parent=None, coll='HERO_OPTIMUS', smooth=True):
    bm.normal_update()
    me = bpy.data.meshes.new('MESH_' + name)
    bm.to_mesh(me)
    bm.free()
    if len(me.polygons):
        me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(name, me)
    COLL[coll].objects.link(o)
    if mat is not None: me.materials.append(mat)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    return o

def add_cube_bm(bm, center, size, rot=(0.0, 0.0, 0.0)):
    M = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    return ret['verts']

def bevel_all(bm, width=0.03, segments=2):
    if width and width > 0 and len(bm.edges):
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=width, segments=segments, affect='EDGES', clamp_overlap=True)
    bm.normal_update()

def add_box(name, center, size, mat, parent=None, coll='HERO_OPTIMUS', bevel=0.03, segs=2, rot=(0.0, 0.0, 0.0), smooth=True):
    bm = bmesh.new()
    add_cube_bm(bm, (0, 0, 0), size, (0, 0, 0))
    bevel_all(bm, bevel, segs)
    o = add_obj(name, bm, mat, parent, coll, smooth)
    o.location = center
    o.rotation_euler = rot
    return o

def add_merged_boxes(name, boxes, mat, parent=None, coll='HERO_OPTIMUS', bevel=0.015, segs=2, smooth=True):
    """boxes = [(center, size, rot_euler_or_None)] merged into one mesh object at local origin."""
    bm = bmesh.new()
    for center, size, rot in boxes:
        add_cube_bm(bm, center, size, rot or (0.0, 0.0, 0.0))
    bevel_all(bm, bevel, segs)
    return add_obj(name, bm, mat, parent, coll, smooth)

AXIS_ROT = {'X': (0.0, PI2, 0.0), 'Y': (-PI2, 0.0, 0.0), 'Z': (0.0, 0.0, 0.0)}

def add_cyl(name, center, radius, depth, mat, parent=None, coll='HERO_OPTIMUS', axis='Z', segments=32, bevel=0.0, segs=2, smooth=True, radius2=None):
    bm = bmesh.new()
    r2 = radius if radius2 is None else radius2
    M = Matrix.Translation(Vector(center)) @ Euler(AXIS_ROT[axis], 'XYZ').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r2, radius2=radius, depth=depth, matrix=M)
    if bevel > 0: bevel_all(bm, bevel, segs)
    else: bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, smooth)

def add_sphere(name, center, radius, mat, parent=None, coll='HERO_OPTIMUS', scale=(1.0, 1.0, 1.0), u_segments=32, v_segments=20, smooth=True):
    bm = bmesh.new()
    M = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=u_segments, v_segments=v_segments, radius=radius, matrix=M)
    bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, smooth)

def revolve_closed(name, profile, segments, axis, mat, parent=None, coll='HERO_OPTIMUS', center=(0.0, 0.0, 0.0), smooth=True):
    """Revolve a CLOSED cross-section loop [(radial, axial_coord), ...] around given axis.
    Gives tyre / rim-barrel / hollow ring surfaces without caps."""
    bm = bmesh.new()
    rings = []
    for i in range(segments):
        th = TAU * i / segments
        row = []
        for (r, ax) in profile:
            if axis == 'Z': co = (r * math.cos(th), r * math.sin(th), ax)
            elif axis == 'X': co = (ax, r * math.cos(th), r * math.sin(th))
            else: co = (r * math.cos(th), ax, r * math.sin(th))
            row.append(bm.verts.new((co[0] + center[0], co[1] + center[1], co[2] + center[2])))
        rings.append(row)
    bm.verts.ensure_lookup_table()
    n = len(profile)
    for i in range(segments):
        j = (i + 1) % segments
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((rings[i][k], rings[j][k], rings[j][k2], rings[i][k2]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, smooth)

def add_torus(name, center, major_r, tube_r, mat, parent=None, coll='HERO_OPTIMUS', axis='Y', segments=40, tube_segments=14, arc=TAU, start=0.0, smooth=True):
    """Torus in plane normal to chosen axis. Full ring or partial arc (cap ends are omitted by closed profile if arc<TAU)."""
    bm = bmesh.new()
    closed = abs(arc - TAU) < 1e-6
    segs = segments if closed else segments
    rows = []
    for i in range(segs + (0 if closed else 1)):
        th = start + arc * i / segs
        row = []
        for k in range(tube_segments):
            ph = TAU * k / tube_segments
            rr = major_r + tube_r * math.cos(ph)
            ax = tube_r * math.sin(ph)
            if axis == 'Z': co = (rr * math.cos(th), rr * math.sin(th), ax)
            elif axis == 'X': co = (ax, rr * math.cos(th), rr * math.sin(th))
            else: co = (rr * math.cos(th), ax, rr * math.sin(th))
            row.append(bm.verts.new((co[0] + center[0], co[1] + center[1], co[2] + center[2])))
        rows.append(row)
    bm.verts.ensure_lookup_table()
    m = tube_segments
    maxi = segs if closed else segs
    for i in range(maxi):
        j = (i + 1) % len(rows)
        for k in range(m):
            k2 = (k + 1) % m
            try: bm.faces.new((rows[i][k], rows[j][k], rows[j][k2], rows[i][k2]))
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, smooth)

def assign_projection_uv(mesh):
    """Projection UVs per face (dominant-normal plane) so the procedural flame decal reads on every face orientation."""
    verts = mesh.vertices
    if not len(verts): return False
    xs = [v.co.x for v in verts]; ys = [v.co.y for v in verts]; zs = [v.co.z for v in verts]
    xmin, xmax = min(xs), max(xs); ymin, ymax = min(ys), max(ys); zmin, zmax = min(zs), max(zs)
    dx = max(xmax - xmin, 1e-4); dy = max(ymax - ymin, 1e-4); dz = max(zmax - zmin, 1e-4)
    loops = mesh.loops; flat = [0.0] * (2 * len(loops))
    for poly in mesh.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        nloops = poly.loop_total
        if nloops < 3: continue
        for li in poly.loop_indices:
            co = verts[loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                u = (co.x - xmin) / dx; v = (co.y - ymin) / dy
            elif ny >= nx and ny >= nz:
                u = (co.x - xmin) / dx; v = (co.z - zmin) / dz
            else:
                u = (co.y - ymin) / dy; v = (co.z - zmin) / dz
            flat[2 * li] = u; flat[2 * li + 1] = v
    uv = mesh.uv_layers.get('UVMap')
    if uv is None: uv = mesh.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', flat)
    mesh.update()
    return True

def loft_sections(name, sections, mat, parent=None, coll='HERO_OPTIMUS', smooth=True):
    """Closed loft through equal-length polygon rings (each ring is a list of 3D points, same order)."""
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in ring] for ring in sections]
    bm.verts.ensure_lookup_table()
    n = len(sections[0])
    for i in range(len(sections) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            try: bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            except ValueError: pass
    try: bm.faces.new(list(reversed(rings[0])))
    except ValueError: pass
    try: bm.faces.new(rings[-1])
    except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, smooth)

def add_plane(name, w, h, mat, center, rot=(0.0, 0.0, 0.0), parent=None, coll='ENV_TERMINAL'):
    bm = bmesh.new()
    M = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((w, h, 1.0, 1.0))
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, matrix=M)
    bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, True)

def make_light(name, kind, location, target, energy, color, coll='LIGHTS_RIG', size=2.0, spot_size_deg=55.0, blend=0.5, shadow=True):
    d = bpy.data.lights.new('LIGHT_' + name, kind)
    d.energy = energy; d.color = color; d.use_shadow = shadow
    if kind == 'AREA':
        d.shape = 'RECTANGLE'; d.size = size; d.size_y = max(0.2, size * 0.72)
    elif kind == 'SPOT':
        d.spot_size = math.radians(spot_size_deg); d.spot_blend = blend; d.shadow_soft_size = size
    elif kind == 'POINT':
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    COLL[coll].objects.link(o)
    o.location = Vector(location)
    o.rotation_euler = (Vector(target) - Vector(location)).to_track_quat('-Z', 'Y').to_euler()
    return o

# -----------------------------------------------------------------------------
# MATERIAL FACTORY (procedural PBR, unless explicitly texture-backed)
# -----------------------------------------------------------------------------
MAT = {}

def _bsdf(nt):
    return next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

def _set(bsdf, name, value):
    sock = bsdf.inputs.get(name)
    if sock is not None:
        sock.default_value = value
        return True
    return False

def _pbr(name, base_rgba, metallic, rough_lo, rough_hi, coat=0.0, coat_r=0.08, bump_scale=32.0, bump_strength=0.15, bump_dist=0.002, aniso=0.0, emission=None, emission_strength=0.0, spec=0.5, ior=1.5, object_coords=False, bump_detail=3.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bsdf = _bsdf(nt)
    _set(bsdf, 'Base Color', base_rgba)
    _set(bsdf, 'Metallic', metallic)
    _set(bsdf, 'Roughness', (rough_lo + rough_hi) * 0.5)
    _set(bsdf, 'Coat Weight', coat); _set(bsdf, 'Coat Roughness', coat_r)
    _set(bsdf, 'Specular IOR Level', spec); _set(bsdf, 'IOR', ior)
    _set(bsdf, 'Anisotropic', aniso)
    if emission is not None:
        _set(bsdf, 'Emission Color', emission); _set(bsdf, 'Emission Strength', emission_strength)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    def coord_out(): return tc.outputs['Object'] if object_coords else tc.outputs['Generated']
    # roughness variation: generated / object noise mapped into a calibrated range
    n_r = nt.nodes.new('ShaderNodeTexNoise'); n_r.location = (-620, 160)
    n_r.inputs['Scale'].default_value = bump_scale * 0.35 if bump_scale > 8 else 3.0
    n_r.inputs['Detail'].default_value = bump_detail; n_r.inputs['Roughness'].default_value = 0.62
    nt.links.new(coord_out(), n_r.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-390, 170)
    mr.inputs['From Min'].default_value = 0.25; mr.inputs['From Max'].default_value = 0.78
    mr.inputs['To Min'].default_value = rough_lo; mr.inputs['To Max'].default_value = rough_hi
    mr.clamp = True
    nt.links.new(n_r.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    # micro bump / machining marks or concrete porosity
    if bump_strength > 0:
        n_b = nt.nodes.new('ShaderNodeTexNoise'); n_b.location = (-620, -180)
        n_b.inputs['Scale'].default_value = bump_scale * 1.8
        n_b.inputs['Detail'].default_value = max(2.0, bump_detail)
        n_b.inputs['Roughness'].default_value = 0.58
        nt.links.new(coord_out(), n_b.inputs['Vector'])
        bump = nt.nodes.new('ShaderNodeBump'); bump.location = (-240, -160)
        bump.inputs['Strength'].default_value = bump_strength; bump.inputs['Distance'].default_value = bump_dist
        nt.links.new(n_b.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    m['factory'] = 'ember_pbr'; return m

def _paint(name, base_rgba, decal=False, decal_strength=0.95, decal_rot=0.0, metallic=0.50, rlo=0.16, rhi=0.32, coat=1.0, coat_r=0.12, flame_img=None, bump_scale=28.0, bump_strength=0.14, bump_dist=0.0015):
    m = _pbr(name, base_rgba, metallic, rlo, rhi, coat=coat, coat_r=coat_r, bump_scale=bump_scale, bump_strength=bump_strength, bump_dist=bump_dist, spec=0.42)
    if decal and flame_img is not None:
        nt = m.node_tree; bsdf = _bsdf(nt); tc = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeTexCoord')
        if abs(decal_rot) > 1e-6:
            # rotate about centre (0.5,0.5) so the decal stays inside the object's generated box
            sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.0)
            mapping = nt.nodes.new('ShaderNodeMapping'); mapping.inputs['Rotation'].default_value = (0.0, 0.0, decal_rot)
            add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'; add.inputs[1].default_value = (0.5, 0.5, 0.0)
            nt.links.new(tc.outputs['UV'], sub.inputs[0]); nt.links.new(sub.outputs['Vector'], mapping.inputs['Vector']); nt.links.new(mapping.outputs['Vector'], add.inputs[0])
            vec_out = add.outputs['Vector']
        else:
            vec_out = tc.outputs['UV']
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = flame_img; tex.extension = 'CLIP'; tex.interpolation = 'Linear'
        nt.links.new(vec_out, tex.inputs['Vector'])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = decal_strength
        nt.links.new(tex.outputs['Alpha'], mul.inputs[0])
        mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MIX'
        mix.inputs['Color1'].default_value = base_rgba
        nt.links.new(mul.outputs['Value'], mix.inputs['Fac']); nt.links.new(tex.outputs['Color'], mix.inputs['Color2'])
        nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
        m['decal_source'] = 'assets/flame_livery.png (procedural numpy/Pillow)'; m['decal_rotation'] = decal_rot; m['decal_strength'] = decal_strength
    return m

def _chrome_stack(name, flame_img=None):
    m = _pbr(name, (0.72, 0.75, 0.80, 1.0), 1.0, 0.11, 0.34, coat=0.0, bump_scale=46.0, bump_strength=0.12, bump_dist=0.0012)
    nt = m.node_tree; bsdf = _bsdf(nt); tc = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeTexCoord')
    # heat gradient along the stack's vertical generated axis: clean chrome at manifold, blued/amber at tip
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.72, 0.75, 0.80, 1.0)
    cr.elements[1].position = 0.42; cr.elements[1].color = (0.72, 0.75, 0.78, 1.0)
    for pos, color in [(0.78, (0.29, 0.30, 0.38, 1.0)), (0.90, (0.62, 0.30, 0.12, 1.0)), (1.0, (0.16, 0.12, 0.10, 1.0))]:
        el = cr.elements.new(pos); el.color = color
    ramp.color_ramp.interpolation = 'EASE'
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    m['factory'] = 'chrome_heat_gradient'; return m

def _emission(name, color, strength, base=None, coat=0.2, rough=0.1):
    m = bpy.data.materials.new(name); m.use_nodes = True; bsdf = _bsdf(m.node_tree)
    _set(bsdf, 'Base Color', base if base else (0.02, 0.03, 0.05, 1.0))
    _set(bsdf, 'Metallic', 0.0); _set(bsdf, 'Roughness', rough); _set(bsdf, 'Coat Weight', coat)
    _set(bsdf, 'Emission Color', color); _set(bsdf, 'Emission Strength', strength)
    m['factory'] = 'emissive_pbr'; return m

def _emission_only(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = color; em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs['Emission'], out.inputs['Surface']); m['factory'] = 'pure_emission'; return m

def _image_emission(name, image, strength=1.0, base_color=None, alpha_cut=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bsdf = _bsdf(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = image; tex.interpolation = 'Linear'; tex.extension = 'CLIP'
    nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
    _set(bsdf, 'Base Color', base_color if base_color else (0.0, 0.0, 0.0, 1.0)); _set(bsdf, 'Metallic', 0.0); _set(bsdf, 'Roughness', 0.45); _set(bsdf, 'Specular IOR Level', 0.2)
    _set(bsdf, 'Emission Color', (1.0, 1.0, 1.0, 1.0)); _set(bsdf, 'Emission Strength', 1.0)
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = strength
    nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    m.surface_render_method = 'DITHERED'; m.use_transparency_overlap = False; m.use_backface_culling = False; m.use_transparent_shadow = False
    m['factory'] = 'image_texture_alpha_emission'; return m

def _wet_floor(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bsdf = _bsdf(nt)
    _set(bsdf, 'Base Color', (0.055, 0.066, 0.075, 1.0)); _set(bsdf, 'Metallic', 0.0); _set(bsdf, 'Specular IOR Level', 0.55); _set(bsdf, 'IOR', 1.45)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    rn = nt.nodes.new('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value = 0.38; rn.inputs['Detail'].default_value = 5.0; rn.inputs['Roughness'].default_value = 0.62
    nt.links.new(tc.outputs['Object'], rn.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.28; mr.inputs['From Max'].default_value = 0.78; mr.inputs['To Min'].default_value = 0.09; mr.inputs['To Max'].default_value = 0.44; mr.clamp = True
    nt.links.new(rn.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    # second colour noise darkens puddle streaks / oil and adds wet value variation
    cn = nt.nodes.new('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value = 1.8; cn.inputs['Detail'].default_value = 4.0; cn.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], cn.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[0].color = (0.035, 0.045, 0.052, 1.0); ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.10, 0.12, 0.135, 1.0)
    nt.links.new(cn.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bn = nt.nodes.new('ShaderNodeTexNoise'); bn.inputs['Scale'].default_value = 6.0; bn.inputs['Detail'].default_value = 4.0; bn.inputs['Roughness'].default_value = 0.65
    nt.links.new(tc.outputs['Object'], bn.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.38; bump.inputs['Distance'].default_value = 0.018
    nt.links.new(bn.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    m['factory'] = 'wet_concrete'; return m

def create_materials(imgs):
    flame = imgs['flame']
    # Paints: metallic clearcoat + procedural noise roughness/bump + flame decal overlay
    MAT['Paint_Red_Flame'] = _paint('MAT_Paint_Red_Flame', (0.50, 0.030, 0.013, 1.0), decal=True, decal_strength=0.96, decal_rot=0.0, metallic=0.48, rlo=0.14, rhi=0.30, flame_img=flame)
    MAT['Paint_Red_Flame_B'] = _paint('MAT_Paint_Red_Flame_B', (0.50, 0.030, 0.013, 1.0), decal=True, decal_strength=0.92, decal_rot=-0.18, metallic=0.48, rlo=0.14, rhi=0.30, flame_img=flame)
    MAT['Paint_Blue_Flame'] = _paint('MAT_Paint_Blue_Flame', (0.016, 0.060, 0.220, 1.0), decal=True, decal_strength=0.96, decal_rot=0.22, metallic=0.52, rlo=0.14, rhi=0.30, flame_img=flame)
    MAT['Paint_Blue_Flame_B'] = _paint('MAT_Paint_Blue_Flame_B', (0.018, 0.065, 0.235, 1.0), decal=True, decal_strength=0.93, decal_rot=-0.30, metallic=0.52, rlo=0.14, rhi=0.30, flame_img=flame)
    MAT['Paint_Red_Clean'] = _paint('MAT_Paint_Red_Clean', (0.46, 0.026, 0.012, 1.0), metallic=0.52, rlo=0.16, rhi=0.30)
    MAT['Paint_Blue_Clean'] = _paint('MAT_Paint_Blue_Clean', (0.018, 0.060, 0.215, 1.0), metallic=0.52, rlo=0.16, rhi=0.30)
    MAT['Paint_Blue_Crown'] = _paint('MAT_Paint_Blue_Crown', (0.016, 0.045, 0.190, 1.0), metallic=0.50, rlo=0.16, rhi=0.30, coat=0.75, coat_r=0.13, bump_scale=42.0, bump_strength=0.10, bump_dist=0.001)
    MAT['Paint_Red_Crown'] = _paint('MAT_Paint_Red_Crown', (0.48, 0.026, 0.012, 1.0), metallic=0.52, rlo=0.15, rhi=0.28)
    # Metals
    MAT['Chrome'] = _pbr('MAT_Chrome', (0.76, 0.79, 0.84, 1.0), 1.0, 0.08, 0.22, bump_scale=42.0, bump_strength=0.10, bump_dist=0.001, spec=0.45)
    MAT['SilverFace'] = _pbr('MAT_SilverFace_Satin', (0.52, 0.54, 0.57, 1.0), 0.78, 0.27, 0.44, coat=0.18, coat_r=0.16, bump_scale=62.0, bump_strength=0.13, bump_dist=0.0012, spec=0.40)
    MAT['Chrome_Stack'] = _chrome_stack('MAT_Chrome_Hot', flame)
    MAT['BrushedAluminum'] = _pbr('MAT_BrushedAluminum', (0.60, 0.64, 0.69, 1.0), 1.0, 0.22, 0.34, bump_scale=55.0, bump_strength=0.12, bump_dist=0.0012, aniso=0.45)
    MAT['MachinedSteel'] = _pbr('MAT_MachinedSteel', (0.20, 0.22, 0.255, 1.0), 0.86, 0.28, 0.46, bump_scale=44.0, bump_strength=0.18, bump_dist=0.002)
    MAT['DarkSkeleton'] = _pbr('MAT_DarkSkeleton', (0.060, 0.067, 0.085, 1.0), 0.65, 0.42, 0.62, bump_scale=38.0, bump_strength=0.25, bump_dist=0.0025, spec=0.45)
    MAT['CharredJoint'] = _pbr('MAT_CharredJoint', (0.028, 0.034, 0.040, 1.0), 0.45, 0.56, 0.76, bump_scale=50.0, bump_strength=0.28, bump_dist=0.003)
    MAT['Copper'] = _pbr('MAT_Copper', (0.62, 0.29, 0.095, 1.0), 1.0, 0.22, 0.38, bump_scale=52.0, bump_strength=0.15, bump_dist=0.0015)
    MAT['GoldBrass'] = _pbr('MAT_GoldBrass', (0.78, 0.54, 0.18, 1.0), 1.0, 0.20, 0.36, bump_scale=50.0, bump_strength=0.14, bump_dist=0.0015)
    MAT['Rubber'] = _pbr('MAT_Rubber', (0.030, 0.034, 0.039, 1.0), 0.0, 0.56, 0.82, bump_scale=70.0, bump_strength=0.32, bump_dist=0.008, spec=0.25, ior=1.45, bump_detail=4.0)
    MAT['GlassDark'] = _pbr('MAT_GlassDark', (0.010, 0.024, 0.060, 1.0), 0.10, 0.14, 0.30, coat=0.75, coat_r=0.12, bump_scale=60.0, bump_strength=0.06, bump_dist=0.0008, emission=(0.012, 0.044, 0.090, 1.0), emission_strength=0.22, spec=0.45, ior=1.5)
    MAT['GlassCabSide'] = _pbr('MAT_GlassCabSide', (0.010, 0.022, 0.050, 1.0), 0.10, 0.13, 0.28, coat=0.75, coat_r=0.12, emission=(0.010, 0.038, 0.080, 1.0), emission_strength=0.18, spec=0.45, ior=1.5)
    # Emissives
    MAT['CoreBlue'] = _emission('MAT_Core_Ember_Blue', (0.015, 0.20, 1.0, 1.0), 4.2, base=(0.02, 0.08, 0.22, 1.0), coat=0.35)
    MAT['CoreHot'] = _emission_only('MAT_Core_WhiteHot', (0.25, 0.62, 1.0, 1.0), 7.0)
    MAT['EyesBlue'] = _emission('MAT_Eyes_ElectricBlue', (0.02, 0.18, 1.0, 1.0), 4.8, base=(0.01, 0.04, 0.12, 1.0), coat=0.4)
    MAT['EyesHot'] = _emission_only('MAT_Eyes_WhiteHot', (0.22, 0.60, 1.0, 1.0), 7.5)
    MAT['HeadlightLens'] = _emission('MAT_Headlight_WarmLens', (1.0, 0.52, 0.22, 1.0), 5.2, base=(0.04, 0.03, 0.02, 1.0), coat=0.3)
    MAT['StackEmber'] = _emission('MAT_Stack_EmberGlow', (1.0, 0.26, 0.05, 1.0), 3.0, base=(0.03, 0.02, 0.01, 1.0), coat=0.2)
    MAT['AmberMarker'] = _emission('MAT_Marker_Amber', (1.0, 0.46, 0.12, 1.0), 4.8, base=(0.04, 0.025, 0.015, 1.0), coat=0.35)
    MAT['CyanTube'] = _emission('MAT_CyanTube_Glow', (0.03, 0.38, 1.0, 1.0), 3.2, base=(0.02, 0.06, 0.10, 1.0), coat=0.1)
    MAT['WindowGlow'] = _emission('MAT_Window_Grid_Glow', (0.18, 0.45, 0.62, 1.0), 1.35, base=(0.01, 0.02, 0.03, 1.0), coat=0.5, rough=0.15)
    MAT['GateGlow'] = _emission('MAT_Gate_Dock_Glow', (0.12, 0.42, 0.54, 1.0), 1.25, base=(0.01, 0.02, 0.03, 1.0), coat=0.2, rough=0.25)
    # Environment / trim
    MAT['WetConcrete'] = _wet_floor('MAT_WetConcrete')
    MAT['PuddleGloss'] = _pbr('MAT_Puddle_Gloss', (0.020, 0.026, 0.034, 1.0), 0.12, 0.020, 0.060, coat=1.0, coat_r=0.02, bump_scale=4.0, bump_strength=0.25, bump_dist=0.003, spec=0.9, ior=1.333, object_coords=True)
    MAT['WarehouseWall'] = _pbr('MAT_Warehouse_Concrete', (0.055, 0.062, 0.072, 1.0), 0.0, 0.48, 0.78, bump_scale=7.0, bump_strength=0.30, bump_dist=0.04, object_coords=True, bump_detail=5.0)
    MAT['WarehouseSteel'] = _pbr('MAT_Warehouse_Steel', (0.10, 0.11, 0.125, 1.0), 0.72, 0.30, 0.50, bump_scale=20.0, bump_strength=0.20, bump_dist=0.004, object_coords=True)
    MAT['ContainerNavy'] = _pbr('MAT_Container_Navy', (0.028, 0.060, 0.090, 1.0), 0.40, 0.36, 0.60, coat=0.15, bump_scale=12.0, bump_strength=0.28, bump_dist=0.01, object_coords=True)
    MAT['ContainerRust'] = _pbr('MAT_Container_Rust', (0.14, 0.060, 0.035, 1.0), 0.45, 0.38, 0.64, coat=0.12, bump_scale=14.0, bump_strength=0.32, bump_dist=0.012, object_coords=True)
    MAT['ContainerTeal'] = _pbr('MAT_Container_Teal', (0.020, 0.085, 0.088, 1.0), 0.42, 0.35, 0.58, coat=0.15, bump_scale=12.0, bump_strength=0.28, bump_dist=0.01, object_coords=True)
    MAT['ConeOrange'] = _pbr('MAT_Cone_Orange', (0.55, 0.10, 0.018, 1.0), 0.15, 0.28, 0.44, coat=0.6, coat_r=0.08, bump_scale=35.0, bump_strength=0.12, bump_dist=0.002)
    MAT['ConeWhiteBand'] = _emission('MAT_Cone_ReflectiveBand', (0.80, 0.80, 0.74, 1.0), 0.55, base=(0.62, 0.62, 0.56, 1.0), coat=0.4, rough=0.30)
    MAT['FloorHazard'] = _pbr('MAT_FloorPaint_Amber', (0.46, 0.25, 0.035, 1.0), 0.05, 0.33, 0.55, bump_scale=42.0, bump_strength=0.15, bump_dist=0.002, object_coords=True)
    # Signage & sprays (Pillow-generated RGBA images)
    MAT['SignTerminal'] = _image_emission('MAT_Sign_Terminal_Emission', imgs['sign'], strength=0.80)
    MAT['StencilHWT'] = _image_emission('MAT_Stencil_HWT_Emission', imgs['stencil_hwt'], strength=0.36)
    MAT['StencilEmber'] = _image_emission('MAT_Stencil_EMBER_Emission', imgs['stencil_ember'], strength=0.34)
    # Volume fog (EEVEE Volume Scatter)
    def fog(name, density, color=(0.86, 0.91, 0.98, 1.0), aniso=0.45):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); vs = nt.nodes.new('ShaderNodeVolumeScatter')
        vs.inputs['Color'].default_value = color; vs.inputs['Density'].default_value = density; vs.inputs['Anisotropy'].default_value = aniso
        nt.links.new(vs.outputs['Volume'], out.inputs['Volume']); m.volume_intersection_method = 'FAST'
        m['factory'] = 'volume_scatter'; return m
    MAT['FogMain'] = fog('MAT_Fog_Hall_Main', 0.0045, (0.82, 0.87, 0.95, 1.0), 0.48)
    MAT['FogGate'] = fog('MAT_Fog_Gate_Spill', 0.004, (0.80, 0.90, 0.96, 1.0), 0.55)
    MAT['FogFore'] = fog('MAT_Fog_Foreground_Low', 0.0035, (0.85, 0.89, 0.93, 1.0), 0.40)
    return MAT

# Curve baking helpers (Blender 4.5 Slotted Actions compatible)
def _find_fcurve(target, data_path, index):
    ad = target.animation_data
    if not ad or not ad.action: raise RuntimeError('no action on ' + str(target))
    act = ad.action
    if hasattr(act, 'fcurves') and len(act.fcurves):
        for fc in act.fcurves:
            if fc.data_path == data_path and fc.array_index == index: return fc
    slot = getattr(ad, 'action_slot', None)
    if hasattr(act, 'layers'):
        for layer in act.layers:
            for strip in layer.strips:
                if slot is not None and hasattr(strip, 'channelbag'):
                    bag = strip.channelbag(slot)
                    if bag is not None:
                        for fc in bag.fcurves:
                            if fc.data_path == data_path and fc.array_index == index: return fc
    raise RuntimeError(f'fcurve not found: {data_path}[{index}] on {target.name}')

def bake_curve(target, data_path, index, frames, values, interp='LINEAR'):
    if not target.animation_data: target.animation_data_create()
    # create action/slot/fcurve with a seed key; scalar properties take no index (fcurve array_index 0)
    if index is None or index < 0:
        target.keyframe_insert(data_path=data_path, frame=frames[0])
        fc_index = 0
    else:
        target.keyframe_insert(data_path=data_path, index=index, frame=frames[0])
        fc_index = index
    fc = _find_fcurve(target, data_path, fc_index)
    n = len(frames)
    if len(fc.keyframe_points) < n:
        fc.keyframe_points.add(n - len(fc.keyframe_points))
    co = [0.0] * (2 * n)
    for i in range(n):
        co[2 * i] = float(frames[i]); co[2 * i + 1] = float(values[i])
    fc.keyframe_points.foreach_set('co', co)
    for kp in fc.keyframe_points: kp.interpolation = interp
    fc.update()
    return len(fc.keyframe_points)

def bake_vec_curve(target, data_path, frames, triples):
    for idx in range(3):
        bake_curve(target, data_path, idx, frames, [p[idx] for p in triples])

def bake_scalar_curve(target, data_path, frames, values):
    bake_curve(target, data_path, -1, frames, values)

def bake_custom_curve(target, prop, frames, values):
    target[prop] = float(values[0])
    target.keyframe_insert(data_path='["' + prop + '"]', frame=frames[0])
    ad = target.animation_data; act = ad.action
    fc = None
    for c in act.fcurves:
        if c.data_path == '["' + prop + '"]' and c.array_index == 0: fc = c; break
    if fc is None:
        slot = getattr(ad, 'action_slot', None)
        for layer in act.layers:
            for strip in layer.strips:
                bag = strip.channelbag(slot) if slot is not None and hasattr(strip, 'channelbag') else None
                if bag:
                    for c in bag.fcurves:
                        if c.data_path == '["' + prop + '"]' and c.array_index == 0: fc = c; break
    if fc is None: raise RuntimeError('custom prop fcurve missing: ' + prop)
    n = len(frames)
    if len(fc.keyframe_points) < n: fc.keyframe_points.add(n - len(fc.keyframe_points))
    co = [0.0] * (2 * n)
    for i in range(n): co[2*i] = frames[i]; co[2*i+1] = float(values[i])
    fc.keyframe_points.foreach_set('co', co)
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    fc.update()

if __name__ == '__main__':
    print('ember_geom.py loaded: PI', PI, 'ROOT', ROOT)