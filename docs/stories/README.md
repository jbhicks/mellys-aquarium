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

## Active operational priorities (2026-12-02 sync; supersedes 2026-11-24)

Evidence basis: `docs/CURRENT-STATE.md`, `docs/APPROVALS.md`, `docs/DECISION-LOG.md`,
and `main` through `5559260` (2026-12-02).
Device is **v0.25.44** live + witnessed (2026-11-29, md5 `2b998ad6` MATCH — carries
`REEF-04` marine snow `V-31`, `ROKU-YC1` yaw-cap, and dormant `LIB-02-S3b` spike on top
of `v0.25.43` bilinear pitch + far-fish ceiling `V-29` and `v0.25.42` bubbles `V-28`).
**Build 45 (`v0.25.45`)** — carrying the signed `V-38` lossless F12 12-cell swim fleet
(48/48 sheets byte-exact lineage + fleet legend rebuilt in `5559260`) and `V-36`
multi-retire to ≤ 37 MiB — is packaged (`dist/aquarium.zip` md5 `5ed73bc5…`, 13,521,834 B)
and gate-green (`check_all --full` 34/0 on `9af887b`), **hardware-blocked** on enabling
developer mode on Bedroom Roku `3820R2` (`.244`, `APPROVALS` row 49; `3830R` `.158` is
off-LAN). Live human sign-offs live in the `VERIFY` registry (`tools/review_page.py`,
rendered on `/verify.html`): **`VERIFY-44`** (eye-law diagnosis, `APPROVALS` row 51) is
the sole open verdict; `V-01`..`V-43` are signed and cleared.

| Priority | ID | Tracked in | Description | Status |
|---|---|---|---|---|
| **P0** | ROKU-05 / ROKU-03 | [Roku runtime](roku-runtime.md) | `V-30` (40 MiB law stands), `V-36` (multi-retire ≤ 37 MiB), and `V-38` (lossless F12 12-cell swim fleet, 48/48 byte-exact) signed & implemented on `main`; 18.3 h `v0.25.43/44` soak clean (0 errors) | **Staged in `v0.25.45` — hardware deploy/soak blocked on `.244` dev mode (`APPROVALS` row 49)** |
| **P0** | FISH-ART-08 / FISH-ART-10 | [Fish art](fish-anatomy-and-art.md#fish-art-10--fleet-eye-readability-gate-and-per-species-face-classes) | `eyeread` gate wired; `V-39` spotfin closed, `V-40` landmark median & `V-41` sunlit domain (`SUNLIT_HEAD_MAX=120.8`) signed; 4 in-domain eye defects diagnosed (`9af887b`: 1 gate artefact `anthias`, 1 double fault `stripebelly_puffer`, 2 zero-anchor `garibaldi`/`mandarin`) | **Blocked on `VERIFY-44` (`APPROVALS` row 51)** |
| **P1** | REL-02..REL-07 | [Release readiness](release-readiness.md) | `REL-01` & `REL-06` done; `REL-02` (`package.py --store` 3.58 MB ≤ 3.90 MB + `cachefs:/` resolver) and `REL-03`/`04`/`05` local slices done (`8dabccc`, `check_all --release` 37/37) | **In progress — local tooling/docs & hardware/portal clauses remain** |
| **P1** | LIB-01 / LIB-02 | [Art library](art-library.md) | Measurement gate, RAM/manifest checks, and S1/S2/S3b dormant downloader + `cachefs:/` resolver landed | **Active — CDN bundle tooling & hardware `S3b-dev` witness remain (`APPROVALS` row 34)** |
| **P1** | FISH-MOVE-02 | [Fish motion](fish-motion.md#fish-move-02--motion-driven-turns-and-ordinary-course-changes) | `VERIFY-18` signed (adopt scan-geometry bars, drop ±16°, keep ±31°) | **In progress — fleet ±31° bank bake & runtime motion work open** |
| **P1** | REEF-08 | [Reef](reef-and-water.md#reef-08--plant-and-foliage-motion-quality) | Plant and foliage motion quality (16f/4.8fps sway smoothness diagnosis) | **New — Ready for diagnosis** |

*Recently closed / settled since 2026-11-24:* `ROKU-06` (Done v0.25.39, `V-14`/`V-15`),
`LIFE-01` (Parked by `V-17` keep-parked + `V-26` rejected), `LIFE-02` (Rejected `V-27`),
`FISH-ART-07` (Done v0.25.40, `V-25`), `FISH-ART-09` (Closed 2026-12-01, `V-43` keep shipped),
`FISH-MOVE-05` (Done 2026-11-28), `FISH-MOVE-06` (Fleet promoted 2026-11-27, `V-19`),
`FISH-MOVE-07`/`08` (Shipped v0.25.43, witnessed OK `V-29`), `REEF-04` (Bubbles `V-28` +
marine snow `V-31` shipped v0.25.42/44), `BAKE-05` (Done 2026-11-27), `REL-01`/`REL-06`
(Done 2026-12-01).


## Index

The `Approval` column is the current `docs/APPROVALS.md` row; `—` means no
human decision is queued. Statuses here mirror each story's own status line —
change both in the same commit.

| ID | Priority | Status | Approval | Story |
|---|---|---|---|---|
| FISH-ART-01 | M0 | Done (device witness 11-20) | — | Canonical asset manifest and per-species orientation |
| FISH-ART-02 | M0 | Verification (clauses closed; motion witness next) | — | Fin attributes, anatomical classification, and shader wiring |
| FISH-ART-03 | M0 | In progress (fleet re-stamp 11-20) | — | Eliminate holes, dust, clipping, and unintended transparency |
| FISH-ART-04 | M0 | In progress — orientation closed; puffer welded-fin re-sculpt deferred (`APPROVALS` row 17) | — | Canonical puffer orientation and artifact cleanup |
| FISH-ART-05 | M1 | In progress — snout-closure closed; achilles t04 promoted (`V-23`, v0.25.41); moorish t04 fail-stopped; remaining lofts open | — | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | In progress — humuhumu flat-lit lateral & parrotfish `0.75×` pupil advisory open | — | Photo accuracy, coherent materials, and efficient sprite resolution |
| FISH-ART-07 | M1 | Done — queen v4 promoted (`V-25`, 2026-11-27), yaw-cap retired; shipped v0.25.40+ | — | Angelfish frontal face read: "cyclops" eye merge |
| FISH-ART-08 | P1 | Blocked on `VERIFY-44` — 4 in-domain eye defects diagnosed (`9af887b`: 1 gate artefact, 1 double fault, 2 zero-anchor) | 51 | Eye-stripe blackening and eye anatomy preservation |
| FISH-ART-09 | P1 | Done / Closed (2026-12-01) — `V-42` Maerz 2012 evaluated on runtime; `V-43` signed "keep shipped" (`2400b7a`) | — | flame_angel caudal fin reads as a brown blob |
| FISH-ART-10 | P1 | Blocked on `VERIFY-44` — `eyeread` gate wired, `V-39`/`V-40`/`V-41` (`SUNLIT_HEAD_MAX=120.8`) signed; 4 in-domain defects diagnosed (`9af887b`) | 51 | Fleet eye-readability gate and per-species face classes |
| FISH-MOVE-01 | M1 | Done (19-species turn2 fleet shipped via TURN-03; <=3.8 px seam held) | — | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | In progress — `V-18` signed (adopt scan-geometry bars, drop ±16°, keep ±31°); fleet ±31° bank bake & motion laws open | — | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress (step 5 closed, 6 deferred; humuhumu bob `V-01` passed) | — | Swim-gait correctness and species-specific propulsion |
| FISH-MOVE-04 | M3 | Blocked | — | Continuous pseudo-depth and foreground passes |
| FISH-MOVE-05 | M0/M1 | Done (2026-11-28) — all 18 3D `_l.png` rebuilt per-cell `0..23` losslessly; mirror gate locked | — | Left-facing tail beat reads backwards (whole-strip flip reverses frame order) |
| FISH-MOVE-06 | M1 | Done (2026-11-27) — `V-19` signed "bake C-bend"; all 18 3D species promoted & shipped v0.25.40+ | — | Curved vertebral kinematics for baked turn poses |
| FISH-MOVE-07 | P0 (M1) | Done (2026-11-29) — bilinear pitch & climb decoupling shipped v0.25.43, witnessed OK (`V-29`); automated sim law open | — | Eliminate jagged/pixelly diagonal poses |
| FISH-MOVE-08 | P1 | Done (2026-11-29) — far-fish occlusion ceiling above `mid_reef` shipped v0.25.43, witnessed OK (`V-29`); automated sim law open | — | Far-fish occlusion ceiling above the mid reef |
| FLEET-01 | M1b | In progress (24 species live; spotfin + maomao shipped) | — | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | Done | — | Correct rock dimensions, placement, and contact |
| REEF-02 | M2 | Done (determinism); composition via REEF-05/06 | — | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | In progress | — | Coral/rock material fidelity and soft-life movement |
| REEF-04 | M2 | Shipped (2026-11-29) — palette 2–5 (`V-09`), caustics/shadows/shafts (`V-20`/`21`/`22`/`24`, v0.25.40), bubbles (`V-28`, v0.25.42), and marine snow (`V-31`, v0.25.44) all signed & deployed; remaining: on-device visual check vs Option A backdrop | — | Sand, caustics, shafts, shadows, bubbles, and marine snow |
| REEF-05 | M2 | In progress — composition/seam closed to measurement (`95e976b`), C3 shadow law closed (`V-35`); one hero per milestone | — | Layered reef depth, density and detail |
| REEF-06 | M2 | In progress — 06d (v0.25.31) + 06e-P (v0.25.32) shipped; floor superseded by REEF-07 in build 35; `V-16` dark-pocket follow-up open | — | Compose one reef, not a collage of props |
| REEF-06a | M2 | Done — CC0 boulder intake shipped v0.25.31 (4 families, CREDITS provenance) | — | REEF-06 source slice: fetch + vet closed-exterior boulders |
| REEF-07 | M2 | Deployed + witnessed 2026-11-24 in v0.25.35 (procedural raked-sand floor `V-10`/`V-12`); 3D seabed capture blocked on new coherent scan (`reef_head.glb` failed source-proof `955e7ce`) | — | Whole-floor seabed capture as production substrate |
| REEF-08 | M3 | New / Ready for diagnosis | — | Plant and foliage motion quality |
| BAKE-01 | M0 | Done | — | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done (byte gate added 11-20; deterministic zip 11-24) | — | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | — | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done (runner); expand as defects are found | — | Generalized visual regression gates and review rig |
| BAKE-05 | M5 | Done (2026-11-27) — dimensions + 23/23 catalog species behavioral emit single-sourced; C9 drift gate wired; pilot archive hygiene complete | — | Single-source species metadata & pilot script hygiene |
| ROKU-01 | M0/M5 | Done (gate wired, device witnessed v0.25.30–v0.25.44; build 45 deploy hardware-blocked on `.244` dev mode) | 49 | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done (device witnessed v0.25.30–34; main.brs 4624->2327 lines) | — | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification — 18.3 h `v0.25.43/44` soak clean (0 errors); build 45 soak hardware-blocked on `.244` dev mode | 49 | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done (`identity.py` + `deploy_roku --witness`; `sim/web/witness.py` deleted `75660d9`) | — | Simulator/build identity and workspace/runtime safety |
| ROKU-05 | M5 | Implemented in build 45 (hardware soak blocked on `.244` dev mode) — `V-30`/`V-36` multi-retire to ≤ 37 MiB + `V-38` F12 12-cell diet promoted on `main` | 49 | Fish-art byte budget and graceful eviction |
| ROKU-06 | M5 | Done (2026-11-25) — half-1 structured hub (`029c630`) + `hub-evidence` (`ad8110b`); half-2 depth tint signed (`V-15`) and deployed/witnessed v0.25.39 (`V-14`) | — | Structured review hub & depth-bucket water tinting |
| LIB-01 | M4 | Active — measurement gate PASSED 2026-11-27: 24 species / 155 assets, 7 low / 14 med / 3 high, top-7 27.38 MiB vs 40 MiB (31.5% headroom); `lib_manifest_build` and `ram_budget_audit` wired into `check_all.py` | — | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | Active — downloader sim + S1/S2/S3b (`lib_dev_transport.brs` dormant spike, `cachefs:/` resolver) landed; hardware `S3b-dev` witness & CDN hosting remain | 34 | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Parked by verdict — code & burrow mark shipped parked in v0.25.39 (`creaturesEnabled()` false); `V-17` signed "keep parked" (`55e9c9d`), `V-26` 2D eel rejected (`4920053`) | — | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M2 | Rejected & parked (2026-11-28) — moray crevice proof `V-27` ruled reject; crab blocked at source | — | Moray, crab, and other bottom-life candidates |
| REL-01 | M6 | Done (2026-12-01) — scripts archived, `roku_config.py` env config + `repo_hygiene.py --selftest` wired; remote branch prune closed MOOT (row 18) | — | Repository hygiene, script consolidation, and config sanitization |
| REL-02 | M4/M6 | In progress (2026-12-01) — `package.py --store` (`3.58 MB <= 3.90 MB` post-branding) + `cachefs:/` resolver + offline `brs-node` boot PASS; hardware `S3b-dev` witness & HTTPS CDN remain | 34 | Roku Store `<= 4.0 MB` starter package & CDN library integration |
| REL-03 | M6 | Local slice done (2026-12-01) — `preflight.py --store`, `releaseMode()` silent prints (`8dabccc`, `check_all --release` 37/37); Dashboard Static Analysis & `< 2.5 s` hardware cold boot remain | — | Roku Screensaver certification, Static Analysis & release telemetry gate |
| REL-04 | M6 | Local slice done (2026-12-01) — `source/settings.brs` + `settings_test.py` (`8dabccc`); on-hardware click-through & reboot witness remain | — | User settings UI (`RunScreenSaverSettings`) & on-TV credits |
| REL-05 | M6 | Local slice done (2026-12-01) — official `icon`/`splash` (`213,190 B <= 256,000 B`) + `docs/store-assets/poster_*.png` (`8dabccc`); portal copy & screenshots remain | — | Channel Store branding, splash screens, and store listing assets |
| REL-06 | M6 | Done (2026-12-01) — `provenance_audit.py --selftest` wired in `check_all`, `LICENSE` + `NOTICE.md` + `docs/PRIVACY.md` committed; public HTTPS Privacy Policy URL remains for Store portal | — | Legal, provenance, clean-room, and privacy policy audit |
| REL-07 | M6 | Blocked on `REL-02`..`REL-05` hardware/portal clauses, `.244` deploy/soak, and `VERIFY-44` | 49, 51 | Final defect closure, `genkey` `.pkg` signing, 24h RC soak & v1.0 launch |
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
