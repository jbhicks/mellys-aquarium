# Moorish Idol t04 — early proof: REJECTED / STOPPED (2026-11-27)

Lane: FISH-ART-05 separate-fin geometry, moorish idol, t04 multi-part watertight
recipe adapted from the archived Achilles t04 recipe (`../achilles_t04/`).
Outcome: candidate built and gates-green, but two visible defects remain after
the one permitted correction iteration → **FAIL-STOP; no active candidate**.
No production art, manifest, fish.js, or runtime was changed; no VERIFY item
was opened for this lane.

## Candidate GLB identity

- `tools/fish-3d/build/gltf/moorish_idol_t04.glb` — md5
  `5bf2b13a7a005bc69647de93d5eeb2047cd1` (byte-deterministic across rebuilds),
  1,772,932 B, 1 mesh, 8,390 verts / 8,458 faces (16,756 tris).
- Frame: nose +Z, up +Y, L = 1.0 (family/loft convention, matches live v3).
- Embedded skin md5 `92b53081e7399647de93d5eeb2047cd1` = byte-exact
  `tools/fish-3d/build/skins/moorish_idol_v2_skin.png` (aligned geometry/skin
  input per orchestrator ruling; the v3 embedded texture is tone-reference only —
  its frame does not match the v2 loft mask).
- COLOR_0 = (fin flag, s), same law as v3. UV law top-origin, snapped ≥2 px
  inside the opaque mask; GLB re-read 100 % inside mask at ≥2 px depth.

## Topology gate (PASS, exit 0)

`tools/webgl/pilot/fish_topology_probe.py --glb moorish_idol_t04.glb`:
tris 16,756; trunk tris 14,494; thick-rays 61 % in / 1 % odd-parity;
(context: vert 28 % odd, boundary 1 %); diffuse median lum 100; COLOR_0 red
range 0.000..1.000. Build self-check: boundary edges 0, nonmanifold 0,
fin verts 13.2 %. (Bare-stem `--glb` arg exits 1 for any file — pre-existing
probe CLI quirk, same on achilles_tang_t04.)

## Defect verdict (final polished frames)

- **Dorsal-start horn: RESOLVED** — deeper fin-tube embedment polish made the
  nape read as a smooth tall dorsal + long trailing streamer.
- **Belly sliver: REMAINS** — a black wedge mid-ventrum (anal-blade region)
  reads as a hole in side and 3/4 views.
- **Pectoral dark spike: REMAINS** — the blade pokes below the flank silhouette
  and its UV box (u 0.545–0.62, v 0.50 ± 0.11) samples a dark band off the
  translucent-fan texels, reading as a black spike.
- One-correction cap consumed by the embedment polish; per protocol the lane
  stops here rather than continuing heuristic tuning.

## Evidence (`tools/webgl/shots/MOORISH_T04_EARLY/`, git-ignored)

`MOORISH_T04_headon_ab.png`, `MOORISH_T04_34_ab.png`,
`MOORISH_T04_side_finmask.png`, `topology_probe.txt`, `prep_report.json`,
`build_checks.json`.

## Script set (this dir)

`prep_t04.py` → `build_t04.py` → `render_t04.py` → `composite_t04.py`
(prep/build need repo `.venv` python / `/usr/bin/blender`; see headers).
Derived tables live in `/tmp/opencode/moorish-t04/t04_pre.npz`.

## Alternatives for a next round (pick one; no blind re-tuning)

1. Tuck the pectoral blades inside the flank silhouette and re-point their UV
   box at the translucent-fan texels (~u 0.57–0.64, v 0.55–0.70).
2. Fold the pectorals into the trunk (drop the separate blades at candidate stage).
3. Widen the anal blade to cover the ventral seam — or reject: accept the sliver
   as an anatomical dark anal edge (needs orchestrator eye on the review hub).

The Achilles t04 lane remains the open REGISTERED candidate (`VERIFY-23`);
this rejection does not affect it.
