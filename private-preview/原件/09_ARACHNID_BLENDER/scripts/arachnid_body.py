"""ARACHNID body: dome armor, graphite stripe, panels, hatches, vents, hub bearings."""
from arachnid_core import *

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
