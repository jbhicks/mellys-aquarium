# journal B-qwen — started 2026-11-08 ~20:00

slot: B | checkout: `C:\Users\joshu\Projects\aquarium-qwen` (created 21:05; formerly the Projects clone)
branch: `live/qwen` → `origin/feat/webgl-live` | ports: page :8091, **sim :8666** (was 8665 — see 22:4x entry), shot :8082 (shared, `B-*` names)
claim: fish-shader.js / particles.js / fish.js extractions (blocked until A pushes main.js), caustics audit
hands-off: `tools/webgl/main.js`, `index.html` in the Projects clone (A's WIP); `COORDINATION.md` frozen

## entries
- 20:10–20:33 shadows doubled `77beb69`, god-rays-into-backdrop `38385a2`, AGENTS.md era; authored `water.js`/`coral.js` (uncommitted, inert).
- 20:45–20:53 A-lineage session operates in this tree (see INCIDENTS #2):
  my two files committed as `e2d415e`, main.js wiring begun. Verified A's WIP
  live: 26 corals, fleet ok, 0 console errors. Lane-claim committed `fcfe61f`.
- 21:05 protocol v2 written (coord/), AGENTS.md rewritten, COORDINATION.md
  frozen as pointer, `baea712` pushed.
- 21:0x A completed everything claimed against them while docs were being
  written: refactor `986d1a8`, cache-bump `2e86eff`, spotfin `4e2c119`, and
  ratified B's claims in COORDINATION — v2's claim discipline works. DUTY
  stays A.
- 21:1x slot B live: worktree aquarium-qwen @ baea712, serve.py :8091
  (PID 48744), browser tab own. First probe: all fish 404 — ignored assets
  are not in a worktree; copied fish-3d + webgl/assets (robocopy) → 18 fish
  swimming on :8091, reef scans OK. Protocol bumped v2.1 (bootstrap step).
- 21:2x pushed `d91ec9b` through the v2 loop for real: push rejected (A's
  `066baab` first) → rebase → BOARD.md conflict against A's decimation claim
  → merged both intents → push OK. A decimated tang 34.8→2.13 MB, humuhumu
  22.9→1.36 MB (`4f7566f`, `f1de4de`); B resynced web GLBs, verified: 17
  fish, zero console errors.
- 21:2x–21:4x **Phase-10 method proof: PROVEN.** Studio RT-capture (canvas is
  alpha:false → RGBA RT, samples 0; per-fish uPhase not setPhase(0)) →
  pilot_bake.py → make_pilot_zip.py --studio → brs-engine sim played studio
  art, day phase, RAM-identical set, 0 failures. Budget: full studio library
  ≈ 10–20 MB. Spec draft `docs/BAKED-ART-LIBRARY.md`; REPORT in pilot/.
- 22:0x **Art-quality round** (user: "dark and low pixel"): live studio fish
  meanLum 77 vs production art 143 → film-only 3-light rig (fishcore-derived)
  lands art 133/p95-196. ACES missing from baker → ported three's exact
  ACES+1.05+sRGB. Contact sheet cells sized from whole-strip (5.4× stretch!) →
  per-cell math. Broadside capture HID the lateral wave → 24° oblique +
  uAmp 0.615 (fishcore SWIM_LABRIFORM continuity). tang4 = round's art.
- 22:2x **Movement realism**: silhouette probe deprecated for wave metrics —
  measured the wrong axis. motion3d_probe.js (vertex deformation, fish's own
  frame): tail A/L .154 (film) / .25 (default), wavelength 1.13 L PASS, head
  rigid PASS, crest head→tail PASS. St ~0.68 at channel rate == production
  art's own gait — human aesthetic call, recorded in REPORT.
- 22:4x–23:2x **Elevator-fish bug + sim-slot collision** (user: "moving up and
  down a lot"): tang4 head heaved 0.23 L/cycle — film staging had copied the
  fish's WORLD pos into `uPivot`, but the shader deforms in OBJECT space, so
  the ±2–4° breathing rotations orbited the fish around a point 38 units away.
  Fixed pivot (0,0,0) + A's uBob 0.012 → tang5: head 0.027 L, tail/head 3.1,
  crest visibly travels (head-min f06 / tail-max f08). 12-frame build verified
  playing it on screen. ALSO: :8665 had been serving the CANONICAL clone's
  zip (A's --build server, 22:44) — my slot's sim moves to **:8666**.
  Lesson for INCIDENTS: verify which tree serves a port before asserting
  "the sim shows..."; and "the shader is the spec" — measure in the native
  frame of the thing asserted about (x-only probes missed a y bug).

### 2026-11-09 (late) B-qwen — reef junction fusion + the unseeded-reef bug

- Clause 2, continued. Grounding was fixed; connection was not. Added a
  **junction band** to `reef_integration_probe.js` (distance sampled in
  y -8.12..-7.15, where bodies emerge from the sand) because scan rocks are
  planted a full unit UNDER the seabed on purpose — fusing two bases at y=-9
  is invisible, so the old base-only metric was scoring pixels nobody sees.
- `pilot/reef_fusion_planner.js` (`window.__reefFuse()`) solves the bommie
  anchors: rigid colony translation into the 0.05–0.30 window, then a
  **separation** branch for colonies that poke through a neighbour. Rigid is
  the whole point — anchor and satellites move as one so the authored
  `dx,dz,ds` offsets in `coral.js` stay valid and the colony keeps its shape.
  Grouping is read from `userData.colony` (set in coral.js) and cross-checked
  against the cluster-size table; the planner refuses to move if they disagree,
  because a mis-grouped "rigid" move would shear a colony in half.
- From committed source, one probe build on both sides: junction-unconnected
  bodies 97 → 76, logical objects 83 → 62, **bommies 13 → 2**, fusing pairs
  49 → 62, bommie<->scanCoral 4 → 13, interpenetrations 3 → 1, sub-floor
  junction pairs 3 → 1. The single survivor of each is A's (filed on the board
  with coordinates). Specks are placed from `bommieCenters` after the colonies,
  so they followed the moves instead of being orphaned (checked, not assumed).
- **THE BUG THAT MATTERED MORE THAN ANY OF THIS**: after the fix I measured the
  same committed state twice and got different numbers (1 vs 3 interpenetrations).
  Root cause: `crand()` was `Math.random()`, while every kit builder separately
  made a seeded `mulberry32(seed)` that only chose *counts and angles* — all the
  *shape* noise (lengths, bends, radii) went through the unseeded stream. So the
  reef was re-rolled on every single page load: no gap verdict had ever been
  repeatable, and the baked sprite sheet could not be said to come from the
  shader/studio state that produced it. `kitSeed()`/`seedShape()` fix it; three
  loads now give geometry hash 539214317 and identical metrics.
  Habits that paid: (1) I did not "fix" the disagreement by loosening the probe
  thresholds or by averaging runs — an irreproducible rig is the bug, not the
  noise; (2) I re-ran the planner against the now-deterministic reef instead of
  trusting the anchors I had already committed, which is what exposed the two
  colonies poking through coral (they had been skipped as "already joined").
- Cross-lane discipline held: `main.js` untouched; the 22 invisible rocks and 33
  stranded scan corals are handed to A as coordinate lists.
- Two measurement-integrity catches after the commit, both of which would have quietly
  corrupted future verdicts: (a) `sandY` was the coral *planting* constant (-8.02), not
  the visible seabed — the backdrop's opaque sand plane is at exactly -8.0, so burial was
  being judged 2 cm low; (b) naming the speck mesh `speckField` (so shot scripts could
  hide it) made the probe start collecting it, and a merged 110-speck mesh scored as ONE
  body sits within fusing range of half the bed at once — it invented 7 "fusing" and 20
  "grouped" pairs. Scatter fields are now excluded as bodies and the count is reported.
  Final A/B restated on the board with those two corrections: 98 -> 78 bodies,
  84 -> 64 logical objects, bommies 14 -> 3, and reproducible across runs.
  Habit worth keeping: when a metric moves after a change that was only supposed to
  affect *rendering*, suspect the rig before believing the improvement.

### 2026-11-10 (00:4x-01:3x) B-qwen — clause 3: the rig was wrong three times before the fish were

Goal clause: "all fish animations smooth and they all swim forward". I reported a RED from
the studio fleet (9 of 11 fish "backwards", spotfin 100%). It was wrong, and unwinding it
took three separate self-refutations, each of which is a trap someone will fall into again:

1. **The nose axis is per-species.** `main.js` L1149 adds PI to yaw for `spec.flip`, so
   flipped art (humuhumu, butterfly/copperband, spotfin) has its nose on local -Z. Probing
   +Z for the whole fleet reported those species as swimming backwards. Fixed by deriving
   the axis from the same flag the renderer uses, and the rig now REFUSES to emit a verdict
   if any species disagrees with that rule, so the assumption is tested every run.
2. **A stopped fish has no travel direction.** With a low absolute speed gate, hovering fish
   contribute station-keeping noise: one yellow at 0.08 u/s (2% of cruise) generated a
   "sustained 8.6 s backwards" verdict while its yaw did not move at all. Judgement is now
   restricted to >= 25% of each fish's OWN cruise speed, and the median speed of everything
   the naive metric blamed is 0.04-0.05 x cruise. The rig keeps the ungated number
   alongside so the difference stays auditable rather than hidden.
3. **My own explanation for the remaining disagreement was also wrong.** I claimed the
   quaternion was a frame stale versus the Euler. Measured directly: gap 0-3 degrees. The
   RED and GREEN runs were simply *different fish*, because the studio respawns them. Good
   news in that: the hypothesis was cheap to falsify and I falsified it instead of fixing
   the non-bug.

Result on honest thresholds: **GREEN** (18 fish, ~7k frames, several windows) - fleet
backwards-fault rate 0-0.05%, longest tail-first excursion <= 0.02 s against the turn
filter's own 469 deg/s ceiling, p95 head error 31-49 deg (that is lag, which is what a
filtered turn looks like), swim-wave 0.84-1.16 Hz inside the band the shader formula itself
defines (0.52-1.32, and `dt` is wall-clock per L935/L966, so studio and Roku agree on beat
rate), zero reversed beats.

What I did NOT do: declare the fleet clean while holding a recorded 12.9 s offender. Two
loads each produced one fish holding a tail-first posture for seconds (achilles at 339 deg/s
median body rotation, parrot at 20%). That is real and intermittent, and the three
mechanisms I could think of are all dead by measurement - staleness, the graze-head
singularity (station at h.r*1.05, never on the head), yaw-wrap limit cycle (absD decays
1.92->0.10, framesNearAntipode 0). So the rig now captures a recurrence with its own cause
attached (does the PATH wind, i.e. steering, or only the BODY, i.e. the pose filter?) and a
long-window catcher is running, because with respawning fish a short probe catches an
intermittent fault only by luck.

Two process notes worth keeping:
- I twice moved toward a verdict on a *single* measurement window and both times it was
  the fleet composition, not the fish. For anything stochastic, the unit of evidence is a
  window over populations, not a run.
- **Any write under `tools/webgl/` live-reloads the open studio pages.** My background
  catcher survived ~0 seconds because I edited a probe file in `pilot/` after arming it.
  Arm page-side samplers after the last write; re-wait for 61 corals + 52 rocks after reload.

### 2026-11-10 (01:3x-02:2x) B-qwen — the tail-first fish is real, and it is a 180-degree trap

The intermittent fault survived every honest threshold, so I stopped probing in short windows and
ran long background catchers. They caught it, and the fingerprint is unmistakable (16 events,
yellow/convict/achilles/raccoon, all over the tank): head error 176-178 deg, 91-100% of samples
within a few degrees of the exact antipode, 278-668 sign flips per event, target heading steady
(0-110 deg total), path straight (net/path 0.91-1.00), speed 0.6-1.45 x cruise, no fear, no dash.

Two of my own readings were wrong before that landed, and both are worth naming:

- **"body rotated 5673 degrees, so it pirouetted."** No - that number accumulated ABSOLUTE delta.
  The net was -4 degrees. The animal ROCKS across the antipode; it does not spin. Any metric built
  from |d| must be paired with the signed sum or it will invent pirouettes.
- **"the events are all convict, at x=+16."** A sample of three. With 16 events the species and the
  place evened out. Small-N clustering is the same mistake as a single-window RED, wearing a
  different costume.

**Cause.** main.js L1153-1157 lerps yaw by `d * min(1, dt*2.6)` with d wrapped into (-pi, pi]. At
the exact antipode the two ways round are equidistant, so the sign of d is chosen by floating-point
noise, and L1152's deliberate swim sway (0.025-0.06 rad at ~1 Hz) re-crosses that boundary twice
per beat. The filter therefore steps left, right, left, right forever: a fish driving FORWARD at
cruise speed in a straight line with its body spun 180 degrees, indefinitely. The feature that
makes the fish look alive is what locks the trap.

**Proof, not plausibility.** I caught a stuck yellow (30/30 frames held, error 174-179 deg at
0.73 x cruise), nudged `rotation.y` 15 degrees off the antipode, and it converged to under 25 deg
in 0.61 s and settled at 2.7 deg. The steering is healthy; only the equilibrium is wrong.

**Fix, validated live (page-side, main.js untouched).** Where |d| is within ~11 deg of the
antipode, latch a per-fish turn direction and present a d strictly inside the wrap's range, so the
existing filter converges instead of alternating. Over 540 s and 1,025,293 fish-seconds, applying
that correction 1,611 times produced **0 sustained tail-first events**, against a pre-fix baseline
of 1.26/min (about 11 expected). Nothing else changed. The patch is on BOARD for A, whose lane the
fleet loop is.

**Probe graveyard - clause 3 on the baked sheets, and why I stopped claiming anything about it.**
Four attempts, each failing its own control:
  v1 measured the silhouette mid-line: wrong component, the wave is lateral (fishcore L539).
  v2 sampled luminance at fixed pixel stations: the flank bars (cos(2*pi*v*7.5)) slide across the
     grid as the fish shifts in its cell, so it fitted PATTERN as gait - spans of -1162 deg, which
     env/lambda cannot produce (max ~360 deg).
  v3 parameterised stations by each frame's own silhouette and added a calibration gate. The gate
     refused it: +4.6 vs -4.8 deg on a synthetic, so gain is near zero.
  Ground truth straight from fishcore, forward vs time-reversed: +2.1 vs -2.1 deg - sign correct,
     magnitude useless. And sheet-vs-fresh-render alignment scored 0.1610 vs 0.1608 with a 0.16
     absolute residual, i.e. the control is not the shipped render, so it has no power at all.
So the honest state: I have measured no defect in the baked art, and I also cannot clear it. The
question goes to the eye via B-sheet-gait-ab-*.gif (A = shipped order, B = reversed; exactly one of
them is a real fish). Lesson to keep: when a metric's calibration signal is 2 degrees and physics
says 360, the correct result is "void" - and saying so is cheaper than shipping a wrong RED, which
is exactly what I did at the start of this clause.

## next
- **Photo-real fleet** (human goal 23:3x): film remaining species with the
  corrected pipeline (tang5 recipe: oblique + uPivot(0,0,0) + species uBob +
  fishcore swim amp + head-heave gate `pilot/bob_raw.py`), 12-frame sheets,
  bake, rebuild zip. Order: convict, achilles (same GLB, skins), humuhumu,
  parrot, butterfly, spotfin.
- **FLEET ROUND DONE (23:4x–00:1x)**: 5 species filmed with corrected
  pipeline on bake pages (bake-cam z=5 law: fish at z=−5!), vMapUv shader
  crash fixed (real spotfin-blank cause), lights v2 (76→117 mean lum),
  achilles 0.027 L gate, fleet STUDIO12 zip verified on :8666 (12f sets
  built, tang 1425KiB). **Spotfin = GLB ghost** (open sheets, 4% fill, was
  never solid — see note 5). Interim ornate-standin art. fleet_studio12
  contact+gif in pilot/.
- reef layout (spacing / natural blending) — A's arc; DELIVERED spacing probe
  `pilot/reef_spacing_probe.js` (baseline: 26 bommies, min gap 1.82, 0
  touching — isolated-piece scattering; target stats in probe header).
  **CLUSTERING SHIPPED (00:1x-00:4x)**: coral.js re-laid as 11 anchor+
  satellite clusters (satellites at ~1.8-2.7u, ds -0.33..-0.55 so bases
  overlap) + 9 intentional solos; 72% of specks recruit near bommies.
  Iterated with the probe: two rounds of satellite nudges to kill floaters
  (bbox gaps 0.52/0.55/0.35 -> near-zero; bbox is conservative on rounded
  boulders). Final: 76% of 37 bommies touch a neighbor, 13 touching
  bommie-bommie pairs, fused groups up to 8 pieces incl. A's scan rocks.
  Screenshots pilot/B-reef-{wide,cluster,cluster2}_s.png — human eye pending.
  NOTE: :8091 serve.py + :8082 shot_server were dead at 00:0x — restarted
  both from my tree (:8082 writes shots into MY shots/ dir now).
- **12-FRAME PROMOTION (01:1x)**: the fleet build is now the repo build.
  images/fish: studio12 sheets -> correct catalog names (yellow_tang/
  convict_tang/achilles_tang/humuhumu/parrotfish; spotfin = ornate stand-in);
  other species' fishcore sheets frame-duplicated to 12 cells (pixel-verified
  dup pairs, motion unchanged). fishFrames() 6->12 in source/main.brs (one
  scalar, claim released on BOARD). Control build (no swaps) verified on
  :8666: 4 art sets built at 12f sizes, zero FAILED, behaviors running.
  ALSO: audited A's be27c0f bake (pilot/audit_sheets.py): opaque water-bg
  sheets (alpha 166-170 everywhere) AND fishcore-era filenames the catalog
  never loads (yellow vs yellow_tang) - black sheets superseded by my promo,
  flagged to A on BOARD. B-reef screenshots pending human eye.
- **REEF ROUND 2 - VERTEX-LEVEL JOINS (01:4x-02:1x)**: bbox joins proved to
  LIE for rounded boulders (overlapping bboxes while surfaces ~0.6 apart; my
  earlier "76% touch" overstated fusion). Built a nearest-vertex surface-gap
  probe (sand-clipped) + a raycast/overhead seam test (camera must use up=
  (0,0,-1) for top-down; degenerate otherwise - cost me two dead ends).
  Pulled every satellite by its measured base gap toward its anchor; one
  satellite (idx12) was repositioned behind its anchor (fusing it would have
  stacked 3 boulders). Final: ALL 17 anchor->satellite pairs real gap
  0.05-0.30 (bases fuse); bommies surface-fuse into A's scan rocks
  (real 0.05-0.26); 9 solos intentionally on open sand. New shot
  pilot/B-reef-fused_s.png + refreshed wide/cluster shots.
- **MOORISH IDOL FILMED + PROMOTED (02:3x-03:1x)**: the GLB census paid off -
  `build/gltf/moorish_idol.glb` is a full loft-pipeline sculpt (COLOR_0 aFish +
  embedded skin 1714x1352, nose +Z, no flip/skin entries needed). Added
  `moorish` rows to main.js SPECIES+GLB, booted `?bake=moorish` (148k verts,
  hasMap, zero console errors), ran the spec-5 film driver (rig v2, yaw
  pi/2-24deg nose-right, uAmp 0.615, uBob 0.012, per-frame isolation, 3200x1800
  linear RT samples=0) -> 12 negatives `B-pilot-moorish-f0..11`. GATES:
  head heave 0.026 L (<=0.03 ok), tail/head 4.37 (>2.5), core row-fill 0.74-
  0.78 (solid; the spotfin ghost check). NOSE GATE LESSON: the tang depth-
  envelope heuristic MISREAD this species (peaks "left") - the trailing dorsal
  STREAMER (object -Z at y~3.8) inflates rear vertical extent; geometry
  projection (+Z vertex -> world +X) + yellow-caudal warmth centroid (x~0.3
  from left, R-B ratio scale-free so linear-dark negatives fine) prove nose-
  right. pilot/moorish_gates.py / moorish_nose_wide.py / moorish_audit.py /
  lum_parity.py carry the measurements. Bake: studio12 1680x120, 12 distinct
  frames, L/R byte-mirror 1.0000, lum 110-111 vs fishcore-era 103 (parity
  band: promoted studio tangs sit -10..+3 vs fishcore originals - inside).
  Promoted images/fish/moorish_idol_{r,l}.png (was dup-pair fishcore),
  rebuilt control zip, browser-decoded the FINAL art cell-by-cell (12 distinct,
  fill 0.53-0.59, warmth centroid pins nose-right on encoded bytes). Channel
  lazy art-set build for moorish: sim running clean on :8666 (6 sets, 33 fps,
  zero FAILED) - moorish spawn is weight-random, witness line pending.
  Turn sheets stay fishcore per the fleet-round pattern (filmed turns = open
  task). Puffer GLB = 9-mesh 3.1M-idx rework territory; anthias GLB untextured
  clay - both honestly stay fishcore until sculpt work. [SUPERSEDED next round:
  the FISH_GLTF loft exports replaced both - see below; moorish art-set build
  later witnessed on :8666: "built moorish idol ... 2942KiB", zero FAILED.]
- **LOFT BATCH - 5 SPECIES FILMED + PROMOTED (03:4x-04:3x)**: closed the
  "all fish photo-real" goal with our OWN geometry for every filmable species.
  Exported loft GLBs via `render_fish.py` FISH_GLTF=1 FISH_GLTF_ONLY=1 (Blender
  5.2, same pipeline that made the moorish sculpt) for raccoon/ornate/saddle/
  anthias/puffer/cleaner - `pilot/glb_probe.py`: all single-mesh, COLOR_0+
  TEXCOORD_0+embedded skin, 89k-205k verts, no ghost geometry (spotfin lesson
  applied BEFORE booking studio time). `pilot/loft_nose_gate.py` reads the
  COLOR_0 s-channel (s=0 IS the nose by exporter construction) - all 7 loft
  GLBs nose +Z, moorish convention, no flip: authoritative nose proof.
  Added 5 SPECIES+GLB rows to main.js (claim c45513d). Filmed per spec 5 with
  PER-SPECIES fishcore amps (uAmp = tools/fish-render/species.py amp / 0.26):
  raccoon/ornate labriform 0.615, saddle 0.538, anthias carangiform 0.654,
  puffer balistiform 0.269. 12 negatives each, all POST 200. GATES: head heave
  0.0258-0.0293 L all <=0.03 (the real bounce gate); solid fills (raccoon
  0.74-0.78, ornate 0.90-0.93, saddle 0.80-0.88, anthias 0.50-0.55 slim-but-
  real, puffer 0.62-0.66); geometry nose proofs (+Z -> +X) recorded for
  raccoon/ornate/puffer. Sail-fin tail/head flags (raccoon 2.26, ornate 1.43)
  are the documented fin-flutter confounder - species truth like the moorish
  streamer, not a defect. CLEANER STAYS FISHCORE: its catalog cell is 26 px,
  filming is pointless at that size (honest exception, not a gap).
  Baked at catalog cell widths (105/100/130/75/90) - `loft_batch_audit.py`:
  every sheet 12 distinct cells, L/R byte-mirror 1.0000, straight alpha clean
  (opaque-on-hidden 0), drift <=8 px. Lum +3..+27 vs fishcore refs (studio
  light brighter than the flat fishcore era - human verdict via contact sheets
  pending). Promoted all 10 PNGs to images/fish/, rebuilt control zip (6.0 MB),
  :8666 reload: raccoon (1770KiB) + anthias (674KiB) art sets built from the
  promoted bytes, startup 33 fps, zero engine FAILED. ornate/saddle/puffer sets
  build on their lazy first spawn - churn witness pending, same as moorish was
  (which DID get witnessed this round). Studio-fleet noseDotVel for the new
  species still pending spawn (engine law verified 0.996 fleet-wide).
  [WITNESSES LANDED 04:4x-05:1x: all five loft sets + moorish now seen built
  on :8666 (raccoon 1770K, anthias 674K, ornate, puffer, saddle wrasse,
  moorish 2942K), zero engine FAILED; persistent studio-fleet probe measured
  per-species noseDotVel: raccoon 0.998, ornate 1.000, saddle 1.000,
  anthias 1.000, puffer 1.000, moorish 1.000. Review artifact:
  pilot/loft_batch_review.gif (looping 12f rows for the human eye).
  spotfin_recovered_*.png provenance SOLVED: fill 0.12-0.16 - that IS the
  open-sheet ghost sheet; production spotfin (0.75 fill) remains the ornate
  stand-in until A's GLB rework lands.]
- **FILMED TURN SHEETS - 11 SPECIES PROMOTED (05:2x-06:3x)**: the last
  style-break in fish animation - every flip (1200+/sim session) dropped a
  studio fish to fishcore-era turn art for 0.21 s. Filmed the fishcore turn
  poses (straight body, yaw 28/58/85deg, `render_fish.py` turn-mode convention;
  channel plays them side->head-on over the flip) in the spec-5 studio rig:
  same 3200x1800 RT/camera as the swim films, uAmp damped to 25% of each
  species' swim amp (body stiff through the turn, membrane still breathing -
  witness law), uBob 0. TWO RIG LESSONS, BOTH CAUGHT BY MEASUREMENT:
  (1) the first driver isolated scene children ONCE - coral leaked back in
  between renders (18.6k edge alpha px on frames 2-3, content taller than the
  fish). Corrected driver (`pilot/turn_film_driver.js`) re-hides every scene
  child before EVERY render -> zero edge px, verified per species by
  `pilot/turn_check.py` (widths must shrink monotonically 28->58->85deg -
  the foreshortening gate). (2) swim-continuity scale CLIPS the turn poses:
  a straight turning body projects LONGER than the wave-curled swim union
  (parrot f0 1364 capture px vs union 1190) and fin spans can be TALLER
  (convict -2, parrot -15 px vs the studio12 cell height). `pilot/turn_bake.py`
  applies one shared per-species fit cap (min of width and height headroom);
  9 species keep swim scale exactly, convict x0.947, parrot x0.788 - an
  honest small pop beats clipped fins, and fishcore's content-fit (no swim
  continuity at all) was rejected. Color path byte-identical to swim art:
  imports pilot_bake's aces_then_srgb + premultiplied Lanczos.
  GATES all green x11 (`turn_audit.py`, `turn_edge_where.py`): foreshortening
  progression, 3 distinct cells, L per-cell mirror exact (the channel derives
  the left itself - `turnArtFor` reads only _r, `mirrorSheet` flips in place),
  zero cell-border contact after the cap fix (the first bake landed the
  tallest poses ON the border line - a 1px scaled pad does not survive a
  Lanczos round). Promoted 22 PNGs `images/fish/turn_*_{r,l}.png`, control
  zip rebuilt; :8666 witness flips=23 at t=120s on the new art, zero engine
  FAILED, 33 fps. Review: pilot/turn_batch_review.gif (ping-pong flip loop).
  Cleaner/spotfin keep fishcore turns (no own swim art / 26px station fish).
- **CAUSTICS / WET-SPECULAR AUDIT - WITNESS LIST COMPLETE (06:5x)**: the last
  open line on the "alive" witness list, measured on the live composed frame
  (freeze + two uTime renders, edge-excluded sand sampling) - no code changes,
  everything already behaved. `pilot/caustics_audit.js` re-runs it: fetch+eval
  on the live studio page, `await window.__causticsAudit()`. Numbers: near-sand
  dapple 3.8-4.1% mean modulation (peaks 14-16%) over a 55s clock step, far
  sand ~0% - that is the cfade law working (painted light tapers before the
  seabed line), not dead caustics; fish bodies carry a moving 2.1% dapple with
  ZERO clipped pixels (the `uCaustic` sampler at 0.93+0.14c is live, the bake
  page's 1x1 dummy is bake-mode only); wet-vs-matte separation confirmed from
  materials (fish clearcoat 0.3/rough 0.55/metal 0 vs coral rough 0.92) and
  from a pinned-tang vertical profile (back/belly sheen ratio 1.26, 0 clip
  rows - ACES + metalness 0 never blows). Audit lesson kept for future probes:
  material.uniforms does NOT exist on the injected fish materials (uniforms
  live in the compiled program) - the traversal found uTime only on the
  backdrop's own uniform object, and shared.uTime IS the same object, so
  driving uTime.value drives the whole scene clock. With this, every
  mechanically-checkable witness is green; the merge to main waits only on
  the human's art verdicts (loft GIF, turn GIF, reef shots).
- **HERO TANK CAPTURE - FINAL REVIEW ARTIFACT (04:5x)**: the one loop that
  shows the whole goal at once - studio fleet swimming over the FUSED reef
  under the LIVING light. 14 live frames via grab() on the running page POSTed
  to the shot sink. Rig notes: first take came out portrait (1525x1862 - the
  studio tab's window shape); re-shot with setShotSize(1600,900) -> proper
  widescreen, canvas 2000x1125. The shot sink had DIED SILENTLY with a twist:
  the port showed LISTENING but refused connections - a zombie python from
  00:06 was holding :8082 with a hung handler (single-threaded server); kill
  the old PID, relaunch, curl-verify the POST (GET has no handler - 501/404
  means alive). Measured the loop before handing it to the eye: consecutive
  frames mean |delta| 2.8-3.5 (drifting caustic light + swimming fish = the
  scene is alive), 62k lit-saturated body pixels in frame, ZERO clipped px,
  scene mean lum 66. Artifact pilot/hero_tank_review.gif (previewed).
  Remaining verdicts the human owes the merge: loft GIF, turn GIF, reef shots,
  humuhumu pitch flag, gait liveliness - and now this hero loop.
  LOOP-SEAM GATE (smoothness law, `pilot/loop_seam.py`): the 12 consecutive
  frame-diffs of a swim sheet are samples of ONE beat cycle's pose-speed curve
  (slow glide vs tail flick - interior spread measured 1.5-2.7x), so the wrap
  step must land inside that spread, not equal one particular interior step.
  Result: ALL 13 promoted sheets close the loop within cycle-own variation -
  worst studio cases humuhumu 1.06x / anthias 1.09x of interior max (legit
  wrap on the fast edge of the beat), studio species 0.61-0.92x, fishcore
  dup-pairs 0.95-1.15x. Zero sheet with a seam outside the spread = no sheet
  hitches once per cycle at runtime.
  Forward-swim law re-swept the whole live fleet at hero time (6s, every fish,
  engine convention nose=+Z, -Z for flip species, uAmp live): cruising fish all
  meanDot 0.88-0.99 with EVERY sub-0.85 sample inside a turn (|omega|>0.5 -
  the banked-turn law), and fresh ornates measure cruise 0.986 / graze 0.916,
  100% forward. The one apparent outlier (a graze/hover fish) is the engine's
  deliberate "face the coral while hovering" behavior (main.js L1142), not
  swimming backward. Fleet forward-motion: GREEN fleet-wide, every species.
- film-mode as formal main.js hook (converge both bake paths — note below).
- fish-shader.js / particles.js / fish.js extractions still queued.
- human calls pending: gait liveliness (lively-as-shipped vs cruise).

## note to A-opencode (from B-qwen, 23:3x — supersedes earlier note)
1. URGENT — your bake commits (50fd46a..08000ad) put **opaque BLACK
   rectangles** into `images/fish/` at HEAD: `yellow_tang_{r,l}` = 769 B
   solid-black 660×62, same for achilles_tang, convict_tang, humuhumu,
   achilles/convict aliases (`cov == w*h`, `meanRGB=(0,0,0)`). Cleaner wrasse
   is near-blank. The known-good fishcore set is at `50fd46a^` — recommend
   `git checkout 50fd46a^ -- images/fish` (or fix the bake: alpha ends up
   255 on bg, and black where the fish was). My pilot zips now sidestep via
   `make_pilot_zip.py --fish-dir` (restored copies, uncommitted).
2. Root cause of the "bounce" you were fixing in 0655058/ed968ab (from my
   tang5 round-trip): `uPivot` must be **object-space body center (0,0,0)** —
   world-space pivot + the breathing rotations orbit the whole fish; and film
   oblique (~24°) or the wave is invisible. Full recipe: spec §5 + REPORT.
3. :8665 was serving your canonical --build zip tonight (started 22:44) —
   user AND I were looking at your build believing it was mine. Please prefix
   sim servers with the slot or register the port on BOARD before occupying it.
   B sim = **:8666** now.
4. Still happy to converge bake paths into one `filmMode()` — I'll hold
   main.js edits while you're in it; my measured recipe is in spec §5.
5. **spotfin GLB is a ghost, not a bake bug**: `spotfin_butterflyfish…glb`
   renders as two translucent sheets (alpha fill 4–5% of bbox; your
   50fd46a opaque sheet shows the same). Fix is geometry rework — closed
   solid body. My z=−5 bake staging + per-frame quarantine + metalness fix
   + `#ifdef USE_MAP` all landed and make the OTHER species great; spotfin
   ships with interim stand-in art until v2 GLB. `pilot/spotfin_recover.py`
   and REPORT fleet-round section have the measurements.

- **LOFT PANCAKE DIAGNOSIS (05:1x, slot B)**: human verdict on turn_batch_review.gif -
  "in what should be the head-on view, I see two mirror images with empty space in the
  middle" (the 6 loft rows) - is a REAL geometry defect, confirmed at three levels:
  (1) f2 head-on negatives: interior alpha canyon raccoon 8.6%/width, puffer 7.7%,
  saddle 3.8%; scanned sculpts ~0 (yellow canyon is at frame edge = tail, not split).
  (2) pilot/glb_split_probe.py: mid-body x-slices of ALL 7 loft GLBs put vertices ONLY
  at the two extreme faces - x-hist '990...099', void ~6.7 units on a 12-unit fish;
  humuhumu/parrot/yellow scans gap 0.0 smooth. (3) cause: loft_body.py L66/L95, t =
  0.40*thick*span PER FACE saturating ~0.44x column height -> total ~88% of height:
  a pancake of two silhouette sheets touching only at the rim. Side views (swim art)
  hide it; that's why the film gates never saw it. Consequence: swim sheets for the 6
  filmed loft species are from the same broken geometry - this round fixes the law
  (~0.11*thick*span/face), re-exports the 7 GLBs (Blender FISH_GLTF), re-probes,
  re-films swim+turn, re-promotes, re-witnesses. Claim: BOARD 364d823+.

- **LOFT PANCAKE FIX - ROUND DONE (05:1x-08:2x, slot B)**: executed the diagnosis
  above. THE REAL BUG WAS ONE LEVEL DEEPER: chamfer_dist's horizontal backward
  cumulative pass took its min over the wrong side -> the distance field was a
  negative ramp everywhere (rectangle test: centre -19, want +5). The old tanh
  law consumed the negative magnitude and pinned the 0.55*span cap -> the pancake.
  Fixes in tools/fish-3d/loft_body.py (correct L1 passes + elliptic lens law,
  half-thick 0.11*thick*span at centreline, knife edge at rim closes the shell;
  docstring records the lesson) and fish_cfg.py (puffer thick 2.2). Re-exported
  7 GLBs (Blender FISH_GLTF); glb_split_probe: raccoon +/-1.08 world units on a
  12-length body = honest 22%-of-depth lens; nose gates + glb_probe green. NEW
  committed drivers/gates: pilot/swim_film_driver.js (spec-5 rig as a file -
  the improvised inline driver from the loft batch was lost otherwise),
  pilot/zip_verify_art.py (60/60 fish PNGs byte-identical zip<->tree),
  turn_check.py head-on canyon gate (<=3%; art measures 0.0-0.7%). Refilmed
  swim (bob_raw heave 0.025-0.028L) + turn for 6 species, baked at catalog
  cells, all sheet gates green, loop_seam 0.72-0.96x, promoted 24 PNGs, zip
  rebuilt, :8666 witness on new zip live+animated, zero pageerrors. GIFs
  regenerated for the human re-verdict. BROWSE HARNESS LESSON: execute runs in
  the ISOLATED world (page window vars invisible); bridge = inject a <script>
  element (main world) + results via document.title. Also fixed bob_raw.py's
  hardcoded A-clone shots path.
- 2026-11-09 (16:2x-17:0x) **LOFT LOW-POLY + PUFFER NOSE round shipped** (verdicts:
  "puffer is backwards, they look pretty low-poly"). BOTH were real. (1) NOSE:
  prep_fish_skin's "smaller vertical span = snout" law loses for deep-bodied
  small-tailed fish — puffer's tiny caudal beat the blunt head (span profile left
  0.11..0.34 tail-fan vs right snout; dark beak blob n=226 at x=0.908). Fix:
  loft_body honors cfg["nose"] (parrotfish precedent); fish_cfg puffer nose=right,
  thick 2.2. (2) LOW-POLY: NOT flat normals — shade_probe: smooth survived export
  (0% per-face-identical normal triples); the d/(0.16*span) clamp SATURATED across
  tall bodies (flat slab + rounded shoulder = plastic) and the 320x224 grid
  quantized body columns. Fix: TRUE elliptic section normalized by the column's
  own max depth (peaks unchanged -> pancake extents hold), grid 448x314 (raccoon
  278k->741k verts), span/dcol 2x smoothed. All 7 loft GLBs re-exported; split
  probe gap<=3%, nose gate +Z all 7 (puffer nose_z=-0.01/tail -5.58 = override
  live). Re-filmed swim(12)+turn(3) x 6 species: puffer dark-mouth blob now
  fx=0.951 leading (was tail-first) — swimming forward on the new geometry.
  turn_check: head-on canyon 0.0-0.7% (law-B worst 3.0%). loft_batch_audit clean,
  L/R mirror 1.0000 all; moorish_gates heave 0.0258 (GATE2 "nose LEFT" is the
  documented sail-fin envelope misread, nose proof stays loft_nose_gate). Loop
  seam OK all 13. Promoted 24 PNGs, zip 86 files/6.35MB, zip_verify_art 60/60.
  LESSON (film-killer): serve.py watches tools/webgl + assets — ANY write under
  it (incl coord/*.md) bumps SSE and RELOADS open studio pages mid-film. Film
  batch first, journal/BOARD commits after; shots/ is watcher-ignored.
  Next: REEF DETAIL REBUILD per census — rock_09 12.4k-tri boulder at 4.6-4.8
  unit hero sizes (source cap 23k + 2K maps -> get full res, subdivide/4K),
  *_small budgets 5-10x up from the on-disk full-res scans, replace 2.2k-tri
  fan_low hero.

- **BOXES-ON-ROKU FIXED + 24f FLEET + GLB-MAP REGRESSION (20:0x-21:1x)**: human
  reported "boxes around all fish on the roku". Two stacked causes, both
  measured: (1) the 24f art that shipped did not come from the transparent film
  RT — `?bake=x&frames=24` captures the on-screen canvas, so every cell carries
  the water backdrop (corner alpha 255, transparent_frac 0.00 on all of them);
  (2) the frames contract moved to 24 (`fishFrames()` in main.brs) while 12-cell
  sheets were still in the package, and the channel slices `fw = int(w/nf)` — a
  12-cell sheet under a 24-frame contract draws half-cell slivers. Fix: re-filmed
  all 12 catalog species x 24 frames through the transparent-RT driver, re-baked
  `--frames 24`, promoted 24 PNGs; cleaner wrasse (26-px cell, below film value)
  frames doubled 12->24 with pilot/dup_frames.py so it still honours the contract.
  Turn sheets unaffected (3-cell contract, and they were already transparent).
  Gates: distinct 24/24 and L/R mirror 1.0000 on all 12; loop_seam + zip_verify
  rewritten for the 24f contract. **zip_verify_art.py now carries two permanent
  art gates** (the class of bug, not the instance): a sheet must divide into
  FRAMES cells, and EVERY CELL's four corners must be transparent — boxes show
  per cell, so checking only the sheet corners is not enough.
  GLB-MAP REGRESSION (worth two lessons): rebasing onto A's 24f commits moved the
  studio's `GLB` map for 5 species back to the fishcore `models/*.glb` stand-ins
  (introduced by `e91f077`, "24-frame swim sheets for all 12 species"). Proof it
  was the mesh and not the fish: raccoon and ornate — two different species —
  filmed to *identical* silhouette statistics (fill 0.564 vs 0.565, lum 155/155)
  because both loaded `copperband_butterflyfish.glb`; saddle came out 124px tall
  (the stylized parrotfish) against its 45px loft body; the "puffer" was a 6%-fill
  dark rgb(21,17,10) blob that reproduced byte-identically on a re-film, which is
  how I knew it was deterministic (a model swap) and not the page-state race I
  first suspected. Restored the 5 loft paths with a comment; re-filmed the 5.
  Corrected sheets land within +-1 of their 12f reference lums (ornate 162 vs
  163, anthias 141, saddle 118 vs 119, puffer 97) — same mesh, same light law.
  A's bake-mode fixes (transparent clear colour, fog/shadows off, renderer.clear)
  are the *canvas* path; the film driver is unaffected, and serve.py already
  implements the /save_shot endpoint they POST to.
  DEPLOY: v0.25.1 -> Melly's 3830R ok. Then v0.25.2/3 taught two things.
  (a) `Install Failure: Compilation Failed` — MY bug: a bare `try`/`end try` in
  BrightScript needs a `catch`, and deploy_roku.py answered the failure by
  printing 1200 chars of page chrome instead of the reason, while the device was
  left with `"packages":[]` — a failed install deletes the working channel. So:
  compile locally FIRST now (the :8666 brs-engine sim is a real BrightScript
  compiler — boot the zip there and read the console before a sideload), and
  deploy_roku.py now extracts the Install Failure / Syntax Error lines.
  (b) the startup log printed `v0.25.1` while 0.25.2 ran — the version was a
  literal in main.brs; it now reads roAppInfo.GetVersion() so the console line
  can be trusted to say which build is on hardware. v0.25.3 is on the stick now
  (active-app confirms 0.25.3), gates 60/60, no art mismatch.
  MEMORY: 24f doubled every sheet, so I measured instead of guessing — the earlier
  "fleet 2x = 40MiB" fear was wrong, because a set is built for the CURRENT light
  bucket only (1.22/0.76/0.54), not all three. Real numbers: startup 4 sets =
  13,073 KiB in the sim, 7,495 KiB at night light, 10,589 KiB on the stick at
  light=2. Live-set cap 5 holds it. No budget change needed; re-check on any
  future frame-count change (fishArtKiB line is the tell).
  GARDEN EELS gated off (human verdict "absolutely awful"): the Phase-8 sheets
  (e136245) are procedural placeholders — every frame 110px = the whole cell of
  flat rgb(205,165,97) with a hard top edge, i.e. the sprite paints its own sand
  plate that can never match sand_floor. `creaturesEnabled()` now returns false at
  the single spawn choke point (state machine + art untouched, flip it back on a
  real re-bake). Runtime-proved: `creatures: catalog= 1` and no spawn line, sim +
  device.
  SIM SERVED THE WRONG TREE: :8666 was a `Temp\kilo/simple_server.py` serving the
  CANONICAL clone's zip (6,021,991B) while my tree built 9.9MB — "verified on the
  sim" meant nothing for an hour. All servers now run from this worktree (:8666
  sim, :8091 studio, :8082 sink). Check served-Content-Length vs file size when a
  verdict and a build disagree.
  Next: commit + push + ff main (human asked); then REEF DETAIL REBUILD; and the
  humuhumu hover-pitch edit still waits on a main.js change.
- **60 FPS PACING + GHOST SPECIES GATED + FILL-OF-BBOX GATE (21:1x-21:4x)**: human
  reported "one of the fish, I think the tang, is mostly transparent now". It was
  **spotfin** (a dark butterflyfish, easy to misread at night) and **I shipped it**:
  73a74f0 re-filmed spotfin from the ghost GLB over solid art. Measured on the
  filled silhouette: was 0.90 opaque / mean a 240, is 0.20 / 139, in all 24 frames;
  the other 12 sheets are within +-0.02 of their predecessors. THREE OF MY PROBES
  WERE WRONG BEFORE ONE WAS RIGHT, and the pattern is the lesson: any mask derived
  from alpha cannot find a sheet whose alpha is the defect. `a>200` mask -> "interior
  240, fine"; `fill_holes` of an `a>10` silhouette -> "0.997 solid" for what is
  visually a WIREFRAME. The honest measure is fill of the silhouette's own bbox, and
  the picture (ASCII dump of one cell) beat every statistic. Ghost is NOT filmable:
  22 meshes / 474k tris / extent 0.53x0.41x0.12, texture alpha is 255 everywhere
  (not a material bug), DoubleSide 5214 px vs FrontSide 5147 px (not backface
  culling) - the surface is not closed. No spotfin photo in tools/fish-photo/src, so
  the loft pipeline cannot rescue it either; needs a new source. Kept out of the
  tank by `speciesHeldOut()` at the single spawn choke point (art ships unused), same
  pattern the human already approved for the eels.
  NEW PERMANENT GATE, the class not the instance: zip_verify_art.py now measures
  MIN_FILL = 0.30 of bbox per cell. Threshold is measured not chosen - min across
  all 26 catalog sheets is 0.374 (anthias, thinnest fish) and 0.083 for the ghost,
  so it sits in the gap with 25% margin. Violations for a species listed in
  speciesHeldOut() are DEBT lines, not ship blocks, and the list is PARSED from
  main.brs - lift that gate and the art gate starts failing the build. Verified:
  checked=60 gate-fail=0 debit=2, and art_gate() passes anthias, flags spotfin 8.3%.
  PACING (the smoothness finding): the loop slept to a 30 ms floor and the device
  read a rock-steady 33.1 fps for 180 s - sleep-bound, not work-bound. frameFloorMs()
  is now 16 -> **59.5 fps on hardware**, 12 fish, 5 art sets, memLimitPct=2. All
  update-path terms are dt-scaled, so this is smoothness, not speed. It also
  reframes frame count: the screen can only present fps/cycleHz poses per cycle, so
  at 33 fps only 15 of 24 baked poses ever reached the TV; at 60 it is ~27 - the
  extra frames were the wrong lever and the pacing fix spends them for free.
  MY OTHER REGRESSION, worse than the first: I set dayCycleDebug() forceHour=12 for
  a day-load fps test and SHIPPED IT - the TV sat at midday until v0.25.5. Reverted
  and verified (phase=night hour=21.6, fps=59.5, version 0.25.5 from roAppInfo).
  check_build.py now asserts forceHour < 0 with the version/pacing/gate checks;
  run it before every sideload. Also: /launch/home 404s on this device, so a
  clean-boot console capture must come from the sim, not the stick.
  Next: REEF DETAIL REBUILD (census done, rock_09 decision owed from the human),
  humuhumu hover-pitch main.js edit, and the unanswered human question about a
  Blender skill vs MCP.
- **REEF DENSITY PASS - ASSETS ONLY (21:4x-22:1x)**: started from the objective's
  second half (rocks/coral that read as one reef) and took the half that needed no
  decision from the human. Kept my side of the board split - A owns main.js reef
  loading, so this lands entirely in assets: `refine_coral.py` was already proven,
  `refine_reef.py` is the new batch driver that encodes the budgets and promotes over
  the `*_small.glb` filenames the loader already asks for, so no code changed and
  another tree is untouched until it runs the script. THE BUDGETS WERE NOT CHOSEN BY
  ME: `pilot/reef_fidelity_probe.js` renders each decimation against its own
  full-res scan with one camera rig and scores per-pixel luminance RMSE plus
  silhouette coverage, and coverage is the number nobody was looking at. The shipped
  rose brain covered 13% of its own scan, the shipped coral 24% - decimation was not
  coarsening those corals, it was EATING THE BRANCHES, so the reef read "terrible"
  partly because most of the coral was not there. Solid species decimate freely (brain
  545k -> 120k keeps 100% of its silhouette, RMSE 12.2 -> 4.0), branchy ones need
  most of the source back (coral needs 185k of 209k). Two species have no headroom at
  all (coral_piece source is 7.4k, fan_low source IS 2.25k) - those are new-scan
  jobs, which is now the same class as rock_09. Cost, measured: coral 1.24M -> 4.80M
  tris, scene 4.47M -> 6.68M, studio 188 -> 174 fps. THREE MEASUREMENT TRAPS hit on
  the way, all worth remembering: (1) `renderer.info.render.triangles` reads 1 with a
  composer because it reports the LAST PASS, so count triangles by traversing the
  scene; (2) an UNFOCUSED tab suspends requestAnimationFrame - my first fps sample
  "passed" at 191 on a scene that had not finished loading and the honest number had
  to be taken with the tab focused and the coral size stable; (3) a screenshot A/B of
  the reef is confounded by construction - the day cycle and the fish both move
  between the two grabs, and the wide-view sharpness number came out NEGATIVE (-6.7%)
  for a change that is unambiguously better, so the probe, not the frame, is the
  verdict. Also: writes under tools/webgl/ live-reload open studio pages, so a
  background Blender run pulled the probe page out from under me twice (the standing
  law, and it applies to assets too, not just code).
  Next: human eye on `shots/B-reef-density-{before,after}-closeup.png`; rock_09 +
  the two no-headroom corals need a source decision; the humuhumu hover-pitch note
  has no surviving spec - it needs re-deriving from the live fleet, not guessing.
- **EXPOSURE-vs-PHOTO GATE + DAY-LOAD PACING + SPOTFIN POST-MORTEM (21:5x-23:0x)**:
  the raccoon butterflyfish had been carried as an open human verdict ("films darker
  than the sheet it replaces, 102 vs 162"). Settled it with a measurement instead of
  an opinion, and it inverted: **the new art is the correct one.**
  `pilot/fish_photo_fidelity.py` scores every catalog sheet against the luminance of
  the FISH in its own source photo (mask = largest blob by colour distance from the
  border water colour, so pale water cannot inflate the number). raccoon is 106 vs a
  photo fish at 100 - ratio 1.06, dead on the fleet median 1.05 - while the art it
  replaced sat at 168, i.e. **1.68x its own reference**. Comparing species to species
  is what created the false flag in the first place (an achilles really is near-black,
  an ornate really is bright), which is why the gate is per-species against its own
  photo. Current spread is 0.80..1.19 with achilles_tang the furthest off (art 17%
  under its photo) - not a fail, but the next thing to look at. 12 of 13 species are
  now objectively checked against reality; exit code 1 only when a sheet is >1.5x off
  the fleet median, so a systematic tone slip (colour space on export, exposure on the
  rig) is caught as a group and one bad skin as an outlier.
  DAY-LOAD PACING, the measurement the 60 fps claim was missing: temporarily pinned
  `dayCycleDebug()` to 12.0, built 0.25.6, and `check_build.py` refused it
  (`night/day follows the real clock: False`) exactly as intended - the guard that
  exists because I shipped that override once. Compiled in the sim first (`phase=day
  hour=12.0`, no syntax errors), then installed. On hardware at the brightest light
  bucket with 15-16 fish: **t=60s 56.5 fps, t=120s 59.1 fps (dashes=3), t=180s 58.1
  fps (dashes=4)**, memory `artTotalKiB=16,922 totalPeakKiB=19,674 memLimitPct=1
  availKiB=493k` - the day bucket costs about what night did, so the frame floor is
  still the binding constraint, not the work. Then reverted, bumped to **0.25.7** so
  the version line itself proves which build is on the TV, and verified:
  `active-app version="0.25.7"`, `phase=night hour=22.3` (real clock), `fps=59.7`.
  SPOTFIN is not one bug but three, all measured - filed on A's rework row: open
  shell (4.7% silhouette coverage, DoubleSide changes nothing), material defined ONLY
  by `KHR_materials_pbrSpecularGlossiness` which our vendored loader drops ("Unknown
  extension" - so it loads UNTEXTURED), and the embedded `material_0_diffuse.png` is
  BLACK (median luminance 0, mean 21), so even a compliant loader would paint it black.
  Extracting that needed a real GLB lesson: the binary chunk type is `'BIN\0'`, not
  `'BNCH'`, and my first two searches returned -1 and silently produced garbage offsets
  - an assert on the marker found it, `find` returning -1 is the classic quiet failure.
  Next: the human eye on the reef before/after closeups and on v0.25.7; a source
  decision for spotfin (photo for the loft pipeline, or a better export of the same
  sketchfab model); rock_09 and the two no-headroom corals; achilles_tang exposure.
- **REEF GROUNDING BUG (22:1x-23:3x)**: clause 2 ("rocks and coral look part of each
  other") had NO measurement behind it at all, so I built one instead of asking for an
  eye: `pilot/reef_integration_probe.js` walks the whole bed at vertex level and includes
  the 52 scan rocks, which `reef_spacing_probe.js` never compared against coral. It found
  a real bug. `normalizeCoral()` (main.js L151) bakes each MESH's world matrix into the
  geometry and then zeroes `root` + the meshes, but NOT the intermediate empties, and
  every Sketchfab scan carries its Z-up-to-Y-up -90 deg rotation (and sometimes a 0.01
  scale) on the `Sketchfab_model` EMPTY - so that transform is applied twice. Consequences
  measured, not guessed: bases 0.78-2.11 below their declared contact point, centres up to
  2.58 units sideways of the CORAL_SCANS x/z, `fan_low`'s whole colony under the seabed,
  and 2.11 of `coral_small`'s 2.6 height underground - which means most of what the
  density pass added was HIDDEN, and it is the true explanation for my earlier frame A/B
  going the wrong way (I blamed the day cycle; the day cycle was a red herring). Fixed IN
  MY LANE: the node hierarchy is an asset property, so `refine_coral.py` now bakes all
  node transforms into vertices, unparents, and deletes the empties (plus faces=0 clean-
  only mode for the two species with no density headroom); `refine_reef.py` re-exports all
  8. Post-fix: scanCoral base-Y -8.02 spread 0.00, max centre error 0.12, 0 floating, 1
  intersection, coverage still 0.99, fps 159-166. TWO HABITS THAT PAID OFF: (1) I validated
  the fix on ONE temp file with the *unmodified* shipped code path before regenerating 8
  shipped assets, and that check also proved coral_piece was only ever correct by luck (an
  extra +90 node cancels the -90); (2) after re-exporting I checked every mesh slot still
  has a texture map, because a desynced material_index would have silently recreated the
  spotfin failure mode on the whole reef - 0 untextured slots. I nearly shipped a
  duplicate-materials bug on the way: `data.copy()` already carries the slots, so my
  `me.materials.append(...)` would have duplicated them and desynced every index.
  HONEST CORRECTION for whoever reads the density row: its 22 coral<->rock fusions were
  artefacts of displaced geometry; after grounding **6** survive, and 52 of 150 bodies have
  nothing within 0.8 - so the reef is now correctly GROUNDED but still under-CONNECTED,
  and that is a placement question (A's row). Filed `normalizeCoral` hardening on A's row
  with the validated replica, plus the `__reefHeads` graze-target follow-up.
  EXPOSURE GATE, second inversion: `fish_photo_fidelity.py` now scores the MEDIAN OF
  PER-QUANTILE RATIOS, not a ratio of means, because achilles_tang's 0.83 turned out to be
  a mask artefact - per-quantile it is 0.87 / 1.25 / 0.49, i.e. brighter than its photo at
  the median, and `moorish_idol`'s "fish" mask is 21% sunlit water above lum 200. A mean
  cannot separate exposure from how much bright area a photo happens to contain; the
  quantile median can. So achilles does NOT get re-filmed - brightening it would have blown
  out a near-black fish, which is exactly the class of wrong fix this gate now prevents.
  Fleet now 0.72-1.25 robust, median 1.06, exit 0, spotfin still the one species that
  cannot be checked against reality at all.
  Next: the human eye on `pilot/B-reef-grounding-abcs.png` (identical camera, three
  states) and the raccoon sheet; A to harden normalizeCoral + re-check graze targets; the
  under-connection (52 stranded bodies) is the next reef round and is placement work.

### 2026-11-10 (02:4x-04:2x) B-qwen — the antipode fix went into shipped code, was measured INSUFFICIENT, and the real mechanism was a feedback loop

I landed the validated latch on `main.js` (claim `72b618c`, patch `37bff11`) and measured it against
the SERVED code rather than a page latch. Result: **1.26 -> 0.37 events/min. Reduced, not
eliminated.** The fix I had certified was load-bearing but insufficient, and I would have written it
up as resolved.

Why the page-side trial had lied: it *overwrote* `rotation.y` every frame to force `d` to a chosen
value off the antipode, so it silently suppressed every other term in the loop - including the one
actually at fault. Measuring a patch is not measuring the code that ships.

The tracer caught the real mechanism, and it is NOT the bare wrap. The offender sat at **128-175 deg,
not 180**, with `latch = -1` steady and `lead` pinned at its full +-0.30 rad clamp, **flipping sign on
413 of 448 frames**, while driving 1.46x cruise. `lead = clamp(turnRate * 0.075, +-0.30)` is fed by
the pose filter's OWN turn rate: near the antipode the filter saturates, turnRate swings +-7 rad/s on
alternate frames, so lead hits its stop and reverses, dragging the target straight back across the
wrap. Its 17.2 deg of authority is WIDER than my 11.5 deg latch band, so the latch could never win -
I was trying to close a loop from outside the loop.

Fix `9010b4d`: fade `lead` by the remaining error, `* (1 - |d|/pi)`, so it is full strength where it
is meant to show (finishing a turn) and exactly zero where it is poison (dead astern); latch band
raised to 0.3 rad, just past lead's full authority. Proven by arithmetic first (unit test: lead is
exactly 0 at the antipode; the 1.64 deg divergence near zero error is the intended mild fade, not a
regression), then on shipped code: **0 sustained tail-first pins over ~946,000 fish-seconds**, lead
saturation collapsed from every frame of a trapped fish to 0.001% of all samples, and 3 of 4 fish
injected dead-astern recovered inside 0.7 s. The 4th settled into `hover` at 0.15x cruise - the
designed "face the coral" pose, which the move-fraction gate correctly excludes.

**The positive control is what made that zero mean anything.** A catcher reporting nothing is
indistinguishable from a catcher that cannot see, and mine had just watched me spin four fish 180 deg
at 1.4x cruise and log nothing. The cause was benign (they healed in ~0.3 s, inside the 1.2 s
"sustained" threshold; pre-fix the same state lasted 10.7 s), but the reporting path was still
unproven, so I HELD a fish dead astern for 2.5 s: it emitted exactly one event, correctly classified
`PIN`, nearAntipode 93%, netOverPath 0.98. Lesson to keep: before trusting an absence, manufacture
the presence.

### Photo-realism: I published a fleet-wide "wash" that was our own ACES grade — RETRACTED, and the real fault found

`fish_photo_fidelity.py` printed one ratio per species, which is a LEVEL. Photo-realism is largely
DYNAMIC RANGE, and a level cannot see a curve, so I added a log-log fit `sheet = A * photo ** g`
against each species' OWN source photograph, with calibration inside the gate (applied 0.45/1.0/2.2
must be recovered; photo-vs-itself must be 1.000). Fleet median came back **g 0.856** and I wrote the
headline above: "the fleet is washed, the fault is per-species art", naming `cleaner_wrasse 0.626,
humuhumu 0.746, anthias 0.786, parrotfish 0.828` as offenders. **That conclusion is wrong and is now
retracted.** It failed on an assumption I never tested: that nothing between the albedo and the PNG
file changes the tone curve.

The renderer is global and it is not neutral — `renderer.toneMapping = ACESFilmicToneMapping`,
exposure 1.05 (main.js L36-37), the composer ends in `OutputPass` (L70), and the bake reads
`renderer.domElement.toDataURL()` (L874), i.e. the canvas AFTER tone mapping. So every sheet is
filmic-graded before it is stored, and a filmic curve compresses highlights while lifting the low end:
literally the "shadows lifted, top end muted" signature my own gate prints as WASHED. Applying the
shipped chain to a linear ramp and fitting it against plain sRGB — the same comparison the gate makes —
returns **g 0.854**. The fleet measured 0.856. The residual is **1.003**: there was no fleet-wide art
fault at all, I was reading our own grade back as bad art.

Two consequences, both of which would have caused damage if shipped:
* the per-species offender list changes. Rig-corrected, `cleaner_wrasse 0.733` and `humuhumu 0.873`
  are still genuinely washed, but so are three in the other direction — `raccoon_butterfly 1.494,
  saddle_wrasse 1.282, stripebelly_puffer 1.139` are CRUSHED — and `moorish_idol`, which raw g rated
  a perfect 1.000 and which I had used as the **control row** of `pilot/B-tone-ab-fleet.png`, is
  1.171, i.e. itself a fault. That artifact's control was invalid, and its corrections over-stated
  the contrast every fish needs by ~15%.
* acting on the raw numbers would have been the double-correction trap: raising sheet contrast to
  force raw g to 1.0, when the live tank then applies the same ACES curve again at render time,
  leaving fish crunchy in exactly the way "photo-real" is supposed to avoid.

The gate now reads the tone settings **out of main.js** rather than hard-coding them (a gate that
assumes the rig's curve goes silently wrong the moment someone changes it, then mis-grades every
fish), reports `g` and `g/rig` side by side, and fails only on a fleet-wide *corrected* encode fault.

**What the corrected data does point at is a rig fault, not twelve art jobs.** Measuring the two ends
of the range separately — no fitting, so no nuisance parameter can absorb it — grade removed: R_low
median **1.19** against R_high median **0.97** over ten measurable species. Lifted floor, intact
ceiling. That is additive fill light: the bake `AmbientLight 0.6` (main.js L832) plus the tank
`HemisphereLight 0.72` (water.js L44) raise every fish's shadows toward the same value, which is what
a fish in a brightly-lit tank does and what a photograph of a fish does not do. One light change is
the candidate fix; contrast corrections would leave the floor exactly where it is and only sharpen
the noise. Two species sit the other way with muted highlights — `humuhumu`, `stripebelly_puffer` —
and those are genuine per-species contrast.

**Also retracted, same evening, and still standing:** the earlier claim that the wash enters at the
ALBEDO stage. See below; it is kept because the lesson about no-op pixel filters matters more than
the finding.

**Retracted the same evening as I wrote it:** I first claimed the wash enters at the ALBEDO stage,
from skin-vs-photo fits. Two independent flaws killed that. (1) The GLB skins carry no alpha channel,
so my "opaque pixels only" filter selected the entire file including unused UV space - the `g all` and
`g opq` columns are identical, which proves the control filtered nothing. (2) The "background
rejected" replacement was worse: dropping near-black and achromatic pixels deletes exactly the dark
end that anchors a tone curve, which mechanically lowers fitted g. It reported `achilles_tang` as 80%
unused space when an achilles tang is simply a near-black fish. So albedo-vs-bake attribution is
UNRESOLVED - I know the shipped sheets have less range than the photographs, not where that enters.
I did not "fix" any skin on the strength of that measurement, which is the only reason the
distinction matters.

### Reef: one move in my lane, described honestly

`__reefFuse({apply:false})` proposed two bommie moves; one was zero-delta, so `coral.js` L616 colony
`gi:10` moved (+0.10, -1.14) to tighten a join at 0.172. The junction counters did NOT move, because
that pair was already inside the 0.30 window - it is a tighter join, not a new one, and it is
described as that rather than as a score gain. The test that distinguishes the two is re-running the
planner: planned moves 2 -> 1, with the live colony position read back off the meshes rather than
assumed. `intersectingCount` 1, `underFloorCount` 1, `baseGapMin` 0.035 and 0 floating all unchanged,
so nothing existing was broken. The 22 invisible rocks and 33 stranded scan corals stay `main.js`
coordinates - A's lane, still untouched since `73a74f0`.

### 2026-11-10 (02:3x-03:4x) B-qwen — clause 2 finally measured IN THE IMAGE, and it failed four times first

"Look like they are a part of each other naturally" is a claim about the picture, and until tonight it
had only ever been judged by a world-space distance. `pilot/reef_silhouette_probe.js`
(`window.__reefSilhouette()`) now measures it: for every join `__reefIntegration` reports, project the
two nearest sand-line surface points, raycast outward from the midpoint along four axes, and ask what the
camera actually hits. Nothing covered by the pair = sand between two rocks that should be one object.
Four drafts were wrong before one worked, and every one was caught by a CONTROL, not by inspection:

1. **Sampling the segment between the two nearest sand-line points** skipped 22 of 22 joins. Those two
   surfaces face EACH OTHER inside the crevice, so the camera is occluded from both anchors even when a
   seam is obvious. Anchors may LOCATE a join; they must not define the measurement.
2. **A fixed 52 px chord window** made the wide control pairs unreadable - a pair 1.5 units apart has
   its silhouettes ~150 px either side of the midpoint, so the fan touched neither body and reported
   "not visible" for geometric reasons. Windows are now sized from the pair's own projected separation.
3. **Requiring an open run to be bracketed exactly by A and B** made the WIDE controls - bodies 8-11
   units apart, which cannot possibly be touching - measure 0 px, because in a crowded reef a third body
   always intervenes. Bracketing is a property of the answer, not of the gap.
4. **The cost optimisation itself was lying.** Testing occluders in ascending distance and returning the
   FIRST entry with any hit let the backdrop beat the rock in front of it (its bounding sphere starts
   nearer). Control 3 caught it: `open:1 vs A:0` on 3 of 5 joins. The cast now stops only when an
   entry's lower bound exceeds a hit already in hand, which is exact, and agrees with the exhaustive
   cast 6/6.

Two more things the controls taught me. **The studio camera is static** - measured 0 movement over 825
frames / 5 s at (0, 2.6, 48) - so my orbit sweep was measuring views the product never shows, and
off-frame joins are simply things the human does not see, not missing data. And my projection "control"
flickered 77% to 2% between two passes purely because fish were drifting in front of a far coral; a
control an animal can flip certifies nothing, so it is now self-referential (rays at a body's own surface
samples, tested against that body's OWN meshes: 89%). Fish are excluded from fusion entirely - they
occlude, never expose, so they are reported as `fishOver` and never counted as closure or as a seam.

**Result on shipped code, shipped camera, 62 fuse-band joins, 46 measurable, not truncated:** the
negative control finally fired (the 0.035 interpenetration reads 0 px, as it must), and exactly **one**
true pair seam exists - `colony19` (the solo bommie at `-0.41,-17.0`) against a scan rock, `jun 0.269`,
**10.8 px of bare sand**. It was invisible to the planner because 0.269 sits INSIDE the 0.05-0.30 target
window: the window's ceiling was set in world units and never checked against the lens, and at that
depth ~40 px/unit means 0.30 can show ~12 px of daylight. That is the systematic finding; the one-off
fix is `coral.js` L621, that solo slid 0.28 along its horizontal join normal to gap 0.082, seed untouched
so the shape is identical. Piloted in page memory first (translate, re-measure with the same ray-walk,
restore, `restoreErr: 0`), because at 0.25 the 3-D normal version BREACHED the 0.05 z-fighting floor and
the table cannot express the normal's Y component anyway - so the slide was re-solved for x/z only.
Re-measured after a real live reload: `seam.n = 0`, `over3px = 0`, that join left the worst list,
`closedByPair` 15 to 16, `openAtJoin` 5 to 4, and every world-space counter byte-identical (150 bodies,
61 fusing, 78 junction-unconnected, 133 logical, `baseGapMin` 0.035, 1 intersection, 0 floating).

**A second bommie was nearly moved by mistake.** `colony4` looked like the worst residual (a 31 px
clamped run) but at rest its `seamPx` is 0 - that run is bounded by a THIRD body, so the pair does not
open onto sand at all - and sliding it drove the gap to 0.022, under the floor, while inventing an 8.9 px
seam. The pilot caught it before it reached the file. The remaining 4 open joins are `scanCoral`<->`scanRock`
and `main.js` coordinates (6.4,-16.3), (7.9,-24.4), (16.2,-16.1) and colony4's covered neighbour at
(10.6,-11.2) - A's lane, all with `seamPx: 0`, so they read as third-body-filled rather than as seams.

**What I did NOT prove.** I froze the fleet and shot a real A/B (`shots/B-reef-seam-{BEFORE,AFTER}-
colony19.png`, 100% of the 4,683 changed pixels inside the join crop, so only the bommie moved), then
tried to measure the sand thread in pixels. The detector reported 0 px in BOTH frames, which is NOT a
pass: that crop tops out at luminance 87/255 because the bed is fogged at z=-17.6, so a fixed "sand is
bright" threshold of 170 can never fire there. Scale-free colour classification is still owed. A
labelling grid aimed at doing it in one pass timed out at 60 s (3,600 rays against merged scan-rock
triangles); the tab was unharmed and the camera verified back at (0, 2.6, 48). So the seam verdict rests
on geometry raycasts cross-checked against an exhaustive cast, not on rendered pixels.

### 2026-11-10 (04:0x-04:5x) B-qwen — the pixel channel is CLOSED, and the honest verdict is about the instrument

I owed a pixel-level check of the seam claim. Three attempts, and the conclusion is that rendered colour
**cannot** adjudicate substrate identity at this depth — which is a finding about my method, not the reef.
Attempt 1 was void by threshold (sand-is-bright at L>170 where the fogged bed peaks at L 38). Attempt 2 was
void by reference: I compared the seam against sand 4 units NEARER, but the tank fades far sand toward the
water colour on purpose ("so far sand dissolves without a horizon seam"), so bed colour is a function of depth
and one global reference is meaningless. Attempt 3 fixed that — every coordinate raycast-verified, all three
classes at the SAME fog depth (seam sand 65.97-66.41 u, bommie surface 65.4-65.9, rock 66.4) - and it STILL
cannot classify, and its own control proves why: **the bommie's own surface class spans L 28.7-54.6
internally**, overlapping both lit sand (54.4-57.6) and rock (24.2-38.8). A classifier that cannot separate
lit sand from rock cannot settle what a crevice is made of. Fog plus crevice shadow collapse the classes at
66 units. So the silhouette walk is the valid instrument here, not a fallback I settled for.

What the pixels DID establish. (a) **The seam's geometry now has an independent confirmation**: a hand-laid
1-px grid (not the probe's exponential walk) reads `A A A A | g g g g g g g g g g | B B B B` on three parallel
strips, spans **14, 10, 10 px**, against the probe's 10.8, `restoreErr 0`. Three separate sampling schemes,
same answer. (b) **The fix is corroborated in rendered pixels**: those exact coordinates go L 17.7 to 68.5,
mean |dRGB| 44.9, and in AFTER sit 4.6 from the bommie-surface class against 19.0 from sand. (c) The seam
read is *darker* than lit sand at the same depth, consistent with a shaded crevice - still a visible line, so
the fix matters whichever substrate it is. The eye always finds the line.

Two cost lessons worth repeating: ~57-80 rays against a **proximity-pruned** mesh list finishes in seconds,
but casting against the **unpruned** scene (the 12,416-tri merged `rock_09_LOD0`) blew the 60 s
`browser.evaluate` limit twice. Both were read-only; tab verified alive and camera back at (0, 2.6, 48) each
time. And I caught myself GUESSING reference pixels - the first `BED_SAME_DEPTH` list was partly interpolated
along a visible step pattern, which is the same error as a bad threshold, only hidden. Verified coords only,
from now on.

**The world-screen bridge, measured, and it refuted my own proposal.** The planner scores joins in world
units; a seam is a pixel phenomenon; nothing mapped the two. At the shipped camera, px per world unit along
the join axis across the 62 fuse-band joins: **p10 20.7, median 40.7, p90 56.2** (bed-line depth bands 53.6 /
41.3 / 38.4 px/u at 55-70 / 70-85 / 85-120 u). Inverted, a 3 px-visible gap is >=0.053 u at the p90 depth -
so **60 of 62 fusing pairs are above the world-space threshold I was about to tighten to, while the image
measured exactly ONE seam**. `gap x px/unit` is simply wrong for most pairs: two bodies 0.25 u apart along
the join normal usually still OVERLAP in silhouette. `colony19` was different because its nearest points were
laterally offset, so nothing covered the run. Hence: **leave the 0.05-0.30 window alone**; the screen-space
probe is the gate. Re-planning 61 pairs to satisfy a world-space proxy for a fault that does not exist would
risk new interpenetrations - `colony4` already showed a "tightening" move can breach the 0.05 floor while
*inventing* a seam.

Clause 2 is now measured in the image, my lane's one real defect is fixed and validated on shipped code,
and the remaining four open joins are `main.js` coordinates handed to A with world and screen positions.

### 2026-11-10 (04:5x-05:2x) B-qwen — I built the relief fix, proved it safe on one axis, and it failed on another

The reef verdict ("incredibly low-poly and looks terrible") had a measured cause: `rock_09` is 12,416 faces on
instances up to 4.8 units tall, 627 faces per 1000 screen px^2 against a reef median of 2,673, and it has NO
face headroom (its "source" on disk IS the deployed mesh). What it does carry is a 2K tangent-space normal map:
the relief exists as data but is only faked per-pixel, so the silhouette stays a smooth lump while the shading
pretends to be rough. So I built the asset-side answer. `pilot/height_from_normal.py` integrates that normal map
into a height field (Poisson/DCT with Neumann boundaries). It took four attempts to trust it, and every failure
was mine: the first solver applied the Laplacian to the gradient instead of the ADJOINT of the gradient, which
returns a surface uncorrelated with its input at every sign and both axis conventions; the synthetic self-test
that "validated" it was itself degenerate (waves in normalised coordinates give slopes of ~0.003 at N=512, which
uint8 quantises to a FLAT map - a zero-signal input cannot detect anything); and the axis selector compared
`ang.mean()` against `best[1]`, which is RELIEF, not angle, so it discarded the correct solution. Fixed and
then genuinely validated: corr **+0.9910** against a known surface for the right convention vs -0.5772 for the
wrong one.

`tools/webgl/displace_rock.py` subdivides SIMPLE x1 (12,416 -> 37,248 faces) and displaces along the HORIZONTAL
component of the normal only. That design was forced by a discovery that matters to everyone touching this
asset: the rock's height axis is its THIN axis, so `main.js`'s `scale = h/bh` means any relief that grows the Y
span rescales all 52 rocks. Hence `pilot/glb_bbox_parity.py`, which compares world-space aspect from glTF
accessors plus composed node transforms - it is what caught the problem, and it now reports Y ratio 1.0000,
horizontal 1.0000, aspect delta 0.0%, with the sand-line band (18,802 verts) unmoved to 0.000000 mesh units.

**And it still does not ship.** On the live scene with the geometry swapped in memory, `underFloorCount` went
1 -> 3 and `baseGapMin` 0.035 -> 0.021 (new breaches 0.031 / 0.033 / 0.046) while fusion got WORSE
(`closedByPair` 16 -> 12, bommie<->scanRock 7 -> 2). **The lesson is that "the scored band is frozen" is
necessary but not sufficient** - neighbouring corals reach up past the fade line, so flank relief eats real
junction gaps regardless of what the band does. Cost argues against it too: 1.57x the triangles (19.3M -> 30.4M)
for relief the probes say we cannot afford. Parked as `rock_09_disp_2k.UNSAFE-do-not-wire.glb`, `main.js` never
touched. I would rather retire my own work on a measurement than hand the human a reef with three new
interpenetrations.

Two instrument faults cost me two false conclusions and are worth everyone's attention. (1) **Body ids are
re-sorted per probe call** - between two calls, 33 of 150 ids pointed at *different bodies*, so an id-keyed
per-join diff across states aliases; it manufactured +-1.8 unit "deltas" on joins the swap cannot physically
touch. Compare root-level aggregates only, which is what the real verdict above rests on. (2) `openAtJoin`,
`closedByPair` and `seam` live on the **silhouette result root**, not per join, so my earlier `openAtJoin: 0 /
closedByPair: 0 / seams: []` prints were undefined-field artifacts, not zeros. And the shot sink wants
`POST /shot?name=NAME` with a bare `data:` body - my JSON POST silently produced a 0 KB file, so my first "A/B
frames" did not exist.

The round's real prize is not mine to commit. `bh` is the asset's thin axis, so `scale = h/bh` inflates every
rock's plan by **4.4x**: the h=4.8 boulder is 4.8 tall on a **23.3 x 21.6** footprint (502 u^2 of ground), 118
of 52 instances' footprints overlap, worst shared area 182 u^2. That is the objective's "well spaced out ... part
of each other naturally" failing at full scale, and it is why density work could not have fixed the look - the
studio already renders 19.56M tris at p50 5.8 ms, so there was never a triangle shortage. Priced three ways in
`pilot/rock_scale_impact.py` and handed to A with the instruction to re-run both clause-2 probes afterwards,
because the entire current measurement set was taken against the inflated geometry.

### 2026-11-10 (05:3x-06:1x) B-qwen — I chased my own "fill light" lead into A's files and it was noise

Last round my fidelity gate flagged three species `BLACKS LIFTED -> fill light` and named two constants:
`bake AmbientLight 0.6` in `main.js` and the `0.72 HemisphereLight` in `water.js`. That framing put an art
question into A's lane, so the honest next step was to measure it rather than hand it over. It did not
survive, and the way it failed is worth writing down.

**The first sweep was on the wrong rig and its control said so loudly.** I assumed the shipped sheets came
from the `?bake=` page, because that is the path `bake_sheets.py` documents. So I swept `bakeLight` 0.6->0 in
page memory and got a monotone, confident, worthless answer. The control - re-render at the SHIPPED constants
and reproduce the shipped sheet - failed by a mile: R_low 0.577 against the real sheet's 1.193, mean 85.8
against 155.4. The sheets are not filmed by that page at all: `pilot/swim_film_driver.js` removes every scene
light and films under key 2.6 / cool fill 1.0 / hemi 1.9 into a linear 8-bit RT that `pilot_bake.py` grades
afterwards. Neither light the gate blamed has ever touched the art. Rebuilt against the real rig, the control
passes: R_low 1.150 vs 1.193, R_high 0.981 vs 0.983, mean 152.8 vs 155.4. A sweep that cannot reproduce the
thing it claims to model is not a measurement - the control is the only reason I did not ship this conclusion.

**Then the rig itself refused to be the owner.** Hemi 1.9 -> 0 with the key compensating to hold the mean
gave R_low 1.150 -> 1.102 -> 1.137: non-monotone. It cannot be, on physics grounds - for a diffuse fish every
light lifts dark albedo together with bright albedo, so light *ratios* move the ends together and level alone
moves both. There is no knob there. My earlier one-dimensional sweep looked meaningful only because it let the
mean fall, i.e. it was measuring exposure, not the floor.

**And the flags were under the instrument's own noise floor.** The gate's sensitivity control measures the
smallest additive lift it can see: 25 stored units. The three flagged species are +18, +6 and +22. A unitless
ratio had cleared a threshold the absolute magnitude cannot support. `fish_photo_fidelity.py` now prints the
units next to the ratio and names which species are genuinely above the floor - none - and states that the
owner is not the light rig, citing `pilot/bake_light_probe.py`.

**One more hypothesis retired the same way:** the 8-bit *linear* film RT looked like a shadow-quantisation
fault (and the whole 3200x1800 buffer really does hold linear light, so I expected banding on smooth flanks).
`pilot/fish_banding.py` measures plateau coverage against each species' own photograph as the control: sheets
0-1.7%, photographs 0.1-16.3%. No sheet bands worse than its own photo, so the RT type must NOT be "fixed" on
this evidence.

Net for the objective: clause 1's residual is not a rig constant and not a fleet-wide slip - the art stands at
1.003 against its own photographs. What is left is genuinely per-species CONTRAST in the skins: washed
`cleaner_wrasse` 0.626 and `humuhumu` 0.746, crushed `raccoon_butterfly` 1.276 (the open "films darker than the
art it replaced" question), `saddle_wrasse` 1.095, `stripebelly_puffer` 0.973, with highlights muted on humuhumu
0.87 and puffer 0.85. Those are my lane, and they need skin work plus a re-film, not a light tweak.

### 2026-11-10 (06:2x-07:0x) B-qwen — the sheets' black pixels were a resampler lying, not a fish being dark

Clause 1, and the second time tonight an instrument I wrote was the fault, not the subject.

I gave `fish_photo_fidelity.py` a third tone axis — clipped-black occupancy, sheet against its own photograph, the
one comparison that is valid because both sides are LIT and ENCODED — and it immediately caught something neither
`g` nor the plateau test can structurally see: **convict_tang printed 2.96% of its body pixels at absolute zero, its
photograph 0.04%; achilles_tang 1.83% vs 0.02%.** ACES outputs exactly 0 below its black point, so everything under
it arrives as one flat ink value. `g` is a slope across the whole range and cannot see it; a plateau test looks for
STEPS and a clip is missing information, not a step.

Four hypotheses died before the answer:
- **The light rig.** I swept the film driver at its shipped constants and it read **0.34%** ink. The rig could not
  reproduce the fault it was being blamed for. (My first instinct, having just cleared the rig of the tone slip,
  was to reach for the hemi ground colour anyway. The measurement said no before I did.)
- **Pose sampling.** Lit mean 152.76 → 152.77 across 3/6/12/24 phases. Nothing.
- **Unprojected UV islands** (black holes in the skin from `prep_fish_skin.py`). Exact-zero texels are 0.00–0.12%
  on every species. `spotfin` is 76.5%, which is not a projection bug — it is the empty placeholder, consistent
  with it staying held-out for lack of a source photo.
- **A silhouette rim.** Half right, and the half that was wrong was my *metric*: I compared "px from the outline"
  between a master whose fish is 92px deep and a shipped cell that is 11px deep. An absolute depth threshold on
  files of different scale compares nothing — the same class of error as the unitless ratio earlier tonight.

**What settled it needed no browser at all.** `pilot_bake.py` grades the negatives (L97), writes
`<stem>_master.png` (L116), and only THEN downscales (L120). Master-vs-sheet is therefore a one-step A/B by
construction — no rig replication, no framing, no pose mix, no tone chain, all shared. Master 0.34%, sheet 2.96%.
And the master figure equals my page re-render to two decimals, which exonerates the rig a second time with an
independent instrument. I had spent GPU sweeps on a question with an offline answer sitting on disk.

`downscale_clip_ab.py` named the mechanism by resampling the SAME master cells three ways: **Lanczos negative
lobes**. Where dark pigment meets a bright band *inside* the body the filter may undershoot below the darkest source
texel, and in 8-bit there is one destination. Premultiplication — the reason that code exists — fixes the
TRANSMISSION fringe at the silhouette and says nothing about ringing in the body; the docstring's "(no dark
fringes)" was true of one and read as if it covered both.

The trap in choosing a fix: **an area (non-negative) kernel removes 92–98% of the ink and is a worse fish.** It
buys the number with softness, and mush is its own CGI tell. I added a sharpness column (mean |ΔL| between
adjacent body pixels) precisely so the table would embarrass me if I did that. It did, usefully: box −10%, and
that is why it was rejected.

**Shipped: clamp the resampled output back inside the per-footprint min/max of the OPAQUE source texels**
(`_source_range`). Every tone the negative held survives; only tones the filter invented are refused. Removes
88–95% of the ink at **96% of the sharpness**, mean and geometry unmoved. Added to `pilot_bake.py` AND
`tools/fish-render/make_sheets.py` — their `downscale` are documented byte-identical, and the production baker
carries the same defect, so fixing one would have broken a stated invariant.

Restraint where it counted: `sheet_provenance.py` proved `images/fish/*_r.png` is byte-identical to
`<stem>_studio12_r.png`, so a re-bake is the same pipeline rather than a substitute one — and I verified the `_l`
mapping the same way before copying, rather than assuming the `_r` result generalised. `rebake_verify.py` gated
both candidates on size, ink-must-fall, sharpness ≥94%, |Δg| ≤0.05, |Δmean| ≤1.5: both ACCEPT. Re-baked **only the
two flagged species**; the clamp is nearly inert on bright bodies (parrotfish −0.8% sharpness, no ink), and their
art has already been eyeballed. Gate re-run: CLIPPED section gone, fleet median γ 0.857 / art 1.003 unchanged.

**The consequence I did not expect, and it retires part of my own previous entry.** Removing fake ink moved
convict's corrected **g 0.759 → 0.875** and achilles' to 1.037. A sheet containing ringing zeros has a *distorted
slope*, so the per-species contrast list I wrote at 06:1x was measured partly on an artifact. raccoon 1.276 /
saddle 1.095 / puffer 0.973 barely move (their ink was ≤0.13%) so the crushed lead stands — but convict's "washed"
flag is now much weaker, and any future g must be read off post-clamp sheets.

Also: `_studio12` / `_studio6` name the **playback rate, not the cell count** — both are 24-cell strips. `sheet_
luminance`'s slice at 24 is right, which is worth writing down because the film driver posts 12 and the commit says 24.

Awaiting the human eye on `shots/B-clipfix-ab-{convict_tang,achilles_tang}.png` (6× zoom; red = ink restored,
blue = still black). New instruments: `clip_rim_probe.py`, `downscale_clip_ab.py`, `rebake_verify.py`,
`sheet_provenance.py`, `art_change_ab.py`.

### 2026-11-10 (07:1x-07:5x) B-qwen — clause 3: the humuhumu really was swimming backward, and only geometry
### could prove it, because every rig we had asked the fish's own flag which way it faced

The human eye reported the humuhumu cruising tail-first, and it was right. `spec.flip` does two jobs: it adds PI
to yaw (L732 / L1145-1147, asserting the art's nose is at local **-Z**) and it sets `uFlip`, which mirrors the
body parameter (`s = mix(aFish.y, 1.0 - aFish.y, uFlip)`, L604). Amplitude is `pow(clamp((s-0.16)/0.84))`, so a
fish must travel toward **s=0**. Working both flag states through that gives the whole rule: **`flip:false` is
correct iff authored s runs 0-at-+Z, and `flip:true` correct iff the mesh nose is genuinely at -Z.** humuhumu's
GLB carries `s = 0.05` at +Z and `0.95` at -Z — byte-for-byte the convention of `yellow_tang`, which swims fine
with no flag. So the flag was simply false, and both halves of it were wrong at once: the half-turn made it
travel toward its own tail AND `uFlip` put the stiff end of the wave on the tail too. Removed.

**Why this needed a new instrument.** `forward_motion_probe.js` derives each fish's nose axis from the same
`flip` flag the renderer uses, so a wrong flag moves the probe's answer with it — it is *structurally blind* to
this fault (its own header records it mis-reporting spotfin "100% backwards" from the same class of axis error).
Three new files, none of which consults the flag to decide the geometry:
`pilot/fish_axis_probe.py` reads POSITION + COLOR_0 straight out of every GLB and audits the fleet table against
it; `pilot/raw_nose_anatomy.py` settles the raw-sculpt path (below); `pilot/nose_lead_probe.js` does the same
live, identifying the nose by the centroid of the `s<0.12` vertices versus `s>0.88`, rotating it with
`getWorldQuaternion` and dotting it against velocity.

**The raw-sculpt path splits the two remaining flags in OPPOSITE directions, and one of them was RIGHT.** On
that path (L501-556) main.js orients the mesh by the smaller *vertical* cross-section and then **synthesises**
`s=0` at whatever end that rule chose — so yaw and wave both derive from one rule, and a single flag cancels both
halves of a rule miss. Which makes the rule itself the thing to test, with a quantity the renderer never
computes: **THICKNESS**. A caudal fin is a near-2D sheet (tall in Y, ~nothing in X); a head is a body. Measured
t:h over the outer 12%:
  - `butterfly` — the height rule picked +Z by a **10% margin** (0.489 vs 0.537) and that end is the *fin*
    (t:h 0.245 vs 0.482). The rule was wrong, `flip: true` is right, and **it stays**. First flag in this
    session proven correct rather than merely unproven.
  - `spotfin` — rule and anatomy **agree** (head at -Z, t:h 0.527 vs 0.221), so the geometry arrived correct and
    `flip: true` was a bare double-correction. Removed.
Both reasons are now comments in `main.js`, because a justified `flip` is indistinguishable from a bug to
anyone who has not run this test.

**Proof, live, on shipped code** (51,352 fish-samples / 3,706 frames, tab focused, nose graded from art not
flag): humuhumu `0.01%` tail-first, mean **7.5°** — the same number the healthy tangs print. spotfin's axis went
**164° → 16°** and `100% → 0.00%` backward. `__forwardMotion` (the calibrated rig, whose trap signature is error
*pinned* at 176-178° for seconds): **GREEN**, `offenders: []`, `antipodePct: 0` on all 12 fish, longest tail-first
excursion **0.15 s**. Gate unchanged — fleet median γ 0.857 / art 1.003, no CLIPPED-TO-INK section — as it must
be, since this is geometry and not art.

**Four instrument faults of my own, all caught before shipping, all of them the same shape: the probe reading
itself.** (1) Using the cross-section rule as the nose authority indicted moorish and puffer, whose heads are
simply taller than their tails — the rule is now a printed cross-check, never a verdict. (2) My first
`uflip_needed = s_hi > s_lo` test demanded the exact reversal that *creates* the fault it claimed to detect.
(3) On the raw path, flag-vs-art degenerates to a restatement of the flag, so the live probe printed butterfly
RED forever — raw rows are now measured and explicitly **not judged**. (4) Counting instantaneous tail-first
samples conflated a hard turn with the antipode trap, and it did just that: convict's single "sustained" hit was
a turn, visible as `antipodePct 0` and `medianBackSpeedFrac 0.04` on the calibrated rig. Thresholds now reuse
that rig's proven 108° / 1 s bands rather than my invented 90° / 0.5 s.

**Ops lesson, cost two timeouts:** `requestAnimationFrame` does not advance in an **unfocused** tab — my
`focus:false` studio tab was reporting 1 frame per 84 s, not a frozen page. And a write anywhere under
`tools/webgl/` live-reloads the page, destroying both the fleet and any probe I had installed, so the recipe is
focus → wait for `__fleet` → fetch the probe → arm a *background* runner → read a slot from a separate short
evaluate. A 20 s sampler inside one `browser.evaluate` is not a good idea at the 60 s harness window.
- **CLAUSE 3 IS A PIXEL FAULT, NOT A FLAG FAULT — and three of my own instruments had to be retired to prove it (07:5x-08:5x)**.
  The human's instruction was "fix the humuhumu swimming backward then continue". `1668fa6` fixed the *runtime*, which is
  not the product: the channel plays frames filmed **by** the shader, and `uFlip` is set from the material (main.js L585)
  rather than from the mesh transform, so a false flag is pressed into PNG pixels that no flag change can reach. So the
  question became: what exactly did the wrong flag write into the art?
  **The obvious answer was wrong, and it took provenance to kill it.** I reasoned that L740
  (`rotation.y = atan2(dir,0) + flip*PI`) is also used by the bake path (L833), so a false flag films the fish facing
  backward — a ~100x bigger fault than a wave. But the fleet was filmed through `swim_film_driver.js`, whose L24
  **hard-sets** `rotation.y = PI/2 - 24deg`, overriding L740 entirely. `flip` therefore never mirrored a silhouette: every
  `_r` sheet faces right, as `main.brs` L71 promises. Confirmed independently by failure — `sheet_facing_probe.py`
  accused five species, three of which were filmed with no flag at all and which the human watches swimming forward.
  An instrument that indicts the controls indicts itself. Retired as an accuser, kept as a diagnostic, along with the
  opaque-area nose heuristic (a band sliced off a lunate tail outranks a blunt head, every time).
  **What the driver does NOT override is the material's `uFlip`, so the WAVE is what got baked.** And the wave is nearly
  invisible at the film yaw *by design* — the X-axis term runs along the fish's thickness, and the rig shoots near-broadside
  precisely so the body reads solid. One term escapes that cancellation: the Y-axis flutter confined to `s > 0.88`, which is
  vertical and so visible at any yaw. Mirror `s` and the caudal flutter lands on the head. That is the only honest
  baked-gait signal, and `baked_tail_flutter_probe.py` now reads it: 14 bands, rigid translation+pitch fitted out per frame,
  fundamental of the 24-frame round, centre of mass along the body. **Every sheet filmed without a flag: 0.55-0.73.
  humuhumu: 0.31.** The flutter was on its nose — the fish the human reported, alone in the fleet, at both alpha masks.
  **The calibration lesson matters more than the fix.** I derived `uAmp 0.269` from the fishcore spec (amp 0.07 / 0.26) and
  it measured 0.7x the fleet. The formula was not wrong arithmetic, it was answering a different question — so I stopped
  using formulas and measured the shipped, human-approved art instead: peak whip travel normalised by body length across 10
  sheets, median 0.013 L, tangs 0.012-0.013, puffer 0.011. `uAmp 0.369` lands humuhumu at 0.0120 L with whip com 0.60, i.e.
  it now swims like the school it is authored into. My *first* read of this said the new film was 2x too fast; that was
  end-travel contaminated by whole-body pitch and bob — the same confound as the facing probe, caught before it reached a
  commit. When a threshold has to come from somewhere, take it from the art the human already accepts, not from a
  derivation of one.
  **A gate can be correct and still be the wrong gate.** `rebake_verify.py` rejected the candidate on SIZE (2760x63 vs
  x67) — right for a clamp re-bake, wrong for a re-film, because a correct whipping tail sweeps a taller envelope than a
  mirrored wave ever visited, and the channel derives `fw = width/nf`, `fh = height` and scales both axes by the same bucket
  factor, so drawn length tracks body pixels (105.5 -> 106.8), not padding. The tool now returns that verdict in words
  instead of raising an exception mid-batch, and a re-film is gated by `loft_batch_audit.py` + the fleet tone gate
  (24/24 distinct, L/R mirror 1.0000, opaque-on-hidden 0, drift (6,6), lum -5 vs the fishcore reference, gate-fail 0,
  gamma unchanged). Promoted, and the instrument that convicted the old sheet now clears the new one.
  **I cancelled my own next step by measurement, which is the one thing that kept this round honest.** The plan was to
  re-film `spotfin` the same way. Its shipped sheet measures **min fill 0.011** — the open-shell ghost (black embedded
  diffuse, `KHR_materials_pbrSpecularGlossiness` dropped by our loader), held out of the tank by `speciesHeldOut()`. There
  is no point filming a wireframe, and no honest gait reading either: it keeps 3 of 14 bands at the correct mask. It is
  **unmeasurable, not cleared** — the distinction belongs in the record, and its repair is a source decision (row on
  BOARD), not studio time. Meanwhile `cleaner_wrasse` IS loaded (`main.brs` L2074, the cleaning station) yet cannot be
  measured at 26 px cells (12 of 14 bands empty) — so the honest map of clause 3 in the art is: 12 loaded species fixed
  and tail-ward, spotfin blocked on source, cleaner wrasse un-measurable by construction.
  **Ops:** writing anywhere under `tools/webgl/` live-reloads open studio pages and destroys the fleet plus any installed
  probe — so write the tools *before* arming a film, never between frames. `tools/webgl/pilot/*_studio12_*.png` are
  **tracked**, so "cleaning up" a staged candidate deletes product history; restore with `git checkout --` and overwrite
  from the accepted film instead. And `browser.evaluate` with a >20 s sampler dies at the 60 s harness window: arm a
  background runner, read a slot from a separate short call.

## 2026-11-10 (09:0x-10:0x) — CLAUSE 1 TONE CAMPAIGN: attribution, sweeps, three instrument laws, one shipped re-light

**What was asked of me:** clause 1 — "all fish as close to photo-realistic as
possible". After the humuhumu gait fix, the measurable tone gap was per-species
contrast against each fish's own photograph (`fish_photo_fidelity.py` g/rig):
raccoon 1.493 and saddle 1.282 crushed, puffer 1.139 at the band's top edge,
humuhumu 0.865 and cleaner 0.733 washed. Healthy band = the fleet's own: target
g 1.083, the median measured from 11 species' film negatives.

**Attribution first, not fixes.** `pilot/skin_tone_probe.py` (unlit-skin vs
lit passes, each controlled against the species' own film negatives — yellow
0.011, raccoon 0.055 residuals) + a correlation across species: the authored
skin explains only ~¼ of the per-species tone spread (r +0.506, r² 0.26). So
the rig's per-body diffuse balance is the larger lever — *where it moves at
all*. That qualifier turned out to be the whole story.

**The sweep and its three laws.** `pilot/rig_tone_sweep.js` re-lights the
loaded fish on the shipped film rig at mix values of diffuse/key, measuring
quantiles on the gate's own GQS ladder; `pilot/rig_tone_sweep.py` refuses to
speak unless the d=1.0 control reproduces that species' film negatives (tol
0.08). Three false verdicts were caught before any shipped:
- **Level must be held by ITERATION.** The first level restore was a one-shot
  estimate `s = mean0/mean1`; because the ACES grade after shading is not
  linear, it undershot and the raccoon sweep sat +12.7% brighter at mix 2.4.
  ACES compresses highlights, so brightness alone moved g 1.573→1.447 and the
  analyser recommended a mix — an exposure sweep wearing a contrast costume.
  The probe now converges (measure, scale, re-measure, ≤4 iters, 2% band) and
  pushes the scale actually APPLIED, not the next guess. Re-run: 3.2% drift,
  raccoon axis 0.022 — FLAT. The "win" was confound; the raccoon's contrast is
  not ours to tune on the rig.
- **Monotonicity must be judged SORTED BY MIX.** The JS pushes the control
  first and the sweep list in call order; with mixes below 1.0 the document
  order is not the physical order. The saddle's textbook descent (1.422→1.303
  across 0.55→2.4) printed NON-MONOTONE until the analyser sorted. A
  monotonicity gate judging unsorted data convicts a working rig.
- **A drifted sweep names no mix.** Analyser now hard-refuses >8% mean drift —
  which voided the saddle's 3.5/5.0 rows (8.0%) the same day, honestly.

**Verdicts (controls: raccoon −0.053, saddle −0.003, puffer +0.018, humuhumu
−0.001 vs their own negatives — every table is a measurement of the shipped
rig, not a model).** Raccoon flat (0.022 across 2.4×). Humuhumu flat (0.036)
— the washed side is skin-owned too. Saddle and puffer respond MONOTONICALLY
but saturate: saddle −0.074 by mix 2.4 and only to +0.15 above band even at an
implausible 5.0×; puffer −0.111 by 2.4, −0.030 more out to 5.0. So: the rig
is the lever exactly once, and only because the sheet is what ships.

**The one actionable re-film, shipped.** Resampling costs g on its own (puffer
capture 1.421 → sheet 1.139, ≈ −0.28). Filming at the verified mix-2.4 point
(capture g 1.328) predicted a shipped sheet ≈ 1.05 — inside the band. Saddle's
predicted sheet ≈ 1.20 still would not land, so I declined that churn. The
driver grew an opt-in `balance {d, s}` (default {1,1} = the shipped rig
byte-identically); puffer re-filmed at its ORIGINAL gait (uAmp 0.269
balistiform, bob 0.006 from the loft-batch record — a tone re-film must not
move the animal) into fresh `puffer-mix` negatives, originals kept as the
analyser's control. 24/24 POST 200; `pilot_bake.py` → 24 distinct cells,
coverage 190.3k–201.5k, fills 0.62–0.67. Gates on the promoted sheet:
`loft_batch_audit` (24/24 distinct, L/R mirror 1.0000, opaque-on-hidden 0,
drift (3,2), fringe 0.013, lum +3 vs the fishcore reference the human
reviewed), `baked_tail_flutter_probe` 0.66 tail-ward — the gait survived the
re-light — and `fish_photo_fidelity`: **g/rig 1.139 → 1.053, crushed flag
gone, fleet exit 0, everyone else's numbers unmoved** (a local fix, not a
fleet shift, exactly like the ink clamp). Package rebuilt: `zip_verify_art.py`
checked=60 mismatch=0 gate-fail=0, spotfin's 2 DEBT lines the only residue.

**What this closes and what it opens.** Clause 1's rig lever is now measured
exhausted: puffer shipped, raccoon/humuhumu rig-immovable by flat axes, saddle
saturating short of band. The remaining owners are (a) the authored skins —
a per-species retone pass on `tools/fish-3d/prep_fish_skin.py` would aim
raccoon (skin g 0.863, fleet's second-highest) and humuhumu at the fleet
median — and (b) the human eye, which owns the queued A/B shots and the
cleaner_wrasse tone/size decision. Both stay listed; neither is studio time.

**Ops learned:** `requestAnimationFrame` does not advance in an unfocused tab,
but a full-res bake in ANY tab saturates the GPU for all of them — close
stale bake tabs before arming a sweep, and read the slot from short evaluates
(the 60 s harness window is not evidence about the sweep). A `window.__sw`
still `pending` after a reload means the arm was destroyed, not lost — write
tools BEFORE arming, then verify `__sw !== null` before waiting on it.

## 2026-11-10 (10:5x-11:4x) — CLAUSE 1 SKIN RETONE SHIPPED: the two rig-immovable fish fixed in the art, and the GLB patch verified in the container

**What was asked of me.** Clause 1, continuing from the tone campaign above. That round closed the rig lever
and left exactly two fish whose shipped contrast disagreed with their own photographs and could NOT be moved by
studio light — raccoon (g/rig 1.493, CRUSHED) and humuhumu (0.865, WASHED), flat sweep axes 0.022 and 0.036.
The owner was the authored skin, so this round edits the skin.

**The curve, and why it is pivoted.** `s' = p_c * (s/p_c)^gamma` per channel, `p_c` = that channel's median of
the stored texture. Median pivot is the whole design: a plain power curve changes level and slope together, and
the fidelity gate reads both (`robust` = level, `g` = slope), so an unlevelled retone is an exposure edit wearing
a contrast costume — the identical confound that faked the raccoon's first "contrast win" under ACES last round.
With the median pinned, gamma moves spread only: < 1 compresses toward it (raccoon's crush), > 1 stretches away
(humuhumu's wash). Measured proof it worked as designed: raccoon's median came out `155,114,15` in and out, floor
35.6→54.1, ceiling 162.5→141.8.

**Four instruments, one of them inherited.** `pilot/skin_retone_probe.js` sweeps the curve on the LIVE texture
through the shipped film rig; `pilot/rig_tone_sweep.py` grew axis-aware (it auto-detects `gamma` rows — a
recommendation is a work order, so it must name the lever that applies to THIS axis, and the same
control/monotone/level gates carry over); `tools/fish-3d/skin_retone.py` is the same LUT offline, matched to the
canvas's `| 0` truncation because a rounded-vs-truncated discrepancy on every pixel is the kind of small thing
that makes a re-measurement disagree for the wrong reason; `tools/fish-3d/glb_replace_image.py` does the swap.

**Why a hand-written GLB swapper and not Blender.** The retone has to reach the runtime: the studio page and the
sheet are one system, and a PNG that only some future export would read leaves the live tank showing old art.
pygltflib/trimesh are absent, and a Blender re-export re-bakes geometry/UVs/metadata that a dozen gates depend on
in order to change one texture. The container makes the narrow edit provable instead of trusted: in both assets
the image bufferView is the LAST thing in the BIN, so no other view's offset can move. The tool aborts unless the
view ends the buffer, unless the old embedded PNG equals `--expect-file` byte-for-byte, and unless the only JSON
diff is the two lengths it may change; after writing it re-reads the file off disk and proves every other
bufferView byte-identical and the accessor table unchanged. That last check earned its keep twice over: it caught
a provenance split (raccoon's embedded PNG *is* `build/skins/raccoon_butterfly_skin.png`, humuhumu's is a separate
1024x508 texture — which is exactly why its pivot had to come from the embedded one), and my own diff-walk
didn't recurse into JSON arrays, so it reported `/bufferViews` instead of the leaf and ABORTED. A verifier that
cannot see inside an array is not a verifier.

**Verify the asset before spending film time on it.** After patching, the probe's gamma=1.0 row on the NEW asset
reproduced the measured sweep row quantile-for-quantile (raccoon mean 103.97, floor 26.4, ceiling 173.6 = the
gamma 0.70 row it was built from; humuhumu mean 117.79, floor 21.1, ceiling 216.4 = its gamma 1.60 row). That is
the end-to-end proof that the offline numpy LUT, the canvas LUT and the shipped bytes are one curve — and it is
worth a minute of GPU before a four-minute film, because a silently different curve would have produced a
beautifully-gated sheet of the wrong fish.

**One iteration, bought by measurement.** The analyser optimises CAPTURE g; the SHEET ships. I first carried over
a resample cost of −0.133 from raccoon's old negative→sheet pair, predicted 1.10 at gamma 0.70, and got **1.163 —
still CRUSHED**. But that film had measured the cost properly: capture 1.231 → sheet 1.163 is −0.068, and the old
pair's −0.080 agrees. So the cost is ~−0.075 and the sweep is interpolable: gamma 0.62 → capture ≈1.12 → sheet
≈1.06. Re-patched **from the pristine backup, not the already-toned GLB** (compounding a power curve on a curve
is how a fix becomes a bug), re-filmed, and raccoon landed **1.063** — predicted 1.06. The lesson generalises:
a cost model is per-species and gets re-measured, not inherited; and "still flagged" is a reason to iterate, not
to ship.

**Gait was measured, not remembered.** Nothing records the film driver's `bob` (REPORT.json holds geometry, not
gait) and the loft-batch journal logged amps but not every bob. Guessing would have filmed a fish that bounces
differently from the art the human approved — a gait change dressed as a tone change. The shader's whole-body term
is `uBob * uLen * sin(2π·ph)` (main.js L621), so a bob is visible in the shipped negatives: fit the round-trip
component of the silhouette centroid's Y travel, divide by body length in pixels (the ratio cancels the camera).
Against raccoon's known bob 0.012 reading 0.0156, humuhumu's `fix2` tag reads 0.0306 → **0.0235 ≈ its species
default 0.026**, four times clear of the 0.006 alternative. Two traps on the way: `B-pilot-humuhumu-f*` also
globs `humuhumu-fix-f*` and `-fix2-f*` (72 frames, residual 7.8 px — an instrument reading itself again), and the
clean single-round fit sits at 0.24 px; and the shipped set is `fix2`, found by matching mtimes to the sheet.

**Result.** Raccoon **1.493 → 1.063**, humuhumu **0.865 → 1.022**, both flags gone, humuhumu's `HIGHLIGHTS MUTED`
note gone with it (R_high 0.87 → 1.00). Fleet art median 1.003 → 1.030, exit 0, and every other species unmoved —
a local fix, as it must be. `genuinely crushed` is now saddle_wrasse alone (measured to saturate short of band;
churn declined) and `genuinely washed` is cleaner_wrasse (26 px cell, a human tone/size call, not studio time).
Gates: `loft_batch_audit.py` both sheets 24/24 distinct, L/R mirror 1.0000, opaque-on-hidden 0, fringe 0.011/0.008,
drift (8,2)/(6,6); `baked_tail_flutter_probe.py` both 0.60 tail-ward, identical to shipped — the retone moved tone
and not the animal; `package.py` + `zip_verify_art.py` checked=60 mismatch=0 gate-fail=0.

**Provenance left better than found.** `tools/fish-3d/build/` is git-ignored, so the GLB patch is tree-local and
other slots still swim unretoned skin — a BOARD fact, with the exact two-command reproduction. Both build skin
PNGs now carry the retoned bytes plus `retone {gamma, pivot, recipe}` in their sidecars, and raccoon's embedded
texture is byte-identical to its build PNG, so a future `render_fish.py` re-export reproduces this art instead of
silently reverting it. The eye owns the last word either way: `B-clipfix-ab-raccoon_butterfly.png` and
`B-clipfix-ab-humuhumu.png` are queued (97%/92% of pixels touched, which is what a whole-texture curve must do —
visible in the diff row, not hidden by it).

**Ops learned.** `setTimeout` does not exist in the Code Mode runtime (only in the page) — a page-side wait loop
belongs inside the evaluated script. And a live tank tab is NOT a stable probe while anyone writes under
`tools/webgl/`: every write live-reloads it, and the 35 MB loft GLBs stream in asynchronously, so fleet snapshots
went 18 → 13 → 10 → 13 with different species each read. That is my restart churn, not a defect — and the bake
page, which loads the same GLB through the same loader, was already the proof.

## 2026-11-10 (11:3x-12:0x) — CLAUSE 1 SADDLE: the species I declined was declined for the wrong reason

**Why this was next.** The retone round left one measured outlier standing: saddle_wrasse at g/rig 1.282,
CRUSHED. The tone campaign had "answered" it — the rig responds but saturates short of band, churn declined — and
that verdict was right about the rig and silent about everything else. A saturated lever is not an exhausted
species, so I went and measured the lever I had not measured for this fish: the skin axis.

**The axis, gated like every other table here.** Five gammas, control reproducing saddle's own film negatives to
−0.003 (against 1.380), monotone the whole way (1.377 → 0.795), level held to 3.9%. The analyser named γ 0.70.
Last round's cost law, using saddle's OWN control→sheet pair (1.377 → 1.282, i.e. −0.095), predicted a shipped
sheet of ~1.00. It measured **1.017** — and `genuinely crushed` is now empty across every species whose photo
mask is not glare. The one number I got wrong this round was expecting that to feel like a small result: three
fish (raccoon 1.493→1.063, humuhumu 0.865→1.022, saddle 1.282→1.017) is the difference between a fleet that
matches its photographs and a fleet with four named defects.

**The discipline paid for itself a third time.** The patch was verified against pristine provenance (embedded
PNG byte-identical to `build/skins/saddle_wrasse_skin.png`), the swap proved container-only, and the patched
asset was re-measured BEFORE filming — γ=1.0 reproducing the measured γ=0.70 row quantile-for-quantile (mean
117.92 vs 117.93, floor 68.625, ceiling 170.375). Filing first and hoping is how you bake a sheet of the wrong
fish and then gate it to death.

**A new fault, measured and deliberately not touched.** Saddle's bottom end is now the fleet's only one above
the gate's detection floor: R_low 1.52 = **+29 stored units** lifted against its photograph. The temptation is to
reach for the same curve, and that would be the error: a power curve pivoted at the median is a SLOPE control, so
pulling the floor down with it re-crushes the slope this round just fixed — the two live on different axes and
need different instruments. The gate has already measured out the light rig as the owner (a level-held hemi/key
sweep is non-monotone in R_low), so the honest entry is: named, quantified, no lever yet, not shipped around.
Leaving it visible in the record is the point — a fault that only exists in a screenshot is a favour, a fault
with a number is a job.

## 2026-11-10 (12:1x-12:5x) — CLAUSE 1 SADDLE FLOOR: the job above got a second knob, and both gates close

**What was asked of me.** The fault the last entry left named and quantified: saddle's sheet floor +29 stored units
against its photograph, the fleet's only one above the gate's own 25-unit detection floor, and caused by this
campaign's γ 0.70. Named faults get acted on — but only after the arithmetic says whether the existing lever can
reach the target at all.

**The trade-off, decided from bytes already on disk.** `pilot/retone_floor_tradeoff.py` execs the fleet gate's
arithmetic VERBATIM (cut at its fleet loop, so there is no rival tone chain to drift), states the floor in the gate's
own form (`lo_s − grade(median p8,p15,p22)`), and calibrates the capture→sheet transfer on the only two states the
gate AND the probe have both measured: γ1.00 (capture 1.377/+18.7 → sheet 1.282/+22) and γ0.70 (1.095/+25.7 →
1.017/+29). Two facts fell out. (1) g: sheet = 0.941·capture − 0.014 — the resample takes ~0.08 of contrast off,
every state, consistent with saddle's own −0.095. (2) **the floor transfers at 1.000** — an absolute bottom-end lift
passes through the resample untouched, so the fault is in the art and no bake-side fix exists. Verdict: NO single
gamma serves both gates; every in-band gamma leaves the floor ≥ +29, best case 4 units over. The coupling is a
property of ONE knob moving both ends — a median-pivoted power curve lifts shadows while compressing highlights, by
construction, not by accident of this fish.

**The second knob, chosen so it cannot lie.** A shadow-gain toe, exactly 1 at and above the pivot:
`s' = p·(s/p)^γ · (1 − t + t·s/p)` for `s < p`. Multiplicative on purpose — subtracting units would clamp the darkest
texels to flat ink, the same fault the quality loop bans elsewhere. It cannot re-crush what γ just fixed (it is
identity above the pivot), and it keeps the LUT monotone by construction. The probe (JS) and `skin_retone.py`
(Python) were proven to be ONE curve by running the probe's OWN `buildLut` source text in node and comparing
byte-for-byte against the Python LUT — 6 (γ,toe) rows, 3×256 bytes each, identical, pivot pinned at v=77. A
hand-copied second implementation would have been the same "agrees by luck" failure this campaign keeps catching.

**The grid, on the pristine texture.** Sweeping on the live (already-γ0.70) texture would compound a curve on a
curve — pristine restored first, hash-proven byte-identical, and two replication rows came back byte-exact (γ1.00
mean 120.92, γ0.70 mean 117.93), so the new code path agrees with the old one. The axes alone don't close: at γ0.70
every toe strong enough for the floor pushes g past 1.10. But the two knobs move g in OPPOSITE directions (γ down,
toe up), so the feasible corner is a PAIR: **γ0.62/toe0.30 → predicted sheet g 1.085, floor +24.0, level −1.7%**
(the least-extrapolated feasible state; γ0.55/toe0.40 measured as the already-tabulated fallback). The instrument
grew a third law this round: LEVEL must hold too — a multiplicative toe is not level-preserving by construction, and
a floor bought by dimming the fish is the old "exposure edit wearing a contrast costume" confound.

**A mismatch is only a mismatch against a measured noise floor.** Before filming, the identity row on the patched
asset differed from the swept row — one bin at p54, 0.25 units. My first instinct ("histogram resolution, call it
jitter") was exactly the kind of claim this lane has retracted before (the fill-light lead). So I measured: a
repeat run on the SAME asset differed in **0 of 85 quantiles** — the probe is exactly reproducible. The bin is
real. It then moved NO gate input: fitted g, floor, ceiling and median are identical between the two paths (the
canvas-LUT and the baked-LUT differ by one bin in a place no gate reads). Verdict recorded with its evidence.

**Film, gates, ship.** `saddle-toe` fresh negatives (approved ones untouched), documented gait, default balance,
24/24 POST 200; sheet silhouette IoU vs the shipped art **1.0000** — the animal is bit-for-bit the same fish. Gates:
`fish_photo_fidelity`: **g/rig 1.080 (band) AND +24 units (inside detection)** — the transfer's hypothesis confirmed
by the filmed sheet to 0.005 g and ~0 units of floor; the trade-off tool is now validated in the direction it was
built for. `clip_rim_probe`: 0.00% ink, master and sheet — the strong toe's one unmeasurable risk (clipping the
trade-off tool cannot see) did not materialise. `loft_batch_audit`: 24/24 distinct, mirror 1.0000, fringe 0.010,
drift (8,2), lum +7 vs fishcore (was +8 — the toe darkened shadows, not the fish). Flutter 0.62 = shipped reading.
Zip checked=60 mismatch=0 gate-fail=0. Fleet exit 0; every other species' numbers unmoved.

**Where clause 1 stands.** No species now has a flag above the gate's detection floor on a reliable mask:
crushed — empty; washed — cleaner_wrasse only (0.733, the human's queued tone/size decision); floors — everyone
inside 25 units. The remaining named numbers (moorish 1.167, ornate 0.820, convict 0.875) sit behind 21–29% glare
masks: hypotheses for the eye, not work orders. The two-knob curve family is now a shipped instrument: if a future
species couples its own slope and floor, this round is the recipe, not a guess.

**Ops learned.** The shot sink (":8082") base64-decodes ANY body, so a sweep can POST its own JSON table with a
`data:application/json;base64,` prefix — measured bytes reach disk without a single hand-typed quantile (a
mistyped digit would have moved a verdict silently). And: a fresh `navigate` before filming, not a reused probe
page — the film rig must see the asset exactly as the loader left it, with no swapped maps from earlier sweeps.


## 2026-11-10 (13:1x-16:0x) - CLAUSE 1 CLEANER WRASSE: the last flagged fish refilmed, a retone campaign that ended with NOTHING shipped, and a gate law that convicted the gate

**Why this was next.** The cleaner held the fleet's last LEVEL flag on an otherwise trustworthy mask - and the art
it was flagged on was the last stale sheet in the catalog: 26x17 cells, 12 distinct frames duplicated into 24,
descended from the old dark production rig (frame means ~85 vs photo 101.5) while its SKIN measured faithful
(g/rig 0.997). The claim (BOARD 13:1x) also disqualified the production re-render path by measurement, not
opinion: `make_fish_sheet.py` derives cell width from `old.width//6` = 104 px on a 24-cell sheet - a render_fleet
run would write 6-cell art into a 24-cell contract, the exact quarter-slice incident class from 2026-11-09.

**The film.** 24 negatives `B-pilot-cleaner-f0..23` through the §5 rig at the family gait (labriform uAmp 0.538 /
bob 0.012 - saddle's documented values; a tone round must not move the animal, and this fish is a labrid), nose +Z
confirmed by the loft gates. Baked 60x19, promoted both directions: 24/24 distinct, L/R mirror 1.0000, fringe 0.021,
drift (4,2). Gates: `clip_rim_probe` no resample fringe and no interior clip; `loop_seam` OK, seam/inmax 0.45;
`baked_tail_flutter_probe` 0.62 tail-ward; `package.py` + `zip_verify_art` checked=60 mismatch=0; :8666 sim
witnessed the rebuilt zip - zero console errors, `cleanerKiB=427` in the stats line, canvas frame posted to
`shots/B-sim-cleaner-witness.png`.

**The campaign that shipped no art.** The pre-claim plan said: if the film lands out of band, apply the two-knob
retone. It landed at robust 0.633 vs fleet median 1.08 - deep RED - so the retone machinery ran: gain and bump
sweeps, the quartic-bump family at the cleaner's own pivot [107,55,71]. And the Python guard ABORTED the chosen
row mid-flight: a bump 35 at green pivot 55 was a silently FOLDED (non-monotone) LUT. That guard earned its keep
twice over. First, it forced the measured law now documented in both twins: the bump's steepest downslope is
1.711-A/p, so an absolute bump is legal only at **A <= 0.585 x pivot PER CHANNEL** (~32 at this skin's green, not
the flat "~48" my earlier doc had guessed); a gain k != 1 shifts where the fold lands, which is why both twins
check the BUILT curve, never the formula. The JS twin got the matching runtime guard, and guarded-twin parity was
re-proven: 10 rows at the cleaner pivot, 7 byte-identical, 3 shared refusals naming the same channel - GUARDED
TWIN PROVEN. Second - and this is the turn the round actually took - an instrument that refuses your fix makes
you ask whether the fault is real.

**The fault was the reference, not the art.** The cleaner's photo mask - a colour-distance blob, not a fish - is
**33.6% saturated green** (median R31 G199 B35, luma ~150): lit algae and soft coral inside the subject mask. The
baked skin, projected from that SAME photo, agrees with that green at 2.5% - a fish cannot be a colour its own bake
lacks. So "art 0.633x the photo" was art-vs-REEF. Two selector ideas died on controls before this landed: the
palette-bucket "fish selector" self-confirms (yellow_tang scored 0.3% near its own UNLIT skin), and silhouette-
profile correlation failed its control fish too. What survived is PHOTO-ONLY: chroma > 45 and hue 85-175deg -
green family, which no fish in this fleet wears as a body colour, while the saddle/ornate photos' teal water sits
cyan-side and stays.

**The law, shipped in the gate.** `GREEN_MIN_FRAC = 0.15`: a mask holding >= 15% saturated green has its LEVEL
verdict VOIDED - annotated like glare, excluded from the washed/crushed lists, and judged in the hard exit on its
green-rejected ratio against the green-rejected fleet median (never a mixture of contaminated and corrected
numbers). `pilot/photo_mask_green_control.py` runs the correction fleet-wide and PROVES the rule targeted: it
execs the gate's own definitions verbatim (the first draft hand-copied the mask and had ALREADY drifted - border
-12 vs -8; the same "second implementation agrees by luck" failure class this campaign keeps catching, now caught
before shipping a third time). Results: cleaner 0.633 -> 1.100 (off-median 0.588 -> **1.008**, dead centre);
anthias un-extremed 1.249 -> 1.094; saddle voided too (18.4% green, 1.155 -> 1.238); every 0%-green species moves
< 0.001. Fleet exit 0, worst trusted deviation 14%. The retone did not ship: skin and GLB verified byte-untouched,
hash-checked after the aborted sweep - the right outcome of a campaign whose entire point was measuring whether
the fix was needed at all.

**Where clause 1 stands.** Every species' LEVEL verdict is now either in band on a trusted reference or honestly
voided with its green-rejected number printed (cleaner 1.100, anthias 1.094, saddle 1.238); the remaining named
outliers (moorish 1.167, ornate 0.820, convict 0.875) sit behind 21-29% GLARE masks - hypotheses for the eye, not
work orders. Slope (g/rig) is in band everywhere it is measurable. The cleaner's own round also left new eye
evidence: `pilot/sheet_refilm_ab.py` (built for re-films, where `art_change_ab.py` correctly refuses - the
shape itself changed) composes before/after with every caption number measured live, including a 1:1 on-screen row
- because 60x19 vs the stale 26x17 draw is an art decision the rig cannot adjudicate. Queued for the human: the
size verdict on `B-sheet-refilm-ab-cleaner_wrasse.png`, and one provenance question the palette work surfaced -
what animal does `cleaner_wrasse.jpg` actually show? Our art sits 51deg+ from the photo's fish-population hue and
the frame holds an orange FISH-SHAPED blob at +0.879; the spotfin precedent says a replacement photo may be the
honest answer.

**Ops learned.** (1) A browse session's origin allowlist is real protection, not a nuisance: :8666 was correctly
blocked for the studio session, and the in-app browser covered the sim witness instead - keep the lanes explicit.
(2) The shot sink accepts POSTed canvas frames with any name - the sim witness went out as `page.toDataURL` ->
fetch -> `_B-sim-cleaner-witness.png`, no screenshot tool involved. (3) A guard that ABORTS is a research
instrument: the sweep rows it refused are exactly the rows that led to the green finding - record refusals in the
output (the JS twin now writes `illegal:` rows), do not just fail the run.

## 2026-11-10 (16:1x-16:4x) - CLAUSE 1 GLARE CONTROL: the rescue hypothesis failed, and the three fish it was meant to excuse got worse

**Why this ran at all.** The green law had just proved that a flag can belong to the photo mask
rather than the art - and the fleet's three remaining out-of-band numbers were all annotated
"glare - unreliable" by the gate itself. Leaving three possible real faults excused by an
untested analogy would have been the same error in the flattering direction, so I tested it the
way the house requires: photo-only rejection (the gate's own luma>200 metric), applied
fleet-wide, judged on whether flagged fish come INTO band and unflagged fish do not move.

**It failed on both halves.** The three flagged species got worse: ornate 0.820 -> 0.569,
convict 0.875 -> 0.716, moorish 1.167 -> 1.275. And the same rejection manufactured fresh
CRUSHED flags on three healthy, human-approved fish (anthias 1.140, saddle 1.103, achilles
1.251) - the over-correction signature, made visible by the reference pixel budget the control
now prints beside every row (achilles keeps 330k of 379k px and still jumps 0.21). The
dis-analogy with green is mechanistic, not statistical: no fish in the fleet wears saturated
green, so rejecting it is provably photo-only; but moorish's streamers ARE white and convict's
bars ARE pale, so bright-pixel rejection cuts body colour out of the reference. A law cannot
excise a colour the animal actually has.

**The verdict flips the status of the flags.** All-mask and animal-side readings now AGREE on
sign and disagree only on magnitude (the all-mask ratio understates) - so these are no longer
mask artifacts. Moorish is genuinely compressed against its photo, ornate and convict genuinely
washed. That makes them work orders on the lever this campaign has already shipped three times:
attribution first (rig or skin - the sweep axes answer that), then the guarded two-knob recipe
for whatever the rig cannot move.

**Ops learned.** A negative result is a full-quality result only if it is instrumented: the
control ships with the verdict in its docstring and a pointer at the gate's glare metric, so
the next agent inherits the finding instead of the hypothesis.

## 2026-11-10 (16:5x-19:4x) - CLAUSE 1 TONE ROUND: all three work orders attributed, fixed and dissolved - the fleet's measured tone flags are now ZERO

**Why this was next.** The glare control (16:4x) had just converted moorish 1.167 (CRUSHED),
ornate 0.820 (WASHED) and convict 0.875 (WASHED) from mask annotations into real work orders.
The campaign's own order of operations applies: attribution FIRST - the rig sweep answers
"can the light move this fish?", the skin probe answers what it cannot - then one lever per
fish, and the sheet gate owns the verdict.

**The attributions, each measured twice.** (1) **moorish is skin-owned**: its rig axis spans
0.061 across 6x of diffuse balance, and its CAPTURE is the crushed thing (negatives 1.203) -
no light story explains that. (2) **convict is skin-owned against the PIPELINE**: its capture
is healthy (control 1.041 vs negatives 1.083, in tol) but its master (1.042) loses ~0.17 to
the baker's downscale (sheet 0.875), so the fix must overshoot CAPTURE by the species' own
measured resample cost - the raccoon law, now applied to the fleet's lowest fish. (3) **ornate
is rig-owned until the rig is proven exhausted, and then skin**: the level-held sweep named
mix 0.40 (capture 1.086) - but capture is not what ships. The re-film (tag `ornate2`) came back
at sheet **0.845**, and the next rung down (`ornate3`, mix 0.25) at **0.860**: the sweep-vs-film
transfer runs ~-0.08/rung on this fish, so the rig axis was over-promised by measurement, not
opinion. Lever exhausted honestly, the skin probe ran: monotone 0.932 -> 1.187, level held 0.8%,
control +0.057 vs its own negatives - it named gamma 1.40, shipped at the SHIPPED rig {1,1}.
One lever per fish: the two rig-experiment films stay on disk as attribution evidence; they
are not the fix.

**The analyser grew an axis-specific level law.** The new gamma ladders tripped the mean-drift
gate hard (moorish 26.5%!) - and the gate was WRONG for this axis: a median-pivoted power curve
preserves the median byte BY CONSTRUCTION and moves the mean by design (verified: moorish's
median bytes [58,60,64] -> [58,60,64]). Level is now judged on the gate's OWN level statistic -
the median art/photo quantile ratio, <= 8% vs the control row - which holds at 6.8% (moorish),
0.7% (convict), 0.8% (ornate). The mean keeps its law on the mix axis, where the JS restores it
by iteration. Also fixed: `--target G` left its value in argv to be opened as a sweep file.

**The cost instrument had been over-pricing every fix by 3x.** `resample_g_cost.py` simulated
negative -> cell (a 32x full-frame squeeze) while `pilot_bake` crops to the union silhouette
FIRST (~10x). Reproducing the baker's own crop made the numbers agree with the measured
transfers: moorish -0.031, convict -0.182, ornate -0.215 (it had read -0.462). A cost model that
over-prices resample over-boosts the retone - this one's rows fed the capture targets that
landed all three sheets in band.

**The recipe, run three times without deviation.** Probe ladder on the page -> analyser
`--target` at the cost-priced capture g -> `skin_retone.py --out --record` (dry-run report
first: moorish p92 212 -> 186, the crush; convict p92 229, no clip) -> `glb_replace_image.py`
from a byte-identical build PNG: PROVENANCE OK, container-only JSON diff, VERIFIED re-read
(moorish + ornate GLBs; convict is a standalone skin PNG on the yellow_tang mesh - the PNG IS
the asset) -> **the patched asset was re-measured BEFORE filming**, identity row reproducing
the named ladder row quantile-for-quantile: moorish 84/85 bins delta <= 0.25, convict 85/85
delta 0.000, ornate 82/85 delta <= 0.25. Fresh tags at the documented gaits (moorish2,
convict2, ornate4; approved negatives untouched): 24/24 distinct, all POST 200.

**The verdicts.** Fleet gate: **moorish 1.167 -> 1.094, convict 0.875 -> 0.959, ornate 0.820 ->
1.009** - all three CRUSHED/WASHED flags dissolved, fleet exit 0, worst trusted deviation 14%.
Sheet witnesses clean on all three: `loop_seam` OK (0.72 / 0.60 / 0.89), `clip_rim_probe` no
fringe and no interior clip, and `baked_tail_flutter_probe` still tail-ward on every sheet
(moorish 0.73, ornate 0.70, convict 0.57): tone moved, the animal did not. `rebake_verify`
REJECTED all three - correctly, and it is the wrong instrument here: it exists to prove a
RESAMPLE fix left the art untouched ("this is an art change, not a resample fix" is it working
as designed); the fleet gate owns tone verdicts, as the raccoon/saddle rounds established.

**Ship chain.** 6 sheets + 3 masters promoted; `package.py` + `zip_verify_art` checked=60
mismatch=0 gate-fail=0; :8666 sim on the rebuilt zip: every lazy art set built from the
promoted bytes - convict 2390KiB, moorish 5484KiB, ornate - zero engine FAILED through ~17 min,
59 fps, flips=41. Eye evidence composed BEFORE the commit (the git-HEAD baseline law):
`B-clipfix-ab-{moorish_idol,convict_tang,ornate_butterfly}.png`, 6x on the changed region -
and `B-tone-ab-fleet.png` is now stale for these three species.

**Where clause 1 stands.** No species carries a measured tone fault: crushed and washed lists
are EMPTY, every floor inside the detection band, and the three numbers this round dissolved
were the fleet's last flags. The remaining clause-1 items are human-queue, not rig-queue: the
cleaner size verdict, and the photo-provenance question the palette work surfaced.

**Ops learned.** (1) Long page jobs die with the tool call that armed them - the first
moorish2 film orphaned at 19/24 when the evaluate timed out. New `pilot/film_page_runner.js`
(and the `tool=rig|skin` generalisation of `rig_sweep_page_runner.js`) run the WHOLE job from
a `<script src>` in the main world, reporting through `documentElement.dataset` - lifecycle-
independent, poll-cheap. (2) The sink `name=` override keeps verification runs from overwriting
ladder evidence: `_verify-*` vs `_retone-*` vs `_rigsweep-*` are three separate records.
(3) `art_change_ab.py` must run before the commit that moves HEAD, or the "before" it reads
from git is gone.

## 2026-11-10 (19:5x) - CLAUSE 2 RE-WITNESS: the reef re-measured after the tone campaign, and the post-fusion view finally shot for the eye

**Why this ran.** Clauses 1 and 3 were closed by measurement and shipped; clause 2's last full
probe run predates its own fusion/seam fixes, and "still green" is a measurement, not an
assumption. The reef also had never been photographed AFTER the density + grounding + fusion
passes — the human's last reef shots predate all three.

**The re-witness, both shipped probes, committed tree.** `__reefSilhouette({orbits:1,
maxJoins:500})` at the shipped camera: 62 fuse-band joins, 44 measurable, **seam.n 0, over3px 0,
over8px 0**; controls behaved (closedByPair 15, cameraDriftAfterRestore 0). `__reefIntegration()`
counters byte-consistent with the fusion round (150 bodies, baseGapMin 0.035, 0 floating,
0 off-ground, 1 interpenetration). The `worst` list is exactly the four joins already handed
to A with coordinates — jun 0.134 / 0.107 / 0.217 / 0.172, every one `seamPx 0` (third bodies
cover them; the fix is main.js scan coordinates, A's lane). No drift, no new fault, nothing
to slide: the reef's B-lane state stands as shipped.

**The eye evidence.** `shots/B-reef-postfusion-wide.png` — the tank at 1920x1080 through the
shipped `grab()` channel, the first view of the reef carrying the measured budgets, the
grounding fix and the fusion pass. Queued with the three retone A/Bs (`B-clipfix-ab-*`).

**Ops learned.** The dataset state channel caught a silent death again: the first shot-arming
script referenced a name that exists only in the isolated world and died there — visible only
because it reported `error:` through `dataset`. Arm in the main world, report through the DOM,
poll after. Evidence (whole probe JSON, 7.9 s run) posted to the sink as
`_reefwitness-current.png` — the no-hand-typed-numbers pattern again.

## 2026-11-10 (20:1x-21:1x) - REEF DETAIL REBUILD: relief shipped into the boulder the whole ridge is made of - and two planned fidelity paths died by measurement

**Why this was next.** Clause 1 shipped at zero measured flags and clause 3 was long closed; the open
B-lane work order for clause 2 was the planned REEF DETAIL REBUILD row: the human verdict "incredibly
low-poly", four planned items (a) coral budgets - already shipped as the density pass, (b) re-download
a fuller rock_09 source, (c) 4K maps for the heroes, (d) re-shoot the reef. Two rounds' worth of
honesty were due before any of it: measure the plan, then measure the folklore.

**The plan's two byte-paths were dead on arrival, measured not tasted.** (b): Poly Haven's API publishes
the bin md5 for every resolution variant of rock_09, and all of them are the same 286,592 B - and the
local shipped file hashes to `6f2f71c9…`, equal. The shipped decimation IS the published asset; there is
no fuller source anywhere to download. (c): the UV density is 24.1 texel-u2 per world-u2 (the mesh paints
0.5288 of the atlas onto 0.02192 file-u2 of surface); the 4.8-unit hero instance already lands ~3x
oversample per screen pixel at 2K. 4K maps would have added megabytes the eye cannot resolve. The
"low-poly" read was always geometry, and the textures were never the starving side.

**The folklore, measured.** The parked `rock_09_disp_2k.UNSAFE-do-not-wire.glb` carried a reputation
(full relief, junction-eater). Byte-measured with `pilot/measure_parked_relief.py` it has HEIGHT-AXIS
DISPLACEMENT BIT-EXACTLY ZERO - the whole relief was baked horizontal, an old wrong-axis artefact,
implied fraction 0.0000. Getting an honest identity read was the instrument's own lesson: the candidate
is a subdivision of the shipped mesh, and position-only nearest-neighbour matching snaps texture-SEAM
copies (same position, different UV) and screams "remesh" with UV deltas of O(0.5); matching on
(position, uv) JOINTLY shows every original preserved seam-for-seam, residuals at float round-trip.
Measure what's on disk before you legislate on what the filename says.

**The law that shapes the geometry: relief is horizontal.** The tool's own doctrine - the height axis IS
the placement axis (`scale = h / bh`), so the bake moves zero height, ever: Y span 0.032869 -> 0.032869
to the byte (all 52 instances keep their placement), the sand-line band moves zero horizontally
(0.0000000000), and the height-field relief is expressed entirely as FLANK EXCURSION - p99 0.069 u,
max 0.111 u at hero, 0.013 u at rubble. That is the number that matters for clause 2: against the
0.05-0.30 fusion window, the bulge closes near-gaps without punching bodies, and the probe confirmed
the census in the right direction (base-band slivers 4 -> 2).

**Before/after the right way.** `pilot/reef_relief_swap_probe.js` runs both shipped probes before and
after an in-memory geometry swap on one page, one camera, one daylight phase. Its first run produced a
lie I caught in my own numbers: the "baseline" saw 37 bodies with seam null - `__corals` exists long
before the scan bodies stream in. A pass over a half-loaded reef is an artefact, so the runner now
requires the integration counter to SETTLE TO REPEAT and refuses under the measured full census (150).
Settled: seam 0 / over3px 0 / over8px 0 unchanged, interpenetrations 1 -> 1 (the known A coordinate),
floating 0, offGround 0. The one counter that moved, baseGapMin 0.035 -> 0.021, is not motion: the
probe's base window maps to the SAME file-Y cut at every instance scale (the h/bh law makes world
"lowest third" a constant in file units), and that window is frozen - the candidate simply samples the
identical unmoved surface 5.7x denser (16,404 vs 2,866 cloud points). Vertex-gap metrics across runs of
DIFFERENT DENSITY compare the resolutions, not the geometry. New law for the lane.

**What relief costs, named and routed.** `underFloor` went 1 -> 3: two NEW coral-rock junctions sit
inside the 0.05 sliver at the flank (jun 0.029 at scanCoral[7,-17.9]/scanRock[8.5,-16.6]; jun 0.030 at
scanCoral[18,-23]/scanRock[20.9,-20.4]) - gaps, not intersections. That is the honest price of a rock
that now has a shoulder: boulders that used to breathe slightly apart now nearly touch. Whether that
reads as fused or crowded is the eye's call (`B-reef-relief-ab.png` is queued for it); the coordinate
nudges are A's lane, handed over named, like the four joins before them.

**Promotion without touching main.js.** `pilot/relief_rewrap.py` rewrites the SHIPPED slot's bytes
(rock_09_2k.gltf + .bin from the probed candidate GLB - same filenames, same materials, same external
2K textures, recomputed accessors/bufferViews), because the loader line is A's lane and the asset is
mine. The promoted file was byte-witnessed before any render: all 38,081 verts match the probed
candidate at exactly 0.000000 displacement. Then the reef probes ran against the page as main.js
boots it - 150 bodies, seam 0, interpen 1, underFloor 3 - identical to the in-memory numbers.
The pre-relief pair survives only as `*.prelief.bak` on disk: assets/reef is git-ignored, so that
backup IS the history. Budget: 12,416 -> 74,496 tris (6x) on one shared BufferGeometry (the 52
instance clones share it - one upload, draw calls unchanged), bin 287 KB -> 1.6 MB, web proof only;
the channel zip never sees this file, so no repackage was owed.

**Ops learned.** (1) Baselines must settle to repeat, or they are load artefacts. (2) When matching
meshes across a subdivision, the seam structure decides: joint (position, uv) identity, never position
alone - and the two failed name predicates (material regex, node regex) before the shared-geometry uuid
is the same lesson in page clothing: match the fact the renderer carries, not the label. (3) Across a
density change, a shrinking vertex gap is resolution until proven motion - prove it by freezing the
window the metric reads and measuring the movement there to the byte.

## 2026-11-10 (21:2x-22:0x) - what relief costs: +10,677,760 tris/frame and zero draw calls, measured twice - and the hero shot that first photographed a pebble

**Why this was next.** The relief round shipped the geometry; clause 3's "smooth" is a measured claim, and 6x
triangles on every rock in the ridge had to answer for it. Absolute frame counts would have been weak
evidence - the tank is alive, fish and particles differ per boot, so my two runs reported whole-frame
submissions of 30.0M and 34.9M with the SAME art. The honest instrument is the A/B against the exact bytes
that shipped before, run twice.

**The instruments that survive a background tab.** Two, and the first run taught me why the obvious one does
not: `renderer.info` auto-resets on EVERY `render()` call, and the composer draws several passes plus a blit
per frame - read naively you get the blit (a previous run reported "tris 1, calls 1"; that number was
instrumentation, not the tank). So: one full composed frame's submissions read with `info.autoReset=false`
around a single `composer.render()`, and CPU-side composed-frame wall time from 30 back-to-back synchronous
renders. rAF fps was NOT counted at all: this is the agent's tab, Chromium clamps hidden-tab rAF to ~1 Hz,
and `page.bringToFront()` is relay-blocked - a headless witness is law here, not laziness.

**The A/B, from the bytes.** `pilot/reef_perf_hero_witness.js` measures the promoted reef, loads the
`*.prelief.bak` pair IN MEMORY through a uri-repointed temp gltf (loading the .bak JSON against the promoted
bin would read NEW bytes through OLD accessor windows - the quiet corruption the ignored tree invites),
swaps all 52 instances, re-measures, restores. The deltas from two independent boots: **+10,677,760 tris,
+0 draw calls, CPU-side no higher (9.82 vs 10.60 ms; 10.28 vs 11.66 ms)**. The calls equality is the shared
BufferGeometry law made visible: 52 clones draw ONE geometry, and swapping what it holds cannot change the
call count - relief spends on the vertex pipeline, never on submissions. That is what "6x tris, still smooth"
means in numbers.

**The pebble lesson.** The first hero pick parked the camera 0.07 units from a pebble. The bug was scoring
instances by `geometry.boundingBox x o.scale` - but the placement scale (`h/bh`, ~134x on the 4.4 u hero)
lives on the PARENT group, not the mesh; mesh-level arithmetic silently loses a parent's transform. World
boxes now come from transforming the 8 file-space bbox corners through `matrixWorld`, and the instrument
REFUSES a hero under 1 world unit. A dry-mode arm (dataset flag before the script tag) validates the pick
without grabbing or posting - after A's rock-scale fix re-aims the world, the re-check is free, and the
posted evidence is never overwritten by a test. The close-up itself posted at 1920x1080, camera drift
after restore 0.00000: `shots/B-reef-relief-hero.png` - the distance at which "incredibly low-poly" was
seen is exactly the distance the relief was shot at. Eye's call, in the queue.

**Ops laws.** (1) A placed instance has no world size until its parent chain is counted - match the fact the
renderer carries, in world space, not the label or the local array. (2) Across a promotion, the pre-image
is only as safe as its loader view: repoint the uri, never reinterpret the buffer. (3) Two boots, one
delta: when the scene is alive, only differences against promoted bytes are repeatable evidence.
