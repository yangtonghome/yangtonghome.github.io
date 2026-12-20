#!/usr/bin/env python3
"""Dense pair-wise triangle-intersection audit of the 49 rigid assemblies using world AABB culling + BVHTree.overlap."""
import os, sys, json, math, time, argparse, itertools
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import ember_spec as S
import ember_rig as R
import ember_hero as H
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--blend', default=os.path.join(ROOT, 'ember-signal.blend')); ap.add_argument('--out', default=os.path.join(ROOT, 'docs/collision_report.json')); ap.add_argument('--step', type=int, default=4); ap.add_argument('--start', type=int, default=1); ap.add_argument('--end', type=int, default=1152); ap.add_argument('--frames-list', default=''); ap.add_argument('--aabb-eps', type=float, default=0.003)
args = ap.parse_args(argv)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend)); sc = bpy.context.scene

root_names = sorted(R.IDS.values())
root_set = set(root_names)
def ancestors(o):
    out=[]; p=o.parent
    while p is not None: out.append(p.name); p=p.parent
    return out
owner = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for a in ancestors(o):
        if a in root_set: owner[o.name] = a; break
meshes_by_root = {a: [] for a in root_names}
for name,a in owner.items(): meshes_by_root[a].append(bpy.data.objects[name])
allowset = {tuple(sorted(p)) for p in H.ALLOWED_JOINT_CONTACTS}

def world_aabb(meshes, dg):
    lo=[1e30,1e30,1e30]; hi=[-1e30,-1e30,-1e30]
    for o in meshes:
        eo=o.evaluated_get(dg); M=eo.matrix_world
        bb=eo.bound_box
        for c in bb:
            v=M @ Vector((c[0],c[1],c[2]))
            if v.x<lo[0]: lo[0]=v.x
            if v.y<lo[1]: lo[1]=v.y
            if v.z<lo[2]: lo[2]=v.z
            if v.x>hi[0]: hi[0]=v.x
            if v.y>hi[1]: hi[1]=v.y
            if v.z>hi[2]: hi[2]=v.z
    return lo, hi

def make_tree(a, dg):
    verts=[]; polys=[]
    for o in meshes_by_root[a]:
        eo=o.evaluated_get(dg); me=eo.to_mesh(); M=eo.matrix_world
        base=len(verts)
        for v in me.vertices: verts.append(M @ v.co)
        for p in me.polygons:
            polys.append([base+i for i in p.vertices])
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)

def boxes_overlap(lo1,hi1,lo2,hi2,eps):
    for k in range(3):
        if hi1[k] + eps < lo2[k] or hi2[k] + eps < lo1[k]: return False
    return True

if args.frames_list.strip(): frames=[int(x) for x in args.frames_list.split(',') if x.strip()]
else: frames=list(range(args.start, args.end+1, args.step))
if S.FRAME_END not in frames: frames.append(S.FRAME_END)
frames=sorted(set(frames))
records=[]; per_frame=[]; unexpected=[]; allowed=[]; max_candidates=0; max_candidates_frame=None; t0=time.time()
for idx,f in enumerate(frames):
    sc.frame_set(f); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    ab={a: world_aabb(meshes_by_root[a],dg) for a in root_names}
    candidates=[]
    for i,a in enumerate(root_names):
        la,ha=ab[a]
        for b in root_names[i+1:]:
            lb,hb=ab[b]
            if boxes_overlap(la,ha,lb,hb,args.aabb_eps): candidates.append((a,b))
    if len(candidates)>max_candidates: max_candidates=len(candidates); max_candidates_frame=f
    trees={}
    for (a,b) in candidates:
        if a not in trees: trees[a]=make_tree(a,dg)
        if b not in trees: trees[b]=make_tree(b,dg)
        ov=trees[a].overlap(trees[b])
        if ov:
            key=tuple(sorted((a,b))); kind='intended_joint_contact' if key in allowset else 'unexpected_overlap'
            rec={'frame': f, 't': round((f-1)/S.FPS,3), 'pair': [a,b], 'kind': kind, 'triangle_pair_count': len(ov), 'aabb_overlap': True}
            records.append(rec)
            (allowed if kind=='intended_joint_contact' else unexpected).append(rec)
    per_frame.append({'frame': f, 't': round((f-1)/S.FPS,3), 'candidate_pairs': len(candidates), 'overlap_events': sum(1 for r in records if r['frame']==f)})
    if idx % 25 == 0 or idx == len(frames)-1: print(f'COLLISION frame {f} candidates={len(candidates)} overlap_events_so_far={len(records)} elapsed={round(time.time()-t0,1)}s', flush=True)

def aggregate(rs):
    d={}
    for r in rs:
        k=tuple(r['pair']); e=d.setdefault(k, {'pair': list(k), 'kind': r['kind'], 'frame_count': 0, 'first_frame': r['frame'], 'last_frame': r['frame'], 'frames': [], 'total_triangle_pairs': 0, 'max_triangle_pairs_per_event': 0})
        e['frame_count'] += 1; e['frames'].append(r['frame']); e['last_frame']=r['frame']; e['total_triangle_pairs'] += r['triangle_pair_count']; e['max_triangle_pairs_per_event']=max(e['max_triangle_pairs_per_event'], r['triangle_pair_count'])
    return sorted(d.values(), key=lambda x: (-x['last_frame'], -x['frame_count'], -x['total_triangle_pairs']))

agg_allowed=aggregate(allowed); agg_unexpected=aggregate(unexpected)
all_pairs=set(tuple(r['pair']) for r in records)
report={
    'blend': os.path.abspath(args.blend), 'method': 'Each assembly = union of all evaluated descendant meshes (world coords). Every sampled frame builds AABBs for 49 assemblies; all AABB-overlapping pairs are tested by BVHTree.FromPolygons(...).overlap(). Counts are intersecting polygon pairs per event.',
    'sampling': {'frames_sampled': len(frames), 'start': frames[0], 'end': frames[-1], 'step': args.step if not args.frames_list else None, 'hz': round(S.FPS/(args.step if not args.frames_list else 1),3), 'frame_list': frames if len(frames)<=40 else None, 'note': 'Dense 6 Hz sampling; collisions existing only between sampled frames could be missed. Full-frame proof not claimed.'},
    'aabb_eps_m': args.aabb_eps,
    'allowed_list': [list(p) for p in sorted(allowset)],
    'counts': {'overlap_events_total': len(records), 'intended_joint_contact_events': len(allowed), 'unexpected_overlap_events': len(unexpected), 'unique_pairs_overlapping': len(all_pairs), 'unexpected_pair_count': len(agg_unexpected), 'max_candidate_pairs_in_one_frame': max_candidates, 'max_candidate_frame': max_candidates_frame, 'elapsed_s': round(time.time()-t0,2) if False else round(time.time()-t0,2)},
    'allowed_contacts': agg_allowed, 'unexpected_overlaps': agg_unexpected,
    'events_all': records,
    'per_frame_summary': per_frame if len(per_frame)<=400 else None,
    'completeness_statement': 'BVH intersection audit across ' + str(len(frames)) + ' sampled frames (every ' + str(args.step) + ' frames unless noted). This is a geometric triangle-intersection check, not a rendering occlusion/visibility test or a continuous-time proof; intersecting joints in the allowed list are documented mechanical contacts. Any unexpected overlaps are listed with frames and pairs.'
}
os.makedirs(os.path.dirname(args.out), exist_ok=True)
with open(args.out, 'w', encoding='utf-8') as fp: json.dump(report, fp, ensure_ascii=False, indent=2)
print('COLLISION_DONE sampled', len(frames), 'events', len(records), 'unexpected_events', len(unexpected), 'unexpected_pairs', len(agg_unexpected), 'allowed_events', len(allowed), 'elapsed', round(time.time()-t0,2))
print('UNEXPECTED_PAIRS', json.dumps([{'pair':a['pair'],'frames':a['frame_count'],'first':a['first_frame'],'last':a['last_frame'],'max_tris':a['max_triangle_pairs_per_event']} for a in agg_unexpected[:30]], ensure_ascii=False))
print('ALLOWED_PAIRS', json.dumps([{'pair':a['pair'],'frames':a['frame_count'],'first':a['first_frame'],'last':a['last_frame'],'max_tris':a['max_triangle_pairs_per_event']} for a in agg_allowed[:20]], ensure_ascii=False))