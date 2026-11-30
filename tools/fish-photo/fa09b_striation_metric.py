#!/usr/bin/env python3
"""FA09b RE-ANCHORED tail metric (human word 2026-11-29: "Re-anchor the metric").

Why this exists: the first FA09b detector counted alpha>128 px in the tail band
and divided by the mid band. That is a binary SILHOUETTE ratio - it convicts
anatomically legitimate variation (spotfin 1.14) and is blind to the actual
complaint: the pale striped caudal membrane loses its RAY STRIATION and pigment
density at bake scale (V-32 word). Per the fleet-legend law, human-verified
anchors must precede any fleet verdict from a pixel-heuristic probe - so this
script defines two striation-honest components, calibrated against the V-29
TV-witnessed fleet legend species, and REFUSES to convict unless the anchors
rank correctly.

Components, both computed inside the tail band of every filmstrip cell
(leftmost 28% of the alpha>0 content bbox, full bbox height - the fish faces
right in *_r, tail at left; same band contract as the indicted metric so the
two are comparable):

  INK   alpha-weighted pigment density: mean(alpha) over the band. Translucency
        is exactly what the silhouette metric ignored; a membrane baked thin has
        low mean alpha even where its outline survives.
  STRI  ray-striation contrast: RMS of a difference-of-Gaussians band-pass
        (sigma 0.7 / 2.0 px, at cell scale) over the band's luma, alpha-weighted
        (weights sum to 1 over the band). Stripes-and-rays are high-frequency;
        a washed-out bake lowers STRI regardless of silhouette.

Reference bound (measured, not tasted): the flame_angel SOURCE PHOTO's fan,
rescaled to the bake's cell size - bake-faithful bytes should preserve a
fraction of the photo's STRI, and the fleet anchors show what that fraction
looks like when a human called it OK on TV.

Anchors (human-witnessed, V-29 queue walk "WITNESSED OK" on the TV legend):
  PASS anchors: spotfin, clown_wrasse, pyramid_butterfly, milletseed_butterfly
  TARGET:       flame_angel (the complaint fish)
Calibration gate (asserted before any verdict prints): among the shipped
swim sheets, flame_angel must be LAST on both INK and STRI among these five,
and the PASS anchors' spread must be non-degenerate (max>min). If the anchors
do not rank as the humans witnessed, the metric prints NO-VERDICT and exits 2
- the probe is indicted, not the fish.

Usage: .venv/bin/python tools/fish-photo/fa09b_striation_metric.py [--sheet GLOB]
Exit 0 = calibration held and verdict printed. 2 = calibration failed.

MEASURED RESULT 2026-11-29 (this script + the per-species preservation follow-up
in BOARD/DEVLOG): the cross-species gate printed NO-VERDICT exactly as designed -
flame_angel STRI 0.0432 is NOT last (spotfin 0.0234, a legitimately plain-tailed
species, sits below it). Cross-species STRI ranking is anatomically dominated and
is the WRONG gate shape. The right currency is PER-SPECIES PRESERVATION vs the
species' own human-verified source fan: shipped sheet tail band vs scale-matched
polygon-#2 cutout fan = STRI x0.95, INK x1.07. The bake preserves ~95% of the
fan's ray contrast - the V-32 "lost striation" is NOT a bake defect class; the
pale thin-tailed membrane is source anatomy (consistent with the lowest silhouette
ratio 0.61 being real but legitimate). Remaining human choice: accept as
photo-faithful, or fund a different source photo. Reusable gate shape:
per-species preservation fraction vs own source, not fleet ranking.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FISH = os.path.join(ROOT, "images", "fish")
SRC_JPG = os.path.join(ROOT, "tools", "fish-photo", "src", "flame_angel_maerz.jpg")
POLYS = os.path.join(ROOT, "tools", "fish-photo", "src", "flame_angel_maerz.polys.json")

PASS_ANCHORS = ["spotfin", "clown_wrasse", "pyramid_butterfly", "milletseed_butterfly"]
TARGET = "flame_angel"
TAIL_FRAC = 0.28          # same band contract as the indicted metric (comparability)


def cells(mask):
    """Split a filmstrip alpha mask into (start, end) columns by fully-empty gaps."""
    cols = mask.any(axis=0)
    out, s = [], None
    for x in range(len(cols)):
        if cols[x] and s is None:
            s = x
        elif not cols[x] and s is not None:
            out.append((s, x))
            s = None
    if s is not None:
        out.append((s, len(cols)))
    return out


def blur(a, sigma):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(a, sigma=[sigma] * a.ndim, mode="reflect")


def components(rgba):
    """(INK, STRI) for one cell's tail band; both alpha-weighted, NaN if no band."""
    a = rgba[..., 3]
    op = a > 0.5                     # rgba arrives normalized 0..1
    ys, xs = np.nonzero(op)
    if len(xs) < 20:
        return float("nan"), float("nan")
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    zw = max(2, int(TAIL_FRAC * (x1 - x0)))
    band = np.zeros(op.shape, bool)
    band[y0:y1 + 1, x0:x0 + zw] = True
    band &= op                      # membrane pixels only (silhouette-corrected)
    w = a * band                   # alpha weights
    if w.sum() < 1e-6:
        return float("nan"), float("nan")
    ink = float(a[band].mean())
    lum = (0.2126 * rgba[..., 0] + 0.7152 * rgba[..., 1] + 0.0722 * rgba[..., 2])
    dog = blur(lum, 0.7) - blur(lum, 2.0)
    wn = w / w.sum()
    mean = float((dog * wn).sum())
    stri = float(np.sqrt((wn * (dog - mean) ** 2).sum()))
    return ink, stri


def species_rows(pattern):
    rows = []
    for path in sorted(glob.glob(pattern)):
        sh = np.asarray(Image.open(path).convert("RGBA")).astype(np.float64) / 255
        inks, stris = [], []
        for s, e in cells(sh[..., 3] > 0.5):
            ink, stri = components(sh[:, s:e])
            if ink == ink:
                inks.append(ink)
                stris.append(stri)
        if inks:
            rows.append((os.path.basename(path), len(inks), float(np.mean(inks)),
                         float(np.mean(stris))))
    return rows


def photo_stri_reference():
    """STRI of the photo's caudal fan, rescaled to bake cell scale."""
    import json
    from PIL import ImageDraw
    poly = json.load(open(POLYS))[1]
    src = Image.open(SRC_JPG).convert("RGBA")
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    crop = (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
    fan = src.crop(crop)
    m = Image.new("L", src.size, 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    mask = np.asarray(m)[crop[1]:crop[3], crop[0]:crop[2]] > 128
    fa = np.asarray(fan).astype(np.float64) / 255
    # scale fan so its long edge matches a swim cell's tail band (~28% of ~100 px)
    target = 28
    k = target / max(fa.shape[:2])
    nimg = Image.fromarray((fa * 255).astype(np.uint8)).resize(
        (max(2, int(fa.shape[1] * k)), max(2, int(fa.shape[0] * k))), Image.LANCZOS)
    fa = np.asarray(nimg).astype(np.float64) / 255
    mk = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize(
        fa.shape[1::-1], Image.LANCZOS)) > 128
    lum = (0.2126 * fa[..., 0] + 0.7152 * fa[..., 1] + 0.0722 * fa[..., 2])
    dog = blur(lum, 0.7) - blur(lum, 2.0)
    w = fa[..., 3] * mk
    if w.sum() < 1e-6:
        return float("nan"), float("nan")
    wn = w / w.sum()
    ink = float(fa[..., 3][mk].mean())
    mean = float((dog * wn).sum())
    stri = float(np.sqrt((wn * (dog - mean) ** 2).sum()))
    return ink, stri


def preserve_mode():
    """FA09b per-species preservation vs the species' OWN human-verified source fan
    (polygon #2 cutout, scale-matched to the shipped tail band). The correct gate
    currency for a single species - cross-species STRI ranking is anatomy-dominated.
    Measured 2026-11-29: STRI x0.95, INK x1.07 (bake preserves the fan)."""
    import json
    from PIL import ImageDraw
    cut = np.asarray(Image.open(os.path.join(ROOT, "tools", "fish-photo", "cut",
                                              "flame_angel.png")).convert("RGBA"))
    poly = json.load(open(POLYS))[1]
    m = Image.new("L", cut.shape[1::-1], 0)
    ImageDraw.Draw(m).polygon([(p[0] - 181, p[1] - 144) for p in poly], fill=255)
    fan = np.asarray(m) > 128
    ys, xs = np.nonzero(fan)
    fan_crop = cut[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    fan_mask = fan[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    sh = Image.open(os.path.join(FISH, "flame_angel_r.png")).convert("RGBA")
    A = np.asarray(sh)[..., 3] > 128
    bws = []
    for s, e in cells(A):
        a = A[:, s:e]
        yy, xx = np.nonzero(a)
        if len(xx) > 20:
            bws.append(int(TAIL_FRAC * (xx.max() - xx.min())))
    bw, bh = int(np.median(bws)), A.shape[0]
    fan_s = np.asarray(Image.fromarray(fan_crop).resize((bw, bh), Image.LANCZOS))
    mask_s = np.asarray(Image.fromarray((fan_mask * 255).astype(np.uint8)).resize(
        (bw, bh), Image.LANCZOS)) > 128
    stri_src, ink_src = _band_ink_stri(fan_s, mask_s)

    def band_stats(path):
        arr = np.asarray(Image.open(path).convert("RGBA"))
        out = []
        for s, e in cells(arr[..., 3] > 128):
            cell = arr[:, s:e]
            a = cell[..., 3] > 128
            yy, xx = np.nonzero(a)
            if len(xx) < 20:
                continue
            x0, x1, y0, y1 = xx.min(), xx.max(), yy.min(), yy.max()
            zw = max(2, int(TAIL_FRAC * (x1 - x0)))
            band = np.zeros_like(a)
            band[y0:y1 + 1, x0:x0 + zw] = True
            band &= a
            if band.sum() < 10:
                continue
            out.append(_band_ink_stri(cell, band))
        return tuple(np.mean([o[i] for o in out]) for i in range(2))

    stri_sh, ink_sh = band_stats(os.path.join(FISH, "flame_angel_r.png"))
    print(f"source fan (cutout, scale-matched {bw}x{bh}): STRI {stri_src:.4f}  INK {ink_src:.3f}")
    print(f"shipped sheet tail band:                      STRI {stri_sh:.4f}  INK {ink_sh:.3f}")
    print(f"PRESERVATION: STRI x{stri_sh / stri_src:.2f}  INK x{ink_sh / ink_src:.2f}")
    return 0


def _band_ink_stri(rgba255, mask):
    a = rgba255[..., 3] / 255.0
    lum = (0.2126 * rgba255[..., 0] + 0.7152 * rgba255[..., 1]
           + 0.0722 * rgba255[..., 2]) / 255.0
    d = blur(lum, 0.7) - blur(lum, 2.0)
    w = a * mask
    wn = w / w.sum()
    mean = (d * wn).sum()
    return float(np.sqrt((wn * (d - mean) ** 2).sum())), float(a[mask].mean())


def main():
    if "--preserve" in sys.argv[1:]:
        return preserve_mode()
    sheet_pat = os.path.join(FISH, "*_r.png")
    argv = sys.argv[1:]
    if "--sheet" in argv:
        sheet_pat = os.path.join(FISH, argv[argv.index("--sheet") + 1])
    want = PASS_ANCHORS + [TARGET]
    rows = []
    for sp in want:
        got = [r for r in species_rows(sheet_pat.replace("*_r.png", f"{sp}_r.png")) ]
        if got:
            rows.append((sp,) + got[0][1:])
        else:
            print(f"MISSING sheet for {sp}")
            return 2
    print(f"{'species':22s} {'n':>3s}  INK(mean a)  STRI(DoG rms)")
    for sp, n, ink, stri in rows:
        print(f"{sp:22s} {n:3d}  {ink:9.3f}  {stri:10.4f}")
    anchors = [r for r in rows if r[0] in PASS_ANCHORS]
    tgt = next(r for r in rows if r[0] == TARGET)
    ink_ok = all(tgt[2] < a[2] for a in anchors)
    stri_ok = all(tgt[3] < a[3] for a in anchors)
    spread_ok = max(a[2] for a in anchors) > min(a[2] for a in anchors)
    pink, pstri = photo_stri_reference()
    print(f"\nphoto fan reference:   INK {pink:.3f}  STRI {pstri:.4f}")
    trow = next(r for r in rows if r[0] == TARGET)
    print(f"flame_angel vs photo:  INK x{trow[2] / pink:.2f}  STRI x{trow[3] / pstri:.2f}")
    if ink_ok and stri_ok and spread_ok:
        print("\nCALIBRATION HELD (anchors rank as witnessed).")
        print(f"VERDICT: flame_angel is LAST on INK and STRI - the complaint fish "
              f"measurably carries less pigment and less ray contrast than every "
              f"human-witnessed anchor. The metric now measures what the human saw.")
        return 0
    print("\nCALIBRATION FAILED ({}{}{}): anchors do not rank as witnessed - "
          "NO-VERDICT; this metric is indicted, not the fish.".format(
              "INK " if not ink_ok else "", "STRI " if not stri_ok else "",
              "spread " if not spread_ok else ""))
    return 2


if __name__ == "__main__":
    sys.exit(main())
