# Reef and water stories

Goal: replace a sparse collection of unrelated props and painted strips with a
single layered reef that has plausible geology, rooted life, coherent light,
and usable space for fish.

## REEF-01 — Correct rock dimensions, placement, and contact

**Priority/status:** M2 / **DONE 2026-11-19** (option B: authored heights kept,
plan extent clamped to 1.6x height; probes re-run, evidence in DECISION-LOG;
"several genuinely different rock assets" remains open for REEF-02's hero
composition — rotation variety only so far).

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

**Priority/status:** M2 / Ready; depends on REEF-01 geometry. DETERMINISM
CLAUSE (7) CLOSED 2026-11-20 by measurement: baseline `build_scene.py`
reproduces the committed `images/scenery/mid_reef.png` (sha `23ccab68…`,
post-v0.25.27) BIT-IDENTICALLY, **(lineage SUPERSEDED for mid_reef only
2026-11-22 by §REEF-06d: the layer is now the REEF-06c 3D-baked wall, sha
`6b7f37db…`, bake-determinism proven x2 bit-identical by the lane; the builder
keeps its own bit-reproducibility for every other layer — loud re-pin, not a
quiet break)**, and two consecutive builds are bit-identical
(seeds pinned per plant, compositing clamped). The clause's baseline sha
`16da1685…` is the pre-v0.25.27 value — the promotion it named as blocked
already shipped (`821e2c4`), and reproducibility holds at the current bytes.
Plant cutouts: build completes with zero restore needed. Remaining REEF-02
clauses (1-6) are composition/bake work continuing via REEF-03/05 hero batches.
DECISION-LOG 2026-11-20.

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

**Priority/status:** M2 / **Done (closed into `REEF-05` by human word
2026-12-24, `APPROVALS` row 116):** scan de-light, pigment-only relief,
quadratic base-anchored soft-life sway (`soft-life-sway` gate), promoted
`porites`/`montipora`/`coral_piece` scans, and fan batches closed; remaining
hero-distance procedural-kit replacement folded into `REEF-05` standing hero
batches. *(Historical shipping record below:)* Brain-coral scan hero shipped in v0.25.17; Pavona plate
replacement is simulator-verified in the v0.25.18 source baseline with device
deployment pending. **Scan de-light clause shipped in the WebGL studio
2026-11-19** (mip-normalised luma de-light + albedo-as-height removed;
measured, DECISION-LOG). Hero-asset replacement of low-fidelity pieces
remains — art-class work needing its own small batches. MATERIAL SOURCES
ADOPTED 2026-11-20 (`tools/reef-photo/ref/`, licenses verified): NOAA PD
*Nicella* hero fan (3840×2160) + PD *Pavona* plate + CC BY 4.0 *Gorgonia
ventalina* — fan silhouette and pigment refs are now bake-safe, so the
hero-replacement batch can start without the AI key. BATCH 1 PIECE 1 SHIPPED
2026-11-20: kit `coralFan` rebuilt as a planar netted sheet (photo law, rig A/B
`shots/REEF03_fan_AB.png`, -29% verts, magenta palette replaced with measured
olive/plum family). Batch 2 named by `reef_detail_density`: the `fan_med` SCAN
is the sparsest on-screen family WITH measured headroom to refine — BATCH 2
SHIPPED 2026-11-20: refined 44,998 -> 71,998 faces (72k target, 0.95x-source
cap), gate shows 2,269 fpk = off the NEEDS list (`shots/REEF03_fanmed_AB.png`);
named batch 3 = the scan's near-black tank pigment vs the adopted photo law.
BATCH 3 SHIPPED 2026-11-20: the black was a capture-residue all-zero COLOR_0
x auto-vertexColors vetoing the (alive, orange/plum/olive) textures — one-line
tuneScanMaterial fix; rig A/B x2.50 on paired branch pixels, in-page census:
only the 7 fan_med groups flip (`shots/REEF03_fanmed_tone_AB.png`). Art
question CLOSED 2026-11-20 by adopted evidence: the reef hosts TWO lawful fan
species — kit coralFan follows the Gorgonia olive/plum law, the fan_med scan
follows the adopted NOAA PD *Nicella* tan/olive law (DECISION-LOG; measured
families match). Kept as-is; no bytes to change. HERO-REPLACEMENT BATCH OPENED
2026-11-20: porites family intake done — Smithsonian CC0 *Porites compressa*
scan (topology-clean, 19.5x headroom, one-hero evidence decisive, DECISION-LOG);
fleet swap queued behind review; montipora INTAKED 2026-11-20 (same rules, A/B clean, 12.5x, +7% form match); coral_piece INTAKED 2026-11-20 with form condition (provenance corrected — CC-BY source, published-mesh ceiling; Spongia graminea CC0 scan, 20.3x; role-splits low-piece vs tube-bouquet showpiece). THREE OF THREE NEEDS families intake-complete; FLEET-SWAP CANDIDATE BATCH EXECUTED 2026-11-20 (`pilot/reef03_fleet_swap_ab.py`): 17/17 scan instances placed under the real loader law (normalizeCoral copy + exported tuneScanMaterial + patchCausticField), grounding min-y == -8.02 on all, contact pool preserved/darker, zero pageerrors, relief gain decisive (`REEF03_SWAP_*` shots). Two named promotion levers open: per-family pigment tint (type specimens are bone/beige) and porites chunk-proportion placement. PROMOTED 2026-11-20: main.js CORAL_SCANS now serves the CC0 scans under the measured per-family pigment law, coral_piece role-split in defs, porites h 1.1->1.5 with cluster coverage named as the upgrade; census NEEDS cleared for porites+montipora, fleet median 3,764->5,683 fpk. DECISION-LOG 2026-11-20.
`coral_piece` source recorded above (CC-BY *Spongia graminea* intake 2026-11-20, promoted; orphan TBD line retired 2026-12-24).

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
plates, and recursive branches. Scans vary greatly in source fidelity. Scan
treatment (post 2026-11-19): textures are de-lit in-shader (mip-4
low-frequency luma divided out toward each texture's own mean; witness knob
`window.__scanDelit`, 0 = the old law); bump is pigment-only for the probe,
shipped scale 0 — relief is geometric. Fan motion law updated after this note: quadratic base-anchored `fsw` sway is now pinned by the `soft-life-sway` gate (stalk anchored, `famp=0.022`).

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

## REEF-06 — Compose one reef, not a collage of props (top visual priority)

**Priority/status:** M2 / Done (V-82 = A mild floor lift signed and promoted 2026-12-24, APPROVALS row 117 / hub V-82): fg_left.png, fg_right.png, and mid_reef.png promoted from sha-pinned candidate A (alpha outlines byte-equal to shipped; sand_floor, bg_reef, and manifest untouched); opaque <25 luma dropped on fg_left 36.52% to 1.68%, fg_right 22.43% to 0.82%, mid_reef 18.72% to 0.46%, with 0 dark pockets >=50 px on all three layers; all 4 REEF-06e levers, Option A sand-occlusion, and V-16 shadow-floor direction now closed; deployed + LIVE on `.158` in `v0.25.49`/`v0.25.50`

### Current evidence (the sticker problem)

The scene reads as a row of independent cut-outs on a sand line, not a reef:

- every object sits at nearly the same depth, so there is no occlusion and no
  sense of a reef wall receding into water;
- the same green porous boulder silhouette repeats at least four times across
  the frame;
- scale, texture resolution and lighting are inconsistent from object to
  object;
- the far band is flat teal silhouettes, and the caustic pools read as a
  spotlight rather than as light moving through water.

**Root cause: the composition method, not the asset quality.** `build_scene.py`
places independent procedural/scan elements at fixed x/y coordinates and
composites them into static layers. There is no shared 3D scene, no depth
ordering, no occlusion, and no consistent perspective. Swapping one prop for a
scan improves the prop and changes nothing structural.

### Required approach

**Bake the reef from ONE composed 3D scene** rather than from independent
props:

1. Build a single 3D reef set from the licensed scans already in the repo
   (rocks, corals, sand, encrusting life) with **one camera, one light rig, one
   fog/extinction model and one tone transform** — the same rig the fish use.
2. Compose a real structure: a back ridge that occludes the mid ground, a few
   large hero colonies with side branches and overhangs, rubble and encrusting
   life between them, and sand channels. No evenly spaced identical boulders,
   and no repeated silhouettes within a band.
3. Render the **far / mid / foreground layers FROM THAT SCENE**, with depth
   and object-ID buffers, so occlusion, scale falloff, atmospheric extinction,
   contact AO in crevices and frame cropping all come from the same geometry
   rather than being painted per prop.
4. Export those layers in the existing static-layer + manifest format
   (plus sprites), with the F1 tail/taper laws intact, and **derive the
   anchors** (graze spots, cleaning station, hide spots, collision proxies)
   from the composed scene's projected geometry instead of hand-listed pixels.
5. Keep the runtime contract unchanged: baked look, live behavior. This is a
   content/composition change, not a renderer rewrite.

### Acceptance and evidence

- A/B at actual display size against the current scene: the candidate reads as
  one place, not a strip of props. No repeated silhouettes in a band, real
  occlusion between bodies, and contact shadows that match the geometry.
- REEF-05 per-band measurements (coverage, overlap, repeated silhouettes) pass
  on the new composition.
- Anchors provably land on surfaces in the built layers; fish pass behind and
  in front of the intended bands.
- Floor and caustic gates, `fish_gate --photo`, package identity and a
  production simulator A/B all pass, with a motion strip and a day/twilight/
  dusk composite.
- **Stop rule:** if two composed candidates still read as a collage, return
  the evidence and alternatives instead of shipping more stickers.

### Gate + measurement — 2026-11-21 (transplanted to `main`)

The candidate-mode gate written for this story (2026-11-17, unmerged on
`feat/fish-integrity-milestone`) now lives on `main` in `reef_density_probe.py`
(`--candidate DIR`, `--selftest`, `--expect-fail`): C1 repeated silhouettes,
C2 depth-order/real occlusion, C3 contact-footprint shadows, all judged from the
candidate's own PNGs + manifest. Selftest calibrates both ways: a synthetic
composed scene passes all three, a synthetic flat collage fails all three
(exit-code contract verified). First measured verdicts on THIS tree's bytes:
candidate-C (`tools/fish-render/scenery/composed_c/`) **fails all three laws**
— C1 two bg_reef clone clusters, C2 fg covers only 0.046 of the mid body
(DEEP_MIN 0.06), C3 orphan shadow components (24% of shadow mass with no body);
the SHIPPED scene passes C2 (0.121/0.169 — the central-arch era lifted far->mid
over the law; the branch-era reading was 0.032) and C3, and still trips C1's
visible-silhouette family repeats — the known gap behind builder-mode's 0 clones
(the clone fix was parameter-level). The gate now fails exactly the defect
class this story names; candidate C must pass it before any promotion review.
**Failure attribution (same day):** in `composed_c/` only `mid_reef.png` differs
from shipped bytes — bg/fg/sand are identical fallbacks. C1 therefore belongs to
the SHIPPED bg ridge (pre-existing family repeats, the known builder-mode gap),
not to the candidate; C2 (fg covers 0.046 of the mid body) and C3 (the 19.7k-px
orphan shadow pool over the right-hand sand) are both caused by the one new
layer: the 3D mid wall is too narrow/low on the right to occlude the fg or cast
the shadow its composite paints — the same right-side gap the G2 open-sand law
already blocks promotion on. One composition fix (widen/raise the right-hand mid
to the shipped layer's silhouette envelope) is measured to clear all three of
the candidate's faults; the bg C1 family repeats stay a shipped-scene lane item.

### Iteration rounds — 2026-11-21 (correction-loop cap reached on rock_09 placement)

The attribution's "one composition fix" prediction was tested and did NOT hold,
measured: two materially different extensions of the mid wall with the current
`rock_09` asset (the lane's correction-loop cap) both fail:

- **Attempt 1** — four near-right rocks (z -10..-13, base -14.5): C2 fixed
  (0.075->0.319 upper-body cover), C3 fixed, BUT mid_reef tripped **C1** (a
  4-member same-rock family cluster plus a 0.906 pair) and floor **G2 fell to
  100.2** (near rocks darken open sand globally).
- **Attempt 2** — three varied-aspect rocks: C2 holds (0.299) but **C3 worse**
  (0.571 shadow-with-body) and **G2 87.9** — the near-wall class of fix darkens
  open sand by ~50-70 luma no matter the spread, because the rocks sit between
  the sun and the sand the laws measure.

Verdict: the defect is not rock placement but ASSET VOCABULARY — one rock GLB
cannot fill the right wall without cloning itself (C1's exact complaint), and
anything tall enough to occlude the fg on the right shadows the sand the G2 law
pins.

**Route 3 (pre-registered final, same day) — also RED.** The first-named escape
(`reef_head.glb` / `reef_scan_small.glb`) was voided before baking: both are the
VIVID shattered-cloud lineage, and the 2026-11-19 REEF-07 source-proof gate
blocks `reef_head.glb` for ANY production use. The only other in-repo rock-class
vocabulary is the credited coral scans; three wide LOW domes (brain/pavona/soft
at far x, bases on the seabed) were baked and measured: C2 PASSES (0.219 — the
broad bodies give the fg real mass to occlude), but C3 still fails (0.401
shadow-with-body; the 11.3k-px painted right-hand shadow pool remains largely
orphaned), C1 gains a mid_reef 3-member cluster + a 0.904 pair, and G2 open sand
falls to 85.4 — the domes darken the band too. Three materially different routes
now measured red; per the correction-loop cap the bake table was NOT shipped
(`reef_bake.js` reverted, `composed_c/` bytes unchanged) and the lane returns to
the human as a SOURCE FUNDING CALL (APPROVALS row 19): new closed-exterior
boulder scans, a re-capture, or an explicit acceptance of the candidate's
current limitations. Evidence (three labeled day composites):
`shots/C-reef06-candidateC-iterations.png` (review hub "reef06-iterations").

### REEF-06a — CC0 boulder intake (right-wall source slice, 2026-11-22)

**Priority/status:** M2 / In progress — the human answered APPROVALS row 19 on
2026-11-21 with "fetch + vet CC0 boulders", so the previously blocked source is
an executable intake lane. The three measured RED bake routes above stand as
the reason new source is needed; candidate C bytes and the gate table remain
unchanged until a source passes.

**Current evidence:** the in-repo vocabulary is exhausted — `rock_09` is the
only closed-exterior boulder and clones into C1 when repeated; `reef_head.glb`
/ `reef_scan_*.glb` are shattered-cloud (46 identity-transform parts) and
blocked for ANY production use by the 2026-11-19 REEF-07 source-proof gate.
Poly Haven's assets API is reachable with a User-Agent (~25 candidates).

**Implementation shape (dispatched per DECISION-LOG 2026-11-21):** Poly Haven
CC0 boulder candidates → trimesh closed-body pre-vet → reef law suite → green
candidates only. Measure one representative hero frame on one candidate before
any wall work (early-evidence gate). Log source, license, URL and date in
`tools/fish-3d/CREDITS.md` per the AGENTS.md provenance law.

**Acceptance:** a candidate passes the REEF-07 source-proof/topology gate
(single closed exterior; no identity-transform shards or bbox cut-planes); in
the composed candidate it clears C2 occlusion without reintroducing C1 family
repeats or dropping G2 open sand below law; one measured hero frame plus day
composite reaches the review hub; its provenance row exists. No production bake
or deploy without the orchestrator's art verdict and the separate deploy word.

**P2 hero-frame RESULT (2026-11-22, slot E-orch-reef):** `namaqualand_boulder_04`
is a **clean source** — real-render C1 max IoU 0.688 vs rock_09 (clone line 0.90),
G2 bit-identical (zero darkening; the "anything tall darkens G2" hypothesis did
NOT reproduce — production occupancy excludes the right corner from the G2
population), hero composite reads as a warm-brown rounded mass closing the right
corner, visibly a different family from the grey slabby wall. BUT the same lane
found **two instrument bugs that void the REEF-06 measurement lineage**: (1)
`reef_bake.js bufToPng()` never flips the bottom-row-first `readRenderTargetPixels`
buffer — every stored bake pass is vertically mirrored (byte-identity of fresh
re-renders vs committed `composed_c/` passes proves it held for every bake); (2)
`composed_reef.build_manifest` draws the bbox-cropped candidate mid at production
x/y, and `floor_gate.compose` always composites candidate layers at production
positions. On corrected bytes: mid←fg C2 was ALREADY passing (0.097), the
right-wall "failure" was judged upside-down art, and the standing defects become
the C1 rock_09-only mid wall (pairs 0.919–0.943 — confirmed on honest bytes) and
the bg←mid pair (0.632, passes). All prior candidate numbers + hub
reef06-iterations strips are VOID pending REEF-06b.

### REEF-06b — bake instrument fix + measurement re-adjudication (2026-11-22) — COMPLETE

**Result (slot `E-orch-reef`, released; orchestrator promoted the honest
passes over `composed_c/`, keeping the void mirrored set as
`composed_c.pre06b_void`):** blast radius proven by sha — shipped
`images/scenery` bytes were never contaminated (BEFORE == FINAL, 16 files).
Determinism: geometry/ID/composed layers byte-identical x2; `reef_color` jitters
0.018% (texture settle), every gate number identical. Honest baseline vs the
void history on the committed candidate-C table:

| Law | Void (mirrored bytes) | Honest | Verdict change |
|---|---|---|---|
| C2 mid←fg | 0.0458 FAIL | **0.0971 PASS** | overturned |
| C3 | FAIL, 24% orphan shadow | **NO-VERDICT** (base coverage 0.201 < 0.25) | overturned |
| G2 open_sand | 144.97 FAIL | **151.16 PASS** | overturned |
| C1 mid wall | "right-centre" conviction | **0.919/0.932/0.943 + 5-member cluster — owners = `mid_rock` rock_09 clones 1013/1016/1017/1020** | **stands — the one real defect** |

Red route 1 re-baked on honest bytes: **C2 0.179 PASS, no new C1 repeat, G2
151.16 PASS** — the 2026-11-21 conviction (and the "vocabulary exhausted"
conclusion behind row 19) was produced by the mirrored instrument. Boulder
sweep at x27 z−15.5 yaw1.2: recommended base **y −14.16** — C2 0.115 PASS, G2
bit-identical, zero new C1 repeats, max IoU 0.696, visible crown; the P2 stored
frame was genuinely red (0.043 + 0.873 brain-coral hit). New first-true-view
art defects (authoring queue): 5/6 mid-band hero corals float 86–128 px above
pillar tops (bake world z=−8 vs mid_rock tops −11.5…−12); `mid_stag` renders at
screen x≈24 world vs table x=4 and is tiny (possibly near-culled).

### REEF-06c — right-wall authoring on honest bytes (2026-11-22)

**Priority/status:** M2 / **COMPLETE 2026-11-22 — art verdict PASSED, bytes
promoted via §REEF-06d the same night.** Lane result (slot `E-orch-reef`): the
standing C1 defect is dissolved on honest bytes — mid band went from 3 clone
pairs (0.919/0.932/0.943) + a 5-member cluster to **0 pairs, 0 clusters, worst
silhouette IoU 0.829** across 16 bodies; C2 0.648/0.109 PASS (up from
0.6323/0.0971); G2 p50 155.43 in law; determinism x2 BIT-IDENTICAL across two
full bakes (stricter than the 06b jitter tolerance). (a) hero `mid_boulder04`
placed at x27 z−15.5 h6.5 yaw1.2 base y −14.16, reproducing the 06b-recommended
m_up10 frame (31.8% visible, hidden-behind-fg 0.682); (b) clones 1013/1016/1020
replaced by vetted CC0 boulders (boulder_01 / namaqualand_boulder_06 / rock_07,
long-axis-broadside yaw), 1017 stays the sole rock_09 — solved on placement
attempt 2/2, cap respected; (c) all 6 mid colonies LANDED on measured pillar
tops (ID-pass gap ≤1 px, seats from exact `computeBoundingBox` boxes); (d) the
`mid_stag` x anomaly was the INSTRUMENT — `normalizeCoral()` double-applied the
staghorn GLB's `Sketchfab_model` wrapper (same class as `refine_coral.py`'s
2026-11-16 fix); baked-into-mesh + re-parent to root, mid_stag now projects at
its authored position. Honest disclosure kept from the lane report: two interim
gate reads showed a 0.967 pair + clusters — forensics proved those were STALE
pre-final layer files, and every number above recomputed from a re-split of the
current passes, agreeing across both split instruments and both bake duplicates.
Remaining bg_reef shipped-art clusters (worst 0.835) + the C3 shadow-coverage
no-verdict are pre-existing and out of the candidate table's reach (future
lane). Evidence: `shots/REEF-06c-{HERO,DAY}.png`, gate JSONs
`/tmp/opencode/reef06c/`. Composed the fix for the ONE standing defect: boulder_04 hero at base y −14.16 (REEF-06b sweep
rec) + de-clone the C1 wall (rock_09 clones 1013/1016/1017/1020 broken up with
the vetted CC0 boulder variety) + land the 5 floating hero corals + resolve the
`mid_stag` x anomaly. Deliverables: corrected candidate bake table, honest
C1/C2/C3/G2 re-run via the fixed instruments, hero + day composite to the hub,
provenance row staged (CREDITS merge at promotion). No production bake or
deploy without the orchestrator's art verdict and the separate deploy word.

**Legacy text (superseded by the result above — kept for the audit trail):** fix the flip
(`reef_bake.js`), the candidate layer placement (`composed_reef.py` manifest),
and `floor_gate.compose` candidate positioning; prove by sha that SHIPPED
production art was never contaminated by the flip (expected: flip lives only in
the diagnostic pass readback; if any shipped byte changes, that's an escalation,
not a fix); re-bake the committed candidate table (determinism x2), re-derive
the honest C1/C2/C3 + G2 baseline, re-run the boulder_04 hero placement (P2 rec:
nudge so more upper body overlaps the fg-skyline zone; note P2 flagged its
0.875 IoU vs the candidate's BRAIN CORAL — cross-class, needs an art eye), and
re-try red-route-1's placement hypothesis cheaply on the corrected bake table —
the 2026-11-21 "asset vocabulary is exhausted" conclusion (row 19 history) may
itself have been convicted by the bug and must be re-stated on honest bytes.
Outputs: corrected baseline table, REEF-06b-{BASELINE,BOULDER04,C1WALL} shots,
rewritten hub strips, and a DECISION-LOG history correction.

### REEF-06d — promotion + device deploy runbook (2026-11-22, human standing order)

**Priority/status:** M2 / **CLOSED 2026-11-22 — all 6 steps COMPLETE the same
night (v0.25.31 DEPLOYED + WITNESSED, DECISION-LOG 2026-11-22).**
Steps 1-5: art verdict on
`REEF-06c-{HERO,DAY}` vs `REEF-06b-BASELINE` (PASS — clone wall became a varied
massif, hero closes the corner, continuous band); step 2 copy verified minimal
by sha — ONLY `mid_reef.png` (23ccab68->6b7f37db) + `manifest.json` differ,
bg/fg/sand byte-identical, sprites/instances/caustics/sway/night_tint blocks
identical, geometry x101 y424 1176x239; step 3 anchors re-derived AFTER the
copy — `reef_anchors.py --write` + `--check` = 14/14 hit, 1176/1280 surface
columns (was 1001); step 4 determinism re-pin recorded (see §REEF-02 note);
step 5 shipped-bytes gates: density ALL PASS + caustics ALL LAWS PASS on the
new bytes, floor_gate G2 needed the documented RE-PIN (154.53 -> 112.77, code
comment + DECISION-LOG: NEW art on the OLD open-sand population reads 155.43 —
inside the old band, so the sand did not darken; the ~40k newly-open pixels are
the arch undercuts exposing inherently darker deep-sand, p50 108 — a population
shift by art verdict, not a regression). CREDITS merged from the lane's staged
PROVENANCE (4 CC0 Poly Haven boulders, per-asset author/page/date + intake GLB
shas re-verified against disk). Step 6 EXECUTED the same night: build_version
31, `check_all --deploy` 14/14, zip sha identity MATCH on-device, runtime
v0.25.31 witnessed (hub card `reef-to-device`). Human standing order
2026-11-22 (DECISION-LOG): **deploy after major features**, with the
bottom/rocks/coral changes named as the priority payload, then refine the
sticker look further. When REEF-06c returns its corrected candidate
(boulder_04 hero + de-cloned wall + landed hero corals, honest gates green):

1. **Orchestrator art verdict** — eye-check hero + day composites on the hub
   (`REEF-06c-HERO/DAY`) against `REEF-06b-BASELINE` before anything moves.
2. **Promote bytes** (composed_reef.py's own documented step, made explicit):
   copy the candidate's `bg_reef/mid_reef/fg_left/fg_right/sand_floor` PNGs +
   `manifest.json` over `images/scenery/`. Today the candidate differs from
   shipped ONLY in `mid_reef` (geometry x101 y339 1134x324 vs shipped x37 y470
   1003x248) — 06c's float fixes may move more; diff before copy.
3. **Re-derive anchors:** `reef_anchors.py --write` then `--check` (anchors
   follow geometry; the generated brs must hit the new layers). NOTE measured
   11-22: the tool has no `--scene`/candidate mode — it only reads
   `images/scenery`. So anchors are derived AFTER the step-2 copy, and the
   regenerated `source/reef_anchors.brs` lands in the same promotion commit.
4. **Re-pin the determinism lineage:** REEF-02 clause (7) pins
   `build_scene.py` -> shipped `mid_reef.png` bit-identical (sha 23ccab68…).
   A 3D-baked candidate mid_reef ENDS that builder lineage for this layer —
   re-run `determinism_check.py` against the NEW bytes, record the re-pin
   here, and keep the builder's own bit-reproducibility (other layers) intact.
   *(RETIRED 2026-11-23, never executed as written: `determinism_check.py` is
   retired — composed bytes are proven by the x2-md5 bake-slice laws + the
   promotion md5 anchors, mid_reef `717be515` / sand_floor `43f7f95d`, with
   zip_verify_art for package-vs-tree.)*
5. **Shipped-bytes gates:** `reef_density_probe.py`, `floor_gate.py`,
   `caustics_gate.py` judge `images/scenery` by default — run after copy;
   they become the new honest baseline.
6. **Deploy chain (ROKU-01 law):** bump manifest `build_version` 30 -> 31,
   `tools/package.py`, `.venv/bin/python tools/check_all.py --deploy` GREEN,
   then `tools/deploy_roku.py` (password from `~/.config/roku_env.sh`, never
   printed). Wait for idle to start the screensaver — NEVER `/keydown/PowerOff`
   (strands the stick). Witness: `tools/verify_deploy.py --observe=8` — boot
   line must show the NEW version, advancing fps, zero error lines.
   The package also carries the promoted yaw cap (FA07-R3) + maomao promotion.
7. **Post-deploy sticker-refinement slice (REEF-06e, next):** ground the new
   art on-device — caustics/wet-specular audit over the new coral vocabulary,
   C3 contact-footprint check on the hero boulder, and per-instance sway rates
   if the hero corals read static beside live ones.

No deploy before steps 1-6 complete; an inconclusive gate is a blocker, not a
green.
### REEF-06e — post-deploy sticker-refinement pass (VERDICTS RULED 2026-11-23; REEF-06e-P CLOSED — PROMOTED `35566f1`, rides next gated package)

**Priority/status:** M2 / **measured + ruled 2026-11-23** (two lanes: the
11-22 original died to the 23:00 reboot; the finish lane reproduced every
wiped number on current bytes — report `shots/REEF-06e-F-REPORT-06e.md`, hub
card `reef06e-verdicts`). Rulings per lever, against the four below: **L1
grounding** — scoped contact-AO candidate `sandC2` ACCEPTED (wall p90 +23.7 ->
+14.3, r07 grounded -11.2, floor_gate 10/10); residual b01 +4.55 vs the +3
law -> ONE b01-only seam pass, then promote. **CLOSED 11-23: the seam pass
landed +0.83 vs the +3.0 law in ONE attempt; REEF-06e-P PROMOTED `35566f1`
(sha-minimal: `sand_floor.png` + 2 sway rows) — hub card `reef06ep-promoted`.**
**L2 living
light** — no-op SHIPS: all 4 CC0 boulder families take the shared field, 0
clipped px (the single-sample fish-carrier caveat since CLOSED 11-23: three-way
`uCaustic` A/B proves the fish-side law live, law bytes md5-unchanged, fleet
readings 0-0.2% are the law's honest size at cruising height — DECISION-LOG). **L3 sway** — ACCEPTED as 2 manifest rows only (5 -> 9 distinct
separations, 39.2 s beat, t0 byte-identical). **L4 night tint** — NO-OP (lum/
sat in the rock band; hue outliers are angle artifacts on near-achromatic
bodies). The full documented re-bake stays rejected: 3 red laws, reference
only.

**Open question raised 2026-11-24 (VERIFY-16, hub card `reefbase-voids`):** the
L1 law capped the seam *step*, never the *floor*, so three reef-base pockets that
hold no light at all (59.5% / 34.3% / 19.1% of pixels below luma 25; worst 68.6%
under the surrounding sand) sit outside every law on record. Ruling asked: intended
openings, or fix the contact-shadow floor. Evidence
`tools/webgl/shots/REEFBASE/REEFBASE-void-probe.png`, DECISION-LOG 2026-11-24.

**Option A baseline re-measurement (2026-12-02, `tools/webgl/pilot/reefbase_void_recheck.py`, `--selftest` 4/4 PASS; tip re-measure + suite pin 2026-12-08 on `e7fa161`, stage `reefbase-void-flank` / fixture `pilot/fixtures/reefbase_void_option_a_v1.txt` — composite percents identical):**
Option A `images/scenery/` (`bdb7035`, 2026-11-27) replaced all 5 `v0.25.35` layers
after `VERIFY-16` was measured on `114750b` (`reef_base` `553 px / 0.17% < 25`).
On current Option A shipped bytes:
- **Open middle sand corridor** (`open_sand_center x=360..908, y=532..720`, `full_day`):
  `138 px (0.13%) < luma 25`, `0 void / 5 soft` — middle sand is clean.
- **Composited `reef_base` (`y=424..680`)**: `bg_sand_mid_static` (no fg) has
  `23,386 px (7.14%) < 25` across 25 blobs (`16 void / 9 soft`; top 3 voids:
  `82.0%` `sand_floor` `(306,614)..(350,652)` area `562` mean `17.3` drop `69.0%`,
  `80.2%` `mid_reef` `(127,610)..(166,662)` area `897` mean `13.9` drop `82.0%`,
  `79.5%` `bg_reef` `(103,426)..(212,464)` area `1600` mean `16.0` drop `78.2%`);
  `full_day` (with caustics + fg) has `35,141 px (10.72%) < 25` across 31 blobs
  (`23 void / 8 soft`; top 3 voids: `97.7%` `fg_left` `(234,652)..(281,677)` mean
  `3.0` drop `90.8%`, `97.3%` `fg_right` `(1156,651)..(1236,677)` mean `6.8` drop
  `84.4%`, `93.6%` `fg_left` `(111,610)..(212,677)` mean `7.7` drop `83.8%`).
- **Per-layer opaque (`alpha > 128`) `< luma 25`**: `bg_reef` `8.49%`
  (`30,596/360,393`), `mid_reef` `12.04%` (`9,918/82,393`), `sand_floor` `1.95%`
  (`4,191/215,040`), `fg_left` `40.36%` (`17,379/43,055`), `fg_right` `22.04%`
  (`12,477/56,611`).
Crushed `< luma 25` pockets sit in the Option A flank overhangs/crevices rather
than the open sand floor; any art/shadow-floor lift stays human-gated.

Original measured levers, in priority order:

1. **Contact grounding audit** — the C3 law proves footprints exist in the
   bake; on DEVICE bytes the eye also needs the shadow to sit where the rock
   meets sand at the layer seam. Probe: sample the shipped `mid_reef`/`fg_*`
   alpha bottoms vs the sand luminance band under each hero body (hero boulder
   first); any body with a visible bright rim under it is a sticker — re-bake
   that placement's AO, or add the documented painted contact darkening in
   `composed_reef.py` (same law the G5 caustic pins guard).
2. **Living light on the new vocabulary** — run `pilot/caustics_audit.js`
   against the promoted scene (three laws: sand dapple moves per band, fish
   carry the dapple 0.93..1.07, wet-not-clipped with corals MATTE rough ~0.9).
   The CC0 boulders bake with their own albedo — verify they take the shared
   caustic field, not just the rocks that were tuned for it.
3. **Motion beside the static** — hero corals read dead next to swaying
   seagrass unless they get per-instance sway (manifest `rate`/`phase`, v0.25.19
   runtime law). Candidate: subtle rate on the two nearest mid-band colonies
   only; no geometry change, no re-bake.
4. **Day/twilight/dusk parity** — the boulder family is warm-toned; check the
   night-tint path keeps them in the reef's hue family at `light=0` (the
   `night_tint` manifest block applies per layer — a hero that desaturates
   differently from its neighbours is the sticker at night).

Evidence law unchanged: honest gates + eye frames on the hub, verdict via
`grab()` composites at device scale (1280x720 downscaled check), never a bare
path.


## REEF-05 — Layered reef depth, density and detail

**Priority/status:** M2 / In progress (standing hero-replacement cadence) — V-72 E residual lane REEF-09 closed by V-78 = A (2026-12-24, `fea8fa3`: near [3, 26] keeps 3D scan, mid/far crossed cutouts stay); density, sand-line, anchor, and seam slices closed by measurement; **batch 1 landed 2026-12-25 (`5d05fc7`: 10 hero `coralFinger` bommies replaced with CC0 *Porites compressa* scan `Porites_compressa_divaricans_SI_CC0_150k.glb` in `tools/webgl/{coral,reef}.js`)**; next slice is batch 2 hero art replacement (art class)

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

   **Far-band contact fixed by raising the rock, not sinking the coral
   (2026-11-16, fifth pass).** The probe's near-miss at x=1118 was a mound coral
   floating 12 px above its rock dome. Two mechanisms were measured:

   | mechanism | bg sand-line cover | seams | near-miss |
   |---|---|---|---|
   | shipped | 0.959 | 0 | **1** (12 px) |
   | coral `settle` scaled with its width | 0.945 | 0 | 0 |
   | rock raised 3 px | 0.966 | 0 | 1 |
   | **rock raised 18 px** | **0.979** | **0** | **0** |

   Scaling the coral's settle closes the contact but *eats sand-line cover*
   (0.959 → 0.945) — the `base` fade dissolves more of the coral as it sinks, and
   the density gate caught the regression rather than the fix. Raising the rock's
   dome instead improves both: cover **0.979**, bare run 32 → 27 px, seams 0,
   near-miss 0, clones 0. The rock's own base stays under the sand line
   (602 > 551), so nothing floats.

   The shipped frame is unchanged: the build came out at y=424/h=196, so the
   promotion **crops it into the 190-row frame at y=430** (rows above 430 are never
   drawn), and build + frame + half-res reproduces the new bytes at **0 px**.
   `floor_gate` 10/10, `caustics_gate` ALL LAWS, `reef-density` and `reef-anchors`
   (18/18) green, `check_all` quick 10/10. A/B:
   `evidence/reef/reef05_bg_nearmiss_ab.png`.

   **`fg_left` sand-line gap: metric won, art lost (2026-11-16, fourth pass).**
   The frame backed the seam only for x 0–129 (`sand_cover` 0.454, a 155 px bare
   run to x=283) because its tall elements *settle below* the seam. Three
   shoulders were measured behind the lever:

   | attempt | sand_cover | bare run | verdict |
   |---|---|---|---|
   | reef-rock shoulder, y 548 (h 74) | 0.454 | 155 px | no change — the dome's silhouette starts at row 552, one below the seam |
   | reef-rock shoulder, y 540 (h 96) | 0.538 | 77 px | partial — a rock peaks, it does not back a seam |
   | flat plate tier (montipora 180×96 at 120,516) | **1.000** | **0 px** | **rejected on the A/B** |

   The plate closes the metric and `floor_gate` 10/10 + `caustics_gate` stayed
   green, but the A/B shows a huge lavender disc stack dominating the foreground —
   exactly the "flat disc plate tier" this story's acceptance forbids. Metric
   improved, art did not: the lever was removed and `fg_left.png` rebuilt back to
   the shipped bytes (**0 px**); `evidence/reef/reef05_fgleft_seam_ab.png`.
   Closing the gap needs a frame element that reads as cropped foreground reef,
   which is an art decision, not a parameter.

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

   **The sand floor: cause found, recipe encoded, residual recorded (2026-11-16).**
   The shipped `sand_floor.png` is the **v0.25.16 promotion**, and its contact
   shadow is derived from the *layers*. Rebuilding against today's occupancy can
   never match: the mid band has changed three times since (v0.25.18 plate,
   v0.25.27 lobe, the REEF-05 clone and gap fixes). Measured proof and recipe in
   `floor_rebuild.py`, parameters written down rather than fitted:

   | term | recorded value |
   |---|---|
   | occupancy | git `319e04e` (the commit that introduced the shipped bytes) → mid/fg layers |
   | F3 anchor | `add_cap 0.30` (0.20–0.55 scanned; 0.30 is the minimum) |
   | F2 tone | `tmax 0.32, tlo 694` |
   | order | F3 then F2 |

   Result against the shipped bytes: **10,924 px, max delta 31**, and the whole
   residual is **above row 694** — the F2 tone band reproduces **exactly (0 px)**,
   so the unexplained part is the F3 anchor's effect on the asset's bottom four
   rows. That is a factor-of-nine improvement on the previous "96,815 px" number,
   which was measured against the wrong occupancy and was never the right
   diagnostic.

   **Not promoted.** `determinism_check.py --floor` now reports the pinned-recipe
   residual (and fails only with `--strict`), so the number is honest rather than
   alarming. A candidate built with the recipe **passes `floor_gate` 10/10 and
   `caustics_gate` ALL LAWS** on a coherent set, so promotion is viable once the
   F3 residual is either explained or accepted by eye — the sand under every fish
   changes, so that call is not mine to make silently.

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
   the anchors behind now fails the suite — it caught exactly that when the
   `fg_left` shoulder landed. That also exposed a derivation bug: reading the
   union of mid+fg pinned three anchors to a *foreground frame the fish cannot
   reach* (cleaner x=230 554 → 601, hide x=124 537 → 603, zone x=175 565 → 616
   once corrected). Anchors now derive from the **mid band only**, and
   `--check-legacy` is pinned to commit `c660e44` so the "before" record survives
   the migration (11/18 hit on the mid-only surface). Still open: the fish-collision proxies
   (the Roku channel has none — collisions are the WebGL studio's) and the runtime
   witness on the device: the coordinates moved, so the graze/hide/cleaner paths
   have changed and need the eye on hardware.

### Acceptance

Carried from REEF-03 (human word 2026-12-24, APPROVALS row 116): hero-distance batches also retire plastic cylinders, bare branch-tree fans, and flat disc plate tiers at hero distance, with no albedo-driven fake relief.

Per-band coverage and overlap inside the measured targets, no repeated
silhouettes, every contact anchored, no plane edge or alpha cliff inside the
frame, floor and caustic gates green, and day/twilight/dusk composites plus a
motion review at actual display size. Each milestone ships one replacement so
the scene improves continuously rather than in one risky rebuild.

## REEF-04 — Sand, caustics, shafts, shadows, bubbles, and marine snow

**Priority/status:** M2 / **Done (verified on-TV by human eye on `v0.25.51`,
`0ee3961`, 2026-12-25; `APPROVALS` row 123).** Palette 2–5 (`V-09`),
caustics/shadows/shafts (`V-20`/`21`/`22`/`24`), bubbles (`V-28`), and marine
snow (`V-31`) shipped; MS-01 `environment.brs` tier/night-shimmer fix
(`environment_laws.py` E1–E4 PASS) plus `v0.25.51` L5 caustic parity & smoothstep
`BANDS` (`61aaaab`) and Day/Sunset/Night lighting, Mach-ring retirement, and
dimmed night bubbles (`52c5a31`) verified on TV against Option A backdrop on
`.158`. *(Historical shipping record below:)* Moving caustics shipped in v0.25.15; static sand/reef
contact and bottom-edge correction shipped in v0.25.16. Shared-light-field
clause (one world-space field on sand, rocks, coral; orientation-modulated,
evolving) shipped in the WebGL studio 2026-11-19 — measured, see DECISION-LOG.
Specular audit clause (WebGL side) CLOSED 2026-11-19: witness-list stamps
11-18/11-19 on shipped bytes incl. the normals-fixed law (BOARD line 45;
DECISION-LOG). Roku caustic-variant clause remains open (device witness).
PARTICLE CLAUSES EXECUTED 2026-11-20 (studio side): bubble sprite rebuilt to
law (transparent centre/thin rim/asymmetric highlight), bubbles concentrated
into two vent plumes, marine snow given per-particle sizes; standing rig
instrument `pilot/reef04_particles_audit.js` — ALL LAWS PASS. **MARINE-SNOW
ROKU CLAUSE CANDIDATE 2026-11-29** (V-31, un-deployed): channel speck kit now
3 sizes/level with depth-fade alphas and layer-scaled speeds; harness
`tools/sim/ms01_snow_law.py` (`MS01-LAW PASS`), check_all 19/0. **MS-01
TIER/NIGHT-SHIMMER BUG FIXED 2026-12-02 (`source/environment.brs`):**
`syncPlanktonDepthTiers()` and `updateCaustics()` night shimmer still indexed
the legacy 2-region `ctx.speckDim[0]/[1]` layout after MS-01 expanded the kit
to 6 regions (`si * 2 + tint`), collapsing foreground Tier-2 motes (z=45) and
night mid/near motes down to the smallest `si=0` speck and clobbering active
`p.bright` twinkles. Fixed via `planktonRegionIdx(si, tint, nRegs)` aligning
`p.si` per tier (`0/1/2`) and preserving `p.bright` in tier sync and night
shimmer; proven red-before-green under `brs-node` (`tools/sim/environment_laws.py`
E1–E4 PASS). The row-476
tone line is the INTENTIONAL fogged-ridge silhouette (law #2; toggle +
projection + profile receipts). DECISION-LOG 2026-11-20. **STUDIO PALETTE
APPLIED + WITNESSED 2026-11-24 (`VERIFY-09`, `6ac04a4` + `b69ffb8`):** warm sand
`0xf7ddbe`, shaft amplitude `0.108`, 5-column `lattice-v2`, desaturated fog
`0x6e98ad` (`uMid==uLow==fog==bg`), violet ceiling kept. Remaining open clauses
are on the **Roku 2D translation** side: multi-frame/evolving caustics + fish
dapple variant, virtual-depth/light-skewed fish shadows (replacing the 2-ellipse
scheme in `source/main.brs:1150-1180`), and subtle shaft motion.

**Translation plan (2026-11-25, code holds until `VERIFY-14` clears build 39).**
A scenery or `source/*.brs` edit renumbers the candidate, so this slice does not
start while 39 is the open deploy word. When it does: (1) a 2–3 frame caustic
sheet from the existing world-space field, not a new shader; (2) a fish shadow
whose x, width, and alpha follow the body and the light bucket, replacing the
fixed `0.82H` two-ellipse scheme; (3) evidence is a frozen 1280×720 sim A/B on
the review hub. No deploy in that slice either.
**SCHOOL-SHADOW CANDIDATE REGISTERED 2026-11-26 — `VERIFY-20` (open).** The
shadow half of the translation has a proven candidate ahead of the rest: a
`source/main.brs` overlap-count clamp (working tree, uncommitted, not packaged —
build-39 zip `ad2395ef` unchanged, check_all quick 15/15) over the already-shipped
softer `fish_shadow.png` alpha ramp. Measured on the reef-base A/B
(`tools/webgl/shots/REEFBASE/REEFBASE-void-shadowAB-sim021-schoolcap.png`):
near-black (<luma 20) px 682/1062/1916/1540 in four after-frames vs 4670 before
(pools −60–85%, no fully black school pool); darkest blob mean luma 7.3 → 12.6–19.2;
single-fish shadow preserved ~90k px; unseeded spawns, so population-level numbers
only. Two earlier routes (tone floor, shadow-intensity) measured and ruled out —
root cause is stacked fish shadows, not the VERIFY-16 baked voids. The verdict
word is `VERIFY-20`, not this file: approve the cap + softer ramp for the next
package, or keep current shadows.

**EVOLVING-CAUSTICS CANDIDATE REGISTERED 2026-11-26 — `VERIFY-21` (open).** Two
new shapes per layer cycle every 12 s with a 6 s stagger, alongside the existing
translation. The original four caustic PNGs are unchanged. All four variants pass
`caustics_gate.py`; floor and quick suites stay green (15/15) and build 39 is
untouched. Measured A/B: `tools/webgl/shots/REEF04/REEF04-evolving-caustics.png`.
Band mean 106.56 before vs 103.51/93.28 after (no brightness lift); best-x-shift
correlation 0.678/0.693 proves the pattern changes rather than only drifting.
The verdict word is `VERIFY-21`: evolve caustics in the next package, or keep
the static pattern.

**VIRTUAL-DEPTH SHADOW CANDIDATE REGISTERED 2026-11-26 — `VERIFY-22` (open).**
The skew half of the translation's shadow clause has a proven candidate: in the
`source/main.brs` working tree (uncommitted, not packaged — build-39 zip
`ad2395ef` unchanged, check_all quick 15/15), the shadow's x skews by
`0.055 × height above sand × sun-hour direction`, capped at 18% of the
shadow-cell width (morning left, afternoon right), and a mid-bucket fish's
shadow is one alpha level fainter. The VERIFY-20 overlap cap is preserved; the
fixed centre — not the shadow art — is what changes. Measured on the frozen
frame (`tools/webgl/shots/REEF04/REEF04-depth-shadows.png`): near-black
(<luma 20) px 5320/4626 in two after-frames vs 6710 before; unseeded spawns,
so population-level numbers only. The verdict word is `VERIFY-22`: skew fish
shadows in the next package, or keep fixed-centre shadows.

**SUBTLE SHAFT-MOTION CANDIDATE REGISTERED 2026-11-27 — `VERIFY-24` (open).**
The last clause of the translation plan — subtle shaft motion — has a
measured candidate: in the `source/main.brs` working tree (uncommitted, not
packaged — build-39 zip `ad2395ef` unchanged, check_all quick 15/15),
`initShafts`/`updateShafts` place 4 shafts on an anchor-spaced lattice
(`0.10..0.73 W`), sway each sinusoidally (±4.2–5.4% W) with `y` fixed at
`-0.30 H` so no bottom or top edge ever enters the frame, and breathe each
column independently across the existing `shafts.png` cells (day 0/1,
twilight 1/2, night 2) so 2–3 columns stay bright while the others soften.
Zero new texture bytes or VRAM. Measured on the noon sim, upper-water band
y20..220, fish/clock masked
(`tools/webgl/shots/REEF04/REEF04-shaft-motion-ab.png` +
`REEF04-shaft-motion.gif`): peak luma 241.9 → 190.8 (p99.9 229.1 → 183.1 —
the random shaft pileup glare is eliminated), max adjacent row/col deltas
162/186 → 126/126 (no hard edges), column shift across t=5/13/21/29 s
98.4/12c, 140.4/12c, 106.4/11c (`cand_col_shift_ok=True`). The verdict word
is `VERIFY-24`: sway & breathe the light shafts in the next package, or keep
constant linear drift.

**TRANSLATION DEPLOYED (2026-11-27).** All four registered candidates were
signed and shipped: `VERIFY-20` school-shadow cap, `VERIFY-21` evolving
caustics, `VERIFY-22` depth/sun-skewed shadows and `VERIFY-24` sway & breathe
shafts rode v0.25.40 (deployed + witnessed), now superseded on-device by the
externally-deployed, locally identity-MATCH-witnessed **v0.25.41** package
(`817156aa…`, 19,580,590 B — build at `bdb7035`, Option A backdrop; external
deploy + local witness, DECISION-LOG 2026-11-27). Remaining open clauses:
on-device eye witness of the caustic/shaft motion against the Option A
backdrop, and the bubbles/marine-snow Roku translation.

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

## REEF-07 — Whole-floor seabed capture as production substrate

**Priority/status:** M2 / Verification — **SUBSTRATE PROMOTED 2026-11-24
(`VERIFY-10`, `114750b`):** procedural raking-grain `images/scenery/sand_floor.png`
(`4cf87f02`, derived from the CC BY 2.0 aragonite grain reference, shadow-half
redesign PASS `c68343c`, motion-under-caustics verified `PALETTE-AB3`) +
4-burrow spacing (`57e1bfdf`) packaged and witnessed in deterministic build 35
(`1342dd46`), **DEPLOYED + WITNESSED 2026-11-24 in v0.25.35** (`VERIFY-12` word: identity MATCH, boot line `v0.25.35 start`, fps 59.7). Historical note: the 2026-11-08
`reef_head.glb` 3D capture failed source-proof both as seabed and hero boulder
(2026-11-19 verdicts below); the promoted procedural grain bake satisfies the
production substrate need for `LIFE-01`. **CLAUSE 1 SOURCE-PROOF MEASURED
2026-11-29 (`tools/fish-render/scenery/glb_topology_report.py`, re-runnable,
evidence JSON in `tools/webgl/shots/REEF-07/`): `reef_head.glb` FAILS it —
46 meshes, 17,052 disjoint triangle components, LARGEST 0.36 % (431 of 119,963
tris): a shattered cloud, not a floor, same failure class as the 2026-11-19
`reef_scan_clean` verdict. No placement/integration work may proceed on this
asset; a future 3D seabed requires a new coherent capture. Comparator:
`reef_scan_clean.glb` 2 components/100 % (single-mesh, per-primitive index
restart — literal-spec figure, not anatomical proof).**

The human-generated whole-floor capture `tools/webgl/assets/reef/reef_head.glb`
(28 MB, 2026-11-08) has sat unused since ingest. Today the seabed is one
textured plane with shader caustics; a real captured floor would give the
foreground genuine relief, grain, and rock/coral contact.

### Clauses

1. **Source-proof gate first** (same law that killed `reef_scan_clean`,
   `15b783c`): measure topology before placement — is it one coherent floor
   or a shattered cloud of disconnected flakes? Report bbox, part counts,
   materials; one representative placed hero frame. No fleet-wide work until
   the asset proves itself on a single frame.
2. **Integration**: seat in tank space against the sand plane; the plane edge
   must never enter the frame (light-law 1); far fade must match the fog/
   `cfade` horizon so there is no seam; rock/coral contact keeps the REEF-01
   grounding law (no floating, no underFloor).
3. **Light**: receives the shared caustic light field (REEF-04
   `patchCausticField` orientation law) and shadow catching, like sand.
4. **Gates**: `__reefIntegration` + `__reefSilhouette` re-run (root-level
   aggregates per BOARD law), caustics audit bands still within historical
   law values, eye-check crops, `check_all`.
5. **Promotion** is separate: any Roku art derived from the floor (sand/reef
   bake variants) needs its own bake + the human's art verdict.

### Verdict, clause 1 (2026-11-19, [A]): fails as seabed — pivoting use

Source proof gate ran first, and it says no (rig evidence:
`/tmp/opencode/reefhead-hero.png` + structural forensics):
- 46 mesh parts, **all identity transforms**, each spanning nearly the full
  39×20×33-unit volume — interpenetrating sheets, not floor tiles.
- Thinnest global extent is 20 units: a floor slab is ≤2. It is one rounded
  lumpy mass — a photogrammetry **reef head (boulder)**, matching the name.
- Placement would reproduce the `reef_scan_clean` defect class, and the
  "whole floor" the story assumed does not exist as an asset in the repo.

**Decision:** this asset does NOT become the seabed. It is promoted to a
*hero-boulder candidate* for the mid reef (REEF-02/03 art class — a scanned
rock at coral-cluster scale, through `__reefIntegration`/`__reefSilhouette`
gates). The seabed clause of this story needs **new source art**: a genuine
floor capture (flat-ish, tileable or one wide slab) from the human's capture
pipeline. Until then the shader plane remains the floor and the story is
Blocked-on-source for that clause.

### Verdict, hero-boulder pivot (2026-11-19, [B]): also REJECTED — asset blocked whole

Candidate test (`pilot/reef07_candidate.py`, evidence `/tmp/opencode/reef07-cand.json`,
`reef07-{hero-cand,yaw2.4,yaw4.1}.png`): scaled to 1.7u crown, seated at
(0,-7.5) with rock-class material treatment (de-light tune, PSYCHE tint,
shared caustic field). **Numbers pass**: +1 scanRock body, base fusing band
17→18 (3 bodies fused 0.09-0.27), isolated 97→96, floating 0, baseGapMin
unchanged 0.041, no new sliver/intersection, seam identical (n1/4px) — the
rig pipeline for future candidates is proven green. **The eye fails**: all
four yaw frames expose interior geometry — a flat rectangular bbox cut-plane
shelf, rainbow texture bleed on undersides, dense black speckle, and paper
thin shard "legs". Same defect family as clause 1 (46 interpenetrating open
sheets of a scan volume), now measured at production scale; no rotation
saves it. The asset is blocked for ANY production use until re-captured
(closed exterior, single boulder, no bbox cuts). Story: Blocked-on-source for
both clauses; the integration methodology it proved stays as `pilot/` tooling.

### Reversal

Asset is git-ignored; the scene keeps the plane until a real floor asset
arrives and passes clause 2. The boulder-candidate pivot is reversible by
simply not registering it in `loadReef` — no production code exists yet.

## REEF-08 — Plant and foliage motion quality

**Priority/status:** M3 / **Done (verified on-TV by human eye on `v0.25.51`,
`0ee3961`, 2026-12-25; `APPROVALS` row 123)** — promoted 2026-12-09
(human-authorized) and refined in `v0.25.51` (`e9e64e3`): 32f @ 9.6 fps
smooth-surge plant sheets (`seagrass`, `limu_a`, `limu_b`) + 16f @ 4.8 fps
`anemone`, de-haloed cutout edges (`0.92–1.09×`), decorrelated per-instance
clocks (`plant_motion_probe.py --strict` **8/8 PASS**, `sway_rate_test.py`
**S1–S5 PASS**, decoded plant RAM **2.40 MiB <= 2.44 MiB**), separated `seagrass`
tufts without dark oval drop-shadows, warm coralline-amber `anemone` tucked into
the `fg_left` crevice, and grounded `limu_b[0]` — verified on TV on `.158`.

**Report (human):** foliage/plants currently look bad and the motion is very
low-framerate.

**Existing fact:** plant (sway-sheet) motion runs on a global 16-frame /
4.8 fps clock (`images/scenery/manifest.json` `sway`, consumed by
`swayFps()`/`updateScenery()` in `source/main.brs`), with optional per-instance
`rate`/`phase` (v0.25.19).

### Measured Diagnosis (2026-12-02, `tools/fish-render/scenery/plant_motion_probe.py`)

Both motion strobe **and** Option-A compositing defects are confirmed on the
actual shipped `images/scenery/` bytes (decoded plant RAM = **2,560,192 B = 2.44 MiB**,
`2/8` probe laws pass):

| Sheet | Cell × frames | Playback / hold | Tip span | Max single-step jump | Worst step | Max sil. churn | Base drift | Edge/core halo |
|---|---|---|---|---|---|---|---|---|
| `seagrass` | 114×91 × 16 | 4.8 fps / 208 ms | 25.55 px | **9.75 px** (38.2%) | `f01→f02` | **42.4%** | 0.49 px | 1.05× |
| `limu_a` | 118×151 × 16 | 4.8 fps / 208 ms | 32.31 px | **11.51 px** (35.6%) | `f01→f02` | **44.1%** | 0.99 px | **1.23×** |
| `limu_b` | 80×101 × 16 | 4.8 fps / 208 ms | 22.24 px | **6.80 px** (30.6%) | `f01→f02` | **39.6%** | 0.67 px | **1.19×** |
| `anemone` | 91×41 × 16 | 4.8 fps / 208 ms | 5.08 px | 1.58 px (31.1%) | `f00→f01` | 15.6% | 0.07 px | 0.97× |

1. **Primary motion defect — 4.8 fps hold (12.5 display frames @ 60 Hz) + spiky
   3-harmonic `_surge` (`peak/mean velocity = 2.49×`, `max|ds/dph| = 1.421`):**
   during `f01→f02`, tips jump **9.75–11.51 px** in a single 208 ms snap (3–5×
   seagrass blade width, flipping 40–44% of the silhouette in one tick) while
   adjacent fish/bubbles glide at 60 fps. `limu_a` moves **21.18 px (65.5% of
   its entire swing)** across just two ticks (`f01→f03`).
2. **Runtime sub-frame interpolation test (0 extra RAM) — rejected by eye:**
   symmetric half-step 12-band horizontal `roRegion` shear on the existing 16f
   sheets drops max tip jump `9.75 → 2.18 px` (`26–34` eff fps) with max `1 px`
   adjacent-band seam, **but** 3× visual inspection shows visible 1 px
   "venetian-blind" horizontal cut lines slicing across thin 2–3 px vertical
   seagrass blades, and leaves all compositing defects unaddressed.
3. **Option-A compositing & art defects (shipped `images/scenery/`):**
   - `limu_b[0]` `(342,461)` and `limu_b[1]` `(862,457)` (`behind_mid`, z=7)
     are **80.8% (`2,347/2,904 px`)** and **87.2% (`2,533/2,904 px`)** occluded
     from above by Option-A `mid_reef.png` (which cuts off horizontally at
     `y=540` across `x=350..980`), leaving two severed bottom stumps on open sand.
   - `limu_b[2]` `(572,520)` floats in the bright open sand channel with
     `shadow=0.0`, **7.2% top tip sliced** at `y=540`, and mismatched cool
     blue-grey `fog=0.38` baked for the pre-Option-A dark reef.
   - `limu_a` (`1.23×`) and `limu_b` (`1.19×`) exhibit bright cutout edge halos;
     `seagrass` (`64 px` bottom clip) and `anemone` (`44 px` bottom clip) clip
     their contact shadows at the frame bottom.
   - **`tools/sim/sway_rate_test.py` currently FAILS S5 divergence** on shipped
     `images/scenery/manifest.json`: REEF-06d (`4578a05`) wiped the v0.25.19
     per-instance `rate`/`phase` entries and REEF-06e-P (`35566f1`) only restored
     the two `seagrass` rows (`0.96`/`1.045`), leaving all three `limu_b`
     instances locked at `rate=1.0` (`1/16` distinct relative deltas forever).

### Unblocked Code & Tooling Delivered (2026-12-02, zero art bytes changed)

- **Per-item sway runtime (`source/environment.brs` + `source/main.brs`):**
  previously `initScenery()` built a single global `ctx.swayPP` from the LAST
  multi-frame item's `frames` and drove every plant off one global `ctx.swayFps`,
  preventing mixed-framerate sheets (which are needed to raise seagrass/limu fps
  without exceeding the 2.44 MiB RAM ceiling). Added `buildSwayPP(nf, loopMode)`
  and `swayItemFps(sp, defaultFps)` in `source/environment.brs` and per-item
  `item.pp` / `item.fpsScale` in `source/main.brs:initScenery`/`updateScenery`
  (100% bit-identical on shipped 16f @ 4.8 fps bytes; `sway_rate_test.py` S1–S4
  unchanged; proven under `brs-node` in `tools/sim/environment_laws.py` E5 with
  mixed 32f@9.6fps + 16f@4.8fps sheets).
- **Smooth surge waveform opt-in (`tools/fish-render/scenery/plants_photo.py`):**
  added `surge_mode='smooth'` (`(sin(ph) + 0.14*sin(2*ph+0.7))/1.08`, lowering
  `peak/mean` velocity `2.49× → 1.91×`) while keeping `surge_mode='legacy'`
  default bit-identical for existing builders.
- **Permanent probe & selftest (`tools/fish-render/scenery/plant_motion_probe.py`):**
  measures M1–M6 on `images/scenery/` (`--strict`, `--json`, `--selftest`
  positive + negative controls PASS).

### Concrete Art-Promotion Plan (Human-Gated Next Round)

Measured candidate benchmarks (`plants_photo.py`, `surge_mode='smooth'`, tight
frame crop) fit inside the existing **2.44 MiB (2,560,192 B)** decoded plant
RAM budget without any runtime shear artifacts:

- Re-bake `seagrass` at **32f @ 9.6 fps** (`amp=0.17`, `lag=1.40`): max tip jump
  `9.75 → 3.32 px` (or **40f @ 12.0 fps**, `amp=0.15`: `2.28 px`, churn `24.7%`),
  frame hold `208 → 104 ms`.
- Consolidate/re-scale `sargassum` (`limu_a` at reef-matched `h=110`, **32f @
  9.6 fps**, `amp=0.13`: max tip jump `11.51 → 2.28 px`, churn `28.4%`), de-halo
  cutout edges (`halo ≤ 1.15×`), and retire or relocate the buried `behind_mid`
  `limu_b` instances onto actual Option-A reef crevices with contact shadows and
  distinct per-instance `rate`/`phase` (restoring `sway_rate_test.py` S5 PASS).
- Keep `anemone` at **16f @ 4.8 fps** (already `≤ 1.85 px/step`, `233 KiB`) via
  the new per-item `fps_hint` / `item.pp` runtime support, keeping total decoded
  plant RAM ≤ 2.44 MiB.
- Gate every promoted candidate through `plant_motion_probe.py --strict`,
  `sway_rate_test.py`, `floor_gate.py`, `caustics_gate.py`, `ram_budget_audit.py`,
  and hub day/night motion-strip A/B review before any promotion or deploy.
- **Bake-readiness durability pin (2026-12-08, no art bytes changed):** suite
  stage `reef08-bake-readiness` attests
  `pilot/fixtures/reef08_bake_readiness_v1.txt` — the recipe above
  (`seagrass`/`limu_a` 32f@9.6, `anemone` keep 16f@4.8, `surge_mode=smooth`),
  probe floors, mixed-fps unlock, and the five gate-tool paths — so a silent
  loss of readiness contracts reddens `check_all` before the human-gated
  re-bake. Art re-bake and Option-A placement remain human-gated.

### Implementation shape

- Capture current plant motion strips from the running build; measure
  effective playback fps and perceived strobe at display size. *(Done 2026-12-02.)*
- Test higher frame-rate or smoother interpolation (e.g. sub-frame sampling of
  the existing seamless loop) without increasing resident RAM. *(Done 2026-12-02:
  band-shear tested & rejected for 1 px vertical-blade slicing; per-item `pp`/
  `fps_hint` runtime + smooth-surge baker landed to enable 32f@9.6fps within
  2.44 MiB.)*
- Improve plant art/composite only after the motion diagnosis, so the fix is
  aimed at the measured defect class. *(Queued as human-gated art-promotion
  batch above.)*

### Acceptance

Plants sway smoothly at display size with no visible strobe or plastic look,
while resident RAM and fps remain within the existing device budget.

## REEF-09 — Sea-fan detail budget past the far layer

**Priority/status:** M2 / **Done (2026-12-24, `V-78 SIGNED = A`, `fea8fa3`)** —
mid **3×8 = 24 tris** + far **3×8 = 24 tris** crossed cutouts pinned by suite
stages `fan-card-asset`, `reef09-mid-fan`, and `reef09-post-wire-density`
(`pilot/fixtures/reef09_post_wire_density_v1.txt`, page-load certificate CLEAN);
sole remaining near `[3, 26]` `FanCoralSkin` (**44,998 tris**) keeps its 3D scan
after scale trial proved a scaled far card renders as a grey box at `2.875×` area
(`near_fan_scale_trial_v1.txt`). *(Historical: opened 2026-12-08 under `V-72 = E`,
`APPROVALS` row 90.)*

### Current evidence

Hub V-72 asked which object in the low-sand frame was a cutout. Attribution found the concentrated
owner was a full scan; the far-fan route then shipped cutouts for mid+far while holding the near
scan. Post-wire density census (cert CLEAN) is the durability record — invented tris totals are
refused by the pin checker (--selftest plants a forged near-tris PASS).

### Implementation shape

- Keep mid/far cutout wiring durable under QUICK pins.
- Near-band scan residual is soak / art (do not silently convert without a word).
- Live browser re-census remains hand-run.

### Acceptance

Mid and far sea-fan bands stay at the pinned cutout budgets. Near [3,26] FanCoralSkin holdout
remains the named residual. Suite pins redden on silent density drift. No promotion or deploy
from this story without a separate word.

