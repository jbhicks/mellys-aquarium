# Phase-10 method proof — pilot results (2026-11-08, B-qwen)

**Claim tested:** the two-layer product (ROADMAP "Baked-art library
architecture") works end to end: the WebGL studio can *film* a fish, the
resulting art drops into the shipping channel's existing sheet format, and the
channel plays it with no code change and no RAM change.

**Verdict: PROVEN.** Numbers below; artifacts in this folder.

## The chain, step by measured step

| step | artifact | measurement |
|---|---|---|
| studio films the tang | 12 frames, 643×539 cell, straight alpha | all 12 frame hashes distinct; tail sweep moves silhouette coverage 114.5K→155.8K px (26%) |
| master film strip (library res) | `tang_master.png` | 7716×539, 1.83 MB PNG |
| channel-format 6-frame sheet (swap-in) | `yellow_tang_studio_{r,l}.png` | 660×92 cells 110 px — **geometrically identical to production art** (same TARGET_W, same frame count) |
| production sheet it replaces | `images/fish/yellow_tang_r.png` | studio 71.6 KB vs current 51.1 KB PNG (+40% detail, download-only), **decoded RAM identical** |
| 12-frame library sheet | `tang_studio12_{r,l}.png` | 1320×92, 139 KB |
| channel plays it | `sim_day.png` — brs-engine, channel v0.25.1, studio zip | boot log: `fish art: built yellow tang set=888KiB` (same 888 KiB as its production twin), `phase=day`, 13 fish, 0 art-load failures, 0 engine errors |

The channel's load contract (`fishFrames()` → `fw = width/nf`, `mirrorMode
"sheets"`) needed **zero changes** for the 6-frame swap. A 12-frame cycle needs
exactly one scalar (`fishFrames() 6 -> 12`); multi-cycle repertoire is a data
problem, not an engine problem — which was the risk the method proof existed
to retire.

## RAM and download budget (measured base)

- Current all-species swim art: **504 KB PNG**, decoded model **17.2 MB**
  (raw R+L + per-depth scaled bitmaps; `depthBuckets()` scales 1.22/0.76/0.54).
- Live-set ceiling seen in the sim log: `fishArtKiB` ≈ 2.7–4.3 MB (only a
  few sets resident at once) — the 480 MB free-RAM ceiling is 2 orders of
  magnitude away.
- A full studio library at 2 directions × 12 frames × master resolution, all
  species, extrapolates from the pilot's PNG byte-per-pixel ratios to
  **~10–20 MB download** — a comfortable first-run fetch, invisible against
  the 4 MB zip gate (skinny installer unaffected).

## Studio film mode — what it actually takes (learned this run)

1. The page's canvas is `alpha:false` — **film captures must render to an RGBA
   render target** (`samples=0` for readback; a `colorSpace='srgb'` RT poisoned
   the readback on this driver, so: render linear, sRGB-encode at bake time —
   `pilot_bake.py` does).
2. Hide the rig (sand/backdrop/reef/snow), `fog=null`, `background=null`;
   park the fish near the camera for capture res (tang: 5.8× production cell).
3. Phase must be pinned on **the fish's own** `uniforms.uPhase` —
   `window.setPhase(p)` defaults to fish 0, which is not the tang (silent
   identical frames; caught by the coverage probe).

## Caveats (honest ledger)

- The pilot was filmed **without the composer chain** (no GTAO/OutputPass;
  direct render, sRGB re-encode). Fidelity vs the live view is close but the
  formal film mode should render the composer passes into the RT.
- Fins' membrane flutter and caustic dapple are frozen at `uTime=0` in these
  frames; a library cycle should film at a live `uTime` (flutter visible in
  the strip = §18ad witness list applied to baked art).
- One cycle, one depth, one direction; turns/speed variants untouched (they
  already exist as separate production art — `turn_*.png`).
- brs-engine on desktop ≠ the stick (caustic-alpha caveat in DEVLOG stands);
  the next proof ring is on-device.

## Artifacts

`tang_master.png` · `yellow_tang_studio_{r,l}.png` · `tang_studio12_{r,l}.png`
· `tang_contact.png` (12 frames over checker — human review) · `sim_day.png`
(channel playing the studio art, brs-engine) · `pilot_bake.py` /
`make_pilot_zip.py` (the seed of the library baker).
