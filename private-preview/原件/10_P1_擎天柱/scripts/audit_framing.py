#!/usr/bin/env python3
"""Camera framing audit: project hero-assembly world AABB corners and anatomical landmark centres to screen pixels at key frames."""
import os, sys, json, time, argparse
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0,SCRIPT_DIR)
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import ember_spec as S, ember_rig as R
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser(); ap.add_argument('--blend',default=os.path.join(ROOT,'ember-signal.blend')); ap.add_argument('--out',default=os.path.join(ROOT,'docs/camera_framing_audit.json')); ap.add_argument('--frames',default='104,357,419,480,601,680,777,832,955,1005,1025,1050,1120,1140,1152')
args=ap.parse_args(argv); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend)); sc=bpy.context.scene; cam=sc.camera; W,H=S.RES_X,S.RES_Y
root_names=sorted(R.IDS.values()); rootset=set(root_names)
def ancestors(o):
    out=[]; p=o.parent
    while p is not None: out.append(p.name); p=p.parent
    return out
owner={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    for a in ancestors(o):
        if a in rootset: owner[o.name]=a; break
hero_meshes={a:[] for a in root_names}
for nm,a in owner.items(): hero_meshes[a].append(bpy.data.objects[nm])
TITLE_RECT=[812,130,1245,282]  # title overlay slate design box x0,y0,x1,y1 in 1280x536 pixels
KEYMAP={'CrownHelmet':'ASM_24_CrownHelmet_Blue','SilverFace_centre':'ASM_25_SilverFaceplate','Eyes_pairstub':'ASM_26_Eyes_BluePair','ChestCore':'ASM_20_ChestCore','AbdomenArmor':'ASM_22_AbdomenArmor'}
def to_px(v):
    co=world_to_camera_view(sc,cam,v); return [round(co.x*W,1), round((1.0-co.y)*H,1)]
out={'blend':os.path.abspath(args.blend),'resolution':[W,H],'title_slate_design_rect_px':TITLE_RECT,'method':'world_to_camera_view on every descendant mesh AABB corner (world bounds) for the 49 hero assemblies at each sampled frame; screen px=(x*1280,(1-y)*536). This is a conservative projected-envelope check, not pixel segmentation. Screen-right is approximately world -X under the TRACK_TO camera. Anatomical landmarks are the evaluated root centres from ember_rig.stateAt(t) plus wrist endpoints from arm_poses().','frames':[]}
for f in [int(x) for x in args.frames.split(',')]:
    sc.frame_set(f); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); dg.update(); t=(f-1)/S.FPS
    poses=R.stateAt(t)
    pts={'CrownHelmet':poses['ASM_24_CrownHelmet_Blue']['loc'],'SilverFace_centre':poses['ASM_25_SilverFaceplate']['loc'],'Eyes_pairstub':poses['ASM_26_Eyes_BluePair']['loc'],'ChestCore':poses['ASM_20_ChestCore']['loc'],'AbdomenArmor':poses['ASM_22_AbdomenArmor']['loc'],'LeftWrist':R.arm_poses(-1,t)[2],'RightWrist':R.arm_poses(1,t)[2]}
    sx=[]; sy=[]; per=[]; title_corners=[]; offscreen=0; total=0
    for a in root_names:
        ax0=1e9; ax1=-1e9; ay0=1e9; ay1=-1e9; any_visible=False
        for ob in hero_meshes[a]:
            eo=ob.evaluated_get(dg); M=eo.matrix_world
            for c in eo.bound_box:
                x,y=to_px(M@Vector(c)); total+=1
                if 0<=x<=W and 0<=y<=H:
                    any_visible=True; sx.append(x); sy.append(y); ax0=min(ax0,x); ax1=max(ax1,x); ay0=min(ay0,y); ay1=max(ay1,y)
                else: offscreen+=1
                if TITLE_RECT[0]<=x<=TITLE_RECT[2] and TITLE_RECT[1]<=y<=TITLE_RECT[3]: title_corners.append([a,round(x,1),round(y,1)])
        if any_visible: per.append({'assembly':a,'screen_bbox_visible_corners':[round(ax0,1),round(ay0,1),round(ax1,1),round(ay1,1)]})
    bbox=[round(min(sx),1),round(min(sy),1),round(max(sx),1),round(max(sy),1)] if sx else None
    envelope_intersects_title_rect=None if bbox is None else not (bbox[2]<TITLE_RECT[0] or bbox[0]>TITLE_RECT[2] or bbox[3]<TITLE_RECT[1] or bbox[1]>TITLE_RECT[3])
    body_points={k:{'screen_px':to_px(Vector(v)),'world_xyz':[round(x,3) for x in v]} for k,v in pts.items()}
    rec={'frame':f,'t':round(t,3),'shot':S.shot_at(f)['id'],'progress01':round(S.progress01(t),4),'hero_visible_AABB_envelope_px':bbox,'hero_AABB_corner_count':total,'corners_outside_frame':offscreen,'anatomical_landmark_screen_px':body_points,'title_slate_rect_px':TITLE_RECT,'hero_AABB_envelope_intersects_title_rect':envelope_intersects_title_rect,'hero_AABB_corners_found_inside_title_rect':len(title_corners),'title_corners_examples':title_corners[:8],'assemblies_visible':per}
    out['frames'].append(rec)
tw=[r for r in out['frames'] if r['shot']=='S_J' and r['t']>=42.35]
out['summary']={'frames_checked':len(out['frames']),'title_window_frames_checked':[r['frame'] for r in tw],'hero_envelope_never_intersects_title_rect_in_title_window':all(r['hero_AABB_envelope_intersects_title_rect'] is False for r in tw),'hero_envelope_max_x_in_title_window_px':max(r['hero_visible_AABB_envelope_px'][2] for r in tw),'title_rect_x0_px':TITLE_RECT[0],'title_window_min_gap_px':round(TITLE_RECT[0]-max(r['hero_visible_AABB_envelope_px'][2] for r in tw),1),'hero_AABB_corners_inside_title_rect_in_title_window':sum(r['hero_AABB_corners_found_inside_title_rect'] for r in tw),'note':'Conservative world-AABB corner projection. Actual pixel coverage must be confirmed by the composited render previews (renders/keyframes, renders/review/title_test_f1120.png).'}
os.makedirs(os.path.dirname(args.out),exist_ok=True); json.dump(out,open(args.out,'w'),indent=2,ensure_ascii=False)
print('FRAMING_AUDIT',json.dumps(out['summary']))
for r in out['frames']: print('FR',r['frame'],r['shot'],'bbox',r['hero_visible_AABB_envelope_px'],'titleIntersects',r['hero_AABB_envelope_intersects_title_rect'],'titleCorners',r['hero_AABB_corners_found_inside_title_rect'],'landmarks',{k:v['screen_px'] for k,v in r['anatomical_landmark_screen_px'].items()})