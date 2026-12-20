"""ARACHNID sensor head and lower chassis."""
from arachnid_core import *
from arachnid_body import add_surface_vent, add_surface_lightbar, cluster_boxes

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
