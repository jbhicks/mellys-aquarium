"""One-time fix (v0.21.1): the 3D-pipeline sheets were shipped nose-LEFT in
the _r files, but the repo convention (swim.py, PROMPTS.md) is nose-RIGHT
in _r. Swaps every _r/_l pair under images/fish (including turn_* sheets):
each file becomes the mirror of itself, which restores the convention.

Usage: python tools/fish-3d/fix_facing.py
"""
import glob
import os

pairs = []
for p in glob.glob("images/fish/*_r.png"):
    q = p.replace("_r.png", "_l.png")
    if os.path.exists(q):
        pairs.append((p, q))

for r, l in pairs:
    with open(r, "rb") as f:
        rb = f.read()
    with open(l, "rb") as f:
        lb = f.read()
    with open(r, "wb") as f:
        f.write(lb)
    with open(l, "wb") as f:
        f.write(rb)
    print("swapped", os.path.basename(r), "<->", os.path.basename(l))
print("done,", len(pairs), "pairs")
