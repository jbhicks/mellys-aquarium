#!/usr/bin/env python3
"""sail_env_probe.py - FISH-ART-02 envelope-ridge detector, offline calibration.

The two-axis thin-membrane law (render_fish.py, GATES stage 1) cannot see a long
LOW sail sitting ON the body (tang dorsal/anal): such a region admits a full
horizontal segment AND (continuing down through the body) a full vertical one.
GATES owes an "envelope-ridge detector": morphological OPENING of the silhouette
by a disk of radius r keeps exactly the thick torso (a disk fits) and drops the
low sail (no disk fits inside a ridge of height < r); ridge = mask & ~opened.
Union with the two-axis law flags the sail base without painting the flank.

Pure numpy (the export runs under Blender's bpy python: scipy is not bundled).
This probe calibrates r on the 10 prepared masks: sail capture vs body-core
false positives (the <=0.10% law of the two-axis calibration).

Usage: sail_env_probe.py [--panel OUT.png] [r_frac ...]
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKINS = os.path.join(ROOT, "..", "fish-3d", "build", "skins")


def h_runs(m):
    """run-length of True ending at each pixel, along rows."""
    out = np.zeros_like(m, dtype=np.int32)
    for c in range(m.shape[1]):
        out[:, c] = np.where(m[:, c], (out[:, c - 1] if c else 0) + 1, 0)
    return out


def disk_open(m, r):
    """morphological opening of bool mask by a disk of radius r (numpy only)."""
    r = int(r)
    if r <= 1:
        return m.copy()
    rl = h_runs(m)                      # horizontal run ENDING at (y,x)
    H, W = m.shape
    er = np.ones_like(m)
    for dy in range(-r, r + 1):
        w = int(np.floor(np.sqrt(r * r - dy * dy)))
        ysrc = np.clip(np.arange(H) + dy, 0, H - 1)   # row y+dy
        # cond: rl[y+dy, x+w] >= 2w+1  (segment [x-w, x+w] ends at/before x+w
        # with length 2w+1 -> run ENDING at x+w may overshoot left edge? run
        # ending at x+w with length >= 2w+1 guarantees segment inside mask)
        cond = rl[np.ix_(ysrc, np.clip(np.arange(W) + w, 0, W - 1))] >= 2 * w + 1
        # and the row must actually exist un-clipped
        bad = (np.arange(H) + dy < 0) | (np.arange(H) + dy >= H)
        if bad.any():
            cond[bad, :] = False
        er &= cond
    # dilate the erosion by the same disk, clipped to mask
    op = np.zeros_like(m)
    for dy in range(-r, r + 1):
        w = int(np.floor(np.sqrt(r * r - dy * dy)))
        if w >= W:
            continue
        src = er[np.clip(np.arange(H) + dy, 0, H - 1), :]
        bad = (np.arange(H) + dy < 0) | (np.arange(H) + dy >= H)
        # horizontal window OR of width 2w+1 via cumsum
        cs = np.cumsum(src, axis=1)
        idx = np.arange(W)
        right = np.clip(idx + w, 0, W - 1)
        leftm1 = idx - w - 1
        acc = cs[:, right] - np.where(leftm1 >= 0, cs[:, np.clip(leftm1, 0, W - 1)], 0)
        acc[bad, :] = 0
        op |= acc >= 1
    return op & m


def h_open(m, length):
    r = max(1, int(length))
    rl = h_runs(m)
    fits = rl >= r
    core = np.zeros_like(m)
    for k in range(r):
        core[:, :m.shape[1] - k] |= fits[:, k:]
    return core


def two_axis_zone(m):
    H, W = m.shape
    return m & ~(h_open(m, 0.06 * W) & h_open(m.T, 0.13 * H).T)


def masks():
    for p in sorted(glob.glob(os.path.join(SKINS, "*.loft.npz"))):
        stem = os.path.basename(p).replace("_skin.loft.npz", "")
        if "_v2" in stem or "_webgl" in stem:
            continue
        yield stem, np.load(p, allow_pickle=True)["mask"]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    panel = None
    if "--panel" in sys.argv:
        panel = sys.argv[sys.argv.index("--panel") + 1]
        args = [a for a in args if a != panel]
    radii = [float(a) for a in args] or [0.08, 0.11, 0.13, 0.15, 0.18]
    ms = list(masks())
    print("disk radius as fraction of body HEIGHT:")
    hdr = "%-20s" % "species" + "".join("%9s" % ("r=%.2f" % r) for r in radii)
    print(hdr)
    results = {}
    for stem, m in ms:
        H = m.shape[0]
        zone2 = two_axis_zone(m)
        core = h_open(m, 0.20 * m.shape[1]) & h_open(m.T, 0.25 * H).T  # thick flank CORE (FP probe)
        row = []
        for r in radii:
            env = disk_open(m, max(2, r * H))
            ridge = (m & ~env) & ~zone2          # NEW flags only
            new = ridge.sum() / max(m.sum(), 1)
            fp = (ridge & core).sum() / max(core.sum(), 1)
            row.append((new, fp))
        results[stem] = (zone2, row)
        print("%-20s" % stem + "".join("%6.2f%%/%4.2f%%" % (100 * n, 100 * f) for n, f in row))
    print("cell = new-ridge share of mask / false positives in thick flank core")
    if panel:
        imgs = []
        for stem, m in ms:
            H, W = m.shape
            zone2 = two_axis_zone(m)
            env = disk_open(m, 0.13 * H)
            ridge = (m & ~env) & ~zone2
            rgb = np.zeros((H, W, 3), np.uint8)
            rgb[m] = (70, 70, 90)
            rgb[zone2] = (60, 200, 90)
            rgb[ridge] = (240, 200, 40)
            im = Image.fromarray(rgb)
            im.thumbnail((430, 430))
            imgs.append((stem, im))
        from PIL import ImageDraw
        cols = 3
        w = max(i.width for _, i in imgs)
        h = max(i.height for _, i in imgs)
        grid = Image.new("RGB", (cols * w + 20, ((len(imgs) + cols - 1) // cols) * (h + 20) + 10), (16, 18, 30))
        d = ImageDraw.Draw(grid)
        for i, (nm, im) in enumerate(imgs):
            x, y = (i % cols) * w, (i // cols) * (h + 20)
            grid.paste(im, (x, y))
            d.text((x + 2, y + h + 2), nm, fill=(220, 220, 220))
        grid.save(panel)
        print("panel:", panel, "(green=two-axis today, yellow=NEW envelope ridge)")


if __name__ == "__main__":
    main()
