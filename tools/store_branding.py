#!/usr/bin/env python3
"""REL-05 in-package icons and splash screens, plus Store posters.

Composites production pixels only: images/scenery/bg_reef.png,
images/scenery/sand_floor.png, and one cruise cell (index 4 of 12) from
images/fish/yellow_tang_r.png and images/fish/queen_angelfish_r.png.

Shipped files (official developer.roku.com sizes, not the stale REL-05
336x210 / 248x140 story numbers):

  images/icon_hd.png     290x218
  images/icon_fhd.png    540x405
  images/splash_hd.png   1280x720
  images/splash_fhd.png  1920x1080

The four package files stay non-interlaced indexed PNG and under 250 KiB
together. A full-colour RGB export does not fit that cap (measured: 8-colour
RGB still 749154 B), so splashes are a 3x box downsample painted back with
nearest-neighbour and a 32-colour palette. Icons stay 32-colour without that
downsample.
docs/store-assets/ posters are the same master and are not in the channel zip.
Device screenshots stay blocked on FA-V32; this script does not invent them.

Usage:
  python tools/store_branding.py --write
  python tools/store_branding.py --check
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflight  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = os.path.join(ROOT, "images", "scenery", "bg_reef.png")
SAND = os.path.join(ROOT, "images", "scenery", "sand_floor.png")
TANG = os.path.join(ROOT, "images", "fish", "yellow_tang_r.png")
QUEEN = os.path.join(ROOT, "images", "fish", "queen_angelfish_r.png")
CELL_INDEX = 4
CELL_COUNT = 12
POSTER_DIR = os.path.join(ROOT, "docs", "store-assets")


def _cell(path):
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if im.size[0] % CELL_COUNT != 0:
        raise SystemExit("%s width %d is not divisible by %d" % (path, im.size[0], CELL_COUNT))
    fw = im.size[0] // CELL_COUNT
    x0 = CELL_INDEX * fw
    return im.crop((x0, 0, x0 + fw, im.size[1]))


def _paste_fish(canvas, cell, x, target_h, sand_top):
    from PIL import Image
    ratio = target_h / float(cell.size[1])
    tw = max(1, int(round(cell.size[0] * ratio)))
    sprite = cell.resize((tw, target_h), Image.Resampling.LANCZOS)
    y = sand_top - target_h + int(target_h * 0.22)
    if y < 0:
        y = 0
    if x + tw > canvas.size[0]:
        x = canvas.size[0] - tw
    canvas.alpha_composite(sprite, (x, y))


def build_master():
    from PIL import Image
    bg = Image.open(BG).convert("RGBA")
    sand = Image.open(SAND).convert("RGBA")
    # Water colour is a pixel of the reef plate, so the open water above the
    # rocks is the same picture. Reef and sand overlap; a gap here drew a
    # stripe through the fish.
    sample = bg.getpixel((min(8, bg.size[0] - 1), min(8, bg.size[1] - 1)))
    canvas = Image.new("RGBA", (1280, 720), (sample[0], sample[1], sample[2], 255))
    reef_h = 400
    reef = bg.resize((1280, reef_h), Image.Resampling.LANCZOS)
    canvas.paste(reef, (0, 70), reef)
    sand_h = 300
    sand_img = sand.resize((1280, sand_h), Image.Resampling.LANCZOS)
    sand_top = 720 - sand_h
    canvas.paste(sand_img, (0, sand_top), sand_img)
    # Bellies sit on the sand. The cells are taller than the bodies, so the
    # sprite starts well above the sand line.
    _paste_fish(canvas, _cell(TANG), 250, 210, sand_top)
    _paste_fish(canvas, _cell(QUEEN), 620, 280, sand_top)
    return canvas.convert("RGB")


def _fit(master, size):
    from PIL import Image
    tw, th = size
    sw, sh = master.size
    scale = max(tw / float(sw), th / float(sh))
    nw = max(tw, int(round(sw * scale)))
    nh = max(th, int(round(sh * scale)))
    resized = master.resize((nw, nh), Image.Resampling.LANCZOS)
    left = max(0, (nw - tw) // 2)
    top = max(0, (nh - th) // 2)
    return resized.crop((left, top, left + tw, top + th))


def _export(master, size, pixelate):
    """Indexed PNG. Splashes (the large pair) are pixelated so a 1920x1080
    frame still fits the shared 250 KiB cap. Icons are small enough at 32 colours."""
    from PIL import Image
    im = _fit(master, size)
    if pixelate:
        w, h = im.size
        factor = 3
        small = im.resize((max(1, w // factor), max(1, h // factor)), Image.Resampling.BOX)
        im = small.resize((w, h), Image.Resampling.NEAREST)
    return im.quantize(colors=32, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def _save(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)


def write_all():
    master = build_master()
    for rel, w, h in preflight.STORE_BRAND:
        pixelate = max(w, h) >= 1280
        _save(_export(master, (w, h), pixelate), os.path.join(ROOT, rel.replace("/", os.sep)))
    errs = preflight.check_brand_images(ROOT)
    if errs:
        raise SystemExit("branding over budget: %s" % errs)
    os.makedirs(POSTER_DIR, exist_ok=True)
    _save(_export(master, (540, 405), False), os.path.join(POSTER_DIR, "poster_540x405.png"))
    _save(_export(master, (1920, 1080), True), os.path.join(POSTER_DIR, "poster_1920x1080.png"))
    note = os.path.join(POSTER_DIR, "README.md")
    if not os.path.isfile(note):
        with open(note, "w", encoding="utf-8") as fh:
            fh.write(
                "# Store portal posters\n\n"
                "`poster_540x405.png` and `poster_1920x1080.png` are the same\n"
                "production composite as the in-package icons: reef layers plus one\n"
                "yellow tang cruise cell and one queen angelfish cruise cell.\n"
                "They are not device screenshots. The screenshot set stays blocked\n"
                "on FA-V32 (VERIFY-42). These files are not in the channel zip.\n"
            )
    total = 0
    print("store-branding wrote (indexed, 32 colours, splash pixelate 3):")
    for rel, w, h in preflight.STORE_BRAND:
        path = os.path.join(ROOT, rel.replace("/", os.sep))
        n = os.path.getsize(path)
        total += n
        print("  %s %dx%d %d B" % (rel, w, h, n))
    print("  package total %d B (budget %d B)" % (total, preflight.STORE_BRAND_MAX))
    for name in ("poster_540x405.png", "poster_1920x1080.png"):
        path = os.path.join(POSTER_DIR, name)
        print("  docs/store-assets/%s %d B" % (name, os.path.getsize(path)))
    return 0


def check():
    errs = preflight.check_brand_images(ROOT)
    total = 0
    for rel, _w, _h in preflight.STORE_BRAND:
        path = os.path.join(ROOT, rel.replace("/", os.sep))
        if os.path.isfile(path):
            n = os.path.getsize(path)
            total += n
            print("  %s %d B" % (rel, n))
    print("  package total %d B (budget %d B)" % (total, preflight.STORE_BRAND_MAX))
    if errs:
        print("store-branding CHECK FAIL")
        for e in errs:
            print("  -", e)
        return 1
    print("store-branding CHECK PASS")
    return 0


def main():
    if "--write" in sys.argv:
        return write_all()
    return check()


if __name__ == "__main__":
    sys.exit(main())
