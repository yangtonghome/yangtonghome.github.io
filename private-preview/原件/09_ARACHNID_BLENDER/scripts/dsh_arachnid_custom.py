# ===== arachnid_core.py =====
"""ARACHNID procedural core: geometry helpers, collections, PBR materials."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Quaternion, Euler

PI = math.pi
FPS = 24
V_WALK = 1.18
T_RAMP_START = 1.45
T_RAMP_END = 2.2
T_GAIT_START = 2.2
STRIDE = 0.649
GAIT_PERIOD = 0.55
SWING_DURATION = 0.25
ANKLE_Z = 0.16
FOOT_LIFT = 0.22
CAM_AZ_DEG = 60.0
CAM_EL_DEG = 16.0
CAM_LENS_MM = 70.0
CAM_DIST_HERO = 7.2
DOME_C = Vector((0.0, 0.0, 0.78))
DOME_RX = 0.62
DOME_RY = 0.70
DOME_RZ = 0.42
DOME_PHI_MAX = math.radians(120.0)
SENSOR_CENTER = Vector((0.68, 0.0, 0.57))
LEGS = {
    "FR": {"S": Vector((0.16, -0.60, 0.95)), "E": Vector((0.40, -1.05, 0.82)), "A": Vector((0.84, -1.06, 0.16)), "T": Vector((0.90, -1.07, 0.06)), "side": -1, "front": True, "pair": "A"},
    "FL": {"S": Vector((0.16,  0.60, 0.95)), "E": Vector((0.40,  1.05, 0.82)), "A": Vector((0.84,  1.06, 0.16)), "T": Vector((0.90,  1.07, 0.06)), "side":  1, "front": True, "pair": "B"},
    "RR": {"S": Vector((-0.28, -0.62, 0.95)), "E": Vector((-0.80, -1.12, 0.68)), "A": Vector((-0.45, -1.12, 0.16)), "T": Vector((-0.41, -1.14, 0.06)), "side": -1, "front": False, "pair": "B"},
    "RL": {"S": Vector((-0.28,  0.62, 0.95)), "E": Vector((-0.80,  1.12, 0.68)), "A": Vector((-0.45,  1.12, 0.16)), "T": Vector((-0.41,  1.14, 0.06)), "side":  1, "front": False, "pair": "A"},
}
LEG_ORDER = ["FR", "FL", "RR", "RL"]

COLS = {}
RIGGED = []
PANEL_MESHES = []
STATIC_HERO = []
F_BASE = 0

def ensure_collection(name, parent=None):
    parent = parent or bpy.context.scene.collection
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    if col.name not in parent.children:
        parent.children.link(col)
    COLS[name] = col
    return col

def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for group in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras, bpy.data.materials, bpy.data.node_groups, bpy.data.actions, bpy.data.armatures):
        for block in list(group):
            if block.users == 0:
                group.remove(block)
    for name in ["ARACHNID_Body", "ARACHNID_Sensor", "ARACHNID_Chassis", "ARACHNID_Walk_Legs", "ARACHNID_Manipulators", "ARACHNID_Optics", "ARACHNID_Rig", "ARACHNID_Studio", "ARACHNID_Lights", "ARACHNID_Cameras"]:
        ensure_collection(name)

def finish_mesh(me, mats, smooth=True, sharp=None):
    for m in mats:
        me.materials.append(m)
    if smooth and len(me.polygons) > 0:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    elif len(me.polygons) > 0:
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    if sharp is not None and hasattr(me, "set_sharp_from_angle"):
        me.set_sharp_from_angle(angle=math.radians(sharp))
    me.update()

def make_mesh(name, verts, faces, mats, face_mats=None, col="ARACHNID_Body", bone=None, smooth=True, sharp=None, recalc=True):
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    for m in mats:
        me.materials.append(m)
    if face_mats is not None:
        for i, mi in enumerate(face_mats):
            if i < len(me.polygons):
                me.polygons[i].material_index = mi
    if recalc and len(me.polygons) > 0:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
    finish_mesh(me, [], smooth=smooth, sharp=sharp)
    ob = bpy.data.objects.new(name, me)
    COLS[col].objects.link(ob)
    if bone:
        ob["rig_bone"] = bone
        RIGGED.append(ob)
    else:
        STATIC_HERO.append(ob)
    return ob

def make_bm_mesh(name, bm, mats, col="ARACHNID_Body", bone=None, smooth=True, sharp=None):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    me.update()
    for m in mats:
        me.materials.append(m)
    finish_mesh(me, [], smooth=smooth, sharp=sharp)
    ob = bpy.data.objects.new(name, me)
    COLS[col].objects.link(ob)
    if bone:
        ob["rig_bone"] = bone
        RIGGED.append(ob)
    else:
        STATIC_HERO.append(ob)
    return ob

def surface_basis(normal, prefer=(1.0, 0.0, 0.0)):
    n = Vector(normal).normalized()
    p = Vector(prefer)
    u = p - n * p.dot(n)
    if u.length < 1e-5:
        p = Vector((0.0, 1.0, 0.0))
        u = p - n * p.dot(n)
    if u.length < 1e-5:
        u = Vector((1.0, 0.0, 0.0))
    u.normalize()
    v = n.cross(u).normalized()
    return Matrix(((u.x, v.x, n.x), (u.y, v.y, n.y), (u.z, v.z, n.z)))

def add_box(name, center, size, mat, rot_matrix=None, bevel=0.012, segments=2, col="ARACHNID_Body", bone=None, sharp=32.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    R = rot_matrix if rot_matrix is not None else Matrix.Identity(3)
    M = Matrix.Translation(Vector(center)) @ R.to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=list(bm.verts))
    if bevel > 0.0:
        off = min(bevel, min(sx, sy, sz) * 0.42)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=off, offset_type="OFFSET", segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)
    return make_bm_mesh(name, bm, [mat], col=col, bone=bone, smooth=smooth, sharp=sharp)

def axis_basis(axis):
    n = Vector(axis).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.88 else Vector((1.0, 0.0, 0.0))
    u = n.cross(ref)
    if u.length < 1e-5:
        u = Vector((1.0, 0.0, 0.0))
    u.normalize()
    v = n.cross(u).normalized()
    return n, u, v

def make_axis(name, center, axis, profile, mat, seg=32, col="ARACHNID_Body", bone=None, sharp=34.0, smooth=True):
    n, u, v = axis_basis(axis)
    c = Vector(center)
    verts = []
    for t, r in profile:
        for j in range(seg):
            a = 2.0 * PI * j / seg
            p = c + n * t + u * (r * math.cos(a)) + v * (r * math.sin(a))
            verts.append((p.x, p.y, p.z))
    rings = len(profile)
    faces = []
    for i in range(rings - 1):
        a0 = i * seg
        b0 = (i + 1) * seg
        for j in range(seg):
            jn = (j + 1) % seg
            faces.append((a0 + j, a0 + jn, b0 + jn, b0 + j))
    faces.append(tuple(range(seg - 1, -1, -1)))
    off = (rings - 1) * seg
    faces.append(tuple(off + j for j in range(seg)))
    return make_mesh(name, verts, faces, [mat], col=col, bone=bone, smooth=smooth, sharp=sharp)

def make_torus(name, center, axis, major, minor, mat, major_seg=40, minor_seg=8, col="ARACHNID_Body", bone=None):
    n, u, w = axis_basis(axis)
    c = Vector(center)
    verts = []
    for ia in range(major_seg):
        a = 2.0 * PI * ia / major_seg
        radial = math.cos(a) * u + math.sin(a) * w
        for ib in range(minor_seg):
            b = 2.0 * PI * ib / minor_seg
            p = c + radial * (major + minor * math.cos(b)) + n * (minor * math.sin(b))
            verts.append((p.x, p.y, p.z))
    faces = []
    for ia in range(major_seg):
        ia2 = (ia + 1) % major_seg
        for ib in range(minor_seg):
            ib2 = (ib + 1) % minor_seg
            faces.append((ia * minor_seg + ib, ia2 * minor_seg + ib, ia2 * minor_seg + ib2, ia * minor_seg + ib2))
    return make_mesh(name, verts, faces, [mat], col=col, bone=bone, smooth=True, sharp=None)

def add_bolts(name, entries, mat, col="ARACHNID_Body", bone=None, seg=6):
    bm = bmesh.new()
    for c, axis, radius, height in entries:
        n = Vector(axis).normalized()
        q = n.to_track_quat("Z", "Y")
        M = Matrix.Translation(Vector(c) + n * (height * 0.5)) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=radius * 0.82, radius2=radius, depth=height, matrix=M)
    if len(bm.edges) > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0015, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    return make_bm_mesh(name, bm, [mat], col=col, bone=bone, smooth=True, sharp=30.0)

def catmull(ctrl, t):
    pts = [Vector(p) for p in ctrl]
    n = len(pts) - 1
    if n <= 0:
        return pts[0]
    x = max(0.0, min(1.0, t)) * n
    i = min(n - 1, int(math.floor(x)))
    s = x - i
    p0 = pts[max(i - 1, 0)]
    p1 = pts[i]
    p2 = pts[i + 1]
    p3 = pts[min(i + 2, n)]
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * s + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * s * s + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * s * s * s)

def path_tangent(ctrl, t):
    e = 0.0015
    a = catmull(ctrl, max(0.0, t - e))
    b = catmull(ctrl, min(1.0, t + e))
    d = b - a
    if d.length < 1e-7:
        return Vector((1.0, 0.0, 0.0))
    return d.normalized()

def path_length(ctrl, samples=80):
    total = 0.0
    prev = catmull(ctrl, 0.0)
    for i in range(1, samples + 1):
        q = catmull(ctrl, i / samples)
        total += (q - prev).length
        prev = q
    return total

def tube_loft(name, ctrl, radius, mat, col="ARACHNID_Body", bone=None, rings=None, section=10, ribbed=False, rib_amp=0.14, sharp=None, smooth=True, caps=True):
    length = path_length(ctrl)
    if rings is None:
        rings = max(8, int(length / 0.045) + 1)
    verts = []
    coords = []
    for i in range(rings + 1):
        t = i / rings
        P = catmull(ctrl, t)
        T = path_tangent(ctrl, t)
        ref = Vector((0.0, 0.0, 1.0))
        u = ref - T * ref.dot(T)
        if u.length < 1e-5:
            ref = Vector((1.0, 0.0, 0.0))
            u = ref - T * ref.dot(T)
        if u.length < 1e-5:
            ref = Vector((0.0, 1.0, 0.0))
            u = ref - T * ref.dot(T)
        u.normalize()
        v = T.cross(u).normalized()
        if ribbed:
            r = radius * (1.0 + rib_amp * math.cos(2.0 * PI * max(6, rings // 3) * t))
        else:
            r = radius
        coords.append(P)
        for j in range(section):
            a = 2.0 * PI * j / section
            q = P + u * (r * math.cos(a)) + v * (r * math.sin(a))
            verts.append((q.x, q.y, q.z))
    faces = []
    for i in range(rings):
        a0 = i * section
        b0 = (i + 1) * section
        for j in range(section):
            jn = (j + 1) % section
            faces.append((a0 + j, a0 + jn, b0 + jn, b0 + j))
    if caps:
        faces.append(tuple(range(section - 1, -1, -1)))
        off = rings * section
        faces.append(tuple(off + j for j in range(section)))
    return make_mesh(name, verts, faces, [mat], col=col, bone=bone, smooth=smooth, sharp=sharp)

def loft_pod(name, ctrl, width_fn, thick_fn, width_ref, out_ref, mat, col="ARACHNID_Body", bone=None, rings=20, section=16, expn=2.8, shift_fn=None, t0=0.0, t1=1.0, sharp=42.0, smooth=True):
    verts = []
    wr = Vector(width_ref)
    orf = Vector(out_ref)
    for i in range(rings + 1):
        t = t0 + (t1 - t0) * (i / rings)
        P = catmull(ctrl, t)
        T = path_tangent(ctrl, t)
        e1 = wr - T * wr.dot(T)
        if e1.length < 1e-5:
            alt = Vector((0.0, 1.0, 0.0))
            e1 = alt - T * alt.dot(T)
        if e1.length < 1e-5:
            alt = Vector((1.0, 0.0, 0.0))
            e1 = alt - T * alt.dot(T)
        e1.normalize()
        e2 = T.cross(e1).normalized()
        if e2.dot(orf) < 0.0:
            e2 = -e2
        w = max(0.002, width_fn(t))
        h = max(0.002, thick_fn(t))
        shift = shift_fn(t) if shift_fn is not None else 0.0
        C = P + e2 * shift
        for j in range(section):
            a = 2.0 * PI * j / section
            ca = math.cos(a)
            sa = math.sin(a)
            px = math.copysign(abs(ca) ** (2.0 / expn), ca) * w
            py = math.copysign(abs(sa) ** (2.0 / expn), sa) * h
            q = C + e1 * px + e2 * py
            verts.append((q.x, q.y, q.z))
    faces = []
    for i in range(rings):
        a0 = i * section
        b0 = (i + 1) * section
        for j in range(section):
            jn = (j + 1) % section
            faces.append((a0 + j, a0 + jn, b0 + jn, b0 + j))
    faces.append(tuple(range(section - 1, -1, -1)))
    off = rings * section
    faces.append(tuple(off + j for j in range(section)))
    return make_mesh(name, verts, faces, [mat], col=col, bone=bone, smooth=smooth, sharp=sharp)

def dome_point(phi, theta):
    s = math.sin(phi)
    return DOME_C + Vector((DOME_RX * s * math.cos(theta), DOME_RY * s * math.sin(theta), DOME_RZ * math.cos(phi)))

def dome_normal(phi, theta):
    s = math.sin(phi)
    n = Vector((s * math.cos(theta) / DOME_RX, s * math.sin(theta) / DOME_RY, math.cos(phi) / DOME_RZ))
    return n.normalized()

def ellipsoid_point(center, radii, phi, theta):
    s = math.sin(phi)
    return Vector(center) + Vector((radii[0] * s * math.cos(theta), radii[1] * s * math.sin(theta), radii[2] * math.cos(phi)))

def ellipsoid_normal(center, radii, phi, theta):
    s = math.sin(phi)
    n = Vector((s * math.cos(theta) / radii[0], s * math.sin(theta) / radii[1], math.cos(phi) / radii[2]))
    return n.normalized()

def make_dome(name, mat, ntheta=72, nphi=30, col="ARACHNID_Body", bone="B_Body"):
    verts = [(DOME_C.x, DOME_C.y, DOME_C.z + DOME_RZ)]
    for i in range(1, nphi + 1):
        phi = DOME_PHI_MAX * i / nphi
        for j in range(ntheta):
            p = dome_point(phi, 2.0 * PI * j / ntheta)
            verts.append((p.x, p.y, p.z))
    faces = []
    for j in range(ntheta):
        jn = (j + 1) % ntheta
        faces.append((0, 1 + j, 1 + jn))
    for i in range(1, nphi):
        a0 = 1 + (i - 1) * ntheta
        b0 = 1 + i * ntheta
        for j in range(ntheta):
            jn = (j + 1) % ntheta
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    bottom = 1 + (nphi - 1) * ntheta
    faces.append(tuple(bottom + j for j in range(ntheta)))
    return make_mesh(name, verts, faces, [mat], col=col, bone=bone, smooth=True, sharp=None)

def ellipsoid_patch(name, center, radii, phi0, phi1, theta0, theta1, out_off, in_off, mat, col="ARACHNID_Body", bone="B_Body", nu=7, nv=10, sharp=38.0):
    center = Vector(center)
    outer = []
    inner = []
    for i in range(nu + 1):
        phi = phi0 + (phi1 - phi0) * i / nu
        for j in range(nv + 1):
            theta = theta0 + (theta1 - theta0) * j / nv
            p = ellipsoid_point(center, radii, phi, theta)
            n = ellipsoid_normal(center, radii, phi, theta)
            po = p + n * out_off
            pi = p + n * in_off
            outer.append(tuple(po))
            inner.append(tuple(pi))
    faces = []
    def oi(i, j): return i * (nv + 1) + j
    def ii(i, j): return len(outer) + i * (nv + 1) + j
    for i in range(nu):
        for j in range(nv):
            faces.append((oi(i,j), oi(i+1,j), oi(i+1,j+1), oi(i,j+1)))
            faces.append((ii(i,j), ii(i,j+1), ii(i+1,j+1), ii(i+1,j)))
    for j in range(nv):
        faces.append((oi(0,j), oi(0,j+1), ii(0,j+1), ii(0,j)))
        faces.append((oi(nu,j), ii(nu,j), ii(nu,j+1), oi(nu,j+1)))
    for i in range(nu):
        faces.append((oi(i,0), ii(i,0), ii(i+1,0), oi(i+1,0)))
        faces.append((oi(i,nv), oi(i+1,nv), ii(i+1,nv), ii(i,nv)))
    return make_mesh(name, outer + inner, faces, [mat], col=col, bone=bone, smooth=True, sharp=sharp)

def ellipsoid_solid(name, center, rx, ry, rz, mat, col="ARACHNID_Body", bone=None, ntheta=48, nphi=24):
    c = Vector(center)
    verts = [(c.x, c.y, c.z + rz)]
    for i in range(1, nphi):
        phi = PI * i / nphi
        for j in range(ntheta):
            p = ellipsoid_point(c, (rx, ry, rz), phi, 2.0 * PI * j / ntheta)
            verts.append((p.x, p.y, p.z))
    bottom = len(verts)
    verts.append((c.x, c.y, c.z - rz))
    faces = []
    for j in range(ntheta):
        jn = (j + 1) % ntheta
        faces.append((0, 1 + j, 1 + jn))
    for i in range(1, nphi - 1):
        a0 = 1 + (i - 1) * ntheta
        b0 = 1 + i * ntheta
        for j in range(ntheta):
            jn = (j + 1) % ntheta
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    off = 1 + (nphi - 2) * ntheta
    for j in range(ntheta):
        jn = (j + 1) % ntheta
        faces.append((bottom, off + jn, off + j))
    return make_mesh(name, verts, faces, [mat], col=col, bone=bone, smooth=True, sharp=None)

# ---------------- Material helpers ----------------
def set_in(bsdf, names, value):
    if isinstance(names, str): names = [names]
    for nm in names:
        s = bsdf.inputs.get(nm)
        if s is not None:
            s.default_value = value
            return True
    return False

def base_mat(name, color, metallic=0.0, rough=0.35, ior=1.45, spec=0.5, coat=0.0, coat_rough=0.1, anisotropic=0.0, emit=None, emit_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (-260, 0)
    out.location = (80, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    set_in(bsdf, "Base Color", (color[0], color[1], color[2], alpha))
    set_in(bsdf, "Metallic", metallic)
    set_in(bsdf, "Roughness", rough)
    set_in(bsdf, ["IOR", "Index of Refraction"], ior)
    set_in(bsdf, ["Specular IOR Level", "Specular"], spec)
    set_in(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_in(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)
    if anisotropic > 0.0:
        set_in(bsdf, ["Anisotropic IOR Level", "Anisotropic"], anisotropic)
        set_in(bsdf, "Anisotropic Rotation", 0.25)
    if emit is not None:
        set_in(bsdf, ["Emission Color", "Emission"], (emit[0], emit[1], emit[2], 1.0))
        set_in(bsdf, "Emission Strength", emit_strength)
    mat.diffuse_color = (color[0], color[1], color[2], alpha)
    return mat, bsdf, nt

def add_micro(mat, bsdf, nt, r_lo, r_hi, scale=55.0, mapping_scale=(1.0, 8.0, 1.0), bump_strength=0.03, bump_distance=0.0012):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, 80)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-790, 80)
    mp.inputs["Scale"].default_value = mapping_scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, 80)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-380, 140)
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = r_lo
    mr.inputs["To Max"].default_value = r_hi
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-380, -180)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = bump_distance
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return noise

MAT = {}
def build_materials():
    # Pass 1: clay-like neutral reference for blockers (not used in final, documented only)
    m, b, nt = base_mat("MAT_Clay_Reference", (0.62, 0.55, 0.48), rough=0.62, spec=0.3)
    MAT["Clay"] = m
    # Pass 2: dark mechanics
    m, b, nt = base_mat("MAT_Gunmetal_Dark", (0.085, 0.095, 0.12), metallic=1.0, rough=0.42, anisotropic=0.35, coat=0.0)
    add_micro(m, b, nt, 0.38, 0.50, scale=42.0, mapping_scale=(1.0, 12.0, 1.0), bump_strength=0.025, bump_distance=0.0008)
    MAT["Gunmetal_Dark"] = m
    m, b, nt = base_mat("MAT_Gunmetal_Satin", (0.20, 0.22, 0.26), metallic=1.0, rough=0.32, anisotropic=0.45)
    add_micro(m, b, nt, 0.28, 0.40, scale=36.0, mapping_scale=(1.0, 10.0, 1.0), bump_strength=0.022, bump_distance=0.0008)
    MAT["Gunmetal_Satin"] = m
    # Pass 3: orange armor family
    m, b, nt = base_mat("MAT_Orange_Armor_Main", (0.88, 0.135, 0.010), metallic=0.0, rough=0.32, ior=1.5, spec=0.5, coat=0.36, coat_rough=0.12)
    add_micro(m, b, nt, 0.27, 0.39, scale=48.0, mapping_scale=(1.0, 6.0, 1.0), bump_strength=0.024, bump_distance=0.0014)
    cnode = nt.nodes.new("ShaderNodeTexCoord"); cnode.location = (-980, -260)
    meas = nt.nodes.new("ShaderNodeMapping"); meas.location = (-790, -260)
    meas.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    opn = nt.nodes.new("ShaderNodeTexNoise"); opn.location = (-580, -260)
    opn.inputs["Scale"].default_value = 11.0; opn.inputs["Detail"].default_value = 2.0; opn.inputs["Roughness"].default_value = 0.55
    nt.links.new(cnode.outputs["Object"], meas.inputs["Vector"]); nt.links.new(meas.outputs["Vector"], opn.inputs["Vector"])
    obmp = nt.nodes.new("ShaderNodeMapRange"); obmp.location = (-360, -260)
    obmp.inputs["From Min"].default_value = 0.25; obmp.inputs["From Max"].default_value = 0.75
    obmp.inputs["To Min"].default_value = 0.0; obmp.inputs["To Max"].default_value = 0.35
    nt.links.new(opn.outputs["Fac"], obmp.inputs["Value"])
    ocb = nt.nodes.new("ShaderNodeBump"); ocb.location = (-160, -320)
    ocb.inputs["Strength"].default_value = 0.018; ocb.inputs["Distance"].default_value = 0.0018
    nt.links.new(opn.outputs["Fac"], ocb.inputs["Height"])
    if b.inputs.get("Coat Normal"): nt.links.new(ocb.outputs["Normal"], b.inputs["Coat Normal"])
    MAT["Orange_Main"] = m
    m, b, nt = base_mat("MAT_Orange_Armor_Light", (0.96, 0.180, 0.015), metallic=0.0, rough=0.28, ior=1.5, spec=0.55, coat=0.45, coat_rough=0.10)
    add_micro(m, b, nt, 0.24, 0.34, scale=50.0, mapping_scale=(1.0, 6.0, 1.0), bump_strength=0.022, bump_distance=0.0012)
    MAT["Orange_Light"] = m
    m, b, nt = base_mat("MAT_Orange_Armor_Deep", (0.50, 0.080, 0.009), metallic=0.0, rough=0.36, ior=1.5, spec=0.45, coat=0.25, coat_rough=0.12)
    add_micro(m, b, nt, 0.32, 0.44, scale=46.0, mapping_scale=(1.0, 6.0, 1.0), bump_strength=0.026, bump_distance=0.0014)
    MAT["Orange_Deep"] = m
    m, b, nt = base_mat("MAT_Orange_Trim_Gloss", (0.98, 0.220, 0.018), metallic=0.0, rough=0.22, ior=1.5, spec=0.55, coat=0.60, coat_rough=0.08)
    add_micro(m, b, nt, 0.18, 0.26, scale=55.0, mapping_scale=(1.0, 5.0, 1.0), bump_strength=0.018, bump_distance=0.0011)
    MAT["Orange_Trim"] = m
    # Pass 4: graphite stripe and inserts
    m, b, nt = base_mat("MAT_Graphite_Stripe", (0.014, 0.016, 0.020), metallic=0.0, rough=0.30, ior=1.5, spec=0.45, coat=0.32, coat_rough=0.10)
    noise = add_micro(m, b, nt, 0.25, 0.38, scale=42.0, mapping_scale=(1.0, 30.0, 2.0), bump_strength=0.045, bump_distance=0.0010)
    MAT["Graphite_Stripe"] = m
    m, b, nt = base_mat("MAT_Graphite_Insert", (0.022, 0.025, 0.030), metallic=0.0, rough=0.47, ior=1.45, spec=0.35, coat=0.08, coat_rough=0.18)
    add_micro(m, b, nt, 0.42, 0.55, scale=60.0, mapping_scale=(1.0, 8.0, 1.0), bump_strength=0.035, bump_distance=0.0012)
    MAT["Graphite_Insert"] = m
    # Pass 5: brushed metal
    m, b, nt = base_mat("MAT_Steel_Turned", (0.42, 0.45, 0.49), metallic=1.0, rough=0.27, anisotropic=0.65)
    add_micro(m, b, nt, 0.22, 0.34, scale=28.0, mapping_scale=(1.0, 24.0, 1.0), bump_strength=0.035, bump_distance=0.0005)
    MAT["Steel_Turned"] = m
    m, b, nt = base_mat("MAT_Titanium_Brushed", (0.82, 0.84, 0.88), metallic=1.0, rough=0.28, anisotropic=0.25)
    add_micro(m, b, nt, 0.24, 0.34, scale=30.0, mapping_scale=(1.0, 20.0, 1.0), bump_strength=0.04, bump_distance=0.0006)
    MAT["Titanium_Rod"] = m
    MAT["Titanium_Brushed"] = m
    m, b, nt = base_mat("MAT_Rubber_Pad", (0.020, 0.021, 0.024), metallic=0.0, rough=0.76, ior=1.45, spec=0.35, coat=0.0)
    add_micro(m, b, nt, 0.66, 0.86, scale=80.0, mapping_scale=(1.0, 1.0, 1.0), bump_strength=0.06, bump_distance=0.0012)
    MAT["Rubber_Pad"] = m
    m, b, nt = base_mat("MAT_Cable_Black", (0.026, 0.028, 0.032), metallic=0.0, rough=0.55, ior=1.45, spec=0.32, coat=0.0)
    add_micro(m, b, nt, 0.50, 0.62, scale=70.0, mapping_scale=(1.0, 3.0, 1.0), bump_strength=0.045, bump_distance=0.0011)
    MAT["Cable_Black"] = m
    # Pass 6: optics
    m, b, nt = base_mat("MAT_Optic_Glass", (0.022, 0.034, 0.042), metallic=0.0, rough=0.065, ior=1.52, spec=0.6, coat=0.92, coat_rough=0.02)
    MAT["Optic_Glass"] = m
    # Pass 7: emissives (restrained)
    m, b, nt = base_mat("MAT_Emit_Amber", (0.10, 0.02, 0.002), metallic=0.0, rough=0.25, emit=(1.0, 0.20, 0.020), emit_strength=3.0)
    MAT["Emit_Amber"] = m
    m, b, nt = base_mat("MAT_Emit_Amber_Hot", (0.12, 0.03, 0.003), metallic=0.0, rough=0.22, emit=(1.0, 0.31, 0.040), emit_strength=2.6)
    MAT["Emit_Hot"] = m
    m, b, nt = base_mat("MAT_Eye_Core", (0.12, 0.04, 0.005), metallic=0.0, rough=0.22)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1000, 120)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-810, 120)
    mp.inputs["Location"].default_value = (-0.957, 0.0, -0.585)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.location = (-620, 120)
    ln.operation = "LENGTH"
    nt.links.new(mp.outputs["Vector"], ln.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-430, 120)
    mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.085
    nt.links.new(ln.outputs["Value"], mr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-220, 120)
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.0; cr.elements[0].color = (1.0, 0.38, 0.025, 1.0)
    cr.elements[1].position = 0.55; cr.elements[1].color = (1.0, 0.18, 0.012, 1.0)
    cr.elements.new(0.9); cr.elements[2].color = (0.90, 0.080, 0.003, 1.0)
    cr.elements.new(1.0); cr.elements[3].color = (0.35, 0.015, 0.0005, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.55
    MAT["Eye_Core"] = m
    # Pass 8: matte warm studio floor, with radial beige-orange gradient and semi-matte sheen
    m = bpy.data.materials.new("MAT_Studio_Floor")
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (260, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (-40, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-940, 120)
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.location = (-750, 120); ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-560, 120)
    mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 28.0
    mr.clamp = True
    nt.links.new(ln.outputs["Value"], mr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-330, 140)
    cr = ramp.color_ramp; cr.interpolation = "EASE"
    stops = [(0.0, (0.58, 0.40, 0.26, 1.0)), (0.22, (0.56, 0.36, 0.22, 1.0)), (0.45, (0.44, 0.26, 0.13, 1.0)), (0.72, (0.26, 0.13, 0.055, 1.0)), (1.0, (0.14, 0.055, 0.020, 1.0))]
    cr.elements[0].position = stops[0][0]; cr.elements[0].color = stops[0][1]
    cr.elements[1].position = stops[-1][0]; cr.elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        e = cr.elements.new(pos); e.color = col
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.location = (-560, -120)
    rr.inputs["From Min"].default_value = 0.0; rr.inputs["From Max"].default_value = 14.0
    rr.inputs["To Min"].default_value = 0.27; rr.inputs["To Max"].default_value = 0.62
    nt.links.new(ln.outputs["Value"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    set_in(bsdf, "IOR", 1.45); set_in(bsdf, "Specular IOR Level", 0.5); set_in(bsdf, "Coat Weight", 0.22); set_in(bsdf, "Coat Roughness", 0.16)
    MAT["Studio_Floor"] = m
    return MAT

# ===== arachnid_body.py =====
"""ARACHNID body: dome armor, graphite stripe, panels, hatches, vents, hub bearings."""

def cluster_boxes(name, items, mat, col="ARACHNID_Body", bone=None, bevel=0.003, sharp=30.0):
    bm = bmesh.new()
    for center, size, R in items:
        sx, sy, sz = size
        Rm = R if R is not None else Matrix.Identity(3)
        M = Matrix.Translation(Vector(center)) @ Rm.to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    return make_bm_mesh(name, bm, [mat], col=col, bone=bone, smooth=True, sharp=sharp)

def add_surface_vent(name, p, normal, width, height, base_raise=0.0, slats=5, col="ARACHNID_Body", bone="B_Body"):
    n = Vector(normal).normalized()
    p = Vector(p)
    R = surface_basis(n, (1.0, 0.0, 0.0))
    u = R @ Vector((1.0, 0.0, 0.0))
    v = R @ Vector((0.0, 1.0, 0.0))
    w = R @ Vector((0.0, 0.0, 1.0))
    c0 = p + w * (base_raise + 0.014)
    add_box(name + "_Recess", c0, (width + 0.022, height + 0.022, 0.028), MAT["Graphite_Insert"], rot_matrix=R, bevel=0.010, segments=2, col=col, bone=bone)
    usable = height * 0.80
    step = usable / slats
    items = []
    for i in range(slats):
        yy = -usable * 0.5 + step * (i + 0.5)
        cc = c0 + v * yy + w * (0.014 + 0.0025)
        items.append((cc, (width * 0.82, step * 0.55, 0.006), R))
    cluster_boxes(name + "_Slats", items, MAT["Gunmetal_Satin"], col=col, bone=bone, bevel=0.0025)
    # small recessed fastener strip along the upper edge
    b = p + w * (base_raise + 0.029) + v * (height * 0.42) + u * (-width * 0.06)
    add_box(name + "_AmberTick", b, (0.035, 0.008, 0.006), MAT["Emit_Amber"], rot_matrix=R, bevel=0.003, segments=1, col=col, bone=bone)

def add_surface_hatch(name, p, normal, panel_raise, dx, dy, cover_mat, col="ARACHNID_Body", bone="B_Body"):
    n = Vector(normal).normalized()
    p = Vector(p)
    R = surface_basis(n, (1.0, 0.0, 0.0))
    u = R @ Vector((1.0, 0.0, 0.0))
    v = R @ Vector((0.0, 1.0, 0.0))
    w = R @ Vector((0.0, 0.0, 1.0))
    add_box(name + "_Gasket", p + w * (panel_raise + 0.012), (dx + 0.026, dy + 0.026, 0.024), MAT["Graphite_Insert"], rot_matrix=R, bevel=0.010, segments=2, col=col, bone=bone)
    add_box(name + "_Cover", p + w * (panel_raise + 0.036), (dx, dy, 0.028), cover_mat, rot_matrix=R, bevel=0.012, segments=2, col=col, bone=bone)
    entries = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cc = p + w * (panel_raise + 0.036) + u * (sx * dx * 0.30) + v * (sy * dy * 0.30) + w * (0.014 - 0.002)
            entries.append((cc, n, 0.008, 0.013))
    add_bolts(name + "_Bolts", entries, MAT["Titanium_Rod"], col=col, bone=bone)

def add_surface_lightbar(name, p, normal, width, height, base_raise=0.0, col="ARACHNID_Optics", bone="B_Body", hot=False):
    n = Vector(normal).normalized()
    p = Vector(p)
    R = surface_basis(n, (1.0, 0.0, 0.0))
    w = R @ Vector((0.0, 0.0, 1.0))
    add_box(name + "_Bezel", p + w * (base_raise + 0.015), (width + 0.020, height + 0.020, 0.022), MAT["Graphite_Insert"], rot_matrix=R, bevel=0.008, segments=2, col=col, bone=bone)
    add_box(name + "_Glow", p + w * (base_raise + 0.026), (width, height, 0.006), MAT["Emit_Hot" if hot else "Emit_Amber"], rot_matrix=R, bevel=0.003, segments=2, col=col, bone=bone)

def build_stripe():
    a0 = math.radians(-124.0)
    a1 = math.radians(83.0)
    rings = 26
    sec = 15
    verts = []
    expn = 3.4
    for i in range(rings + 1):
        t = i / rings
        phi = a0 + (a1 - a0) * t
        P = dome_point(phi, 0.0)
        N = dome_normal(phi, 0.0)
        e1 = Vector((0.0, 1.0, 0.0))
        w = 0.108 + 0.036 * math.sin(PI * t) ** 0.9
        h = 0.022 + 0.010 * math.sin(PI * t) ** 0.9
        for j in range(sec):
            a = 2.0 * PI * j / sec
            ca = math.cos(a); sa = math.sin(a)
            py = math.copysign(abs(ca) ** (2.0 / expn), ca) * w
            pn = math.copysign(abs(sa) ** (2.0 / expn), sa) * h
            q = P + e1 * py + N * pn
            verts.append((q.x, q.y, q.z))
    faces = []
    for i in range(rings):
        a0i = i * sec; b0i = (i + 1) * sec
        for j in range(sec):
            jn = (j + 1) % sec
            faces.append((a0i + j, a0i + jn, b0i + jn, b0i + j))
    faces.append(tuple(range(sec - 1, -1, -1)))
    off = rings * sec
    faces.append(tuple(off + j for j in range(sec)))
    return make_mesh("GEO_Dome_BlackStripe", verts, faces, [MAT["Graphite_Stripe"]], col="ARACHNID_Body", bone="B_Body", smooth=True, sharp=42.0)

def build_hub(key):
    leg = LEGS[key]
    S = leg["S"]
    h = (S - DOME_C).normalized()
    n, u, v = axis_basis(h)
    col = "ARACHNID_Chassis"
    B = "B_Body"
    RB = "B_L_" + key + "_Bearing"
    # stepped dark mechanical housing embedded into the dome shoulder
    make_axis("GEO_Hub_Housing_" + key, S - h * 0.04, h, [(-0.12, 0.105), (-0.09, 0.165), (-0.04, 0.212), (0.02, 0.232), (0.045, 0.224), (0.055, 0.196), (0.052, 0.168)], MAT["Gunmetal_Dark"], seg=32, col=col, bone=B, sharp=30.0)
    make_torus("GEO_Hub_Collar_" + key, S - h * 0.020, h, 0.226, 0.026, MAT["Orange_Trim"], major_seg=44, minor_seg=9, col=col, bone=B)
    # machined ring bearings, concentric barrels and optics-like dark inserts
    make_torus("GEO_Hub_Retainer_" + key, S + h * 0.058, h, 0.150, 0.012, MAT["Steel_Turned"], major_seg=44, minor_seg=9, col=col, bone=B)
    make_torus("GEO_Hub_BoreRing_" + key, S + h * 0.064, h, 0.122, 0.012, MAT["Gunmetal_Dark"], major_seg=40, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Hub_GraphiteRing_" + key, S + h * 0.070, h, 0.097, 0.008, MAT["Graphite_Insert"], major_seg=40, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Hub_InnerLip_" + key, S + h * 0.074, h, 0.078, 0.005, MAT["Orange_Trim"], major_seg=36, minor_seg=8, col=col, bone=B)
    # eight radial bolt heads on the outer flange
    entries = []
    for j in range(8):
        a = 2.0 * PI * j / 8 + 0.2
        pos = S + h * 0.055 + (u * math.cos(a) + v * math.sin(a)) * 0.186
        entries.append((pos, h, 0.011, 0.018))
    add_bolts("GEO_Hub_Bolts_" + key, entries, MAT["Titanium_Rod"], col=col, bone=B)
    # rotor: central plate + six machined spokes, driven around the hub axis
    make_axis("GEO_Hub_RotorPlate_" + key, S + h * 0.074, h, [(-0.008, 0.030), (-0.004, 0.056), (0.002, 0.070), (0.009, 0.065), (0.011, 0.050), (0.010, 0.038)], MAT["Gunmetal_Dark"], seg=28, col=col, bone=RB, sharp=30.0)
    items = []
    for j in range(6):
        a = 2.0 * PI * j / 6
        rad = u * math.cos(a) + v * math.sin(a)
        tan = -u * math.sin(a) + v * math.cos(a)
        R = Matrix(((rad.x, tan.x, h.x), (rad.y, tan.y, h.y), (rad.z, tan.z, h.z)))
        cc = S + h * 0.080 + rad * 0.049
        items.append((cc, (0.086, 0.028, 0.009), R))
    cluster_boxes("GEO_Hub_RotorSpokes_" + key, items, MAT["Gunmetal_Satin"], col=col, bone=RB, bevel=0.005, sharp=30.0)
    a = 0.0
    rad = u * math.cos(a) + v * math.sin(a)
    tan = -u * math.sin(a) + v * math.cos(a)
    R = Matrix(((rad.x, tan.x, h.x), (rad.y, tan.y, h.y), (rad.z, tan.z, h.z)))
    add_box("GEO_Hub_RotorMark_" + key, S + h * 0.088 + rad * 0.074, (0.020, 0.013, 0.010), MAT["Emit_Hot"], rot_matrix=R, bevel=0.003, segments=1, col="ARACHNID_Optics", bone=RB)
    # restrained amber C-arc machined into the bearing face
    arc_pts = []
    ea = math.radians(-74.0)
    eb = math.radians(172.0)
    for i in range(24):
        th = ea + (eb - ea) * i / 23
        arc_pts.append(S + h * 0.092 + (u * math.cos(th) + v * math.sin(th)) * 0.118)
    tube_loft("GEO_Hub_AmberArc_" + key, arc_pts, 0.0092, MAT["Emit_Amber"], col="ARACHNID_Optics", bone=B, rings=18, section=10)
    # small orange side indicator light near the hub base
    ind = S + h * 0.035 + u * (-0.16) + v * (-0.13)
    Rind = Matrix(((u.x, v.x, h.x), (u.y, v.y, h.y), (u.z, v.z, h.z)))
    add_box("GEO_Hub_SideTick_" + key, ind, (0.040, 0.014, 0.007), MAT["Emit_Amber"], rot_matrix=Rind, bevel=0.003, segments=1, col="ARACHNID_Optics", bone=B)

def build_body():
    # 01 rounded body blocking -> sculpted ellipsoid dome, top cap to lower rim
    make_dome("GEO_Dome_MainArmor", MAT["Orange_Deep"], ntheta=76, nphi=32, col="ARACHNID_Body", bone="B_Body")
    # 02 raised graphite stripe running front to back over the crown
    build_stripe()
    # 03 layered raised flank armor panels (panel seams are the exposed deep-orange base)
    panels = [
        ("GEO_Dome_Panel_FrontR", 0.34, 1.45, 0.10, 1.28, "Orange_Main"),
        ("GEO_Dome_Panel_FrontL", -1.45, -0.34, 0.10, 1.28, "Orange_Light"),
        ("GEO_Dome_Panel_RearR", 1.85, 2.78, 0.14, 1.34, "Orange_Light"),
        ("GEO_Dome_Panel_RearL", -2.78, -1.85, 0.14, 1.34, "Orange_Main"),
    ]
    for nm, t0, t1, p0, p1, mk in panels:
        ellipsoid_patch(nm, DOME_C, (DOME_RX, DOME_RY, DOME_RZ), p0, p1, t0, t1, 0.016, -0.012, MAT[mk], col="ARACHNID_Body", bone="B_Body", nu=8, nv=10, sharp=38.0)
    # 04 four circular shoulder hubs with machined ring bearings and rotor assemblies
    for key in LEG_ORDER:
        build_hub(key)
    # 13 graphite vent grilles on the flank armor
    vent_specs = [
        ("GEO_Dome_Vent_FR", 1.08, 0.70),
        ("GEO_Dome_Vent_FL", 1.08, -0.70),
        ("GEO_Dome_Vent_RR", 1.06, 2.30),
        ("GEO_Dome_Vent_RL", 1.06, -2.30),
    ]
    for nm, phi, th in vent_specs:
        p = dome_point(phi, th)
        n = dome_normal(phi, th)
        add_surface_vent(nm, p, n, 0.17, 0.12, base_raise=0.016, slats=5, col="ARACHNID_Body", bone="B_Body")
    # 13 service hatches with graphite gasket, orange cover and brushed fasteners
    hatch_specs = [
        ("GEO_Dome_Hatch_FR", 0.52, 0.52, 0.17, 0.12, "Orange_Main"),
        ("GEO_Dome_Hatch_FL", 0.52, -0.52, 0.17, 0.12, "Orange_Deep"),
        ("GEO_Dome_Hatch_RR", 0.58, 2.25, 0.16, 0.11, "Orange_Main"),
        ("GEO_Dome_Hatch_RL", 0.58, -2.25, 0.16, 0.11, "Orange_Main"),
    ]
    for nm, phi, th, dx, dy, mk in hatch_specs:
        p = dome_point(phi, th)
        n = dome_normal(phi, th)
        add_surface_hatch(nm, p, n, 0.016, dx, dy, MAT[mk], col="ARACHNID_Body", bone="B_Body")
    # 14 restrained amber indicator bars on front flank plates
    for nm, th in (("GEO_Dome_StatusBar_FR", 0.60), ("GEO_Dome_StatusBar_FL", -0.60)):
        phi = 1.13
        p = dome_point(phi, th)
        n = dome_normal(phi, th)
        add_surface_lightbar(nm, p, n, 0.115, 0.018, base_raise=0.016, col="ARACHNID_Optics", bone="B_Body")
    # 15 dome fasteners and rivets distributed on raised panels
    entries = []
    rivets = [(0.25, 0.45), (0.60, 0.62), (1.02, 0.64), (1.26, 1.08), (1.10, 1.35), (0.45, -0.45), (0.75, -0.65), (1.22, -1.12), (1.05, -1.35), (0.40, 2.10), (0.72, 2.40), (1.24, 2.12), (0.52, -2.10), (0.78, -2.42), (1.22, -2.80)]
    for phi, th in rivets:
        p = dome_point(phi, th)
        n = dome_normal(phi, th)
        entries.append((p + n * 0.016, n, 0.0105, 0.014))
    add_bolts("GEO_Dome_Fasteners_Ti", entries, MAT["Titanium_Rod"], col="ARACHNID_Body", bone="B_Body")
    # two broad micro-etched cover rails on the crown shoulders (small orange trim crescents)
    ellipsoid_patch("GEO_Dome_CrownRail_FR", DOME_C, (DOME_RX, DOME_RY, DOME_RZ), 0.18, 0.34, 0.38, 1.22, 0.024, -0.010, MAT["Orange_Light"], col="ARACHNID_Body", bone="B_Body", nu=6, nv=10, sharp=38.0)
    ellipsoid_patch("GEO_Dome_CrownRail_FL", DOME_C, (DOME_RX, DOME_RY, DOME_RZ), 0.18, 0.34, -1.22, -0.38, 0.024, -0.010, MAT["Orange_Trim"], col="ARACHNID_Body", bone="B_Body", nu=6, nv=10, sharp=38.0)

def build_body_all():
    build_body()
    return len(STATIC_HERO)

# ===== arachnid_heads.py =====
"""ARACHNID sensor head and lower chassis."""

SRX, SRY, SRZ = 0.27, 0.295, 0.19

def build_main_eye(p, N):
    p = Vector(p); n = Vector(N).normalized()
    col = "ARACHNID_Optics"
    B = "B_Sensor"
    # stepped dark machined eye barrel
    make_axis("GEO_Eye_Main_Barrel", p, n, [(-0.035, 0.108), (-0.018, 0.146), (0.000, 0.159), (0.024, 0.160), (0.044, 0.150), (0.058, 0.132), (0.064, 0.108), (0.066, 0.088)], MAT["Graphite_Insert"], seg=52, col=col, bone=B, sharp=26.0)
    # machined concentric rings and dark recessed separators
    make_torus("GEO_Eye_Main_OuterGunmetal", p + n * 0.061, n, 0.143, 0.016, MAT["Gunmetal_Satin"], major_seg=52, minor_seg=10, col=col, bone=B)
    make_torus("GEO_Eye_Main_DarkRing", p + n * 0.065, n, 0.116, 0.014, MAT["Gunmetal_Dark"], major_seg=48, minor_seg=9, col=col, bone=B)
    make_torus("GEO_Eye_Main_InnerSteel", p + n * 0.068, n, 0.091, 0.008, MAT["Steel_Turned"], major_seg=44, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Eye_Main_GraphiteRing", p + n * 0.071, n, 0.075, 0.006, MAT["Graphite_Insert"], major_seg=44, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Eye_Main_DarkGlassLip", p + n * 0.074, n, 0.060, 0.005, MAT["Optic_Glass"], major_seg=44, minor_seg=8, col=col, bone=B)
    # machined ridge across the lens face
    make_torus("GEO_Eye_Main_LensRidge", p + n * 0.080, n, 0.030, 0.0025, MAT["Gunmetal_Satin"], major_seg=36, minor_seg=6, col=col, bone=B)
    make_torus("GEO_Eye_Main_IrisRing", p + n * 0.083, n, 0.015, 0.0020, MAT["Steel_Turned"], major_seg=28, minor_seg=6, col=col, bone=B)
    # amber C-arc set into the aperture rim, restrained emission
    _, u, v = axis_basis(n)
    arc = []
    for i in range(24):
        a = math.radians(-80.0) + math.radians(258.0) * i / 23
        arc.append(p + n * 0.074 + (u * math.cos(a) + v * math.sin(a)) * 0.105)
    tube_loft("GEO_Eye_Main_AmberArc", arc, 0.0055, MAT["Emit_Amber"], col=col, bone=B, rings=18, section=8)
    # six perimeter fasteners
    entries = []
    for j in range(6):
        a = 2.0 * PI * j / 6 + 0.15
        pos = p + n * 0.061 + (u * math.cos(a) + v * math.sin(a)) * 0.147
        entries.append((pos, n, 0.0095, 0.013))
    add_bolts("GEO_Eye_Main_Fasteners", entries, MAT["Titanium_Rod"], col=col, bone=B)
    # emissive radial-gradient core lens
    lens_c = p + n * 0.070
    for nd in MAT["Eye_Core"].node_tree.nodes:
        if nd.bl_idname == "ShaderNodeMapping":
            nd.inputs["Location"].default_value = tuple(-lens_c)
    make_axis("GEO_Eye_Main_CoreLens", lens_c, n, [(-0.008, 0.048), (0.000, 0.056), (0.006, 0.054), (0.012, 0.048), (0.016, 0.036)], MAT["Eye_Core"], seg=48, col=col, bone=B, sharp=22.0)
    # inner machined aperture collar in front of the glowing lens
    make_torus("GEO_Eye_Main_IrisLip", lens_c + n * 0.016, n, 0.025, 0.0038, MAT["Gunmetal_Dark"], major_seg=32, minor_seg=6, col=col, bone=B)

def build_aux_eye(p, N, tag):
    p = Vector(p); n = Vector(N).normalized()
    col = "ARACHNID_Optics"
    B = "B_Sensor"
    make_axis("GEO_Eye_Aux_" + tag + "_Barrel", p, n, [(-0.022, 0.042), (-0.010, 0.062), (0.004, 0.074), (0.022, 0.078), (0.040, 0.070), (0.050, 0.054), (0.052, 0.040)], MAT["Graphite_Insert"], seg=36, col=col, bone=B, sharp=28.0)
    make_torus("GEO_Eye_Aux_" + tag + "_OrangeCollar", p + n * 0.008, n, 0.076, 0.008, MAT["Orange_Trim"], major_seg=36, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Eye_Aux_" + tag + "_GunmetalRing", p + n * 0.043, n, 0.064, 0.009, MAT["Gunmetal_Satin"], major_seg=36, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Eye_Aux_" + tag + "_GraphiteRing", p + n * 0.048, n, 0.054, 0.006, MAT["Graphite_Insert"], major_seg=32, minor_seg=7, col=col, bone=B)
    # domed coated-glass lens
    make_axis("GEO_Eye_Aux_" + tag + "_GlassLens", p + n * 0.048, n, [(-0.012, 0.044), (0.002, 0.048), (0.014, 0.046), (0.023, 0.038), (0.029, 0.026), (0.032, 0.014), (0.033, 0.006)], MAT["Optic_Glass"], seg=36, col=col, bone=B, sharp=18.0)
    # small central amber emitter and micro-ring
    make_axis("GEO_Eye_Aux_" + tag + "_Emitter", p + n * 0.081, n, [(-0.004, 0.010), (0.000, 0.0145), (0.003, 0.013), (0.004, 0.009)], MAT["Emit_Hot"], seg=24, col=col, bone=B, sharp=20.0)
    make_torus("GEO_Eye_Aux_" + tag + "_AmberRing", p + n * 0.071, n, 0.023, 0.0032, MAT["Emit_Amber"], major_seg=28, minor_seg=6, col=col, bone=B)
    entries = []
    _, u, v = axis_basis(n)
    for j in range(4):
        a = 2.0 * PI * j / 4 + 0.4
        pos = p + n * 0.045 + (u * math.cos(a) + v * math.sin(a)) * 0.070
        entries.append((pos, n, 0.0065, 0.011))
    add_bolts("GEO_Eye_Aux_" + tag + "_Fasteners", entries, MAT["Titanium_Rod"], col=col, bone=B)

def build_sensor():
    col = "ARACHNID_Sensor"
    B = "B_Sensor"
    SC = SENSOR_CENTER
    radii = (SRX, SRY, SRZ)
    # rounded orange sensor cowl as a mounted front gimbal pod
    ellipsoid_solid("GEO_Sensor_Cowl", SC, SRX, SRY, SRZ, MAT["Orange_Main"], col=col, bone=B, ntheta=64, nphi=30)
    # layered orange brow plates on both sides of the black face
    ellipsoid_patch("GEO_Sensor_Brow_R", SC, radii, 0.14, 1.48, 0.48, 1.40, 0.022, -0.014, MAT["Orange_Light"], col=col, bone=B, nu=8, nv=9, sharp=38.0)
    ellipsoid_patch("GEO_Sensor_Brow_L", SC, radii, 0.14, 1.48, -1.40, -0.48, 0.022, -0.014, MAT["Orange_Trim"], col=col, bone=B, nu=8, nv=9, sharp=38.0)
    # crown crest orange plate above the faceplate
    ellipsoid_patch("GEO_Sensor_CrownCrest", SC, radii, 0.05, 0.32, -0.28, 0.28, 0.028, -0.012, MAT["Orange_Light"], col=col, bone=B, nu=5, nv=8, sharp=38.0)
    # broad satin graphite faceplate wrapping the front of the cowl
    ellipsoid_patch("GEO_Sensor_FacePlate", SC, radii, 0.30, 1.70, -0.95, 0.95, 0.024, -0.016, MAT["Graphite_Stripe"], col=col, bone=B, nu=10, nv=14, sharp=36.0)
    # faceplate forehead status slit
    p_st = ellipsoid_point(SC, radii, 0.62, 0.0); n_st = ellipsoid_normal(SC, radii, 0.62, 0.0)
    add_surface_lightbar("GEO_Sensor_Face_Status", p_st, n_st, 0.080, 0.014, base_raise=0.024, col="ARACHNID_Optics", bone=B, hot=True)
    # main amber sensor eye at the front face
    phi_m = 1.48; th_m = 0.0
    pm = ellipsoid_point(SC, radii, phi_m, th_m); nm = ellipsoid_normal(SC, radii, phi_m, th_m)
    build_main_eye(pm + nm * 0.004, nm)
    # two smaller auxiliary optics flanking the main eye
    for tag, th in (("R", 0.56), ("L", -0.56)):
        pa = ellipsoid_point(SC, radii, 1.22, th); na = ellipsoid_normal(SC, radii, 1.22, th)
        build_aux_eye(pa + na * 0.004, na, tag)
    # small side vents on the orange brow armor
    for tag, th in (("R", 0.86), ("L", -0.86)):
        pv = ellipsoid_point(SC, radii, 0.86, th); nv = ellipsoid_normal(SC, radii, 0.86, th)
        add_surface_vent("GEO_Sensor_Vent_" + tag, pv, nv, 0.085, 0.055, base_raise=0.022, slats=4, col=col, bone=B)
    # micro fasteners along the brow/face seam
    entries = []
    for phi, th in [(0.33, 0.34), (0.33, -0.34), (0.60, 0.72), (0.60, -0.72), (0.82, 1.02), (0.82, -1.02), (1.25, 1.25), (1.25, -1.25)]:
        pp = ellipsoid_point(SC, radii, phi, th); nn = ellipsoid_normal(SC, radii, phi, th)
        off = 0.024 if abs(th) < 0.48 else 0.022
        entries.append((pp + nn * off, nn, 0.007, 0.011))
    add_bolts("GEO_Sensor_SeamFasteners", entries, MAT["Titanium_Rod"], col=col, bone=B)

def build_belly_servo(tag, side):
    c = Vector((0.48, side * 0.30, 0.37))
    axis = Vector((0.55, side * 0.45, -0.62)).normalized()
    col = "ARACHNID_Chassis"
    B = "B_Body"
    make_axis("GEO_Belly_Servo_" + tag, c, axis, [(-0.07, 0.068), (-0.04, 0.090), (-0.01, 0.103), (0.012, 0.107), (0.032, 0.100), (0.045, 0.086), (0.050, 0.068)], MAT["Gunmetal_Dark"], seg=36, col=col, bone=B, sharp=28.0)
    make_torus("GEO_Belly_Servo_" + tag + "_OrangeCollar", c, axis, 0.112, 0.016, MAT["Orange_Trim"], major_seg=36, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Belly_Servo_" + tag + "_SteelRing", c + axis * 0.040, axis, 0.073, 0.011, MAT["Steel_Turned"], major_seg=36, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Belly_Servo_" + tag + "_GraphiteRing", c + axis * 0.044, axis, 0.057, 0.006, MAT["Graphite_Insert"], major_seg=32, minor_seg=7, col=col, bone=B)
    make_axis("GEO_Belly_Servo_" + tag + "_Core", c + axis * 0.047, axis, [(-0.010, 0.035), (0.002, 0.050), (0.010, 0.045), (0.012, 0.032)], MAT["Gunmetal_Satin"], seg=32, col=col, bone=B, sharp=28.0)
    _, u, v = axis_basis(axis)
    arc = []
    for i in range(16):
        a = math.radians(-62.0) + math.radians(214.0) * i / 15
        arc.append(c + axis * 0.050 + (u * math.cos(a) + v * math.sin(a)) * 0.065)
    tube_loft("GEO_Belly_Servo_" + tag + "_AmberArc", arc, 0.0045, MAT["Emit_Amber"], col="ARACHNID_Optics", bone=B, rings=12, section=8)

def build_chassis():
    col = "ARACHNID_Chassis"
    B = "B_Body"
    # sensor gimbal neck block + twin machined gimbal rings at the cowl seam
    add_box("GEO_Sensor_GimbalBlock", (0.48, 0.0, 0.44), (0.26, 0.29, 0.16), MAT["Gunmetal_Dark"], bevel=0.028, segments=3, col=col, bone=B)
    make_torus("GEO_Sensor_GimbalRing", (0.46, 0.0, 0.57), (1.0, 0.0, 0.0), 0.215, 0.024, MAT["Gunmetal_Satin"], major_seg=48, minor_seg=8, col=col, bone=B)
    make_torus("GEO_Sensor_GimbalOrangeLip", (0.485, 0.0, 0.57), (1.0, 0.0, 0.0), 0.221, 0.016, MAT["Orange_Trim"], major_seg=48, minor_seg=8, col=col, bone=B)
    # 05 dark lower chassis capsule and belly armor rail
    ellipsoid_solid("GEO_Chassis_Core", (0.0, 0.0, 0.44), 0.50, 0.43, 0.20, MAT["Gunmetal_Dark"], col=col, bone=B, ntheta=52, nphi=22)
    add_box("GEO_Chassis_SpineRail", (0.0, 0.0, 0.293), (0.86, 0.56, 0.078), MAT["Gunmetal_Dark"], bevel=0.022, segments=2, col=col, bone=B)
    # underbody orange armor rail tucked beneath the dark hull
    add_box("GEO_Belly_OrangeRail", (-0.04, 0.0, 0.286), (0.58, 0.34, 0.052), MAT["Orange_Deep"], bevel=0.018, segments=2, col=col, bone=B)
    # central hydraulic manifold and service ribs
    add_box("GEO_Belly_Manifold", (0.10, 0.0, 0.31), (0.30, 0.29, 0.07), MAT["Graphite_Insert"], bevel=0.016, segments=2, col=col, bone=B)
    for i, x in enumerate((-0.18, 0.0, 0.18)):
        add_box("GEO_Belly_Rib_" + str(i), (-0.28 + i * 0.15, 0.0, 0.27), (0.045, 0.40, 0.055), MAT["Gunmetal_Satin"], bevel=0.012, segments=2, col=col, bone=B)
    # small hydraulic solenoids tucked into the service bay
    for tag, x, y in (("A", 0.16, -0.14), ("B", 0.16, 0.14), ("C", -0.17, 0.0)):
        make_axis("GEO_Belly_Solenoid_" + tag, (x, y, 0.31), (0.25, 0.0, 0.97), [(-0.065, 0.035), (-0.055, 0.045), (-0.020, 0.047), (0.035, 0.047), (0.052, 0.040), (0.060, 0.024)], MAT["Gunmetal_Satin"], seg=24, col=col, bone=B, sharp=32.0)
        make_torus("GEO_Belly_Solenoid_" + tag + "_Collar", (x, y, 0.31), (0.25, 0.0, 0.97), 0.046, 0.007, MAT["Titanium_Rod"], major_seg=24, minor_seg=6, col=col, bone=B)
    # two underbody servo bearings
    build_belly_servo("R", -1)
    build_belly_servo("L", 1)
    # 03/05 rounded orange rear cowl with graphite vent and restrained amber chevron
    ellipsoid_solid("GEO_Rear_Cowl", (-0.50, 0.0, 0.55), 0.24, 0.35, 0.17, MAT["Orange_Main"], col=col, bone=B, ntheta=44, nphi=20)
    # a graphite rear coupling hatch set on the back face
    add_box("GEO_Rear_Hatch_Gasket", (-0.726, 0.0, 0.615), (0.028, 0.205, 0.110), MAT["Graphite_Insert"], bevel=0.012, segments=2, col=col, bone=B)
    add_box("GEO_Rear_Hatch_Cover", (-0.748, 0.0, 0.615), (0.020, 0.168, 0.080), MAT["Orange_Light"], bevel=0.010, segments=2, col=col, bone=B)
    entries = []
    for sy in (-1, 1):
        for sz in (-1, 1):
            entries.append(((-0.752, sy * 0.070, 0.615 + sz * 0.032), (-1.0, 0.0, 0.0), 0.0075, 0.012))
    add_bolts("GEO_Rear_Hatch_Bolts", entries, MAT["Titanium_Rod"], col=col, bone=B)
    # amber U-shaped status mark on the rear cowl, constructed from three restrained bars
    add_box("GEO_Rear_Glow_Guard", (-0.736, 0.0, 0.535), (0.024, 0.205, 0.074), MAT["Graphite_Insert"], bevel=0.010, segments=2, col=col, bone=B)
    add_box("GEO_Rear_Glow_Top", (-0.754, 0.0, 0.568), (0.006, 0.130, 0.012), MAT["Emit_Amber"], bevel=0.003, segments=2, col="ARACHNID_Optics", bone=B)
    add_box("GEO_Rear_Glow_R", (-0.753, -0.060, 0.534), (0.006, 0.014, 0.046), MAT["Emit_Amber"], bevel=0.003, segments=2, col="ARACHNID_Optics", bone=B)
    add_box("GEO_Rear_Glow_L", (-0.753, 0.060, 0.534), (0.006, 0.014, 0.046), MAT["Emit_Amber"], bevel=0.003, segments=2, col="ARACHNID_Optics", bone=B)
    # 10 short rear suspension/hydraulic support struts below the cowl
    for tag, sy, sx in (("R", -1, -0.42), ("L", 1, -0.36)):
        c = Vector((sx, sy * 0.34, 0.29))
        ax = Vector((0.20, sy * 0.28, 0.94)).normalized()
        make_axis("GEO_Belly_SupportRod_" + tag, c, ax, [(-0.12, 0.026), (-0.10, 0.034), (-0.06, 0.036), (0.06, 0.036), (0.09, 0.030), (0.10, 0.020)], MAT["Titanium_Rod"], seg=20, col=col, bone=B, sharp=30.0)
        make_torus("GEO_Belly_SupportRod_" + tag + "_Collar", c, ax, 0.043, 0.008, MAT["Gunmetal_Satin"], major_seg=24, minor_seg=6, col=col, bone=B)
    # a small brushed service manifold bracket and bolts along the belly
    add_box("GEO_Belly_ServiceBracket", (-0.32, 0.0, 0.30), (0.10, 0.31, 0.06), MAT["Titanium_Brushed"], bevel=0.010, segments=2, col=col, bone=B)
    bolts = []
    for sy in (-1, 1):
        for x in (-0.35, -0.30):
            bolts.append(((x, sy * 0.13, 0.33), (0.25, 0.0, 0.97), 0.008, 0.012))
    add_bolts("GEO_Belly_BracketBolts", bolts, MAT["Steel_Turned"], col=col, bone=B)

def build_sensor_chassis():
    build_sensor()
    build_chassis()
    return len(RIGGED)

# ===== arachnid_limbs.py =====
"""ARACHNID walking legs, front manipulators, flexible service loops."""

M_JOINTS = {}
for _tag, _s in (("R", -1.0), ("L", 1.0)):
    M_JOINTS[_tag] = {
        "Arm": (Vector((0.57, _s * 0.34, 0.50)), Vector((0.88, _s * 0.50, 0.38))),
        "Fore": (Vector((0.88, _s * 0.50, 0.38)), Vector((1.00, _s * 0.38, 0.24))),
        "Wrist": (Vector((1.00, _s * 0.38, 0.24)), Vector((1.03, _s * 0.34, 0.18))),
        "FingerA1": (Vector((1.02, _s * 0.40, 0.175)), Vector((1.11, _s * 0.46, 0.130))),
        "FingerA2": (Vector((1.11, _s * 0.46, 0.130)), Vector((1.16, _s * 0.40, 0.098))),
        "FingerB1": (Vector((1.02, _s * 0.28, 0.170)), Vector((1.11, _s * 0.22, 0.128))),
        "FingerB2": (Vector((1.11, _s * 0.22, 0.128)), Vector((1.15, _s * 0.29, 0.096))),
        "Thumb": (Vector((1.04, _s * 0.34, 0.175)), Vector((1.085, _s * 0.33, 0.115))),
    }

def loft_frame(ctrl, width_ref, out_ref, t):
    P = catmull(ctrl, t)
    T = path_tangent(ctrl, t)
    wr = Vector(width_ref); orf = Vector(out_ref)
    e1 = wr - T * wr.dot(T)
    if e1.length < 1e-5:
        alt = Vector((0.0, 1.0, 0.0)); e1 = alt - T * alt.dot(T)
    if e1.length < 1e-5:
        alt = Vector((1.0, 0.0, 0.0)); e1 = alt - T * alt.dot(T)
    e1.normalize()
    e2 = T.cross(e1).normalized()
    if e2.dot(orf) < 0.0: e2 = -e2
    return P, T, e1, e2

def crescent_outer_off(t, shift_fn, thick_fn, mode):
    if mode == "overwing":
        return shift_fn(t) + thick_fn(t) + 0.012 + 0.022
    if mode == "tipleaf":
        return shift_fn(t) + thick_fn(t) + 0.008 + 0.018
    return shift_fn(t) + thick_fn(t)

def build_walk_leg(key):
    leg = LEGS[key]
    S = leg["S"]; E = leg["E"]; A = leg["A"]; TIP = leg["T"]; side = leg["side"]
    rad = Vector((S.x, S.y, 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    U = (E - S).normalized()
    LU = (A - E).normalized()
    col = "ARACHNID_Walk_Legs"
    BU = "B_L_" + key + "_Upper"
    BL = "B_L_" + key + "_Lower"
    BF = "B_L_" + key + "_Foot"
    BP = "B_L_" + key + "_Piston"

    # ===== 06/07 crescent-shaped layered orange upper armor =====
    ctrl = [
        S + rad * 0.22 + up * 0.05,
        (S + E) * 0.5 + rad * 0.16 + up * 0.10,
        S + (E - S) * 0.82 + rad * 0.07 + up * 0.05,
        E + rad * 0.01 + up * 0.01,
    ]
    wfun = lambda t: 0.110 + 0.150 * math.sin(PI * t) ** 0.9
    hfun = lambda t: 0.034 + 0.024 * math.sin(PI * t) ** 0.9
    sfun = lambda t: 0.030 + 0.045 * math.sin(PI * t)
    loft_pod("GEO_Leg_" + key + "_CrescentMain", ctrl, wfun, hfun, (1.0, 0.0, 0.0), rad, MAT["Orange_Main"], col=col, bone=BU, rings=24, section=18, expn=3.8, shift_fn=sfun, sharp=45.0)
    loft_pod("GEO_Leg_" + key + "_CrescentOverwing", ctrl, lambda t: 0.80 * wfun(t), lambda t: 0.022, (1.0, 0.0, 0.0), rad, MAT["Orange_Light"], col=col, bone=BU, rings=16, section=16, expn=3.8, shift_fn=lambda t: sfun(t) + hfun(t) + 0.012, t0=0.10, t1=0.56, sharp=45.0)
    loft_pod("GEO_Leg_" + key + "_CrescentTipLeaf", ctrl, lambda t: 0.75 * wfun(t), lambda t: 0.018, (1.0, 0.0, 0.0), rad, MAT["Orange_Trim"], col=col, bone=BU, rings=16, section=16, expn=3.8, shift_fn=lambda t: sfun(t) + hfun(t) + 0.008, t0=0.60, t1=0.92, sharp=45.0)

    # graphite inset louver on the raised overwing + smaller inset on the tip leaf
    for nm, tloc, mode, arclen, crosslen, thick, slats, mat in (
        ("GEO_Leg_" + key + "_CrescentVentA", 0.38, "overwing", 0.155, 0.058, 0.012, 4, "Graphite_Insert"),
        ("GEO_Leg_" + key + "_CrescentVentB", 0.74, "tipleaf", 0.120, 0.047, 0.010, 3, "Graphite_Insert"),
    ):
        P, Tg, e1, e2 = loft_frame(ctrl, (1.0, 0.0, 0.0), rad, tloc)
        outer = crescent_outer_off(tloc, sfun, hfun, mode)
        R = Matrix(((Tg.x, e1.x, e2.x), (Tg.y, e1.y, e2.y), (Tg.z, e1.z, e2.z)))
        c0 = P + e2 * (outer + 0.005)
        add_box(nm + "_Recess", c0, (arclen, crosslen, thick), MAT[mat], rot_matrix=R, bevel=0.008, segments=2, col=col, bone=BU)
        usable = arclen * 0.78
        step = usable / slats
        items = []
        for i in range(slats):
            off = -usable * 0.5 + step * (i + 0.5)
            cc = c0 + Tg * off + e2 * (thick * 0.5 + 0.002)
            items.append((cc, (step * 0.52, crosslen * 0.64, 0.006), R))
        cluster_boxes(nm + "_Slats", items, MAT["Gunmetal_Satin"], col=col, bone=BU, bevel=0.0025)
        # tiny amber diagnostic tick above the inset
        c_tick = c0 - Tg * (arclen * 0.34) - e1 * (crosslen * 0.28) + e2 * (thick * 0.5 + 0.003)
        add_box(nm + "_Tick", c_tick, (0.028, 0.008, 0.005), MAT["Emit_Amber"], rot_matrix=R, bevel=0.002, segments=1, col="ARACHNID_Optics", bone=BU)

    # brushed titanium fasteners on the outer crescent shoulder edges
    bolt_pts_outer = []
    for tloc, mode in ((0.16, "overwing"), (0.32, "overwing"), (0.50, "overwing"), (0.66, "tipleaf"), (0.86, "tipleaf")):
        P, Tg, e1, e2 = loft_frame(ctrl, (1.0, 0.0, 0.0), rad, tloc)
        outer = crescent_outer_off(tloc, sfun, hfun, mode)
        bolt_pts_outer.append((P + e2 * (outer + 0.001) - e1 * 0.060, e2, 0.0085, 0.012))
    add_bolts("GEO_Leg_" + key + "_CrescentBolts", bolt_pts_outer, MAT["Titanium_Rod"], col=col, bone=BU)

    # crisp graphite panel seams hugging the layered crescent faces
    for nm, tloc, mode, frac in (("CrescentSeam_Crown", 0.30, "overwing", 0.76), ("CrescentSeam_Mid", 0.585, "main", 0.72), ("CrescentSeam_Lower", 0.83, "tipleaf", 0.62)):
        P, Tg, e1, e2 = loft_frame(ctrl, (1.0, 0.0, 0.0), rad, tloc)
        outer = crescent_outer_off(tloc, sfun, hfun, mode)
        half = wfun(tloc) * (0.80 if mode == "overwing" else (0.75 if mode == "tipleaf" else 1.0)) * frac
        seam_pts = [P + e2 * (outer + 0.0035) + e1 * (o * half) for o in (-0.92, -0.45, 0.0, 0.45, 0.92)]
        tube_loft("GEO_Leg_" + key + "_" + nm, seam_pts, 0.0055, MAT["Graphite_Insert"], col=col, bone=BU, rings=10, section=6)


    # ===== 10 exposed inner linkages and telescopic brushed titanium piston =====
    tube_loft("GEO_Leg_" + key + "_UpperCoreLink", [S + U * 0.10 - rad * 0.015, (S + E) * 0.5 - rad * 0.012, E - U * 0.04], 0.040, MAT["Gunmetal_Dark"], col=col, bone=BU, rings=12, section=10)
    make_torus("GEO_Leg_" + key + "_UpperCoreCollarA", S + U * 0.23 - rad * 0.04, U, 0.047, 0.009, MAT["Steel_Turned"], major_seg=30, minor_seg=7, col=col, bone=BU)
    make_torus("GEO_Leg_" + key + "_UpperCoreCollarB", S + U * 0.42 - rad * 0.03, U, 0.043, 0.008, MAT["Gunmetal_Satin"], major_seg=28, minor_seg=7, col=col, bone=BU)
    Hs = S + U * 0.22 - rad * 0.055
    make_axis("GEO_Leg_" + key + "_PistonSleeve", Hs, U, [(-0.105, 0.030), (-0.095, 0.040), (-0.083, 0.044), (-0.050, 0.046), (0.020, 0.047), (0.055, 0.044), (0.072, 0.040), (0.082, 0.031), (0.084, 0.026)], MAT["Gunmetal_Satin"], seg=28, col=col, bone=BU, sharp=30.0)
    make_torus("GEO_Leg_" + key + "_SleeveFrontCollar", Hs + U * 0.082, U, 0.044, 0.009, MAT["Steel_Turned"], major_seg=28, minor_seg=7, col=col, bone=BU)
    make_torus("GEO_Leg_" + key + "_SleeveRearCollar", Hs - U * 0.095, U, 0.038, 0.007, MAT["Gunmetal_Satin"], major_seg=26, minor_seg=6, col=col, bone=BU)
    Hp = S + U * 0.25 - rad * 0.055
    rod_start = Hp - U * 0.02
    rod_end = Hp + U * 0.24
    rod_c = rod_start + U * 0.13
    make_axis("GEO_Leg_" + key + "_PistonRod", rod_c, U, [(-0.13, 0.018), (-0.115, 0.023), (-0.08, 0.0245), (0.08, 0.0245), (0.115, 0.021), (0.13, 0.015)], MAT["Titanium_Rod"], seg=22, col=col, bone=BP, sharp=30.0)
    make_torus("GEO_Leg_" + key + "_PistonRodCollar", Hp + U * 0.03, U, 0.031, 0.006, MAT["Steel_Turned"], major_seg=24, minor_seg=6, col=col, bone=BP)

    # ===== 09 articulated elbow bearing: orange socket collar, machined rings, restrained amber arc =====
    bn = (E - S).cross(A - E).normalized()
    make_axis("GEO_Leg_" + key + "_ElbowHousing", E, bn, [(-0.070, 0.058), (-0.050, 0.079), (-0.020, 0.094), (0.014, 0.101), (0.038, 0.094), (0.054, 0.077), (0.060, 0.050)], MAT["Gunmetal_Dark"], seg=30, col=col, bone=BL, sharp=28.0)
    make_torus("GEO_Leg_" + key + "_ElbowOrangeCollar", E + bn * 0.004, bn, 0.108, 0.021, MAT["Orange_Trim"], major_seg=36, minor_seg=8, col=col, bone=BL)
    make_torus("GEO_Leg_" + key + "_ElbowSteelRing", E + bn * 0.065, bn, 0.079, 0.014, MAT["Steel_Turned"], major_seg=36, minor_seg=8, col=col, bone=BL)
    make_torus("GEO_Leg_" + key + "_ElbowGunmetalRing", E + bn * 0.068, bn, 0.058, 0.008, MAT["Gunmetal_Satin"], major_seg=32, minor_seg=7, col=col, bone=BL)
    make_torus("GEO_Leg_" + key + "_ElbowGraphiteRing", E + bn * 0.071, bn, 0.044, 0.006, MAT["Graphite_Insert"], major_seg=30, minor_seg=7, col=col, bone=BL)
    _, ub, vb = axis_basis(bn)
    arc = []
    for i in range(18):
        a = math.radians(-72.0) + math.radians(235.0) * i / 17
        arc.append(E + bn * 0.073 + (ub * math.cos(a) + vb * math.sin(a)) * 0.051)
    tube_loft("GEO_Leg_" + key + "_ElbowAmberArc", arc, 0.0053, MAT["Emit_Amber"], col="ARACHNID_Optics", bone=BL, rings=14, section=8)
    entries = []
    for j in range(6):
        a = 2.0 * PI * j / 6 + 0.25
        entries.append((E + bn * 0.057 + (ub * math.cos(a) + vb * math.sin(a)) * 0.073, bn, 0.0085, 0.013))
    add_bolts("GEO_Leg_" + key + "_ElbowBolts", entries, MAT["Titanium_Rod"], col=col, bone=BL)
    make_axis("GEO_Leg_" + key + "_ElbowCap", E + bn * 0.073, bn, [(-0.010, 0.014), (-0.002, 0.030), (0.003, 0.032), (0.007, 0.027), (0.009, 0.018)], MAT["Titanium_Brushed"], seg=26, col=col, bone=BL, sharp=30.0)

    # ===== exposed lower linkage, brushed inner strut, and articulated shin armor =====
    tube_loft("GEO_Leg_" + key + "_LowerCoreLink", [E + LU * 0.10 - rad * 0.052, (E + A) * 0.5 - rad * 0.065, A - LU * 0.05 - rad * 0.048], 0.035, MAT["Gunmetal_Dark"], col=col, bone=BL, rings=12, section=10)
    make_axis("GEO_Leg_" + key + "_LowerStrutRod", (E + A) * 0.5 - rad * 0.065, LU, [(-0.16, 0.017), (-0.14, 0.022), (-0.10, 0.023), (0.10, 0.023), (0.14, 0.020), (0.16, 0.015)], MAT["Titanium_Rod"], seg=20, col=col, bone=BL, sharp=30.0)
    make_torus("GEO_Leg_" + key + "_LowerStrutCollar", (E + A) * 0.5 - rad * 0.065, LU, 0.031, 0.007, MAT["Steel_Turned"], major_seg=24, minor_seg=6, col=col, bone=BL)
    small_bn_axis = (LU.cross((TIP - A).normalized())).normalized()
    make_torus("GEO_Leg_" + key + "_LowerStrutKnuckle", (E + A) * 0.5 - rad * 0.065, LU, 0.042, 0.011, MAT["Gunmetal_Satin"], major_seg=28, minor_seg=7, col=col, bone=BL)

    ctrlS = [
        E + rad * 0.01 + up * 0.02,
        E + (A - E) * 0.34 + rad * 0.065 + up * 0.01,
        E + (A - E) * 0.70 + rad * 0.05 + up * 0.005,
        A + rad * 0.005,
    ]
    wS = lambda t: 0.125 * (1.0 - 0.34 * t)
    hS = lambda t: 0.045 * (1.0 - 0.36 * t)
    sS = lambda t: 0.020 + 0.050 * math.sin(PI * t) ** 0.9
    loft_pod("GEO_Leg_" + key + "_ShinMainArmor", ctrlS, wS, hS, (1.0, 0.0, 0.0), rad, MAT["Orange_Main"], col=col, bone=BL, rings=20, section=14, expn=2.8, shift_fn=sS, sharp=42.0)
    loft_pod("GEO_Leg_" + key + "_ShinOverPlate", ctrlS, lambda t: 0.82 * wS(t), lambda t: 0.020, (1.0, 0.0, 0.0), rad, MAT["Orange_Light"], col=col, bone=BL, rings=14, section=12, expn=3.0, shift_fn=lambda t: sS(t) + hS(t) + 0.008, t0=0.10, t1=0.62, sharp=42.0)
    P, Tg, e1, e2 = loft_frame(ctrlS, (1.0, 0.0, 0.0), rad, 0.82)
    outer = sS(0.82) + hS(0.82)
    R = Matrix(((Tg.x, e1.x, e2.x), (Tg.y, e1.y, e2.y), (Tg.z, e1.z, e2.z)))
    c_dark = P + e2 * (outer + 0.004)
    add_box("GEO_Leg_" + key + "_ShinSlot", c_dark, (0.155, 0.050, 0.012), MAT["Graphite_Insert"], rot_matrix=R, bevel=0.008, segments=2, col=col, bone=BL)
    add_box("GEO_Leg_" + key + "_ShinAmberSlit", c_dark + e2 * 0.010 + Tg * 0.025, (0.055, 0.016, 0.006), MAT["Emit_Amber"], rot_matrix=R, bevel=0.003, segments=2, col="ARACHNID_Optics", bone=BL)
    entries = []
    for tloc, ch in ((0.20, -0.070), (0.45, -0.075), (0.73, -0.060)):
        P, Tg, e1, e2 = loft_frame(ctrlS, (1.0, 0.0, 0.0), rad, tloc)
        outer = sS(tloc) + hS(tloc)
        entries.append((P + e2 * (outer + 0.001) - e1 * abs(ch), e2, 0.0080, 0.011))
    add_bolts("GEO_Leg_" + key + "_ShinBolts", entries, MAT["Titanium_Rod"], col=col, bone=BL)

    # ===== 11 pointed armored foot, ankle bearing, rubber contact pad and amber tip slit =====
    fdir = (TIP - A).normalized()
    foot_ctrl = [
        A + fdir * 0.015,
        A + (TIP - A) * 0.42 + rad * 0.028 + Vector((0.018, 0.0, 0.0)),
        A + (TIP - A) * 0.78 + rad * 0.016,
        TIP,
    ]
    wF = lambda t: 0.075 * (1.0 - 0.64 * t)
    hF = lambda t: 0.052 * (1.0 - 0.62 * t)
    out_f = Vector((1.0, 0.0, 0.0))
    loft_pod("GEO_Leg_" + key + "_FootCore", foot_ctrl, wF, hF, rad, out_f, MAT["Gunmetal_Dark"], col=col, bone=BF, rings=18, section=14, expn=2.4, shift_fn=lambda t: 0.0, sharp=42.0)
    loft_pod("GEO_Leg_" + key + "_FootToeArmor", foot_ctrl, lambda t: 0.50 * wF(t), lambda t: 0.014, rad, out_f, MAT["Orange_Main"], col=col, bone=BF, rings=14, section=12, expn=3.0, shift_fn=lambda t: hF(t) + 0.003, t0=0.32, t1=0.80, sharp=45.0)
    Pf, Tf, e1f, e2f = loft_frame(foot_ctrl, rad, out_f, 0.68)
    outer_f = hF(0.68) + 0.003 + 0.014
    Rf = Matrix(((Tf.x, e1f.x, e2f.x), (Tf.y, e1f.y, e2f.y), (Tf.z, e1f.z, e2f.z)))
    cf = Pf + e2f * (outer_f + 0.004)
    add_box("GEO_Leg_" + key + "_FootToeGuard", cf, (0.090, 0.038, 0.012), MAT["Graphite_Insert"], rot_matrix=Rf, bevel=0.007, segments=2, col=col, bone=BF)
    add_box("GEO_Leg_" + key + "_FootAmberSlit", cf + e2f * 0.011 - Tf * 0.008, (0.047, 0.014, 0.006), MAT["Emit_Amber"], rot_matrix=Rf, bevel=0.003, segments=2, col="ARACHNID_Optics", bone=BF)
    # rubber contact pad - bottom face is exactly at Z = 0 in the rest pose
    ellipsoid_solid("GEO_Leg_" + key + "_FootRubberPad", (TIP.x, TIP.y, 0.0160), 0.040, 0.032, 0.0160, MAT["Rubber_Pad"], col=col, bone=BF, ntheta=30, nphi=12)
    # pointed ankle joint bearing connecting lower shin to foot
    an_axis = (LU.cross(fdir)).normalized()
    make_axis("GEO_Leg_" + key + "_AnkleHousing", A, an_axis, [(-0.050, 0.044), (-0.036, 0.060), (-0.012, 0.068), (0.010, 0.070), (0.028, 0.064), (0.038, 0.050), (0.042, 0.034)], MAT["Gunmetal_Dark"], seg=26, col=col, bone=BF, sharp=28.0)
    make_torus("GEO_Leg_" + key + "_AnkleOrangeCollar", A, an_axis, 0.076, 0.016, MAT["Orange_Trim"], major_seg=30, minor_seg=7, col=col, bone=BF)
    make_torus("GEO_Leg_" + key + "_AnkleSteelRing", A + an_axis * 0.041, an_axis, 0.055, 0.010, MAT["Steel_Turned"], major_seg=30, minor_seg=7, col=col, bone=BF)
    make_torus("GEO_Leg_" + key + "_AnkleGraphiteRing", A + an_axis * 0.044, an_axis, 0.040, 0.006, MAT["Graphite_Insert"], major_seg=28, minor_seg=6, col=col, bone=BF)
    make_axis("GEO_Leg_" + key + "_AnkleCap", A + an_axis * 0.048, an_axis, [(-0.006, 0.012), (0.000, 0.022), (0.004, 0.021), (0.006, 0.015)], MAT["Titanium_Brushed"], seg=24, col=col, bone=BF, sharp=30.0)
    _, ua, va = axis_basis(an_axis)
    arc = []
    for i in range(14):
        a = math.radians(-60.0) + math.radians(200.0) * i / 13
        arc.append(A + an_axis * 0.047 + (ua * math.cos(a) + va * math.sin(a)) * 0.046)
    tube_loft("GEO_Leg_" + key + "_AnkleAmberArc", arc, 0.0045, MAT["Emit_Amber"], col="ARACHNID_Optics", bone=BF, rings=12, section=8)
    # two tiny toe-side fasteners
    add_bolts("GEO_Leg_" + key + "_FootFasteners", [(A + fdir * 0.04 + rad * 0.045 + Vector((0.02, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)), 0.0075, 0.010)], MAT["Titanium_Rod"], col=col, bone=BF)

def build_finger_phalanx(name, head, tail, bone, col, terminal=False, tip_mat="Orange_Light"):
    h = Vector(head); t = Vector(tail)
    d = (t - h).normalized()
    radf = Vector((h.x + t.x, h.y + t.y, 0.0)).normalized()
    ctrl = [h + d * 0.015, h + (t - h) * 0.45 + radf * 0.020, h + (t - h) * 0.80 + radf * 0.012, t]
    wb = lambda u: 0.032 * (1.0 - 0.55 * u)
    hb = lambda u: 0.025 * (1.0 - 0.50 * u)
    loft_pod(name + "_Core", ctrl, wb, hb, (0.0, 0.0, 1.0), radf, MAT["Gunmetal_Dark"], col=col, bone=bone, rings=10, section=10, expn=2.3, sharp=40.0)
    loft_pod(name + "_OrangeCap", ctrl, lambda u: 0.72 * wb(u), lambda u: 0.009, (0.0, 0.0, 1.0), radf, MAT[tip_mat], col=col, bone=bone, rings=8, section=10, expn=2.6, shift_fn=lambda u: hb(u) + 0.006, t0=0.16, t1=0.88, sharp=40.0)
    if terminal:
        ellipsoid_solid(name + "_RubberTip", (t.x - d.x * 0.003, t.y - d.y * 0.003, t.z), 0.018, 0.016, 0.009, MAT["Rubber_Pad"], col=col, bone=bone, ntheta=18, nphi=8)
        add_box(name + "_TipTick", (t.x - d.x * 0.020, t.y - d.y * 0.020, t.z + 0.006), (0.010, 0.008, 0.006), MAT["Emit_Amber"], bevel=0.002, segments=1, col="ARACHNID_Optics", bone=bone)
    # small dark knuckle bearing at the proximal pivot
    make_axis(name + "_Knuckle", h, d, [(-0.024, 0.018), (-0.010, 0.026), (0.008, 0.027), (0.022, 0.022), (0.026, 0.014)], MAT["Gunmetal_Satin"], seg=20, col=col, bone=bone, sharp=30.0)

def build_manipulator(tag, side):
    J = M_JOINTS[tag]
    col = "ARACHNID_Manipulators"
    BA = "B_M_" + tag + "_Arm"
    BFo = "B_M_" + tag + "_Fore"
    BW = "B_M_" + tag + "_Wrist"
    # shoulder bearing: machined dark housing, orange collar, restricted amber arc
    M0, M1 = J["Arm"]
    h0 = Vector((M0.x, M0.y, 0.07)).normalized()
    n0, u0, v0 = axis_basis(h0)
    make_axis("GEO_Manip_" + tag + "_ShoulderHousing", M0, h0, [(-0.060, 0.038), (-0.044, 0.060), (-0.020, 0.074), (0.010, 0.083), (0.030, 0.078), (0.042, 0.066), (0.046, 0.048)], MAT["Gunmetal_Dark"], seg=28, col=col, bone=BA, sharp=28.0)
    make_torus("GEO_Manip_" + tag + "_ShoulderOrangeCollar", M0, h0, 0.090, 0.017, MAT["Orange_Trim"], major_seg=32, minor_seg=8, col=col, bone=BA)
    make_torus("GEO_Manip_" + tag + "_ShoulderSteelRing", M0 + h0 * 0.039, h0, 0.062, 0.011, MAT["Steel_Turned"], major_seg=32, minor_seg=8, col=col, bone=BA)
    make_torus("GEO_Manip_" + tag + "_ShoulderGraphiteRing", M0 + h0 * 0.042, h0, 0.048, 0.006, MAT["Graphite_Insert"], major_seg=28, minor_seg=7, col=col, bone=BA)
    arc = []
    for i in range(14):
        a = math.radians(-65.0) + math.radians(215.0) * i / 13
        arc.append(M0 + h0 * 0.044 + (u0 * math.cos(a) + v0 * math.sin(a)) * 0.054)
    tube_loft("GEO_Manip_" + tag + "_ShoulderAmberArc", arc, 0.0046, MAT["Emit_Amber"], col="ARACHNID_Optics", bone=BA, rings=12, section=8)
    b_entries = []
    for j in range(4):
        a = 2.0 * PI * j / 4 + 0.35
        b_entries.append((M0 + h0 * 0.036 + (u0 * math.cos(a) + v0 * math.sin(a)) * 0.068, h0, 0.0070, 0.011))
    add_bolts("GEO_Manip_" + tag + "_ShoulderBolts", b_entries, MAT["Titanium_Rod"], col=col, bone=BA)

    Uarm = (M1 - M0).normalized()
    tube_loft("GEO_Manip_" + tag + "_ArmCore", [M0 + Uarm * 0.06 - h0 * 0.035, (M0 + M1) * 0.5 - h0 * 0.03, M1 - Uarm * 0.04], 0.032, MAT["Gunmetal_Dark"], col=col, bone=BA, rings=10, section=10)
    radm = Vector((M1.x, M1.y, 0.0)).normalized()
    ctrlA = [M0 + radm * 0.06 + Vector((0.0, 0.0, 0.02)), (M0 + M1) * 0.5 + radm * 0.07 + Vector((0.0, 0.0, 0.06)), M0 + (M1 - M0) * 0.86 + radm * 0.03 + Vector((0.0, 0.0, 0.02)), M1 + radm * 0.01 + Vector((0.0, 0.0, 0.01))]
    wA = lambda t: 0.055 + 0.045 * math.sin(PI * t) ** 0.9
    hA = lambda t: 0.032 + 0.020 * math.sin(PI * t) ** 0.9
    sA = lambda t: 0.020 + 0.015 * math.sin(PI * t) ** 0.9
    loft_pod("GEO_Manip_" + tag + "_ArmArmor", ctrlA, wA, hA, (0.0, 0.0, 1.0), radm, MAT["Orange_Main"], col=col, bone=BA, rings=15, section=14, expn=2.7, shift_fn=sA, sharp=42.0)
    loft_pod("GEO_Manip_" + tag + "_ArmOverPlate", ctrlA, lambda t: 0.80 * wA(t), lambda t: 0.016, (0.0, 0.0, 1.0), radm, MAT["Orange_Light"], col=col, bone=BA, rings=12, section=12, expn=3.0, shift_fn=lambda t: sA(t) + hA(t) + 0.008, t0=0.12, t1=0.66, sharp=42.0)
    P, Tg, e1, e2 = loft_frame(ctrlA, (0.0, 0.0, 1.0), radm, 0.38)
    outerA = sA(0.38) + hA(0.38) + 0.008 + 0.016
    R = Matrix(((Tg.x, e1.x, e2.x), (Tg.y, e1.y, e2.y), (Tg.z, e1.z, e2.z)))
    c_vent = P + e2 * (outerA + 0.004)
    add_box("GEO_Manip_" + tag + "_ArmInsetGuard", c_vent, (0.115, 0.040, 0.010), MAT["Graphite_Insert"], rot_matrix=R, bevel=0.007, segments=2, col=col, bone=BA)
    slats = []
    usable = 0.090; step = usable / 3.0
    for i in range(3):
        off = -usable * 0.5 + step * (i + 0.5)
        slats.append((c_vent + Tg * off + e2 * 0.007, (step * 0.52, 0.026, 0.005), R))
    cluster_boxes("GEO_Manip_" + tag + "_ArmInsetSlats", slats, MAT["Gunmetal_Satin"], col=col, bone=BA, bevel=0.002)
    add_bolts("GEO_Manip_" + tag + "_ArmBolts", [(loft_frame(ctrlA, (0.0, 0.0, 1.0), radm, 0.22)[0] + radm * (sA(0.22) + hA(0.22) + 0.008 + 0.016), radm, 0.0065, 0.010), (loft_frame(ctrlA, (0.0, 0.0, 1.0), radm, 0.75)[0] + radm * (sA(0.75) + hA(0.75)), radm, 0.0065, 0.010)], MAT["Titanium_Rod"], col=col, bone=BA)

    # elbow joint
    M2, M3 = J["Fore"]
    Ufore = (M2 - M1).normalized()
    bn = (M1 - M0).cross(M2 - M1).normalized()
    make_axis("GEO_Manip_" + tag + "_ElbowHousing", M1, bn, [(-0.048, 0.036), (-0.030, 0.050), (-0.006, 0.062), (0.014, 0.065), (0.028, 0.059), (0.036, 0.048), (0.038, 0.034)], MAT["Gunmetal_Dark"], seg=26, col=col, bone=BFo, sharp=28.0)
    make_torus("GEO_Manip_" + tag + "_ElbowOrangeCollar", M1, bn, 0.078, 0.015, MAT["Orange_Trim"], major_seg=30, minor_seg=7, col=col, bone=BFo)
    make_torus("GEO_Manip_" + tag + "_ElbowSteelRing", M1 + bn * 0.038, bn, 0.056, 0.010, MAT["Steel_Turned"], major_seg=30, minor_seg=7, col=col, bone=BFo)
    make_torus("GEO_Manip_" + tag + "_ElbowGraphiteRing", M1 + bn * 0.040, bn, 0.044, 0.006, MAT["Graphite_Insert"], major_seg=28, minor_seg=6, col=col, bone=BFo)
    _, ub, vb = axis_basis(bn)
    arc = []
    for i in range(13):
        a = math.radians(-62.0) + math.radians(205.0) * i / 12
        arc.append(M1 + bn * 0.042 + (ub * math.cos(a) + vb * math.sin(a)) * 0.046)
    tube_loft("GEO_Manip_" + tag + "_ElbowAmberArc", arc, 0.0042, MAT["Emit_Amber"], col="ARACHNID_Optics", bone=BFo, rings=10, section=8)
    add_bolts("GEO_Manip_" + tag + "_ElbowBolts", [(M1 + bn * 0.036 + (ub * math.cos(a) + vb * math.sin(a)) * 0.061, bn, 0.0065, 0.010) for a in (0.4, 1.97, 3.54, 5.11)], MAT["Titanium_Rod"], col=col, bone=BFo)
    tube_loft("GEO_Manip_" + tag + "_ForeCore", [M1 + Ufore * 0.05 - bn * 0.035, (M1 + M2) * 0.5 - bn * 0.03, M2 - Ufore * 0.03], 0.027, MAT["Gunmetal_Dark"], col=col, bone=BFo, rings=9, section=10)
    radf = Vector((M1.x + M2.x, M1.y + M2.y, 0.0)).normalized()
    ctrlF = [M1 + radf * 0.035 + Vector((0.0, 0.0, 0.01)), (M1 + M2) * 0.50 + radf * 0.055 + Vector((0.0, 0.0, 0.02)), M1 + (M2 - M1) * 0.82 + radf * 0.025, M2 + radf * 0.01]
    wFo = lambda t: 0.040 + 0.028 * math.sin(PI * t) ** 0.9
    hFo = lambda t: 0.026 + 0.016 * math.sin(PI * t) ** 0.9
    sFo = lambda t: 0.016 + 0.015 * math.sin(PI * t) ** 0.9
    loft_pod("GEO_Manip_" + tag + "_ForeArmor", ctrlF, wFo, hFo, (0.0, 0.0, 1.0), radf, MAT["Orange_Main"], col=col, bone=BFo, rings=13, section=12, expn=2.7, shift_fn=sFo, sharp=42.0)
    loft_pod("GEO_Manip_" + tag + "_ForeOverPlate", ctrlF, lambda t: 0.80 * wFo(t), lambda t: 0.014, (0.0, 0.0, 1.0), radf, MAT["Orange_Light"], col=col, bone=BFo, rings=10, section=10, expn=3.0, shift_fn=lambda t: sFo(t) + hFo(t) + 0.007, t0=0.15, t1=0.65, sharp=42.0)
    P, Tg, e1, e2 = loft_frame(ctrlF, (0.0, 0.0, 1.0), radf, 0.57)
    outerF = sFo(0.57) + hFo(0.57)
    R = Matrix(((Tg.x, e1.x, e2.x), (Tg.y, e1.y, e2.y), (Tg.z, e1.z, e2.z)))
    c_slot = P + e2 * (outerF + 0.003)
    add_box("GEO_Manip_" + tag + "_ForeSlotGuard", c_slot, (0.085, 0.028, 0.009), MAT["Graphite_Insert"], rot_matrix=R, bevel=0.006, segments=2, col=col, bone=BFo)
    add_box("GEO_Manip_" + tag + "_ForeAmberTick", c_slot + e2 * 0.007 - Tg * 0.018, (0.033, 0.010, 0.005), MAT["Emit_Amber"], rot_matrix=R, bevel=0.002, segments=1, col="ARACHNID_Optics", bone=BFo)

    # wrist ring and palm block
    bn2 = (M2 - M1).cross(M3 - M2).normalized()
    make_axis("GEO_Manip_" + tag + "_WristHousing", M2, bn2, [(-0.040, 0.028), (-0.024, 0.040), (-0.004, 0.052), (0.012, 0.054), (0.026, 0.048), (0.034, 0.038), (0.036, 0.025)], MAT["Gunmetal_Dark"], seg=24, col=col, bone=BW, sharp=28.0)
    make_torus("GEO_Manip_" + tag + "_WristOrangeCollar", M2, bn2, 0.060, 0.012, MAT["Orange_Trim"], major_seg=28, minor_seg=7, col=col, bone=BW)
    make_torus("GEO_Manip_" + tag + "_WristSteelRing", M2 + bn2 * 0.033, bn2, 0.045, 0.008, MAT["Steel_Turned"], major_seg=28, minor_seg=7, col=col, bone=BW)
    make_torus("GEO_Manip_" + tag + "_WristGraphiteRing", M2 + bn2 * 0.035, bn2, 0.034, 0.005, MAT["Graphite_Insert"], major_seg=26, minor_seg=6, col=col, bone=BW)
    # exposed wrist stem linking the forearm armor to the palm block
    tube_loft("GEO_Manip_" + tag + "_WristStem", [M2 - bn2 * 0.015, (M2 + M3) * 0.5 + bn2 * 0.025, M3], 0.030, MAT["Gunmetal_Dark"], col=col, bone=BW, rings=8, section=10)
    make_torus("GEO_Manip_" + tag + "_WristStemCollar", (M2 + M3) * 0.5 + bn2 * 0.025, bn2, 0.035, 0.007, MAT["Steel_Turned"], major_seg=24, minor_seg=6, col=col, bone=BW)
    # palm core and knuckle cover
    add_box("GEO_Manip_" + tag + "_PalmCore", (M3.x, M3.y, M3.z + 0.005), (0.100, 0.086, 0.064), MAT["Gunmetal_Dark"], bevel=0.018, segments=2, col=col, bone=BW)
    add_box("GEO_Manip_" + tag + "_PalmGuard", (M3.x + 0.005, M3.y, M3.z + 0.042), (0.076, 0.062, 0.022), MAT["Orange_Light"], bevel=0.010, segments=2, col=col, bone=BW)
    add_box("GEO_Manip_" + tag + "_PalmServiceSlot", (M3.x + 0.020, M3.y, M3.z + 0.054), (0.038, 0.030, 0.010), MAT["Graphite_Insert"], bevel=0.006, segments=2, col=col, bone=BW)
    # three articulated digits: opposing pincer pair (two phalanges each) and central thumb (one phalanx)
    build_finger_phalanx("GEO_Manip_" + tag + "_FingerA1", J["FingerA1"][0], J["FingerA1"][1], "B_M_" + tag + "_FingerA1", col, terminal=False, tip_mat="Orange_Light")
    build_finger_phalanx("GEO_Manip_" + tag + "_FingerA2", J["FingerA2"][0], J["FingerA2"][1], "B_M_" + tag + "_FingerA2", col, terminal=True, tip_mat="Orange_Trim")
    build_finger_phalanx("GEO_Manip_" + tag + "_FingerB1", J["FingerB1"][0], J["FingerB1"][1], "B_M_" + tag + "_FingerB1", col, terminal=False, tip_mat="Orange_Light")
    build_finger_phalanx("GEO_Manip_" + tag + "_FingerB2", J["FingerB2"][0], J["FingerB2"][1], "B_M_" + tag + "_FingerB2", col, terminal=True, tip_mat="Orange_Trim")
    build_finger_phalanx("GEO_Manip_" + tag + "_Thumb", J["Thumb"][0], J["Thumb"][1], "B_M_" + tag + "_Thumb", col, terminal=True, tip_mat="Orange_Light")

def build_cables():
    col = "ARACHNID_Chassis"
    B = "B_Body"
    hose_specs = [
        ("GEO_Hose_Front_R", [(0.49, -0.16, 0.41), (0.56, -0.25, 0.34), (0.68, -0.40, 0.26), (0.75, -0.56, 0.30), (0.62, -0.68, 0.53), (0.34, -0.70, 0.77)], 0.036),
        ("GEO_Hose_Front_L", [(0.49, 0.16, 0.41), (0.56, 0.25, 0.34), (0.68, 0.40, 0.26), (0.75, 0.56, 0.30), (0.62, 0.68, 0.53), (0.34, 0.70, 0.77)], 0.036),
        ("GEO_Hose_Rear_R", [(-0.30, -0.14, 0.36), (-0.52, -0.25, 0.26), (-0.72, -0.50, 0.24), (-0.68, -0.72, 0.44), (-0.38, -0.70, 0.74)], 0.031),
        ("GEO_Hose_Rear_L", [(-0.30, 0.14, 0.36), (-0.52, 0.25, 0.26), (-0.72, 0.50, 0.24), (-0.68, 0.72, 0.44), (-0.38, 0.70, 0.74)], 0.031),
    ]
    for nm, pts, rr in hose_specs:
        ctrl = [Vector(p) for p in pts]
        tube_loft(nm, ctrl, rr, MAT["Cable_Black"], col=col, bone=B, section=12, ribbed=True, rib_amp=0.155, smooth=True, sharp=None)
        # rolled steel hose couplings at two points along each service loop
        for tloc, j in ((0.16, 0), (0.86, 1)):
            P = catmull(ctrl, tloc); Tg = path_tangent(ctrl, tloc)
            make_torus(nm + "_Clamp_" + str(j), P, Tg, rr * 1.28, 0.008, MAT["Steel_Turned"], major_seg=28, minor_seg=7, col=col, bone=B)
            make_torus(nm + "_ClampLip_" + str(j), P + Tg * 0.018, Tg, rr * 1.18, 0.005, MAT["Gunmetal_Satin"], major_seg=24, minor_seg=6, col=col, bone=B)

    # flexible dangling service loops: FK-driven cable bones with subtle sway
    loop_specs = [
        ("GEO_Cable_Loop_R", "B_Cable_R", [(-0.16, -0.30, 0.35), (-0.24, -0.36, 0.27), (-0.36, -0.43, 0.19), (-0.45, -0.37, 0.21), (-0.41, -0.28, 0.31), (-0.26, -0.26, 0.34)]),
        ("GEO_Cable_Loop_L", "B_Cable_L", [(-0.16, 0.30, 0.35), (-0.24, 0.36, 0.27), (-0.36, 0.43, 0.19), (-0.45, 0.37, 0.21), (-0.41, 0.28, 0.31), (-0.26, 0.26, 0.34)]),
    ]
    for nm, bone, pts in loop_specs:
        ctrl = [Vector(p) for p in pts]
        tube_loft(nm, ctrl, 0.025, MAT["Cable_Black"], col=col, bone=bone, section=10, ribbed=True, rib_amp=0.12, smooth=True, sharp=None)
        # attachment boot at the belly anchor
        P0 = catmull(ctrl, 0.0); T0 = path_tangent(ctrl, 0.0)
        make_axis(nm + "_Boot", P0, T0, [(-0.030, 0.025), (-0.018, 0.038), (0.010, 0.040), (0.026, 0.034), (0.030, 0.024)], MAT["Gunmetal_Satin"], seg=22, col=col, bone=bone, sharp=30.0)
        make_torus(nm + "_BootClamp", P0 + T0 * 0.03, T0, 0.041, 0.008, MAT["Steel_Turned"], major_seg=24, minor_seg=7, col=col, bone=bone)

    # short ribbed sensor harness conduits looping under the cowl
    for tag, s in (("R", -1.0), ("L", 1.0)):
        ctrl = [Vector((0.56, s * 0.10, 0.43)), Vector((0.62, s * 0.17, 0.33)), Vector((0.72, s * 0.22, 0.29)), Vector((0.72, s * 0.13, 0.37)), Vector((0.58, s * 0.08, 0.46))]
        tube_loft("GEO_Sensor_Harness_" + tag, ctrl, 0.022, MAT["Cable_Black"], col="ARACHNID_Sensor", bone="B_Sensor", section=10, rings=22, ribbed=True, rib_amp=0.16, smooth=True, sharp=None)
        P0 = catmull(ctrl, 0.0); T0 = path_tangent(ctrl, 0.0)
        make_torus("GEO_Sensor_Harness_" + tag + "_BootClamp", P0 + T0 * 0.012, T0, 0.029, 0.006, MAT["Steel_Turned"], major_seg=24, minor_seg=6, col="ARACHNID_Sensor", bone="B_Sensor")

def build_all_limbs():
    for key in LEG_ORDER:
        build_walk_leg(key)
    for tag, s in (("R", -1.0), ("L", 1.0)):
        build_manipulator(tag, s)
    build_cables()
    return len(RIGGED)

# ===== arachnid_studio.py =====
"""ARACHNID studio: seamless cove floor, tracked softbox rig, camera and color pipeline."""
import bpy, math
from mathutils import Vector, Matrix

TX0 = 0.0
CAM_TARGET_Z = 0.40
CAM_DIST_HERO = 8.2
CAM_AZ = math.radians(CAM_AZ_DEG)
CAM_EL = math.radians(CAM_EL_DEG)
STUDIO = {}

def cam_offset(d=CAM_DIST_HERO):
    return Vector((d * math.cos(CAM_EL) * math.sin(CAM_AZ), -d * math.cos(CAM_EL) * math.cos(CAM_AZ), d * math.sin(CAM_EL)))

def make_area_light(name, rel_pos, energy, color, size_x, size_y, spread_deg=160.0, rig=None, target=None):
    ld = bpy.data.lights.new(name + "_data", "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    ld.spread = math.radians(spread_deg)
    ld.use_shadow = True
    ob = bpy.data.objects.new(name, ld)
    COLS["ARACHNID_Lights"].objects.link(ob)
    ob.parent = rig
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.location = Vector(rel_pos)
    tc = ob.constraints.new(type="TRACK_TO")
    tc.name = "AimAtStudioTarget"
    tc.target = target
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    return ob

def build_studio(scene):
    # ----- seamless floor/backdrop: one large semi-matte plane, no horizon because all camera rays look downward -----
    n = 44
    lo, hi = -110.0, 110.0
    zf = -0.0025
    verts = []
    for i in range(n + 1):
        x = lo + (hi - lo) * i / n
        for j in range(n + 1):
            y = lo + (hi - lo) * j / n
            verts.append((x, y, zf))
    faces = []
    for i in range(n):
        for j in range(n):
            a = i * (n + 1) + j; b = (i + 1) * (n + 1) + j; c = (i + 1) * (n + 1) + j + 1; d = i * (n + 1) + j + 1
            faces.append((a, b, c, d))
    make_mesh("Studio_Floor", verts, faces, [MAT["Studio_Floor"]], col="ARACHNID_Studio", smooth=True, sharp=None, recalc=True)

    # ----- camera target / tracked lights rig -----
    cam_col = COLS["ARACHNID_Cameras"]
    light_col = COLS["ARACHNID_Lights"]
    target = bpy.data.objects.new("CTL_Cam_Target", None)
    target.empty_display_type = "PLAIN_AXES"; target.empty_display_size = 0.25
    cam_col.objects.link(target)
    target.location = (TX0, 0.0, CAM_TARGET_Z)
    rig = bpy.data.objects.new("CTL_LightRig", None)
    rig.empty_display_type = "CUBE"; rig.empty_display_size = 0.30
    light_col.objects.link(rig)
    rig.location = (TX0, 0.0, 0.0)

    # key = camera-left warm large softbox; fill = camera-right cool-neutral softbox; rim = amber grazing back edge; top strip; amber floor wash
    lights = [
        ("LGT_Key_Softbox", (-3.75, -3.10, 4.35), 300.0, (1.0, 0.82, 0.62), 4.2, 2.8, 170.0),
        ("LGT_Fill_Softbox", (4.45, -2.20, 2.90), 115.0, (0.85, 0.90, 1.0), 3.4, 2.4, 175.0),
        ("LGT_Rim_Amber_Back", (-1.65, 4.15, 3.55), 320.0, (1.0, 0.48, 0.20), 2.4, 1.3, 72.0),
        ("LGT_Rim_Warm_Back", (1.45, 4.45, 3.45), 135.0, (1.0, 0.75, 0.50), 2.4, 1.4, 82.0),
        ("LGT_Top_Strip", (0.0, 0.25, 6.0), 70.0, (1.0, 0.90, 0.80), 4.8, 3.2, 150.0),
        ("LGT_Floor_Warm_Wash", (-2.3, 6.1, 4.6), 170.0, (1.0, 0.55, 0.28), 7.0, 4.2, 118.0),
    ]
    for args in lights:
        make_area_light(args[0], args[1], args[2], args[3], args[4], args[5], args[6], rig=rig, target=target)

    # ----- hero camera: 70 mm, 3/4 front-right studio composition, slight physical DOF -----
    cd = bpy.data.cameras.new("CAM_Arachnid_Hero_data")
    cd.lens = CAM_LENS_MM
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 220.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 6.3
    cd.dof.aperture_blades = 7
    cam = bpy.data.objects.new("CAM_Arachnid_Hero", cd)
    cam_col.objects.link(cam)
    off = cam_offset()
    cam.location = target.location + off
    tc = cam.constraints.new(type="TRACK_TO")
    tc.name = "TrackStudioTarget"
    tc.target = target
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    scene.camera = cam

    # ----- warm neutral studio ambience -----
    world = bpy.data.worlds.new("ARACHNID_Studio_World")
    world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (-200, 0)
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (120, 0)
    bg.inputs["Color"].default_value = (0.09, 0.060, 0.038, 1.0)
    bg.inputs["Strength"].default_value = 0.22
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # ----- final color pipeline: AgX, restrained Fog Glow halo, Cycles high-quality defaults -----
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "AgX"
    for cand in ("AgX - High Contrast", "High Contrast", "AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            scene.view_settings.look = cand
            break
        except Exception:
            pass
    scene.view_settings.exposure = -0.25
    scene.view_settings.gamma = 1.0
    scene.display_settings.display_device = "sRGB"
    scene.render.film_transparent = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 35
    scene.render.use_compositing = True
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    c = scene.cycles
    c.device = "GPU"
    c.samples = 96
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.018
    if hasattr(c, "adaptive_min_samples"): c.adaptive_min_samples = 16
    c.use_denoising = True
    try: c.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    if hasattr(c, "denoising_input_passes"): c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(c, "denoising_use_gpu"): c.denoising_use_gpu = True
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 4
    c.transmission_bounces = 6
    c.transparent_max_bounces = 8
    c.sample_clamp_indirect = 10.0
    if hasattr(c, "use_light_tree"): c.use_light_tree = True
    try: scene.render.use_motion_blur = False
    except Exception: pass

    # 5.3 compositor node group for subtle optical glare (legacy scene.node_tree was removed)
    ct = bpy.data.node_groups.new("ARACHNID_Compositor", "CompositorNodeTree")
    scene.compositing_node_group = ct
    try: scene.use_nodes = True
    except Exception: pass
    ct.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ct.nodes.new("CompositorNodeRLayers"); rl.location = (-520, 0)
    gl = ct.nodes.new("CompositorNodeGlare"); gl.location = (-220, 0)
    gl.inputs["Type"].default_value = "Fog Glow"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 1.10
    gl.inputs["Strength"].default_value = 0.22
    gl.inputs["Size"].default_value = 0.45
    gl.inputs["Saturation"].default_value = 0.85
    gout = ct.nodes.new("NodeGroupOutput"); gout.location = (120, 0)
    ct.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ct.links.new(gl.outputs["Image"], gout.inputs[0])
    STUDIO.update({"camera": cam, "cam_target": target, "light_rig": rig, "floor": bpy.data.objects.get("Studio_Floor")})
    return STUDIO

# ===== arachnid_rig.py =====
"""ARACHNID armature rig: IK walking legs, FK manipulators, gait animation, camera/lights choreography, QC metrics."""
import bpy, math, json
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view

CAM_V_HOLD = 1.20
CAM_V_AT_SIX = 0.0
FOOT_REST_Q = {}
RIG = None
RIG_POSE = {}
IK_INFO = {}

def clamp01(x):
    return max(0.0, min(1.0, x))

def smoothstep(x):
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)

def body_x(t):
    dur = T_RAMP_END - T_RAMP_START
    if t <= T_RAMP_START:
        return 0.0
    ramp_x = 0.5 * V_WALK * dur
    if t <= T_RAMP_END:
        return 0.5 * (V_WALK / dur) * (t - T_RAMP_START) ** 2
    return ramp_x + V_WALK * (t - T_RAMP_END)

def body_state(t):
    dur = T_RAMP_END - T_RAMP_START
    tr = clamp01((t - T_RAMP_START) / dur) if t >= T_RAMP_START else 0.0
    crouch = -0.026 * math.sin(PI * tr) if t <= T_RAMP_END else 0.0
    gu = t - T_GAIT_START
    win = smoothstep(clamp01(gu / 0.65)) if gu > 0.0 else 0.0
    bob = -0.014 * win * math.cos(2.0 * PI * gu / GAIT_PERIOD) if gu > 0.0 else 0.0
    sway = 0.010 * win * math.sin(2.0 * PI * gu / GAIT_PERIOD + 0.5) if gu > 0.0 else 0.0
    rx = 0.008 * win * math.sin(2.0 * PI * gu / GAIT_PERIOD + 0.3) if gu > 0.0 else 0.0
    ry = 0.004 * win * math.cos(2.0 * PI * gu / GAIT_PERIOD) if gu > 0.0 else 0.0
    rz = 0.011 * win * math.sin(2.0 * PI * gu / GAIT_PERIOD + 0.45) if gu > 0.0 else 0.0
    return (body_x(t), sway, crouch + bob), (rx, ry, rz)

def leg_first_swing(key):
    return T_GAIT_START + (0.0 if LEGS[key]["pair"] == "A" else GAIT_PERIOD * 0.5)

def leg_target(t, key):
    leg = LEGS[key]
    X0 = leg["A"].x
    Y0 = leg["A"].y
    first = leg_first_swing(key)
    rel = t - first
    if rel <= 0.0:
        return Vector((X0, Y0, ANKLE_Z)), 0.0, "stance"
    k = int(math.floor(rel / GAIT_PERIOD))
    u = (rel - k * GAIT_PERIOD) / SWING_DURATION
    old = X0 + k * STRIDE
    if u <= 0.0:
        return Vector((old, Y0, ANKLE_Z)), 0.0, "stance"
    if u >= 1.0:
        return Vector((old + STRIDE, Y0, ANKLE_Z)), 0.0, "stance"
    x = old + STRIDE * smoothstep(u)
    z = ANKLE_Z + FOOT_LIFT * (math.sin(PI * u) ** 1.35)
    pitch = -0.075 * (math.sin(PI * u) ** 1.2)
    return Vector((x, Y0, z)), pitch, "swing"

CAM_PAN_START = 1.2
CAM_RAMP_END = 2.3
CAM_HOLD_END = 4.333

CAM_TARGET_X_AT_SIX = 4.10
CAM_TARGET_X_END = 4.00

def cam_target_x(t):
    # camera pan accelerates, holds while tracking, then decelerates to zero pan speed at t=6;
    # it then eases back 10 cm while the robot walks beyond the right edge (no fade, no stop in front of camera).
    V = CAM_V_HOLD
    if t <= CAM_PAN_START:
        return TX0
    ramp_dur = CAM_RAMP_END - CAM_PAN_START
    if t <= CAM_RAMP_END:
        return TX0 + V * (t - CAM_PAN_START) ** 2 / (2.0 * ramp_dur)
    x = TX0 + 0.5 * V * ramp_dur
    if t <= CAM_HOLD_END:
        return x + V * (t - CAM_RAMP_END)
    x += V * (CAM_HOLD_END - CAM_RAMP_END)
    decel_dur = 6.0 - CAM_HOLD_END
    if t <= 6.0:
        s = t - CAM_HOLD_END
        return x + V * s - 0.5 * V * s * s / decel_dur
    s = clamp01((t - 6.0) / 2.5)
    return CAM_TARGET_X_AT_SIX - (CAM_TARGET_X_AT_SIX - CAM_TARGET_X_END) * smoothstep(s)

def camera_state(t):
    tx = cam_target_x(t)
    # constant telephoto studio framing: the pan itself decelerates and stops while the robot walks beyond the frame (no fade, no zoom trick)
    off = cam_offset()
    target_loc = Vector((tx, 0.0, CAM_TARGET_Z))
    cam_loc = Vector((tx + off.x, off.y, CAM_TARGET_Z + off.z))
    return target_loc, cam_loc

def hub_info(key):
    S = LEGS[key]["S"]
    h = (S - DOME_C).normalized()
    return h, S + h * 0.06, S + h * 0.18

def piston_head(key):
    leg = LEGS[key]
    S = leg["S"]; E = leg["E"]
    U = (E - S).normalized()
    rad = Vector((S.x, S.y, 0.0)).normalized()
    return S + U * 0.25 - rad * 0.055

def build_armature(scene):
    global RIG, RIG_POSE, IK_INFO
    arm = bpy.data.armatures.new("ARACHNID_Rig_Data")
    rig = bpy.data.objects.new("RIG_Arachnid", arm)
    col = COLS["ARACHNID_Rig"]
    col.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    def add_bone(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_connect = False
        b.use_deform = True
        if parent is not None:
            b.parent = eb[parent]
        return b
    add_bone("B_Body", (0.0, 0.0, 0.35), (0.0, 0.0, 0.80))
    add_bone("B_Sensor", SENSOR_CENTER, SENSOR_CENTER + Vector((0.20, 0.0, 0.0)), "B_Body")
    add_bone("B_Cable_R", (-0.16, -0.30, 0.35), (-0.24, -0.36, 0.27), "B_Body")
    add_bone("B_Cable_L", (-0.16, 0.30, 0.35), (-0.24, 0.36, 0.27), "B_Body")
    for key in LEG_ORDER:
        leg = LEGS[key]
        S, E, A, TIP = leg["S"], leg["E"], leg["A"], leg["T"]
        U = (E - S).normalized()
        up = "B_L_" + key + "_Upper"
        lo = "B_L_" + key + "_Lower"
        ft = "B_L_" + key + "_Foot"
        add_bone(up, S, E, "B_Body")
        add_bone(lo, E, A, up)
        add_bone(ft, A, TIP, lo)
        Hp = piston_head(key)
        add_bone("B_L_" + key + "_Piston", Hp, Hp + U * 0.20, up)
        h, hhead, htail = hub_info(key)
        add_bone("B_L_" + key + "_Bearing", hhead, htail, "B_Body")
    for tag in ("R", "L"):
        J = M_JOINTS[tag]
        names = list(J.keys())
        for nm in names:
            head, tail = J[nm]
            if nm == "Arm":
                parent = "B_Body"
            elif nm == "Fore":
                parent = "B_M_" + tag + "_Arm"
            elif nm == "Wrist":
                parent = "B_M_" + tag + "_Fore"
            elif nm == "FingerA2":
                parent = "B_M_" + tag + "_FingerA1"
            elif nm == "FingerB2":
                parent = "B_M_" + tag + "_FingerB1"
            else:
                parent = "B_M_" + tag + "_Wrist"
            add_bone("B_M_" + tag + "_" + nm, head, tail, parent)
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = False
    rig["rig_kind"] = "armature: IK walking legs + FK manipulators"
    RIG = rig

    # IK ankle targets (world-planted), pole targets parented to the rig, world-space foot orientation controls
    for key in LEG_ORDER:
        leg = LEGS[key]
        S, E, A = leg["S"], leg["E"], leg["A"]
        tgt = bpy.data.objects.new("CTL_IK_" + key + "_Ankle", None)
        tgt.empty_display_type = "SPHERE"; tgt.empty_display_size = 0.10
        col.objects.link(tgt); tgt.location = A
        pole_loc = S + (E - S) * 0.5 + 2.5 * (E - (S + A) * 0.5)
        pole = bpy.data.objects.new("CTL_Pole_" + key, None)
        pole.empty_display_type = "SPHERE"; pole.empty_display_size = 0.15
        col.objects.link(pole); pole.parent = rig; pole.location = pole_loc
        foot_bone = "B_L_" + key + "_Foot"
        q0 = arm.bones[foot_bone].matrix_local.to_quaternion()
        fo = bpy.data.objects.new("CTL_FootRot_" + key, None)
        fo.empty_display_type = "ARROWS"; fo.empty_display_size = 0.12
        col.objects.link(fo); fo.location = A; fo.rotation_mode = "QUATERNION"; fo.rotation_quaternion = q0
        FOOT_REST_Q[key] = q0.copy()
        pb_lo = rig.pose.bones["B_L_" + key + "_Lower"]
        ik = pb_lo.constraints.new(type="IK")
        ik.name = "IK_Leg_" + key + "_2bone"
        ik.target = tgt; ik.pole_target = pole; ik.chain_count = 2; ik.iterations = 600; ik.use_stretch = False; ik.use_tail = True
        # solve the pole angle that reproduces the modelled rest elbow
        upper_name = "B_L_" + key + "_Upper"
        best = (1e9, 0.0)
        for deg in range(-180, 181, 5):
            ik.pole_angle = math.radians(deg)
            bpy.context.view_layer.update()
            err = (rig.pose.bones[upper_name].tail - E).length
            if err < best[0]:
                best = (err, deg)
        ik.pole_angle = math.radians(best[1])
        pb_ft = rig.pose.bones[foot_bone]
        cr = pb_ft.constraints.new(type="COPY_ROTATION")
        cr.name = "FootGroundOrientation_" + key
        cr.target = fo; cr.owner_space = "WORLD"; cr.target_space = "WORLD"; cr.mix_mode = "REPLACE"; cr.influence = 1.0
        IK_INFO[key] = {"target": tgt, "pole": pole, "footrot": fo, "pole_angle_deg": best[1], "rest_fit_error": best[0]}
    bpy.context.view_layer.update()

    # rigid per-part skinning: every mesh is bound 100% to its mechanical bone segment (no tearing)
    missing = []
    for ob in RIGGED:
        bn = ob.get("rig_bone")
        if not bn or bn not in arm.bones:
            missing.append((ob.name, bn)); continue
        vg = ob.vertex_groups.new(name=bn)
        vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
        mod = ob.modifiers.new("ARACHNID_Armature", "ARMATURE")
        mod.object = rig
        mod.use_vertex_groups = True
        mod.use_deform_preserve_volume = False
        # parent to the armature object so the animated rig transform carries the skinned meshes;
        # the modifier deforms in armature-local rest space, while mesh world = rig.matrix_world.
        ob.parent = rig
        ob.matrix_parent_inverse = Matrix.Identity(4)
    if missing:
        raise RuntimeError("Missing or invalid rig bones: " + repr(missing[:10]))
    print("RIG_BUILT", "bones=" + str(len(arm.bones)), "rigged_meshes=" + str(len(RIGGED)), "missing=" + str(len(missing)))
    return rig

def run_fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return []
    action = ad.action
    if hasattr(action, "fcurves") and len(action.fcurves) > 0:
        return list(action.fcurves)
    curves = []
    if hasattr(action, "layers"):
        slot = getattr(ad, "action_slot", None)
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbag") and slot is not None:
                    try:
                        bag = strip.channelbag(slot)
                        if bag is not None: curves.extend(bag.fcurves)
                    except Exception: pass
                elif hasattr(strip, "channelbags"):
                    for bag in strip.channelbags: curves.extend(bag.fcurves)
    return curves

def set_curves_linear(ob):
    for fc in run_fcurves(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

def animate_all(scene, studio):
    rig = RIG
    cam = studio["camera"]; target = studio["cam_target"]; light_rig = studio["light_rig"]
    scene.frame_start = F_BASE
    scene.frame_end = F_BASE + 240
    # animated FK pose bones modes
    sensor_pb = rig.pose.bones["B_Sensor"]; sensor_pb.rotation_mode = "XYZ"
    safe_pose_modes = {}
    for pb in rig.pose.bones:
        if pb.name.startswith("B_M_") or pb.name.startswith("B_Cable_") or pb.name.endswith("_Bearing"):
            pb.rotation_mode = "XYZ"
            safe_pose_modes[pb.name] = pb

    def key_pb_euler(pb, idxs, values, frame):
        for idx, val in zip(idxs, values):
            pb.rotation_euler[idx] = val
        for idx in idxs:
            pb.keyframe_insert(data_path="rotation_euler", index=idx, frame=frame)

    for f in range(F_BASE, F_BASE + 241):
        t = (f - F_BASE) / FPS
        # ---- body translation + subtle stabilization, suspension bob, gait sway ----
        loc, rot = body_state(t)
        rig.location = loc
        rig.rotation_euler = rot
        rig.keyframe_insert(data_path="location", frame=f)
        rig.keyframe_insert(data_path="rotation_euler", frame=f)
        # ---- planted/contact-aware IK targets + swing arc + FK foot orientation control ----
        for key in LEG_ORDER:
            tgt, pitch, state = leg_target(t, key)
            info = IK_INFO[key]
            info["target"].location = tgt
            info["target"].keyframe_insert(data_path="location", frame=f)
            q = Quaternion(Vector((0.0, 1.0, 0.0)), pitch) @ FOOT_REST_Q[key]
            info["footrot"].rotation_quaternion = q
            info["footrot"].keyframe_insert(data_path="rotation_quaternion", frame=f)
            # shoulder/bearing rotor spins progressively once the leg is loaded; hub axis = bone local Y
            bearing = rig.pose.bones["B_L_" + key + "_Bearing"]
            first = leg_first_swing(key)
            spin = 0.50 * max(0.0, t - (first - 0.20)) / GAIT_PERIOD
            bearing.rotation_euler = (0.0, spin, 0.0)
            bearing.keyframe_insert(data_path="rotation_euler", index=1, frame=f)
            # telescopic brushed titanium piston: rod slides axially inside the dark sleeve along the upper link
            pist = rig.pose.bones["B_L_" + key + "_Piston"]
            gu = t - T_GAIT_START
            pwin = smoothstep(clamp01(gu / 0.55)) if gu > 0.0 else 0.0
            phase = 2.0 * PI * (t - first) / GAIT_PERIOD
            slide = pwin * (0.012 + 0.015 * math.sin(phase + 0.4))
            pist.location = (0.0, slide, 0.0)
            pist.keyframe_insert(data_path="location", index=1, frame=f)
        # ---- sensor head: startup scan, then slight tracking nod while walking ----
        scan_u = (t - 0.10) / 1.15
        scan = math.sin(PI * scan_u) if 0.0 < scan_u < 1.0 else 0.0
        gu = t - T_GAIT_START
        gw = smoothstep(clamp01(gu / 0.7)) if gu > 0.0 else 0.0
        gphase = 2.0 * PI * gu / GAIT_PERIOD if gu > 0.0 else 0.0
        yaw = 0.105 * scan + 0.035 * gw * math.sin(gphase + 0.5)
        nod = -0.022 * scan + 0.016 * gw * math.sin(gphase - 0.3)
        sensor_pb.rotation_euler = (nod, 0.0, yaw)
        sensor_pb.keyframe_insert(data_path="rotation_euler", index=0, frame=f)
        sensor_pb.keyframe_insert(data_path="rotation_euler", index=2, frame=f)
        # ---- manipulators: FK anticipation gesture -> poised carry posture with subtle alternating secondary motion ----
        idle_u = (t - 0.10) / 1.15
        idle = math.sin(PI * idle_u) if 0.0 < idle_u < 1.0 else 0.0
        mwin = smoothstep(clamp01(gu / 0.8)) if gu > 0.0 else 0.0
        for tag in ("R", "L"):
            s = -1.0 if tag == "R" else 1.0
            phase_m = 2.0 * PI * gu / GAIT_PERIOD + (0.0 if tag == "R" else 0.55) if gu > 0.0 else 0.0
            wig = mwin * math.sin(phase_m)
            wig2 = mwin * math.sin(2.0 * phase_m + 0.4)
            ang = {
                "Arm": (0.12 * idle + 0.045 * wig, 0.04 * idle * s + 0.020 * wig2, -0.06 * idle * s + 0.026 * wig2 * s),
                "Fore": (0.09 * idle + 0.035 * wig, 0.03 * idle * s, 0.04 * idle * s - 0.020 * wig * s),
                "Wrist": (0.06 * idle + 0.025 * wig, 0.04 * idle * s + 0.012 * wig2, -0.025 * idle * s),
                "FingerA1": (0.06 * idle + 0.025 * wig, 0.0, 0.020 * idle * s),
                "FingerA2": (0.08 * idle + 0.030 * wig, 0.0, 0.020 * idle * s),
                "FingerB1": (0.05 * idle - 0.025 * wig, 0.0, -0.020 * idle * s),
                "FingerB2": (0.07 * idle - 0.030 * wig, 0.0, -0.020 * idle * s),
                "Thumb": (0.06 * idle + 0.030 * wig, 0.0, 0.030 * idle * s),
            }
            for nm in ("Arm", "Fore", "Wrist", "FingerA1", "FingerA2", "FingerB1", "FingerB2", "Thumb"):
                pb = safe_pose_modes["B_M_" + tag + "_" + nm]
                key_pb_euler(pb, (0, 1, 2), ang[nm], f)
        # ---- dangling cables: small pendulum response to body bob and step rhythm ----
        for tag, bone in (("R", "B_Cable_R"), ("L", "B_Cable_L")):
            pb = safe_pose_modes[bone]
            cwin = smoothstep(clamp01((gu - 0.25) / 0.8)) if gu > 0.25 else 0.0
            cphase = 2.0 * PI * gu / GAIT_PERIOD + (0.0 if tag == "R" else 0.7) if gu > 0.0 else 0.0
            crx = 0.10 * cwin * math.sin(cphase)
            crz = 0.055 * cwin * math.sin(cphase + 1.1)
            key_pb_euler(pb, (0, 1, 2), (crx, 0.0, crz), f)
        # ---- camera / tracked studio rig: gentle pan, deceleration, stop at exit; lights ride the reframing rig ----
        tloc, cloc = camera_state(t)
        target.location = tloc; target.keyframe_insert(data_path="location", frame=f)
        cam.location = cloc; cam.keyframe_insert(data_path="location", frame=f)
        light_rig.location = (tloc.x, 0.0, 0.0); light_rig.keyframe_insert(data_path="location", frame=f)

    # deterministic linear evaluation between 24 fps samples
    for ob in [rig, cam, target, light_rig]:
        set_curves_linear(ob)
    for info in IK_INFO.values():
        set_curves_linear(info["target"]); set_curves_linear(info["footrot"])

    # timeline markers with explicit motion phases
    tmap = [("HERO_HOLD", 0.0), ("ANTICIPATION", T_RAMP_START), ("WALK_START", T_GAIT_START), ("TRACK_SLOWDOWN", 5.0), ("EXIT_BEGINS", 8.5), ("EMPTY_HOLD", 9.5)]
    for nm, tt in tmap:
        scene.timeline_markers.new(nm, frame=F_BASE + int(round(tt * FPS)))
    scene.frame_set(F_BASE)
    bpy.context.view_layer.update()
    print("ANIMATION_BUILT", "frames", F_BASE, F_BASE + 240, "fps", FPS, "camera_target_end", round(cam_target_x(10.0), 4))
    return rig

def evaluate_frame_rig(scene, frame):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera
    xs = []; ys = []; zmin = 1e9; zmin_obj = ""; any_inframe = False; npts = 0
    for ob in RIGGED:
        ev = ob.evaluated_get(dg)
        wm = ev.matrix_world.copy()
        try:
            me = ev.to_mesh()
            pts = [v.co.copy() for v in me.vertices]
            ev.to_mesh_clear()
        except Exception:
            pts = [Vector(c) for c in ev.bound_box]
        for v in pts:
            w = wm @ v
            npts += 1
            if w.z < zmin:
                zmin = w.z; zmin_obj = ob.name
            u = world_to_camera_view(scene, cam, w)
            xs.append(u.x); ys.append(u.y)
            if 0.0 <= u.x <= 1.0 and 0.0 <= u.y <= 1.0:
                any_inframe = True
    visible_frac = sum(1 for xx, yy in zip(xs, ys) if 0.0 <= xx <= 1.0 and 0.0 <= yy <= 1.0) / max(1, len(xs))
    return {"frame": frame, "t": round((frame - F_BASE) / FPS, 3), "ndc_x_min": round(min(xs), 3), "ndc_x_max": round(max(xs), 3), "ndc_y_min": round(min(ys), 3), "ndc_y_max": round(max(ys), 3), "visible_point_fraction": round(visible_frac, 3), "any_rig_geometry_in_frame": any_inframe, "min_z": round(zmin, 4), "min_z_object": zmin_obj, "points": npts}

def compute_qc(scene):
    rig = RIG
    cam = scene.camera
    fr0 = F_BASE
    # 1) IK foot-target error every other frame (world-space lower-bone tail vs planted target)
    max_ik_err = 0.0; max_ik_frame = None; max_footrot_err = 0.0; min_stance = 99; swing_zero_contacts = []
    for f in range(fr0, fr0 + 241, 2):
        scene.frame_set(f); bpy.context.view_layer.update()
        t = (f - fr0) / FPS
        stance = 0
        for key in LEG_ORDER:
            info = IK_INFO[key]
            pb = rig.pose.bones["B_L_" + key + "_Lower"]
            wt = rig.matrix_world @ pb.tail
            err = (wt - info["target"].location).length
            if err > max_ik_err: max_ik_err = err; max_ik_frame = f
            pf = rig.pose.bones["B_L_" + key + "_Foot"]
            qworld = rig.matrix_world.to_quaternion() @ pf.matrix.to_quaternion()
            qtar = info["footrot"].matrix_world.to_quaternion()
            # quaternion compare via rotation-difference angle
            dq = qworld.rotation_difference(qtar).angle
            if dq > max_footrot_err: max_footrot_err = dq
            _, _, st = leg_target(t, key)
            if st == "stance": stance += 1
        min_stance = min(min_stance, stance)
        if stance == 0: swing_zero_contacts.append(f)
    # 2) planted-target stability: consecutive frames in stance must keep exactly the same x,y,z
    slide_max = 0.0
    prev = {}
    for f in range(fr0, fr0 + 241):
        t = (f - fr0) / FPS
        for key in LEG_ORDER:
            loc, _, st = leg_target(t, key)
            if st == "stance":
                if key in prev:
                    slide_max = max(slide_max, (loc - prev[key]).length)
                prev[key] = loc
            else:
                prev.pop(key, None)
    # 3) projected visibility / framing / grounding samples across the film
    sample_fs = [fr0, fr0 + 12, fr0 + 24, fr0 + 36, fr0 + 48, fr0 + 53, fr0 + 60, fr0 + 96, fr0 + 144, fr0 + 168, fr0 + 180, fr0 + 192, fr0 + 204, fr0 + 216, fr0 + 228, fr0 + 240]
    frames_metrics = [evaluate_frame_rig(scene, f) for f in sample_fs]
    # 4) triangle/polygon and collection breakdown
    poly = 0; tris = 0; bycol = {}
    all_render = list(RIGGED) + [o for o in STATIC_HERO if o.name != "Studio_Floor"]
    for ob in all_render:
        me = ob.data
        p = len(me.polygons); t = sum(len(pg.vertices) - 2 for pg in me.polygons)
        colname = None
        for c in ob.users_collection: colname = c.name; break
        d = bycol.setdefault(colname, {"objects": 0, "polygons": 0, "triangles": 0})
        d["objects"] += 1; d["polygons"] += p; d["triangles"] += t; poly += p; tris += t
    # 5) rest-pose world bounds of all rigged geometry (supplied separately via vertex scan at frame base)
    scene.frame_set(fr0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    world_pts = []
    for ob in RIGGED:
        ev = ob.evaluated_get(dg); wm = ev.matrix_world.copy()
        try:
            me = ev.to_mesh(); pts = [wm @ v.co for v in me.vertices]; ev.to_mesh_clear()
        except Exception: pts = [wm @ Vector(c) for c in ev.bound_box]
        world_pts.extend(pts)
    bbox = {"x_min": round(min(p.x for p in world_pts), 3), "x_max": round(max(p.x for p in world_pts), 3), "y_min": round(min(p.y for p in world_pts), 3), "y_max": round(max(p.y for p in world_pts), 3), "z_min": round(min(p.z for p in world_pts), 3), "z_max": round(max(p.z for p in world_pts), 3)}
    summary = {
        "frame_base": F_BASE, "frame_end": F_BASE + 240, "fps": FPS, "duration_s": 10.0,
        "ik_target_error_max_m": round(max_ik_err, 6), "ik_target_error_frame": max_ik_frame, "foot_orientation_error_max_rad": round(max_footrot_err, 6),
        "min_planted_feet_count": min_stance, "zero_contact_frames": swing_zero_contacts[:5], "planted_target_slide_max_m": round(slide_max, 6),
        "rest_pose_rig_world_bounds_m": bbox, "hero_framing_frame": frames_metrics[0],
        "animation_visibility_samples": frames_metrics,
        "polygon_count": poly, "triangle_count": tris, "collections": bycol,
        "bones": len(rig.data.bones), "rigged_mesh_objects": len(RIGGED), "static_meshes": len(STATIC_HERO)
    }
    print("QC_SUMMARY_JSON_BEGIN")
    print(json.dumps(summary, indent=2))
    print("QC_SUMMARY_JSON_END")
    scene.frame_set(fr0)
    return summary

# ===== DSH custom entrypoint (frames follow the project start frame; runs reproducibly in Blender Studio) =====
scene = bpy.context.scene
F_BASE = int(scene.frame_start)
scene.frame_start = F_BASE
scene.frame_end = F_BASE + 240
scene.render.fps = 24
scene.render.fps_base = 1.0
clear_scene()
build_materials()
print('ARACHNID_STAGE_01_05 body blocking, stripe, panels, mechanical housings, hubs')
build_body_all()
print('ARACHNID_STAGE_04_05 sensor head + optics + lower chassis')
build_sensor_chassis()
print('ARACHNID_STAGE_06_15 four walking legs, two manipulators, joints, pistons, feet, vents, cables, fasteners')
build_all_limbs()
print('ARACHNID_STAGE_20 studio lighting, seamless floor, camera and compositor')
studio = build_studio(scene)
print('ARACHNID_STAGE_18 armature rig, IK chains, FK chains')
build_armature(scene)
print('ARACHNID_STAGE_19 walk cycle, secondary motion, camera choreography')
animate_all(scene, studio)
summary = compute_qc(scene)
scene.frame_set(F_BASE)
bpy.context.view_layer.update()
print('ARACHNID_DSH_DONE', json.dumps({'frame_start': F_BASE, 'frame_end': F_BASE+240, 'triangle_count': summary['triangle_count'], 'bones': summary['bones'], 'rigged_meshes': summary['rigged_mesh_objects'], 'hero_ndc_x': [summary['hero_framing_frame']['ndc_x_min'], summary['hero_framing_frame']['ndc_x_max']], 'final_visible_fraction_t9_5': [x['visible_point_fraction'] for x in summary['animation_visibility_samples'] if abs(x['t']-9.5)<1e-3], 'min_z': summary['rest_pose_rig_world_bounds_m']['z_min']}, separators=(',',':')))
