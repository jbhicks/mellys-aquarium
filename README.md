# Melly's Aquarium

An open, 60 fps **Hawaiian coral-reef screensaver** for Roku (`roScreen` +
`roCompositor`), built to replace Roku's retiring *Aquatic Life / SereneScreen
Marine Aquarium* with one coherent, living underwater scene—sunlit lava rock and
coral, 24 reef fish species with curved 3D-baked turns, swaying sunbeams,
evolving sand caustics, depth-layered marine snow, and a real-time solar
day/dusk/night cycle.

![Aquarium reef preview](docs/devlog/15-tank-v0.17.jpg)

---

## Why Real-Time 3D Can't Be Used on Roku (and How Aquarium Works Instead)

A natural first question is: *"Why not run a real-time 3D engine (WebGL /
OpenGL / Three.js) directly on the Roku?"* Four hard platform and hardware
realities rule out real-time 3D on Roku devices:

1. **No public 3D GPU API on Roku OS:** Roku OS exposes **no** OpenGL ES,
   WebGL, Vulkan, vertex/fragment shaders, depth buffer, or triangle-mesh
   pipeline to public BrightScript or SceneGraph channels and screensavers.
   (Low-level C/NDK access is restricted to private OEM/tier-1 partner
   agreements, and this project strictly enforces clean-room rules with zero
   undocumented interfaces.) Public channels have 2D compositing APIs only
   (`roScreen`, `roBitmap`, `roRegion`, `roCompositor`).
2. **Interpreted BrightScript CPU ceiling:** BrightScript executes in an
   interpreted bytecode VM without SIMD or GPU compute shaders. Software-rendering
   20+ animated 15k–80k-triangle PBR fish meshes with travelling spine waves,
   deformed vertex normals, caustics, alpha membranes, and ACES filmic
   tone-mapping at 60 fps in BrightScript is impossible by orders of magnitude.
3. **1:1 sprite blitting & no draw-time horizontal mirror:** `roCompositor`
   blits pre-sliced `roRegion` rectangles 1:1 onto the screen (`DrawScaledObject`
   requires `scale > 0`, so Roku cannot even mirror a sprite horizontally at
   draw time). Every heading (`_r` / `_l`) and depth tier (`near` / `mid` /
   `far`) must live in decoded 2D `roBitmap` memory (`2 dirs × (1 + 0.76² +
   0.54²) = 3.74×` a single sheet's uncompressed RGBA bytes).
4. **Strict ~51 MiB bitmap heap wall & 4 MB Store package cap:** On baseline
   hardware like the Roku Streaming Stick+ / Express (`3830R`), channel bitmap
   allocations begin failing around **~51–52 MiB** of decoded RGBA, and the
   Roku Streaming Store enforces a **4.0 MB maximum package size**
   (Certification Requirement 3.7) on uploaded `.pkg` archives.

### The Solution: Two-Layer "Baked Look, Live Behavior" Architecture

Instead of fighting the Roku hardware, **the WebGL 3D studio is the offline
film stage and BrightScript is the live choreographer**—*"the shader is the
spec, and the sprite sheet is an export of it"*:

```mermaid
flowchart LR
  subgraph Studio["Layer 1 — Offline 3D Studio & Art Pipelines (PC / Linux)"]
    GLB["Watertight 3D Meshes & PBR Skins\n(tools/fish-3d/ + CC0/PD/CC-BY refs)"]
    WGL["WebGL 3D Studio & GLSL Spine Shader\n(tools/webgl/: wave, C-bend, ACES, caustics)"]
    P2D["Direct-2D Photo Cutout & Warp\n(tools/fish-photo/: translucent fins)"]
    GATES["100+ Stage Deterministic Gate Suite\n(tools/check_all.py + pilot/fish_gate.py)"]
    GLB --> WGL --> GATES
    P2D --> GATES
  end

  subgraph Roku["Layer 2 — Live 60 fps Roku Screensaver (BrightScript)"]
    PKG["Deterministic Package + Cache Library\n(pkg:/ starter + cachefs:/ LIB-01/02)"]
    SIM["Non-Repeating Behavior & Solar Cycle\n(schooling, weaving, pitch, station, night)"]
    COMP["roScreen + roCompositor @ 60 fps\n(37–40 MiB RAM budget + multi-retire)"]
    GATES --> PKG --> SIM --> COMP
  end
```

- **Offline 3D Studio (`tools/webgl/`, `tools/fish-3d/`):** Runs Three.js with
  custom GLSL vertex/fragment shaders (`fish-shader.js`, `water.js`,
  `coral.js`)—evaluating analytic head-to-tail travelling waves
  `sin(2π(t − 0.80·s))`, deformation-corrected normals, vertebral C-bend turn
  arcs (`0°–90°`), overhead sunlight, and ACES filmic tone-mapping—and captures
  linear render-target negatives into transparent RGBA sprite strips.
- **Live BrightScript Runtime (`source/*.brs`):** Drives 60 fps continuous
  physics, boids schooling, 3-layer reef weaving (`near` ↔ `mid` ↔ `far`),
  `SetScaleMode(1)` bilinear climb/dive/graze pitch (`±8°`/`±15°`), territory
  dashes, cleaner-wrasse grooming, swaying light shafts, evolving sand caustics,
  and real sunrise/sunset transitions—never playing a canned video loop.

---

## Current Capabilities (`v0.25.48` Live on TV / Store Channel `902033` Submitted)

- **24 Hawaiian Reef Species:**
  - *18 3D-baked species:* Yellow tang, Achilles tang (`t04` multi-part), convict
    tang, Pacific blue tang, Queen angelfish (`v4` 3D-UV), Moorish idol,
    humuhumu (reef triggerfish), parrotfish, raccoon & ornate butterflyfish,
    saddle wrasse, Hawaiian cleaner wrasse, anthias, green chromis, Hawaiian
    sergeant, orange damselfish (`garibaldi_damselfish`), mandarin fish, and
    stripebelly puffer.
  - *6 direct-2D photo species:* Spotfin butterflyfish, flame angelfish,
    pyramid & milletseed butterflyfish, clown wrasse, and pink maomao.
- **Natural 2.5D Swimming & Turning:**
  - Per-cell phase-locked 12-frame left/right cruise sheets (`F12` lossless diet,
    keeping worst-case top-7 RAM at `15.95 MiB` including bank art — `60.1%`
    headroom under the `40 MiB` budget).
  - 5-cell pivot-stable `turn2` reversal arcs with baked vertebral C-bend
    kinematics (`ROKU-YC1` yaw caps prevent faceless slivers on side-cutout 2D
    species) plus `±31°` banked-turn sidecars across 18 catalog species
    (`FISH-MOVE-02`, staged for next TV bundle).
  - Speed-synced tail-beat effort, post-dash recovery glides, startle sprints,
    curious front-glass inspect pauses, and `SetScaleMode(1)` bilinear pitch
    tilts for climbing, diving, grazing (`15°` nose-down), and cleaner
    soliciting (`8°` nose-up).
- **Coherent Hawaiian Reef & Living Water:**
  - Unified sunlit Hawaiian reef layers (`bg_reef`, `mid_reef`, `fg_left`,
    `fg_right`) over a raked-grain sand floor (`REEF-07`) with Option A sand
    carve-out and derived surface anchors (`source/reef_anchors.brs`).
  - Four anchor-spaced sunbeams swaying and breathing independently, morphing
    2-layer sand/rock caustics, smooth 32-frame / 9.6 fps ocean-swell plant
    surge (`REEF-08`: seagrass, limu_a, limu_b + 16f anemone), contour-following
    sun-skewed fish shadows (with school-overlap clamping), clear-rim/glint
    bubbles, and 3-tier depth-faded marine snow.
  - Real NOAA solar day/dawn/dusk/night progression with nocturnal reef settling
    and shimmering night plankton.
- **Hardware-Proven Stability, Memory Governance & Store Packaging:**
  - **18.3-hour continuous hardware soak passed** on a Roku Streaming Stick+
    (`3830R`, Roku OS 16.0.4): **0 errors, 0 panics, ~59–60 fps daytime**,
    1,073 normal-memory telemetry intervals across full day→night→dawn cycles;
    followed by multi-day `v0.25.47` and `v0.25.48` soak tracking.
  - Byte-exact `40 MiB` fish-art budget (`37 MiB` multi-retire sweep in `V-36`)
    with full turn-art + bank-art accounting and graceful species rotation.
  - Native Roku OS 16 SceneGraph `RunScreenSaverSettings()` UI (`SettingsScene`)
    with solar zone / lighting mode, corner clock, and on-TV open-source credits,
    passing Roku Developer Dashboard **Static Analysis with 0 errors**.

---

## Roadmap & Release Status

Live operational state is tracked in [`docs/CURRENT-STATE.md`](docs/CURRENT-STATE.md),
queued human sign-offs in [`docs/APPROVALS.md`](docs/APPROVALS.md), and scoped
implementation stories in [`docs/stories/README.md`](docs/stories/README.md).

| Milestone | Scope | Status | What Remains |
|---|---|---|---|
| **M0 — Asset & Runtime Integrity** | Canonical RT bake, manifest/hashes, preflight, F12 12-frame diet, hardware soak | **~96% Done** | 24h hardware soak on post-48 bundle (`ROKU-03`); `FISH-ART-04` puffer fin deferred |
| **M1 — Natural Swimming & Turning** | Head→tail gait, 5-pose C-bend `turn2`, bilinear diagonal pitch, `±31°` bank poses | **~95% Done** | Clear `V-77/79/80/81` bank-pose polish calls & verify 18-species banks on TV (`FISH-MOVE-02`) |
| **M1b — Fleet Palette & Species** | 24 Hawaii-plausible species across full reef color spectrum | **~90% Done** | Optional magenta/yellow-orange balance (`FLEET-01`); `orange damselfish` rename + flame-angel `fanLift` await bundle deploy |
| **M2 — Coherent 3D Reef & Water** | Composed Option-A reef, raked sand, shafts, evolving caustics, shadows, bubbles, snow, sea-fan LOD | **~94% Done** | Close `REEF-09` near-fan call (`V-78`); optional flank-overhang shadow lift (`VERIFY-16`) |
| **M3 — Depth, Foliage & Creatures** | Smooth 32f plants (`REEF-08`), depth buckets, parked garden-eel colony | **Plants done; rest parked** | TV visual soak for `REEF-08` plants; `FISH-MOVE-04` continuous depth & `LIFE-01/02` intentionally parked |
| **M4 — Scalable Art Library** | Checksummed manifest (`LIB-01`) + resumable `cachefs:/` downloader (`LIB-02`) + hosted `cdn` branch | **~82% Done** | Hardware `GetToFile` witness (`S3b-dev`) + flip `libBaseUrl()` when ready |
| **M5 — Sustained Product Quality** | Modular BrightScript, `check_all` (`103` QUICK / `117` FULL stages), deterministic zip, CI gates | **~96% Done** | Observe `ROKU-05` eviction path on next TV soak; bundle deploy (`APPROVALS` row 102) |
| **M6 — Roku Store & v1.0 Release** | Store channel `902033` submitted, `<= 4 MB` `.pkg`, `SettingsScene`, Static Analysis 0 errors, `genkey` signing | **Submitted (~85% Done)** | Hardware `< 2.5 s` cold-boot (`REL-03`), on-TV Settings click-through (`REL-04`), 24h RC soak & `v1.0.0` tag (`REL-07`) |

### What Needs to Happen to Release on Roku (`M6`)

 Going from our sideloaded developer archive (`~13.3–19.6 MB`) to a clean public
 **Roku Streaming Store** release and **v1.0 open-source tag** is tracked in
 [`docs/stories/release-readiness.md`](docs/stories/release-readiness.md):

1. **Repo & Tree Cleanup (`REL-01`):** Prune superseded branches, archive
   one-off diagnostic scripts, enforce `tools/artifacts.json` cache boundaries,
   and remove any hardcoded LAN host/device defaults from public workflows.
2. **Store `<= 4.0 MB` Starter Package + CDN Full Fleet (`REL-02`):** Meet Roku
   Certification Requirement 3.7 (`<= 4 MB` `.pkg`) via `package.py --store`
   (bundling 6–7 iconic starter species using load-time `_l` mirroring +
   losslessly optimized scenery so offline boot is instant, while `LIB-02`
   streams the remaining 17 species into `cachefs:/aquarium/lib/` over HTTPS).
3. **Screensaver Manifest & Static Analysis Compliance (`REL-03`):** Validate
   against Roku Developer Dashboard *Static Analysis* (including Requirement 4.5
   standalone-screensaver manifest rules), gate debug `print` telemetry off in
   release builds, and verify `< 2.5 s` splash-to-first-frame boot.
4. **User Settings & On-TV Credits (`REL-04`):** Add `RunScreenSaverSettings()`
   for solar cycle / timezone / day-night preferences, optional clock toggle,
   and an on-TV **About & Credits** screen displaying required CC BY 2.0
   attributions.
5. **Store Artwork, Legal Audit & `.pkg` Signing (`REL-05`, `REL-06`, `REL-07`):**
   Author final HD/FHD Store posters & splash screens, complete SHA-pinned
   license/clean-room audit + static Privacy Policy URL, sign with hardware
   `genkey`, pass 24h RC soak, and publish v1.0.

---

## Repository Layout

- `manifest` — Roku screensaver manifest (`RunScreenSaver` entry contract).
- `source/` — Modular BrightScript runtime:
  - `main.brs` — Render loop, compositor, art cache/budget, scenery, creatures.
  - `fish_behavior.brs` — Boids schooling, `turn2` arcs, pitch, grazing, cleaning, dashes.
  - `environment.brs` — NOAA sunrise/sunset math, light buckets, water tint, caustics.
  - `fish_catalog.brs` / `fish_art_table.brs` / `reef_anchors.brs` — Catalog & generated geometry tables.
  - `diagnostics.brs` — Periodic console heartbeat, memory watermarks, draw counters.
  - `lib_*.brs` — Dormant `LIB-02` downloadable art-library client (flag-gated).
- `images/` — Production channel assets (`fish/`, `scenery/`, `visitors/`, `creatures/`).
- `tools/` — Offline 3D studio, bake pipelines, simulator harnesses, and gates:
  - `tools/webgl/` — Three.js 3D reef/fish studio (`serve.py`, `fish-shader.js`, `water.js`, `coral.js`) and `pilot/` quality gates (`fish_gate.py`, `promote.py`, `lib_manifest_build.py`).
  - `tools/fish-3d/` — 3D loft/sculpt exporters, `fish_manifest.json`, and `CREDITS.md` provenance log.
  - `tools/fish-photo/` — Direct-2D photo cutouts, polygon mattes, and `swim.py` wave synthesis.
  - `tools/fish-render/scenery/` — Layered reef & sand bake pipeline, `floor_gate.py`, `caustics_gate.py`, `reef_anchors.py`.
  - `tools/sim/` — Headless & browser `brs-engine` simulator server (`web/server.py`), soak recorder, and law tests.
  - `tools/check_all.py` — Unified pre-flight, art-gate, determinism, and simulator test runner.
  - `tools/package.py` / `tools/deploy_roku.py` / `tools/verify_deploy.py` — Byte-deterministic packager and gated Roku deployer.

---

## Quick Start: Build, Verify & Run

```bash
# 1. Run the fast pre-flight & deterministic gate suite
python3 tools/check_all.py

# 2. Build a byte-reproducible channel archive (-> dist/aquarium.zip)
python3 tools/package.py

# 3. Build & sync the daytime-pinned Web Simulator package
python3 tools/package.py --sim
python3 tools/sim/web/server.py 8665   # Serve HTTPS web sim (requires TLS for SharedArrayBuffer)

# 4. Full pre-deploy gate (includes headless brs-node compile + boot witness)
python3 tools/check_all.py --deploy
```

### Sideloading to a Roku in Developer Mode

1. On your Roku, enable Developer Mode (`Home ×3, Up ×2, Right, Left, Right, Left, Right`), reboot, and set a developer web password.
2. Store credentials in `~/.config/roku_env.sh` (`ROKU_DEV_PASSWORD=...`) or Windows Credential Manager (`roku_dev` / `api`), then run the gated deployer:
   ```bash
   python3 tools/deploy_roku.py <roku-ip> --witness=5
   ```
   *(Or upload `dist/aquarium.zip` manually at `http://<roku-ip>/` as user `rokudev`.)*
3. Activate via **Settings → Theme → Screensavers → Aquarium** (or leave the TV idle ~2 minutes). Any remote key exits the screensaver; live telemetry prints on `telnet <roku-ip> 8085` every 60 seconds.

---

## Documentation Map

- **[docs/ROADMAP.md](docs/ROADMAP.md)** — Product goals, working rules, milestone sequence (`M0`–`M6`), and release gates.
- **[docs/CURRENT-STATE.md](docs/CURRENT-STATE.md)** — Live deployed build, hardware soak digests, and active session handoff.
- **[docs/APPROVALS.md](docs/APPROVALS.md)** — Ledger of human visual verdicts and pending `VERIFY` sign-offs.
- **[docs/stories/README.md](docs/stories/README.md)** — Full index of engineering & art stories, including **[Release Readiness (`REL-01`..`REL-07`)](docs/stories/release-readiness.md)**.
- **[tools/webgl/pilot/GATES.md](tools/webgl/pilot/GATES.md)** — The six-stage `fish_gate.py` specification and calibration history.
- **[tools/fish-3d/CREDITS.md](tools/fish-3d/CREDITS.md)** — Mandatory asset provenance, upstream licenses, and attribution ledger.
- **[docs/AGENT-RUNBOOK.md](docs/AGENT-RUNBOOK.md)** & **[docs/DEVLOG.md](docs/DEVLOG.md)** — Multi-agent runbook and engineering chronicle.
