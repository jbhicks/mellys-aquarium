# Slot C — C-gemini (Windows swarm coordinator)

## 2026-11-27 11:00 — Session start & sync to `6445522`

- Synced local Windows checkout to `origin/main` (`6445522`).
- Claiming Slot `C` (`C-gemini`) per `coord/README.md` v2.2.
- Respecting A-opencode's in-flight uncommitted files (`source/main.brs`, `tools/fish-3d/{fish_cfg,loft_body,render_fish}.py`) — hands off.
- Claimed non-overlapping lane:
  1. `tools/webgl/pilot/pitchbank_film.py`: cross-platform Windows support (`--port`, `--out`, `--browser-path`, Playwright fallback) + candidate posture filming (`FISH-MOVE-02`, gitignored `candidate_posture/`).
  2. `tools/webgl/fish-shader.js` + `tools/webgl/pilot/turn_film_driver.js`: optional `uTurnYaw` (default `0.0`) analytic C-bend in WebGL shader (`FISH-MOVE-06`).

## 2026-11-27 11:04 — Batch 7 complete & pushed to `main`

- **`tools/webgl/pilot/pitchbank_film.py`**: added `--port`, `--out`, `--browser-path`, Playwright fallback, and auto-spawning `serve.py`/`shot_server.py` while preserving V-18 `posture_bars.py` (`area_grade`, `bank_grade`). Candidate posture runs into `candidate_posture/` passed all V-18 gates on `yellow` and `achilles` (`area_grade` + `tilt` + `bank_grade` `|dtop| 80/90px`), with `convict` and `humuhumu` candidate metrics recorded (`images/fish/` untouched).
- **`tools/webgl/fish-shader.js` + `tools/webgl/pilot/turn_film_driver.js` + `tools/webgl/pilot/film_turn2_candidate.py`**: wired optional `uTurnYaw` (default `0.0`, zero-change bypass for swim/cruise) analytic C-bend in WebGL and verified candidate 5-cell bakes into `candidate_turn2/` across `yellow_tang` (`52px` head-on), `humuhumu` (`54px`), and `saddle_wrasse` (`52px`), all passing `turn2_check.py`.
- **Gates on synced tree (`6445522`+)**: `preflight.py` PASS, `turn2_check.py` PASS (22/22), `zip_verify_art.py` PASS (140/140), `package.py --selftest-deterministic` PASS (179 entries), `creature_anchors.py --check` PASS (4/4).
- **Hands-off honored**: zero edits to `source/main.brs` or `tools/fish-3d/{fish_cfg,loft_body,render_fish}.py`.

## 2026-11-27 11:32 — Batch 8 complete on `a3601ec`

- **Synced** to `origin/main` (`a3601ec`: `achilles_tang` `t04` + `v4/t04` `v1-turn`).
- **Sim zip & `check_all.py`**: `package.py --sim` synced `tools/sim/web/aquarium.zip`; `check_all.py` 13/15 PASS (only expected missing Linux GLB/LOD stages in `studio-assets` and `asset-manifest` failed).
- **`FISH-MOVE-02` candidate spread** (`candidate_posture/`): filmed `anthias`, `ornate`, `raccoon`, `garibaldi`, `chromis` via `pitchbank_film.py` (`V-18` laws; PCA tilts ALL PASS, `raccoon` ALL PASS, `ornate` bank PASS).
- **`FISH-MOVE-06` WebGL `turn2` spread + pose probe**: `film_turn2_candidate.py` verified on `raccoon_butterfly` (`49px`), `stripebelly_puffer` (`60px`), and `achilles_tang` (`41px`); `fish_pose_probe.py` on `a3601ec` (`60,768` samples, `0` errors) PASS.

## 2026-11-27 11:51 — Batch 9 complete & pushed to `main`

- **`LIB-01` / `ROKU-03` RAM audit (`tools/webgl/pilot/ram_budget_audit.py`)**: read-only whole-channel decoded `roBitmap` RAM gate (`3.74x` 3-bucket swim + active turn + scenery + creatures) with `--selftest` negative control. Worst-case Top-7 active roster `27.38 MiB / 40.0 MiB` (`31.5%` headroom); total steady-state `34.11 MiB`; `--selftest` catches synthetic `328.36 MiB` overflow (**ALL CONTROLS PASSED**).
- **`FISH-ART-02` / `FISH-MOVE-02` cross-platform probes (`fin_flutter_witness.py`, `fish_arc_dur_controlled.py`)**: updated for Windows execution (thresholds untouched); both **PASS** on `59077df` (`yellow` 3.67x / `parrot` 5.07x settle ratios; `anthias` 29,496 / `achilles_t04` 31,092 fin px with `0` body-core leak).
- **`FISH-MOVE-02` 15-species posture spread**: finished filming all 15 available species into gitignored `tools/fish-3d/build/candidate_posture/` + `SUMMARY.md` (`100%` PCA tilt pass).
- **Hands-off honored**: zero edits to `source/main.brs` or `tools/fish-3d/{fish_cfg,loft_body,render_fish}.py`.

## 2026-11-27 11:58 — Batch 10 complete & pushed to `main`

- **`LIB-01` / `BAKE-04` (`tools/check_all.py`)**: wired `ram-budget` (`tools/webgl/pilot/ram_budget_audit.py --selftest`, 0.1s) into `QUICK`.
- **`REEF-03` / `REEF-04` studio probes**: ran `reef_integration_probe.js` (148 bodies, 0 floating, `baseGapMin 0.052`) and `reef_silhouette_probe.js` (`moduleIdentity True`, 0 false daylight leaks, 0 JS errors) on `f313eb4`.
- **`BAKE-05` cross-platform runners**: updated `fleet_film_run.py`, `fleet_turn2_film_run.py`, `turn2_fleet_legend.py`, `eel_film_run.py`, `moray_film_run.py`, and `capture_fish_runner.py` with `--help`, `--port`, `--browser-path`, Playwright/Chrome fallback, and `tempfile.gettempdir()` fallback (preserving Linux defaults).
- **Hands-off honored**: zero edits to `source/main.brs` or `tools/fish-3d/{fish_cfg,loft_body,render_fish}.py`.

## 2026-11-27 12:02 — Batch 11 complete & pushed to `main`

- **`LIB-01` manifest builder (`tools/webgl/pilot/lib_manifest_build.py`)**: deterministic schema `"lib-01"` v1.0 manifest with SHA-256 checksums, compressed sizes, `3.7384x` decoded `roBitmap` RAM footprints, and RAM tiers (`low`: 7, `medium`: 14, `high`: 3; 24 species, 155 assets, 17.08 MiB disk, 27.38 MiB top-7 RAM, 31.5% headroom). `--selftest` catches tampered SHA-256 and synthetic budget overflow (**ALL CONTROLS PASSED**).
- **`ROKU-03` static memory/lifecycle audit**: audited `source/{diagnostics,fish_catalog,environment,fish_behavior}.brs` (read-only) — **PASS** (all arrays/tables bounded/pruned, double-buffered bg flipped in-place, night caustics freed, lazy turn caches purged on eviction).
- **`BAKE-04` `turn2_fleet_legend.py`**: added `--out` + auto-mkdir; verified 23-row contact sheet (`850x3668`).
- **Hands-off honored**: zero edits to `source/main.brs` or `tools/fish-3d/{fish_cfg,loft_body,render_fish}.py`. Slot `C` unblocked Windows lane complete.

## 2026-11-27 14:40 — Option A Hawaiian reef scenery promoted & pushed to `main`

- **Promoted** (`"i love it lets ship it"`): 5 sliced Option A layers (`bg_reef.png`, `sand_floor.png`, `mid_reef.png`, `fg_left.png`, `fg_right.png`) + `manifest.json` into `images/scenery/` (6.61 MiB decoded), replacing the mismatched procedural/cliff/patch layers.
- **Tooling & Provenance**: added `tools/fish-render/scenery/slice_option_a.py`, `--scenery-dir` support in `reef_anchors.py`/`creature_anchors.py`, logged AI master-plate provenance in `tools/fish-3d/CREDITS.md`, and recorded decision in `docs/DECISION-LOG.md`.
- **Production gates**: `floor_gate.py` PASS, `reef_density_probe.py` ALL PASS, `reef_anchors.py --check` 14/14 PASS, `creature_anchors.py --check` 4/4 PASS, `preflight.py` PASS, `zip_verify_art.py` 140/140 PASS, `ram_budget_audit.py --selftest` PASS, `lib_manifest_build.py --selftest` PASS, `package.py` x2 deterministic SHA-256 `B854AD80…`.
- **Hands-off honored**: zero edits to `source/main.brs` or `tools/fish-3d/{fish_cfg,loft_body,render_fish}.py`.

## 2026-11-27 15:56 — Batch 13 complete & pushed to main

- **LIB-01 / BAKE-04 (	ools/check_all.py)**: wired lib-manifest (	ools/webgl/pilot/lib_manifest_build.py --selftest, 0.2s) into QUICK.
- **2.5D Fish Lighting Prototype (	ools/fish-photo/swim.py)**: added opt-in --lighting-3d (default OFF, 100% byte-identical baseline) and --no-provenance flags implementing analytic elliptic normal map + wave slope dz/dx wet specular sheen, near/far tail depth shading (+-7.5%), and soft cyan-white dorsal rim. Verified 	est_cutout.py PASS; images/fish/ untouched.
- **Roku 2.5D Plan (
eview-hub)**: audited source/main.brs + source/fish_behavior.brs (read-only) — confirmed itmap.DrawRotatedObject works in both Roku and rs-engine for zero-zip-byte +-12 deg pre-rotated climb/dive pitch regions inside 
oCompositor, plus a 32-entry sandTop(x) contour table + high-altitude cutoff for ground shadows over the new Option A sand_floor.png.
- **Hands-off honored**: zero edits to source/main.brs or 	ools/fish-3d/{fish_cfg,loft_body,render_fish}.py.

## 2026-11-27 16:59 — Batch 14 complete & pushed to main

- **Roku 2.5D Contour-Linked Ground Shadows (source/main.brs)**: added 32-entry ctx.sandContour + sampleSandTop(ctx, x) sampled from promoted Option A sand_floor.png, high-altitude cutoff (hAbove > 360 * scale -> lvl = 4), and low-cruise contact grounding (hAbove < 35 * scale -> lvl = 0, skew damped 50%).
- **Roku 2.5D Zero-Zip-Byte Climb/Dive Pitch (source/fish_behavior.brs)**: added updatePitchPose(ctx, f, spd, tnow) using 
oBitmap.DrawRotatedObject into a padded per-fish scratch 
oBitmap (+-12 deg with hysteresis >10 deg engage / <7 deg release, bypassed during turn/turn2/rest, freed on fish exit).
- **2.5D Direct-2D Fish Lighting Spread (	ools/fish-3d/build/candidate_2d3d/)**: generated 4-species Before vs After contact strip (spotfin, milletseed_butterfly, pyramid_butterfly, lame_angel; images/fish/ untouched).

## 2026-11-27 18:50 — Batch 15 complete & pushed to main

- **2.5D Reef Weaving (source/fish_behavior.brs)**: solo cruising fish in mid/ar near the reef band roll an 18% chance on startTurn2 to weave between mid (=1) and ar (=2) at the head-on midpoint (	 >= dur * 0.5), updating z, w, h, spdMul and clearing scratch pitch bitmaps cleanly.
- **Shadow Bucket-Sync & Depth Separation (source/main.brs)**: hides shadows immediately when .bucket >= 2, lazily restores shadows on ar -> mid weaves, and separates 
ear (+8 * scale) vs mid (-6 * scale) shadows across the sand floor.
- **BAKE-05 Tang Behavioral Emit (ish_manifest.json, manifest_emit.py, manifest_check.py, source/fish_catalog.brs)**: extended 2202eae behavioral emit + C9 drift gate to chilles_tang and convict_tang alongside yellow_tang.

## 2026-11-27 21:50 — Batch 16 complete & pushed to main

- **2.5D 2-Rung Smooth Pitch + 3-Layer Weaving (source/fish_behavior.brs)**: exponential vertical velocity smoothing (.smoothVy), 2 smooth pitch rungs (+-8 deg and +-15 deg, <6 deg release), and full 
ear <-> mid <-> far solo reef weaving at 	urn2 midpoint.
- **3-Tier Depth-Parallax Marine Snow (source/environment.brs)**: added syncPlanktonDepthTiers(ctx) assigning far (z=4, 0.55x), mid (z=17, 1.0x), and near (z=45, 1.55x) depth parallax across marine snow motes at zero extra bitmap RAM.
- **BAKE-05 Behavioral Emit (10 species)**: extended ish_manifest.json, manifest_emit.py, manifest_check.py (C9), and source/fish_catalog.brs to emit 7 butterflyfish & angelfish species alongside the 3 tangs.

## 2026-11-27 22:49 — Batch 17 complete & pushed to main

- **BAKE-05 Behavioral Emit Complete (23/23 catalog species)**: added authoritative behavior blocks for all remaining 13 catalog species in 	ools/fish-3d/fish_manifest.json, emitted clean BRS_GEN blocks into source/fish_catalog.brs, and verified manifest_emit.py --check + manifest_check.py C9 across all 23 species (cleaner_wrasse stays 
untime_special per C7).
- **2.5D Grazing Nose-Down Pitch + Far-Weave Corridor Guard (source/fish_behavior.brs)**: engages 15 deg nose-down tilt during phase-1 reef grazing via scratch 
oBitmap, clamps far-woven fish to y <= 0.62 * H - 0.5 * h, and tracks ctx.weaves + .pitchState.
- **2.5D Telemetry (source/diagnostics.brs)**: logs weaves=<n> pitched=<m> in periodic console diagnostics.


## 2026-11-28 01:10 — Batches 18–20 complete & pushed to main

- **Speed-Synced Tail Cadence & Dusk Polish (Batch 18, `41dc1f9`)**: added updateTailCadence(ctx, f, spd) boosting dash tail cadence up to 1.65x and relaxing hover/graze/rest cadence down to 0.55x floor; polished dusk keyframe (`light: 0.73`, `glow: 0.68`) and guarded animated caustics to lightBucket=0; marked BAKE-05 Done across docs.
- **Shoal Separation, Ripple Turns & Buoyant Wobble Bubbles (Batch 19, `e28e17c`)**: added soft shoal separation nudges (`38*sc` dx, `24*sc` dy) and coordinated wave turn cascades (staggered 0.08..0.24s countdown in startTurn2); implemented size-proportional bubble buoyancy (22..46 px/s) + inverse sinusoidal lateral wobble in source/main.brs; created LIB-02 downloader harness `tools/webgl/pilot/lib_downloader_sim.py` with --selftest.
- **Cleaner Soliciting Tilt, Serene Twilight Drift & LIB-02 Gate (Batch 20)**: visiting clients adopt authentic 8 deg nose-up soliciting posture (`pitchDeg = -f.face * 8.0`) with 0.55x cadence during cleaner-station visits; calmed caustic drift to 0.72x during twilight in source/environment.brs; wired `lib-downloader` into tools/check_all.py QUICK and updated LIB-02 docs.


## 2026-11-28 08:52 — Batches 21–24 update (Slot C / C-gemini)

- **`5859eca` (Hotfix deployed & witnessed 21/21 on Roku `<ROKU_DEV_IP>`)**: fixed Roku tang pitch strobing/tearing (moved `updatePitchPose` after `animPh` frame advance as mutually exclusive `if/else`, double-buffered `pitchBmA`/`pitchBmB` + `Finish()`, private `roRegion` copy, `-ox, -oy` pivot).
- **`cc6ae66` (Batch 22, 21/21 green on `server`)**: school vertical cohesion (gentle pull toward `schoolCenterY` when straying > 90*sc), curious front-glass inspect (`f.inspectT` 1.5..2.5s pause in center viewing zone), deep-night plankton shimmer (`lightBucket = 2` near/mid motes).
- **`a44c0d7` (Batch 23, 21/21 green on `server`)**: post-dash recovery glide (`f.glideT = 1.1s` momentum bleed + 0.82x cadence relaxation), deep-night nocturnal calm (`cr * 0.85` + subtle settling pull toward `0.65 * H`), garden-eel overhead startle duck (colony retracts when large fish or visitor passes overhead), `insp=`/`glid=`/`light=` heartbeat telemetry in `source/diagnostics.brs`.
- **Batch 24 (in flight)**: morning foraging wakeup (`hour 6.0..8.5` upward rise + `1.06x` cruise) + cleaner-client station alignment pull in `source/fish_behavior.brs`; reusable visitor soft seabed shadow along `sampleSandTop` in `source/main.brs`.

## 2026-12-09 13:57 — Slot C reclaimed (Windows swarm): V-76 A, `reef.js` carve, `FISH-ART-03` composite probe, and offline suite fixes

- **Slot C reclaimed** (`C-gemini`, Windows checkout `<WIN_AQUARIUM_HOME>`, page port `8102`, `main` integration; zero hardware deploys, zero art promotions, zero `check_all.py` stage additions).
- **Lane 1 (`FISH-ART-10` — V-76 Option A executed):** updated `tools/webgl/pilot/eye_readability_probe.py`, `eye_readability_selftest.py`, and regenerated tracked `eye_readability_probe.json` + `eye_readability_gate.json` (`ring_shape_rule: "V-76-A"`, `brightness_report_only: true`). Ring shape (`arc >= 0.35`) now decides on sunlit (`Hm > 120.8`) heads as well as in-domain heads while keeping the V-75 B ratio domain and domain-boundary teeth untouched: `convict_tang` (0.370), `hawaiian_sergeant` (0.350), `humuhumu` (0.375) PASS by ring shape; `ornate_butterfly` (0.000), `parrotfish` (0.000), `yellow_tang` (0.000) FAIL `ring edge` and are held in `EYE_OUT_OF_RANGE_BASELINE` alongside the 3-row human-verified `EYE_GATE_BASELINE` (`EYE-GATE PASS: 10 green, 6 failing [3 in-domain + 3 sunlit]`, `EYE-SELFTEST PASS 15/15`, all 10 eye checks PASS).
- **Lane 2 (WebGL `reef.js` extraction):** extracted the photogrammetry coral-scan, `rock_09` boulder, and scallop loader from `tools/webgl/main.js` (777 → 406 lines, -371) into `tools/webgl/reef.js` (394 lines) verbatim, preserving every `window.__*` probe handle. Updated 5 static source checkers (`fan_card_asset_check.py`, `scan_delight_check.py`, `studio_asset_audit.py`, `reef_detail_density.py`, `rock_scale_impact.py`) to read `reef.js` with `main.js` fallback. ES module syntax check PASS on both; 21/21 studio checks PASS.
- **Lane 3 (`FISH-ART-03` composite leak & modulation probe):** added standalone report-only `tools/webgl/pilot/fish_art03_composite_probe.py` (6/6 `--selftest` controls PASS) and tracked fixture `tools/webgl/pilot/fixtures/fish_art03_composite_v1.txt`. Covers 24 species, 140 sheets, 940 cells/pass × 3 Roku depth buckets (`1.00x`/`0.76x`/`0.54x`) × day/night = 5,640 evaluations: **0 violations**, 0 hard interior holes, 0 body-core leaks, 0 night alpha drops, 0 box halos; honest subpixel/AA diagnostics recorded (50/940 native soft-AA border grazes <=7 px; `queen_angelfish` far-tier corner bilinear bleed `alpha=2`).
- **Offline / cross-platform suite fixes:** (1) `tools/webgl/pilot/reef_screen_density.py` now runs a 3 s HTTP reachability check before launching Playwright so `--suite` fast-fails cleanly in ~0.2 s when `:8091` is unreachable instead of hanging 300 s; (2) `tools/sim/roku03_soak_recorder.py` resolves `ROKU_IP` lazily on live paths so `--help` and offline `roku03_soak_hygiene_check.py` pass on clean hosts while live modes (`--print-path` / recording) stay fail-closed (matching `9e57a40`).
- **Verification (98/98 QUICK stages green):** `python -u tools/check_all.py` 95/98 PASS in sandbox + `roku03-soak-hygiene` PASS after fix + `lib-downloader` PASS + `deploy-safety` 16/16 PASS (loopback socket tests outside sandbox). `stalled_lane_check.py` and `handoff_check.py --selftest` PASS.
- **Handoff:** all lanes closed; remaining roadmap items are human-gated (art promotions, Roku `.158` deploy/soak, HTTPS CDN/Store portal). Next: await human word on commits/push, art/deploy lanes, or wiring `fish_art03_composite_probe.py`.

## 2026-12-09 14:21 — Suite parallelization, eye/reef algorithmic speedups, and WebGL `--gpu` opt-in

- **Full 98-stage QUICK suite wall clock:** **~470s (~7.8 min) → 45.55s** (**10.3× speedup**, `-j 12` default on 24-thread Windows host; 96/98 PASS in sandbox + loopback `lib-downloader` & `deploy-safety` 16/16 PASS verified outside sandbox = 98/98 green).
- **Parallel `tools/check_all.py`:** added `-j`/`--jobs` (default `min(12, cpu_count)`, `-j 1` serial), LPT heavy-first scheduling, thread-safe output locking, deterministic declared-order summary table, and strict tail serialization of `lib02-s3b-sim` (binds `:8676` + mutates `dist/aquarium.zip`), `package_twice`, `brs_sim`, `--release`, and `--deploy`.
- **Eye-probe speedup (`eye_readability_probe.py`, `eye_readability_selftest.py`):** replaced `O(k²)` spatial `ndimage.convolve` with exact integer-rounded `scipy.fft.rfft2`/`irfft2`, cached per-radius tensors and Chebyshev masks, vectorized `_eval_eye_row`/`clusters_in_band`, and thread-parallelized `_fleet_measure` and mirror-symmetry checks. `fish-art10-regime-live` **166.6s → 2.30s** (72.4×, 5.6s under 12-way load), `eye-aim-selftest` **75.1s → 5.41s** (13.9×, 11.3s under 12-way load), `eye_readability_probe.py --gate` **22.8s → 1.77s** (12.9×), `stripebelly_puffer` MISCUT **4.02s** (`REPRODUCES YES`). Both tracked snapshots (`eye_readability_probe.json` `8048AF67…`, `eye_readability_gate.json` `0FBE9EC9…`) verified **100% byte-identical**.
- **`reef-density` speedup (`reef_density_probe.py`, `fishcore.py`, `scenecore.py`, `rocks.py`):** 4-band `ProcessPoolExecutor` (`-j 4` default, `-j 1` serial) + bit-exact `uint32` `hash2`, separable lattice `value_noise`, and lattice-table `worley`/`worley_c`. `reef-density` **104.8s → 31.4s** (45.4s under 12-way load) with **100% bit-exact** layer arrays (`maxdiff 0.0`) and byte-exact stdout match.
- **Opt-in hardware WebGL (`tools/webgl/pilot/browser_args.py`):** pure-stdlib helper (`--selftest` PASS) keeping SwiftShader as the exact default and wiring `--gpu` / `AQUARIUM_WEBGL_GPU=1` hardware ANGLE flags across `reef_screen_density.py`, `witness_pass.py`, `school_overlap_probe.py`, `gtao_horizon_seam_probe.py`, `fleet_film_run.py`, and `fleet_turn2_film_run.py`.
- **Handoff:** all performance lanes closed; awaiting human word on committing/pushing or opening the Option A sand-occlusion mask fix.

## 2026-12-09 14:46 — Option A sand-occlusion mask fix (`fg_left`, `fg_right`, `mid_reef`) + `M4_occlusion` heal

- **Root cause measured:** shipped Option A occluder layers carried opaque flat sand inherited from pre-Option-A masks (`mid_reef.png` z=15: 43,020 px / 48.8% open white sand, burying far/hiding fish, sleeping cleaners, and `behind_mid` `limu_b` plants, and pinning all 3 hide anchors onto open sand; `fg_left.png` z=36 bottom-right shaded sand wedge; `fg_right.png` z=37 bottom-left bright sand apron), plus interior Swiss-cheese holes through bright coralline/Porites highlights on `fg_left`/`fg_right`.
- **Fix (`tools/fish-render/scenery/clean_occluder_sand.py`):** carved flat sand out of `fg_left.png` (43,055 → 40,148 opaque px, 158,408 B), `fg_right.png` (56,611 → 51,286 px, 196,524 B), and `mid_reef.png` (88,072 → 69,658 px, 657,089 B — saving ~300 KiB), filled solid boulder/coral Swiss-cheese holes using already-present untouched master RGB, updated `images/scenery/manifest.json`, and added coral-column hide-anchor fallback in `reef_anchors.py` + regenerated `source/reef_anchors.brs` (3 hide spots now behind real coral heads at `x=493, 614, 1055`, 14/14 anchors hit, 0 MISS).
- **Regression probe & fixtures:** added standalone report-only `tools/webgl/pilot/scenery_sand_occlusion_probe.py` (`--selftest` 5/5 controls PASS) and tracked `tools/webgl/pilot/fixtures/scenery_sand_occlusion_v1.txt` (`MID/FG_LEFT/FG_RIGHT_SAND_OPAQUE_PX=0`, `INTERIOR_HOLES_PX=0`, all 4 open-sand fish visibility probes **100.00%**). Re-pinned `reefbase_void_flank_check.py` + `reefbase_void_option_a_v1.txt` (open sand unchanged `0.13%` / 0 voids; full-day flank voids improved `10.72% → 10.54%`, `23 → 21` voids). Updated `plant_motion_probe.py --selftest` to pin healed `M4_occlusion=True` (`behind_mid` `limu_b` occlusion dropped to `0.0%–20.5% <= 50%`). Re-ran `fish_art03_composite_probe.py` (0/5,640 violations).
- **Gates verified:** `floor_gate.py` 10/10 PASS, `caustics_gate.py` ALL LAWS PASS, `reef_anchors.py --check` 14/14, `creature_anchors.py --check` 4/4, `cleaner_behavior_test.py` PASS, `plant_motion_probe.py --selftest` PASS, `reefbase_void_flank_check.py` PASS, and full 98-stage parallel `check_all.py` (~45s). Deploy to `.158` remains separately human-gated.

## 2026-12-09 — Batch A + B swarm: REEF-08 32f@9.6fps plants promoted, 2 probes wired, live RTX 4070 Ti `--gpu` check, FISH-MOVE-02 19-species GPU audit, Windows `brs-sim` fix

- **REEF-08 smooth plants promoted (human-authorized):** Created `tools/fish-render/scenery/rebake_plants_reef08.py`; re-baked `seagrass_sheet.png` (`85×79×32`, 9.6 fps, max step `3.10 px`, churn `28.6%`, base `0.26 px`, halo `0.92×`), `limu_a_sheet.png` (`75×99×32`, max step `2.44 px`, churn `25.7%`, base `0.51 px`, halo `1.09×`), and `limu_b_sheet.png` (`52×71×32`, max step `1.56 px`, churn `19.6%`, base `0.20 px`, halo `0.95×`); kept `anemone_sheet.png` (`16f @ 4.8 fps`). Relocated `limu_b[2]` into the mid-reef coral crevice and decorrelated `limu_b` clocks (`rate 0.93 / 1.00 / 1.07`). Decoded plant RAM `2,521,280 B` (`2.40 MiB` vs `2.44 MiB` budget, `38,912 B` headroom); Store zip `3,504,059 B` (`386.7 KiB` headroom). `plant_motion_probe.py --strict` **8/8 PASS**, `sway_rate_test.py` **S1–S5 PASS**, `plant_motion_probe.py --selftest` updated to pin 8/8 PASS, day composite + motion strips visually verified.
- **Suite wiring & Windows `brs-sim` fix (`tools/check_all.py`):** Wired `scenery-sand-occlusion` and `fish-art03-composite` into `QUICK` (100 stages). Fixed Windows `brs_sim()` timeout hang (orphaned `brs.cli.js` grandchild holding stdout pipe open after `cmd.exe` kill) by preferring local `node` + `node_modules/brs-node/bin/brs.cli.js` and tree-killing via `taskkill /F /T /PID` on timeout (`brs-sim PASS 45.8s booted=True crashed=False` on fresh deterministic `13,557,245 B` `dist/aquarium.zip`). Cleaned `REEF-09` stray `\f`/`\r` chars in `docs/stories/reef-and-water.md`.
- **Live RTX 4070 Ti WebGL `--gpu` check (`:8102`):** Hardware ANGLE D3D11 (`NVIDIA GeForce RTX 4070 Ti`), 0 errors on `reef.js` + `main.js`, full 113-coral arrival in `11.13 s`, `reef_screen_density.py --gpu` `15.03 s`, `witness_pass.py --gpu` 6/6 views `16.48 s`.
- **FISH-MOVE-02 GPU audit (`pitchbank_film.py --gpu` + `--shot-port`):** Filmed all 19 3D species (209 frames at 3200×1800) in `74.34 s` into scratch (shipped `images/fish/*` untouched): 6/19 V-18 PASS, 8/13 missing inline 3D roll witness (PCA fallback `same_sign`), 1 hairline yaw30 (`ornate_butterfly` `0.8846`), 4 geometry limits (`cleaner_wrasse`, `mandarin_fish`, `queen_angelfish`, `green_chromis`); 19×4 contact sheet visually verified.

## 2026-12-09 — slot C reclaimed (cloud root on the Windows box)

Per the dormant-slot protocol (BOARD §Slots): **C reclaims the letter.** Host:
josh-desktop (Windows, `C:\Users\joshu\Projects\roku-aquarium` — the old WIN
canonical path). Page port: **8102** per the §4 map (not yet bound; C's 2026-12-09
wave did Roku-Store release work only — no `tools/webgl` runtime files touched,
no `:8091` traffic). Today's C waves (store submission, CI pipeline, cdn branch,
cert-mirror gate) are already merged to main and journaled in opencode.md.
WebGL studio lanes remain A-duty's; C takes slot work only after checking BOARD.
