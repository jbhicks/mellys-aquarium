"""Audit every shipped fish sheet: is it real art, a black frame, or a degenerate one?

WHY. The objective's first clause is photo-realism, and the worst way a fish can fail it is to render as a
black silhouette. There is an open board row claiming HEAD contains opaque black sheets, so rather than repeat
that claim (or trust it), measure all of them: per-file luminance distribution, alpha coverage, and frame
count from the strip geometry. A baked sheet is an N-frame horizontal strip; a sheet whose frames are identical
is a frozen fish, and one whose alpha is fully opaque is a rectangle with a fish drawn on it, so both are
scored too.
"""
import os
import sys

import numpy as np
from PIL import Image

FISH = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'images', 'fish'))


def stat_one(path):
    im = Image.open(path)
    has_alpha = im.mode in ("RGBA", "LA", "P")
    a = np.asarray(im.convert("RGBA"), dtype=np.float64)
    rgb = a[:, :, :3]
    alpha = a[:, :, 3]
    L = rgb[:, :, 0] * 0.2126 + rgb[:, :, 1] * 0.7152 + rgb[:, :, 2] * 0.0722
    vis = alpha > 8
    nvis = int(vis.sum())
    if nvis == 0:
        return dict(w=im.size[0], h=im.size[1], vis=0, Lmed=0, Lp95=0, amed=0, opaqueFrac=0,
                    frames=im.size[0] // max(im.size[1], 1), distinct=0, ink=0)
    Lv = L[vis]
    opaqueFrac = float((alpha[vis] > 240).sum()) / nvis
    # frames: strip is N squares side by side, so frame height = min dimension
    fw, fh = im.size
    frames = max(1, fw // fh)
    # per-frame content signature: mean luminance + visible fraction, to spot duplicated/frozen frames
    sig = []
    step = fw // frames
    for k in range(frames):
        sl = a[:, k * step:(k + 1) * step]
        m = sl[:, :, 3] > 8
        sig.append((round(float(sl[:, :, :3][m].mean()) if m.sum() else 0.0, 2),
                    round(float(m.mean()), 4)))
    distinct = len(set(sig))
    return dict(w=fw, h=fh, vis=nvis, Lmed=float(np.median(Lv)), Lp95=float(np.percentile(Lv, 95)),
                amed=float(np.median(alpha[vis])), opaqueFrac=opaqueFrac, frames=frames,
                distinct=distinct, ink=float(nvis / (fw * fh)), sig=sig)


def main():
    files = sorted(f for f in os.listdir(FISH) if f.lower().endswith(".png"))
    print("%-34s %6s %3s %7s %6s %6s %7s %8s %6s" % (
        "file", "px", "fr", "Lmed", "Lp95", "alpha", "opaque%", "ink%", "dFr"))
    print("-" * 96)
    problems = []
    for f in files:
        s = stat_one(os.path.join(FISH, f))
        if s["vis"] == 0:
            print("%-34s FULLY TRANSPARENT" % f)
            problems.append((f, "fully transparent"))
            continue
        print("%-34s %6d %3d %7.1f %6.1f %6.1f %7.1f %8.1f %6d" % (
            f, s["h"], s["frames"], s["Lmed"], s["Lp95"], s["amed"], 100 * s["opaqueFrac"],
            100 * s["ink"], s["distinct"]))
        if s["Lp95"] < 40:
            problems.append((f, "BLACK: p95 luminance %.1f" % s["Lp95"]))
        if s["distinct"] == 1 and s["frames"] > 1:
            problems.append((f, "all %d frames identical (frozen fish)" % s["frames"]))
        elif s["frames"] > 1 and s["distinct"] < s["frames"] * 0.6:
            problems.append((f, "only %d distinct of %d frames" % (s["distinct"], s["frames"])))
        if s["opaqueFrac"] > 0.97:
            problems.append((f, "alpha effectively opaque (%.0f%% solid)" % (100 * s["opaqueFrac"])))
    print("\nPROBLEMS: %d" % len(problems))
    for f, why in problems:
        print("   %-34s %s" % (f, why))
    if not problems:
        print("   (no black, frozen or opaque sheet in HEAD)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
