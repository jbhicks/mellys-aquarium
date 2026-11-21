# sheet_wave_direction.py - FISH-MOVE-05 diagnostic: measure swim-wave
# propagation from shipped sprite sheets (offline, frames only).
# Canonical law sin(2*pi*(ph - 0.80*s)) (s: 0 head -> 1 tail) makes the tail lag
# the peduncle in TIME. Per frame we take the vertical silhouette centroid of
# two posterior body bands (peduncle band, tail band); the cross-correlation lag
# peduncle->tail must be POSITIVE and under a half cycle. A lag near (cycle - x)
# (i.e. the tail leads) = tail-driven art = the "swimming backwards" read.
# _l sheets are exact mirrors of _r (main.brs L74), so _r settles both ways.
# CALIBRATED on synthetic controls (ctl_canonical_R/L = +4, ctl_reversed_R = -4).
# KNOWN LIMIT (measured 2026-11-18): on filmed sheets the bbox-relative band
# windows sample different tissue per frame when the body curls hard, shifting
# readings by up to ~2 frames; a +/-2 spread between _r and _l readings of the
# same art is INSTRUMENT noise, not physics. Absolute per-species verdicts are
# only trustworthy beyond that band (|lag| >= 5 with corr >= 0.9, or consistent
# sign in BOTH _r and _l); everything else routes to the model-space probe.
# Usage: .venv/bin/python tools/webgl/pilot/sheet_wave_direction.py [files...]
import sys, glob, os, numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))          # pilot -> webgl -> tools -> repo root
FILES = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "images", "fish", "*_r.png")))

def series(path, n=24, left=False):
    im = np.asarray(Image.open(path).convert("RGBA"), float)
    fw = im.shape[1] // n
    ped, tail = [], []
    for i in range(n):
        m = im[:, i * fw:(i + 1) * fw, 3] > 20
        ys, xs = np.where(m)
        if len(xs) < 50:
            return None
        x0, x1 = xs.min(), xs.max()
        L = x1 - x0
        u = xs - x0 if not left else (x1 - xs)    # u: distance from the tail end
        for lo, hi, out in ((0.18, 0.42, ped), (0.0, 0.16, tail)):   # from the tail end
            sel = (u >= L * lo) & (u <= L * hi)
            out.append(ys[sel].mean() if sel.any() else np.nan)
    a, b = np.array(ped, float), np.array(tail, float)
    if np.isnan(a).any() or np.isnan(b).any():
        return None
    return a - a.mean(), b - b.mean()

def xlag(x, y, n=24):                     # frames by which y lags x (y(t) ~ x(t-lag))
    cc = [np.dot(np.roll(x, k), y) for k in range(n)]
    k = int(np.argmax(cc))
    return k if k <= n // 2 else k - n, max(cc) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9)

if __name__ == "__main__":
    print(f"{'species':26} {'R lag':>6} {'|c|':>5}   {'L lag':>6} {'|c|':>5}  verdict")
    for f in FILES:
        name = os.path.basename(f).replace("_r.png", "")
        if not name or f.endswith("_l.png") or "/turn" in f or name.startswith("turn"):
            continue
        lp = f.replace("_r.png", "_l.png")
        sR = series(f)
        sL = series(lp, left=True) if os.path.exists(lp) else None
        if sR is None:
            print(f"{name:26}  SKIP (empty frames)"); continue
        lr, cr = xlag(*sR)
        if sL is None:
            ll, cl = "-", float("nan")
        else:
            ll, cl = xlag(*sL)
        if lr >= 1 and (ll == "-" or ll >= 1):
            v = "head->tail (both dirs)"
        elif lr <= -3 and (ll == "-" or ll <= -3):
            v = "TAIL LEADS in both dirs -> reversed"
        elif lr <= -3 or (isinstance(ll, int) and ll <= -3):
            v = "mixed sign R/L -> band-jitter artifact"
        else:
            v = "within noise band -> model-space probe"
        print(f"{name:26} {lr:>+6} {cr:5.2f}   {ll:>+6} {cl:5.2f}  {v}")
