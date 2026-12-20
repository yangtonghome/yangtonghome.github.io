"""ARACHNID walking legs, front manipulators, flexible service loops."""
from arachnid_core import *
from arachnid_body import cluster_boxes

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
