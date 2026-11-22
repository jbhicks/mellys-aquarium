# Bottom-life and creature stories

Goal: additional life increases the sense of place without introducing lower-
quality art or unrelated behavior. No placeholder sheets are enabled merely to
close a feature checkbox.

## LIFE-01 — Garden-eel colony without ground-plate artifacts

**Priority/status:** M3 / Art lane PROMOTED 2026-11-21: PD lateral cut out,
lofted, filmed (peek/sway/retract/hidden) and gated to
`images/creatures/garden_eel_{r,l}.png` + contract row 71x206 (DECISION-LOG
2026-11-21). **Display-size verdict CLOSED 2026-11-22 (human batch: ACCEPT,
APPROVALS row 11).** Remaining: substrate/burrow-contact clause (REEF-07
browser re-capture, human — deferred 11-22) + the runtime row;
`creaturesEnabled()` stays false until both land.
SOURCE INTAKE 2026-11-20: two CC BY 2.0 *H. hassi* refs adopted into
`tools/creatures-photo/ref/` (pigment law + colony-behavior law, grades
measured, CREDITS written). Blocker narrowed to: one clean bake-safe LATERAL
subject (legal pool holds only BY-SA laterals + a different-species PD) and
the substrate clause. DECISION-LOG 2026-11-20.

### Current evidence

The existing procedural eel art paints a flat rectangular sand-colored plate
and failed review. `creaturesEnabled()` is correctly false. The behavior state
machine exists, but art, burrow contact, and substrate integration are not
ready.

### Implementation shape

- Use a legally sourced, isolated garden-eel reference with provenance. Build a
  closed, appropriately thin 3D body rather than inflating a cluttered photo.
- Film peek/sway/retract/hidden states through the canonical transparent pipeline.
  Hidden frames contain no opaque sand plate; burrow shadow/contact is a separate
  substrate-aware element.
- Place colonies at measured sand anchors from the reef manifest. Keep bases
  fixed and bend the body with current; retract on nearby threats.
- Apply the same alpha, hole, clipping, facing, loop, tone, and composite review
  standards as fish. Share art across the colony and verify memory.

### Acceptance

No ground plate, wisp, malformed loft, sliding base, or visible sprite boundary.
Eels emerge/sway/retract naturally from real sand holes and remain convincing at
Roku display size before the feature is enabled.

## LIFE-02 — Moray, crab, and other bottom-life candidates

**Priority/status:** M2 / moray art **ACCEPTED 2026-11-22 (human batch,
APPROVALS row 14)** — next slice: `images/creatures/` promo bytes + runtime row
(main.brs territory — sequenced after the fleet slot frees) + crevice substrate
anchor (row-10-class, gated with the eel).
SOURCE INTAKE 2026-11-20: giant moray *Gymnothorax eurostus* PD reference
adopted (NOAA Meadows, anatomy+pigment law measured, CREDITS written); the
crab lane closed at source — zero bake-safe Hawaiian crab files on Commons
(pool is BY-SA or wrong-ocean *O. quadrata*), unlock = human-browser
iNaturalist sweep. DECISION-LOG 2026-11-20.
ART ROUND moray (2026-11-21): PD lateral -> traced-polygon matte -> eel
straightener (rotation parameterized, eel bytes unchanged) -> loft GLB ->
horizontal fixed-crevice film rig (eel law rotated 90deg: crease chord is a
fixed canvas column; f0 peek / f1,f2 sway pair / f3 EMPTY per ground-plate
law; tail enters the crevice, never painted). Own-teeth jaw verified at zoom;
gold-speckle family measured alive; fish_gate moray ALL GREEN; sheet gates
ALL OK (cell 185x136, contact sheet `shots/LIFE02-moray-sheet_r.png`, hub
card "moray-sheet"). Candidate bytes in `tools/webgl/pilot/`; promotion
(device art + runtime row) is the next gate, REEF-07-class crevice anchor
stays a pending clause. DECISION-LOG 2026-11-21.

### Implementation shape

- Source or author species-correct geometry and texture before enabling behavior.
  A generic fish loft is not an acceptable moray or crab pipeline.
- Moray: model a head/body that emerges from a measured crevice, with breathing
  and mouth motion; increase nocturnal activity without teleporting between holes.
- Crab/hermit crab: articulated legs/claws, a slow substrate-following gait,
  plausible turning, and contact with the sand.
- Evaluate slow bottom life such as cucumbers/starfish only after the core reef
  and creature pipeline are stable.
- Reuse the library manifest, lazy art loading, integrity gates, and device soak.

### Acceptance

Each animal is recognizably the intended species, attached to a real surface,
and moves with anatomically appropriate parts. No blob, flat placeholder, ground
plate, disconnected floating body, or behavior enabled before art approval.

## Deferred variety

Cuttlefish, seahorses, baitfish balls, additional visitors, and large easter-egg
catalogs remain deferred until the core fish, motion, reef, and runtime milestones
are consistently green. The retired octopus and shark stay parked unless the
owner explicitly reprioritizes them.
