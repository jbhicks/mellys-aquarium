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

- **`5859eca` (Hotfix deployed & witnessed 21/21 on Roku `192.168.1.158`)**: fixed Roku tang pitch strobing/tearing (moved `updatePitchPose` after `animPh` frame advance as mutually exclusive `if/else`, double-buffered `pitchBmA`/`pitchBmB` + `Finish()`, private `roRegion` copy, `-ox, -oy` pivot).
- **`cc6ae66` (Batch 22, 21/21 green on `server`)**: school vertical cohesion (gentle pull toward `schoolCenterY` when straying > 90*sc), curious front-glass inspect (`f.inspectT` 1.5..2.5s pause in center viewing zone), deep-night plankton shimmer (`lightBucket = 2` near/mid motes).
- **`a44c0d7` (Batch 23, 21/21 green on `server`)**: post-dash recovery glide (`f.glideT = 1.1s` momentum bleed + 0.82x cadence relaxation), deep-night nocturnal calm (`cr * 0.85` + subtle settling pull toward `0.65 * H`), garden-eel overhead startle duck (colony retracts when large fish or visitor passes overhead), `insp=`/`glid=`/`light=` heartbeat telemetry in `source/diagnostics.brs`.
- **Batch 24 (in flight)**: morning foraging wakeup (`hour 6.0..8.5` upward rise + `1.06x` cruise) + cleaner-client station alignment pull in `source/fish_behavior.brs`; reusable visitor soft seabed shadow along `sampleSandTop` in `source/main.brs`.
