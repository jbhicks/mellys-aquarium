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

## Active operational priorities (2026-12-24 sync; supersedes 2026-12-05)

Evidence basis: `docs/CURRENT-STATE.md`, `docs/APPROVALS.md`, `docs/DECISION-LOG.md`,
and `main` tip `c045f8d` + Wave 2+3 working tree (2026-12-23/24).

**Device facts.** `3830R` **`.158`** is on-LAN, `developer-enabled=true`, and runs
**`v0.25.49`** (deployed + **`VERIFY OK [PRODUCTION]`** 2026-12-24 from `1dd0787`,
`14,433,541 B`, `md5 = 27cc49aa58f64eff036082976d1575e3`, `RUNNING via <screensaver> id=dev
v0.25.49: Melly's Aquarium`, device compile `159 ms` / `AppCompileComplete 463 ms`; supersedes
`v0.25.48`). `3820R2` **`.244`** was retired by human word 2026-12-05. `origin/cdn` (`569971e`)
now serves all 47 store-delta sheets (`17` swim + `17` turn2 + `13` bank, `3,077,681 B`,
`library.json` `sha12 = 7ba408b997ce`, `HTTP/2 200`).

**Open human sign-offs: 0 (`V-01`..`V-82` all signed and cleared on `/verify.html`).**
`V-77`..`V-82` were signed and executed 2026-12-24 (`40°` bank entry, `REEF-09` keep near
3D scan, turn/yaw/bank dusk/night dimming, swim-brightness-matched bank sheets, Store starter
5-bank bundling at `3.62 MB` / `274.6 KiB` headroom, and `V-82` mild reef shadow-floor lift),
plus `24/24` fleet `turn2` coverage and live-sim realism upgrades (`d5c1c01`, `1dd0787`).

| Priority | ID | Tracked in | Description | Status |
| --- | --- | --- | --- | --- | --- |
| **P0** | ROKU-05 / ROKU-03 | [Roku runtime](roku-runtime.md) | 18.3 h `v0.25.43/44` soak clean (0 errors, 535 evictions / 23 species); `v0.25.47` first console window 2026-12-04→05: **1,432 LIVE stats over an 86,007 s device uptime span, 0 errors, 0 evictions, memLevel 100% normal, fps 29.0/34.3/58.8 min/med/max, fishArtKiB peak 40,337 of the 40,960 trigger (margin 623 KiB)** — then the console went silent Dec 5 23:30 (cause UNKNOWN, no crash output; `roku03_soak_digest.py` re-run on `...20261204a.DECEASED-20261207.log`); recorder was blind to the device's ~08:08 Dec 7 revival and is now fixed (force-reconnect + RESTART re-seed, `4aa450d`); second window streaming LIVE since 09:49 | Soak lane now on v0.25.48 bytes: 48 deployed + witnessed 2026-12-09 (md5 aedf2b5f, VERIFY OK PRODUCTION); recorder re-armed on 48, LIVE stats advancing; digests 5-8 + 2026-12-07 restart storm adjudicated DEVICE-IN-USE (not a crash).  |
| **P0** | FISH-ART-08 / FISH-ART-10 | [Fish art](fish-anatomy-and-art.md#fish-art-10--fleet-eye-readability-gate-and-per-species-face-classes) | `V-44` aim fix executed; `anthias` cleared as gate artefact; **true in-domain art lane = 3 species**. Regime ledger pinned 2026-12-08 (`fish_art10_regime_ledger_v1.txt` / suite `fish-art10-regime-ledger`): TURN2 head-on ratios **1.334 / 1.317 / 1.159** vs bar **1.35** (garibaldi near-miss, not a wall); withdrawn MISCUT “eye r 13.2” class bannered as instrument artifact. **2026-12-08: paint executed — re-bakes tone-clean, GLB-skin paint hit a measured structural ceiling** (`pilot/fixtures/v64_paint_transfer_ceiling_v1.txt`). **V-75 SIGNED B** + **V-76 SIGNED A (2026-12-09) EXECUTED:** ring shape (`arc >= 0.35`) decides for all measurable fish including sunlit heads (`convict_tang`/`hawaiian_sergeant`/`humuhumu` PASS; `ornate_butterfly`/`parrotfish`/`yellow_tang` FAIL `ring edge` in `EYE_OUT_OF_RANGE_BASELINE`), brightness report-only; `EYE-GATE PASS (10 green, 6 failing [3+3])`, `EYE-SELFTEST PASS 15/15` | V-76 part CURRENT; FISH-ART-08 clause superseded by E5: sergeant photo route measured dead at cruise scale, repaint dead, paint-on-cutout unfunded — human pick pending. |
| **P1** | REL-02..REL-07 | [Release readiness](release-readiness.md) | `REL-01` & `REL-06` done; **all local/automated `REL-02..05` & `REL-07` slices + `V-47` Store headroom standing gate (`STORE_HEADROOM_MIN_BYTES=200 KiB` + `--store-budget`/`--price`/`--price-species`) complete 2026-12-02** (`rc_preflight.py` 8/8 PASS + headroom negative controls) | Store portal clause largely closed 2026-12-09 (E3): channel 902033 created + dressed, Static Analysis 0 ERRORS, CDN hosted on `cdn` branch, automated .pkg signing on the dispatch-only CI runner; hardware cold-boot/click-through/S3b-dev clauses remain. |
| **P1** | LIB-01 / LIB-02 | [Art library](art-library.md) | Post-F12 RAM re-measured (22 low / 2 med, top-7 `15.06 MiB` = `62.3%` headroom); `lib_cdn_bundle.py` store-delta **pinned** `2,780,948 B` / sha12 `6e2fc04e5722`; `lib_sha256.brs` + `roEVPDigest`, atomic `cachefs:/` promotion, OS 16 TLS certs, `lib_e2e_test.py` (15/15 PASS), and QUICK `lib-dormant-contract` landed; dormant behind `libBaseUrl() = ""` | HTTPS CDN hosting DONE 2026-12-09: bundle served from orphan `cdn` branch (raw + jsdelivr, anon 200 verified, RELEASE-RUNBOOK 3C); hardware `S3b-dev` witness remains. |
| **P1** | FISH-MOVE-02 | [Fish motion](fish-motion.md#fish-move-02--motion-driven-turns-and-ordinary-course-changes) | `VERIFY-18`, `APPROVALS` 98, and **`V-77`/`V-79`/`V-80`/`V-81` SIGNED & EXECUTED (2026-12-24):** **18/23 `fishCatalog` species (`36` `bank_*_{r,l}.png`)** swim-brightness-matched (`0.48` max luma gap), `40°` bank entry, dusk/night `lightFactor` dimming on `turn2`/`turn`/`bank`, Store starter 5-bank bundling (`3.62 MB`, `274.6 KiB` headroom), `bank-art` QUICK gate + `ram_budget_audit.py` bank RAM (`2.02 MiB` / top-7 `15.95 MiB`). | **Verification — 18 bank pairs + V-77/79/80/81 executed & gate-green; awaits TV bundle deploy** |
| **P1** | REEF-08 | [Reef](reef-and-water.md#reef-08--plant-and-foliage-motion-quality) | **Promoted 2026-12-09 (human-authorized):** `rebake_plants_reef08.py` re-baked `seagrass`/`limu_a`/`limu_b` at 32f@9.6fps (`surge_mode='smooth'`, de-haloed `0.92–1.09×`), kept `anemone` 16f@4.8fps, relocated `limu_b[2]` into mid-reef crevice, decorrelated clocks — **`plant_motion_probe.py --strict` 8/8 PASS**, **`sway_rate_test.py` S1–S5 PASS**, decoded plant RAM `2.40 MiB <= 2.44 MiB` | **Promoted on `main` (8/8 laws + S1–S5 PASS) — hardware visual soak on `.158` deploy-gated** |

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

| ID | Priority | Status | Waits on | Approval | Story |
| --- | --- | --- | --- | --- | --- |
| FISH-ART-01 | M0 | Done (device witness 11-20) | — | — | Canonical asset manifest and per-species orientation |
| FISH-ART-02 | M0 | Verification — clauses closed; 2026-12-02 `fish_fin_coverage.py --selftest` (26/26 GLB `COLOR_0` + 11 shader-uniform wiring controls) wired into `check_all.py` | closed | — | Fin attributes, anatomical classification, and shader wiring |
| FISH-ART-03 | M0 | Verification — sheet/rim census pinned 2026-12-08 (`fish_art03_holes_census_v1.txt`, suite stage `fish-art03-holes-census`: 24/0 / 48/48 clean, clip_rim none/none); **2026-12-09** offline Roku composite/depth-scale/night-mod probe built (`fish_art03_composite_probe.py`, 6/6 selftest, `fish_art03_composite_v1.txt`: 24 species, 140 sheets, 5,640 evals, 0 violations / 0 leaks); render-space SILs & puffer fin defer stay as recorded | soak | — | Eliminate holes, dust, clipping, and unintended transparency |
| FISH-ART-04 | M0 | In progress — orientation closed; puffer welded-fin re-sculpt defer **reaffirmed 2026-12-09** (APPROVALS walk `2b` / row 17) | closed 2026-12-10 (deferred, instrument-cannot-judge) | — | Canonical puffer orientation and artifact cleanup |
| FISH-ART-05 | M1 | Deferred (parked by human word 2026-12-24, APPROVALS row 113): remaining separate-fin articulation and multi-view PBR loft scope parked under the 11-23 visible-failure rule (APPROVALS 92 precedent); shipped snout-closure, achilles_t04, moorish_idol_v3, loft-rebuilt spotfin, and disc direct-2D routes stand; re-open only on a device-visible loft defect | — | — | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | 2026-12-10 measured settlement (APPROVALS 95): humuhumu flat-lit EXONERATED sheet-side (+64.5 step, not flat; source photo-pass remains a human word); parrotfish 0.75x advisory WAIVED stale (measured 0.59x under the current instrument). | closed 2026-12-10 (humuhumu: shipped exonerated + re-cut rejected on color identity, APPROVALS 99; parrotfish advisory waived stale, APPROVALS 95) | — | Photo accuracy, coherent materials, and efficient sprite resolution |
| FISH-ART-07 | M1 | Done — queen v4 promoted (`V-25`, 2026-11-27), yaw-cap retired; shipped v0.25.40+ | — | — | Angelfish frontal face read: "cyclops" eye merge |
| FISH-ART-08 | P1 | 2026-12-09: sergeant (V-60 four) photo route MEASURED — slice 1 clean through cut, native pupil WASHES OUT at cruise scale (pale-pupil FAIL, gate's own measure_cell); repaint road dead (V-64/65 ceiling); sole remaining road = 2D paint on source-scale cutout, not yet funded. PICK ARRIVED 2026-12-10 = **A accept shipped** (APPROVALS row 94): all three real-eye roads measured dead (slice 1 washout, slice 2 P1==control, V-64/65 ceiling). Arc CLOSED, no further art spend. Evidence: tmp/v77/sergeant_slice{1,2}_v1.txt + served panels. | closed 2026-12-10 (A-pick, APPROVALS 94) | — | Eye-stripe blackening and eye anatomy preservation |
| FISH-ART-09 | P1 | Verification — reopened 2026-12-10 (`APPROVALS` 97/101); runtime `fanLift = 1.184` (`liftedSheetColor` after `coolDim`) landed in Wave 1 (`1297be2`); awaits on-TV eye check on next bundle (note: `&HFF` clamp caps lift to mid/far tint cancellation; near bucket unchanged) | soak | 97, 101 | flame_angel caudal fin reads as a brown blob |
| FISH-ART-10 | P1 | Done (closed by human word 2026-12-24, APPROVALS row 112): signed V-75 B and V-76 A eye domains accepted with the 6 recorded held baselines (in-domain garibaldi 1.334, mandarin 1.317, puffer 1.159; sunlit ring-edge ornate, parrotfish, yellow) as settled art state; eye gate registries and HEALED / DRIFT / NEW FAULT teeth unchanged and green | — | 93 | Fleet eye-readability gate and per-species face classes |
| FISH-MOVE-01 | M1 | Done (19-species turn2 fleet shipped via TURN-03; <=3.8 px seam held) | — | — | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | Verification — `V-18`, `APPROVALS` 98, and **`V-77`/`V-79`/`V-80`/`V-81` SIGNED & EXECUTED (2026-12-24)**: **18/23 catalog species** (`36` swim-brightness-matched `bank_*_{r,l}.png`, `40°` entry, `lightFactor` night dimming, Store 5-bank starter bundle, `bank-art` QUICK gate + `ram_budget_audit` bank RAM); TV bundle deploy gated on row 102 | soak | 98, 102 | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress — step 5 closed, 6 deferred (**defer reaffirmed 2026-12-09** APPROVALS walk `1a`); humuhumu bob `V-01` passed; 2026-12-02 `grazeT` cadence-leak fix & `FM03-CADENCE` `brs-node` law landed; **2026-12-08** QUICK `fm03-cadence` pin + FM03-CADENCE graze/clean/slow selftest + `FM03-CLEAN-ABORT` | closed 2026-12-10 (deferred by word, revisit later) | — | Swim-gait correctness and species-specific propulsion |
| FISH-MOVE-04 | M3 | Deferred (by human word 2026-12-24, APPROVALS row 114): shipped 3-tier depth buckets, weaveTo reef weaving, and ROKU-06 depth tints accepted as the pseudo-depth model; continuous (x,y,z) projection, native foreground hero tier, and camera drift deferred | — | — | Continuous pseudo-depth and foreground passes |
| FISH-MOVE-05 | M0/M1 | Done (2026-11-28) — all 18 3D `_l.png` rebuilt per-cell `0..23` losslessly; mirror gate locked | — | — | Left-facing tail beat reads backwards (whole-strip flip reverses frame order) |
| FISH-MOVE-06 | M1 | Done (2026-11-27) — `V-19` signed "bake C-bend"; all 18 3D species promoted & shipped v0.25.40+ | — | — | Curved vertebral kinematics for baked turn poses |
| FISH-MOVE-07 | P0 (M1) | Done (2026-11-29; pitch-sign fix 2026-12-02) — bilinear pitch & climb decoupling shipped v0.25.43 (`V-29`); 2026-12-02 `updatePitchPose` Roku CCW-positive `DrawRotatedObject` sign inversion fixed (`-p.dir * f.face * p.rung`) & locked by `FM07-PITCH-SIGN` (12/12 theta+pixel PASS in `fish_motion_laws.py` 11/11 PASS) | — | — | Eliminate jagged/pixelly diagonal poses |
| FISH-MOVE-08 | P1 | Done (2026-11-29) — far-fish occlusion ceiling above `mid_reef` shipped v0.25.43, witnessed OK (`V-29`); 2026-12-02 extended to `stepTurn2` far-weave (`farReefCapY`) + `fish_motion_laws.py` (`FM08-SPAWN-CAP` 23/23, `FM08-WEAVE-CAP`) | — | — | Far-fish occlusion ceiling above the mid reef |
| FLEET-01 | M1b | Done (closed by human word 2026-12-24, APPROVALS row 115): 3/5 palette census accepted as final balance (green 11.2%, cyan 21.6%, red 8.3% above bars; y/o 34.8% and pink 2.4% accepted as natural Hawaiian reef mix); fleet-palette-census fixture and tone-fidelity gate unchanged; garibaldi display rename to orange damselfish already executed 2026-12-09 (deploy separately gated) | — | — | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | Done | — | — | Correct rock dimensions, placement, and contact |
| REEF-02 | M2 | Done (determinism); composition via REEF-05/06 | — | — | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | Done (closed into REEF-05 by human word 2026-12-24, APPROVALS row 116): scan de-light, pigment-only relief, quadratic base-anchored soft-life sway (soft-life-sway gate), promoted porites/montipora/coral_piece scans, and fan batches closed; remaining hero-distance procedural-kit replacement folded into REEF-05 standing hero batches | — | — | Coral/rock material fidelity and soft-life movement |
| REEF-04 | M2 | Shipped (2026-11-29) — palette 2–5 (`V-09`), caustics/shadows/shafts (`V-20`/`21`/`22`/`24`), bubbles (`V-28`), and marine snow (`V-31`); 2026-12-02 MS-01 `environment.brs` tier/night-shimmer bug fixed & locked (`environment_laws.py` E1–E4 PASS); remaining: on-device visual check vs Option A backdrop | soak | — | Sand, caustics, shafts, shadows, bubbles, and marine snow |
| REEF-05 | M2 | In progress (standing hero-replacement cadence) — V-72 E residual lane REEF-09 closed by V-78 = A (2026-12-24, fea8fa3: near [3, 26] keeps 3D scan, mid/far crossed cutouts stay); density, sand-line, anchor, and seam slices closed by measurement; next slice is the next single hero art batch (art class) | art | — | Layered reef depth, density and detail |
| REEF-06 | M2 | Done (V-82 = A mild floor lift signed and promoted 2026-12-24, APPROVALS row 117 / hub V-82): fg_left.png, fg_right.png, and mid_reef.png promoted from sha-pinned candidate A (alpha outlines byte-equal to shipped; sand_floor, bg_reef, and manifest untouched); opaque <25 luma dropped on fg_left 36.52% to 1.68%, fg_right 22.43% to 0.82%, mid_reef 18.72% to 0.46%, with 0 dark pockets >=50 px on all three layers; all 4 REEF-06e levers, Option A sand-occlusion, and V-16 shadow-floor direction now closed; Roku package picks up new layers on next gated build/deploy | — | — | Compose one reef, not a collage of props |
| REEF-06a | M2 | Done — CC0 boulder intake shipped v0.25.31 (4 families, CREDITS provenance) | — | — | REEF-06 source slice: fetch + vet closed-exterior boulders |
| REEF-07 | M2 | Deployed + witnessed 2026-11-24 in v0.25.35 (procedural raked-sand floor `V-10`/`V-12`); 3D seabed capture blocked on new coherent scan (`reef_head.glb` failed source-proof `955e7ce`) | closed 2026-12-10 (dig-first pricing: substrate promoted+deployed in v0.25.35; residual is a new capture ACTION, not an open decision) | — | Whole-floor seabed capture as production substrate |
| REEF-08 | M3 | Promoted 2026-12-09 (human-authorized) — `rebake_plants_reef08.py` re-baked `seagrass`/`limu_a`/`limu_b` 32f@9.6fps smooth-surge + de-haloed (`0.92–1.09×`) + crevice-placed + decorrelated clocks; `anemone` kept 16f@4.8fps; `plant_motion_probe.py --strict` **8/8 PASS**, `sway_rate_test.py` **S1–S5 PASS**, plant RAM **2.40 MiB <= 2.44 MiB**; hardware visual soak deploy-gated | soak | — | Plant and foliage motion quality |
| REEF-09 | M2 | Done (2026-12-24, **V-78 SIGNED = A**) — mid 3×8 + far 3×8 cutouts pinned (`reef09_post_wire_density_v1.txt`); near `[3,26]` fan keeps 3D scan after scale trial proved scaled far card renders as grey box at `2.875×` area (`near_fan_scale_trial_v1.txt`) | — | — | Sea-fan detail budget past the far layer |
| BAKE-01 | M0 | Done | — | — | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done (byte gate added 11-20; deterministic zip 11-24) | — | — | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | — | — | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done (runner); expand as defects are found | — | — | Generalized visual regression gates and review rig |
| BAKE-05 | M5 | Done (2026-11-27) — dimensions + 23/23 catalog species behavioral emit single-sourced; C9 drift gate wired; pilot archive hygiene complete | — | — | Single-source species metadata & pilot script hygiene |
| ROKU-01 | M0/M5 | Done — preflight/deploy gate chain wired and witnessed through v0.25.48 (deployed on .158 and witnessed 2026-12-09, identity aedf2b5f); next bundle deploy stays separately gated on APPROVALS row 102 and device availability | — | 49 | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done (device witnessed v0.25.30–34; main.brs 4624->2327 lines) | — | — | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification — local log forensics: 2,856 LIVE stats samples across 4 logs read 0 below 25 fps, 0 error lines, memLevel normal; Dec 7 device-t resets adjudicated device-in-use (Hulu foreground), not crashes. .158 off LAN at 2026-12-24 check (ping 100% loss, ECP timeout); representative day-load species-churn soak resumes when device returns | soak | 49 | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done (`identity.py` + `deploy_roku --witness`; `sim/web/witness.py` deleted `75660d9`) | — | — | Simulator/build identity and workspace/runtime safety |
| ROKU-05 | M5 | Implemented in build 45 (V-30/V-36/V-38); light-rebuild (replaces) budget-guard gap closed on main (shared enforceFishArtBudget sweep + brs-node law rok05-rebuild-budget in QUICK, 2026-12-24). Soak forensics: v0.25.48 had 0 evictions because store-delta ran 6 starters (live=6, fishArtKiB max 11,545 of 40,960 KiB, libBaseUrl dormant by plan gate); v0.25.47 23-species resident sum was 40,337 KiB (623 KiB under trigger). Hardware eviction-on-load witness remains open | soak | 49 | Fish-art byte budget and graceful eviction |
| ROKU-06 | M5 | Done (2026-11-25) — half-1 structured hub (`029c630`) + `hub-evidence` (`ad8110b`); half-2 depth tint signed (`V-15`) and deployed/witnessed v0.25.39 (`V-14`) | — | — | Structured review hub & depth-bucket water tinting |
| LIB-01 | M4 | HTTPS CDN hosting DONE 2026-12-09 (E3): bundle served from orphan `cdn` branch (raw + jsdelivr, anon 200, RELEASE-RUNBOOK 3C); hardware S3b-dev witness remains. | device | — | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | CDN clause closed 2026-12-09 via `cdn`-branch hosting (E3); sole remaining clause = hardware `S3b-dev` witness; `libBaseUrl()` flip (runbook 3C step 2) is now the live step. | device | 34 | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Parked by verdict — code & burrow mark shipped parked in v0.25.39 (`creaturesEnabled()` false); `V-17` signed "keep parked" (`55e9c9d`), `V-26` 2D eel rejected (`4920053`) | closed | — | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M2 | Rejected & parked (2026-11-28) — moray crevice proof `V-27` ruled reject; crab blocked at source | closed | — | Moray, crab, and other bottom-life candidates |
| REL-01 | M6 | Done (2026-12-01) — scripts archived, `roku_config.py` env config + `repo_hygiene.py --selftest` wired; remote branch prune closed MOOT (row 18) | — | — | Repository hygiene, script consolidation, and config sanitization |
| REL-02 | M4/M6 | CDN hosting clause closed 2026-12-09 (E3, `cdn` branch + jsdelivr); **V-81 = B executed 2026-12-24** (5 starter `bank_*_r.png` bundled; Store zip `3,618,781 B`, headroom `274.6 KiB >= 200 KiB` floor, 60 entries); hardware `GetToFile`/S3b-dev witness remains. | device | 34 | Roku Store `<= 4.0 MB` starter package & CDN library integration |
| REL-03 | M6 | Static Analysis clause CLOSED 2026-12-09 on the live portal (E3): 0 ERRORS / 1 warning (channel-type, immutable) after 414e37c/f33711c fixes; <2.5 s hardware cold boot remains. | device | — | Roku Screensaver certification, Static Analysis & release telemetry gate |
| REL-04 | M6 | Local slice complete (2026-12-02) — OS 16 SceneGraph (`components/SettingsScene.{xml,brs}`) with `[Active]` badges & on-TV Credits overlay, `settings-selftest` QUICK pin; 2026-12-24 titles/version synced to `Melly's Aquarium`; on-hardware click-through & reboot witness remain | device | — | User settings UI (`RunScreenSaverSettings`) & on-TV credits |
| REL-05 | M6 | Portal upload clause closed 2026-12-09 (E3): channel 902033 created + dressed with listing, poster v2 and 5 graded screenshots, Static Analysis clean on the submission. | device | — | Channel Store branding, splash screens, and store listing assets |
| REL-06 | M6 | Done — Privacy/Terms, provenance audit, and clean-room clauses closed; repository public (Privacy/Terms URLs live, submitted with channel 902033 on 2026-12-09; provenance-audit in QUICK) | — | — | Legal, provenance, clean-room, and privacy policy audit |
| REL-07 | M6 | In progress — portal review of channel 902033 (submitted 2026-12-09) still external; 24h RC soak assigned to test-only CDN variant build with measured pacing bar (APPROVALS rows 118 to 120); v1.0.0 tag and Store launch held for review outcome, 24h soak pass, and explicit human launch word; genkey offline backup box kept open pending measured backup items | soak + human word | 49, 51, 72 | Final defect closure, `genkey` `.pkg` signing, 24h RC soak & v1.0 launch |
| SKIN-01 | M1 | Done (2026-11-19) | — | — | Authored shading depth for the 7 waiver species (closed stub) |
| TURN-03 | M1 | Done (2026-11-19) | — | — | Turn2 fleet arc (closed stub) |

Status legend: Done (evidence per story: `docs/DECISION-LOG.md` + the
story's own status line). Dates, numbers, and clause-level progress live in
the story files and DECISION-LOG, never in this table.

## Review artifacts

Captures generated during active review belong outside the repository unless
they are deliberately selected as small, long-lived references. Intermediate
masters, candidate sheets, logs, and GIFs normally live in the approved local
build/review cache. Production assets carry source and configuration hashes so a
review image can always be tied to the bytes that produced it.
