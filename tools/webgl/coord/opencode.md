# opencode journal (slot A lineage, canonical checkout session)

## 2026-11-08 — refactor completion + GLB decimation + witness probes

### What shipped (pushed `feat/webgl-live`)
- `986d1a8` + follow-ons: completed `main.js` integration of `createWater()`/`buildCorals()`; restored `CORAL_SCANS`/`normalizeCoral`/`loadCoralScans` with `coral.js` helpers.
- `4f7566f`,`f1de4de`,`066baab`: `tools/webgl/decimate_fish.py`; decimated WebGL GLBs (preserve `COLOR_0`/aFish) verified via Blender+GLTF+browser load.
  - `yellow_tang.glb` 34.8MB/993k → `yellow_tang_webgl.glb` 2.13MB/16k (tex 1536x1027) — shared by yellow/convict/achilles
  - `humuhumu.glb` 22.9MB/600k → `humuhumu_webgl.glb` 1.36MB/15k (tex 1024x508)
  - Live reload: 18 fish incl. tangs/humuhumu/spotfin, 87 reef heads, no console errors; `window.__dbg` showed tang `verts:16663,mapSize:[1536,1027]`.
- `4b904f9` (rebased): traced `KHR_materials_pbrSpecularGlossiness` warning to gitignored `tools/fish-3d/models/spotfin_butterflyfish_-_chaetodon_ocellatus.glb`; converted via `tools/webgl/convert_glb_pbr.py` (extensions now specular/ior). Reload console `[]`, spotfin in fleet.
- `61b0de1`,`924a2a8`: `tools/webgl/analyze_witness_seam.py` (+ width-fraction ridge metric).

### Witness evidence (`:8082` shots, `status 200`)
- `A-opencode-witness-1794197298.png`, `-p0`, `-p50` (1932x1862): no single-row bright bands; seam zone 55–80% `|d| max=0.009047 p95=0.005161`.
- `A-opencode-witness-shot1280x720-1794197542.png` (1600x900): 4 marginal bands, width fractions ~33–35% (localized runs, max run 24px in probe) — not a full-width seam; seam zone `max=0.010938 p95=0.007358`. Debug strips saved (`debug-band-row{643,689,728,788}-shot1280x720.png`).
- Heuristic only; human visual verdict still needed for shaft/seam/boldness (BOARD).

### Observations
- Browser network API listed some GLTF fetches as `state: failed, net::ERR_ABORTED` with `statusCode 200`, but `performance` entries showed full transfer sizes and fleet loaded correctly — treat as reporting quirk unless reproduced functionally.
- Did not touch qwen’s claimed extraction lane (`fish-shader/fish/particles/reef`, caustics/specular audit). Main.js changes were minimal/isolated (GLB URLs). Gitignored build artifacts (`*_webgl.glb`, converted spotfin) are local; reproducible via scripts.