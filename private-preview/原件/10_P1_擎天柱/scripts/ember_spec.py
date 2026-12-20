#!/usr/bin/env python3
"""EMBER SIGNAL - shared timing, shot, event and title specification.
Single source of truth for geometry rig, camera, audio and post-production.
Times are seconds from t=0. Blender frame f maps to t=(f-1)/24, f in [1,1152]."""
FPS = 24
FRAME_COUNT = 1152
DURATION = 48.0
RES_X = 1280
RES_Y = 536
FRAME_START = 1
FRAME_END = 1152
TITLE_TEXT = ['EMBER SIGNAL', 'OPTIMUS PRIME', 'HAWTHORN TERMINAL / 07']

# Shot table: repeat/review the subject position, travel direction, speed and light direction across cuts.
SHOTS = [
    dict(id='S_A', name='Arrival 3-4 low push-in', f0=1,   f1=120,  lens=(36.0,36.0), tier='master entry'),
    dict(id='S_B', name='Chrome grille detail',   f0=121, f1=162,  lens=(45.0,45.0), tier='detail beat'),
    dict(id='S_C', name='Flame livery / hood',    f0=163, f1=198,  lens=(42.0,42.0), tier='detail beat'),
    dict(id='S_D', name='Twin stacks / heat',     f0=199, f1=220,  lens=(42.0,42.0), tier='detail beat'),
    dict(id='S_E', name='Front axle release cue', f0=221, f1=240,  lens=(42.0,42.0), tier='detail beat'),
    dict(id='S_F', name='Continuous truck-to-robot master take', f0=241, f1=600, lens=(36.0,36.0), tier='transformation one-take'),
    dict(id='S_G', name='Humanoid reveal low 3-4 arc', f0=601, f1=744, lens=(36.0,36.0), tier='reveal'),
    dict(id='S_H', name='Head/eyes to split chest windows + core', f0=745, f1=888, lens=(48.0,42.0), tier='focus reveal'),
    dict(id='S_I', name='Forearm plates / wrist / fingers', f0=889, f1=1008, lens=(42.0,42.0), tier='mechanism reveal'),
    dict(id='S_J', name='Hero hold, slow push, title negative space', f0=1009, f1=1152, lens=(36.0,38.0), tier='hero + title'),
]

# Morph timeline and sound/visual alignment events. Every sound generator and rig key reads these numbers.
MORPH_START = 10.0
MORPH_END = 24.8
T_MORPH_25 = 14.830  # progress01=0.25 (inverse smoothstep: x=0.3263518)
T_MORPH_50 = 17.40  # progress01=0.50
T_MORPH_75 = 19.970  # progress01=0.75 (inverse smoothstep: x=0.6736482)
PHASES = {
    'entry_drive':        (0.00, 4.80),
    'front_axle_unlock':  (9.35, 10.90),
    'front_axle_retract': (10.90, 11.45),
    'rear_wheel_fold':    (11.15, 14.20),
    'chest_window_open':  (12.00, 15.40),
    'cab_lift':           (13.20, 18.40),
    'hood_grille_lock':   (14.20, 17.60),
    'shoulder_arm_unfold':(15.80, 19.40),
    'head_extract':       (17.60, 21.30),
    'leg_build':          (16.80, 21.60),
    'rear_wheel_migrate': (14.30, 21.80),
    'foot_left_drop':     (21.60, 23.05),
    'foot_right_drop':    (21.80, 23.60),
    'foot_lock_settle':   (23.60, 24.75),
    'humanoid_reveal':    (25.00, 31.00),
    'head_chest_reveal':  (31.00, 37.00),
    'forearm_pre_hold':   (37.00, 37.50),
    'forearm_plate_open': (37.60, 40.60),
    'wrist_twist':        (37.80, 39.60),
    'finger_open':        (39.40, 41.30),
    'forearm_final_lock': (41.50, 41.80),
    'hero_hold':          (42.00, 48.00),
}

# Audio events: (time_s, stem_id, screen/subject correspondence, description).
# Offsets between these times and the nearest rendered frame (t=(f-1)/24) are reported by verify_audio_alignment.py.
EVENTS = [
    (0.20, 'truck_idle_ignite', 'truck enters darkness', 'diesel idle rises under wet terminal ambience'),
    (1.45, 'arrival_air_brake', 'truck slows at hero bay', 'air-brake release hiss + valve clack'),
    (3.55, 'truck_settle', 'truck reaches hero pose', 'suspension settle thump, idle bed continues'),
    (5.10, 'grille_metal_ping', 'cut S_B grille', 'hot chrome tick / heat ping'),
    (6.85, 'livery_air_whoosh', 'cut S_C hood flame decal', 'low soft air wash across red paint'),
    (8.32, 'stack_heat_sizzle', 'cut S_D twin stacks', 'metal heat shimmer / pressure whistle'),
    (9.35, 'front_axle_servo', 'cut S_E -> master', 'servo whine + unlock latch (visual axle start)'),
    (9.52, 'hydraulic_release_hiss', 'front axle unlock', 'hydraulic dump / pressure burst'),
    (11.45, 'front_axle_lock', 'front axle outboard staging latch', 'heavy pin clunk'),
    (11.20, 'rear_slide_start', 'rear wheels begin folding', 'roller-slide whir, metallic drag'),
    (12.60, 'rear_lock_pin_a', 'rear fold pair latched at stage', 'pin clack pair'),
    (12.50, 'chest_hinge_unlock', 'chest windows pivot open', 'hinge release and servo tone'),
    (13.55, 'rear_fold_settled', 'rear wheels folded to outboard high stage', 'lock clunks, slide ends'),
    (13.25, 'cab_hydraulic_lift', 'cab/sleeper upper lift begins', 'heavy hydraulic motor + chain ratchet'),
    (15.60, 'hood_grille_creak', 'hood/grille armoring', 'structural metal groan / servo clicks'),
    (18.40, 'hood_grille_lock', 'hood/grille lock into chest front', 'heavy clunk + bolt seat'),
    (18.35, 'cab_lift_lock', 'cab lift complete', 'deep mechanical seat thud'),
    (15.90, 'shoulder_servo', 'shoulders/arms unfold', 'servo layers, joint whirr'),
    (19.05, 'shoulder_lock', 'shoulder axles seat', 'clunk pair, chrome ring ping'),
    (19.50, 'arm_elbow_lock', 'arm chain lock (forearm rotation ends)', 'two elbow locks, pneumatic puff'),
    (19.80, 'hand_release', 'hand orientation locks after fold release', 'finger servo tick cluster'),
    (18.45, 'head_extract_servo', 'head crown lifts out after cab lock', 'precision servo whine and hydraulic hiss'),
    (21.30, 'head_lock', 'head seat lock', 'two piece locking clunk'),
    (21.45, 'blue_eye_power', 'blue eyes ignite', 'clean synthetic bell/glow bloom'),
    (16.85, 'leg_frame_servo', 'leg chassis/hip conversion', 'low servo drive + ratchet'),
    (20.80, 'knee_lock', 'knee assemblies seat', 'knee clunk pair'),
    (21.60, 'shin_lock', 'shin/greave assemblies seat', 'shin lock snaps'),
    (24.05, 'rear_wheel_pod_lock', 'rear wheel packs close into hip pods', 'twin wheel locks, low metallic ring'),
    (22.55, 'front_wheel_pod_lock', 'front wheel pods seat at ankles', 'wheel hub lock ping'),
    (23.05, 'footfall_left', 'left foot first ground contact', 'heavy landing thud + servos settle'),
    (23.60, 'footfall_right', 'right foot ground contact', 'second heavy thud, stereo left/right'),
    (24.25, 'stance_lock', 'both feet weight locked', 'deep weight-lock thump + hydraulic clamp'),
    (24.75, 'stance_settle', 'body settles at 25s threshold', 'metal settle residue, low exhale'),
    (25.10, 'reveal_ember_pulse', 'humanoid reveal begins', 'low ember pulse + wide pad bloom'),
    (31.15, 'eye_sonar_ping', 'cut S_H head close-up', 'blue-eye sonar ping, shimmer'),
    (33.40, 'core_resonance', 'chest windows/core focus', 'glowing harmonic cluster, low throb'),
    (37.50, 'forearm_plate_servo', 'after half-beat hold', 'plate actuator whine begins'),
    (38.10, 'plate_slide_a', 'forearm armour slides', 'two-stage linear slide + air wash'),
    (39.50, 'wrist_lock', 'wrist twist stops', 'wrist ring click'),
    (40.30, 'finger_servo_clicks', 'fingers spread', 'eight articulated clicks across stereo'),
    (40.60, 'plate_lock', 'forearm plates seat', 'armour plate latch clunk'),
    (41.50, 'hand_final_lock', 'hand reveal locked', 'precision lock and servo release'),
    (42.35, 'hero_title_in', 'title fade-in on right negative space', 'hero theme lift / warm horn pad'),
    (43.70, 'hero_hit', 'hero hold / title full', 'cinematic low drum hit, pad swell'),
    (46.80, 'tail_decay_start', 'tail begins to darken', 'music tail release, mechanical ember residue'),
    (47.20, 'low_frequency_close', 'final fade to dark', 'sub-bass roll-off to final gate'),
]

TITLE_IN_START = 42.35
TITLE_IN_END = 43.70
TITLE_OUT_START = 46.70
TITLE_OUT_END = 47.55
TAIL_DARK_START = 47.20
TAIL_DARK_END = 48.00

def frame_at(t):
    """Nearest Blender frame number for seconds t (frame 1 => t=0)."""
    return max(FRAME_START, min(FRAME_END, int(round(t * FPS)) + 1))

def time_at(frame):
    return (frame - 1) / FPS

def progress01(t):
    """Master morph progress: 0 at 10.0s, 1 at 24.8s, smoothstep, monotonic."""
    x = max(0.0, min(1.0, (t - MORPH_START) / (MORPH_END - MORPH_START)))
    return 3.0 * x * x - 2.0 * x * x * x

def shot_at(frame):
    for s in SHOTS:
        if s['f0'] <= frame <= s['f1']:
            return s
    raise ValueError(frame)

if __name__ == '__main__':
    print('fps', FPS, 'frames', FRAME_COUNT, 'duration', DURATION, 'res', RES_X, RES_Y)
    for s in SHOTS: print(s['id'], s['f0'], s['f1'], time_at(s['f0']), time_at(s['f1']), s['name'])
    for t in (0, MORPH_START, T_MORPH_25, T_MORPH_50, T_MORPH_75, MORPH_END, 25, 48):
        print('t', t, 'frame_at', frame_at(t), 'progress', round(progress01(t), 4))
    print('events', len(EVENTS))
    print('last event', EVENTS[-1][0], time_at(FRAME_END), 'tail gap', round(time_at(FRAME_END)-EVENTS[-1][0], 3))
