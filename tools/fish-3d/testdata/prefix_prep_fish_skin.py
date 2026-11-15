# CONTROL INSTRUMENT for test_prep_fish_skin.py - the exact prep_fish_skin.py
# as of HEAD before the v0.25.24 fix round (git show HEAD:tools/fish-3d/prep_fish_skin.py
# at promotion, 2026-11-14). It must keep FAILING the four laws the fix round
# minted (foreign-shard key-in, core-pigment bleach, rotation fin-shear,
# gradient-water keying); do not edit it except to re-mint deliberately.
"""Prepares a fish skin from a side-profile photo or the repo's chroma-baked
src images, for planar side projection onto a 3D fish sculpt.

Handles any flat background: the key color is sampled from the four border
strips and pixels within a color distance are masked. The fish is leveled
(spine fit from column centers of mass), re-cropped, the background is filled
with a sampled body gradient keeping interior darks (pupil, mouth), and the
nose side is detected so the renderer can map u accordingly. Optionally paints
a pupil + catchlight (for photos whose pupil got keyed out; the repo's src
skins already have eyes). Everything is written to a sidecar JSON:
  nose (left/right), aspect, pad_bottom (0 default).

Usage: python prep_fish_skin.py <photo> <out.png> [--pupil] [--despill[=ch]]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

args = sys.argv[1:]
photo, out = args[0], args[1]
pupil = "--pupil" in args
despill = None
for a in args:
    if a == "--despill":
        despill = "auto"
    elif a.startswith("--despill="):
        despill = a.split("=", 1)[1]
nose_override = None
if "--nose" in args:
    i = args.index("--nose")
    if i + 1 < len(args):
        nose_override = args[i + 1].strip().lower()

im = Image.open(photo).convert("RGB")
a = np.asarray(im).astype(np.float32)
h, w, _ = a.shape

# ---- background color from the border strips; soft alpha by color distance,
# then UN-MIX the edge pixels so semi-keyed halos show skin, not chroma spill
border = np.concatenate([
    a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3),
    a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3),
])
bg = np.median(border, axis=0)
dist = np.linalg.norm(a - bg[None, None], axis=2)
strong = dist[dist > 90]
cap = float(np.percentile(strong, 90)) if strong.size else 140.0
alpha = np.clip((dist - 40.0) / max(20.0, cap * 0.55 - 40.0), 0.0, 1.0)
mask = alpha > 0.45
m = Image.fromarray((mask * 255).astype(np.uint8))
m = m.filter(ImageFilter.MinFilter(5))
m = m.filter(ImageFilter.MaxFilter(5))
mask = np.asarray(m) > 127
# erode 1px to kill chroma halo at the silhouette edge
m = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
mask = np.asarray(m) > 127
alpha = np.clip(alpha, 0, 1) * mask
rgb_a = a.copy()
# un-mix where the key is soft: col = (col - (1 - a) * bg) / a
w_ = alpha[..., None]
with np.errstate(divide="ignore", invalid="ignore"):
    unmixed = (a - (1.0 - w_) * bg[None, None]) / np.clip(w_, 0.15, 1.0)
rgb_a = np.where(w_ < 0.999, unmixed, a)
ys, xs = np.where(mask)
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
crop_raw = rgb_a[y0:y1 + 1, x0:x1 + 1]
crop_true = a[y0:y1 + 1, x0:x1 + 1]
mraw = mask[y0:y1 + 1, x0:x1 + 1]

# ---- level: per-column center of mass
ch0, cw0, _ = crop_raw.shape
cols = np.arange(cw0)
com = np.full(cw0, np.nan)
for c in cols:
    rows = np.where(mraw[:, c])[0]
    if len(rows) > 6:
        wts = (rows.max() - rows + 1).astype(np.float64)
        com[c] = float(np.sum(rows * wts) / np.sum(wts))
ok = ~np.isnan(com)
lo, hi = int(cw0 * 0.2), int(cw0 * 0.8)
p = np.polyfit(cols[ok & (cols > lo) & (cols < hi)], com[ok & (cols > lo) & (cols < hi)], 1)
angle = math.degrees(math.atan2(p[0], 1.0))
# ---- PCA fallback for diagonally-swimming subjects (spotfin lesson, 2026-11-13).
# Per-column COM slope only measures tilt on a fish that is ALREADY near-horizontal:
# on a fish photographed swimming at ~40deg, its own fin height dominates the COM
# profile, the fit reads nearly flat, and the diagonal pose gets baked into the rest
# geometry (art then shows a sail the eye reads as a head, and every axis/s span law
# passes while the silhouette is a lying fish). If the mask's principal axis is far
# more tilted than the COM slope claims, trust the principal axis. Never fires on the
# existing fleet, whose two measurements agree within a few degrees.
ys_m, xs_m = np.where(mraw)
_xc = xs_m.astype(float) - xs_m.mean()
_yc = -(ys_m.astype(float) - ys_m.mean())          # math coords, y up
_v = np.linalg.eigh(np.cov(np.vstack([_xc, _yc])))[1][:, -1]
_pca = math.degrees(math.atan2(_v[1], _v[0])) % 180.0
if _pca > 90.0:
    _pca -= 180.0
_pca_img = -_pca                                    # to image coords (y down), same sign as `angle`
if abs(_pca_img) > 25.0 and abs(_pca_img - angle) > 20.0:
    print("level: PCA override - com slope %+0.1f deg vs principal axis %+0.1f deg (diagonal fish)"
          % (angle, _pca_img))
    angle = _pca_img
center = (cw0 / 2, ch0 / 2)
rot_rgb = Image.fromarray(np.uint8(np.clip(crop_raw, 0, 255))).rotate(
    angle, resample=Image.BICUBIC, center=center, fillcolor=tuple(int(c) for c in bg))
rmask = Image.fromarray((mraw * 255).astype(np.uint8)).rotate(
    angle, resample=Image.BICUBIC, center=center, fillcolor=0)
rot = np.asarray(rot_rgb).astype(np.float32)
renv = np.asarray(rmask) > 127
ys, xs = np.where(renv)
yy0, yy1, xx0, xx1 = ys.min(), ys.max(), xs.min(), xs.max()
pad = 4
yy0 = max(0, yy0 - pad); xx0 = max(0, xx0 - pad)
yy1 = min(rot.shape[0] - 1, yy1 + pad); xx1 = min(rot.shape[1] - 1, xx1 + pad)
crop = rot[yy0:yy1 + 1, xx0:xx1 + 1]
cmask = renv[yy0:yy1 + 1, xx0:xx1 + 1]
ch, cw, _ = crop.shape
aspect = ch / cw

# ---- nose side: the end with the smaller vertical span is the snout
def span_at(colrange):
    spans = []
    for c in colrange:
        rows = np.where(cmask[:, c])[0]
        if len(rows):
            spans.append(rows.max() - rows.min())
    return float(np.median(spans)) if spans else 0.0
left_span = span_at(range(int(cw * 0.08)))
right_span = span_at(range(cw - int(cw * 0.08) - 1, cw))
nose = "right" if right_span < left_span else "left"
if nose_override in ("left", "right"):
    print("nose: override %s (detected %s, left span %.0f vs right %.0f)" % (nose_override, nose, left_span, right_span))
    nose = nose_override
else:
    print("nose:", nose, "(left span %.0f vs right %.0f)" % (left_span, right_span))

# ---- background fill from sampled body gradient, keep interior darks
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
from scipy import ndimage
bg_seed = np.zeros((ch, cw), bool)
bg_seed[0, :] = True; bg_seed[-1, :] = True
bg_seed[:, 0] = True; bg_seed[:, -1] = True
free = ~cmask
report, _ = ndimage.label(free)
outside = np.unique(report[bg_seed])
inside = free & ~np.isin(report, outside)
alpha = np.clip(cmask.astype(np.float32), 0, 1)[..., None]
print("interior holes kept as skin:", int(inside.sum()), "px")
alpha[inside] = 1.0
out_img = fill * (1 - alpha) + crop * alpha
# ---- optional despill (measured, humuhumu 2026-11-11): the keying un-mix and the
# body-gradient fill together bake a green fringe into semi-transparent fin edges
# (photo 75 green-dominant px -> prep output 3484; gamma>1 retone doubles it again).
# This fish is never legitimately green-DOMINANT (photo core measure: 0.03%), so
# cap the key-complement channel wherever it dominates.
if despill:
    bg_min = {"red": 0, "green": 1, "blue": 2}.get(despill, int(np.argmin(bg)))
    others = [c for c in range(3) if c != bg_min]
    cap = np.maximum(out_img[..., others[0]], out_img[..., others[1]]) + 15.0
    over = out_img[..., bg_min] > cap
    out_img[..., bg_min] = np.where(over, cap, out_img[..., bg_min])
    print("despill: capped %d green-dominant px (bg-min channel %d)" % (int(over.sum()), bg_min))

# ---- optional pupil + catchlight (photos whose pupil got keyed out)
if pupil:
    ex, ey = 0.147 * cw, 0.437 * ch
    ring_r = 0.0275 * cw
    pupil_r = 0.72 * ring_r
    pupil = Image.fromarray(np.uint8(np.clip(out_img, 0, 255)))
    d = ImageDraw.Draw(pupil)
    d.ellipse([ex - pupil_r, ey - pupil_r, ex + pupil_r, ey + pupil_r],
              fill=(24, 18, 6, 255))
    cx, cy = ex - 0.30 * pupil_r, ey + 0.34 * pupil_r
    cr = 0.18 * pupil_r
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(240, 240, 235, 255))
    out_img = np.asarray(pupil).astype(np.float32)
    print("painted pupil at crop px (%d, %d)" % (ex, ey))

# Sachs-style grade: saturation + unsharp
img = Image.fromarray(np.uint8(np.clip(out_img, 0, 255)))
if not pupil:  # the src skins are already graded; only fix keyed photos
    print("key-style skin: skipping extra saturation grade")

img = img.resize((min(2048, cw * 2), round(min(2048, cw * 2) * ch / cw)), Image.LANCZOS)
os.makedirs(os.path.dirname(out) if os.path.dirname(out) else ".", exist_ok=True)
img.save(out)
meta = {"aspect": aspect, "cw": int(cw), "ch": int(ch), "pad_bottom": 0.0,
        "nose": nose, "src": os.path.basename(photo)}
json.dump(meta, open(out + ".json", "w"))
# silhouette for the procedural loft (render_fish 'loft' species)
np.savez_compressed(out.replace(".png", ".loft.npz"), mask=np.ascontiguousarray(cmask),
                    crop=np.ascontiguousarray(np.uint8(np.clip(crop, 0, 255))),
                    aspect=aspect, nose=nose, cw=int(cw), ch=int(ch))
print("saved", out, img.size, "aspect", round(aspect, 4))
