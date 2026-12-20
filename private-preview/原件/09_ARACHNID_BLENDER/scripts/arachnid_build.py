"""Standalone reproducible build: ARACHNID -> spider_run/arachnid.blend + QC metrics."""
import bpy, sys, os, time, json
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)
from arachnid_core import *
import arachnid_core as core
import arachnid_body as body_mod
import arachnid_heads as heads_mod
import arachnid_limbs as limbs_mod
import arachnid_studio as studio_mod
import arachnid_rig as rig_mod

def main():
    t_start = time.time()
    scene = bpy.context.scene
    # Standalone master timeline: frames 0..240 @ 24 fps (10.04 s inclusive span)
    scene.frame_start = 0
    scene.frame_end = 240
    core.F_BASE = 0
    rig_mod.F_BASE = 0
    clear_scene()
    # ---- 16 materials: reveal passes are declared in order inside build_materials() ----
    build_materials()
    print("STAGE_01_05 body blocking / stripe / panels / hubs")
    body_mod.build_body_all()
    print("STAGE_04_05 sensor + lower chassis + optics")
    heads_mod.build_sensor_chassis()
    print("STAGE_06_15 walking legs, manipulators, pistons, feet, vents, cables, details")
    limbs_mod.build_all_limbs()
    print("STAGE_20 studio lighting, seamless floor, camera, compositor")
    studio = studio_mod.build_studio(scene)
    print("STAGE_18 rig + IK/FK controls")
    rig_mod.build_armature(scene)
    print("STAGE_19 walk cycle + camera choreography + secondary motion")
    rig_mod.animate_all(scene, studio)
    summary = rig_mod.compute_qc(scene)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    out_blend = os.path.join(os.path.dirname(BASE_DIR), "arachnid.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
    summary["blend_path"] = out_blend
    summary["scene_stats"] = {
        "objects": len(bpy.data.objects), "meshes": len(bpy.data.meshes), "collections": len(bpy.data.collections), "materials": len(bpy.data.materials), "lights": len(bpy.data.lights), "cameras": len(bpy.data.cameras), "armatures": len(bpy.data.armatures), "actions": len(bpy.data.actions)
    }
    summary["elapsed_build_s"] = round(time.time() - t_start, 2)
    with open(os.path.join(os.path.dirname(BASE_DIR), "qc_summary.json"), "w", encoding="utf-8") as fj:
        json.dump(summary, fj, indent=2)
    print("BUILD_SUMMARY_BEGIN")
    print(json.dumps(summary, indent=2))
    print("BUILD_SUMMARY_END")

if __name__ == "__main__":
    main()
