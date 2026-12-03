#!/usr/bin/env python3
"""fa42_ab.py - FA-V42 A/B: shipped flame_angel sheet vs the Maerz-2012 re-cut.

The human's V-42 word adopted candidate A (Andreas Maerz 2012) on the strength of
a RAW-PHOTO fan measurement (ray energy 2.39 -> 5.89, tools/webgl/pilot/
fa32_candidates.py). That number is measured at 3699 px; the sheet the tank
actually plays is 105x85 with a ~101 px fish, a 31x downscale. This tool asks the
only question that ships: does the fan still read at SHEET scale, and what else
moved?

Bytes: shipped = `git show HEAD:images/fish/flame_angel_r.png` (never the working
tree, which a candidate run may have overwritten); candidate =
tools/fish-photo/out/flame_angel_r.png.

Metrics per frame, over opaque pixels only:
  fan_area   opaque px in the caudal band (left 24% of the fish box) / fish px
  fan_energy high-pass luminance RMS / mean luminance inside the fan band
             (scale-aware striation: fine ray structure, not low-frequency body
             shading) - the sheet-scale analogue of fa32's raw-photo ray energy
  fan_hue/sat  mean HSV of the fan band
  fish_w/h     silhouette box
  eye_dark   darkest 3x3-mean luminance in the eye third of the head / head mean
Writes shots/FA42/ab_fan.png (8x nearest fan zoom, both facings of frame 0),
shots/FA42/ab_cells.png (all frames, shipped above candidate) and digest.txt.

usage: .venv/bin/python tools/webgl/pilot/fa42_ab.py
"""
import colorsys
import hashlib
import os
import statistics as S
import subprocess
import sys
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably


import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "tools", "webgl", "shots", "FA42")
REL = "images/fish/flame_angel_r.png"
CAND = os.path.join(ROOT, "tools", "fish-photo", "out", "flame_angel_r.png")
W, H = 105, 85
BG = (18, 34, 54)


def font(sz, bold=False):
    name = "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"
    p = "/usr/share/fonts/liberation/" + name
    return ImageFont.truetype(p, sz) if os.path.exists(p) else panel_font.load(panel_font.SANS, 15, "label")


def shipped_bytes():
    """HEAD blob, not the working tree (a candidate run rewrites the tree)."""
    return subprocess.run(["git", "-C", ROOT, "show", "HEAD:" + REL],
                          capture_output=True, check=True).stdout


def cells(src):
    if isinstance(src, bytes):
        import io
        im = Image.open(io.BytesIO(src)).convert("RGBA")
    else:
        im = Image.open(src).convert("RGBA")
    n = im.size[0] // W
    return [im.crop((i * W, 0, (i + 1) * W, H)) for i in range(n)]


def composite(c):
    base = Image.new("RGBA", c.size, BG + (255,))
    return Image.alpha_composite(base, c).convert("RGB")


def measure(c):
    arr = np.asarray(c)
    al = arr[..., 3]
    ys, xs = np.nonzero(al > 128)
    if len(xs) < 50:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    rgb = np.asarray(composite(c), np.float32) / 255.0
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    op = al > 128
    fw = x1 - x0 + 1

    # caudal band = left 24% of the fish box
    fx1 = x0 + max(4, int(round(0.24 * fw)))
    band = op[:, x0:fx1]
    if band.sum() < 30:
        return None
    hp = lum - ndimage.gaussian_filter(lum, 1.6)
    fan_energy = float(np.sqrt(np.mean(hp[:, x0:fx1][band] ** 2)) /
                       max(1e-6, float(np.mean(lum[:, x0:fx1][band]))))
    px = rgb[:, x0:fx1][band]
    mx, mn = px.max(1), px.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    h, _, _ = colorsys.rgb_to_hls(*px.mean(0))

    # eye: darkest 3x3 mean inside the head quarter
    hx0 = x1 - int(round(0.30 * fw))
    head = np.where(op[:, hx0:x1 + 1], lum[:, hx0:x1 + 1], np.inf)
    small = ndimage.minimum_filter(head, 3)
    eye_dark = float(np.min(small))
    head_mean = float(np.mean(lum[:, hx0:x1 + 1][op[:, hx0:x1 + 1]]))
    return dict(fan_area=float(band.sum()) / float(op.sum()),
                fan_energy=round(fan_energy, 3),
                fan_hue=int(round(h * 360)), fan_sat=int(round(float(np.mean(sat)) * 100)),
                fish_w=int(fw), fish_h=int(y1 - y0 + 1),
                eye_ratio=round(eye_dark / max(1e-6, head_mean), 3))


def zoom_fan(c, z=8):
    arr = np.asarray(c)
    al = arr[..., 3]
    ys, xs = np.nonzero(al > 128)
    x0, x1 = xs.min(), xs.max()
    fw = x1 - x0 + 1
    crop = c.crop((max(0, x0 - 1), 0, x0 + max(6, int(0.34 * fw)), H))
    bg = Image.new("RGBA", crop.size, BG + (255,))
    return Image.alpha_composite(bg, crop).convert("RGB").resize(
        (crop.size[0] * z, crop.size[1] * z), Image.NEAREST)


def main():
    os.makedirs(OUT, exist_ok=True)
    sh = cells(shipped_bytes())
    ca = cells(CAND)
    rows = {"shipped": [measure(c) for c in sh], "candidate": [measure(c) for c in ca]}
    rows = {k: [r for r in v if r] for k, v in rows.items()}
    dig = []
    dig.append("FA42 A/B: shipped (HEAD) vs Maerz-2012 candidate -- %d frames each" %
               min(len(rows['shipped']), len(rows['candidate'])))
    dig.append("source: shipped=git HEAD:%s  candidate=tools/fish-photo/out/flame_angel_r.png" % REL)
    dig.append("md5 shipped %s  candidate %s" % (
        hashlib.md5(shipped_bytes()).hexdigest()[:12],
        hashlib.md5(open(CAND, 'rb').read()).hexdigest()[:12]))
    dig.append("")
    keys = ["fish_w", "fish_h", "fan_area", "fan_energy", "fan_hue", "fan_sat", "eye_ratio"]
    dig.append("%-10s %s" % ("", " ".join("%-11s" % k for k in keys)))
    summary = {}
    for name in ("shipped", "candidate"):
        med = {k: S.median([r[k] for r in rows[name]]) for k in keys}
        summary[name] = med
        dig.append("%-10s %s" % (name, " ".join("%-11s" % (
            round(med[k], 3) if isinstance(med[k], float) else med[k]) for k in keys)))
    dig.append("")
    dig.append("deltas (candidate - shipped):")
    for k in keys:
        d = summary["candidate"][k] - summary["shipped"][k]
        pct = (100.0 * d / summary["shipped"][k]) if summary["shipped"][k] else 0.0
        dig.append("  %-10s %+9.3f  (%+.1f%%)" % (k, d, pct))
    dig.append("")
    dig.append("fan_energy = high-pass luminance RMS / mean luminance in the caudal band")
    dig.append("(scale-aware striation at the 105x85 sheet, NOT the raw-photo ray energy)")

    # per-frame fan energy, both rows, so the median is auditable
    dig.append("")
    dig.append("per-frame fan_energy shipped  : %s" % [r["fan_energy"] for r in rows["shipped"]])
    dig.append("per-frame fan_energy candidate: %s" % [r["fan_energy"] for r in rows["candidate"]])

    # visual: 12 cells, shipped above candidate
    Z = 4
    cw, ch = W * Z, H * Z
    n = min(len(sh), len(ca))
    per = 4
    rws = (n + per - 1) // per
    canvas = Image.new("RGB", (per * (cw + 12) + 12, rws * 2 * (ch + 28) + 40), (10, 14, 20))
    d = ImageDraw.Draw(canvas)
    d.text((12, 10), "flame_angel 105x85 @12f  --  shipped (HEAD) above, Maerz-2012 candidate below",
           fill=(230, 230, 230), font=font(18, True))
    for i in range(n):
        cc, rr = i % per, i // per
        x = 12 + cc * (cw + 12)
        y = 40 + rr * 2 * (ch + 28)
        for j, (cs, lab) in enumerate(((sh, "shipped"), (ca, "candidate"))):
            comp = composite(cs[i]).resize((cw, ch), Image.LANCZOS)
            canvas.paste(comp, (x, y + j * (ch + 28)))
            d.text((x, y + j * (ch + 28) - 18), "f%d %s" % (i, lab),
                   fill=(200, 200, 200), font=font(14))
    canvas.save(os.path.join(OUT, "ab_cells.png"))

    # visual: fan zoom
    z = 10
    a, b = zoom_fan(sh[0], z), zoom_fan(ca[0], z)
    pad = 16
    fc = Image.new("RGB", (max(a.size[0], b.size[0]) + pad * 2,
                           a.size[1] + b.size[1] + 3 * pad + 40), (10, 14, 20))
    fd = ImageDraw.Draw(fc)
    fd.text((pad, 8), "caudal fan, frame 0, 10x nearest (shipped)", fill=(230, 230, 230), font=font(16, True))
    fc.paste(a, (pad, 34))
    fd.text((pad, 34 + a.size[1] + 10), "caudal fan, frame 0, 10x nearest (candidate)",
            fill=(230, 230, 230), font=font(16, True))
    fc.paste(b, (pad, 34 + a.size[1] + 36))
    fc.save(os.path.join(OUT, "ab_fan.png"))

    text = "\n".join(dig) + "\n"
    open(os.path.join(OUT, "digest.txt"), "w").write(text)
    print(text)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
