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

## Active operational priorities (2026-11-22 re-read; supersedes the 2026-11-19 and 2026-11-15 tables where they differ)

Evidence basis: `docs/CURRENT-STATE.md` status snapshot, `docs/DECISION-LOG.md`
through the 2026-11-22 FISH-ART-07 diagnosis entry, and commits through
`89a9f57`. Device is v0.25.30 with the OOM/budget witness complete (APPROVALS
row 1 closed). The live human-decision queue is `docs/APPROVALS.md`.

| Priority | ID | Tracked in | Description | Status |
|---|---|---|---|---|
| — | ROKU-01 | [Roku runtime](roku-runtime.md#roku-01--mandatory-compilepackageart-preflight-and-safe-deployment) | Mandatory preflight blocks packaging | Done (device witness 11-21) |
| **P0** | REEF-06 / REEF-06a | [Reef and water](reef-and-water.md#reef-06--compose-one-reef-not-a-collage-of-props-top-visual-priority) | One reef, not a collage — CC0 boulder intake for the right wall | In progress (row 19 answered) |
| **P1** | FISH-ART-07 | [Fish art](fish-anatomy-and-art.md#fish-art-07--angelfish-frontal-face-read-cyclops-eye-merge) | Queen angelfish nose-on eye merge | PART-RESOLVED — route (1) yaw cap deployed + witnessed v0.25.31; route (2) sculpt decision on the filmstrips (row 20) |
| **P1** | FISH-ART-05 / FLEET-01 | [Fish art](fish-anatomy-and-art.md#fish-art-05--anatomical-lofts-separate-fins-and-multi-view-pbr-skins), [Palette](fleet-palette-and-species.md) | Direct-2D cutouts for deep-bodied species | In progress (APPROVALS 12) |
| ~~P1~~ | SKIN-01 | [Palette](fleet-palette-and-species.md) | Re-author the 7 waiver species' v2 skins with authored shading depth | Done |
| ~~P1~~ | TURN-03 | [Fish motion](fish-motion.md) | Turn2 fleet arc | Done |
| **P1** | BAKE-04 | [Bake pipeline](bake-pipeline.md#bake-04--generalized-visual-regression-gates-and-review-rig) | Unified blocking pre-flight + standing fleet legend | Done (runner); gate list grows with defects |
| ~~P2~~ | ROKU-02 | [Roku runtime](roku-runtime.md#roku-02--incremental-brightscript-modularization) | Modularize `source/main.brs` | Done |
| ~~P2~~ | ROKU-04 | [Roku runtime](roku-runtime.md#roku-04--simulatorbuild-identity-and-workspaceruntime-safety) | Simulator/build identity and workspace/runtime safety | Done |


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
| FISH-MOVE-01 | M1 | In progress | — | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | In progress — posture re-present RELEASED 11-24 (VERIFY-11); fleet posture batch scheduled | 4 | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress (step 5 closed, 6 deferred; 16 EXECUTED 11-23) | 17 | Swim-gait correctness and species-specific propulsion |
| FISH-MOVE-04 | M3 | Blocked | — | Continuous pseudo-depth and foreground passes |
| FISH-MOVE-05 | M1 | Verification — cruise closed; turn/dash/rest unobserved | — | Left-facing tail beat reads backwards on the v1 fleet |
| FISH-MOVE-06 | M1 | Ready | — | Curved vertebral kinematics for baked turn poses |
| FLEET-01 | M1b | In progress | 12, 15 | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | Done | — | Correct rock dimensions, placement, and contact |
| REEF-02 | M2 | Done (determinism); composition via REEF-05/06 | — | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | In progress | — | Coral/rock material fidelity and soft-life movement |
| REEF-04 | M2 | In progress — palette deltas 2-5 APPROVED 11-24 (V-09), apply queued behind live AB3 rig lane | — | Sand, caustics, shafts, shadows, bubbles, and marine snow |
| REEF-05 | M2 | In progress (one hero per milestone) | — | Layered reef depth, density and detail |
| REEF-06 | M2 | In progress — 06d shipped + witnessed (v0.25.31); 06e-P promoted, rides next package | 19 | Compose one reef, not a collage of props |
| REEF-06a | M2 | Done — CC0 boulder intake shipped v0.25.31 (4 families, CREDITS provenance) | 19 | REEF-06 source slice: fetch + vet closed-exterior boulders |
| REEF-07 | M2 | Verification — substrate PROMOTED 11-24 (floor 4cf87f02, 4-burrow spacing); build 35 witnessed, deploy word = VERIFY-12 | 10 | Whole-floor seabed capture as production substrate |
| BAKE-01 | M0 | Done | — | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done (byte gate added 11-20) | — | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | — | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done (runner); expand as defects are found | — | Generalized visual regression gates and review rig |
| BAKE-05 | M5 | Ready | — | Single-source species metadata & pilot script hygiene |
| ROKU-01 | M0/M5 | Done (gate wired, device witnessed) | 1 | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done (device behavior witness still open) | — | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification | — | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done | — | Simulator/build identity and workspace/runtime safety |
| ROKU-05 | M5 | Done (v0.25.30 device witness) | — | Fish-art byte budget and graceful eviction |
| ROKU-06 | M5 | Ready | — | Structured review hub & depth-bucket water tinting |
| LIB-01 | M4 | Blocked | — | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | Blocked by LIB-01 | — | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | In progress — art + substrate promoted (11-24); runtime promo word open, deploy 35 (V-12) first | 10, 11 | Garden-eel colony without ground-plate artifacts |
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
