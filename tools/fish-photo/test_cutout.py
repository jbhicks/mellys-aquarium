"""Regression tests for cutout.py keying (minted by the spotfin reference round,
2026-11-14, when a warm-border-median background crashed key_dominance on a
np.max over an empty channel set - belize/gratwicke class).

Laws:
  1. Chroma backgrounds (green screen, all three modes incl. --no-fill plants path
     and --transl) must be BYTE-IDENTICAL to the goldens taken with the pre-fix
     code - the neutral-background guard must not touch a real key. The goldens in
     testdata/ were produced by `git show <fix>^:...cutout.py` on the synthetics
     this file regenerates (deterministic seed).
  2. Neutral/warm and black backgrounds must not crash and must key the synthetic
     fish solid inside / empty outside, keeping the enclosed dark marking
     (ocellus-style) fully solid AND dark (hole-filled, not painted body colour).

Run:  python tools/fish-photo/test_cutout.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cutout import key  # noqa: E402


def synthetics():
    """(green, warm, black) RGB uint8 arrays: same ellipse fish + enclosed dark
    ocellus at centre (y=100,x=110) rx8/ry6, on three border backgrounds.
    Byte-identical to the files the goldens were minted from (seed 7, stream
    order green->warm->black)."""
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:240, 0:320]
    body = (((xx - 160) / 110) ** 2 + ((yy - 120) / 60) ** 2) < 1
    ocell = (((xx - 110) / 8) ** 2 + ((yy - 100) / 6) ** 2) < 1
    im = np.zeros((240, 320, 3), np.uint8)
    im[..., 1] = 200; im[..., 0] = 60; im[..., 2] = 70
    im[body] = [230, 210, 40]; im[body & ocell] = [30, 28, 25]
    n = lambda s: rng.normal(0, s, im.shape)
    green = np.clip(im + n(4), 0, 255).astype(np.uint8)
    im2 = im.copy(); im2[~body] = [170, 150, 130]
    warm = np.clip(im2 + n(4), 0, 255).astype(np.uint8)
    im3 = np.zeros((240, 320, 3), np.uint8)
    im3[body] = [230, 210, 40]; im3[body & ocell] = [30, 28, 25]
    black = np.clip(im3 + n(2), 0, 255).astype(np.uint8)
    return green, warm, black


green, warm, black = synthetics()
fails = 0

# 1. chroma-path byte-identity vs pre-fix goldens (CLI recipe: key -> crop -> quantise)
for img, name, transl, fill in ((green, 'gold_green.png', 0.0, True),
                                (green, 'gold_green_nofill.png', 0.0, False),
                                (green, 'gold_green_transl.png', 0.6, True)):
    F, a, med = key(img.astype(np.uint8), transl=transl, fill=fill)
    got = np.dstack([F, a])
    ys, xs = np.nonzero(a > 0.01)
    y0, y1 = max(ys.min() - 6, 0), ys.max() + 7
    x0, x1 = max(xs.min() - 6, 0), xs.max() + 7
    out = (np.clip(got, 0, 1)[y0:y1, x0:x1] * 255 + 0.5).astype(np.uint8)
    ref = np.asarray(Image.open(os.path.join(HERE, 'testdata', name)).convert('RGBA'))
    same = out.shape == ref.shape and (out == ref).all()
    print('%-24s chroma golden byte-identical: %s' % (name, 'PASS' if same else 'FAIL'))
    fails += 0 if same else 1

# 2. warm + black backgrounds: no crash, matte sane, enclosed dark marking kept
for tag, img in (('warm', warm), ('black', black)):
    try:
        F, a, med = key(img, fill=True)
        solid = a > 0.5
        core = (slice(110, 130), slice(150, 170))   # deep inside the fish blob
        mk = (slice(99, 102), slice(107, 113))      # core of the enclosed dark marking
        ring = (slice(95, 106), slice(102, 118))    # whole marking region
        lum = F @ [0.2126, 0.7152, 0.0722]
        hole = (~solid)[ring]                        # marking keyed out? must be empty
        lit = int((lum[mk] > 0.4).sum())             # marking painted LIGHT? must be 0
        ok = solid[core].all() and not hole.any() and lit == 0 and solid.mean() < 0.5
        print('%-24s no-crash matte sane: %s (solid %.0f%%, marking-hole px %d, marking-lit px %d)' % (
            tag, 'PASS' if ok else 'FAIL', 100 * solid.mean(), int(hole.sum()), lit))
        fails += 0 if ok else 1
    except Exception as e:
        print('%-24s CRASH: %s' % (tag, e))
        fails += 1

print('test_cutout: %s' % ('ALL PASS' if fails == 0 else '%d FAIL' % fails))
sys.exit(1 if fails else 0)
