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
