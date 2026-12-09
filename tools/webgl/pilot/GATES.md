# Fish quality gates — the list that must pass, every time

**Law:** any change to a fish GLB, skin texture, exporter/decimator script,
baked sheet, or the swim shader runs `pilot/fish_gate.py` **before** the
change ships. The gates are ordered as the pipeline: a failure tells you
which stage to fix. Fleet-level stages always run whole — a change to one
fish can move a control (yellow_tang) that another fish's verdict relies on.

```
python tools/webgl/pilot/fish_gate.py [species stems...] [--photo] [--skip-zip]
```

Every gate below exists because a *specific* shipped fault slipped past its
predecessor. Each row: what it measures, what it catches, and the incident
that minted it. **Never copy a gate's grade logic** — call the tool (an
instrument forked from its original drifted from reality twice on 2026-11-10,
both times producing false verdicts).

## Expected reds — EXCUSED, never silenced

Human-adjudicated reds are excused in the gate summary (`fish_gate.py`,
mirrored in `promote.py` stage B) so the blocking suite can read green while
the measured numbers stay printed. An excuse is valid ONLY on its exact
recorded signature — any drift, any extra failing species, or a NO-VERDICT
(blind row) keeps the stage RED. An intentional move off a signature means
updating this table in the same commit as the adjudicating human word:

| stage | species | signature | human record |
|---|---|---|---|
| v1_parity canyon | achilles_tang | head-on cell2 canyon 3.2% ≤ 3.3 (name-scoped; t04 tail-tip Lanczos sliver, not the mid-face pancake class — t04 true head-on canyon 0.000) | user word "ok go" on the presented ruling, DECISION-LOG 2026-11-27 |
| pigment | clown_wrasse | keep 13% (photo 0.113 → sheet 0.015) | admission waiver, "keep, log-only" — APPROVALS Decided line, DECISION-LOG 2026-11-19/20 |
| pigment | queen_angelfish | con 0.54, keep 127% (photo 0.438/con 0.19+0.28 tol → sheet 0.557/con 0.54; contrast term ONLY — coverage PASSES, bolder not erased; v3 pre-V-25 measured PASS) | V-33 waiver "bolder, not erased" — human word 2026-11-29 (queue walk), APPROVALS row 39, DECISION-LOG 2026-11-29 |
| tank | anthias | colour collapse blue: ref 17.5% → render 3.1% | HELD pending APPROVALS row 3 (keep violet vs go bluer) — DECISION-LOG 587e5d6 |

## Stage 1 — MODEL (GLB, pre-film).  `fish_topology_probe.py`  [NEW 2026-11-10]

| gate | measures | catches → incident |
|---|---|---|
| `solid` | thick-axis rays (entering through intact skin, trunk band only) must hit an even number of triangles | hollow/open-shell bodies. Spotfin ghost swam as a wireframe (4.7% coverage, DoubleSide changed nothing). **Calibration: yellow_tang source 6.3% odd (healthy floor), humuhumu source 0.0%, humuhumu_webgl 16.4%, top-view 33% — decimation visibly tears shells; a ghost reads ~100%.** Fail >25% odd or <25% rays-in. |
| `textured` | material carries `pbrMetallicRoughness` base colour | spec-gloss-only GLBs load **untextured** in the vendored GLTFLoader (spotfin fault 2, the "Unknown extension" warning). |
| `ink` | base-colour image median luminance of opaque pixels | black diffuse textures paint fish black regardless of loader (spotfin fault 3: median 0). Waiver for the legitimately-dark achilles photo keyed to the SOURCE SKIN BYTES (md5-pinned), not a filename — see law history. |
| `skin` | `COLOR_0` present | the wave's `s` is an authored property; where it is absent/synthesized, the nose choice must be *argued per species* by raw_nose_anatomy (the butterfly-vs-humuhumu lesson) — never by accident. |

Context numbers reported but NOT failed: trunk boundary-edge %, top/axial
parity. Two known instrument traps there: our own trunk slice opens the
top/bottom cross-section (healthy files read 20-30% odd on top-view purely
from the cut), and decimation inflates boundary-edge counts without changing
the visual verdict. The old probe that graded on those axes faked RED verdicts;
thick-rays are the honest axis.
- SEE-THROUGH, RENDER SIDE - DUST LAW (2026-11-12, minted by the human eye:
  "clipped or occluded/seethrough areas" on the yellow tang). The true-SIL mask
  is geometry coverage itself, so enclosed BACKGROUND pixels are exactly what
  the viewer sees the tank through. Calibration: nine fish read 0.00% / 0 holes;
  the tang-family shell (yellow/convict/achilles share one decimated `*_webgl`
  GLB) reads 1.27% across 1781 holes of <=64 px each - DECIMATION DUST, the
  hollow-humu fault class, still live in the fleet's last decimated copy (the
  GLB-side thick-ray law already had it at 7-8% odd; the projection onto the
  filmed angle is what finally bites). Discriminator: torn shells make THOUSANDS
  of tiny holes; tall fins enclosing ONE big gap (anthias 4 comps, the ladder
  sail lesson again) is anatomy, not damage. Fail >50 holes <=64 px. Fix owner:
  re-export the tang shell un-decimated (the humuhumu_webgl precedent - decimate
  measured tearing 16-33%) and re-film the three tang-family sheets.
  spotfin (221 dust + one 44k-px fin gap) is the gate's first WATCH item: verify
  by eye before tuning the law toward or away from it.
- FILENAME LAW - GRADE THE FILE THE STUDIO LOADS (2026-11-12). `fish_gate
  puffer` FAILED stage 1: "puffer_fish.glb, 9 meshes 65532-tiled, COLOR_0
  missing". That file is the RETIRED first-generation sculpt in `models/` -
  main.js (GLB map, L495) has pointed id `puffer` at `build/gltf/
  stripebelly_puffer.glb` since the loft re-bake. The stem search missed the
  loft file (prefix rule) and the raw-sculpt fallback - minted to unmask the
  spotfin ghost - resurrected the superseded generation and convicted it. The
  shipping GLB PASSES the identical probe (333k tris, solid, COLOR_0 present).
  Fix: the probe's stem resolution consults the renderer's OWN `const GLB` map
  in main.js first (single source of truth, same law as the axis probe reading
  the flip flags); the models/ fallback survives only for stems the map does
  not name. A gate verdict against an unloaded file is no verdict at all.
   NOTE 2026-11-25: `SPECIES`/`GLB` moved verbatim to `fish.js` and the amp/lag
   wave law to `fish-shader.js`; the file-side parsers (this probe, the
   articulation audit, the axis probe) concatenate main.js+fish.js and read the
   law from fish-shader.js — same regexes, no law changed.
- THE MAP HAS TWO KEYS AND RAW IS A CLASS, NOT A FAULT (same round). Butterfly
  FAILED the first cut of that fix twice over: (1) the gate passes SPECIES IDs
  and the GLB map is keyed by GLB NAME - id `butterfly` is loaded as
  `copperband` - so id indirection must be resolved through the SPECIES table
  too, or the stem falls through to the fallback; (2) the fallback's SUBSTRING
  rule then dragged in `spotfin_butterflyfish_-_chaetodon_ocellatus.glb`, the
  retired 22-mesh ghost, so a stem search that must name ONE file is a PREFIX
  search. With resolution correct, copperband's remaining flag was COLOR_0
  missing - and that is its DECLARED DESIGN: the raw path in main.js (L533
  "a raw downloaded sculpt carries no such data") synthesises s and derives yaw
  from the same cross-section rule, with flip:true as the measured thickness
  correction (raw_nose_anatomy: t:h 0.245 vs 0.482). A stage-1 gate may not
  convict a mapping it designed: mapped-under-models/ files are RAW class, where
  COLOR_0-absent alone is a note and solid/textured/ink still bite hard. The
  nose argument lives in stage 2, which measures what the renderer does not.
  copperband PASSes: 3.7k tris, solid, diffuse lum 197; fish_gate butterfly
  --photo ALL GREEN end to end (its first full run ever).
- INK WAIVER FOLLOWS THE SOURCE BYTES, NOT A FILENAME (2026-11-23, TANG-01-S1
  ruling). The achilles floor-15 waiver was keyed to the string `achilles_tang_v2`;
  when the TANG-01 candidate `achilles_tang_t01c1` embedded the BYTE-IDENTICAL
  achilles photo (verified 3-way: candidate GLB = v2 GLB = build/skins/
  achilles_tang_skin.png, md5 27395c91.., orchestrator-measured) the law read
  median 20 against the generic floor 24 and convicted the RIGHT art as the
  spotfin black-diffuse fault. Name-keyed waivers rot at every rename; the law
  now matches the pinned md5 of the species photo itself, floor unchanged at 15
  (a true black diffuse, median ~0, still fails). Candidate: solid 72% in / 0%
  odd + axis green = all stage-1/2 laws GREEN. Control that kept this honest:
  brightening the art instead was REJECTED — median-24+ achilles is the yellow-
  impostor look TANG-01 exists to kill (stage-7 tone authority).

## Stage 1b — ANATOMICAL FACING (file space).  `fish_eye_facing_probe.py`  [NEW 2026-11-12, minted by the human eye]

The human watched the puffer verdict row and said: tail in front, eldritch. No
existing stage could see that, and here is why: `sheet_facing_probe` measures
silhouette rise (anatomy-confounded - sail/fork body plans), the ladder A/B
grades the metric against CONSTRUCTION, and the construction law reads
"COLOR_0 s=0 end -> screen right" - it ASSUMES authored s equals the true nose.
The puffer's authored `s` is exactly what was broken, so every existing
instrument graded the lie. The axis probe even SAW the disagreement ("shape rule
says nose -Z, authored s says +Z") and poked the wrong suspect.
This stage reads the ANATOMY: locate the eye in the species skin PNG (dark,
compact, round, eye-sized blob in the opaque region), map its pixel to the
vertices that carry that UV, and demand `s@eye` small - the eye is on the head,
and s=0 must be the head end for the wave law to travel face-first.
Fleet verdict (2026-11-12): OK 7 (achilles/anthias/cleaner/convict/raccoon/
yellow 0.09-0.17), AMBIGUOUS 1 (humuhumu 0.28 - threshold edge, and the human
HAS watched humu swim forward), INVERTED 1 (PUFFER 0.82 - face painted at the
s=1 end: fish travels tail-first and EVERY filmed sheet is mirror art), no
verdict 6 (eye not found - detector TODO for bright-ringed eyes: moorish,
ornate, parrot, saddle, spotfin). Instrument honesty notes: the wave lives in
COLOR_0.**g** (red channel is 0.000..0.000 in every file - the topology probe's
red-range note had been vacuous fleet-wide, same class of bug this round caught
three times); the image-space eye-centroid metric FAILED calibration (controls
read the same side) and is deprecated - file space is the honest axis.
Consequences to fix: (1) `stripebelly_puffer.glb` s is authored inverted -
RE-BAKE s (or the export step that authors it), then RE-FILM puffer sheets -
the facing probe's 61% FILMED-BACKWARD flag was RIGHT all along, voided by an
instrument that shared the broken premise; moorish carries the same -Z shape
note and must settle via this probe once its eye is found. A stage-3 LEFT flag
on a species whose s-vs-eye test is INVERTED is CONFIRMED by construction-law
agreement, not voided - void only when the ladder was built on intact premises.

## Stage 1c — FIN ATTRIBUTE + UNIFORM WIRING.  `fish_fin_coverage.py`  [NEW 2026-11-12, confirmed from the orchestrator review]

Stage 1b already noticed it — "red channel is 0.000..0.000 in every file" was
printed as a note and moved on. This stage makes the observation fatal.

| law | measures | catches |
|---|---|---|
| `coverage` | every studio-mapped PIPELINE GLB (COLOR_0 present): share of vertices with normalized red > 0.5 must be > 0 and < 50% | the whole fin branch of the swim shader (vertex membrane ripple + fragment tint) silently dead fleet-wide. ROOT CAUSE, measured: prepared skins are RGB (`prep_fish_skin.py` keys the background into a body-gradient fill), so `render_fish.py`'s silhouette read got alpha = 1.0 everywhere, `outside` never fired, and every export wrote COLOR_0 red 0 for every vertex. All 11 shipping pipeline GLBs read min=max=0 on 2026-11-12. A constant flag (>50%) is convicted by the same law — coverage must be anatomical, not defaulted. |
| `raw` | mapped-under-`models/` files with no COLOR_0 are reported, not failed | the raw path in `prepare()` synthesizes fin=0 BY DESIGN (same exception class as stage 1's skin law). |
| `wiring` | every `uniform` declared in `injectFishShader`'s injected GLSL has a `shader.uniforms.<name>` assignment | `uSpd` was declared and used by the fin effort term but never connected: the per-frame `f.uniforms.uSpd.value` updated a JS object the GPU never saw, pinning dash-flutter at its default (fixed same round). |

Encoding note: red is read through the NORMALIZED accessor exactly as three.js
uploads it — UVEC4 (loft exports) and float VEC3 (decimated webgl builds,
alpha channel dropped by the decimator) grade on the same 0..1 scale.

Fix law (render_fish.py, same round): silhouette comes from the PREPARED MASK
sidecar `<skin>.loft.npz` (crop-resolution, photo order) nearest-resampled to
the skin's own grid, u/v index the same image space the UV block uses; the RGB
production skin is NOT made translucent (render/alpha contract untouched).
Fins INSIDE the silhouette (all loft geometry) need a second law: two-axis
thin-membrane opening — BODY = pixels admitting a horizontal segment of 6% of
body length AND a vertical segment of 13% of body height; membrane = the rest;
nose band (u<0.10) never flags. Calibration over all 10 prepared masks: zone
0.5–13% of mask area, body-core false positive ≤0.10%, mass in tail/top/bottom
bands per species. KNOWN GAP (owed law, do not claim completeness): a long low
sail sitting ON the body (tang dorsal/anal) is thin in neither axis — an
envelope-ridge detector is a separate round; the silhouette law still catches
sculpt fins that reach past the photo outline. CLOSED 2026-11-20: the envelope
ridge law SHIPPED into render_fish.py (disk-opening of the silhouette, r=0.08IH,
ridge kept where vertical depth >=0.025IH; census + calibration in
pilot/sail_env_probe.py over all 21 prepared masks, flank-core FP <=0.22% worst
and that one is a crop-edge artifact - eye review found zero torso mis-flag at
any tested radius). Residual named honestly: on achilles_tang the sail ridge is
0.84% of MASK but only ~0.1% of MESH vertices - the flag fires, the flutter is
rate-limited by the loft mesh (FISH-ART-05 anatomy work, not a flag gap).


## Stage 2c — HEAD-ON EYE READABILITY (sheet art).  `eye_readability_probe.py --gate`  [NEW 2026-11-29, wiring the FISH-ART-10 probe into the fleet gate]

The probe existed since 2026-11-28 (E1) but was report-only: a sheet could
present a FACELESS or eye-less head-on cell to the TV and no gate reddened.
This stage measures every shipping `turn2_*_r.png` at its ADJUDICATED head-on
cell (per-species table: the fixed cell-4 assumption is dead - flame_angel's
face reads at c3; clown_wrasse/pyramid_butterfly/spotfin are NO-FACE yaw-arc
slivers, tracked by the story's sheet-art lane + the runtime yaw-cap; moorish
is the recorded eye-in-band law gap) and demands dark disc + bright ring arc.
E1 law: the fleet gate must NOT block on human-verified art faults, so GREEN =
the failing set is EXACTLY the ten verified defects in `EYE_GATE_BASELINE`
(fused band x4: anthias, convict_tang, hawaiian_sergeant, humuhumu; ring edge
x6: garibaldi_damselfish, mandarin_fish, ornate_butterfly, parrotfish,
stripebelly_puffer, yellow_tang). Drift either way is red and self-naming:
a NEW FAULT on an unlisted sheet, a baseline row whose art HEALED (remove the
row in the same change that promotes the art), or a fault-CLASS change. The
three red paths were mutation-tested against the real fleet snapshot before
wiring (drop-row -> NEW FAULT, wrong-class -> DRIFT, forced-PASS -> HEALED;
unmutated control green, exit 0). Snapshot: `pilot/eye_readability_gate.json`.

## Stage 2 — AXIS (GLB vs studio config).  `fish_axis_probe.py`

Audits every GLB's POSITION+COLOR_0 against the SPECIES table, **flag-blind**:
`s` must run nose(s=0)→tail, and the yaw flag must match, as two independent
checks. `spec.flip` drives yaw AND the wave with one boolean — a false flag
turns the fish half-around and parks the wave's stiff end on its tail
(humuhumu, `166fa6`). Catches: wrong/needed flip, mis-oriented re-exports.

## Stage 3 — FACING (sheet art).  `sheet_facing_probe.py`

The *PNG itself* must face right (main.brs contract: `_r` faces right, `_l` is
its mirror). Control-calibrated on human-confirmed-forward species; refuses to
name fish if its control fails. Catches: sheets filmed while the flag was
wrong — a runtime flag fix cannot edit a PNG (humuhumu/spotfin 24f sheets were
backward ART, `b459b94`/`73308e9` era).
- THE FACING FLAG IS NOT SELF-SUFFICIENT - LADDER A/B LAW (2026-11-12). The
  probe flagged anthias (49%), puffer (61%), saddle (3%) and butterfly (0.0%,
  degenerate) as FILMED BACKWARD, contradicting its own prediction - its stated
  warning condition. Settled without the eye by `pilot/sheet_facing_ladder.py` +
  `pilot/facing_ladder_driver.js`: film 24 ALPHA-MASK frames of the same fish
  through the SHIPPED driver law (whose yaw line + the COLOR_0 nose proof make
  the render's facing right BY CONSTRUCTION for unflipped species), gait-averaged
  exactly like a sheet, and grade that with the probe's metric verbatim. A
  construction-RIGHT render reading "backward" convicts the metric. Controls
  honored: yellow_tang and raccoon ladders both read right (4%/51%). Result:
  anthias is an anatomy confound (ladder reads left at the SAME margin, 52% vs
  sheet 49% - a deep forked tail reaches half-height slowly, like a head); puffer
  and saddle are void for the stronger reason (rise reproduces on the ladder at
  matched margins AND the contact metric FLIPS SIGN between the two readings of
  the same fish); butterfly's 26-px cell saturates the contact metric (1.000) -
  resolution artifact, not a reading. NO sheet is backward; none re-filmed.
  The batch law stands as the structural proof behind it: every suspect sheet was
  filmed through ONE driver with ONE nose proof, which cannot bake two sheets
  forward and two backward - when the metric splits such a batch, the split is
  body plans, not orientations. Rule: a stage-3 LEFT flag ships NOTHING until the
  ladder confirms it on a construction-right render.

## Stage 4 — GAIT (sheet art).  `sheet_gait_probe.py`

Per-station silhouette-HEIGHT travelling-wave phase, relative to the yellow_tang
control (the wave is on the depth axis, so silhouette *area*/centroid metrics
are pitch-contaminated — the file header explains the dead drafts). Catches:
the mirrored wave baked INTO the sheets; frame-order errors.

## Stage 4b/4c — PIGMENT vs REALITY.  `pigment_gate.py` + `pigment_landmarks.py`  [NEW 2026-11-13, minted by the spotfin eye-band erasure]

The human-eye lesson: every geometry/tone gate stayed GREEN while the spotfin's
defining band was tone-compressed to invisibility (sheet dark-frac 0.000 vs photo
0.44). Zone coverage and pose law cannot see *which anatomy* carried the fraction,
so two complementary laws run on every fleet pass:

- **4b window law** (`pigment_gate.py`): head-window (u 0.05–0.45) dark coverage
  (DARKx 0.75) + contrast, photo vs the runtime-frame swim sheet (`fishFrames()` cells).
  THE PHOTO FRAME IS ANCHORED,
  NOT ASSUMED: colour mask → PCA level → roll search (±45°, PCA lies on round
  spread-fin fish) → fold+flip by silhouette NCC against the **fin-folded** sheet
  envelope (per-column median of gait spans; a raw swinging cell shifted the
  spotfin band out of its own window by +0.13u). Ambiguous fold → ink-blob
  correspondence arbitration → span law → else NO-VERDICT (blocks; a silent green
  is the sin this whole area exists to prevent). **The fold/anchor is a MEASUREMENT
  ANCHOR only — the facing/eyefacing gates (stages 3/1b) own orientation law**;
  if a mirrored sheet ever passed those, this law would follow it, so all three
  stages must stay in fish_gate together. Fix A removed the OLD defect: the
  un-levelled diagonal photo window measured spotfin head-dark 0.408 (vs 0.128
  anchored) and false-failed the APPROVED art at keep 50% — reproduced verbatim
  in `pigment_controls.py` as a regression record. Fleet: 13/13 PASS, spotfin
  keep 161% (anchored photo measures the band core; sheet carries band + margin).
- **4c landmark law** (`pigment_landmarks.py`): the DEFINING MARKINGS per fault
  class as true-black ink (BLACKx 0.45 — lifted yellow fins ~0.6+ never count):
  BAND (u .05–.45) / REAR-DORSAL / REAR-VENTRAL (u .55–1, v split only when the
  vertical anchor is strong, else honest u-only REAR merge). A class is OWED only
  if the photo shows a blob that survives 1 erosion (fin-edge slivers of 86–128 px
  cannot fail a sheet — parrotfish/saddle_wrasse SKIP honestly). KEEP = ink mass
  at EXPORT RESOLUTION: the photo ink map is BOX-downsampled to the cell's body
  scale (same area-average as the bake), killing the subpixel-thinning false-fails
  (raw density: humuhumu 64%, puffer 57%); sheet side median frame for BAND,
  MAX frame for REAR (gait swings marks); contrast paired to that same frame (the
  no-ink default 1.0 must not poison a median — parrotfish +0.71 false lift).
  Per-class floors sit between MEASURED populations (never transplanted from 4b's
  metric): BAND 0.50 (healthy ≥63 vs faults 11–38), REAR 0.65 (healthy ≥109 vs
  faults 35–53). Species with no true-black ink (anthias) SKIP named.
- **Controls** (`pigment_controls.py`, own scratch dir, production bytes
  untouched): band-paled FAILs naming BAND (spotfin 38%, humuhumu 11%),
  blotch-erased FAILs naming a REAR class (spotfin 35%, raccoon 53%), other
  class stays green each time (fault classes are independent), full band erase
  on spotfin records WHY 4c exists (4b still reads keep 102% on the same erased
  sheet), half-thinned profiles documented, current art PASSes both laws, and
  the old diagonal-window false-fail replays. Exit non-zero on any broken
  assertion — the control suite is a CI-able artifact, not a demo.

## Stage 4d — IDENTITY-MARK RETENTION.  `identity_mark_check.py`  [NEW 2026-11-15, minted by the washed spotfin + the puffer's lost fin yellow]

A sheet can pass every tone/hole/facing gate and still be the WRONG ANIMAL: the
pre-v24 spotfin faithfully shipped the desaturated individual its old reference
happened to photograph, and the puffer's strongly-saturated fin yellow (its whole
identity at tank size) is measurably eaten by the BAKE, not the rig. Law: each
species DECLARES its identifying marks against its OWN photo - dark ink, saturated
chroma classes, wash ceilings - and each is measured at three stations
(REF photo -> RENDER J+sil -> SHIP sheet) with per-class bands calibrated on the
fleet, so legitimately muted species are not convicted and one species' band is
never another's. Details:
- Stations/refs: border-colour subject mask + green-swallow rejection as in stage 6;
  spotfin's ref uses the committed `--bgfield` key (a dark band on deep water defeats
  ANY border key - the v24 round proved it). Sheet station counts VISIBLE px
  (alpha>8): identity ink lives in semi-transparent membranes (puffer, measured).
- Verdict numbers: 12 species ALL RETAINED; standing NEGATIVE CONTROL = committed
  pre-v24 bytes (`testdata/spotfin_pre-v24_r.png`, md5 35724483c1a1) convicted by 3
  rules (blue_vivid 2.94% vs cap 1.0; near-white 7.51% vs cap 5.5; body saturation
  0.39x vs floor 0.55) - a law that cannot catch its founding fault is toothless.
- KNOWN_DEFECTS guard: open art defects stay listed and MUST keep failing until the
  promotion that heals them removes the row (healed-but-listed = hard FAIL). Current:
  `stripebelly_puffer/yellow_vivid` 0.71 frac retention vs 0.75 floor, while the same
  moment's tank render reads 1.5x - bake-resolution defect, owner stage (a).
- Render leg is reported and flags REVIEW when the tank shows < 0.35x of a mark the
  sheet retains. On the first full true-SIL fleet capture (2026-11-15) a dozen rows
  flag - dark-ink classes especially (moorish 0.01, raccoon 0.01) - the standing
  tank-light wash the gate already grades elsewhere, not new faults; the binding
  floors are SHIP-vs-REF because the tank light is not a fault.

## Bake contract — STALE-REPORT cell law.  `bake_contract.py` + `test_bake_contract.py`  [NEW 2026-11-15, minted by the PART A reproducibility proof]

A turn bake reads its cell from `pilot/REPORT.json` rows — and those rows are
regenerated by every diagnostic fleet-capture pass. Measured 2026-11-14: the tree
carried stale tang rows (turn cell 100x68 / 110x74) while the promoted sheets are
100x71 / 110x79; a `turn_bake` consuming them silently REGENERATED THE STALE CELL —
an art change without an art decision. Law: the cell a bake is about to produce must
equal the promoted swim sheet's geometry (`expected_cell`: width//`fishFrames()`, height)
— the literal was `width//24` until 2026-11-30, and the F12 diet's 12x110 px cells are still
24-divisible, so the literal could not raise: it returned half-cells —
or the bake dies loudly naming the row, both cells, and the remedy. A genuine pre-promotion
candidate cell (stage (a)/(b) rounds) must pass `--allow-cell-divergence=<reason>`;
the note lands in `bake_provenance.json` (`cell`, `cell_divergence`). The founding
stale rows in the tree REPORT are themselves the standing negative control:
`test_bake_contract.py` replays them (6/6, and the live-fire `turn_bake convict`
against the real row FAILs non-zero with zero PNG writes).

## Stage 5 — PACKAGE (zip contract).  `zip_verify_art.py`

Runs against `tools/sim/web/aquarium.zip`:
- `frames` — sheets divide into exactly `fishFrames()` cells (12-cell sheets under a 24-frame contract drew half-cell slivers);
- `opacity` — **every cell's** 4 corners transparent (sheet-corner checks prove nothing — boxes round, v0.25.3);
- `fill` — every cell ≥0.35 of its own bbox (the spotfin ghost passed cells+corners and was 8% fill; healthy min 0.374).
- plus byte-identity of zip sheets vs `images/fish/` (the "stale copy looks exactly like a regression" law).
- CLOSURE LAW - EVERY FISH PNG IS CATALOG-OWNED (2026-11-12). `zip_verify_art`
  now FAILS the ship on any `images/fish/*.png` whose stem (minus `turn_`,
  `_r/_l`) is not a catalog file in main.brs. Minted by the dead-art find: 10
  6f-era sheets (`yellow`, `parrot`, `achilles`, `convict`, `butterfly` short
  stems - the generation that predates the `_tang` renames) rode in the shipped
  zip while the channel never loaded them; `butterfly_r.png` was 630px,
  violating the 24f contract, and nobody's test noticed because every check
  iterated the catalog. Retired via `git rm` (bytes archived); zip re-verified
  52/0 with the check live. No manifest bump: no LOADED byte changed.

## Stage 6 — TONE vs REALITY (opt-in `--photo`; also suite `tone-fidelity`).  `fish_photo_fidelity.py`

Every sheet scored against **its own source photograph** (median of
per-quantile ratios; means and species-to-species comparisons produced two
inverted verdicts — see file header). Catches: exposure/gamma/clip slips
(the ink-clip Lanczos ring fix, `959ae13`; the raccoon "darker than before"
false alarm). Gate prints the 25-unit detection floor — do not chase flags
under it (`bake_light_probe` lesson).

**V-74 option B (APPROVALS row 89, SIGNED 2026-12-08):** `CATALOG` is the full
24 cruise stems (`images/fish/*_r.png` excluding `turn*`/`turn2_*`).
`green_chromis` stays out of band under the 1.5× median rule; it is
PASS-with-waiver only while `images/fish/green_chromis_r.png` md5-matches the
pin in `TONE_WAIVERS` (never a bare filename). Suite stage `tone-fidelity`
runs `--selftest` so a silent drop back to 16 species reddens `check_all`.

**V-71 school floors (SIGNED 2026-12-07; durability stages 2026-12-08):**
`schoolSpacingConstraint` in `tools/webgl/fish.js` holds (a) a 1.0 BL 3D
positional floor and (b) an unconditional camera-aware lateral floor with a
deterministic sight-line fallback axis. Suite stage `school-lateral-floor`
pins those shapes in source (0.75 BL and else-branch lateral both FAIL).
Suite stage `school-fusion-selftest` runs `school_overlap_probe.py --selftest`
(planted fusion/noise/shadow controls; no browser). The live browser fusion
probe stays hand-run — browser visits already re-measured the behaviour.

**V-73 GTAO fogged exclusion (SIGNED option A 2026-12-08; durability stage
same day):** after `composer.addPass(gtao)` in `tools/webgl/main.js`, the
studio wraps `_overrideVisibility` to hide `depthWrite === false` sheets from
the AO depth prepass and patches `gtao.gtaoMaterial.fragmentShader` with the
`0.010 * length(viewPos)` distance fade. Suite stage `gtao-wire` pins those
literals and attests `pilot/fixtures/gtao_horizon_seam_v2.txt` (candidate
PASS / coral AO 3.422) plus `gtao_seam_shipped_wired_v1.txt` (cert CLEAN;
wired-page "band never had the fault" is expected). Live browser re-probe
stays hand-run.

**V-68 far reef sheet width (SIGNED option A 2026-12-07; durability stage
2026-12-08):** `tools/webgl/water.js` builds the distant layer as
`bgLayer('/images/scenery/bg_reef.png', 140, …)` — not the pre-fix `120`
that left a side edge 50 px inside `corner-left`. Suite stage `far-reef-width`
pins width `140`, refuses a live `mid_reef` layer, and attests
`line_audit_width_tolerance_v1.txt` (120 faults / 140 clears) plus
`line_audit_camera_sweep_v1.txt` (140 / 8 views / 0 edges). Live
`plane_edge_trace` stays hand-run. Note: `far_sheet_facts_v1.txt` still quotes
the pre-widen `120` and carries a provenance banner — do not treat it as the
live pin.

**V-70 ceiling uTop (SIGNED option A 2026-12-07; durability stage
2026-12-08):** `tools/webgl/water.js` authors backdrop
`uTop: { value: new THREE.Color(0x8630f0) }` — not the pre-fix
`0x9b30f0` that rendered the top band mauve (282.8° / sat 0.599). Suite
stage `ceiling-utop` pins `0x8630f0` and attests
`ceil_attest_v1.txt` (page-read `0x8630f0`; top band hue 274.8 / sat
0.607). Live `ceiling_hue_probe` stays hand-run. Note:
`ceiling_hue_v1.txt` still quotes the pre-fix `0x9b30f0` as "shipped"
and carries a provenance banner — do not treat it as the live pin.

**V-69 shadow intensity (SIGNED option B 2026-12-07; durability stage
2026-12-08):** `tools/webgl/water.js` sets
`topSun.shadow.intensity = 0.40` — not the pre-fix `0.85` that drifted
to 23.3% mean depth over 2.62% of the poster frame. Suite stage
`shadow-intensity` pins `0.40` and attests
`shadow_depth_audit_v1.txt` (ladder `0.85 → 23.3%/2.62%` pricing;
`0.40 → 10.8%/2.42%` signed target). Live `shadow_depth_audit` stays
hand-run. Note: that fixture's header still quotes live intensity
`0.85` (pre-softening) and carries a provenance banner — do not treat
it as the live pin.

**VERIFY-09 fog / seamless horizon (SIGNED 2026-11-24; durability stage
2026-12-08):** palette delta 5 moved the fog quad to `0x6e98ad` with
`uMid == uLow == fog == background` (quality-loop law #2). Suite stage
`fog-horizon` pins `tools/webgl/water.js` `uMid`/`uLow` and
`tools/webgl/main.js` `scene.background` / `FogExp2(0x6e98ad, 0.010)`
together so any silent split reddens the suite. Live palette / horizon
re-probe stays hand-run (prior palette-ab2 / PALETTE-POST witnesses
stand).

**VERIFY-09 sand albedo (SIGNED 2026-11-24; durability stage
2026-12-08):** palette delta 2 moved `sandMat` albedo to `0xf7ddbe`
(warm pale sand; pre-fix `0x74b3b0`). Suite stage `sand-color` pins
`tools/webgl/water.js` `sandMat` `MeshStandardMaterial` `color: 0xf7ddbe`
so a silent return to teal reddens the suite. Live sand / palette
re-probe stays hand-run.

**VERIFY-09 shaft amp + lattice-v2 (SIGNED 2026-11-24; durability stage
2026-12-08):** palette deltas 3–4 moved backdrop shaft paint to
amplitude `0.108` (superseding the 11-20 `0.045` close) and lattice-v2
(`i<5`, `cx 0.31+0.098*fi`, falloff `0.9-0.13*fi`). Suite stage
`shaft-lattice` pins those four source facts in `tools/webgl/water.js`
so a silent return to `0.045` or a 3-column lattice reddens the suite.
Live shaft / palette re-probe stays hand-run (prior palette-ab2 /
PALETTE-POST / AB3 witnesses stand).

**VERIFY-18 bank cap ±0.55 rad (SIGNED 2026-11-26; durability stage
2026-12-08):** keep ±31° bank (drop ±16°). Suite stage `bank-cap` pins
`tools/webgl/fish.js` `bankT = clamp(-f.turnRate * (0.18 + 0.10 * speed),
-0.55, 0.55)` so a silent return to ±0.28 (~±16°) reddens the suite.
Live pitch/bank witness stays hand-run; fleet ±31° bank ART filming /
promotion remains human-gated (FISH-MOVE-02).

**Living light / caustics audit (BOARD witness-list; durability stage
2026-12-08):** sand dapple + fish `uCaustic` + wet/matte materials +
REEF-04 shared field. Suite stage `living-light` pins
`tools/webgl/water.js` field amp `0.085` / cfade `0.016` / `uCFExp 2.0` /
`patchCausticField`, `tools/webgl/fish-shader.js` `0.93 + 0.14 * caustic`
plus wet `MeshPhysicalMaterial` (roughness `0.55`, clearcoat `0.3`),
`tools/webgl/coral.js` `coralMat` roughness `0.92`, and attests
`pilot/fixtures/living_light_caustics_v1.txt` (2026-11-19 re-verify band
dPct `0.2/0.8/2.3/5.5/5.0/3.7`, rock crown retention `0.93-0.96`, zero
clipped). Live `caustics_audit.js` stays hand-run. Scenery `caustics_gate`
(2D sheet laws) is a different instrument.

**FISH-MOVE-03 cadence law (durability stage 2026-12-08):** suite stage
`fm03-cadence` pins `source/fish_behavior.brs` `updateTailCadence` effort
literals (dash 1.65×, fear 1.55×, glide 0.82×, rest/graze/clean 0.55×,
slow `cruise*0.35` blend, rate floor via `minK=-0.45/effSpd`) so a silent
rewrite reddens QUICK without waiting on FULL. `fish_motion_laws.py`
FM03-CADENCE (FULL) now asserts graze-task + clean-task + slow-hover
ratios (the pre-expansion law only measured rest despite the docstring)
and adds FM03-CLEAN-ABORT (cleanT leak sibling of FM02-GRAZE-ABORT).
Step-6 stroke-state art remains deferred (APPROVALS 17).

**REL-04 settings SceneGraph law (durability stage 2026-12-08):** suite
stage `settings-selftest` pins `components/SettingsScene.{xml,brs}` +
`source/settings.brs` statically — V-48 credits-overlay focus handoff
(`creditsVisible` guard, focus off `menuList` on open, restore on close),
zero SDK1 screens, required script URIs, and the 9 on-TV credit tokens
inside `aquariumCreditsLines()` — so a silent focus/credits rewrite
reddens QUICK without waiting on `--release`. Live `settings_test.py`
brs-node registry/decision proof (18 lines) stays release-only.

**ROKU-03 soak digest / rearm hygiene (durability stage 2026-12-08):** suite
stage `roku03-soak-hygiene` pins `roku03_soak_digest.py --selftest` (including
RESTART / FORCE RECONNECT instrument counts), the tracked
`pilot/fixtures/roku03_soak_digest_v02547_v1.txt` V-65 numbers (1432 LIVE,
fishArtKiB max 40337, margin 623), recorder CLI hygiene (`--out`=`--log`
alias; unknown flags refuse instead of hanging on a DOWN TV), and the
promoted `soak_rearm_watcher.py --selftest`. Device soak verdicts stay
hardware-gated; this stage never opens the console socket.

**REEF-09 / V-72=E post-wire density close-out (measured 2026-12-08):** after
mid mop-up + far card wiring, suite stage `reef09-post-wire-density` pins
`pilot/fixtures/reef09_post_wire_density_v1.txt` — mid 3×8=24 tris cutouts,
far 3×8=24 tris cutouts, near `[3,26]` sole remaining `FanCoralSkin` at
44998 tris, `FAN_CARDS=6`, page-load cert CLEAN. Live density re-probe stays
hand-run; near keep stays scan by contract.

**FISH-ART-10 / V-75 regime ledger (measured 2026-12-08; live QUICK wire
authorized Joshua lock 1a 2026-12-09 America/Phoenix):** the three true
in-domain art-lane species (`garibaldi_damselfish`, `mandarin_fish`,
`stripebelly_puffer`) are pinned by suite stage `fish-art10-regime-ledger`
to `pilot/fixtures/fish_art10_regime_ledger_v1.txt` — TURN2 head-on ratios
`1.334` / `1.317` / `1.159` against bar `1.35`, with MISCUT native radii
(`13.17` / `4.67` / `4.33`) bannered `REPRODUCES=YES` as the withdrawn v64
fact-4 instrument. QUICK stage `fish-art10-regime-live` re-measures TURN2
for all three plus MISCUT for garibaldi/mandarin via the same
`eye_readability_probe` path `eye_regime_pair.py` uses; stripebelly MISCUT
stays fixture-pinned on constrained hosts (`MemoryError`) with desktop
attestation `eye_regime_pair.py stripebelly_puffer`. Paint and promotion
remain human-gated.

**REEF-03 scan de-light / no albedo-as-height (measured 2026-11-19;
durability stage 2026-12-08):** `tuneScanMaterial` in `tools/webgl/coral.js`
divides out mip-4 low-frequency luma (`textureLod(map, vMapUv, 4.0)`,
gain clamp 0.45..2.2, `scanDelit` default 1.0) and sets `bumpScale = 0`
so pigment is not height. Suite stage `scan-delight` pins those shapes
plus the `main.js` `tuneScanMaterial(m)` call so a silent return to
`bumpScale > 0` or `scanDelit = 0` (old pow-lift) reddens the suite.
Live `delit_ab` stays hand-run. Hero-asset replacement remains a separate
REEF-03 clause.

**REEF-03 soft-life fan sway (measured 2026-11-19; durability stage
2026-12-08):** kit sea fans bend in the vertex shader — quadratic height
`fsw`, tip amplitude `(uFanY1-uFanY0)*0.022`, two-frequency X
(`0.55/0.6 + 1.31/0.4`) and cross-axis Z (`0.41*0.5`) — so the stalk stays
still (zero at `fsw=0`) instead of rigid whole-mesh spin. Suite stage
`soft-life-sway` pins those literals so a silent return to linear height
or rigid `.rotation` reddens the suite. Live sway-on vs sway-OFF re-probe
stays hand-run. Far-fan cutouts / V-72 ship stay human-gated (REEF-05).


**V-16 / REEF-06e Option A flank overhangs (SIGNED 2026-11-25; Option A
baseline pinned 2026-12-08):** after Option A scenery replaced the
pre-Option-A voids VERIFY-16 ruled on, suite stage `reefbase-void-flank`
pins `pilot/fixtures/reefbase_void_option_a_v1.txt` and re-measures
`images/scenery/` — open middle sand clean `0.13%` / 0 void-class blobs;
reef-base flank overhangs `7.14%` static / `10.72%` full_day with top-3
void layers `fg_left,fg_right,fg_left`. Synthetic detector controls stay
on `reefbase-void-selftest`. Shadow-floor / art lift remains human-gated.

**FISH-ART-03 hole/dust/clipping census (remeasured 2026-12-08):** suite
stage `fish-art03-holes-census` pins
`pilot/fixtures/fish_art03_holes_census_v1.txt` — sheet space **24 species /
0 fail / 48 of 48 clean** (`sheet_holes_probe`: dust/body/big/hard-edge all
0) and `clip_rim_probe` READING **resample fringe none / interior shading
clip none**. The stage re-runs both instruments live against shipped sheets.
`render_holes_probe` (browser SILs) and the simulator-composite clause stay
hand-run / human-gated; no fleet art rewrite in this close-out.

**FLEET-01 Hawaii palette census (tip-attested 2026-12-08):** suite stage
`fleet-palette-census` pins `pilot/fixtures/fleet_palette_census_v3.txt` —
method-v2 equal-species totals on the 24 cruise `_r` sheets at frame 6
(`y/o 34.8`, `green 11.2`, `cyan 21.6`, `pink 2.4`, `red 8.3`; targets
`3/5` with y/o + pink still open). `--selftest` re-measures live sheets so
silent pigment drift reddens `check_all`. V-74 option B tone residue is
already owned by suite stage `tone-fidelity` (`CLOSED` in the fixture
narrative). Garibaldi display rename stays `QUEUED_HUMAN_GATED` — this
stage must not claim it done.

**LIB-01 / REL-02 CDN store-delta size (remeasured 2026-12-08; host-hardened
same night):** suite stage `lib-cdn-bundle` proves determinism + verify
negatives and hard-pins the **source** store-delta sheets — **17 species /
32 files / `2,878,088` B / source_sha12 `6106a56080ad`** (git blob bytes, no
Pillow re-encode) — so silent CDN sheet growth reddens QUICK on every host
without live HTTPS hosting. The Linux shipping optimize pin
(`2,780,948` B / `library.json` sha12 `6e2fc04e5722`) stays as a soft
canonical check: Pillow `optimize=True` is host-dependent (josh-desktop tip
witness `2,778,997` / `3abf663f4f80`); optimize miss + source hold prints
`[ATTENTION]` and stays green. Hardware CDN witness remains APPROVALS 34.

**LIB-02 dormant path (source pin 2026-12-08):** suite stage
`lib-dormant-contract` pins `source/lib_flag.brs` `libBaseUrl() = ""`,
`source/main.brs` RunScreenSaver gate on `libBaseUrl() <> ""`, and
`source/lib_boot.brs` `libSpikeRun` empty-base early return, so a silent
enablement reddens QUICK without waiting on FULL `lib02-s3b-sim`. `S3b-dev`
+ live HTTPS hosting remain blocked (APPROVALS 34).

**REEF-08 32f@9.6fps bake readiness (tooling pin 2026-12-08):** suite stage
`reef08-bake-readiness` pins
`pilot/fixtures/reef08_bake_readiness_v1.txt` — candidate recipe
(`seagrass` 32f@9.6 amp `0.17` lag `1.40`; `limu_a` 32f@9.6 amp `0.13`
h `110`; `anemone` keep 16f@4.8), `surge_mode=smooth`, probe floors
(`fps≥8`, tip `≤3.5` px, churn `≤32%`, RAM `2,560,192` B), mixed-fps
runtime unlock (`buildSwayPP` / `swayItemFps` / `fps_hint`), and the five
named promotion-gate tools. Does **not** re-bake plant sheets or move
Option-A placements — those remain human-gated. Live motion witness stays
on `plant-motion-selftest` + `environment-laws`.

## Stage 7 — THE TANK RENDER vs REALITY (opt-in `--photo`). `fish_tank_fidelity.py` + `capture_fish.js`

Stages 1-6 all grade FILES; none of them sees the fish as the tank draws it.
Stage 7 isolates every fleet species close-up (`capture_fish.js` → `:8082`),
erodes to interior pixels, and scores the **render's colour bands** against
(a) its own photo — a hue family the photo has must not vanish (the
hollow-humu signature: blue 5% photo → 0.0% render, yellow-only survival reads
as a black shell) — and (b) its own shipped sheet for tone (stage 6 already
certifies sheet↔photo, and a raw photo median from a backlit frame would fault
correct art). A photo whose mask is black-dominant VOIDs the hue test, exactly
as stage 6's glare/green excludes. Species with no photo (spotfin) are graded
on tone-vs-sheet only, never passed on colour. Run it after ANY material,
lighting, shader or decimation change — a fish can be file-perfect and render
dead.

## Stage 7c — SEE-THROUGH & CLIPPING IN THE SHEETS.  `sheet_holes_probe.py`  [NEW 2026-11-13]

Stage 7b grades the studio J RENDER; this one grades the **shipping sheet files
themselves** — every catalog swim/turn sheet, all cells. Enclosed background
pixels (alpha<=8, unreachable from the cell border) are pixels the channel
composites the tank through. Three classes, all measured on 2026-11-13:
**body-interior** (2px ring fully inside solid tissue) — see-through through
flesh — HARD FAIL, measured 0 across the shipped fleet; **membrane dust**
(<=64 px, thin fin tissue) — root-caused the same day to FRONT-SIDE CULLING of
the peeled double-wall membrane at film yaw (film-pose A/B at true sheet scale:
spotfin Front 266 enclosed holes vs DoubleSide 25, raccoon control 114 vs 66;
MSAA/samples and downscale are NOT the variable) — the bake path now films with
`side = DoubleSide` (main.js, bake-only; live keeps culling); **flickering big
gaps** (present in <80% of cells — gait-dependent culling) — HARD FAIL; stable
big gaps (anthias fork, spotfin sail) are anatomy, reported only. Plus
per-cell EDGE CONTACT (union-crop clipping) with graze tolerance.
Calibration: clean films at 0 dust exist today with the same pipeline (tang
family, cleaner), so the dust law is >0; the pre-existing fleet carry-over
(anthias 111, humuhumu 192, moorish 614, ornate 126, raccoon 349, puffer 25,
parrot 1, saddle 3, spotfin 441+2 flicker) is printed per species and cleared
by each species' re-film, not by relaxing the law. Also flags non-RGBA sheet
modes (turn_cleaner_wrasse ships P-mode with palette transparency — contract
deviation, reported).

## When to run what

| you changed | minimum run |
|---|---|
| a GLB (export, decimate, retopology) | stage 1+2 for that species (`fish_gate.py <stem> --skip-zip`) |
| the swim shader / flip flags / species table | full gate incl. `--photo` |
| a bake / re-film | stages 3-5 at minimum, 6 for tone |
| fish MATERIAL / lights / tone chain (anything that changes the RENDER) | `capture_fish.js` then stage 7 (`fish_tank_fidelity.py`) — files can't see these faults |
| anything before a sideload | full `fish_gate.py`, then the `:8665` sim boot (it is a real compiler), then `check_build.py` if present |

## Known open findings (as of 2026-11-10, this gate's first fleet pass)
- **STAGE 7 EXISTS** (`fish_tank_fidelity.py` + `capture_fish.js`): grades the
  tank RENDER vs photo (hue families) and vs the shipped sheet (tone). It was
  built the same night it proved necessary: stages 1-6 ALL passed while the
  live humuhumu swam black.
- Root cause of the hollow-humu, measured end to end: (1) ACES-on-fish pushed
  the dark-mid-tone Picasso lattice (the photo really is 24% dark mid-body)
  under the near-black floor - render 33% black, 0% blue vs photo 12.9%/2.1%;
  (2) with the film curve off, the full rig (~2.7 units) CLIPPED bright skins
  instead - parrotfish went 40% blue texels -> 1.3% on screen, grey. Fish are
  now `toneMapped=false`, diffuse `color` attenuated to 0x666, emissive skin
  0.7: parrot blue 23.7%, humu dark 13.3% ~= photo 12.9%. ONE curve, two
  faults: the old tone-mapped fish hid the clip while causing the crush.
- The studio bake rig was NOT the tank rig (water.js's comment claimed it was:
  ambient .6 + sun .8 vs the fleet's 2.7 units) - now mirrored, values inline.
- spotfin: the raw sculpt is a 22-mesh 65532-vert TILE EXPLOSION and
  `prepare()` took the FIRST MESH ONLY - the ghost swam as ~500 stray px for
  weeks. Merge fixed; shards gate added (a 22-mesh file still FAILs topology
  on purpose until re-exported single-mesh). Its embedded skin is a failed
  bake (median luminance 0!) and the borrowed raccoon skin is wrong art.
  Measured 2026-11-11: the raccoon skin also renders FLAT on the spotfin
  (medlum 99 std 15, 0% dark vs its butterfly-worn render) - same family as
  the moorish finding below (both are raw-sculpt full-res meshes). NEEDS A
  SKIN ROUND (and a Commons photo - none in-repo).
- MOORISH RENDERS AS ITS ATLAS MEAN (open 2026-11-11, the deepest one yet).
  Tank render medlum 159 / 0% dark vs photo 61 / 14.6% and sheet 70 / 13%:
  the black bands are erased, the whole fish is a lit warm constant. The
  gate reporting FAIL is CORRECT - the fault is in the STUDIO material path,
  not the art. Elimination chain, every step measured the same session:
  file clean (skin UV-sampled percentiles 23/35/56/170/193 ~= sheet
  26/36/70/177/190; browser-decoded texture pixel-probed - structure ok);
  UVs sane (full 0-1 atlas coverage, single mesh, uv float32); NOT colourspace
  (all srgb), NOT mips (generateMipmaps=false + LinearFilter: identical), NOT
  program defines (ONE shared fish program, used 8x; checkerboard + parrot +
  humu textures sample SPATIALLY CORRECT through the same moorish material
  and mesh - so the sampler and program are fine); fresh Texture() re-upload:
  flat; a browser-re-encode of the pixels loaded via TextureLoader: flat;
  material cross-swaps: flatness FOLLOWS THE MOORISH TEXTURE into humu's
  material+mesh, pattern FOLLOWS the parrot texture into moorish's. BUT a
  plain un-injected MeshPhysicalMaterial or MeshStandardMaterial with the
  SAME map renders the black bands (31-38% dark) in the same frame. So:
  injected-fish-material x moorish-texture is the only broken combination;
  its output matches diffuse 0x66 + emissive-skin @ the rig. Suspected
  mechanism (unproven): at 594k sub-pixel triangles the injected vertex wave
  makes enough UV-discontinuous 2x2 quads for the GPU to pick near-top mips
  (atlas-mean) - but the mip-kill test argues against it; needs a read of
  the compiled GLSL (renderer extensions / devtools) to close. NOTE the
  atlas mean x rig light = the observed value, mean-matching is exact.
  CLOSED FURTHER 2026-11-11 (GLSL-level battery, tab-side textureLod probes):
  the compiled fish program samples `texture2D( map, vMapUv )` normally (r187
  uniform name is `map`); mapTransform is identity; GPU mip-0 readback of the
  atlas is rich (real stripes). A raw-output probe (opaque_fragment replaced,
  lighting bypassed, +0.35 offset) through the fish program samples mip-0 with
  PARTIAL structure (two-tone, std 33 - vs std 13 under the full rig, and the
  constant-uv control renders perfectly flat, std 0) - so the sampler is NOT
  dead; the lit flat value is the atlas mean lifted by the rig, and what the
  renderer loses is the DARK band texels (file p10 23 -> render floor ~135).
  textureLod(mip 0) under the same rig is pixel-identical to derivative
  sampling (medlum/std equal) - mips fully exonerated at shader level too.
  Remaining suspects: the band contrast is authored out by the emissive+rig
  sum clipping the bright half and the shadowless light lifting the dark half
  into a narrow band (contrast-collapse, not texture-loss); moorish stays a
  FAIL until a material-path change actually restores ink. (Also measured:
  moorish COLOR_0 is normalised uint16 - s survives at 16-bit precision,
  p5-p95 0.18-0.86 - so the gait is intact; not a fault.)
- MOORISH STILL FLAT AFTER THE ATLAS V-FLIP (2026-11-12: hypothesis TESTED and
  FALSIFIED on the live asset). A fresh frozen-pose broadside J-capture (+SIL
  companion mask) of the served `moorish_idol.glb` - embedded image md5-verified
  equal to the V-flipped atlas - reads 164 lum / 0.0% dark / 54.6% yellow, the
  same numbers as before the flip. Atlas orientation cannot be the eraser; the
  contrast-collapse reading of the lit path (row above) stands as open suspect.
  Moorish remains an honest stage-7 FAIL. (The `*_patched`/`*_preflip_tmp` GLB
  copies were byte-identical duplicates of the live file and are deleted.)
- SPOTFIN STAGE 7: BLUE COLLAPSE WAS REAL, AND IT WAS THE LIT PATH - THE RIG
  PRICE LAW (`--blue-k`) FIXES IT IN THE SKIN (2026-11-12). After the loft
  rebuild, level and yellow landed on the photo at once (render 187/27.0% vs
  photo 190/26.4%) but blue read 0.0% vs 5.7%. Band map across photo/skin/render
  localized the death: the skin CARRIED the blue (B-R>15 on 19.6% of px, p95
  excess 45 - the photo's own cast amplified it above the photo's 24), the lit
  fishMaterial sum roughly HALVED the excess (render p95 23), so the weak flank
  bands fell under the gate's 15-unit law (mid-rear band 18.5% -> 0.2%) while
  the strong ventral band (63%) survived. That is the moorish contrast-collapse
  mechanism, measured at hue level on a fish that is otherwise healthy.
  LAW: a rig-owned hue wash gets authored back into the per-species skin, not
  chased in the shared rig (a rig change reprices the fleet). `--blue-k` in
  skin_retone.py: post-curve, B' = R + K*(B-R) where B>R - only the excess
  scales, R never moves, so the pass cannot change level. K was not guessed:
  a LIVE sweep patched the running texture at K=1/2/3/4 and re-rendered the
  frozen broadside (R-spotfin-k*, graded with the gate's own pixel law):
  0.00/0.78/4.71/8.20% vs photo 5.75% -> K=3. Applied, container-verified
  into the GLB (provenance = preblue skin byte-identical; only the two legal
  JSON lengths changed), served==disk, fresh J-capture: stage-7 spotfin OK
  (lum 188 vs 190, blue 7.5% vs 5.7%, yellow 27.0% vs 26.4%). The remaining
  fleet-table "genuinely WASHED g 0.219" flag on spotfin carries its own
  reliability tag (44% glare mask) - an eye hypothesis, not a work order.
- RACCOON: THE INK ERASER WAS AUTHORED, NOT THE MATERIAL - AND THE OLD SIL
  MASKS WERE FAKES (2026-11-12, shipped v0.25.10 build 10). Stage-7 grew its
  raccoon PHOTO_FOR row ("no photo OK" had been a blind gate) and the round
  opened with a 5-candidate (diffuse, emissive, clearcoat) rig sweep: NO
  candidate restored a single dark pixel (0.0-0.1% dk). But the sweep itself
  was first measured against a FAKE mask: the "-sil" companions were produced
  by renderer.overrideMaterial, which silently no-ops on these custom-shader
  fish - byte-checked (the "SIL" centre pixel was [124,90,31] fish-colour,
  150k unique colours; one was 4 unique = the empty-scene restore bug). All
  those frames' masks were the luminance-coupled colour-difference mask that
  eats the fish's own near-black texels - THE MOORISH TRAP, MEASURED. TRUE SIL
  LAW: per-mesh material swap to white MeshBasicMaterial + an in-pixel centre
  readback check (227,227,227 = white through the ACES pass) before the POST.
  The honest mask then exonerated the SHIPPED raccoon render entirely (96 lum,
  orange/yellow near the photo; stage 7 OK) - and the real fault sat in the
  skin bytes: the shipped gamma-0.62 retone had lifted the mask stripes above
  the 28-unit floor (skin dark 0.1% vs the pre-retone 6.2% at the SAME median
  116). Fix chain, adjudicated on the rig with the control law (shipped skin
  must reproduce the session's own J reading - it did): prep_fish_skin regen
  of the pre-retone bytes (deterministic, --nose right per sidecar), then a
  live texture-patch sweep of toe/gain curves; winner = toe 0.5 (render dark
  7.6% vs photo 8.1%) + white-pinned gain 1.30 (render lum 98 = photo 98,
  orange 21.2 vs 34.7, yellow 47.6 vs 48.8). Blue residual (5.6% vs photo
  0.2%) is invariant under every candidate - the rig's cool wash, same class
  as spotfin's (a family the gate tolerates is authored only when it FAILS).
  Embedded via glb_replace_image (provenance = .pretow bytes identical), J
  re-grade OK, sheets re-filmed (family gait 0.615/0.012, cell 105x88, sheet
  lum 110 == live render lum 110, flutter whip COM 0.60 tail-ward - voiding
  the gait stage's old NOSE accusation), promoted, deployed. Fleet note:
  dark-ink stage-7 rows recorded BEFORE the true-SIL law are suspect - moorish
  and every other "0.0% dark" re-grades under per-mesh-swap masks next.
  Harness laws learned the hard way: MAX_FISH=18 makes spawnSchool a silent
  no-op in a full tank (evict a non-target first), and window.__fleet is
  main-world only - page.evaluate sees an isolated context; all fleet surgery
  must go through addScriptTag.
- MOORISH FULLY EXONERATED BY THE TRUE SIL MASK (2026-11-12). The re-grade the
  raccoon entry above called for was run: fresh J pair, silcheck 227, and
  `fish_gate moorish --photo` is ALL GREEN - render 63 lum / 1.1% dk / 17.0% yl
  vs photo 61 / 14.6% / 17.7%. The "contrast collapse" that outlasted the
  V-flip, the GLSL battery and the material theories was THE MASK, the same
  luminance-coupled trap, exactly as its own GATES comment had logged
  (44% ink vs 0% ink on the SAME frozen fish). NO asset change was needed or
  made. Fleet-wide re-grade on honest masks (per-mesh-swap J pairs, all 14
  species): every stage-7 OK - achilles stays REFERENCE VOID (black-dominant
  photo mask, tone-only). The only real fault left standing was saddle.
- SADDLE: THE SAME AUTHORED FLAT-CONTRAST FAULT, THE OPPOSITE FIX (2026-11-12,
  shipped v0.25.11 build 11). The honest fleet re-grade left exactly one
  stage-7 FAIL: "colour collapse orange: ref 10.0% -> render 0.2%". The sidecar
  convicted before the rig did: the SAME gamma-0.62 family (here 0.62 + toe
  0.30) - deterministic prep regen carries blue 22.9% / orange 5.6% where the
  shipped skin reads 12.5 / 0.3. But the fix law is NOT copy-raccoon: the fault
  here is CONTRAST, not erased ink (photo dk is 0.2% - there is no ink to
  restore), so the sweep was a gamma ladder ABOVE 1 (re-stretch about the
  median). Rig adjudication with the control law honored (e0 shipped skin
  reproduced the session's J reading exactly): orange moves monotonically
  0.2 -> 8.7 (preretone) -> 11.0 (g1.15) -> 12.2 (g1.40) across the photo's
  10.0; winner g1.15 (blue 27.6 vs 23.5, best or/blue ratio, lowest excess).
  Embedded container-verified (provenance = .precompress byte-identical), fresh
  J re-grade OK (render 103 / 25.6 bl / 11.1 or vs photo 96 / 23.5 / 10.0),
  sheets re-filmed at the fishcore amp law (0.538 / bob 0.012: 24f coverage
  256-286k, turn 1073->695->204), baked 24x130x45, 24/24 distinct, mirror
  1.0000, fringe 0.010, flutter COM 0.62 tail-ward, promoted; the fleet tone
  table's new "genuinely CRUSHED g 1.096" flag carries its own VOID tag (18%
  green-reef photo mask) - an eye hypothesis, not a work order.
  `fish_gate saddle --photo` ALL GREEN, zip 62/0, deployed install ok.
- ORNATE: CLEARED UNCHANGED - AND THE SHEET-BLUE LINE GOT A FAMILY CONTROL
  (2026-11-12). The next species round found no fault to fix: sidecar healthy
  (gamma 1.4 tone-campaign chain, skin 178/5.6% dk/29.5 bl vs photo 180/4.7/
  26.8), stage 7 OK, `fish_gate ornate --photo` ALL GREEN. Two numbers stayed
  under eye verdict: render level 152 vs photo 180 (fleet's largest, gate-
  tolerated) and sheet blue 7.0% vs photo 26.8%. The latter is NOT an art fault
  - measured the same metric on every blue species' sheet: parrotfish -19.9pp
  (human-blessed art), ornate -19.8, cleaner -12.9, anthias -6.4, non-blue
  species 0.0: the ACES bake pass strips highlight-region blue at a rate that
  scales with the photo's blue. A sheet whose blue delta sits on that line is
  structural; one far off it (say < -30pp on a blue fish) is an art suspect.
  Evidence: shots/E-ornate-evidence{,2}.png.
- IMPOSTOR LINE (CONVICT + ACHILLES): CLEARED UNCHANGED, AND THE DARK FLOOR
  MEASURED AGAINST A NEAR-BLACK FISH (2026-11-12). Both swim the shared tang
  mesh under declared skins - the round the fake-impostor incident demanded.
  CONVICT `fish_gate --photo` ALL GREEN, no change: the ink-survival success
  story of the true-SIL era, all four levels hold (photo dk 11.1 -> skin 9.2 ->
  render 8.7 -> sheet 9.9%), sidecar is the healthy gamma-1.4 family. Eye
  residual: skin yellow 32.7% vs photo 20.6 (+12pp authored excess, gate-
  tolerated). ACHILLES ALL GREEN under its honest REFERENCE VOID tag (photo
  mask 65% black - tone-only, orange family 14.3 vs 14.6). The VOID tag is
  load-bearing and this is why: the fleet's darkest skin (median lum 19) gets
  lifted by the rig wash to render median 37, pushing most of the histogram
  PAST the gate's fixed 28-unit dark floor - render dk reads 15.9% where skin
  is 77.7%. That is the floor vs the wash, not a collapse: the same lift left
  the SHEET near-black (p10 6), and the render percentiles (p2 21, p10 26,
  73% under 60) read dark charcoal. LAW: for black-dominant references compare
  LUMINANCE PERCENTILE SHIFTS, not dark% against a fixed floor; the floor only
  means anything for fish whose photo histogram straddles it.
  Evidence: shots/E-{convict,achilles}-evidence{,2}.png.
- FINAL SIX (YELLOW, PARROT, PUFFER, ANTHIAS, CLEANER, BUTTERFLY): ALL GREEN,
  AND THE TOPOLOGY GATE CAUGHT BY GRADING UNLOADED FILES TWICE IN ONE ROUND
  (2026-11-12). Every `fish_gate <id> --photo` now ALL GREEN, no asset change
  to any of the six; band maps hold the fleet lines (yellow sheet yl 98.4 vs
  photo 88 authored-saturation family; parrot sheet -19.9pp = the blessed
  sheet-blue anchor; anthias cleaner puffer all within gate tolerance). Two
  stage-1 FAILs were instrument faults, now law (see Stage 1 FILENAME LAW):
  puffer's tile-explosion verdict convicted the RETIRED `puffer_fish.glb`, not
  the shipping loft; butterfly's substring fallback dragged in the spotfin
  ghost AND demanded authored COLOR_0 from a declared raw path (the renderer
  synthesises s by design - nose/flip is stage-2 raw_nose_anatomy's job). Both
  shipping files PASS (copperband 3.7k tris solid/textured; stripebelly 334k).
  PUFFER [HIGHLIGHTS MUTED] adjudicated STRUCTURAL by the dark-floor percentile
  law: sheet p95 167 = photo p95 167 (ratio 1.00) - nothing was muted, the fish
  is simply low-contrast beige; eye residual only. DEAD-ART RETIREMENT: the
  zip carried 10 sheets the catalog cannot load (6f-era `achilles/convict/
  parrot/yellow/butterfly` short stems, one 24f-illegal at 630px); `git rm`'ed
  (bytes archived to %TEMP%\dead_art_generation_era), zip rebuilt, and
  `zip_verify_art` gained a two-sided CLOSURE LAW: every fish PNG in tree AND
  zip must be catalog-owned. No manifest bump / redeploy - no loaded byte
  changed; v0.25.11 b11 art on the stick is byte-identical to the new zip.
  Evidence: shots/E-{yellow,parrot,puffer,anthias,cleaner}-evidence{,2}.png,
  E-butterfly-evidence.png (render vs the ornate photo it borrows), pile
  shots/E-verdicts-finalsix-2026-11-12.png.
- 3D-vs-2D tone offsets are per species (sheets come from the Blender
  render_fish.py pipeline, a DIFFERENT colour pipeline than three.js).
  RESOLVED 2026-11-10 for achilles: the x5.4 was the IMPOSTOR (it was
  swimming as a yellow tang - see the skin-override fix), not a sheet fault;
  with the right skin render 41 vs sheet 27 OK. But achilles_tang_skin.png is
  itself a failed bake (medlum 19, 0% yellow - the real species has yellow
  fins): needs its own skin round. spotfin x2.04 / moorish x2.28 vs sheets
  remain - moorish is the flat-render bug above, not the sheet's fault.
- parrotfish: fixed by the clip fix (blue 1.3% -> 16.4%, sheet 13.5%).
- decimated `*_webgl` shells (humu/tang) remain 7-8% odd thick-rays vs 0-1%
  sources: below the fault line, visible in nothing measured so far - a gentler
  decimation is still worth doing at the next export.

---

Archival note (BAKE-05, 2026-11-24): retired one-off probes moved out of the
`pilot/` root to `pilot/archive/` (15 scripts, census law documented in
`archive/README.md`). No gate listed above moved; the six-stage list and every
stage script stay in `pilot/`.
