"""pigment_gate.py — dark-feature (landmark/pattern) preservation gate.

WHY (human-eye lesson, 2026-11-13 spotfin review): a species can pass every pose/
facing/gait/hole gate and still lose its DEFINING dark pattern - the spotfin eye band
was tone-compressed to invisibility (photo dark features at 0.44 of body median read
0.000 dark-frac in the baked art) while every metric stayed green. Tone erasure is
silent to geometry gates; measure pigment against the photo, for the whole fleet,
with the same window law everywhere - no per-species waivers.

Law (all in nose-LEFT coordinates; sheets folded):
  PHOTO: subject blob by colour distance from border water colour; dark features =
    pixels < DARKx x body-median. Reference stats: frac of body in the head window
    (x 0.05-0.45 from nose) that is dark, and their contrast (median lum / body med).
  SHEET (production 24-frame _r): same window on the alpha mask at the representative
    frame and at every frame's percentile-normalised... (lit median differs - so the
    test is RANK-based): same dark-frac the photo shows, and the contrast must not be
    worse than CONTRAST_CAP of body median, measured over all 24 frames (median).
  A species PASSES iff the sheet keeps at least MIN_KEEP of the photo's head-window
  dark coverage AND sheet contrast <= photo contrast + TOL (lit lift tolerance,
  fleet-calibrated). Species without a photo or without a detectable dark head
  feature (feature px < floor) are SKIPPED honestly (named).
Usage: python pigment_gate.py [stem ...]   (default: whole catalog with photos)
Exit 0 iff no FAIL.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
FISH = os.path.join(ROOT, 'images', 'fish')
DARKX = 0.75          # dark-feature threshold vs own body median (photo and sheet alike).
                      # Fleet calibration 2026-11-13: at the stricter 0.55 the filmic lift
                      # of a HEALTHY baked sheet (measured +0.08 contrast vs photo) makes
                      # coverage unachievable; 0.75 keeps the fault separation (erased
                      # spotfin 0.55 vs fleet floor 0.77) on one general law.
HEAD = (0.05, 0.45)   # head window, nose-left coords, fraction of body width
MIN_KEEP = 0.65       # sheet must show >= this fraction of the photo's head dark coverage
                      # (fleet floor measured 0.77, erased-art readings 0.00/0.55)
TOL = 0.28            # allowed contrast lift above the photo's (filmic rig + retone)
FLOOR_PX = 30         # below this the photo has no real dark feature -> skip

# species whose sheets face RIGHT (the _r contract): fold x = W-1-x
CATALOG_RIGHT = True


def photo_subject(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    lum = a.sum(2)
    border = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3),
                             a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    m = np.linalg.norm(a - bg[None, None], axis=2) > 90
    lab, k = ndimage.label(m)
    if k == 0:
        return None, None
    sz = np.bincount(lab.ravel()); sz[0] = 0
    sub = lab == int(sz.argmax())
    if sub.sum() < 2000:
        return None, None
    ys, xs = np.where(sub)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    sub = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    # nose-side law (prep_fish_skin span law, in-blob): the end with the SMALLER
    # vertical span is the snout. Photos are authored either way, so the gate
    # folds them to nose-LEFT - a fixed assumption once read a right-facing photo
    # as "no dark head feature" (yellow_tang, 2026-11-13).
    w = sub.shape[1]
    def span(cols):
        s = [np.where(sub[:, c])[0].size for c in cols]
        return float(np.median([x for x in s if x])) if any(s) else 0.0
    left = span(range(0, max(1, int(w * 0.08))))
    right = span(range(w - max(1, int(w * 0.08)), w))
    if right < left:                      # nose on the RIGHT -> fold
        a = a[:, ::-1]
        sub = sub[:, ::-1]
    return a, sub


def head_dark(rgb, mask):
    """(head dark frac, contrast, n px) in nose-left coords."""
    lum = rgb.sum(2)
    med = np.median(lum[mask])
    xs = np.where(mask.any(0))[0]
    x0, x1 = xs.min(), xs.max()
    cols = np.arange(rgb.shape[1])
    inwin = ((cols - x0) / max(1, x1 - x0) >= HEAD[0]) & ((cols - x0) / max(1, x1 - x0) < HEAD[1])
    win = mask.copy()
    win[:, ~inwin] = False
    dk = win & (lum < DARKX * med)
    zone = win.sum()
    return (dk.sum() / max(1, zone),
            float(np.median(lum[dk])) / med if dk.sum() >= 5 else 1.0,
            int(dk.sum()))


def _photo_alias():
    """Reuse the exposure probe's single-source-of-truth alias map (regex, no import of its heavy body)."""
    src = open(os.path.join(HERE, 'fish_photo_fidelity.py'), encoding='utf-8').read()
    import re
    m = re.search(r'PHOTO_ALIAS = \{([^}]*)\}', src)
    d = {}
    if m:
        for k, v in re.findall(r"'([^']+)'\s*:\s*'([^']+)'", m.group(1)):
            d[k] = v
    return d


PHOTO_ALIAS = _photo_alias()


def run(stem, sheet_dir=None):
    pp = os.path.join(PHOTO, PHOTO_ALIAS.get(stem, stem) + '.jpg')
    sp = os.path.join(sheet_dir or FISH, stem + '_r.png')
    if not os.path.exists(pp):
        return (stem, 'SKIP', 'no photo', None)
    if not os.path.exists(sp):
        return (stem, 'SKIP', 'no sheet', None)
    img, sub = photo_subject(pp)
    if img is None:
        return (stem, 'SKIP', 'photo subject not isolated', None)
    pfrac, pcon, pn = head_dark(img, sub)
    if pn < FLOOR_PX:
        return (stem, 'SKIP', 'photo has no dark head feature (%d px)' % pn, None)
    im = Image.open(sp).convert('RGBA')
    W, H = im.size
    n = 24
    cw = W // n
    fracs, cons = [], []
    for i in range(n):
        a = np.asarray(im.crop((i * cw, 0, (i + 1) * cw, H)))
        m = a[..., 3] > 8
        if m.sum() < 300:
            continue
        rgb = a[..., :3].astype(int)[:, ::-1]        # fold: right-facing -> nose-left
        m = m[:, ::-1]
        f, c, _ = head_dark(rgb, m)
        fracs.append(f)
        cons.append(c)
    if not fracs:
        return (stem, 'SKIP', 'no usable cells', None)
    sfrac, scon = float(np.median(fracs)), float(np.median(cons))
    keep = sfrac / max(1e-9, pfrac)
    ok = keep >= MIN_KEEP and scon <= pcon + TOL
    verdict = 'PASS' if ok else 'FAIL'
    detail = 'photo head-dark %.3f (con %.2f, n%d) | sheet %.3f (con %.2f) keep %.0f%% tol +%.2f' % (
        pfrac, pcon, pn, sfrac, scon, 100 * keep, TOL)
    return (stem, verdict, detail, ok)


def main(stems=None):
    d = os.environ.get('PIGMENT_SHEETS')       # optional dir override (candidate review)
    catalog = stems or sorted(f[:-len('_r.png')] for f in os.listdir(FISH)
                              if f.endswith('_r.png') and not f.startswith('turn_'))
    fails = []
    for stem in catalog:
        stem, verdict, detail, ok = run(stem, d)
        print('%-20s %-5s %s' % (stem, verdict, detail))
        if verdict == 'FAIL':
            fails.append(stem)
    print('\npigment gate: %s' % ('OK' if not fails else 'FAILED: ' + ', '.join(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main([a for a in sys.argv[1:] if not a.startswith('--')] or None))
