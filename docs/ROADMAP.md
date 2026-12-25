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

## Finish line (2026-12-25)

v0.25.51 is on GitHub (`a108e56`) and was witnessed on the TV. v0.25.52 is
installed on `.158` (14,198,379 bytes, md5 `7d73cb2a3d7f20b1834c9841ac9cd6e3`).
It is v0.25.51 plus the idle fish-art budget sweep. The screensaver read back
as v0.25.52 on 2026-12-25, with Hulu in front. The v0.25.52 source is committed
with this note.

Finish the product in this order:

1. Start the screensaver and confirm it reads v0.25.52.
2. Commit and push that source.
3. Leave the TV on the screensaver for a day. The bar is no errors, normal
   memory, fish pictures at or under 40 MiB, no unexplained reboot, and a
   steady frame rate.
4. Cold start under 2.5 seconds, the settings screen, and a web-library fetch.
   The debug port is held by the soak recorder, so those waits stay blocked
   until that port is free or the check does not need it.
5. Save a signed package outside git, using the existing key. Do not run
   genkey again.
6. Upload a new store package. Do not schedule the December 9 package. Publish
   only on an explicit word.

Not required to finish, and not in v0.25.52: the queen lean sheet (a candidate
on this computer, a few fin pixels clipped) and a stronger swim for the pink
maomao and clown wrasse photo cutouts.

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
