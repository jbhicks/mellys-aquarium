# Aquarium roadmap

## Goal

Replace Roku's retiring **Aquatic Life / SereneScreen Marine Aquarium** with an
open, sideloadable screensaver that feels like one coherent, living underwater
scene—not photographs sliding over a reef painting.

The product architecture remains **baked look, live behavior**. Offline 3D
assets supply transparent fish/creature poses and layered scenery; BrightScript
supplies non-repeating behavior with `roScreen` and `roCompositor`. WebGL is the
studio and visual benchmark, not a runtime dependency of the Roku channel.

## Working rules

- **Realism over stylization:** natural reef color, no neon halos or glow orbs.
- **Fish come and go freely:** no screen-edge wall pacing.
- **Small resident fish:** roughly 6–12% of screen width at 720p; large animals
  remain occasional visitors.
- **Whole-scene coherence:** fish, reef, sand, and water share camera, light,
  extinction, and motion conventions.
- **Measured promotion:** inspect captured stills and motion, run generalized
  fleet/scene gates, then test on the 3830R. File-level success is not an art
  verdict.
- **Protect the device:** no hardware deployment without offline compilation,
  package/art verification, and confirmation that the intended Roku is online.
- **Own or clearly source the art:** AI-generated and hand-authored assets are
  both allowed. Every asset needs provenance (prompt, model/service, date, or
  upstream license/attribution) and must pass the same measured gates.
  Clean-room boundaries still protect the revndk arc; no assets or code from the
  retiring application enter the product.

## Current baseline

The active product line lives on `main` (see [`CURRENT-STATE.md`](CURRENT-STATE.md)
for the latest deployed build, live runtime witness, and active lanes, and
[`APPROVALS.md`](APPROVALS.md) for queued human decisions).

The foundational pipeline is proven: transparent swim sheets at the runtime frame law
(`fishFrames()` cells — 24 until the measured V-38 F12 diet halved them to 12 on 2026-11-30), lazy
turn art, deterministic packaging (`tools/package.py`), a unified blocking
pre-flight and regression runner (`tools/check_all.py`), generated runtime
tables (`source/fish_art_table.brs`, `source/reef_anchors.brs`), modular
BrightScript (`fish_catalog.brs`, `fish_behavior.brs`, `environment.brs`,
`diagnostics.brs`), and ~60 fps presentation on Melly's 3830R.

The active defect list and implementation detail live in [`stories/`](stories/README.md)
rather than in this document. Historical phase notes, reverse-engineering
results, and the original architectural review are preserved in
[ROADMAP-ARCHIVE.md](ROADMAP-ARCHIVE.md); the narrative history is in
[DEVLOG.md](DEVLOG.md).

## Release status & post-launch plan (2026-12-26)

### 1. Scheduled Store Launch — `Melly's Oceanarium` (`v0.25.54`, channel `902033`)

- **Scheduled on Roku Developer Dashboard (2026-12-26):** rebranded to
  **Melly's Oceanarium** (`v0.25.54`, `7a8a966`), signed on `.158` using the
  existing channel `902033` `genkey` lineage (`MellysOceanarium_0.25.54.pkg`,
  `3,576,752 B <= 4,194,304 B`, `Roku` magic verified, `chmod 600` Rekey backup
  outside git), dressed with the refreshed `540×405` Store poster and 5
  `1920×1080` live phase screenshots, and scheduled for Roku Streaming Store
  release.
- **Why v1.0 ships the 7-species offline starter build (`libBaseUrl() = ""`):**
  Roku Certification 3.7 caps Store `.pkg` files at `4.0 MB`. Keeping the
  current synchronous `libSpikeRun()` dormant guarantees an instant `< 1 s`
  offline cold boot (`AppCompileComplete 470 ms`), zero network certification
  risk, and a rich 7-species Hawaiian reef right out of the box (while
  `dist/aquarium.zip` remains the full 24-species offline sideload archive).
- **Immediate post-submission items:**
  1. Optional swap of `.158` back from the 7-species Store zip to the full
     24-species sideload build (`dist/aquarium.zip`) once on-TV `REL-04`
     Settings click-through is checked.
  2. Cut the public GitHub **`v1.0.0`** tag & Release (attaching
     `dist/aquarium.zip` + SHA-256 checksum) on explicit human word once Roku
     certification clears.

### 2. Next Release — `v1.1.0`: Async Background CDN Streaming (`LIB-03`, 24-Species Store Unlock)

Bring all **24 species** to Roku Streaming Store users while keeping instant
`< 1 s` offline startup and smooth 60 fps pacing:

1. **Non-blocking `roUrlTransfer.AsyncGetToFile` downloader (`LIB-03`):**
   Replace the synchronous pre-frame `libSpikeRun()` path with a single-flight
   asynchronous background state machine stepped inside `runAquarium()`'s main
   loop (using `roMessagePort` with zero blocking I/O). The 7 starter species
   render immediately; the remaining **17 species (`47` sheets, `2.79 MiB`)**
   hosted on `origin/cdn` (`https://raw.githubusercontent.com/jbhicks/mellys-aquarium/cdn/`)
   stream one file at a time into `cachefs:/aquarium/lib/`, verify SHA-256 via
   `roEVPDigest`, promote atomically (`.part` → `Rename`), and join the live
   tank seamlessly without frame stalls or memory spikes.
2. **Store packager & CI wiring:** Add an HTTPS-only `--cdn-url` build flag to
   `tools/package.py --store` and `.github/workflows/release-device.yml` so
   tracked `source/lib_flag.brs` stays `""` dormant on `main` while release
   Store `.pkg` builds cleanly opt in to the verified CDN URL.
3. **Hardware witness & 24h RC soak on `.158`:** Verify live `AsyncGetToFile`
   fetch, cold start `< 2.5 s`, steady RAM `<= 40 MiB` (`memLevel=normal`),
   0 errors, and offline fallback on `3830R` (closing the remaining hardware
   clauses of `LIB-01`/`LIB-02`/`REL-02`/`ROKU-03`/`ROKU-05`), then sign and
   publish **`v1.1.0`** to channel `902033`.

### 3. Future Visual Backlog (Non-Blocking)

- `REEF-05` batch 2+ hero coral scan replacements (continuing batch 1's CC0
  *Porites compressa* upgrade).
- Optional future art polish (queen lean sheet fin-tip cleanup, stronger swim
  flex on pink maomao & clown wrasse cutouts).

## Priority sequence

Dependencies matter more than version numbers. Do not film a large new art
library on top of known anatomy, orientation, hole, or provenance defects.

| Order | Milestone | Outcome | Stories |
|---|---|---|---|
| M0 | **Asset and runtime integrity** | Every catalog fish has canonical orientation, solid geometry, intended fin attributes, clean alpha, no unintended holes/clipping, and reproducible provenance. Builds and simulator artifacts are verifiably current. | [Fish art](stories/fish-anatomy-and-art.md), [Bake pipeline](stories/bake-pipeline.md), [Roku runtime](stories/roku-runtime.md) |
| M1 | **Natural swimming and turning** | Head-to-tail gait, caudal lag, speed-appropriate effort, complete pivot-stable turns, curved trajectories, and ordinary yaw/pitch/bank cues. No card flips or transition pops. | [Fish motion](stories/fish-motion.md) |
| M2 | **A coherent 3D reef** | Correctly scaled/grounded rocks and coral, a dense layered composition, and fish/scenery sharing camera, light, haze, caustics, and contact shadows. | [Reef and water](stories/reef-and-water.md) |
| M1b | **Fleet palette and species expansion** | The reef carries the colour a Hawaiian reef has — greens, cyans, blues, violets, pinks — with small, licence-clean, Hawaii-plausible species added one at a time under the full gate set. | [Fleet palette and species](stories/fleet-palette-and-species.md) |
| M3 | **Depth, efficiency, and variety** | Continuous pseudo-depth, occasional foreground passes, efficient per-depth art, natural plants, and carefully sourced bottom life. | [Fish motion](stories/fish-motion.md), [Reef and water](stories/reef-and-water.md), [Creatures](stories/creatures.md) |
| M4 | **Scalable art delivery** | A small reliable built-in set plus a checksummed, resumable downloadable library with per-scene RAM-tiered selection. | [Art library](stories/art-library.md) |
| M5 | **Sustained product quality** | Modular BrightScript, automated preflight, long hardware soaks, deterministic review rigs, and maintainable tooling. | [Roku runtime](stories/roku-runtime.md), [Bake pipeline](stories/bake-pipeline.md) |
| M6 | **Roku Store & v1.0 release readiness** | Clean repository, `<= 4.0 MB` Store starter `.pkg` + HTTPS library, Static Analysis compliance, `RunScreenSaverSettings` + on-TV credits, provenance audit, and `genkey` signing. | [Release readiness](stories/release-readiness.md) |

M5 work can begin incrementally whenever it removes risk from an earlier
milestone; it is not permission for a big-bang rewrite.

## Active queue

Live operational priorities, story statuses, and queued human verdicts are
maintained in one place per concern so status prose does not drift across
multiple files:

- **Story queue & priorities:** [`stories/README.md`](stories/README.md)
- **Live build, witness & active lanes:** [`CURRENT-STATE.md`](CURRENT-STATE.md)
- **Pending human decisions:** [`APPROVALS.md`](APPROVALS.md)

## Story index

| Epic | Scope |
|---|---|
| [Story index and conventions](stories/README.md) | IDs, status, dependencies, evidence, and review protocol |
| [Fish anatomy and art](stories/fish-anatomy-and-art.md) | Canonical assets, anatomy, fins, skins, holes, clipping, tone, sprite efficiency |
| [Fish motion](stories/fish-motion.md) | Swim gait, full turns, ordinary course changes, pseudo-depth, transition continuity |
| [Reef and water](stories/reef-and-water.md) | Rocks, coral, sand, plants, lighting, caustics, particles, layered scenery |
| [Fleet palette and species](stories/fleet-palette-and-species.md) | Palette census and targets, new colourful Hawaii-plausible species, reference provenance |
| [Bake pipeline](stories/bake-pipeline.md) | Canonical capture, provenance, asset hygiene, reusable quality gates |
| [Roku runtime](stories/roku-runtime.md) | Performance, memory, modularization, simulator identity, preflight, deployment |
| [Art library](stories/art-library.md) | Manifest, downloader, quality tiers, RAM budgeting, fallback behavior |
| [Creatures](stories/creatures.md) | Garden eels, morays, crabs, and other bottom life after source art passes |
| [Release readiness](stories/release-readiness.md) | Repo cleanup, `<= 4 MB` Store `.pkg`, `RunScreenSaverSettings`, Static Analysis, provenance audit, and `genkey` v1.0 launch |

## Release gates

A major visual milestone is complete only when all applicable gates pass:

1. **Source:** intended model/skin/configuration is identified by hash; no
   placeholder or stale asset can silently enter the bake.
2. **Asset:** topology, anatomy, orientation, materials, and fin/gait attributes
   are valid for every affected species or object class.
3. **Image:** transparent cells, no unintended enclosed holes, no edge clipping,
   no boxes/halos, correct facing and mirror parity, stable pivot and scale.
4. **Motion:** loop and state transitions are reviewed at actual display size;
   paths, orientation, effort, and occlusion agree.
5. **Scene:** lighting, fog, contact, and depth are inspected in the final
   composite, not only on isolated assets.
6. **Runtime:** simulator build identity is verified; performance and memory are
   measured on the target Roku with realistic species churn and day/night use.
7. **Deployment:** preflight is green and the intended device is online. Any
   regression produces a generalized test before a similar fix is promoted.

## Deferred unless explicitly prioritized

Large easter-egg catalogs, decorative novelty events, and additional creature
species are not substitutes for fixing the core scene. The retired octopus and
shark remain parked. New bottom dwellers wait for source art that passes the
same integrity and visual standards as the fish.

The human's 2026-11-15 request for more colourful fish is **in scope** as M1b
(fleet palette and species expansion) — it is a measured palette gap with named
Hawaii-plausible candidates, not a novelty catalog.
