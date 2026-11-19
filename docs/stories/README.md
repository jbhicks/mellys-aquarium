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
| — | ROKU-01 | [Roku runtime](roku-runtime.md#roku-01--mandatory-compilepackageart-preflight-and-safe-deployment) | Merge `feat/fish-integrity-milestone` (`--ff-only`) | **DONE** — branch 0 commits ahead of main (2026-11-19); preflight gate lives in `package.py` and blocks packaging |
| ~~P0~~ | REEF-02 | [Reef and water](reef-and-water.md#reef-02--coherent-layered-reef-composition-and-roku-scenery-bake) | Determinism clause **measured green 2026-11-19**: `determinism_check` reproduces shipped `mid_reef.png` at 0 px / max delta 0; lobe hero promoted (`821e2c4` + REEF-05 `a92d880`); plant cutouts shipped; `reef-anchors` in check_all. Residual acceptance is art-taste + device witness (gated separately) | **DONE** |
| **P1** | FISH-ART-05 / FLEET-01 | [Fish art](fish-anatomy-and-art.md#fish-art-05--anatomical-lofts-separate-fins-and-multi-view-pbr-skins), [Palette](fleet-palette-and-species.md) | Direct-2D cutouts for deep-bodied species — **milletseed, spotfin, pyramid butterflyfish, flame angelfish + clown wrasse DONE 2026-11-19** (photo art through the unmodified fleet gate, roster 23; red census 1.9->3.9%, magenta/pink 1.6->2.6% — 5% target still open, more candidates needed; clown bakes ungraded, pigment keep waived with gate-baseline evidence) | In progress |
| **P1** | SKIN-01 (new, 2026-11-19) | [Palette](fleet-palette-and-species.md) | Re-author the 7 waiver species' v2 skins with authored shading depth — **DONE 2026-11-19**: all 7 gate-GREEN via `shade_ink` bake grade (front-lower wedge + dark-ink depth, gate-calibrated per species, turn2 parity); fleet pigment gate 22/22, zero waivers | Done 2026-11-19 |
| ~~P1~~ | TURN-03 | [Fish motion](fish-motion.md) | Turn2 fleet arc: **DONE 2026-11-19** - 19-species grade-matched turns shipped (gate 140/0, runtime arc witness, legend reviewed); the milletseed direct-2D turn lives on inside FLEET-01 | **DONE** |
| **P1** | BAKE-04 | [Bake pipeline](bake-pipeline.md#bake-04--generalized-visual-regression-gates-and-review-rig) | Unified blocking pre-flight runner (`tools/check_all.py`) | **DONE** — landed and green; generalized gates now extended to sheet-holes/pigment/fleet legend |
| **P2** | ROKU-02 | [Roku runtime](roku-runtime.md#roku-02--incremental-brightscript-modularization) | Modularize `source/main.brs` | **DONE** — catalog/diagnostics/environment/behaviors extracted (ROADMAP §4 note 2026-11-15) |
| ~~P2~~ | ROKU-04 | [Roku runtime](roku-runtime.md#roku-04--simulatorbuild-identity-and-workspaceruntime-safety) | `--witness` polling already in `deploy_roku.py`; capture provenance now enforced: serve/shot/sim servers log checkout@sha + dirty + served-zip sha256 (live-boot witnessed) | **DONE** |


## Index

| ID | Priority | Status | Story |
|---|---|---|---|
| FISH-ART-01 | M0 | Ready | Canonical asset manifest and per-species orientation |
| FISH-ART-02 | M0 | In progress | Fin attributes, anatomical classification, and shader wiring |
| FISH-ART-03 | M0 | Done 2026-11-19 (40/40 holes both laws; fleet legend + 24-frame motion strip soak PASS) | Eliminate holes, dust, clipping, and unintended transparency |
| FISH-ART-04 | M0 | In progress | Canonical puffer orientation and artifact cleanup |
| FISH-ART-05 | M1 | Blocked by M0 | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | In progress | Photo accuracy, coherent materials, and efficient sprite resolution — tier-detail clause **measured clean 2026-11-19** (all 22 species at true near/mid/far composite sizes: identity ink reads at every tier, trim candidate waste is the gated animation envelope; DECISION-LOG); remainder: renderer tone chain (emissive share, de-lit albedo) — plan-gated batch |
| FISH-MOVE-01 | M1 | Done 2026-11-19 (turn2 fleet arc shipped, gate 140/0 + runtime witness) | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | Ready | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress | Swim-gait correctness and species-specific propulsion — fleet gait **diagnosis DONE 2026-11-19** (all 23 species whip-COM tail-ward incl. mandarin at strict mask; DECISION-LOG); remaining: stroke effort, caudal articulation/normals, swim↔turn phase snap |
| FISH-MOVE-04 | M3 | Blocked by pose/runtime spikes | Continuous pseudo-depth and foreground passes |
| FLEET-01 | M1b | In progress 2026-11-19 (milletseed+spotfin+pyramid+flame done, >=3 small colourful MET; magenta/pink census gap next) | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | DONE | Correct rock dimensions, placement, and contact — option B shipped 2026-11-19: plan clamped 1.6x height (2210→293 u² ground, 62→3 overlap pairs, heights unchanged); integration/silhouette probes re-run before/after (fusing 56→17, underFloor 4→1, seam held n1/4px, floating 0); one new interpenetration found and fixed (rock −23.4 / coral −25.9), see DECISION-LOG |
| REEF-02 | M2 | Done 2026-11-19 (determinism_check 0px on shipped bytes; lobe hero promoted; anchors gate live) | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | In progress | Coral/rock material fidelity and soft-life movement — soft-life clause **DONE 2026-11-19** (stalk-anchored vertex sway, measured; DECISION-LOG); remainder: scan de-lighting + hero-asset fidelity (art-class batches) |
| REEF-04 | M2 | In progress | Sand, caustics, shafts, shadows, bubbles, and marine snow — sand repetition clause **measured satisfied 2026-11-19** (seamless 512px tile, no lattice peak, eye-confirmed); caustics/shafts/shadows green per BOARD 2026-11-18; remainder: caustics variant + specular audit rows on BOARD |
| BAKE-01 | M0 | Done 2026-11-19 (pilot_bake + committed fleet runners = one path) | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done 2026-11-19 (provenance + REPORT ledgers, boost recorded) | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done 2026-11-19 (manifest `tools/artifacts.json`, .gitignore BAKE-03 block, README+AGENTS docs; tooling consolidation deferred by the story's own condition) | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done 2026-11-19 (check_all green; gates extended) | Generalized visual regression gates and review rig |
| ROKU-01 | M0/M5 | Done 2026-11-19 (branch ff-merged, preflight blocks package) | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done 2026-11-19 (catalog/diagnostics/environment/behaviors extracted) | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done 2026-11-19 (--witness shipped; capture identity wired) | Simulator/build identity and workspace/runtime safety |
| LIB-01 | M4 | Blocked by representative pose set | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | Blocked by LIB-01 | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Blocked by source art | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M3 | Blocked by source art/reef anchors | Moray, crab, and other bottom-life candidates |

## Review artifacts

Captures generated during active review belong outside the repository unless
they are deliberately selected as small, long-lived references. Intermediate
masters, candidate sheets, logs, and GIFs normally live in the approved local
build/review cache. Production assets carry source and configuration hashes so a
review image can always be tied to the bytes that produced it.
