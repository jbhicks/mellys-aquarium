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

**Priority/status:** M5 / In progress — half-2 (pilot archive hygiene) shipped
2026-11-24 (`fdea4b4`: 155 active scripts kept by reference/recency/import
closure, 15 retired probes moved to `pilot/archive/` with `BROKEN-PATHS.txt`,
7 zero-ref gate-named scripts flagged for audit); half-1 (single-source metadata
emit across Python, JS, and BrightScript) is Ready.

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
