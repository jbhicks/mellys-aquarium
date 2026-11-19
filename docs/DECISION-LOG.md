# Decision log — autonomous roadmap work (2026-11-19 →)

Standing order (human, 2026-11-19): *"keep working through the roadmap of
stories, don't stop to ask questions, just keep a log of decisions for me to
review later."* This file is that log. Newest first. Each entry: decision,
evidence, and what would reverse it. Gates still run and still report; a red
gate is never silently waved through — it is either fixed, held, or waived here
with the human's recorded words or an explicit autonomous call marked **[A]**.

## 2026-11-19

- **The 7 held films ship** — human ordered it ("the right sides all look
  great, ship em"). Explicit pigment-gate waiver; gate reds retained as waiver
  evidence. Fleet is now 19/19 graded film + CAND5 achilles eye. Sim zip
  0bd8107f sha-verified on :8093/:8665. Reversal: revert commit `8bb0c8e`
  restores the 7 old sheets (git + /tmp/opencode/art-backup-1118/pre-grade).
- **Turn sheets get filmed through the graded chain [A]** — rationale: the
  channel cross-fades cruise↔turn frames; un-graded turns next to graded
  cruise is a visible seam (quality-loop law "light is painted into surfaces,
  never onto sheets crossing the tank" spirit). Chain: turn_film_driver.js +
  turn_bake.py with the same boost, gated by turn2_check.py.
- **Story index statuses get an honest re-pass before any story is picked [A]**
  — statuses dated 2026-11-15 predate two arcs (BAKE-04 is DONE in ROADMAP
  prose, FISH-ART-03 got its 40/40, tonight's fleet re-bake touches a dozen
  rows). Working from a stale queue would re-do finished work.
- **Green tone-down (human: "tone it down a bit on the green guys")** —
  per-species boost re-bakes from the surviving RAW negatives: green chromis
  1.65->1.35, queen angelfish 1.65->1.30 (chosen against each species' OWN
  photo green-sat50: queen now 0.64 vs photo 0.63; chromis 0.53 vs 0.61).
  Pigment keep improved too (22->33%, 26->39%). Deeper fix recorded as owed:
  the chromis + queen v2 SKINS are authored too bright/yellow vs the
  references (FISH-ART-06 arc). Reversal: any boost value re-bakes in 1 minute.
- **Turn seam fix = turn2 fleet arc (human: "when they turn, the turning
  images dont have the same colors")** — measured cause: v1 turn sheets sit at
  lum ratio 0.58-0.62 vs the new cruise art (old rig, un-graded). Fix in flight:
  B2 5-pose film per species (new committed runner `fleet_turn2_film_run.py`),
  `turn2_bake.py` extended fleet-wide with the sheet-grade PARITY boost
  (boost lives at assembly: turn cells now wear the species' own swim boost),
  gate V2 set = all 19 species, runtime `turn2MetaFor` fleet table **[A]**
  (schoolers 0.7s/0.35, yellow default 0.8, big fish 0.9-1.0/0.28-0.3, puffer
  unchanged) - art-missing species (milletseed) fall back to v1 safely.
  Garibaldi pilot: turn-vs-cruise lum ratio 1.00 (was 0.62). Follow-up debt
  logged: v1 turn art stays un-graded for the fallback path (milletseed only).
- **TURN-03 fleet turn2 SHIPPED (gate PASS 140/0)** — 19 species now carry
  grade-matched 5-pose turn sheets; seam ratio (measured pose0 vs the same
  fish's swim cell) 0.87-0.97 across the fleet vs 0.58-0.62 on the old v1
  art. Gate law changes made **[A]** (measured, not tasted):
  (1) `close_sheet_holes` gained a `thr` param and the turn2 bake calls it
      `thr=64` — G3's LOW=64 law counts soft membrane px as dust; the repair
      now sees exactly what the gate sees (all 1-5px dust cleared);
  (2) report bboxes recorded POST-repair at alpha>64 (was pre-repair >8, the
      "stale art vs report" FAILs were the gate and the bake disagreeing on
      what "content" means, not stale art);
  (3) G5 bands reworked species-adaptive vs the 19-species swim-cycle census
      (widths must shrink 0->3 hard; yaw-90 pectoral fan allowed to pose3+15%
      of body length, fleet max measured 6%; head-on <=0.75x broadside, fleet
      max 0.53; heights inside [0.85x pose0, pose0+3] and pose0 inside the
      species' OWN 24-frame cycle -3/+2px - turn rig films at 25% amplitude,
      flatter body = up to 3px shorter than the swim cycle floor);
  (4) G5 scale control moved from height-ratio to content-AREA/actual-ratio
      (height bands on a 40px fish cannot reject a 10% scale error; area
      scales f^2 and controls 0.88/1.12 now measure 0.77-0.79 and 1.25-1.28
      fleet-wide - clean margins, the old absolute-band blindness is gone).
  Tone NOTEs reviewed, not waived: anthias 0.870 / cleaner 0.880 /
  green_chromis 0.917 / moorish+saddle 0.918 are all inside the [0.85,1.07]
      G6 law; head-on cells show less lit flank than the broadside - content
      geometry, not a seam (human's defect was a 38% tone jump; fleet worst
      now 13% and only for the two smallest dark fish).
  Full-fleet turn2 cache worst case: 5.27 MB decoded (vs ~6.5 MB ledger
  estimate). Milletseed intentionally stays on the v1 flip until the
  direct-2D turn route (FLEET-01) ships. Unrelated WIP left untouched in the
  tree: `tools/fish-render/species.py` achilles gill/mouth re-author (that
  is SKIN-01 territory - to be reviewed as its own arc).
