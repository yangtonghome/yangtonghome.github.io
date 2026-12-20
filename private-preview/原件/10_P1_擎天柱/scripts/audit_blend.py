#!/usr/bin/env python3
"""Structural / animation audit for ember-signal.blend. Writes assembly_manifest.json and docs/audit_report.json."""
import os, sys, json, math, hashlib, time, argparse
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import bpy
from mathutils import Vector, Euler, Quaternion
import ember_spec as S
import ember_rig as R
import ember_hero as H
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--blend', default=os.path.join(ROOT, 'ember-signal.blend')); ap.add_argument('--manifest', default=os.path.join(ROOT, 'assembly_manifest.json')); ap.add_argument('--report', default=os.path.join(ROOT, 'docs/audit_report.json'))
args = ap.parse_args(argv)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
sc = bpy.context.scene
frames_all = list(range(S.FRAME_START, S.FRAME_END + 1))

def ancestors(o):
    out = []; p = o.parent
    while p is not None: out.append(p.name); p = p.parent
    return out

def joint_path(o):
    out = []; p = o.parent
    while p is not None: out.append(p.name); p = p.parent
    return ' -> '.join(out)

roots = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.get('assembly_id')]
expected_names = set(R.IDS.values())
actual_names = [o.name for o in roots]
unique_ids = sorted(set(o.get('assembly_id') for o in roots))
root_by_name = {o.name: o for o in roots}

hero_meshes = []
owner = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    anc = ancestors(o)
    for a in anc:
        if a in root_by_name:
            hero_meshes.append(o); owner[o.name] = a; break
hero_mesh_objs = {a: [o for o in hero_meshes if owner[o.name] == a] for a in actual_names}

def asm_meshes(root):
    return hero_mesh_objs.get(root.name, [])

def geom_signature(objects):
    sig = []
    for o in sorted(objects, key=lambda x: x.name):
        me = o.data
        sig.append((o.name, me.name, len(me.vertices), len(me.edges), len(me.polygons), tuple(m.name if m else None for m in me.materials)))
    return sig

manifest = {
    'title': '擎天柱·余烬信号 / EMBER SIGNAL',
    'blender_version': bpy.app.version_string,
    'generated_at_local': time.strftime('%Y-%m-%d %H:%M:%S'),
    'spec': {'fps': S.FPS, 'frames': S.FRAME_COUNT, 'duration_s': S.DURATION, 'resolution': [S.RES_X, S.RES_Y], 'aspect': round(S.RES_X / S.RES_Y, 4)},
    'assembly_count': len(roots), 'unique_assembly_ids': len(unique_ids),
    'counts': {'objects': len(bpy.data.objects), 'mesh_objects': len([o for o in bpy.data.objects if o.type=='MESH']), 'hero_mesh_children': len(hero_meshes), 'actions': len(bpy.data.actions), 'materials': len(bpy.data.materials), 'triangles_total': sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=='MESH' for p in o.data.polygons)},
    'shared_geometry_policy': 'One fixed set of hero mesh datablocks is referenced by all 49 rigid roots in truck, intermediate and robot states; only root location/rotation_euler animate; no scale/hide/swap channels.',
    'input_boundary': 'No reference-image files were present in this session; the eight task anchors were provided only as text. Geometry/dimensions, internal links, joint axes, clearance paths, stowage mapping = inferred/guess; reveal choreography, camera, title, SFX/music = designed. No existing Optimus implementation or downloaded 3D model was read or used.',
    'reference_anchors': ['Paramount 006s truck front (stated)', 'Paramount 018s chest-window transformation (stated)', 'Paramount 029s head/chest (stated)', 'Paramount 048s abdomen (stated)', 'Paramount 102s truck side (stated)', 'Paramount 123s near-full body (stated)', 'ILM 080s shoulder material (stated)', 'ILM 088s head material (stated)'],
    'rigid_assembly_roots': [],
    'joint_hierarchy': {j: (bpy.data.objects[j].parent.name if bpy.data.objects.get(j) and bpy.data.objects[j].parent else None) for j in H.JOINT_PARENTS if bpy.data.objects.get(j)},
    'allowed_intended_contacts': [list(p) for p in H.ALLOWED_JOINT_CONTACTS],
}

materials_report = {}
for m in bpy.data.materials:
    if m.users > 0 and m.name.startswith('MAT_'):
        info = {'name': m.name, 'factory': m.get('factory', None), 'decal_source': m.get('decal_source', None)}
        if m.use_nodes and m.node_tree:
            bs = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
            if bs is not None:
                for key in ('Metallic', 'Roughness', 'Coat Weight', 'Coat Roughness', 'Emission Strength'):
                    s = bs.inputs.get(key)
                    if s is not None:
                        try: v = s.default_value; info[key] = float(v)
                        except Exception: pass
        materials_report[m.name] = info
manifest['materials'] = materials_report

for o in sorted(roots, key=lambda x: x.get('assembly_name', x.name)):
    aid = o.get('assembly_name')
    meshes = asm_meshes(o)
    mats = sorted(set(m.name for ob in meshes for m in ob.data.materials if m))
    internal_jnts = [c.name for c in bpy.data.objects if c.type=='EMPTY' and c.name.startswith('JNT_') and o.name in ancestors(c)]
    manifest['rigid_assembly_roots'].append({
        'assembly_id': o.get('assembly_id'), 'assembly_name': aid, 'root_object': o.name, 'parent_joint': o.parent.name if o.parent else None, 'parent_joint_path': joint_path(o),
        'system': o.get('system'), 'reference_basis': o.get('reference_basis'), 'reference_anchor': o.get('reference_anchor'), 'phase_window': o.get('phase_window'),
        'mesh_children': [{'name': ob.name, 'mesh': ob.data.name, 'material': ob.data.materials[0].name if ob.data.materials and ob.data.materials[0] else None, 'verts': len(ob.data.vertices), 'polys': len(ob.data.polygons)} for ob in sorted(meshes, key=lambda x:x.name)],
        'material_zones': mats, 'mesh_child_count': len(meshes), 'articulated_internal_joints': internal_jnts,
        'root_properties': {'rigid_scale_lock': o.get('rigid_scale_lock'), 'state_evaluator': o.get('state_evaluator'), 'geometry_set': o.get('geometry_set')},
    })

def fcurves_of(target):
    ad = target.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, 'fcurves') and len(act.fcurves): return list(act.fcurves)
    out = []
    if hasattr(act, 'layers'):
        for layer in act.layers:
            for strip in layer.strips:
                bags = []
                if hasattr(strip, 'channelbags'): bags = list(strip.channelbags)
                elif hasattr(strip, 'channelbag') and ad.action_slot is not None:
                    b = strip.channelbag(ad.action_slot); bags = [b] if b else []
                for bag in bags: out.extend(list(bag.fcurves))
    return out

report = {
    'blend': os.path.abspath(args.blend), 'blender_version': bpy.app.version_string, 'passed': False, 'failures': [], 'warnings': [],
    'assembly_count': {'expected': 49, 'actual_roots': len(roots), 'unique_ids': len(unique_ids), 'missing': sorted(expected_names - set(actual_names)), 'extra': sorted(set(actual_names) - expected_names)},
    'hero_mesh_children': len(hero_meshes),
    'rig': {}, 'progress': {}, 'camera': {}, 'speed': {}, 'internal_articulation': {}, 'geometry_integrity': {}, 'collision_note': 'see docs/collision_report.json (separate dense BVH audit)',
}

failures = report['failures']; warnings = report['warnings']
def fail(msg): failures.append(msg)
def warn(msg): warnings.append(msg)

if len(roots) != 49: fail(f'root assembly count {len(roots)} != 49')
if len(unique_ids) != 49 or len(set(o.get('assembly_id') for o in roots)) != 49: fail('duplicate assembly_id values')
if set(actual_names) != expected_names: fail('root names differ from ember_rig.IDS')
if not all(o.parent is not None for o in roots): fail('assembly root without parent joint')
if not all(o.parent.name in H.JOINT_PARENTS for o in roots if o.parent): warn('a root parent is not a declared joint')

# --- fcurve/scale/hide channel scan (all objects) ---
all_fc = []
for tgt in list(bpy.data.objects):
    for fc in fcurves_of(tgt): all_fc.append((tgt.name, fc.data_path, fc.array_index, len(fc.keyframe_points)))
for camobj in bpy.context.scene.camera, :
    pass
camdata = sc.camera.data
for fc in fcurves_of(camdata): all_fc.append((camdata.name, fc.data_path, fc.array_index, len(fc.keyframe_points)))
for lo in [o for o in bpy.data.objects if o.type=='LIGHT']:
    for fc in fcurves_of(lo.data): all_fc.append((lo.name+'.data', fc.data_path, fc.array_index, len(fc.keyframe_points)))
scale_channels = [x for x in all_fc if 'scale' in x[1] or 'hide' in x[1]]
report['animation_channels'] = {'total_fcurves': len(all_fc), 'scale_or_hide_fcurves': scale_channels, 'root_curve_count_expected_294': sum(len(fcurves_of(root_by_name[n])) for n in actual_names)}
if scale_channels: fail('animated scale/hide_render channels present: ' + str(scale_channels[:10]))

# --- per-frame rig evaluation & geometry integrity ---
ts0 = time.time(); rig_loc_err = 0.0; rig_rot_err = 0.0; max_err_frame = None; worst = None
hidden_found = []; scale_found = []; mesh_changes = []; base_sig = {aid: geom_signature(asm_meshes(root_by_name[aid])) for aid in sorted(actual_names)}
progress_vals = []; progress_err = 0.0; progress_ctl_values = []
for f in frames_all:
    sc.frame_set(f); bpy.context.view_layer.update()
    t = (f - 1) / S.FPS; expected = R.stateAt(t)
    for aid in sorted(actual_names):
        o = bpy.data.objects[aid]; mw = o.matrix_world
        loc = mw.to_translation(); exp_loc = Vector(expected[aid]['loc'])
        dl = (loc - exp_loc).length
        if dl > rig_loc_err: rig_loc_err = dl; worst = (aid, f, dl)
        # quaternion comparison ignores Euler representation ambiguity
        q1 = mw.to_quaternion(); q2 = Euler(expected[aid]['rot'], 'XYZ').to_matrix().to_quaternion()
        dr = min((q1 - q2).magnitude, (q1 + q2).magnitude)  # ±q represent same rotation
        if dr > rig_rot_err: rig_rot_err = dr; max_err_frame = (aid, f, dr)
        if abs(mw.to_scale().x - 1.0) > 1e-5 or abs(mw.to_scale().y-1.0)>1e-5 or abs(mw.to_scale().z-1.0)>1e-5: scale_found.append((aid, f, tuple(mw.to_scale())))
        if o.hide_render: hidden_found.append((aid, f))
        for ob in asm_meshes(o):
            if ob.hide_render or ob.hide_viewport: hidden_found.append((ob.name, f))
    # static geometry checks at sample frames (no mesh swap/material removal)
    if f in (1, 288, 357, 419, 480, 576, 864, 1008, 1152):
        for aid in sorted(actual_names):
            cur = geom_signature(asm_meshes(root_by_name[aid]))
            if cur != base_sig[aid]: mesh_changes.append((aid, f))
    # master morph progress evaluated from animated custom prop and location.x
    ctl = bpy.data.objects['CTL_Morph_Progress']
    pexp = S.progress01(t)
    try: pval = float(ctl['progress01'])
    except Exception: pval = float(ctl.location.x)
    progress_vals.append(pval); progress_ctl_values.append(float(ctl.location.x))
    progress_err = max(progress_err, abs(pval - pexp), abs(float(ctl.location.x) - pexp))

sc.frame_set(1); bpy.context.view_layer.update()
report['rig'] = {'checked_frames': len(frames_all), 'max_location_error_m': rig_loc_err, 'worst_location_sample': worst, 'max_rotation_quat_error': rig_rot_err, 'worst_rotation_sample': max_err_frame, 'tolerance_loc_m': 2e-4, 'tolerance_rot_quat': 2e-4}
if rig_loc_err > 2e-4: fail(f'robot root fcurve vs stateAt location error {rig_loc_err:.6f} m')
if rig_rot_err > 2e-4: fail(f'robot root fcurve vs stateAt rotation error {rig_rot_err:.6f}')
report['geometry_integrity'] = {'hero_mesh_children': len(hero_meshes), 'signature_hash_frame1': hashlib.sha256(json.dumps(base_sig, sort_keys=True).encode()).hexdigest(), 'sampled_frames_checked': [1,288,357,419,480,576,864,1008,1152], 'mesh_or_material_changes': mesh_changes, 'hidden_at_any_frame': hidden_found[:20], 'non_unit_scale_at_any_frame': scale_found[:20]}
if mesh_changes: fail('mesh datablock/material signature changed at frames: ' + str(mesh_changes[:5]))
if hidden_found: fail('hidden hero objects found at frames: ' + str(hidden_found[:5]))
if scale_found: fail('non-unit evaluated hero scale found: ' + str(scale_found[:5]))

# --- progress monotonic ---
mono_ok = all(progress_vals[i+1] >= progress_vals[i] - 1e-7 for i in range(len(progress_vals)-1))
report['progress'] = {'evaluated_values_count': len(progress_vals), 'max_abs_error_to_progress01': progress_err, 'monotonic_non_decreasing': mono_ok, 'start': progress_vals[0], 'end': progress_vals[-1], 'p_at_25_sample_frame_357': progress_vals[356], 'p_at_50_sample_frame_419': progress_vals[418], 'p_at_75_sample_frame_480': progress_vals[479], 'p_at_frame_601': progress_vals[600], 'definition': 'progress01=3x^2-2x^3, x=(t-10.0)/14.8; CTL_Morph_Progress location.x and custom prop progress01 both keyed at 24 Hz' }
if not mono_ok: fail('morph progress is not monotonic')
if progress_err > 1e-4: fail('animated progress deviates from progress01(t)')

# --- motion bounds: displacement/frame <=0.35 m, rotation step <=0.20 rad (about 11.5 deg) ---
max_step = 0.0; max_ang = 0.0; max_step_pair = None; max_ang_pair = None; max_speed = 0.0; max_ang_speed = 0.0; root_motion = []
for aid in sorted(actual_names):
    poses = [R.stateAt((f-1)/S.FPS)[aid] for f in frames_all]
    ms = 0.0; ma = 0.0; where_s = None; where_a = None
    for i in range(1, len(poses)):
        d = math.dist(poses[i-1]['loc'], poses[i]['loc'])
        if d > ms: ms = d; where_s = frames_all[i]
        # angular step using quaternions for robust geodesic
        q0 = Euler(poses[i-1]['rot'], 'XYZ').to_matrix().to_quaternion(); q1 = Euler(poses[i]['rot'], 'XYZ').to_matrix().to_quaternion()
        ang = 2.0 * math.acos(min(1.0, max(-1.0, abs(q0.dot(q1)))))
        if ang > ma: ma = ang; where_a = frames_all[i]
        if d > max_step: max_step = d; max_step_pair = (aid, frames_all[i])
        if ang > max_ang: max_ang = ang; max_ang_pair = (aid, frames_all[i])
    max_speed = max(max_speed, ms * S.FPS); max_ang_speed = max(max_ang_speed, ma * S.FPS)
    root_motion.append({'assembly': aid, 'max_step_m': round(ms, 5), 'max_speed_m_s': round(ms*S.FPS, 3), 'max_step_frame': where_s, 'max_euler_geodesic_step_rad': round(ma, 5), 'max_angular_speed_rad_s': round(ma*S.FPS, 3), 'max_angle_frame': where_a, 'net_robot_vs_truck_delta_m': round(math.dist(poses[-1]['loc'], poses[0]['loc']) if False else math.dist(poses[-1]['loc'], R.stateAt(0)[aid]['loc']), 3)})
report['speed'] = {'frames': len(frames_all), 'max_root_step_m': max_step, 'max_root_step_where': max_step_pair, 'max_root_speed_m_s': max_speed, 'max_root_angle_step_rad': max_ang, 'max_root_angle_step_where': max_ang_pair, 'max_root_angular_speed_rad_s': max_ang_speed, 'threshold_step_m': 0.35, 'threshold_angle_rad': 0.20, 'threshold_speed_m_s': 8.4, 'threshold_angular_speed_rad_s': 4.8, 'top_movers': sorted(root_motion, key=lambda r: -r['max_step_m'])[:8]}
if max_step > 0.35: fail(f'root translation step exceeds 0.35 m/frame: {max_step:.4f} at {max_step_pair}')
if max_ang > 0.20: fail(f'root rotation step exceeds 0.20 rad/frame: {max_ang:.5f} at {max_ang_pair}')

# --- camera audit ---
cam = sc.camera; cd = cam.data; cam_eval = [R.cameraAt(t) for t in [(f-1)/S.FPS for f in frames_all]]
cam_loc_err=0.0; aim_err=0.0; focus_err=0.0; lens_err=0.0; fstop_err=0.0; shift_err=0.0; lens_vals=[]; fstop_vals=[]
aim_obj = bpy.data.objects.get('CTL_Camera_Aim'); foc_obj = bpy.data.objects.get('CTL_Camera_Focus')
cut_jumps = []
for idx,f in enumerate(frames_all):
    sc.frame_set(f); bpy.context.view_layer.update()
    ce = cam.matrix_world.translation; c = cam_eval[idx]
    cam_loc_err = max(cam_loc_err, (ce - Vector(c['cam'])).length)
    if aim_obj: aim_err = max(aim_err, (aim_obj.matrix_world.translation - Vector(c['aim'])).length)
    if foc_obj: focus_err = max(focus_err, (foc_obj.matrix_world.translation - Vector(c['focus'])).length)
    lens_err = max(lens_err, abs(cd.lens - c['lens'])); fstop_err = max(fstop_err, abs(cd.dof.aperture_fstop - c['fstop'])); shift_err = max(shift_err, abs(cd.shift_x - c['shift_x']))
    lens_vals.append(c['lens']); fstop_vals.append(c['fstop'])
    if idx > 0:
        prev = cam_eval[idx-1]
        if c['shot'] != prev['shot']: cut_jumps.append({'frame': f, 't': round((f-1)/S.FPS,3), 'from': prev['shot'], 'to': c['shot'], 'cam_jump_m': round((Vector(c['cam'])-Vector(prev['cam'])).length, 3), 'aim_jump_m': round((Vector(c['aim'])-Vector(prev['aim'])).length, 3), 'lens': [round(prev['lens'],2), round(c['lens'],2)]})
shots_seen = []; [shots_seen.append(c['shot']) for c in cam_eval if not shots_seen or shots_seen[-1]!=c['shot']]
in_shot_max = 0.0; in_shot_where=None; in_shot_frames=[]
for idx in range(1, len(cam_eval)):
    if cam_eval[idx]['shot'] == cam_eval[idx-1]['shot']:
        d = (Vector(cam_eval[idx]['cam']) - Vector(cam_eval[idx-1]['cam'])).length; ad=(Vector(cam_eval[idx]['aim'])-Vector(cam_eval[idx-1]['aim'])).length
        if d > in_shot_max: in_shot_max=d; in_shot_where=(frames_all[idx], cam_eval[idx]['shot'])
        if cam_eval[idx]['shot'] == 'S_F': in_shot_frames.append((frames_all[idx], round(d,5), round(ad,5)))
sf_max = max(x[1] for x in in_shot_frames) if in_shot_frames else 0.0; sf_max_aim=max(x[2] for x in in_shot_frames) if in_shot_frames else 0.0
cut_expected = [s['f0'] for s in S.SHOTS[1:]]
cut_actual = [c['frame'] for c in cut_jumps]
report['camera'] = {'camera_object': cam.name, 'lens_min': min(lens_vals), 'lens_max': max(lens_vals), 'fstop_min': min(fstop_vals), 'fstop_max': max(fstop_vals), 'sensor_fit': cd.sensor_fit, 'sensor_width_mm': cd.sensor_width, 'clip_start': cd.clip_start, 'clip_end': cd.clip_end, 'track_to_target': [ct.target.name if ct.target else None for ct in cam.constraints], 'dof_use': cd.dof.use_dof, 'dof_focus_object': cd.dof.focus_object.name if cd.dof.focus_object else None, 'max_cam_loc_error_m': cam_loc_err, 'max_aim_error_m': aim_err, 'max_focus_error_m': focus_err, 'max_lens_error': lens_err, 'max_fstop_error': fstop_err, 'max_shift_error': shift_err, 'shots_seen': shots_seen, 'expected_cut_frames': cut_expected, 'actual_cut_frames': cut_actual, 'cut_jumps': cut_jumps, 'in_shot_max_cam_step_m_per_frame': in_shot_max, 'in_shot_max_where': in_shot_where, 'in_shot_max_speed_m_s': in_shot_max*S.FPS, 'S_F_continuous_no_cut_check': 'shot id constant frames 241-600', 'S_F_max_cam_step_m_per_frame': sf_max, 'S_F_max_aim_step_m_per_frame': sf_max_aim}
if lens_vals and (min(lens_vals) < 35.0 or max(lens_vals) > 50.0): fail('camera lens outside 35-50 mm')
if cut_actual != cut_expected: fail('shot cut frames mismatch: actual ' + str(cut_actual) + ' expected ' + str(cut_expected))
if cam_loc_err > 2e-4 or aim_err > 2e-4 or focus_err > 2e-4 or lens_err > 1e-4 or fstop_err > 1e-4 or shift_err > 1e-4: fail('camera fcurve evaluation mismatch')
if sf_max > 0.12: warn(f'S_F camera step {sf_max:.4f} m/frame (>0.12)')

# --- internal articulation check ---
init = R.internal_state(0.0); final = R.internal_state(45.0)
art = {}
for k in sorted(init):
    dloc = math.dist(init[k]['loc'], final[k]['loc'])
    q0=Euler(init[k]['rot'],'XYZ').to_matrix().to_quaternion(); q1=Euler(final[k]['rot'],'XYZ').to_matrix().to_quaternion(); ang=2*math.acos(min(1.0,max(-1.0,abs(q0.dot(q1)))))
    art[k] = {'loc_delta_m': round(dloc,4), 'angle_delta_rad': round(ang,4), 'final_loc': final[k]['loc'], 'final_rot': final[k]['rot']}
report['internal_articulation'] = {'joint_count': len(art), 'all_joints_present': all(bpy.data.objects.get(k) is not None for k in init), 'forearm_plate_outer_loc_delta_m': art.get('JNT_Plate_Outer_R',{}).get('loc_delta_m'), 'forearm_plate_inner_loc_delta_m': art.get('JNT_Plate_Inner_R',{}).get('loc_delta_m'), 'wrist_swivel_angle_delta_rad': art.get('JNT_Hand_Swivel_R',{}).get('angle_delta_rad'), 'finger_fan_angle_delta_rad_R_index': art.get('JNT_Finger_R_0_A',{}).get('angle_delta_rad'), 'keys_baked_to_fcurves': all(len(fcurves_of(bpy.data.objects[k])) >= 3 for k in init if bpy.data.objects.get(k))}
if not report['internal_articulation']['all_joints_present']: fail('missing internal articulation joint empties')

report['passed'] = len(failures) == 0
os.makedirs(os.path.dirname(args.report), exist_ok=True); os.makedirs(os.path.dirname(args.manifest), exist_ok=True)
with open(args.report, 'w', encoding='utf-8') as fp: json.dump(report, fp, ensure_ascii=False, indent=2)
with open(args.manifest, 'w', encoding='utf-8') as fp: json.dump(manifest, fp, ensure_ascii=False, indent=2)
print('AUDIT_PASSED', report['passed'], 'failures', len(failures), 'warnings', len(warnings))
for m in failures: print('FAIL:', m)
for m in warnings: print('WARN:', m)
print('AUDIT_SUMMARY', json.dumps({'roots': len(roots), 'hero_meshes': len(hero_meshes), 'rig_loc_err': rig_loc_err, 'rig_rot_err': rig_rot_err, 'progress_err': progress_err, 'progress_monotonic': mono_ok, 'max_step_m': max_step, 'max_angle_rad': max_ang, 'cam_loc_err': cam_loc_err, 'cut_frames': cut_actual, 'lens_range': [min(lens_vals), max(lens_vals)], 'fstop_range': [min(fstop_vals), max(fstop_vals)]}, ensure_ascii=False))
print('ELAPSED_AUDIT', round(time.time()-ts0,2))