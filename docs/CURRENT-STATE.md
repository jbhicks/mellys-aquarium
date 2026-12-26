# Current state — handoff for a session move

> **The live human-decision list moved to [`APPROVALS.md`](APPROVALS.md)**
> (2026-11-21). Keep it current; the stale roll-call below is kept for history.

## Status snapshot — 2026-12-26 (`v0.25.54` — **Melly's Oceanarium** scheduled on Roku Store; `v1.1.0` async CDN plan locked in roadmap)

- **Open sign-offs: 0 (`V-01`..`V-82` all signed and cleared on `/verify.html`).**
- **Roku Store launch scheduled (`APPROVALS` rows 125–126):** **Melly's Oceanarium (`v0.25.54`)** is uploaded, dressed (`540×405` poster + 5 `1920×1080` live phase screenshots), and **scheduled for release** on Roku Developer Dashboard channel `902033` using the signed 7-species offline starter package (`MellysOceanarium_0.25.54.pkg`, `3,576,752 B <= 4,194,304 B`, `libBaseUrl() = ""`, instant `< 1 s` cold boot).
- **`v1.1.0` Post-Launch Roadmap (`LIB-03`, human decision Option 1):** Keep the scheduled `v0.25.54` Store release untouched; next release **`v1.1.0`** replaces synchronous `libSpikeRun()` with non-blocking `roUrlTransfer.AsyncGetToFile` background streaming inside `runAquarium()` + `--cdn-url` Store packager/CI wiring to unlock all **24 species** (`47` sheets / `2.79 MiB` live on `origin/cdn` `c92e43f`) for Store users without affecting cold-boot speed, paired with a 24h hardware soak on `.158`.
- **Rebrand to `Melly's Oceanarium` (`v0.25.54`, `APPROVALS` row 125):**
  - Updated `manifest` (`title`/`screensaver_title = Melly's Oceanarium`, `build_version=54`), `components/SettingsScene.xml`, `source/settings.brs`, `tools/store_branding.py`, `tools/roku_packager.py`, `.github/workflows/release-device.yml`, and `docs/store-assets/{LISTING,README}.md`.
  - Regenerated & visually verified all Store posters (`docs/store-assets/poster_{1920x1080,540x405}.png`) and rich 112-color in-package icons/splashes (`images/{icon,splash}_{hd,fhd}.png`, `241,707 B < 256,000 B`; preview `tools/webgl/shots/POLISH-v54-oceanarium-brand.png`).
  - Built & verified `dist/aquarium-store.zip` (`3,573,727 B`, `3.57 / 3.90 MB`, headroom `326,273 B` / `318.6 KiB >= 200 KiB` floor, `md5 = 8a7eeec90d03f44cbe7f6a9a1e601c85`, `sha256 = 62f39bfde0af09b77ce10684008f7a60d2ea25e96c49534f17da3fd6284abe74`, `preflight --store` PASS, `cert_mirror` 20/20 PASS, `settings --selftest` 9/9 PASS, `rc_preflight` 8/8 PASS) and full-fleet `dist/aquarium.zip` (`13,350,663 B`, `sha256 = 0934fd3bd9bff72574f14d2e5dd667fc942b8d5326a4eda7badff8841b16`).
  - Signed **`dist/MellysOceanarium_0.25.54.pkg`** on Melly's Roku (`.158`, `3830R` OS `16.0.4`, existing `genkey` lineage, `install ok: True`): **`3,576,752 B`** (`<= 4,194,304 B` Cert 3.7 ceiling, `Roku` magic `True`, `sha256 = f6f9e858c85291068cfce684758126856fa4251001b111f8c9828184cd78aeae`), archived outside git (`chmod 600`) at `~/backups/mellys-aquarium/MellysOceanarium_0.25.54.pkg`, and staged for LAN download on `:8094`.

## Status snapshot — 2026-12-26 (`v0.25.53` Store `.pkg` signed on `.158` & backed up outside git; Store build installed & compiled cleanly)

- **Open sign-offs: 0 (`V-01`..`V-82` all signed and cleared on `/verify.html`).**
- **Signed Roku Store `.pkg` ready for Partner Portal upload (channel `902033`, `APPROVALS` row 124):**
  - Built & verified `dist/aquarium-store.zip` (`3,572,808 B`, `3.57 / 3.90 MB`, headroom `327,192 B` / `319.5 KiB >= 200 KiB` floor, `md5 = 3f1e7e21681edb5bbeb82ae283513683`, `sha256 = c906ae3defafcd2629911c3e7a47adebe8ed14ec933d59e03cba51cb47d8e1a0`, `preflight.py --store` PASS, `cert_mirror.py` 20/20 PASS) and full-fleet `dist/aquarium.zip` (`13,349,746 B`, `sha256 = fd7eddda259aaeb1a612dcb79fdca7fcdde193d1a8121378ca80266428b42215`).
  - Signed **`dist/MellysAquarium_0.25.53.pkg`** on Melly's Roku (`.158`, `3830R` OS `16.0.4`) via `tools/roku_packager.py` using the existing `genkey` lineage (`dev_key: true`, never re-keyed): **`3,575,824 B`** (`<= 4,194,304 B` Cert 3.7 ceiling, `Roku` magic verified, `sha256 = 46d190dfdac107caac59254f0ba027700a90b9c1dafcbcd3136200229fb02fec`).
  - Archived a `chmod 600` non-git Rekey backup at `~/backups/mellys-aquarium/MellysAquarium_0.25.53.pkg` (exact matching `sha256`).
  - **Device state on `.158`:** `aquarium-store.zip` (`v0.25.53`) is installed and verified on-device (`install ok: True`, `package identity: MATCH`, `Compiled '', id 'dev' in 165 ms`, `AppCompileComplete Duration(470 ms)`, `0` errors; port `8087` held by another LAN host).
- **Remaining human publishing steps:** (1) Check/upload `MellysAquarium_0.25.53.pkg` + refreshed `docs/store-assets/` posters & 5-phase screenshots on Roku Developer Dashboard (channel `902033`), (2) optional quick on-TV `SettingsScene` check (`REL-04`) while Store `v0.25.53` is installed on `.158`, and (3) explicit launch word to tag `v1.0.0` + publish the GitHub Release with `dist/aquarium.zip`.

## Status snapshot — 2026-12-25 (v0.25.53 Wave-1 visual polish + unified attestation refresh; `.158` remains on v0.25.52 until deployed)

- **Open sign-offs: 0 (`V-01`..`V-82` all signed and cleared on `/verify.html`).**
- **Device state:** Melly's Roku (`.158`, `3830R`, OS `16.0.4`) remains on **`v0.25.52`** (idle fish-art budget sweep, `ae10834`) until `v0.25.53` is built, CDN-published, and explicitly deployed by human word.
- **Wave-1 visual polish commits landed (`a4a1dd6`..`d801ef1`) & `v0.25.53` version bump (`manifest` `build_version=52 -> 53`, `screensaver_private=0`):**
  1. **`a4a1dd6` (Cool dusk twilight tinting):** cooled water/fish tinting during the `sunset -> dusk` transition; locked by `environment_laws.py` (`8/8` PASS, `E8_dusk_twilight`).
  2. **`70343ef` (3D bank climb-cell contrast/saturation parity):** restored climb-cell contrast & saturation across 11 3D banked species and added permanent climb-parity guard (`bank_art_check.py` `18/18` PASS, `--selftest` `9/9` PASS, `max |dL_cl| = 4.9`, `max |dS_cl| = 0.036`).
  3. **`d3b3d67` (Parrotfish `uBob` stabilization & 6 cruise sprite polishes):** added `bob: 0.012` on `parrot` in `tools/webgl/fish.js` (y-centroid span `2.04 px <= 2.5 px`) and polished 7 cruise `_r`/`_l` sheet pairs (`achilles_tang`, `cleaner_wrasse`, `garibaldi_damselfish`, `moorish_idol`, `ornate_butterfly`, `parrotfish`, `queen_angelfish`; exact `WxH`, 12-frame stride, byte-exact `_l` mirrors, zero border clipping).
  4. **`d801ef1` (Option-A scenery slice polish):** smoothed sunlit open-sand transition (`open_sand_p50 112.77 -> 189.75`, open-sand `<25` luma `0.13% -> 0.04%`, `0` voids), made `fg_right.png` flush at `y=720` (`0` sand sliver), lifted bottom-left crevice pocket (`0/1625` px `<12`), and un-cropped `mid_reef.png` coral crowns (`floor_gate.py` `10/10` PASS).
- **Unified post-merge attestation refresh (`v0.25.53`, zero new external assets logged in `tools/fish-3d/CREDITS.md`):**
  - `facing_calibration.json`: recalibrated `achilles_tang` (`0.97/0.67`), `moorish_idol` (`0.96/0.71`), `ornate_butterfly` (`0.95/0.81`), and `parrotfish` (`0.98/0.68`) against `bf67fdc` (`sheet_facing_probe.py` PASS).
  - `legend_attestation.json`: rebuilt 24-row fleet legend attesting all `48/48` roster sheets (`legend_gate.py` PASS).
  - `tools/fish-3d/fish_manifest.json` (`manifest_check.py` OK), `turn2_moorish_idol_{r,l}.png` height-matched (`0.937x` premultiplied-alpha bicubic + `sheet_repair`, `pose0` `128x103`, `IoU=0.875`, `dx=1.02 px`) with refreshed `turn2_report.json` + `turn2_art_gate.json` (`turn2_check.py` `24/24` PASS, `eye_readability_probe.py` `moorish_idol PASS`), & `v1_parity_gate.json` (`v1_parity_check.py` `13/13` PASS).
  - `tools/webgl/pilot/lib_manifest_build.py`: refreshed `cleaner_wrasse_{l,r}` Adler-32 sentinels (`68,265 B` / `e05c9f99`, `68,499 B` / `097befb1`; `--selftest` PASS).
  - `tools/lib_cdn_bundle.py`: refreshed `store-delta` pins (`17` species, `47` sheets, source `2,999,535 B` / `source_sha12 = 2e8256d3dc75`, Linux-canonical optimized `2,927,377 B` / `2.79 MiB` / `manifest_sha12 = 7329e9d8fac4`; `--selftest` ALL CONTROLS PASSED).
  - `fleet_palette_census_v3.txt` + `fleet_palette_census_check.py`: refreshed 24-species method-v2 frame-6 totals (`y/o 34.6%`, `green 10.5%`, `cyan 21.6%`, `blue/violet 3.5%`, `pink 2.3%`, `red 8.6%`, `white/grey 16.5%`, `dark 2.3%`; `--selftest` `3/3` PASS).
  - `reefbase_void_option_a_v1.txt` + `reefbase_void_flank_check.py`: refreshed exact layer SHA12s (`mid_reef 3747d7fe4313`, `sand_floor 793ad3a4838f`, `fg_left f09399044249`, `fg_right c335cfb86688`, `bg_reef f5d13009f95b`) and improved dark-pocket counts (`open_sand 0.04%` / `0` voids, `static 3.07%` / `4` voids, `full_day 2.95%` / `6` voids; live + `--selftest` PASS).

## Status snapshot — 2026-12-25 (v0.25.51 on-TV visual sign-off closing 5 stories, deployed + VERIFY OK on `.158`, `origin/cdn` refreshed, 7 verified realism branches)

- **Open sign-offs: 0 (`V-01`..`V-82` all signed and cleared on `/verify.html`).**
- **Human on-TV visual verification (`v0.25.51`, 2026-12-25, `APPROVALS` row 123):** human eye pass on live `v0.25.51` (`0ee3961`) on `.158` confirmed *"all those things are looking pretty good"*, closing **`FISH-ART-03`**, **`FISH-ART-09`**, **`FISH-MOVE-02`**, **`REEF-04`**, and **`REEF-08`** as **`Done`** (and closing `APPROVALS` rows 97, 98, 101, 102). **`REEF-05`** batch 1 is also landed (`5d05fc7`: 10 hero `coralFinger` bommies replaced with CC0 *Porites compressa* scan). **`REL-04`** remains open for explicit on-TV `RunScreenSaverSettings` click-through confirmation.
- **Remaining v1.0.0 release items:** (1) `S3b-dev` CDN + 24h RC variant soak on `.158` (closing `LIB-01`/`LIB-02`/`REL-02`/`ROKU-03`/`ROKU-05` and `REL-03` `< 2.5 s` cold-boot), (2) `REL-04` explicit on-TV Settings click-through & reboot persistence confirmation, (3) `genkey` offline backup (DevID + password + signed `.pkg` outside git, without re-running `genkey`), and (4) Store review of channel `902033` + explicit human launch word & `v1.0.0` tag.
- **Production deploy to `.158` (`v0.25.51`, 2026-12-25, `0ee3961`):** `dist/aquarium.zip` (`14,197,961 B`, `md5 = 65ca3c67b301ca730e3ec3050ad38ef1`, `sha256 = d2018aa2caf0c24eecdbf9c9155b5e2e0a95d45e772f685a17bff8a772489414`) built from `0ee3961` (`121/121` `--release` PASS, `107/107` pre-deploy gate PASS, `origin/cdn` `dcbfbc6` verified `HTTP/2 200` with `47` sheets / `2,978,276 B` / `library.json sha12 = fb1ef8f9bfba` / `source_sha12 = 6038234f2912`), installed (`install ok: True`, exact on-device `size=14197961 md5=65ca3c67b301ca730e3ec3050ad38ef1` match; port-8085 compile `164 ms`, `AppCompileComplete 468 ms`, `5` warnings down from `26`, `0` errors), and **witnessed RUNNING** on Melly's Roku (`3830R`, OS `16.0.4`): `verify_deploy.py --label=PRODUCTION` exited **0** (**`VERIFY OK: identity + runtime evidence [PRODUCTION]`**, `package identity: MATCH (aquarium.zip)`, `runtime: RUNNING via <screensaver> id=dev v0.25.51: Melly's Aquarium`).
- **7 verified realism swarm branches integrated into `v0.25.51`:**
  1. **`61aaaab` (Caustics L5 parity & smoothstep `BANDS`):** normalized `caustic_{a2,a3,b2,b3}.png` in `tools/fish-render/scenery/caustics.py` + locked L5 coverage parity in `caustics_gate.py`; measured coverage holds balanced across all 3 cycles (`a: 17.29%/16.68%/14.64%`, `b: 20.75%/18.51%/17.51%`, replacing Round-1's `0.94%` single-dot collapse).
  2. **`df56034` (Sim single-pass compositor):** patched `brs-engine` `roCompositor.drawSprites()` in `tools/sim/web/server.py` (`X-Compositor-Patch: patched`) so live browser simulation matches Roku single-pass straight-alpha compositing (eliminating milky caustic blotches and solid navy shadow bars).
  3. **`5d05fc7` (REEF-05 batch 1 hero *Porites compressa* studio scan):** replaced 10 hero-distance procedural `coralFinger` bommie slots in `tools/webgl/coral.js` + `tools/webgl/reef.js` with the already-credited Smithsonian NMNH CC0 `Porites_compressa_divaricans_SI_CC0_150k.glb` scan.
  4. **`52c5a31` (BrightScript water/lighting/motion realism + `FM11-REALISM-LOCKS`):** retired daytime static `drawRayBand()` Mach rings (`shafts.png` at z=20 cleanly behind near fish), tuned Day `mid #1678A8` + golden-amber Sunset (`#D87A4A -> #4A5C8C`) + Night `lightFactor(2)=0.45` / cool `nightCast [0.90,0.98,1.14]` / dimmed night bubbles / nocturnal startup weighting, added per-bucket mid/far `turn1`/`turn2` scaling & depth tinting (eliminating 1.32×–1.85× balloon pops), added live `bankPose` curvature/flee triggers, scaled cleaner wrasse to `0.72x` (`72x22`) with `turn2` flips, widened school/night spacing (`minDx 1.25 / minDy 1.05`, `±8%` speed jitter, staggered nocturnal settling), and locked with `FM11-REALISM-LOCKS` + `environment_laws.py`.
  5. **`7c754ca` (Cleaner re-skin guard):** reset `turnT`/`turnDkey` on light-bucket re-skin and guarded missing `turnArt` in `source/fish_behavior.brs` + `source/main.brs`.
  6. **`e9e64e3` (REEF-08 living plant realism & grounding):** upgraded `tools/fish-render/scenery/rebake_plants_reef08.py`, `images/scenery/{seagrass,anemone,limu_b}_sheet.png`, and `images/scenery/manifest.json` — separated `seagrass` tufts (`277,608` & `903,612`) without dark oval drop-shadows, tucked warm coralline-amber `anemone` (`128,611`) into the `fg_left` basalt crevice, and grounded `limu_b[0]` (`447,382`) behind mid-reef coral.
  7. **`270fe9a` (Direct-2D halo removal, 2.5D swim wave & 5 legacy `turn_` refreshes):** added `bleed_edge_rgb()`, `resize_rgba_clean()`, adaptive defringe, `body_flex` foreshortening, and trunk-only 2.5D flank shading (`body_shade`) in `tools/fish-photo/swim.py`; re-baked all 7 direct-2D photo species across `swim`/`turn`/`turn2` (`edge luma delta` cut 40–80%, fluid swim undulation ~2×), refreshed 5 dark/wrong-size legacy `turn_*.png` sheets (`green_chromis`, `mandarin_fish`, `garibaldi_damselfish`, `pacific_blue_tang`, `queen_angelfish`) directly from `turn2` cells 1..3, trimmed `cleaner_wrasse` saturation (`mean_sat 0.705 -> 0.664`), and refreshed all fleet attestations + CDN store-delta pins (`2,978,276 B` / `2.84 MiB`, `source_sha12 6038234f2912`, `manifest_sha12 a49375cc640a`).
- **Round-2 combined visual audits on `270fe9a` (`X-Compositor-Patch: patched`) — BOTH TV-READY:**
  - **Scenery & atmosphere audit (`scenery-scout`):** verified Dawn (`7.35`), Day, Sunset, and Night `1280x720` captures + `t=2s/14s/26s` caustic evolution — zero Mach rings, balanced evolving sand caustics, cohesive golden-hour Sunset, natural moonlit Night, grounded living plants (screenshots in gitignored `tools/webgl/shots/ROUND2-scenery-{dawn,day,sunset,night}.png`). Remaining pre-existing Option-A static PNG items (`sand_floor.png` tone cliff pinned by G2, minor bottom-left `fg_left`/`fg_right` trim) are human art-gated, non-regressions.
  - **Fish realism audit (`visual-scout`):** verified Day, Sunset (`17.45`), Night (`22.50`), 72-frame Day motion capture, and 24-species zoomed sprite/delta audits — all 6 Round-1 high-impact findings PASS (`88` live `[bank]` events vs `0` in Round 1, `nightfish=13` nocturnal startup spawn, `72x22` cleaner `turn2` flips, direct-2D halos gone, doubled swim flex, organic spacing; screenshots/GIF in gitignored `tools/webgl/shots/ROUND2-fish-{day,sunset,night}.png` & `ROUND2-fish-motion.gif`).
- **Final Round-2 polish & `v0.25.51` RC prep:** added `0.45s` post-release cooldown (`f.bankRelT`) in `source/fish_behavior.brs` `bankPose()` to prevent brief `rel -> eng` flickers 25 ms apart (caught in Round-2 Day audit), locked it in `tools/sim/fish_motion_laws.py` (`FM09-BANK`), bumped `manifest` `build_version=50 -> 51` (`v0.25.51`, `screensaver_private=0`), and recorded `v0.25.51` provenance (zero new external assets) in `tools/fish-3d/CREDITS.md`.

## Status snapshot — 2026-12-24 (v0.25.50 deployed + VERIFY OK on .158, 24/24 symmetric turn2, CDN 47-sheet parity, 0 open sign-offs)

- **Open sign-offs: 0 (`V-01`..`V-82` all signed and cleared on `/verify.html`).**
- **Production deploy to `.158` (`v0.25.50`, 2026-12-24, `4141eab`):** `dist/aquarium.zip` (`14,264,917 B`, `md5 = ce696f9c66f3c8bc1fa65be9bf35a885`, `sha256 = c856eb1de8c2eb274f7c36339e6b54912b99b4dba6aec44a7774e7cc3f0fa754`) built from `4141eab` (`121/121` `--release` PASS, `107/107` pre-deploy gate PASS, `origin/cdn` `1504807` verified `HTTP/2 200` with `library.json sha12 = 166dc0c7b99a`), installed (`install ok: True`), and **witnessed RUNNING** on Melly's Roku (`3830R`, OS `16.0.4`): `verify_deploy.py --label=PRODUCTION` exited **0** (**`VERIFY OK: identity + runtime evidence [PRODUCTION]`**, `package identity: MATCH (aquarium.zip)`, `runtime: RUNNING via <screensaver> id=dev v0.25.50: Melly's Aquarium`).
- **v0.25.50 fleet art & 24/24 symmetric `turn2` fix (2026-12-24, `4141eab`, human-approved):**
  - **Fish art & bank polish:** promoted `hawaiian_sergeant` to direct-2D CC BY 4.0 photo (`hawaiian_sergeant_photo_wb.png`, `45°` `faceYawCapDeg` cap, replacing blurry eyeless 3D sculpt), replaced tailless/forehead-chopped 3D loft `bank_spotfin` & blurry `bank_hawaiian_sergeant` with crisp 2D banked sheets (`bank_art_check.py` 18/18 PASS), and cleanly re-cut `flame_angel` (`flame_angel_maerz.polys.json`) eliminating comb-teeth spikes along dorsal/anal fins.
  - **All 24 species `turn2` midpoint mirror-teleport eliminated:** replaced the 90°-peaking linear C-bend in `tools/webgl/pilot/turn_film_driver.js` (`filmTurn2`) with a symmetric bell curve (`0.55 * sin(2*th)`, exact `0.0` at `0°` and `90°`), tapered `uAmp` by `cos(th)` to `0.0` at `90°`, and blended paste `x` to alpha-mass centroid center in `turn2_bake.py` & `swim.py`. Re-filmed all 17 3D species and re-baked all 7 direct-2D species: every uncapped 3D species now holds `IoU(r4, l4) = 0.717..0.930` and `dx_mid = 0.03..1.34 px` (previously `IoU = 0.262..0.720`, `dx = 3.4..16.1 px`), locked by permanent **G9 midpoint symmetry gate** in `turn2_check.py` (`dx_mid <= 2.5 px`, `IoU >= 0.65`). Bonus: symmetric head-on `c4` healed `stripebelly_puffer` (`PASS`) and `ornate_butterfly` (`PASS` sunlit ring-shape) in `eye_readability_probe.py`.
  - **Refreshed attestations & CDN:** `manifest` bumped to `build_version=50` (`v0.25.50`), `fish_manifest.json`, `turn2_report.json`, `fleet_palette_census_v3.txt` (`y/o 34.8%`, `green 10.6%`, `cyan 21.6%`, `white/grey 16.6%`, `dark 2.1%`), `legend_attestation.json` (`fleet_legend_20261224_v50.png`), `eye_readability_probe.json`, `fish_art10_regime_ledger_v1.txt`, `eye_anchors_human_verified.json`, and `lib_cdn_bundle.py` (`3,008,330 B` / `2.87 MiB`, `library.json sha12 = 166dc0c7b99a`, `source_sha12 = 3be7c703791a`).
- **On-TV cutout fix (`pyramid_butterfly` + `spotfin`, 2026-12-24, `8857a84`):** human eye check on `v0.25.49` caught `pyramid_butterfly` missing its dark-brown head/snout (old `cutout.py` auto-keyer chewed off the head against dark water); fleet-wide direct-2D audit also caught a matching forehead eye-bar V-notch & rear dorsal bite on `spotfin`. Both were cleanly re-cut from their existing CC BY source photos (`pyramid_butterflyfish_zerpe.jpg`, `spotfin_butterflyfish_jacobson.jpg`), all 12 sheets (`swim`, `turn`, `turn2`, `_r`/`_l`) re-baked, and `fleet_legend_sheets.py` fixed (`panel_font` import moved out of docstring).
- **Production deploy to `.158` (2026-12-24, human deploy word):** `v0.25.49` (`dist/aquarium.zip`, `14,433,541 B`, `md5 = 27cc49aa58f64eff036082976d1575e3`, `sha256 = 8ad1f3c92fec9879c6230cd0ad134920d0b09c7f52e925f6e48dc15df4acad11`, built from `1dd0787`) installed and **witnessed RUNNING** on Melly's Roku (`3830R`, OS `16.0.4`). Pre-deploy gate `107/107 PASS`; `deploy_roku.py` upload `install ok: True`; port-8085 device compile `159 ms` (`AppCompileComplete` `463 ms`, 0 errors); `verify_deploy.py --label=PRODUCTION` exited **0** (**`VERIFY OK: identity + runtime evidence [PRODUCTION]`**, `package identity: MATCH (aquarium.zip)`, `runtime: RUNNING via <screensaver> id=dev v0.25.49: Melly's Aquarium`).
- **Realism polish, `24/24` `turn2`, `V-82` lifted reef & CDN bank parity (`d5c1c01`, `2e85db1`, `1dd0787`, `origin/cdn` `569971e`):**
  - Live-sim realism loop (`d5c1c01`): soft volumetric cosine-feathered light shafts & moonbeam (`drawRayBand`), round translucent bubbles (`paintBubbleBm`/`fillEllipse`), `ifSprite` `SetDrawableFlag` fix + clean night cleaner tuck behind plate coral, anisotropic school/solo/cross-species spacing, upper-water clock wander, plus `FM10-VISUAL-LAWS` + `SetDrawableFlag` regression locks.
  - `V-82 = A` lifted reef (`2e85db1`): mild overhang shadow-floor lift promoted on `fg_left.png`, `fg_right.png`, `mid_reef.png` and verified in live-sim dawn/day/night video captures.
  - **`24/24` fleet `turn2` coverage (`1dd0787`):** generated `turn2_{milletseed_butterfly,pink_maomao}_{r,l}.png` (pose0 IoU `0.9988`/`0.9996`, `45°` `faceYawCapDeg` yaw cap in `source/main.brs`, `fish_art03_composite_v1.txt` refreshed to `24` species / `144` sheets / `5,760` evals / `0` violations).
  - **CDN bank-sheet parity (`1dd0787` + `origin/cdn` `569971e`):** `lib_manifest_build.py` and `lib_cdn_bundle.py` now include `bank_*_r.png` (`17` species, `47` sheets: 17 swim + 17 turn2 + 13 bank, `3,077,681 B` / `2.94 MiB`, `library.json` `sha12 = 7ba408b997ce`, `source_sha12 = 77a77a1106d9`); pushed to orphan `origin/cdn` and verified anonymous `HTTP/2 200` with matching `sha256`.
  - Full verification on `1dd0787`: **121/121 `--release` PASS** (`lib02-s3b-sim` clean re-run after transient parallel port bind) + **97/97 `--ci` PASS**.
- **Executed 2026-12-24 human verdicts (`V-77`..`V-81`):**
  - `V-77 = B`: `bankPose` entry raised `28° -> 40°` in `source/fish_behavior.brs` + `tools/sim/fish_motion_laws.py` FM09 boundary checks (`40.4°` engage / `39.47°` reject).
  - `V-78 = A`: `REEF-09` near fan `[3, 26]` kept as 3D scan (`reef.js` unchanged); `REEF-09` closed.
  - `V-79 = B`: `turn2ArtFor`, `bankArtFor`, and `turnArtFor` in `source/main.brs` now apply `lightFactor(ctx.lightBucket)` + `coolDim` dusk/night dimming with exact KiB refund on light-bucket transitions.
  - `V-80 = B`: hue-preserving swim-brightness-matched bank sheets promoted across all **18 `fishCatalog` species** (`36` `images/fish/bank_*_{r,l}.png`, max swim luma gap `39.39 -> 0.48`, cell-to-cell `58.20 -> 0.62`, max p95 hue shift `4.286° <= 8.0°`, `CREDITS.md` logged, `bank-art` PASS).
  - `V-81 = B`: `tools/package.py` Store allowlist now bundles the 5 right-facing starter bank sheets (`bank_<stem>_r.png`) and prices `_r` bank files only (`3,618,781 B` / `3.62 MB`, headroom `281,219 B` / `274.6 KiB >= 200 KiB` floor, 60 entries, `selftest-store` PASS).
- **Hygiene, CI, RAM & branding (2026-12-24):** moved `GIZ_API_KEY` into `~/.config/opencode/keys.env` and redacted the key + home-LAN IPs from `coord/opencode.md`; hardened `tools/repo_hygiene.py` to convict leaked API keys (`giz_sk_*` / `*_API_KEY=...`); cleaned `film_turn2_candidate.py` CRLF/BOM line endings; updated `components/SettingsScene.xml` and `source/settings.brs` to `Melly's Aquarium`; added bank sidecar accounting to `ram_budget_audit.py` (`2.02 MiB` / `2,073 KiB` across 18 species; top-7 `15.95 MiB`, 60.1% headroom); added `check_all.py --ci` (97 clean-checkout stages) to `.github/workflows/ci.yml`; fixed `record_verdict.py` to support single-quoted VERIFY entries; synced `README.md`, `AGENTS.md`, `BOARD.md`, and `docs/stories/README.md`.
- **Probe reload hardening (2026-12-23):** `strip_live_reload` (`pilot/browser_args.py`) on all 38 `goto`-using pilot probes (census unstripped=0); `witness_pass.py` live `navs_session_storage=1`; live browser witnesses green.
- **Next hardware step:** `v0.25.50` (`4141eab`) is now running live on `.158` (`VERIFY OK [PRODUCTION]`); remaining hardware checks are your on-TV eye pass (`flame_angel` `fanLift` + fin re-cut, `hawaiian_sergeant` 2D photo + 2D bank, `bank_spotfin`, 18-species `40°` bank poses + night tint, 24/24 symmetric `turn2`, `V-82` lifted reef, `REEF-08` 32f plants, volumetric shafts/bubbles), `RunScreenSaverSettings` click-through, and the 24h RC / `LIB-02` `S3b-dev` variant soak.

## Status snapshot — tip correction (2026-12-08 evening)

**Tip relative to the pre-dawn block below:** Open VERIFY on tip is **0** (V-72.. signed/cleared).
`main` tip is past `0d4242a` (2026-12-09 roadmap loop through #90; earlier markers `da07c46` / `3ccc244` / `e5ddfa7`).
**Stale as of 2026-12-10 — corrected:** TV **v0.25.48 deployed + witnessed 2026-12-09 ~11:35 MST** (human word "deploy 48"; identity aedf2b5f, fps 30.8; see coord/opencode.md). The v0.25.47 sentence below was true 2026-12-08 and is kept as it stood. **`.158` ECP tip-check UP** (2026-12-08 ~23:05 America/Phoenix: active-app home, screensaver Aquarium **v0.25.47**) — pre-dawn DEVICE_DOWN narrative is history. Do not treat the pre-dawn "4 open VERIFY" paragraph as current tip truth.

## Status snapshot — 2026-12-08 pre-dawn (night shift: the signed words landed and spent the night being re-witnessed)

**Correction first**: the section below, written the previous evening, says the queue is EMPTY.
It aged the same night — four cards were added (V-72 the lateral-floor publish, V-73 the AO
seam fix, V-74 gate coverage, V-75 the painted-eye ceiling), and a scan of the entry list at
03:37 measures **4 open VERIFY items**. The television keeps **v0.25.47**; the candidate zip
**v0.25.48** is still undeployed. `main` is pushed through `7d83c52`; nothing was deployed to
hardware.

**The eight signed verdicts (V-64..V-71) executed and re-witnessed across the night.** The
far-reef sheet at its signed 140 width: the scene-truth trace finds **0 sheet edges inside the
frame across 8 cameras** (lane V68-T2, `tmp/v68/trace_presets_v1.txt`) and the pixel arm agrees
— a full line audit of six fresh witness frames finds **0 in-frame sheet-edge markers**
(lane WIT-A-L2, `tmp/v68/line_audit_witA_v2.txt`; the only ceiling-band hits are the reef
wall's own lit coral steps, triaged as content). The shadow at the signed 0.40 reads
**10.6 % mean depth over 2.33 % of frame** — the figure recorded in the shipped
`water.js:33-37` comment from the post-signing re-shot; an earlier draft of this snapshot
quoted 10.2 %/2.41 % from the serial-chain log, and that log is now measured frozen at
2026-12-07 08:45, *before* the 09:08 signing commit — an uncertain tree, so it is not
quotable (measured-numbers law). The signed ceiling hue is now closed on four independent
instruments: the frozen-pixel arm (`pilot/ceiling_band_pil.py` +
`pilot/fixtures/ceiling_band_pixels_v1.txt`) reads **282.8** on old-regime frames — exactly the
live-page probe's recorded number — and **275.0** on the signed frames against the sweep's
predicted 274.8; the live-page re-witness ran on the *fixed* probe (lane CPX1 landed `993c985`:
`uTop` is now read from `window.__backdrop.material.uniforms`, not a hardcoded tuple), and its
attestation header prints **`uTop read from the PAGE: 0x8630f0`** with the shipped top band at
**hue 274.8, sat 0.607** (lane CEIL-AT, `tmp/v70/ceil_attest_v1.txt`) — on-instrument agreement
with the sweep to 0.0°. The school floor's fusion is now a **distribution read by its sharing count, not
its percentage**: six cert-CLEAN visits on the shipped camera-aware floor span 18.5-43.5 %, but the
percentage has a one-fish floor — the largest shape is always at least one fish's own body. Four of the
six print "1 of N fish share": **zero fused pairs**. Only two (39.2 % at 2 of 4, 43.5 % at 2 of 5) fuse
a single sight-line pair, and the eye confirms both. The 3D floor held every visit (median NN 1.03-1.13
spec BL). No regression: the residual is one pair on some seeds, not a clumped tank; the V-71 school
card carries the honest range, and lane SCH-15C's sixth visit read **27.3 % with 0 of 6 silhouette pairs
touching** — the cleanest school yet, and the first record with the new `REEF ARRIVAL` line: it paused at
37 corals / 52 rocks (arrival wants 113/52, so the reef had NOT arrived) and its rest control stepped
5,013 px — exactly the step class the arrival mechanism names. Lane SCH-16 then re-took the **hand-arranged
spread curve on the shipped bytes** (`pilot/fixtures/school_spacing_tv_v7.txt`, cert CLEAN): 0.5 BL apart
fuses the whole school (3 of 3 share, 77.8 %), but every gap at 0.75 BL and above prints **1 of N share —
zero fused pairs** (37.3-44.3 %, the one-fish floor). Pre-floor, the same arrangement at 0.75 BL fused
4 of 4 (v6, 94.1 %). So on shipped bytes the hand-arranged cliff moved from 1.0 BL down past 0.75; the
likely mechanism — the shipped floor relaxing even the imposed layout during settling — is named but not
proven, and the panels differ in fish count (4 vs 3), so percentage columns are not directly comparable
across the two records: the sharing count is.

**Suite witnesses**: GREEN 48/48 on `9dcbbca` (WIT-1208C), `ec10186` (WIT-1208D), `d2ed9ee`
(WIT-1208E), `48af58c` (WIT-1208F), `dfe984c` (WIT-1208G) and `e1c1489` (WIT-1208H — seven
witnesses across the signed regime). F was the first lane to queue *itself* behind a live browser
probe via its in-lane gate (3 BUSY polls, nothing killed); G, H and the SCH-15C/16 probe lanes all
rode the same gate pattern cleanly.

**Roku**: device `.158` has been DOWN since ~20:58 on 2026-12-07 (DEVICE_DOWN again 03:37);
the detached rearm watch is live and will re-arm the soak itself, max 36 h.

**Fleet**: the `z13` provider row stayed benched all night (six dispatch refusals against an
endpoint that answers healthy — census rule (0)); every lane, browser-driving included, ran
clean on `josh-desktop`, which the lane-map note now records as the measured default.
Night's disk line, from the new BAKE-03 census (`pilot/artifact_census.py`): 6.8 GiB of
artifact caches, of which `tools/webgl/shots/` is 2.9 GiB under a post-verdict rule — nothing
deletable until the verdicts are logged.

## Status snapshot — 2026-12-07 evening (the queue sits empty; the two executed verdicts' fix lanes are measured and waiting on a browser window)

**The numbered human-word list is EMPTY**: all 38 VERIFY entries in `tools/review_page.py` read `status: "signed"`
(measured 2026-12-07 by scanning the entry list; V-64..V-71 landed their words in the 2026-12-07 queue walk,
APPROVALS rows 76–82). The television keeps **v0.25.47**; the candidate zip **v0.25.48** is still undeployed. Today
moved no gate, shipped no bytes to the device, and every aquarium commit stays local on `main` pending the push word.

**What the round is** (in flight as this snapshot is written): executing the two signed words that carry live lanes —

- **V-71 (school fusion), option A executed.** Candidate #1 (`c3c8c0e`) holds the 1.0 BL spacing floor in 3D — median
  NN 1.00/1.19/1.01 spec BL over three cert-CLEAN visits, against 0.77/0.63 before — yet fusion reads 43.7–67.0%
  against the ≤40 bar, and the records name the 2D residual: the median closest pair is **0.0 projected fish-widths**
  apart. Candidate #2 (camera-aware view-plane floor) was pre-flight tested twice on CPU before spending a browser
  window: a Python steering model (3D floor alone leaves median lateral NN 0.43 BL; an uncapped lateral floor lifts it
  to 0.82–1.00 BL; a depth-capped variant measured 0.50 BL on one seed and was rejected), then a real-JS sim running
  the candidate block verbatim, which caught two defects the Python model could not see (an else-branch starved by the
  3D floor; noise-direction pushes eaten by the y-band clamp). Fixed block, measured: **lateral NN 1.00 BL, 3D NN
  1.00 BL, 9/9 runs** (n=4,5,6 × 3 seeds) at x-extent 1.7/2.0/2.6 BL. **CLOSED — candidate #2 PROMOTED 2026-12-07
  (`fd7442b`)**: two cert-CLEAN browser visits PASS every bar (fusion 25.4%/28.5% ≤ 40, median 1.09/1.19 spec BL,
  projected gap 0.2/0.48 > 0, controls clean; v14_6 self-voided on its A/A control as designed), `check_all --full`
  61/61 green, root eye confirms distinct-yet-school-like. Fixture promotion pending (natural_v14_4/5 → pilot/fixtures).
- **V-66 (lighter far fans), option A executed.** The crossed alpha-card proxy `tmp/v66/fan_far_card.glb` (8 faces
  against the shipped small's 71,998; build `3053140`) reads coverage 1.078/1.129/1.103 against the scan's own
  1.000/0.989/1.017 at front/three-quarter/graze — it never under-covers; the 8–13% oblique over-coverage is
  crossed-card geometry, named as such. Its shadow law (`alphaTest = 0.5` cuts shadows by silhouette) is
  source-verified in the vendored three r187 — `getDepthMaterial` copies `alphaMap`/`alphaTest`/`map` onto the depth
  variant (`three.module.js` ~9341–9343) — and the on-scene A/B is the card-shadow witness lane. The main.js wiring
  witness CLOSED clean 2026-12-07 (child z13, BOARD `1e8e95e`): all six far spots carry **24 card meshes** (6 x 4
  planes), `alphaTest 0.5` live, corals 113/113, the lone console 404 is /favicon.ico, main.js reverted. **V-72**
  (`tmp/v72-card-draft.md`) is drafted with those numbers filled; it opens once the shadow lane's figures land.

**Browser window (serial):** the V-66 card-shadow witness is RUNNING there (child z13, root-authored probe
`tmp/v66/card_shadow_probe.py` — run-only lane). Queued behind it: the GTAO seam v2 run (whose probe's browser-free
self-test measures **38/38 PASS** today, and whose v1 found the horizon seam owner is the sheet, not the
prepass), and the V-64/65 eye-ring paint slice (root eye confirmed both `find_eye` centers are the pupils; the
shipped file-space probe corroborates them at 2 px / 10 px — see DECISION-LOG `eae64e7`).
File-only lanes: ROKU-03 soak — the device **rebooted ~15:17:52** (recorder RESTART marker; cause UNKNOWN —
no channel crash output, and the router's syslog ring had already rolled past the 15:12–15:22 window
(oldest line 15:51:13, ~45-min retention; `tmp/v71/soak/router_reboot_forensics.txt`). The evening
restart storm (five BOOT sessions 15:17-20:28) is adjudicated **device-in-use**: every session stalls at
~t=360 and ECP `/query/active-app` shows Hulu foreground — the aquarium is backgrounded, not crashing
(0 panic/OOM lines; `tmp/v71/soak/restart_storm_20261207.md`). The re-seed worked:
digest #4 recorded pre-reboot (68 stats, one fishArtKiB value 40,337, 0 drops); digest #5 recorded the
post-reboot session (38 stats t=1,444–3,670: art re-forming 20 distinct values, 0 drops, fps min 29.9 /
med 30.4 — the flat 40,337 is a per-session end state). Digest #6 recorded: the post-reboot session plateaued at **40,173 KiB**
(31 flat LIVE stats, 16:53:07-17:23:10, 0 drops, fps min 29.8 / med 30.9) — 164 KiB BELOW the pre-reboot
40,337, because the plateau is per-session: a different random fleet bakes a different species set
(margin under the 40,960 trigger: 787 KiB). `tmp/v71/soak/digest6.txt`. A rise-watcher
(`tmp/v71/soak/digest7_driver.py`) carries the late-rare-species risk: it fires only on a NEW 30-line
plateau at another value (currently STALE — the log replays boot backlog while the aquarium is
backgrounded behind Hulu; it re-baselines on fresh `STATS[LIVE]` lines). The 12 h soak watchdog expires ~21:54 tonight; a detached
handoff watcher (pid 698787, `tail tmp/v71/soak/watchdog_handoff.log`) re-arms it automatically.

**First commands (V-73 published 2026-12-07).** The far-fan cutout card is LIVE on the hub with all
seven evidence URLs proven from served bytes; the shadow rectangle is measured absent (fixtures
`fan_card_shadow{,_coverage,_coverage_verdict}_v1.txt`), and the V-71 records live at
`pilot/fixtures/school_lateral_floor_v14_{4,5}.txt`. The human word now gates V-73 (A/B/C) and twelve
other VERIFY items — V-73 is the AO fogged-exclusion fix (hub card `gtao-seam-card-73`): six seam bands
within 0.371 luma of the AO-off reference, wiring witness |d| 0.041, coral AO 3.407 vs floor 1.5, and the
25-line block ships only on word A. Browser queue: the V-64/65 paint slice RETURNED and adjudicated
(candidates read as anatomy; both gate rejects are the known re-film-bbox class); next in the slot is
the fleet tone gate over the candidate sheets. Soak pulse:
`grep "STATS\[LIVE" tmp/logs/roku03-soak-v0.25.47-20261207a.log | tail -1`;
digest-6 liveness: `tail -1 tmp/v71/soak/digest6_driver.log`.

## Status snapshot — 2026-12-06 afternoon (the fused school measured; eight verdicts now wait on the human word)

**Eight verdicts are open, all waiting on the human word: V-64, V-65, V-66, V-67, V-68, V-69, V-70 and the new V-71**
(`tools/verify_data.py`; hub `http://<CANONICAL_HOST>:8094/verify.html`, proven by grepping the served page). Nothing was
promoted, wired, gated or deployed. The television keeps **v0.25.47**; the candidate zip **v0.25.48** is undeployed.
No `tools/webgl/*.js` file was edited.

**What the round was.** The one A12 finding still without a number was the school: five yellow tangs reading as one
animal with several heads on the television frame. `pilot/school_overlap_probe.py` now measures it — freeze, render,
hide one species, render again, then count the connected shapes the school's own pixels form. On the television camera
(layout sha `aa01a5be92c2`): 5 tangs hold **0.45–0.74 body lengths** to their nearest neighbour (median 0.53) and
**6,863 of their 7,170 own pixels — 95.7% — are one connected shape** (94 shapes, next 34 px). The measure
discriminates: 3 achilles at 1.05–1.34 BL → 41.7%; 2 convicts at 0.77 BL → 49.9% (two fish, two shapes); a lone fish
has no pair to report. Controls: A/A 0 px, restore 0 px, every read settled in 2 renders, labelling 9 of 9 planted
cases. Records `pilot/fixtures/school_fusion_v1.txt` + `school_fusion_selftest_v1.txt`; panel
`pilot/fixtures/school_fusion_panel_v1.png`, built from the record by `pilot/school_fusion_panel.py`, which refuses a
run that failed its own controls. Filed as **V-71**: A widen the spacing (behaviour edit, needs the word) / B keep the
bunching / C record only. **Not claimed:** which line crowds them (the spawner lays fish out at just over 1 body length,
the live median is 0.53, so behaviour tightens it — measured, not traced) and head-count, which fusion does not
measure. Two earlier runs stay void on the record (1,396 px of A/A drift on one, 5,890 px of restore residual on
another) and are not quotable.

**First commands.** `python3 tools/webgl/pilot/school_overlap_probe.py --view tv-16x9 --shots tools/webgl/shots
--record tools/webgl/pilot/fixtures/school_fusion_v1.txt` (~5 min, studio on :8091, one chromium instrument at a time),
`python3 tools/webgl/pilot/school_overlap_probe.py --selftest` (9 planted analysis cases, no browser work), and
`timeout 200 .venv/bin/python tools/webgl/pilot/school_fusion_panel.py` to rebuild the panel from a record.

## Status snapshot — 2026-12-06 witness pass A12 (the ceiling's colour measured; a line I thought I saw, measured away)

**Seven verdicts are open, all waiting on the human word: V-64, V-65, V-66, V-67, V-68, V-69 and the new V-70**
(`tools/verify_data.py`; hub `http://<CANONICAL_HOST>:8094/verify.html`, proven by grepping the served page). Nothing was
promoted, wired, gated or deployed this round. The television keeps **v0.25.47**; the candidate zip **v0.25.48** is
still undeployed. No `tools/webgl/*.js` file was edited.

**What the round was.** Witness pass A12 froze six views (18 fish, 8 species, 0 blank frames, layout sha
`ed546b950ec8`) and every frame was looked at. Two findings came out of that look and both are now numbers:

- **V-70 (the ceiling).** `water.js` authors `uTop 0x9b30f0` = hue 273.4°, saturation 0.800 — the PSYCHE "violet ceiling".
  The shipped top band renders **hue 282.8°, saturation 0.599**. The same frozen frame with the tone map switched off reads
  hue 269.9°, saturation 0.663, so the **tone map alone is +12.9°** of hue and −0.064 of saturation: most of the hue gap
  is the tone mapper, and **0.137 of the 0.201 saturation loss happens before it**, in the gradient and the painted
  shafts. Measured fix candidates, set live and restored: 0x8630f0 → 274.8°, 0x6d21ff → 266.9° at sat 0.660. New
  instrument `pilot/ceiling_hue_probe.py`; record `pilot/fixtures/ceiling_hue_v1.txt`; panel
  `pilot/fixtures/ceiling_sweep_panel_v1.png`.
- **The line that is not there.** A "straight-edged diagonal break" in the top-left of two frames measured **0 candidate
  straight lines in rows 0..200 of all six frames**, with the ceiling's own texture at p50 0 and p99.9 0.93 luma per
  adjacent pixel (`pilot/fixtures/line_audit_frames_a12_v1.txt`). The one strong edge up there — 91 px at rows 175–255 of
  the reef-wall frame — is a butterflyfish dorsal, seen in a crop. The plane-edge law is intact.

**Instruments corrected this round, both by my own misreading.** `pilot/frame_line_audit.py` printed only its ~10
longest candidates, which I read as a clear region, and its `--json` mixed prose into the array — now `--full`,
`--band-clear ROWS`, band texture, and JSON alone on stdout, with the detector still passing 7 of 7 planted controls and
that selftest now a tracked fixture. `card_number_audit.match` could report an arbitrary same-vs-scaled source; it now
prefers the same-unit number and `--selftest` plants the ambiguity it used to hide.

**Not done / still open.** ~~The fused yellow-tang school visible in A12 ... is unmeasured and unfunded~~ —
**annotated the same afternoon: it is now measured and filed as V-71, see the snapshot above. This paragraph was true
when it was written and is left as it stood.** The spacing instrument is still not a gate: nothing runs it in
`check_all`.

**First commands.** `timeout 300 .venv/bin/python tools/review_page.py --check` (prose + citation guard),
`timeout 300 .venv/bin/python tools/webgl/pilot/card_number_audit.py --sweep` (every open card's numbers vs its own
cited records), and `python3 tools/webgl/pilot/ceiling_hue_probe.py --sweep --shots tools/webgl/shots --record
tools/webgl/pilot/fixtures/ceiling_hue_v1.txt` to re-measure the ceiling (~5 min, studio on :8091, one chromium
instrument at a time).

## Status snapshot — 2026-12-06 evidence round (three hand numbers re-measured; one new claim refuted by its own probe)

**Six verdicts are open and all six are waiting on the human word: V-64, V-65, V-66, V-67, V-68, V-69**
(`tools/verify_data.py` → 6 open; hub `http://<CANONICAL_HOST>:8094/verify.html`). Nothing was promoted, wired, gated or
deployed this round. The television keeps **v0.25.47**; the candidate zip is **v0.25.48** and is not deployed — proven
from the served page, which reads `On TV: v0.25.47` / `Candidate zip: v0.25.48 … not the build on the TV`.

**What the round was.** The witness list and the open cards carried several numbers that had been measured once, by
hand, in a session that left no bytes behind. This round rebuilt the measuring. Three of them moved:

- **V-69 (shadows).** The `~9.5% depth` claim is stale: re-measured, shadows cover 2.62% of the poster frame at 23.3%
  mean depth; 0.40 intensity reproduces the 2026 figure. Geometry, never measured before: 18 of 18 predicted ground
  shadows land inside a measured patch, median 0.4 px (`pilot/shadow_depth_audit.py`).
- **V-68 (the far reef sheet).** Priced by subtracting a frame from itself: the sheet **dips** the picture 0.283 luma
  mean over 1,619 px, step across its edge 0.273, and an ordinary column of the same band steps 0.33 median / 4.1 p99 —
  which is why every still looked clean. Record `pilot/fixtures/far_reef_sheet_cost_v1.txt`, panel
  `pilot/fixtures/sheet_edge_cost_panel_v1.png`, both from the one settled run.
- **V-64 (the garibaldi ring).** The card's "about 100 pixels off in shape" was the wrong test — it was a *net area*
  gap of one frame. The shape number is a per-frame XOR: **622 to 905 px** of a ~4,595 px outline in every one of the
  twelve frames, bake 25.1–31.3 luma darker (`pilot/bake_vs_shipped_cells.py`, zero control 0 px). Verdict unchanged and
  stronger.

**One claim this round made, and this round also killed.** The note that "the composer's `GTAOPass` is one frame stale
after any scene change" (0.836 luma over 151,695 px) went into `AGENTS.md`, `tools/webgl/README.md`, the decision log
and a BOARD row. It is **false**: `pilot/frozen_frame_staleness.py` shows that every configuration which actually draws
a frame reads bit-identical at rest, right after a pass toggle, and right after hiding or restoring that sheet (0.0
luma over 0 px), and the undo returns the frame exactly. The old figure had been taken with `RenderPass` off, i.e. with
no frame drawn. The render-until-two-reads-agree loop stays in `--cost-ab` as a **control** (it catches a black read),
not a cure; the cause of the first failed run's restore residual is **unnamed**. Corrected the same day in all six
places, and the served hub never carried the claim (grep of `/`, `/verify.html` and the card page: 0 hits).

**Instruments added, all report-only** (wiring any of them into the suite is hub V-67, a human word):
`pilot/shadow_depth_audit.py`, `pilot/bg_sheet_facts.py`, `pilot/bake_vs_shipped_cells.py`,
`pilot/frozen_frame_staleness.py`, and `pilot/card_number_audit.py` — the last one sweeps every open card *and* every
open VERIFY entry against its own cited text records, refuses to print a pass when a card cites only images, and
carries a `--selftest` with planted fakes. Current state: sweep clean (0 unsupported numbers, 0 N/A), selftest PASS.

**Checkers.** `check_all --full` PASS (60 pass, 0 fail, 0 n/a); `review_page --check` PASS (96 cards, prose-guard 0
uncovered). Records live in `tools/webgl/pilot/fixtures/` (tracked); full-frame A/B PNGs stay in gitignored `shots/`.

**First commands on a new machine:** `curl -s -o /dev/null -w '%{http_code}\n' http://<CANONICAL_HOST>:8094/` (hub),
`timeout 300 .venv/bin/python tools/review_page.py --check`, `timeout 300 .venv/bin/python
tools/webgl/pilot/card_number_audit.py --sweep`, then `docs/APPROVALS.md` rows 74–78 for the six open asks.

## Status snapshot — 2026-12-05 queue walk (every open verdict answered; two suite stages wired; two art lanes opened)

> Superseded 2026-12-06: `verify_data.py` now reports **six** open items (V-64..V-69), not zero — the three art lanes and
> three measurement verdicts opened after this snapshot. Kept as history.

**No verdict is owed the human today: `tools/verify_data.py` reports zero open items.** Seven questions were walked and all
seven were answered. **V-63 = A, executed:** `manifest build_version 47 -> 48`, nothing deployed, so the hub strip now reads
`On TV: v0.25.47` / `Candidate zip: v0.25.48 — not the build on the TV`, while `tools/build_identity_panel.py` still
re-derives the television's 47 byte-exact from `2e8d599` — V-51's accepted bytes stay findable by hash and by label.
**V-62 = yes**, wired as a QUICK stage `("eye-anchor-record", …, 60)` at a measured 0.10 s, so the fleet is now gated on the
one human-verified eye anchor. **Row 73** (a new APPROVALS row, because the same ask had been living in prose only) = yes,
`("hub-text-integrity", …, "--selftest", 60)` wired too, measured 0.39 s slowest of five, 3/3 planted fakes caught.

**Two art lanes are open and both are one-species-first by word:** `V-61 = A` — thicken the garibaldi's ring in the **keyed
cutout**, the file the bake actually reads, at the measured full-band spec (22 surviving pixels at the eye against the 2 that
ship today); `V-60 = B` — paint an eye into one pale fish. The mandarin is deliberately excluded from the colour-probe route:
its mark is two colours, so the probe refuses its counts instead of inventing them. Both lanes stop at `fish_gate.py` +
`legend_gate.py` and a human look — **promotion is still its own word**, and nothing here is promoted.

**Held, by word, not by block:** the release tail stays closed until the soak clauses close (`rc_preflight.py`: READY locally,
8/8 PASS; six gates need hands or credentials, and `genkey` is the irreversible one). **`.244` is retired from the fleet
record** rather than unblocked — twelve live clauses across seven files said a lane waits on that TV, each now dated, and the
consequence is named plainly: the soak is single-device on `.158`, and the 3820R2 was the best available way to force the
eviction path. Soak at 08:18: one continuous 8.7 h window, **523 LIVE + 4 REPLAY, 0 gaps, 0 errors**, night 437 / dawn 90, day
not yet reached, still **0 evictions** with `artTotalKiB` 7,188 KiB over the 40 MiB line.

**Next work is art, not decisions:** the garibaldi ring re-bake, then one painted pale-fish eye, then the day-coverage clause on
the live soak. Suite witness for the two new stages: `tail -5 tmp/logs/check_all-20261205-walk-exec.log`.

## Status snapshot — 2026-12-05 execution round (orchestrator A duty, two law flakes sized, one build label split)

**One build number, two byte sets, and it is now a numbered verdict.** `tools/package.py` on a clean `git archive`
export of `2e8d599` (the commit build 47 was installed from) reproduces the television's bytes exactly: **13,534,813
B, md5 `b30e9f01…`, sha256 `8f306fa9…`**. The same packer on HEAD gives **13,535,208 B, md5 `545d6742…`**, and both
`manifest` files still say `build_version=47`. All 188 archive entries were hashed against each other and **one**
differs: `source/diagnostics.brs`, 7,339 B there against 8,195 B here — the `sswait=` status field that `7af9433`
added after the install. The device settles which set it holds: ECP names `<screensaver … version="0.25.47">
Aquarium` and that build had emitted `sswait=` **0 times across the 93 stats lines recorded up to
01:03**, while
`tools/verify_deploy.py` asked HEAD's archive ends `FAIL: PACKAGE IDENTITY MISMATCH - device holds a different build`.
**Nothing was bumped, re-staged or deployed** — a version number and the TV are both human words — so this is hub
**V-63** (`APPROVALS` row 72) with a recommendation: A, bump to 48 and deploy nothing. Evidence is
`shots/V63/build47_split.png` plus `.txt`, both written by `tools/build_identity_panel.py`, which re-derives both
archives and refuses to draw at all if `2e8d599` stops packaging to `b30e9f01…`.

**The hub itself carried the stale label, and that is fixed.** Its `On TV:` literal still read `v0.25.43`
(sha `69704767…`) four builds after the television moved on — the same class of defect V-45 and V-51 were raised
over. It now reads `v0.25.47` / `8f306fa9…`, re-derived by re-running the packer rather than copied from a note,
and the candidate line states **"not the build on the TV"** with both hashes whenever `dist/aquarium.zip` is not
those bytes. Proved from served bytes at `:8094`, never from a generator exit code.

**Two BEH-01 law flakes were luck, not dead wiring, and both are now sized by measurement.** The night pick-gate
convicted only **15 of 16** runs, so the mutant windows went 300/400 steps → **4000 steps** with early exit, the law
lines print their own `dayWalk`/`nightWalk`, and an unconvicted control quotes the mutant's LAW lines (`fe983a5`).
The day tank then printed `grazes=0` inside its shipped 240 s; four 900 s tanks put the first natural graze at
**41.6 / 45.3 / 125.1 / 156.9 s**, so the budget sat in the tail. It is now **600 s with an early exit** once
`cleans+grazes+picks+flips` have all fired, `walkS=` rides on the law line, and the prod-pass timeout went 95 →
240 s; the night branch still walks its whole window because its law is that nothing happens. Measured after:
**11 stage runs, 0 failures**, 34.6–91.6 s walls against the 300 s stage budget, `walkS` 51.2–158.2.

**The soak lane is live on the shipped bytes, and its log now self-attests.** `roku03_soak_recorder.py` opens with
`SOAK IDENTITY Aquarium build 0.25.47` read from the device, names its file after that identity, refuses a second
launch on a shared lock and prints `DEDUPE removed N` instead of editing history quietly (`523ab94`). At 00:51 the
digest read **77 LIVE stats, 4 REPLAY, 0 gaps, 0 errors** in one session spanning t=174,957→179,522 s, `availKiB`
floor 456,204, `artTotalKiB` high 47,688 KiB, **0 evictions** — and that zero is the open question, because build 43
recorded 535 evictions across 23 species. No ROKU-03 verdict is claimed on a night-only window. The 18.3 h build-43
record is restored to its pre-run bytes (md5 `62e10d31e4fb…`, 4,980 lines) and the story counts now match what the
file digests: **618 LIVE + 455 REPLAY, `memLevel=normal` ×1,073** — the 465/×1,083 in older notes is the same file
before one keep-first dedupe pass, not ten lost samples.

**One fault class came back from a new direction.** Shipping the V-63 card I hand-wrapped its continuation lines
and every wrap lost its space, so `thetelevision` reached the served page while `review_page --check` stayed green.
Card bodies now install through an emitter that keeps the separator *inside* each literal and then reloads the hub
module to compare the installed string against the draft byte for byte; the durable scanner agrees
(`tools/hub_text_integrity.py`: **1277 continuation lines, 0 convicted, 12 commands offered, all clean**, `--selftest`
2/2 fakes caught). It is still not wired into the suite — that is the same human word V-62 asks for.

**Owed the human word (four, all on the hub):** **V-63** (A bump `manifest` to 48 and deploy nothing —
recommended / B bump and deploy / C record only); **V-62** (yes, wire the anchor stage / no, keep it a hand run);
**V-60** B or C (and all four fish together or one at a time); **V-61**'s route (B is measured dead, A is the
recommendation, C records the limit). Plus, as ever: any art promotion, the deploy word, the release tail, and the
`hub-text-integrity` wiring. No child slots: `llama-server.exe` stays blocked by Windows Application Control (error
4551), so the fleet has no non-root local model.


## Status snapshot — 2026-12-04 execution round (orchestrator A duty, road A closed by measurement)

**The two authorized art slices are both answered, and the answer to both is the same: the eye is not there to film.**
V-54's spotfin run and then V-60's three-species run (`fleet_turn2_film_run.py convict humuhumu hawaiian_sergeant
--prefix V60RIGID --bend 0` → `{"done": 3, "bad": []}`, 15 negatives, 0 shader errors, `bend: 0` recorded per species)
filmed all four pale fish dead-front. No pupil in any of them, each convicted by its own measured reason: convict_tang
47 px vs 346 px (w/h 0.31 / 1.05, symmetry 0.14); humuhumu 504 px vs 765 px (w/h 0.20 / 0.42 — its face stripes);
hawaiian_sergeant 46 px vs 46 px at a perfect symmetry of 1.00 sitting where the body is 0.03 of the widest row
(pectoral fin tips). Poses verified frontal before judging them: width collapses, height holds (1110→497 of 499,
1114→198 of 527, 827→372 of 360). Evidence `shots/V60/eye_marks.png` + `eye_marks_sheet.txt`; probe
`pilot/eye_headon_film_test.py` (promoted out of `tmp/`, reproduces the shipped sheet byte-for-byte).
**So V-60 is a two-way choice now: B paint an eye in, or C record the four as shipping without one.**

**The pose fault that would have made all of this unreadable was found first.** `--bend 0` had been inert since
`83956f1` deleted `installTurnBend()`: the driver has written the shader C-bend (`uTurnYaw = θ`) at every pose ever
since, so any re-film tilts the head. Shipped art predates it (`b794343` at 02:48, `bend=0.6`, through the old
mechanism). Fix: `bendFrac = balance.bend ?? 1.0`, current bytes stay the default, and acceptance is that `--bend 0`
reproduces the shipped poses on **geometry** with 0 differing alpha pixels across all five (colour is not identical —
max delta 25/27 of 255 on 7.76%/1.78% of pixels, a named tone drift, so the claim is never "bytes reproduced").
A second bug hid behind it — `0` is falsy, so the flag was never even transmitted.

**Three signed verdicts turned out to have legs that were never implemented.** Method: ask each signed verdict what
it told the record to do, then check that it does it. A green suite reported none of these. (1) V-54's "with the
reason printed every run" — the probe printed one shared line for all three no-face species; now each prints its own
measured reason (clown_wrasse and pyramid_butterfly: **0** matching `*.glb` against **65** species that have one;
spotfin: model exists, was filmed, film has no pupil), and a `NO_FACE` without a reason raises at import. (2) V-58's
"the record now states the measured cause" — the fleet probe kept reprinting the rejected `fused band` label; it now
adds an `INSTRUMENT-LIMIT` line and ships the text in both snapshots, with the gate class string left alone because
`EYE_GATE_BASELINE` owns it. (3) V-53's recorded anchor existed only as prose, though V-58 froze the threshold "until
the V-53 anchors land" — now `pilot/eye_anchors_human_verified.json` + `pilot/eye_anchor_record_check.py`, nothing
gates on it yet.

**Instrument honesty, the round in three own goals.** My first V-60 detector added a lateral eye-separation test that
convicted all three fish identically — deleted, because inter-pupil distance lives *across* the head and a side view
cannot measure it (FISH-ART-10 E1's ruling applied to my own probe). A per-species threshold taken as a raw p3 of the
fish's luma landed near black on a dark fish and silently left humuhumu UNTESTED. And two of my own text splices
survived `review_page --check` at grade 3.4, caught only by reading the rendered page. `APPROVALS.md` row 64 was also
committed across two physical lines — folded, 70 rows, zero stray continuations.

**The round's own instrument caught two over-claims in my captions before either shipped.** `review_page --check`
passed the prose, so the only reason these surfaced is that I looked at the render. First caption said the anchor
checker re-derives the ring step: it does not — the record's own `_limits` field calls disc and ring 6x-resample
numbers (an r=4 disc is 0.67 native pixels, so native rounding gives 58.6 where the resample says 45.6), and now
`eye_anchor_record_check.py` prints `ring/disc 2.569 (recorded, not re-derived)`. Second caption called the head-on
dark bar "the V-60 finding on this fish too", which conflates two verdicts: V-60 is about four pale fish shipping
pupil-less, this card is about one recorded pixel.

**V-62: the wiring question, made actionable.** The anchor checker landed unwired — correctly, because suite and
gate changes are the human word — but the record called that "a future round should wire it", which is a lane with
no next action. It is hub **V-62** now: one card carrying the literal stage line
`("eye-anchor-record", [PY, "tools/webgl/pilot/eye_anchor_record_check.py", "--selftest"], 60)` and its measured cost
(**0.10 s**, slowest of five runs, median 0.07 s). `--selftest` in a suite stage is deliberate: that run closes by
checking the clean record against the real bytes, so one line guards the record and the instrument, and it is the
same run that catches the planted fakes. Nothing was wired; the card is the proposal. Its evidence sheet
(`pilot/eye_anchor_guard_evidence.py`, report-only → `shots/V62/`) also settles a question left implicit: the
recorded anchor is native (492, 36) at luma **3.3**, the head-on cell's darkest pixel; the near-miss is (52, 36) at
luma **143.0**; and cell 0's own darkest pixel is (92, 36) at luma **10.0**, on the same row and sitting on that
pose's real painted eye — so "is it on the eye row" and "is there a mark here" both pass the wrong mark, and only
brightness against the cell floor separates them.

**Gates:** `check_all` 45/0/0, `review_page --check` PASS (89 cards, V-60 grade 3.3, V-62 grade 4.5),
`stalled_lane_check` 2/0 (both in-flight rows blocked on named human words), `coord-handoff` PASS, `EYE-GATE PASS`
exit 0, selftest 13/13. `EYE-FLEET 21 species, 3 fail, 3 no-face, 1 law-gap, 6 out-of-range, 1 no-legal-spot` —
unchanged throughout, which is the point of additive evidence work. HEAD `084d714` on `main`, V-62 round pending
commit.

**Owed the human word:** **V-62** (yes, wire the anchor stage / no, keep it a hand run); **V-60** B or C (and all
four together or one at a time); **V-61**'s route (B is now measured dead, A is the recommendation, C records the
limit); any art promotion; the deploy word and the release tail. No child slots:
`llama-server.exe` stays blocked by Windows Application Control (error 4551), so the fleet has no non-root local model.
Build 47 stands untouched: 13,534,813 B, sha256 `8f306fa9…`.
*(Corrected 2026-12-05: that sentence named one of two byte sets that answer to 47. The figure above is the set on
the television, reproduced byte-exact by packing `2e8d599`; HEAD packs 13,535,208 B / sha256 `818749bf…` under the
same label, one entry apart (`source/diagnostics.brs` with the `sswait=` field). Nothing was "untouched" by the
suite either — its package stage rebuilds `dist/aquarium.zip` from HEAD on every full run. Now V-63, row 72.)*

## Status snapshot — 2026-12-03 execution round (orchestrator A duty, eye law shipped strict)

**The strict halo rule is shipped, and it arrived with a new honest state.** `RING_BG_MAX = 0.00`
(whole periocular halo on the fish) is the law of record, with the retired 0.50 kept as
`RING_BG_LOOSE_REF` so the two rules stay comparable. Where the strict rule finds nothing it may judge
it now prints `NO_LEGAL_SPOT` instead of a defect: the V-50 word was "ship 0.00, and it must not print
a fake defect", and the naive output on a cleared fish was exactly that. Fleet line, measured on tracked
bytes: `EYE-FLEET 21 species, 3 fail, 3 no-face, 1 law-gap, 6 out-of-range, 1 no-legal-spot`; art lane
unchanged all day (garibaldi 0.094, mandarin 0.184, stripebelly fused band 0.365).

**One human anchor broke the rule's premise.** Slot B's walk reported the real green chromis eye at
`[210,132]`; measured, its halo is 0.000 (perfectly on the fish) and its band is 97.1 against a head of
120.8 — a dark pupil on a **darker** patch, where the law asks for 163.1. Nothing in a ±40 px window
passes (1504+ halo-legal positions, best arc 0.104). The retired loose rule "cleared" this species at
`[166,28]`, 36% of its ring in open water, which the human calls the dorsal fin tip. So V-52A's
replacement floor must accept a pupil darker than its surround, and a cleared verdict is not an anchor
until a human names the pixel. `pilot/eye_anchor_neighbourhood.py` is the instrument, and it refuses to
report until it has re-derived the published record.

**Gates:** `check_all` quick tier **PASS 44 / FAIL 0 / N-A 0**, re-run after every step (44 stages since
slot B wired `deploy-safety` and `beh01-activity`). `review_page --check` **PASS (82 cards, prose-guard
0 uncovered)**, with all three open cards passing the plain-language and jargon audit (grades 3.4/3.7/3.9).

**Open human verdicts (3), all on the hub:** **VERIFY-53** the four pale-head eye squares
(<http://<CANONICAL_HOST>:8094/verify.html>), **VERIFY-54** the no-face three: film / buy art / name the
exclusion, and **VERIFY-55** three television looks slot B relayed. **V-50, V-51 and V-52 are signed**
and cleared from the served page.

**The build labels were wrong, in three places, and are corrected.** `dist/aquarium.zip` (13,534,813 B,
md5 `b30e9f01…`) is build **47** content — its own `manifest`, `source/main.brs` and `mid_reef.png` hash
to `2e8d599`, and a fresh `tools/package.py` from HEAD is byte-identical (`8f306fa9…`). It was never
stale, and nothing needed re-staging; what was stale was the record calling it "the build 46 bytes".
Real 46 = 13,523,064 B md5 `9b17e0f7…`. Slot B's 47 and ours differ in 52 files, none under
`source/`/`components/`/`images/`/`manifest`, so the TV has run this repo's own gated 47 since the
22:5x install. `.158` answers `0.25.47`; **nothing was deployed today**.

**V-52C came back with its own premise broken:** there is no turn path to fix for two of the three.
Cell 4 on those sheets is a cosine-squashed profile (28/22/21 px), no GLB exists for clown wrasse or
pyramid butterfly, and the runtime already caps all three at 45° so the sliver never presents. Plan and
acceptance commands: `pilot/V52C-turn-path-PLAN.md`.

**In flight:** the rest of the V-50 word — whether green chromis's *other* four frames can be measured
at all. **Coord:** four orphaned antigravity swarm worktrees (1.4 GB, 0 unique commits) removed,
README §62 amended to cover sub-agent checkouts, `live/B` measured fully merged.

## Status snapshot — 2026-12-02 execution round (orchestrator A duty, round resumed)

**The standing goal is running again.** It was paused on the human's word on 2026-12-01 and
un-paused when they chose the eye lane. An orchestrator turn that ends by waiting on a
VERIFY item is *not* a permitted way to close a round (gate-never-pauses law), so this round
found and worked the unblocked lane instead of idling on V-44.

**Gates:** `check_all --full` on `9af887b` = **PASS 34 / FAIL 0 / N-A 0** (fish-gate 151.3 s,
asset-manifest PASS, brs-sim PASS). The 32/0 figure in the snapshot below predates two
stages landing in the suite; 34 was the count then. After LEGEND-GATE-1 and the gait detector's
teeth stage (below) the suite is **36 stages, PASS 36 / FAIL 0 / N-A 0**, measured with both new
blocking stages in it.

**Open human verdicts (1):** **VERIFY-44** eye-law diagnosis
(<http://<CANONICAL_HOST>:8094/#eye-anchor-44>). V-41, V-42 and V-43 are signed, recorded and
cleared from the served `verify.html`.

**Eye lane: diagnosed, not edited.** The four in-domain defects were measured before any art
was touched and split **four ways, not two** — 1 gate artefact (anthias: 32 legal anchors, 20
real PASSes), 1 double fault (stripebelly: fails L1 *and* L2, so no gate fix clears it), and
2 species with **zero** legal anchors anywhere (garibaldi, mandarin). Every head-on eye in the
fleet is a 0.5–2.8 native-px structure, and the replay that proved it reproduces every
published arc to 0.000 and every segment count across 17 species. Full numbers in the
2026-12-02 DECISION-LOG entry; **no art touched, gate untouched, nothing promoted.**

**A real gate gap was found and closed.** The fleet legend — the standing fidelity gate that
must follow *any* sheet change — had last been built 2026-11-30 09:42, i.e. **~19 h before the
F12 promotion rewrote 49 shipped sheets** at 2026-12-01 04:32. Nobody had looked at the
promoted bytes as a fleet. Rebuilt from current production bytes
(`shots/LEGEND-sheets-20261202.png`, 24 roster rows at the derived 12-cell law): every `_r`
faces right, identity marks and pigments read, no clipping/hole/transparency failures. Then the
promotion's *own* claim was tested against git rather than trusted — **48/48 sheets byte-exact
lineage, `promoted cell k == pre-promotion cell 2k`, both facings, whole roster**, so
lossless-selection holds and the legend's facing proof is inherited from a fact.
`fleet_gait_strips.py` was born for the motion half (the still is necessary, not sufficient):
**24 species, 24 loops, 0 flagged, 0 missing**; a cell spans 0.332–0.589 of its area fleet-wide
(body size, not defect), while the worst cell anywhere keeps **0.918** of its own species median —
and that ratio is the statistic that rules out the "one blank cell = 1/12 of the loop" flicker mode.
(An earlier draft of this line read 0.46–0.57, taken from three spot-checked rows; corrected the
same round — see the 2026-12-02 correction entry in `DECISION-LOG.md`.) Then
the owed autonomous call was **taken**: the legend law got a blocking suite stage
(`pilot/legend_gate.py`, content-hash attestation, not mtime) and replaying it against the real
incident yields **49 failures** where the suite of the day said 0.

**Fleet endpoints:** Lemonade is *half* back. `lemond` answers on this host at loopback `:13305`
but has **no models** (`lemonade list` = "No local models downloaded", `/api/v1/models` = `[]`),
and the configured target `<FLEET_Z13_HOST>:13305` (z13-lappy, ARP-reachable at its recorded MAC)
**refuses** connections. The dispatched clerk run died on `ETIMEDOUT`; the fleet work above ran
locally instead and is complete. No provider config edited — pointing it at a model-less endpoint
would just move the failure. `lemonade/Qwen3.6-35B-A3B-GGUF` remains the clerk tier when an
endpoint has a model (Qwen3.8-27B cannot host a sub-agent loop — forced `tool_choice` refused).

**Device: nothing is installed, and the blocker is now only the human's word, not the hardware.**
Measured 2026-12-02 on `:8060/query/device-info`: the living-room **3830R (`.158`) reports
`developer-enabled=true`** and its dev server answers `:80` with `401 Digest realm="rokudev"`; the
bedroom **3820R2 (`.244`) reports `false`** (that device was retired from the fleet record on
2026-12-05 by human word); `.221`/`.211` do not answer on 8060. A
`ROKU_DEV_PASSWORD` **is** in `~/.config/roku_env.sh` — an earlier pass reported the store as empty
because the grep pattern excluded any line containing "PASS", which is exactly the kind of
measurement artifact the measured-numbers law exists to catch. Recorded on TV: v0.25.43; the
candidate is build 45.
The candidate zip has been rebuilt from the post-merge tree (`dist/aquarium.zip` 13,530,940 B,
**md5 `b3422c4e51181307c8848ac4f0b2eb54`**, `major/minor/build = 0/25/45`, and its embedded
`manifest` is byte-identical to the tree's — i.e. a plain production build, not a `--sim` or
`--store` leftover). The identity `5ed73bc5…` recorded earlier is superseded by the merge.
`tools/deploy_roku.py` re-runs the blocking `--deploy` gate itself before a byte leaves, and
installing still requires the explicit human word (separately gated).

## Status snapshot — 2026-12-01 execution round (orchestrator A duty, after the queue walk)

**Gates:** re-run on `d117ba3` after the `sim-witness` stage was removed: `check_all --full` =
**PASS 32 / FAIL 0 / N-A 0** (fish-gate 101.7 s, brs-sim booted=True crashed=False, package two
runs byte-identical). The earlier 33/0 figure included the `sim-witness` row that is no longer
in the suite.

**Shipped this round** (`main` `2d13279`, pushed; four commits including slot B's REL-01/REL-06):
- **V-40 executed** — `pigment_landmarks.py` BAND pools a TRUE MEDIAN over mark-bearing frames instead of a
  tie-dependent index pick. `yellow_tang BAND keep 74% dcon +0.22 PASS` (was +0.31 vs TOL_CON 0.28);
  `TOL_CON` unchanged, no waiver, `pigment_controls.py` still convicts synthetic faults both ways.
- **V-37 executed as a calibration DOMAIN** — `SUNLIT_HEAD_MAX = 120.8` (brightest human-cleared PASS head).
  Heads brighter are measured+reported with **no verdict**; the four in-domain defects still fail; the gate
  has teeth both ways (`NEW OUT-OF-RANGE` / `DOMAIN MOVE`); report-only pupil-contrast advisory flags
  parrotfish (0.75× head, paler than every cleared PASS eye). Shipped art untouched.
- **ROKU-04 witness stays untracked.** `3c8d3f5` wired `tools/sim/web/witness.py` as `check_all` row
  `sim-witness` and tracked `tools/rel02_scenery_spike.py`. Both are back to untracked working copies.
  The add-or-delete word is still open. `check_all` does not call `witness.py`.
- **REL-02 measured** — five Store-budget strategies on real deflated zips, independently reproduced
  byte-identically; handed to slot B. mid_reef quantizes at 12.70 dB PSNR → "quantize everything" is not
  shippable; the 3-file hybrid (3,142,583 B) or the CDN split (3,479,841 B) is.
- **FA-V32 sourced** — four Store-safe flame-angelfish photos measured on one fan law. The ask's premise is
  measurably false: no licensed photo has an orange caudal fan. Maerz 2012 is still a better fan
  (ray 2.39 → 5.89, sat 46 % → 51 %, 3699×2466, same photographer/licence). Nothing adopted.

**Open human verdicts (2):** **VERIFY-41** eye-law calibration domain
(<http://<CANONICAL_HOST>:8094/#eye-sunlit-41>) and **VERIFY-42** which flame-angel photo
(<http://<CANONICAL_HOST>:8094/#fa32-source-42>). Everything else is signed and cleared.

**Device:** still **undeployed** — build 45 packaged and gated; `<ROKU_DEV_IP>` is off-LAN. A `/24` ECP sweep
found three Rokus (Kitchen TV 55S403, Bedroom Streaming Stick 4K, Living Room 65S535) and **none is the
3830R target**, so the stick is really absent, not re-addressed. Deploy stays human-gated.

**Incident #10:** slot B's REL-01 commit landed `.venv` as a tracked self-loop symlink, which broke
`.venv/bin/python` with "too many levels of symbolic links" in this checkout — i.e. every runbook gate
command. Untracked upstream (`476b471`), recorded in `tools/webgl/coord/INCIDENTS.md`, and `.venv` is now
gitignored; the real venv (`<HOME>/.venvs/aquarium`) was never gone.

## ▶ PAUSED 2026-12-01 (human: "get everything pushed to github and roku, pause work for now")

> **LIFTED 2026-12-02** by the human's own next instruction (they chose the eye lane as the next
> lane). Kept as history; the device blocker it describes is still live.

**GitHub side: complete.** `origin/main` carries the F12 promotion `bdfdf69` — 48 12-cell swim sheets +
`manifest` build 45 + `source/fish_catalog.brs` (`fishFrames()` 24→12) + `fish_manifest.json` + 4 byte-derived
gate JSONs — plus the record commits. Working tree clean, nothing unpushed. Pre-push gate `check_all --deploy`
= **PASS 25 / FAIL 0 / N-A 0** (`brs-sim PASS 46.0s booted=True crashed=False`, `zip-art checked=140 mismatch=0`,
`pkg-determinism PASS`, `ram-budget PASS`).

**Roku side: blocked on hardware, not on work.** `<ROKU_DEV_IP>` is off the LAN (`ip neigh … FAILED`, no ARP,
`:8060` and `:8087` unreachable, router fine), so **build 45 is packaged and gated but undeployed** and the
device still runs **v0.25.44**. Never power-cycle the stick over HTTP (`/keydown/PowerOff` stranded it for hours).
When it answers `:8060`, that is all that is left of this instruction:

```
cd ~/mellys-aquarium && .venv/bin/python tools/deploy_roku.py
.venv/bin/python tools/verify_deploy.py --observe=8      # expect: [aquarium] v0.25.45 start
```

**Open human verdicts — nothing waits on me:** **VERIFY-40** (yellow_tang landmark red, road unnamed: re-anchor
`CROP=120` / waive on signature / book F13 debt — the fleet now ships *with* that red recorded, so only the
verdict remains), **VERIFY-37** (eye anatomy), **VERIFY-39** (spotfin mask), **FA-V32** (`fa09-tail-32`).

**Two lanes from the Lemonade outage — one delivered, one dead.** `tools/sim/web/witness.py` (the ROKU-04
served-zip-vs-disk witness) **was delivered and verified** (PASS on :8665, fails correctly on :1 and on the
plaintext hub) but is **left untracked pending your word** — `git add` or delete; it is not wired into
check_all. The read-only inventory of the last 7 files carrying `// 24` **died with the endpoint** and is
still unclaimed; it needs an endpoint that supports forced `tool_choice` (see DECISION-LOG 2026-12-01).

## ▶ RESUMED 2026-11-30 (orchestrator A duty, post power cycle)

- **Boot check passed**: `main` was at `6fc80c3` + pushed, `git status --short | wc -l` = **55**, which IS
  the gated F12 promotion = 48 12-cell sheets + `manifest` (build 45) + `source/fish_catalog.brs`
  (`fishFrames()` 24→12) + `fish_manifest.json` + 4 gate JSONs. **The two `aquarium.zip` files are NOT in
  that count — they are gitignored artifacts** (this corrects what an earlier revision of this block said).
- **Round 3 committed** (`9fb3971`): the last five literal-24 sites were functional and in the
  bake/promotion path (`bake_contract`, `promote`, `turn2_bake`, two probes); `test_bake_contract`
  rewritten + wired; NEW `frames_law_selftest.py` wired (quick suite 21/21, negative control
  demonstrated). 21 consumers of the swim-cell law now derive it from one module.
- **`9fb3971` is NOT PUSHED** — the push died mid-round: gateway `<GATEWAY_IP>` unreachable, DNS
  failing, i.e. the ROUTER was still down after the cycle (that also, and only, explains the
  "z13 unreachable" reading — the bedroom box's state is unknown, not confirmed off). FIRST ACT ON
  A HEALTHY NETWORK: `git push origin main`, then re-probe `curl -m 6 http://<FLEET_Z13_HOST>:13305/api/v1/models`
  (the runbook records an IP drift `.195 -> .196` once before).
- **Servers running from this tree**: hub `:8094`, slot A page `:8091`, shot sink `:8082` (POST-only —
  a GET returns nothing, that is health). `:8081` is caddy/strixite, not ours.
- **Hub evidence bug fixed (`ad8110b` + regenerated pages)**: qualified citations were resolving to the
  WRONG FILE by basename collision - VERIFY-40 was served another round's digest, and three gate scripts
  came from a frozen sandbox copy under `shots/`. Text digests were also being dropped entirely (18 links
  now serve, 0 before). Guard wired as check_all row `hub-evidence`; quick suite **22/22**.
- **Prose-law sweep DONE in-house** (8 live sentences restated, 15 dated histories left as evidence,
  0 unanchored present-tense hits; two stale-shipped-claim bugs found by measuring). Nothing queued in
  that lane; the z13 box only matters if it is needed for a future bounded child.
- **Words outstanding**: **V-40** (gates the F12 commit + push) · V-37 (eye anatomy) · V-39 (spotfin) ·
  FA-V32 (`fa09-tail-32`) · and build-45's deploy word. Build 45 stays UNDEPLOYED.

## Status snapshot — 2026-11-29 late night (orchestrator A duty, standing goal)

- **DEVICE: v0.25.44 DEPLOYED + WITNESSED** (human deploy word): md5
  `2b998ad6` MATCH, `[aquarium] v0.25.44 start` @21:08:07, 0 error lines,
  soak recorder advancing. First install attempt was REFUSED by the OS 16.0.4
  compiler (`lib_dev_transport.brs` top-level statement — `dc3c4ef`, DEVLOG
  §18aq). Carries REEF-04 snow clause + ROKU-YC1 + LIB-02-S3b flag-off spike.
- **V-36 SIGNED + IMPLEMENTED (candidate UNDEPLOYED)**: MULTI-RETIRE TO
  37 MiB (human word, queue-walk part 2). `activateSpecies` now sweeps
  oldest-first until art ≤ `artRetireTargetBytes()` (37 MiB; floor 4, trigger
  law unchanged) — `tools/sim/v36_multiretire_law.py` ALL PASS, check_all
  19/0. `build_version=45` queued for the next package/deploy word.
- **FA09b RE-ANCHOR AUTHORIZED** (human pick after two-strike cap): rebuild
  the tail metric with human-witnessed anchors (V-29 TV legend + photo
  crops), then re-judge once. `--caudal-sharpen` stays default-OFF.
- **FLEET TIERING MEASURED**: lemonade Qwen3.6-35B = clerk-grade usable
  (byte-exact arithmetic, no judgment); MiMo endpoints unusable for agent
  loops (server-side OOM/404, 3 fails/2 endpoints). Details on the BOARD.

## Status snapshot — 2026-11-29 evening (orchestrator A duty, standing goal)

- **LEMONADE/METERS FIX CLOSED** (root cause + router reservation, see the
  afternoon snapshot; box is a sleeper by design — no data while asleep is not
  a fault).
- **DEVICE: v0.25.43 running; extended soak clean and advancing** — 334 LIVE
  samples @19:45, 0 duplicate `t=`, 0 gaps / 0 error lines through
  day→sunset→dusk→night, `memLevel=normal` throughout. Recorder hardened this
  evening (flock single-instance guard + start-time replay-seed dedupe,
  `5b95574`) after a self-inflicted double incident — see DEVLOG §18ap.
- **VERDICTS: ALL SEVEN SIGNED 2026-11-29 (queue walk, human at the helm).**
  V-29 WITNESSED OK · V-30 CUT ART BYTES TO FIT (40 MiB law stands) ·
  V-31 SIGNED OFF (rides next deploy word) · V-32 FIX TAIL POLYGONS (new
  FA09b lane) · V-33 WAIVE QUEEN PIGMENT (exact-signature waiver in
  GATES.md + gate code) · V-34 FUND THE EYE-GAP ART LANE · V-35 GO REDESIGN
  (C3 shadow half). Four new authorized lanes on the BOARD (byte diet, tail
  retrace, eye-gap, C3 slice); `verify.html` prints 0 open.
- **REEF-05 CLOSED TO MEASUREMENT** (`95e976b`): the mid seam x=30 is real
  (law: 1 seam, 6 px) but leaves 0 bare px on the composite the channel draws
  (fg_left descriptor class again); the far-band near-miss @ x=1118 does not
  exist on current geometry (stale baseline text). No composition decision was
  ever needed; no silhouette moved. RNG law for scripts touching reef builders
  recorded (shared seeded stream + single module instance — probe docstring).
- **GATES: check_all 19/0 at tip; hub 61 cards, prose-guard 0, 7 open badges
  proven on SERVED pages.** fish_gate fleet stays RED on pigment ONLY — by
  design, fail-closed until the V-33 word. **Nothing deployed, promoted or
  packaged; no fish or scenery bytes changed this session.**
- **AUTONOMOUS BACKLOG: EXHAUSTED** — every remaining lane is gated on a human
  verdict (V-29..V-35); duty keeps the soak, hub, and gates warm.

## Status snapshot — 2026-11-29 afternoon (orchestrator A duty, standing goal)

- **HOST/SYSTEM: usage-meters error fixed — root cause was the plugin
  pointing at a stale lemonade IP.** `z13-lemonade` (the bedroom box) moved
  `.195 -> .196` via DHCP; the meters config was repointed and a router DHCP
  reservation added so it stops drifting; verified end-to-end while the box
  was awake (real readings through the new path). The box is a sleeper: when
  asleep the row shows no data — that is expected, not a fault.
- **DEVICE: v0.25.43 still running; the extended soak is alive** (repo-side
  `tmp/logs/roku03-soak-v0.25.43-20261129b.log`, bytes verified advancing —
  liveness by output, never by bare pgrep).
- **fish_gate fleet re-baseline CLOSED (`3ddaad0`):** the 11-29 fleet run's
  two reds resolved — `facing` was STALE CALIBRATION, not art (cleared via
  the probe's sanctioned `--calibrate --ref-rev` path: achilles vs `5e21846`
  0.94/0.66, anthias vs `9390e08~1` 1.00/0.48, moorish vs `3e7f517~1`
  1.00/0.71, mirrored controls all passed; zero art bytes touched; also fixed
  a hardcoded-date honesty bug in `calibrate()`). Fleet re-run: **FAILED
  STAGES: pigment ONLY**, wall 133.4s — the fleet is exactly one human
  verdict (V-33) away from a green fish_gate, and correctly stays RED until
  then (fail-closed is the feature).
- **EYE LANE, two rulings, both measured:** (1) substrate caveat SETTLED
  (`9040c42`): the native skins carry the eye structure for every measurable
  held defect (ring/pupil 3.1–83.8x, disc radius 23–47 px vs 1–2 px surviving
  to the cell); law stays at sheet level — the fused eye IS what the TV shows.
  (2) RING-SURVIVAL scout ANSWERED (`ede93f0`): walking the byte-faithful
  production chain with the GATE'S OWN law, the failures exist AT FULL FILM
  RESOLUTION (yellow_tang ring edge arc 0.00 at all 5 yaws, ring 1.04–1.08x
  head vs the 1.35x law; humuhumu fused band at film scale AND cell; rebuilt
  cells byte-match shipped to 1 paste-rounding px) — **the resize law is
  exonerated; the correction to (1)'s denominators is recorded in the story;
  the repair route is skin contrast, a human art-lane call.**
- **OPEN VERDICTS (hub `/verify.html`): V-33** queen v4 pigment red — a
  BOLDNESS finding (keep 127% coverage passes, contrast 0.54 vs law 0.47
  fails; v3 measured PASS keep 105% con 0.45, so the step came with the V-25
  raw-sculpt promotion): waiver / desaturation lane / law change. **V-34 NEW:**
  eye-gap fidelity conflict at source (fund the art lane / accept as permanent
  / reformulate the law). Plus V-32 (FA09 tail), V-31 (marine snow), V-30
  (express eviction, full day-cycle evidence), V-29 (43 deploy witness).
  Hub 60 cards, prose-guard 0; V-33/V-34 badges proven on the SERVED pages.
- **GATES: check_all 19/0 at tip; no fish bytes changed this session** (fish
  changes stay gated on V-33 by design). Nothing deployed, promoted or
  packaged this session.
- Docs: DECISION-LOG x3 today (facing re-baseline, V-33, scout + correction),
  story FISH-ART-10 caveat + scout rulings, BOARD journal + task closure all
  current; duty servers re-armed after this morning's outage (8091/8082/8094
  all answering).

## Status snapshot — 2026-11-29 noon (orchestrator, standing goal)

- **DEVICE: v0.25.43 running, 10-hour soak COMPLETE and clean** — 604 LIVE
  samples, 0 gaps / 0 errors, night→dawn→day crossed with zero error lines
  (the day window is where v0.25.29 had its OOM wake-failure loop). Art
  working set peaked +21.5 MiB over the 40 MiB law; evictions are rotating
  churn across 23 species, nobody permanently exiled. Recorder stays armed.
  Digest folded into V-30 (@67m / @4h11m / @10h01m rows).
- **OPEN VERDICTS (hub `/verify.html`): V-32 NEW** (FA09 tail: repaint arc
  closed by two strikes; photo proves the tan fan is colour-faithful — the
  defect is lost ray striation; fund the texture lever vs accept), plus V-31
  (marine snow), V-30 (express eviction — now with full day-cycle evidence),
  V-29 (43 deploy witness).
- **FISH-ART-10 eye gate — facing law ruled from evidence:** the fixed
  cell-4=head-on assumption is DEAD (E2e facing scan, per-cell × fleet).
  flame_angel cleared (face at c3, PASSES); clown_wrasse/pyramid_butterfly/
  spotfin = NEW yaw-arc sheet defect class (their turn2 warp squashes side-
  only cutouts — no cell shows a face); moorish_idol = law gap (eye lives in
  the natural dark band). Real eye defects: **10**, down from a raw 15; E2f
  is landing the per-species-cell gate now (`EYE-FLEET 21/10 fail/3 no-face/
  1 law-gap`). Repair campaign may now be funded from the clean list.
- **GATES: check_all 19/0 at tip; tracked provenance/manifest clean** (one
  incident tonight: a candidate `out/` bake poisoned tracked provenance and
  reded the standing asset-manifest gate ~30 min — fixed `92cff86`, new law
  in AGENTS.md: candidate bakes always `--no-provenance`).
- **Nothing deployed, promoted or packaged this session.** FA09 fin_fill
  mechanism sits in code, dormant (`fin_fill=False`), shipped bytes untouched.
- Docs: DEVLOG §18an, DECISION-LOG 2026-11-29 entries, story FISH-ART-09/10
  rulings all current; BOARD A-lane claims updated.

## Status snapshot — 2026-11-30 morning (orchestrator, standing goal)

- **ROKU-03 SOAK WINDOW CLOSED (morning runbook executed 08:13+):** recorder
  killed, watchdog `DONE` on schedule, **0 ALARM / 0 error lines across the
  18.3 h span** — final digest: 618 LIVE + 465 REPLAY, 2 gaps, memLevel
  normal ×1,083, availKiB floor 440,572 (no trend, uptime t=0→39,939 s),
  535 evictions / 23 species, worst `artTotalKiB 62,003 KiB`. Folded into
  the V-30 card (FINAL paragraph) + V-38 card (OVERNIGHT STRENGTHENING) +
  DECISION-LOG; served-page grep proven on `verify.html`.
- **OPEN VERDICTS (hub `/verify.html`): V-37** (eye-law vs anatomy, yellow_tang
  only), **V-38** (F12 diet: fund combo / F12-first / reject — now with
  full-night eviction evidence), **V-39 NEW** (spotfin re-key premise measured
  FALSE: band 0.23x vs head, sheet matches source distribution, faceless cell
  covered by YC1 — accept / re-key anyway / eye-gate anchor first; crops on
  card `spotfin-band-39`), plus the standing **build-45 deploy word**
  (V-36 sweep + YC1 + compile fix, UNDEPLOYED candidates; V-36 pacing and the
  V-30 fleet-promise clauses were SIGNED 2026-11-29).
- **RELEASED NEXT STRIKE (no gate):** the V-32 signed word (FIX TAIL
  POLYGONS) puts the flame_angel caudal-fan re-trace → re-cut → re-bake →
  legend lane on the board; story box L729 closed citing the verdict.
- **Ledger hygiene done:** YC1 story box flipped (law PASS, candidate
  undeployed), BOARD C3 row flipped to the V-35 closure, spotfin strike
  rewritten with the measured numbers, `docs/stories/` now has only real
  open work: the art ledger strikes list + the released V-32 lane.

## Status snapshot — 2026-11-29 pre-dawn (orchestrator, standing goal)

- **DEVICE: v0.25.44 running** (deployed + witnessed earlier, md5 `2b998ad6`);
  soak recorder log `tmp/logs/roku03-soak-v0.25.43-20261129b.log` spans both boots
  (v0.25.44 start line @21:08:07). @9h19m: 0 error lines, memLevel all-normal,
  261 old-law retire events (build 45's V-36 sweep is NOT on the device yet).
  Watchdog `tools/sim/soak_watchdog.py` alarms into
  `tmp/logs/soak-watchdog-20261129.log` if the log stalls >12 min. (relaunched under setsid after the first
  plain-nohup launch died with its shell; verified alive 2 min in by its python
  invocation pid 950096 + START line, not a bare pgrep echo).
- **OPEN VERDICTS (hub http://<CANONICAL_HOST>:8094/verify.html):** V-37 eye-law vs
  anatomy on solid-colour heads (reformulate / waive+cand2 / debt); V-38 F12 frame
  diet (fund combo / F12-first / reject) — now carries the DEVICE-CURRENCY numbers:
  modal 16-set roster artTotal = 49.0 MiB incl the legacy `turn_` class; corrected
  combo fraction x0.4745 (legacy turn_ = 3-cell, never halves) -> ~23.3 MiB = zero-eviction margin. Build 45 (V-36 sweep)
  packaged-ready, needs its own deploy word.
- **MORNING RUNBOOK:** (0) stop the soak deliberately: `kill` the
  `roku03_soak_recorder.py` pid (it never ends on its own; the digest's final
  span is its last flush); a `DONE` line in the watchdog log ~08:13 is its own
  window closing - NORMAL, not a stall; (1) `grep ALARM
  tmp/logs/soak-watchdog-20261129.log` (empty = clean night); (2)
  `.venv/bin/python tools/sim/roku03_soak_digest.py tmp/logs/roku03-soak-*.log`
  for the official ROKU-03 numbers -> fold into the V-30/V-38 cards +
  DECISION-LOG. READING THE DIGEST HONESTLY: LIVE stats froze at the 21:08
  v0.25.44 reboot (console serves one client; uptime span reads 0..27495 s) -
  freshness since then is proven by ADVANCING t= REPLAY + BOOT lines, and the
  night's zero-error count covers the whole log either way;
  (3) fleet legend is current (no shipped bytes changed all day — candidates live in
  tmp/diet_f12/, tmp/diet_w087/, both gitignored).
- **Lanes closed by measurement tonight:** FA09b (bake preserves the fan, x0.95/1.07);
  Qwen3.8-27B verified working on z13 (7.5 tok/s, tool_calls, sub-agent loop PASS;
  clerk tier Qwen3.6 re-loaded for overnight dispatches); fish_gate background reds
  folded to their signed waiver signatures (live pigment stage ALL GREEN).

## Status snapshot — 2026-11-29 late-night (orchestrator, standing goal)

- **ON THE DEVICE: v0.25.43** (`9ecf2eb`), canonical identity RE-CONFIRMED
  post-power-cycle: zip re-derived from the commit reproduces `md5 99ef2afd…`
  byte-exact and `verify_deploy.py` reads `package identity: MATCH` +
  `runtime: RUNNING` (drift row was already closed 11-28 by `c2539da`; see
  DECISION-LOG 2026-11-29). Hub `DEPLOYED_*` re-pinned to 43.
- **ROKU-03 FIRST REAL SOAK RUNNING** (`/tmp/opencode/roku03_soak_recorder.py`
  since 02:14): screensaver stayed active — LIVE advancing stats, **zero gaps**,
  21 species-retirement events logged (V-30 fodder; night-2 fixture already
  pinned as eviction-gate CONTROL 4). Morning: digest into ROKU-03/V-30.
- **UNDEPLOYED CANDIDATES awaiting words:** V-31 marine-snow Roku clause
  (committed `9a00531`, `MS01-LAW PASS`); V-29 is the 43 on-screen pass;
  V-30 budget call (a)-(d). None packaged or deployed — device untouched.
- **LIB-02 advanced to the integration edge:** S1 pure-BS SHA-256 (`191e40b`)
  and S2 transport-injected fetcher core (`32bae39`) committed, both now
  `check_all --full` stages; S3 plan gate recorded (device verify =
  size+adler32 — pure-BS SHA measured ~10.7 KB/s; APPROVALS row 34); S3a
  (adler32 lane) in child execution as of this writing.
- **REEF-07 clause 1: reef_head.glb FAILED source-proof** (17,052 components,
  largest 0.36% — shattered cloud, `955e7ce`); procedural substrate stands;
  integration clauses blocked on a NEW coherent capture (asset/human input).
- **LANES BLOCKED (human acts):** V-29/30/31 verdicts; FISH-ART-06 tone calls
  (APPROVALS 3, 9); LIFE-RUNTIME-PROMO (flip word + burrow-option pick +
  deploy word); LIFE-02 row-11 eel re-film (re-opening row 11 is a human act);
  deploy words generally.
- Earlier snapshot (2026-11-28) follows, kept for history.

## Status snapshot — 2026-11-28 late (orchestrator)

- **ON THE DEVICE: v0.25.43** (`9ecf2eb`, deployed after the human's word) =
  FISH-MOVE-07 bilinear scaling + climb/diving tail-beat, FISH-MOVE-08 far-fish
  band tracks the live reef edge. Console-witnessed (`fps 59.7–60.0`, `fish=13`,
  `err=False`); **V-29 open** for the human on-screen look
  ([verify.html](http://<CANONICAL_HOST>:8094/verify.html)). No art bytes moved in
  this build — on-device sheet hashes are byte-equal to the tree.
- **DRIFT (device, v0.25.43): was already CLOSED 2026-11-28 by `c2539da`** —
  the drifted reading was an instrument error (`verify_deploy` had read a second,
  offline `<OTHER_LAN_HOST>` entry; the device is `<ROKU_DEV_IP>`), and the
  canonical zip was then re-installed byte-exact. This bullet lagged that close
  (swept 2026-11-29 after the human power-cycle re-check, which CONFIRMED it:
  canonical zip re-derived from `9ecf2eb` reproduces `md5 99ef2afd…` exactly,
  and a read-only `verify_deploy.py` against it reports `package identity:
  MATCH` + `runtime: RUNNING via <screensaver> id=dev v0.25.43`, console LIVE
  with stats advancing). ROKU-03 soak + the
  caustic/shaft witness still need an idle tank (the device left the network at
  midnight, so no idle-struck soak happened).
- **LANES OPEN:** V-28 bubbles shipped with v0.25.42 per the verdict (they ride
  43 too) — an on-screen bubble look is part of the V-29 pass; LIB-02 runtime
  downloader, FISH-MOVE-04, FISH-ART-06 named species, and the marine-snow slice
  (V-28's deferred follow-on) are unblocked backlog. Moorish idol stays blocked on
  art direction (t04 rejected, recipe preserved).

## Status snapshot — 2026-11-25 (orchestrator, standing goal — pause word is the human's)

- **ROKU-06 HALF-2 SHIPPED TO REVIEW 2026-11-24 (deploy gated with ROKU-05):**
  `depthBuckets()` now tints `mid` `&HECF6FFFF` / `far` `&HD9ECFFFF`, `near` identity
  as the control. Hue-only, brightness-preserving blend toward the measured noon
  mid-water `&H0B5FB0FF` (`environment.brs:251`), so `coolDim`'s lf + night cast stay
  the only brightness source: depth factors are identical at day and night, and
  far-red at night stays at 54.5% of near-red at day. Zero per-frame cost (baked per
  light bucket by `artMaintenance`). Evidence deliberately avoids a fake matched sim
  A/B (spawns are unseeded): `tools/webgl/shots/ROKU06/ROKU06-TINT-PREDICTED.png`
  (exact maths on real sheet pixels) + `ROKU06-TINT-CONTEXT.png` (full tank +
  measured population chroma with an open-water control). Gate 17/17; verdict
  **VERIFY-15** (SIGNED 2026-11-25, tint OK) + deploy word **VERIFY-14** (word GIVEN +
  EXECUTED 2026-11-25 — device record below), re-worded to the bundled build 39
  (37 → 38 → 39: each renumbering was forced by shipped bytes, see LIFE-01 below).
  Record: DECISION-LOG 2026-11-24 (later), `docs/stories/roku-runtime.md` ROKU-06.
- **ROKU-05 FOLLOW-UP CLOSED 2026-11-24 (lane complete, deploy gated):** lazy turn
  art is now charged into the 40 MiB fish-art budget and evicted with its species
  (`turnArtBytes()` feeds `fishArtBytes()`/`artTotalBytes()`; `dropArtSet()` frees
  both turn tables, keeping `invalid` no-art markers). Witness: forced 6 MiB budget,
  303 retirements, counters reach exactly 0/0 KiB at t=145-155 s. First packaged as
  v0.25.36 (`404d1e81`), **renumbered into the bundled v0.25.37** (`e183f7c0`) when
  the depth tint changed the bytes, then **into v0.25.39** (`ad2395ef6daadb…`,
  18,186,580 B) when the LIFE-01 creature fix changed them — ROKU-01 gate 17/17 on all
  three, zip re-produced byte-identically by an independent package run. Tint and memory
  bytes are unchanged across 37/38/39, so `VERIFY-15` is unaffected by the renumber.
  Both since closed: `VERIFY-15` SIGNED 2026-11-25 (tint OK) and `VERIFY-14` (deploy
  word for the bundle) GIVEN + EXECUTED 2026-11-25 — build 39 is DEPLOYED, not pending
  (Device bullet below). Full record:
  DECISION-LOG 2026-11-24 (later), `docs/stories/roku-runtime.md` ROKU-05.
- **BAKE-05 HALF-1 (DIMENSIONS) SHIPPED 2026-11-24 — tooling only, zero channel
  bytes:** `manifest_emit.py` now regenerates `swim.FRAME` (25 entries) and
  `make_sheets.TARGET_W` (24) inside `BEGIN/END GENERATED` regions from
  `fish_manifest.json`, joining `fish_art_table.brs`; `manifest_check.py` **C8**
  re-derives them and fails per stem. 12 stale FRAME values corrected to the
  shipped sheets (queen 95 -> the shipped 76, cleaner 52x17 -> 100x31, …); the
  manifest gained `cell` on `visitors`/`runtime_special` so `whitetip` (350,120,
  no shipped sheet) round-trips instead of vanishing. Law proven by four tamper
  classes + an aborted emit on a fake cell; `main.js`/`fish_cfg.py` measured
  non-dimension or circular and were left hand-kept. Gate 17/17, zip **unchanged**
  `e183f7c0`. Record: DECISION-LOG 2026-11-24 (later), `docs/stories/bake-pipeline.md`.
- **LIFE-01 (garden eels) CODE COMPLETE 2026-11-25, flag still false:** the 1.22
  upscale of the signed 71×206 sheet is gone (art is 1:1, law parsed back out of the
  runtime by `creature_scale()` + `creature_gate.py` check 4, both proved to convict);
  anchors re-proven `4 hit / 0 MISS` at 1.00 so `images/creatures/manifest.json` never
  moved; art set 682 → 457 KiB measured in-boot. The PROMO burrow mark shipped on the
  **small** cell after measurement showed the plan's big cell (196 px) cannot fit the
  colony's 162 px burrow spacing and bleeds into one dark band (gap sand −39% vs −5%;
  near-black 49% vs 3%). Flag-on /tmp witness: `set=457KiB`, spawns at x374/536/692/854,
  zero `no burrow mark`/`no bitmap memory`/page errors, no spawn after dusk. Frames +
  numbers: `tools/webgl/shots/LIFE01/` (hub `creatures-39`). **`VERIFY-17`** asks the
  flag word and the mark level.
- **NEXT (2026-11-27):** `V-17..V-22` were signed 2026-11-26 and executed (`55e9c9d` + `5b69243` + V-19 fleet promo):
  - `VERIFY-17`: `keep parked` (`creaturesEnabled()` stays `false`).
  - `VERIFY-18`: `adopt bars, drop ±16, keep ±31` (`posture_bars.py` updated to ±31 only).
  - `VERIFY-19`: `bake C-bend` — all 18 3D species filmed/baked (`bend=0.6`, `cleaner_wrasse=0.35`), promoted into `images/fish/` + `fish_manifest.json` (4 direct-2D species unchanged), `turn2_check` 22/22 PASS, `dist/aquarium.zip` build-39 unchanged pending next package.
  - `VERIFY-20` / `VERIFY-21` / `VERIFY-22`: `approve` — `source/main.brs`, `source/environment.brs`, softer `images/scenery/fish_shadow.png`, and `caustic_{a2,a3,b2,b3}.png` committed (`55e9c9d`), awaiting next authorized package/deploy.
  - **No open human words** (was: `VERIFY-23` / `VERIFY-24` / `VERIFY-25`, all
    signed 2026-11-27): `VERIFY-25` queen v4 = **approve + PROMOTED** (yaw-cap
    retired, shipped v0.25.40 — FISH-ART-07 CLOSED); `VERIFY-24` shafts =
    **sway & breathe** (committed, shipped v0.25.40 — REEF-04 translation
    deployed, device eye + bubbles clause remain); `VERIFY-23` achilles t04 =
    **approve + PROMOTED** (shipped v0.25.41). `VERIFY-26` (2D PD eels)
    registered and **rejected** 2026-11-27 — candidate shelved, eels stay
    parked. VERIFY registry: zero open. LIFE-01's 1.22 upscale fix and REEF-04's
    Roku caustic/shadow/shaft translation now run on the device; scheduling the
    remaining witness/bubbles slice stays the orchestrator's call.
- **Device: v0.25.41 + Option A backdrop LIVE + WITNESSED (deployed EXTERNALLY
  2026-11-27; local witness — NOT a new deploy authorization on this host).**
  The user re-deployed the rebuilt package (HEAD `bdb7035`: Option A unified
  Hawaiian reef backdrop over the achilles-t04 v41 payload) **from another
  computer**; this box only verified it. Local `dist/aquarium.zip` measured
  2026-11-27T16:45:39-07:00: 19,580,590 B, sha256
  `817156aa3c9f6a5463369f94801ba45b218ba2be285bd2bfa59944c40fa6b948`, md5
  `2fed06dc231bb11b11cdfae1ec2a0cfa`; `verify_deploy.py --observe=5` proved
  device Melly's Roku (3830R) carries the **identical package** and runtime
  **v0.25.41** — fps 58.2 at t=60 s. This supersedes the same-version
  pre-backdrop v41 witness (`f9fb21c0`, 18,305,669 B, DECISION-LOG 2026-11-27).
  Record: DECISION-LOG 2026-11-27 (external deploy + local witness).
  **Candidate update 17:01:** another slot rebuilt local `dist/aquarium.zip` to
  19,581,892 B, sha256
  `ed22804f57606c998633711e0d475a3b8e8ce52903ef8b7e3ae3539bba9f1007`, md5
  `55be1c811c41c8aeb258462f7e3aae77` (still build 41). A 17:09 device recheck
  proves the Roku still carries the witnessed `817156aa…` / `2fed06dc…` package;
  the local zip is therefore a newer **UNDEPLOYED CANDIDATE**, not on-device bytes.
- **Device (previous): v0.25.40 LIVE + WITNESSED (DEPLOYED 2026-11-27)** (user deploy word; supersedes v0.25.39 of 2026-11-25): queen v4 (goggles fixed, yaw-cap retired) + C-bend fleet turns + school-shadow cap + evolving caustics + depth/sun-skewed shadows + swaying breathing shafts. Gate ROKU-01 18/18; zip 18,313,939 B sha256 `1e1f77f7…`; on-device md5 MATCH; boot line v0.25.40; live stats fps=59.7 phase=day fish=18; zero errors. Supersedes v0.25.39 (sha `ad2395ef`):
  VERIFY-14 word 'Deploy 39'): bundled build = ROKU-05 turn-art memory fix +
  ROKU-06 depth tint (TINT OK) + LIFE-01 creature fix parked — garden eels still
  OFF (`creaturesEnabled()` false). check_all 18 pass / 0 fail before upload; zip
  18,186,580 B sha256 `ad2395ef6daadbcf…` installed on Melly's Roku (3830R,
  OS 16.0.4) with identical on-device md5; identity MATCH v0.25.39 — active
  `dev/ssvr: Aquarium`, uptime advancing 420→480→540→660 s, fps 56.9–59.9, fish
  14–23 with territory/cleaning behaviors, zero error/panic/exception lines;
  screensaver auto-started after ~140 s idle, no PowerOff. Supersedes v0.25.35
  (2026-11-24, V-12 word): REEF-07 raked-sand floor `4cf87f02` + 4-burrow eel
  anchors `57e1bfdf` — both ride in 39; that witness: identity MATCH md5
  `1342dd46` 18,184,501 B, boot line `v0.25.35 start`, fps 59.7, zero errors.
- **VERIFY-13 verdict recorded 2026-11-24 (human):** "two different dots but one
  dark band still bridges both" = STILL BRIDGED. Yaw-cap retirement BLOCKED
  (source/main.brs cap stays); FISH-ART-07 route-2 sculpt (already funded,
  plan-gate approved) is the only remaining path. Route-2 lane is next.
- **QUEEN FACE-FIX PROMOTED** (`3f8718d`, VERIFY-07 word): 6 sheets (Q2queen,
  md5-verified), registry current w/ 32 negatives, provenance+turn2 merged,
  studio loader on `queen_angelfish_v3.glb` (sha 7de4fdac…), tank J due
  re-shoot delivered (fish_gate ALL GREEN, zero excused reds). **v0.25.34 =
  queen delta ONLY — packaged, gate-green (check_all --full 19/19), zip
  re-witnessed 175/0 after the packaging pitfall; deploy = VERIFY-08 (human
  word).** Yaw-cap retirement stays blocked until 34 is device-witnessed.
- **REEF-07 candidates gate-complete, verdict owed (VERIFY-10):** S1 spacing
  law 76->160 / 6->4 (stashed: patch in `shots/REEF07/`), S2 raking-grain
  floor candidate x3-md5 `4cf87f02` (shipped anchor `43f7f95d` untouched).
  LIFE-RUNTIME-PROMO remains a separate gate; these are its inputs.
- **LATE 11-24 VERDICT ROUND:** V-08 DEPLOY 34 executed+witnessed (`ce6fbd73`; first-run `--full`
  gate incident — stale-tree bytes briefly labeled 34 — rolled back + redeployed canonical, log dated).
  V-09 APPLY 2-5 (keep violet), apply queued behind AB3 lane's water.js temp-edit. V-10 PROMOTE executed
  (floor `4cf87f02`, manifest `57e1bfdf`, build 35 witnessed `47be1dc7`). V-11 RELEASE posture batch.
  Open: **VERIFY-12 only** (deploy word for 35) + tonight's TV cyclops read (unlocks yaw-cap retirement;
  pure-runtime slice pre-planned in shots/lane-reports/cap-slice-PLAN.md).
- **POST-SNAPSHOT (later 11-24):** row-8 posture RE-PRESENT delivered -> VERIFY-11 (pitch=rung;
  bank = foreshortening law, 2 px at catalog scale; 2 proxy-bar misses proven calibration artifacts,
  documented not silenced); C3 shadow-half parked item RESOLVED (grain-free conviction law, real
  verdict, `c68343c`) -> VERIFY-10 card amended with candidate shadow PASS; row 18 feat/* branches
  measured superseded. Open verdicts now: V-08 / V-09 (+card palette-ab2) / V-10 / V-11.
- **PALETTE (VERIFY-09, in progress):** row-9 anchor audit -> 5 rig-constant
  deltas, ALL human-verdict territory (uTop reverses PSYCHE pass; shaft x2.4
  supersedes the 11-20 "0.045 stands" close; fog needs the uMid!=uLow reading).
  v2 what-if/lattice A/B frames being shot now; `water.js` byte-identical
  throughout (md5 `14f66c59…`).
- **LAW NOTES this round:** (1) only the human pauses the standing goal — a
  2026-11-24 "pause" entry was rescinded (`74cd8f2`); (2) `check_all --full`
  re-bakes dist from the WORKING TREE and leaves the SIM variant — never run
  it with uncommitted channel bytes, always finish on production `package.py`.
- **Suite:** quick 13/13; `--full` 19/19 (queen promotion round).

## Status snapshot — 2026-11-23 (orchestrator, standing goal)

- **Lanes:** the 11-22 23:00 double reboot killed every running lane and wiped
  `/tmp/opencode`; all three affected arcs were rescued today. HUMUHUMU-REFILM
  (row 16) FINISHED by the orchestrator (sheet-dust regression caught by fleet
  gates, sheets re-baked under the canonical close law, all gates green, commit
  `7d41da3`). TANG-01-S1 and REEF-06e finish-lanes ran to completion and are
  RULED (see below); both slots released. Registered probes + lane tooling
  committed (`f5c7378` + today's bundle); candidates mirrored into
  `shots/reef06e-candidates/` and `shots/tang/` (reboot-safe per 11-22 law).
- **TANG-01-S1 RULING:** the "topology red" was NOT geometry — solid reads 72%
  in / 0% odd (healthier than shipped achilles 60%/1%). Sole fault was the INK
  law convicting the REAL dark achilles photo because the floor-15 waiver was
  filename-keyed to `_v2`. Orchestrator verified texture identity 3-way (md5
  `27395c91…`: candidate == v2 == `build/skins/achilles_tang_skin.png`) and
  amended the waiver to follow the pinned SOURCE BYTES (floor stays 15;
  spotfin black-diffuse control re-run green). Hub card `tang-ink-ruling`.
- **REEF-06e RULINGS:** L1 grounding — scoped-AO `sandC2` ACCEPTED (wall p90
  +23.7→+14.3, r07 grounded −11.2, floor_gate 10/10); residual b01 +4.55 > +3
  law → ONE b01-only seam pass, then promote. L2 living light — no-op ships.
  L3 sway — ACCEPTED, 2 manifest rows only (5→9 distinct separations, t0
  byte-identical). L4 night tint — no-op. Report + 8 frames in
  `shots/REEF-06e-F-*`; hub card `reef06e-verdicts`.
- **LANES (cap 3; none live — 3 slots free):** I: REEF-06e-P **CLOSED —
  PROMOTED `35566f1`** (b01 rim +0.83 vs +3.0 law via one documented constant;
  sha-minimal sand_floor + 2 sway rows; orchestrator-verified audit re-run +
  suite). J: TANG-01-S2a **CLOSED — CLEARED** (convict + yellow candidates
  verified; chain reproduces achilles byte-identical; card `tang-s2a-cleared`).
  K: LIFE-RUNTIME-PARK **CLOSED — PROMOTED `ecd1c9a`** (generated burrow
  anchors + shared art set + retract-at-night, flag byte stays false; sim
  witness complete: night retract 15->0 eel px, 682 KiB shared vs ~2,047 KiB
  HEAD = 3.0x; hub card `creatures-p-anchors`).
  L: TANG-01-S2b **CLOSED — CANDIDATES ACCEPTED** (3/3 t01c1 films, 18 sheets
  determinism-x2 orchestrator-proven; convict facing ruled RIGHT — ref-IoU/
  gait/construction/legend over the flipped rise heuristic; convict ink 0.79 =
  documented open defect, fleet floor stays 0.80, one bounded warp-anchor
  attempt at promotion prep, human floor call if it misses; hub card
  `tang-s2b-verdict` carries the legend + f6 waiver review; lane registry +
  turn-id deltas committed `7dbb330`). **Deploy slice EXECUTED 2026-11-23 —
  v0.25.32 deployed + witnessed (device bullet below). **TANG FLEET PROMOTED
  2026-11-23 (VERIFY-02 word; row 4 CLOSED; commits 5e21846 + e9f27b2, all gates
  19/19)** — v0.25.33 packaged, awaiting its deploy word (VERIFY-04). Device
  eyes owed on v0.25.32 tonight (VERIFY-01): in-cruise humuhumu + turn/dash/rest
  (FISH-MOVE-05) + queen-turn cap read. Next autonomous lanes: rows 9/10 hybrid
  sweeps (orchestrator drafts, human picks) and the FISH-ART-07 route-2 plan
  gate.**
  M: TANG-01-S2c **CLOSED — INK DEFECT CLOSED 2026-11-23** (attempt 1/2 green:
  rear-thickness export knob, frac 0.82, orchestrator re-measured 0.816; tang fleet
  now fully cleared on the six-stage chain — convict promotion bytes = S2c sheets;
  promotion gated on human legend/f6 review; hub card `tang-s2c-ink-green`).
  N: REEF-05R plan-gate **CLOSED — NOT-A-VISIBLE-DEFECT** (composite union cover 1.000 /
  0 px bare run, orchestrator re-measured + crop eye-verified; no art change; the
  11-16 'art call' framing corrected; side findings for determinism_check.py +
  probe C3-leg calibration on BOARD).
  P: REEF05R TOOLING **CLOSED** (determinism_check.py retired; probe C3 sentinel+
  denominator fixes, pooled truth 1.000; C3 VERDICT SPLIT: top pool-driven, shadow half
  PASS/OPEN/FAIL honest; prose/md5-anchor hygiene across RESCENE-PROCEDURE et al;
  selftest 11/11, check_all 13/13. PARKED open item: shadow-half redesign).
- **Suite:** quick `check_all` 13/13 green (two creature gates wired);
  `--full` **17/17 — zero reds for the first time** (the last red was the
  TANG-01 stale-waiver verdict above).
- **Tooling:** the roadmap sidebar plugin is fixed + improved in-repo
  (`.opencode/plugins/roadmap/tui.tsx`): stale global duplicate disabled (the
  "Plugin failed" cause), header-name index parsing, suffixed-id support,
  status badges, collapsed Done rows. Needs a TUI restart to take effect.
  _Correction 2026-12-05: "in-repo" was true when written and is not now._
  `git log` shows that path added in `821e2c4` and deleted in `d11da18`
  ("Move roadmap OpenCode plugin to global jbhicks/opencode-plugins").
  The live build is `~/opencode-plugins/packages/roadmap/tui.tsx`, loaded
  as `@jbhicks/opencode-roadmap`; the loaded cache copy is md5 `c10ea49a…`,
  identical to that source, so no copy has drifted behind the other.

## Status snapshot — 2026-11-22 (evening)

- **Human list is [`APPROVALS.md`](APPROVALS.md) — a 10-call verdict batch was
  ANSWERED 2026-11-22** (rows re-struck; open now: row 20 remainder = fund
  queen route-2 sculpt; row 17 fin/effort lane call;
  rows 9/10 browser lanes scheduled/deferred; row 18 residual = 2 feat/*
  branches). Hub: http://<CANONICAL_HOST>:8094/ — all cards re-titled to match the
  verdicts; evidence-resolver bug fixed (subdir thumbnails had silently dropped
  from 5 verdict cards).
- **Device: v0.25.33 — DEPLOYED + WITNESSED 2026-11-23 (VERIFY-04 word; tang fleet art live;
  identity MATCH, boot line v0.25.33, fps 59.8). Prior: v0.25.32 — deployed + witnessed 2026-11-23 (row-21 second
  package).** `check_all --deploy` **16/16** green (two creature gates +
  deterministic double-package identity), install MATCH (18,262,181 B, md5
  `1675ba05…`), witnessed `<screensaver> id=dev v0.25.32: Aquarium` RUNNING,
  boot line `v0.25.32 start … model=3830X`, fps 56.3, uptime advancing, zero
  error lines. Package = REEF-06e-P grounded floor + 2 sway rows + humuhumu
  bob re-film + LIFE-RUNTIME-PARK runtime SHIP DARK (flag byte false, no
  creature spawn in console — exactly as ruled). Device eyes now owed on this
  build (hub verify page): in-cruise humuhumu (uBob 0.012) + FISH-MOVE-05
  turn/dash/rest. Witnessed zip sha256 `a2b81f98…` (hub DEPLOYED_SHA updated).
- **Device (previous): v0.25.31 — DEPLOYED + WITNESSED 2026-11-22 (first package under
  the standing order).** `check_all --deploy` 14/14 green (double-package
  byte-identical), zip sha `6da53421…` identity MATCH on device, runtime
  `<screensaver> id=dev v0.25.31: Aquarium` RUNNING, VERIFY OK; console
  witness: fps 59.8, stats uptime advancing, zero error lines
  (note: port 8087 carries ONE console session — stale `watch_console.py`
  processes squat it; killed a day-old one 11-22). Package =
  REEF-06c corrected wall + FA07-R3 queen yaw cap (`yawCapCandidate()
  enabled:true`; 511 flips / zero fused-cell presentations / flag-off control
  byte-reproduces PRE) + FLEET-PROMO-MAOMAO 24th species. Housekeeping prunes
  executed per authorization (tips in DECISION-LOG).
- **REEF-06b closed the instrument scandal**: bake passes had been stored
  UPSIDE-DOWN for every bake ever made (+ candidate layers composited at wrong
  offsets). Honest re-adjudication: C2/C3/G2 convictions VOID — the committed
  candidate-C table was ONE defect from green: the C1 rock_09 clone wall.
  Red-route-1 exonerated on honest bytes. Shipped `images/scenery` never
  contaminated (sha-proven). Corrected passes promoted over `composed_c/`.
- **STANDING DEPLOY ORDER (human, 11-22 evening, APPROVALS row 21): deploy to
  the Roku after major features — the bottom/rocks/coral work is the named
  priority payload, then refine the sticker look further.** This supersedes the
  per-feature deploy-word default (rows 15/16/20 amended); the ROKU-01 gate
  (`check_all --deploy` green) + on-device witness remain law. Runbook:
  reef-and-water.md §REEF-06d; first package = REEF-06 art + yaw cap + maomao
  (build_version 31). Post-deploy: §REEF-06e sticker refinement (caustics /
  wet-specular / grounding on the new vocabulary).
- **REEF-06c/06d landed the same night:** lane returned the corrected wall
  (0 clone pairs worst IoU 0.829, C2 up, G2 in law, determinism x2
  bit-identical; mid_stag anomaly was a normalizeCoral double-apply —
  instrument, not table); orchestrator art verdict PASSED on
  `REEF-06c-{HERO,DAY}`; §REEF-06d steps 1-5 executed (sha-minimal copy,
  anchors 14/14 on the wider wall, determinism + G2 re-pins recorded LOUDLY —
  the arch undercuts opened darker deep-sand pixels; same old sand pixels under
  the new art still read 155.43, nothing darkened).
- **Running now (3 lanes):** TANG-01-S1 headless GLB slice (spec-table, mask
  warps, `_t01c1` candidates + GLB-stage gates; no films, no shared writes);
  REEF-06e sticker-refinement vs the deployed bytes (grounding audit,
  caustics_audit.js on the new vocabulary, hero-coral sway, night-tint parity —
  staged candidates only); HUMUHUMU-REFILM (row 16 word: bob 0.026 -> 0.012,
  re-film + full gate chain + legend, fish slot, :8092).
  Also running: LIFE-RUNTIME-PARK implementation (plan gate PASSED 11-22 —
  runtime row behind `creaturesEnabled()`=false: generated burrow anchors,
  shared art set, retract-at-night, sim-only witness; moray promo bytes split
  to a gated follow-up). **Correction 11-23: this claim was false at writing —
  the crash audit proved the lane landed ZERO bytes; re-dispatched as BOARD
  row K same day.** DEPLOY-GUARD LANDED (`095784d`): deployer now
  preflights its gate interpreter (exit 3 + named fix before any device
  contact); its disclosed exec'd-test incident ruled zero-impact (byte-
  identical sanctioned bytes, re-MATCHED). QUEUED: TANG-01 re-films +
  manifest/main.js promotion writes when S1 lands;
  `promote.py` tank-N/A law for sheet-only species (fleet-lane flagged follow-up).
  SPOTFIN direct-2D: CLOSED 11-22 — verdict was already shipped (row 12).
- **Hub is instrumented:** `python3 tools/review_page.py --check` fails any
  verdict card with zero image evidence (the morning's silent-failure class).
- Suite: `check_all --deploy` → **14/14 green** on the v31 tree (reef bytes
  promoted, maomao fleet roll ALL GREEN, instrument re-pins in force).

## Status snapshot — 2026-11-21 (historical)

- **The human list is [`APPROVALS.md`](APPROVALS.md) (19 rows) + the review hub
  (`http://<CANONICAL_HOST>:8094/`).** Everything below this snapshot is history.
- **Device:** Melly's Roku runs **v0.25.30** — deployed 2026-11-21 ~15:16 from
  this Linux box (human word, APPROVALS row 1) and witness-in-progress: boot
  identity `<screensaver … version="0.25.30">`, md5-matched install, 59.6 fps
  day, `artDrops=2` graceful retirements, **zero failed wakes** (the v0.25.29
  daytime OOM wall is gone on the new instance; final witness at full fleet
  20+ sets rides the next session — see DECISION-LOG 11-21 deploy entry).
  The repo carries three promoted art rounds since — anthias zoned tone
  (`9390e08`), moorish v3 face skin (`3e7f517`), garden-eel creature sheet
  (`655faf4`, dormant: `creaturesEnabled()` false) — sim-pinned zip sha-verified;
  nothing ships without the deploy word (row 1). *(superseded 11-22: standing
  order row 21 — v0.25.31 has since shipped and is the witnessed baseline)*.
- **Closed 2026-11-21 (pushed `origin main`):** LIFE-02 giant moray sheet
  CANDIDATE (`97a800b` → verdict row 14); pink maomao candidate ledger rows
  (`1a4c8e5` → row 15); FISH-MOVE-03 steps 1+1b articulation audits — the
  orientation/flip class and the caudal-trail law both measured CLEAN across all
  43 studio GLBs (`cd3a916`, `2c17f27`, `cf7df5c`); FISH-MOVE-03 steps 3/5/6
  priced on shipped bytes — story now MEASURED END TO END (row 16 humuhumu bob,
  row 17 fin/effort lane call); ROKU-01 deploy gate wired (`check_all.py
  --deploy` mandatory before `deploy_roku.py` uploads, release-default asserts
  in preflight, sha256 identity line); FISH-MOVE-05 (the human's "towed
   tail-first facing left" report) transplanted from the orphaned slot-C lineage
   and measured CLOSED on every rig channel on current bytes — sheet 23/23,
   model-space 20/20, screen filmstrips re-shot, device cruise matrix 6,900
   frames / 5 windows / zero reversals (`5f1917c`, `dc47332`); APPROVALS row 18
   branch-prune census (`a97983b`, updated post-transplant).
- **Planning hygiene 2026-11-22:** stories index re-synced — REEF-05/06/06a,
  FISH-MOVE-05, FISH-ART-07, ROKU-05 restored to `docs/stories/README.md`;
  an `Approval` crosswalk column added; SKIN-01 / TURN-03 dangling links
  repaired with closed stubs; BAKE-04 given the standing-fleet-legend clause;
  ROADMAP's 11-15 priority table marked historical.
- **Next agent-executable slices (updated 2026-11-22):** **FISH-ART-07** —
  diagnosis CLOSED 2026-11-22 (class 1, fused-gold-iris disc); FA07-R1 repaint
  CANDIDATE in flight (no re-film/promotion until orchestrator review).
  **REEF-06a** — CC0 boulder intake for the reef's right wall is unblocked by
  the human's 2026-11-21 answer to APPROVALS row 19 (fetch + vet closed-exterior
  boulders). Other open lanes wait on an APPROVALS row, source-blocked browser
  passes (crab/NOAA), or device witness (ROKU-02/03). FISH-MOVE-05's
  turn/dash/rest states remain UNWITNESSED — the v0.25.30 witness measured the
  OOM/budget fix, not wave states; see that story's "Device witness outcome".
  The puffer separate-fin arc (FISH-ART-04 artifact clause) is measured + priced
  into row 17 (2-island weld: full centerline re-sculpt, not a trim). The
  next deploy runs through the new ROKU-01 gate.
- Suite: `.venv/bin/python tools/check_all.py` → 11/11 quick; `--full` 17/17 and
  `--deploy` 14/14 (first green runs on this tree, 2026-11-21; fresh `--full`
  17/17 re-run after the baseline re-pin + reef rounds, same day) — the two
  human-adjudicated reds print as signature-pinned EXCUSED lines (GATES.md
  "Expected reds"), both signatures re-confirmed firing on a solo
  `fish_gate.py --photo` roll 2026-11-21 (clown keep-13%, anthias 17.5→3.1).

## ⏳ Awaiting human decisions (as of 2026-11-19 late)

1. **Review the decision log** — `docs/DECISION-LOG.md` is the running record
   of autonomous calls since the 2026-11-19 standing order ("keep working
   through the roadmap, log decisions for review"). Newest wins: the turn2
   fleet arc (TURN-03) is DONE — graded 5-pose turns for all 19 species,
   gate 140/0, runtime witness; compile-crash catch + lessons logged.
2. **Roku device deploy** — still never automatic. **DEPLOYED 2026-11-19**:
   v0.25.29 witnessed on-device (explicit human word, morning 11-19).
   Sim-pinned zip remains `1ea6afa8…` (clown wrasse roster), production twin
   `fa716fbd…`, sha-verified on :8093/:8665.

Closed 2026-11-19: held-7 decision — human shipped all graded films with an
explicit pigment-gate waiver (`8bb0c8e`); greens toned to their own photos
(`083f87a`); TURN-03 turn seam fixed fleet-wide (arc closed, see log).

## ⏳ Old list (2026-11-18)

1. **7 held fish** (garibaldi, green chromis, sergeant, mandarin, blue tang,
   queen angelfish, saddle wrasse): new films read ~2x too bright and fail the
   photo pigment gate at cell size — held on old art. Options: re-author the
   v2 skins with deeper shading, or keep current art. Evidence page (served,
   git-ignored temp): http://<CANONICAL_HOST>:8091/tools/webgl/shots/held-1118/
   (files: `/tmp/opencode/FLEET-legend-2D-final.png`, `AB-v2-suspects.png`).
2. **Turn sheets** (`turn_*`) are still un-graded — film them through the same
   boosted chain so they match the graded cruise fish, or preview
   cruise-only in the sim first.
3. **Roku device deploy** — never automatic; explicit word required. The word
   came 11-19 and **v0.25.29 is deployed + witnessed** (see device section).

Everything else from the re-bake arc is closed: 12 species promoted with the
grade + CAND5 achilles eye, sim zips sha-verified on :8093/:8665, quick
battery 10/10. Nothing pushed to origin yet (local commits `7c43ebf`,
`65bf12d`, `54905bc`).

## Update 2026-11-18 evening (supersedes stale bits below; full log: `docs/AUTONOMOUS-2026-11-18.md`)

- **Studio grade shipped to `main` (WebGL side only):** FISH_SAT 1.65 vivid
  grade, certified (sat 0.754, 96% cool, zone census + witness matrix green).
  Bake/device art hard-guarded at 1.0 — channel pixels unchanged.
- **Bake-path shader regression FOUND + FIXED (54ce862):** the grade injection
  emitted the int literal `1` in the bake branch — invalid GLSL overload — so
  the fish silently vanished from every bake/film page since the grade commit.
  Fixed with a quoted float; fleet smoke 20/20 species rendering fish-present
  on the film channel, zero shader errors.
- **Achilles face (WebGL/GLB side):** CAND5 UV re-fit is evidence-complete on
  studio AND bake paths (amber eye-ring 0 → 74/87 px); promotion (GLB swap →
  sheet re-film → fleet legend) awaits the human's sign-off. Nothing deployed.
  — CLOSED: human ordered the bake-down; CAND5 GLBs promoted, eye-ring ships in
  the new sheet bytes (see decision list above; device still untouched).
- **Sim (brs) zips are now pinned to committed bytes:** the 15:54 build had
  packaged UNCOMMITTED 2D-render achilles sheets; rebuilt from a HEAD
  worktree (human request). `zip_verify_art` exit-1 is currently the *correct*
  state — it flags exactly those two uncommitted sheets. The uncommitted 2D
  art (species.py eye edit + re-film) is a measured gate regression (holes
  dust x24, head-ink 127→59%, band 231→37%) — human's call to refine/revert;
  files left untouched.
- Expected-red stages right now: `facing` (retired, deliberate). ~~`zip-art`~~
  — CLOSED later that night: sheets re-baked, zip repackaged from HEAD
  (sha-verified); battery 10/10 with
  `.venv/bin/python tools/check_all.py` (system python lacks PIL — gates run
  in the venv).

---

Last updated 2026-11-17. Read
[`docs/AGENT-RUNBOOK.md`](AGENT-RUNBOOK.md) first: it explains how the
implementation sub-agent is run, which gates must pass, and how the Roku is
deployed and witnessed. This file only says **where things stand**.

## Repository

| | |
|---|---|
| remote | `github.com/jbhicks/mellys-aquarium` |
| branch | `main` |
| HEAD | current worktree |
| pushed | yes — `main` fast-forward-pushed to origin at each feature close (tip in `git log`) |
| baseline source build | **v0.25.30** (`manifest` `build_version=30`) |

## The device (Melly's Roku, 3830R, <ROKU_DEV_IP>, OS 16.0.4)

| | |
|---|---|
| installed + running | **v0.25.30** (deployed 2026-11-21 from this Linux box: gate 14/14 green pre-upload, install md5+size MATCH `8e3287c7…`, identity `<screensaver id="dev" type="ssvr" version="0.25.30">`. **Witness COMPLETE** at t≈10k s unsupervised: 59.9 fps sunset, `artDrops=70` named retirements (`over budget 46530KiB, retiring stripebelly_puffer`), **zero `FAILED`/`no bitmap memory` lines** (old build: 60+/day), both formerly-blocked species built their art this run (`built parrotfish`, `built queen`), parrotfish live on prowl (`[pyaw] id 4120`); art held ~54 MiB total vs old wall ~63) |
| done 2026-11-21 | **v0.25.30 = daytime OOM-wall fix deployed.** 40 MiB fish-art byte budget with one graceful oldest-species retirement per activation (floor 4) replaces the species-count cap that could never trip before the bitmap-heap wall; parrotfish + queen_angelfish wake failures end. FISH-MOVE-05 final turn/dash/rest witness also rides this build |
| done 2026-11-20 | **DEPLOYED + WITNESSED on Melly's Roku: slice-3 (fish_art_table.brs + main.brs loader + fishArtRow crash fix) + LAW T saddle v1-turn re-grade** — install md5-match, boot line on :8087, stats advancing (fps 55.9, fish=15, zero engine errors); VERIFY OK [PRODUCTION] (`tools/sim/deploy_witness_v0.25.29delta.log`). Same version string 0.25.29 (4-file set kept, no manifest bump — deliberate) |
| defect found 2026-11-21 | **Daytime fish-art OOM wall measured on-device** (console watcher): from fish art ≈ 51 MiB, wake builds fail `no bitmap memory` / `FAILED to load` every ~2 min; parrotfish + queen_angelfish never wake while day peak holds; `artDrops=0` (count cap 23 unreachable), OS memory warning never fires (availKiB stays ~467 MiB — the wall is the channel bitmap heap at artTotal ≈ 63-66 MiB). Fix = byte budget, shipped as **v0.25.30 candidate, NOT deployed** (row 1) |

**Never `/keydown/PowerOff`** the stick to force a screensaver relaunch: it has
no network wake and strands the device. Let it start on idle, or have the
operator pick it in Settings → Theme → Screensavers.

## State of the product

- **2D sim/screensaver:** central reef arch/gateway with pink/cyan coral
  pinnacles, bridge, and swim-through valleys is now in the scenery bake.
  Fish colours pop at the 1.20× saturation boost; all species look correct,
  swim left/right naturally, and show no cut-off/split/artifact issues.
- **`tools/check_all.py` (quick mode): ALL PASS.**
- **`tools/check_all.py --full`: ALL PASS** (15 pass, 0 fail, 1 n/a for
  brs-sim). The tank stage had failed on `anthias` (too dim under the live
  water rig) and on `raccoon` (the live species was pointed at the
  `raccoon_butterfly_v2` GLB while the shipped sheet came from the original
  `raccoon_butterfly` loft). Fixes applied: capture-time emissive boost in
  `tools/webgl/pilot/capture_fish.js`, live `raccoon` GLB reverted to
  `raccoon_butterfly`, and the temporary 0.54 tone threshold restored to 0.55.
- **v0.25.29 is deployed and witnessed on Melly's Roku (2026-11-19).**
  `verify_deploy.py` reports package identity MATCH (md5 `8247f9b9…`), runtime
  screensaver active, boot line `v0.25.29 start ... model=3830X`, and
  **58.2 fps dawn→day** with fish=27. This build carries the bitmap-alloc
  guards (the 3830R debugger-freeze fix), the spotfin hold, the graded
  clown-wrasse fleet art, and the FISH-MOVE-02 partial-yaw poses. (v0.25.27
  was the previous deployed witness, 11-17, 59.8 fps.) Deploy/verify fall
  back to `ROKU_DEV_PASSWORD` + system `curl` when Windows Credential
  Manager / `curl.exe` are unavailable.
- **`feat/fish-integrity-milestone` is merged to `main` and pushed.**
- **Spotfin butterfly held out of the active roster** (`weight: 0` in
  `source/fish_catalog.brs`) until the direct-2D cutout is promoted
  (FISH-ART-05). Current source build is **v0.25.29** — now also the
  deployed build (no pending deployment).
- Shipped milestones include v0.25.26 (cleaner larger cell), v0.25.27
  (central reef arch, tank fidelity green), v0.25.28 (spotfin hold), and
  v0.25.29 (bitmap-alloc guards, witnessed live 11-19).
- **REEF-06 candidate C is iterated in `tools/fish-render/scenery/composed_c/`.**
  `tools/webgl/reef_bake.js` renders a continuous back ridge / mid-wall /
  side-frame composition to color/depth/object-ID passes; the mid wall uses
  tall, spaced pillar clusters to span the production vertical band while
  keeping open sand channels. Object-group encoding lives in the object-ID
  high bits.
  - `tools/fish-render/scenery/composed_reef.py` now exports only the
    `mid_reef` from the 3D pass and retains the shipped `bg_reef`,
    `fg_left`, and `fg_right` as fallbacks. The 3D-rendered back ridge and
    frames do not yet match production coverage/brightness on the right side,
    so the fallback keeps the gate set green while the 3D art is tuned.
  - `reef_density_probe.py` default (builder) mode: candidate C **PASS**.
    The CANDIDATE-MODE laws (C1 silhouettes / C2 occlusion / C3 contact
    footprints — transplanted from `feat/fish-integrity-milestone`
    2026-11-21) tell a harsher, truer story: candidate C **fails all three**
    (bg clone clusters; fg covers only 0.046 of mid body < DEEP_MIN 0.06;
    orphan shadow mass 24%). Shipped bytes pass C2/C3, trip only C1's known
    visible-silhouette family repeats. Selftest green on both fixture classes.
  - `reef_anchors.py --write/--check`: **12/12 anchors hit** after adding a
    top-graze fallback for side-face spots with no open approach.
  - `floor_gate.py --cand tools/fish-render/scenery/composed_c` (evaluated
    against shipped `images/scenery` bytes for positions and fallback layers):
    **all laws PASS**, `G2_open_sand_p50 = 150.53`.
  - Promoting the candidate `mid_reef` into `images/scenery` still **FAILS G2**
    (`open_sand_p50` ~112) because the 3D mid wall is narrower than the
    shipped mid layer and leaves dark open sand on the right. The next chunk
    is to widen/brighten the right-hand mid coverage so the candidate is
    self-consistent without the production mid fallback.
  - DONE 2026-11-21: the extended composition probe (`--candidate` mode)
    landed and was run — candidate C fails C1/C2/C3 (see above). Three bake routes
    then measured red (2× rock_09 placement, 1× low coral domes; C2 fixable, C3/G2/C1
    not with in-repo assets) — the defect is ASSET VOCABULARY. Lane is now
    BLOCKED-ON-SOURCE as APPROVALS row 19 (fund boulder scans / re-capture / accept
    + waiver). Bake table + candidate bytes unchanged; evidence: hub "reef06-iterations".
- Known open items:
  1. **REEF-06** — compose one reef from a single 3D scene (top visual
     priority; two measured candidates need a continuous composition next).
  2. ~~Deploy v0.25.29 and witness~~ — DONE 2026-11-19 (see device section).
  3. Scanned foreground lobe coral + limu de-duplication.
  4. Direct-2D cutout for spotfin (FISH-ART-05).

## Git-ignored artifacts (≈1.2 GB — they do NOT travel with git)

**These now also live on the shared drive** at
`\\<CANONICAL_HOST>\media\roku-aquarium` (mapped `Z:\roku-aquarium`), with a
verifier and one-command restore:

```powershell
python tools/verify_artifact_bundle.py --bundle Z:\roku-aquarium --repo .
python tools/verify_artifact_bundle.py --bundle Z:\roku-aquarium --repo . --restore
```

Bundle layout and the incident that forced it: `docs/ARTIFACT-BUNDLE.md`.

| path | size here | why it matters |
|---|---|---|
| `tools/fish-3d/build/gltf` | 655 MB | full-quality fish GLBs (film + LOD sources) |
| `tools/fish-3d/models` | 128 MB | upstream CC-BY sculpts |
| `tools/webgl/assets/reef` | 393 MB | reef/coral scans used by the hero replacements |
| `tools/fish-photo/plants/cut` | 6 MB | plant cut-outs — **regenerated 2026-11-15 and now in the bundle** |
| `tools/webgl/shots` | 3.2 GB | render captures — evidence only, disposable; only the needed masters are bundled |
| *(bundle only)* `studio-lod-undecimated` | 74 MB | the undecimated tang LODs that fixed the studio pinholes |

On the new machine either **restore from the bundle** (preferred) or
regenerate with the documented scripts; the INCIDENTS #6 law requires the copy
when a tree is cloned. Without them the device-side work is unaffected (the
channel ships only `images/`), but **art re-bakes cannot run**.

Temp evidence directories (stills, GIFs, AB pairs) live under
`C:\Users\joshu\AppData\Local\Temp\opencode\…` and are **not** in git; the
durable record is the per-milestone evidence JSON under `tools/sim/` and
`tools/fish-render/scenery/`.

## Blockers and landmines found during the transfer

1. **The photo-plant cutouts are missing from the repo *and* from this
   machine.** `tools/fish-photo/plants/cut/*.png` is git-ignored and was never
   present here, so any full scene build crashes. Regenerate them first:

   ```bash
   sh tools/fish-photo/cut_plants.sh   # cutout.py --transl 1 --pad 4 --no-fill
   ```

   Then prove them: the `REEF_LOBE=0` build must reproduce
   `mid_reef` sha `16da1685b14175cd1d6195be2ac1e7298d291bfeac655cc15bb040b642daec60`.
   If the regenerated cutouts are not byte-stable against the shipped layers,
   **stop and report** — a non-reproducible build must not be trusted.
2. **Render masters live in the git-ignored shots tree.** The canonical lobe
   render was `tools/webgl/shots/coralco-can-y030.png` (1.7 MB, git-ignored).
   A tracked copy now exists on the WIP branch as
   `tools/fish-render/scenery/sources/coral_lobe_hero_master.png`; prefer
   tracked masters from now on.
3. **The shot server needs base64 text bodies.** A raw-blob POST lands as a
   0-byte file, and zombie duplicate listeners on port 8082 silently swallow
   POSTs.

## In-flight work (parked on a WIP branch, not promoted)

`wip/lobe-hero-v27` (pushed) holds the scanned foreground lobe coral: the
`REEF_LOBE` lever, the `build_scene.py` wiring, the candidate sprite + sidecar,
and the tracked master render. **No gate has been run and the art swap is NOT
promoted** — the determinism proof crashed on the missing cutouts above. Resume
by regenerating the cutouts, proving `REEF_LOBE=0` reproduces the shipped
`mid_reef`, then running the candidate through the floor/caustic gates and a
simulator A/B before any promotion.

`tools/deploy_roku.py` is now complete and on the feature branch: it verifies
package identity **without** needing the screensaver running, prints the exact
one-line action that starts it, and with `--witness[=MIN]` waits a bounded time
for the screensaver element and then runs the runtime witness. It never
power-cycles the stick, and "timed out waiting for the screensaver to start"
exits 2 — installed but not witnessed, not a failure.

## First commands on the new machine

```powershell
git clone <remote> && git checkout main
python -c "import numpy, scipy, PIL; print('py ok')"; node --version
sh tools/fish-photo/cut_plants.sh                 # regenerate the plant cutouts (blocker 1)
python tools/preflight.py --require screensaver_private=0
python tools/webgl/pilot/fish_gate.py --photo
python tools/fish-render/scenery/caustics_gate.py
python tools/fish-render/scenery/floor_gate.py
python tools/package.py
python tools/deploy_roku.py --witness=8
```

A green tree on arrival is the baseline; anything red predates the new
session.

## 2026-12-07 — SOAK INCIDENT + INSTRUMENT FIX (ROKU-03)

- **What the log actually shows:** the build-47 soak console went silent 2026-12-05 23:30 (last STATS: `t=260964s fps=43.5 phase=night fish=34`, no crash output), then the recorder printed `GAP ... (socket still open)` 1,643 times over ~34 h. The device restarted the screensaver 2026-12-07 ~08:08 (new-session `t` counter seen at 09:49) — the recorder **missed it entirely**: its timeout path never dropped the dead console socket. So "in flight since Dec 4" was false in both directions: dead channel for 33 h, blind recorder for the revival.
- **Instrument fix (committed today, `tools/sim/roku03_soak_recorder.py`):** (1) FORCE RECONNECT after 900 s of zero bytes; (2) a lower `t` after ≥30 min silence is now tagged `RESTART` and re-seeds the LIVE clock instead of mislabelling the revived soak `REPLAY` forever. Verified live: new recorder streams `STATS[LIVE]` (t=6310→6371, fps 30.3–30.9, fish 9→26 churn), watchdog rearmed (12 h, 12-min stall).
- **Dec-5 23:30 cause of death: UNKNOWN — no console evidence exists** (silent exit, no BSP dump; the 23:28 fish=24→34 night-phase spike is context, NOT an attribution). If it recurs, the same silence will be visible — and now the recorder will at least watch the revival. Log kept as `tmp/logs/roku03-soak-v0.25.47-20261204a.DECEASED-20261207.log`; live soak is `...-20261207a.log`.
- **2026-12-07 evening, second incident — the instrument's fix became the corpse:** at 20:58 the 20261207a log froze mid-`FORCE RECONNECT` and the recorder process died with it (mechanism unnamed — the new reconnect path died on its first real use, with the device vanishing the same minute: by 21:41 ping 100 % loss, ECP silent, TV believed powered off after the Hulu-in-use window). Watchdog alarmed correctly from 21:10 (by design). Handoff + corpse-log digest drivers retired; `tmp/v71/soak/soak_rearm_watcher.py` (pid 1462136) now polls ECP and, on device return, re-arms recorder + 12 h watchdog + digest-8 (`digest7_driver.py <newlog> 8` gained argv overrides so the pre-restart record is never overwritten); 36 h expiry prints EXPIRED rather than dying silent. 20261207a is now a corpse log — the soak verdict stays OPEN with the day's earlier CLEAN evidence (5 BOOT sessions, all backgrounded behind Hulu, zero panic/OOM lines).
