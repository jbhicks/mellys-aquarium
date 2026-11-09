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

Formalize what the pilot improvised (see REPORT §"film mode"):
`window.filmMode(speciesId, {cycles, framesPerCycle, speed, resolution})` in
`main.js` — render scene minus rig to an RGBA RT (linear readback; bake does
sRGB), pin per-fish `uPhase`, live `uTime` so flutter/caustics are *in* the
cycle, loop `cycles × speeds`, POST frames to the shot server with structured
names `<slot>-<species>-c<k>-f<i>`. Then `pilot_bake.py` grows into
`film2library.py`: master strips + runtime strips + manifest + sha256 + a
simulator zip (the pilot's `make_pilot_zip.py --studio --hour` is the seed).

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
