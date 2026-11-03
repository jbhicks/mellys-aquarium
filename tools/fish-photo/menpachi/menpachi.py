#!/usr/bin/env python3
"""Cut a menpachi from the NOAA school photo and build quantized swim sheets."""
import os
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SOURCE = os.path.join(HERE, "src", "bigscale_school.jpg")
CUT = os.path.join(HERE, "cut")
OUT = os.path.join(ROOT, "images", "fish")

CROP = (540, 370, 730, 505)
OUTLINE = [
    (650, 95), (620, 80), (570, 82), (515, 92), (465, 105),
    (420, 125), (375, 150), (330, 175), (285, 195), (205, 200),
    (195, 215), (220, 255), (210, 290), (150, 305), (65, 320),
    (130, 345), (165, 365), (150, 405), (160, 460), (190, 435),
    (215, 405), (245, 395), (275, 380), (295, 420), (300, 435),
    (335, 420), (360, 385), (395, 365), (445, 355), (475, 350),
    (510, 345), (500, 325), (490, 310), (535, 285), (570, 260),
    (600, 230), (625, 195), (645, 160), (655, 130),
]


def make_cutout():
    source = Image.open(SOURCE).convert("RGB").crop(CROP)
    mask = Image.new("L", (760, 540), 0)
    ImageDraw.Draw(mask).polygon(OUTLINE, fill=255)
    mask = mask.resize(source.size, Image.Resampling.LANCZOS)
    rgba = source.convert("RGBA")
    rgba.putalpha(mask)
    bbox = mask.getbbox()
    rgba = rgba.crop((max(0, bbox[0] - 2), max(0, bbox[1] - 2), min(source.width, bbox[2] + 2), min(source.height, bbox[3] + 2)))
    rgba = ImageEnhance.Color(rgba).enhance(0.92)
    os.makedirs(CUT, exist_ok=True)
    path = os.path.join(CUT, "menpachi.png")
    rgba.save(path, optimize=True)
    return path


def build_sheets():
    import sys
    sys.path.insert(0, os.path.dirname(HERE))
    import swim
    swim.build("menpachi", SimpleNamespace(frames=6, cut=CUT, out=OUT, grade=0.9))
    for suffix in ("r", "l"):
        path = os.path.join(OUT, f"menpachi_{suffix}.png")
        image = Image.open(path).convert("RGBA")
        quantized = image.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        quantized.save(path, optimize=True)
        print(f"menpachi_{suffix}: {os.path.getsize(path)} bytes")


def make_preview():
    sheet = Image.open(os.path.join(OUT, "menpachi_r.png")).convert("RGBA")
    preview = Image.new("RGBA", (sheet.width + 24, sheet.height + 24), (7, 24, 62, 255))
    preview.alpha_composite(sheet, (12, 12))
    path = os.path.join(ROOT, "dist", "menpachi-lineup.png")
    preview.convert("RGB").save(path)
    return path


def make_scene_preview():
    tank = Image.open(os.path.join(ROOT, "docs", "devlog", "15-tank-v0.17.jpg")).convert("RGBA")
    tank = ImageEnhance.Brightness(tank).enhance(0.35)
    tint = Image.new("RGBA", tank.size, (5, 8, 45, 65))
    tank = Image.alpha_composite(tank, tint)
    sheet = Image.open(os.path.join(OUT, "menpachi_r.png")).convert("RGBA")
    fish = sheet.crop((0, 0, 110, 80)).resize((82, 60), Image.Resampling.LANCZOS)
    fish = ImageEnhance.Brightness(fish).enhance(0.65)
    for x, y in ((390, 215), (455, 245), (520, 220), (580, 250)):
        tank.alpha_composite(fish, (x, y))
    path = os.path.join(ROOT, "dist", "menpachi-night.jpg")
    tank.convert("RGB").save(path, quality=94)
    return path


def main():
    make_cutout()
    build_sheets()
    print("preview:", make_preview())
    print("scene preview:", make_scene_preview())


if __name__ == "__main__":
    main()
