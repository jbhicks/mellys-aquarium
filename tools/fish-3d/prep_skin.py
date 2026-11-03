"""Prepares the tang skin image for Blender planar projection.

1. Cuts the fish from the reference photo (near-black background).
2. Levels the fish: fits the spine via per-column centers of mass and
   rotates the content so the fish is upright (the mesh is leveled too).
3. Re-crops and fills the background with a sampled body gradient, keeping
   dark interior details (pupil, mouth line); a closing mask "envelope"
   decides what is fish vs background so the pupil survives fill.
4. Writes the measured (level) aspect ratio to a sidecar JSON for the
   renderer.

Usage: python tools/fish-3d/prep_skin.py <photo.jpg> [out skin.png]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

argv = sys.argv[1:]
photo, out = argv[0], (argv[1] if len(argv) > 1 else "tools/fish-3d/build/skin.png")

im = Image.open(photo).convert("RGB")
a = np.asarray(im).astype(np.float32)
h, w, _ = a.shape

# ---- silhouette from the near-black background, speckles cleaned up
lum = a.mean(axis=2)
mask = ((lum > 30) * 255).astype(np.uint8)
m = Image.fromarray(mask)
m = m.filter(ImageFilter.MinFilter(5))
m = m.filter(ImageFilter.MaxFilter(5))
mask = np.asarray(m) > 127
ys, xs = np.where(mask)
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
print("photo fish bbox: x %d..%d y %d..%d" % (x0, x1, y0, y1))
crop_raw = a[y0:y1 + 1, x0:x1 + 1]
mraw = mask[y0:y1 + 1, x0:x1 + 1]

# ---- level the fish: per-column center of mass of the mask
ch0, cw0, _ = crop_raw.shape
cols = np.arange(cw0)
com = np.full(cw0, np.nan)
for c in cols:
    rows = np.where(mraw[:, c])[0]
    if len(rows) > 6:
        wts = (rows.max() - rows + 1).astype(np.float64)  # weight body over thin fin tips
        com[c] = float(np.sum(rows * wts) / np.sum(wts))
ok = ~np.isnan(com)
lo, hi = int(cw0 * 0.2), int(cw0 * 0.8)
p = np.polyfit(cols[ok & (cols > lo) & (cols < hi)], com[ok & (cols > lo) & (cols < hi)], 1)
angle = math.degrees(math.atan2(p[0], 1.0))
print("photo spine slope %.4f -> tilt %.1f deg" % (p[0], angle))

center = (cw0 / 2, ch0 / 2)
rot_rgb = Image.fromarray(np.uint8(np.clip(crop_raw, 0, 255))).rotate(
    angle, resample=Image.BICUBIC, center=center, fillcolor=(28, 28, 28))
rot_env = Image.fromarray((mraw * 255).astype(np.uint8)).rotate(
    angle, resample=Image.BICUBIC, center=center, fillcolor=0)

rot = np.asarray(rot_rgb).astype(np.float32)
renv = np.asarray(rot_env) > 127
ys, xs = np.where(renv)
yy0, yy1, xx0, xx1 = ys.min(), ys.max(), xs.min(), xs.max()
pad = 4
yy0 = max(0, yy0 - pad); xx0 = max(0, xx0 - pad)
yy1 = min(rot.shape[0] - 1, yy1 + pad); xx1 = min(rot.shape[1] - 1, xx1 + pad)
crop = rot[yy0:yy1 + 1, xx0:xx1 + 1]
cmask = renv[yy0:yy1 + 1, xx0:xx1 + 1]
ch, cw, _ = crop.shape
aspect = ch / cw
print("level crop: %d x %d aspect %.4f" % (cw, ch, aspect))

# ---- background fill with sampled body gradient; the envelope keeps
# interior dark details (pupil, mouth) — fill only paints true background.
def sample_color(frac):
    yband = int(frac * ch)
    band = crop[max(0, yband - 4):yband + 4]
    rows = cmask[max(0, yband - 4):yband + 4]
    if rows.sum() == 0:
        return np.array([250, 210, 40], np.float32)
    return np.median(band[rows], axis=0)

fills = [sample_color(f) for f in (0.04, 0.3, 0.55, 0.8, 0.97)]
fill = np.zeros((ch, cw, 3), np.float32)
for yy in range(ch):
    t = yy / max(1, ch - 1)
    seg = min(int(t * (len(fills) - 1)), len(fills) - 2)
    f = t * (len(fills) - 1) - seg
    fill[yy] = fills[seg] * (1 - f) + fills[seg + 1] * f

alpha = np.clip(cmask.astype(np.float32), 0, 1)[..., None]
# interior holes (eye pupil, mouth pocket) belong to the fish: flood the
# background from the border and mark everything unreached as fish
from scipy import ndimage
bg_seed = np.zeros((ch, cw), bool)
bg_seed[0, :] = True; bg_seed[-1, :] = True
bg_seed[:, 0] = True; bg_seed[:, -1] = True
free = ~cmask
report, _ = ndimage.label(free)
outside = np.unique(report[bg_seed])
inside = free & ~np.isin(report, outside)
print("interior holes filled:", int(inside.sum()), "px")
alpha[inside] = 1.0
out_img = fill * (1 - alpha) + crop * alpha

# paint the pupil and catchlight onto the baked eye ring (the photo's dark
# pupil was keyed out with the background). Measured on the 2048-wide bake:
# ring center ~ (0.147 w, 0.437 h); ring radius ~ 56/2048 of the width.
ex, ey = 0.147 * cw, 0.437 * ch
ring_r = 0.0275 * cw
pupil_r = 0.72 * ring_r
pupil = Image.fromarray(np.uint8(np.clip(out_img, 0, 255)))
d = ImageDraw.Draw(pupil)
d.ellipse([ex - pupil_r, ey - pupil_r, ex + pupil_r, ey + pupil_r],
          fill=(24, 18, 6, 255))
cx, cy = ex - 0.30 * pupil_r, ey - 0.34 * pupil_r  # catchlight
cr = 0.18 * pupil_r
d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(240, 240, 235, 255))
out_img = np.asarray(pupil).astype(np.float32)

# Sachs-style grade: slight saturation and contrast lift, unsharp mask for
# the scale texture (the sharpness that makes fish read "alive")
img = Image.fromarray(np.uint8(np.clip(out_img, 0, 255)))
hsv = np.asarray(img.convert("HSV")).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.18, 0, 255)
img = Image.fromarray(np.uint8(hsv), "HSV").convert("RGB")
img = Image.blend(img, img.filter(ImageFilter.UnsharpMask(6, 120, 3)), 0.45)

# pad the bottom: the renderer's v mapping scales content to 1/(1+PAD)
# (eye-alignment offset; solving 0.564 = (0.682 - PAD)/(1 + PAD)), so extend
# the canvas with belly tone
PAD = 0.0755
rows = round(PAD * img.height)
pad = np.zeros((rows, img.width, 3), np.uint8)
pad[:min(rows, 6)] = np.asarray(img)[-1]  # hard stop blend from last row
pad[min(rows, 6):] = fills[-1]
arr = np.asarray(img.convert("RGB"))
arr = np.concatenate([arr, pad], axis=0)
img = Image.fromarray(arr)
os.makedirs(os.path.dirname(out) if os.path.dirname(out) else ".", exist_ok=True)
img.save(out)
json.dump({"aspect": aspect, "cw": int(cw), "ch": int(ch), "pad_bottom": PAD},
          open(out + ".json", "w"))
print("saved", out, img.size, "aspect", round(aspect, 4), "pad_bottom", PAD)
