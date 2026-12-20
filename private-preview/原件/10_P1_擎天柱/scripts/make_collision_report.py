import json, collections, os
ROOT='/Users/yang/Downloads/擎天柱'
dense=json.load(open(ROOT+'/docs/collision_dense_final.json'))
diag=json.load(open(ROOT+'/docs/collision_diag_final_residual.json'))
un=[e for e in dense['events_all'] if e['kind']=='unexpected_overlap']
allow=[e for e in dense['events_all'] if e['kind']=='intended_joint_contact']
def aggregate(rs):
    d={}
    for r in rs:
        k=tuple(r['pair'])
        e=d.setdefault(k, dict(pair=list(k), kind=r['kind'], frame_count=0, first_frame=r['frame'], last_frame=r['frame'], frames=[], total_triangle_pairs=0, max_triangle_pairs=0))
        e['frame_count']+=1; e['frames'].append(r['frame']); e['first_frame']=min(e['first_frame'],r['frame']); e['last_frame']=max(e['last_frame'],r['frame']); e['total_triangle_pairs']+=r['triangle_pair_count']; e['max_triangle_pairs']=max(e['max_triangle_pairs'],r['triangle_pair_count'])
    return sorted(d.values(), key=lambda x:(-x['total_triangle_pairs'],x['pair']))
report={
 'title':'EMBER SIGNAL collision audit - final v15',
 'blend':ROOT+'/ember-signal.blend',
 'method':dense['method'],
 'sampling':{'frames_sampled':dense['sampling']['frames_sampled'],'range':[dense['sampling']['start'],dense['sampling']['end']],'step_frames':4,'sampling_hz':6.0,'final_frame_appended':1152,'not_all_1152_frames':'This audit samples every 4th frame (289 frames incl. 1152); it is not a proof over all 1152 continuous frames. Incidences between sampled instants could be missed.'},
 'aabb_eps_m':dense['aabb_eps_m'],
 'allowed_list':dense['allowed_list'],
 'counts':dense['counts'],
 'allowed_contacts_aggregate':aggregate(allow),
 'unexpected_overlaps_aggregate':aggregate(un),
 'unexpected_events':un,
 'residual_pair_child_mesh_evidence':diag['pair_events'],
 'stage_history':{'v7_before_choreography':{'unexpected_events':257,'unexpected_pairs':38,'max_tri':1511},'v8':{'unexpected_events':113,'unexpected_pairs':24},'v9':{'events':68,'pairs':19},'v10':{'events':23,'pairs':9},'v11':{'events':16,'pairs':6},'v15_final':{'events':len(un),'pairs':len({tuple(e['pair']) for e in un})},'note':'Choreography iterated with child-mesh diagnosis: outboard staging lanes for axle/tanks/stacks/rear wheels, cab-front ride-along for hood/grille/core/windows/spine/abdomen, delayed greave staging and speed retiming. Structural motion audit passed after retiming.'},
 'interpretation':{
   'intended_joint_contact':'Allowlist = designed mechanical-fitting pairs (shoulder axle vs upper arm, shoulder armor vs axle/upper arm, upper arm vs forearm, forearm vs hand, pelvis vs thigh, thigh vs knee, knee vs shin, shin vs foot, shin vs greave, axle vs front-wheel hub cups while truck, stack vs folded shoulder pod). Counted separately; triangle counts span mating parts, not visual penetration.',
   'unexpected_overlap':'Pairs outside the allowlist that BVH finds intersecting polygon pairs during sampled transition frames. These are NOT claimed designed joints and NOT claimed absent.',
   'final_hold':'No unexpected_overlap events after frame 509 (t=21.333 s); every sampled frame 510-1152 had no unexpected pair hits. Final stance 25-48 s is clean for unexpected pairs under this sampling.'},
 'unresolved':[
   {'pair':['ASM_08_ChassisFrame','ASM_47_Foot_L'],'frames':[489,493,497,501,505,509],'t_window':[20.333,21.333],'max_tri_pairs':140,'cause':'Chassis_TwinRails/EndCaps sweep across folded Foot_L heel/instep/sole/toe armor during chassis tilt-and-rise in far-rear staging bay.','status':'UNRESOLVED during transition'},
   {'pair':['ASM_08_ChassisFrame','ASM_48_Foot_R'],'frames':[489,493,497,501,505,509],'t_window':[20.333,21.333],'max_tri_pairs':136,'cause':'same as Foot_L, mirrored','status':'UNRESOLVED during transition'},
   {'pair':['ASM_04_ChromeGrille','ASM_22_AbdomenArmor'],'frames':[429],'t_window':[17.833],'max_tri_pairs':636,'cause':'Abdomen copper/gold ribs and dark link rails cross Grille_ChromeLattice/DarkDepthBars during abdomen rise from y=3.75 toward cab-front ride slot.','status':'UNRESOLVED single sampled frame'},
   {'pair':['ASM_08_ChassisFrame','ASM_23_Pelvis_Hip'],'frames':[417],'t_window':[17.333],'max_tri_pairs':82,'cause':'Chassis_EndCaps (still low truck bay) brush Pelvis_R hip-socket hub/ring/bolts while pelvis lifts.','status':'UNRESOLVED single sampled frame'}],
 'not_claimed':'Not a whole-film continuous proof; not a zero-interpenetration claim. No unexpected collision occurred in final static hero states under this sampling. Environment geometry (floor/walls) is outside this assembly-to-assembly audit; grounding is checked visually and via foot-landing keys.',
 'evidence_logs':['docs/collision_dense_final.json','docs/collision_diag_final_residual.json','docs/collision_dense_final.log'],'final_blend_sha256':'eadd8a476e6dc1d8c0fda649bbb40d2920f9d0d9788a0a579209c47bf8e493c5','rerun_note':'Dense audit re-run on the final phase_window-metadata-synced blend after saving; same 14 unexpected events / 4 pairs as v15. Geometry/animations/camera unchanged.'
}
json.dump(report,open(ROOT+'/docs/collision_report.json','w'),indent=2,ensure_ascii=False)
print('written events',len(un),'pairs',len({tuple(e['pair']) for e in un}))
print('ALLOWED_SUMMARY')
for a in aggregate(allow): print(a['pair'], a['frame_count'], a['first_frame'], a['last_frame'], a['max_triangle_pairs'])
print('UNEXPECTED_SUMMARY')
for a in aggregate(un): print(a['pair'], a['frame_count'], a['first_frame'], a['last_frame'], a['max_triangle_pairs'])