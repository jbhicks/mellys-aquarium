# fish-render: offline procedural fish sprites for the Roku aquarium

These scripts pre-render 3D-looking reef fish as transparent PNG swim-cycle frames.
The Roku only has to move and flip bitmaps. Everything is procedural (math only).
No photos or third-party art are used.

## Run
```bash
cd /workspace/fish-render
python3 -m venv .venv --system-site-packages && .venv/bin/pip install scipy   # numpy + Pillow come from the system
.venv/bin/python render.py --jobs 8             # all species in parallel -> out/<species>/<species>_N.png + out/<species>_sheet.png (+ memory table, edge-clip warnings)
.venv/bin/python render.py yellow_tang --frames 4 --ss 3   # pick species, frame count, supersampling
.venv/bin/python preview.py                     # -> preview/preview_sample.png, frames_*.png, zoom2x_*.png, swim.gif, cycle_*.gif
```
Output faces RIGHT. To get the left-facing version, mirror it (on device or pre-flipped).
Frames use straight (non-premultiplied) alpha RGBA. Each sheet is a horizontal strip of N frames
with equal width.

## How it works (fishcore.py)
1. **Rest pose.** The fish is modeled in "body units", facing left, with the nose at x=0 and the tail base at x=1.
   It is drawn on a supersampled grid (default 4x).
   - Body: PCHIP top/bottom silhouette profiles are normalized to (u,v). The elliptic cross-section
     `z = width(u)*(1-v^2)^p` gives the height field. On top of that come a gill-cover step,
     overlapping hex-lattice scales (raised back edge, seams, tone per scale), and an eye bulge.
   - Fins: Catmull-Rom polygons with a fan of slightly irregular rays (ridges in the height map,
     more opaque than the membrane). The fin base is fleshy, so it blends into the body.
     Dark pigment makes the membrane opaque.
   - Albedo: a per-species pattern function in sRGB, built from bands, polylines, ellipses,
     polygon masks and fbm noise.
2. **Swim deform for each frame.** A lateral wave travels along the body. In side view this gives:
   foreshortening `cos(theta)` per column, a small perspective scale from the lateral offset,
   and normals rotated by the bend angle, so the tail visibly turns and catches the light.
   The pectoral fin is its own layer with a flap (fold, rotation, normal swing).
3. **Lighting (linear space).** Wrapped-Lambert sun from upper-front, plus hemisphere water ambient
   (sky above, sand bounce below), Blinn-Phong spec with wet-sheen noise, a cheap subsurface term
   (saturated shadow side), light transmitted through fins, AO, and fresnel water tint inside the
   silhouette only. There are no glow halos. A soft shoulder tone curve is applied, then sRGB.
4. The premultiplied image is box-downsampled for anti-aliasing, un-premultiplied, flipped to face
   right, and saved.

## Add a species (species.py)
Copy one of the dicts, for example `YELLOW_TANG`:
- `length_px`: output width of the whole fish, fins included. `bounds`: extents in body units.
- `body.top/bottom`: (x,y) silhouette points from nose (x=0, top==bottom so it closes) to tail base (x=1).
  `width` is the half-thickness profile. `section_pow` sets roundness: lower is flatter.
  `gill` is the gill-cover curve.
- `scales`: `size` (about 0.015 for tiny tang scales, 0.03 for trigger plates), `height`, `seam`, `var`.
- `eye`: center and radius. `fins`: list of `{name, poly, pivot (ray fan origin), ray_spacing (rad),
  alpha, transl, front}`. Use `ribbon(...)` for filaments such as the moorish idol whip.
- `pectoral`: animated fin. `color(r)`: return an (H,W,3) sRGB albedo using `r.X, r.Y, r.v,
  r.body_a, r.fin_masks[name], r.mask(poly), r.eye_de` and the helpers in species.py/fishcore.py.
- `swim`: `amp` (tail lateral amplitude, body units), `wavelength`, `pivot`, `persp`.
Then register it in `SPECIES`. Check it at 2x with `preview.py`.

## v2 polish (current)
- Skin: scale rows follow the body outline and shrink where the body is shallow. The lattice is jittered.
  Each scale has a raised free edge, a random tilt, tone variation and an occasional glint. There is no
  scaling on the head (in front of the gill cover). Micro-bump and low-frequency hue drift are added, plus an optional lateral line.
- Fins: rays are unevenly spaced, slightly curved, vary in strength, branch toward the edge and have segment joints.
  Membrane folds and a frayed edge between ray tips. `along_rays()` carries body markings out along the rays
  (for example the moorish idol bars). `fin_edge()`/`fin_band()` paint margins and submarginal lines.
- Fin/body join: the body edge smoothly eases into a low fleshy fin root, with no bright rim.
- Swim: full-body wave (`body` + `amp` envelope), travelling fin-membrane ripple, caudal lobe cupping and a pectoral stroke.
  Presets: `SWIM_LABRIFORM` (tangs, butterflies, wrasse, parrot), `SWIM_BALISTIFORM` (trigger, puffer: stiff body,
  rippling fins), `SWIM_CARANGIFORM` (anthias).
- Pectoral fins are clear by default. A multiplicative tint takes on the colour of what is behind them.

## Species
yellow_tang, moorish_idol, humuhumu (Rhinecanthus rectangulus), raccoon_butterfly (Chaetodon lunula),
ornate_butterfly (C. ornatissimus), saddle_wrasse (Thalassoma duperrey), parrotfish (bullethead, Chlorurus spilurus,
terminal phase), anthias (bicolor), stripebelly_puffer (Arothron hispidus), convict_tang (manini, Acanthurus triostegus),
achilles_tang (A. achilles).

## Memory (decoded on Roku = W*H*4 bytes, 6 frames each)
| species | frame px | KiB/frame | MiB/sheet | PNG sheet KB |
|---|---|---|---|---|
| yellow_tang | 217x214 | 181 | 1.06 | 248 |
| moorish_idol | 224x309 | 270 | 1.58 | 253 |
| humuhumu | 233x146 | 133 | 0.78 | 187 |
| raccoon_butterfly | 201x163 | 128 | 0.75 | 237 |
| ornate_butterfly | 195x158 | 120 | 0.71 | 225 |
| saddle_wrasse | 249x98 | 95 | 0.56 | 156 |
| parrotfish | 266x141 | 147 | 0.86 | 248 |
| anthias | 168x113 | 74 | 0.43 | 84 |
| stripebelly_puffer | 190x102 | 76 | 0.44 | 127 |
| convict_tang | 201x137 | 108 | 0.63 | 156 |
| achilles_tang | 211x140 | 115 | 0.68 | 164 |
| **total** | | | **8.48 MiB** | **~2.1 MB** |
If the Roku can't draw a sprite mirrored and you store pre-flipped left-facing sheets, memory doubles to about 17 MiB.
In that case use 4 frames (about 11.3 MiB) or trim length_px.

## In the roku-aquarium repo
`make_sheets.py` is the reproducible path to the channel's `images/fish/`. It runs
`render.py --frames 4` into `build/` (gitignored), downscales every frame
(premultiplied Lanczos) to the on-screen widths in `TARGET_W` (75-150 px at 720p),
and writes `<species>_r.png` (faces right) and `<species>_l.png` (each frame mirrored
in place) for every species:
```bash
cd tools/fish-render
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python make_sheets.py            # or --skip-render --render-out <dir> to reuse a render
```
The renderer files here are copied unchanged from the standalone fish-render workspace.
