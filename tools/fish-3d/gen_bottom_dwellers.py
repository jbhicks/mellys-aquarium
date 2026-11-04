"""Generates src art for the bottom dwellers (v0.22.0): moray eel, garden
eel, crab. Side-profile photoreal-ish bakes on the repo's magenta chroma
key, same framing as tools/fish-photo/src. (The image-gen account is out
of budget; these are drawn procedurally instead and logged in PROMPTS.md.)

Usage: python tools/fish-3d/gen_bottom_dwellers.py [outdir]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

outdir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "tools/fish-3d/src")
os.makedirs(outdir, exist_ok=True)
W, H = 1600, 1000
BG = (205, 24, 122)  # the magenta the keyer samples fine

def synth_canvas():
    im = Image.new("RGB", (W, H), BG)
    return im, ImageDraw.Draw(im)

def save(im, name):
    p = os.path.join(outdir, name)
    im = im.resize((1024, round(1024 * H / W)), Image.LANCZOS)
    im.save(p, quality=92)
    print("wrote", p)

# ---------------------------------------------------------------- moray
# spotted moray: dark mottled ribbon body with cream spots, curled S pose
rng = np.random.default_rng(2311)
im, d = synth_canvas()
# spine: a lazy S across the frame (nose right)
pts = []
for t in np.linspace(0, 1, 160):
    x = 150 + 1250 * t
    y = 470 + 180 * math.sin(t * 2.4 * math.pi) * (0.35 + 0.65 * abs(t - 0.1))
    pts.append((x, y))
# body radius along the spine: plump mid-body, thin near tail
for i in range(len(pts) - 1):
    (x1, y1), (x2, y2) = pts[i], pts[i + 1]
    t = i / (len(pts) - 1)
    r = (46 * (1 - 0.72 * t**1.5) + 12) * 1.0
    ang = math.atan2(y2 - y1, x2 - x1)
    for s in (-1, 1):
        ex1, ey1 = x1 + math.sin(ang) * r * s, y1 - math.cos(ang) * r * s
        ex2, ey2 = x2 + math.sin(ang) * r * s, y2 - math.cos(ang) * r * s
        d.polygon([ex1, ey1, ex2, ey2, x2, y2], fill=tuple(int(c) for c in (70, 66, 58)))
# leopard spots + subtle mottle
spots = []
for _ in range(2600):
    i = int(rng.random() * (len(pts) - 1))
    x, y = pts[i]
    t = i / (len(pts) - 1)
    r = (46 * (1 - 0.72 * t**1.5) + 12)
    sx = x + rng.normal(0, r * 0.5)
    sy = y + rng.normal(0, r * 0.5)
    if r * 0.8 > math.hypot(sx - x, sy - y) * 0.9:
        rad = rng.integers(2, 5)
        if rng.random() < 0.62:
            spots.append((sx, sy, rad, (16, 15, 13)))       # dark mottle
        else:
            spots.append((sx, sy, rad, (214, 196, 168)))    # cream spots
# draw as small ellipses, clipped strictly to the body mask
body = Image.new("L", (W, H), 0)
bd = ImageDraw.Draw(body)
for i in range(len(pts) - 1):
    (x1, y1), (x2, y2) = pts[i], pts[i + 1]
    t = i / (len(pts) - 1)
    r = (46 * (1 - 0.72 * t**1.5) + 12)
    ang = math.atan2(y2 - y1, x2 - x1)
    for sgn in (-1, 1):
        bd.line([x1 + math.sin(ang) * r * sgn, y1 - math.cos(ang) * r * sgn,
                 x2 + math.sin(ang) * r * sgn, y2 - math.cos(ang) * r * sgn],
                fill=255, width=int(2 * r))
mi = np.asarray(body, np.float32) / 255.0
for sx, sy, rad, col in spots:
    if mi[min(int(sy), H - 1), min(int(sx), W - 1)] < 0.35:
        continue  # outside the body: skip (no chroma bleed)
    d.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=col)
# head at the ribbon's end, oriented along its tangent
hx, hy = pts[-1]
tanj = pts[-1][1] - pts[-2][1]
d.ellipse([hx - 60, hy - 62, hx + 62, hy + 62], fill=(112, 104, 90))
d.ellipse([hx - 56, hy - 52, hx + 44, hy + 44], fill=(126, 118, 102))
d.ellipse([hx - 44, hy - 44, hx + 40, hy + 38], fill=(78, 72, 62))   # face front
d.ellipse([hx - 58, hy + 12, hx + 34, hy + 46], fill=(52, 48, 44))   # jaw
d.ellipse([hx - 4, hy - 46, hx + 22, hy - 20], fill=(244, 226, 104)) # amber eye
d.ellipse([hx + 4, hy - 40, hx + 16, hy - 28], fill=(16, 12, 6))     # pupil
# top-light shading: brighten the upper body, darken the belly edges
shad = Image.new("RGB", (W, H), (0, 0, 0))
sd = ImageDraw.Draw(shad)
for yy in range(H):
    f = abs(H / 2 - yy) / (H / 2)
    c = int(30 * (1 - f) ** 1.5)
    sd.line([0, yy, W, yy], fill=(c, int(c * 0.98), int(c * 0.9)))
shad = shad.filter(ImageFilter.GaussianBlur(40))
base = np.asarray(im).astype(np.float32)
sh = np.asarray(shad).astype(np.float32)
im = Image.fromarray(np.uint8(np.clip(base * 0.92 + sh * 0.5, 0, 255)))
im = im.filter(ImageFilter.GaussianBlur(0.8))
save(im, "moray.jpg")

# ------------------------------------------------------------- garden eel
im, d = synth_canvas()
# vertical slender ribbon: soft body with radius-varying discs along the
# spine (no hard bands), then blurred; spots kept small and soft too
pts = []
for t in np.linspace(0, 1, 70):
    x = 720 + 64 * math.sin(t * math.pi * 0.9)
    y = 150 + 720 * t
    pts.append((x, y))
for i in range(len(pts)):
    x, y = pts[i]
    t = i / (len(pts) - 1)
    r = 44 * (1 - 0.5 * t) + 16
    shade = int(150 + 14 * math.sin(t * 7 * math.pi))
    d.ellipse([x - r, y - 14, x + r, y + 14],
              fill=(shade, shade - 2, shade - 16))
d.ellipse([700, 122, 806, 210], fill=(172, 166, 150))   # head
d.ellipse([714, 130, 792, 202], fill=(184, 176, 158))   # head top
d.ellipse([726, 132, 766, 176], fill=(196, 178, 58))    # yellow eye ring
d.ellipse([738, 142, 758, 166], fill=(20, 18, 12))      # pupil
d.ellipse([748, 148, 758, 158], fill=(240, 236, 220))   # catchlight
# dark spots + faint stripe drawn directly on the fish body (no gray layer:
# that salved the background gray in the first pass)
for _ in range(300):
    t = rng.random()
    y = 150 + 700 * t
    r = 44 * (1 - 0.5 * t) + 16
    x = 720 + 60 * math.sin(t * math.pi) + rng.normal(0, r * 0.3)
    rad = rng.integers(3, 5)
    d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(46, 44, 38))
d.line([716, 162, 698, 870], fill=(48, 46, 40), width=5)
im = im.filter(ImageFilter.GaussianBlur(0.8))
save(im, "garden_eel.jpg")

# -------------------------------------------------------------- sally crab
im, d = synth_canvas()
# side view scuttling crab: dome carapace, legs, claw
d.ellipse([560, 430, 1050, 720], fill=(196, 74, 26))    # carapace
d.ellipse([650, 500, 960, 660], fill=(214, 96, 40))     # shell highlight
d.ellipse([560, 520, 640, 640], fill=(206, 118, 60))    # left claw arm
d.ellipse([590, 470, 660, 560], fill=(220, 120, 52))    # claw pincer
d.polygon([596, 545, 662, 512, 660, 556], fill=(150, 60, 22))
d.ellipse([820, 640, 1060, 800], fill=(200, 92, 34))    # back claw arm
d.ellipse([1000, 590, 1080, 690], fill=(220, 122, 50))
# legs down-right
for k in range(4):
    y0 = 610 + k * 26
    x0 = 560 + k * 22
    d.line([x0, y0, x0 - 70, y0 + 60], fill=(170, 66, 24), width=10)
    d.line([x0 - 70, y0 + 60, x0 - 120, y0 + 130], fill=(150, 56, 20), width=7)
    d.line([1000 - k * 6, 690 + k * 16, 1046, y0 + 60], fill=(178, 70, 26), width=9)
    d.line([1046, y0 + 60, 1096, y0 + 116], fill=(154, 58, 22), width=6)
# eye stalks (side view crabs have them at the shell front)
d.ellipse([600, 470, 628, 500], fill=(20, 16, 12))
d.ellipse([704, 452, 742, 492], fill=(20, 16, 12))
d.ellipse([636, 478, 700, 508], fill=(20, 16, 12))
# carapace speckle + shine, softened with a blur pass for photoreal-ish skin
for _ in range(700):
    x = rng.uniform(580, 1040)
    y = rng.uniform(440, 710)
    if rng.random() < 0.6:
        d.ellipse([x, y, x + rng.integers(2, 5), y + rng.integers(1, 3)],
                  fill=(128, 40, 12))
    else:
        d.ellipse([x, y, x + rng.integers(2, 5), y + rng.integers(1, 3)],
                  fill=(240, 140, 70))
# soft top light: brighten the shell top, cool shadow under the belly
sh = Image.new("RGB", (W, H), (0, 0, 0))
shd = ImageDraw.Draw(sh)
shd.ellipse([540, 380, 1120, 700], fill=(34, 16, 4))     # highlights on top
shd.ellipse([560, 600, 1060, 820], fill=(0, 8, 14))      # shadow below
sh = sh.filter(ImageFilter.GaussianBlur(60))
arr = np.asarray(im).astype(np.float32)
sarr = np.asarray(sh).astype(np.float32)
im = Image.fromarray(np.uint8(np.clip(arr * 0.9 + sarr * 0.6, 0, 255)))
im = im.filter(ImageFilter.GaussianBlur(0.8))
save(im, "crab.jpg")
print("bottom-dweller srcs done")
