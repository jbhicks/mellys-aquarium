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

**v0.25.31 is DEPLOYED + WITNESSED on Melly's Roku (2026-11-22, standing
deploy order APPROVALS row 21):** package sha `6da53421…`, identity MATCH,
runtime `<screensaver> id=dev v0.25.31: Aquarium` RUNNING. Contents since
v0.25.30: REEF-06c corrected reef wall (hero boulder, de-cloned right wall,
landed corals — gates re-pinned honestly, §REEF-06d), FA07-R3 queen yaw cap,
pink maomao as the 24th species. `check_all --deploy` 14/14 green. The
historical baseline paragraph below is kept for lineage.

v0.25.25 and v0.25.26 healed two measured fish defects: the puffer's fin yellow
was being destroyed in the bake (21.4% soft yellow in the studio render down to
10.1% in the shipped cell) and now ships at a 120 px cell with 0.82 retention
against a 0.75 floor; the cleaner wrasse shipped at a 19 px body height against
a 45 px fleet minimum and now reads at 100x31, with its turn sheet finally
matching its swim cell after six releases of mismatch. The transparent 24-frame swim pipeline,
shared art sets, lazy turn art, and approximately 60 fps presentation are
proven. Yellow tang and stripebelly puffer have five-pose curved turn art; the
v0.25.14 pre-reversal pivot correction and generalized exit/pacing gate closed
the tang's repeated-turn loop. Both large visitors are disabled. Fish integrity,
photo-pigment, turn-art, and pacing gates are green, with natural puffer and
daytime device arc coverage still explicitly incomplete.

v0.25.15 replaced the sand's wire-net caustics with gated, soft moving dapple.
v0.25.16 corrected the static sand/reef shelf, near-floor overexposure, and
contact anchoring; `floor_gate.py` now supplies absolute release laws. Current
work is replacing conspicuous procedural hero objects one at a time with
reviewed scan-based sprites: v0.25.17 shipped the central brain coral, and a
single Pavona plate-coral replacement is in the v18 source baseline. Vegetation
v19 added restrained per-instance plant timing; v0.25.20 gave the cleaner
wrasse reef excursions plus an occasional second cleaner, with zero added art
memory. v0.25.21–v0.25.23 corrected the tang family head geometry against each
species' own reference photo (yellow, convict and Achilles tangs now PASS the
profile gate at 12/13 fleet species), re-filmed the affected legacy turn art,
and added permanent laws for turn-sheet parity with the swim sheet and for bake
provenance so a stale-negative re-film can never ship silently. v0.25.24 replaced
the spotfin's washed-out reference with a level, correctly pigmented CC BY
individual and proved the tang family is reproducible from the committed
pipeline via per-species studio models. Broader rock, coral, and vegetation
coherence follows only where source evidence justifies it; this is not a
renderer redesign.

The active defect list and implementation detail live in linked stories rather
than in this document. Historical phase notes, reverse-engineering results, and
the original architectural review are preserved in
[ROADMAP-ARCHIVE.md](ROADMAP-ARCHIVE.md); the narrative history is in
[DEVLOG.md](DEVLOG.md).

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

M5 work can begin incrementally whenever it removes risk from an earlier
milestone; it is not permission for a big-bang rewrite.

## Historical operational priorities (2026-11-15 review — superseded)

**Live priorities:** [stories/README.md](stories/README.md) holds the single
dated priority table (2026-11-22 re-read); the human-decision queue is
[APPROVALS.md](APPROVALS.md). This section is history — item 1 below (the
`feat/fish-integrity-milestone` merge) shipped 2026-11-19.

Identified during the mid-November architecture review to resolve current
blockers and operational debt:

1. **Merge `feat/fish-integrity-milestone` to `main` (`--ff-only`) [P0]:**
   With `fish_gate --photo` ALL GREEN across the fleet and `v0.25.26` witnessed
   on hardware (59.8 fps), merge the 50 accumulated commits back to `main` to
   eliminate integration divergence.
2. **Deterministic scene generation (`build_scene.py`) [P0] — DONE at the pixel level (2026-11-15):**
   Measured: two consecutive builds are identical (`out/mid_reef.png` sha
   `7de5573f…`), and **build + `floor_fix.f1_tail` = 0 changed pixels, max delta 0**
   vs the shipped `mid_reef` (`16da1685…`); PNG bytes differ only by the
   zlib/PIL encoder. The earlier 0.949% “cut-out” diff was the raw 183-row
   build compared against the tailed 191-row shipped file (bbox rows 169–182 =
   the F1 tail band), not the cut-outs. Proof:
   `tools/fish-render/scenery/determinism_check.py` (exit 0, of its day) and the corrected
   `RESCENE-PROCEDURE.md` — retired 2026-11-23: once the shipped layers became 3D-composed
   (REEF-06), identity is proven at the bake slice (x2-md5) plus the promotion md5
   anchors (mid_reef `717be515`, sand_floor `4cf87f02` (RE-promoted 2026-11-24, VERIFY-10 raking grain; prior anchor 43f7f95d)).
   **`v0.25.27` (lobe coral) is unblocked.**
   *(Tracked in [Reef and water](stories/reef-and-water.md) — REEF-02)*
3. **Direct-2D cutouts for deep-bodied species (Spotfin balloon defect) [P1]:**
   Retire procedural photo-lofts (`loft_body.py`) for deep-bodied/disc species.
   Inflating a side silhouette via column distance-fields creates hollow balloon
   distortions on high-aspect fish. Implement spotfin and colorful additions
   (chromis, pyramid butterfly) via segmented direct-2D cutouts or authentic 3D sculpts.
   **Status 2026-11-15:** reference audit + first cutout + first swim sheet
   candidate + matching turn sheet built — `docs/stories/direct-2d-audit.md`;
   spotfin cutout 731×493, fill 0.687, IoU 0.841; sheet 2400×71, 24 distinct
   cells, L/R mirror 24/24, fill 0.683–0.704, sheet-space holes dust 0 (clean
   26/26), zip-art 56/0/0. Turn sheet 3 cells 28/58/85°, widths 79/47/20,
   byte-exact mirror, no edge/holes, tone 0.965/0.938/0.923; `fish_gate
   --photo` exit 0 on the final pair. The audit corrects non-Hawaiian/
   misidentified palette candidates before sourcing. Not promoted.

   **Second candidate (2026-11-15):** the first **Hawaiian-endemic** reference is
   adopted — milletseed butterflyfish *Chaetodon miliaris* (Commons, Thomas
   Irvine, CC BY 4.0; lineage in `tools/fish-photo/REFERENCES.md`). Cutout
   1459×887 fill 0.693, 0 holes, no edge contact, core saturation 0.693 (vivid);
   sheets in the raccoon's 105×85 cell: 24 distinct swim cells, mirror 24/24,
   fill 0.679–0.714; turn 84/50/22 px, tone 0.967/0.942/0.934. Gates: pigment
   PASS (head-dark keep 100%, ncc 0.96), landmarks PASS, clean sheets 2/2,
   holes 0; `topology` SKIP (no GLB) and `tank` N/A (no studio capture) — the
   two stages that structurally cannot run for a direct-2D species. Not
   promoted.

   **Sergeant reference BLOCKED (2026-11-15):** Hawaiian sergeant *Abudefduf
   abdominalis* (the audit's replacement for the non-Hawaiian *A. vaigiensis*)
   was surveyed across 6 Commons candidates; none passes the acceptance law.
   Best specimen (`122817737`, jeyre, CC BY 4.0) keys the coral wall behind the
   fish **opaque** — fill 0.596, 925 holes, and a fringe plainly visible at the
   90×70 cell. `--transl` 0/1, trust-core alpha clean-up and morphological
   opening (r 2–9) were all measured and do not remove it (0% of the fringe is
   soft alpha; opening retains 98.8–99.9%). The other candidates are washed-out
   low-res (600 px), dark cyan low-res, or a habitat frame that does not
   separate. Recorded, not silently skipped; see `docs/stories/direct-2d-audit.md`
   and `evidence/direct2d/REJECTED_reference.png`. Alternatives: an open-water
   individual, an explicit manual mask, or the next audited species (Hawaiian
   green chromis).
   *(Tracked in [Fish art](stories/fish-anatomy-and-art.md) — FISH-ART-05 / [Palette](stories/fleet-palette-and-species.md))*

   **Pyramid butterflyfish candidate (2026-11-16):** taxon corrected
   (*Chaetodon auriga* → *Hemitaurichthys polylepis*); reference adopted
   (Commons, Rickard Zerpe, CC BY 2.0; the Hawaiian PMNM frames are schools that
   cannot be isolated, recorded as fallback). Cutout 1158×775, fill 0.724, no
   edge contact. Sheets in the raccoon's 105×85 cell: 24 distinct swim cells,
   mirror 24/24, fill 0.721–0.749; turn 83/50/22 px, tone 0.965/0.936/0.914.
   Gates: pigment PASS (head-dark 0.252 vs 0.280, keep 111%, ncc 0.89),
   landmarks PASS, clean sheets 2/2; `topology` SKIP and `tank` N/A as for every
   direct-2D species. The `photo` tone row reports "washed" with a fitted
   g = 16.68 and excluded ends — **void** for a near-black studio reference;
   cutout→sheet luma 153.5→153.0 (−0.3%) is the meaningful check. Not promoted.

   **Photo-tone VOID law (2026-11-16):** the studio-reference limitation above is
   fixed. `fish_photo_fidelity.cutout_fidelity` compares a sheet against the keyed
   cutout it was baked from; inside **g 0.85–1.10 / median 0.95–1.05** the level
   and ends verdicts print `LEVEL VERDICT VOID` with the measured numbers instead
   of calling a faithful sheet washed. Measured: spotfin 0.942/1.006,
   milletseed 0.909/0.992, pyramid 0.932/1.019. The new
   `pilot/photo_cutout_control.py` (wired into `check_all` quick) proves the rule
   can still fail — a sprite doctored to gamma 0.60 / 1.60 lands outside the band.
   The 13 shipped species rows are byte-identical before and after.
4. **Unified pre-flight blocking runner (`tools/check_all.py`) [P1] — DONE (2026-11-15):**
   `python tools/check_all.py` runs preflight + caustics + floor + studio asset
   audit + zip-art (quick, measured 5/5 PASS, exit 0); `--full` adds
   `fish_gate --photo`, `turn2_check`, `identity_mark_check`, `v1_parity_check`,
   `package.py` twice (byte-identical) and `brs-node` (reported N/A for a
   screensaver-only build, no Main). One command now blocks on any failure.
   *(Tracked in [Bake pipeline](stories/bake-pipeline.md) — BAKE-04 / [Runtime](stories/roku-runtime.md) — ROKU-01)*
5. **BrightScript file modularization [P2]:**
   Revive and complete the extractions from `wip/2d-catalog-refactor`: break out
   `source/fish_catalog.brs`, `source/fish_behavior.brs`, `source/environment.brs`,
   and `source/diagnostics.brs` to tame the 4,408-line `source/main.brs`.
   **Status 2026-11-15:** all four planned extractions landed — `fish_catalog.brs`
   (12 functions), `diagnostics.brs` (5), `environment.brs` (24),
   `fish_behavior.brs` (43: boids, turn state machine, cleaner/feeding,
   territory/hide, visitors, octopus, puff). `main.brs` **4624 → 2085**.
   `package.py` twice byte-identical, the zip carries all files, `brs-node`
   compiles, `check_all` quick 5/5. Runtime behavior comparison
   (boids/turn/cleaner/territory/visitor/octo) requires the device witness;
   pending. No behavior was intentionally changed.
   *(Tracked in [Roku runtime](stories/roku-runtime.md) — ROKU-02)*
6. **Hardware observation workflow on Roku OS 16 [P2]:**
   Streamline testing for standalone screensaver builds (which declare no `Main`
   and cannot be launched via ECP `POST /launch/dev`) using bounded `--witness`
   polling and documented manual activation without power-cycling the stick.
   *(Tracked in [Roku runtime](stories/roku-runtime.md) — ROKU-04)*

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
