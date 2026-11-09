# Baked-art library — format & architecture (DRAFT v0, 2026-11-08)

Status: method proven by the Phase-10 pilot (`tools/webgl/pilot/REPORT.md`):
studio-captured frames, zero-format-change swap, channel plays them in the
simulator. This doc drafts the library that pilot implies. Decided context:
ROADMAP "Baked-art library architecture", DEVLOG §18ae (skinny installer,
RAM-is-the-budget, two layers).

## 1. What gets stored

Two classes of asset, one library:

- **Film masters** — the studio's output, canonical and regenerable: one PNG
  strip per (species, direction, cycle, frame-count), capture resolution
  (~5–6× the runtime cell), straight RGBA, sRGB.
  `library/film/<species>_<dir>_c<cycle>.png`
- **Runtime art** — what the channel actually decodes today: the same strips
  downscaled to product cell size (the pilot's `yellow_tang_studio_*.png`),
  pre-mirrored `_l`, plus `turn_*` strips. The channel keeps baking its
  per-depth bitmaps at load (`artJobStep` unchanged in kind).

The zip ships runtime art only if small; masters stay server-side, or ship as
a "quality tier" download. Masters are never loaded on-device — they exist so
a library can be *re-derived* for another resolution without re-filming (the
GLBs stay in the studio; masters are the film negatives).

## 2. Library layout on storage

```
ext1:/aquarium/library/
  manifest.json
  film/<species>_<dir>_<cycle>.png          (optional quality tier)
  runtime/<species>_<dir>.png              (12f strips, product cell)
  runtime/turn_<species>_<dir>.png
  scenery/<...>.png                        (existing baked scene art moves too)
```

`manifest.json`: schema version; per species: file key, `frames`, `cycles[]`
(each with `speed`, `mood` tags), directions, sha256 per file, `decodedKiB`;
plus library totals. The channel treats a checksum mismatch as "this species
falls back to built-in", never as fatal — mirrors the existing
`artJobStep` FAILED path.

## 3. Channel changes (measured to be small)

1. `fishFrames()` — per-species from manifest (pilot proved a constant 12
   already runs).
2. `artJobStep` — base path resolution `pkg:` → `ext1:` when the library is
   installed (the loader already re-runs per species; one path call).
3. Behavior — `animPh` chooses (cycle, frame) instead of (frame): cycle picked
   by mood/speed state the code already tracks (`cruise/dash/graze`, bucket,
   light level). This is the "repertoire grows, puppeteer stays" line from
   §18ae; no new state machine.
4. Frame rate — `fish.fps` may rise 6→12 beats/cycle; play speed derives from
   existing per-bucket speed × `fps` knob (see the sway-sheet manifest code,
   same pattern).

## 4. Downloader

- First run: `roUrlTransfer` (async) `library.json` → sizes → progress UI over
  the existing "warming up" screen; per-file sha256; resume by skipping
  checksummed files. Built-in `pkg:/` art stays a lean 6-frame set so the
  channel is never broken offline (already the law per §18ae).
- Store gate math: installer = current zip minus art replaced by fallback set
  (measured: all fish swim art is 504 KB; a studio library extrapolates to
  ~10–20 MB — download, not zip; cert criterion 3.7 untouched).
- A `visitors`/`sway`/`plants` set rides in the same manifest.

## 5. Studio film mode (the branch's side of the contract)

Formalize what the pilot improvised and the art-quality round measured
(see REPORT §"film mode" + §"Art-quality round"). The proven recipe: render
scene-minus-rig to an RGBA RT (`samples=0`, linear readback) at **2x final
master resolution**; hide fog/background; stage the fish **~24deg oblique**
(the lateral wave must project into the image - broadside films look static);
set **`uAmp` to the species' fishcore swim amplitude** (tang: 0.615 ->
0.154 L ~= `SWIM_LABRIFORM amp 0.16`); pin per-fish `uPhase`; keep **`uPivot`
at the object-space body center (0,0,0)** - the shader deforms in object space,
a world-space pivot orbits the fish through the breathing rotations and bakes a
0.2 L elevator into every frame; use the species' `uBob` (tangs 0.012); run the
**head-heave gate** (`pilot/bob_raw.py`: head < 0.03 L/cycle, tail/head ratio
> 2.5) on the raw negatives *before* baking; enable the
**film key rig** (key `0xffede0` x1.2 from upper-left-toward-cam, fill
`0xbfe4ff` x0.5 frontal, hemi `0x9fd8ff/0x5a6a50` x0.5 - brings film art to
production luminance; the live rig alone measures ~30% under shipped art).
The baker applies three's ACESFilmic + exposure 1.05 + sRGB verbatim.
On the `?bake=` pages (single-species): the bake camera sits at **z=5 facing
-z**, so stage the fish at **z=-5, y=0.3** (z=38 puts it behind the camera -
empty frames); the tick loop keeps spawning schools while paused, so the
isolation traverse must run **every frame** or frame 2+ leaks speckle fish;
untextured/pipeline GLB materials may arrive `metalness:1` (metal clay, ~35
lum) - zero it on the film material; flip-species (`flip: true`, nose -Z)
stage at yaw **-(pi/2 + D)** and verify nose-right per species from the
`aFish` attribute (see `pilot/nose_probe.py`); bake-page light rig v2 is
key 2.6 / fill 1.0 / hemi 1.9 (brighter for textured GLBs).
`window.filmMode(speciesId, opts)` in
`main.js` should loop `cycles x speeds`, POST frames to the shot server with
structured names `<slot>-<species>-c<k>-f<i>`. Then `pilot_bake.py` grows into
`film2library.py`: master strips + runtime strips (normalized to production
cell height) + manifest + sha256 + a simulator zip (the pilot's
`make_pilot_zip.py --studio --hour` is the seed). Kinematics gate per species:
`pilot/motion3d_probe.js` (amplitude / wavelength / direction vs the fishcore
swim parameters - silhouette probes cannot see the lateral wave, don't use
them for that).

## 6. Witness gates for baked art

The §18ad list applies to a *cycle*, not a frame: flutter visible across the
12 cells; banked turns present in turn art; shadows/light continuity when a
cycle loops; no plane-line in the film backdrop (film mode hides the rig, so
free — but caustic dapple must not bake a *hard* pattern into the master).

## 7. Next proof ring (in order)

1. 12-frame playback A/B in the sim (scalar change on a pilot zip) + on the
   device when next sideloaded.
2. Film all 7 species at library res (film mode) → full library build → total
   measured download + decode numbers replace the extrapolations above.
3. Downloader spike in the channel (registry path, resume, fallback) — device.
4. Per-scene repertoire selection (mood→cycle mapping table lives in manifest).
