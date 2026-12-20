#!/usr/bin/env python3
"""HAWTHORN TERMINAL / 07 environment, practical fixtures, lights and camera rig skeleton for EMBER SIGNAL."""
import math
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
import ember_geom as G
from ember_geom import MAT, COLL, PI, PI2, TAU, AXIS_ROT, add_obj, add_box, add_cyl, add_sphere, add_torus, add_merged_boxes, add_plane, make_empty, make_light

ENV = 'ENV_TERMINAL'; FX = 'FX_ATMOSPHERE'; LGT = 'LIGHTS_RIG'; CAM = 'CAMERA_RIG'

def add_uv_plane(name, w, h, mat, center, coll=ENV, rot=(-PI2, 0.0, 0.0)):
    me = bpy.data.meshes.new('MESH_' + name)
    me.from_pydata([(-w/2, -h/2, 0.0), (w/2, -h/2, 0.0), (w/2, h/2, 0.0), (-w/2, h/2, 0.0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', [1.0, 1.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0])
    me.materials.append(mat); me.update()
    o = bpy.data.objects.new(name, me); COLL[coll].objects.link(o)
    o.location = center; o.rotation_euler = rot
    return o

def add_puddle(name, cx, cy, rx, ry, seed=7):
    import random
    rng = random.Random(seed); bm = bmesh.new(); n = 30
    pts = []
    for k in range(n):
        th = TAU * k / n
        r = 1.0 + rng.uniform(-0.12, 0.10)
        pts.append(bm.verts.new((cx + rx * r * math.cos(th), cy + ry * r * math.sin(th), 0.0065)))
    bm.faces.new(pts); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    return add_obj(name, bm, MAT['PuddleGloss'], None, ENV, True)

def add_cone(tag, cx, cy):
    add_box(f'Cone_{tag}_WeightedBase', (cx, cy, 0.025), (0.42, 0.42, 0.05), MAT['Rubber'], None, ENV, bevel=0.025, segs=2)
    add_cyl(f'Cone_{tag}_OrangeBody', (cx, cy, 0.33), 0.045, 0.58, MAT['ConeOrange'], None, ENV, axis='Z', segments=28, bevel=0.010, radius2=0.215)
    add_cyl(f'Cone_{tag}_WhiteBandLow', (cx, cy, 0.235), 0.145, 0.060, MAT['ConeWhiteBand'], None, ENV, axis='Z', segments=28, bevel=0.008, radius2=0.180)
    add_cyl(f'Cone_{tag}_WhiteBandHigh', (cx, cy, 0.445), 0.078, 0.055, MAT['ConeWhiteBand'], None, ENV, axis='Z', segments=28, bevel=0.008, radius2=0.118)
    add_cyl(f'Cone_{tag}_TopCap', (cx, cy, 0.632), 0.040, 0.030, MAT['DarkSkeleton'], None, ENV, axis='Z', segments=18, bevel=0.008)

def add_container(tag, cx, cy, cz, mat, stencil, stencil_mat, size=(4.8, 2.4, 2.6)):
    L, W, H = size
    add_box(f'Container_{tag}_MainBody', (cx, cy, cz), (L, W, H), MAT[mat], None, ENV, bevel=0.055, segs=2)
    # front corrugated sheet (toward camera +Y) with vertical corrugation ribs
    nribs = int(max(12, round(L / 0.24)))
    ribs = []
    xs = [cx - L/2 + 0.14 + i * ((L - 0.28) / max(1, nribs - 1)) for i in range(nribs)]
    for x in xs:
        ribs.append(((x, cy + W/2 + 0.028, cz), (0.10, 0.060, H - 0.22), None))
    add_merged_boxes(f'Container_{tag}_FrontCorrugation', ribs, MAT[mat], None, ENV, bevel=0.022, segs=2)
    rails = [((cx, cy + W/2 + 0.02, cz + H/2 - 0.12), (L + 0.14, 0.12, 0.14), None), ((cx, cy + W/2 + 0.02, cz - H/2 + 0.12), (L + 0.14, 0.12, 0.14), None)]
    add_merged_boxes(f'Container_{tag}_SteelRails', rails, MAT['MachinedSteel'], None, ENV, bevel=0.025, segs=2)
    corners = [((cx + sx * (L/2 - 0.02), cy + W/2 + 0.02, cz + sz * (H/2 - 0.02)), (0.26, 0.20, 0.24), None) for sx in (-1, 1) for sz in (-1, 1)]
    add_merged_boxes(f'Container_{tag}_CornerCastings', corners, MAT['DarkSkeleton'], None, ENV, bevel=0.03)
    # vertical door lock rods at both container ends
    rods = []
    for sx in (-1, 1):
        for dy in (-0.15, 0.15):
            rods.append(((cx + sx * (L/2 + 0.05), cy + W/2 - 0.18, cz + dy), 0.032, H * 0.8, 'Z'))
    G_merge = []
    bm = bmesh.new()
    for (p, r, d, ax) in rods:
        M = Matrix.Translation(Vector(p)) @ Euler(AXIS_ROT[ax], 'XYZ').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=r, radius2=r, depth=d, matrix=M)
    G.bevel_all(bm, 0.006, 1)
    add_obj(f'Container_{tag}_DoorLockRods', bm, MAT['Chrome'], None, ENV, True)
    # stencil / routing plate on front
    p = add_uv_plane(f'Container_{tag}_Stencil_{stencil}', 2.6, 1.3, MAT[stencil_mat], (cx - L*0.18, cy + W/2 + 0.090, cz + 0.02), ENV)
    return p

def build_floor_and_details():
    # wet concrete slab: top plane at z=0.0, entire station floor
    add_box('Stage_WetConcreteFloor', (0.0, 5.0, -0.06), (34.0, 42.0, 0.12), MAT['WetConcrete'], None, ENV, bevel=0.02, segs=1, smooth=False)
    # irregular reflective puddles placed outside stance/travelling footprint, at z=0.0065
    puddles = [('WetPatch_FrontRight', 2.9, 5.6, 2.25, 1.05, 11), ('WetPatch_FrontLeft', -3.7, 2.2, 1.9, 0.82, 13),
               ('WetPatch_MidRight', 4.9, -1.7, 1.55, 0.75, 17), ('WetPatch_LeftMid', -5.2, -3.5, 2.55, 1.15, 19),
               ('WetPatch_CrossBay', 0.6, 8.8, 1.75, 0.85, 21), ('WetPatch_GateStay', 7.3, 1.5, 1.15, 0.62, 23),
               ('WetPatch_BackLeft', -2.3, 7.15, 1.20, 0.56, 29), ('WetPatch_Corner', 5.9, 6.6, 0.85, 0.45, 31)]
    for name, cx, cy, rx, ry, sd in puddles: add_puddle(name, cx, cy, rx, ry, sd)
    # faint amber bay lane markings, thin paint layers flush to slab top (outside hero stance footprint)
    add_merged_boxes('Floor_BayLanePaint', [
        ((-4.55, 2.8, 0.004), (0.10, 8.2, 0.008), None), ((2.85, 2.8, 0.004), (0.10, 8.2, 0.008), None),
        ((-0.70, 6.45, 0.004), (7.65, 0.11, 0.008), None), ((-4.50, 6.96, 0.004), (0.24, 0.42, 0.008), None),
        ((2.80, 6.96, 0.004), (0.24, 0.42, 0.008), None),
    ], MAT['FloorHazard'], None, ENV, bevel=0.0, smooth=False)
    # drain grate strip near right foreground
    add_merged_boxes('Floor_DrainGrate', [((4.4 + 0.045*i, 3.1, 0.006), (0.035, 0.55, 0.012), None) for i in range(-6, 7)], MAT['MachinedSteel'], None, ENV, bevel=0.003, smooth=False)
    # warning cones: three practical sets around bay edges / foreground
    add_cone('A_RightOpen', 5.95, 7.35)
    add_cone('B_LeftFore', -4.10, 3.15)
    add_cone('C_GateRight', 6.92, 2.05)
    add_cone('D_LeftBack', -5.85, -2.25)

def build_warehouse_shell():
    # BACK WALL with deliberate loading-bay opening: x 2.7..8.1, z 0..6.45, wall plane y=-10.5
    add_box('Wall_Back_LeftSegment', (-5.65, -10.80, 5.50), (16.70, 0.60, 11.0), MAT['WarehouseWall'], None, ENV, bevel=0.04, segs=2)
    add_box('Wall_Back_RightSegment', (11.05, -10.80, 5.50), (5.90, 0.60, 11.0), MAT['WarehouseWall'], None, ENV, bevel=0.04, segs=2)
    add_box('Wall_Back_AboveGate', (5.40, -10.80, 8.725), (5.40, 0.60, 4.55), MAT['WarehouseWall'], None, ENV, bevel=0.04, segs=2)
    ribs = []
    for x in [round(-13.4 + 0.78*i, 2) for i in range(18)] + [round(8.55 + 0.68*i, 2) for i in range(7)]:
        ribs.append(((x, -10.47, 5.35), (0.11, 0.10, 10.3), None))
    ribs += [((x, -10.49, 7.65), (0.13, 0.13, 0.16), None) for x in (-12.8, -10.4, -8.0, -5.6, -3.2, -0.8, 0.8, 1.8, 9.2, 10.4, 11.6, 12.8)]
    add_merged_boxes('Wall_Back_Corrugation', ribs, MAT['WarehouseSteel'], None, ENV, bevel=0.022, segs=2)
    # high gantry strip across back wall
    add_box('Wall_Back_GantryStripe', (0.0, -10.46, 10.30), (27.0, 0.12, 0.22), MAT['MachinedSteel'], None, ENV, bevel=0.025)
    # side walls (inward-facing ribbed concrete) and ceiling deck
    add_box('Wall_Side_Left', (-14.2, 1.5, 5.5), (0.55, 28.0, 11.0), MAT['WarehouseWall'], None, ENV, bevel=0.04, segs=2)
    add_box('Wall_Side_Right', (14.2, 1.5, 5.5), (0.55, 28.0, 11.0), MAT['WarehouseWall'], None, ENV, bevel=0.04, segs=2)
    add_merged_boxes('Wall_Side_LeftRibs', [((-13.91, round(-9.5 + 1.5*i, 2), 5.4), (0.10, 0.14, 10.5), None) for i in range(16)], MAT['WarehouseSteel'], None, ENV, bevel=0.02)
    add_merged_boxes('Wall_Side_RightRibs', [((13.91, round(-9.5 + 1.5*i, 2), 5.4), (0.10, 0.14, 10.5), None) for i in range(16)], MAT['WarehouseSteel'], None, ENV, bevel=0.02)
    add_box('Station_RoofDeck', (0.0, 1.0, 10.55), (31.5, 30.0, 0.55), MAT['WarehouseSteel'], None, ENV, bevel=0.04, segs=2)
    # rolling shutter doorway (half-open): jamb frames, overhead drum, slats hanging over upper half, lower opening visible
    add_merged_boxes('Gate_SteelJambs', [((2.66, -10.38, 3.25), (0.28, 0.46, 6.55), None), ((8.14, -10.38, 3.25), (0.28, 0.46, 6.55), None),
                                        ((5.40, -10.36, 6.58), (5.90, 0.46, 0.46), None)], MAT['WarehouseSteel'], None, ENV, bevel=0.035, segs=2)
    slats = [((5.40, -10.44, 3.66 + 0.18*i), (5.12, 0.11, 0.22), None) for i in range(16)]
    add_merged_boxes('Gate_HalfOpenShutterSlats', slats, MAT['WarehouseSteel'], None, ENV, bevel=0.022, segs=2)
    add_box('Gate_ShutterBottomRail', (5.40, -10.31, 3.43), (5.38, 0.26, 0.14), MAT['MachinedSteel'], None, ENV, bevel=0.03, segs=2)
    add_cyl('Gate_UpperRollerDrum', (5.40, -10.26, 6.22), 0.22, 5.00, MAT['DarkSkeleton'], None, ENV, axis='X', segments=24, bevel=0.03)
    add_merged_cylinders_helper('Gate_GuideRails', [((2.86, -10.37, 3.5), 0.045, 6.1, 'Z'), ((7.95, -10.37, 3.5), 0.045, 6.1, 'Z')], MAT['Chrome'], 'ENV_TERMINAL')
    # dock interior seen through the half-open doorway
    add_box('Gate_Interior_BackWall', (5.40, -12.95, 2.15), (5.10, 0.50, 4.20), MAT['WarehouseWall'], None, ENV, bevel=0.03, segs=2)
    add_merged_boxes('Gate_Interior_TunnelWalls', [((2.70, -11.65, 2.1), (0.28, 2.5, 4.2), None), ((8.10, -11.65, 2.1), (0.28, 2.5, 4.2), None), ((5.40, -11.55, 4.22), (5.7, 2.4, 0.22), None)], MAT['WarehouseSteel'], None, ENV, bevel=0.03)
    add_cyl('Gate_Interior_CyanTube', (5.35, -12.28, 3.12), 0.045, 3.25, MAT['GateGlow'], None, ENV, axis='X', segments=18)
    add_box('Gate_Interior_CyanTubeHousing', (5.35, -12.26, 3.24), (3.60, 0.18, 0.14), MAT['DarkSkeleton'], None, ENV, bevel=0.02)
    add_sphere('Gate_Interior_AmberBeacon', (6.55, -11.92, 2.04), 0.14, MAT['AmberMarker'], None, ENV, u_segments=18, v_segments=12)
    add_cyl('Gate_Interior_AmberPost', (6.55, -11.92, 1.0), 0.045, 1.9, MAT['DarkSkeleton'], None, ENV, axis='Z', segments=12)

def add_merged_cylinders_helper(name, specs, mat, coll, parent=None, bevel=0.008, segs=2):
    bm = bmesh.new()
    for center, radius, depth, axis in specs:
        M = Matrix.Translation(Vector(center)) @ Euler(AXIS_ROT[axis], 'XYZ').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=radius, radius2=radius, depth=depth, matrix=M)
    G.bevel_all(bm, bevel, segs) if bevel > 0 else bm.normal_update()
    return add_obj(name, bm, mat, parent, coll, True)

def build_windows_and_signage():
    # gridded cold-lit window bank on back wall left
    frame_y = -10.35
    add_merged_boxes('WindowBank_OuterFrame', [
        (( -6.0, frame_y, 7.52), (5.92, 0.24, 0.24), None), ((-6.0, frame_y, 4.72), (5.92, 0.24, 0.24), None),
        ((-8.86, frame_y, 6.12), (0.24, 0.24, 2.92), None), ((-3.14, frame_y, 6.12), (0.24, 0.24, 2.92), None),
    ], MAT['WarehouseSteel'], None, ENV, bevel=0.03, segs=2)
    add_merged_boxes('WindowBank_ChromeTrim', [
        ((-6.0, frame_y + 0.14, 7.44), (5.64, 0.04, 0.10), None), ((-6.0, frame_y + 0.14, 4.80), (5.64, 0.04, 0.10), None),
        ((-8.78, frame_y + 0.14, 6.12), (0.04, 0.04, 2.68), None), ((-3.22, frame_y + 0.14, 6.12), (0.04, 0.04, 2.68), None),
    ], MAT['Chrome'], None, ENV, bevel=0.012, segs=2)
    panes = []
    for row, zc in enumerate((5.38, 6.82)):
        for col in range(4):
            xc = -7.95 + col * 1.30
            xc = -7.95 + col * 1.30
            panes.append(((xc, -10.41, zc), (1.18, 0.05, 1.24), None))
    add_merged_boxes('WindowBank_ColdGlowPanes', panes, MAT['WindowGlow'], None, ENV, bevel=0.012, segs=2)
    mull = []
    for x in (-7.30, -6.00, -4.70): mull.append(((x, frame_y - 0.02, 6.12), (0.12, 0.16, 2.45), None))
    for z in (6.10,): mull.append(((-6.0, frame_y - 0.02, z), (4.60, 0.16, 0.12), None))
    add_merged_boxes('WindowBank_DarkMullions', mull, MAT['MachinedSteel'], None, ENV, bevel=0.015, segs=2)
    # parallel slats/sill beneath window bank
    add_merged_boxes('WindowBank_SillLouvers', [((x, frame_y - 0.02, 4.55), (0.95, 0.10, 0.08), None) for x in (-8.2, -7.1, -6.0, -4.9, -3.8)], MAT['DarkSkeleton'], None, ENV, bevel=0.015)
    # main terminal sign above the gate, UV-mapped emissive vinyl
    add_uv_plane('Sign_HAWTHORN_TERMINAL_07', 4.80, 1.20, MAT['SignTerminal'], (5.45, -10.28, 7.62), ENV)
    # a small amber way-finding strip beside the left window bank
    add_merged_boxes('Sign_Bay_AmberTickMarks', [((-2.4, -10.35, 6.03), (0.80, 0.05, 0.12), None), ((-2.4, -10.35, 6.34), (0.45, 0.05, 0.07), None)], MAT['Copper'], None, ENV, bevel=0.015)

def build_container_stack():
    add_container('L_NAVY_LOWER', -9.10, -8.55, 1.30, 'ContainerNavy', 'HWT', 'StencilHWT', size=(4.80, 2.40, 2.60))
    add_container('L_RUST_UPPER', -8.75, -8.55, 3.96, 'ContainerRust', 'EMBER', 'StencilEmber', size=(4.22, 2.30, 2.46))
    add_container('R_TEAL', 10.80, -8.20, 1.30, 'ContainerTeal', 'HWT', 'StencilHWT', size=(4.40, 2.30, 2.60))
    # pallet/cargo stack beside right container (dark silhouettes, no distraction)
    add_merged_boxes('Container_R_BasePallet', [((9.0, -6.3, 0.11), (1.3, 1.1, 0.20), None)], MAT['DarkSkeleton'], None, ENV, bevel=0.03)
    add_merged_boxes('Container_L_BasePallet', [((-6.6, -6.5, 0.10), (1.2, 1.0, 0.18), None)], MAT['DarkSkeleton'], None, ENV, bevel=0.03)

def build_trusses_and_fixtures():
    # steel columns with base plates and gussets
    cols = [('L_Back', -9.55, -7.9), ('L_Mid', -9.55, -2.5), ('R_Back', 9.55, -7.6), ('R_Mid', 9.55, -0.6)]
    for tag, cx, cy in cols:
        boxes = [((cx, cy, 5.05), (0.44, 0.58, 10.1), None), ((cx, cy, 0.06), (0.80, 0.90, 0.12), None),
                 ((cx, cy, 0.44), (0.72, 0.82, 0.64), None), ((cx, cy, 9.62), (0.55, 0.65, 0.22), None),
                 ((cx + 0.12, cy, 2.2), (0.18, 0.50, 4.2), None), ((cx - 0.12, cy, 2.2), (0.18, 0.50, 4.2), None)]
        add_merged_boxes(f'Station_Column_{tag}', boxes, MAT['WarehouseSteel'], None, ENV, bevel=0.03, segs=2)
    # roof trusses: Warren-web steel trusses on four bays, bottom chord around z=8.6 visible behind robot at hero framing
    for idx, y in enumerate((-8.2, -4.4, -0.6, 2.8)):
        boxes = [((0.0, y, 8.60), (26.0, 0.20, 0.28), None), ((0.0, y, 9.65), (26.0, 0.18, 0.22), None)]
        xnodes = [-10.8 + 1.8 * i for i in range(13)]
        for i in range(len(xnodes) - 1):
            x1, x2 = xnodes[i], xnodes[i + 1]
            if i % 2 == 0:
                # diagonal bottom(x1)->top(x2)
                c = ((x1 + x2) / 2.0, y, (8.60 + 9.65) / 2.0); length = math.hypot(x2 - x1, 9.65 - 8.60); rz_y = -math.atan2(9.65 - 8.60, x2 - x1)
            else:
                # diagonal top(x1)->bottom(x2)
                c = ((x1 + x2) / 2.0, y, (8.60 + 9.65) / 2.0); length = math.hypot(x2 - x1, 8.60 - 9.65); rz_y = math.atan2(9.65 - 8.60, x2 - x1)
            boxes.append((c, (length, 0.15, 0.12), (0.0, rz_y, 0.0)))
        for x in xnodes[::2]:
            boxes.append(((x, y, 9.12), (0.14, 0.18, 1.04), None))
        add_merged_boxes(f'Station_Truss_{idx}', boxes, MAT['WarehouseSteel'], None, ENV, bevel=0.025, segs=2)
    # longitudinal roof cross-ties
    add_merged_boxes('Station_RoofCrossTies', [((x, -3.2, 9.45), (0.20, 17.0, 0.20), None) for x in (-10.8, -3.6, 3.6, 10.8)], MAT['WarehouseSteel'], None, ENV, bevel=0.03)
    # cyan tube fixtures (visible practical cold tubes in the hall; give cyan key/volume haze)
    fixtures = [
        ('CyanTube_1', (-5.6, -4.2, 7.88), 4.5, (-7.8, -4.2, 8.04), 4.8),
        ('CyanTube_2', (6.6, -6.6, 7.15), 4.2, (6.6, -6.6, 7.31), 4.5),
        ('CyanTube_3', (-9.0, -1.8, 6.45), 3.2, (-9.0, -1.8, 6.61), 3.4),
    ]
    for tag, tube_pos, tube_len, housing_pos, housing_len in fixtures:
        add_cyl(f'Fixture_{tag}_GlowTube', tube_pos, 0.045, tube_len, MAT['CyanTube'], None, ENV, axis='X', segments=18)
        add_box(f'Fixture_{tag}_Housing', housing_pos, (housing_len, 0.26, 0.18), MAT['DarkSkeleton'], None, ENV, bevel=0.03, segs=2)
        cabspecs = [((tube_pos[0] - (tube_len*0.32), tube_pos[1], 8.70), 0.016, 1.5, 'Z'), ((tube_pos[0] + (tube_len*0.32), tube_pos[1], 8.70), 0.016, 1.5, 'Z')]
        add_merged_cylinders_helper(f'Fixture_{tag}_SuspensionCables', cabspecs, MAT['MachinedSteel'], ENV, bevel=0.004, segs=1)
    # amber pendant practical lamps: cable + dark shade + glowing bulb
    pends = [('Pendant_1', (-6.3, -2.7, 6.03), 6.18), ('Pendant_2', (7.15, -6.0, 4.82), 4.97), ('Pendant_3', (-4.7, 2.2, 5.58), 5.73)]
    for tag, bulb, shade_z in pends:
        add_cyl(f'Fixture_{tag}_Cable', (bulb[0], bulb[1], 7.62 if bulb[2] < 6.0 else 7.50), 0.018, 2.9 if bulb[2] > 6.0 else 4.8, MAT['MachinedSteel'], None, ENV, axis='Z', segments=10)
        add_cyl(f'Fixture_{tag}_Shade', (bulb[0], bulb[1], shade_z), 0.30, 0.14, MAT['DarkSkeleton'], None, ENV, axis='Z', segments=24, bevel=0.02, radius2=0.20)
        add_sphere(f'Fixture_{tag}_AmberBulb', bulb, 0.125, MAT['AmberMarker'], None, ENV, u_segments=20, v_segments=12)
        add_torus(f'Fixture_{tag}_ShadeRim', (bulb[0], bulb[1], shade_z + 0.075), 0.20, 0.017, MAT['Chrome'], None, ENV, axis='Z', segments=24, tube_segments=8)

def build_mist():
    # Main low-density hall mist, foreground shoulder slab and gate spill volume
    add_box('FX_Mist_Hall_Main', (0.0, 2.0, 4.6), (26.0, 28.0, 9.2), MAT['FogMain'], None, FX, bevel=0.0, smooth=False)
    # Gate mist cube intentionally omitted: its box-edge scatter read as a glowing rectangle and masked the half-open shutter slats.
    add_box('FX_Mist_LowForeground', (0.4, 4.8, 0.55), (7.8, 5.0, 1.1), MAT['FogFore'], None, FX, bevel=0.0, smooth=False)

def build_lights():
    lights = {}
    def L(name, kind, loc, aim, energy, color, size=2.0, spot=55.0, blend=0.5):
        o = make_light(name, kind, loc, aim, energy, color, size=size, spot_size_deg=spot, blend=blend)
        lights[name] = o; return o
    # Hero lighting rig: cold cyan key outlines shoulders, amber back/side rim sweeps edges, cool fill keeps shadows readable
    L('LGT_Key_Cyan', 'AREA', (-4.8, 5.6, 8.4), (-0.8, 0.5, 5.3), 1650.0, (0.26, 0.62, 1.0), size=4.6)
    L('LGT_Rim_Amber_Back', 'AREA', (4.9, -4.4, 7.4), (-0.6, 0.0, 5.4), 1350.0, (1.0, 0.45, 0.19), size=2.8)
    L('LGT_Fill_Cool_Front', 'AREA', (1.0, 9.2, 4.8), (-0.8, 0.5, 4.2), 300.0, (0.36, 0.55, 0.86), size=3.6)
    L('LGT_Amber_LeftLocal', 'SPOT', (-5.2, -1.2, 8.0), (-1.8, 0.5, 6.5), 620.0, (1.0, 0.50, 0.22), size=0.9, spot=48.0, blend=0.55)
    L('LGT_Chest_Softbox', 'SPOT', (2.6, 5.6, 6.3), (-0.6, 0.8, 5.7), 620.0, (0.58, 0.85, 1.0), size=0.7, spot=48.0, blend=0.5)
    L('LGT_Head_Key', 'SPOT', (1.2, 4.6, 8.8), (-0.8, 0.5, 7.75), 520.0, (0.62, 0.84, 1.0), size=0.7, spot=50.0, blend=0.55)
    # Background practicals and spill beams (gate, window bank, overhead cyan strip, 3 amber pendants)
    L('LGT_Gate_Spill', 'AREA', (5.4, -9.2, 3.2), (3.0, 3.5, 0.8), 300.0, (0.25, 0.60, 0.82), size=2.8)
    L('LGT_Window_Spill', 'AREA', (-6.0, -8.7, 6.6), (-3.5, 4.0, 0.6), 200.0, (0.32, 0.56, 0.80), size=2.1)
    L('LGT_CyanTube_Overhead', 'AREA', (-5.6, -4.2, 7.85), (0.0, 2.0, 2.4), 560.0, (0.20, 0.55, 0.82), size=3.4)
    L('LGT_Pendant_Amber_1', 'POINT', (-6.3, -2.7, 6.03), (-6.3, -2.7, 0.0), 480.0, (1.0, 0.55, 0.24), size=0.40)
    L('LGT_Pendant_Amber_2', 'POINT', (7.15, -6.0, 4.82), (7.15, -6.0, 0.0), 560.0, (1.0, 0.55, 0.24), size=0.42)
    L('LGT_Pendant_Amber_3', 'POINT', (-4.7, 2.2, 5.58), (-4.7, 2.2, 0.0), 360.0, (1.0, 0.58, 0.26), size=0.38)
    L('LGT_Gate_Amber_Beacon', 'POINT', (6.55, -11.7, 2.1), (6.55, -11.7, 0.0), 210.0, (1.0, 0.54, 0.22), size=0.32)
    # Truck headlamp spot beams (animated in build script; fade out as the headlight pair seats on the chest)
    for side, out in [('L', -1), ('R', 1)]:
        L(f'LGT_Headlamp_{side}', 'SPOT', (-0.8 + out*1.06, 5.24, 1.56), (-0.8 + out*1.06, 12.0, 0.25), 0.0, (1.0, 0.72, 0.45), size=0.5, spot=52.0, blend=0.65)
    return lights

def build_camera_setup():
    cam_data = bpy.data.cameras.new('CAM_Optimus_Main_Data')
    cam_data.sensor_fit = 'HORIZONTAL'; cam_data.sensor_width = 36.0; cam_data.sensor_height = 24.0
    cam_data.lens = 36.0; cam_data.clip_start = 0.25; cam_data.clip_end = 160.0
    cam_data.dof.use_dof = True; cam_data.dof.aperture_fstop = 4.0; cam_data.dof.aperture_blades = 6; cam_data.dof.aperture_ratio = 1.0
    cam_data.shift_x = 0.0; cam_data.shift_y = 0.0
    rig_root = make_empty('JNT_Camera_Rig', 'JOINT_CONTROLS', display='ARROWS', size=0.4)
    cam = bpy.data.objects.new('CAM_Optimus_Main', cam_data)
    COLL[CAM].objects.link(cam); cam.parent = rig_root; cam.matrix_parent_inverse = Matrix.Identity(4)
    cam.location = (7.3, 12.2, 1.45); cam.rotation_euler = (0.0, 0.0, 0.0)
    aim = make_empty('CTL_Camera_Aim', 'CAMERA_RIG', display='PLAIN_AXES', size=0.25)
    focus = make_empty('CTL_Camera_Focus', 'CAMERA_RIG', display='SPHERE', size=0.12)
    tr = cam.constraints.new(type='TRACK_TO'); tr.target = aim; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    cam_data.dof.focus_object = focus
    bpy.context.scene.camera = cam
    return {'camera': cam, 'camera_data': cam_data, 'aim': aim, 'focus': focus}

def build_environment():
    build_floor_and_details()
    build_warehouse_shell()
    build_windows_and_signage()
    build_container_stack()
    build_trusses_and_fixtures()
    build_mist()
    return {'env_built': True}

if __name__ == '__main__':
    print('ember_env.py loaded')