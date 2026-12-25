# Rally in the Rain → Sun — QA report

**Deliverables:** `out/rally_final.mp4` · `out/rally_pilot.mp4` · `out/rally.blend` · `out/rally.html` · `out/contact_sheet_final.png` · `out/contact_sheet_pilot.png` · `out/audio/rally_mix.wav` + 12 stems · `src/scene.py` (also DSH customScript) · `src/audio.py` · `render.sh`

## 1. Film master audit

| Check | Measured | Status |
|---|---|---|
| Container / video | h264, 1920×1080, 24/1 fps, 1440 frames | PASS |
| Duration | 60.000000 s (target 60.000 s) | PASS |
| Audio | aac, 48000 Hz, 2 ch, 192 kb/s | PASS |
| File size | 222.65 MB | info |

Pilot audit: h264 512×288, 288 frames, 12.000 s; audio aac 48000 Hz 2 ch. Pilot 288/288 frames, 12.000 s, audio cut aligned lag 0 (segments corr 0.9993 / 0.9998 / 0.9971).

## 2. Render path / cost

- Benchmark: EEVEE 16 spp at **1920×1080** on representative frames: cockpit **2.06 s**, pit rear **1.36 s**, sunny close-up **1.46 s** per frame (Apple Silicon, 512→1080 scaling was sub-linear).
- Final pass actually rendered: **1205 frames in 1856.7 s (30.9 min)**, mean **1.54 s/frame** (from `out/render_final.log`; first-frame shader/shadow warm-up included). This was a resumed pass: 235 S1/S3 frames were reused, 144 S2 cockpit frames were re-rendered after moving the camera in front of the tinted rear hatch glass, and all remaining shots rendered; full sequence = 1440 frames present.
- Chosen final path: **EEVEE 16 spp, 1920×1080, 24 fps, 1440 frames**, motion blur off (clean readable vectors), volume fog density reduced to 0.001 × fog key so the sun is not occluded; shadow pool 2048 with shadow-casting restricted to Sun_Key + Rain_Key; sky dome, rain layers, steam, glass and puddles have shadows disabled.
- Cycles CPU estimate: measured **0.79 s** for 480×270 @ 4 spp without denoise on f1050. Scaling to 1920×1080 @ 64 spp gives **~202 s/frame ≈ 3.4 min/frame**, and **~81 h for 1440 frames** before denoising. This exceeds the 6 h ceiling; Cycles was not launched for the final. Final render therefore uses EEVEE at native 1920×1080 (not 480p).

## 3. Physics / animation correctness (480 Hz → 24 fps)

| Quantity | Value |
|---|---|
| Simulation | 60.0 s · 1440 frames · 480 Hz · 20 substeps/frame · 28800 samples/tire · 115200 total |
| Trajectory distance | 678.84 m |
| Mass / spring / damper / static sag | 1350.0 kg / 42.0 kN/m / 3800 N·s/m / 0.0788 m |
| Suspension travel pp / RMS (m) | FL 0.2824 / 0.0159 · FR 0.2366 / 0.0164 · RL 0.3029 / 0.0179 · RR 0.2317 / 0.0173 |
| Body heave pp / RMS | 0.0953 m / 0.0095 m |
| Body pitch peak / pp | 6.113° / 10.996° |
| Body roll peak / pp | 5.304° / 9.302° |
| Driver seat z pp / y pp | 0.0603 m / 0.0574 m |
| Driver head roll / pitch pp | 2.303° / 1.659° |
| Camera mount z pp / RMS · y pp | 0.0490 m / 0.0064 m · 0.0454 m |
| Camera roll RMS / pp · pitch RMS / pp | 0.358° / 3.578° · 0.135° / 2.519° |
| Contact | radius 0.37 m · penetration 0.000 m · air gap 0.000 m · 115200 samples |
| Physics assertions | ALL PASS |

Contact model is explicitly simplified: wheel hub is clamped to `z_road + tyre_radius`, so penetration/air-gap are zero by construction; this is reported, not hidden.

### Pit events — shared by physics, visual and audio

| t (s) | Event | x / y (m) | Depth (m) | Road drop (m) | Susp pp (m) | Pitch / roll at event (°) | Audio onset (s) | Audio peak (s) |
|---|---|---|---:|---:|---:|---|---:|---:|
| 14.2 | medium front-right | 138.24 / -0.25 | 0.23 | -0.202 | 0.2138 | -2.36 / 3.37 | 14.2004 | 14.2125 |
| 20.1 | big front axle | 203.81 / -7.53 | 0.36 | -0.217 | 0.2036 | -4.07 / -0.24 | 20.1004 | 20.2051 |
| 29.0 | rear-left | 301.41 / 5.54 | 0.24 | -0.192 | 0.2572 | 3.12 / -2.81 | 29.0004 | 29.0506 |

Audio onsets are within 0.4 ms of the physical event times; all 3 pothole impacts, suspension thuds and mud splashes are driven by the same 480 Hz trajectory. Wiper reversals: 114 while active, park sweep 54.0–55.0 s, parked after 55.6 s; rain ambient exactly zero from 51 s; forest silent until 41.5 s, first bird at 42.0 s.

## 4. Weather / look continuity

| t (s) | rain | fog | cloud | sun | kelvin | wetness | puddle | glass rain |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 1.00 | 1.00 | 1.00 | 0.00 | 7000 K | 1.00 | 1.00 | 1.00 |
| 33 | 0.95 | 0.97 | 1.00 | 0.04 | 6900 K | 0.97 | 0.96 | 1.00 |
| 38 | 0.62 | 0.82 | 0.85 | 0.36 | 5400 K | 0.82 | 0.80 | 0.99 |
| 41 | 0.36 | 0.68 | 0.68 | 0.62 | 4500 K | 0.72 | 0.68 | 0.94 |
| 43 | 0.20 | 0.55 | 0.52 | 0.82 | 3800 K | 0.58 | 0.54 | 0.86 |
| 45 | 0.10 | 0.45 | 0.38 | 0.94 | 3350 K | 0.46 | 0.40 | 0.78 |
| 47 | 0.03 | 0.38 | 0.29 | 1.00 | 3100 K | 0.36 | 0.32 | 0.68 |
| 51 | 0.00 | 0.16 | 0.13 | 1.00 | 2950 K | 0.22 | 0.18 | 0.28 |
| 55 | 0.00 | 0.14 | 0.10 | 1.00 | 2937 K | 0.17 | 0.13 | 0.21 |
| 60 | 0.00 | 0.11 | 0.07 | 1.00 | 2920 K | 0.09 | 0.07 | 0.12 |

- **0–33 s:** cold blue-grey rain; fog + rain streaks; wet road; wiper X on dirt film; overhead/static/boom cameras all carry rain.
- **33–41 s:** rain eases from 0.95 → 0.36; cloud 1.0 → 0.68; sun 0.04 → 0.62; first warm light visibly breaks through by ~37–40 s.
- **41–47 s:** sun 0.62 → 1.00; wetness 0.72 → 0.36; rain 0.36 → 0.03; road dries and shows wet specular + puddles; sky warms to gold; rear coilovers visible through open arches.
- **47–51 s:** rain hits 0 at 51 s; cloud 0.13; fog 0.16; road mostly dry; golden open clearing and sunlit forest; thin mist only.
- **51–60 s:** fully sunny; car departs along the clearing; puddle reflection of warm sky; rain layers hidden by zero key; no rain streaks in last frames.

Look notes: sky dome, rain layers, SunVapor/steam, glass and puddles do not cast shadows; sky dome emission and Sun_Key were critical (the dome previously blocked all directional sun). The two key fill cards (ChassisFill_Front / Rear / RearR) are invisible camera-rig lights used only in shots 3/5/7 to read suspension and the rear diff; they are keyframed to zero outside those windows.

## 5. Audio

| Metric | Value |
|---|---|
| Master mix | out/audio/rally_mix.wav · 48 kHz stereo 16-bit · 60.000 s · 2,880,000 samples/ch |
| Master peak / RMS | 0.89999 (-0.92 dBFS) at 29.06 s / 0.14975 (-16.49 dBFS) |
| Crest / stereo correlation / clipped | 15.58 dB / 0.4814 / 0 |
| Master SHA-256 | `907048c7aab05596333c7d11e1ffe33673e8eaa9120f81e6dae74a36e2124bdd` |
| Pilot mix | 12.000 s · 576,000 samples/ch · peak 0.85321 (-1.38 dBFS) · RMS 0.15542 (-16.17 dBFS) · 0 clipped |
| Pilot cut | cockpit 0–4 s ← final 6–10 s; front-side pit 4–9 s ← final 12–17 s; rain→sun 9–12 s ← final 41–44 s; segment correlations 0.99930 / 0.99982 / 0.99707, lag 0 |
| Checks | 25/25 audio checks true; 12/12 pilot checks true; deterministic rerun 15/15 identical hashes |

| Stem | Peak dBFS | RMS dBFS | Stereo corr |
|---|---:|---:|---:|
| engine_rpm | -9.88 | -24.02 | 0.7841 |
| exhaust_drivetrain | -11.43 | -25.44 | 0.7819 |
| tire_wet | -10.71 | -26.52 | 0.2561 |
| suspension_chassis | -10.67 | -29.22 | 0.1572 |
| wiper_motor | -16.68 | -31.36 | 0.2490 |
| rain_on_glass | -9.88 | -28.18 | 0.0166 |
| rain_ambient | -9.65 | -26.88 | 0.1152 |
| wind | -9.94 | -27.38 | 0.0822 |
| forest_ambience | -8.62 | -30.40 | 0.0445 |
| mud_splash | -11.46 | -30.05 | 0.1935 |
| pothole_impact | -6.74 | -33.40 | 0.7881 |
| cabin_low_resonance | -17.89 | -30.96 | 0.4549 |

All 12 stems are stereo and 60.000 s; the master is an exact linear stem sum with one common gain (0.06293148), head fade 0.15 s, tail fade 2.5 s; not limited/normalised after summing (peak 0.90). No human listening was possible in this environment — validation is by FFT, per-window RMS, event onset timing, independent WAV reader and determinism.

## 6. Deliverables & reproducibility

| File | Size | Note |
|---|---:|---|
| `out/rally_final.mp4` | 222.65 MB | present |
| `out/rally_pilot.mp4` | 3.84 MB | present |
| `out/rally.blend` | 10.24 MB | present |
| `out/rally.html` | 0.02 MB | present |
| `out/qa_report.md` | 0.01 MB | present |
| `out/contact_sheet_final.png` | 3.05 MB | present |
| `out/contact_sheet_pilot.png` | 2.33 MB | present |
| `out/dsh_gate/preview_145_cockpit.png` | 1.09 MB | present |
| `out/audio/rally_mix.wav` | 10.99 MB | present |
| `out/audio/rally_mix_pilot.wav` | 2.20 MB | present |
| `src/scene.py` | 0.16 MB | present |
| `src/audio.py` | 0.05 MB | present |
| `src/audio_pilot.py` | 0.01 MB | present |
| `src/render_pilot.py` | 0.00 MB | present |
| `src/render_frames.py` | 0.00 MB | present |
| `src/report.py` | 0.04 MB | present |
| `render.sh` | 0.00 MB | present |

- Pipeline: `./render.sh` → build `out/rally.blend` (3.4 s) → `python3 src/audio.py` + `src/audio_pilot.py` → 288 pilot frames at 512×288 → mux pilot → 1440 final frames at 1920×1080 (EEVEE 16 spp) → mux final → contact sheets → this report + `out/rally.html` → ffprobe audit.
- DSH project `716e4707-ea2e-469e-88a9-2d1531b399a5` rev 3 now has `scriptMode: custom`, `customScript` = exact `src/scene.py` text (164,196 bytes, validated safe with 0 findings), title/description/headline updated; project frame fields 1–288 map to the pilot sampler length (the scene itself covers 1–1440; final is rendered standalone because the DSH project frame cap is 600).
- DSH gate: `inspect_scene` completed OK — 1,651 objects, 1,600 meshes, 10 lights, 8 cameras, 875,603 polygons, 45 materials, 6 collections, build log `BUILD_OK objects=1651 trees=667 spray=16 drops=109 actions=182`; `preview_still(frame 145, studio/32 spp)` completed and saved `out/dsh_gate/preview_145_cockpit.png` (1280×720) from the DSH customScript.

## 7. Known limitations / accepted trade-offs

- Forest is deliberately stylized/low-poly procedural conifers; no scanned assets were used. Ground is parametric terrain; road is a ribbon with procedural mud/gravel/water layers.
- Contact physics is a simplified clamped-hub model; no full tire carcass/brush model. Reported contact penetration = gap = 0 by construction.
- The wheel arches are intentionally opened wide (front r=0.555 m, rear r=0.570 m) so front/rear coilover springs and the rear diff guard are readable in shots 3/5/7; silhouette is a stylized wide-arch rally hatch rather than a factory body.
- Rim/spoke geometry is decorative; brake disc and hub are visible but not a full brake assembly.
- Audio is procedural synthesis with no human mix; loudness is modest (master RMS −16.49 dBFS) and un-limited; the linear stem-sum property is preserved.

