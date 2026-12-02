# Bottom-life and creature stories

Goal: additional life increases the sense of place without introducing lower-
quality art or unrelated behavior. No placeholder sheets are enabled merely to
close a feature checkbox.

## LIFE-01 — Garden-eel colony without ground-plate artifacts

**Priority/status:** M3 / **Parked by human verdict** — code & burrow-mark runtime
shipped parked in v0.25.39 (`creaturesEnabled()` false); **`VERIFY-17` signed 2026-11-26
("keep parked", `55e9c9d`, `APPROVALS` row 25)** and **`VERIFY-26` (round-2 direct-2D PD
eel candidate) rejected 2026-11-27 (`4920053`)**. No runtime enablement is queued; parked
state is enforced by `tools/creature_gate.py` in `check_all.py`.
*(Historical trail: art lane promoted 2026-11-21 to `images/creatures/garden_eel_{r,l}.png`
71×206; display-size verdict closed 2026-11-22 `APPROVALS` row 11; substrate promoted
2026-11-24 `VERIFY-10` / deployed v0.25.35 `VERIFY-12`.)*
> **RUNTIME ROW RE-DISPATCHED 2026-11-23:** LIFE-RUNTIME-PARK passed its plan
> gate 2026-11-22 (DECISION-LOG: 7 rulings — generated `images/creatures/
> manifest.json` placement via new `creature_anchors.py` importing (never
> editing) `reef_anchors.py`; hardcoded `creatureHoles` DELETED outright —
> 3 of the 5 legacy coords measured INSIDE the deployed fg rock; shared art
> set implemented — measured 6x per-instance memory error, 3.49 MiB -> 581 KiB
> worst case; eels retract at night; per-anchor facing; sim-only debug-variant
> witness + release-build grep guard; `creaturesEnabled()` stays false — the
> row-10 substrate clause is untouched). **SHIPPED (`K-orch-life`, 2026-11-23):**
> `tools/fish-render/scenery/creature_anchors.py` + generated
> `images/creatures/manifest.json`, `creatureHoles` deleted, shared art set +
> night retraction live in `source/main.brs:1594-1645` and
> `source/fish_behavior.brs:1627`. **SUBSTRATE PROMOTED 2026-11-24 (`VERIFY-10`,
> `114750b`):** raking-grain floor + 4-burrow colony spacing in build 35
> (`VERIFY-12` DEPLOYED + WITNESSED in v0.25.35, 2026-11-24). Audit catch before `LIFE-RUNTIME-PROMO`:
> `source/main.brs` `artSetForCreature()` applied
> `depthBuckets.near.scale` (`1.22`) to creatures — and the audit's own line
> refs had rotted (it cited `:1658,1669-1672`; the live lines were `1689` and
> `1700-1702`). **FIXED 2026-11-25 (`f301aed`):** creature art is 1:1 with the
> shipped sheet (`bm = raw`; the `scaledSheet` branch is gone from that function).
> Fish ignore `near.scale` for authored pixels at `main.brs:239-241`, and now
> creatures do too. The law is self-guarding: `creature_anchors.py`
> `creature_scale()` parses `artSetForCreature` and aborts if a bucket scale
> reappears (the `yaw_laws` pattern), and `creature_gate.py` check 4 convicts it —
> both judge code, not comments. Shared art set 682 KiB → 457 KiB, read off the
> runtime's own boot line.
>
> **PROMO SLICE + VERDICTS CLOSED (2026-11-25 – 2026-11-27):** the burrow mark (plan
> option (i)) shipped parked in v0.25.39 on the small cell (the big cell could not fit
> the 162 px burrow spacing; DECISION-LOG 2026-11-25, evidence `tools/webgl/shots/LIFE01/`).
> **`VERIFY-17` signed 2026-11-26 (`55e9c9d`, `APPROVALS` row 25):** human ruled
> **"keep parked"** — `creaturesEnabled()` stays `false` (guarded by `tools/creature_gate.py`).
> **`VERIFY-26` rejected 2026-11-27 (`4920053`):** round-2 direct-2D PD-pigment eel
> candidate shelved; garden eels stay parked with no runtime promotion scheduled.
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

**Priority/status:** M2 / **Rejected & parked (2026-11-28, `V-27` reject; crab blocked at
source)** — moray art was **ACCEPTED 2026-11-22 (human batch,
APPROVALS row 14)** and split by plan gate into **LIFE-RUNTIME-PARK**
(code + gates, eel-only data; re-dispatched 2026-11-23 as BOARD row K after the
crash audit proved the 11-22 lane landed zero bytes) then **LIFE-RUNTIME-PROMO**
(moray bytes + catalog row + manifest_build prose together, gated on the
fleet lane releasing package territory — zip-collision law; no moray catalog
row before its bytes, else the new contract gate goes stale-red, which is the
gate working). The `crevice` anchor role stays EMPTY-EMITTING until a
REEF-07-class crevice exists, so the moray ships dark and inert; its
nocturnal night-inversion question is deferred with that clause.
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

**2026-11-28 verdict — moray crevice proof REJECTED.** The human ruled
`V-27: reject` for the pilot-derived crevice-anchor proof
(`tools/webgl/pilot/LIFE02-crevice-anchors.json`, evidence
`tools/webgl/shots/LIFE02-ANCHOR/moray-crevice-f0f1.png`): no LIFE-RUNTIME-PROMO
is scheduled, no moray catalog/manifest/runtime row is permitted from this
candidate, and runtime creatures remain parked (`creaturesEnabled()` false).
The generator/diagnostic code and rejected pilot data stay in-tree as evidence
for any future, separately planned crevice substrate arc; they do not enable TV
behavior. Eel verdict V-17 remains keep-parked.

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
