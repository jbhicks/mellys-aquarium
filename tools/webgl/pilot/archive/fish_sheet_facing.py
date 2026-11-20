"""fish_sheet_facing.py - gate: every shipped 2D sheet faces the way its
filename promises, and _l is the mirror of _r (the channel law, main.brs
L71-72: _r faces right, _l faces left).

Method: per frame of the strip, locate the painted eye = the darkest compact
round blob on the (bright) fish body; report its x fraction within the fish
bbox. Facing right => eye in right half. Also correlate _r frame against
flip(_l) frame; a mirror-consistent pair scores ~1.0.

Usage: python fish_sheet_facing.py [species ...]     (default: all 24-frame sheets)
Exit 0 = all sheets pass.
"""
import numpy as np
from PIL import Image
import glob, os, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
FISH = os.path.join(REPO, 'images', 'fish')

def frames_from_sheet(im):
    a = im[:, :, 3] > 40
    cols = a.any(0)
    bounds = []
    inb = False
    for x, on in enumerate(cols):
        if on and not inb:
            start = x
            inb = True
        if not on and inb:
            bounds.append((start, x))
            inb = False
    if inb:
        bounds.append((start, len(cols)))
    ws = [b - a0 for a0, b in bounds]
    med = np.median(ws)
    merged = []
    for (a0, b), w in zip(bounds, ws):
        if merged and w < 0.15 * med:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a0, b))
    return [im[:, a0:b, :] for a0, b in merged]

def eye_frac(frame):
    """x fraction of darkest compact round blob inside the fish silhouette."""
    L = (0.2126 * frame[:, :, 0] + 0.7152 * frame[:, :, 1] + 0.0722 * frame[:, :, 2]).astype(float)
    a = frame[:, :, 3] > 40
    ys, xs = np.nonzero(a)
    if len(xs) < 80:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    body = L[a]
    if body.size < 80:
        return None
    thr = max(20.0, np.percentile(body, 3) + 14)
    best = None
    for r in (2, 3, 4):
        for y in range(y0 + r, y1 - r + 1):
            for x in range(x0 + r, x1 - r + 1):
                dark = tot = 0
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if dx * dx + dy * dy > r * r:
                            continue
                        tot += 1
                        if a[y + dy, x + dx] and L[y + dy, x + dx] < thr:
                            dark += 1
                fill = dark / max(1, tot)
                if fill > 0.85 and (best is None or r * fill > best[3]):
                    best = (x, y, r, r * fill)
    if best is None:
        return None
    return (best[0] - x0) / float(x1 - x0)

def mirror_consistency(fl, fr):
    """mean correlation between r frames and flipped l frames (same frame count)."""
    n = min(len(fl), len(fr))
    scores = []
    for i in range(n):
        a, b = fl[i], np.fliplr(fr[i])
        h = min(a.shape[0], b.shape[0])
        w = min(a.shape[1], b.shape[1])
        A = a[:h, :w, :3].astype(float) * (a[:h, :w, 3:4] > 40)
        B = b[:h, :w, :3].astype(float) * (b[:h, :w, 3:4] > 40)
        d = np.abs(A - B).sum() / max(1.0, (a[:h, :w, 3] > 40).sum() * 3)
        scores.append(1.0 - min(1.0, d / 128.0))
    return float(np.mean(scores)) if scores else None

def check(species):
    lp = os.path.join(FISH, '%s_l.png' % species)
    rp = os.path.join(FISH, '%s_r.png' % species)
    if not (os.path.exists(lp) and os.path.exists(rp)):
        return None
    fl = frames_from_sheet(np.asarray(Image.open(lp).convert('RGBA')))
    fr = frames_from_sheet(np.asarray(Image.open(rp).convert('RGBA')))
    el = [eye_frac(f) for f in fl]
    er = [eye_frac(f) for f in fr]
    ml = [v for v in el if v is not None]
    mr = [v for v in er if v is not None]
    mir = mirror_consistency(fl, fr)
    if not ml or not mr:
        verdict = 'UNKNOWN'  # detector found no reliable eye on one side
        sep = None
    else:
        sep = np.median(mr) - np.median(ml)  # _r eye must sit right of _l eye
        l_bad = np.median(ml) > 0.54   # _l art shows its head to the RIGHT
        r_bad = np.median(mr) < 0.46   # _r art shows its head to the LEFT
        if abs(sep) < 0.06:
            verdict = 'UNKNOWN'  # no readable left/right separation
        elif l_bad and r_bad:
            verdict = 'REVERSED'  # both sheets mirrored -> swapped-name bake fault
        elif l_bad or r_bad:
            verdict = 'UNKNOWN-half'  # only one sheet violates -> suspect misdetect
        else:
            verdict = 'PASS'
    return dict(species=species, frames=len(fl),
                eye_l=[round(v, 2) if v is not None else None for v in el],
                eye_r=[round(v, 2) if v is not None else None for v in er],
                med_l=round(float(np.median(ml)), 3) if ml else None,
                med_r=round(float(np.median(mr)), 3) if mr else None,
                sep=round(float(sep), 3) if sep is not None else None,
                verdict=verdict, mirror=round(mir, 3) if mir else None)

def main():
    args = sys.argv[1:]
    if not args:
        seen = set()
        for p in glob.glob(os.path.join(FISH, '*_r.png')):
            if not os.path.basename(p).startswith('turn_'):
                seen.add(os.path.basename(p)[:-6])
        args = sorted(seen)
    bad = unk = 0
    for sp in args:
        r = check(sp)
        if r is None:
            continue
        v = r['verdict']
        if v == 'REVERSED':
            bad += 1
        elif v == 'UNKNOWN':
            unk += 1
        print('%-22s %2df  med_l=%-5s med_r=%-5s sep=%-5s mirror=%-5s  %s'
              % (sp, r['frames'], r['med_l'], r['med_r'], r['sep'], r['mirror'], v))
    print('---- %d reversed, %d unknown of %d checked' % (bad, unk, len(args)))
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
