# GLB sibling census — 2026-11-21

Named cheap follow-up from FISH-ART-02 ("a census of unused v2 siblings"): after
the raccoon orphan scare (manifest `studio.glb_live` pin answered it), enumerate
every GLB in `tools/fish-3d/build/gltf/` and classify it against the REAL
consumer laws, not filenames:

- **live** — matches a manifest `glb_live` pin or a SPECIES row through the
  `GLB` map (`main.js const GLB`);
- **film** — `BAKE_GLB` literal entries PLUS the fold law (`for keys of GLB:
  k.endsWith('_v2') -> BAKE_GLB[k]`), which makes every `_v2` file film-reachable;
- **ledger** — cited by `tools/webgl/lod_provenance.json` (C5 byte-identity law:
  these bytes must stay for the promoted-LOD provenance chain);
- **doc** — cited by DECISION-LOG / AUTONOMOUS / coord / pilot archive / sim
  evidence (historical negative sources; deleting them breaks re-verification);
- **ZERO** — cited by nothing.

Result: 50 GLBs, 570 MB. **30 are live/film/pin-consumed** (this includes all
twelve surviving `_v2` siblings — the fold law reaches every one of them).
**20 are non-consumed** (557 MB), classified:

| class | n | MB | files |
|---|---|---|---|
| ledger (KEEP, C5 law) | 4 | 139 | achilles_tang.preenvlaw, achilles_tang_webgl.preenvlaw, convict_tang.glb, convict_tang_webgl.glb |
| doc/pilot (KEEP, re-verification) | 14 | 381 | achilles_tang_headfix_c1/c3, achilles_tang_m1/uvfix, achilles_tang_webgl.undec, achilles_tang_webgl_uvfix, convict_tang_m1, humuhumu_webgl_noflip_test, moorish_idol.glb, ornate_butterfly.glb, spotfin_v24, yellow_tang_premorph_webgl, yellow_tang_snoutv1(_webgl) |
| **ZERO (prune candidates)** | 2 | 69 | **achilles_tang_headfix_c2.glb** (35 MB — c1/c3 kept; c2 lost the round), **convict_tang_webgl.undec.glb** (35 MB — the achilles undec sibling is cited, the convict one is not) |

Census method re-runnable from this repo state: parse SPECIES/GLB/BAKE_GLB +
fold law from `main.js`, `glb_live` from `fish_manifest.json`, ledger text,
doc grep by stem. No deletions performed — pruning is a human housekeeping call
(docs/APPROVALS.md row 13). Build dir stays git-ignored; the durable bytes of
record are `tools/fish-3d/models/` and `images/fish/` sheets.
