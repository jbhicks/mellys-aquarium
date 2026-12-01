#!/usr/bin/env python3
"""FA09-T3e — measured A/B/C(+photo) for the localized caudal-fin REPINT.

Reuses the sibling T3c/T3d zone contract (fa09_tail_measure: per-frame content
bbox, caudal 30% LEFT zone for the right-facing _r sheet, opaque px, mean of
frame means) plus the T3d rock classifier: Euclidean distance < 60 from the
brown-rock anchor (137, 72.6, 73.9) in 8-bit RGB. MEASURE ONLY: bakes nothing,
edits nothing. Writes the verdict frame tools/webgl/shots/FA09/fa09_ab3.png:
4 tiles [PHOTO tail crop | BEFORE shipped | geometry-only | fin_fill].
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import fa09_tail_measure as tm  # shared zone math: frames/content_bbox/CELL_W

BASE = tm.BASE                                                # git HEAD copy
GEOM = "/tmp/opencode/fa09_t3d/geometry_only_r.png"          # md5 8984dea...
FINF = os.path.join(HERE, "out", "flame_angel_r.png")        # candidate
CARD = os.path.join(HERE, "cut", "flame_angel.png")
OUT = os.path.join(ROOT, "tools", "webgl", "shots", "FA09", "fa09_ab3.png")
ROCK_RGB = np.array([137.0, 72.6, 73.9])                     # T3d anchor
ROCK_R = 60.0                                                # T3d radius
TAIL_CROP = 0.32                                             # card-zone width fraction (matches swim.py)


def zone_frames(sheet):
    """Per frame: boolean mask of the caudal-30% zone (opaque px), same contract
    as tm.tail_zone_mean, kept so the rock classifier shares one definition."""
    out = []
    for f in tm.frames(sheet):
        x0, x1, y0, y1 = tm.content_bbox(f[..., 3])
        w3 = tm.TAIL_FRAC * (x1 - x0 + 1)
        cols = np.arange(f.shape[1])
        mask = (f[..., 3] > tm.MIN_ALPHA) & (np.arange(f.shape[0])[:, None] <= y1)
        mask &= (cols < x0 + w3)[None, :]
        out.append((f, mask))
    return out


def measure(sheet):
    """(rock fraction %, mean RGB) averaged over frames; mean RGB is the same
    statistic tm.sheet_tail_mean prints, so anchors carry over directly."""
    rocks, means = [], []
    for f, mask in zone_frames(sheet):
        px = f[mask][:, :3].astype(np.float64)
        if not len(px):
            continue
        means.append(px.mean(0))
        rock = np.linalg.norm(px - ROCK_RGB, axis=-1) < ROCK_R
        rocks.append(100.0 * rock.sum() / len(px))
    return float(np.mean(rocks)), tuple(np.mean(means, 0))


def tail_crop(sheet, frame_idx=0):
    """Left-32% caudal crop of one sprite cell (content bbox, full height)."""
    f = tm.frames(sheet)[frame_idx]
    x0, x1, y0, y1 = tm.content_bbox(f[..., 3])
    xa = int(x0 + TAIL_CROP * (x1 - x0 + 1))
    return f[y0:y1 + 1, x0:xa]


def card_crop():
    im = np.asarray(Image.open(CARD).convert("RGBA"))
    x0, x1, y0, y1 = tm.content_bbox(im[..., 3])
    xa = int(x0 + TAIL_CROP * (x1 - x0 + 1))
    return im[y0:y1 + 1, x0:xa]


def scaled(arr, h, resample):
    im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    w = max(1, int(round(im.width * h / im.height)))
    return im.resize((w, h), resample)


def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def main():
    for p in (BASE, GEOM, FINF, CARD):
        if not os.path.exists(p):
            raise SystemExit("FA09-T3e FAIL: missing input %s" % p)
    rb, gb = [], []
    fmt = lambda t: "(%.1f, %.1f, %.1f)" % t
    res = {}
    for tag, path in (("baseline", BASE), ("geometry-only", GEOM), ("fin_fill", FINF)):
        rock, mean = measure(path)
        res[tag] = (rock, mean)
        print("FA09-T3e %-13s tail-zone rock=%5.1f%%  mean RGB=%s" % (tag, rock, fmt(mean)))
    r_f, m_f = res["fin_fill"]
    met = (r_f <= 10.0) and (m_f[0] >= 165.0) and (m_f[2] <= 110.0)
    print("FA09-T3e ACCEPTANCE rock<=10%%=%s R>=165=%s B<=110=%s -> MET=%s"
          % (r_f <= 10.0, m_f[0] >= 165.0, m_f[2] <= 110.0, met))
    # ---- verdict frame: [PHOTO tail crop | BEFORE shipped | geometry-only | fin_fill]
    H = 300
    tiles = [(card_crop(), "PHOTO caudal crop (source card)", "", Image.LANCZOS),
             (tail_crop(BASE), "BEFORE shipped  rock %.1f%%" % res["baseline"][0],
              "mean " + fmt(res["baseline"][1]), Image.NEAREST),
             (tail_crop(GEOM), "geometry-only  rock %.1f%%" % res["geometry-only"][0],
              "mean " + fmt(res["geometry-only"][1]), Image.NEAREST),
             (tail_crop(FINF), "fin_fill  rock %.1f%%" % r_f,
              "mean " + fmt(m_f), Image.NEAREST)]
    ups = [scaled(a, H, r) for a, _, _, r in tiles]
    lab_f, sub_f = font(17), font(15)
    pad, lab_h = 16, 52
    ws = [u.width for u in ups]
    W = pad * (len(ups) + 1) + sum(ws)
    canvas = Image.new("RGB", (W, pad + lab_h + H + pad), (12, 26, 32))
    dr = ImageDraw.Draw(canvas)
    x = pad
    for u, (_, lab, sub, _) in zip(ups, tiles):
        bg = Image.new("RGBA", u.size, (12, 26, 32, 255))
        bg.alpha_composite(u)
        canvas.paste(bg.convert("RGB"), (x, pad + lab_h))
        dr.text((x + 2, pad), lab, fill=(235, 240, 242), font=lab_f)
        if sub:
            dr.text((x + 2, pad + 22), sub, fill=(150, 200, 215), font=sub_f)
        x += u.width + pad
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    canvas.save(OUT)
    print("wrote %s (%dx%d)" % (os.path.relpath(OUT, ROOT), W, canvas.height))
    print("FA09-T3e AB3 OK")


if __name__ == "__main__":
    main()
