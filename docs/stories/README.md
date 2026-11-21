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

## Active operational priorities (2026-11-19 re-pass; supersedes 2026-11-15 table where they differ)

Evidence basis: git log through `083f87a`, `tools/webgl/pilot/REPORT.json`,
`turn2_art_gate.json`, `check_all` 10/10 (2026-11-19), `docs/DECISION-LOG.md`.

| Priority | ID | Tracked in | Description | Status |
|---|---|---|---|---|
| — | ROKU-01 | [Roku runtime](roku-runtime.md#roku-01--mandatory-compilepackageart-preflight-and-safe-deployment) | Mandatory preflight blocks packaging | Done |
| ~~P0~~ | REEF-02 | [Reef and water](reef-and-water.md#reef-02--coherent-layered-reef-composition-and-roku-scenery-bake) | Coherent layered reef composition and Roku scenery bake | Done |
| **P1** | FISH-ART-05 / FLEET-01 | [Fish art](fish-anatomy-and-art.md#fish-art-05--anatomical-lofts-separate-fins-and-multi-view-pbr-skins), [Palette](fleet-palette-and-species.md) | Direct-2D cutouts for deep-bodied species | In progress |
| **P1** | SKIN-01 | [Palette](fleet-palette-and-species.md) | Re-author the 7 waiver species' v2 skins with authored shading depth | Done |
| ~~P1~~ | TURN-03 | [Fish motion](fish-motion.md) | Turn2 fleet arc | Done |
| **P1** | BAKE-04 | [Bake pipeline](bake-pipeline.md#bake-04--generalized-visual-regression-gates-and-review-rig) | Unified blocking pre-flight runner (`tools/check_all.py`) | Done |
| **P2** | ROKU-02 | [Roku runtime](roku-runtime.md#roku-02--incremental-brightscript-modularization) | Modularize `source/main.brs` | Done |
| ~~P2~~ | ROKU-04 | [Roku runtime](roku-runtime.md#roku-04--simulatorbuild-identity-and-workspaceruntime-safety) | Simulator/build identity and workspace/runtime safety | Done |


## Index

| ID | Priority | Status | Story |
|---|---|---|---|
| FISH-ART-01 | M0 | Verification | Canonical asset manifest and per-species orientation |
| FISH-ART-02 | M0 | In progress | Fin attributes, anatomical classification, and shader wiring |
| FISH-ART-03 | M0 | Done | Eliminate holes, dust, clipping, and unintended transparency |
| FISH-ART-04 | M0 | Measured 2026-11-21; remainder priced into APPROVALS row 17 | Canonical puffer orientation and artifact cleanup |
| FISH-ART-05 | M1 | Blocked by M0 | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | In progress | Photo accuracy, coherent materials, and efficient sprite resolution |
| FISH-MOVE-01 | M1 | Done | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | In progress | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress | Swim-gait correctness and species-specific propulsion |
| FISH-MOVE-04 | M3 | Blocked | Continuous pseudo-depth and foreground passes |
| FLEET-01 | M1b | In progress | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | Done | Correct rock dimensions, placement, and contact |
| REEF-02 | M2 | Done | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | In progress | Coral/rock material fidelity and soft-life movement |
| REEF-04 | M2 | In progress | Sand, caustics, shafts, shadows, bubbles, and marine snow |
| REEF-07 | M2 | Blocked | Whole-floor seabed capture as production substrate |
| BAKE-01 | M0 | Done | One canonical transparent-RT bake path |
| BAKE-02 | M0 | In progress | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done | Generalized visual regression gates and review rig |
| ROKU-01 | M0/M5 | Done | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done | Simulator/build identity and workspace/runtime safety |
| LIB-01 | M4 | Blocked | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | Blocked | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Blocked | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M3 | Blocked | Moray, crab, and other bottom-life candidates |

Status legend: Done (evidence per story: `docs/DECISION-LOG.md` + the
story's own status line). Dates, numbers, and clause-level progress live in
the story files and DECISION-LOG, never in this table.

## Review artifacts

Captures generated during active review belong outside the repository unless
they are deliberately selected as small, long-lived references. Intermediate
masters, candidate sheets, logs, and GIFs normally live in the approved local
build/review cache. Production assets carry source and configuration hashes so a
review image can always be tied to the bytes that produced it.
