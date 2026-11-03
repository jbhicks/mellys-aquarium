#!/usr/bin/env python3
"""Render the baited-hook easter egg and a placement preview."""
import os

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "images", "easter-eggs")
SCALE = 4
W, H = 40, 220


def render(baited):
    image = Image.new("RGBA", (W * SCALE, H * SCALE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    def line(points, color, width):
        draw.line([(x * SCALE, y * SCALE) for x, y in points], fill=color, width=max(1, width * SCALE), joint="curve")

    line([(20, 0), (20, 169)], (215, 225, 230, 105), 1)
    line([(20, 166), (20, 188), (21, 198), (25, 203), (30, 202), (34, 197), (35, 190), (33, 183)], (45, 55, 65, 210), 3)
    line([(20, 166), (20, 188), (21, 198), (25, 203), (30, 202), (34, 197), (35, 190), (33, 183)], (195, 207, 214, 245), 2)
    line([(21, 167), (21, 188), (22, 195)], (250, 252, 252, 220), 1)
    line([(33, 183), (31, 188), (34, 187)], (215, 224, 230, 245), 1)
    if baited:
        line([(17, 174), (23, 177), (18, 181), (24, 185), (19, 190), (23, 193)], (70, 35, 19, 255), 5)
        line([(17, 174), (23, 177), (18, 181), (24, 185), (19, 190), (23, 193)], (158, 91, 47, 255), 3)
        line([(18, 175), (21, 177), (19, 180)], (211, 146, 87, 220), 1)
    return image.resize((W, H), Image.Resampling.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, baited in (("hook_baited", True), ("hook_empty", False)):
        image = render(baited)
        path = os.path.join(OUT, name + ".png")
        image.quantize(colors=63, method=Image.Quantize.FASTOCTREE).save(path, optimize=True)
        print(name, os.path.getsize(path), "bytes")
    tank = Image.open(os.path.join(ROOT, "docs", "devlog", "15-tank-v0.17.jpg")).convert("RGBA")
    hook = render(True).resize((30, 165), Image.Resampling.LANCZOS)
    tank.alpha_composite(hook, (660, 115))
    preview = os.path.join(ROOT, "dist", "baited-hook-preview.jpg")
    tank.convert("RGB").save(preview, quality=94)
    print("preview:", preview)


if __name__ == "__main__":
    main()
