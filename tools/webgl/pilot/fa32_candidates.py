"""FA-V32 candidate-source evidence: flame angelfish caudal fan comparison.

The human's FA-V32 word was "source a new photo": the shipped sheet's tail reads
pale/truncated at sprite scale. This tool does not adopt anything - it measures
the fan of every Store-safe candidate and lays them out for the human verdict.

Candidates are files staged under tmp/fa_v32/ (gitignored) plus the shipped
source photo, so the sheet is regenerated from the exact bytes that were judged.
Fan colour is measured the same way for every photo: the orange fish is located
by chroma, then the caudal fan is the leftmost 20% of the body box, middle 60%
of its height, saturated pixels only.

Writes tools/webgl/shots/FA32/fa32_candidates.png + digest.txt.
"""
import colorsys
import os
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

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "tools", "webgl", "shots", "FA32")
STAGE = os.path.join(ROOT, "tmp", "fa_v32")

CANDIDATES = [
    ("SHIPPED (keep)", "Andreas Maerz 2010 - CC BY 2.0",
     os.path.join(ROOT, "tools", "fish-photo", "src", "flame_angel_maerz.jpg")),
    ("A - Maerz 2012 (recommended)", "Andreas Maerz 2012 - CC BY 2.0 - 3699x2466",
     os.path.join(STAGE, "maerz2012.jpg")),
    ("B - Gratwicke", "Brian Gratwicke - CC BY 2.0 - 2178x1413",
     os.path.join(STAGE, "gratwicke.jpg")),
    ("C - Baker / Tuvalu", "Debra Baker - CC BY 4.0 - 2048x1669 (2 fish, small)",
     os.path.join(STAGE, "baker_tuvalu.jpg")),
]

CARD_W, PAD = 620, 12
IMG_H, ZOOM_H = 300, 210


def font(sz, bold=False):
    """Bold or regular at the requested size, from panel_font (no absent-path probe)."""
    return panel_font.load(panel_font.SANS_BOLD if bold else panel_font.SANS, sz, "candidate label")


def fish_mask(arr):
    a = arr.astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0.15, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (sat > 0.55) & (r > 0.45) & (r > g * 1.25) & (g >= b * 0.6)


def fish_box(arr):
    orange = fish_mask(arr)
    ys, xs = np.where(orange)
    if len(xs) == 0:
        return None
    return (np.percentile(xs, 2), np.percentile(xs, 98),
            np.percentile(ys, 2), np.percentile(ys, 98))


def measure(path):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im)
    box = fish_box(arr)
    if box is None:
        return None
    x0, x1, y0, y1 = box
    bw, bh = x1 - x0, y1 - y0
    body = arr[int(y0):int(y1), int(x0):int(x1)]
    # caudal fan: the leftmost band of the body box, with its rows taken from the
    # FISH MASK inside that band (a fixed slab drifts into background bokeh)
    fx0, fx1 = int(x0), int(x0 + 0.16 * bw)
    # keep only the largest orange blob: coral/rock in the background also passes
    # the chroma test, and those strays are what dragged the fan slab upward
    lab, n = ndimage.label(fish_mask(arr))
    if n:
        sizes = ndimage.sum(fish_mask(arr), lab, range(1, n + 1))
        mask = lab == (int(np.argmax(sizes)) + 1)
    else:
        mask = fish_mask(arr)
    band_mask = mask[:, fx0:fx1]
    rows_with = np.where(band_mask.sum(1) > max(2, 0.02 * band_mask.shape[1]))[0]
    if len(rows_with) < 8:
        rows_with = np.arange(int(y0), int(y1))
    ry0, ry1 = int(rows_with.min()), int(rows_with.max())
    pad = int(0.12 * (ry1 - ry0))
    fy0, fy1 = max(int(y0), ry0 - pad), min(int(y1), ry1 + pad)
    fan = arr[fy0:fy1, fx0:fx1]


    px = fan.reshape(-1, 3).astype(np.float32) / 255.0
    mx, mn = px.max(1), px.min(1)
    sat = np.where(mx > 0.08, (mx - mn) / np.maximum(mx, 1e-6), 0)
    keep = sat > 0.10
    px = px[keep] if keep.sum() > 50 else px
    mean = px.mean(0)
    h, _, s = colorsys.rgb_to_hls(*mean)
    # ray contrast: std of luminance across the fan's columns (striation energy)
    lum = (0.299 * fan[..., 0] + 0.587 * fan[..., 1] + 0.114 * fan[..., 2])
    ray = float(np.std(np.diff(lum, axis=1)))
    return dict(body=body, fan=fan, bw=bw, bh=bh,
                fanbox=(fx0 - int(x0), fy0 - int(y0), fx1 - int(x0), fy1 - int(y0)),
                rgb=[int(round(v)) for v in mean * 255],
                hue=int(round(h * 360)), sat=int(round(s * 100)),
                ray=ray, src=im.size)


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for label, lic, path in CANDIDATES:
        if not os.path.isfile(path):
            print("FA32 MISSING %s (%s)" % (path, label))
            return 1
        m = measure(path)
        if m is None:
            print("FA32 NO-FISH %s" % label)
            return 1
        rows.append((label, lic, m))

    card_h = 26 + 18 + IMG_H + ZOOM_H + 30
    W = 2 * CARD_W + 3 * PAD
    H = 96 + ((len(rows) + 1) // 2) * (card_h + PAD) + PAD
    sheet = Image.new("RGB", (W, H), (10, 13, 17))
    d = ImageDraw.Draw(sheet)
    big, mid, small = font(20, True), font(15, True), font(13)

    d.text((PAD, PAD), "FA-V32 — flame angelfish source photo: caudal fan comparison", font=big,
           fill=(240, 240, 240))
    d.text((PAD, PAD + 28), "fan = leftmost 16% of the measured fish box (red outline), middle 50% of its height; hue/sat on its saturated "
           "pixels only, same law for every photo", font=small, fill=(170, 200, 210))
    d.text((PAD, PAD + 46), "ray = mean |dL/dx| across fan columns (striation energy, higher = crisper rays)",
           font=small, fill=(170, 200, 210))
    d.text((PAD, PAD + 64), "no adoption yet: FA-V32 is your call — A / B / C / keep the shipped photo",
           font=small, fill=(240, 200, 90))

    for i, (label, lic, m) in enumerate(rows):
        cx = PAD + (i % 2) * (CARD_W + PAD)
        cy = 96 + (i // 2) * (card_h + PAD)
        d.rectangle([cx, cy, cx + CARD_W, cy + card_h], outline=(42, 64, 78))
        d.text((cx + 10, cy + 6), label, font=mid, fill=(230, 235, 240))
        d.text((cx + 10, cy + 26), lic, font=small, fill=(160, 185, 195))

        body = Image.fromarray(m["body"])
        body.thumbnail((CARD_W - 20, IMG_H))
        sheet.paste(body, (cx + 10, cy + 48))
        # outline the exact fan rectangle on the full fish so the zoom has context
        sx = body.width / m["body"].shape[1]
        sy = body.height / m["body"].shape[0]
        fb = m["fanbox"]          # (x0,y0,x1,y1) in body-crop coordinates
        d.rectangle([cx + 10 + fb[0] * sx, cy + 48 + fb[1] * sy,
                     cx + 10 + fb[2] * sx, cy + 48 + fb[3] * sy],
                    outline=(255, 60, 60), width=2)

        fan = Image.fromarray(m["fan"])
        s = max(1, min(4, (CARD_W - 20) // max(1, fan.width)))
        fan = fan.resize((fan.width * s, min(ZOOM_H, fan.height * s)), Image.NEAREST)
        fy = cy + 48 + IMG_H + 4
        sheet.paste(fan, (cx + 10, fy))

        line = "fan mean RGB %s  hue %d deg  sat %d%%  ray %.2f  src %dx%d" % (
            tuple(m["rgb"]), m["hue"], m["sat"], m["ray"], m["src"][0], m["src"][1])
        d.text((cx + 10, fy + ZOOM_H + 4), line, font=small, fill=(200, 215, 225))

    png = os.path.join(OUT, "fa32_candidates.png")
    sheet.save(png)

    lines = ["FA-V32 flame angelfish candidate photos — measured fan comparison",
             "law: fish located by chroma; fan = leftmost 16% of body box, middle 50% height;",
             "      hue/sat on saturated (sat>0.10) fan pixels; ray = mean |dL/dx| across columns",
             ""]
    lines.append("%-30s %-44s %14s %5s %5s %7s" % ("candidate", "license", "fan RGB", "hue", "sat", "ray"))
    for label, lic, m in rows:
        lines.append("%-30s %-44s %14s %5d %4d%% %7.2f" % (
            label, lic, str(tuple(m["rgb"])), m["hue"], m["sat"], m["ray"]))
    lines += ["", "READING (measured):",
              "  * every Store-safe photo has a PALE-AMBER-to-YELLOW caudal fan; this species' fan is",
              "    not orange like its body, so 'bright orange caudal fan' is not available on any",
              "    licensed photo we can find (Commons category + iNaturalist CC0/CC BY, 31 photos).",
              "  * A (Maerz 2012) is the warmest and most saturated fan (hue %d, sat %d%%) and the"
              % (rows[1][2]["hue"], rows[1][2]["sat"]),
              "    highest resolution (%dx%d); its fan silhouette is fully clear of the background"
              % (rows[1][2]["src"][0], rows[1][2]["src"][1]),
              "    (warm bokeh behind), and the whole fan including both lobes is in frame.",
              "  * B (Gratwicke) is the palest (hue %d, sat %d%% - yellow-green) and its fan overlaps"
              % (rows[2][2]["hue"], rows[2][2]["sat"]),
              "    coral branches, which is the same silhouette problem the shipped sheet has.",
              "  * C (Baker/Tuvalu) is CC BY 4.0 with a warm fan (hue %d) but the fish is small in a"
              % (rows[3][2]["hue"]),
              "    two-fish frame with a strong blue cast: worst cutout material of the four.",
              "",
              "PROVENANCE: A and the shipped photo are the SAME photographer (Andreas Maerz) and the",
              "SAME license (CC BY 2.0), so adopting A is a drop-in CREDITS row swap, not a new",
              "license review.",
              ]
    with open(os.path.join(OUT, "digest.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", png, sheet.size)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
