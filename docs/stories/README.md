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
2026-11-27 promotion/deploy rounds, and commits through `bdb7035`.
Device is **v0.25.41** live + witnessed (2026-11-27: deployed EXTERNALLY from
another computer, locally identity-MATCH-witnessed, sha256 `817156aa…` — external
deploy + local witness, not a new deploy authorization): queen v4 + yaw-cap
retirement + C-bend fleet + school-shadow cap + evolving caustics + depth shadows
+ swaying shafts (v0.25.40 payload) + achilles t04 + Option A Hawaiian reef
backdrop. `VERIFY-23`/`-24`/`-25` are signed, promoted/shipped and closed
(achilles t04 / "sway & breathe" / queen v4), `VERIFY-26` (2D PD eels) was
rejected; the `VERIFY` registry is zero-open. Live human sign-offs
live in the `VERIFY` registry (`tools/review_page.py`, rendered on `/verify.html`).

| Priority | ID | Tracked in | Description | Status |
|---|---|---|---|---|
| **P0** | FISH-MOVE-07 | [Fish motion](fish-motion.md#fish-move-07--eliminate-jaggedpixelly-diagonal-poses-setscalemode1-bilinear-pitch--pyawpose-climb-decoupling) | **IMPLEMENTED 2026-11-28:** diagonal pitch and mid/far downscale now use `SetScaleMode(1)` bilinear filtering; pure vertical climbs no longer trigger `pyawPose` yaw cells | **Implemented — Roku witness pending** |
| **P0** | FISH-MOVE-05 | [Fish motion](fish-motion.md#fish-move-05--left-facing-tail-beat-reads-backwards-whole-strip-flip-reverses-frame-order) | **FIXED & DEPLOYED 2026-11-28:** `pilot_bake.py` whole-strip `FLIP_LEFT_RIGHT` reversed frame order `23..0` on all 18 3D-baked `_l.png` swim sheets; rebuilt all 18 `_l.png` losslessly per-cell (`0..23`), fixed baker, and wired hard per-cell mirror gate into `zip_verify_art.py` + `promote.py` | **DONE (2026-11-28)** |
| **P0** | ROKU-05 / ROKU-06 | [Roku runtime](roku-runtime.md) | Both halves of the 11-24 audit finding are now CLOSED in code: `turn2Art`/`turnArt` budget + eviction leak fixed, and `mid`/`far` depth-bucket water tint applied (`&HECF6FFFF` / `&HD9ECFFFF`, near untouched). Awaiting human verdicts — tint look = `VERIFY-15`, bundled deploy word = `VERIFY-14` | Packaged v0.25.37, verdicts open (no deploy) |
| **P0** | REEF-07 / LIFE-01 | [Reef](reef-and-water.md#reef-07--whole-floor-seabed-capture-as-production-substrate), [Creatures](creatures.md) | Promoted raked-sand floor (DEPLOYED + WITNESSED v0.25.35, `VERIFY-12`) + garden-eel colony promo (the `near.scale` 1.22× upscale is FIXED 11-25: creature art is 1:1 and self-guarded by `creature_scale()` + gate check 4; burrow mark shipped, row corrected to the small cell) | Deployed; flag flip + mark level = `VERIFY-17` (v0.25.39, creatures still parked) |
| **P1** | FISH-ART-07 | [Fish art](fish-anatomy-and-art.md#fish-art-07--angelfish-frontal-face-read-cyclops-eye-merge) | Queen angelfish nose-on face fix — v4 rebuilt from the raw sculpt's own UV/texture PROMOTED on the `VERIFY-25` word; yaw-cap retired | **DONE** (shipped v0.25.40, running on witnessed v0.25.41) |
| **P1** | FISH-ART-08 | [Fish art](fish-anatomy-and-art.md#fish-art-08--eye-stripe-blackening-and-eye-anatomy-preservation) | Dark stripe crosses the eye on some species — eye reads as black, not pupil/ring on tissue; separate from closed FISH-ART-07 | **New — Ready for diagnosis** |
| **P1** | FISH-MOVE-02 | [Fish motion](fish-motion.md#fish-move-02--motion-driven-turns-and-ordinary-course-changes) | Scan-geometry bars re-derived; ±16 rung measured at 1.9 px on the 110 px cell | `VERIFY-18` (adopt bars / drop ±16 / keep ±31) |
| **P1** | FISH-MOVE-08 | [Fish motion](fish-motion.md#fish-move-08--far-fish-occlusion-ceiling-above-the-mid-reef) | Far fish (z 8–13) sink below the opaque `mid_reef` sprite (z 15, manifest y 424) because `spawnFish`'s far-band bottom extension (+6% screen height) lets idle far fish cruise behind it; fix caps the far band bottom at the live `mid_reef` instance y − fish height + 2×scale margin (hide tasks unchanged) | **New — Ready** (cap implemented 2026-11-28, witness pending) |
| **P1** | BAKE-05 | [Bake pipeline](bake-pipeline.md#bake-05--single-source-species-metadata--pilot-script-hygiene) | Dimensions + 23/23 catalog species behavioral emit single-sourced; C9 drift gate wired; archive remainder closed | **DONE** (shipped 2026-11-27) |
| **P2** | FISH-MOVE-06 | [Fish motion](fish-motion.md#fish-move-06--curved-vertebral-kinematics-for-baked-turn-poses) | Opt-in C-bend filmed on yellow t01c1 (snout closed). Flag default off | `VERIFY-19` (bake C-bend or keep rigid) |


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
| FISH-ART-05 | M1 | Snout-closure CLOSED on yellow t01c1 (canyon 0.000); fins/skins still open | 12, 19 | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | In progress | 3, 9 | Photo accuracy, coherent materials, and efficient sprite resolution |
| FISH-ART-07 | M1 | DONE — queen v4 promoted on `VERIFY-25` (2026-11-27), yaw-cap retired; shipped + witnessed v0.25.40, running on v0.25.41 | — | Angelfish frontal face read: "cyclops" eye merge |
| FISH-ART-08 | P1 | New / Ready for diagnosis | — | Eye-stripe blackening and eye anatomy preservation |
| FISH-ART-09 | P1 | New / Ready for diagnosis | — | flame_angel caudal fin reads as a brown blob |
| FISH-ART-10 | P1 | New / Ready for diagnosis | — | Fleet eye-readability gate and per-species face classes |
| FISH-MOVE-01 | M1 | Done (19-species turn2 fleet shipped via TURN-03; <=3.8 px seam held) | — | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | Bars re-derived on scan geometry; ±16 measured, not yet adopted | 8, 18 | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress (step 5 closed, 6 deferred; 16 EXECUTED 11-23) | 17 | Swim-gait correctness and species-specific propulsion |
| FISH-MOVE-04 | M3 | Blocked | — | Continuous pseudo-depth and foreground passes |
| FISH-MOVE-05 | M0/M1 | **DONE 2026-11-28** (all 18 3D `_l.png` rebuilt per-cell `0..23` losslessly; `pilot_bake.py` + `zip_verify_art.py` + `promote.py` locked to per-cell mirror) | — | Left-facing tail beat reads backwards (whole-strip flip reverses frame order) |
| FISH-MOVE-06 | M1 | Prototype filmed, opt-in flag default off (`VERIFY-19`) | 19 | Curved vertebral kinematics for baked turn poses |
| FISH-MOVE-07 | P0 (M1) | **Ready — NEW 2026-11-28** (`tmpReg.SetScaleMode(1)` bilinear smoothing for `±8°`/`±15°` `DrawRotatedObject` pitch + decouple `>18°` vertical climbs from `pyawPose`) | — | Eliminate jagged/pixelly diagonal poses |
| FISH-MOVE-08 | P1 | New / Ready — far-fish occlusion ceiling above `mid_reef` implemented 2026-11-28 (band cap read live from `ctx.sceneItems`; z 13 hide tasks unchanged) | — | Far-fish occlusion ceiling above the mid reef |
| FLEET-01 | M1b | In progress (24 species live; spotfin + maomao shipped) | 12, 15 | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | Done | — | Correct rock dimensions, placement, and contact |
| REEF-02 | M2 | Done (determinism); composition via REEF-05/06 | — | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | In progress | — | Coral/rock material fidelity and soft-life movement |
| REEF-04 | M2 | Translation DEPLOYED — studio palette 2-5 APPLIED+WITNESSED 11-24 (V-09); evolving caustics + school-shadow cap + depth-skewed shadows + swaying shafts signed (V-20/21/22/24), shipped in v0.25.40 and running on witnessed v0.25.41. Remaining: on-device witness of the motion clauses + bubbles/marine-snow Roku clause | — | Sand, caustics, shafts, shadows, bubbles, and marine snow |
| REEF-05 | M2 | In progress (one hero per milestone) | — | Layered reef depth, density and detail |
| REEF-06 | M2 | In progress — 06d (v0.25.31) + 06e-P (v0.25.32) shipped; floor superseded by REEF-07 in build 35 | 19 | Compose one reef, not a collage of props |
| REEF-06a | M2 | Done — CC0 boulder intake shipped v0.25.31 (4 families, CREDITS provenance) | 19 | REEF-06 source slice: fetch + vet closed-exterior boulders |
| REEF-07 | M2 | DEPLOYED + WITNESSED 2026-11-24 in v0.25.35 (floor 4cf87f02, 4-burrow spacing; `VERIFY-12` word) | 10 | Whole-floor seabed capture as production substrate |
| REEF-08 | M3 | New / Ready for diagnosis | — | Plant and foliage motion quality |
| BAKE-01 | M0 | Done | — | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done (byte gate added 11-20; deterministic zip 11-24) | — | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | — | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done (runner); expand as defects are found | — | Generalized visual regression gates and review rig |
| BAKE-05 | M5 | Done (2026-11-27) — dimensions + 23/23 catalog species behavioral emit single-sourced; C9 drift gate wired; pilot archive hygiene complete | — | Single-source species metadata & pilot script hygiene |
| ROKU-01 | M0/M5 | Done (gate wired, device witnessed) | 1 | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done (device witnessed v0.25.30–34; main.brs 4624->2327 lines) | — | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification | — | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done | — | Simulator/build identity and workspace/runtime safety |
| ROKU-05 | M5 | REOPENED 2026-11-28 (v0.25.43 console witness: live fish art 50,163 KiB = ~10.1 MiB over the 40 MiB law on a normal daytime run; graceful eviction is now the normal state and drops hawaiian_sergeant — verdict `VERIFY-30` open) | 30 | Fish-art byte budget and graceful eviction |
| ROKU-06 | M5 | In progress — half-1 structured hub shipped (029c630); half-2 depth tint APPLIED 2026-11-24 (mid/far, near = control), packaged v0.25.37, verdict `VERIFY-15` open | 15 | Structured review hub & depth-bucket water tinting |
| LIB-01 | M4 | Active — measurement gate PASSED 2026-11-27: 24 species / 155 assets, 7 low / 14 med / 3 high, top-7 27.38 MiB vs 40 MiB (31.5% headroom); `lib_manifest_build` and `ram_budget_audit` wired into `check_all.py` | — | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | Active — Range-resume + SHA-256 + fallback harness landed in `lib_downloader_sim.py` and wired into `check_all.py` | — | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Code complete in v0.25.39, flag still false — art 1:1 + burrow mark implemented and flag-on witnessed in /tmp (4 anchors, 457 KiB, zero failures); the flag word + mark level are `VERIFY-17` | 10, 11 | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M2 | Rejected 2026-11-28 — moray crevice proof V-27 ruled reject; no runtime promo; creatures stay parked | 14 | Moray, crab, and other bottom-life candidates |
| REL-01 | M6 | Done (2026-12-01) — scripts archived, `roku_config.py` env config + `repo_hygiene.py --selftest` wired; remote branch prune closed MOOT (row 18) | — | Repository hygiene, script consolidation, and config sanitization |
| REL-02 | M4/M6 | In progress (2026-12-01) — `package.py --store` (`3.39 MB <= 3.9 MB`) + `cachefs:/` resolver + offline `brs-node` boot PASS; hardware `S3b-dev` witness & HTTPS CDN remain | 34 | Roku Store `<= 4.0 MB` starter package & CDN library integration |
| REL-03 | M6 | Ready | — | Roku Screensaver certification, Static Analysis & release telemetry gate |
| REL-04 | M6 | Ready | — | User settings UI (`RunScreenSaverSettings`) & on-TV credits |
| REL-05 | M6 | Ready | — | Channel Store branding, splash screens, and store listing assets |
| REL-06 | M6 | Done (2026-12-01) — `provenance_audit.py --selftest` wired in `check_all`, `LICENSE` + `NOTICE.md` + `docs/PRIVACY.md` committed | — | Legal, provenance, clean-room, and privacy policy audit |
| REL-07 | M6 | Blocked on `REL-01`..`REL-06` + open `VERIFY` words | — | Final defect closure, `genkey` `.pkg` signing, 24h RC soak & v1.0 launch |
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
