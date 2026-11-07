"""Check that every `_r` sheet faces right, with the right frame order.

The engine loads `<species>_r.png` and expects it to face RIGHT with the
swim cycle in order; the `_l` sheet is the renderer's own output (nose
left). `fix_sheet_order.py` rebuilds `_r` from `_l` cell by cell, so the
two must be exact per-frame mirrors.

A fleet re-render once wrote the two the other way round and shipped twelve
nose-left sheets (every fish swimming backwards). This check is the guard
against that: it compares each `_r` against the per-frame mirror of its
`_l` and reports anything that does not line up.

Usage: python tools/fish-3d/check_facing.py
Exit code 0 = all good, 1 = mismatches found.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FISH = os.path.join(ROOT, "images", "fish")


def mirror_each(img, n):
    w, h = img.size
    cw = w // n
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(n):
        cell = img.crop((i * cw, 0, (i + 1) * cw, h))
        out.paste(cell.transpose(Image.FLIP_LEFT_RIGHT), (i * cw, 0))
    return out


def diff(a, b):
    if a.size != b.size:
        return 100.0
    x = np.asarray(a).astype(int)
    y = np.asarray(b).astype(int)
    d = np.abs(x - y).sum(axis=2)
    return 100.0 * float((d > 24).sum()) / max(d.size, 1)


bad = 0
for r in sorted(glob.glob(os.path.join(FISH, "*_r.png"))):
    name = os.path.basename(r)
    l = r[: -len("_r.png")] + "_l.png"
    if not os.path.exists(l):
        print("SKIP", name, "(no _l sheet)")
        continue
    n = 3 if name.startswith("turn_") else 6
    right = Image.open(r).convert("RGBA")
    left = Image.open(l).convert("RGBA")
    if right.size[0] % n or left.size[0] % n:
        print("SKIP", name, "width not divisible by", n)
        continue
    want = mirror_each(left, n)
    d = diff(right, want)
    status = "ok" if d < 1.0 else "MISMATCH"
    if d >= 1.0:
        bad += 1
    print("%-8s %-26s vs per-frame mirror of _l: %.2f%% differ" % (status, name, d))

print(("FAIL: %d sheet(s) do not match" % bad) if bad else "all sheets face right with the right order")
sys.exit(1 if bad else 0)
