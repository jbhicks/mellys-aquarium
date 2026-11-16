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

0. **Measured baseline (2026-11-16).** `reef_density_probe.py` reads the layer
   builder (not a preview) and reports, per band:

   | band | cover | max gap | elements | clones (IoU ≥ 0.90) | suspect (0.80–0.90) | worst |
   |---|---|---|---|---|---|---|
   | bg_reef | 1.000 | 0 px | 48 | **3** | 71 | 0.91 |
   | mid_reef | 0.698 | 240 px | 17 | **1** | 4 | 0.91 |
   | fg_left | 0.676 | 136 px | 8 | 0 | 0 | 0.80 |
   | fg_right | 0.863 | 59 px | 8 | 0 | 0 | 0.80 |

   The clone line is **0.90**, calibrated rather than chosen: the shipped mid band
   held two *Pocillopora* clumps at 0.91 that read as the same object, while a lobe
   coral and a finger coral sit at 0.84 and read as different animals (this
   normalised-outline metric is dominated by the body ellipse). 0.80–0.90 is the
   eye queue, ≥ 0.90 is a clone. Baseline numbers live in
   `reef_density_baseline.json`; the probe fails on any clone and on coverage/gap
   regression, so it is a gate, not a chart. It is **not** wired into
   `check_all` while the far band still fails it — that band is the recorded next
   rung, and a blocking stage that is knowingly red teaches people to ignore the
   runner.

   **First fix (mid band, lever `REEF_DENSITY=1`, default off = shipped bytes):**
   `cauliflower()` gained an optional `lobes` outline; the second clump is baked
   with the same 80×65 footprint and a 5-lobed rim. Measured: mid clones **1 → 0**,
   worst pair **0.91 → 0.84**, cover and gap unchanged (0.698 / 240 px, so the
   composition did not move). Same-footprint matters: a first attempt also widened
   the clump, the layer crop grew 191 → 193 px, and `floor_gate` G1 caught a 2 px
   composition shift — the gate doing its job on a change that looked harmless.
   Gates on the candidate (tail-applied, as packaging does): `floor_gate` **all
   PASS**, `caustics_gate` **ALL LAWS PASS**; `REEF_DENSITY=0` reproduces the
   shipped `mid_reef.png` at **0 px**.

   **Recorded, not fixed:** the shipped `sand_floor.png` is **not reproducible**
   from the current code — a fresh build differs by 95,140 px, and `floor_gate`
   fails G1/G3/G5_step on that rebuilt floor *with no art change at all*. So P0
   determinism currently holds for `mid_reef` only, and any mid-band geometry
   change that alters the layer crop cannot be gated until the floor is rebuilt
   and re-promoted. The far band's 3 clones are the next rung of the ladder.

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
6. **Anchors follow geometry.** Graze spots, the cleaning station, hide spots
   and fish-collision proxies must be re-derived from the built layers instead
   of hand-listed pixel coordinates, so a replaced colony cannot leave a fish
   grazing at empty water.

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
