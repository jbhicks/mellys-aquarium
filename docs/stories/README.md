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

## Active operational priorities (2026-12-05 sync; supersedes 2026-12-02)

Evidence basis: `docs/CURRENT-STATE.md`, `docs/APPROVALS.md`, `docs/DECISION-LOG.md`,
and `main` tip past `0d4242a` (2026-12-09 evening through #90; earlier sync markers `da07c46` / `3ccc244` / `e5ddfa7`).

**Device facts, measured over ECP on 2026-12-04.** `3830R` **`.158`** is on-LAN,
`developer-enabled=true`, and its screensaver slot reports
`<screensaver … version="0.25.47">Aquarium</screensaver>` — builds 46 and 47 were
installed there under their own words (`APPROVALS` rows 57 and 60). `3820R2`
**`.244`** answers `developer-enabled=false` — **retired 2026-12-05 by human word**, so the
`APPROVALS` row-49 block is
real but applies only to that second set; the older claim in this file that `.158`
is off-LAN is false. A soak recorder is running against `.158` right now
(`ROKU-03`).

**The number 47 now labels two byte sets — `V-63`.** The accepted 47 is 13,534,813 B
md5 `b30e9f01…`, and a fresh `tools/package.py` from `2e8d599` reproduces it
byte-exact. A fresh package from HEAD is 13,535,208 B md5 `545d6742…`: one entry
differs, `source/diagnostics.brs` (7,339 → 8,195 B, the `sswait=` field added by
`7af9433`), and `manifest` still says `build_version=47`. `tools/verify_deploy.py`
therefore prints `FAIL: PACKAGE IDENTITY MISMATCH — device holds a different build`
against the live device, which is the honest reading: the running soak attests the
*deployed* 47 bytes, not HEAD's. Nothing was re-staged, bumped or deployed.

**V-60..V-63 are SIGNED (2026-12-05)** — they are no longer open VERIFY cards. Residuals that still
need a human are art / promotion word / soak (see Index waits and `APPROVALS.md`), not V-60..V-63.
`V-01`..`V-59` remain signed and cleared; registry still at <http://<CANONICAL_HOST>:8094/verify.html>.

| Priority | ID | Tracked in | Description | Status |
| --- | --- | --- | --- | --- | --- |
| **P0** | ROKU-05 / ROKU-03 | [Roku runtime](roku-runtime.md) | 18.3 h `v0.25.43/44` soak clean (0 errors, 535 evictions / 23 species); `v0.25.47` first console window 2026-12-04→05: **1,432 LIVE stats over an 86,007 s device uptime span, 0 errors, 0 evictions, memLevel 100% normal, fps 29.0/34.3/58.8 min/med/max, fishArtKiB peak 40,337 of the 40,960 trigger (margin 623 KiB)** — then the console went silent Dec 5 23:30 (cause UNKNOWN, no crash output; `roku03_soak_digest.py` re-run on `...20261204a.DECEASED-20261207.log`); recorder was blind to the device's ~08:08 Dec 7 revival and is now fixed (force-reconnect + RESTART re-seed, `4aa450d`); second window streaming LIVE since 09:49 | Soak lane now on v0.25.48 bytes: 48 deployed + witnessed 2026-12-09 (md5 aedf2b5f, VERIFY OK PRODUCTION); recorder re-armed on 48, LIVE stats advancing; digests 5-8 + 2026-12-07 restart storm adjudicated DEVICE-IN-USE (not a crash).  |
| **P0** | FISH-ART-08 / FISH-ART-10 | [Fish art](fish-anatomy-and-art.md#fish-art-10--fleet-eye-readability-gate-and-per-species-face-classes) | `V-44` aim fix executed; `anthias` cleared as gate artefact; **true in-domain art lane = 3 species**. Regime ledger pinned 2026-12-08 (`fish_art10_regime_ledger_v1.txt` / suite `fish-art10-regime-ledger`): TURN2 head-on ratios **1.334 / 1.317 / 1.159** vs bar **1.35** (garibaldi near-miss, not a wall); withdrawn MISCUT “eye r 13.2” class bannered as instrument artifact. **2026-12-08: paint executed — re-bakes tone-clean, GLB-skin paint hit a measured structural ceiling** (`pilot/fixtures/v64_paint_transfer_ceiling_v1.txt`). **V-75 SIGNED B** + **V-76 SIGNED A (2026-12-09) EXECUTED:** ring shape (`arc >= 0.35`) decides for all measurable fish including sunlit heads (`convict_tang`/`hawaiian_sergeant`/`humuhumu` PASS; `ornate_butterfly`/`parrotfish`/`yellow_tang` FAIL `ring edge` in `EYE_OUT_OF_RANGE_BASELINE`), brightness report-only; `EYE-GATE PASS (10 green, 6 failing [3+3])`, `EYE-SELFTEST PASS 15/15` | V-76 part CURRENT; FISH-ART-08 clause superseded by E5: sergeant photo route measured dead at cruise scale, repaint dead, paint-on-cutout unfunded — human pick pending. |
| **P1** | REL-02..REL-07 | [Release readiness](release-readiness.md) | `REL-01` & `REL-06` done; **all local/automated `REL-02..05` & `REL-07` slices + `V-47` Store headroom standing gate (`STORE_HEADROOM_MIN_BYTES=200 KiB` + `--store-budget`/`--price`/`--price-species`) complete 2026-12-02** (`rc_preflight.py` 8/8 PASS + headroom negative controls) | Store portal clause largely closed 2026-12-09 (E3): channel 902033 created + dressed, Static Analysis 0 ERRORS, CDN hosted on `cdn` branch, automated .pkg signing on the dispatch-only CI runner; hardware cold-boot/click-through/S3b-dev clauses remain. |
| **P1** | LIB-01 / LIB-02 | [Art library](art-library.md) | Post-F12 RAM re-measured (22 low / 2 med, top-7 `15.06 MiB` = `62.3%` headroom); `lib_cdn_bundle.py` store-delta **pinned** `2,780,948 B` / sha12 `6e2fc04e5722`; `lib_sha256.brs` + `roEVPDigest`, atomic `cachefs:/` promotion, OS 16 TLS certs, `lib_e2e_test.py` (15/15 PASS), and QUICK `lib-dormant-contract` landed; dormant behind `libBaseUrl() = ""` | HTTPS CDN hosting DONE 2026-12-09: bundle served from orphan `cdn` branch (raw + jsdelivr, anon 200 verified, RELEASE-RUNBOOK 3C); hardware `S3b-dev` witness remains. |
| **P1** | FISH-MOVE-02 | [Fish motion](fish-motion.md#fish-move-02--motion-driven-turns-and-ordinary-course-changes) | `VERIFY-18` signed (adopt scan-geometry bars, drop ±16°, keep ±31°); 2026-12-02 runtime clause 5 (`turn2ArcParams`), pitch hysteresis/pyaw/graze fixes & `fish_motion_laws.py` (10/10 PASS) landed; **2026-12-09** `--gpu` fleet audit filmed all 19 3D species in 74.3s (6/19 V-18 PASS, 8/13 missing inline 3D roll witness -> 14/19, 1 hairline yaw30, 4 geometry limits; candidate-only, shipped `images/fish/*` untouched) | **In progress — candidate ±31° bank art filmed & audited; 3D roll witness + promotion remain human-gated** |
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
| FISH-ART-05 | M1 | In progress — snout-closure closed; achilles t04 promoted (`V-23`, v0.25.41); moorish t04 fail-stopped; remaining lofts open | art | — | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | 2026-12-10 measured settlement (APPROVALS 95): humuhumu flat-lit EXONERATED sheet-side (+64.5 step, not flat; source photo-pass remains a human word); parrotfish 0.75x advisory WAIVED stale (measured 0.59x under the current instrument). | closed 2026-12-10 (humuhumu: shipped exonerated + re-cut rejected on color identity, APPROVALS 99; parrotfish advisory waived stale, APPROVALS 95) | — | Photo accuracy, coherent materials, and efficient sprite resolution |
| FISH-ART-07 | M1 | Done — queen v4 promoted (`V-25`, 2026-11-27), yaw-cap retired; shipped v0.25.40+ | — | — | Angelfish frontal face read: "cyclops" eye merge |
| FISH-ART-08 | P1 | 2026-12-09: sergeant (V-60 four) photo route MEASURED — slice 1 clean through cut, native pupil WASHES OUT at cruise scale (pale-pupil FAIL, gate's own measure_cell); repaint road dead (V-64/65 ceiling); sole remaining road = 2D paint on source-scale cutout, not yet funded. PICK ARRIVED 2026-12-10 = **A accept shipped** (APPROVALS row 94): all three real-eye roads measured dead (slice 1 washout, slice 2 P1==control, V-64/65 ceiling). Arc CLOSED, no further art spend. Evidence: tmp/v77/sergeant_slice{1,2}_v1.txt + served panels. | closed 2026-12-10 (A-pick, APPROVALS 94) | — | Eye-stripe blackening and eye anatomy preservation |
| FISH-ART-09 | P1 | Done / Closed (2026-12-01) — `V-42` evaluated, `V-43` signed "keep shipped" (`2400b7a`); 2026-12-02 `swim.py` cruise/turn drift guard & `test_turn.py` shipped 2D-photo parity + 4 negative controls landed | — | — | flame_angel caudal fin reads as a brown blob |
| FISH-ART-10 | P1 | `V-44` aim fix executed and **signed 2026-12-02**; since: strict halo `0.00` (`V-50`), `V-53`/`V-54`/`V-56`/`V-58`/`V-59` signed; **`V-60`/`V-61`/`V-62` SIGNED 2026-12-05**. **2026-12-08:** regime-honest 3-species ledger pinned (`fish_art10_regime_ledger_v1.txt`, suite stage `fish-art10-regime-ledger`) — TURN2 ratios 1.334/1.317/1.159 vs 1.35; MISCUT v64 fact-4 numbers withdrawn as instrument artifact (APPROVALS row 91). 2026-12-08/09: paint executed and measured against the transfer ceiling (`v64_paint_transfer_ceiling_v1.txt`); V-75 SIGNED B; **V-76 SIGNED A (2026-12-09) EXECUTED** — ring shape (`arc >= 0.35`) decides for all measurable fish including sunlit heads (`EYE_OUT_OF_RANGE_BASELINE`: `ornate_butterfly`/`parrotfish`/`yellow_tang`; `convict_tang`/`hawaiian_sergeant`/`humuhumu` PASS), brightness report-only (`EYE-GATE PASS 10 green / 6 failing [3+3]`, `EYE-SELFTEST PASS 15/15`); art changes/promotion still human-gated | art | 93 | Fleet eye-readability gate and per-species face classes |
| FISH-MOVE-01 | M1 | Done (19-species turn2 fleet shipped via TURN-03; <=3.8 px seam held) | — | — | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | In progress — `V-18` signed (adopt scan-geometry bars, drop ±16°, keep ±31°); 2026-12-02 runtime clause 5 (`turn2ArcParams`), pitch/pyaw/graze fixes & `fish_motion_laws.py` (10/10 PASS) landed; **2026-12-09** `--gpu` candidate audit filmed 19/19 3D species in 74.3s (6/19 PASS, 8/13 PCA roll fallback, 1 hairline yaw30, 4 geometry limits); promotion human-gated | art | — | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress — step 5 closed, 6 deferred (**defer reaffirmed 2026-12-09** APPROVALS walk `1a`); humuhumu bob `V-01` passed; 2026-12-02 `grazeT` cadence-leak fix & `FM03-CADENCE` `brs-node` law landed; **2026-12-08** QUICK `fm03-cadence` pin + FM03-CADENCE graze/clean/slow selftest + `FM03-CLEAN-ABORT` | closed 2026-12-10 (deferred by word, revisit later) | — | Swim-gait correctness and species-specific propulsion |
| FISH-MOVE-04 | M3 | Blocked on native foreground-tier hero art & overscanned scenery; 3-tier depth buckets, F12 RAM headroom, and hardened `stepTurn2` far-weave (`farReefCapY`, `FM08-WEAVE-CAP`) landed | art | — | Continuous pseudo-depth and foreground passes |
| FISH-MOVE-05 | M0/M1 | Done (2026-11-28) — all 18 3D `_l.png` rebuilt per-cell `0..23` losslessly; mirror gate locked | — | — | Left-facing tail beat reads backwards (whole-strip flip reverses frame order) |
| FISH-MOVE-06 | M1 | Done (2026-11-27) — `V-19` signed "bake C-bend"; all 18 3D species promoted & shipped v0.25.40+ | — | — | Curved vertebral kinematics for baked turn poses |
| FISH-MOVE-07 | P0 (M1) | Done (2026-11-29; pitch-sign fix 2026-12-02) — bilinear pitch & climb decoupling shipped v0.25.43 (`V-29`); 2026-12-02 `updatePitchPose` Roku CCW-positive `DrawRotatedObject` sign inversion fixed (`-p.dir * f.face * p.rung`) & locked by `FM07-PITCH-SIGN` (12/12 theta+pixel PASS in `fish_motion_laws.py` 11/11 PASS) | — | — | Eliminate jagged/pixelly diagonal poses |
| FISH-MOVE-08 | P1 | Done (2026-11-29) — far-fish occlusion ceiling above `mid_reef` shipped v0.25.43, witnessed OK (`V-29`); 2026-12-02 extended to `stepTurn2` far-weave (`farReefCapY`) + `fish_motion_laws.py` (`FM08-SPAWN-CAP` 23/23, `FM08-WEAVE-CAP`) | — | — | Far-fish occlusion ceiling above the mid reef |
| FLEET-01 | M1b | In progress — 24 species live; census pin tip `e7fa161` (historical attestation; `main` tip past `0d4242a`) re-attest matches 2026-12-02 (`y/o 34.8%`, `pink 2.4%`, `green 11.2%`, `cyan 21.6%`, `red 8.3%`; 3/5 targets); suite `fleet-palette-census` + V-74 B `tone-fidelity` closed; display rename to **orange damselfish** EXECUTED 2026-12-09 (catalog string; file id kept; deploy separately gated) | art | — | Hawaii-plausible palette expansion and direct-2D cutouts |
| REEF-01 | M2 | Done | — | — | Correct rock dimensions, placement, and contact |
| REEF-02 | M2 | Done (determinism); composition via REEF-05/06 | — | — | Coherent layered reef composition and Roku scenery bake |
| REEF-03 | M2 | In progress | art | — | Coral/rock material fidelity and soft-life movement |
| REEF-04 | M2 | Shipped (2026-11-29) — palette 2–5 (`V-09`), caustics/shadows/shafts (`V-20`/`21`/`22`/`24`), bubbles (`V-28`), and marine snow (`V-31`); 2026-12-02 MS-01 `environment.brs` tier/night-shimmer bug fixed & locked (`environment_laws.py` E1–E4 PASS); remaining: on-device visual check vs Option A backdrop | soak | — | Sand, caustics, shafts, shadows, bubbles, and marine snow |
| REEF-05 | M2 | Waits-on superseded: V-72 SIGNED E 2026-12-08 (APPROVALS row 90) states "REEF-05 unblocks to `agent`" — the open question moved from human art to agent work (mid-distance FanCoralSkin scans, REEF-09 lane). | agent | — | Layered reef depth, density and detail |
| REEF-06 | M2 | In progress — 06d (v0.25.31) + 06e-P (v0.25.32) shipped; floor superseded by REEF-07 in build 35; **2026-12-09 Option A sand-occlusion fix (`clean_occluder_sand.py`):** carved flat sand out of `fg_left`/`fg_right`/`mid_reef`, filled solid-boulder Swiss-cheese holes, re-derived coral-only hide anchors (`reef_anchors.brs` 14/14), pinned `scenery_sand_occlusion_v1.txt` (0 sand px, 100% fish visibility), healed `REEF-08 M4_occlusion`, and re-pinned `reefbase-void-flank` (middle sand `0.13%`, flanks improved `7.19%`/`10.54%`, 21 voids; shadow-floor art lift stays human-gated) | art | — | Compose one reef, not a collage of props |
| REEF-06a | M2 | Done — CC0 boulder intake shipped v0.25.31 (4 families, CREDITS provenance) | — | — | REEF-06 source slice: fetch + vet closed-exterior boulders |
| REEF-07 | M2 | Deployed + witnessed 2026-11-24 in v0.25.35 (procedural raked-sand floor `V-10`/`V-12`); 3D seabed capture blocked on new coherent scan (`reef_head.glb` failed source-proof `955e7ce`) | closed 2026-12-10 (dig-first pricing: substrate promoted+deployed in v0.25.35; residual is a new capture ACTION, not an open decision) | — | Whole-floor seabed capture as production substrate |
| REEF-08 | M3 | Promoted 2026-12-09 (human-authorized) — `rebake_plants_reef08.py` re-baked `seagrass`/`limu_a`/`limu_b` 32f@9.6fps smooth-surge + de-haloed (`0.92–1.09×`) + crevice-placed + decorrelated clocks; `anemone` kept 16f@4.8fps; `plant_motion_probe.py --strict` **8/8 PASS**, `sway_rate_test.py` **S1–S5 PASS**, plant RAM **2.40 MiB <= 2.44 MiB**; hardware visual soak deploy-gated | soak | — | Plant and foliage motion quality |
| REEF-09 | M2 | Verification — V-72=E mid+far cutouts closed out 2026-12-08: post-wire density census (`reef09_post_wire_density_v1.txt`) mid 3×8=24 tris + far 3×8=24 tris cutouts, sole remaining `FanCoralSkin` is near `[3,26]` at 44998 tris (cert CLEAN); near stays scan | word (one near fan holdout awaits the convert/keep call; scope done, tmp/v77/reef09_scope_v1.txt) | 90 | Sea-fan detail budget past the far layer |
| BAKE-01 | M0 | Done | — | — | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done (byte gate added 11-20; deterministic zip 11-24) | — | — | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | — | — | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done (runner); expand as defects are found | — | — | Generalized visual regression gates and review rig |
| BAKE-05 | M5 | Done (2026-11-27) — dimensions + 23/23 catalog species behavioral emit single-sourced; C9 drift gate wired; pilot archive hygiene complete | — | — | Single-source species metadata & pilot script hygiene |
| ROKU-01 | M0/M5 | Witness range superseded: v0.25.48 deployed + witnessed 2026-12-09 (`tmp/logs/deploy48-witness.log`, VERIFY OK [PRODUCTION], md5 aedf2b5f) via roku_packager/word "deploy 48"; preflight chain extends to v0.25.30–v0.25.48. | — | 49 | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done (device witnessed v0.25.30–34; main.brs 4624->2327 lines) | — | — | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Superseded by E1/E2: v0.25.48 deployed + witnessed 2026-12-09 (device no longer holds 47); soak recorder re-armed on 0.25.48 bytes (log roku03-soak-v0.25.48-20261209.log, LIVE stats to t=27,779 s), digest chain to #8; hygiene pin stands. Watch item unchanged: digest continuity on the new bytes. | agent (soak recorder live on 0.25.48; eviction watch) | 49 | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done (`identity.py` + `deploy_roku --witness`; `sim/web/witness.py` deleted `75660d9`) | — | — | Simulator/build identity and workspace/runtime safety |
| ROKU-05 | M5 | "soak runs on `.158`" now runs against v0.25.48 (deployed + witnessed 2026-12-09, E1; recorder re-armed E2) — the eviction path is still un-seen, now on the 48 bytes that fixed the 47-identity mismatch; V-63 two-byte-sets ambiguity retired by the deploy word. | agent (digest #7 accumulating on 0.25.48) | 49 | Fish-art byte budget and graceful eviction |
| ROKU-06 | M5 | Done (2026-11-25) — half-1 structured hub (`029c630`) + `hub-evidence` (`ad8110b`); half-2 depth tint signed (`V-15`) and deployed/witnessed v0.25.39 (`V-14`) | — | — | Structured review hub & depth-bucket water tinting |
| LIB-01 | M4 | HTTPS CDN hosting DONE 2026-12-09 (E3): bundle served from orphan `cdn` branch (raw + jsdelivr, anon 200, RELEASE-RUNBOOK 3C); hardware S3b-dev witness remains. | device | — | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | CDN clause closed 2026-12-09 via `cdn`-branch hosting (E3); sole remaining clause = hardware `S3b-dev` witness; `libBaseUrl()` flip (runbook 3C step 2) is now the live step. | device | 34 | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Parked by verdict — code & burrow mark shipped parked in v0.25.39 (`creaturesEnabled()` false); `V-17` signed "keep parked" (`55e9c9d`), `V-26` 2D eel rejected (`4920053`) | closed | — | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M2 | Rejected & parked (2026-11-28) — moray crevice proof `V-27` ruled reject; crab blocked at source | closed | — | Moray, crab, and other bottom-life candidates |
| REL-01 | M6 | Done (2026-12-01) — scripts archived, `roku_config.py` env config + `repo_hygiene.py --selftest` wired; remote branch prune closed MOOT (row 18) | — | — | Repository hygiene, script consolidation, and config sanitization |
| REL-02 | M4/M6 | CDN hosting clause closed 2026-12-09 (E3, `cdn` branch + jsdelivr); store zip `3,582,694 B` stands; hardware `GetToFile`/S3b-dev witness remains. | device | 34 | Roku Store `<= 4.0 MB` starter package & CDN library integration |
| REL-03 | M6 | Static Analysis clause CLOSED 2026-12-09 on the live portal (E3): 0 ERRORS / 1 warning (channel-type, immutable) after 414e37c/f33711c fixes; <2.5 s hardware cold boot remains. | device | — | Roku Screensaver certification, Static Analysis & release telemetry gate |
| REL-04 | M6 | Local slice complete (2026-12-02) — migrated `RunScreenSaverSettings()` to OS 16 SceneGraph (`components/SettingsScene.{xml,brs}`) with `[Active]` badges & on-TV Credits overlay, `settings_test.py` PASS (18 assertions + 9 credit tokens); **2026-12-08** QUICK pin `settings-selftest` (V-48 focus law + credit tokens, no brs-node); on-hardware click-through & reboot witness remain | device | — | User settings UI (`RunScreenSaverSettings`) & on-TV credits |
| REL-05 | M6 | Portal upload clause closed 2026-12-09 (E3): channel 902033 created + dressed with listing, poster v2 and 5 graded screenshots, Static Analysis clean on the submission. | device | — | Channel Store branding, splash screens, and store listing assets |
| REL-06 | M6 | Privacy/Terms clause closed 2026-12-09: repo flipped PUBLIC (secret-scan 0 real hits / 1,399 commits) making the hosted Terms (3a5f4d3) + Privacy URLs live and valid for Roku review, and submitted with the channel. | — | — | Legal, provenance, clean-room, and privacy policy audit |
| REL-07 | M6 | Most portal clauses closed 2026-12-09 (E3): channel 902033 live-dressed, Static Analysis clean, .pkg install→sign→verify automated (roku_packager.py + dispatch-only release-device.yml), and the deploy word came: v0.25.48 deployed + witnessed (E1). Remaining: the 24 h RC soak clause on the now-live 48 bytes (E2) + v1.0 launch word. | awaiting Roku review (submitted 2026-12-09; no action possible) | 49, 51, 72 | Final defect closure, `genkey` `.pkg` signing, 24h RC soak & v1.0 launch |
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
