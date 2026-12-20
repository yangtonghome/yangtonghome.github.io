#!/usr/bin/env python3
"""Deterministic rig for EMBER SIGNAL. Pure Python (also importable inside Blender).
World: Z-up metres. Truck anchor x=-0.8; robot center x=-0.8, feet on z=0.
Every ASM root is rigid: only translation + Euler rotation are animated; scale stays 1.
stateAt(t) returns world pose for all 49 named rigid assemblies.
"""
import math
from ember_spec import MORPH_START, MORPH_END, frame_at

TRUCK_X = -0.8
ROBOT_X = -0.8
PI2 = math.pi / 2.0
PI = math.pi

# 49 named rigid assemblies (IDs are the authoritative count).
IDS = {
    1: 'ASM_01_CabShell_Red',
    2: 'ASM_02_Sleeper_Blue',
    3: 'ASM_03_EngineHood',
    4: 'ASM_04_ChromeGrille',
    5: 'ASM_05_FrontBumper',
    6: 'ASM_06_Windshield_L_ChestWindow',
    7: 'ASM_07_Windshield_R_ChestWindow',
    8: 'ASM_08_ChassisFrame',
    9: 'ASM_09_RearChassisArmor',
    10: 'ASM_10_FrontAxle',
    11: 'ASM_11_FrontWheel_L',
    12: 'ASM_12_FrontWheel_R',
    13: 'ASM_13_RearWheel_L1',
    14: 'ASM_14_RearWheel_L2',
    15: 'ASM_15_RearWheel_R1',
    16: 'ASM_16_RearWheel_R2',
    17: 'ASM_17_FuelTank_L',
    18: 'ASM_18_FuelTank_R',
    19: 'ASM_19_HeadlightBank',
    20: 'ASM_20_ChestCore',
    21: 'ASM_21_SpineCore',
    22: 'ASM_22_AbdomenArmor',
    23: 'ASM_23_Pelvis_Hip',
    24: 'ASM_24_CrownHelmet_Blue',
    25: 'ASM_25_SilverFaceplate',
    26: 'ASM_26_Eyes_BluePair',
    27: 'ASM_27_ExhaustStack_L',
    28: 'ASM_28_ExhaustStack_R',
    29: 'ASM_29_ShoulderArmor_L',
    30: 'ASM_30_ShoulderAxle_L',
    31: 'ASM_31_UpperArm_L',
    32: 'ASM_32_Forearm_L',
    33: 'ASM_33_Hand_L',
    34: 'ASM_34_ShoulderArmor_R',
    35: 'ASM_35_ShoulderAxle_R',
    36: 'ASM_36_UpperArm_R',
    37: 'ASM_37_Forearm_R',
    38: 'ASM_38_Hand_R',
    39: 'ASM_39_Thigh_L',
    40: 'ASM_40_Thigh_R',
    41: 'ASM_41_Knee_L',
    42: 'ASM_42_Knee_R',
    43: 'ASM_43_Shin_L',
    44: 'ASM_44_Shin_R',
    45: 'ASM_45_GreaveArmor_L',
    46: 'ASM_46_GreaveArmor_R',
    47: 'ASM_47_Foot_L',
    48: 'ASM_48_Foot_R',
    49: 'ASM_49_MarkerLamps_Amber',
}

# Robot arm/leg constants shared between rig and mesh builder.
UPPER_LEN = 1.35
FOREARM_LEN = 1.25
THIGH_LEN = 1.55
SHIN_LEN = 1.35
SHOULDER_PIVOT = lambda out: (ROBOT_X + out * 1.85, 0.02, 6.45)
HIP_PIVOT = lambda out: (ROBOT_X + out * 0.62, 0.20, 3.28)
ROBOT_UPPER_ROT = lambda out: (0.10, -out * 0.18, 0.0)
ROBOT_FOREARM_ROT = lambda out: (0.27, out * 0.10, 0.0)
ROBOT_HAND_ROT = lambda out: (0.12, -out * 0.04, -out * 0.08)
ROBOT_THIGH_ROT = lambda out: (0.0, -out * 0.08, 0.0)
ROBOT_SHIN_ROT = lambda out: (0.0, out * 0.06, 0.0)

def sstep(x):
    x = max(0.0, min(1.0, x))
    return 3.0 * x * x - 2.0 * x * x * x

def rot_vec(v, e):
    """Blender XYZ Euler matrix Rz * Ry * Rx applied to vector v."""
    rx, ry, rz = e
    x, y, z = v
    # Rx
    y1 = y * math.cos(rx) - z * math.sin(rx)
    z1 = y * math.sin(rx) + z * math.cos(rx)
    x1 = x
    # Ry
    x2 = x1 * math.cos(ry) + z1 * math.sin(ry)
    z2 = -x1 * math.sin(ry) + z1 * math.cos(ry)
    y2 = y1
    # Rz
    x3 = x2 * math.cos(rz) - y2 * math.sin(rz)
    y3 = x2 * math.sin(rz) + y2 * math.cos(rz)
    z3 = z2
    return (x3, y3, z3)

def addv(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

def lerp(a, b, w):
    return tuple(a[i] + (b[i] - a[i]) * w for i in range(3))

def lerp_pose(a, b, w):
    return (lerp(a[0], b[0], w), lerp(a[1], b[1], w))

def track(keys, t):
    """keys=[(time, (loc), (rot))] sorted. smoothstep between keys; holds at ends."""
    if t <= keys[0][0]:
        return keys[0][1], keys[0][2]
    if t >= keys[-1][0]:
        return keys[-1][1], keys[-1][2]
    for i in range(len(keys) - 1):
        t0, p0, r0 = keys[i]
        t1, p1, r1 = keys[i + 1]
        if t <= t1:
            w = sstep((t - t0) / (t1 - t0))
            return lerp_pose((p0, r0), (p1, r1), w)
    return keys[-1][1], keys[-1][2]

def entry_offset(t):
    """Truck drives in along a gentle diagonal path during 0-4.8s. Zero afterwards."""
    if t >= 4.8:
        return (0.0, 0.0, 0.0, 0.0)
    w = 1.0 - sstep(max(0.0, t) / 4.8)
    return (1.80 * w, -4.40 * w, 0.0, math.radians(7.0) * w)

# --- Cab and roof-riding assets -------------------------------------------------
CAB_TRACK = [
    (13.20, (TRUCK_X, 2.47, 2.55), (0.0, 0.0, 0.0)),
    (15.20, (ROBOT_X, 1.85, 3.05), (0.06, 0.0, -0.03)),
    (17.40, (ROBOT_X, 0.45, 4.85), (-0.06, 0.0, -0.04)),
    (18.40, (ROBOT_X, -0.25, 5.65), (0.0, 0.0, 0.0)),
]

def cab_pose(t):
    return track(CAB_TRACK, t)

FINAL_CROWN = (ROBOT_X, 0.25, 7.80)
FINAL_FACE = (ROBOT_X, 0.75, 7.64)
FINAL_EYES = (ROBOT_X, 0.86, 7.64)
FINAL_STANCE_LOADS = {'feet': [(ROBOT_X - 0.66, 0.30, 0.22), (ROBOT_X + 0.66, 0.30, 0.22)],
                       'front_pods': [(ROBOT_X - 1.30, -0.05, 0.53), (ROBOT_X + 1.30, -0.05, 0.53)],
                       'rear_pods': [(ROBOT_X - 1.56, -0.05, 3.35), (ROBOT_X - 2.02, -0.05, 3.35),
                                     (ROBOT_X + 1.56, -0.05, 3.35), (ROBOT_X + 2.02, -0.05, 3.35)]}

# --- Standard pose tracks -----------------------------------------------------
TRACKS = {
    'ASM_01_CabShell_Red': CAB_TRACK,
    'ASM_03_EngineHood': [
        (14.20, (TRUCK_X, 4.10, 1.82), (0.0, 0.0, 0.0)),
        (16.00, (ROBOT_X, 3.65, 2.50), (0.55, 0.0, 0.03)),
        (17.70, (ROBOT_X, 1.45, 3.85), (1.35, 0.0, -0.05)),
        (18.60, (ROBOT_X, 1.15, 4.33), (PI2, 0.0, 0.0)),
    ],
    'ASM_04_ChromeGrille': [
        (14.60, (TRUCK_X, 5.10, 1.80), (0.0, 0.0, 0.0)),
        (16.30, (ROBOT_X, 4.30, 2.55), (0.0, 0.0, 0.0)),
        (17.90, (ROBOT_X, 1.90, 4.15), (0.0, 0.0, 0.0)),
        (18.60, (ROBOT_X, 1.83, 4.32), (0.0, 0.0, 0.0)),
    ],
    'ASM_05_FrontBumper': [
        (16.20, (TRUCK_X, 5.37, 1.16), (0.0, 0.0, 0.0)),
        (18.00, (ROBOT_X, 1.70, 2.40), (0.0, 0.0, 0.0)),
        (19.60, (ROBOT_X, 1.02, 3.05), (0.0, 0.0, 0.0)),
        (20.20, (ROBOT_X, 0.86, 3.23), (0.0, 0.0, 0.0)),
    ],
    'ASM_06_Windshield_L_ChestWindow': [
        (12.00, (TRUCK_X - 0.66, 3.26, 2.92), (0.0, 0.0, 0.0)),
        (13.20, (TRUCK_X - 0.82, 3.45, 3.25), (0.45, 0.0, 0.55)),
        (15.40, (ROBOT_X - 0.70, 0.75, 5.93), (0.19, 0.0, 0.20)),
    ],
    'ASM_07_Windshield_R_ChestWindow': [
        (12.00, (TRUCK_X + 0.66, 3.26, 2.92), (0.0, 0.0, 0.0)),
        (13.20, (TRUCK_X + 0.82, 3.45, 3.25), (0.45, 0.0, -0.55)),
        (15.40, (ROBOT_X + 0.70, 0.75, 5.93), (0.19, 0.0, -0.20)),
    ],
    'ASM_08_ChassisFrame': [
        # hold in low truck bay until cab/pelvis clear at 18.4s; slide low into a far-back staging bay; tilt while low; slide forward into the final spine slot at y=-1.52; only then rise.
        (13.90, (TRUCK_X, 0.65, 0.72), (0.0, 0.0, 0.0)),
        (18.40, (TRUCK_X, 0.65, 0.72), (0.0, 0.0, 0.0)),
        (19.35, (ROBOT_X, -3.50, 1.00), (0.0, 0.0, 0.0)),
        (19.45, (ROBOT_X, -3.50, 1.00), (0.0, 0.0, 0.0)),
        (20.00, (ROBOT_X, -3.50, 1.33), (0.52, 0.0, 0.0)),
        (20.35, (ROBOT_X, -3.50, 1.78), (0.80, 0.0, 0.0)),
        (20.65, (ROBOT_X, -3.50, 2.12), (1.10, 0.0, 0.0)),
        (20.90, (ROBOT_X, -3.50, 2.28), (1.40, 0.0, 0.0)),
        (21.15, (ROBOT_X, -3.50, 2.30), (1.50, 0.0, 0.0)),
        (21.80, (ROBOT_X, -1.52, 2.30), (PI2, 0.0, 0.0)),
        (22.45, (ROBOT_X, -1.52, 5.35), (PI2, 0.0, 0.0)),
    ],
    'ASM_09_RearChassisArmor': [
        # lift on the rear side while the sleeper clears; only rise into the back slot after the sleeper has slid clear.
        (15.80, (TRUCK_X, -4.35, 0.72), (0.0, 0.0, 0.0)),
        (16.60, (ROBOT_X, -3.10, 1.30), (0.55, 0.0, 0.0)),
        (17.50, (ROBOT_X, -2.70, 3.40), (1.20, 0.0, 0.0)),
        (19.62, (ROBOT_X, -2.70, 3.40), (1.20, 0.0, 0.0)),
        (19.90, (ROBOT_X, -2.15, 3.40), (PI2, 0.0, 0.0)),
        (20.35, (ROBOT_X, -2.15, 5.35), (PI2, 0.0, 0.0)),
    ],
    'ASM_10_FrontAxle': [
        # retract and lift clear at the bonnet; rise to a high transit plane above cab bottom/legs, slide rearward after cab final, hold while chassis enters its slot, then lower into the hip gantry.
        # unlock and swing the whole axle to an outboard-left staging lane (root x -3.2); each component clears bonnet/chest, tanks, stacks and wheels.
        (9.35, (TRUCK_X, 3.20, 0.53), (0.0, 0.0, 0.0)),
        (10.15, (TRUCK_X, 3.08, 0.40), (0.0, 0.0, 0.0)),
        (11.45, (ROBOT_X - 3.20, 3.05, 0.40), (0.0, 0.0, 0.0)),
        (16.40, (ROBOT_X - 3.20, 3.05, 0.40), (0.0, 0.0, 0.0)),
        (18.60, (ROBOT_X - 3.20, -1.00, 0.55), (0.0, 0.0, 0.0)),
        (21.60, (ROBOT_X - 3.20, -1.00, 0.55), (0.0, 0.0, 0.0)),
        (22.30, (ROBOT_X - 3.20, -1.00, 3.38), (0.0, 0.0, 0.0)),
        (22.35, (ROBOT_X - 3.20, -1.00, 3.38), (0.0, 0.0, 0.0)),
        (23.10, (ROBOT_X, -1.00, 3.38), (0.0, 0.0, 0.0)),
    ],
    'ASM_17_FuelTank_L': [
        # wait low in the truck side bay until the arms settle; slide far outboard (x~-3.5) low, rise there clear of arms/wheels, then close to the shoulder flank.
        (14.40, (TRUCK_X - 1.08, 1.75, 0.82), (0.0, 0.0, 0.0)),
        (19.30, (TRUCK_X - 1.08, 1.75, 0.82), (0.0, 0.0, 0.0)),
        (20.00, (ROBOT_X - 2.70, -0.12, 0.82), (0.0, 0.0, 0.0)),
        (20.10, (ROBOT_X - 2.70, -0.12, 0.82), (0.0, 0.0, 0.0)),
        (21.00, (ROBOT_X - 2.70, -0.12, 4.75), (PI2, 0.0, 0.0)),
        (21.20, (ROBOT_X - 2.70, -0.12, 4.75), (PI2, 0.0, 0.0)),
        (21.80, (ROBOT_X - 2.70, -0.12, 2.30), (PI2, 0.0, 0.0)),
        (22.30, (ROBOT_X - 1.55, -0.12, 2.30), (PI2, 0.0, 0.0)),
        (22.75, (ROBOT_X - 1.55, -0.12, 4.75), (PI2, 0.0, 0.0)),
    ],
    'ASM_18_FuelTank_R': [
        (14.40, (TRUCK_X + 1.08, 1.75, 0.82), (0.0, 0.0, 0.0)),
        (19.30, (TRUCK_X + 1.08, 1.75, 0.82), (0.0, 0.0, 0.0)),
        (20.00, (ROBOT_X + 2.70, -0.12, 0.82), (0.0, 0.0, 0.0)),
        (20.10, (ROBOT_X + 2.70, -0.12, 0.82), (0.0, 0.0, 0.0)),
        (21.00, (ROBOT_X + 2.70, -0.12, 4.75), (PI2, 0.0, 0.0)),
        (21.20, (ROBOT_X + 2.70, -0.12, 4.75), (PI2, 0.0, 0.0)),
        (21.80, (ROBOT_X + 2.70, -0.12, 2.30), (PI2, 0.0, 0.0)),
        (22.30, (ROBOT_X + 1.55, -0.12, 2.30), (PI2, 0.0, 0.0)),
        (22.75, (ROBOT_X + 1.55, -0.12, 4.75), (PI2, 0.0, 0.0)),
    ],
    'ASM_19_HeadlightBank': [
        (14.60, (TRUCK_X, 5.16, 1.56), (0.0, 0.0, 0.0)),
        (16.60, (ROBOT_X, 4.40, 2.40), (0.0, 0.0, 0.0)),
        (18.40, (ROBOT_X, 1.25, 5.60), (0.0, 0.0, 0.0)),
        (20.00, (ROBOT_X, 0.86, 6.98), (0.0, 0.0, 0.0)),
    ],
    'ASM_20_ChestCore': [
        (14.30, (TRUCK_X, 4.55, 1.50), (0.0, 0.0, 0.0)),
        (16.20, (ROBOT_X, 3.55, 2.35), (0.0, 0.0, 0.0)),
        (17.80, (ROBOT_X, 1.25, 4.30), (0.0, 0.0, 0.0)),
        (19.40, (ROBOT_X, 0.82, 5.82), (0.0, 0.0, 0.0)),
    ],
    'ASM_21_SpineCore': [
        (16.00, (TRUCK_X, 1.90, 0.47), (-PI2, 0.0, 0.0)),
        (17.60, (ROBOT_X, 0.65, 2.15), (-1.15, 0.0, 0.0)),
        (19.60, (ROBOT_X, 0.75, 3.75), (-0.25, 0.0, 0.0)),
        (21.00, (ROBOT_X, 0.82, 4.35), (0.0, 0.0, 0.0)),
    ],
    'ASM_22_AbdomenArmor': [
        (14.40, (TRUCK_X, 0.45, 0.42), (-PI2, 0.0, 0.0)),
        (16.10, (ROBOT_X, 0.55, 2.10), (-0.70, 0.0, 0.0)),
        (18.10, (ROBOT_X, 1.00, 3.85), (-0.12, 0.0, 0.0)),
        (19.40, (ROBOT_X, 1.15, 4.33), (0.0, 0.0, 0.0)),
    ],
    'ASM_23_Pelvis_Hip': [
        (16.80, (TRUCK_X, -2.60, 0.66), (0.0, 0.0, PI2)),
        (18.40, (ROBOT_X, -0.85, 2.05), (0.0, 0.0, 0.65)),
        (20.40, (ROBOT_X, -0.05, 3.10), (0.0, 0.0, 0.10)),
        (21.20, (ROBOT_X, 0.20, 3.35), (0.0, 0.0, 0.0)),
    ],
    'ASM_27_ExhaustStack_L': [
        # swing far outboard and slightly back at once (x~-3.35) while still low; wait for arms to finish; rise there; then close to the shoulder stack.
        (17.40, (TRUCK_X - 1.91, 0.15, 2.82), (0.0, 0.0, 0.0)),
        (18.00, (ROBOT_X - 2.55, -0.85, 2.82), (0.0, 0.0, 0.0)),
        (19.30, (ROBOT_X - 2.55, -0.85, 2.82), (0.0, 0.0, 0.0)),
        (20.20, (ROBOT_X - 2.50, -0.95, 5.80), (0.0, 0.0, 0.0)),
        (20.70, (ROBOT_X - 2.20, -0.90, 6.00), (0.0, 0.0, 0.0)),
        (21.10, (ROBOT_X - 1.38, -0.88, 6.05), (-0.03, 0.0, 0.0)),
    ],
    'ASM_28_ExhaustStack_R': [
        (17.40, (TRUCK_X + 1.91, 0.15, 2.82), (0.0, 0.0, 0.0)),
        (18.00, (ROBOT_X + 2.55, -0.85, 2.82), (0.0, 0.0, 0.0)),
        (19.30, (ROBOT_X + 2.55, -0.85, 2.82), (0.0, 0.0, 0.0)),
        (20.20, (ROBOT_X + 2.50, -0.95, 5.80), (0.0, 0.0, 0.0)),
        (20.70, (ROBOT_X + 2.20, -0.90, 6.00), (0.0, 0.0, 0.0)),
        (21.10, (ROBOT_X + 1.38, -0.88, 6.05), (-0.03, 0.0, 0.0)),
    ],
}

# --- Shoulder armor (folded as blue roof-side pods on cab/sleeper, then pauldrons) ---
SHOULDER_ARMOR_TRACK = lambda out: [
    # move shoulder pods wider before they swing forward/up, so the socket clears the cab side skin/trim during the lift.
    (15.80, (TRUCK_X + out * 1.54, 0.10, 3.88), (0.0, 0.0, PI2)),
    (16.40, (ROBOT_X + out * 1.80, 0.32, 4.40), (0.02, 0.0, 0.88)),
    (17.40, (ROBOT_X + out * 1.90, 0.55, 5.10), (0.05, 0.0, 0.80)),
    (18.60, (ROBOT_X + out * 1.94, 0.12, 6.42), (0.08, -out * 0.08, -out * 0.11)),
    (19.50, (ROBOT_X + out * 2.04, -0.08, 6.65), (0.10, -out * 0.12, -out * 0.16)),
]

# --- Shoulder axle (mounted outside cab side in truck; at robot shoulder pivot) ---
SHOULDER_AXLE_TRACK = lambda out: [
    (15.80, (TRUCK_X + out * 1.50, 1.85, 3.05), (0.0, 0.0, 0.0)),
    (17.00, (ROBOT_X + out * 1.54, 0.75, 4.20), (0.0, 0.0, 0.0)),
    (18.60, (ROBOT_X + out * 1.82, 0.08, 6.32), (0.0, 0.0, 0.0)),
    (19.00, SHOULDER_PIVOT(out), (0.0, 0.0, 0.0)),
]

# --- Upper arm pivot path (folded on cab/sleeper side => robot shoulder) ---
UPPER_PIVOT_TRACK = lambda out: [
    (15.80, (TRUCK_X + out * 1.50, 1.85, 3.05), (0.0, 0.0, 0.0)),
    (17.00, (ROBOT_X + out * 1.50, 0.60, 4.20), (0.0, 0.0, 0.0)),
    (18.50, (ROBOT_X + out * 1.76, 0.12, 5.85), (0.0, 0.0, 0.0)),
    (19.20, SHOULDER_PIVOT(out), (0.0, 0.0, 0.0)),
]
UPPER_ROT_KEYS = lambda out: [
    (15.80, (-PI2, 0.0, 0.0)),
    (17.00, (-1.18, -out * 0.03, 0.0)),
    (18.50, (-0.34, -out * 0.14, 0.0)),
    (19.20, ROBOT_UPPER_ROT(out)),
]
FOREARM_ROT_KEYS = lambda out: [
    (15.80, (-PI2, 0.0, 0.0)),
    (17.40, (-1.15, -out * 0.02, 0.0)),
    (18.80, (0.12, out * 0.06, 0.0)),
    (19.50, ROBOT_FOREARM_ROT(out)),
]
HAND_ROT_KEYS = lambda out: [
    (15.80, (-PI2, 0.0, 0.0)),
    (17.60, (-0.85, 0.0, 0.0)),
    (19.00, (0.08, -out * 0.02, -out * 0.04)),
    (19.80, ROBOT_HAND_ROT(out)),
]

def rot_track(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, r0 = keys[i]; t1, r1 = keys[i + 1]
        if t <= t1:
            return lerp(r0, r1, sstep((t - t0) / (t1 - t0)))
    return keys[-1][1]

def arm_poses(out, t):
    up_loc, _ = track(UPPER_PIVOT_TRACK(out), t)
    up_rot = rot_track(UPPER_ROT_KEYS(out), t)
    elbow = addv(up_loc, rot_vec((0.0, 0.0, -UPPER_LEN), up_rot))
    fore_rot = rot_track(FOREARM_ROT_KEYS(out), t)
    wrist = addv(elbow, rot_vec((0.0, 0.0, -FOREARM_LEN), fore_rot))
    hand_rot = rot_track(HAND_ROT_KEYS(out), t)
    return (elbow, fore_rot, wrist, hand_rot)

def final_arm_wrist(out):
    elbow, _, wrist, _ = arm_poses(out, 25.0)
    return wrist

# --- Leg tracks ---
THIGH_KEYS = lambda out: [
    (15.80, (TRUCK_X + out * 1.25, -0.40, 1.62), (-PI2, 0.0, 0.0)),
    (16.80, (TRUCK_X + out * 1.25, -0.40, 1.62), (-PI2, 0.0, 0.0)),
    (18.30, (ROBOT_X + out * 1.05, -0.30, 2.50), (-1.10, -out * 0.04, 0.0)),
    (20.00, (ROBOT_X + out * 0.72, 0.08, 3.02), (-0.35, -out * 0.07, 0.0)),
    (20.80, HIP_PIVOT(out), ROBOT_THIGH_ROT(out)),
]

def robot_knee_pivot(out):
    hip = HIP_PIVOT(out)
    return addv(hip, rot_vec((0.0, 0.0, -THIGH_LEN), ROBOT_THIGH_ROT(out)))

def thigh_pose(out, t):
    return track(THIGH_KEYS(out), t)

KNEE_KEYS = lambda out: [
    (15.80, (TRUCK_X + out * 1.27, 0.55, 1.03), (0.0, 0.0, 0.0)),
    (16.80, (TRUCK_X + out * 1.27, 0.55, 1.03), (0.0, 0.0, 0.0)),
    (18.60, (ROBOT_X + out * 1.05, -0.25, 1.95), (0.0, 0.0, -out * 0.10)),
    (20.45, (ROBOT_X + out * 0.78, 0.15, 1.80), (0.0, 0.0, 0.0)),
    (20.86, robot_knee_pivot(out), (0.0, 0.0, 0.0)),
]
SHIN_KEYS = lambda out: [
    (15.80, (TRUCK_X + out * 0.92, -2.95, 1.50), (-PI2, 0.0, 0.0)),
    (16.80, (TRUCK_X + out * 0.92, -2.95, 1.50), (-PI2, 0.0, 0.0)),
    (19.60, (ROBOT_X + out * 0.95, -1.25, 1.95), (-0.80, 0.0, 0.0)),
    (21.00, (ROBOT_X + out * 0.82, -0.25, 1.85), (-0.18, out * 0.03, 0.0)),
    (21.60, robot_knee_pivot(out), ROBOT_SHIN_ROT(out)),
]
GREAVE_KEYS = lambda out: [
    # stay folded above the rear skids until thighs/knees/shins are settled at 21.6s; then slide forward low, stand at y=1.05 (clear of leg y<=0.50), and settle just in front of the shin.
    (15.80, (TRUCK_X + out * 1.22, -1.35, 1.20), (-PI2, 0.0, 0.0)),
    (16.80, (TRUCK_X + out * 1.22, -1.35, 1.20), (-PI2, 0.0, 0.0)),
    (21.60, (TRUCK_X + out * 1.22, -1.35, 1.20), (-PI2, 0.0, 0.0)),
    (22.20, (ROBOT_X + out * 0.66, 1.05, 1.20), (-PI2, 0.0, 0.0)),
    (22.90, (ROBOT_X + out * 0.66, 1.05, 1.20), (0.0, 0.0, 0.0)),
    (23.20, (ROBOT_X + out * 0.66, 0.62, 1.20), (0.0, 0.0, 0.0)),
]

# Feet: folded rear skids, then flip forward into boots; timed lands = audio footfalls.
FOOT_KEYS = {
    47: [
        (15.80, (TRUCK_X - 0.70, -4.45, 0.26), (0.0, 0.0, 0.0)),
        (21.60, (TRUCK_X - 0.70, -4.45, 0.26), (0.0, 0.0, 0.0)),
        (22.30, (ROBOT_X - 0.68, -1.55, 0.34), (0.05, 0.0, 0.06)),
        (23.05, (ROBOT_X - 0.66, 0.30, 0.22), (0.0, 0.0, 0.0)),
    ],
    48: [
        (15.80, (TRUCK_X + 0.70, -4.45, 0.26), (0.0, 0.0, 0.0)),
        (21.80, (TRUCK_X + 0.70, -4.45, 0.26), (0.0, 0.0, 0.0)),
        (22.55, (ROBOT_X + 0.72, -1.15, 0.34), (0.05, 0.0, -0.06)),
        (23.60, (ROBOT_X + 0.66, 0.30, 0.22), (0.0, 0.0, 0.0)),
    ],
}

# --- Wheels ---
FRONT_WHEEL_KEYS = lambda out: [
    (9.35, (TRUCK_X + out * 1.16, 3.20, 0.53), (0.0, 0.0, 0.0)),
    (10.80, (TRUCK_X + out * 1.48, 3.50, 0.62), (0.0, 0.0, -out * 0.12)),
    (20.80, (TRUCK_X + out * 1.48, 3.50, 0.62), (0.0, 0.0, -out * 0.12)),
    (21.80, (ROBOT_X + out * 1.34, 1.60, 0.64), (0.0, 0.0, -out * 0.10)),
    (22.55, (ROBOT_X + out * 1.30, -0.05, 0.53), (0.0, 0.0, 0.0)),
]

# Rear wheel packs: folded above rear chassis, then migrated to hip-side dual wheel pods.
REAR_WHEEL_KEYS = {
    # Outboard high staging: wheels slide sideways at low z beyond the folded greaves (|dx|=2.65 inner, 3.10 outer), then lift to z=2.70 above every folded leg, wait until thighs/knees/shins settle at 21.6s, and only then close inward to the hip pods by 23.0s.
    13: [
        (11.15, (TRUCK_X - 1.16, -1.80, 0.53), (0.0, 0.0, 0.0)),
        (12.60, (ROBOT_X - 2.65, -2.50, 0.55), (0.0, 0.0, 0.0)),
        (13.50, (ROBOT_X - 2.65, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (22.80, (ROBOT_X - 2.65, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (24.00, (ROBOT_X - 1.56, -0.05, 3.35), (0.0, 0.0, 0.0)),
    ],
    14: [
        (11.15, (TRUCK_X - 1.16, -3.15, 0.53), (0.0, 0.0, 0.0)),
        (11.80, (ROBOT_X - 3.10, -2.80, 0.55), (0.0, 0.0, 0.0)),
        (12.60, (ROBOT_X - 3.10, -2.50, 0.55), (0.0, 0.0, 0.0)),
        (13.50, (ROBOT_X - 3.10, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (22.80, (ROBOT_X - 3.10, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (24.00, (ROBOT_X - 2.02, -0.05, 3.35), (0.0, 0.0, 0.0)),
    ],
    15: [
        (11.15, (TRUCK_X + 1.16, -1.80, 0.53), (0.0, 0.0, 0.0)),
        (12.60, (ROBOT_X + 2.65, -2.50, 0.55), (0.0, 0.0, 0.0)),
        (13.50, (ROBOT_X + 2.65, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (22.80, (ROBOT_X + 2.65, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (24.00, (ROBOT_X + 1.56, -0.05, 3.35), (0.0, 0.0, 0.0)),
    ],
    16: [
        (11.15, (TRUCK_X + 1.16, -3.15, 0.53), (0.0, 0.0, 0.0)),
        (11.80, (ROBOT_X + 3.10, -2.80, 0.55), (0.0, 0.0, 0.0)),
        (12.60, (ROBOT_X + 3.10, -2.50, 0.55), (0.0, 0.0, 0.0)),
        (13.50, (ROBOT_X + 3.10, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (22.80, (ROBOT_X + 3.10, -2.50, 2.70), (0.0, 0.0, 0.0)),
        (24.00, (ROBOT_X + 2.02, -0.05, 3.35), (0.0, 0.0, 0.0)),
    ],
}

# --- Roof-riding head parts ------------------------------------------------
def crown_pose(t):
    truck = ((TRUCK_X, 2.55, 4.21), (0.04, 0.0, 0.0))
    if t <= 13.20: return truck
    if t <= 18.40:
        cxy, _ = cab_pose(t)
        return ((cxy[0], cxy[1] + 0.08, cxy[2] + 1.66), (0.04, 0.0, 0.0))
    start = (cab_pose(18.40)[0][0], cab_pose(18.40)[0][1] + 0.08, cab_pose(18.40)[0][2] + 1.66)
    if t < 21.30:
        w = sstep((t - 18.40) / 2.90)
        return (lerp(start, FINAL_CROWN, w), lerp((0.04, 0.0, 0.0), (0.0, 0.0, 0.0), w))
    return (FINAL_CROWN, (0.0, 0.0, 0.0))

def faceplate_pose(t):
    truck = ((TRUCK_X, 3.38, 4.06), (1.00, 0.0, 0.0))
    if t <= 13.20: return truck
    if t <= 18.40:
        cxy, _ = cab_pose(t)
        return ((cxy[0], cxy[1] + 0.91, cxy[2] + 1.51), (1.00, 0.0, 0.0))
    start = (cab_pose(18.40)[0][0], cab_pose(18.40)[0][1] + 0.91, cab_pose(18.40)[0][2] + 1.51)
    if t < 21.30:
        w = sstep((t - 18.40) / 2.90)
        return (lerp(start, FINAL_FACE, w), lerp((1.00, 0.0, 0.0), (0.0, 0.0, 0.0), w))
    return (FINAL_FACE, (0.0, 0.0, 0.0))

def eyes_pose(t):
    truck = ((TRUCK_X, 3.88, 4.20), (0.0, 0.0, 0.0))
    if t <= 13.20: return truck
    if t <= 18.40:
        cxy, _ = cab_pose(t)
        return ((cxy[0], cxy[1] + 1.41, cxy[2] + 1.65), (0.0, 0.0, 0.0))
    start = (cab_pose(18.40)[0][0], cab_pose(18.40)[0][1] + 1.41, cab_pose(18.40)[0][2] + 1.65)
    if t < 21.30:
        w = sstep((t - 18.40) / 2.90)
        return (lerp(start, FINAL_EYES, w), (0.0, 0.0, 0.0))
    return (FINAL_EYES, (0.0, 0.0, 0.0))

def sleeper_pose(t):
    # 15 mm clear gap to the cab rear skin at all times; rides 1.415 m behind cab origin, then slides back after the lift.
    truck = ((TRUCK_X, 1.05, 2.55), (0.0, 0.0, 0.0))
    if t <= 13.20: return truck
    if t <= 18.40:
        cxy, _ = cab_pose(t)
        return ((cxy[0], cxy[1] - 1.415, cxy[2]), cab_pose(t)[1])
    start = (cab_pose(18.40)[0][0], cab_pose(18.40)[0][1] - 1.415, cab_pose(18.40)[0][2])
    final = (ROBOT_X, -3.05, 6.15)
    if t < 19.60:
        w = sstep((t - 18.40) / 1.20)
        return (lerp(start, final, w), (0.0, 0.0, 0.0))
    return (final, (0.0, 0.0, 0.0))

def marker_lamps_pose(t):
    truck = ((TRUCK_X, 2.62, 3.84), (0.0, 0.0, 0.0))
    if t <= 13.20: return truck
    if t <= 18.40:
        cxy, _ = cab_pose(t)
        return ((cxy[0], cxy[1] + 0.15, cxy[2] + 1.29), (0.0, 0.0, 0.0))
    return ((ROBOT_X, -0.10, 6.94), (0.0, 0.0, 0.0))

# --- Chest windows: hinge-open, then ride the cab front like real windshield panes, tilting into slanted chest glass at 18.4s ---
def window_pose(out, t):
    truck = ((TRUCK_X + out * 0.66, 3.26, 2.92), (0.0, 0.0, 0.0))
    if t <= 12.00: return truck
    swing = (TRUCK_X + out * 0.95, 3.85, 3.30)
    if t <= 12.50:
        # hinge release: translate the pane forward/outward first (still upright) so its top never leans into the cab brow
        w = sstep((t - 12.00) / 0.50)
        return (lerp(truck[0], swing, w), (0.0, 0.0, 0.0))
    if t <= 13.20:
        # then tilt it at the forward / outboard swing pose
        w = sstep((t - 12.50) / 0.70)
        return (swing, lerp((0.0, 0.0, 0.0), (0.45, 0.0, out * 0.55), w))
    cx, cy, cz = cab_pose(t)[0]
    if t <= 15.50:
        w = sstep((t - 13.20) / 2.30)
        # ride the cab front from the swung-forward pose into chest tilt; keep extra clearance from the pitched cab face
        ox = out * (0.95 + (0.70 - 0.95) * w); oy = 1.38 + (1.35 - 1.38) * w; oz = 0.75 + (0.28 - 0.75) * w
        return ((cx + ox, cy + oy, cz + oz), lerp((0.45, 0.0, out * 0.55), (0.19, 0.0, out * 0.20), w))
    if t <= 18.40:
        w = sstep((t - 15.50) / 2.90)
        oy = 1.35 + (1.00 - 1.35) * w
        return ((cx + out * 0.70, cy + oy, cz + 0.28), (0.19, 0.0, out * 0.20))
    return ((cx + out * 0.70, cy + 1.00, cz + 0.28), (0.19, 0.0, out * 0.20))

def abdomen_pose(t):
    truck = ((TRUCK_X, 0.45, 0.42), (-PI2, 0.0, 0.0))
    if t <= 14.40: return truck
    if t <= 16.00:
        # the axle is staged far outboard-left; slide forward flat just below the truck rails over 1.6 s (peak 0.13 m/frame)
        w = sstep((t - 14.40) / 1.60)
        return (lerp(truck[0], (ROBOT_X, 3.75, 0.42), w), truck[1])
    if t <= 17.20:
        return ((ROBOT_X, 3.75, 0.42), truck[1])
    if t < 18.20:
        cx, cy, cz = cab_pose(18.20)[0]
        target = (ROBOT_X, cy + 1.40, cz - 1.32)
        w = sstep((t - 17.20) / 1.00)
        return (lerp((ROBOT_X, 3.75, 0.42), target, w), lerp((-PI2, 0.0, 0.0), (0.0, 0.0, 0.0), w))
    cx, cy, cz = cab_pose(t)[0]
    return ((cx, cy + 1.40, cz - 1.32), (0.0, 0.0, 0.0))

# --- Spine core: slide forward low out of the underbody, stand upright just ahead of the cab brow, then ride the cab front ---
def spine_pose(t):
    truck = ((TRUCK_X, 1.90, 0.47), (-PI2, 0.0, 0.0))
    if t <= 12.40: return truck
    if t <= 13.00:
        # slide the horizontal spine forward low under the truck rails; the axle is parked far outboard-left so this lane is clear
        w = sstep((t - 12.40) / 0.60)
        return (lerp(truck[0], (ROBOT_X, 3.56, 0.47), w), (-PI2, 0.0, 0.0))
    if t < 13.80:
        cy, cz = cab_pose(13.80)[0][1], cab_pose(13.80)[0][2]
        target = (ROBOT_X, cy + 1.07, cz - 1.30)
        w = sstep((t - 13.00) / 0.80)
        return (lerp((ROBOT_X, 3.56, 0.47), target, w), lerp((-PI2, 0.0, 0.0), (0.0, 0.0, 0.0), w))
    cx, cy, cz = cab_pose(t)[0]
    return ((cx, cy + 1.07, cz - 1.30), (0.0, 0.0, 0.0))

# --- Hood / grille / chest core: lift out of the engine bay, then ride the cab front-below chest slot at fixed offsets ---
def hood_pose(t):
    truck = ((TRUCK_X, 4.10, 1.82), (0.0, 0.0, 0.0))
    if t <= 14.20: return truck
    if t < 15.20:
        cx, cy, cz = cab_pose(15.20)[0]
        target = (ROBOT_X, cy + 1.40, cz - 1.32)
        w = sstep((t - 14.20) / 1.00)
        return (lerp(truck[0], target, w), lerp(truck[1], (PI2, 0.0, 0.0), w))
    cx, cy, cz = cab_pose(t)[0]
    return ((cx, cy + 1.40, cz - 1.32), (PI2, 0.0, 0.0))

def grille_pose(t):
    truck = ((TRUCK_X, 5.10, 1.80), (0.0, 0.0, 0.0))
    if t <= 14.60: return truck
    if t < 15.20:
        cx, cy, cz = cab_pose(15.20)[0]
        target = (ROBOT_X, cy + 2.08, cz - 1.33)
        w = sstep((t - 14.60) / 0.60)
        return (lerp(truck[0], target, w), truck[1])
    cx, cy, cz = cab_pose(t)[0]
    return ((cx, cy + 2.08, cz - 1.33), (0.0, 0.0, 0.0))

def core_pose(t):
    truck = ((TRUCK_X, 4.55, 1.50), (0.0, 0.0, 0.0))
    if t <= 14.30: return truck
    if t < 15.20:
        cx, cy, cz = cab_pose(15.20)[0]
        target = (ROBOT_X, cy + 1.15, cz + 0.17)
        w = sstep((t - 14.30) / 0.90)
        return (lerp(truck[0], target, w), truck[1])
    cx, cy, cz = cab_pose(t)[0]
    if t <= 18.40:
        w = sstep((t - 15.20) / 3.20)
        oy = 1.15 + (1.07 - 1.15) * w
        return ((cx, cy + oy, cz + 0.17), (0.0, 0.0, 0.0))
    return ((ROBOT_X, 0.82, 5.82), (0.0, 0.0, 0.0))

# --- Unified deterministic pose evaluator -----------------------------------
def stateAt(t):
    poses = {}
    # generic tracks
    for aid, keys in TRACKS.items():
        p = track(keys, t)
        poses[aid] = {'loc': list(p[0]), 'rot': list(p[1])}
    poses['ASM_02_Sleeper_Blue'] = {'loc': list(sleeper_pose(t)[0]), 'rot': list(sleeper_pose(t)[1])}
    poses['ASM_24_CrownHelmet_Blue'] = {'loc': list(crown_pose(t)[0]), 'rot': list(crown_pose(t)[1])}
    poses['ASM_25_SilverFaceplate'] = {'loc': list(faceplate_pose(t)[0]), 'rot': list(faceplate_pose(t)[1])}
    poses['ASM_26_Eyes_BluePair'] = {'loc': list(eyes_pose(t)[0]), 'rot': list(eyes_pose(t)[1])}
    poses['ASM_49_MarkerLamps_Amber'] = {'loc': list(marker_lamps_pose(t)[0]), 'rot': list(marker_lamps_pose(t)[1])}
    # chest windows and abdomen ride the cab front (overrides the placeholder tracks above)
    for out, aid in [(-1, 'ASM_06_Windshield_L_ChestWindow'), (1, 'ASM_07_Windshield_R_ChestWindow')]:
        wp = window_pose(out, t); poses[aid] = {'loc': list(wp[0]), 'rot': list(wp[1])}
    ap = abdomen_pose(t); poses['ASM_22_AbdomenArmor'] = {'loc': list(ap[0]), 'rot': list(ap[1])}
    hp = hood_pose(t); poses['ASM_03_EngineHood'] = {'loc': list(hp[0]), 'rot': list(hp[1])}
    gp = grille_pose(t); poses['ASM_04_ChromeGrille'] = {'loc': list(gp[0]), 'rot': list(gp[1])}
    cp = core_pose(t); poses['ASM_20_ChestCore'] = {'loc': list(cp[0]), 'rot': list(cp[1])}
    sp = spine_pose(t); poses['ASM_21_SpineCore'] = {'loc': list(sp[0]), 'rot': list(sp[1])}
    # wheels
    for out, idx in [(-1, 11), (1, 12)]:
        p = track(FRONT_WHEEL_KEYS(out), t)
        poses[IDS[idx]] = {'loc': list(p[0]), 'rot': list(p[1])}
    for idx, keys in REAR_WHEEL_KEYS.items():
        p = track(keys, t)
        poses[IDS[idx]] = {'loc': list(p[0]), 'rot': list(p[1])}
    # arms, mirrored around robot centre
    for out, base_id in [(-1, 29), (1, 34)]:
        # shoulder armor = base_id ; axle +1 ; upper +2 ; forearm +3 ; hand +4
        poses[IDS[base_id]] = dict(loc=list(track(SHOULDER_ARMOR_TRACK(out), t)[0]), rot=list(track(SHOULDER_ARMOR_TRACK(out), t)[1]))
        pax = track(SHOULDER_AXLE_TRACK(out), t)
        poses[IDS[base_id + 1]] = {'loc': list(pax[0]), 'rot': list(pax[1])}
        up_loc, _ = track(UPPER_PIVOT_TRACK(out), t)
        up_rot = rot_track(UPPER_ROT_KEYS(out), t)
        poses[IDS[base_id + 2]] = {'loc': list(up_loc), 'rot': list(up_rot)}
        elbow, fore_rot, wrist, hand_rot = arm_poses(out, t)
        poses[IDS[base_id + 3]] = {'loc': list(elbow), 'rot': list(fore_rot)}
        poses[IDS[base_id + 4]] = {'loc': list(wrist), 'rot': list(hand_rot)}
    # legs
    for out, base_id in [(-1, 39), (1, 40)]:
        # thigh = base_id; knee +1; shin +2; greave +3; foot = +4 except 47/48 mapping
        thigh_keys = THIGH_KEYS(out)
        poses[IDS[base_id]] = dict(loc=list(track(thigh_keys, t)[0]), rot=list(track(thigh_keys, t)[1]))
        kp = track(KNEE_KEYS(out), t)
        poses[IDS[base_id + 2]] = {'loc': list(kp[0]), 'rot': list(kp[1])}
        sp = track(SHIN_KEYS(out), t)
        poses[IDS[base_id + 4]] = {'loc': list(sp[0]), 'rot': list(sp[1])}
        gp = track(GREAVE_KEYS(out), t)
        poses[IDS[base_id + 6]] = {'loc': list(gp[0]), 'rot': list(gp[1])}
        foot_idx = 47 if out != 0 and base_id == 39 else 48
        fp = track(FOOT_KEYS[foot_idx], t)
        poses[IDS[foot_idx]] = {'loc': list(fp[0]), 'rot': list(fp[1])}
    # Truck entry motion applies only while the vehicle is still in its truck arrangement.
    dx, dy, dz, yaw = entry_offset(t)
    if t < 4.8:
        # Rigid-body entry: translate and yaw ALL assemblies around one common truck pivot, preserving every relative offset.
        pvx, pvy, pvz = TRUCK_X, 0.30, 0.0
        cyw, syw = math.cos(yaw), math.sin(yaw)
        for aid, p in poses.items():
            lx = p['loc'][0] - pvx; ly = p['loc'][1] - pvy
            p['loc'] = [pvx + dx + lx * cyw - ly * syw, pvy + dy + lx * syw + ly * cyw, pvz + dz + p['loc'][2]]
            p['rot'][2] += yaw
    return poses

# --- Deterministic internal articulation (forearm plates, wrist swivel, fingers) ---
def plate_alpha(t):
    return sstep((t - 37.60) / 3.00)  # 37.60 -> 40.60

def wrist_alpha(t):
    return sstep((t - 37.80) / 1.80)  # 37.80 -> 39.60

def fingers_alpha_base(t):
    if t <= 18.40: return 0.0
    if t <= 20.50: return 0.55 * sstep((t - 18.40) / 2.10)
    if t <= 39.40: return 0.55
    if t <= 41.30: return 0.55 + 0.45 * sstep((t - 39.40) / 1.90)
    return 1.0

def internal_state(t):
    pa = plate_alpha(t)
    wa = wrist_alpha(t)
    fa0 = fingers_alpha_base(t)
    out = {}
    for side, outsign in [('L', -1), ('R', 1)]:
        # Forearm armour joints: closed hugging core; open sliding outward/rotating to reveal actuators.
        out[f'JNT_Plate_Outer_{side}'] = {
            'loc': list(lerp((outsign * 0.16, 0.06, -0.58), (outsign * 0.40, 0.14, -0.52), pa)),
            'rot': list(lerp((0.0, 0.0, 0.0), (0.10, -outsign * 0.30, -outsign * 0.24), pa)),
        }
        out[f'JNT_Plate_Inner_{side}'] = {
            'loc': list(lerp((-outsign * 0.12, 0.10, -0.66), (-outsign * 0.34, 0.24, -0.60), pa)),
            'rot': list(lerp((0.0, 0.0, 0.0), (-0.10, outsign * 0.24, outsign * 0.32), pa)),
        }
        out[f'JNT_Hand_Swivel_{side}'] = {
            'loc': [0.0, 0.0, 0.0],
            'rot': list(lerp((0.0, 0.0, 0.0), (0.0, -outsign * 0.05, outsign * 0.28), wa)),
        }
    # Four fingers + thumb per hand, local joints. Slightly staggered micro-timing during the reveal.
    delays = [0.00, 0.10, 0.20, 0.28]
    fans = [0.26, 0.10, -0.10, -0.26]
    for side, outsign in [('L', -1), ('R', 1)]:
        for i in range(4):
            a = fingers_alpha_base(t - delays[i]) if t > 39.40 else fa0
            # jitter-safe delayed alpha only for the reveal window
            if t > 39.40:
                if t - delays[i] <= 39.40: a = 0.55
                else: a = 0.55 + 0.45 * sstep((t - delays[i] - 39.40) / 1.90)
            f = fans[i] * (0.35 + 0.65 * a)  # fans out as the hand opens
            out[f'JNT_Finger_{side}_{i}_A'] = {
                'loc': [0.0, 0.0, 0.0],
                'rot': [0.12 + (1.55 - 0.12) * (1.0 - a), f, 0.0],
            }
            out[f'JNT_Finger_{side}_{i}_B'] = {
                'loc': [0.0, 0.0, -0.17],
                'rot': [0.14 + (1.30 - 0.14) * (1.0 - a), 0.0, 0.0],
            }
        # thumb, on the body-facing side
        a = fa0 if t <= 39.4 else (0.55 + 0.45 * sstep((t - 39.55) / 1.75))
        out[f'JNT_Finger_{side}_thumb_A'] = {
            'loc': [0.0, 0.0, 0.0],
            'rot': [0.24 + (1.25 - 0.24) * (1.0 - a), outsign * (0.16 + 0.24 * a), 0.0],
        }
        out[f'JNT_Finger_{side}_thumb_B'] = {
            'loc': [0.0, 0.0, -0.16],
            'rot': [0.26 + (0.95 - 0.26) * (1.0 - a), 0.0, 0.0],
        }
    return out

# --- Camera evaluator -------------------------------------------------------
# Returns dict: cam loc, aim loc, focus loc, lens mm, fstop, shift_x, shot_id.
def cam_track(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, p0 = keys[i]; t1, p1 = keys[i + 1]
        if t <= t1:
            return lerp(p0, p1, sstep((t - t0) / (t1 - t0)))
    return keys[-1][1]

def val_track(keys, t):
    if t <= keys[0][0]: return float(keys[0][1])
    if t >= keys[-1][0]: return float(keys[-1][1])
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]; t1, v1 = keys[i + 1]
        if t <= t1:
            return v0 + (v1 - v0) * sstep((t - t0) / (t1 - t0))
    return float(keys[-1][1])

# Shot camera tracks (keys interpolation is defined PER SHOT, so cuts are deliberate frame jumps).
CAM_KEYS = {
    'S_A': {
        'cam': [(0.00, (7.70, 12.20, 1.45)), (4.80, (5.85, 9.85, 1.06))],
        'aim': [(0.00, (1.30, -1.20, 2.45)), (4.80, (-0.30, 0.35, 2.10))],
        'focus': [(0.00, (1.00, -0.60, 2.00)), (4.80, (-0.70, 4.30, 1.90))],
        'lens': [(0.00, 36.0), (4.80, 36.0)],
        'fstop': [(0.00, 4.2), (4.80, 4.0)],
        'shift_x': [(0.00, 0.05), (4.80, 0.05)],
    },
    'S_B': {
        'cam': [(5.00, (3.45, 8.15, 1.12)), (6.70, (3.10, 7.50, 1.03))],
        'aim': [(5.00, (-0.55, 5.00, 1.84)), (6.70, (-0.55, 5.00, 1.84))],
        'focus': [(5.00, (-0.60, 5.12, 1.82)), (6.70, (-0.60, 5.12, 1.82))],
        'lens': [(5.00, 48.0), (6.70, 48.0)],
        'fstop': [(5.00, 2.8), (6.70, 2.8)],
        'shift_x': [(5.00, 0.05), (6.70, 0.05)],
    },
    'S_C': {
        'cam': [(6.75, (2.45, 6.50, 1.88)), (8.20, (2.10, 5.80, 1.72))],
        'aim': [(6.75, (-0.55, 4.00, 1.88)), (8.20, (-0.55, 4.18, 1.86))],
        'focus': [(6.75, (-0.50, 4.00, 2.10)), (8.20, (-0.50, 4.15, 2.10))],
        'lens': [(6.75, 42.0), (8.20, 42.0)],
        'fstop': [(6.75, 3.2), (8.20, 3.2)],
        'shift_x': [(6.75, 0.05), (8.20, 0.05)],
    },
    'S_D': {
        'cam': [(8.25, (5.90, 5.80, 1.24)), (9.15, (5.15, 4.85, 1.12))],
        'aim': [(8.25, (1.05, 0.15, 2.82)), (9.15, (1.05, 0.20, 2.85))],
        'focus': [(8.25, (1.08, 0.20, 2.85)), (9.15, (1.08, 0.24, 2.80))],
        'lens': [(8.25, 40.0), (9.15, 40.0)],
        'fstop': [(8.25, 3.3), (9.15, 3.1)],
        'shift_x': [(8.25, 0.04), (9.15, 0.04)],
    },
    'S_E': {
        'cam': [(9.17, (3.50, 5.55, 0.46)), (9.95, (2.80, 4.85, 0.40))],
        'aim': [(9.17, (0.36, 3.20, 0.60)), (9.95, (0.38, 3.15, 0.56))],
        'focus': [(9.17, (0.36, 3.25, 0.55)), (9.95, (0.36, 3.15, 0.50))],
        'lens': [(9.17, 42.0), (9.95, 42.0)],
        'fstop': [(9.17, 3.2), (9.95, 3.0)],
        'shift_x': [(9.17, 0.04), (9.95, 0.04)],
    },
    'S_F': {
        'cam': [(10.00, (7.35, 12.00, 1.25)), (14.60, (6.85, 15.50, 1.95)), (17.50, (6.15, 19.30, 2.45)), (22.00, (5.65, 22.10, 2.60)), (24.95, (5.60, 22.80, 2.64))],
        'aim': [(10.00, (-0.25, -0.30, 1.95)), (14.60, (-0.05, -0.35, 3.25)), (17.50, (0.10, 0.10, 4.10)), (22.00, (0.60, 0.35, 4.12)), (24.95, (0.78, 0.35, 4.14))],
        'focus': [(10.00, (0.20, 2.50, 1.15)), (14.60, (-0.20, 0.80, 2.85)), (17.50, (-0.35, 0.65, 4.35)), (22.00, (-0.35, 0.80, 5.50)), (24.95, (-0.35, 0.82, 5.60))],
        'lens': [(10.00, 36.0), (24.95, 36.0)],
        'fstop': [(10.00, 4.4), (24.95, 4.4)],
        'shift_x': [(10.00, 0.04), (14.60, 0.05), (17.50, 0.07), (22.00, 0.10), (24.95, 0.11)],
    },
    'S_G': {
        'cam': [(25.00, (6.10, 22.10, 2.42)), (30.95, (5.15, 22.75, 2.78))],
        'aim': [(25.00, (0.78, 0.35, 4.12)), (30.95, (0.95, 0.35, 4.14))],
        'focus': [(25.00, (-0.80, 0.80, 5.60)), (30.95, (-0.80, 0.80, 5.60))],
        'lens': [(25.00, 36.0), (30.95, 36.0)],
        'fstop': [(25.00, 4.6), (30.95, 4.6)],
        'shift_x': [(25.00, 0.12), (30.95, 0.12)],
    },
    'S_H': {
        # head close first, then pull back / tilt down to chest windows + core; focus rack follows.
        'cam': [(31.00, (0.55, 4.45, 7.45)), (32.50, (0.75, 4.65, 7.25)), (33.30, (1.15, 4.95, 5.85)), (36.95, (1.45, 5.20, 5.25))],
        'aim': [(31.00, (-0.75, 0.35, 7.72)), (32.50, (-0.75, 0.35, 7.68)), (33.30, (-0.70, 0.55, 5.85)), (36.95, (-0.70, 0.62, 5.74))],
        'focus': [(31.00, (-0.80, 0.86, 7.66)), (32.20, (-0.80, 0.86, 7.66)), (33.30, (-0.80, 0.82, 6.15)), (34.20, (-0.80, 0.82, 5.82)), (36.95, (-0.80, 0.82, 5.82))],
        'lens': [(31.00, 48.0), (32.50, 48.0), (33.30, 42.0), (36.95, 42.0)],
        'fstop': [(31.00, 2.8), (32.20, 2.8), (33.30, 3.4), (34.20, 3.6), (36.95, 3.6)],
        'shift_x': [(31.00, 0.05), (32.50, 0.05), (33.30, 0.08), (36.95, 0.09)],
    },
    'S_I': {
        # right forearm -> palm on the camera-side arm: hold the first half-beat, then push toward lower forearm + articulated hand.
        'cam': [(37.00, (4.15, 5.55, 3.35)), (37.50, (4.10, 5.50, 3.32)), (39.40, (3.55, 5.05, 3.70)), (41.95, (3.18, 4.85, 3.92))],
        'aim': [(37.00, (1.05, 0.25, 4.30)), (37.50, (1.05, 0.25, 4.30)), (39.40, (1.08, 0.36, 4.15)), (41.95, (1.10, 0.45, 4.04))],
        'focus': [(37.00, (1.28, 0.24, 4.72)), (37.50, (1.28, 0.24, 4.72)), (38.80, (1.27, 0.28, 4.55)), (40.20, (1.12, 0.42, 3.96)), (41.95, (1.12, 0.45, 3.88))],
        'lens': [(37.00, 42.0), (39.40, 42.0), (41.95, 45.0)],
        'fstop': [(37.00, 3.4), (37.50, 3.4), (40.20, 3.0), (41.95, 2.9)],
        'shift_x': [(37.00, 0.04), (37.50, 0.04), (41.95, 0.05)],
    },
    'S_J': {
        # hero hold: slow push, DOF gently tightens; shift_x keeps robot on the left and leaves right negative space for titles.
        'cam': [(42.00, (5.55, 22.75, 2.60)), (47.95, (4.95, 22.20, 2.70))],
        'aim': [(42.00, (0.82, 0.35, 4.10)), (47.95, (0.95, 0.35, 4.14))],
        'focus': [(42.00, (-0.80, 0.80, 5.65)), (47.95, (-0.80, 0.80, 5.65))],
        'lens': [(42.00, 36.0), (47.95, 38.0)],
        'fstop': [(42.00, 4.5), (47.95, 3.1)],
        'shift_x': [(42.00, 0.12), (47.95, 0.13)],
    },
}

from ember_spec import SHOTS

def cameraAt(t):
    t = max(0.0, min(47.9999, t))
    shot = None
    for s in SHOTS:
        if (s['f0'] - 1) / 24.0 <= t < s['f1'] / 24.0:
            shot = s
            break
    if shot is None: shot = SHOTS[-1]
    ck = CAM_KEYS[shot['id']]
    return {
        'shot': shot['id'], 'name': shot['name'],
        'cam': cam_track(ck['cam'], t),
        'aim': cam_track(ck['aim'], t),
        'focus': cam_track(ck['focus'], t),
        'lens': val_track(ck['lens'], t),
        'fstop': val_track(ck['fstop'], t),
        'shift_x': val_track(ck.get('shift_x', [(0.0, 0.0)]), t),
    }

# Camera/focus landmarks for the fixed robot moments (used by review scripts).
def landmarks():
    wrists = {'L': final_arm_wrist(-1), 'R': final_arm_wrist(1)}
    knees = {'L': robot_knee_pivot(-1), 'R': robot_knee_pivot(1)}
    return {'wrists': wrists, 'knees': knees}

if __name__ == '__main__':
    print('IDS', len(IDS), 'unique', len(set(IDS.values())))
    lm = landmarks(); print('landmarks', lm)
    for t in [0, 2.4, 4.8, 9.4, 11.2, 12.8, 13.6, 15.19, 17.4, 19.61, 21.3, 22.3, 23.05, 23.6, 24.25, 24.8, 31.0, 37.6, 40.6, 42.0, 47.9]:
        p = stateAt(t); print(f't={t:5.2f} progress={sstep((t-10)/14.8):.3f} shot={cameraAt(t)["shot"]} cab={p[IDS[1]]["loc"]}')
    print('arm final', {s: stateAt(25)[IDS[33 if s=='L' else 38]] for s in ('L','R')})
