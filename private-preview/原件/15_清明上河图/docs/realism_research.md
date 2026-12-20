# R0 realism research — from game-like render to photographed reality

**Task:** task-14 · Blender 5.3.1 · Apple M5 Pro · 3840×2160 / 24 fps / 1440 frames  
**Status:** research only. This task edited no source or delivery file. Baseline = delivered master and 4K frames at 2026-12-20 13:12. A live source snapshot at ≈16:10 is reported separately because the team is already editing files concurrently.

## 0. What was inspected (evidence base)

Baseline master `delivery/qingming_bianjing_master.blend`: EEVEE, TAA8, 4K, 1–1440, 1113 objects, 1092 meshes, **1,937,012 base polygons**, **176 materials**, 64 images, 0 modifiers, DOF enabled, AgX + Medium High Contrast. Delivery has 1440 PNGs / 60.000 s MP4 (verified by `delivery/final_qa.json`, `logs/final_master_qa.txt`).

A read-only headless probe of the baseline master and code found:

- **Geometry is quads on boxes:** 1,703,491 four-vertex faces + 233,521 triangles; zero modifiers (`ENABLE_BEVEL=False`; the BEVEL modifier had crashed on dense procedural meshes). 931 of 1092 meshes have no UV layer (161 do, mostly signage).
- **Polygon budget is misallocated:** top face counts are `CL_HEMPROPE` 179,768, `TILE_GREY` 114,506, `CER_STONEWARE` 105,252, `MET_BRONZE` 103,498, `VEG_BARK` 98,441, `W_WEATHEREDX` 93,674. All vegetation in the baseline is only **68,787 faces (3.6%)** — ropes, lantern rings, jars and small props consume far more geometry than the architecture, foliage or ground that the camera actually reads.
- **Materials are procedural, not photo-derived:** 143 Principled surface shaders + 33 Principled Volume smoke shaders. The node census is **324 Noise Texture nodes, 161 Bump nodes, 0 Displacement nodes, 0 linked Alpha, no linked subsurface/translucency**. 137 surface shaders have linked Base Color/Roughness/Normal; only 65 materials contain an image texture, and those are signs/awnings/banners — no scanned wood, plaster, tile, earth, stone or soil maps. No general surface has a roughness map, normal map, AO map or dirt decal.
- **Weathering is additive noise only:** `noise_mat` drives albedo from a 1-D noise ramp, roughness from a second noise, bump from two more noises; it has no curvature/AO/contact logic and no moisture gradient. Grain mapping is fixed to world/local axes (`W_*X` vs `W_*Z`), so rotated beams can get grain across their length.
- **Interiors have props, not atmosphere:** shelves/counters and many small goods exist, but 4-level shelves are sparse and the recess behind the bright facade goes black in close-ups; only a few surfaces are truly lit from inside. There is no compositor/warm bounce designed for the interior.
- **Post/atmosphere is unconnected:** `scene.compositing_node_group = None`; `scene.compositor_effects` is empty; `use_pass_combined=True` but `use_pass_mist=False`, `use_pass_z=False`; world `mist_settings = (start 5 m, depth 25 m, QUADRATIC)`; `FOG='ATMOS_MistVolume'` is never instantiated; `setup_render_layers()` is unused in the delivered state. Smoke volumes exist (33 volume shaders), but EEVEE renders volumetric shadows off and 24 vol samples at tile16.
- **Production settings throttle the subtle shading:** EEVEE RT SCREEN, quality 0.15, thickness 0.10, denoise off; Fast GI GLOBAL quality 0.25, distance 2.5, ray count 1, steps 4; shadow resolution scale 0.5, rays 1, steps 4; volumetric shadows off; TAA8; motion blur off. The saved Cycles defaults are CPU, 4096 samples, adaptive 0.01, OIDN, 12 bounces — the probe overrode resolution/samples rather than using those defaults.

### 0.1 Image diagnostics
Quick luminance/saturation checks on downscaled copies (sRGB 8-bit):

| Sample | mean luminance | median | p95 | dark (<0.05) | mean saturation | highlights >0.95 |
|---|---:|---:|---:|---:|---:|---:|
| C4 f530, EEVEE 4K | 0.379 | 0.367 | 0.686 | 3.2% | 0.372 | 0% |
| C6 f840, EEVEE 4K | 0.267 | 0.212 | 0.565 | 2.1% | 0.488 | 0% |
| C7 f1040, EEVEE 4K | 0.465 | 0.604 | 0.689 | 1.0% | 0.302 | 0% |
| C10 f1440, EEVEE 4K | 0.456 | 0.382 | 0.710 | 0.0% | 0.338 | 0% |
| C6 f840, Cycles probe 1080p 16spp | 0.189 | 0.081 | 0.565 | **34.3%** | **0.707** | 0% |
| C5 f675, Cycles probe 1080p 16spp | 0.310 | 0.234 | 0.684 | 20.7% | 0.423 | 0% |

Reading: the EEVEE delivery sits in a narrow, mostly unclipped mid/high band (no highlight >0.95 in these four key frames), with no specular halation and a large flat fill. The Cycles probe is darker and more spatially contrasted, but with the current lights it **crushes C6 interiors** (34% of pixels below 0.05 versus 2.1% in EEVEE) and raises C6 saturation to 0.707 (73% of pixels have saturation >0.5). So Cycles is not a free realism upgrade; it exposes the lack of authored surface/interior information.

### 0.2 Live-source snapshot (concurrent team edits; not in the delivered baseline)
While this research ran, the shared source changed (I did not edit it): `assets/veg/atlas_willow|broadleaf|peach|bamboo|reed|grass.png` were generated; `src/common.py` gained an aging/patina noise overlay in `noise_mat`, `foliage_mat()` with alpha-clipped RGBA cards and DITHERED/HASHED settings, and per-face UV support in `MeshAcc`; `src/landscape.py` now maps leaf quads to 4×4 atlas tiles. These are the right direction. **One integration bug to fix before the build:** `common.py` currently contains two `if n == 'VEG_GRASSBLADE'` branches — the first returns `noise_mat(...)`, so the second atlas branch is unreachable; grass will remain flat quads until the first branch is removed or changed to the other material. No compositor work exists yet. The six 2048² RGBA atlases total ≈35 MB PNG; pack them and check render-load cost (a 1024² fallback is reasonable for background vegetation).

## 1. Diagnosis: why the current frames read as a game/diorama

The look is not caused by one bad setting. Nine reinforcing signals dominate:

1. **CAD-primitive silhouettes.** `MeshAcc.box` produces razor-sharp 6-face cuboids with no chamfer; tubes use 5–10 sides and cylinders 10–16; lanterns, rope coils, railings and ridge caps are torus rings or thin tubes; roof ridge tubes have 8–9 sides. 90% of geometry is quads and no modifiers remain. At C3/C4/C6/C8 the camera sees these primitives at 1–8 m, so raw sharp edges, faceted ropes, nearly paper-thin wood members and uniform right angles read as blockout geometry rather than weathered timber/plaster/stone.
2. **Regularity at every architectural scale.** Shop bays use one module (`bay_w = W/nb`), one eave height (`H+.38`), the same ridge sag sine, identical tile strips, regular rafter spacing, same door/shutter logic, and rows of near-identical houses. Rooflines are straight grids; fields and roads are regular ribbons; C10 shows cloned houses in tidy ranks, like a terrain board. Benes et al.'s user study on procedural architecture finds realism is carried at **different scales** (fine detail and coarser structure both matter) and that unconstrained randomness is unconvincing; conditional, plausible rules are needed [17].
3. **PBR grammar without observed material structure.** The Principled nodes are genuinely PBR-shaped (base colour, roughness, metallic, sheen, coat), but the surface information is a painted noise gradient plus bump. The same brown ramp and bump recipe covers many wood families; plaster is an ochre-noise ramp; stone is a noise ramp; the tile rows share one profile; clay, glaze and cloth rely on synthetic noise. There is no measured albedo/roughness/normal structure, no material-specific response, no true grain direction on rotated members, no repairs, splits, spores, rust bloom or chipped paint layer. Physically based shading papers (Disney/Burley; Unreal's PBR rules) define how to parameterise materials, but the maps and wear masks that make those parameters credible are missing [15][16]. Poliigon's map guide shows why the layers matter: a normal map fakes relief in the shader, displacement changes geometry, AO encodes crevice occlusion, and roughness is usually linear data — not an artistic noise [14].
4. **Weathering is statistically uniform, not usage-driven.** Dirt should sit in crevices, under eaves, at damp plinths, around bolts/seams, and wear should appear on convex contact points [13]. Current code has neither an AO/curvature mask nor a vertical damp/soot rule; grime either does not exist or is the same everywhere. This is why edges look uniformly clean and large surfaces look like one continuous printed texture. Adobe's Dirt and Metal Edge Wear generators exist specifically because dirt collects in occluded concave regions and chips/rust start at convex edges — those are the correct mask sources [13].
5. **Foliage is geometric stationery.** Baseline `leaf_quad` is a single folded quad with a flat material ramp; reeds are triangles, grass is sparse, willows use many 5–7-side tubes but mostly thin leaf quads; there is no alpha silhouette, vein/tear/browning variation, translucency or backlit scattering. A leaf canopy in a photograph is a soft, layered, partially transparent volume; the baseline is cut paper. The alpha atlas and UV work now appearing in source addresses the first half, but layering, translucency and scale distribution still need authoring [11][20].
6. **Ground/environment is a map grid, not a place.** `build_terrain` assigns materials cell-by-cell with a random choice (creating patchwork stripes); terrain height is zero across most of the built area; field furrows are sparse low boxes; there is little leaf litter, mud, puddles, moss seam or understory. C10's horizon is an abrupt gradient/terrain seam, far buildings repeat, and field patterns read like a procedural texture. In a photograph these have multi-scale continuity (micro soil, meso field strips, macro landscape relief) and soften with distance.
7. **Lighting is key + broad fill, with almost no local story.** Sun energy 3.2–5.2 plus world lighting background at strength 0.45 yields readable faces but flattens contrast and keeps shadow areas open. Interiors have only a few emissive windows/candles and little conductive bounce; a close-up interior reads as a bright wall with a black recess and scattered props. No practical warm pool from lamps, no stepped bounce, no volumetric shafts. A light hierarchy should tell the eye where light came from and show occlusion; exposure for AgX is then set per shot.
8. **Renderer approximates the missing shading.** EEVEE is a rasteriser with ray-tracing augmentation; it is deliberately biased toward speed and estimates indirect light through screen-space/depth-buffer and light probes [2][4]. Current P-Balanced settings use a 0.15-quality screen trace, one GI ray/4 steps and a half-resolution shadow map, so contact occlusion and micro-shadowing are weak; EEVEE supports only camera-ray single-scattered volumetrics and volumetric shadows do not darken solids [3][6]. Cycles is a physically based path tracer by design [1], but its probe shows the assets' interiors going black and surfaces still reading flat/noisy; the renderer cannot invent geometry or maps. Cycles is a reference-grade tool, not the current animation fix.
9. **No photographic optics/post; tonal range is compressed.** Camera DOF exists (bokeh64; e.g., C3 50 mm f/2.8, C6 35 mm f/4; per-frame focus distances), but no Mist pass/compositor, no lens glow, no film grain, no vignette, no mild chromatic/lens falloff. 4K edges are uniformly crisp and every depth plane has the same detail density. Photographic realism literature stresses not only adding detail but accounting for what is left out, plus breaking symmetry and adding grime, lens aberrations, halation/flares and grain with purpose [18]; VFX lens specialists warn that blanket bloom/grain/vignette is itself a giveaway unless tied to optics and highlights [19].

**Candid bottom line:** engine and camera work are not the bottleneck. The bottleneck is that detail budget and authoring effort sit in invisible micro-props, while the visible large surfaces are un-chamfered boxes with uniform procedural paint. An EEVEE-only pass will stay game-like unless geometry/material/interior/atmosphere are rebuilt; a Cycles pass will not become photoreal merely by switching engines.

## 2. Fourteen highest-leverage practices (ranked; Must / Should / Optional)

**M1 — MUST · Geometry irregularity + honest silhouettes.** Add controlled variation to bays, posts, roof pitch/sag, ridge length, tile width/spacing, eave overhang, rafter spacing; break the identical-row rhythm in neighbourhood massing and far LOD. Use pre-built chamfered profiles on foreground timber/stone edges (never re-enable the crashing BEVEL modifier globally) and ≥12–24 segments for foreground ropes/columns. Rationale: detail-scale + conditional rules dominate perceived architectural realism [17]; visible solid edges are the strongest CG tell in C4/C6/C8.

**M2 — MUST · Measured PBR maps for hero surfaces.** Use 4–6 image sets (weathered timber/planks, lime/ochre plaster, rammed earth, roof tile, stone paving/soil, optional cloth). Each supplies albedo (sRGB), roughness (Non-Color linear), normal (Non-Color; OpenGL convention for Cycles) and optional height. Use UV grain direction along beams; use scanned structure as the main read and procedural noise only for macro variation. Background shops can keep lighter procedural variants. Rationale: PBR realism depends on material-specific maps; noisy Principled parameters alone are not the same as measured response [14][15][16].

**M3 — MUST · Geometry-driven aging and dirt.** Bake AO + convex-edge/curvature masks for 8–12 hero objects (boats, SunYang block, TenThousand facade, C6 key stalls, city gate) and use them to drive dirt accumulation in crevices/eaves, wear/chips on exposed edges, damp/soot skirts at plinths. For non-heroes use deterministic zone masks (lower 0–0.7 m, under-eave band, waterline) and per-face variant materials. Rationale: Adobe Dirt and Edge Wear generators are built on baked curvature and AO specifically because this distribution is what reads as real wear [13].

**M4 — MUST · Roof tiles, paving and seams as individual entities.** Give each roof strip/tile deterministic variant tint and roughness (avoid a single ramp for the whole slope); offset a few tile rows; remove/break 1–2% of tiles; let ridges sag and end unevenly; add lichen/moss streaks near north-facing eaves and gutters. Give paving slabs 1.5–3 cm real joints, occasional broken slabs, moss/dirt seams, local damp patches. Rationale: per-object material decisions prevent the uniform grid/ribbon read; current roof/tile rows are visibly machine-regular.

**M5 — MUST · Re-allocate polygon budget to what the camera sees.** Replace unseen micro-density (179k rope faces, 103k lantern-ring faces, huge jar tessellation) with coarser hidden LOD, and spend the saved polygons on chamfered hero beams, richer eaves/railing silhouettes and layered foliage cards. Target: add geometry on hero foreground, keep total faces roughly ≤2.5–3M and benchmark time. This is a direct impedance mismatch in the current 1.937M-face scene [from probe].

**M6 — MUST · Interiors as layered, lit still-life.** Build a deliberate depth stack (shadowed back shelf → mid counter → near spills/utensils), mix ≥3 material families (wet ceramic, rough aged wood, metal, coarse cloth), vary placement/scale and add wear traces (crumbs, rings, soot, torn paper, bundling). Add a few warm practical lights/emissive backings in hero shops, not 300+ point lights. Rationale: photo realism lives in omitted/detail asymmetry and plausible grime, and the current Cycles probe proves unassisted interiors crush to black (34.3% < 0.05) [18][13].

**M7 — MUST · Foliage as alpha cards + real canopy layering.** Keep the live atlas direction: every leaf/reed/grass card uses RGBA cutout, UV tile sub-rect, varied sizes/droop, multiple density tiers (canopy + hanging curtains + lower thicket), more grasses/edge tufts and leaf litter. For EEVEE, use alpha hash/dithered cutouts (not solid quads); for Cycles hero stills, thin-leaf translucency/subsurface scattering adds the backlit glow. Rationale: scatter systems and alpha cards produce scale variation; EEVEE material restrictions must be respected; full SSS belongs to Cycles reference stills [11][2][3][20].

**M8 — MUST · Layered ground, not a checkerboard.** Drive terrain materials with smooth coherent masks and geographic logic (water proximity, crop blocks, roads, slope, built edge) instead of per-cell random choices; choose patch sizes 8–25 m, break symmetric stripes; add microrelief, furrows/field ridges, ruts, stones, grass patch edges, small puddles and damp soil. Extend gentle terrain beyond the city; keep C10 horizon soft with haze and varied far LOD. Rationale: multi-scale continuity stops the map-board read; procedural tiling must be driven by place, not a grid.

**M9 — MUST · Depth-based haze + local scattering.** Enable Mist/Z passes and wire a 5.3 compositor group: RLayers.Mist → MapRange → Mix toward shot haze colour; per-shot strength and cool/warm tint; set world mist start/depth per shot. Use a few small principled-noise smoke volumes at hero stalls (physical density field, no world volume); accept EEVEE's single-scattering camera-ray limitation [3][5][6][7]. Rationale: atmospheric perspective is the cheapest global realism cue and fixes the hard horizon, cloned far view and flat sky.

**M10 — MUST · Lighting hierarchy and exposure.** Cut blanket fill relative to key; give one readable sun direction, stronger contact shadows, some bounce, and warm interior pools in C3/C4/C6/C8. Keep exposure per shot with AgX Medium High Contrast; avoid making every shadow region bright. Rationale: a photograph has a luminous hierarchy (bright practicals, shadowed recesses, bounce); flat fill kills form modelling. Tune exposure only after the light graph is right.

**M11 — SHOULD · EEVEE quality bump for hero shots only.** Raise screen-trace precision (0.15 → 0.25–0.35), thickness 0.10 → ~0.15, Fast GI rays 1→2, steps 4→6–8, quality 0.25→0.4–0.5, shadow resolution 0.5→0.75–1.0, rays 2–3, steps 6–8; TAA8→12–16 for closeups. Higher precision increases accuracy but costs time and can shorten tracing distance; denoise can over-blur, so keep raw TAA and A/B [4]. Full-width shots stay closer to P-Balanced.

**M12 — MUST (low effort) · Restrained photographic optics/post.** Keep camera DOF; add Fog Glow/Bloom only for high-luminance emissives and that threshold-coupled; subtle vignette; low-level film grain; optional small lens dispersion (avoid heavy distortion). Haze first, bloom second, grain third; do not blanket-blur. Blender 5.3 Scene Effects provides Film Grain and Vignette assets [7][8]; Glare Fog Glow is more physically motivated than Bloom but costs more, so use Medium quality or Bloom with a real threshold [8]. VFX guidance: effects need cause and restraint [19], and the photorealism book highlights lens/optical imperfections and grain [18].

**M13 — OPTIONAL · True displacement and second-order microgeometry on hero closes.** Use texture-driven displacement only where silhouette or grazing light matters (rope coils, eave ends, chips on hero masonry); elsewhere rely on normal maps + bump. Blender distinguishes bump in the shader from true geometric displacement [10]. Budget this for a handful of hero meshes, not all 104 shops.

**M14 — OPTIONAL (evidence only) · Cycles for 6–10 hero stills, never the 1440-frame animation.** Use 1080p, 32–64 spp, adaptive 0.02, OIDN, bounces 4–6, Metal GPU if verified; render only key interiors/foliage/boat moments to check GI, translucency and volumes against EEVEE. Cycles is the physically based path tracer [1], but measured 1080p 16 spp costs 42.5–46.3 s per frame; it is not viable at 4K for all frames on this budget. Optional low-dose motion blur/lens dispersion if benchmarked and visually justified.

## 3. Concrete implementation notes for the procedural `MeshAcc`/material system

### 3.1 Geometry and data model

- **Use per-face UVs (live `MeshAcc.add(..., uvs=...)` already supports them).** Wrap UV support further to hero geometry: for timber boxes set U along the member's local long axis in metres and V across the section; for tubes use U = arc length in metres, V = circumference; for roof-tile strips use U = along-slope length and V = across-strip; for leaf/reed cards map a padded sub-rectangle from the 4×4 atlas (as new `leaf_quad` does). In the shader, read `Texture Coordinate → UV` for grain/normal maps; keep `Object` coordinates only for macro dirt patches. This fixes wrong grain direction on rotated beams and allows tileable image maps without stretching by box size.
- **Per-face variation without global recolouring.** Add deterministic material variants for busy families (e.g. three `TILE_*`, `PL_WEATHERED_*`, `W_AGE_*` palettes) and select per strip/slab/post with a building-local `rng`. This works identically in EEVEE and Cycles and avoids relying on per-island randomness. Alternatively write a per-face `wear`/`rand` float attribute to the mesh (`mesh.attributes.new(...)`, domain `CORNER` or `FACE`) and read it with an Attribute node; variant materials are the cheaper first step.
- **Pre-built chamfer, not a modifier.** Define `soft_box(center,size,chamfer=.008–.02)` that replaces each of the 8 corners with three inset points on adjacent faces, plus 12 edge chamfer quads and 8 corner triangles (26 faces versus 6). Use `smooth=False` for flat inset faces and handle the chamfer strips explicitly. Keep `ENABLE_BEVEL=False`. Apply only to foreground/hero boxes via a per-object detail-tier flag; background stock uses plain `box`.
- **Segment floors for foreground:** tubes/ropes ≥12 sides at <6 m distance, ≥16 for hero columns, ≥24 for very near curving timber; crown/ridge tubes ≥12; ellipsoids stay at native lathe resolutions. Keep hidden lantern rings at low sides or replace torus rings with cheaper short profiles.
- **Authorship in the current builders:**
  - `architecture_a.add_gable_roof/add_hip_roof/add_skirt_eave`: choose tile variant per strip; jitter strip width ±4–8% and start/end ±2–4 cm; skip/break 1–2% strips near catches; introduce ridge sag/rise and end-cap irregularity per building seed; add moss/soot streak material on strips near lower rows/eaves; randomise eave overhang and a small fascia warping. Do not make every roof alternative — vary by block while preserving historical roof style.
  - `architecture_b.build_shell`: vary `bay_w` ±8–12% and post diameters .13–.17 m, allow post lean/twist of a degree or two, uneven beam heights and occasional missing belt/bracket; add plank joints, knots, nail heads and repair patches to counters/sills; shutters need hinge pins and slight offsets.
  - `architecture_b.fill_shop_interior`: add an `add_interior_cluster()` helper with three depth planes, scattered scale/spacing, spills/crumbs, layered goods, one or two torn/used items, and a damp/soot zone near stove; assign wet glazed ceramics vs dry wood vs metal clearly. Light the recess with a few practicals (2–6 W points, radius .15–.25 m, inner shadow), not one global fill.
  - `landscape.build_terrain`: replace cell-random materials with deterministic masks (river distance, road buffer, block hash, slope noise) and manually defined crop/grass/earth zones; soften transitions with a noise-jittered edge. Add gentle terrain outside the urban corridor and a small set of non-repeating field blocks. `build_stone_paving`: add real slab joints (black/damp mortar strips), occasional cracked/missing slab, moss seams at low edges; avoid perfectly aligned rows in hero plazas.
  - `landscape` vegetation: keep atlas mapping; increase per-clump leaf variation, add a second leaf-size/crown layer, drooping curtains with 2–4 leaves per strand rather than identical repeats, patchy grass concentrated at wall bases, ditch edges, waterline and field borders; add 2–4 small shrub/thicket clusters per field/house block. For C10, replace cloned house rows with 3–5 block variants, rotated layouts and tree pockets; add far-LOD roof/yard silhouettes.

### 3.2 Material graph recipe

Use a **three-layer hybrid** per hero family, and a cheaper two-layer version for background:

1. **Measured base (image maps).** `Texture Coordinate.UV → Image Texture` for albedo (sRGB). Load roughness and normal maps as `Non-Color`; connect through `RGBToBW` (or channel) to Roughness/Normal; if metallic/height maps exist, route them explicitly. Use `Normal Map` for the texture normal, then a small procedural bump only for micro-scale where the map lacks it. Set Principled `IOR` by material (wood ~1.45; ceramics ~1.5–1.6) and `Specular IOR Level` ~0.2–0.4 for wood/earth; metallic 0 for wood/plaster/earth/cloth, ~1.0 only for polished bronze, lower/dielectric for rust and iron. Never leave generic metallic 0.5 on organic surfaces [15][16].
2. **Macro aging overlay (procedural, not tile-like).** Keep the new `noise_mat` patina overlay, but drive it from physical zones: Generated/Object Z ramp for 0–0.8 m damp/soot skirt; an under-eave band mask; a sparse, high-threshold low-frequency noise for blotches/chips; multiply dirt by baked AO where available, otherwise by a geometry zone mask. Make roughness respond with the filth: damp/patina zones raise roughness or add limited wet coat; soot lowers saturation. Avoid a single noise layer affecting every pixel equally.
3. **Geometry-driven distribution.** For hero meshes bake AO + store a convexity/`wear` per-face value (edges/chamfers = high); use both to tint chips/patina and to modulate image-map albedo near dirt. For background, choose generated variant materials and add a few explicit dirt strips/geometry bands instead of baking.

**Starting response envelope (calibrate visually, do not use as absolutes):**

| Family | Roughness | Coat / sheen | Texture / bump | Distribution signature |
|---|---|---|---|---|
| Aged wood, dry structural | .55–.90 | coat 0–.03 | UV-aligned grain + normal; micro bump .15–.35 | knots/splits near ends; darker damp plinth; soot under eaves; occasional repair patch |
| Wood, handled / wet edge | .40–.65 | coat .02–.08 local | same | wear only where touched/damp; never uniform coating |
| Lime/ochre plaster | .70–.95 | 0 | normal + bump .012–.03; chipped ochre sublayer | chips on convex edges, dark raked bottom, soot streaks under eaves |
| Rammed earth / soil | .75–.97 | coat 0; .1–.2 only on wet puddles | coarse bump .02–.04 + pores | water runs, ruts, darker damp zones, moss toward weirs |
| Roof tile | .70–.95 | 0 | bump .02–.04; per-tile tint | moss/lichen 5–12% near eaves/gutters; broken or slid tiles; streak wear below ridge |
| Stone paving / rock | .55–.90 dry; .25–.45 damp | coat 0–.1 at damp patches | image normal + micro bump | dirt in joints, moss in low seams, wear on exposed slab edges |
| Aged cloth / banners | .75–.95 | sheen .20–.35, coat 0 | weave normal map or refined Voronoi/wave weave; no plastic glare | fold wear, repaired tears, weight/sag animation, faded dye |
| Rusted iron / dull bronze | .45–.85 (rust .7–.9) | coat 0–.06 | corrosion normal; limited micro bump | oxidation patches and pitting; metallic reduced in rust; readable edge wear |
| Ceramics / soups / glazes | .10–.35 (glaze), .35–.70 (stoneware), .5–.75 (soup) | coat .15–.35 for glaze/soup | subtle bump | chips at rims, soot on bottoms, wet rings/steam on fresh items |

Additional shader points:

- **Do not stack texture normal + noise bump with conflicting normals.** Feed one normal chain: image normal map (`Normal Map` output) → micro bump (`Bump.Normal` input) if needed. Use bump `Strength` .2–.45 and `Distance` matched to real scale (mm); current .02–.055 bump on coarse noise is visible but not physically calibrated.
- **Data colours:** set roughness/normal/AO images to `Non-Color` before nodes; otherwise 8-bit sRGB will distort roughness. Poliigon notes roughness is linear data and displacement is non-normalised [14]. Pack images after loading; keep hero sets 2K, background 1K, decals 512–1K.
- **Cloth:** current Voronoi+Wave bump creates a readable weave but no actual fibre-scale albedo/normal; replace hero banners with 1K cloth map; keep procedural weave for background. Reduce blanket `sheen=.45` on large plain cloth; use sheen as fibre forward-scatter, not metallic glaze.
- **Volumes:** keep Principled Volume with density = base × radial_falloff × z_falloff × noise; use small bounds (1–3 m tall) and 1–4 hero emitters per shot; avoid world-volume (fills space, blocks light, heavy; manual recommends a mesh volume around the scene) [5]. EEVEE supports single scattering, camera rays only, and volumetric shadows do not darken solid objects; so use compositor Mist for depth and sparse local volumes for wisps [3][6].
- **Texture count and cost:** adding 6 foliage atlases + 4–6 PBR sets (2K albedo/rough/normal for hero; 1K background) + 2–3 grime/decal masks is 20–30 packed images on top of the existing 64. The six 2048² atlases alone are ≈35 MB PNG. Consider 1024² atlases for C10/C1 and 2K only for C3/C6 hero; monitor blend load and worker memory before full 4K.

### 3.3 Compositor/Mist recipe (Blender 5.3-specific; minimally tested on a tiny scene)

The 5.3 compositor API differs from 4.x: there is no `scene.node_tree`, `CompositorNodeMixRGB`, `CompositorNodeMapRange`, or `CompositorNodeComposite`. Use `scene.compositing_node_group`, `CompositorNodeRLayers`, `ShaderNodeMix`/`ShaderNodeMapRange`/`ShaderNodeMath`, and a `NodeGroupOutput` [8]. A minimal probe here confirmed: after `vl.use_pass_mist=True; vl.use_pass_z=True`, `CompositorNodeRLayers` emits `Image, Alpha, Depth, Mist`; a group `RLayers.Image → CompositorNodeGlare('Fog Glow') → NodeGroupOutput` renders; and `scene.compositor_effects.new('Film Grain')` / `new('Vignette')` exists.

```python
vl = scene.view_layers[0]
vl.use_pass_mist = True; vl.use_pass_z = True
scene.world.mist_settings.start = 5.0; scene.world.mist_settings.depth = 80.0; scene.world.mist_settings.falloff = 'QUADRATIC'
ng = bpy.data.node_groups.new('QG_Realism_Post', 'CompositorNodeTree')
ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
rl = ng.nodes.new('CompositorNodeRLayers')
mr = ng.nodes.new('ShaderNodeMapRange')
mr.inputs[0].default_value = 1.0  # Value socket; linked below
mr.inputs[1].default_value = 0.08  # From Min
mr.inputs[2].default_value = 0.92  # From Max
mr.inputs[3].default_value = 0.0   # To Min
mr.inputs[4].default_value = 0.35  # To Max (shot haze alpha)
ng.links.new(rl.outputs['Mist'], mr.inputs[0])
col = ng.nodes.new('ShaderNodeRGB'); col.outputs[0].default_value = (0.42, 0.50, 0.56, 1.0)  # scene-linear tint
mix = ng.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
ng.links.new(mr.outputs[0], mix.inputs[0])   # Factor
ng.links.new(rl.outputs['Image'], mix.inputs[6])  # A (RGBA)
ng.links.new(col.outputs[0], mix.inputs[7])     # B (RGBA)
gl = ng.nodes.new('CompositorNodeGlare'); gl.inputs['Type'].default_value = 'Fog Glow'; gl.inputs['Quality'].default_value = 'Medium'
gl.inputs['Threshold'].default_value = 0.80; gl.inputs['Strength'].default_value = 0.12
ng.links.new(mix.outputs[2], gl.inputs['Image'])
out = ng.nodes.new('NodeGroupOutput'); ng.links.new(gl.outputs['Image'], out.inputs[0])
scene.compositing_node_group = ng
```

Notes: the socket indices above are the 5.3 duplicate-name layout (`ShaderNodeMix`: Factor[0], A RGBA[6], B RGBA[7], Result RGBA[2]) — the tiny probe verified them. The haze tint/`To Max` are scene-linear; with AgX, start lower than display-space guesses and inspect. Mist normalises distance to 0–1 through `world.mist_settings`; choose per shot: **C1** start 4–5 m / depth 45–65 / tint cool grey-blue (.38,.45,.50) / alpha .28–.38; **C2–C3** 6–8 / 70–95 / cool-neutral (.44,.50,.52) / .16–.24; **C4–C5** 8–10 / 80–120 / dust-warm (.52,.49,.42) / .10–.16; **C6–C7** 7–10 / 90–130 / warm-brown (.54,.48,.38) / .14–.22; **C8–C10** 10–15 / 120–220 / C10 slightly blue-amber (.34,.43,.56) / .16–.28. These are starting values, not measured outcomes.

Pipeline order: **Mist/haze → subtle Glare** → (Scene Effects stack for **Film Grain**, **Vignette** only after an A/B check that both compositor group and effects stack apply together; otherwise add low-contrast noise grain inside the group). Scene Effects are an ordered stack where each effect consumes the previous output, and built-ins include Film Grain and Vignette [8]. Keep grain low (≈1–3% luminance perturbation, not a texture overlay), bloom threshold-driven (only emissives/strong speculars should move), vignette mild. Test one frame with group enabled vs disabled and diff pixels; ensure no uniform washed-out glow.

### 3.4 Renderer profiles to try (then measure before committing)

**EEVEE wide tier** (base = P-Balanced TAA8): keep SCREEN RT, resolution_scale=1, screen_trace_quality .20–.25, thickness .12–.15, denoise False, Fast GI GLOBAL quality .35–.45, distance 2.8–3.0, ray_count 2, step_count 5–6, shadow_resolution_scale .75, ray_count 2, step_count 5–6, volumetric_samples 24–32, TAA8, bokeh64, no reprojection.

**EEVEE hero tier** (C3, C6, C8, optionally C4): TAA12–16, screen_trace_quality .30–.35 (cost caveat: precision shrinks max trace distance [4]), thickness .15, GI quality .5, ray_count 2, step_count 6–8, shadow resolution 1.0, ray_count 2–3, step_count 6–8, TAA12; enable volume shadows only in a single-frame test if smoke shafts are needed, otherwise keep off. Do not raise volumetric samples past 32–48 without evidence.

**Cycles hero stills only:** GPU device explicit (`c.device='GPU'` after verifying Metal is active), samples 32–64, adaptive .02, OIDN, bounces 4–6, clamp indirect 8, transparent bounces 4–6, volumes only where needed; 1080p32 spp expected ≈1.5–3 min/frame by linear extrapolation (16 spp measured 42.5–46.3 s), which is unverified at32 spp; 4K32 spp projected ≈6–8 min/frame and must be confirmed with one benchmark if any 4K still is requested. Keep Cycles for ≤10 stills and reference judgement; do not use for animation.

## 4. Renderer decision and measured production plan

### 4.1 Measured baseline

| Run | Config | Measured | Derived throughput / cost |
|---|---|---|---|
| EEVEE production, 4K | TAA8 P-Balanced, 1440 frames, 4 workers×360 | W1 921.8 s; W2 969.18 s; W3 961.01 s; W4 960.02 s | 2.56–2.69 s/frame per worker; best per-worker 0.371 fps → ~1.49 fps aggregate; ~16 min pure render wall |
| Cycles probe, 1080p | 16 spp, CPU-heavy, 2 frames | f840 46.30 s; f675 42.52 s; mean 44.4 s | ~0.00046 fps single-stream; per megapixel 21.4 s vs EEVEE 4K 0.322 s/Mpx → ~66× EEVEE per pixel |
| Cycles projection, 4K | same 16 spp, linear pixel-count only | not measured | ≈178 s/frame → 1440 frames ≈70.8 h single worker / ≈17.7 h at4 workers, ignoring CPU contention/memory; 32 spp roughly double |

**Decision:** **EEVEE is the production animation engine**; **Cycles is a selective reference/still engine only**. Keep EEVEE TAA8 as the backbone and spend extra quality budget only on the three close-up shots; if the measured hero-tier cost exceeds the gate, revert GI/shadow boosts first, not the authoring changes. Why: Cycles cannot run all1440 4K frames within a reasonable budget (even the optimistic linear four-worker projection is ~18 h), and its probe already proves it over-darkens interiors with current lighting. EEVEE is not physically exact [2][3][4], so the look must come from geometry/material/lighting/compositor, not from engine settings alone.

### 4.2 Budgeted route (targets are gates, not promises)

| Stage | Scope | Proposed config | Budget gate |
|---|---|---|---|
| Preview iteration | 12 key frames / shot at 1920×1080 EEVEE | TAA8, wide tier | Wall ≤10 min for set; visual A/B only |
| 4K qualification | 8–12 frames spanning C1/C3/C6/C8/C10, EEVEE | hero tier for C3/C6/C8; wide for others | Median ≤6 s/frame, p95 ≤10 s/frame per worker on 4K; if median >8 s, fall back to TAA8 + GI .25/ray1/step4 for wide, keep authoring |
| Full 1440-frame EEVEE | Shot-batched render, 4 workers, TAA8 wide / TAA12–16 hero | per-shot compositor haze before each shot batch | Wall budget ≤45 min render; expected planning envelope 25–35 min if hero frames 5–7 s and wide 3–5 s (unmeasured). If overrun, cut quality tier, not content. |

Execution details:

- **Render by shot batches, not blind 360-frame chunks**, so compositor/Mist/haze settings can change per shot. Split long shots across jobs; keep `--skip-existing` and per-frame PNG outputs so ranges are resumable. Use worker timestamps for p50/p95.
- **4K hero stills vs Cycles:** after R2, take 6 Cycles 1080p stills (C3 closeup, C6 stall interior, C8 SunYang/interior, C7 gate material, C1/C5 foliage and boat) as the physical-ceiling check. If one 4K Cycles benchmark completes <5 min, allow 2–4 4K stills; otherwise keep 1080p and do not promote them to video frames.
- **Post cost:** Mist/mix is cheap; Glare Fog Glow High at 4K is more expensive than Medium [8]. Start Medium/high threshold so bloom is rare; measure one hero frame with the group enabled. Grain/Vignette are cheap scene effects. If compositor cost is material, prefer haze constant + grain low; drop heavy glare before dropping haze.
- **Encoding/delivery unchanged:** 8-bit RGB PNGs 4K, ffmpeg libx264 CRF16 slow yuv420p faststart as previously; QA must preserve 1440 frames/60.000 s/3840×2160/24 fps, packed images external=0.

## 5. Prioritized three-round iteration plan and acceptance gates

### Round 1 — Make objects physical (geometry, materials, interiors, foliage, ground)

**Must-do:** M1–M8; fix the duplicate `VEG_GRASSBLADE` branch; keep live atlas/UV/patina work; add hybrid image-map layers for 4–6 hero families; geometry-driven aging/zone rules; hero chamfer/segment budget; interior clusters + a few warm practicals; terrain masks/microrelief; roof/tile/paving variants.
**Render/test:** 12 key frames at 1920×1080 EEVEE TAA8 wide tier, plus 4K crops of C3/C6/C8 if time allows. A/B with `renders/audit_r1`/delivery frames.
**Exit gate:** all hero foregrounds show no raw 6-face box edges or thin-quad leaves; every hero surface shows at least two scales of variation plus one localized wear/distribution; no uniform checkerboard ground; interiors have object layering and readable recesses; signs/text and camera readability unchanged; addition does not make preview >1.6× baseline or push polygon budget beyond ~3M.

### Round 2 — Make the image photographic (light, atmosphere, optics, renderer tier)

**Must-do:** M9–M12; set per-shot haze and exposure; local smoke volumes only at hero stalls; rebalanced fill/practicals; compositor A/B; EEVEE tier profiles; verify DOF; optional M13 displacement on hero props; far-LOD/horizon cleanup.
**Render/test:** 4K EEVEE A/B for 8–12 frames per shot at hero/wide tiers; time every frame; render 6 Cycles 1080p reference stills with the new assets/lighting (not animation).
**Exit gate:** clear depth-graded haze on C1/C2/C7/C10; C10 no hard horizon or cloned-row feel; no clipped highlights >0.95 (≤0.5% pixels); C6 dark<0.05 in 2–6% band (not baseline 2.1% + Cycles-like 34.3%), C6 mean saturation ≤0.50 and pixels sat>0.5 ≤35%; C3/C6/C8 have visible warm interior pools; contact shadows read; bloom only on highlights; grain subtle; frame timings meet the 4K qualification gate; Cycles reference shows correct translucency/GI and no accidental black crush.

### Round 3 — Produce and prove

**Do:** bake/choose the measured tier; render shot batches with4 workers; validate each shot's frames; encode; build contact sheet and QA ledger; select6 Cycles stills; archive old/rollback frames.
**Exit gate:** measured full-film wall ≤45 min (hard stop), 1440 PNGs at3840×2160 and complete; MP4 60.000 s/24 fps/1440 frames verified; 10–12 4K stills reviewed against the game-look checklist; score ≥8/10 checklist items on every hero still; independent reviewer median ≥4/5 reads like a photographed place, none calling it miniature/CG; no historical text/silhouette regression; zero people/animals; packed texture/external audit same as prior; if any gate fails, roll back to last accepted tier and report the limitation, not hide it.

### Acceptance test set (explicit, repeatable)

1. **Spec/integrity:** 1440 PNGs >2 MB, all3840×2160; MP4 ffprobe duration60.000 s, 1440 decoded frames, 24 fps, yuv420p; master pack/external counts; frames1–1440. (same as existing delivery QA)
2. **Image stats** (on 960px downscaled copies, deterministic script): print mean/p50/p95 luminance, `dark<0.05`, `satMean`, `sat>0.5`, `lum>0.95` for C1/C3/C4/C6/C7/C8/C10. Pass: no clip>0.95 above0.5%; C6 dark 2–6%; C6 satMean ≤0.50, sat>0.5 ≤35%; no hero frame with dark>10% or mean saturation>0.55; C10 far zone clearly brighter/cooler than foreground (haze gradient, sampled top/bottom strips).
3. **Geometry/silhouette closeups:** 4K 100% crops of C3 rope/edge, C4/C6 eave/column, C8 shopfront, C7 wall/eave. Pass: no untreated raw box edge; foreground tube segment count ≥12; roof has visible non-identical tile variation and ≥1 missing/broken row per hero roof; no 1–2 px paper quads.
4. **Foliage:** 4K crops C1/C3/C5/C6/C10. Pass: no solid geometric leaf cards; alpha silhouettes with veins/tears/browning; ≥2 canopy tiers; grass/reeds present at edges/base.
5. **Ground/aerial:** C1/C10. Pass: no checkerboard/alternating bands; coherent field/crop/road/soil patches; visible ruts/stones/moss/grass; horizon softened by haze; no cloned-house rows.
6. **Compositor A/B diff:** compare EEVEE frame with/without group at C1/C10; confirm haze only in distance, no edge halos, no black vignette corners, no excessive bloom; grain variance bounded and not texture-like.
7. **Renderer timing:** script reads worker timestamps per frame; pass median ≤6 s/frame, p95 ≤10 s/frame per worker on 4K, full wall ≤45 min; otherwise roll back tier.
8. **Content regression:** all honorific boards/signs still legible at hero frames; no accidental changed camera/DOF focus distances >±0.5 m; no people/animals introduced; historical layout unchanged; surfaces added without replacing textual content.
9. **Reviewer rubric:** 10-point game-look checklist plus 5-point photographic rating by at least two independent reviewers; target median ≥4 and >80% checklist items on hero stills. A/B includes old contact sheet side-by-side; do not count higher saturation or darker shadows as success by themselves.

## References (accessed for this research; external content used only as evidence)

[1] Blender 5.3 Manual — Cycles (physically based path tracer): https://docs.blender.org/manual/en/latest/render/cycles/index.html
[2] Blender 5.3 Manual — EEVEE (rasterisation, not a path tracer, PBR approximation): https://docs.blender.org/manual/en/latest/render/eevee/index.html
[3] Blender 5.3 Manual — EEVEE Limitations (screen-space effects, single scattering, volumetric limits): https://docs.blender.org/manual/en/latest/render/eevee/limitations/limitations.html
[4] Blender 5.3 Manual — EEVEE Raytracing (Screen-Trace precision/thickness/cost, Fast GI): https://docs.blender.org/manual/en/latest/render/eevee/render_settings/raytracing.html
[5] Blender 5.3 Manual — Volumes (Principled Volume, density field, mesh vs world volume): https://docs.blender.org/manual/en/latest/render/materials/components/volume.html
[6] Blender 5.3 Manual — EEVEE Volumes render settings: https://docs.blender.org/manual/en/latest/render/eevee/render_settings/volumes.html
[7] Blender 5.3 Manual — Render Passes (Mist pass, distance 0–1; compositor use): https://docs.blender.org/manual/en/latest/render/layers/passes.html
[8] Blender 5.3 Manual — Compositor introduction, Scene Effects (Film Grain, Vignette), Glare (Bloom vs Fog Glow): https://docs.blender.org/manual/en/latest/compositing/introduction.html · https://docs.blender.org/manual/en/latest/compositing/scene_effects.html · https://docs.blender.org/manual/en/latest/compositing/types/filter/glare.html
[9] Blender 5.3 Manual — Cameras, Depth of Field: https://docs.blender.org/manual/en/latest/render/cameras.html
[10] Blender 5.3 Manual — Displacement Node (bump vs true displacement): https://docs.blender.org/manual/en/latest/render/shader_nodes/displacement/displacement.html
[11] Blender 5.3 Manual — Scatter on Surface (instance scattering with density/randomisation/Poisson): https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/generate/scatter_on_surface.html
[12] Blender Manual — AgX colour management: https://docs.blender.org/manual/en/latest/render/color_management.html
[13] Adobe Substance 3D Painter — Dirt generator (crevices/edges/corners from baked AO and curvature) and Metal Edge Wear generator: https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/generators/dirt · https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/generators/metal-edge-wear · Substance Designer Dirt node: https://github.com/adobedocs/substance-3d-designer.en/blob/04b0265187c0e5c8b2d1159ec93fbf9359bb3fd8/help/compositing-graphs/nodes-reference-for-com/node-library/mesh-based-generators/mask-generators/dirt/dirt.md
[14] Poliigon Help Center — Poliigon Materials Explained (albedo, roughness linear, normal, AO, physical displacement): https://help.poliigon.com/en/articles/9612755-poliigon-materials-explained
[15] Brent Burley, Walt Disney Animation Studios — Physically Based Shading at Disney (SIGGRAPH 2012 course notes, principled BRDF): https://disneyanimation.com/publications/physically-based-shading-at-disney/
[16] Epic Games — Physically Based Materials in Unreal Engine (base colour, metallic 0/1 rule, roughness/specular): https://dev.epicgames.com/documentation/en-us/unreal-engine/physically-based-materials-in-unreal-engine
[17] Benes et al. — On Realism of Architectural Procedural Models (user study: realism at detail scales, constrained rules vs excessive randomness): https://cgg.mff.cuni.cz/~jaroslav/papers/2017-realism/2017-benes-realism-paper.pdf
[18] Eran Dinur — The Complete Guide to Photorealism (excerpt / interview; omitted detail, symmetry breaking, grime, lens aberration, flare, grain): https://beforesandafters.com/2021/11/30/what-is-photorealism-well-someone-literally-just-wrote-the-book-on-it/ · PDF excerpt: https://beforesandafters.com/wp-content/uploads/2021/11/TheCompleteGuidetoPhotorealism_excerpt.pdf
[19] Aitor Echeveste — Camera Realism: Camera, Lens & Image Artefacts for Compositors (DOF/bokeh artifacts; restraint on bloom/grain/vignette without cause): https://aitorecheveste.com/camera-realism-course/
[20] blender-leaf-gen README — thin-wall translucency shading and procedural leaf deformation in Blender: https://github.com/GuillaumeBissieres/blender-leaf-gen
[21] CC0 texture libraries for scanned PBR sets (Poly Haven / ambientCG): https://polyhaven.com/textures · https://ambientcg.com
