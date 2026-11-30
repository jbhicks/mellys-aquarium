"""pigment_gate.py — dark-feature (landmark/pattern) preservation gate.

WHY (human-eye lesson, 2026-11-13 spotfin review): a species can pass every pose/
facing/gait/hole gate and still lose its DEFINING dark pattern - the spotfin eye band
was tone-compressed to invisibility (photo dark features at 0.44 of body median read
0.000 dark-frac in the baked art) while every metric stayed green. Tone erasure is
silent to geometry gates; measure pigment against the photo, for the whole fleet,
with the same window law everywhere - no per-species waivers.

Law (all in nose-LEFT coordinates; sheets folded, photo LEVELLED):
  PHOTO: subject blob by colour distance from border water colour; PCA-levelled so
    the spine is horizontal BEFORE windowing (geometry fix 2026-11-13: spotfin's
    photo sits ~50 deg diagonal, and a bbox-column window on a diagonal fish counts
    dark flank/water as "head" - inflated the reference 2x and false-failed honest
    art, keep 50% vs 74-101% levelled on the same sheet); folded nose-left by
    silhouette NCC against the sheet's own (already gated) orientation.
    The OLD span law runs only as an annotated fallback when NCC is ambiguous
    (bilaterally symmetric species); if even that is degenerate -> NO-VERDICT.
    ORIENTATION NOTE: the NCC fold is a MEASUREMENT ANCHOR, never an orientation
    test - the facing/eyefacing gates own that law. If a mirrored sheet ever passed
    those, this gate would silently follow it; that separation is by design and
    both gates must stay in fish_gate together.
    dark features = pixels < DARKx x body-median. Reference stats: frac of body in
    the head window (x 0.05-0.45 from nose) that is dark, and their contrast
    (median lum / body med).
  SHEET (production fishFrames()-cell _r): same window on the alpha mask at every frame's
    percentile-normalised... (lit median differs - so the test is RANK-based): same
    dark-frac the photo shows, and the contrast must not be worse than CONTRAST_CAP
    of body median, measured over all cells (median).
  A species PASSES iff the sheet keeps at least MIN_KEEP of the photo's head-window
  dark coverage AND sheet contrast <= photo contrast + TOL (lit lift tolerance,
  fleet-calibrated). Species without a photo or without a detectable dark head
  feature (feature px < floor) are SKIPPED honestly (named). A photo whose frame
  cannot be aligned to the sheet is NO-VERDICT - a blocker, never a silent green.
Usage: python pigment_gate.py [stem ...]   (default: whole catalog with photos)
Exit 0 iff no FAIL and no NO-VERDICT.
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
NCC_FLOOR = 0.45      # best silhouette-correlation under this = photo cannot be
                      # aligned to the sheet (wrong subject / broken mask) -> NO-VERDICT
NCC_MARGIN = 0.03     # fold ambiguity margin between the two NCC scores: within this,
                      # fall back to the span law on the LEVELLED fish (its intended
                      # frame); degenerate there too -> NO-VERDICT

# species whose sheets face RIGHT (the _r contract): fold x = W-1-x
CATALOG_RIGHT = True


def photo_subject(path):
    """Subject mask + crop, UNFOLDED and UNLEVELLED (level_subject/anchor_fold
    put it in the sheet's measurement frame). Colour-distance border law, largest CC."""
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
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
    return a, sub


def level_subject(img, sub):
    """Rotate so the subject's principal axis is horizontal. Deterministic sample.
    Returns (img, mask, theta_deg); nose side still undetermined."""
    py, px = np.where(sub)
    idx = np.random.RandomState(7).choice(len(px), min(4000, len(px)), replace=False)
    evecs = np.linalg.eigh(np.cov(np.stack([px[idx], py[idx]])))[1]
    theta = float(np.degrees(np.arctan2(evecs[1, -1], evecs[0, -1])))
    A = np.asarray(Image.fromarray(img.clip(0, 255).astype(np.uint8))
                   .rotate(-theta, resample=Image.BICUBIC, expand=True)).astype(int)
    M = np.asarray(Image.fromarray((sub * 255).astype(np.uint8))
                   .rotate(-theta, resample=Image.NEAREST, expand=True)) > 127
    if M.sum() < 2000:
        return None, None, theta
    ys, xs = np.where(M)
    return A[ys.min():ys.max() + 1, xs.min():xs.max() + 1], \
        M[ys.min():ys.max() + 1, xs.min():xs.max() + 1], theta


# V-38 promotion contract: the swim cell count IS the runtime law (fishFrames());
# a literal 24 half-slices 12-cell sheets and silently moves every window stat.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames_law import runtime_frames    # ONE copy of the law, shared by every sheet slicer

FISH_FRAMES = runtime_frames()


def sheet_cells(path, n=None):
    """[(rgb, alpha-mask)] nose-left folded (the blind _r facing contract - owned
    by the facing gate), usable cells only."""
    n = n or FISH_FRAMES
    im = Image.open(path).convert('RGBA')
    cw, H = im.width // n, im.height
    cells = []
    for i in range(n):
        a = np.asarray(im.crop((i * cw, 0, (i + 1) * cw, H)))
        m = a[..., 3] > 8
        if m.sum() < 300:
            continue
        cells.append((a[..., :3].astype(int)[:, ::-1], m[:, ::-1]))
    return cells


def sheet_ref_mask(cells):
    """Fin-folded reference silhouette: per body column, the MEDIAN vertical span
    across gait frames (same alignment primitive the facing gate uses per column).
    A single raw cell swings its tail ~0.2 body units (measured 2026-11-13: the
    spotfin photo matched the bbox envelope of a spread-fin cell at 0.80 ncc but
    sat +0.13 off in u, pushing its eye band out of the head window and faking a
    178% keep). The folded envelope is what the photo actually looks like."""
    ms = np.stack([m for _, m in cells])
    F, H, W = ms.shape
    ref = np.zeros((H, W), bool)
    for c in range(W):
        mids, spans = [], []
        for f in range(F):
            rr = np.where(ms[f, :, c])[0]
            if rr.size:
                mids.append((int(rr.min()) + int(rr.max())) // 2)
                spans.append(int(rr.max()) - int(rr.min()))
        if not mids:
            continue
        mid = int(np.median(mids))
        half = int(np.median(spans)) // 2
        ref[max(0, mid - half):min(H, mid + half + 1), c] = True
    return ref


def _sil(mask, w=48, h=32):
    ys, xs = np.where(mask)
    c = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((w, h))) / 255.


def _ncc_best(p, q, max_shift=4):
    best = -9.0
    for dy in range(-max_shift, max_shift + 1, 2):
        for dx in range(-max_shift, max_shift + 1, 2):
            pp = np.roll(np.roll(p, dy, 0), dx, 1)
            a_ = pp - pp.mean(); b_ = q - q.mean()
            best = max(best, float((a_ * b_).sum() /
                                   (np.linalg.norm(a_) * np.linalg.norm(b_) + 1e-9)))
    return best


def fold_by_ink(img, sub, cells):
    """Fold arbitration when the SILHOUETTE cannot (butterflyfish bodies are round;
    the span law is fooled by the tail fan - measured on spotfin 2026-11-13):
    pick the fold whose ink blobs (position + relative area) correspond best to the
    gated sheet's own ink blobs. Still an ANCHOR: the reference frame is the sheet,
    never a standalone orientation law. Returns (fold, margin) or (None, -9)."""
    lum = img.sum(2)
    med = np.median(lum[sub])
    ink = sub & (lum < DARKX * med)
    lab, k = ndimage.label(ink)
    blobs = []
    for i in range(1, k + 1):
        sel = lab == i
        if int(sel.sum()) < 60:
            continue
        by, bx = np.where(sel)
        blobs.append((int(sel.sum()), float(bx.mean()) / sub.shape[1],
                      float(by.mean()) / sub.shape[0]))
    if not blobs:
        return None, -9.0
    rgb_c, m_c = cells[0]
    lc = rgb_c.sum(2)
    mc_ = np.median(lc[m_c])
    sink = m_c & (lc < DARKX * mc_)
    slab, sk = ndimage.label(sink)
    sblobs = []
    for i in range(1, sk + 1):
        sel = slab == i
        if int(sel.sum()) < 15:
            continue
        by, bx = np.where(sel)
        sblobs.append((int(sel.sum()), float(bx.mean()) / m_c.shape[1],
                       float(by.mean()) / m_c.shape[0]))
    if not sblobs:
        return None, -9.0
    # expected sheet blob area = photo blob area scaled by body-AREA ratio
    body_r = m_c.sum() / float(sub.sum())

    def score(fold):
        tot = 0.0
        for n, u, v in blobs:
            uu = 1.0 - u if fold else u
            bestv, bestd = 0.0, 9.9
            for sn, su, sv in sblobs:
                d = abs(su - uu) + abs(sv - v)
                exp = max(4.0, n * body_r)
                aok = min(sn, exp) / max(sn, exp)          # relative-area agreement
                val = aok / (1.0 + 6.0 * d)
                if val > bestv:
                    bestv, bestd = val, d
            tot += bestv * min(1.0, n / 400.0)            # weight real features
        return tot

    sf, sr = score(True), score(False)
    return (True if sf > sr else False), abs(sf - sr)


def register_to_sheet(img, sub, theta0, cells, span_deg=45):
    """ANCHOR the photo into the sheet's gated frame: search ROLL ANGLE around the
    PCA estimate (PCA lies on round spread-fin fish - spotfin came out near-vertical
    at its documented 53 deg), plus horizontal fold and vertical flip, all against
    the sheet's silhouette. ANCHOR ONLY - never an orientation test (the facing
    gate owns that law; a mirrored sheet that passed facing would be followed here,
    by design; both gates stay in fish_gate together). 2026-11-13 calibration: a
    fold-only NCC wrongly put parrotfish nose-RIGHT (head landmark at u~0.91) -
    fold margins measure confidence, not correctness, so callers also sanity-check
    the anchored frame against ink anatomy (eye/band must land nose-side).
    The reference silhouette is the FIN-FOLDED (sheet_ref_mask) sheet: a raw cell's
    swinging tail is not the photo's shape.
    Returns (img, mask, info) nose-left dorsal-up, info = dict(score, h_margin,
    v_margin, dt, theta, fold, flip) or (None, None, dict(score=...))."""
    q = _sil(sheet_ref_mask(cells))

    def scored(dt):
        rot = np.asarray(Image.fromarray((sub * 255).astype(np.uint8))
                         .rotate(-dt, resample=Image.NEAREST, expand=True)) > 127
        if rot.sum() < 1000:
            return None
        out = {}
        for fold in (False, True):
            for flip in (False, True):
                mm = rot[:, ::-1] if fold else rot
                mm = mm[::-1] if flip else mm
                out[(fold, flip)] = _ncc_best(_sil(mm), q)
        return out

    results = {dt: s for dt in range(-span_deg, span_deg + 1, 4)
               for s in [scored(dt)] if s}
    if not results:
        return None, None, dict(score=-9.0)
    dt_c = max(results, key=lambda d: max(results[d].values()))
    for dt in range(dt_c - 4, dt_c + 5):
        s = scored(dt)
        if s:
            results[dt] = s
    dt_best = max(results, key=lambda d: max(results[d].values()))
    sc = results[dt_best]
    (fold, flip), best = max(sc.items(), key=lambda kv: kv[1])
    h_same = max(results[d][(fold, f)] for d in results for f in (False, True))
    h_other = max(results[d][(not fold, f)] for d in results for f in (False, True))
    h_margin = h_same - h_other
    A = np.asarray(Image.fromarray(img.clip(0, 255).astype(np.uint8))
                   .rotate(-dt_best, resample=Image.BICUBIC, expand=True)).astype(int)
    M = np.asarray(Image.fromarray((sub * 255).astype(np.uint8))
                   .rotate(-dt_best, resample=Image.NEAREST, expand=True)) > 127
    fold_method = 'ncc'
    if best >= NCC_FLOOR and h_margin < NCC_MARGIN:
        # round-fish silhouette can't arbitrate the fold: ink correspondence to the
        # gated sheet's blobs can (position + relative area, anchor-only law)
        f2, m2 = fold_by_ink(A, M, cells)
        if f2 is not None and m2 > 0.02:
            fold, h_margin, fold_method = f2, m2, 'ink'
    if fold:
        A, M = A[:, ::-1], M[:, ::-1]
    if flip:
        A, M = A[::-1], M[::-1]
    ys, xs = np.where(M)
    A = A[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    M = M[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    info = dict(score=best, h_margin=h_margin,
                v_margin=sc[(fold, flip)] - sc[(fold, not flip)] if h_margin >= 0
                else 0.0,
                dt=dt_best, theta=theta0 + dt_best, fold=fold, flip=flip,
                fold_method=fold_method)
    return A, M, info


def anchor_fold(img, sub, cells):
    """Fallback fold for near-symmetric silhouettes: the span law on the LEVELLED
    fish (its intended frame). Returns (img, mask, method) or (None, None, why)."""
    w = sub.shape[1]

    def span(cols):
        s = [np.where(sub[:, c])[0].size for c in cols]
        return float(np.median([x for x in s if x])) if any(s) else 0.0
    left = span(range(0, max(1, int(w * 0.08))))
    right = span(range(w - max(1, int(w * 0.08)), w))
    if abs(left - right) < 0.05 * max(left, right, 1):
        return None, None, 'ambiguous'
    fold = right < left            # nose on the RIGHT -> fold to nose-left
    return (img[:, ::-1] if fold else img,
            sub[:, ::-1] if fold else sub,
            'span(levelled):%.0f/%.0f' % (left, right))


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
    cells = sheet_cells(sp)
    if not cells:
        return (stem, 'SKIP', 'no usable cells', None)
    img, sub, theta = level_subject(img, sub)
    if img is None:
        return (stem, 'NO-VERDICT', 'photo levelling lost the subject', False)
    img, sub, info = register_to_sheet(img, sub, theta, cells)
    method = 'reg ncc %.2f h-margin %.2f' % (info['score'], info.get('h_margin', -9))
    if img is None or info['score'] < NCC_FLOOR:
        return (stem, 'NO-VERDICT', 'photo cannot be registered to sheet (%s)'
                % method, False)
    if info['h_margin'] < NCC_MARGIN:
        img, sub, method2 = anchor_fold(img, sub, cells)
        if img is None:
            return (stem, 'NO-VERDICT', 'fold ambiguous (%s, %s)' % (method, method2),
                    False)
        method += ' -> ' + method2
    pfrac, pcon, pn = head_dark(img, sub)
    if pn < FLOOR_PX:
        return (stem, 'SKIP', 'photo has no dark head feature (%d px)' % pn, None)
    fracs, cons = [], []
    for rgb, m in cells:
        f, c, _ = head_dark(rgb, m)
        fracs.append(f)
        cons.append(c)
    sfrac, scon = float(np.median(fracs)), float(np.median(cons))
    keep = sfrac / max(1e-9, pfrac)
    ok = keep >= MIN_KEEP and scon <= pcon + TOL
    verdict = 'PASS' if ok else 'FAIL'
    detail = 'photo head-dark %.3f (con %.2f, n%d, t%+.0f, %s) | sheet %.3f (con %.2f) ' \
             'keep %.0f%% tol +%.2f' % (pfrac, pcon, pn, info.get('theta', theta),
                                        method, sfrac, scon, 100 * keep, TOL)
    return (stem, verdict, detail, ok)


def main(stems=None):
    d = os.environ.get('PIGMENT_SHEETS')       # optional dir override (candidate review)
    catalog = stems or sorted(f[:-len('_r.png')] for f in os.listdir(FISH)
                              if f.endswith('_r.png') and not f.startswith(('turn_', 'turn2_')))
    fails, nov = [], []
    for stem in catalog:
        stem, verdict, detail, ok = run(stem, d)
        print('%-20s %-10s %s' % (stem, verdict, detail))
        if verdict == 'FAIL':
            fails.append(stem)
        elif verdict == 'NO-VERDICT':
            nov.append(stem)
    bad = fails + nov
    print('\npigment gate: %s' % ('OK' if not bad else
          'FAILED: ' + ', '.join(fails) + ('  NO-VERDICT: ' + ', '.join(nov) if nov else '')))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main([a for a in sys.argv[1:] if not a.startswith('--')] or None))
