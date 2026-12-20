#!/usr/bin/env python3
"""Independent re-open verification of the delivered .blend at frame 134."""
import bpy, json, math, os, sys
here = os.path.dirname(os.path.abspath(__file__))
blend = os.path.join(here, 'deliverables', 'shadow_bird.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene; scene.frame_set(134); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
data = json.load(open(os.path.join(here, 'deliverables', 'shadow_bird_projection_map.json')))
L = bpy.data.objects['LGT_Bare_Bulb_Point'].evaluated_get(deps).matrix_world.translation
WY = 2.25; BCX, BCZ = 1.45, 1.82
maxerr = 0.0; rotmax = 0.0; locerr = 0.0; behind = 0; checked = 0; verts_checked = 0
for i, f in enumerate(data['flakes_projection_map']):
    ob = bpy.data.objects[f'GEO_Flake_{i:03d}']; ev = ob.evaluated_get(deps); me = ev.to_mesh(); mw = ev.matrix_world.copy()
    n = len(f['wall_polygon_xz'])
    rotmax = max(rotmax, max(abs(x) for x in ob.rotation_euler))
    # alignment pose origin equals map physical center of slab; just check no residual pose rotation
    for j, (lx, ly) in enumerate(f['wall_polygon_xz']):
        q = mw @ me.vertices[n + j].co                       # back face (local indices n..2n-1)
        den = q.y - L.y
        if den <= 1e-6: behind += 1; continue
        k = (WY - L.y) / den
        sx = L.x + k * (q.x - L.x); sz = L.z + k * (q.z - L.z)
        tx = BCX + lx; tz = BCZ + ly
        err = math.hypot(sx - tx, sz - tz)
        maxerr = max(maxerr, err); verts_checked += 1
    checked += 1; ev.to_mesh_clear()
lights = [o.name for o in bpy.data.objects if o.type == 'LIGHT']
cam = scene.camera
flakes_in_frame = 0 # count by map's own all-in value
report = {
    'file': blend, 'scene_frame': scene.frame_current, 'frame_range': [scene.frame_start, scene.frame_end], 'fps': scene.render.fps,
    'engine': scene.render.engine, 'saved_resolution': [scene.render.resolution_x, scene.render.resolution_y],
    'lamp_world_at_134': [round(v, 6) for v in L], 'flakes_checked': checked, 'back_face_vertices_checked': verts_checked,
    'max_projected_shadow_vertex_error_m': maxerr, 'max_pose_rotation_rad_at_134': rotmax, 'back_face_singularities': behind,
    'lights': lights, 'camera_name': cam.name if cam else None, 'camera_lens_mm': cam.data.lens if cam else None,
    'camera_has_animation': bool(cam.animation_data and cam.animation_data.action) if cam else None,
    'arm_rig_theta_deg_at_134': round(math.degrees(bpy.data.objects['CTL_Lamp_Swing_Arm'].evaluated_get(deps).rotation_euler.z), 4),
    'flake_count_in_collection': len([o for o in bpy.data.collections['02_FLAKES'].objects if o.type == 'MESH']),
    'audit_alignment_coverage_deficit_m2': data['audit']['coverage_deficit_m2'],
    'audit_flock_screen_x': data['audit']['flock_screen_x'], 'audit_bird_screen_x': data['audit']['bird_screen_x'],
}
out = os.path.join(here, 'deliverables', 'blend_verification.json')
json.dump(report, open(out, 'w'), indent=2)
print(json.dumps(report, indent=2))
