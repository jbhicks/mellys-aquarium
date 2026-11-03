"""Draws a world-coordinate grid over a grid_render.py output.
Usage: python tools/fish-3d/grid_overlay.py <render.png.json>
"""
import json
import sys
import math

import PIL.Image as plim
import PIL.ImageDraw as pdrw

png = sys.argv[1].replace(".json", "")
m = json.load(open(sys.argv[1]))
im = plim.open(png).convert("RGB")
d = pdrw.Draw(im)
w, hh = im.size
scale = m["scale"]
yc, zc = m["yc"], m["zc"]
ymin, zmin = m["ymin"], m["zmin"]


def ypx(y):
    return int((y - yc) / scale * w + w / 2)


def zpx(z):
    return int(hh / 2 - (z - zc) / (scale * hh / w) * hh)


for yz in range(math.floor(ymin), math.ceil(m["ymax"]) + 1):
    col = (255, 80, 80) if yz % 2 == 0 else (140, 140, 255)
    d.line([(ypx(yz), 0), (ypx(yz), hh)], fill=col, width=1)
    d.text((ypx(yz) + 3, 3), "y%d" % yz, fill=col)
for zz in range(math.floor(zmin), math.ceil(m["zmax"]) + 1):
    col = (255, 170, 70) if zz % 2 == 0 else (90, 210, 130)
    d.line([(0, zpx(zz)), (w, zpx(zz))], fill=col, width=1)
    d.text((4, zpx(zz) + 2), "z%d" % zz, fill=col)
im.save(png)
print("grid ->", png)
