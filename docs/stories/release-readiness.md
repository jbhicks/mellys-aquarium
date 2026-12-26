# Release readiness & Roku Channel Store stories (M6)

Goal: take Aquarium from a hardware-proven sideloaded developer build
(`v0.25.44` / `v0.25.45`) to a **clean, tidy open-source repository** and a
**certification-compliant Roku Streaming Store screensaver (`v1.0.0`)** without
sacrificing visual fidelity, offline reliability, or clean-room provenance.

---

## Why Roku Release Requires Explicit Engineering (Measured Baseline)

1. **Roku Certification 3.7 (`<= 4.0 MB` `.pkg` hard limit):**
   - Sideloaded developer `.zip` archives have no 4 MB ceiling (`v0.25.44` is
     `19.59 MB`; the pushed `F12` 12-frame build `v0.25.45` is `13,339,850` B
     = `13.34 MB`).
   - Public **Roku Streaming Store** packages (`.pkg`) must be **`<= 4.0 MB`**.
   - Measured asset breakdown on `main` (`2026-12-01`):
     - `images/scenery/`: **`3.16 MiB`** (`bg_reef` 858 KiB, `mid_reef` 630 KiB,
       `limu_a_sheet` 427 KiB, `sand_floor` 408 KiB, `limu_b_sheet` 204 KiB,
       `fg_right` 200 KiB, `seagrass_sheet` 191 KiB, `fg_left` 160 KiB,
       `anemone_sheet` 97 KiB, caustics/shafts/shadows ~48 KiB).
     - `images/fish/`: **`9,563,934` B = `9.12 MiB`** at `fishFrames() = 12`
       (was `15.09 MiB` at 24 frames); ~50.0% of it is pre-flipped `_l.png`
       files (`du -sb` measured 2026-12-01).
     - `images/visitors/` + `images/creatures/`: **`0.32 MiB`** (both currently
       parked off-screen in release defaults).
   - Therefore, Store release **requires** pairing a lean `<= 3.8 MB` embedded
     starter package (`REL-02`) with the `LIB-01`/`LIB-02` `cachefs:/`
     background art downloader—while preserving the single-file full sideload
     `.zip` for GitHub / developer-mode users.
2. **Roku Static Analysis Requirement 4.5 (Standalone Screensaver Manifest):**
   - Roku OS 16 already requires standalone screensavers to omit `Main()` and
     `RunUserInterface()` (enforced by `tools/preflight.py`).
   - In addition, Roku's **Static Analysis** scanner flags standalone
     screensaver `.pkg` submissions under **Requirement 4.5** if channel-only
     manifest keys (`title=`, `supports_input_launch=1`) make the package look
     like a streaming channel attempting to override the system screensaver.
3. **User Configuration & CC BY 2.0 Attribution (`RunScreenSaverSettings`):**
   - `manifest` currently hardcodes Phoenix coordinates (`aquarium_lat=33.45`,
     `aquarium_lon=-112.07`), and several direct-2D photo cutouts use **CC BY
     2.0** Wikimedia Commons photographs requiring visible creator attribution.
   - Roku provides `RunScreenSaverSettings()` specifically to expose a native
     **"Change screensaver settings"** entry in *Settings → Theme →
     Screensavers*, giving users solar/daylight controls, clock toggles, and an
     on-TV **Credits & Licenses** screen.

---

## REL-01 — Repository hygiene, script consolidation, and config sanitization

**Priority/status:** M6 / Done (2026-12-01, `B-antigravity`): archived 8 one-off `fa09*` scripts (`tools/fish-photo/archive/`) and deprecated `bake_sheets.py` (`tools/webgl/pilot/archive/`); centralized Roku/LAN env config in `tools/roku_config.py` across deploy/verify/soak/console tools; added `tools/repo_hygiene.py --selftest` wired into `check_all.py` (`repo-hygiene`); added historical banner to `docs/HANDOFF.md`; `APPROVALS` row 18 remote branch prune closed MOOT (origin carries only `main`).

### Goal

A newcomer or reviewer cloning the repository finds a clean root, clearly
separated production vs. studio vs. archive directories, zero dead branches or
orphaned scratch scripts, and zero hardcoded personal LAN IPs in build/deploy
defaults.

### Current evidence

**Status: Done (2026-12-01)** — Index `REL-01` closed; suite stage `repo-hygiene`
(`tools/repo_hygiene.py --selftest`) keeps the hygiene laws green on tip.

- Root stays compact (tracked root files + `tools/artifacts.json` BAKE-03 ignore
  classes). One-off FA09 / bake diagnostics live under archive paths or are no
  longer imported by active gates.
- `tools/roku_config.py` (and related helpers) resolve host/hub via env
  (`ROKU_HOST`, `AQUARIUM_HUB_URL`, …) with documented fallbacks — hardcoded
  home-LAN defaults are not the standing deploy path.
- BOARD **Slot C** is **RESOLVED AS DORMANT** (2026-12-02, VERIFY-49 word) —
  the older “unresolved Slot C” note below is history.
- Remote branch prune (APPROVALS row 18) remains **CLEARED 2026-12-01:**
  `origin` carries `main` (measured then); no reopen required for REL-01.
- **2026-12-09: public-repo readiness wave landed** — `SECURITY.md`,
  `.github/dependabot.yml`, `docs/PUBLIC-DEV.md`, and a placeholder scrub of hardcoded
  host/home literals across AGENTS/handoff/docs (tip `815c985`). Repo-side clauses
  advanced; portal-side items (visibility flip, GH scanning enablement) remain human words.

### Implementation shape

1. **Archive or prune one-off diagnostic scripts:** Move superseded/single-round
   probe scripts under `tools/fish-photo/archive/` and `tools/webgl/pilot/archive/`
   (verifying via `git grep` and `tools/check_all.py --full` that zero active
   gates or workflows import them).
2. **Parameterize LAN host/device addresses:** Centralize `ROKU_IP` /
   `SIM_HOST` / `REVIEW_HUB_URL` resolution through environment variables /
   `~/.config/roku_env.sh` so public scripts contain no hardcoded home-LAN
   assumptions (keeping Melly's `3830R` model-number safety guard optional via
   env config).
3. **Branch & git-tree cleanup:** ~~Upon human word on `APPROVALS` row 18, delete
   superseded remote branches~~ (closed 2026-12-01: they were already gone);
   verify `git status --ignored` matches
   `tools/artifacts.json` cache classes with no uncategorized build residue.
4. **Documentation sync:** Keep `README.md`, `docs/ROADMAP.md`, and
   `docs/stories/README.md` synchronized as the single entry path for humans and
   agents; mark historical phase docs (`HANDOFF.md` pre-WebGL sections) clearly
   with a banner pointing to `README.md` and `CURRENT-STATE.md`.

### Dependencies

- ~~Human confirmation on `APPROVALS` row 18 before deleting remote branches.~~
  **Cleared 2026-12-01:** `origin` has only `main`; nothing remained to delete.

### Regression coverage

- Add a `repo-hygiene` check in `tools/preflight.py` or `tools/check_all.py`
  asserting: no untracked/stray files inside `source/`, `components/`, or
  `images/`; no deprecated scripts re-imported by active gates; no credentials
  or tokens in tracked files.

### Acceptance

Clean `git status`, `tools/check_all.py --full` green, `README.md` commands work
out-of-the-box on a fresh clone, and all active vs. archived tools are clearly
separated.

---

## REL-02 — Roku Store `<= 4.0 MB` starter package & CDN library integration

**Priority/status:** M4/M6 / CDN hosting clause closed 2026-12-09 (E3, orphan `origin/cdn` `1504807`, `47` files / `3,008,330 B` + jsdelivr, anon `HTTP/2 200` verified); **`V-81 = B` executed 2026-12-24** (5 starter `bank_*_r.png` bundled); hardware `GetToFile`/`S3b-dev` witness remains (sole remaining LIB clause). On `v0.25.50` (`4141eab`), `package.py --store` builds deterministic `dist/aquarium-store.zip` at **`3,606,296 B`** (`3.61 MB <= 3.90 MB` ceiling, `60` entries, `md5 746ea10f62987bdeb3250ce8e0644d30` — **`293,704 B` / `286.8 KiB` headroom** vs `STORE_HEADROOM_MIN_BYTES = 204,800 B` / `200.0 KiB` standing floor, **`+21,961 B`** vs V-47 recorded baseline `3,584,335 B`, **`+88,904 B` / `+86.8 KiB`** remaining before the floor — 7 lossless starter species `_r.png` + `turn2_*_r.png` + 5 starter `bank_*_r.png`, load-time `_l` mirroring, lossless clean-alpha reef/sand layers, pal8 foliage sheets, official REL-05 branding, SceneGraph `components/SettingsScene.{xml,brs}`, `source/lib_sha256.brs`, parked visitors/creatures omitted). Per-category compressed breakdown (`tools/package.py --store-budget`): `scenery` `1,874,941 B` (`52.0%`, `20` files), `starter-fish` `1,423,761 B` (`39.5%`, `19` files), `branding/meta` `202,270 B` (`5.6%`, `5` files), `code/components` `97,422 B` (`2.7%`, `16` files), `zip-overhead` `7,902 B` (`0.2%`). V-47 standing gate prints the headroom summary on every `--store` build and `--store --selftest`, fails loudly on either `> 3,900,000 B` overflow or `< 204,800 B` headroom breach (both negative-controlled in `package.py --store --selftest` and `rc_preflight.py --selftest`), and prices any proposed lossless file or species before addition via `--store-budget --price <path>...` / `--price-species <stem>`. `package.py --store --selftest --boot` PASS (`booted=True crashed=False failed_loads=0`); `store-pkg-selftest` wired into `check_all.py` QUICK. `tools/lib_cdn_bundle.py` builds & verifies the deterministic `store-delta` CDN bundle (`17` species, `47` files [`17` swim + `17` turn2 + `13` bank], `3,008,330 B` / `2.87 MiB`, `library.json` `sha12 = 166dc0c7b99a`; `--selftest` PASS with 6 negative controls `neg-A..neg-F`), and `tools/sim/lib_e2e_test.py` proves `source/lib_*.brs` atomic `cachefs:/` promotion, relaunch resume, eviction recovery, corrupt/schema rejection, and offline fallback under `brs-node` (`LIB-E2E PASS`, 15 assertions). Remaining (human-gated): Roku hardware `GetToFile`/`S3b-dev` witness (`APPROVALS` #34/#118).

### Goal

Produce a certification-compliant **`dist/aquarium-store.zip` (`<= 3.8 MB`,
comfortably under Roku's `4.0 MB` Certification 3.7 ceiling)** that boots
100% offline with a rich, living Hawaiian reef, while seamlessly downloading the
remaining species into `cachefs:/aquarium/lib/` over HTTPS—and keeping the
full-fleet `dist/aquarium.zip` (`~13.3 MB` post-F12) for one-step sideloading.

### Current evidence

- Post-`F12` 12-frame diet (`V-38` signed), embedded 24-species zip size drops
  from `19.59 MB` to **`13.34 MB`** (`images/scenery/` = `3.16 MiB`,
  `images/fish/` = `9.12 MiB`).
- Two lossless levers already exist in the architecture:
  1. **Load-time `_l` mirroring (`mirrorMode() = "load"` in `source/main.brs`
     L130 — **returns `"sheets"` today**; the `"load"` branch at L245–246 is
     the one this lever needs, fallback L249–251; `mirrorSheet()` L152):**
     Omitting pre-flipped `*_l.png` files from
     the Store starter zip cuts per-species PNG archive bytes by **~50%** with
     **zero change to decoded RAM** (`rawL` is mirrored once in memory during
     staggered `artJobStep` loading and freed after bucket sheets build).
  2. **Starter species roster + lossless scenery PNG optimization:**
     - Lossless `oxipng -o 4 --strip safe` / `zopfli` pass on `images/scenery/`
       reduces `3.16 MiB` without touching a single RGBA pixel value (so all
       scenery gates `floor_gate`, `reef_density_probe`, `caustics_gate`, and
       `reef_anchors` stay 100% byte-identical in decoded RGBA!).
     - Bundling **6–7 iconic Hawaiian starter species** (`_r.png` + `turn2_*_r.png`
       at 12 frames: e.g. `yellow_tang`, `moorish_idol`, `humuhumu`,
       `queen_angelfish`, `flame_angel`, `green_chromis`, `cleaner_wrasse` ≈
       **`~1.1–1.3 MiB`**) brings total `dist/aquarium-store.zip` to **`~3.4–3.7 MB`**.
- Meanwhile, **`LIB-02`** (`source/lib_{flag,boot,fetch,dev_transport}.brs`) is
  already proven in `brs-sim` (`S3B-SPIKE PASS`, `size + adler32` verification).

### Implementation shape

1. **Land staged `F12` 12-frame diet (`v0.25.45`)** once `VERIFY-40` clears.
2. **Lossless PNG recompression audit (`images/scenery/`):** Run a strictly
   pixel-identical RGBA lossless compression pass (`np.array_equal` verified
   before/after on every PNG) to trim compressed zip overhead on the 5 scenery
   layers and plant sheets.
3. **Add `--store` profile to `tools/package.py`:**
   - Emits `dist/aquarium-store.zip` containing full scenery + the curated 6–7
     starter species (`_r.png` + `turn2_*_r.png` only, omitting parked
     `visitors/` and `creatures/` PNGs unless enabled, and switching
     `mirrorMode()` to `"load"` when `_l.png` is absent—already supported by
     `main.brs` L244–247 fallback!).
   - Enforces a **hard `<= 3,900,000` byte (`3.72 MiB`) size ceiling** AND the
     **V-47 standing headroom floor (`STORE_HEADROOM_MIN_BYTES = 204,800 B` /
     `200.0 KiB`)**, printing the one-line `store-headroom` summary (exact zip
     bytes, ceiling, headroom bytes/KiB, floor, and delta vs V-47 baseline
     `3,584,335 B`) on every `--store` build and `--store --selftest`.
   - Provides `--store-budget`, `--price <path>...`, and `--price-species <stem>`
     so any proposed lossless asset or catalog species is priced against
     remaining Store headroom in memory *before* it is added.
4. **Finish `LIB-02` `S3b-dev` + `S4` (`cachefs:/` live swap + HTTPS CDN):**
   - Witness `roUrlTransfer.GetToFile` binary fidelity on the `3830R`.
   - Host versioned `lib_manifest.json` + remaining 17 species packs over HTTPS
     (e.g. GitHub Releases / Cloudflare R2 static bucket).
   - Wire `artJobStep` / `turn2ArtFor` to prefer verified `cachefs:/aquarium/lib/`
     sheets when present, falling back transparently to `pkg:/` starter species
     when offline or if Roku OS evicts `cachefs:/` under storage pressure.

### Dependencies

- `VERIFY-40` (commits `F12` 12-frame sheets) and `LIB-02` `S3b-dev` hardware
  witness (`APPROVALS` row 34).

### Regression coverage

- `package.py --store --selftest`: verifies byte reproducibility, `<= 3.9 MB`
  archive ceiling, `>= 200.0 KiB` (`204,800 B`) V-47 standing headroom floor,
  both negative controls (ceiling overflow AND headroom-floor breach while still
  `<= 3.90 MB`), budget breakdown sum invariance + sample species pricing,
  `brs-node` offline boot with zero network access, and zero missing-asset
  errors when `cachefs:/` is empty or wiped mid-run.
- `package.py --store-budget`: prints standing headroom summary, per-category
  compressed breakdown (`starter-fish`, `scenery`, `code/components`,
  `branding/meta`, `zip-overhead`), and exact projected byte/headroom impact
  for `--price <path>...` or `--price-species <stem>`.

### Acceptance

`dist/aquarium-store.zip` is `<= 3.9 MB`, boots offline into a full reef with
6–7 active species at 60 fps, and populates all 24 species automatically over
HTTPS without exceeding the `37–40 MiB` bitmap heap budget.

---

## REL-03 — Roku Screensaver certification, Static Analysis & release telemetry gate

**Priority/status:** M6 / Static Analysis clause CLOSED 2026-12-09 on the live portal (E3, channel `902033`): `0` ERRORS / `1` warning (channel-type, immutable) after `414e37c`/`f33711c` fixes; `< 2.5 s` hardware cold-boot timing witness on `3830R` remains. Local slice complete (`preflight.py --store` and `preflight.py --selftest` PASS, positive + 7 negative controls). Measured `v0.25.50` Store zip: `3,606,296 B` (`3.61 MB`, ceiling `3,900,000 B`, headroom `293,704 B` / `286.8 KiB >= 200.0 KiB` floor, `+21,961 B` vs V-47 baseline `3,584,335 B`, `60` entries). Dev root `manifest` keeps `supports_input_launch=1` and `title=Melly's Aquarium`; the Store archive drops **both** `supports_input_launch=` and `title=` per official Roku Developer Requirement 4.5 standalone screensaver docs (proven booting cleanly under `brs-node 2.7.3`). `preflight.py` mechanically enforces: Req 4.5 manifest keys, zero deprecated SDK1 visual components (`roListScreen`, etc.), zero bare `stop` statements, zero OS 16 top-level `.brs` statements, well-formed SceneGraph XML + script URI resolution, and HTTPS-only `libBaseUrl()`. `releaseMode()` stays `return false` in the tree and flips to `return true` inside the Store zip. Remaining: `< 2.5 s` hardware cold-boot timing witness on `.158` (`3830R`).

### Goal

Pass **Roku Developer Dashboard → Static Analysis** and all **Roku Screensaver
Certification Criteria** with zero errors or warnings on the first submission.

### Current evidence

- `source/main.brs` already obeys Roku OS 16's `RunScreenSaver()`-only entry law
  (`Main()` / `RunUserInterface()` absent, enforced by `preflight.py`).
- **Open certification risks identified (`2026-12-01` audit):**
  1. **Manifest `title=` vs `screensaver_title=` (Requirement 4.5):** Roku's
     screensaver publishing docs warn that including channel attributes like
     `title=` / `supports_input_launch=1` in a standalone screensaver manifest
     can trigger Static Analysis **Requirement 4.5** ("channel overriding system
     screensaver"). `tools/preflight.py` currently requires `title` and
     `manifest` sets `supports_input_launch=1`.
  2. **Production console `print` volume:** `[pyaw]`, `[turn2]`, `[aquarium]
     cleaning`, and per-retirement `print` statements are invaluable during
     telnet soak debugging, but release `.pkg` builds should silence high-rate
     debug prints so UART/console logging never stalls frame pacing.
  3. **Boot-to-first-frame budget & input exit:** Screensavers must present
     their first rendered frame promptly without black-screen stalls and exit
     cleanly on any remote key/navigation event without `PowerOff` side effects.

### Implementation shape

1. **Static Analysis dry-run on Roku Developer Dashboard:** Package a signed
   test `.pkg` (`REL-07`) and upload it to *Manage My Apps → Static Analysis*
   (unsubmitted draft) to get Roku's authoritative automated verdict on
   `manifest` keys (`screensaver_title` with vs. without `title` /
   `supports_input_launch`) and BrightScript AST rules; update `preflight.py`
   and `package.py --store` to match the exact passing manifest profile.
2. **Release logging gate (`releaseMode()` / `bs_const`):** Gate verbose per-arc
   `[turn2]` / `[yawcap]` / `[aquarium] cleaning` prints behind a release toggle
   (defaulting silent in `--store` / `--release` builds while keeping 60s
   summary health or enabling verbose logs in dev builds).
3. **Cold-boot latency measurement:** Measure splash-to-first-`SwapBuffers()`
   latency on `3830R` (`< 2.5 s` target), ensuring staggered `artMaintenance`
   paints the sunlit reef + starter fish on frame 1 rather than blocking boot on
   all species decodes.

### Dependencies

- Roku Developer account + `genkey`-signed `.pkg` (`REL-07`) for the Static
  Analysis dry-run.

### Regression coverage

- `tools/preflight.py --store` enforces exact Store manifest keys, release
  logging defaults, and forbidden debug/demo hooks.

### Acceptance

Zero errors in Roku Developer Dashboard *Static Analysis*, `< 2.5 s` cold start
on `3830R`, clean exit on remote input, and zero debug hooks or verbose print
spam in release packages.

---

## REL-04 — User settings UI (`RunScreenSaverSettings`) & on-TV credits

**Priority/status:** M6 / Local slice COMPLETE (2026-12-01 `A-grok`; SceneGraph migration & on-TV credits 2026-12-02 `release-lib`; QUICK durability pin 2026-12-08). Replaced deprecated SDK1 `roListScreen` (which fails Roku Static Analysis and called nonexistent `AddItem()`) with Roku OS 16 SceneGraph `roSGScreen` (`components/SettingsScene.xml` + `components/SettingsScene.brs`) featuring `[Active]` selection badges, live save confirmation, and a full on-TV **Credits & Open-Source Licenses** overlay naming every CC BY 2.0/4.0 photographer, CC0 scan source, and FLMNH `UF:FISH:4456` from `NOTICE.md`. `tools/sim/settings_test.py` PASS (`18 lines, 9 credit tokens verified, SettingsScene.xml OK, natural=True`) covering invalid/corrupt/whitespace/mixed-case/non-string registry inputs, `cycle-20`, `applyUserLighting` pins, out-of-bounds indices, and `RunScreenSaverSettings()` graceful fallback. Empty registry keeps the shipped 24-hour clock and manifest sun (`zoneSet=false`). **2026-12-08:** suite stage `settings-selftest` (`settings_test.py --selftest`) pins the V-48 credits-overlay focus law + 9 credit tokens statically in QUICK (7/7 controls); live brs-node proof stays `--release`-only; 2026-12-24 titles/version synced to `Melly's Aquarium`. Remaining (human-gated): on-hardware settings click-through and reboot persistence witness on `.158`.

### Goal

Give Roku users a clean, native **"Change screensaver settings"** screen (via
`RunScreenSaverSettings()`) for solar/day-night preferences, optional clock
display, and open-source / photo credits—removing the hardcoded Phoenix
latitude/longitude limitation.

### Current evidence

- `manifest` currently pins `aquarium_lat=33.45` and `aquarium_lon=-112.07`
  (Phoenix, AZ). Users in other timezones/latitudes—or users who always want a
  bright sunlit Hawaiian daytime reef in a dark living room—have no way to
  choose their preference.
- Six direct-2D species and reference assets derive from **CC BY 2.0** Commons
  photography (`tools/fish-3d/CREDITS.md`, `tools/fish-photo/REFERENCES.md`),
  which requires reasonable creator attribution to end users.

### Implementation shape

1. **Implement `RunScreenSaverSettings()`** (using lightweight SceneGraph
   settings dialog or standard Roku screensaver settings componentry compatible
   with OS 16 standalone screensavers, verified in Static Analysis):
   - **Reef Lighting Mode:** *Follow Local Sun (Hawaii / US West / US Mountain /
     US Central / US East)* · *Always Sunlit Day* · *Always Serene Twilight/Night*
     · *20-Minute Full-Day Cycle*.
   - **Corner Clock:** *Off (default)* · *12-Hour* · *24-Hour*.
   - **About & Credits:** Displays version, clean-room open-source notice, and
     CC BY 2.0 / Smithsonian CC0 / NOAA Public Domain attributions.
2. **Persist in `roRegistrySection("aquarium")`:** Read settings once at the
   top of `RunScreenSaver()` with defensive validation and exact fallback to
   current defaults when no registry keys exist (and zero interference with
   `preflight.py`'s `dayCycleDebug` guard).

### Dependencies

- Verify `RunScreenSaverSettings()` UI component compatibility alongside
  `roScreen` `RunScreenSaver()` on `3830R` (Roku OS 16 runs `RunScreenSaverSettings`
  in a separate invocation from `RunScreenSaver`).

### Regression coverage

- Unit/sim test in `tools/sim/` verifying default, corrupt, and user-populated
  `roRegistrySection` values all boot cleanly and select the expected solar
  curve and clock state.

### Acceptance

"Change screensaver settings" appears in Roku's Screensaver picker, saves
choices persistently across reboots, displays full photo/3D credits on TV, and
never affects `RunScreenSaver()` 60 fps pacing.

---

## REL-05 — Channel Store branding, splash screens, and store listing assets

**Priority/status:** M6 / Portal upload clause closed 2026-12-09 (E3): channel `902033` created + dressed with listing, poster v2, and 5 graded screenshots, Static Analysis clean on the submission (optional screenshot refresh from `v0.25.50` only if resubmitting). Official sizes, not the stale `336×210` / `248×140` story numbers: `icon_hd` `290×218` `19,963 B`, `icon_fhd` `540×405` `60,453 B`, `splash_hd` `1280×720` `43,434 B`, `splash_fhd` `1920×1080` `89,340 B`. Package total `213,190 B` (budget `256,000 B`). Indexed PNG: an 8-colour RGB export of the same plate measured `749,154 B` and does not fit. `docs/store-assets/` holds `poster_540x405.png`, `poster_1920x1080.png`, and `LISTING.md` (Store title/descriptions/keywords/privacy answers/asset table/5-shot screenshot plan). `FA-V32` (V-42/V-43) closed 2026-12-01.

### Goal

Replace minimal procedural placeholder icons/splashes with authentic, crisp
artwork captured from Aquarium's own promoted Hawaiian reef and hero fish,
meeting every Roku Developer Dashboard pixel-dimension and safe-zone rule.

### Current evidence

- Shipped `images/icon_hd.png` (`2.1 KiB`), `images/icon_fhd.png` (`4.3 KiB`),
  `images/splash_hd.png` (`9.1 KiB`), and `images/splash_fhd.png` (`16.4 KiB`)
  were generated early by `tools/make_images.py` as tiny placeholders.
- Roku Channel Store submission requires both **in-package** icons/splashes and
  **portal-uploaded** marketing assets (Store poster `540×405` HD / `1080×720`
  or `1920×1080` FHD, up to 6 FHD `1920×1080` screenshots, description, category
  *Screensavers*).

### Implementation shape

1. **In-package Splash & Focus Icons (`images/`):** Compose `splash_fhd.png`
   (`1920×1080`), `splash_hd.png` (`1280×720`), `icon_fhd.png` (`336×210` /
   Roku spec), and `icon_hd.png` (`248×140` / Roku spec) directly from the
   promoted Option A Hawaiian reef + Queen Angelfish / Yellow Tang production
   renders, compressed cleanly (`oxipng`) so total icon+splash overhead stays
   `< 250 KiB` inside the `4 MB` Store budget.
2. **Store Portal Kit (`docs/store-assets/`, git-tracked small refs or builder
   script):** Generate the `540×405` & `1920×1080` Store posters (no Roku logo
   or misleading badges per Roku branding rules) + 4–6 real `1920×1080` /
   `1280×720` device/sim screenshots (Sunlit Noon Reef, Schooling Chromis &
   Tangs, Cleaner Wrasse Station, Twilight Caustics, Deep Night Shimmer).

### Dependencies

- Finalize high-visibility art touch-ups (`FA-V32` flame angel tail + top
  `FISH-ART-08` eye strikes) before shooting final Store screenshots.

### Regression coverage

- Extend `tools/preflight.py` to verify exact pixel dimensions and color mode
  (non-interlaced RGB/RGBA PNG) of `icon_hd`, `icon_fhd`, `splash_hd`, and
  `splash_fhd`.

### Acceptance

All in-package and Store-portal images match Roku's exact resolution specs, use
genuine production Aquarium art, and keep `dist/aquarium-store.zip` within the
`REL-02` byte budget.

---

## REL-06 — Legal, provenance, clean-room, and privacy policy audit

**Priority/status:** M6 / Done — Privacy/Terms, provenance audit, and clean-room clauses closed; repository public (Privacy/Terms URLs live, submitted with channel 902033 on 2026-12-09; provenance-audit in QUICK)

### Goal

Ensure 100% of shipped code and art is legally clear for public open-source and
Roku Streaming Store distribution, with a published Privacy Policy URL as
required by Roku Developer Dashboard.

### Current evidence

- `tools/fish-3d/CREDITS.md` and `tools/fish-photo/REFERENCES.md` log upstream
  sources, models, prompts, and licenses, and `AGENTS.md` enforces clean-room
  separation from the retiring *Aquatic Life / SereneScreen* app (`revndk`
  closed).
- Before public Store distribution, every single file in `images/` and
  downloadable `LIB-01` packs needs a mechanical SHA-cross-checked audit
  confirming:
  - Zero `CC BY-SA` or `CC BY-NC` contamination in shipped sprites (only Public
    Domain, CC0, CC BY, or original/permissively licensed renders).
  - Root `LICENSE` (code) + `NOTICE.md` (art & photo attributions) present at
    the repository root.
  - A static, publicly reachable **Privacy Policy URL** (e.g. GitHub Pages
    `PRIVACY.md`) stating plainly that Aquarium collects **zero personal data,
    zero analytics, and zero telemetry** (making HTTPS requests solely to fetch
    static fish sprite packs if `LIB-02` is enabled).

### Implementation shape

1. Write `tools/provenance_audit.py` (wired into `check_all.py --release`)
   verifying every shipped asset in `images/` and `lib_manifest.json` maps to a
   documented, Store-compatible license entry in `CREDITS.md` / `REFERENCES.md`.
2. Add root `LICENSE`, `NOTICE.md`, and `docs/PRIVACY.md` (ready for GitHub
   Pages URL entry in the Roku Developer Portal).

### Dependencies

None.

### Regression coverage

- `provenance_audit.py` fails on any uncredited PNG in `images/` or any
  `BY-NC` / `BY-SA` license tag on a shipped asset.

### Acceptance

100% of shipped assets pass `provenance_audit.py`, root `LICENSE` + `NOTICE.md`
are committed, and the Privacy Policy URL is live over HTTPS.

---

## REL-07 — Final defect closure, `genkey` `.pkg` signing, 24h RC soak & v1.0 launch

**Priority/status:** M6 / Scheduled for Roku Store launch (2026-12-26) — `Melly's Oceanarium` (`v0.25.54`, `7a8a966`) signed with existing `genkey` (`3,576,752 B <= 4,194,304 B`, backed up outside git at `~/backups/mellys-aquarium/MellysOceanarium_0.25.54.pkg`), dressed with `540×405` poster + 5 `1920×1080` live screenshots, and scheduled for release on Roku Developer Dashboard channel `902033` (`APPROVALS` rows 125–126). `v1.0.0` GitHub tag/Release held for approval/human word; 24-species Store unlock via async background CDN streaming + hardware 24h CDN soak planned for **`v1.1.0`** (`LIB-03`).

### Goal

Close the remaining targeted visual items, sign the official encrypted `.pkg`
with a backed-up hardware `genkey` identity, pass a 24-hour Release Candidate
soak on `3830R`, and submit `v1.0.0` to the Roku Streaming Store + GitHub
Releases.

### Final visual & engineering checklist before `v1.0.0` freeze

- [x] Clear the remaining open `VERIFY` items (`FA-V32` / V-42 flame angel
      source, and V-43 its in-tank A/B) — both signed 2026-12-01, V-43 as
      "keep shipped, close FA-V32". V-40, V-39, and V-37 were signed 2026-12-01
      as well.
      **Corrected 2026-12-05 (measured over ECP): the deploy block above is half
      wrong.** `3830R` `.158` is on-LAN and answers `developer-enabled=true`, and it
      has run builds 46 and 47 since (rows 57 and 60); only the second set, `3820R2`
      `.244`, reports `developer-enabled=false` (row 49 stood for that device; **retired by human word
2026-12-05**, so no release clause waits on it). So
      `v0.25.45` was never hardware-blocked outright — the soak lane simply moved to
      `.158`, where it now is, on the build the TV actually runs (`v0.25.47`).

**What each open box below waits on (measured 2026-12-05, hub registry + ECP):**

| box | waits on |
|---|---|
| `FISH-ART-08` eye strikes (`moorish_idol`, `hawaiian_sergeant`, `convict_tang`) + `VERIFY-16` shadow floor | **`V-60`** for the two pale fish (filming them dead-front produced no pupil, so paint or record is the human's call) and the art-promotion word for any candidate; `moorish_idol`'s frontal UV is unblocked in principle but ends in the same promotion word |
| `REL-01`..`REL-06` | the CDN/portal half of `REL-02` (`libBaseUrl()` stays off until art is hosted) and `REL-05`'s hosted-library clause; the local slices and `rc_preflight.py` (`8/8 PASS`) are done |
| `genkey` + Developer ID backup | **the human's hands only** — it binds a published channel's update lineage to its initial key forever, so no agent runs it; steps are in `docs/RELEASE-RUNBOOK.md` |
| 24-hour RC soak on `3830R` (**single-device by human word 2026-12-05; `.244` retired**) | the lane exists now (a recorder has held `.158` since 2026-12-04; at 08:18 one continuous 8.7 h window, **523 LIVE + 4 REPLAY, 0 gaps, 0 errors**, phases night 437 / dawn 90). Two clauses are unmet: **day has not been reached yet**, and these bytes have produced **0 evictions** where build 43 produced 535 across 23 species — with `artTotalKiB` peaking 7,188 KiB **over** the 40 MiB line, which is a finding rather than a pass. RC identity is settled by **`V-63` A** (signed 2026-12-05): the tree is `0.25.48`, the television keeps `0.25.47` |
| `.pkg` upload, Store assets, certification, `v1.0.0` tag | Roku Developer Dashboard credentials and the human's submission word; also needs the two clauses above closed first |

Nothing in this table was started on my own word: art promotion, the deploy word, `genkey` and the Store
submission are all human decisions.
- [x] Execute the `FISH-ART-08` routes NOT closed by measurement and `VERIFY-16`
      reef-base dark shadow floor lift (`REEF-06e`) — **CLOSED:** `FISH-ART-08`
      closed 2026-12-10 (`APPROVALS` row 94, A-pick after all three real-eye
      roads measured dead; `hawaiian_sergeant` later upgraded to direct-2D CC BY
      4.0 photo in `v0.25.50`, `4141eab`), `FISH-ART-10` closed 2026-12-24
      (`APPROVALS` row 112), and `VERIFY-16` / `REEF-06` closed 2026-12-24 by
      `V-82 = A` mild shadow-floor lift (`APPROVALS` rows 117 & 121; deployed
      LIVE in `v0.25.49`/`v0.25.50`).
- [ ] Complete `REL-01`..`REL-06` — **all local/automated slices & portal clauses COMPLETE:** `REL-01` Done, `REL-06` Done (repo public + Privacy/Terms URLs live on channel `902033`), `REL-02` HTTPS CDN hosting live (`origin/cdn` `1504807`, `47` files / `3,008,330 B`, raw + jsdelivr, anon `HTTP/2 200`), `REL-03` Dashboard Static Analysis CLOSED (`0` errors / `1` immutable warning, 2026-12-09), `REL-05` portal listing + poster v2 + 5 graded screenshots uploaded on channel `902033` (2026-12-09), and `tools/rc_preflight.py` PASS 8/8. Remaining hardware clauses: `GetToFile`/`S3b-dev` witness (`REL-02`), `< 2.5 s` cold-boot timing witness (`REL-03`), and on-hardware `SettingsScene` click-through & reboot persistence (`REL-04`).
- [ ] Run `genkey` once on the target Roku hardware and back up the **Developer ID
      + signing password** offline (Roku permanently binds a published channel's
      update lineage to its initial signing key!). Exact step-by-step release,
      `genkey`, CDN, `.pkg` signing, soak, and `v1.0.0` tagging instructions are
      now documented in [`docs/RELEASE-RUNBOOK.md`](../RELEASE-RUNBOOK.md) and
      locally gated by `tools/rc_preflight.py` (`8/8 PASS`, `--selftest` PASS).
  **2026-12-24 measured non-secret audit (queue walk 13/14, APPROVALS row 119; box kept unchecked):** signing lineage key is already in use on `.158` — do NOT run `genkey` again on this lineage. `ROKU_PKG_PASSWORD` verified non-empty in `.221` `~/.config/roku_env.sh` (length check only, value never read into logs). Gaps measured: `release-device.yml` has 0 GitHub Actions runs; 0 `.pkg` files found in common `.221` (`$HOME`, Downloads, Desktop, Documents) or `.49` repo dirs. To close this box: (a) you confirm `DevID` and signing password are in offline password manager/archive (agents never read or record values), and (b) once `.158` is online and package/install word is given, run `tools/roku_packager.py` to produce a signed `.pkg` saved into NON-git backup folders (Rekey needs signed `.pkg` + password; never `git add` `.pkg` or secrets).
- [x] `tools/check_all.py --release` is `--full` plus `preflight.py --store`,
      `settings_test.py`, and `package.py --store --selftest --boot`.
      Provenance stays on the QUICK list, so it runs here too. Measured on a
      clean worktree of `8dabccc`: PASS `37 pass, 0 fail, 0 n/a`,
      `brs-sim booted=True crashed=False`, store boot `failed_loads=0`.
      Dashboard upload is still the open box below.
- [ ] Run a final **24-hour Release Candidate soak** on `3830R` verifying zero
      errors, `< 37–40 MiB` steady-state RAM, clean `cachefs:/` library fetch,
      and human-set measured pacing bar (2026-12-24 item 12/14, APPROVALS row 118): `LIVE` fps min >=25 and median ~30–45 (replaces literal 60 fps target); `fishArtKiB` <= 40,960 KiB trigger with `artDrops` counter reported and 0 unexplained reboots. Soak runs on a test-only store-delta variant with `lib_flag.brs` `libBaseUrl` set inside the variant zip only so `cachefs:/` fetch is exercised while shipped `main` flag stays `""`.
- [x] Upload signed `.pkg` to Roku Developer Dashboard, verify **0 Static
      Analysis errors**, attach Store posters/screenshots/Privacy URL, and
      submit/schedule for Roku certification (`Melly's Oceanarium v0.25.54`
      scheduled on channel `902033`, 2026-12-26, `APPROVALS` row 126).
- [ ] Cut GitHub **`v1.0.0`** tag & Release (attaching full 24-species
      `dist/aquarium.zip` + SHA-256) on human word once Roku certification clears,
      and deliver **`v1.1.0`** async background CDN streaming (`LIB-03`) to
      unlock all 24 species for Store users.

**2026-12-26 launch update (`APPROVALS` rows 125–126):** `Melly's Oceanarium`
(`v0.25.54`, `MellysOceanarium_0.25.54.pkg`, `3,576,752 B`) was signed on `.158`
using the existing `genkey` lineage, archived outside git (`chmod 600`), dressed
with the refreshed `540×405` poster and 5 `1920×1080` live phase screenshots,
and **scheduled for release** on channel `902033`. Per human decision (Option 1),
the scheduled `v0.25.54` Store release stays untouched as the 7-species offline
starter build (`libBaseUrl() = ""`, instant `< 1 s` cold boot), and all 24
species will roll out to Store users via **`LIB-03` async background CDN
streaming in `v1.1.0`**.

### Acceptance

Signed `.pkg` passes Roku Static Analysis with 0 errors and 24h hardware soak
with 0 errors; `v1.0.0` is tagged on `main` with reproducible sideload `.zip`
and Store `.pkg` artifacts.
