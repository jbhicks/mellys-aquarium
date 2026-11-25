# Planned work index

These documents contain implementation-ready stories for the active roadmap.
They are planning artifacts owned by the orchestrator. Implementation agents
receive one scoped assignment at a time and report evidence back for review.

## Status meanings

- **In progress:** implementation or verification is actively assigned.
- **Ready:** scope and acceptance are clear; dependencies are satisfied.
- **Blocked:** a named dependency or missing source asset prevents work.
- **Verification:** an existing fix needs a measured soak/A-B; do not rewrite it
  merely because the original incident is old.
- **Deferred:** deliberately outside the current fidelity push.

A checked box means the corresponding evidence exists and has been reviewed,
not merely that code was written.

## Required story fields

Each story identifies its goal, current evidence, implementation shape,
dependencies, regression coverage, and acceptance criteria. Exact filenames and
line numbers are starting points, not immutable references.

Every visual story must include still and motion evidence from the current
pipeline. Every defect found in one fish should prompt a fleet-wide check before
a species-specific exception is considered.

## Active operational priorities (2026-11-24 audit; supersedes 2026-11-22)

Evidence basis: `docs/CURRENT-STATE.md`, `docs/DECISION-LOG.md` through the
2026-11-24 verdict/palette/hygiene rounds, and commits through `d11da18`.
Device is **v0.25.35** live + runtime-witnessed (`1342dd46`, `VERIFY-12` executed
2026-11-24); **v0.25.39** — the same bundled candidate (ROKU-05 turn-art
budget/eviction fix + ROKU-06 depth-bucket tint) plus the LIFE-01 creature fix
(eel art 1:1 + burrow mark, flag still false) — deterministic-packaged (`ad2395ef`,
18,186,580 B) with `VERIFY-14` (deploy word), `VERIFY-15` (tint look) and
`VERIFY-17` (eels on? mark strength?) open. 37 → 38 → 39 are renumberings forced by
shipped-byte changes, never re-labels; the tint and memory bytes never changed. Live human sign-offs
live in the `VERIFY` registry (`tools/review_page.py`, rendered on `/verify.html`).

| Priority | ID | Tracked in | Description | Status |
|---|---|---|---|---|
| **P0** | ROKU-05 / ROKU-06 | [Roku runtime](roku-runtime.md) | Both halves of the 11-24 audit finding are now CLOSED in code: `turn2Art`/`turnArt` budget + eviction leak fixed, and `mid`/`far` depth-bucket water tint applied (`&HECF6FFFF` / `&HD9ECFFFF`, near untouched). Awaiting human verdicts — tint look = `VERIFY-15`, bundled deploy word = `VERIFY-14` | Packaged v0.25.37, verdicts open (no deploy) |
| **P0** | REEF-07 / LIFE-01 | [Reef](reef-and-water.md#reef-07--whole-floor-seabed-capture-as-production-substrate), [Creatures](creatures.md) | Promoted raked-sand floor (DEPLOYED + WITNESSED v0.25.35, `VERIFY-12`) + garden-eel colony promo (the `near.scale` 1.22× upscale is FIXED 11-25: creature art is 1:1 and self-guarded by `creature_scale()` + gate check 4; burrow mark shipped, row corrected to the small cell) | Deployed; flag flip + mark level = `VERIFY-17` (v0.25.39, creatures still parked) |
| **P1** | FISH-ART-07 | [Fish art](fish-anatomy-and-art.md#fish-art-07--angelfish-frontal-face-read-cyclops-eye-merge) | Queen angelfish nose-on face fix on v0.25.34 -> 1-line yaw-cap retirement | Verification (`VERIFY-13` TV eyeball open) |
| **P1** | FISH-MOVE-02 | [Fish motion](fish-motion.md#fish-move-02--motion-driven-turns-and-ordinary-course-changes) | Scan-tang posture batch (bar-law pick + `roCompositor` VRAM/pitch architecture) | In progress (`VERIFY-11` RELEASED 11-24) |
| **P1** | BAKE-05 | [Bake pipeline](bake-pipeline.md#bake-05--single-source-species-metadata--pilot-script-hygiene) | Dimensions single-sourced 2026-11-24 (manifest -> `fish_art_table.brs` + `swim.FRAME` + `make_sheets.TARGET_W`, C8 drift law, 12 stale FRAME values corrected); behavioural metadata (studio/catalog/gait/sculpt tuning) still hand-kept | Half-1 dimensions DONE; behavioural half = separate plan-gated slice |
| **P2** | FISH-MOVE-06 | [Fish motion](fish-motion.md#fish-move-06--curved-vertebral-kinematics-for-baked-turn-poses) | Analytic C-bend spine kinematics in the WebGL `turn2` rig (spec fixed 11-24) | Ready (gated on FISH-ART-05 snout volume) |


## Index

The `Approval` column is the current `docs/APPROVALS.md` row; `—` means no
human decision is queued. Statuses here mirror each story's own status line —
change both in the same commit.

| ID | Priority | Status | Approval | Story |
|---|---|---|---|---|
| FISH-ART-01 | M0 | Done (device witness 11-20) | — | Canonical asset manifest and per-species orientation |
| FISH-ART-02 | M0 | Verification (clauses closed; motion witness next) | — | Fin attributes, anatomical classification, and shader wiring |
| FISH-ART-03 | M0 | In progress (fleet re-stamp 11-20) | — | Eliminate holes, dust, clipping, and unintended transparency |
| FISH-ART-04 | M0 | In progress — artifact clause priced | 17 | Canonical puffer orientation and artifact cleanup |
| FISH-ART-05 | M1 | Ready (M0 closed; route via row 12) | 12 | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | In progress | 3, 9 | Photo accuracy, coherent materials, and efficient sprite resolution |
| FISH-ART-07 | M1 | PART-RESOLVED — face-fix promoted + deployed+witnessed v0.25.34 (11-24); TV cyclops read -> yaw-cap retirement (slice pre-planned) | 20 | Angelfish frontal face read: "cyclops" eye merge |
| FISH-MOVE-01 | M1 | Done (19-species turn2 fleet shipped via TURN-03; <=3.8 px seam held) | — | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | In progress — posture re-present RELEASED 11-24 (VERIFY-11); bar-law + VRAM/pitch architecture next | 8 | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress (step 5 closed, 6 deferred; 16 EXECUTED 11-23) | 17 | Swim-gait correctness and species-specific propulsion |
| FISH-MOVE-04 | M3 | Blocked | — | Continuous pseudo-depth and foreground passes |
| FISH-MOVE-05 | M1 | Done (TV witness PASS 11-23, VERIFY-01) | — | Left-facing tail beat reads backwards on the v1 fleet |
| FISH-MOVE-06 | M1 | Ready (spec fixed 11-24: WebGL turn2 rig) | — | Curved vertebral kinematics for baked turn poses |
| FLEET-01 | M1b | In progress (24 species live; spotfin + maomao shipped) | 12, 15 | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | Done | — | Correct rock dimensions, placement, and contact |
| REEF-02 | M2 | Done (determinism); composition via REEF-05/06 | — | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | In progress | — | Coral/rock material fidelity and soft-life movement |
| REEF-04 | M2 | In progress — studio palette 2-5 APPLIED+WITNESSED 11-24 (V-09); Roku caustic/shadow translation open | — | Sand, caustics, shafts, shadows, bubbles, and marine snow |
| REEF-05 | M2 | In progress (one hero per milestone) | — | Layered reef depth, density and detail |
| REEF-06 | M2 | In progress — 06d (v0.25.31) + 06e-P (v0.25.32) shipped; floor superseded by REEF-07 in build 35 | 19 | Compose one reef, not a collage of props |
| REEF-06a | M2 | Done — CC0 boulder intake shipped v0.25.31 (4 families, CREDITS provenance) | 19 | REEF-06 source slice: fetch + vet closed-exterior boulders |
| REEF-07 | M2 | DEPLOYED + WITNESSED 2026-11-24 in v0.25.35 (floor 4cf87f02, 4-burrow spacing; `VERIFY-12` word) | 10 | Whole-floor seabed capture as production substrate |
| BAKE-01 | M0 | Done | — | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done (byte gate added 11-20; deterministic zip 11-24) | — | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | — | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done (runner); expand as defects are found | — | Generalized visual regression gates and review rig |
| BAKE-05 | M5 | In progress — half-2 pilot archive shipped (fdea4b4); half-1 **dimensions** emitted + C8-gated 2026-11-24 (JS/`fish_cfg` measured as non-dimension/circular — see story) | — | Single-source species metadata & pilot script hygiene |
| ROKU-01 | M0/M5 | Done (gate wired, device witnessed) | 1 | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done (device witnessed v0.25.30–34; main.brs 4624->2327 lines) | — | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification | — | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done | — | Simulator/build identity and workspace/runtime safety |
| ROKU-05 | M5 | Done (v0.25.30 witness; turn2Art eviction/budget follow-up flagged 11-24, CLOSED 2026-11-24: turn art counted in `artBudgetBytes()` and evicted in `dropArtSet()`) | — | Fish-art byte budget and graceful eviction |
| ROKU-06 | M5 | In progress — half-1 structured hub shipped (029c630); half-2 depth tint APPLIED 2026-11-24 (mid/far, near = control), packaged v0.25.37, verdict `VERIFY-15` open | 15 | Structured review hub & depth-bucket water tinting |
| LIB-01 | M4 | Blocked | — | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | Blocked by LIB-01 | — | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Code complete in v0.25.39, flag still false — art 1:1 + burrow mark implemented and flag-on witnessed in /tmp (4 anchors, 457 KiB, zero failures); the flag word + mark level are `VERIFY-17` | 10, 11 | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M2 | In progress — art candidate, promotion + crevice anchor open | 14 | Moray, crab, and other bottom-life candidates |
| SKIN-01 | M1 | Done (2026-11-19) | — | Authored shading depth for the 7 waiver species (closed stub) |
| TURN-03 | M1 | Done (2026-11-19) | — | Turn2 fleet arc (closed stub) |

Status legend: Done (evidence per story: `docs/DECISION-LOG.md` + the
story's own status line). Dates, numbers, and clause-level progress live in
the story files and DECISION-LOG, never in this table.

## Review artifacts

Captures generated during active review belong outside the repository unless
they are deliberately selected as small, long-lived references. Intermediate
masters, candidate sheets, logs, and GIFs normally live in the approved local
build/review cache. Production assets carry source and configuration hashes so a
review image can always be tied to the bytes that produced it.
