#!/usr/bin/env python3
"""Child-mesh level collision diagnosis for selected frames. Does not modify the blend."""
import os, sys, json, time, argparse, collections
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import ember_rig as R
import ember_hero as H
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--blend', default=os.path.join(ROOT,'ember-signal.blend')); ap.add_argument('--frames', default='1,104,228,240,357,419,480,530,601,680,745,777,832,900,1005,1120,1152'); ap.add_argument('--only-unexpected', action='store_true'); ap.add_argument('--out', default=os.path.join(ROOT,'docs/collision_diag.json'))
args=ap.parse_args(argv); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend)); sc=bpy.context.scene
root_names=sorted(R.IDS.values()); root_set=set(root_names)
def ancestors(o):
    out=[]; p=o.parent
    while p is not None: out.append(p.name); p=p.parent
    return out
meshes_by_root={a:[] for a in root_names}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    for a in ancestors(o):
        if a in root_set: meshes_by_root[a].append(o); break
allowset={tuple(sorted(p)) for p in H.ALLOWED_JOINT_CONTACTS}
def make_tree(a,dg):
    verts=[]; polys=[]; meta=[]
    for o in sorted(meshes_by_root[a], key=lambda x:x.name):
        eo=o.evaluated_get(dg); me=eo.to_mesh(); M=eo.matrix_world; base=len(verts)
        for v in me.vertices: verts.append(M @ v.co)
        for p in me.polygons: polys.append([base+i for i in p.vertices]); meta.append(o.name)
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(verts,polys,all_triangles=False,epsilon=0.0), meta
def aabb(meshes,dg):
    lo=[1e30]*3; hi=[-1e30]*3
    for o in meshes:
        eo=o.evaluated_get(dg); M=eo.matrix_world
        for c in eo.bound_box:
            v=M @ Vector(c)
            for k in range(3): lo[k]=min(lo[k],v[k]); hi[k]=max(hi[k],v[k])
    return lo,hi
frames=[int(x) for x in args.frames.split(',') if x.strip()]
agg=collections.defaultdict(int); pair_events=[]
for f in frames:
    sc.frame_set(f); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    boxes={a:aabb(meshes_by_root[a],dg) for a in root_names}
    cands=[]
    for i,a in enumerate(root_names):
        for b in root_names[i+1:]:
            la,ha=boxes[a]; lb,hb=boxes[b]
            if all(ha[k]+0.003>=lb[k] and hb[k]+0.003>=la[k] for k in range(3)): cands.append((a,b))
    trees={}
    for a,b in cands:
        if a not in trees: trees[a]=make_tree(a,dg)
        if b not in trees: trees[b]=make_tree(b,dg)
        ov=trees[a][0].overlap(trees[b][0])
        if not ov: continue
        key=tuple(sorted((a,b))); unexpected=key not in allowset
        if args.only_unexpected and not unexpected: continue
        sub=collections.Counter()
        for ia,ib in ov:
            na=trees[a][1][ia]; nb=trees[b][1][ib]; sub[tuple(sorted((na,nb)))] += 1
        pair_events.append({'frame':f,'t':round((f-1)/24,3),'pair':list(key),'class':'unexpected' if unexpected else 'allowed','tri_pairs':len(ov),'subparts':[[x[0],x[1],c] for x,c in sub.most_common(8)]})
        for (na,nb),c in sub.items(): agg[(na,nb,'UNEXPECTED' if unexpected else 'ALLOWED')] += c
os.makedirs(os.path.dirname(args.out),exist_ok=True)
summary=[{'subA':k[0],'subB':k[1],'class':k[2],'tri_pair_hits':v} for k,v in sorted(agg.items(), key=lambda kv:-kv[1])[:80]]
json.dump({'frames':frames,'pair_events':pair_events,'subpart_aggregation':summary}, open(args.out,'w'), indent=2)
print('DIAG_EVENTS', len(pair_events))
for e in pair_events:
    if e['class']=='unexpected':
        print('F',e['frame'],e['pair'],'tris',e['tri_pairs'],'SUB',e['subparts'][:4])
print('TOP_SUBPARTS')
for s in summary[:30]: print(s)