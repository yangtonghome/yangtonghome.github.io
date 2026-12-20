"""ARACHNID armature rig: IK walking legs, FK manipulators, gait animation, camera/lights choreography, QC metrics."""
import bpy, math, json
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view
from arachnid_core import *
from arachnid_limbs import M_JOINTS
from arachnid_studio import cam_offset, TX0, CAM_TARGET_Z, CAM_DIST_HERO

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
