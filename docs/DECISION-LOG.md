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
