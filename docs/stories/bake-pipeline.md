# Bake pipeline stories

Goal: one reproducible path turns known source assets into reviewed production
art. A green export must always be traceable to the exact model, skin, shader,
configuration, and review evidence.

## BAKE-01 — One canonical transparent-RT bake path

**Priority/status:** M0 / SHIPPED 2026-11-19 (slices 1-3 + v1-parity law
completion; acceptance re-read measured, DECISION-LOG). Two notes: (a) the
canonical CLI is `pilot/film.py` as a DISPATCH surface (per-class args pass
through) - a single unified arg surface was deliberately not built, acceptance
prose doesn't require it; (b) the plant/creature driver-consolidation clause is
vacuous today (no plant/creature film driver exists - plants are sprites,
creatures await source art); it activates when that art class arrives.

### Current evidence

Canvas capture includes the opaque backdrop and is sensitive to live scene
state. It has produced boxes and wrong-model promotions. Transparent off-screen
RenderTarget capture is the proven path. The current tooling still contains a
production canvas script and multiple manually coordinated film/bake steps.

### Implementation shape

- Provide one canonical CLI accepting species/asset class, pose set, frame count,
  output tier, and candidate output directory.
- Keep isolated asset staging, but remove canvas auto-capture as a production
  route. All film goes through isolated transparent RT with explicit camera,
  lights, tone, alpha, and scene visibility.
- Consolidate swim/turn/plant/creature driver conventions; no orientation or
  lighting rule may exist in only one driver.
- Make candidate output the default. Promotion is a separate command that runs
  gates and records review evidence.
- Preserve useful older renderers as archived/reference tools, not alternative
  production paths.

### Acceptance

A fresh operator can generate one species or the fleet with one command, cannot
accidentally capture the water backdrop, and receives a nonzero failure before
promotion on stale assets, wrong cell counts, opaque boxes, holes, facing, or
loop errors. No live-tank state leaks into isolated frames.

## BAKE-02 — Provenance, reproducibility, and full-quality bake assets

**Priority/status:** M0 / acceptance re-read 2026-11-19 (DECISION-LOG): largely
served by shipped tooling (fish_manifest + lod ledger C5 gate + registry/negatives
hashes + photo-route 0-px repro). One residual OPEN clause named: the BAKE source
choice is enforced by the loader law (BAKE_GLB wins) and the ledger, NOT by a
byte-level gate proving which GLB bytes a film round consumed. BYTE GATE ADDED
2026-11-20: `pilot/bake_glb_provenance.py` (page resource-timing x
served-bytes sha256 x manifest cross-check) + fleet_film_run rows self-record
consumed-glb hashes; verified on yellow (lawful split recorded) + parrot +
moorish (manifest-equal). Residual clause CLOSED, DECISION-LOG 2026-11-20.

### Implementation shape

- Maintain full-quality bake assets separately from live WebGL LODs. Never film
  production art from a decimated asset merely because the studio loads it.
- Record source asset, prepared mask/skin, GLB, shader, driver, bake configuration,
  and output hashes in a manifest. Include canonical orientation and pivot data.
- Keep a deterministic scene seed and review camera. Random fleet/particle state
  must not change an isolated asset capture.
- Retain prior candidates and hashes for A/B without overwriting curated skins or
  unrelated WIP. Missing masks are generated in a temporary location and aligned
  before use.
- Store master negatives and review artifacts in an external build cache or
  release store; production assets link to their checksums.

### Acceptance

The same clean input set regenerates byte-equivalent art or any difference is
explained by the recorded toolchain. Gates always grade the file selected by the
current manifest. A full-quality bake cannot silently become a live-LOD bake.

## BAKE-03 — Asset storage hygiene and tooling consolidation

**Priority/status:** M0/M5 / SHIPPED 2026-11-20 (clause-by-clause, DECISION-LOG):
review artifacts gitignored + zero committed since the 11-19 slices; canonical
entry points shipped in BAKE-01 (film.py chain, check_all); forensic one-offs
archived to `pilot/archive/` with reactivation law; history never rewritten.

### Current evidence

Large master PNGs and GIFs have been committed repeatedly, and `tools/` contains
many one-off scripts. The problem is repository growth and discoverability, not
a need for destructive history rewriting.

### Implementation shape

- Ignore new intermediate masters/contact sheets/review GIFs and place them in a
  local artifact cache. Track only production assets and deliberately selected
  small references.
- Add a machine-readable artifact manifest and cleanup rules. Do not rewrite git
  history as part of routine asset hygiene.
- Consolidate active tooling by function only after canonical entry points exist.
  Move forensic scripts to an archive with documentation; do not break existing
  gate imports through an uncoordinated mass move.
- Update documentation and ignore rules in the same change as the tooling move.

### Acceptance

Routine bakes add no intermediate masters/GIFs to git, active commands are
discoverable, existing gates run from their documented entry points, and the
repository history is untouched.

## BAKE-04 — Generalized visual regression gates and review rig

**Priority/status:** M0/M5 / Done (runner); expand as defects are found.

### Implementation shape

- Maintain pipeline-order gates: source identity → topology/anatomy → axis/fin
  attributes → sheet facing/gait → alpha/holes/clipping/fill → tone → tank render
  → zip identity → simulator/device.
- Every newly discovered defect becomes a reusable class-level test. Avoid
  species-specific thresholds unless grounded in anatomy and calibrated controls.
- Add multi-angle turntables, per-species UV/part overlays, fixed-phase A/B,
  loop/transition strips, and full-scene composites.
- Validate the instrument before convicting art. A mask derived from the same
  luminance/alpha feature being graded is not independent evidence.
- Keep machine gates and visual review separate. A technically well-formed empty,
  backward, or unnatural fish must not be called green.
- **Provide a single blocking pre-flight runner (`tools/check_all.py`):**
  Chain `preflight.py`, `fish_gate.py --photo`, `turn2_check.py`, `caustics_gate.py`,
  `floor_gate.py`, `package.py`, and `brs-node` into one blocking CLI command so
  no gate can be bypassed or forgotten before review or hardware deployment.
- **Standing fleet legend (owner of this gate, added 2026-11-22):** after any
  fish model, skin, orientation, material, shader, or scenery change, generate
  a labeled contact sheet from the CURRENT production bytes — one representative
  cruise frame per catalog species, same frame/phase, neutral background,
  aspect-preserving display boxes, accurate labels — plus motion strips/GIFs and
  a comparison against source photos and the previous legend. Include a
  quarter-yaw eye-read crop when a face/eye changes (FISH-ART-07). A single
  still is necessary, not sufficient. This is the law `DECISION-LOG.md`
  2026-11-21 refers to as "the standing legend law"; this clause is its home.

### Acceptance

The suite catches historical classes including wrong model, open shell, zero
fin attributes, reversed wave, wrong facing, boxes, holes, edge clipping,
mirror-order reversal, loop/turn pops, and lighting/channel collapse. Controls
fail when intentionally broken, and review artifacts identify current bytes.
A fish/reef change without a current-bytes legend and motion evidence is not
reviewable; head, eye, and mouth must read as anatomy at broadside and nose-on
yaw, not merely pass the machine stages.


## BAKE-05 — Single-source species metadata & pilot script hygiene

**Priority/status:** M5 / Done (2026-11-27) — dimensions single-sourced (Half-1),
pilot archive hygiene closed (`fdea4b4`, 4 archived, 13 kept), and behavioral
metadata emit complete (Half-2, Batches 15-17): all 23 catalog species emitted
into `source/fish_catalog.brs` from `tools/fish-3d/fish_manifest.json` under the
C9 drift gate in `tools/webgl/pilot/manifest_check.py`.

### Goal

Every species property lives in one canonical manifest instead of three manual
tables, and `tools/webgl/pilot/` cleanly separates production gates from
historical one-off probes.

### Current evidence

- `source/fish_art_table.brs` is cleanly generated from
  `tools/fish-3d/fish_manifest.json` (`fw`, `fh`), but species config is still
  duplicated across [`tools/fish-3d/fish_cfg.py`](../../tools/fish-3d/fish_cfg.py)
  (models/sources/thickness/grid), [`tools/webgl/main.js`](../../tools/webgl/main.js)
  (`SPECIES`, `GLB`, `BAKE_GLB`), and [`source/fish_catalog.brs`](../../source/fish_catalog.brs)
  (`fishCatalog()` weights, speeds, traits, depth bands).
- [`tools/webgl/pilot/`](../../tools/webgl/pilot/) holds 170 `.py`/`.js` scripts,
  mixing active `check_all.py` gates (`fish_gate.py`, `turn2_check.py`,
  `identity_mark_check.py`, `v1_parity_check.py`, `manifest_check.py`) with
  ~160 one-off probe/fix scripts.

### Implementation shape

- Extend `fish_manifest.json` + `manifest_emit.py` to emit the shared studio
  (`main.js`) and bake (`fish_cfg.py`) lookup tables, and validate consistency
  against `fishCatalog()` in `manifest_check.py`.
- Move retired one-off diagnostic scripts out of the active `pilot/` root into
  `pilot/archive/`, keeping only production gates, active studio runners, and
  shared helpers in the top-level directory.

### Dependencies

- [FISH-ART-01](fish-anatomy-and-art.md#fish-art-01--canonical-asset-manifest-and-orientation),
  [BAKE-04](#bake-04--generalized-visual-regression-gates-and-review-rig).

### Regression coverage

- `python tools/check_all.py` passes with zero broken imports or missing gate
  paths after archiving probes and emitting manifest-driven tables.

### Acceptance

Adding or modifying a species updates one manifest and regenerates downstream
tables without manual synchronization across Python, JS, and BrightScript.
`tools/webgl/pilot/` top-level contains only active gates and tooling.

### Half-1: dimensions single-sourced (2026-11-24)

`manifest_emit.py` now emits **three** targets from one source, and
`manifest_check.py` C8 re-derives all of them and fails on drift (same
regeneration law C6 already used for the BrightScript table):

| target | content | source of the values |
|---|---|---|
| `source/fish_art_table.brs` | `fw`/`fh` per device stem (23 rows) | manifest `cell` (= shipped PNG bytes) |
| `tools/fish-photo/swim.py` → `FRAME` | 25 entries: 24 fish + `runtime_special` + `visitors` | manifest `cell`; `visitors`/`runtime_special` cells now recorded in the manifest |
| `tools/fish-render/make_sheets.py` → `TARGET_W` | 24 widths (fish + `runtime_special`; no visitor) | manifest `cell[0]` |

Each file carries one `BEGIN/END GENERATED` marker region; everything outside it
(all provenance prose) stays hand-written. The emitter writes text only (it never
imports the heavy bake modules) and is idempotent — verified by two further
`--write` runs leaving all three files byte-identical.

**What this fixed (measured, before -> after, 12 stale `FRAME` entries):**
achilles_tang (110,79)->(110,61), convict_tang (100,71)->(100,49),
garibaldi_damselfish (110,85)->(110,80), green_chromis (80,48)->(80,47),
hawaiian_sergeant (100,72)->(100,45), humuhumu (115,66)->(115,63),
mandarin_fish (80,50)->(80,57), pacific_blue_tang (110,80)->(110,62),
queen_angelfish (120,95)->(120,76), saddle_wrasse (130,45)->(130,46),
yellow_tang (110,79)->(110,78), cleaner_wrasse (52,17)->(100,31). Eleven were
v0.9.0-era heights left behind by later re-cuts; the cleaner value was the
v0.21.0-era mismatch `coord/BOARD.md:214` already records as healed. `FRAME` is a
**bake-time** table, so no shipped pixel moved — what this removes is the class
where the next re-film resizes a shipped fish off an obsolete note.

`whitetip` (350,120) is the one entry with **no shipped bytes** (rare visitor,
never a catalog species): it is now carried as `visitors.cell` in the manifest
and round-trips from there, so "generated from bytes" could not silently drop it.

**Verification that the law is real, not decorative** (all four convicted, exit
1, naming the stem; clean tree exits 0): a drifted `FRAME` value, a deleted stem,
a stem present in `FRAME` but in no manifest section, and a `TARGET_W` width
drift. Direction-of-truth was tested the other way too: pointing
`manifest_build`'s output at a fake `spotfin` cell [123,45] made the emitter
**abort** (`emit: spotfin manifest cell [123, 45] != sheet bytes 2400x73`)
rather than propagate a lie — the manifest is itself chained to the PNG bytes.

**Why JS and `fish_cfg.py` were NOT emitted (measured, not assumed):**
`tools/webgl/main.js` `SPECIES` holds no pixel dimensions at all — only studio
units (`len`, `speed`, `band`, `z`, `graze`, `bob`) — and `manifest_build.py:60`
already *parses* `main.js` as an input, so writing it back from its own
derivative is circular. `tools/fish-3d/fish_cfg.py` holds sculpt parameters plus
`_v2` sculpt-era cells (a *bake-resolution* input read by `t01c1_export.py`, an
active arc); for every shipped stem its cell **width already equals** the
manifest width (verified, 0 drift), and its heights are sculpt-era by design.
`tools/fish-render/species.py` is live (imported by `render.py`,
`make_sheets.py`, `fleet_film_run.py`) and holds procedural pattern data, not
dimensions — the "legacy/unused" assumption was wrong.

### Half-2: Behavioral metadata emit (2026-11-27, Batches 15-17)

The behavioral metadata for all **23 catalog species** is now authoritatively
owned by `tools/fish-3d/fish_manifest.json` under each species' `behavior` block
(`name`, `file`, `group`, `speed`, `weight`, and optional `night`, `terr`, `bottom`).
`tools/webgl/pilot/manifest_emit.py --write` generates the entry-opening line for
each species in `source/fish_catalog.brs` between `BEGIN GENERATED` and
`END GENERATED` markers, while hand-authored line 2 traits (`size`, `threat`,
`dash`, `prey`, `aggr`, `bold`, `school`, `band`, `curious`, `diet`) remain untouched.

- **Cleaner wrasse boundary strictly preserved**: `cleaner_wrasse` remains classified
  as `runtime_special` in `fish_manifest.json` and is loaded directly in
  `source/fish_behavior.brs`. It is strictly excluded from `source/fish_catalog.brs`
  (asserted by Law C7 in `cleaner_behavior_test.py`).
- **Drift Gate C9**: `tools/webgl/pilot/manifest_check.py` validates that on-disk
  `source/fish_catalog.brs` entries exactly match `fish_manifest.json` behavior
  records across all 23 species. Any manual drift or unsynchronized edit fails C9.
- **Idempotence & Check Mode**: `manifest_emit.py --check` ensures all four generated
  targets (`fish_art_table.brs`, `fish_catalog.brs`, `swim.py`, `make_sheets.py`)
  are byte-current without modifying files.
