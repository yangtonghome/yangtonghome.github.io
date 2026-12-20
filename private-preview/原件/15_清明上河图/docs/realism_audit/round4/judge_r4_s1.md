# ROUND 4 Authenticity Gate — Segment S1 (frames 1–276: C1 rural convoy + C2 Bian River quay)

Auditor: `judge-r4-s1` · shared task: task-30 · 2026-12-20 · scope: frames 1–276 only. No source/render edits. This report is the only repo file written; native 1:1 crops are outside the repo in `/tmp/r4s1_crops`.

## Evidence and provenance (fresh, current master)
- Sheet: `renders/audit_r4/round4/segment_1_rural_convoy.jpg` (19:23:33, 326350 B).
- Graded 4K originals (3840×2160): `renders/realism_r5_eval_graded/ev_0015,0045,0105,0150,0205,0250,0270.png`, written 19:23:03–19:23:08.
- Raw peers: `renders/realism_r5_eval/` same indices, written 19:20:19–19:20:43; used for pixel checks separating finish from geometry. Master `tests/realism_r5_master.blend` mtime 19:20:13, 252186122 B; `logs/realism_r5_eval.log` 19:22. Only these frames are judged.
- Graded is finish only: raw top-band RGB for 0015 is (197.3,205.0,204.3) vs graded (179.0,182.7,180.4); graded darkens, desaturates and adds grain/vignette. All geometry findings below are already present in raw.
- R3 comparison: `docs/realism_audit/round3/judge_r3_s1.md`, raw/graded set `renders/realism_r4_eval_graded/`; R3 score 3.8 FAKE.

## No-people/animals brief
**PASS.** Zero people, vendors, passengers, crew or animals appear in any of the seven 4K frames. The empty-but-lived historical premise is honoured and is not scored as a defect. No figure/animal silhouette is hiding in the new props.

---

## 0. Verdict, score and photographic test
**【中文裁定】FAKE（伪实拍）— 4.3 / 10（C1 3.8 / C2 4.7；R3 3.8，+0.5）。** R4 不是“更多道具出现了”的表面修补：天空终于有真实层积云/日出光；树枝是真的 3D 锥形枝干+分叉；发光灯笼实体、带捆扎缝的圆团货物、船壳横条缝、白色剥落斑块以及闭合的多处檐下缺口都确实落地。但致命读法没有清除：4K 里仍是条板状屋坡和一排圆形木端/钱币帽；棋盘地砖与平铺胶带车辙原样；叶簇仍是带针孔的扁平 alpha 叶片；灯笼变成发光乒乓球而非纸灯笼筒；奶油色悬空条、锐边阴影楔、黑茶壶、尖锥桩、桥上脚手架冠、低模马车都还在。空镜+真实天空只把真实感从 R3 的 3.8 拉到 4.3，没有把任何一帧变成可拍摄影像。

**English verdict: FAKE. Score 4.3 / 10 (C1 3.8, C2 4.7; R3 3.8, +0.5).** This is the first round with genuinely convincing sky structure and actual restored ellipsoid/tube geometry; several named repairs visibly landed. It is still not photographed footage: every frame fails at least one hard geometry/material/optical gate at 1:1 4K. Thumbnail test: 0015/0045/0150 can briefly read photo-like thanks to cumulus/sun and branch silhouettes (~10–20% blind); at 1:1 4K ~90%+ remain authored CG. Trained photography raters would not accept any frame.
- **Passes as photographed footage under the no-people/animals brief? NO.** The brief passes; photographic syntax does not.
- **Gate status: NOT ACCEPTED. FAKE, not MIXED/REAL.**

---

## 1. R4 vs R3 — line-by-line landed/not-landed ledger
| R4 claim / R3 item | Verification in fresh R4 4K | Status |
|---|---|---|
| (a) camera sky = real cumulus-sunrise HDRI `wasteland_clouds_puresky_2k.hdr` | **GENUINE LANDED.** 0015 and 0045 show cumuli, sun glow/disc and sky gradient; 0105 shows textured cloud band; 0150 blue-grey gradient with faint cumulus; 0205 soft cloud field; 0250/0270 textured warm-grey cumulus above horizon. Raw0015 top-band RGB (197,205,204), luminance σ 6.85 pts vs R3 raw σ 2.7 on a 0–255 scale (~1.1 pts normalized): >6× more tonal structure; no clipped flat wash. Graded retains clouds (0015 sky RGB≈179,183,180). | **GENUINE PASS** (G3 sky). Sun is a soft overexposed blob, not a photographic disc/flare, but sky is no longer nominal. |
| (b) cooled/neutral light | Genuine retained: daylit cool-neutral, no R2 amber murk; 0105/0250 clouds lighten the previous blank sky. | **GENUINE PARTIAL.** |
| (d) hull strake seams/butt joints/nails | **STRakes now READ at 0205** crop (0–960,780–1420): the barge hull carries 2–3 raised horizontal strake bands/edges and small nibs, not one smooth brown board. 0150 barge also shows layered hull strips. Butt joints/iron nails are not clearly legible at 1:1; only seams/strips. | **GENUINE PARTIAL** (seams landed; butt/nails not verified). |
| (f) lanterns → glowing paper bodies | Old dark saucers/ribbons gone. 0250 (700–1660,760–1400 right), 0270 (500–1460,780–1420), 0105 (1250–2210,580–1220): actual emissive pale spheres hanging from brown caps with red-pink tassels, light pooling in wall/tops. **But they are smooth globe bulbs, no ribbed paper barrel, no seams/frame, overexposed white cores, identical.** | **GENUINE PARTIAL: emission/volume landed; “paper barrel” not landed.** |
| (g) cloth rolls → lumpy dyed bolts; sacks | Real curved tied bundles now exist (not pancakes/cylinders): 0205 deck (0–960,780–1420) ~14 identical tan-gold spheres with rope seam bands and nubs; 0270 (850–1810,900–1540), 0250, 0150. They are near-perfect round balls in measured rows, reading as tied pouches/pumpkins/baubles, not slumped grain sacks or rolled cloth bolts. | **GENUINE GEOMETRY LANDED; READ STILL FAILS.** |
| (h) cured-meat lobes / whole silver fish / fruit / jars / baskets | No cured-meat lobes or whole silver fish readable in any S1 crop. 0150 quay (570–1530,1180–1820) has a green bowl, grey stacked bowl-like lobes, red-orange round fruit and jars; 0250/0270 have stacked grey sacks/cakes and a wooden box. These are small kit props and the red fruit are smooth balls. | **PARTIAL / NOT LANDED for meat & silver fish.** |
| (i) rope coils/ropes | **Old clean elliptical hoop stacks over open water are GONE** in 0270 water crop (1400–2360,820–1460) and 0250; genuine regression removed. Ropes now exist as tan cords tied across deck/rails/sacks with knots and little end loops (0270 deck, 0250 1000–1960,940–1580). No convincing coil strand lay/fray on deck; a rope-wrapped bundle remains bottom-right. | **GENUINE PARTIAL** (floating hoops removed; cords landed; coil contact weak). |
| (j) oval damp/peel plaster relief | 0205 white wall (2800–3760,850–1490): old dark bat-wing smudges/pale square replaced by pale grey irregular peel patches with jagged torn outlines; 0105 right wall (2750–3710,650–1290) has two smooth pale ovals with dark rim. They read as pasted flat patches/stone decals, no peel depth or hairline crack; wall remains one noise field. | **PARTIAL IMPROVEMENT; still decal-like.** |
| (k) eave backing boards / sky voids | **Mixed: several real closures.** Raw checks against R4 skies: 0015 old canopy hole box now RGB (134,132,119), max179 vs sky RGB(197,205,204) → opaque cloth panel, **sky hole closed**. 0205 former cabin gap box (1230–1600,1090–1110) raw Lmean49 max162 vs sky RGB(176,187,191) → **closed**. 0270 former eave rows (0–500,576–595) raw Lmean38 max165 vs sky RGB(146,144,138); caps under (0–1000,600–625) max56 → **closed**. 0150 former hut band box raw Lmean121.7 max196 vs sky (179,191,195) → no continuous bright run. **But 0045 and 0105 keep untextured warm-white bars** (below). | **SIGNIFICANT PARTIAL; not fully watertight/credible.** |
| (l) ridge tile chain, barrel caps, furrows, fascia | Rounded ridge chain remains visible on hip roofs/0250/0270; eave caps now have radial grooves/blue-grey patches (“barrel caps”) but are still identical round discs in a measured row. 12–30 mm furrows remain invisible. Bright fascia bars persist. | **Ridge retained; caps still coin-row; furrows absent.** |
| (m) foliage: tapered 3D limbs/twigs + attached leaf clusters | **Genuine structural gain.** 0015 peach (2450–3410,680–1320): trunks taper, bent tubular boughs fork into many twigs with pink leaf clusters attached along them; willow (300–1260,300–940) and 0045 (0–960,280–920) no longer have star-burst rods: thick angular branch tubes, drooping stems, green leaf blades attached. **But leaves remain flat alpha teardrops/blades with pinholes/detached bits, branches are visibly polygonal/tube-like kinks, trunks are smooth cone ridges, and tree silhouettes/trunk spacing repeat.** | **GENUINE PARTIAL: hierarchy landed; photographic foliage not.** |
| home/walls/gates/signs | 0105 `王 家 紙 馬` fully legible; red `印`; hanging sheets show closed circular motifs and red square seals, no open-centred rosettes; hanging cloth moved left. Sign/occlusion retained. Roof/walls below remain authored. | **G2 PASS retained.** |
| Huabiao torus removal | Not readable in these seven S1 frames; cannot credit visually here. | Out of visible S1 evidence. |
| motion blur / DOF | DOF now visible in C1 f/2.3 and C2 f/3.4 (soft distant banks/foreground), but still no motion blur; moving-world footage syntax incomplete. | Partial optics; motion blur not delivered. |

## 2. Nine remaining concrete 4K defects (frame/region + gate)
### D1 — Foliage still reads as alpha cutouts on bent tubes / smooth cone trunks (FATAL, G7)
- `ev_0015` (2450–3410,680–1320): peach crowns are a cluster of flat pink/white teardrop cards, many with pinhole stems or floating gaps, on angular grey tubes; trunks are smooth ridged cones and several trees share identical shape. `ev_0015` (300–1260,300–940) and `ev_0045` (0–960,280–920): green willow leaves are thin flat blades/ellipses with torn edges and detached pin-dots along rigid drooping stems; branches bend in hard polygonal elbows, not natural forks.
- Credit warranted for actual 3D limbs/twigs and attached clusters (old star-burst cone trunks gone); fail remains because 1:1 alpha-card syntax dominates the C1 skyline. Shadows under trees are still crisp ray/line polygon fans.

### D2 — Roof slopes + eave caps still ribbed-board / coin-row (FATAL in C2, G4)
- `ev_0270` (0–960,180–820) and `ev_0250` (0–960,260–900): slope is a run of broad trapezoid pale ribs alternating with dark rough strips — an extruded corrugated board, not overlapping curved fired tiles; moss patches remain regular columns. Eave caps are ~10–20 identical tan/grey/blue disc faces (radial grooves now present) in almost exactly equal pitch; they read as cut-log ends/coasters, not 瓦当/tile end-caps. `ev_0105` (1900–2860,300–940) same ribbed slope and disc row; `ev_0205` (2550–3510,260–900) hip slopes same, caps same.
- Ridge chain is a real retained win (rounded overlapping lumps on 0250/0205), but not enough to make the roof read photographed.

### D3 — White ribbons/patches and remaining eave bright spots: closures landed, but not credible (SERIOUS/FATAL, G4)
- `ev_0045` (560–1520,560–1200): a ~540 px-wide, ~20 px-tall flat near-white bar under the gable eave; current raw strip ~x760–1300,y790–810 is RGB(204,201,191), Lmean201, **warmer than raw sky (201,207,206)** — so it is an opaque over-bright fascia/backing board, not a blue sky leak, but still a pure-white tape ribbon with no grain, fixings or shadow; R3’s old hole coords no longer read high because the C1 framing changed.
- `ev_0105` (0–960,500–1140): the left hut still has the same white horizontal under-eave band plus a diagonal white wedge/beam at its left gable; old R3 box x90–420,y880–912 raw RGB(161,156,143) vs raw sky(152,154,151). (1200–2220,600–1150) has an over-white rectangle ~x1350–1400,y750–790, raw RGB(213,209,194), Lmean209 vs dim sky151 — visually a cutout-white patch between sheets/posts, plus isolated bright spots in the shop soffit. These are untextured clip-art white shapes, not photographed timber/backing.
- Real fills: old sky-coloured canopy wedge at 0015, cabin gap at 0205 and eave slivers at 0150/0270 no longer show broad sky-like runs (raw boxes max/mean far below sky; e.g. 0205 cabin Lmean49, 0270 eave Lmean38). Credit them; do not call G4 PASS because 0045/0105 ribbons + cap seams remain.

### D4 — Checkerboard paving and cuboid kerbs unchanged (FATAL foreground, G5)
- `ev_0150` (570–1530,1180–1820) and `ev_0205` (900–1860,1300–1940): strict alternating pale/dark rectangular pavers with bevels, equal grid and clean seams, no chips/cracks/mud/repair mortar/weeds; kerbs are huge smooth cut cuboids with crisp vertical joints. `ev_0250/0270` foreground is slate-tone but the same grid/bevels; kerbs stay giant undressed blocks.
- Measured unchanged: R4 0150 paving L=100.2/sd31.4 vs R3 102.2/31.0; R4 0205 L=100.7/sd36.0 vs R3 100.5/36.9. Only lighting shifted; pattern is identical.

### D5 — Ruts are flat tape ribbons; green polygon field sheets persist (FATAL, G5)
- `ev_0015` (500–1440,1200–1950), `ev_0045` (300–1260,1450–2090): blue-grey strips flush with road, blunt rounded or cut ends, abrupt start/stop, no trough, lip or displaced mud; `0150` right road (2350–3310,1200–1840) same grey strokes plus a near-white tape stroke and flat disc pebbles. Only soft dirt texture improved; geometry unchanged.
- `0150` (2350–3310,1200–1840) top strip: a sharp translucent green trapezoid crossing the field/road edge with razor boundary; `0045` bottom corner still a solid green hexagon patch. These are planar colour polygons, not earth or moss.

### D6 — Cargo reads as uniform golden spheres; teapot + cone spikes persist (FATAL in C2, G6)
- `ev_0205` deck (0–960,780–1420): ~14 identical bright tan-yellow spheres with a horizontal seam band and top nub in regular rows — tied grain pouches/baubles, not slumped sacks or lumpy cloth bolts. `ev_0270` (850–1810,900–1540), `0250` (1000–1960,940–1580), `0150` (0–960,780–1420): same family, same diameter, same golden colour, hard spacing; no torn cloth, cloth weave, sag or load compression.
- Black two-loop **teapot** still sits centre-right in `0270` deck crop and in `0250`; large stuck-on red-orange fruit balls (0150 quay crop) and grey stacked pancake-like lobes remain. Tapered brown **cone spikes** persist on `0150` quay/skiff crops (570–1530,1180–1820 left and 0–960,1220–1860). Credit: old disc pucks/cylinders are gone and real volumes exist; read still not photographic.

### D7 — Lanterns are glowing globes, not paper barrels; cream bars and razor shadow wedge persist (FATAL/SERIOUS, G7)
- `ev_0270` (500–1460,780–1420) and `0250` (700–1660,760–1400): lantern is a smooth cream-white sphere with hot clipped core, brown dish cap, red-pink tassel — reads as a glowing globe lamp/pingpong ball, with no paper facets/ribs, no frame/wire, no variation. Glow is genuinely visible (old dark saucers gone); credit volume+emission only.
- Same crop `0270`: a long beige **cream bar** projects horizontally beside/through the lantern right side, with no bracket, joint or contact shadow, looks like a floating luminous shelf. `0250`: cream bar on wall left of lantern; on the dark timber wall left a hard-edged triangular **shadow wedge** (bright/dark polygon with razor boundaries) survives from R3. Wall is still vertical grooves, no planks joints/nails/weathering.

### D8 — Bridge scaffold crown, noise walls and timber patina still authored (SERIOUS, G7)
- `ev_0250` (1600–2560,500–1140) and `ev_0270` (1400–2360,820–1460), `ev_0205` bridge (1700–2600,550–1050): bridge top still carries a cluster of miniature stick frames/gallows/ladders, crossbars, hanging bits and bullseye-like ring marks — unfinished scaffolding geometry, not a photographed timber bridge crown; unchanged from R3.
- White shed wall (0205 2800–3760,850–1490) still a single mottled noise field; new pale peel patches are jagged flat polygons without thickness, rain run-off or cracks. Ochre walls 0105 remain procedural blotch noise. Wall/counter timber lacks joints, nails and repair history.

### D9 — C1 hero wagon remains low-poly prop kit (SERIOUS, G7)
- `ev_0015` (0–960,620–1260; 480–1440,1020–1660): canopy is faceted pale-green triangular cloth with angular folds and a perfectly rectangular featureless canvas panel (now opaque, so the R3 sky wedge is credited closed); posts are bent smooth pale-green tubes; wheels are thick rope-like torus rims with chunky spokes and dark hub cylinders; two fat smooth hexagonal-ended logs protrude. Bowls beneath are plain yellow hemispheres with black lumps.
- It reads as a stylised 3D wagon asset, not a photographed Han-era cart; new trees behind it do not rescue the foreground.

## 3. Pass gates (7)
| Gate | Status | Basis |
|---|---|---|
| **G1** Zero people/animals | **PASS** | No people/animals in any of 7 graded+raw 4K frames. Not penalised. |
| **G2** Paper-print closed motifs + sign legibility | **PASS** | `王家紙馬` and red `印` fully clear at 0105; hanging sheets have only closed circular rosettes and red squares; hanging cloth left of sign. |
| **G3** HDRI sky/sun/cloud/horizon; smoke anchoring | **PASS (finally real)** | Cumuli/sun glow/gradient at 4K in C1/C2; raw0015 textural σ6.85 L-pts vs R3 clipped σ≈1.1 normalized; smoke wisps still thin at 0250/0270. Sun disc soft/clipped, but HDRI visually delivered this time. |
| **G4** Tile/ridge/cap authenticity + watertight eaves | **FAIL (improved closure, roof still fake)** | Several former sky holes closed (0015 canopy; 0205 cabin; 0270 eave); but 0045/0105 bright white ribbons/patches remain, and slopes are ribbed boards with disc caps. Ridge chain credited. |
| **G5** Paving/ruts/furrows/horizon | **FAIL** | Checkerboard/cuboid kerbs statistically unchanged (L/sd near R3); tape ruts; green polygon trapezoid/hexagon; furrows still absent. |
| **G6** Cargo/rope/mast/water/no slabs | **FAIL** | Hoop stacks over open water removed (credit) and ropes exist; but golden-ball cargo rows, black teapot, cone spikes remain; reflections still smeared; no wake/ripple. No cyan slabs. |
| **G7** Materials/foliage/film optics | **FAIL** | Leaf alpha cards + kinked tubes/cone trunks; globe-lanterns + cream bar + shadow wedge; noise wall; scaffold bridge crown; wagon kit; motion blur still absent. |
**Gate result:** 3 PASS (G1, G2, G3) + 4 FAIL (G4–G7). Photographed-footage acceptance requires G4–G7 pass; not met.

## 4. Per-frame scores (R3 → R4)
| Shot | R3 | R4 | R4 basis |
|---|---|---|---|
| C1 0015 | 3.2 | **3.8** | Real cumulus/sun; peach/willow hierarchy+attached clusters; canopy hole closed; wagon still toy kit, balls/ruts, leaf cards. |
| C1 0045 | 3.3 | **3.7** | Willow branches improved, sun glow, hut hole coords no longer sky-high; but white fascia ribbon, leaf cutouts, ruts, green hexagon, cone trunks. |
| C1 0105 | 3.3 | **3.8** | Sign clean; glowing lanterns & peel ovals appear; but white hut band/diagonal beam, white under-eave rectangle, noise walls, flat ruts, green cylinders. |
| C2 0150 | 3.9 | **4.6** | Faint cumulus+sunrise gradient, environs; hull strips; curved bundles/jars/bowls; but checkerboard dominates, cone spikes, golden balls, stick quays. |
| C2 0205 | 4.0 | **4.8** | Real hull strakes, ridge chain, peel patches, closed cabin; still checkerboard, ball cargo row, coin caps, scaffold crown. |
| C2 0250 | 3.9 | **4.6** | Glowing lantern sphere, ropes on deck, cloud texture, ridge chain; ribbed roof+disc caps, cream bar+wedge, scaffold crown, balls/teapot. |
| C2 0270 | 4.0 | **4.8** | Hoops over water gone, strakes/ropes, clean reflections, cumulus sky; ribbed roof+coin caps, globe lantern+cream bar, teapot, golden balls, scaffold crown. |
| **S1** | **3.8 FAKE** | **4.3 FAKE** (C1 3.8 / C2 4.7) | Landed geometry+sky are real, but no frame passes all hard silhouette/material/ground gates. |

## 5. Top 4 remaining blockers (ordered)
1. **Roofs/eaves (D2+D3/G4) — unchanged main C2 tell.** Ribbed trapezoid board slopes + rows of round tan/grey/blue disc caps everywhere at 0270 (0–960,180–820), 0250, 0105, 0205; cap grooves do not turn them into tile ends. Plus pure-white fascia ribbons at 0045 (~x760–1300,y790–810) and 0105 hut, and cutout-white patch ~x1350–1400,y750–790. Broad sky holes closed, but roof syntax still CG.
2. **Checkerboard pavement + tape ruts + green polygon sheets (D4+D5/G5) — untouched.** 0150/0205 stair-like checker pavers and cuboid kerbs; L/sd nearly identical to R3 after re-light. 0015/0045/0150 ruts are still flat ribbons with blunt ends and no trough; 0150 still has a razor-edged translucent green trapezoid on the field/road; 0045 green hexagon.
3. **Foliage cutouts + polygonal tube trees (D1/G7).** Real 3D limbs/twigs and attached clusters landed, but 0015 peach and willow show flat pink/green teardrop alpha cards with pinhole dots, rigid kinked tubes and cone trunks; 0045 willow same. Foreground tree silhouette remains the worst C1 authored tell.
4. **C2 props: golden-ball cargo, globe lanterns + cream bars/wedge, teapot/spikes, bridge scaffold crown (D6–D8/G6,G7).** 0205/0270 decks read as rows of identical yellow balls with seam bands, not slumped sacks/cloth bolts; lanterns are smooth emissive spheres not ribbed paper barrels; cream bar floats beside them; razor shadow wedge on 0250 wall; black teapot and cone spikes persist; bridge still carries stick-frame scaffold crown.

**Also blocking (outside top 4):** C1 wagon still faceted cloth+plain rectangle+rope-torus wheels+hex logs; butt joints/nails not readable on hull; cloth rolls/fruit read as uniform balls; rope coils over deck still lack strand lay; patina/peel patches flat decals; walls procedural grooves; no motion blur; cured meat/silver fish not visible in S1.

## 6. Bottom line
- **Verdict: FAKE. Score 4.3 / 10. Do not accept as photographed footage under the no-people/animals brief; do not label MIXED/REAL.** The brief itself PASSES (zero people/animals).
- **Genuinely landed repairs credited:** real cumulus/sunrise HDRI visible (G3 PASS); actual 3D tapered limbs/twigs with attached leaf clusters; old dark lantern saucers replaced by glowing emissive bulb bodies with caps/tassels; old pancake cargo discs replaced by real curved rope-tied bundles; hull strake seams visible at 0205; old floating hoop stacks over water removed; several R3 sky holes closed (0015 canopy, 0205 cabin, 0270 eaves; 0150 band gone); pale jagged peel patches replace dark bat-wing smudges; rounded ridge chain retained; 王家紙馬/印/cloth move/closed rosettes retained; no cyan slabs.
- **Not accepted / not credited:** “paper barrel” lanterns; cloth rolls and grain sacks as photographic objects (still uniform golden spheres); cured meat/whole silver fish; butt joints/iron nails; mortar/rebate joints; furrows; watertight/credible fascia (white ribbons remain); roof tiles/caps; paving; ruts; foliage alpha cutouts; floating cream bars/wedge; scaffold crown; wagon; motion blur.
- **Re-test conditions:** (1) zero ribbed-board slopes and zero plain circular disc caps — staggered overlapping curved tiles with broken/varied rows; (2) zero bright white fascia ribbons/cutout patches under eaves, including 0045/0105; (3) zero alpha leaf cards >30 px and zero cone trunks; leaf clusters volumetric and stem-attached; (4) checkerboard luminance bimodality removed, cuboid kerbs replaced with coursed mortar/moss blocks; ruts with measurable depth and mud shoulder; green polygon patches gone; (5) no uniform golden-sphere cargo rows; no teapot/cone spike; ropes as coils/strands with contact; (6) lanterns ribbed paper bodies, no floating cream bar/shadow wedge; (7) bridge crown rebuilt as timber joinery, no scaffold frames; (8) wagon canopy/panel/rim/spars photographic; (9) motion blur on moving frames.

*End of R4 S1 gate. No source or render edits; only `docs/realism_audit/round4/judge_r4_s1.md` written; native crops live in `/tmp/r4s1_crops/native_*.png`.*