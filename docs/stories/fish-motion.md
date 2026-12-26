# Fish motion stories

Goal: fish should propel themselves through water, not translate fixed pictures
or flash through a card flip. All motion must remain cheap BrightScript state
and prebuilt compositor regions; the expensive deformation is filmed offline.

## FISH-MOVE-01 — Full-turn continuity and pivot-stable art

**Priority/status:** M1 / Done — 19-species `turn2` fleet arc shipped via
`TURN-03` (2026-11-19); <=3.8 px entry seam pop measured and held.

### Viewer story

When a fish reverses, I see its head lead, its body narrow through a head-on
view, and its far side come around. Its size, center, illumination, and tailbeat
remain continuous. There is no visible sprite swap.

### Current evidence

- `turn2_bake.py` produces five fixed-pivot cells at the production swim-cell
  size, with an empirically reviewed mirrored second half. The near-bucket
  runtime selects cells from achieved angle and preserves `animPh`.
- v0.25.13 device evidence recorded 57/57 natural tang arcs with exact pose
  sequences. All other species and mid/far buckets retain the legacy path.
- v0.25.14 corrected `startTurn2` to pivot the pre-reversal heading. The old
  captures fail `turn2_pacing_check.py` with 453/453 daytime exit-direction
  faults and trapped pacing chains; corrected source and instrumented production
  package passes have zero exit/pacing violations.
- Known visual review flags remain the tang's mask-like head-on face, the
  puffer's center seam, mirrored-light disagreement near 67.5°, and a one-frame
  swim/turn gait snap (measured 2026-11-19 below: seam within <=3.8 px, HELD —
  re-film economics fail for an unmeasurably-small pop; upgrade path = phase
  cell 0 mid-swing on the next re-bake). Natural puffer arcs and a daytime
  post-fix device arc remain uncovered; do not claim those witnesses from
  pose-sequence tests.

### Remaining implementation shape

1. Keep one shared film-staging contract for swim and turn art: model identity,
   orientation, anatomical pivot, camera, light, tone, scale, and phase.
2. Expand the five-pose prototype only one species at a time after its anatomy
   and source-pose review passes; do not mandate a fleet-wide pose count.
3. Record pose angle, anatomical anchor, source hash, cell size, and frame count
   in the art manifest rather than leaving runtime and bake contracts implicit.
   **DONE 2026-11-21:** every manifest fish row now carries a `turn` contract —
   v1/v2 frame counts and cell measured from the shipped sheet bytes, yaw laws
   regex-PARSED from `turn_bake.py`/`turn2_bake.py` (moved law aborts the build),
   and the v2 anatomical pivot joined from the bake report; `manifest_check.py`
   C7 keeps the record honest against the bytes. Red fixture caught a wrong law
   in C7 itself pre-ship: v1 cells carry the studio12-era height by the
   documented continuity law — only the v2 region-swap law binds height to the
   current swim cell (all 8 re-cut species pass under the corrected law).
4. Remove the remaining swim↔turn gait snap by making entry/exit poses match a
   compatible phase of the actual swim cycle.
5. Obtain natural puffer arc coverage and an opportunistic daytime hardware arc
   witness before calling the v2 prototype fully observed on device.

### Seam measurement (2026-11-19)

Tail-y centroid of the turn cell 0 vs the 24-frame cruise envelope: 17/22
species inside, 5 off-envelope by <=3.8 px — HELD (masked by the same-frame
yaw step; exit reviewed at ship). Re-film would phase cell 0 to mid-swing.

### Regression coverage

- Every catalog species has the declared number of turn cells and no silent
  fallback to the legacy three-pose path.
- Verify pose order and direction from model/capture metadata plus rendered
  landmarks, not filenames or a silhouette heuristic alone.
- Consecutive anatomical-anchor and scale deltas stay within calibrated limits.
- Entry/exit images match the corresponding swim view and preserve gait phase.
- Apply alpha, hole, clipping, fill, L/R mirror, and tone checks to every cell.
- Capture old/new turn sequences at identical camera, light, phase, and size.

### Acceptance

No missing second half, no near-head-on-to-broadside cut, no frame-zero restart,
no bbox-driven sliding, no scale pumping, and no visible change of light or
species. The orchestrator reviews motion at normal Roku display size before
fleet promotion.

## FISH-MOVE-02 — Motion-driven turns and ordinary course changes

**Priority/status:** M1 / **Done (verified on-TV by human eye on `v0.25.51`,
`0ee3961`, 2026-12-25; `APPROVALS` row 123, closing rows 98 & 102):** `V-18`,
`APPROVALS` 98, and `V-77`/`V-79`/`V-80`/`V-81` executed across **18/23
`fishCatalog` species** (`36` swim-brightness-matched `bank_*_{r,l}.png`, max
swim luma gap `0.48`, incl. 2D `bank_spotfin` & `bank_hawaiian_sergeant`), `40°`
bank entry (`V-77`), dusk/night `lightFactor` dimming on `turn2`/`turn`/`bank`
(`V-79`), Store starter 5-bank bundling (`V-81`; `v0.25.50` Store zip
`3,606,296 B` / `286.8 KiB` headroom), `24/24` symmetric `turn2` (`G9` gate),
`bank-art` QUICK gate + `ram_budget_audit.py` bank RAM (`2.02 MiB` / top-7
`15.95 MiB`), plus `v0.25.51` live curvature/flee `bankPose` triggers, `0.45s`
release cooldown (`444b5b6`), and mid/far turn scaling (`52c5a31`) — verified on
TV on `.158`. *(Historical milestones below:)* Full reversals are curved for v2 species
(fleet-wide arc shipped). Clause 4's partial yaw landed 2026-11-19: near fish
drifting >18° off facing now hold a hysteresed turn2 yaw cell (spatial band +
0.2 s dwell; brs-node per-fish law witness PASS, see DECISION-LOG). Live-side
pitch/bank behaviour PASSed the witness law 2026-11-19 (all five gates,
`pilot/fish_pose_probe.py`, DECISION-LOG) — no live fix needed. Remaining:
pitch/bank *partial poses* need filmed art. Per-behavior arc durations
WITNESSED LAWFUL 2026-11-20 (`pilot/fish_arc_dur_controlled.py`: same-fish 90°
re-capture settles 5.25x/7.09x faster dashing than cruising, bounded <=1.35 s;
passive event-mining verdict + instrument lessons in DECISION-LOG).
PILOT FILMED 2026-11-20 (`pilot/pitchbank_film.py` + additive `filmPosture`):
yellow_tang witness-rung cells (pitch ±12°/±22°, bank ±16°/±31° @ yaw 20/30 +
refs) — all posture gates PASS measured, sheet `FISHMOVE02_posture_yellow.png`;
**RE-PRESENTED + RELEASED 2026-11-24 (`VERIFY-11`, `docs/APPROVALS.md` row 8):**
re-filmed on the promoted scan-geometry tangs (`ROW8`). Architecture constraint
(2026-11-24 audit): `roCompositor` sprites blit `roRegion`s 1:1 (each sheet
multiplies decoded RGBA by `2 dirs × (1 + 0.76² + 0.54²) = 3.74×`), and `ROW8`
proved pitch rungs (`±12°/±22°`) are 100% pure 2D in-plane rotations (0.005%
area delta) while `±16°` bank separates by ~2 px at 110 px catalog scale —
price decoded VRAM explicitly and prefer load-time `DrawRotatedObject` into
cached regions for pure 2D pitch, reserving baked cells strictly for 3D
bank/yaw foreshortening. Mass species filming stays gated on the bar pick. That pick is now measured
(`VERIFY-18`, 2026-11-25): ±16 differs by 1.9 px at the 110 px cell. GATE
IMPLEMENTATION COMPLETE 2026-11-26 (no sign-off yet): the re-derived law is now
the implemented floor — `pitchbank_film.py` scores true-area bands + the
separation-channel bank law through `posture_bars.py`'s own functions, roll sign
from the 3D `dorsal_deg_from_up` probe. On current bytes the yellow film GATES
PASS and achilles passes all 11 rungs; the copied-sign and 11% dorsal-erase
forgeries still FAIL. **VERDICT SIGNED 2026-11-26 (`VERIFY-18`, `DECISION-LOG.md` L5763):**
`adopt bars, drop ±16, keep ±31` — fleet ±31° bank art filming/promotion remains
human-gated. **2026-12-09 GPU CANDIDATE FILMING (`pitchbank_film.py --gpu`, RTX 4070 Ti):**
wired `--gpu` (`browser_args.py`) and `--shot-port` into `pitchbank_film.py` and filmed
all **19** 3D fleet species (209 frames at 3200×1800) in **74.34 s** (**3.34–4.55 s/species**,
0 HTTP/shader/clip/anchor errors; candidate negatives in scratch, shipped `images/fish/*`
untouched). V-18 gate score: **6/19 PASS** (`yellow_tang`, `parrotfish`, `spotfin`,
`moorish_idol`, `raccoon_butterfly`, `hawaiian_sergeant`), **8/13** failures solely missing
inline 3D `dorsal_deg_from_up` roll witness (PCA fallback `same_sign`; **14/19** pass with
3D roll), **1/13** hairline `ref_yaw30` area miss (`ornate_butterfly` `0.8846` vs `0.89`),
and **4/13** body/fin geometry limits against yellow-tang-calibrated silhouette bars
(`cleaner_wrasse`, `mandarin_fish`, `queen_angelfish`, `green_chromis`). **ROKU RUNTIME CLAUSE 5 + POSE HYGIENE LANDED 2026-12-02 (`source/fish_behavior.brs`):**
`turn2ArcParams(f, m2, spd0)` now drives `startTurn2` duration and mid-arc speed
dip from behavior state and approach speed while preserving the cruise baseline
(measured under `brs-node` in `tools/sim/fish_motion_laws.py`: `yellow_tang`
cruise `0.80 s`, flee `0.488 s`, dash `0.446 s`, hover/graze `1.066 s`,
`stripebelly_puffer` cruise `1.25 s`, clamped `[0.36, 1.60] s`; `turn2_pacing_check.py --seconds 120`
PASS: 20/20 completed extended arcs across 58 sampled fish and 9,947 sampler
lines, 0 exit/pacing violations). Also fixed three runtime pose-state defects
(all proven red-before-green in `tools/sim/fish_motion_laws.py`, 4/10 → 10/10 PASS):
(1) `updatePitchPose` 8°↔15° rung hysteresis deadband (`13.5°..16.5°`, 0 chatter
across 10-step sweeps), (2) clearing stale `f.pitch` on facing flip / `pyaw`
engage plus `f.frame = fk` cache-hit guard and `pyaw` release on `f.resting`,
and (3) clearing leaked `f.grazeT` when grazing is interrupted via `endTask`.

### Viewer story

A fish turns along a curved path at a plausible speed. Small course corrections
show partial yaw; climbing and diving show pitch; harder turns show a restrained
bank. Relaxed puffers and triggerfish do not snap around like frightened tangs.

### Implementation shape

1. Replace the fixed turn countdown as the source of pose progress. Integrate a
   desired heading, limit angular velocity/acceleration, and select the art cell
   from achieved angular progress. A timer may remain only as a watchdog.
2. Make position follow the displayed heading. Ease translational speed through
   the arc; do not reverse velocity in one update while the art catches up.
3. Preserve `animPh` across the transition. Select the outgoing swim frame from
   phase and pose continuity rather than resetting it.
4. Add a small partial-yaw/pitch/bank repertoire for near fish. Quantize with
   hysteresis so hovering fish do not chatter between cells.
5. Drive turn duration and bank limits from species, size, speed, and behavior
   state. A curious hover, grazing correction, flee response, and full reversal
   should not share one duration.
6. Keep edge behavior unchanged: fish still enter and leave freely and do not
   pace against an invisible wall.

### Seam measurement (2026-11-19)

Tail-y centroid of the turn cell 0 vs the 24-frame cruise envelope: 17/22
species inside, 5 off-envelope by <=3.8 px — HELD (masked by the same-frame
yaw step; exit reviewed at ship). Re-film would phase cell 0 to mid-swing.

### Regression coverage

- Simulated turns have monotone heading progress and bounded angular velocity.
- Nose direction and trajectory agree throughout cruise and escape turns.
- Pose hysteresis prevents high-frequency direction/cell oscillation.
- Turn interruption, predator cancellation, cleaning, grazing, and leaving do
  not strand a fish in a partial-turn state.
- Runtime work remains an index selection plus existing sprite updates.

### Acceptance

No fixed-duration card flip, no instantaneous velocity reversal, no backward
swimming while art catches up, and no pose chatter. Ordinary direction changes
are visible without becoming exaggerated. A reversal-prone simulator scenario
shows stable behavior for repeated turns and interrupted turns.

## FISH-MOVE-03 — Swim-gait correctness and species-specific propulsion

**Priority/status:** M1 / In progress. Fleet gait diagnosis DONE 2026-11-19 (all 23
species whip-COM measured tail-ward on production bytes; mandarin 0.49→0.52 at the
strict mask adjudicated borderline, not reversed — DECISION-LOG). Stroke-effort
live law PASSed 2026-11-19 (all 8 checks on 63k real-time samples,
`pilot/fish_stroke_probe.py`, DECISION-LOG). Deformation-corrected normals
SHIPPED 2026-11-19 (plan gate → measured → implement; analytic slope of the
wave law re-derives the vertex normal; witness toggle `window.__fishNrmFix`,
0 = old law; DECISION-LOG). STEP 1 MODEL-SPACE AUDIT DONE 2026-11-21
(`pilot/fish_articulation_audit.py`): 43 studio-mapped GLBs, ZERO flagged —
s registers along the body axis at corr −1.00 everywhere, no flip-on-correct-
attribute mirror, no unflipped tail-first attribute: the orientation/flip
defect class (the puffer reversed-wave) is measured EMPTY in production bytes.
Caudal-membrane presence tabulated per asset (all live files carry membrane
past the tail; v2 decimated copies carry less — census note, runtime loads
the live files). STEP 1b MOTION AUDIT DONE 2026-11-21 (`fish_articulation_audit.py`
extended): the live law evaluated as closed arithmetic on each asset's shipped
attributes (constants regex-parsed from main.js with a moved-law abort). All 41
finned GLBs TRAIL their peduncle by 0.12-0.26 cycles with coherent caudal
amplitude 1.31-1.90x the peduncle's and tip flutter reading everywhere — zero
IN-PHASE/LEADING/NO-CAUDAL. The trail spread comes from tail morphology alone:
one law already family-differentiates, shrinking the genuine step 3-6 rig work
to bob/yaw masking, independent fin motion, and effort states.
STEP 3 PRICED 2026-11-21 (`pilot/fish_bob_vs_propulsion.py`, shipped _r bytes):
rigid head-vertical vs propulsive tail-lateral p2p — 21/23 species at ratio
<=0.40; flagged: humuhumu 0.87 (default uBob 0.026 — the fleet's only max-bob
weak-whipper, fishcore swim 0.07L; raw-negative attribution puts the vertical
IN THE RENDER, 4.99px vs shipped 4.7px) and stripebelly_puffer 0.73 (bob
already 0.006 — the read is the fleet-uniform 2.1-degree pitch lean over a
tiny lateral whip; its propulsion is fin-driven, a STEP-5 subject, not a bob
fix). Verdict: the bob/yaw clause is funded ONLY as the humuhumu gait decision
(APPROVALS 16 — bob 0.026 is the human-approved film gait, so it is a verdict,
not an edit); no fleet-uniform lever is justified by measurement.
**RE-FILM EXECUTED 2026-11-23: the human gave the 16-row word (explicit
consent to change an approved gait); lane set `bob: 0.012` on the humuhumu
spec row (main.js L417; 0.012 precedent = film_clip_sweep.js) and re-filmed
both sheets 11-22, but the reboot crash killed its report and fleet-gate
triage caught a sheet-dust regression (baked without `--close-sheet-holes`).
Orchestrator re-baked from the registered negatives under the canonical dust
law (DECISION-LOG 2026-11-23): swim + turn filled exactly the probe's 2+4
islands, determinism x2, provenance chained. Gates on final bytes ALL GREEN
(fish_gate humuhumu --photo, v1-parity fleet, zip 140/140, legend re-eye);
sim witness clean; the in-cruise device eye rides the next gated package
under the standing order (row 21).**
STEP 5/6 PRICED 2026-11-21 (`pilot/fish_fin_travel_probe.py`): the
independent-fin-motion clause needed pixels, not opinions — non-rigid fin-vs-trunk
vertical travel in the SHIPPED art is >=1.5 px in exactly 1/23 species (anthias
2.2; puffer, the motive case, 0.7 — its flag is ART fidelity, not rig code). The
law's ripple term is ~(0.010+0.008*uAmp)*uLen ≈ 2 px at cell scale: step-5 rig
work would be a fleet re-bake for sub-pixel motion. Step 6 priced on bytes: one
extra baked stroke state ≈ +6.1 MiB PNG / +31.5 MiB decoded (fleet swim art x2
mirrors) against the 3830R bitmap guards. Both lanes to the human (APPROVALS 17);
measured default is close-5 / defer-6 — the story itself calls the current 24f
cruise base reasonable.
Remaining: swim↔turn phase snap (measured, HELD),
fin/trunk articulation separation and gait families (art/rig work — own plan
gate). DECISION-LOG 2026-11-21. **2026-12-02 runtime cadence hygiene & law test:**
fixed leaked `f.grazeT` after interrupted grazing (previously left a scared
grazer stuck at `0.55×` tail cadence in `updateTailCadence`), and locked
`updateTailCadence` effort ratios (`cruise 1.00×`, `dash 1.65×`, `fear 1.55×`,
`glide 0.82×`, `rest/graze/clean 0.55×`, monotonic floor `>= 0.15`, measured min
`0.34`) under `brs-node` in `tools/sim/fish_motion_laws.py` (`FM03-CADENCE`,
`FM02-GRAZE-ABORT`).
**2026-12-08 cadence selftest gap closed:** `FM03-CADENCE` now asserts the
graze-task and clean-task `0.55×` floors and the slow-hover blend
(`0.55+0.45*slowK` at `cruise*0.20`) that the 2026-12-02 docstring claimed but
only measured for rest; adds `FM03-CLEAN-ABORT` (cleanT leak sibling of
graze); QUICK suite stage `fm03-cadence` (`tools/sim/fm03_cadence_check.py`)
pins the same literals in `updateTailCadence` so a silent rewrite reddens
without waiting on FULL. Step 6 still deferred (APPROVALS 17);
**defer reaffirmed 2026-12-09** (APPROVALS words walk lock `1a` / row 92) —
re-present only if a device witness shows a visible read failure.

### Viewer story

The body wave travels from head to tail, the caudal fin trails the peduncle, and
the tail does not appear to reverse or flap arbitrarily. Fish speed and stroke
effort agree. Different families move differently.

### Current evidence and hypotheses

- The base `ph - 0.80*s` law is intended to propagate head→tail. Do not reverse
  its sign globally to fix one asset.
- Authored `s`, geometry nose, texture eye location, and runtime flip flags can
  disagree. Puffer history proves this is a per-asset correctness issue.
- Roku changes frame frequency with speed but currently reuses one baked stroke
  amplitude; WebGL changes amplitude dynamically.
- Body wave, caudal lag, bob, yaw breathing, pitch, and membrane ripple can
  compound into an unclear flap.
- The mesh is displaced without anatomical caudal articulation. Since 2026-11-19
  WebGL corrects the vertex normal analytically from the deformation (witness
  toggle `window.__fishNrmFix`); fins keep the body-wave slope only (the
  membrane-ripple slope is a documented omission).
- v2 preserves `animPh`, but swim↔turn cell zero can still show a one-frame
  gait snap because the baked poses do not share an exact tail phase.

### Implementation shape

1. Instrument head, peduncle, caudal base, and tail-tip motion in model and
   screen space. Audit every species, both directions, all frames, and turn
   entry/exit. Establish whether the defect is orientation, phase, projection,
   geometry, or a genuine waveform error.
2. Correct canonical `s`/orientation rather than adding global sign patches.
3. Reduce non-anatomical bob/yaw where it masks propulsion. Separate caudal-fin
   rotation from trunk undulation and preserve approximate body length/volume.
4. Correct normals from the deformation or move to a small spine/skinning rig.
5. Define gait families: tang/butterfly, wrasse/parrotfish, anthias,
   triggerfish/puffer, and cleaner. Add independent pectoral/dorsal/anal motion
   where the anatomy requires it.
6. Film slow/cruise/burst variants where visible at Roku size. Select and blend
   state by effort with hysteresis; do not simply play one cycle faster for
   every speed.
7. Retune only after A/B review. More frames are not the default fix; the runtime-frame
   cruise art (24f when written; the measured F12 diet halved it to 12 cells at an unchanged
   cell size on 2026-11-30, VERIFY-38) plus 60 fps presentation is already a reasonable cruise
   base. The count is `fishFrames()`, never a literal — see `tools/webgl/pilot/frames_law.py`.

### Seam measurement (2026-11-19)

Tail-y centroid of the turn cell 0 vs the 24-frame cruise envelope: 17/22
species inside, 5 off-envelope by <=3.8 px — HELD (masked by the same-frame
yaw step; exit reviewed at ship). Re-film would phase cell 0 to mid-swing.

### Regression coverage

- Posterior wave propagation and caudal lag hold in model space for all fish.
- `_r` and `_l` preserve frame order and direction; eye/nose faces travel.
- Loop wrap and state transitions stay within the cycle's own pose-speed range.
- Head heave remains bounded; tail motion exceeds head motion by a calibrated
  species-family range rather than one universal threshold.
- Effort changes do not cause an abrupt amplitude or phase jump.
- Deformed-normal A/B shows lighting following the surface.

### Acceptance

No tail-first travel, reversed wave, caudal/peduncle inversion, loop jump, or
frame-zero transition pop. Stroke amplitude/frequency agree with effort, and
species movement remains distinguishable at normal display size.

## FISH-MOVE-04 — Continuous pseudo-depth and foreground passes

**Priority/status:** M3 / Deferred (by human word 2026-12-24, APPROVALS row 114): shipped 3-tier depth buckets, weaveTo reef weaving, and ROKU-06 depth tints accepted as the pseudo-depth model; continuous (x,y,z) projection, native foreground hero tier, and camera drift deferred

### Implementation shape

- Give each fish continuous virtual `(x,y,z)` state and project to screen.
- Quantize projection into enough depth tiers to avoid visible steps; migrate
  art sets with hysteresis and preserve the current animation phase.
- Derive scale, speed, fog, schooling distances, collision, shadow, and
  compositor z-order from the same virtual depth.
- Add an occasional large-enough foreground tier in front of foreground reef
  layers. Do not upscale low-resolution near art into a blurry hero fish.
- Add gentle camera drift only with overscanned scenery and synchronized fish
  projection; no exposed layer edges.

### Acceptance

Fish approach/recede smoothly, pass through intended reef depth bands, and make
occasional foreground passes without z-popping, resolution pumping, memory
warnings, or a drop below the measured frame-rate target.
## FISH-MOVE-05 — Left-facing tail beat reads backwards (whole-strip flip reverses frame order)

**Priority/status:** **M0/M1 / FIXED & SHIPPED 2026-11-28 (all 18 3D `_l.png` swim sheets rebuilt per-cell losslessly; `pilot_bake.py`, `promote.py`, `zip_verify_art.py`, `sheet_gait_probe.py`, `bake_evidence.py` locked to per-cell mirror; deployed to Roku).**
Earlier 2026-11-21/23 "Done" closure VOIDED: human re-reported on Roku TV 2026-11-28 ("doesn't look like it's flapping the right way when swimming left, like it's backwards"), and direct byte audit of all 24 `images/fish/<species>_{r,l}.png` pairs uncovered the exact bug + the two gate blind spots that hid it:

### Root cause (measured 2026-11-28)

1. **Runtime contract (`source/main.brs` L111–113, L151, L180, L2408):**
   - `main.brs` requires `<file>_l.png` to store all 24 frames in **forward phase order `0, 1, …, 23` left-to-right**, with each cell mirrored in place (`mirrorSheet()` L151 implements per-cell mirroring).
   - During gameplay, `f.animPh` always advances forward (`0 → 23`) in both headings, indexing `frameRegions(bm, 24, ...)` left-to-right.
2. **Baker bug (`tools/webgl/pilot_bake.py` L333–336):**
   - `write_r_l()` wrote `flipped = img12.transpose(Image.FLIP_LEFT_RIGHT)` on the **entire 24-cell horizontal strip** (`2640×78` px) instead of mirroring each cell in place!
   - Flipping an entire horizontal strip mirrors each fish to face left **and reverses the frame sequence to `23, 22, …, 0`**.
   - Playing frames `23 → 0` turns the canonical head-to-tail traveling wave `sin(2π(t − 0.80·s))` into `sin(−2π(t + 0.80·s))` — **a wave propagating tail→head (swimming backwards)**!
3. **Exact fleet split (verified across all shipped sheets):**
   - **18 WebGL 3D-baked swim sheets (`whole_strip_mirror=True`, `per_cell_mirror=False` — REVERSED going left):** `achilles_tang`, `anthias`, `cleaner_wrasse`, `convict_tang`, `garibaldi_damselfish`, `green_chromis`, `hawaiian_sergeant`, `humuhumu`, `mandarin_fish`, `moorish_idol`, `ornate_butterfly`, `pacific_blue_tang`, `parrotfish`, `queen_angelfish`, `raccoon_butterfly`, `saddle_wrasse`, `stripebelly_puffer`, `yellow_tang`.
   - **6 direct-2D photo swim sheets (`per_cell_mirror=True` — CORRECT in both directions):** `clown_wrasse`, `flame_angel`, `milletseed_butterfly`, `pink_maomao`, `pyramid_butterfly`, `spotfin` (built by `tools/fish-photo/swim.py`, which flips per-cell).
   - **Not affected:** all 22 `turn2_*_l.png` sheets (`turn2_bake.py` flips per-cell) and `images/creatures/garden_eel_l.png` (per-cell at 4 frames). *(Note: this exact whole-strip bug occurred once before in the 6-frame era and was repaired by `tools/fish-3d/fix_sheet_order.py`, then reintroduced in `pilot_bake.py`.)*
4. **Why the gates missed it (instrument blind spots to fix in the same round):**
   - `tools/webgl/pilot/promote.py` L38–40 (`mirror_conventions`) explicitly accepted `whole-flip: _l == FLIP_LEFT_RIGHT(entire strip)` as a valid "law" alongside `per-cell`!
   - `tools/webgl/pilot/sheet_gait_probe.py` L25, L98–102, L166–174 derived `nose_left = area[0] > area[2]` AND STILL expected `_l` to have the **opposite** phase-lag sign from `_r` — whereas when `nose_left` is already accounted for, a forward-swimming left-facing fish must have **positive** nose→tail lag (`lag > 0`, same `+` sign as `_r`, as confirmed on all 6 `per_cell` 2D species in `sheet_wave_direction.py`: `+2 / +2` vs `-2 / +2` on 3D species)!
   - `tools/fish-3d/rebuild/achilles_t04/bake_evidence.py` L145 checked `np.array_equal(la, np.fliplr(ra))` (whole-strip flip).

### Implementation plan (lossless, zero 3D re-filming required)

1. **Fix the baker (`tools/webgl/pilot_bake.py` L333–341):** Mirror each cell in place (`strip([fr.transpose(Image.FLIP_LEFT_RIGHT) for fr in frames])`) before assembling the `_l` strip for both `tag12` and `tag6`. Never call `FLIP_LEFT_RIGHT` on a multi-cell strip.
2. **Losslessly rebuild all 18 affected `images/fish/<species>_l.png` sheets** directly from their promoted `<species>_r.png` bytes by mirroring each of the 24 cells (`fw = width // 24`) in place, preserving frame indices `0..23` and exact RGBA pixel values (zero generation loss, zero RAM/zip delta; do NOT reverse `fi` in `main.brs`, which would break the 6 already-correct 2D species).
3. **Fix the gates so whole-strip reversal is a hard FAIL forever:**
   - `tools/webgl/pilot/promote.py`: require `per-cell` mirror (`l[:, i*fw:(i+1)*fw] == r[:, i*fw:(i+1)*fw][:, ::-1]`) for every multi-frame sheet; convict `whole-flip` (`l == r[:, ::-1]`) loudly as reversed frame order, with a negative control in selftest.
   - `tools/webgl/pilot/sheet_gait_probe.py` & `tools/webgl/pilot/sheet_wave_direction.py`: require `_l` and `_r` to have the **same** forward nose→tail propagation sign (and add a direct per-cell mirror parity check in `zip_verify_art.py` / `manifest_check.py`).
   - Update `tools/fish-3d/rebuild/achilles_t04/bake_evidence.py` L145 to check per-cell mirror.
4. **Re-emit & verify:** Run `python tools/webgl/pilot/manifest_emit.py` (updating `_l.png` SHA-256s in `tools/fish-3d/fish_manifest.json`), generate L-swimming motion GIFs / A-B witness strips, run full `tools/check_all.py --deploy` on `server` (`21/21 PASS`), and verify on Roku TV (`VERIFY` item).

### Historical note (2026-11-18..23 rounds — superseded by 2026-11-28 byte proof)

*(Kept for provenance of why the earlier static/xcorr rounds missed the frame-order reversal:)*
TRANSPLANTED TO `main` 2026-11-21 from the orphaned slot-C lineage
(`origin/live/c-qwen2`, rounds 1–3, 2026-11-18) and RE-VERIFIED on current
production bytes the same day: `sheet_wave_direction.py` on all 23 shipped swim
sheets — zero species negative lag in both directions, 5 read clearly head→tail
(clown/flame/milletseed/pyramid/spotfin), the rest inside the calibrated ±2 noise
band; `fish_wave_modelspace.py` over all 20 studio species — every one reads
+5 frames ped→caudal (|corr| 1.00; spotfin & flipped `butterfly` +4 @0.99) and
+10 to the tail-tip band, all `head->tail OK`; `fish_wave_filmstrip.py` re-shot
R+L 24-phase strips (raccoon, yellow) under a new framing law (fit the mesh's
own nose-up extent — fixed distance cropped the butterflyfish family; measured
law in the probe). The ported probes omit the uAmp/uBob scalars — common-mode,
cannot flip a propagation sign. DEVICE ROUND 2026-11-21 (current bytes): the
`--sim` build day-pins itself in `package.py`, so captures ran against a
clean-tree zip. Fleet roll: 6,900 frames total (900 + a 6,000-frame directed
session, ~4 min of device real time), zero suspicious console lines; the new
`device_cruise_xcorr.py` links per-fish tracks and keeps only TRUE-CRUISE
windows (the station-visit confound that voided the slot-C device xcorr).
Of 133 tracks ≥24 f, five qualified: LEFT +1 @0.32 (`head->tail OK`) and
LEFT +0 @0.74, RIGHT +0 @0.18 and +0 @0.42, plus the first roll's LEFT +0
@0.71 — all inside or on the head→tail side of the calibrated ±2 noise band;
**zero windows carry a reversal signature** (per the instrument law only
both-direction-negative lag or |lag|≥5 convicts). The device channel now
covers both facings across the random fleet and convicts nothing, agreeing
with the static channels; per the correction-loop cap the full-res re-seed
was not re-tuned a third time. What still separates this lane from full
acceptance: turn/dash/rest states (unpiloted — rides the next human-worded
deploy witness). Evidence: `shots/C-wave2-raccoon-filmstrip-24f.png`,
`shots/C-wave2-yellow-filmstrip-24f.png`, `shots/C-dev-cruise-L-filmstrip.png`,
`shots/C-dev-cruise-R-filmstrip.png` (review hub "wave-direction").
Filed 2026-11-17 from the human eye: "all the v1 fish look like they should be
moving backwards based on the way the tail moves when they are moving pointing
left."

### Device witness outcome (2026-11-22 re-read)

The final "turn/dash/rest ride the next deploy witness" clause must not be
silently closed: v0.25.30 was deployed and its instance witnessed to completion
on 2026-11-21 (`DECISION-LOG.md`, "v0.25.30 DEPLOY WITNESS COMPLETE"). That
witness measures the OOM/budget fix (59.9 fps, `artDrops=70`, art ~54 MiB, zero
`FAILED`/`no bitmap memory` lines, parrotfish + queen art built) — it does not
record a turn-entry / dash / rest wave-direction capture. Those three states
remain the one unpiloted class; do not claim them as witnessed. The cruise
channels (sheet 23/23, model-space 20/20, filmstrips, 6,900 device frames)
stay closed.

### Viewer story

When a v1 (fishcore) fish cruises left, its caudal fin trails the peduncle and
the body wave visibly travels head→tail, exactly as it does when the same fish
cruises right. Nothing about the tail suggests the fish is being towed
tail-first.

### Current evidence

- **2026-11-18 device-channel round (brs-engine sim, promoted zip).** New probe
  `tools/webgl/pilot/device_motion_capture.py` drives the local brs-engine sim
  (`tools/package.py --sim` zip on `tools/sim/web/server.py 8666`, HTTPS) and
  grabs compositor screenshots at ~24 fps — `toDataURL` is black because the
  engine's WebGL canvas invalidates its drawing buffer after present. Device
  clock pinned to day via the channel's own `dayCycleDebug()` hook (1 a.m. real
  time renders night; override reverted before commit). 900-frame capture, zero
  engine errors, fleet art sets built (console-verified). Evidence
  `shots/C-dev-raccoon-R-filmstrip.png` (raccoon butterflyfish cruising RIGHT,
  head-right, 51 native frames + GIF) and `shots/C-dev-leftL-filmstrip.png`
  (same species sheet cruising LEFT on `_l`, head-left, tail fin trailing, head
  leading the travel across the full approach). Both read as forward motion by
  eye. A peduncle->tail xcorr on the device crops was **tried and voided**:
  the tracked left-mover was decelerating into a station visit (FFT shows no
  dominant gait period in-window, and the cleaner wrasse shares the band) —
  inconclusive, not a fault; cruise-speed windows are needed for the per-species
  matrix. Device coverage so far: 1 species x 2 directions; the acceptance
  needs the rest of the fleet at true cruise and the turn/dash/rest states.
- **2026-11-18 model-space + screen-space round — all three independent
  channels are GREEN on the current shipped bytes; the defect does not
  reproduce.** (a) *Model space*
  `tools/webgl/pilot/fish_wave_modelspace.py` ports the shader body-wave maths
  (main.js L748-761) to CPU and runs it on the **real** GLB vertices + the
  **real** resolved uniforms (`fish.flip`, `uLen`), sampling 24 phases and
  cross-correlating peduncle→caudal and peduncle→tail-tip tissue bands. Every
  species reads **+5 frames** peduncle→caudal and **+10** peduncle→tip,
  |corr| ~1.0, verdict head→tail — including the two flagged assets: `butterfly`
  (`flip:true`) and `spotfin`. A first run wrongly flagged `butterfly` at
  corr 0.00 because the band windows were taken in RAW `aFish.y` instead of
  flip-corrected s; fixed and re-run green, so the "flipped species read
  backwards" hypothesis is **measured false**. (b) *Screen space*
  `tools/webgl/pilot/fish_wave_filmstrip.py` renders one fish through a full
  24-phase cycle at the film-rig yaw in the live studio, both facings, close-up
  with scene isolation; the montage `shots/C-wave2-yellow-filmstrip-24f.png`
  reads as a continuous head→tail undulation with the caudal trailing, in BOTH
  facings. (c) *Sheet bytes* (previous row): `_l == mirror(_r)` byte-exact, no
  species negative in both directions. **Conclusion: on every measurable channel
  of the CURRENT art/spec, the wave is correct. The remaining live channel is
  the 60 fps device motion strip at cruise (this turn's static phase-sampling
  can show a wrong frame-order but not a perceptual smear), and per-species
  states the static probe holds fixed: turn entry, dash, and rest.** Do NOT
  re-open the global wave sign — the model-space probe proves it correct.
- **2026-11-18 sheet-channel round (measured, probe shipped).**
  `tools/webgl/pilot/sheet_wave_direction.py` cross-correlates peduncle-band and
  tail-band vertical silhouette centroid across the 24-frame cycle. Synthetic
  controls calibrate it: canonical-law art reads **+4** frames (tail lags), the
  reversed twin **−4**, and a mirrored canonical sheet (frame order preserved,
  as `main.brs` does) still reads **+4** when orientation is handled — so the
  probe cannot confuse sheet orientation with wave direction. On the 19 shipped
  swim sheets: **zero species show negative lag in both directions** (the only
  trustworthy reversal signature), 7 read positive head→tail, the rest sit in a
  ±2-frame band measured to be a band-window artifact of the hard-curl filmed
  pose. `_l == mirror(_r)` byte-EXACT on every species spot-checked — the
  runtime flip contract is innocent. **So the reported defect is NOT provable
  from sheet bytes alone**; the fault class remains open and the trustworthy
  channel is the model-space landmark probe in Implementation step 1 (track
  head/peduncle/tail landmarks through the live film rig at every phase, which
  samples tissue instead of image columns).
- Measured precedent: the fleet legend history already caught a mirrored wave
  *inside a PNG* once (AGENTS.md, fish-gate §"a sheet can be perfectly formed
  and still be the wrong fish"), so per-asset wave direction is a known fault
  class — but the baked-gait gate was calibrated on the v2 studio sheets; the
  v1 fishcore fleet predates it and may never have had its wave direction
  verified in either direction.
- Contract facts to check against, not hypotheses: `_l.png` frames are the
  `_r` frames mirrored in place with **the same phase order**
  (`main.brs` L74–77), and the canonical wave law is `sin(2π·(ph − 0.80·s))`
  with `s` increasing head→tail (`main.js` L760). A per-frame mirror with
  preserved phase order is physically correct **only if each source frame's
  wave already obeys the canonical law**. If the v1 bake ran with `s`
  tail→head (or baked the wave into art authored nose-left), the mirrored
  `_l` sequence then shows a tail-driven fish — which is exactly the
  "only when pointing left" asymmetry reported.
- WebGL's `flip` species (yaw +π) share the same `s` axis, so the studio
  exhibits or refutes the same fault per species; the Roku and the studio must
  agree (the shader is the spec).

### Implementation shape

1. Diagnose before editing: extract the peduncle and tail-tip lateral position
   across the full frame cycle of every v1 sheet, both `_r` and `_l`, by
   landmark tracking (silhouette column centroid per band, per frame). Report
   per species per direction the measured propagation direction head→tail vs
   tail→head. This is a frames-only offline probe; no runtime change.
2. If the diagnosis shows reversed propagation, the fix is at the bake:
   regenerate the affected v1 sheets with the canonical `s` axis and sign
   (never a global runtime sign patch — the law already passed review), and
   re-derive `_l` via the standard mirror-in-place path so the byte law of
   `main.brs` keeps holding.
3. If some species are correct and some reversed, treat it as per-asset
   orientation (the FISH-MOVE-03 puffer precedent) and fix only the offenders.

### Dependencies

None blocking: sheets, bake scripts, and a static probe are enough to start.
Re-bakes must not land on top of an unreconciled `images/fish/` (v0.25.28+
holdouts: spotfin, creatures).

### Regression coverage

- Extend the fish-gate baked-gait stage (or a new probe beside it) to v1
  fishcore sheets: wave direction measured from frames, both L and R, every
  species, before any promotion. `sheet_wave_direction.py` is the first cut
  (calibrated; flags only both-direction-negative lag); it is a screen, not a
  proof — the model-space landmark probe is the gate the acceptance needs.
- Motion strip/GIF per affected species at cruise, left AND right, frozen-phase
  A/B against the old sheets (a single still is necessary, not sufficient).
- Fleet legend contact-sheet re-check after any re-bake (orientation law and
  tone gates as usual).

### Acceptance

Every shipped v1 sheet, viewed left or right, shows head→tail wave propagation
and a caudal fin that trails the peduncle, measured frame-by-frame; the studio
and the device motion strips agree; the gate that missed this now fails on the
old bytes.

## TURN-03 — Fleet turn2 arc (closed 2026-11-19; stub)

The stories index linked here for years without a section, so this is a short
record rather than an open story. Goal: graded five-pose, pivot-stable turns for
the fleet with no card flips or seams. Evidence: `DECISION-LOG.md` 2026-11-19
("TURN-03 fleet turn2 SHIPPED" — 19 species, gate 140/0, runtime witness;
fleet legend reviewed and arc closed; seam fixed fleet-wide). Outcome: shipped;
remaining turn continuity work is tracked in FISH-MOVE-01/02. No work queued.


## FISH-MOVE-06 — Curved vertebral kinematics for baked turn poses

**Priority/status:** M1 / **FLEET PROMOTED 2026-11-27 (`VERIFY-19` signed "bake C-bend"):**
18 3D-filmed species baked with `balance.bend` (`0.6`; `cleaner_wrasse` `0.35` for tone balance) and promoted into `images/fish/turn2_*_{r,l}.png` + `tools/fish-3d/fish_manifest.json`; 4 direct-2D species (`spotfin`, `pyramid_butterfly`, `flame_angel`, `clown_wrasse`) unchanged. `turn2_check` 22/22 PASS, `manifest_check` OK, `dist/aquarium.zip` build-39 unchanged pending next package. Opt-in `balance.bend` on `filmTurn2` remains explicit via `--bend` in `fleet_turn2_film_run.py`.

### Goal

Turn poses read as a living fish flexing its spine through an arc, rather than
a rigid cardboard mesh rotating around its centroid.

### Current evidence

Shipped 5-pose `turn2` sheets (`[0°, 22.5°, 45°, 67.5°, 90°]`) are filmed in
the **WebGL studio** via [`tools/webgl/pilot/turn2_page_runner.js`](../../tools/webgl/pilot/turn2_page_runner.js)
and [`tools/webgl/main.js`](../../tools/webgl/main.js) (`turn2_bake.py` only
packs negatives; [`tools/fish-3d/render_fish.py`](../../tools/fish-3d/render_fish.py)
only exports rest-pose GLBs today — its `--turn` `Matrix.Rotation` is a legacy
Blender path, and [`tools/fish-photo/swim.py`](../../tools/fish-photo/swim.py)
synthesizes cosine-foreshortened turns separately for direct-2D species). At
steep yaw angles (`67.5°–90°`), rigid mesh yaw exposes a stiff profile without
head lead, vertebral C-bend, or trailing caudal flexion.

**Bake candidate (2026-11-26).** The C-bend is now baked, not just filmed: the
yellow tang turn2 sheet (`tools/webgl/shots/FISHMOVE06/CBEND19/`) is gate-green
on final bytes — `turn2_check` 10/10 PASS (cell 110x78, tone ratio 0.959 vs the
swim cell, byte-exact L/R mirror, pose0 reads as a swim frame, leak controls
hold), `fish_gate` ALL GREEN, and `turn2_pacing_check` PASS (33 completed arcs,
every one continued travel, no pacing chains). The pacing run also caught
`hAbove` unset on the night path of the uncommitted shadow-skew candidate in
`source/main.brs` — hoisted above the day/night branch, no other changes.
`check_all` quick 15/15, dist build-39 sha unchanged.

**Fleet promotion (2026-11-27, `VERIFY-19` signed).** Wired `--bend` / `--prefix` into `tools/webgl/pilot/fleet_turn2_film_run.py` (`5b69243`), filmed and baked all 18 3D species (`bend=0.6`, `cleaner_wrasse=0.35` so its black tail stripe keeps tone ratio `0.862 >= 0.85`), and promoted the 36 sheets into `images/fish/` + `tools/fish-3d/fish_manifest.json`. `turn2_check.py` 22/22 PASS; `manifest_check.py` OK; `dist/aquarium.zip` build-39 (`ad2395ef`) unchanged pending next package/deploy. Evidence: `tools/webgl/shots/FISHMOVE06/FISHMOVE06-cbend-fleet-ab.png`.

### Implementation shape

- Implement analytic C-bend spine deformation in the canonical **WebGL vertex
  shader / `turn2` filming rig** (`tools/webgl/main.js` + `turn2_page_runner.js`:
  head leading into the turn, smooth curvature along normalized body `s`,
  trailing caudal flexion), retiring or syncing `render_fish.py --turn` so the
  shader remains the single deformation spec (`AGENTS.md`).
- Evaluate whether direct-2D turn synthesis (`tools/fish-photo/swim.py`) needs
  a matching axial warp or explicit exemption.
- Keep the anatomical pivot and cell-height contract compatible with
  `manifest_check.py` (C7) and `turn2_check.py`.
- Compare old vs. new 5-pose turn strips at actual Roku display size before
  promoting any species.

### Dependencies

- [FISH-ART-05](fish-anatomy-and-art.md#fish-art-05--anatomical-lofts-separate-fins-and-multi-view-pbr-skins)
  snout-closure clause: CLOSED 2026-11-25 on yellow t01c1 (canyon 0.000,
  rendered hole <= 0.01%). The prototype filmed against that body. Fleet bake
  is `VERIFY-19`, not an automatic promotion.

### Regression coverage

- `turn2_check.py`, `turn2_pacing_check.py`, and `v1_parity_check.py` remain
  green with no entry/exit gait snap or pivot drift.

### Acceptance

Turn-through frames at `28°–85°` show continuous axial curvature and natural
head/tail lead at Roku display scale, with no rigid-card silhouette.


## FISH-MOVE-07 — Eliminate jagged/pixelly diagonal poses (`SetScaleMode(1)` bilinear pitch + `pyawPose` climb decoupling)

**Priority/status:** **P0 (M1) / DONE — SHIPPED IN v0.25.43 2026-11-28 (`fff7dc6`), human-signed `VERIFY-29 WITNESSED OK` 2026-11-29 (`DECISION-LOG.md` L6625); automated `brs-node` regression laws & pitch/pyaw edge-case fixes added 2026-12-02 (`tools/sim/fish_motion_laws.py`: `FM07-SRC`, `FM07-PYAW-DECPL`, `FM02-PITCH-HYST`, `FM02-TURN-PITCH`, `FM02-GRAZE-ABORT`); 2026-12-03 TV-witnessed pitch-sign inversion fixed (`source/fish_behavior.brs` L983 `pitchDeg = -p.dir * f.face * p.rung`, locked by `FM07-PITCH-SIGN` — 11/11 PASS).**

### Viewer story

When a fish climbs, dives, grazes (`15°` nose-down), or solicits cleaning (`8°`
nose-up), its outline, eye ring, and body stripes stay just as smooth and
anti-aliased as its horizontal cruise frames—never breaking into stair-stepped
jaggies or snapping onto a flat horizontal yaw card during a steep vertical climb.

### Root cause (measured 2026-11-28)

1. **Primary culprit — Nearest-neighbor `DrawRotatedObject` (`ScaleMode = 0`) in `updatePitchPose` (`source/fish_behavior.brs` L831–853):**
   - `updatePitchPose` creates a private `tmpReg = CreateObject("roRegion", ...)` and calls `dstBm.DrawRotatedObject(int(pw / 2), int(ph / 2), pitchDeg, tmpReg)` at `±8°` and `±15°`.
   - In Roku BrightScript (`ifRegion`), newly created `roRegion` instances default to **`ScaleMode = 0` (fast nearest-neighbor point sampling)** unless `SetScaleMode(1)` (bilinear interpolation) is explicitly set!
   - Rotating ~80–120 px sprites by shallow angles (`8°` and `15°`, where `tan(8°) ≈ 1/7`) under nearest-neighbor point sampling produces severe ~7-pixel stair-stepping ("jaggies") along dorsal/ventral silhouettes, eye rings, and stripes across all 24 species.
   - The same `ScaleMode = 0` default also applies to `scaledSheet()` in `source/main.brs` L174 when downscaling `mid` (`0.76×`) and `far` (`0.54×`) depth-bucket sheets at load time.
2. **Secondary culprit — `pyawPose` hijacking steep vertical climbs (`> 18°`) onto horizontal yaw cells (`source/fish_behavior.brs` L956–993):**
   - `pyawPose` computes `deg = Atn(Abs(f.vy) / (f.vx * f.face))`—treating pure **vertical climb/dive** (`f.vy`) as if it were horizontal camera yaw!
   - Above `18°`, `pyawPose` preempts `updatePitchPose` (`main.brs` L2378 `else if f.pyaw <> invalid`) and swaps a climbing/diving near-bucket fish onto a **level horizontal `turn2` yaw pose** (freezing tail animation and, for the 4 direct-2D photo species `spotfin`, `flame_angel`, `pyramid_butterfly`, `clown_wrasse`, displaying cosine-squished 2D turn cells).

### Implementation shape

1. **Enable GPU bilinear filtering on rotated pitch regions (`source/fish_behavior.brs` `updatePitchPose`):**
   - Call **`tmpReg.SetScaleMode(1)`** before `dstBm.DrawRotatedObject(...)` (and verify premultiplied/straight alpha edge cleanliness against transparent `&H00000000` scratch `dstBm` in `brs-sim` and on real Roku 3830R hardware so bilinear filtering introduces zero dark fringe).
   - Also evaluate `reg.SetScaleMode(1)` inside `scaledSheet()` (`source/main.brs` L174) for smoother `mid`/`far` bucket downscaling.
2. **Decouple vertical climbs/dives from horizontal partial-yaw (`pyawPose` in `source/fish_behavior.brs`):**
   - Let `updatePitchPose` (`±8°` / `±15°` smooth bilinear rotation, with continuous tail-beat animation) own pure vertical climbs and dives (`f.vy`), reserving `pyawPose` (`turn2` cell 1/2) strictly for genuine heading/turn transitions (or retire `pyawPose`'s `Abs(f.vy)` trigger so climbing fish tilt nose-up/down instead of yawing sideways toward the glass).
3. **Verify in `brs-sim` (`https://<CANONICAL_HOST>:8665/`) and on Roku (`<ROKU_DEV_IP>`):**
   - Confirm `brs-node` (`check_all.py --deploy`) supports `ifRegion.SetScaleMode(1)` cleanly (or guard if needed, though standard Roku `ifRegion` implements `SetScaleMode`), capture side-by-side `ScaleMode 0` vs `ScaleMode 1` at `8°` and `15°`, and witness on Roku TV.

### Dependencies

None — zero new PNG bytes, zero extra VRAM, pure BrightScript `ifRegion` filtering + pose-routing cleanup.

### Pitch-sign inversion fix (2026-12-03, TV-witnessed)

- **Reported symptom on Roku TV:** fish angled upward while swimming downward and angled downward while swimming upward ("fish angling up and swimming downward and vice versa").
- **Root cause (`source/fish_behavior.brs`, `updatePitchPose` L980 before fix, originally introduced in `c1ad88f`):** `updatePitchPose` computed `pitchDeg = p.dir * f.face * p.rung` under the assumption that positive `theta` in `ifDraw2D.DrawRotatedObject` rotates clockwise. In Roku OS `ifDraw2D` (and `brs-node`'s matching `drawRotatedObject`, which rotates canvas by `-theta * pi / 180`), **positive `theta` rotates counter-clockwise**: `+theta` tilts a right-facing nose UP (`y_nose < y_tail`) and tilts a left-facing nose DOWN (`y_nose > y_tail`). Because `p.dir = -1` encodes nose-up (climb `smoothVy < 0` or cleaner soliciting) and `p.dir = +1` encodes nose-down (dive `smoothVy >= 0` or reef grazing), all 12 pitch poses (4 climb/dive × 2 rungs + 2 graze + 2 clean) were inverted. Audit of all `source/*.brs` confirmed `updatePitchPose` is the sole `DrawRotatedObject` call in the codebase; cleaner, visitor, `pyawPose`, and `turn2` carry no rotation sign bug.
- **Fix (`source/fish_behavior.brs` L983):** changed `pitchDeg = p.dir * f.face * p.rung` to `pitchDeg = -p.dir * f.face * p.rung` with explicit CCW-positive sign documentation.
- **Measured red-before-green proof (`tools/sim/fish_motion_laws.py` `FM07-PITCH-SIGN` under `brs-node`, asymmetric 110×78 nose/tail markers read via `roBitmap.GetByteArray`, `dy = noseY - tailY`):**
  - Before fix: **12/12 FAIL** (`R_UP_15`: emitted `theta = -15°`, `dy = +21.8289 px` nose below tail; `R_DOWN_15`: `dy = -21.8289 px`; `L_UP_15`: `dy = +21.8289 px`; `L_DOWN_15`: `dy = -21.8289 px`; `R/L_UP_8`: `dy = +11.6173 px`; `R/L_DOWN_8`: `dy = -11.6173 px`; `R/L_GRAZE`: `dy = -21.8289 px` nose pointing up away from reef; `R/L_CLEAN`: `dy = +11.6173 px`).
  - After fix: **12/12 PASS** (`R_UP_15`: `theta = +15°`, `noseY = 35.5723 < tailY = 57.4012`, `dy = -21.8289 px`; `R_DOWN_15`: `theta = -15°`, `noseY = 57.4277 > tailY = 35.5988`, `dy = +21.8289 px`; `L_UP_15`: `theta = -15°`, `noseY = 35.5988 < tailY = 57.4277`, `dy = -21.8289 px`; `L_DOWN_15`: `theta = +15°`, `noseY = 57.4012 > tailY = 35.5723`, `dy = +21.8289 px`; `R/L_UP_8` and `R/L_CLEAN`: `dy = -11.6173 px`; `R/L_DOWN_8`: `dy = +11.6173 px`; `R/L_GRAZE`: `dy = +21.8289 px` nose angled down toward reef).

### Acceptance

- `±8°` and `±15°` climb, dive, graze, and cleaner-soliciting poses render smoothly without stair-stepped jaggies or dark alpha halos on Roku 3830R.
- Steep climbs/dives (`> 18°`) keep tilting nose-up/down with live tail-beat animation rather than snapping onto flat horizontal `turn2` cells.
- `tools/check_all.py --deploy` passes 21/21 (`brs-sim` `booted=True crashed=False`).


## FISH-MOVE-08 — Far-fish occlusion ceiling above the mid reef

**Priority/status:** **P1 / DONE — SHIPPED IN v0.25.43 2026-11-28 (`2cbba65`), human-signed `VERIFY-29 WITNESSED OK` 2026-11-29 (`DECISION-LOG.md` L6625); 2026-12-02 extended cap to `stepTurn2` far-weave (`farReefCapY`) + added automated `brs-node` regression laws (`tools/sim/fish_motion_laws.py`: `FM08-SPAWN-CAP` 23/23 catalog species vs live `mid_reef.y=424`, `FM08-WEAVE-CAP` + `hideSteer` z=13 preservation — 10/10 PASS).**

### Viewer story

An idle far-depth fish cruising the lower part of its band stays visible as a
hazy silhouette **above** the mid-reef ridge line — it never slides down and
vanishes entirely behind the sand-colored `mid_reef` body in mid-screen. Fish
that deliberately dart into the reef to hide (the z 13 hide task) still do so
exactly as before: hiding on purpose stays, disappearing by accident goes.

### Root cause (measured 2026-11-28)

- Draw order (`source/main.brs` scenery header comment): far fish are
  **z 8–13**, below the opaque `mid_reef` compositor sprite at **z 15**
  (`sceneZ()`, `main.brs` L1015).
- The `mid_reef` scenery item sits at **y 424** in manifest/sprite space
  (`images/scenery/manifest.json`, layer `mid_reef`, 1176×239 at x 101) —
  rendered at the same pixel scale as fish coordinates at 1280×720.
- `spawnFish` (`source/main.brs`) extends the far band's bottom by **+6% of
  screen height** (`if b = 2 then bandB = bandB + ctx.H * 0.06`, the line
  formerly at L734). For far-band species this lets the stored spawn band,
  and therefore idle cruise `ty` targets, reach **below y 424** — the fish
  spawns or cruises *inside* the `mid_reef` body and is invisible in
  mid-screen, looking like a missing fish rather than a shy one.

### Implementation (cap rule)

In `spawnFish`, when the picked bucket is the far bucket (`b = 2`), after the
existing +6% band extension and **before** the `bandT`/`bandB` invariant
clamps, the far band's bottom is capped:

```
cap = mid_reef.insts[0].y − h + ctx.scale × 2
bandB = min(bandB, cap)
```

- `mid_reef.insts[0].y` is read live from `ctx.sceneItems` by item name —
  **never hardcoded** (the current value 424 is data, not a constant); if the
  manifest or item is absent there is no cap and behavior is as before.
- The fish's top-left `bandB` is the reef top minus the fish height `h`, plus
  a 2×`ctx.scale` margin so the belly still grazes the rock line.
- If the cap would squeeze `bandB` below `bandT + 10`, **`bandT` is clamped
  down instead** (`bandT = bandB − 10`), so the later width invariant can
  never lift `bandB` back through the ceiling.
- `hideSteer` and all z 13 hide-task behavior are untouched — deliberate
  hiding behind the reef still works.
- **2026-12-02 weave-path closure (`source/fish_behavior.brs`):** `stepTurn2`
  mid→far reef weaving (`b=1 → b=2`) previously used a hardcoded
  `ctx.H * 0.62 - f.h * 0.5` guard (putting the belly ~44 px behind `mid_reef`
  at 720p) and left `f.bandB`/`f.ty` at mid-bucket values. Added `farReefCapY(ctx, h)`
  reading live `mid_reef.insts[0].y` (`reefTop - h + sc * 2`), gated `b=1→b=2`
  weave initiation in `startTurn2` (`f.y <= farCap + h * 0.5`, eliminating low-y
  teleports — measured 32/200 before → 0/200 after), synced `f.bandB`/`f.bandT`/
  `f.ty`/`f.y`/`f.yBot` on weave to `b=2`, and restored the mid band on `b=2→b=1`.
  Locked in `tools/sim/fish_motion_laws.py` (`FM08-SPAWN-CAP`: 23/23 catalog
  species, `viol=0`, `maxOver=0`; `FM08-WEAVE-CAP`: PASS).

### Acceptance

- On-device / brs-sim: idle far fish cruise with their bellies at or above the
  `mid_reef` ridge; no far fish sits stationary behind the reef body mid-screen.
- Hide tasks still take fish down behind the reef and back out.
- `.venv/bin/python tools/check_all.py`, `python3 tools/review_page.py --check`,
  `git diff --check` green.
