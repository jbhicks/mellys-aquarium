# Task C plan (2026-11-15, PLAN ONLY - no production edits until orchestrator approves)

## Chosen hero: the FOREGROUND LOBE CORAL (mid_reef cluster A), not the finger cluster

Scan inventory reality (all licensed scans probed through the bake rig, not assumed):

| scan (license) | probe verdict | fit for finger cluster? | fit for lobes? |
|---|---|---|---|
| Staghorn, RISD CC-BY | single DIAGONAL WHIP with a brown mounting plug at the base; identical stick at every yaw (12-frame survey) | NO - silhouette wrong (the finger cluster is an upright 15-stem fan). This is why the studio reef never used it. | no |
| Coral Reef Outcrop, Ben M. Ritt CC-BY | teal speckled flat slab, texture badly corrupted | no | no |
| Soft Coral Set, Kanna-Nakajima CC-BY | atlas grid of ~20 tiny vivid colonies on a plane | not alone (could be segmented later) | small pieces only |
| **Coral, CaptainObvious CC-BY** (same author as the promoted pavona plate) | **two warm tan lobed massive-coral mounds on a natural rubble-crust base, photo quality equals brain/pavona** | - | **YES - anatomically the same class as the procedural lobes** |

The two big mid_reef procedural lobe clusters (E.lobe_coral 150x90 @ screen 30,590 and
170x95 @ 185,520) are the "plastic lobes"; the CaptainObvious Coral is the one existing
scan that is genuinely the same animal. Proposal: replace the **cluster-A lobe
(185,520, the bigger one)** first; the left pillow and the finger cluster stay for later
rounds (finger cluster needs a new scan or a segmented composite - orchestrator call).

## Candidate evidence (measured, from current production bytes + the exact bake law)

- Rig: `tools/webgl/pilot/hero_bake_rig.html` (new, tracked): documented brain/pavona bake
  rig rebuilt standalone (vendor three, ACES 1.05, sRGB, alpha, normalizeCoral math,
  current main.js bake lights L992-1001; POSTs base64 PNG to the shot server).
- 360-degree survey, 170-display-px wide, exact hero law (gain 3.0 sat 1.5 + AO 10/0.70 +
  contact fog T=exp(-0.32*[1.6,1,.75])) vs the replaced object measured from shipped
  `images/scenery/mid_reef.png`:
  - TARGET lobes (shipped, fogged): luma p5/p50/p95 **74.0/102.5/139.1, mean 104.0, sat p50 0.153**
  - yaw 000: 25.7/77.6/215.0 mean 99.7 tone-err 149 (unclipped)
  - **yaw 030: 25.7/87.5/216.6 mean 105.1 tone-err 141 (best)**
  - yaw 330: 27.1/65.0/211.4 mean 89.9 tone-err 157
  - yaws 060/090/270/300 canvas-clipped at dist 6 - re-shoot at dist 7+ before final choice
  - yaws 120-240: silhouette 0 or near - the scan's back side is the capture void.
- Reading: means land within ~1 luma of the target (law working); the wide p5/p95 spread
  is the captured relief (deep ambient occlusion between lobes + sunlit crust) - exactly
  what the brain/plate heroes brought and what the clarity+smooth_cut+AO terms exist for.
- Visual A/B mock (graded+fogged candidate composited over the old footprint in the
  shipped layer art): `%TEMP%\opencode\stage3\scenery\mock_corallobe_coralco-y030.png`
  (+ `old_lobes_crop.png` before-state; yaw contact sheets `tools/webgl/shots/coralco-y*.png`).
  Reads as real against the pavona plate neighbour, natural contact pose, correct palette.

## If approved, the execution batch follows the brain/plate discipline exactly

1. Canonical crop: dist re-survey (6-8 yaws at dist 7, 460css@SS4), choose yaw by the tone
   law + eye; crop at silhouette bbox; `sources/coral_lobe_hero.png` + `.meta.json` sidecar
   (GLB sha256, license, full rig params, bbox_crop, probe_stats) - stale-row law.
2. `reef_photo.HEROES['coral_lobe_hero']`: layer='mid_reef', width/draw_rows/cx/bottom from
   the measured replaced footprint (asset x150-320, contact row ~152), fog 0.32, shadow 0,
   smooth_cut/ao per law; `build_scene.py` cluster A gets the transparent `E.Elem`
   placeholder + post-render bake call next to brain/plate; env lever `REEF_LOBE` (default on).
3. Floor law honored: a FULL rebuild re-derives sand_floor -> do the hero-bake-onto-reviewed-
   layer promotion path used for pavona (hero mid_reef + pinned sand bytes), fresh
   floor_gate + caustic gate review on the new mid_reef sha; no byte-identical-floor claim.
4. Containment: keep top >= the layer content box (candidate at w170 is taller than the old
   lobe - size to w ~140-170 during bake so the top stays inside; verify no collision with
   the cauliflower at 335,540 or the sponges/urchin).
5. Tone/contact parity: post-fog stats vs the measured target above (accept brain-era scale
   deltas like pavona's 59/78/137 vs 42/81/117); sim A/B at actual size (z 15, no scaling).
6. Witness: contact sheet of the new mid_reef at full size, old-vs-new side-by-side, and a
   fish-free tank frame; legend law not triggered (scenery, not fish).

## Limu repetition fix (same batch, zero bitmap memory)

Measured: `images/scenery/manifest.json` ships limu_b (76x101, 16f, 491 KiB decoded) on 3
behind_mid instances at near-equal size/height - the eye reads the triple. Runtime sprites
are 1:1 roRegion draws (main.brs L1396-1399, L1480): NO scale/flip exists without a new
bitmap, so variation must come from the free axes:

- **Sprite-kind rebalance (manifest-only):** limu_a (111x151, already resident for the
  front-mid instance) doubles as one of the behind_mid instances -> 2x limu_a + 2x limu_b
  instead of 3x limu_b + 1x limu_a. Adds 0 bytes (both sheets already loaded).
- **Gait identity (tiny main.brs change, reversible):** add optional per-instance "stride"
  (coprime frame step, e.g. 3 or 5 of 16) and "dir" (-1 plays the seamless surge loop
  backwards = surge from the other side) to `swayRate/swayPhase` kin - index math only
  (L1727), defaults exact legacy (stride 1, dir 1), no new pixels.
- **Placement decorrelation:** stagger the four limu x/y/slot so none share a height line
  (currently 461/457/544) and let the reef rocks occlude partial widths - manifest-only.

All three together break the "same sprite 3-4x" read at zero decoded-byte cost
(cleaner KiB law unaffected; manifest re-check via zip_verify_art).
