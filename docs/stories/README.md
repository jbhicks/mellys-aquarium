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
| **P0** | ROKU-05 / ROKU-03 | [Roku runtime](roku-runtime.md) | 18.3 h `v0.25.43/44` soak clean (0 errors, 535 evictions / 23 species); `v0.25.47` first console window 2026-12-04→05: **1,432 LIVE stats over an 86,007 s device uptime span, 0 errors, 0 evictions, memLevel 100% normal, fps 29.0/34.3/58.8 min/med/max, fishArtKiB peak 40,337 of the 40,960 trigger (margin 623 KiB)** — then the console went silent Dec 5 23:30 (cause UNKNOWN, no crash output; `roku03_soak_digest.py` re-run on `...20261204a.DECEASED-20261207.log`); recorder was blind to the device's ~08:08 Dec 7 revival and is now fixed (force-reconnect + RESTART re-seed, `4aa450d`); second window streaming LIVE since 09:49 | **Soaking on `.158` — eviction path not yet seen on these bytes; Dec 5 silent exit unexplained, recurrence is the watch item; `.244` clause retired 2026-12-05 (row 49)** Digest #2 (2026-12-07, window t=6,010-15,752 s, 163 LIVE stats): art footprint FROZEN at fishArtKiB=40,337 on every line (margin 623 KiB under the 40,960 trigger, never moved, 0 drops) - the budget risk is a one-time water level, not a rising one. fps median 30.5. `exc=73` = ctx.excursions (roaming reef-walk counter, `diagnostics.brs:119`), not an error; the 61 s stat gap is the normal ~60 s beat. Watchdog alive. Recorder: `tmp/v71/soak/digest2.txt`. Digest #3 (2026-12-07, extended window t=15,812-21,225 s, 91 LIVE stats): the level HOLDS - fishArtKiB one distinct value 40,337 on every line, 0 drops, fps min 29.2 / med 30.6, longest stat gap 01:01 (the ~60 s beat), 0 non-STATS error/evict/fail lines, watchdog alive. Recorder: `tmp/v71/soak/digest3.txt`. Digest #4 (2026-12-07, next window t=21,285-25,315 s, 68 LIVE stats): the level STILL HOLDS - fishArtKiB one distinct value 40,337, 0 drop lines, fps min 28.4 / med 30.45, longest stat gap 01:01 (the ~60 s beat), 0 non-STATS error/evict/fail lines, watchdog alive. Recorder: `tmp/v71/soak/digest4.txt`. **RESTART event (2026-12-07 15:41:56):** the recorder wrote `RESTART device t reset 25435s -> 1444s; re-seeding` — the device itself rebooted (boot ~15:17:52; last pre-event stat 15:11:53, first REPLAY 15:39:33; cause UNKNOWN after router-side forensics: the Flint 2 logread ring had rolled past the 15:12-15:22 window (oldest line 15:51:13, ~45 min retention; no rotated logs cover it — `tmp/v71/soak/router_reboot_forensics.txt`) — no channel crash output, the pre-reboot tail is clean at fps ~31). The recorder's new force-reconnect re-seed worked exactly as designed: same log, REPLAY backfill, then LIVE. Digest #5 (post-reboot session, 38 LIVE stats, t=1,444-3,670 s): art re-forming — fishArtKiB rising 23,986→39,517 KiB over 20 distinct values (species bake back in as the random fleet draws them; digest 4's flat 40,337 plateau is a per-session end state, not a constant), **0 art drops, fps min 29.9 / med 30.4, 0 non-STATS error/evict/fail lines**, longest gap 01:01 (the ~60 s beat), watchdog alive. The plateau question for this session rides digest #6 once the level goes flat. Recorder: `tmp/v71/soak/digest5.txt`. **Digest #6 (post-reboot plateau, 2026-12-07):** the level went flat at **fishArtKiB 40,173** - 31 LIVE stats over t=5,715-7,518 s (16:53:07-17:23:10), one distinct value, **0 art drops, fps min 29.8 / med 30.9, 0 non-STATS errors**, longest gap 01:01 = the beat. It arrived through two broken intermediate plateaus (39,517 at 27/30, then 39,927); the last new art set baked at 16:21:11. The post-reboot level sits 164 KiB BELOW the pre-reboot 40,337 (the random fleet drew a different species set) - margin under the 40,960 trigger: 787 KiB versus 623. Level still holds at root's record time. A rise-watcher carries the late-rare-species risk until the fleet stops changing. Recorder: `tmp/v71/soak/digest6.txt`. Watchdog continuity: the 12 h watchdog expires ~21:54 tonight; a detached handoff watcher (`tmp/v71/soak/soak_watchdog_handoff.py`, pid 698787) re-arms an identical 12 h run against the same log when the old one exits (`tail tmp/v71/soak/watchdog_handoff.log`). |
| **P0** | FISH-ART-08 / FISH-ART-10 | [Fish art](fish-anatomy-and-art.md#fish-art-10--fleet-eye-readability-gate-and-per-species-face-classes) | `V-44` aim fix executed; `anthias` cleared as gate artefact; **true in-domain art lane = 3 species**. Regime ledger pinned 2026-12-08 (`fish_art10_regime_ledger_v1.txt` / suite `fish-art10-regime-ledger`): TURN2 head-on ratios **1.334 / 1.317 / 1.159** vs bar **1.35** (garibaldi near-miss, not a wall); withdrawn MISCUT “eye r 13.2” class bannered as instrument artifact. **2026-12-08: paint executed — re-bakes tone-clean, GLB-skin paint hit a measured structural ceiling** (`pilot/fixtures/v64_paint_transfer_ceiling_v1.txt`). **V-75 SIGNED B** + **V-76 SIGNED A (2026-12-09) EXECUTED:** ring shape (`arc >= 0.35`) decides for all measurable fish including sunlit heads (`convict_tang`/`hawaiian_sergeant`/`humuhumu` PASS; `ornate_butterfly`/`parrotfish`/`yellow_tang` FAIL `ring edge` in `EYE_OUT_OF_RANGE_BASELINE`), brightness report-only; `EYE-GATE PASS (10 green, 6 failing [3+3])`, `EYE-SELFTEST PASS 15/15` | **V-76 A executed (`0` open sign-offs) — art changes & promotion remain human-gated** |
| **P1** | REL-02..REL-07 | [Release readiness](release-readiness.md) | `REL-01` & `REL-06` done; **all local/automated `REL-02..05` & `REL-07` slices + `V-47` Store headroom standing gate (`STORE_HEADROOM_MIN_BYTES=200 KiB` + `--store-budget`/`--price`/`--price-species`) complete 2026-12-02** (`rc_preflight.py` 8/8 PASS + headroom negative controls) | **Local complete — hardware & Store portal clauses remain** |
| **P1** | LIB-01 / LIB-02 | [Art library](art-library.md) | Post-F12 RAM re-measured (22 low / 2 med, top-7 `15.06 MiB` = `62.3%` headroom); `lib_cdn_bundle.py` store-delta **pinned** `2,780,948 B` / sha12 `6e2fc04e5722`; `lib_sha256.brs` + `roEVPDigest`, atomic `cachefs:/` promotion, OS 16 TLS certs, `lib_e2e_test.py` (15/15 PASS), and QUICK `lib-dormant-contract` landed; dormant behind `libBaseUrl() = ""` | **Local complete — HTTPS CDN hosting & hardware `S3b-dev` witness remain (`APPROVALS` row 34)** |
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
| FISH-ART-04 | M0 | In progress — orientation closed; puffer welded-fin re-sculpt defer **reaffirmed 2026-12-09** (APPROVALS walk `2b` / row 17) | word | — | Canonical puffer orientation and artifact cleanup |
| FISH-ART-05 | M1 | In progress — snout-closure closed; achilles t04 promoted (`V-23`, v0.25.41); moorish t04 fail-stopped; remaining lofts open | art | — | Anatomical lofts, separate fins, and multi-view PBR skins |
| FISH-ART-06 | M1 | In progress — humuhumu flat-lit lateral & parrotfish `0.75×` pupil advisory open | word | — | Photo accuracy, coherent materials, and efficient sprite resolution |
| FISH-ART-07 | M1 | Done — queen v4 promoted (`V-25`, 2026-11-27), yaw-cap retired; shipped v0.25.40+ | — | — | Angelfish frontal face read: "cyclops" eye merge |
| FISH-ART-08 | P1 | Re-measured via `V-44` (2026-12-02) — `anthias` cleared as gate artefact; true in-domain art lane = **3 species** (`garibaldi_damselfish`, `mandarin_fish`, `stripebelly_puffer`); zero art touched | art | — | Eye-stripe blackening and eye anatomy preservation |
| FISH-ART-09 | P1 | Done / Closed (2026-12-01) — `V-42` evaluated, `V-43` signed "keep shipped" (`2400b7a`); 2026-12-02 `swim.py` cruise/turn drift guard & `test_turn.py` shipped 2D-photo parity + 4 negative controls landed | — | — | flame_angel caudal fin reads as a brown blob |
| FISH-ART-10 | P1 | `V-44` aim fix executed and **signed 2026-12-02**; since: strict halo `0.00` (`V-50`), `V-53`/`V-54`/`V-56`/`V-58`/`V-59` signed; **`V-60`/`V-61`/`V-62` SIGNED 2026-12-05**. **2026-12-08:** regime-honest 3-species ledger pinned (`fish_art10_regime_ledger_v1.txt`, suite stage `fish-art10-regime-ledger`) — TURN2 ratios 1.334/1.317/1.159 vs 1.35; MISCUT v64 fact-4 numbers withdrawn as instrument artifact (APPROVALS row 91). 2026-12-08/09: paint executed and measured against the transfer ceiling (`v64_paint_transfer_ceiling_v1.txt`); V-75 SIGNED B; **V-76 SIGNED A (2026-12-09) EXECUTED** — ring shape (`arc >= 0.35`) decides for all measurable fish including sunlit heads (`EYE_OUT_OF_RANGE_BASELINE`: `ornate_butterfly`/`parrotfish`/`yellow_tang`; `convict_tang`/`hawaiian_sergeant`/`humuhumu` PASS), brightness report-only (`EYE-GATE PASS 10 green / 6 failing [3+3]`, `EYE-SELFTEST PASS 15/15`); art changes/promotion still human-gated | art | 93 | Fleet eye-readability gate and per-species face classes |
| FISH-MOVE-01 | M1 | Done (19-species turn2 fleet shipped via TURN-03; <=3.8 px seam held) | — | — | Full-turn continuity and pivot-stable art |
| FISH-MOVE-02 | M1 | In progress — `V-18` signed (adopt scan-geometry bars, drop ±16°, keep ±31°); 2026-12-02 runtime clause 5 (`turn2ArcParams`), pitch/pyaw/graze fixes & `fish_motion_laws.py` (10/10 PASS) landed; **2026-12-09** `--gpu` candidate audit filmed 19/19 3D species in 74.3s (6/19 PASS, 8/13 PCA roll fallback, 1 hairline yaw30, 4 geometry limits); promotion human-gated | art | — | Motion-driven turns and ordinary course changes |
| FISH-MOVE-03 | M1 | In progress — step 5 closed, 6 deferred (**defer reaffirmed 2026-12-09** APPROVALS walk `1a`); humuhumu bob `V-01` passed; 2026-12-02 `grazeT` cadence-leak fix & `FM03-CADENCE` `brs-node` law landed; **2026-12-08** QUICK `fm03-cadence` pin + FM03-CADENCE graze/clean/slow selftest + `FM03-CLEAN-ABORT` | word | — | Swim-gait correctness and species-specific propulsion |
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
| REEF-05 | M2 | In progress — composition/seam closed to measurement (`95e976b`), C3 shadow law closed (`V-35`); one hero per milestone | art | — | Layered reef depth, density and detail |
| REEF-06 | M2 | In progress — 06d (v0.25.31) + 06e-P (v0.25.32) shipped; floor superseded by REEF-07 in build 35; **2026-12-09 Option A sand-occlusion fix (`clean_occluder_sand.py`):** carved flat sand out of `fg_left`/`fg_right`/`mid_reef`, filled solid-boulder Swiss-cheese holes, re-derived coral-only hide anchors (`reef_anchors.brs` 14/14), pinned `scenery_sand_occlusion_v1.txt` (0 sand px, 100% fish visibility), healed `REEF-08 M4_occlusion`, and re-pinned `reefbase-void-flank` (middle sand `0.13%`, flanks improved `7.19%`/`10.54%`, 21 voids; shadow-floor art lift stays human-gated) | art | — | Compose one reef, not a collage of props |
| REEF-06a | M2 | Done — CC0 boulder intake shipped v0.25.31 (4 families, CREDITS provenance) | — | — | REEF-06 source slice: fetch + vet closed-exterior boulders |
| REEF-07 | M2 | Deployed + witnessed 2026-11-24 in v0.25.35 (procedural raked-sand floor `V-10`/`V-12`); 3D seabed capture blocked on new coherent scan (`reef_head.glb` failed source-proof `955e7ce`) | art | — | Whole-floor seabed capture as production substrate |
| REEF-08 | M3 | Promoted 2026-12-09 (human-authorized) — `rebake_plants_reef08.py` re-baked `seagrass`/`limu_a`/`limu_b` 32f@9.6fps smooth-surge + de-haloed (`0.92–1.09×`) + crevice-placed + decorrelated clocks; `anemone` kept 16f@4.8fps; `plant_motion_probe.py --strict` **8/8 PASS**, `sway_rate_test.py` **S1–S5 PASS**, plant RAM **2.40 MiB <= 2.44 MiB**; hardware visual soak deploy-gated | soak | — | Plant and foliage motion quality |
| REEF-09 | M2 | Verification — V-72=E mid+far cutouts closed out 2026-12-08: post-wire density census (`reef09_post_wire_density_v1.txt`) mid 3×8=24 tris + far 3×8=24 tris cutouts, sole remaining `FanCoralSkin` is near `[3,26]` at 44998 tris (cert CLEAN); near stays scan | soak | 90 | Sea-fan detail budget past the far layer |
| BAKE-01 | M0 | Done | — | — | One canonical transparent-RT bake path |
| BAKE-02 | M0 | Done (byte gate added 11-20; deterministic zip 11-24) | — | — | Provenance, reproducibility, and full-quality bake assets |
| BAKE-03 | M0/M5 | Done | — | — | Asset storage hygiene and tooling consolidation |
| BAKE-04 | M0/M5 | Done (runner); expand as defects are found | — | — | Generalized visual regression gates and review rig |
| BAKE-05 | M5 | Done (2026-11-27) — dimensions + 23/23 catalog species behavioral emit single-sourced; C9 drift gate wired; pilot archive hygiene complete | — | — | Single-source species metadata & pilot script hygiene |
| ROKU-01 | M0/M5 | Done (gate wired, device witnessed v0.25.30–v0.25.44; the `.244` clause retired by human word 2026-12-05) | — | 49 | Mandatory compile/package/art preflight and safe deployment |
| ROKU-02 | M5 | Done (device witnessed v0.25.30–34; main.brs 4624->2327 lines) | — | — | Incremental BrightScript modularization |
| ROKU-03 | M0/M5 | Verification — 18.3 h `v0.25.43/44` soak clean (0 errors); **`v0.25.47` soak lane on `.158`** since 2026-12-04; **2026-12-08 ~23:05 America/Phoenix tip-check:** `.158` ECP **UP** (active-app home; screensaver `Aquarium` **v0.25.47**); earlier Index claim of DOWN since ~2026-12-07 20:58 is stale. Offline hygiene pin 2026-12-08 (`roku03-soak-hygiene`) still stands; recorder/digest continuity still the watch item; **`.244` retired 2026-12-05** | device | 49 | Device memory, reboot, and long-soak confidence |
| ROKU-04 | M0/M5 | Done (`identity.py` + `deploy_roku --witness`; `sim/web/witness.py` deleted `75660d9`) | — | — | Simulator/build identity and workspace/runtime safety |
| ROKU-05 | M5 | Implemented in build 45 (soak runs on `.158`; `.244` retired 2026-12-05) — `V-30`/`V-36` multi-retire to ≤ 37 MiB + `V-38` F12 12-cell diet promoted on `main` | soak | 49 | Fish-art byte budget and graceful eviction |
| ROKU-06 | M5 | Done (2026-11-25) — half-1 structured hub (`029c630`) + `hub-evidence` (`ad8110b`); half-2 depth tint signed (`V-15`) and deployed/witnessed v0.25.39 (`V-14`) | — | — | Structured review hub & depth-bucket water tinting |
| LIB-01 | M4 | Active — post-F12 re-measured (24 species / 155 assets, 22 low / 2 med / 0 high, top-7 `15.06 MiB` vs 40 MiB = `62.3%` headroom); local `lib_cdn_bundle.py` store-delta **pinned** `2,780,948 B` / 32 files / sha12 `6e2fc04e5722` (2026-12-08); live HTTPS CDN hosting & hardware witness remain | device | — | Versioned art manifest and RAM-tiered selection |
| LIB-02 | M4 | Active — hardened & E2E-proven under `brs-node` 2026-12-02 (`lib_sha256.brs` + `roEVPDigest`, atomic `.part`→rename, eviction pruning, OS 16 TLS certs, `lib_e2e_test.py` 15/15 PASS, dormant behind `libBaseUrl() = ""`); QUICK `lib-dormant-contract` pins empty flag + gated spike (2026-12-08); hardware `S3b-dev` witness & HTTPS CDN hosting remain | device | 34 | Resumable downloader with verified built-in fallback |
| LIFE-01 | M3 | Parked by verdict — code & burrow mark shipped parked in v0.25.39 (`creaturesEnabled()` false); `V-17` signed "keep parked" (`55e9c9d`), `V-26` 2D eel rejected (`4920053`) | closed | — | Garden-eel colony without ground-plate artifacts |
| LIFE-02 | M2 | Rejected & parked (2026-11-28) — moray crevice proof `V-27` ruled reject; crab blocked at source | closed | — | Moray, crab, and other bottom-life candidates |
| REL-01 | M6 | Done (2026-12-01) — scripts archived, `roku_config.py` env config + `repo_hygiene.py --selftest` wired; remote branch prune closed MOOT (row 18) | — | — | Repository hygiene, script consolidation, and config sanitization |
| REL-02 | M4/M6 | Local slice complete (2026-12-02) — `package.py --store` (`3.58 MB <= 3.90 MB`, V-47 standing headroom gate `>= 200 KiB` floor + `--store-budget`/`--price`/`--price-species`), `lib_cdn_bundle.py` (`2.65 MiB`), `cachefs:/` resolver & `lib_e2e_test.py` (17 assertions) PASS; hardware `S3b-dev` witness & HTTPS CDN hosting remain | device | 34 | Roku Store `<= 4.0 MB` starter package & CDN library integration |
| REL-03 | M6 | Local slice complete (2026-12-02) — `preflight.py --store` & `--selftest` (Req 4.5, zero SDK1 screens/bare `stop`/top-level statements, SceneGraph XML, HTTPS-only `libBaseUrl()`, `releaseMode()` flip); Dashboard Static Analysis & `< 2.5 s` hardware cold boot remain | device | — | Roku Screensaver certification, Static Analysis & release telemetry gate |
| REL-04 | M6 | Local slice complete (2026-12-02) — migrated `RunScreenSaverSettings()` to OS 16 SceneGraph (`components/SettingsScene.{xml,brs}`) with `[Active]` badges & on-TV Credits overlay, `settings_test.py` PASS (18 assertions + 9 credit tokens); **2026-12-08** QUICK pin `settings-selftest` (V-48 focus law + credit tokens, no brs-node); on-hardware click-through & reboot witness remain | device | — | User settings UI (`RunScreenSaverSettings`) & on-TV credits |
| REL-05 | M6 | Local slice complete (2026-12-02) — official `icon`/`splash` (`213,190 B <= 256,000 B`), posters, and ready-to-paste Store listing kit (`docs/store-assets/LISTING.md`); live hardware screenshots & portal upload remain | device | — | Channel Store branding, splash screens, and store listing assets |
| REL-06 | M6 | Done (2026-12-01) — `provenance_audit.py --selftest` wired in `check_all`, `LICENSE` + `NOTICE.md` + `docs/PRIVACY.md` committed; public HTTPS Privacy Policy URL remains for Store portal | — | — | Legal, provenance, clean-room, and privacy policy audit |
| REL-07 | M6 | Blocked on `REL-02`..`REL-06` hardware/portal clauses (`genkey`, Store upload) and the 2026-12-05 queue walk answered all of them: the RC identity question closed as **V-63 A** (tree = `0.25.48`, TV keeps `0.25.47`), and the tail itself was **held back by word** until the soak clauses close. The 24 h RC soak clause has a lane — recorded live on `.158`, single-device, since `.244` was retired that day. Local `docs/RELEASE-RUNBOOK.md` & `tools/rc_preflight.py` (`8/8 PASS`) complete 2026-12-02 | device | 49, 51, 72 | Final defect closure, `genkey` `.pkg` signing, 24h RC soak & v1.0 launch |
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
