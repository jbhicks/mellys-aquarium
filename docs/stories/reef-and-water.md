# Reef and water stories

Goal: replace a sparse collection of unrelated props and painted strips with a
single layered reef that has plausible geology, rooted life, coherent light,
and usable space for fish.

## REEF-01 — Correct rock dimensions, placement, and contact

**Priority/status:** M2 / Ready.

### Current evidence

`main.js` scales `rock_09` by a target height divided by its local Y extent. The
scan's local Y is its thin axis, so this inflates the long horizontal axes and
merges much of the ridge into one mass. Existing measurements show extensive
footprint overlap. Grounding/fusion probes were calibrated on that geometry and
must be rerun after any correction.

### Implementation shape

- Normalize each rock into a canonical orientation at import and author target
  width/height/depth, not a scalar based on an arbitrary local axis.
- Place using the transformed contact surface/lowest vertices with controlled
  burial. Avoid a universal world-Y assignment that ignores asset shape.
- Use several genuinely different rock assets or scans for hero structures;
  rotation alone cannot hide dozens of identical boulders.
- Preserve intentional overlaps while removing accidental footprint fusion.
- Re-run vertex integration, screen-space silhouette/seam, grounding, and fish
  collision/grazing probes. Compare root-level stable identifiers, not probe
  array indices that can be re-sorted.

### Acceptance

Rock silhouettes remain distinct where intended, bases meet the substrate,
coral junctions show no daylight seams or new interpenetrations, and fish do not
graze at empty coordinates. Before/after captures show a measured improvement
rather than merely a smaller reef.

## REEF-02 — Coherent layered reef composition and Roku scenery bake

**Priority/status:** M2 / Ready; depends on REEF-01 geometry.

### Current evidence

The WebGL scene is sparse sand with scattered colonies; the Roku scene uses a
separate 2.5D procedural renderer and a few fixed strips. The official target
has dense overlapping coral/rock forms, crevices, varied color masses, and little
unused ground. Current fish and scenery do not share one camera or material
pipeline.

### Implementation shape

1. Compose a real 3D set: irregular rear reef/ridge, several overlapping hero
   colonies, crevices/overhangs, encrusting life on rock faces, and intentional
   sand channels. Avoid evenly spaced upright specimens.
2. Use the same camera, light, water extinction, and tone transform for fish and
   scenery. Record camera and world units in the scene manifest.
3. Render water/floor and reef color+alpha+depth/object IDs. Group objects into
   far, rear-mid, front-mid, and foreground layers; crop with safe filter margins.
4. Generate Roku manifest positions, z bands, contact/graze/hide anchors, and
   collision proxies from the projected scene rather than hand-maintained pixel
   lists.
5. Map fish virtual depth to those layers so occlusion is spatially meaningful.
   Add a foreground fish band only after art resolution and memory are measured.
6. Preserve a fixed deterministic review camera and seed. Add optional subtle
   drift later with overscan and layer-specific parallax.
7. **Ensure bit-reproducible scenery builds (`build_scene.py`):**
   Pin random seeds and clamp float compositing in `build_scene.py` so a baseline
   build (e.g. `REEF_LOBE=0`) reproduces the exact committed SHA-256 of `mid_reef.png`
   (`16da1685...`). Restore missing plant cutouts from the bundle or generate via
   `sh tools/fish-photo/cut_plants.sh`. This is the direct blocker for promoting
   `v0.25.27` (scanned foreground lobe coral) from `wip/lobe-hero-v27`.

### Regression coverage

- No decorative plane edge, shelf cut, or horizon seam enters the frame.
- Ground contact and screen-space junctions pass after every placement change.
- Roku layer output and the WebGL reference match at the shared camera within a
  documented rasterization/tone tolerance.
- Fish occlusion and grazing/hiding anchors agree with visible surfaces.

### Acceptance

The Roku composite reads as a deep, populated reef rather than a painting with
stickers. Coral and rocks share space naturally, fish pass behind/in front of
intended layers, and no manifest coordinates point at obsolete geometry.

## REEF-03 — Coral/rock material fidelity and soft-life movement

**Priority/status:** M2 / Brain-coral scan hero shipped in v0.25.17; Pavona plate
replacement is simulator-verified in the v0.25.18 source baseline with device
deployment pending. Broader material and soft-life work remains gated on each
small prototype.

The first target is the central procedural brain mound: its single-frequency
painted maze reads as a pattern rather than an organism. The candidate uses the
existing RISD CC BY 4.0 brain-coral scan, a reproducible transparent source
sprite, scene-matched tone/fog/contact, and the existing baked-layer pipeline.
It replaced the old silhouette cleanly, preserved the reviewed floor-contact
pool, re-derived the below-frame tail, and passed the absolute floor/caustic
gates. The source sprite and render provenance are committed; production sand
stays pinned unless a re-derived contact pool receives its own review. A single
Pavona scan corrected the central flat plate stack under the same laws. Its
contact-edge and twilight-p95 caveats are recorded in the v18 evidence; two
failed contact repairs were reverted and no open-ended tuning followed.

For vegetation, sheet measurements found stable rooted bases, transparent
corners, and loop wraps within each cycle's motion range. The real defect was a
single global 16-frame/4.8 fps clock for every instance. v0.25.19 adds optional
per-instance rate/phase with exact legacy defaults and a real-BrightScript
regression comparator; repeated plants now decorrelate slowly without new
bitmaps or art changes.

### Current evidence

Procedural hero corals still use low-sided cylinders, spherical caps, simple
plates, and recursive branches. Scans vary greatly in source fidelity. Current
scan treatment uses the albedo image as bump, retains captured lighting, and
washes/desaturates color to fit the tank. Fan motion rotates an entire mesh.

### Implementation shape

- Use high-quality scanned/authored assets for foreground heroes; reserve
  procedural kit pieces for distant filler and recruitment fields.
- Replace low-source-fidelity fans/coral pieces rather than decimating or
  subdividing them and expecting new anatomy.
- Use real normal maps or geometry-derived relief. Do not treat pigment and
  baked shadow as height. De-light scanned albedo before relighting.
- Preserve natural color variation and orientation-driven overgrowth: turf on
  lit tops, coralline sheets on faces, darker shade communities, sand in ledges.
- Add base-anchored soft-coral/fan bending with height-dependent amplitude and
  traveling phase; film the same geometry for Roku sway sheets.
- Use instancing/LODs in WebGL and measured silhouette coverage rather than a
  flat triangle budget for every species.

### Acceptance

No plastic cylinders, bare branch-tree fans, flat disc plate tiers, or albedo-
 driven fake relief at hero distance. Materials remain matte/wet as appropriate,
scan shadows are not doubled, and soft life bends without sliding its base.

## REEF-05 — Layered reef depth, density and detail

**Priority/status:** M2 / Staged now, one hero replacement per milestone
(the brain coral, Pavona plate and foreground lobe have already shipped by
this route).

### Current evidence

The scene is four static layers plus plant sprites: `bg_reef` (1280x190 at
y430, a hazed silhouette row), `mid_reef` (1003x191 at y535, the structural
mass), `fg_left`/`fg_right` (the foreground frames), and four animated plant
sheets. The mid band is roughly a dozen procedural objects — layered reef rock,
montipora plate stacks, a lobe coral, a cauliflower cluster, a brain mound,
sponges and urchins — and the far band is mounds, pinnacles, plates, thickets
and fans rendered as flat teal shapes.

The three scan-based heroes now in the scene (brain coral v0.25.17, Pavona
plate v0.25.18, foreground lobe in v0.25.27) show what works: real relief,
real pigment, real silhouette. Everything still procedural uses low-sided
cylinders, spherical caps, flat plate tiers and recursive branches (REEF-03),
and it still reads as props rather than reef.

### Implementation shape

0. **Measured baseline + two clone fixes (2026-11-16).**
   `reef_density_probe.py` reads the layer builder (not a preview) and reports,
   per band: silhouette coverage, the widest uncovered stretch, element count,
   clone pairs at normalised-outline IoU ≥ 0.90 and suspect pairs 0.80–0.90.
   Numbers live in `reef_density_baseline.json`; the probe fails on any clone and
   on coverage/gap regression, so it is a gate, not a chart, and it is wired into
   `tools/check_all.py` as the blocking `reef-density` stage.

   | band | cover | max gap | elements | clones (before → after) | worst pair |
   |---|---|---|---|---|---|
   | bg_reef | 1.000 | 0 px | 48 | **3 → 0** | 0.91 → 0.89 |
   | mid_reef | 0.698 | 240 px | 17 | **1 → 0** | 0.91 → 0.84 |
   | fg_left | 0.676 | 136 px | 8 | 0 | 0.80 |
   | fg_right | 0.863 | 59 px | 8 | 0 | 0.80 |

   The clone line is **0.90**, calibrated rather than chosen: the shipped mid band
   held two *Pocillopora* clumps at 0.91 that read as the same object, while a lobe
   coral and a finger coral sit at 0.84 and read as different animals (this
   normalised-outline metric is dominated by the body ellipse). 0.80–0.90 is the
   eye queue; the far band's suspect count also fell 71 → 42.

   **The two fixes** (`REEF_DENSITY=1`, now the default; `REEF_DENSITY=0` rebuilds
   the pre-2026-11-16 bytes exactly):
   - *mid*: `cauliflower()` gained an optional `lobes` rim; the 960,565 clump is
     re-baked at the **same 80×65 footprint** with 5 lobes.
   - *far*: `lobe_coral()` gained `wobble` and a lobed polar outline, and the far
     band now cycles aspect (0.45–0.66 vs the old fixed 0.55), lobe count and
     wobble per instance; pinnacle cauliflowers take a lobed rim and thickets a
     per-instance finger count. A wobble alone did not work — it perturbs the
     surface, not the outline; aspect is the dominant term in an outline
     comparison. Caught mid-round: a widened clump grew the layer crop 191 → 193 px
     and `floor_gate` G1 caught the 2 px composition shift, so the far band is
     re-padded into the shipped 190-row frame and the mid clump keeps its
     footprint.

   **Promoted and verified:** `mid_reef.png` and `bg_reef.png` in
   `images/scenery/` are rebuilt. `determinism_check.py` = **0 px** for mid_reef
   and the far band now has its own proof: build + half-res colour-bleed equals
   the shipped `bg_reef.png` at **0 px**. `floor_gate` **10/10 PASS**,
   `caustics_gate` **ALL LAWS PASS**, `check_all` quick **9/9**. Review A/B:
   `evidence/reef/reef05_farband_ab.png`.

   **Sand-line coverage + the next defect (2026-11-16, second pass).** The probe
   now also reports, per band, `sand_cover` (share of columns with band material
   in the 24 rows above the sand's own top edge, read from the shipped
   `sand_floor.png`, not a guessed row) and `sand_gap_px` (the widest run of bare
   columns above that edge). Two metrics bugs were found and fixed while adding
   it: coverage counted columns outside the band's own span (mid is 1003 px wide,
   so its right edge read as a "240 px gap" — the real hole was 107 px), and the
   gap now runs inside the span.

   | band | span cover | max gap | sand_cover | bare run |
   |---|---|---|---|---|
   | bg_reef | 1.000 | 0 px | 0.959 | 32 px |
   | mid_reef | 0.998 | 1.7 px | 0.061 | 804 px |
   | fg_left | 1.000 | 0 px | 0.454 | 155 px |
   | fg_right | 1.000 | 0 px | 0.714 | 99 px |

   `sand_cover` reads low for mid **by construction**: that band stands in front
   of the sand, so its mass is *below* the seam and the 24 rows above it are
   mostly open water (the cross-seam share is 0.086). It is a descriptor, not a
   defect — the defect the numbers did point at was a genuine one: the mid band
   had **no material at all for x 590–697**, a 108 px vertical slot from row 470
   to 720 where the far band showed through the midground. Fixed with one low
   gallery rock (126×86 at 590,606) and a small lobe (94×52 at 606,588): span
   cover **0.891 → 0.998**, max gap **107.3 → 1.7 px**, clones still 0. Promoted
   (`mid_reef.png` + `bg_reef.png` rebuilt, manifest refreshed); mid determinism
   **0 px**, `floor_gate` **10/10**, `caustics_gate` ALL LAWS PASS, `check_all`
   quick **9/9**. A/B: `evidence/reef/reef05_mid_gap_ab.png`.

   Next by the numbers: `fg_left`'s 155 px bare stretch at the sand line (its
   frame covers 45% of its own span above the seam) — an art call, since the
   foreground frame's job is to anchor that corner.

   **Neighbour contact, and three fixes that each failed a constraint
   (2026-11-16, third pass).** The probe now measures the story's "minimum overlap
   between neighbours" per ELEMENT, on the placed silhouettes (not bounding
   boxes — `base`/`settle` move and fade a footprint). Every reef mass is
   classified by its best contact with any vertically-overlapping neighbour:

   | class | meaning | bg | mid | fg_left | fg_right |
   |---|---|---|---|---|---|
   | touch | silhouettes intersect | 40 | 11 | 5 | 5 |
   | **seam** | within 8 px, not touching | 0 | **1** (x=30) | 0 | 0 |
   | **near-miss** | 8–24 px, a broken chain | **1** (x=1118) | 0 | 0 | 0 |
   | isolated | > 24 px; may be a deliberate channel | 0 | 0 | 0 | 0 |

   Props shorter than 40 px are skipped (a sponge in a gap is detail) and empty
   masks are skipped (they are the transparent placeholders the photo heroes bake
   over). A first pass counted every pair and fired on 11 "islands" in the far
   band; that was the metric being wrong, not the art.

   **Three measured fixes, all rejected:**
   1. move the back-row lobe right 6 px → the layer crop shrank **1003 → 997 px**,
      moving the whole mid band's origin;
   2. move the cluster-A rock left 6 px → silhouettes still needed **21 px** of
      dilation (they meet in x but not in y);
   3. raise the rock 10 px → seam unchanged; the two shoulders meet in x, not in y.
   A fourth, on the far band: deepen the mound corals' `settle` 12 → 18 fixed the
   12 px floating coral at x=1118 but produced a **seam** elsewhere — trading a
   near-miss for a worse class. All reverted: `mid_reef` and `bg_reef` still
   rebuild **0 px** against the shipped bytes, so no art changed this pass.

   What did land is a builder correctness fix: the far band now chains segments on
   the **actual silhouette right edge** rather than the nominal bbox (a ragged
   rock's bbox overstates its extent, so the next segment could start past it).
   It is a no-op on the current seed — the layers remain pixel-identical — but it
   removes the mechanism that produced the x=1118 near-miss.

   **Next:** the two remaining contacts are a geometry-placement decision, not a
   parameter tweak: the mid seam needs the lobe and the cluster-A rock to
   interpenetrate in y, and the far-band coral needs a rock whose dome reaches it.
   Both move silhouettes that the eye should judge.

   **Recorded gap — the sand floor cannot be rebuilt (measured 2026-11-16).**
   `determinism_check.py --floor` now reports it every run: the shipped
   `sand_floor.png` is **not reproducible** from the current code.

   | path tried | drift vs shipped |
   |---|---|
   | `build_scene.build_floor` (fresh build) | 95,140 px |
   | `floor_fix.rebuild_floor(occ)` | 95,031 px, max delta 79, rows 183–187 differ across the full width |
   | the same with `no_tr=True` | 114,347 px |
   | rebuild + F2 tone (0.32/694) + F3 anchor (0.55) | 27,998 px |
   | rebuild + F2 (0.16/700) + F3 (0.30) | 47,789 px |

   None reaches zero, so the shipped floor's provenance is not in the tree
   (v0.25.16-era terms, possibly hand-tuned). The floor is therefore **not
   promoted** and the check reports rather than fails (`--strict` fails), so a
   known gap cannot train people to ignore the tool.

   **The rebuilt floor is also bad art, not just different bytes** — judged as a
   coherent candidate set (candidate `mid_reef` + candidate `sand_floor` + the
   candidate manifest): `floor_gate` **FAIL G1** (strip **+86.6** luma vs the
   +55 limit, edge ratio **1.586** vs 1.25; row delta 27.5 is inside its 35
   limit) and **FAIL G3** (one unanchored bright pocket: core 205.1 / rock 38.3
   = **5.35** vs the 2.6 limit, wall dip **6.3%** vs the 8% floor, 121 px).
   G2, G4 and G5 pass, and `caustics_gate` is ALL LAWS PASS on the same set.
   So the drift is a real edge line plus an unanchored pocket, not encoder
   noise: rebuilding it needs a deliberate re-promotion with the contact anchor
   re-tuned, and the sand under every fish changes — an eye call.

1. **Depth bands with explicit jobs.** Far ridge = hazed silhouettes and low
   contrast, no detail above the fog floor. Mid mass = structural rock and
   colonies that overlap each other and the far band. Foreground = darker,
   cropped frames that partly leave the frame. No band may contain two objects
   with the same silhouette.
2. **Density targets, measured.** Per band: silhouette coverage of the sand
   line, minimum overlap between neighbours, and a repeated-silhouette count
   of zero. Establish the baseline from the studio composition first, then
   hold the numbers as gates.
3. **Replacement ladder, one object per milestone, in order of screen
   prominence:** finger-coral tube clusters → sponges → urchins → cauliflower
   clusters → the far-band silhouettes. Each replacement goes through the
   established hero path (source scan → sidecar provenance → linear fog and
   contact → F1 tail → floor and caustic gates → simulator A/B at actual
   size).
4. **Vegetation per band**, base-anchored, with per-instance timing variation
   (shipped in v0.25.19) and no repeated silhouette between instances; rooted
   in crevices rather than standing on the sand line.
5. **One light model.** Every replacement inherits its layer's fog at its
   contact row, the same contact pool, the same night tint, and no doubled
   shadow. Layer tails and tapers stay below the frame so no alpha cliff and
   no decorative edge appears inside it.
6. **Anchors follow geometry.** *(Implemented 2026-11-16 — see below.)*
   Graze spots, the cleaning station, hide spots and fish-collision proxies must
   be re-derived from the built layers instead of hand-listed pixel coordinates,
   so a replaced colony cannot leave a fish grazing at empty water.

   **Done for the Roku anchors.** `tools/fish-render/scenery/reef_anchors.py`
   reads the shipped `mid_reef`/`fg_left`/`fg_right` alpha and emits
   `source/reef_anchors.brs` (a generated file the behaviour reads through the
   existing `grazeSpots()` / `cleanerWaypoints()` / `hideSpots()` /
   `territoryZones()` / `stationSpot()` functions, so no call site changed).
   Role laws: a side graze needs reef at the point *and* open water 14 px in front
   of its `face`; a top graze sits within 6 px of the measured surface; a hide
   spot needs ≥ 50 px of opaque reef below; a cleaner waypoint hovers 8–80 px
   above the surface in open water; the station is 0–12 px above the surface and
   its stored `top` matches it; a zone centre is open water ≤ 80 px above a head.

   Measured before/after, same laws, same layers, **no art change**:

   | | anchors | hit | miss |
   |---|---|---|---|
   | hand-listed tables (git HEAD) | 18 | 12 | **6** |
   | derived (`reef_anchors.brs`) | 18 | **18** | 0 |

   The six hand-listed misses were real drift: two side grazes had rock on their
   approach side (a fish would have grazed from inside the reef), one side graze
   no longer touched rock at all, one top graze sat 19 px *below* the local
   surface, one cleaner waypoint hung 113 px above the reef, and the station's
   stored `top` was 26 px stale (582/594 vs the measured 620 surface). The
   derivation searches a ±32 px window for a face with an open approach and flips
   `face` when the rock is on the wrong side.

   `reef-anchors` is a blocking `check_all` stage, so a layer change that leaves
   the anchors behind now fails the suite. Still open: the fish-collision proxies
   (the Roku channel has none — collisions are the WebGL studio's) and the runtime
   witness on the device: the coordinates moved, so the graze/hide/cleaner paths
   have changed and need the eye on hardware.

### Acceptance

Per-band coverage and overlap inside the measured targets, no repeated
silhouettes, every contact anchored, no plane edge or alpha cliff inside the
frame, floor and caustic gates green, and day/twilight/dusk composites plus a
motion review at actual display size. Each milestone ships one replacement so
the scene improves continuously rather than in one risky rebuild.

## REEF-04 — Sand, caustics, shafts, shadows, bubbles, and marine snow

**Priority/status:** M2 / Moving caustics shipped in v0.25.15; static sand/reef
contact and bottom-edge correction shipped in v0.25.16.

### Current caustics evidence

The v0.25.14 composite shows a continuous white polygonal net over the sand and
a clipped bright line at the screen bottom. `tools/fish-render/scenery/caustics.py`
uses narrow Worley F2−F1 ridges (0.075 width), two translating textures, and a
top fade but no bottom fade. Baseline day alpha is mean 0.033 / p95 0.192 /
maximum 0.302 for layer A and mean 0.012 / p95 0.071 / maximum 0.110 for B.
The v0.25.15 correction addressed pattern geometry and final-composite contrast
rather than hiding the defect with global opacity: the largest connected visible
component shrank from 100% to 17% of band width and all `caustics_gate.py` laws
pass. Day/twilight stills and motion were reviewed at actual display size.

v0.25.16's reviewed C5 candidate combined a below-frame `mid_reef` alpha tail,
localized near-sand tone correction, and pre-fade contact occupancy. The real
simulator's bottom step improved 71.7→20.2 day and 43.5→11.6 twilight, with no
crop or vertical seam; the absolute `floor_gate.py` release laws pass. The
static TR term was measured a no-op and deliberately left unchanged. Natural
reef contact plus min-plate dapple residue remains documented in the evidence,
not hidden by a weakened gate.

### Sand

- Use a shared 3D substrate with restrained ripple geometry/normals, multi-scale
  grain, shell hash, and rubble fields.
- Accumulate sand against rock/colony bases and in ledges; add contact AO.
- Fade and soften with distance. Remove obvious texture repetition.

### Caustics and shafts

- Replace the high-contrast white net with finer, lower-contrast evolving light.
  Two translating textures may remain the base, but add slow shape evolution.
- Project one world-space light field onto sand, rocks, coral, and fish. Modulate
  by surface orientation, AO, and depth; do not paint every screen rectangle
  uniformly.
- For Roku fish, prototype a small number of position-selected caustic variants
  for near specimens only after the base light is coherent.
- Use fewer and softer shafts. Avoid stacking static baked rays and conspicuous
  moving wedges. Shafts taper into haze and never expose a plane edge.

### Shadows

- Use a larger effective source and colored ambient fill; avoid hard black
  silhouettes on the sand.
- Derive Roku shadow position, width, blur, and opacity from virtual depth,
  height, body size, and light direction rather than one fixed horizontal line
  and two ellipse sizes.
- Suppress or correctly clip shadows over reef geometry.

### Bubbles and particles

- Give bubbles a transparent center, thin rim, asymmetric highlight, slight
  growth, and gentle wobble. Concentrate continuous bubbles into one or two vent
  plumes; mouth bubbles remain rare.
- Use soft, variably sized, depth-faded marine snow at low contrast. Avoid bright
  square points.

### Acceptance

The scene has living light without a wire-net floor, flat vertical light cards,
hard shadow stickers, glowing bubble dots, or conspicuous particle pixels.
All effects agree with the same depth and light direction in the final Roku
composite.
