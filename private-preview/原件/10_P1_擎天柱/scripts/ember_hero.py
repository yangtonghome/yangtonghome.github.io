#!/usr/bin/env python3
"""Builds the 49 named rigid assemblies (and their articulated sub-joints) for EMBER SIGNAL.
All geometry is procedural bmesh; each assembly is one root Empty + fixed child meshes + documented materials.
The same mesh objects are used in truck, intermediate and robot poses (no swapping, hiding or scaling)."""
import math, json
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
import ember_geom as G
import ember_rig as R
from ember_geom import MAT, COLL, PI, PI2, TAU, AXIS_ROT, add_obj, add_box, add_cyl, add_sphere, add_torus, add_merged_boxes, add_plane, loft_sections, revolve_closed, make_empty

# --- manifest metadata --------------------------------------------------------
JOINT_PARENTS = {
    'JNT_RigRoot': None, 'JNT_Torso': 'JNT_RigRoot', 'JNT_Chest': 'JNT_Torso', 'JNT_Abdomen': 'JNT_Chest',
    'JNT_Backbone': 'JNT_Torso', 'JNT_BackYoke': 'JNT_Backbone', 'JNT_Head': 'JNT_Chest',
    'JNT_Stack_L': 'JNT_Torso', 'JNT_Stack_R': 'JNT_Torso',
    'JNT_Hip': 'JNT_RigRoot', 'JNT_Hip_L': 'JNT_Hip', 'JNT_Hip_R': 'JNT_Hip',
    'JNT_Knee_L': 'JNT_Hip_L', 'JNT_Knee_R': 'JNT_Hip_R',
    'JNT_Shin_L': 'JNT_Knee_L', 'JNT_Shin_R': 'JNT_Knee_R',
    'JNT_Ankle_L': 'JNT_Shin_L', 'JNT_Ankle_R': 'JNT_Shin_R',
    'JNT_Shoulder_L': 'JNT_Chest', 'JNT_Shoulder_R': 'JNT_Chest',
    'JNT_Elbow_L': 'JNT_Shoulder_L', 'JNT_Elbow_R': 'JNT_Shoulder_R',
    'JNT_Wrist_L': 'JNT_Elbow_L', 'JNT_Wrist_R': 'JNT_Elbow_R',
}

ASSEMBLY_META = [
    (1,  'JNT_Torso',      '驾驶室/车壳（红）',          'task_text_anchor+inferred_geometry', 'Paramount 006s/102s stated anchor: red cab, blue sleeper, long-hood tractor; dimensions inferred', 'cab_lift 13.20-18.40'),
    (2,  'JNT_BackYoke',   '蓝卧铺→后背/肩桥蓝甲',       'task_text_anchor+inferred_geometry', 'Paramount 102s stated anchor: blue sleeper with blue/orange flames; rear-cape dual use inferred', 'cab_lift 13.20-18.40; back slide to 19.60'),
    (3,  'JNT_Abdomen',    '引擎盖→胸腹外甲',            'task_text_anchor+inferred_geometry', 'Paramount 006s stated long hood; split twin-lobe abdomen armor inferred', 'hood_armor 14.20-18.40 (ride cab front)'),
    (4,  'JNT_Abdomen',    '格栅→胸腹镀铬肋栅',          'task_text_anchor+inferred_geometry', 'Paramount 006s stated chrome vertical-bar grille; laminated sternum-vent dual use inferred', 'grille 14.60-18.40 (ride cab front)'),
    (5,  'JNT_Hip',        '保险杠→髋前镀铬护杠',        'inferred_dual_use+designed_motion', 'Bumper geometry from task list; robot waist-guard role is designed/inferred', 'bumper 16.20-20.20'),
    (6,  'JNT_Chest',      '左挡风玻璃→左倾分体胸窗',    'task_text_anchor+inferred_joint_axes', 'Paramount 018s stated windshield-to-chest-window fold; hinge axis, over-swirl and slanted seat inferred/designed', 'window_open 12.00-13.20; chest ride 13.20-18.40'),
    (7,  'JNT_Chest',      '右挡风玻璃→右倾分体胸窗',    'task_text_anchor+inferred_joint_axes', 'Paramount 018s stated windshield-to-chest-window fold; hinge axis, over-swirl and slanted seat inferred/designed', 'window_open 12.00-13.20; chest ride 13.20-18.40'),
    (8,  'JNT_Backbone',   '车架纵梁→后脊桁架',          'inferred_dual_use+designed_motion', 'Chassis frame from task list; vertical spine-ladder role inferred', 'frame hold 13.90-18.40; back+tilt 18.40-21.15; slot+rise 21.15-22.45'),
    (9,  'JNT_Backbone',   '车尾后车架护板→后脊蓝甲',    'inferred_dual_use+designed_motion', 'Rear chassis/tail armor from task list; vertical back-plate role inferred', 'rear_plate 15.80-19.40'),
    (10, 'JNT_Hip',        '前桥→髋部横梁（关节桥）',    'inferred_dual_use+designed_motion', 'Front axle under-rig geometry; hip-gantry role, knuckle/boss dimensions inferred; hub cups contact front wheels at truck pose by design', 'axle_unlock/outboard 9.35-11.45; rearward 16.40-18.60; high return 21.60-23.10'),
    (11, 'JNT_Ankle_L',    '前轮L→左踝侧轮毂/足轮',      'inferred_dual_use+designed_motion', 'Front wheel 1 from task list; ankle-side foot wheel role inferred; tread/rim/hub generated', 'unlock 9.35-10.80; truck hold to 20.80; ankle seat 20.80-22.55'),
    (12, 'JNT_Ankle_R',    '前轮R→右踝侧轮毂/足轮',      'inferred_dual_use+designed_motion', 'Front wheel 2 from task list; ankle-side foot wheel role inferred', 'unlock 9.35-10.80; truck hold to 20.80; ankle seat 20.80-22.55'),
    (13, 'JNT_Hip_L',      '后轮L1→左髋侧双联轮内轮',    'inferred_dual_use+designed_motion', 'Rear running-gear wheel 1; hip-side dual rotor role inferred; folding/parked pose designed', 'fold/outboard stage 11.15-13.50; hold to 22.80; hip seat 22.80-24.00'),
    (14, 'JNT_Hip_L',      '后轮L2→左髋侧双联轮外轮',    'inferred_dual_use+designed_motion', 'Rear running-gear wheel 2; outer dual rotor role inferred', 'fold/outboard stage 11.15-13.50; hold to 22.80; hip seat 22.80-24.00'),
    (15, 'JNT_Hip_R',      '后轮R1→右髋侧双联轮内轮',    'inferred_dual_use+designed_motion', 'Rear running-gear wheel 3; hip-side dual rotor role inferred', 'fold/outboard stage 11.15-13.50; hold to 22.80; hip seat 22.80-24.00'),
    (16, 'JNT_Hip_R',      '后轮R2→右髋侧双联轮外轮',    'inferred_dual_use+designed_motion', 'Rear running-gear wheel 4; outer dual rotor role inferred', 'fold/outboard stage 11.15-13.50; hold to 22.80; hip seat 22.80-24.00'),
    (17, 'JNT_Torso',      '油箱L→左腹侧镀铬燃料筒',     'inferred_dual_use+designed_motion', 'Left fuel tank from task list; vertical chrome side-fuel cell role inferred', 'tank_lift 14.40-22.75 (truck hold to 19.30; outboard 19.30-22.75)'),
    (18, 'JNT_Torso',      '油箱R→右腹侧镀铬燃料筒',     'inferred_dual_use+designed_motion', 'Right fuel tank from task list; vertical chrome side-fuel cell role inferred', 'tank_lift 14.40-22.75 (truck hold to 19.30; outboard 19.30-22.75)'),
    (19, 'JNT_Chest',      '前灯组→胸肩上缘琥珀灯对',    'inferred_dual_use+designed_motion', 'Headlight pair from task list; upper-chest amber marker pair inferred; truck beams handled by LGT_Headlamp spots', 'headlights 14.60-20.00'),
    (20, 'JNT_Chest',      '胸腔核心（车态为引擎舱余烬核）', 'task_text_anchor+designed_lighting', 'Paramount 048s/123s stated mechanical torso; glowing blue core concept designed; truck engine-bay station inferred', 'core_rise 14.30-18.40 (ride cab front)'),
    (21, 'JNT_Abdomen',    '腹脊/脊柱核心',              'task_text_anchor+inferred_geometry', 'Paramount 048s stated exposed spine; dark rod + alternating copper/gold vertebra plates inferred', 'spine 12.40-18.40 (low slide 12.40-13.00; cab-front ride 13.80-18.40)'),
    (22, 'JNT_Abdomen',    '腹甲/金铜肋甲',              'task_text_anchor+inferred_geometry', 'Paramount 048s stated exposed mechanical abdomen; copper/gold rib cage dimensions inferred', 'abdomen 14.40-18.20 (low slide 14.40-16.00; rise 17.20-18.20)'),
    (23, 'JNT_Hip',        '骨盆/髋总成（车态后桥差速壳体）', 'inferred_dual_use+designed_motion', 'Pelvis/hip structure from task list; truck differential housing dual use inferred; hip sockets contact thighs by design', 'pelvis 16.80-21.20'),
    (24, 'JNT_Head',       '蓝冠盔（车态驾驶室顶整流冠）', 'task_text_anchor+inferred_geometry', 'Paramount 029s/123s and ILM 088s stated blue crowned helmet; dome/fins/dimensions inferred; cab-roof stowage designed', 'roof ride 13.20-18.40; head lift 18.40-21.30'),
    (25, 'JNT_Head',       '银面罩（车态车顶前银导流板）', 'task_text_anchor+inferred_geometry', 'Paramount 029s/123s/ILM 088s stated silver faceplate; silver openings geometry inferred; roof-visor stowage designed', 'roof ride 13.20-18.40; face lift 18.40-21.30'),
    (26, 'JNT_Head',       '双眼蓝灯（车态车顶标记灯位）', 'task_text_anchor+inferred_geometry', 'Paramount 123s stated blue eyes; lens slits & bezel geometry inferred; cab-roof blue marker stowage designed', 'roof ride 13.20-18.40; eye seat 18.40-21.30'),
    (27, 'JNT_Stack_L',    '左竖烟囱→左肩后竖烟囱',      'task_text_anchor+inferred_geometry', 'Paramount 006s/102s stated twin vertical stacks; heat gradient/rings inferred; shoulder-back retention designed', 'stack_stage 17.40-21.10 (outboard 17.40-19.30; rise 19.30-20.70; close 21.10)'),
    (28, 'JNT_Stack_R',    '右竖烟囱→右肩后竖烟囱',      'task_text_anchor+inferred_geometry', 'Paramount 006s/102s stated twin vertical stacks; heat gradient/rings inferred', 'stack_stage 17.40-21.10 (outboard 17.40-19.30; rise 19.30-20.70; close 21.10)'),
    (29, 'JNT_Shoulder_L', '左肩甲（车态蓝侧整流舱）',    'task_text_anchor+inferred_geometry', 'ILM 080s stated shoulder material anchor; blue flame pauldron geometry/stowage inferred', 'unfold 15.80-19.50'),
    (30, 'JNT_Shoulder_L', '左肩轴/关节鼓',              'inferred_internal_joint+designed_motion', 'Joint axis, drum radii and socket contact inferred; socket↔axle contact is by design', 'unfold 15.80-19.00'),
    (31, 'JNT_Shoulder_L', '左上臂甲',                   'inferred_dual_use+designed_motion', 'Upper arm from task list; folded along cab/sleeper side role inferred; dimensions inferred', 'unfold 15.80-19.20'),
    (32, 'JNT_Elbow_L',    '左前臂（含两片滑动甲片与腕环）', 'inferred_geometry+designed_articulation', 'Forearm, sliding armoured plates, wrist ring inferred/designed; plate slide 37.60-40.60', 'unfold 15.80-19.50; reveal 37.60-40.60'),
    (33, 'JNT_Wrist_L',    '左掌/指节（4指+拇指可动）',  'inferred_geometry+designed_articulation', 'Palm geometry inferred; articulated finger rig original design; two-stage open 18.40-20.50 / 39.40-41.30', 'unfold 15.80-19.80; reveal 39.40-41.30'),
    (34, 'JNT_Shoulder_R', '右肩甲（车态蓝侧整流舱）',    'task_text_anchor+inferred_geometry', 'ILM 080s stated shoulder material anchor; blue flame pauldron geometry/stowage inferred', 'unfold 15.80-19.50'),
    (35, 'JNT_Shoulder_R', '右肩轴/关节鼓',              'inferred_internal_joint+designed_motion', 'Joint axis, drum radii and socket contact inferred; socket↔axle contact by design', 'unfold 15.80-19.00'),
    (36, 'JNT_Shoulder_R', '右上臂甲',                   'inferred_dual_use+designed_motion', 'Upper arm from task list; folded along cab/sleeper side role inferred', 'unfold 15.80-19.20'),
    (37, 'JNT_Elbow_R',    '右前臂（含两片滑动甲片与腕环）', 'inferred_geometry+designed_articulation', 'Forearm and sliding armour plates/wrist ring; reveal camera-side arm', 'unfold 15.80-19.50; reveal 37.60-40.60'),
    (38, 'JNT_Wrist_R',    '右掌/指节（4指+拇指可动）',  'inferred_geometry+designed_articulation', 'Palm/finger rig original design; close-up reveal on right hand', 'unfold 15.80-19.80; reveal 39.40-41.30'),
    (39, 'JNT_Hip_L',      '左大腿（车态后悬架纵梁）',    'inferred_dual_use+designed_motion', 'Thigh from task list; folded rear suspension boom role inferred; hip socket contact by design', 'leg_build 16.80-20.80'),
    (40, 'JNT_Hip_R',      '右大腿（车态后悬架纵梁）',    'inferred_dual_use+designed_motion', 'Thigh from task list; folded rear suspension boom role inferred', 'leg_build 16.80-20.80'),
    (41, 'JNT_Knee_L',     '左膝关节总成',               'inferred_internal_joint+designed_motion', 'Knee joint radii/hub geometry inferred; knee↔thigh/shin socket contact by design', 'leg_build 16.80-20.86'),
    (42, 'JNT_Knee_R',     '右膝关节总成',               'inferred_internal_joint+designed_motion', 'Knee joint radii/hub geometry inferred; socket contact by design', 'leg_build 16.80-20.86'),
    (43, 'JNT_Shin_L',     '左胫/小腿主甲',              'inferred_dual_use+designed_motion', 'Shin/leg structure from task list; folded rear chassis outrigger role inferred', 'leg_build 16.80-21.60'),
    (44, 'JNT_Shin_R',     '右胫/小腿主甲',              'inferred_dual_use+designed_motion', 'Shin/leg structure from task list; folded rear chassis outrigger role inferred', 'leg_build 16.80-21.60'),
    (45, 'JNT_Shin_L',     '左腿甲/胫甲护板',            'inferred_dual_use+designed_motion', 'Greave armor from task list; rear wheel-arch skirt stowage inferred', 'greave hold 15.80-21.60; low slide 21.60-22.20; stand 22.20-22.90; seat 22.90-23.20'),
    (46, 'JNT_Shin_R',     '右腿甲/胫甲护板',            'inferred_dual_use+designed_motion', 'Greave armor from task list; rear wheel-arch skirt stowage inferred', 'greave hold 15.80-21.60; low slide 21.60-22.20; stand 22.20-22.90; seat 22.90-23.20'),
    (47, 'JNT_Ankle_L',    '左靴足（车态后尾稳定靴块）',  'inferred_dual_use+designed_motion', 'Boot/tread foot from task list; folded rear skid-block stowage inferred; ground contact at 23.05 by design', 'foot_left_drop 21.60-23.05; lock 24.25'),
    (48, 'JNT_Ankle_R',    '右靴足（车态后尾稳定靴块）',  'inferred_dual_use+designed_motion', 'Boot/tread foot from task list; folded rear skid-block stowage inferred; ground contact at 23.60 by design', 'foot_right_drop 21.80-23.60; lock 24.25'),
    (49, 'JNT_Torso',      '琥珀示廓灯组→颈后琥珀余烬灯', 'inferred_dual_use+designed_lighting', 'Amber marker light pair from task list; cab-roof edge marker -> neck ember lamps inferred/designed', 'roof ride 13.20-18.40; remain above chest roof'),
]

ALLOWED_JOINT_CONTACTS = [
    ('ASM_10_FrontAxle', 'ASM_11_FrontWheel_L'), ('ASM_10_FrontAxle', 'ASM_12_FrontWheel_R'),
    ('ASM_29_ShoulderArmor_L', 'ASM_30_ShoulderAxle_L'), ('ASM_29_ShoulderArmor_L', 'ASM_31_UpperArm_L'),
    ('ASM_34_ShoulderArmor_R', 'ASM_35_ShoulderAxle_R'), ('ASM_34_ShoulderArmor_R', 'ASM_36_UpperArm_R'),
    ('ASM_30_ShoulderAxle_L', 'ASM_31_UpperArm_L'), ('ASM_35_ShoulderAxle_R', 'ASM_36_UpperArm_R'),
    ('ASM_31_UpperArm_L', 'ASM_32_Forearm_L'), ('ASM_36_UpperArm_R', 'ASM_37_Forearm_R'),
    ('ASM_32_Forearm_L', 'ASM_33_Hand_L'), ('ASM_37_Forearm_R', 'ASM_38_Hand_R'),
    ('ASM_23_Pelvis_Hip', 'ASM_39_Thigh_L'), ('ASM_23_Pelvis_Hip', 'ASM_40_Thigh_R'),
    ('ASM_23_Pelvis_Hip', 'ASM_41_Knee_L'), ('ASM_23_Pelvis_Hip', 'ASM_42_Knee_R'),
    ('ASM_39_Thigh_L', 'ASM_41_Knee_L'), ('ASM_40_Thigh_R', 'ASM_42_Knee_R'),
    ('ASM_41_Knee_L', 'ASM_43_Shin_L'), ('ASM_42_Knee_R', 'ASM_44_Shin_R'),
    ('ASM_43_Shin_L', 'ASM_45_GreaveArmor_L'), ('ASM_44_Shin_R', 'ASM_46_GreaveArmor_R'),
    ('ASM_43_Shin_L', 'ASM_47_Foot_L'), ('ASM_44_Shin_R', 'ASM_48_Foot_R'),
    ('ASM_23_Pelvis_Hip', 'ASM_10_FrontAxle'),
    ('ASM_30_ShoulderAxle_L', 'ASM_29_ShoulderArmor_L'), ('ASM_35_ShoulderAxle_R', 'ASM_34_ShoulderArmor_R'),
    ('ASM_27_ExhaustStack_L', 'ASM_29_ShoulderArmor_L'), ('ASM_28_ExhaustStack_R', 'ASM_34_ShoulderArmor_R'),
    ('ASM_36_UpperArm_R', 'ASM_17_FuelTank_L'), ('ASM_31_UpperArm_L', 'ASM_18_FuelTank_R'),
]

# --- helpers -----------------------------------------------------------------
def add_merged_cylinders(name, specs, mat, parent=None, coll='HERO_OPTIMUS', bevel=0.012, segs=2, smooth=True, sides=16):
    """specs=[(center, radius, depth, axis, optional radius_top)]"""
    bm = bmesh.new()
    for spec in specs:
        center, radius, depth, axis = spec[:4]
        rtop = spec[4] if len(spec) > 4 else radius
        M = Matrix.Translation(Vector(center)) @ Euler(AXIS_ROT[axis], 'XYZ').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=radius, radius2=rtop, depth=depth, matrix=M)
    G.bevel_all(bm, bevel, segs) if bevel > 0 else bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, smooth)

def add_bolt_ring(name, parent, center, ring_r, count, bolt_r, bolt_d, axis, mat, coll='HERO_OPTIMUS', bevel=0.008, sides=6):
    """A ring of hex bolts around the selected axis, merged as one mesh."""
    bm = bmesh.new(); cx, cy, cz = center
    for k in range(count):
        th = TAU * k / count
        if axis == 'X': pos = (cx, cy + ring_r * math.cos(th), cz + ring_r * math.sin(th))
        elif axis == 'Y': pos = (cx + ring_r * math.cos(th), cy, cz + ring_r * math.sin(th))
        else: pos = (cx + ring_r * math.cos(th), cy + ring_r * math.sin(th), cz)
        M = Matrix.Translation(Vector(pos)) @ Euler(AXIS_ROT[axis], 'XYZ').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=bolt_r, radius2=bolt_r, depth=bolt_d, matrix=M)
    G.bevel_all(bm, bevel, 1) if bevel > 0 else bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, True)

# -----------------------------------------------------------------------------
# WHEEL ASSEMBLY BUILDER (tyre, tread lugs, rim barrel, spokes, hub, brake, caliper, stub)
# -----------------------------------------------------------------------------
TIRE_PROFILE = [(0.300, -0.130), (0.315, -0.145), (0.360, -0.150), (0.450, -0.155), (0.490, -0.120), (0.500, -0.060), (0.500, 0.060), (0.490, 0.120), (0.450, 0.155), (0.360, 0.150), (0.315, 0.145), (0.300, 0.130), (0.285, 0.110), (0.285, -0.110)]
RIM_PROFILE = [(0.245, -0.100), (0.250, -0.130), (0.290, -0.130), (0.300, -0.100), (0.300, 0.100), (0.290, 0.130), (0.250, 0.130), (0.245, 0.100)]

def build_wheel(root, tag, out, stub_len):
    revolve_closed(f'Whl_{tag}_TireShell', TIRE_PROFILE, 48, 'X', MAT['Rubber'], root)
    lug_boxes = []
    for row_x, phase in ((-0.045, 0.0), (0.045, PI / 34.0)):
        for k in range(34):
            th = phase + TAU * k / 34.0
            r_c = 0.5075  # radial box center; radial thickness .045 -> outer radius .530 exactly
            lug_boxes.append(((row_x, r_c * math.cos(th), r_c * math.sin(th)), (0.072, 0.045, 0.128), (th, 0.0, 0.0)))
    add_merged_boxes(f'Whl_{tag}_TreadLugs', lug_boxes, MAT['Rubber'], root, bevel=0.011, segs=2)
    revolve_closed(f'Whl_{tag}_RimBarrel', RIM_PROFILE, 44, 'X', MAT['BrushedAluminum'], root)
    spoke_boxes = []
    for k in range(10):
        th = TAU * k / 10.0 + 0.06
        spoke_boxes.append(((out * 0.11, 0.185 * math.cos(th), 0.185 * math.sin(th)), (0.040, 0.220, 0.032), (th, 0.0, 0.0)))
    add_merged_boxes(f'Whl_{tag}_RimSpokes', spoke_boxes, MAT['BrushedAluminum'], root, bevel=0.008, segs=2)
    add_cyl(f'Whl_{tag}_OuterHubCap', (out * 0.13, 0.0, -0.0001), 0.105, 0.118, MAT['Chrome'], root, axis='X', segments=24, bevel=0.012)
    add_bolt_ring(f'Whl_{tag}_HubBolts', root, (out * 0.17, 0.0, 0.0), 0.060, 8, 0.020, 0.036, 'X', MAT['Chrome'], bevel=0.006)
    add_cyl(f'Whl_{tag}_BrakeDisc', (-out * 0.02, 0.0, 0.0), 0.235, 0.050, MAT['DarkSkeleton'], root, axis='X', segments=28, bevel=0.010)
    add_box(f'Whl_{tag}_Caliper', (-out * 0.015, 0.185, 0.115), (0.085, 0.085, 0.095), MAT['Copper'], root, bevel=0.022, segs=2, rot=(0.62, 0.0, 0.0))
    if stub_len > 0.001:
        add_cyl(f'Whl_{tag}_AxleStub', (-out * (0.15 + stub_len / 2.0), 0.0, 0.0), 0.110, stub_len, MAT['MachinedSteel'], root, axis='X', segments=20, bevel=0.015)
    add_sphere(f'Whl_{tag}_ValveCap', (out * 0.15, 0.260, -0.160), 0.028, MAT['CharredJoint'], root, u_segments=12, v_segments=8)

# -----------------------------------------------------------------------------
# TORSO / CHASSIS BUILDERS
# -----------------------------------------------------------------------------
def build_cab(root):
    add_box('Cab_MainShell', (0.0, 0.0, 0.0), (2.45, 1.45, 2.25), MAT['Paint_Red_Flame'], root, bevel=0.14, segs=3)
    add_box('Cab_RoofFairing', (0.0, -0.02, 1.10), (2.38, 1.30, 0.16), MAT['Paint_Red_Flame_B'], root, bevel=0.065, segs=2)
    add_box('Cab_FrontBrowChrome', (0.0, 0.745, 1.08), (1.92, 0.035, 0.09), MAT['Chrome'], root, bevel=0.018)
    side_windows = []
    for out in (-1, 1):
        add_box('Cab_SideWindow_L' if out < 0 else 'Cab_SideWindow_R', (out * 1.236, 0.15, 0.12), (0.026, 0.90, 0.82), MAT['GlassCabSide'], root, bevel=0.010, segs=2)
        side_windows += [((out * 1.248, 0.15, 0.55), (0.032, 0.94, 0.055), None), ((out * 1.248, 0.15, -0.31), (0.032, 0.94, 0.055), None),
                         ((out * 1.248, 0.61, 0.12), (0.032, 0.055, 0.82), None), ((out * 1.248, -0.31, 0.12), (0.032, 0.055, 0.82), None)]
    add_merged_boxes('Cab_SideWindowChromeFrames', side_windows, MAT['Chrome'], root, bevel=0.010, segs=2)
    trim = []
    for out in (-1, 1):
        trim += [((out * 1.252, 0.0, -0.72), (0.042, 1.18, 0.075), None), ((out * 1.252, 0.48, 0.45), (0.035, 0.04, 0.26), None)]
    add_merged_boxes('Cab_SideSillsHandles', trim, MAT['Chrome'], root, bevel=0.012, segs=2)
    add_merged_boxes('Cab_DoorSeams', [(( -1.238, 0.45, -0.15), (0.012, 0.022, 1.21), None), ((1.238, 0.45, -0.15), (0.012, 0.022, 1.21), None)], MAT['CharredJoint'], root, bevel=0.004, segs=1)
    add_merged_boxes('Cab_RearVentSlats', [((0.0, -0.700, z), (1.20, 0.025, 0.045), None) for z in (-0.55, -0.45, -0.35)], MAT['DarkSkeleton'], root, bevel=0.008)

def build_sleeper(root):
    add_box('Sleeper_MainShell', (0.0, 0.0, 0.0), (2.25, 1.35, 2.10), MAT['Paint_Blue_Flame'], root, bevel=0.13, segs=3)
    add_box('Sleeper_RoofFairing', (0.0, -0.03, 0.99), (2.18, 1.22, 0.15), MAT['Paint_Blue_Flame_B'], root, bevel=0.065, segs=2)
    trim = []
    for out in (-1, 1):
        trim += [((out * 1.145, 0.12, -0.32), (0.04, 0.92, 0.10), None), ((out * 1.145, -0.35, 0.72), (0.04, 0.18, 0.12), None),
                 ((out * 1.145, 0.48, 0.16), (0.035, 0.20, 0.055), None)]
    add_merged_boxes('Sleeper_ChromeSideTrims', trim, MAT['Chrome'], root, bevel=0.012, segs=2)
    add_merged_boxes('Sleeper_SideRibs', [((out * 1.132, y, 0.62), (0.035, 0.16, 0.055), None) for out in (-1, 1) for y in (-0.50, 0.0, 0.50)], MAT['DarkSkeleton'], root, bevel=0.008)

def build_hood(root):
    add_box('Hood_Lobe_L', (-0.715, 0.0, 0.0), (0.68, 1.74, 0.90), MAT['Paint_Red_Flame_A'] if 'Paint_Red_Flame_A' in MAT else MAT['Paint_Red_Flame'], root, bevel=0.095, segs=3)
    add_box('Hood_Lobe_R', (0.715, 0.0, 0.0), (0.68, 1.74, 0.90), MAT['Paint_Red_Flame_B'], root, bevel=0.095, segs=3)
    add_merged_boxes('Hood_InnerChromeRunners', [((x, 0.0, 0.38), (0.10, 1.55, 0.07), None) for x in (-0.29, 0.29)], MAT['Chrome'], root, bevel=0.020, segs=2)
    vents = []
    for out in (-1, 1):
        for y in (-0.34, -0.24, -0.14):
            vents.append(((out * 0.72, y, 0.452), (0.38, 0.045, 0.035), None))
    add_merged_boxes('Hood_OuterVentSlats', vents, MAT['DarkSkeleton'], root, bevel=0.010, segs=2)
    add_merged_boxes('Hood_OuterChromeRails', [((out * 1.035, 0.0, 0.06), (0.045, 1.60, 0.14), None) for out in (-1, 1)], MAT['Chrome'], root, bevel=0.018, segs=2)
    add_merged_boxes('Hood_FrontChromeLips', [((-0.70, 0.850, 0.08), (0.30, 0.04, 0.12), None), ((0.70, 0.850, 0.08), (0.30, 0.04, 0.12), None)], MAT['Chrome'], root, bevel=0.018)
    add_merged_boxes('Hood_WearScratches', [((-0.42, 0.62, 0.475), (0.35, 0.012, 0.008), (0, 0, 0.09)), ((0.53, -0.52, 0.475), (0.24, 0.010, 0.008), (0, 0, -0.13)), ((0.78, 0.2, 0.475), (0.18, 0.010, 0.008), (0, 0, 0.12))], MAT['BrushedAluminum'], root, bevel=0.0)

def build_grille(root):
    frame = [
        ((0.0, 0.0, 0.672), (1.68, 0.20, 0.10), None),
        ((0.0, 0.0, -0.672), (1.68, 0.20, 0.10), None),
        ((-0.79, 0.0, 0.0), (0.10, 0.20, 1.44), None),
        ((0.79, 0.0, 0.0), (0.10, 0.20, 1.44), None),
    ]
    bars = [((x, 0.0, 0.0), (0.072, 0.16, 1.30), None) for x in [round(-0.60 + 0.15 * i, 3) for i in range(9)]]
    bars += [((0.0, 0.0, z), (1.48, 0.12, 0.05), None) for z in (-0.30, 0.30)]
    add_merged_boxes('Grille_ChromeFrame', frame, MAT['Chrome'], root, bevel=0.026, segs=2)
    add_merged_boxes('Grille_ChromeLattice', bars, MAT['Chrome'], root, bevel=0.018, segs=2)
    add_merged_boxes('Grille_DarkDepthBars', [((x, 0.020, 0.0), (0.045, 0.04, 1.22), None) for x in (-0.675, -0.525, -0.375, -0.225, 0.225, 0.375, 0.525, 0.675)], MAT['DarkSkeleton'], root, bevel=0.010)
    add_cyl('Grille_CenterBadge', (0.0, 0.115, 0.52), 0.085, 0.045, MAT['Chrome'], root, axis='Y', segments=16, bevel=0.010)
    pts = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            pts.append(((sx * 0.75, 0.112, sz * 0.62), 0.035, 0.04, 'Y'))
    add_merged_cylinders('Grille_CornerRivets', pts, MAT['Chrome'], root, bevel=0.006, segs=2)
    add_merged_boxes('Grille_HeadWearPatch', [((0.45, 0.115, 0.645), (0.18, 0.018, 0.05), None)], MAT['MachinedSteel'], root, bevel=0.004)

def build_bumper(root):
    add_box('Bumper_ChromeBar', (0.0, 0.0, -0.02), (2.50, 0.25, 0.22), MAT['Chrome'], root, bevel=0.065, segs=3)
    add_box('Bumper_LowerSteelSkid', (0.0, 0.0, -0.14), (2.25, 0.17, 0.12), MAT['MachinedSteel'], root, bevel=0.04, segs=2)
    add_merged_boxes('Bumper_SideOverriders', [((-1.17, 0.0, 0.0), (0.12, 0.22, 0.32), None), ((1.17, 0.0, 0.0), (0.12, 0.22, 0.32), None)], MAT['Chrome'], root, bevel=0.045, segs=2)
    add_merged_boxes('Bumper_RubberImpactStrips', [((0.0, 0.127, 0.0), (1.95, 0.030, 0.16), None)], MAT['Rubber'], root, bevel=0.020)
    add_merged_cylinders('Bumper_ChromeBolts', [((x, 0.118, z), 0.038, 0.045, 'Y') for x in (-0.86, -0.45, 0.0, 0.45, 0.86) for z in (-0.05, 0.05)], MAT['Chrome'], root, bevel=0.006)

def build_window(root, side, out):
    # local frame facing +Y, width .84, height 1.25; origin at centre
    bars = [((-0.37, 0.0, 0.0), (0.10, 0.11, 1.25), None), ((0.37, 0.0, 0.0), (0.10, 0.11, 1.25), None),
            ((0.0, 0.0, -0.575), (0.84, 0.11, 0.11), None), ((0.0, 0.0, 0.575), (0.84, 0.11, 0.11), None)]
    add_merged_boxes(f'Win_{side}_FlameFrame', bars, MAT['Paint_Blue_Flame_B' if side == 'R' else 'Paint_Blue_Flame'], root, bevel=0.026, segs=2)
    add_box(f'Win_{side}_DarkGlass', (0.0, -0.010, -0.01), (0.64, 0.040, 1.02), MAT['GlassDark'], root, bevel=0.018, segs=2)
    gasket = [((0.0, 0.050, 0.506), (0.66, 0.040, 0.032), None), ((0.0, 0.050, -0.516), (0.66, 0.040, 0.032), None),
              ((-0.337, 0.050, 0.0), (0.032, 0.040, 1.05), None), ((0.337, 0.050, 0.0), (0.032, 0.040, 1.05), None)]
    add_merged_boxes(f'Win_{side}_ChromeGasket', gasket, MAT['Chrome'], root, bevel=0.012, segs=2)
    hinge_x = [-0.34, 0.34]
    add_merged_cylinders(f'Win_{side}_ChromeHingePins', [((hx, 0.090, -0.58), 0.055, 0.16, 'X') for hx in hinge_x], MAT['Chrome'], root, bevel=0.012)
    add_merged_cylinders(f'Win_{side}_CornerRivets', [((sx * 0.36, 0.085, sz * 0.54), 0.022, 0.032, 'Y') for sx in (-1, 1) for sz in (-1, 1)], MAT['Chrome'], root, bevel=0.004, sides=6)
    add_merged_boxes(f'Win_{side}_GlassWiperRail', [((0.0, 0.055, -0.44), (0.50, 0.012, 0.030), None)], MAT['MachinedSteel'], root, bevel=0.004)

def build_chassis(root):
    add_merged_boxes('Chassis_TwinRails', [((-0.50, 0.0, 0.0), (0.18, 4.30, 0.30), None), ((0.50, 0.0, 0.0), (0.18, 4.30, 0.30), None)], MAT['MachinedSteel'], root, bevel=0.035, segs=2)
    add_merged_boxes('Chassis_Crossmembers', [((0.0, y, 0.0), (0.92, 0.12, 0.22), None) for y in (-1.80, -0.80, 0.80, 1.80)], MAT['DarkSkeleton'], root, bevel=0.025, segs=2)
    add_merged_boxes('Chassis_EndCaps', [((0.0, y, 0.0), (0.95, 0.20, 0.25), None) for y in (-2.10, 2.10)], MAT['MachinedSteel'], root, bevel=0.045, segs=2)
    add_cyl('Chassis_CopperConduit', (0.0, 0.05, 0.12), 0.048, 4.05, MAT['Copper'], root, axis='Y', segments=20, bevel=0.008)
    # flange bolts distributed along both rails, not an erroneous ring around the Y axis
    bolt_specs = [((sx * 0.59, y, 0.0), 0.024, 0.045, 'X') for sx in (-1, 1) for y in (-1.85, -1.10, -0.35, 0.40, 1.15, 1.90)]
    add_merged_cylinders('Chassis_RailBolts', bolt_specs, MAT['Copper'], root, bevel=0.006, sides=6)
    add_merged_boxes('Chassis_HydraulicClamps', [((x, y, 0.14), (0.22, 0.12, 0.08), None) for x in (-0.38, 0.38) for y in (-1.0, 1.0)], MAT['CharredJoint'], root, bevel=0.015)

def build_rear_armor(root):
    add_box('RearArmor_MainPlate', (0.0, 0.0, 0.0), (1.0, 1.0, 0.24), MAT['Paint_Blue_Flame_B'], root, bevel=0.06, segs=3)
    add_merged_boxes('RearArmor_BackFins', [((x, 0.0, 0.155), (0.045, 0.86, 0.055), None) for x in (-0.28, 0.0, 0.28)], MAT['Chrome'], root, bevel=0.015, segs=2)
    add_merged_boxes('RearArmor_BackClamps', [((0.0, y, 0.158), (0.86, 0.055, 0.045), None) for y in (-0.38, 0.38)], MAT['DarkSkeleton'], root, bevel=0.015)
    add_merged_boxes('RearArmor_CornerBlocks', [((sx * 0.41, sy * 0.41, 0.0), (0.14, 0.14, 0.30), None) for sx in (-1, 1) for sy in (-1, 1)], MAT['CharredJoint'], root, bevel=0.03)
    add_cyl('RearArmor_CopperKnot', (0.0, 0.0, 0.18), 0.065, 0.06, MAT['Copper'], root, axis='Z', segments=18, bevel=0.012)

def build_front_axle(root):
    add_box('Axle_Beam', (0.0, 0.0, 0.0), (2.20, 0.26, 0.20), MAT['MachinedSteel'], root, bevel=0.05, segs=2)
    add_merged_cylinders('Axle_KnuckleHubs', [((x, 0.0, 0.0), 0.24, 0.28, 'X') for x in (-1.16, 1.16)], MAT['BrushedAluminum'], root, bevel=0.022, segs=2)
    add_merged_cylinders('Axle_OuterHubCaps', [((x, 0.0, 0.0), 0.15, 0.09, 'X') for x in (-1.29, 1.29)], MAT['Chrome'], root, bevel=0.018, segs=2)
    add_merged_cylinders('Axle_HipBosses', [((x, 0.0, 0.0), 0.17, 0.24, 'X') for x in (-0.62, 0.62)], MAT['Chrome'], root, bevel=0.02, segs=2)
    add_sphere('Axle_DifferentialCore', (0.0, 0.01, 0.03), 0.16, MAT['Copper'], root, scale=(1.0, 1.15, 0.8), u_segments=24, v_segments=14)
    add_torus('Axle_CopperGuardRing', (0.0, 0.0, 0.0), 0.19, 0.023, MAT['GoldBrass'], root, axis='Y', segments=36, tube_segments=10)
    add_bolt_ring('Axle_KnuckleBolts_L', root, (-1.16, 0.0, 0.0), 0.18, 8, 0.024, 0.04, 'X', MAT['Copper'], bevel=0.006)
    add_bolt_ring('Axle_KnuckleBolts_R', root, (1.16, 0.0, 0.0), 0.18, 8, 0.024, 0.04, 'X', MAT['Copper'], bevel=0.006)
    add_merged_boxes('Axle_HydraulicPlumbing', [((x, -0.13, 0.05), (0.34, 0.07, 0.06), None) for x in (-0.60, 0.60)], MAT['Copper'], root, bevel=0.015)

def build_fuel_tank(root, side, out):
    add_cyl(f'Tank_{side}_Body', (0.0, 0.0, 0.0), 0.24, 1.15, MAT['BrushedAluminum'], root, axis='Y', segments=32, bevel=0.03)
    add_merged_cylinders(f'Tank_{side}_ChromeStraps', [((0.0, y, 0.0), 0.252, 0.05, 'Y') for y in (-0.35, 0.35)], MAT['Chrome'], root, bevel=0.012, segs=2)
    add_merged_cylinders(f'Tank_{side}_EndCaps', [((0.0, y, 0.0), 0.20, 0.06, 'Y') for y in (-0.60, 0.60)], MAT['MachinedSteel'], root, bevel=0.015)
    add_bolt_ring(f'Tank_{side}_EndBolts', root, (0.0, 0.56, 0.0), 0.14, 8, 0.022, 0.035, 'Y', MAT['Copper'], bevel=0.005)
    add_merged_cylinders(f'Tank_{side}_BluePaintBands', [((0.0, 0.18, 0.0), 0.243, 0.075, 'Y'), ((0.0, -0.18, 0.0), 0.243, 0.075, 'Y')], MAT['Paint_Blue_Clean'], root, bevel=0.010, segs=2)

def build_headlight_bank(root):
    for out, side in [(-1, 'L'), (1, 'R')]:
        cx = out * 1.06
        add_cyl(f'Headlight_{side}_Housing', (cx, -0.02, 0.0), 0.18, 0.10, MAT['CharredJoint'], root, axis='Y', segments=22, bevel=0.02)
        add_cyl(f'Headlight_{side}_Bezel', (cx, 0.032, 0.0), 0.205, 0.035, MAT['Chrome'], root, axis='Y', segments=24, bevel=0.010)
        add_cyl(f'Headlight_{side}_Lens', (cx, 0.078, 0.0), 0.145, 0.024, MAT['HeadlightLens'], root, axis='Y', segments=24, bevel=0.008)
        add_torus(f'Headlight_{side}_InnerRing', (cx, 0.084, 0.0), 0.090, 0.012, MAT['GoldBrass'], root, axis='Y', segments=20, tube_segments=8)
    add_merged_boxes('Headlight_MountBridge', [((x, -0.10, 0.0), (0.22, 0.07, 0.18), None) for x in (-1.03, 1.03)], MAT['DarkSkeleton'], root, bevel=0.02)

def build_chest_core(root):
    add_sphere('Core_EmberOrb', (0.0, 0.02, 0.0), 0.14, MAT['CoreBlue'], root, u_segments=36, v_segments=22)
    add_sphere('Core_WhiteHotFilament', (0.0, 0.045, 0.0), 0.060, MAT['CoreHot'], root, u_segments=24, v_segments=14)
    add_torus('Core_ChromeCageRing', (0.0, -0.02, 0.0), 0.195, 0.022, MAT['Chrome'], root, axis='Y', segments=40, tube_segments=12)
    add_torus('Core_CopperInnerRing', (0.0, 0.06, 0.0), 0.155, 0.026, MAT['Copper'], root, axis='Y', segments=36, tube_segments=10)
    add_bolt_ring('Core_CageBolts', root, (0.0, -0.02, 0.0), 0.185, 8, 0.026, 0.045, 'Y', MAT['GoldBrass'], bevel=0.006)
    add_cyl('Core_DarkBacking', (0.0, -0.12, 0.0), 0.18, 0.05, MAT['DarkSkeleton'], root, axis='Y', segments=24, bevel=0.012)
    add_merged_boxes('Core_SparkProngs', [((x, -0.08, z), (0.035, 0.075, 0.035), None) for x, z in [(-0.16, 0.0), (0.16, 0.0), (0.0, 0.16), (0.0, -0.16)]], MAT['Chrome'], root, bevel=0.008)

def build_spine(root):
    add_cyl('Spine_CentralStrut', (0.0, 0.0, 0.0), 0.075, 1.30, MAT['DarkSkeleton'], root, axis='Z', segments=24, bevel=0.012)
    copper = [((0.0, 0.0, z), (0.44, 0.15, 0.075), None) for z in (-0.60, -0.20, 0.20, 0.60)]
    gold = [((0.0, 0.0, z), (0.44, 0.15, 0.075), None) for z in (-0.40, 0.0, 0.40)]
    add_merged_boxes('Spine_CopperVertebrae', copper, MAT['Copper'], root, bevel=0.028, segs=2)
    add_merged_boxes('Spine_GoldVertebrae', gold, MAT['GoldBrass'], root, bevel=0.028, segs=2)
    add_merged_cylinders('Spine_CopperHydraulics', [((x, 0.04, 0.0), 0.020, 1.14, 'Z') for x in (-0.16, 0.16)], MAT['Copper'], root, bevel=0.006)
    add_merged_boxes('Spine_ChromeClamps', [((0.0, 0.0, z), (0.35, 0.12, 0.030), None) for z in (-0.50, 0.50)], MAT['Chrome'], root, bevel=0.014)
    add_merged_boxes('Spine_CharredLinks', [((x, -0.069, z), (0.06, 0.012, 0.22), None) for x in (-0.17, 0.17) for z in (-0.45, 0.45)], MAT['CharredJoint'], root, bevel=0.006)

def build_abdomen(root):
    ribs_c = [((0.0, 0.0, z), (0.64, 0.26, 0.14), None) for z in (-0.53, -0.01, 0.51)]
    ribs_g = [((0.0, 0.0, z), (0.64, 0.26, 0.14), None) for z in (-0.27, 0.25)]
    add_merged_boxes('Abdomen_CopperRibs', ribs_c, MAT['Copper'], root, bevel=0.045, segs=3)
    add_merged_boxes('Abdomen_GoldRibs', ribs_g, MAT['GoldBrass'], root, bevel=0.045, segs=3)
    add_merged_boxes('Abdomen_DarkLinkRails', [((x, 0.0, 0.0), (0.06, 0.15, 1.24), None) for x in (-0.22, 0.22)], MAT['DarkSkeleton'], root, bevel=0.022, segs=2)
    add_merged_cylinders('Abdomen_CopperSidePistons', [((x, -0.12, 0.0), 0.020, 0.45, 'Z') for x in (-0.26, 0.26)], MAT['Copper'], root, bevel=0.006)
    add_merged_cylinders('Abdomen_ChromeRibFasteners', [((x, 0.145, z), 0.026, 0.045, 'Y') for x in (-0.29, 0.29) for z in (-0.52, -0.26, 0.0, 0.26, 0.50)], MAT['Chrome'], root, bevel=0.006, sides=6)
    add_merged_boxes('Abdomen_VentGaps', [((0.0, 0.124, z), (0.18, 0.018, 0.026), None) for z in (-0.40, -0.14, 0.12, 0.38)], MAT['CharredJoint'], root, bevel=0.006)

# -----------------------------------------------------------------------------
# HEAD BUILDERS
# -----------------------------------------------------------------------------
def ring_points(rx, ry, cy, z, n=14):
    return [(rx * math.cos(TAU * k / n), cy + ry * math.sin(TAU * k / n), z) for k in range(n)]

def build_crown(root):
    dome_sections = [
        ring_points(0.42, 0.26, 0.02, -0.45), ring_points(0.62, 0.35, 0.02, -0.30), ring_points(0.701, 0.39, 0.01, -0.10),
        ring_points(0.712, 0.40, 0.00, 0.10), ring_points(0.64, 0.35, -0.02, 0.28), ring_points(0.48, 0.27, -0.04, 0.42), ring_points(0.30, 0.18, -0.05, 0.46)
    ]
    loft_sections('Crown_BlueDome', dome_sections, MAT['Paint_Blue_Crown'], root)
    # swept crown fins / side crests (lofted tapered 4-sided prisms)
    fin_centers = [(0.46, -0.08), (0.60, -0.12), (0.67, -0.16), (0.70, -0.19), (0.70, -0.20)]
    fin_sizes = [(0.13, 0.16), (0.10, 0.13), (0.075, 0.10), (0.045, 0.070), (0.022, 0.035)]
    fin_zs = [0.05, 0.20, 0.34, 0.44, 0.50]
    for out, side in [(-1, 'L'), (1, 'R')]:
        sections = []
        for (cx, cy), (w, d), z in zip(fin_centers, fin_sizes, fin_zs):
            x = out * cx
            sections.append([(x - w, cy - d, z), (x + w, cy - d, z), (x + w, cy + d, z), (x - w, cy + d, z)])
        loft_sections(f'Crown_{side}_SweptFin', sections, MAT['Paint_Blue_Crown'], root)
        add_box(f'Crown_{side}_FinChromeEdge', (out * 0.70, -0.20 + 0.035, 0.485), (0.050, 0.055, 0.045), MAT['Chrome'], root, bevel=0.018, segs=2, rot=(0.0, 0.0, 0.45 if out > 0 else -0.45))
    add_merged_boxes('Crown_ChromeCenterRidge', [((0.0, y, 0.455), (0.11, 0.42, 0.065), None) for y in (-0.10, 0.12)], MAT['Chrome'], root, bevel=0.022, segs=2)
    add_box('Crown_FrontBrowRail', (0.0, 0.345, 0.062), (1.14, 0.055, 0.065), MAT['Chrome'], root, bevel=0.022, segs=2)
    add_merged_boxes('Crown_SideEarCaps', [((out * 0.705, 0.03, -0.12), (0.075, 0.25, 0.20), None) for out in (-1, 1)], MAT['MachinedSteel'], root, bevel=0.035, segs=2)
    add_merged_cylinders('Crown_EarBolts', [((out * 0.72, 0.03, z), 0.022, 0.035, 'X') for out in (-1, 1) for z in (-0.16, -0.08)], MAT['Copper'], root, bevel=0.005, sides=6)
    add_merged_boxes('Crown_CrestWearLines', [((-0.34, 0.27, 0.22), (0.17, 0.014, 0.014), (0, 0, 0.20)), ((0.42, 0.23, 0.18), (0.14, 0.012, 0.012), (0, 0, -0.16))], MAT['MachinedSteel'], root, bevel=0.003)

def build_faceplate(root):
    add_box('Face_Brow', (0.0, 0.0, 0.31), (1.02, 0.14, 0.16), MAT['SilverFace'], root, bevel=0.05, segs=3)
    add_box('Face_BrowCrest', (0.0, 0.005, 0.395), (0.46, 0.12, 0.055), MAT['SilverFace'], root, bevel=0.024, segs=2)
    add_box('Face_Jaw', (0.0, 0.0, -0.28), (0.98, 0.14, 0.22), MAT['SilverFace'], root, bevel=0.05, segs=3)
    add_box('Face_NoseBridge', (0.0, 0.0, -0.04), (0.14, 0.14, 0.34), MAT['SilverFace'], root, bevel=0.035, segs=2)
    add_box('Face_Cheekbone_L', (-0.455, 0.0, 0.07), (0.14, 0.13, 0.34), MAT['SilverFace'], root, bevel=0.035, segs=2)
    add_box('Face_Cheekbone_R', (0.455, 0.0, 0.070), (0.14, 0.13, 0.34), MAT['SilverFace'], root, bevel=0.035, segs=2)
    add_merged_boxes('Face_ChromeEdgeStrips', [((x, 0.003, 0.08), (0.030, 0.125, 0.39), None) for x in (-0.512, 0.512)], MAT['Chrome'], root, bevel=0.012, segs=2)
    add_merged_boxes('Face_JawVentBars', [((0.0, 0.072, z), (0.50, 0.024, 0.025), None) for z in (-0.35, -0.30, -0.25)], MAT['DarkSkeleton'], root, bevel=0.008)
    add_box('Face_BrowGem', (0.0, 0.074, 0.315), (0.07, 0.020, 0.085), MAT['Copper'], root, bevel=0.025, segs=2)
    add_merged_cylinders('Face_JawRivets', [((x, 0.062, z), 0.025, 0.035, 'Y') for x in (-0.42, 0.42) for z in (-0.32, -0.22)], MAT['Chrome'], root, bevel=0.005, sides=6)
    add_merged_boxes('Face_BrowGrooves', [((-0.34, 0.073, 0.27), (0.24, 0.012, 0.012), (0, 0, -0.10)), ((0.34, 0.073, 0.27), (0.24, 0.012, 0.012), (0, 0, 0.10))], MAT['MachinedSteel'], root, bevel=0.004)

def build_eyes(root):
    bez = []
    for xc in (-0.22, 0.22):
        for dz in (-0.075, 0.075):
            bez.append(((xc, 0.0, 0.02 + dz), (0.26, 0.06, 0.028), None))
        for dx in (-0.127, 0.127):
            bez.append(((xc + dx, 0.0, 0.02), (0.028, 0.06, 0.15), None))
    add_merged_boxes('Eyes_CharredBezelFrames', bez, MAT['CharredJoint'], root, bevel=0.015, segs=2)
    for xc, side in [(-0.22, 'L'), (0.22, 'R')]:
        add_box(f'Eyes_{side}_BlueSocketLiner', (xc, 0.012, 0.02), (0.205, 0.040, 0.118), MAT['DarkSkeleton'], root, bevel=0.022, segs=2)
        add_box(f'Eyes_{side}_BlueLens', (xc, 0.024, 0.02), (0.168, 0.032, 0.085), MAT['EyesBlue'], root, bevel=0.024, segs=3, rot=(0.0, 0.0, 0.08 if side == 'L' else -0.08))
        add_box(f'Eyes_{side}_HotSlit', (xc, 0.043, 0.02), (0.118, 0.010, 0.034), MAT['EyesHot'], root, bevel=0.012, segs=2)
    add_merged_boxes('Eyes_BrowShadowShield', [((0.0, 0.018, 0.105), (0.78, 0.055, 0.035), None), ((0.0, 0.018, -0.065), (0.64, 0.055, 0.030), None)], MAT['Chrome'], root, bevel=0.018, segs=2)

def build_stack(root, side, out):
    add_cyl(f'Stack_{side}_Tube', (0.0, 0.0, 0.0), 0.10, 2.68, MAT['Chrome_Stack'], root, axis='Z', segments=32, bevel=0.012)
    add_cyl(f'Stack_{side}_HeatShield', (0.0, 0.0, 0.55), 0.130, 0.72, MAT['Chrome_Stack'], root, axis='Z', segments=32, bevel=0.015)
    add_merged_cylinders(f'Stack_{side}_ClampRings', [((0.0, 0.0, z), 0.125, 0.045, 'Z') for z in (-1.15, -0.30, 0.55)], MAT['Chrome'], root, bevel=0.012, segs=2)
    add_merged_cylinders(f'Stack_{side}_TipCone', [((0.0, 0.0, 1.30), 0.145, 0.12, 'Z', 0.10)], MAT['Chrome'], root, bevel=0.015, segs=2)
    add_torus(f'Stack_{side}_TipLip', (0.0, 0.0, 1.28), 0.129, 0.020, MAT['Chrome'], root, axis='Z', segments=30, tube_segments=8)
    add_torus(f'Stack_{side}_EmberRing', (0.0, 0.0, 1.335), 0.088, 0.017, MAT['StackEmber'], root, axis='Z', segments=30, tube_segments=8)
    add_cyl(f'Stack_{side}_BaseFlange', (0.0, 0.0, -1.30), 0.15, 0.12, MAT['MachinedSteel'], root, axis='Z', segments=26, bevel=0.018)
    add_bolt_ring(f'Stack_{side}_BaseBolts', root, (0.0, 0.0, -1.28), 0.125, 8, 0.022, 0.035, 'Z', MAT['Copper'], bevel=0.005)
    add_merged_boxes(f'Stack_{side}_HeatScorchBands', [((0.0, 0.0, 1.18), (0.28, 0.28, 0.045), None)], MAT['CharredJoint'], root, bevel=0.02)

# -----------------------------------------------------------------------------
# SHOULDER / ARM / HAND BUILDERS
# -----------------------------------------------------------------------------
def build_shoulder(root, side, out):
    add_box(f'Shoulder_{side}_MainShell', (0.0, -0.01, 0.02), (0.86, 0.36, 0.84), MAT['Paint_Blue_Flame_B' if out > 0 else 'Paint_Blue_Flame'], root, bevel=0.125, segs=3)
    add_box(f'Shoulder_{side}_OuterCrest', (out * 0.27, -0.02, 0.27), (0.26, 0.30, 0.22), MAT['Paint_Blue_Crown'], root, bevel=0.07, segs=2)
    add_box(f'Shoulder_{side}_RedFlamePlate', (out * 0.29, -0.12, -0.08), (0.18, 0.25, 0.42), MAT['Paint_Red_Flame_B'], root, bevel=0.052, segs=2)
    add_box(f'Shoulder_{side}_RedLowerTrim', (out * 0.22, -0.12, -0.31), (0.28, 0.12, 0.14), MAT['Paint_Red_Clean'], root, bevel=0.04, segs=2)
    chrome = [((0.0, -0.19, -0.10), (0.70, 0.05, 0.06), None), ((out * 0.405, 0.0, 0.02), (0.045, 0.18, 0.74), None),
              ((0.0, -0.12, 0.37), (0.58, 0.06, 0.04), None), ((0.0, -0.18, -0.35), (0.55, 0.05, 0.05), None)]
    add_merged_boxes(f'Shoulder_{side}_ChromeGuardEdges', chrome, MAT['Chrome'], root, bevel=0.018, segs=2)
    add_merged_boxes(f'Shoulder_{side}_DarkVentSlats', [((0.0, -0.18, z), (0.44, 0.035, 0.022), None) for z in (0.04, 0.12, 0.20)], MAT['DarkSkeleton'], root, bevel=0.008)
    add_merged_boxes(f'Shoulder_{side}_CopperEmberTabs', [((out * 0.35, -0.16, 0.18), (0.08, 0.04, 0.12), None), ((out * 0.34, -0.14, -0.26), (0.09, 0.04, 0.07), None)], MAT['Copper'], root, bevel=0.018)
    # socket centred on robot shoulder pivot (relative to armour root) - intentional joint contact with ShoulderAxle
    sc = (-out * 0.19, 0.10, -0.20)
    add_cyl(f'Shoulder_{side}_SocketHousing', sc, 0.27, 0.30, MAT['DarkSkeleton'], root, axis='X', segments=28, bevel=0.03)
    add_torus(f'Shoulder_{side}_SocketChromeRing', (sc[0] + out * 0.13, sc[1], sc[2]), 0.242, 0.024, MAT['Chrome'], root, axis='X', segments=32, tube_segments=10)
    add_bolt_ring(f'Shoulder_{side}_SocketRingBolts', root, (sc[0] + out * 0.16, sc[1], sc[2]), 0.20, 8, 0.024, 0.04, 'X', MAT['Copper'], bevel=0.006)

def build_shoulder_axle(root, side, out):
    add_cyl(f'ShAxle_{side}_Drum', (0.0, 0.0, 0.0), 0.24, 0.30, MAT['CharredJoint'], root, axis='X', segments=30, bevel=0.028)
    add_merged_cylinders(f'ShAxle_{side}_ChromeFlanges', [((x, 0.0, 0.0), 0.255, 0.045, 'X') for x in (-0.13, 0.13)], MAT['Chrome'], root, bevel=0.015, segs=2)
    add_cyl(f'ShAxle_{side}_OuterHubCap', (out * 0.14, 0.0, 0.0), 0.110, 0.100, MAT['Chrome'], root, axis='X', segments=24, bevel=0.018)
    add_bolt_ring(f'ShAxle_{side}_CopperBolts', root, (out * 0.15, 0.0, 0.0), 0.19, 8, 0.022, 0.04, 'X', MAT['Copper'], bevel=0.006)
    add_torus(f'ShAxle_{side}_InnerCopperRing', (0.0, 0.0, 0.0), 0.16, 0.022, MAT['GoldBrass'], root, axis='X', segments=30, tube_segments=8)

def build_upper_arm(root, side, out):
    add_box(f'Upper_{side}_ArmorShell', (0.0, 0.0, -0.66), (0.34, 0.32, 1.08), MAT['Paint_Blue_Clean'], root, bevel=0.10, segs=3)
    add_box(f'Upper_{side}_OuterRedFlamePanel', (out * 0.17, 0.0, -0.53), (0.06, 0.24, 0.52), MAT['Paint_Red_Flame_A'] if 'Paint_Red_Flame_A' in MAT else MAT['Paint_Red_Flame_B'], root, bevel=0.04, segs=2)
    add_cyl(f'Upper_{side}_ActuatorRod', (0.0, 0.0, -0.63), 0.070, 1.18, MAT['MachinedSteel'], root, axis='Z', segments=20, bevel=0.012)
    add_torus(f'Upper_{side}_ChromeElbowBand', (0.0, 0.0, -0.98), 0.160, 0.022, MAT['Chrome'], root, axis='Z', segments=28, tube_segments=8)
    add_box(f'Upper_{side}_ShoulderCollar', (0.0, 0.0, -0.05), (0.30, 0.30, 0.10), MAT['Chrome'], root, bevel=0.045, segs=2)
    add_cyl(f'Upper_{side}_CopperHydraulicPipe', (-out * 0.15, 0.13, -0.70), 0.035, 0.90, MAT['Copper'], root, axis='Z', segments=16, bevel=0.006)
    add_bolt_ring(f'Upper_{side}_CollarBolts', root, (0.0, 0.0, -0.09), 0.13, 6, 0.020, 0.035, 'Z', MAT['Copper'], bevel=0.005)
    add_merged_boxes(f'Upper_{side}_VentSlots', [((out * 0.17, 0.0, z), (0.028, 0.16, 0.028), None) for z in (-0.42, -0.33, -0.24)], MAT['DarkSkeleton'], root, bevel=0.007)

def build_forearm(root, side, out):
    add_box(f'Forearm_{side}_CoreHousing', (0.0, 0.0, -0.62), (0.28, 0.28, 1.04), MAT['MachinedSteel'], root, bevel=0.06, segs=2)
    add_cyl(f'Forearm_{side}_ChromePistonRod', (0.0, 0.0, -0.62), 0.065, 0.90, MAT['Chrome'], root, axis='Z', segments=20, bevel=0.015)
    add_cyl(f'Forearm_{side}_CopperTendonOuter', (out * 0.10, 0.12, -0.58), 0.032, 0.80, MAT['Copper'], root, axis='Z', segments=14, bevel=0.006)
    add_cyl(f'Forearm_{side}_CopperTendonInner', (-out * 0.08, -0.10, -0.68), 0.028, 0.75, MAT['Copper'], root, axis='Z', segments=14, bevel=0.006)
    # articulated armour plates: empties are the animation joints
    init = R.internal_state(0.0)
    pkt_o = init[f'JNT_Plate_Outer_{side}']; pkt_i = init[f'JNT_Plate_Inner_{side}']
    jo = make_empty(f'JNT_Plate_Outer_{side}', 'JOINT_CONTROLS', parent=root)
    jo.location = pkt_o['loc']; jo.rotation_euler = pkt_o['rot']
    ji = make_empty(f'JNT_Plate_Inner_{side}', 'JOINT_CONTROLS', parent=root)
    ji.location = pkt_i['loc']; ji.rotation_euler = pkt_i['rot']
    add_box(f'Forearm_{side}_PlateOuterFlame', (0.0, 0.0, -0.30), (0.20, 0.24, 0.70), MAT['Paint_Blue_Flame_B' if out > 0 else 'Paint_Blue_Flame'], jo, bevel=0.075, segs=3)
    add_merged_boxes(f'Forearm_{side}_PlateOuterRidge', [((0.0, 0.115, -0.30), (0.12, 0.035, 0.60), None), ((out * 0.075, 0.0, -0.30), (0.035, 0.22, 0.58), None)], MAT['Chrome'], jo, bevel=0.012, segs=2)
    add_merged_cylinders(f'Forearm_{side}_PlateOuterBolts', [((out * 0.02, 0.128, z), 0.024, 0.035, 'Y') for z in (-0.50, -0.10)], MAT['Copper'], jo, bevel=0.005, sides=6)
    add_box(f'Forearm_{side}_PlateInnerRed', (0.0, 0.0, -0.24), (0.18, 0.16, 0.68), MAT['Paint_Red_Flame_B'], ji, bevel=0.065, segs=3)
    add_merged_boxes(f'Forearm_{side}_PlateInnerEdge', [((out * 0.065, 0.0, -0.24), (0.028, 0.15, 0.56), None), ((0.0, 0.076, -0.24), (0.11, 0.024, 0.52), None)], MAT['GoldBrass'], ji, bevel=0.012, segs=2)
    add_cyl(f'Forearm_{side}_ElbowCollar', (0.0, 0.0, -0.07), 0.13, 0.10, MAT['Chrome'], root, axis='Z', segments=24, bevel=0.022)
    add_torus(f'Forearm_{side}_WristRing', (0.0, 0.0, -1.14), 0.15, 0.032, MAT['Chrome'], root, axis='Z', segments=30, tube_segments=10)
    add_cyl(f'Forearm_{side}_WristCollar', (0.0, 0.0, -1.16), 0.13, 0.10, MAT['MachinedSteel'], root, axis='Z', segments=24, bevel=0.018)
    add_bolt_ring(f'Forearm_{side}_WristBolts', root, (0.0, 0.0, -1.11), 0.155, 8, 0.018, 0.035, 'Z', MAT['Copper'], bevel=0.005)

def build_hand(root, side, out):
    init = R.internal_state(0.0)
    sw = make_empty(f'JNT_Hand_Swivel_{side}', 'JOINT_CONTROLS', parent=root)
    sw.location = init[f'JNT_Hand_Swivel_{side}']['loc']; sw.rotation_euler = init[f'JNT_Hand_Swivel_{side}']['rot']
    add_box(f'Hand_{side}_PalmCore', (0.0, 0.04, -0.17), (0.34, 0.16, 0.23), MAT['BrushedAluminum'], sw, bevel=0.06, segs=3)
    add_box(f'Hand_{side}_PalmFlameBack', (0.0, -0.065, -0.16), (0.30, 0.055, 0.20), MAT['Paint_Blue_Flame_B'], sw, bevel=0.05, segs=2)
    add_cyl(f'Hand_{side}_WristCuff', (0.0, 0.0, -0.035), 0.155, 0.13, MAT['MachinedSteel'], sw, axis='Z', segments=26, bevel=0.025)
    add_bolt_ring(f'Hand_{side}_WristCuffBolts', sw, (0.0, 0.0, -0.02), 0.135, 8, 0.020, 0.035, 'Z', MAT['Chrome'], bevel=0.005)
    add_merged_boxes(f'Hand_{side}_KnuckleBar', [((0.0, 0.075, -0.335), (0.42, 0.055, 0.038), None)], MAT['Chrome'], sw, bevel=0.016, segs=2)
    add_box(f'Hand_{side}_PalmSensor', (0.0, 0.125, -0.17), (0.07, 0.016, 0.07), MAT['Copper'], sw, bevel=0.018, segs=2)
    add_merged_boxes(f'Hand_{side}_PalmGripLines', [((out * 0.13, 0.123, z), (0.035, 0.012, 0.11), None) for z in (-0.24, -0.10)], MAT['CharredJoint'], sw, bevel=0.006)
    # four fingers + thumb; proximal mesh follows joint A, distal mesh follows joint B
    xs = [-0.13, -0.04, 0.05, 0.14]
    for i, xi in enumerate(xs):
        base = (xi, 0.075, -0.32)
        a_key = f'JNT_Finger_{side}_{i}_A'; b_key = f'JNT_Finger_{side}_{i}_B'
        ja = make_empty(a_key, 'JOINT_CONTROLS', parent=sw); ja.location = base; ja.rotation_euler = init[a_key]['rot']
        add_box(f'Hand_{side}_Finger{i}_Proximal', (0.0, 0.0, -0.085), (0.050, 0.055, 0.16), MAT['BrushedAluminum'], ja, bevel=0.022, segs=2)
        add_sphere(f'Hand_{side}_Finger{i}_Knuckle', (0.0, 0.0, 0.0), 0.040, MAT['Chrome'], ja, u_segments=14, v_segments=10)
        jb = make_empty(b_key, 'JOINT_CONTROLS', parent=ja); jb.location = init[b_key]['loc']; jb.rotation_euler = init[b_key]['rot']
        add_box(f'Hand_{side}_Finger{i}_Distal', (0.0, 0.0, -0.065), (0.042, 0.050, 0.12), MAT['MachinedSteel'], jb, bevel=0.018, segs=2)
        add_box(f'Hand_{side}_Finger{i}_ChromeTip', (0.0, 0.0, -0.118), (0.036, 0.046, 0.028), MAT['Chrome'], jb, bevel=0.012, segs=2)
    # thumb (opposing, on the body-facing side)
    thumb_x = -out * 0.20
    base = (thumb_x, 0.10, -0.25)
    for suffix, seglen, mat in (('A', 0.16, 'BrushedAluminum'), ('B', 0.12, 'MachinedSteel')):
        key = f'JNT_Finger_{side}_thumb_{suffix}'
        j = make_empty(key, 'JOINT_CONTROLS', parent=sw)
        j.location = base if suffix == 'A' else (0.0, 0.0, -0.16)
        j.rotation_euler = init[key]['rot']
        add_box(f'Hand_{side}_Thumb{suffix}_Body', (0.0, 0.0, (-0.085 if suffix == 'A' else -0.065)), (0.055 if suffix == 'A' else 0.048, 0.060 if suffix == 'A' else 0.052, seglen), MAT[mat], j, bevel=0.022 if suffix == 'A' else 0.018, segs=2)
        if suffix == 'A':
            add_sphere(f'Hand_{side}_ThumbA_Knuckle', (0.0, 0.0, 0.0), 0.045, MAT['GoldBrass'], j, u_segments=14, v_segments=10)
        else:
            add_box(f'Hand_{side}_ThumbB_ChromeTip', (0.0, 0.0, -0.117), (0.040, 0.052, 0.028), MAT['Chrome'], j, bevel=0.012, segs=2)

# -----------------------------------------------------------------------------
# LEG / FOOT BUILDERS
# -----------------------------------------------------------------------------
def build_thigh(root, side, out):
    add_cyl(f'Thigh_{side}_CoreStrut', (0.0, 0.0, -0.82), 0.10, 1.45, MAT['DarkSkeleton'], root, axis='Z', segments=22, bevel=0.015)
    add_box(f'Thigh_{side}_MainArmor', (0.0, 0.0, -0.58), (0.68, 0.52, 1.05), MAT['Paint_Blue_Clean'], root, bevel=0.115, segs=3)
    add_box(f'Thigh_{side}_OuterRedFlamePlate', (out * 0.330, 0.0, -0.47), (0.12, 0.32, 0.62), MAT['Paint_Red_Flame_B'], root, bevel=0.06, segs=2)
    add_box(f'Thigh_{side}_LowerArmorCollar', (0.0, 0.0, -1.15), (0.43, 0.36, 0.32), MAT['MachinedSteel'], root, bevel=0.065, segs=2)
    add_cyl(f'Thigh_{side}_CopperPiston', (-out * 0.21, 0.12, -0.78), 0.040, 0.82, MAT['Copper'], root, axis='Z', segments=16, bevel=0.008)
    add_cyl(f'Thigh_{side}_ChromeRearRod', (out * 0.23, 0.10, -0.78), 0.038, 0.86, MAT['Chrome'], root, axis='Z', segments=16, bevel=0.008)
    add_torus(f'Thigh_{side}_ChromeCalfBand', (0.0, 0.0, -0.98), 0.235, 0.026, MAT['Chrome'], root, axis='Z', segments=30, tube_segments=10)
    add_merged_boxes(f'Thigh_{side}_FrontFlange', [((0.0, 0.27, -0.92), (0.35, 0.035, 0.22), None)], MAT['GoldBrass'], root, bevel=0.02, segs=2)
    add_bolt_ring(f'Thigh_{side}_CalfBolts', root, (0.0, 0.0, -1.16), 0.195, 8, 0.022, 0.04, 'Z', MAT['Copper'], bevel=0.005)

def build_knee(root, side, out):
    add_cyl(f'Knee_{side}_Hub', (0.0, 0.0, 0.0), 0.26, 0.28, MAT['MachinedSteel'], root, axis='X', segments=28, bevel=0.03)
    add_merged_cylinders(f'Knee_{side}_ChromeFlanges', [((x, 0.0, 0.0), 0.285, 0.045, 'X') for x in (-0.14, 0.14)], MAT['Chrome'], root, bevel=0.015, segs=2)
    add_torus(f'Knee_{side}_CopperGearRing', (out * 0.16, 0.0, 0.0), 0.19, 0.032, MAT['Copper'], root, axis='X', segments=32, tube_segments=10)
    add_bolt_ring(f'Knee_{side}_CoverBolts', root, (out * 0.18, 0.0, 0.0), 0.20, 8, 0.022, 0.035, 'X', MAT['Chrome'], bevel=0.005)
    add_box(f'Knee_{side}_FrontJointFin', (0.0, 0.25, 0.0), (0.12, 0.10, 0.17), MAT['GoldBrass'], root, bevel=0.025, segs=2)

def build_shin(root, side, out):
    add_cyl(f'Shin_{side}_CoreStrut', (0.0, 0.0, -0.68), 0.085, 1.26, MAT['MachinedSteel'], root, axis='Z', segments=20, bevel=0.012)
    add_box(f'Shin_{side}_MainArmor', (0.0, 0.0, -0.66), (0.54, 0.42, 1.06), MAT['Paint_Blue_Clean'], root, bevel=0.10, segs=3)
    add_box(f'Shin_{side}_OuterRedFlamePanel', (out * 0.27, 0.0, -0.53), (0.06, 0.24, 0.58), MAT['Paint_Red_Flame_A'] if 'Paint_Red_Flame_A' in MAT else MAT['Paint_Red_Flame_B'], root, bevel=0.04, segs=2)
    add_box(f'Shin_{side}_FrontChromeRidge', (0.0, 0.22, -0.62), (0.30, 0.06, 0.80), MAT['Chrome'], root, bevel=0.03, segs=2)
    add_cyl(f'Shin_{side}_CopperHydraulicPipe', (-out * 0.16, 0.14, -0.62), 0.032, 0.85, MAT['Copper'], root, axis='Z', segments=14, bevel=0.006)
    add_torus(f'Shin_{side}_ChromeAnkleBand', (0.0, 0.0, -1.16), 0.205, 0.022, MAT['Chrome'], root, axis='Z', segments=28, tube_segments=8)
    add_cyl(f'Shin_{side}_AnkleCuff', (0.0, 0.0, -1.32), 0.14, 0.10, MAT['DarkSkeleton'], root, axis='Z', segments=22, bevel=0.015)
    add_bolt_ring(f'Shin_{side}_ForeBolts', root, (0.0, 0.0, -1.03), 0.25, 8, 0.022, 0.04, 'Z', MAT['Copper'], bevel=0.005)
    add_merged_boxes(f'Shin_{side}_FrontVentSlats', [((0.0, 0.250, z), (0.16, 0.030, 0.022), None) for z in (-0.37, -0.30, -0.23)], MAT['DarkSkeleton'], root, bevel=0.005)

def build_greave(root, side, out):
    add_box(f'Greave_{side}_MainArmorPlate', (0.0, 0.0, -0.01), (0.82, 0.14, 1.16), MAT['Paint_Blue_Flame_B' if out > 0 else 'Paint_Blue_Flame'], root, bevel=0.09, segs=3)
    add_box(f'Greave_{side}_UpperLipPlate', (0.0, 0.0, 0.57), (0.62, 0.17, 0.11), MAT['Paint_Blue_Crown'], root, bevel=0.045, segs=2)
    add_box(f'Greave_{side}_RedFlamePanel', (out * 0.23, 0.0, -0.27), (0.18, 0.16, 0.55), MAT['Paint_Red_Flame_B'], root, bevel=0.05, segs=2)
    chrome = [((x, 0.0, -0.09), (0.045, 0.18, 0.94), None) for x in (-0.39, 0.39)]
    chrome += [((0.0, 0.0, 0.57), (0.72, 0.18, 0.05), None), ((0.0, 0.0, -0.56), (0.72, 0.18, 0.04), None)]
    add_merged_boxes(f'Greave_{side}_ChromeFrameRails', chrome, MAT['Chrome'], root, bevel=0.016, segs=2)
    add_merged_boxes(f'Greave_{side}_DarkVentSlats', [((0.0, 0.070, z), (0.38, 0.036, 0.030), None) for z in (-0.30, -0.20, -0.10)], MAT['DarkSkeleton'], root, bevel=0.008)
    add_merged_cylinders(f'Greave_{side}_CopperBolts', [((x, 0.080, z), 0.026, 0.04, 'Y') for x in (-0.34, 0.34) for z in (-0.46, 0.46)], MAT['Copper'], root, bevel=0.005, sides=6)
    add_merged_boxes(f'Greave_{side}_EmberSealStrip', [((0.0, 0.075, -0.36), (0.26, 0.016, 0.026), None)], MAT['Paint_Red_Clean'], root, bevel=0.008)
    add_box(f'Greave_{side}_BackMountWeb', (0.0, -0.060, 0.0), (0.54, 0.045, 0.60), MAT['DarkSkeleton'], root, bevel=0.02, segs=2)

def build_foot(root, side, out):
    add_box(f'Foot_{side}_SoleChassis', (0.0, 0.15, -0.14), (0.68, 1.16, 0.16), MAT['DarkSkeleton'], root, bevel=0.045, segs=2)
    add_box(f'Foot_{side}_RubberTreadPad', (0.0, 0.50, -0.17), (0.36, 0.38, 0.07), MAT['Rubber'], root, bevel=0.035, segs=2)
    add_box(f'Foot_{side}_InstepArmor', (0.0, 0.14, 0.00), (0.62, 0.82, 0.20), MAT['Paint_Blue_Clean'], root, bevel=0.085, segs=3)
    add_box(f'Foot_{side}_ToeCapArmor', (0.0, 0.62, 0.00), (0.55, 0.24, 0.17), MAT['Paint_Red_Clean'], root, bevel=0.07, segs=3)
    add_box(f'Foot_{side}_HeelArmor', (0.0, -0.27, -0.04), (0.52, 0.28, 0.20), MAT['Paint_Blue_Crown'], root, bevel=0.06, segs=2)
    add_box(f'Foot_{side}_ToeCrestTrim', (0.0, 0.68, 0.10), (0.46, 0.12, 0.06), MAT['Chrome'], root, bevel=0.03, segs=2)
    add_merged_boxes(f'Foot_{side}_SideArmorRail', [((out * 0.32, 0.0, -0.01), (0.06, 0.86, 0.22), None)], MAT['Chrome'], root, bevel=0.025, segs=2)
    add_merged_boxes(f'Foot_{side}_HeelBridgeBlock', [((out * 0.27, -0.10, -0.02), (0.12, 0.20, 0.10), None)], MAT['MachinedSteel'], root, bevel=0.028, segs=2)
    add_bolt_ring(f'Foot_{side}_InstepBolts', root, (0.0, 0.18, 0.09), 0.23, 8, 0.020, 0.03, 'Z', MAT['Copper'], bevel=0.005)
    add_merged_boxes(f'Foot_{side}_SoleGrooves', [((0.0, y, -0.222), (0.44, 0.018, 0.008), None) for y in (-0.25, 0.0, 0.25, 0.50)], MAT['CharredJoint'], root, bevel=0.003)

def build_markers(root):
    add_merged_boxes('Markers_BaseMountBar', [((x, 0.0, -0.07), (0.30, 0.12, 0.04), None) for x in (-0.92, 0.92)], MAT['DarkSkeleton'], root, bevel=0.018, segs=2)
    for out, side in [(-1, 'L'), (1, 'R')]:
        add_box(f'Markers_{side}_DarkHousing', (out * 0.92, 0.0, -0.03), (0.26, 0.16, 0.10), MAT['CharredJoint'], root, bevel=0.03, segs=2)
        add_sphere(f'Markers_{side}_AmberLens', (out * 0.92, 0.065, 0.005), 0.070, MAT['AmberMarker'], root, scale=(1.0, 1.0, 0.85), u_segments=20, v_segments=12)
        add_torus(f'Markers_{side}_ChromeBezel', (out * 0.92, 0.045, 0.005), 0.080, 0.014, MAT['Chrome'], root, axis='Y', segments=20, tube_segments=8)

# -----------------------------------------------------------------------------
# MAP OF ID -> BUILDER
# -----------------------------------------------------------------------------
def build_all():
    # 1) joint hierarchy empties (static logical joint parent graph, at origin)
    joints = {}
    for jname, parent_name in JOINT_PARENTS.items():
        joints[jname] = make_empty(jname, 'JOINT_CONTROLS', parent=joints[parent_name] if parent_name else None, display='ARROWS', size=0.3)
    joints['JNT_RigRoot'].empty_display_size = 0.6
    # 2) 49 rigid assembly roots
    roots = {}
    for num, jname, system, basis, anchor, phase in ASSEMBLY_META:
        aid = R.IDS[num]
        r = make_empty(aid, 'HERO_OPTIMUS', parent=joints[jname], display='PLAIN_AXES', size=0.35)
        r['assembly_id'] = f'ASM-{num:02d}'
        r['assembly_name'] = aid
        r['system'] = system
        r['parent_joint'] = jname
        r['reference_basis'] = basis
        r['reference_anchor'] = anchor
        r['phase_window'] = phase
        r['state_evaluator'] = 'scripts/ember_rig.py::stateAt(t)'
        r['geometry_set'] = 'EMBER dual-use 49-assembly set; no swap/hide/scale'
        r['rigid_scale_lock'] = 1.0
        r['inferred_or_designed_note'] = 'joint axes/internal links/clearance paths/dimensions inferred; reveal choreography and lighting designed'
        roots[aid] = r
    # 3) geometry builders in ID order
    build_cab(roots['ASM_01_CabShell_Red'])
    build_sleeper(roots['ASM_02_Sleeper_Blue'])
    build_hood(roots['ASM_03_EngineHood'])
    build_grille(roots['ASM_04_ChromeGrille'])
    build_bumper(roots['ASM_05_FrontBumper'])
    build_window(roots['ASM_06_Windshield_L_ChestWindow'], 'L', -1)
    build_window(roots['ASM_07_Windshield_R_ChestWindow'], 'R', 1)
    build_chassis(roots['ASM_08_ChassisFrame'])
    build_rear_armor(roots['ASM_09_RearChassisArmor'])
    build_front_axle(roots['ASM_10_FrontAxle'])
    build_wheel(roots['ASM_11_FrontWheel_L'], 'FW_L', -1, 0.12)
    build_wheel(roots['ASM_12_FrontWheel_R'], 'FW_R', 1, 0.12)
    build_wheel(roots['ASM_13_RearWheel_L1'], 'RW_L1', -1, 0.45)
    build_wheel(roots['ASM_14_RearWheel_L2'], 'RW_L2', -1, 0.06)
    build_wheel(roots['ASM_15_RearWheel_R1'], 'RW_R1', 1, 0.45)
    build_wheel(roots['ASM_16_RearWheel_R2'], 'RW_R2', 1, 0.06)
    build_fuel_tank(roots['ASM_17_FuelTank_L'], 'L', -1)
    build_fuel_tank(roots['ASM_18_FuelTank_R'], 'R', 1)
    build_headlight_bank(roots['ASM_19_HeadlightBank'])
    build_chest_core(roots['ASM_20_ChestCore'])
    build_spine(roots['ASM_21_SpineCore'])
    build_abdomen(roots['ASM_22_AbdomenArmor'])
    build_pelvis(roots['ASM_23_Pelvis_Hip'])
    build_crown(roots['ASM_24_CrownHelmet_Blue'])
    build_faceplate(roots['ASM_25_SilverFaceplate'])
    build_eyes(roots['ASM_26_Eyes_BluePair'])
    build_stack(roots['ASM_27_ExhaustStack_L'], 'L', -1)
    build_stack(roots['ASM_28_ExhaustStack_R'], 'R', 1)
    build_shoulder(roots['ASM_29_ShoulderArmor_L'], 'L', -1)
    build_shoulder_axle(roots['ASM_30_ShoulderAxle_L'], 'L', -1)
    build_upper_arm(roots['ASM_31_UpperArm_L'], 'L', -1)
    build_forearm(roots['ASM_32_Forearm_L'], 'L', -1)
    build_hand(roots['ASM_33_Hand_L'], 'L', -1)
    build_shoulder(roots['ASM_34_ShoulderArmor_R'], 'R', 1)
    build_shoulder_axle(roots['ASM_35_ShoulderAxle_R'], 'R', 1)
    build_upper_arm(roots['ASM_36_UpperArm_R'], 'R', 1)
    build_forearm(roots['ASM_37_Forearm_R'], 'R', 1)
    build_hand(roots['ASM_38_Hand_R'], 'R', 1)
    build_thigh(roots['ASM_39_Thigh_L'], 'L', -1)
    build_thigh(roots['ASM_40_Thigh_R'], 'R', 1)
    build_knee(roots['ASM_41_Knee_L'], 'L', -1)
    build_knee(roots['ASM_42_Knee_R'], 'R', 1)
    build_shin(roots['ASM_43_Shin_L'], 'L', -1)
    build_shin(roots['ASM_44_Shin_R'], 'R', 1)
    build_greave(roots['ASM_45_GreaveArmor_L'], 'L', -1)
    build_greave(roots['ASM_46_GreaveArmor_R'], 'R', 1)
    build_foot(roots['ASM_47_Foot_L'], 'L', -1)
    build_foot(roots['ASM_48_Foot_R'], 'R', 1)
    build_markers(roots['ASM_49_MarkerLamps_Amber'])
    return roots, joints

def build_pelvis(root):
    add_box('Pelvis_DarkCoreHousing', (0.0, 0.0, 0.0), (1.20, 0.52, 0.50), MAT['DarkSkeleton'], root, bevel=0.07, segs=3)
    add_box('Pelvis_BlueFrontSkirt', (0.0, 0.28, -0.02), (1.24, 0.10, 0.28), MAT['Paint_Blue_Flame_B'], root, bevel=0.045, segs=2)
    add_box('Pelvis_RedRearSpinePlate', (0.0, -0.24, 0.0), (0.82, 0.09, 0.36), MAT['Paint_Red_Clean'], root, bevel=0.035, segs=2)
    for out, side in [(-1, 'L'), (1, 'R')]:
        add_cyl(f'Pelvis_{side}_HipSocketHub', (out * 0.62, 0.0, -0.07), 0.24, 0.30, MAT['BrushedAluminum'], root, axis='X', segments=28, bevel=0.025)
        add_torus(f'Pelvis_{side}_HipSocketRing', (out * 0.75, 0.0, -0.07), 0.215, 0.024, MAT['Chrome'], root, axis='X', segments=30, tube_segments=8)
        add_bolt_ring(f'Pelvis_{side}_SocketBolts', root, (out * 0.76, 0.0, -0.07), 0.18, 8, 0.022, 0.035, 'X', MAT['Copper'], bevel=0.005)
        add_box(f'Pelvis_{side}_SocketClamp', (out * 0.48, 0.35, -0.05), (0.22, 0.12, 0.24), MAT['GoldBrass'], root, bevel=0.035, segs=2)
    add_merged_cylinders('Pelvis_CopperActuatorPistons', [((x, 0.12, 0.06), 0.085, 0.18, 'X') for x in (-0.35, 0.35)], MAT['Copper'], root, bevel=0.020, segs=2)
    add_merged_cylinders('Pelvis_GoldValveCaps', [((0.0, 0.0, z), 0.08, 0.07, 'X') for z in (-0.10, 0.10)], MAT['GoldBrass'], root, bevel=0.015, segs=2)
    add_merged_boxes('Pelvis_VentRibs', [((x, 0.15, z), (0.05, 0.08, 0.24), None) for x in (-0.46, -0.34, 0.34, 0.46) for z in (-0.12,)], MAT['CharredJoint'], root, bevel=0.018)
    add_bolt_ring('Pelvis_CoreBolts', root, (0.0, 0.0, -0.02), 0.38, 8, 0.025, 0.04, 'Y', MAT['Chrome'], bevel=0.005)
    add_merged_boxes('Pelvis_CopperEmberStrip', [((0.0, 0.058, -0.18), (0.32, 0.022, 0.045), None)], MAT['Copper'], root, bevel=0.012)

if __name__ == '__main__':
    print('ember_hero.py defines', len(ASSEMBLY_META), 'assembly metadata entries')