# ARACHNID — Production Report

**Deliverable status:** complete, inspectable Blender scene + reproducible build/rig/animation scripts + 1920×1080 Cycles hero still + 4-view QC contact sheet + 10-second 24 fps walk-out MP4 (with frame sequence) + 5 full-resolution beauty animation frames + close-up inspection crops.

All deliverables live under `/Users/yang/Downloads/blender测试/spider_run/`; this report is stored at the workspace root and duplicated at `spider_run/REPORT.md`.

---

## 1. Final artifact index

| Artifact | Path | Notes |
|---|---|---|
| Working Blender scene | `/Users/yang/Downloads/blender测试/spider_run/arachnid.blend` | 528 objects, 40-bone armature, 17 assigned PBR materials, 6 lights, 1 camera, timeline frames 0–240 @24 fps |
| Pure bpy build / rig / animation entry | `/Users/yang/Downloads/blender测试/spider_run/scripts/arachnid_build.py` | Runs with `Blender --background --factory-startup --python ...`; imports the six modules below |
| Core geometry/materials module | `/Users/yang/Downloads/blender测试/spider_run/scripts/arachnid_core.py` | 1 BU = 1 m, helpers, PBR material library (17 assigned in final blend; clay placeholder exists only during pass 0) |
| Body module | `/Users/yang/Downloads/blender测试/spider_run/scripts/arachnid_body.py` | Dome, stripe, raised panels, hubs, vents, hatches, fasteners |
| Sensor/chassis module | `/Users/yang/Downloads/blender测试/spider_run/scripts/arachnid_heads.py` | Sensor cowl, faceplate, eyes, optics, gimbal, chassis, belly, rear cowl |
| Limbs/cables module | `/Users/yang/Downloads/blender测试/spider_run/scripts/arachnid_limbs.py` | 4 crescent walking legs, 2 articulated manipulators, pistons, joints, feet, ribbed hoses, dangling loops |
| Studio/camera module | `/Users/yang/Downloads/blender测试/spider_run/scripts/arachnid_studio.py` | Seamless floor, tracked softbox rig, 70 mm camera, DOF, AgX, Fog Glow compositor |
| Rig/animation/QC module | `/Users/yang/Downloads/blender测试/spider_run/scripts/arachnid_rig.py` | 40 bones, IK/FK, 241-frame walk cycle, camera choreography, verification metrics |
| Single-file DSH customScript | `/Users/yang/Downloads/blender测试/spider_run/scripts/dsh_arachnid_custom.py` | Complete 115,527-char script persisted to DSH project (script rev 11; final checkpoint rev 12), validated safe, runs headless |
| Final Cycles hero still | `/Users/yang/Downloads/blender测试/spider_run/renders/arachnid_hero_1920x1080.png` | 1920×1080 PNG, Cycles GPU Metal, 96 spp adaptive + OIDN, AgX |
| Curated 4-view QC contact sheet | `/Users/yang/Downloads/blender测试/spider_run/renders/arachnid_qc_contact_sheet.png` | 1920×1080, 2×2: hero 3/4, front elevation, rear 3/4, top plan; EEVEE studio pass |
| DSH studio 4-view contact sheet | `/Users/yang/Downloads/blender测试/spider_run/renders/arachnid_qc_contact_sheet_dsh.png` | QC-3D 100/A artifact from DSH project rev 11 |
| Playable walk preview (10 s) | `/Users/yang/Downloads/blender测试/spider_run/renders/arachnid_walk_preview_960x540.mp4` | H.264 yuv420p, 960×540, 24 fps, 241 frames, decoded duration 10.04 s; no fade |
| Preview frame sequence | `/Users/yang/Downloads/blender测试/spider_run/renders/walk_frames/frame_0000.png … frame_0240.png` | 241 PNGs, 960×540, EEVEE 32 spp, same animation as MP4 |
| Beauty animation frames | `/Users/yang/Downloads/blender测试/spider_run/renders/anim_beauty_f0048.png`, `f0096.png`, `f0144.png`, `f0180.png`, `f0204.png` | 1920×1080 Cycles, sampled across walk and exit |
| Close-up inspection crops | `/Users/yang/Downloads/blender测试/spider_run/renders/detail/01_sensor_optics.png`, `02_shoulder_hub_and_crescent.png`, `03_leg_armor_piston_foot.png`, `04_manipulators_and_claws.png` | Cropped at native resolution from the hero still |
| Intermediate workflow evidence | `/Users/yang/Downloads/blender测试/spider_run/workflow/01_clay_contact_sheet.png` … `10_dsh_studio_contact_sheet.png` | Clay silhouette audit, first integration preview, light/material passes, early walk preview, iteration closeups, DSH color sheet |
| QC JSON | `/Users/yang/Downloads/blender测试/spider_run/qc_summary.json` | Full numeric build, rig, contact, framing and visibility telemetry |
| Report (workspace root) | `/Users/yang/Downloads/blender测试/REPORT.md` | This document; identical copy at `/Users/yang/Downloads/blender测试/spider_run/REPORT.md` |

DSH project: **ARACHNID — Studio Exploration Mech**, UUID `1f5bffa3-2f9e-4fdd-b11c-5d1847ba7c1c`, final revision **12**, saved checkpoints: R2/R3/R4 auto snapshots, R5 *Geometry + IK rig + camera choreography — QC-3D 100/A baseline before lookdev*, R9 *Lookdev + material passes complete*, R12 *Final material pass (brushed titanium rods brightened, amber eye gradient tuned) + studio lighting/camera — QC-3D 100/A*. DSH render artifacts: clay contact sheet (644×516, rev7), studio contact sheets (1284×724, rev10 and rev11).

---

## 2. Final dimensions & grounding (1 BU = 1 m)

World-space bounds of all rigged hero geometry in the rest pose at frame 0:

- **X (front→rear, robot faces +X):** `-0.951 m … +1.193 m` → 2.144 m fore-aft (sensor cowl front at +X; rear cowl/legs at −X).
- **Y (across the legs):** `-1.307 m … +1.307 m` → **2.614 m across the legs**.
- **Z:** `0.000 m … 1.241 m` → **1.241 m tall** at the tips of crown rivets/crescent hardware; sculpted dome shell top is **1.20 m** (center z=0.78 + rz=0.42).
- **Grounding:** all four rubber foot contact pads have their lowest point exactly at **Z = 0**; resting ankle joint height is 0.16 m. Studio floor plane top is at Z = −0.0025 m (offset below the feet to avoid coplanar z-fighting; feet seat at Z=0). No part dips below the floor in sampled frames; planted legs remain pinned to floor targets.
- Scale uses Blender metric units, scale_length=1.0. Studio floor is a seamless 220 m × 220 m semi-matte radial-gradient plane; there is **no terrain, forest, architecture or props** — only robot, floor/backdrop, 6 softbox lights and camera.

---

## 3. Scene / collection breakdown

**Scene totals:** 528 objects; 506 mesh datablocks; 10 collections; **17 assigned PBR materials** in the saved blend (all hero meshes have material slots; `MAT_Clay_Reference` is created only as the unassigned pass-0 placeholder and is not retained in the saved blend; DSH clay override supplies the neutral clay audit), 6 lights, 1 camera, 1 armature, 12 actions. Local triangle count **170,404** (polygons 84,413); DSH summary reports 86,349 polygons (includes QC counting convention). This is inside the 50k–250k budget.

| Collection | Objects | Polygons | Triangles | Main content |
|---|---:|---:|---:|---|
| `ARACHNID_Body` | 33 | 6,363 | 12,304 | Dome armor cap, graphite stripe band, 4 raised orange flank panels, 2 crown rails, 4 vents, 4 hatches, amber status bars, dome rivets |
| `ARACHNID_Chassis` | 99 | 22,256 | 44,800 | 4 hub housings/collars/retainers/rotors, belly capsule, spine rail, orange belly rail, manifold, ribs, solenoids, 2 belly servo bearings, rear orange cowl/hatch/U-chevron, 2 support rods, hose bodies/clamps, cable loops |
| `ARACHNID_Optics` | 87 | 10,452 | 21,288 | Main eye and auxiliary eye internal ring components/emissive rings/amber arcs/status ticks, hub arcs and rotor marks, shin/foot/forearm emissive slits |
| `ARACHNID_Sensor` | 16 | 4,114 | 7,980 | Orange cowl, brow/crown plates, broad graphite faceplate, face status bar, sensor vents, seam fasteners, harness conduits |
| `ARACHNID_Walk_Legs` | 176 | 29,536 | 60,048 | 4 × (main crescent, overwing, tip leaf, 2 inset vents + slats + ticks, 3 seams, fasteners, core link, sleeve/rod/collars, elbow bearing rings/arc/bolts/cap, shin core/strut/collar/knuckle, shin armor + overplate + slot + amber slit + bolts, foot core/toe armor/toe guard/amber slit/rubber pad/ankle bearing/arc/fasteners) |
| `ARACHNID_Manipulators` | 94 | 11,692 | 23,984 | 2 × (shoulder bearing, arm core + layered armor + overplate + inset, elbow bearing, forearm core + layered armor + overplate + slot, wrist bearing + wrist stem/collar, palm core/guard/service slot, 3 articulated digits: two 2-phalanx pincers + central thumb with orange caps, rubber tips, knuckles) |
| `ARACHNID_Rig` | 13 | — | — | Armature `RIG_Arachnid`, 4 IK ankle targets, 4 pole targets, 4 foot-orientation empties |
| `ARACHNID_Studio` | 1 | — | — | `Studio_Floor` |
| `ARACHNID_Lights` | 7 | — | — | `CTL_LightRig` + 6 area softboxes |
| `ARACHNID_Cameras` | 2 | — | — | `CAM_Arachnid_Hero`, `CTL_Cam_Target` |

All rigged hero meshes are separately named `GEO_*`, rigidly skinned 100% to one mechanical bone (errant weight mixing deliberately avoided), and parented to the armature object so the animated rig transform carries them. 505 rigged mesh objects + 1 static studio mesh.

---

## 4. Rig structure

**Armature:** `RIG_Arachnid` / `ARACHNID_Rig_Data`, pose position POSE, **40 bones**. The mesh is a single welded kinematic assembly at rest; every segment is rigid — no mesh tearing between parts.

- **Root:** `B_Body` (1).
- **Sensor scan:** `B_Sensor` child of `B_Body` (1).
- **Cable response:** `B_Cable_R`, `B_Cable_L` children of `B_Body` (2).
- **Walking legs ×4:** per key FR/FL/RR/RL: `B_L_<KEY>_Upper` (shoulder S → elbow E), `_Lower` (E → ankle A), `_Foot` (A → toe tip T), `_Piston` (child of Upper, rod sliding along local Y of upper chord), `_Bearing` (child of Body, hub-axis rotor bone) = **20 bones**.
- **Manipulators ×2:** per side R/L: `B_M_<SIDE>_Arm`, `_Fore`, `_Wrist`, `_FingerA1`, `_FingerA2`, `_FingerB1`, `_FingerB2`, `_Thumb` = **16 bones**; fully FK parent chains (Arm→Fore→Wrist→fingers; A2 child of A1; B2 child of B1).

### IK (walking legs)
- Each `_Lower` pose bone has one **IK** constraint, `chain_count=2`, covering `_Upper`+`_Lower`, target = world-planted empty `CTL_IK_<KEY>_Ankle`, pole target = `CTL_Pole_<KEY>` (parented to the rig so bend direction follows the body during movement), `iterations=600`, `use_stretch=False`, `use_tail=True`.
- Pole angles were solved by a ±180° scan to reproduce the modelled rest elbow: FR 5°, FL 120°, RR 115°, RL 120°.
- Each `_Foot` bone has a **COPY_ROTATION** constraint (`owner_space=WORLD`, `target_space=WORLD`, mix `REPLACE`) targeting `CTL_FootRot_<KEY>`; stance targets use the rest quaternion (feet flat); swing targets pitch slightly by `Quaternion((0,1,0), pitch)`.

### FK & secondary motion
- **Manipulators:** 8 bones/hand keyframed with Euler local bends; an initial soft "attention" gesture over t=0.10–1.25 s raises/opens the arms, then a slightly smaller alternating carry sway during the walk. Palms/fingers are articulated via chain FK.
- **Shoulder rotors:** each `_Bearing` spins continuously about the hub axis at 0.50 rad per gait period starting 0.20 s before its leg is loaded (≈0.91 rad/s).
- **Telescopic pistons:** each `_Piston` location local-Y slide `win(t) * (0.012 + 0.015·sin(phase+0.4))` m; rod slides inside the stationary gunmetal sleeve; rod stays retained in the sleeve at all frames.
- **Cables:** dangling B_Cable_R/L pose rotations ±10° pendulum response after gait starts (phase offset 0.7 rad for L).
- **Body stabilisation:** armature object location x is the smooth walk translation; y sway ±1 cm, crouch −2.6 cm during anticipation, gait bob ±1.4 cm, yaw/roll/pitch micro-stabilisation (0.4°–0.6°). IK compensates every body shift; planted feet stay world-fixed.

### Measured rig quality (241-frame evaluation)
| Check | Result |
|---|---|
| Max IK foot-target error (world lower-bone tail vs `CTL_IK` ankle) | **0.000002 m** (2 µm) |
| Max foot orientation error world vs target quaternion | **0.000000 rad** |
| Planted foot horizontal target slide (stance-to-stance consecutive frames) | **0.000000 m** |
| Minimum number of planted feet at any frame | **2** (no zero-contact frame) |
| Time with all four feet planted | occurs in 0.025 s overlap gaps between alternating diagonal pairs |
| Min sampled hero/rig Z | **0.000 m** (rounded −0.0 at contact pads) |
| Rigged mesh vertex count sampled per frame | 86,326 points |

---

## 5. Walk cycle, motion timing & camera

**Gait:** diagonal-pair trot, engineered and upright rather than biological crawl:
- Pair A = FR + RL; Pair B = FL + RR; **period P=0.55 s**, **stride S=0.649 m**, **swing duration 0.25 s**, pair B offset 0.275 s.
- Forward speed **v=1.18 m/s** once accelerated (t=2.2–10.0); ramp from1.45 s to2.2 s gives smooth acceleration and a crouch anticipation.
- Foot IK targets: initial stances FR/FL=(0.84, ±1.06, 0.16), RR/RL=(−0.45, ±1.12, 0.16). During a swing, target x advances by S using a cubic smoothstep (zero horizontal velocity at endpoints); target z rises by `0.22·sin(πu)^1.35` m; pitch flexes `−0.075·sin(πu)^1.20` rad; stance target is exactly static world XYZ. Every frame’s schedule is keyed to `CTL_IK_<KEY>_Ankle`.
- Body follows `x(t)=0.4425 + 1.18·(t−2.2)` for t≥2.2. Added stride projections: at t=4, 6, 7.5, 8.5, 9.5, 10 the body x is ≈2.57, 4.93, 6.70, 7.88, 9.06, 9.65 m.
- **Anticipation / easing:** idle scan + manipulator gesture 0.10–1.25 s; body crouch 1.45–2.2 s; thigh/shoulder arms begin rotating as feet lift; first pair lifts at t=2.2; touchdown at2.45; pair B lift2.475; landing2.725; repeating cleanly with overlap gaps. Body bob and armature micro rotation are windowed so nothing pops.
- **Actuators:** bearing rotors spin continuously; piston slide extends/retracts with gait phase; cables sway; sensor nods/tracks; manipulator arms carry sway counter-phase R/L.

### Camera choreography (`arachnid.blend`, frames 0–240)
- **Lens/base rig:** 70 mm full-frame, sensor width 36 mm, camera bearing ≈30° off the robot front toward world −Y; camera at frame 0 is `(6.826, −3.941, 2.66) m`, aiming at `CTL_Cam_Target=(0,0,0.40)` (target z lowered to centre the full hero vertically). Distance 8.2 m, elevation 16°, DOF f/6.3 focused on the moving target empty.
- **Pan:** `CTL_Cam_Target` starts at x=0.0; camera pans gently to follow the robot: acceleration from1.2 s to 2.3 s, cruise until4.333 s, then decelerates to zero pan speed at **t=6.0 s** (target x=4.10 m). From6.0→8.5 s it eases back only **0.10 m** to x=4.00 (a subtle reframe to hold the studio composition while the robot continues walking); then it is static.
- Camera object and light rig (`CTL_LightRig` + all 6 softboxes) share the tracked target motion x, so studio illumination follows the frame during the pan; floor and backdrop stay seamless.
- No zoom, no fade, no robot stop; the robot crosses the right border only by locomotion. With the target easing only 10 cm during the exit, the robot physically clears the frame.

### Framing / exit telemetry (world vertices projected with `world_to_camera_view`)
| Time | Frame | NDC x range | NDC y range | Rig geometry inside frame |
|---|---:|---|---|---|
| 0.0–6.0 s | 0–144 | e.g. hero 0.141–0.849; t6 0.205–0.932 | hero 0.131–0.878; t6 0.031–0.861 | **100.0% visible** (no cropping) |
| 6.0 s | 144 | 0.205–0.932 | 0.031–0.861 | **100%** |
| 7.0 s | 168 | 0.326–1.153 | −0.238–0.814 | 67.7% |
| 7.5 s | 180 | 0.399–1.331 | −0.428–0.752 | 38.8% |
| 8.0 s | 192 | 0.489–1.552 | −0.672–0.645 | 24.0% |
| 8.5 s | 204 | 0.601–1.822 | −0.980–0.562 | **8.6%** (rear-right crescent tail exiting at right border) |
| 9.0 s | 216 | 0.738–2.162 | −1.245–0.521 | 2.1% |
| 9.5 s | 228 | 0.905–2.601 | −1.679–0.488 | **0.0%** (robot completely out of frame) |
| 10.0 s | 240 | 1.118–3.184 | −2.353–0.400 | **0.0%** (empty studio hold) |

The hero still at frame 0 occupies **70.8% of frame width and 74.7% of frame height**, centred at (0.495, 0.506) with margins, 100% of vertices inside NDC. The robot exits during the 6→9.5 s window with the last trailing shell leaving between8.5 and9.5 s; frames 228–240 are empty warm studio gradient with soft floor lighting. No fade.

**Blend frames are 0–240 inclusive at 24 fps** (`frame_start=0`, `frame_end=240`, 241 rendered frames ≈10.04 s). The DSH Studio project uses its required minimum frameStart=1 → frames1–241, with the identical timeline shifted by one (`t=(f−1)/24`); DSH QC/contact sheets were run on that 1–241 range. The delivered MP4 and `arachnid.blend` use the requested 0–240 range.

---

## 6. Material passes (delivered in this order)

| Pass | Materials | Key settings / intent |
|---|---|---|
| 0. Clay audit / blockers | DSH `clayMode=true` neutral clay override; code also defines unassigned `MAT_Clay_Reference` (warm neutral 0.62/0.55/0.48, rough 0.62) for the pass-0 palette probe | DSH clay contact sheet 100/A verifies silhouette/proportions before color pass |
| 1. Dark mechanics | `MAT_Gunmetal_Dark` (metallic1, base0.085/0.095/0.12, rough0.38–0.50, aniso0.35); `MAT_Gunmetal_Satin` (metallic1, base0.20/0.22/0.26, rough0.28–0.40, aniso0.45) | Actuators, linkages, hubs, inner sleeves; cooling of metallic reflections to avoid chrome toy look |
| 2. Orange satin armor | `MAT_Orange_Armor_Main` base0.88/0.135/0.010, rough0.27–0.39, coat0.36/0.12; `_Light` base0.96/0.18/0.015, rough0.24–0.34, coat0.45; `_Deep` base0.50/0.08/0.009, rough0.32–0.44; `MAT_Orange_Trim_Gloss` base0.98/0.22/0.018, rough0.18–0.26, coat0.60 | Saturated industrial orange; slight orange-peel bump mapped into Coat Normal; deep-orange base exposed as precise seams between raised panels |
| 3. Graphite stripe / inserts | `MAT_Graphite_Stripe` base0.014/0.016/0.020, rough0.25–0.35, coat0.32, micro-weave bump; `MAT_Graphite_Insert` base0.022/0.025/0.030, rough0.42–0.55, coat0.08 | Front-to-rear black crown stripe, faceplate, vents, hatches, gaskets, hub graphite rings |
| 4. Brushed metal | `MAT_Steel_Turned` metallic1, base0.42/0.45/0.49, rough0.22–0.34, anisotropic0.65; `MAT_Titanium_Brushed` metallic1, base0.82/0.84/0.88, rough0.24–0.34, anisotropic0.25 | Turned rings, brushed pistons/struts, bolts, collars; final pass brightened rods so they catch studio highlights |
| 5. Optics | `MAT_Optic_Glass` tinted base0.022/0.034/0.042, IOR1.52, rough0.065, coat0.92, coat-rough0.02 | Coated dark-glass auxiliary lens domes and main-eye dark-glass lip; high glossy reflection without noisy refractive caustics |
| 6. Emissives (restrained) | `MAT_Emit_Amber` emit(1.0,0.20,0.020)×3.0; `MAT_Emit_Amber_Hot` emit(1.0,0.31,0.040)×2.6; `MAT_Eye_Core` radial EASE ColorRamp center(1.0,0.38,0.025)→mid(1.0,0.18,0.012)→edge(0.90,0.08,0.003)→outer(0.35,0.015,0.0005), Emission Strength 1.55 | Hub C-arcs, rotor marks, eye core, auxiliary emitters, status ticks, shin/foot slits; amber warmth without blown white core; compositor adds subtle halo |
| 7. Studio floor / roughness tuning | `MAT_Studio_Floor` radial beige-orange ColorRamp over 28 m, roughness map 0.27→0.62 over 14 m, IOR1.45, spec0.5, coat0.22/rough0.16 | Semi-matte reflective near subject; matte warm falloff towards backdrop; subtle contact shadows; no mirror-like floor |

Material transition evidence: `workflow/03_lighting_scale_v1.png`, `04_dark_metal_material_pass_v2.png`, `05_final_roughness_emissive_tune_v3.png`, plus DSH clay and studio sheets.

---

## 7. Studio lighting rig & lookdev

All lights are `AREA` rectangles parented to `CTL_LightRig` and aimed at `CTL_Cam_Target` by TRACK_TO; the rig follows the camera target x so the subject stays lit during the pan. World ambient is a warm dark background `(0.09, 0.060, 0.038)` at strength0.22.

| Light | Relative position (x,y,z m) | Energy | Colour (RGB) | Size x × y (m) | Spread | Role |
|---|---:|---:|---|---:|---:|---|
| `LGT_Key_Softbox` | (−3.75, −3.10, 4.35) | 300 W | (1.0, 0.82, 0.62) | 4.2 × 2.8 | 170° | Large warm camera-left key, soft directional shadows |
| `LGT_Fill_Softbox` | (4.45, −2.20, 2.90) | 115 W | (0.85, 0.90, 1.0) | 3.4 × 2.4 | 175° | Cool-neutral camera-right fill, keeps shadow side readable |
| `LGT_Rim_Amber_Back` | (−1.65, 4.15, 3.55) | 320 W | (1.0, 0.48, 0.20) | 2.4 × 1.3 | 72° | Amber rim separation on armor edges, warm backdrop glow |
| `LGT_Rim_Warm_Back` | (1.45, 4.45, 3.45) | 135 W | (1.0, 0.75, 0.50) | 2.4 × 1.4 | 82° | Secondary warm rim, catches orange trim |
| `LGT_Top_Strip` | (0.0, 0.25, 6.0) | 70 W | (1.0, 0.90, 0.80) | 4.8 × 3.2 | 150° | Broad overhead satin highlight control |
| `LGT_Floor_Warm_Wash` | (−2.30, 6.10, 4.60) | 170 W | (1.0, 0.55, 0.28) | 7.0 × 4.2 | 118° | Amber gradient wash across seamless floor/backdrop |

Lookdev: **AgX / High Contrast**, exposure **−0.25 EV**, sRGB display, gamma1.0, White Balance default, no look HDRI (procedural only). Compositor node group `ARACHNID_Compositor`: Render Layers → Glare (Fog Glow, High quality, threshold1.10, strength0.22, size0.45, saturation0.85) → NodeGroupOutput; subtle bloom on eye/hub arcs. Render pipeline: Cycles GPU METAL (Apple M5 Pro), 96 samples, adaptive threshold0.015, OIDN denoise `RGB_ALBEDO_NORMAL`, denoising GPU, max bounces6, glossy4, diffuse3, sample clamp indirect10. EEVEE preview: `BLENDER_EEVEE`, TAA32, raytracing on, shadows on with shadow rays2 and step count8. DOF f/6.3 with focus on `CTL_Cam_Target`.

---

## 8. QC, defects found and fixes

### Automated QC
- **DSH QC-3D final (executed on rev 11, then checkpointed as rev 12): score 100 / Grade A, zero issues** on 528 objects. Earlier iteration at rev5 returned **score 82 / Grade B** with four `FLAT_UNBEVELED_PRIMITIVE` warnings on `GEO_Leg_{FL,FR,RL,RR}_FootFasteners`; fixed by globally adding a 1.5 mm edge chamfer and smooth shading to `add_bolts()` (all fasteners now chamfered); re-QC = **100/A, issues []**. DSH studio and clay contact sheets both QC-3D 100/A.
- **Local geometry/rig QC (`qc_summary.json`):** 170,404 triangles; no below-floor geometry (0.000 m min across sampled frames); IK error 2 µm; foot orientation error 0 rad; planted slide 0 m; min 2 planted feet; zero time with 0 planted feet; full hero in frame (100%); robot visible 100% through t=6, 8.6% at8.5, 0% at9.5 and10.

### Notable defects discovered during iteration and concrete fixes
1. **Control-point algebra bug:** crescent and armor control points incorrectly used `(S+E)*0.82` instead of `S+(E-S)*0.82` and similar for shin/manipulator points. Fixed to true interpolation; extents dropped from an invalid y≈±2.1 m / z1.7 m to y=±1.307 m, z=1.241 m.
2. **Skinned meshes not following the animated armature object:** armature modifiers deformed in armature space while object-level rig translation/rotation wasn't carried by the mesh objects, causing foot pads to dip below Z=0 and rotors to detach. Fixed by parenting all skinned meshes to `RIG_Arachnid` (with identity parent inverse) while keeping rigid 100% weights; IK tail then lands on world targets and contact pads stay exactly on the floor.
3. **Floor penetration by front manipulators:** initial low manipulator chain + body crouch/bob produced min Z as low as **−0.0305 m** (FingerB2 at t7) and −0.0064 m at t2. Fixed by raising the entire manipulator chain by 7 cm (shoulder z0.50 → palm z0.18 → fingertips z0.096–0.115), adding a visible wrist stem/collar, and retaining mild bend amplitudes. Result: min Z=0.000 at all sampled frames. No contact or deformation artifacts.
4. **Hero framing cropped bottom / too large:** initial aim at z0.60,d7.2 produced NDC y min −0.031 (foot cut) and 82% width. Adjusted camera to 70 mm, d=8.2 m, target z=0.40, bearing≈30° from front; final NDC x0.141–0.849 (70.8% width), y0.131–0.878 (74.7%), 100% in frame with margins.
5. **Exit incomplete by 9.5 s:** at the first camera/gait settings, 3.5% of trailing geometry remained in frame at9.5 s and 0.6% at10 s. Fixed via paced diagonal gait v=1.18 m/s, stride0.649 m/period0.55 s, camera pan slowdown to zero at6.0 s plus 0.10 m ease-back to x=4.00, leaving the robot to walk beyond the frame. Result: visibility 0.0% at frame228 (t9.5) and frame240 (t10).
6. **Foot orientation target bug:** initial copy-rotation/foot target quaternion comparisons were debugged; final max foot-orientation error=0 and no foot pad dips; stance quaternions saved from rest bone orientation.
7. **Emissive eye all white / opaque center:** initial solid inner bezel occluded the emission disc and emission was clipped to cream. Replaced opaque bezel with open machined iris lip, darkened outer rings, retuned radial emission to warm orange/amber center with strength1.55, lowered exposure −0.25; hub arcs enlarged and warmed; final eye shows amber/gold core and orange halo, aux optics small warm pupils.
8. **Dull chrome hub faces:** changed hub rotor plate to Gunmetal_Dark, rotor spokes/titanium ring choices to Gunmetal_Satin, reduced steel retainer tube thickness, raised amber C-arc radius/tube; hub now reads as dark machined bearing with restrained amber C-arc, not a chrome propeller.
9. **Wrist/palm discontinuity:** added `WristStem` tube and collar, raised palm; manipulators now visibly connect forearm→stem→palm→digits in closeups.
10. **Over-glossy pale armor / weak brushed metal:** iterated coat weight/roughness, darkened graphite and gunmetal passes, warmed lighting; final material pass brightened `Titanium_Brushed` to base0.82/0.84/0.88 and reduced anisotropy to0.25 so piston shafts/bolts catch highlights.
11. **DSH beauty job stall (operational):** the DSH `preview_still` beauty job ran ~2 min 38 s and stalled at 94% after its file-write stage; it was cancelled with no registered artifact. Final Cycles hero still and beauty animation frames were then rendered through the local headless Blender CLI using the same saved scene and settings. DSH QC, checkpoints and both contact sheets are intact; project remains at final revision12, last QC-3D 100/A at rev11.
12. **DSH script ingestion truncation:** the first DSH upload captured only the first 51,173 chars because the source was read under a 2000-line cap; that headless run returned `EMPTY_SCENE` score 5/D. Fixed by re-reading every module in line-range chunks and uploading the full 115,527-char `dsh_arachnid_custom.py`; rerun QC moved to 82/B and, after the chamfer fix, to 100/A.

**No unresolved error findings in final DSH QC. Limits checked:** zero interpenetration/tearing of skinned parts, every hero object has assigned PBR material, no bare-clay faces in final renders, no floating geometry (zipped to floor), no magenta textures, no environment props, subtle bloom not blown out.

---

## 9. Visible workflow evidence (build order 01–21)

| Step | Implementation / proof |
|---|---|
| 01 rounded body blocking | `build_dome`: parametric top-cap ellipsoid (RX0.62, RY0.70, RZ0.42, φ max120°, 76×32 rings), shared vertex scan + clay sheet; first preview `workflow/02` |
| 02 black central stripe | `build_stripe`: continuous lofted graphite superellipse band from front φ83° over crown to rear φ−124°, width0.108–0.144m, raised along dome normal; `GEO_Dome_BlackStripe` |
| 03 side mechanical housings | `build_hub`: stepped Gunmetal housing, orange collar, machined ring bearings, bolts, rotor plate/spokes/mark, amber C-arc, side tick; hub closeups `workflow/08` + final `detail/02` |
| 04 sensor head | `build_sensor`: orange ellipsoid cowl, orange brows/crown, graphite faceplate, main 6-ring eye assembly + radial glow lens, 2 aux optics, vents, seam bolts, status bar; final `detail/01` |
| 05 lower chassis/underbody | `build_chassis`: dark ellipsoid hull, spine rail, belly orange rail, ribs, manifold, 3 solenoids, 2 belly servo bearings, gimbal block/rings, rear orange cowl/hatch/U-chevron, support rods, bracket |
| 06 first walking leg | `build_walk_leg('FR')`: crescent main/overwing/tip leaf, 3 graphite seams, 2 inset vents+slats+ticks, bolts, core, sleeve/rod, elbow bearing, shin assembly, foot |
| 07 remaining walking legs | loop over FG/FL/RR/RL in `build_all_limbs`; final DSH QC/rig counts legs ×4, 2 mirrored with ±Y stance |
| 08 front manipulators | `build_manipulator('R'/'L')`: shoulder bearings, layered arm/forearm armor, elbow/wrist joints, wrist stem, palm, 3 articulated digits with 5 FK phalanx bones+thumb; final `detail/04` |
| 09 joints/pivots | Hub bearings, elbow bearing rings+amber arcs, ankle bearings, manip shoulder/elbow/wrist, rotor bone; pole/pivot scan documented |
| 10 pistons/mechanical supports | Piston sleeve+brushed titanium rod+collars, upper/lower core links, strut rods, knuckles, belly support rods, solenoids |
| 11 feet | Pointed Gunmetal foot core, narrowed orange toe cap, graphite toe guard + amber slit, rubber pad at Z0, ankle bearing + amber arc, toe fasteners |
| 12 secondary paneling | Raised dome flank panels, 2 crown rails, crescent overwing/tip leaf, shin overplate, manip overplates, hub collars; seams are exposed Orange_Deep base |
| 13 vents/hatches | 4 dome vents with graphite recesses + gunmetal slats + amber ticks; 4 dome hatches with graphite gasket, orange cover, 4 brushed bolts; sensor vents; rear hatch |
| 14 cables/hoses | 4 ribbed service loops (front R/L, rear R/L) with rolled steel couplings; 2 dangling corrugated cable bones; 2 ribbed sensor harness loops with boot clamps |
| 15 fine hard-surface details | Chamfered hex fasteners on dome/hubs/hatches/crescent/shin/foot; seam curves; bezel rings; iris lip; bolts; amber ticks/slits; micro-bevels on all boxes; smooth+sharp normals |
| 16 materials | 8 passes in `build_materials()`: clay → gunmetal → orange → graphite → brushed metal → optics → emissives → floor/roughness; evidence `workflow/03–05`, DSH sheets |
| 17 emissive lights | Hub C-arcs, rotor marks, eye radial core, aux pupils, amber status bars, face status, shin/foot/forearm slits, rear U-chevron; restrained strengths and Fog Glow |
| 18 rig | 40-bone armature, 4 IK chains, 4 CopyRotation foot targets, 16 FK manip bones, piston/cable/rotor/sensor bones; `build_armature`, all meshes 100% weighted per bone and parented to rig |
| 19 walk cycle | 241 frame keyed gait as described; IK targets world-planted; validation numbers in section4/5 |
| 20 studio lighting | Floor +6 areas + world + 70 mm camera + DOF + AgX + compositor; progressive probes in `checks/energy_*`, `test_v*`, `workflow/03–10`; DSH studio contact sheet |
| 21 final animation | `arachnid_walk_preview_960x540.mp4` (241 frames/24fps/960×540 EEVEE studio), 5 Cycles 1920×1080 beauty frames, hero still, final contact sheet; hold frames228–240 empty |

### Evidence strip in `spider_run/workflow/`
- `01_clay_contact_sheet.png` — DSH neutral clay 4-view silhouette QC (100/A, before color pass; 644×516 output).
- `02_first_geometry_rig_preview.png` — first full PBR/rig integrated Cycles preview (over-bright baseline before lighting/metal tuning).
- `03_lighting_scale_v1.png` — reduced 300 W/115 W key/fill lighting probe with first framing trial.
- `04_dark_metal_material_pass_v2.png` — dark gunmetal / graphite / orange retune under High Contrast AgX.
- `05_final_roughness_emissive_tune_v3.png` — exposure −0.15 + coat/roughness tuning probe.
- `06_first_eevee_walk_preview_f144.png` — early EEVEE walk preview at t6, first leg articulation check.
- `07_iteration_eye_closeup.png`, `08_iteration_hub_closeup.png` — pre-final eye/hub fix inspection.
- `09_pre_final_cycles_preview.png` — pre-final Cycles preview after crescent flattening and eye ring darkening.
- `10_dsh_studio_contact_sheet.png` — DSH studio 4-view color QC sheet.

---

## 10. Renders & reproducibility

### Render specs actually used
- **Hero still:** Cycles GPU METAL, 1920×1080, 96 spp adaptive threshold0.015, OIDN denoise, AgX High Contrast, exposure −0.25, compositor Fog Glow, 25.68 s wall-clock for final pass. Output PNG 2.1 MB.
- **Animation preview:** 241 frames 0–240 @24 fps, EEVEE (`BLENDER_EEVEE`) at 960×540, 32 TAA samples, raytracing on, shadow rays2/step8, exposure −0.25, compositor active; final re-render took **140.8 s** (job log `PREVIEW_DONE 140.8 frames 241`). Output frame sequence + H264/yuv420p MP4; decoder verified 241 frames at24 fps, source 960×540, duration10.04 s, file 2,396,301 bytes (2.3 MB).
- **Beauty animation frames:** frames 48, 96, 144, 180, 204 rendered at 1920×1080 with Cycles GPU 96 spp adaptive/OIDN/AgX, exposure −0.25; all from the same saved scene and animation settings. Total **120.3 s** (26.71 s, 27.23 s, 26.85 s, 22.15 s, 17.35 s). Outputs: `anim_beauty_f0048.png` 2.23 MB, `f0096.png` 2.21 MB, `f0144.png` 2.29 MB, `f0180.png` 2.00 MB, `f0204.png` 1.67 MB.
- **Curated QC sheet:** four EEVEE studio tiles (960×540 each) at frame0: hero camera, 70 mm front elevation (d7.6,el~15°), rear 3/4 (d~8.4,el16°), top plan camera 10 m above rolled 90°; composited with PIL into 1920×1080 with 4 labels; all tiles background warm studio floor only.

### Reproduce from scratch
```bash
cd '/Users/yang/Downloads/blender测试'
# 1) build scene, rig, animation, studio, save blend + QC JSON
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/arachnid_build.py
# 2) final 1920x1080 Cycles hero still
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/render_final_still.py
# 3) 10s EEVEE preview PNG sequence (241 frames) + MP4 encode
/Applications/Blender.app/Contents/MacOS/Blender --background spider_run/arachnid.blend --python spider_run/scripts/render_animation_preview.py
python3 spider_run/scripts/encode_preview_video.py
# 4) five final-quality 1920x1080 Cycles animation frames
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/render_beauty_frames.py
# 5) curated 4-view QC contact sheet
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python spider_run/scripts/render_contact_tiles.py
python3 spider_run/scripts/compose_contact_sheet.py
```
DSH single-script variant: `arachnid_custom.py` is the concatenation of the six modules plus entrypoint for Blender Studio; it sets `F_BASE=scene.frame_start` (project=1) and animates frames1–241; persisted at script rev11, validated safe (115,527 chars), QC-3D 100/A; final checkpoint rev12. Standalone `.blend`/MP4 use frames0–240 as required.

### Timings, tool calls / cost
- **Wall clock for this production turn:** started 2026-12-19 22:15 +08:00, deliverables finalized at 23:44 +08:00 ≈ **1 h 28 min** total (including lookdev iterations and DSH jobs).
- Measured sub-times: procedural build+rig+animation+QC ≈ **3.2 s**; hero still (final material) **25.7 s**; preview animation 241 EEVEE frames **140.8 s**; encode **~1 s**; curated contact sheet tiles **1.9 s**; beauty animation frames **120.3 s**; DSH scan/build per rev **~4 s**; DSH contact sheet studio **~8–12 s**; DSH beauty job ran ~2 min 38 s before stall/cancel.
- **Tool calls:** roughly 100+ local bash/PTC calls across inspection, build, QC probes and render jobs; DSH calls: 1 project create, 6 script updates, 2 field (lookdev) updates, 2 explicit checkpoint saves, 3 contact_sheet jobs (clay draft, studio x2), 5 run_headless QC passes (diagnostic truncated run, 82/B, then 100/A x3), 1 preview_still beauty attempt (cancelled), workflow history fetches. No paid API cost was exposed by this harness; all rendering was local GPU/CPU.

---

## 11. Limitations / honest notes
1. **Fidelity gap (most important):** the silhouette, palette, six-limb layout, shoulder bearings, sensor cluster and piston logic match the brief, but the crescent upper-leg shells are smooth lofted convex pods with layered raised plates and graphite seams rather than entirely flat CNC blade panels as in the reference board; the surface language is therefore somewhat softer/rounder than the hero reference. The sensor cowl is also a little more compact relative to the dome than in the reference.
2. **Front manipulators** are smaller and more compact than the reference's long claw-like appendages; they are articulated (FK) and mechanically connected, but occupy less visual mass than the walking legs as requested.
3. **Trailing exit geometry:** at t8.5 s only 8.6% of rigged vertices (rear-right crescent tail) remain at the right edge; the robot is otherwise mostly out earlier (t7.5 38.8%). The last sliver clears over 8.5–9.5 s, matching the requested exit window but meaning the robot is already half gone by8 s; this is a pacing compromise from the camera-stop design.
4. **DSH beauty pipeline stall:** the DSH `preview_still` quality=beauty job hung after its file-write stage (progress94%) and was cancelled; final high-res Cycles renders were therefore produced through local headless Blender, not DSH. DSH QC (100/A), checkpoints and EEVEE contact sheets remain valid; DSH project camera/script uses frames1–241 due the tool's `frameStart≥1` constraint vs the delivered .blend/MP4 frames0–240.
5. **Render-engine color delta:** Cycles and EEVEE interpret the same PBR/AgX settings differently; the EEVEE animation preview/contact sheet has a richer, darker orange and glow, while Cycles hero/beauty frames are brighter/warmer with a paler gold eye core. Both are acceptable; if a single uniform look across still and video is mandatory, a full 241-frame Cycles pass (estimated ~10–20 min at1920; ~1.5–2.5 min at960) would be needed.
6. **No environment assets used:** all geometry and shaders are procedural bpy/bmesh; no network, no downloaded textures/models. The compositor is procedural Fog Glow; no HDRI lighting.

**Bottom line:** ARACHNID is delivered as a real, reproducible, inspectable Blender production: 170k-triangle hard-surface rigged machine, robust IK/FK gait with micro-meter contact accuracy, clean metric grounding, premium warm studio hero render, curated 4-view QC sheet, and a 10-second 24 fps walk-out film whose last frame is an empty studio with no fade.
