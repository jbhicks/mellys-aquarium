#!/usr/bin/env python3
"""delit_composite.py - two-source composited de-lit albedo (FISH-ART-06 program).

WHY. Single sources fail opposite ways: a live photo cannot be keyed (scene light
sits inside the pigment boundary - humuhumu attempt B ate the dark bars), and a
preserved specimen flat-lights perfectly but carries preservative pigment
(attempt A rejected on art grounds). The de-lit albedo is therefore a DERIVATIVE
of both sources: STRUCTURE + flat light from the specimen (its own L), live PIGMENT
mapped in from the live photo (a,b chroma + the HIGH-PASS of its L - the dark
band/saddle are luminance features; the low-pass of live L is the scene light we
are removing), real pupil painted on the specimen eye. No RNG, no hidden state:
same input bytes -> same output md5 (asserted by double run).
STATUS 2026-11-20: first output REJECTED at the rig evidence gate for
humuhumu (DECISION-LOG) - kept as the program's derivation tool pending a
better live source (a curved live fish defeats the 3-point affine).

Pipeline contract: run on the ORIGINAL specimen photo (white background keys
cleanly); the output is a de-lit "photo" that goes through the normal
prep_fish_skin.py law exactly like any other src image.

Usage: delit_composite.py <specimen_photo> <live_photo> <out.png>
Landmarks are for Rhinecanthus rectangulus SI + Gratwicke (attempt 1,
2026-11-20); a new species pair means new constants here, in review.
"""
import hashlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

# (nose tip, eye centre, caudal-fin base) in each source's pixel space,
# crosshair-verified 2026-11-20 on the originals
SPEC_LM = [(120, 800), (788, 446), (2230, 800)]          # specimen photo, nose LEFT
LIVE_W = 3228
LIVE_LM_RAW = [(3160, 1740), (2630, 1065), (968, 695)]    # live photo, nose RIGHT
EYE = (788, 446)                                           # specimen eye centre, photo px
PUPIL_R, IRIS_R = 55, 92
HP_SIGMA = 180    # live-space px; low-pass = scene light, high-pass = pigment contrast
IRIS_RGB, PUPIL_RGB, CATCH_RGB = (120, 74, 30), (10, 8, 8), (235, 240, 245)


def srgb_to_lab(rgb01):
    x = rgb01
    x = np.where(x > 0.04045, ((x + 0.055) / 1.055) ** 2.4, x / 12.92)
    X = (x @ np.array([0.4124564, 0.3575761, 0.1804375])) / (95.047 / 100)
    Y = x @ np.array([0.2126729, 0.7151522, 0.0721750])
    Z = (x @ np.array([0.0193339, 0.1191920, 0.9503041])) / (108.883 / 100)
    f = lambda t: np.cbrt(np.where(t > 216 / 24389, t, (841 / 108) * t + 4 / 29))
    fx, fy, fz = f(X), f(Y), f(Z)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def lab_to_srgb(lab):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    fy = (L + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200
    g = lambda t: np.where(t ** 3 > 216 / 24389, t ** 3, (t - 4 / 29) * (108 / 841))
    X = g(fx) * 95.047 / 100
    Y = g(fy)
    Z = g(fz) * 108.883 / 100
    M = np.array([[3.2404542, -1.5371385, -0.4985314],
                  [-0.9692660, 1.8760108, 0.0415560],
                  [0.0556434, -0.2040259, 1.0572252]])
    rgb = np.stack([X, Y, Z], -1) @ M.T
    rgb = np.where(rgb > 0.0031308,
                   1.055 * np.power(np.maximum(rgb, 0), 1 / 2.4) - 0.055, 12.92 * rgb)
    return np.clip(rgb, 0, 1)


def main():
    spec_p, live_p, out_p = sys.argv[1:4]
    spec = np.asarray(Image.open(spec_p).convert('RGB')).astype(np.float64) / 255
    live_img = Image.open(live_p).convert('RGB').transpose(Image.FLIP_LEFT_RIGHT)
    live = np.asarray(live_img).astype(np.float64) / 255
    lh, lw = live.shape[:2]
    assert lw == LIVE_W, 'live photo width changed: landmarks need re-checking'
    assert np.abs(lab_to_srgb(srgb_to_lab(spec[:64, :64]))
                   - spec[:64, :64]).max() < 0.01, 'LAB round-trip drifted'
    H, W = spec.shape[:2]
    # point rows (3x2) -> homogeneous column matrices (3x3, cols = [x, y, 1])
    def cols(pts):
        return np.column_stack([pts[:, 0], pts[:, 1], np.ones(3)])
    Ppts = np.array(SPEC_LM, float)
    Qpts = np.array([(LIVE_W - 1 - x, y) for x, y in LIVE_LM_RAW], float)
    Pcols, Qcols = cols(Ppts), cols(Qpts)
    M = np.linalg.solve(Pcols.T, Qcols.T).T              # M @ p = q for all 3 LM
    assert np.allclose(M @ Pcols, Qcols), 'affine LM round-trip broken'
    ys, xs = np.mgrid[0:H, 0:W]
    qxy = np.stack([xs, ys, np.ones_like(xs)], -1) @ M.T
    qxf = np.clip(qxy[..., 0], 0, lw - 1)
    qyf = np.clip(qxy[..., 1], 0, lh - 1)
    x0 = np.floor(qxf).astype(int).clip(0, lw - 2)
    y0 = np.floor(qyf).astype(int).clip(0, lh - 2)
    wx = (qxf - x0)[..., None]
    wy = (qyf - y0)[..., None]
    def bilin(arr):
        return (arr[y0, x0] * (1 - wx) * (1 - wy) + arr[y0, x0 + 1] * wx * (1 - wy)
                + arr[y0 + 1, x0] * (1 - wx) * wy + arr[y0 + 1, x0 + 1] * wx * wy)
    live_lab = srgb_to_lab(live)
    # live photo's pigment contrast = its L minus scene light (a low-pass of it);
    # the black band and dark saddle are LUMINANCE features - chroma alone loses them
    live_l_hp = live_lab[..., 0] - ndimage.gaussian_filter(live_lab[..., 0], HP_SIGMA)
    chroma = bilin(live_lab)
    l_hp = bilin(live_l_hp[..., None])[..., 0]
    spec_lab = srgb_to_lab(spec)
    page = spec[[0, 0, -1, -1], [0, -1, 0, -1]].mean(0)
    inside = ndimage.binary_opening(
        ndimage.binary_fill_holes(np.sqrt(((spec - page) ** 2).sum(-1)) > 0.10),
        np.ones((9, 9)))
    new = spec_lab.copy()
    new[..., 0] = np.where(inside, spec_lab[..., 0] + l_hp, spec_lab[..., 0])
    new[..., 1:] = np.where(inside[..., None], chroma[..., 1:], spec_lab[..., 1:])
    out = lab_to_srgb(new)
    img = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    ex, ey = EYE
    dr.ellipse([ex - IRIS_R, ey - IRIS_R, ex + IRIS_R, ey + IRIS_R], fill=IRIS_RGB)
    dr.ellipse([ex - PUPIL_R, ey - PUPIL_R, ex + PUPIL_R, ey + PUPIL_R], fill=PUPIL_RGB)
    dr.ellipse([ex - PUPIL_R // 3, ey - PUPIL_R // 2, ex + PUPIL_R // 6, ey - PUPIL_R // 8],
               fill=CATCH_RGB)
    img.save(out_p)
    print('composite saved', out_p, 'md5', hashlib.md5(open(out_p, 'rb').read()).hexdigest()[:12])


if __name__ == '__main__':
    main()
