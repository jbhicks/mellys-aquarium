#!/usr/bin/env python3
"""Compose the official-Blender comparison and turning GIF with system Pillow."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "dist", "fish-mesh", "blender")
DOCS = os.path.join(ROOT, "docs", "devlog")


def main():
    turn = [os.path.join(OUT, f"turn_{i}.png") for i in range(8)]
    frames = [Image.open(path).convert("RGBA") for path in turn]
    frames[0].save(os.path.join(DOCS, "22-yellow-tang-blender-turn.gif"), save_all=True,
                   append_images=frames[1:], duration=110, loop=0, disposal=2)
    current = Image.open(os.path.join(ROOT, "images", "fish", "yellow_tang_r.png")).convert("RGBA").crop((0, 0, 110, 108))
    images = [current] + [Image.open(os.path.join(OUT, name + ".png")).convert("RGBA")
                          for name in ("side", "quarter", "front")]
    comparison = Image.new("RGB", (880, 220), (8, 43, 78))
    draw = ImageDraw.Draw(comparison)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    for i, (label, image) in enumerate(zip(("current sprite", "Blender side", "Blender quarter", "Blender front"), images)):
        cell = image.resize((220, 160), Image.Resampling.LANCZOS)
        comparison.paste(cell, (i * 220, 32), cell)
        draw.text((i * 220 + 8, 8), label, font=font, fill=(235, 242, 248))
    comparison.save(os.path.join(DOCS, "22-yellow-tang-blender.png"))
    print("Blender comparison and eight-frame turn assembled")


if __name__ == "__main__":
    main()
