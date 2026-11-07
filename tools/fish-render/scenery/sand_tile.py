"""Make a seamless, square sand tile from the Roku scene's sand strip.

`images/scenery/sand_floor.png` is a 1280x188 panorama, so tiling it across a
square floor stretches it and shows the strip edges. This crops the middle of
the strip, mirrors it four ways (mirroring guarantees continuous edges) and
writes a square tile the WebGL scene can repeat without seams.

Usage: python tools/fish-render/scenery/sand_tile.py
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SRC = os.path.join(ROOT, "images", "scenery", "sand_floor.png")
OUT = os.path.join(ROOT, "tools", "webgl", "assets", "sand_tile.png")
SIZE = 512


def main():
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    # a square patch out of the middle of the strip
    patch = im.crop(((w - h) // 2, 0, (w + h) // 2, h)).resize((SIZE, SIZE), Image.LANCZOS)
    # mirror-pad into 2x2 so every edge matches its opposite
    tile = Image.new("RGB", (SIZE * 2, SIZE * 2))
    tile.paste(patch, (0, 0))
    tile.paste(patch.transpose(Image.FLIP_LEFT_RIGHT), (SIZE, 0))
    tile.paste(patch.transpose(Image.FLIP_TOP_BOTTOM), (0, SIZE))
    tile.paste(patch.transpose(Image.ROTATE_180), (SIZE, SIZE))
    tile = tile.resize((SIZE, SIZE), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tile.save(OUT)
    print("wrote", OUT, tile.size)


if __name__ == "__main__":
    main()
