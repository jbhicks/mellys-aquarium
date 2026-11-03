#!/usr/bin/env python3
"""Build the yellowmargin moray cutout, emergence sheet, and placement preview."""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SOURCE = os.path.join(HERE, "src", "yellowmargin_moray.jpg")
CUTOUT = os.path.join(HERE, "cut", "yellowmargin_moray.png")
ROCK = os.path.join(ROOT, "images", "scenery", "fg_right.png")
SHEET = os.path.join(ROOT, "images", "moray", "peek.png")

FRAME_W = 128
FRAME_H = 104
ROCK_X = -70
ROCK_Y = 80
FRAMES = 4


def make_cutout():
    source = Image.open(SOURCE).convert("RGB")
    mask = Image.new("L", source.size, 0)
    outline = [
        (385, 226), (480, 216), (580, 222), (680, 240), (770, 267),
        (850, 305), (915, 355), (954, 404), (968, 423), (958, 432),
        (977, 470), (1002, 502), (1014, 534), (1010, 569), (995, 580),
        (1007, 590), (1006, 628), (988, 657), (950, 681), (890, 697),
        (810, 704), (710, 699), (600, 686), (500, 667), (435, 641),
        (393, 611), (363, 574), (356, 528), (362, 474), (367, 420),
        (366, 360), (366, 300),
    ]
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.3))
    rgba = source.convert("RGBA")
    rgba.putalpha(mask)
    rgba = rgba.crop((350, 205, 1025, 715)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rgba = ImageEnhance.Brightness(rgba).enhance(1.32)
    rgba = ImageEnhance.Color(rgba).enhance(0.88)
    os.makedirs(os.path.dirname(CUTOUT), exist_ok=True)
    rgba.save(CUTOUT, optimize=True)
    return rgba


def build_sheet(cutout):
    rock = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    rock.alpha_composite(Image.open(ROCK).convert("RGBA"), (-ROCK_X, -ROCK_Y))
    eel = cutout.resize((140, 78), Image.Resampling.LANCZOS)
    sheet = Image.new("RGBA", (FRAME_W * FRAMES, FRAME_H), (0, 0, 0, 0))
    offsets = [62, 43, 22, 0]
    for i, offset in enumerate(offsets):
        frame = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
        shadow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).ellipse((18 + offset, 24, 158 + offset, 91), fill=(2, 5, 12, 75))
        shadow = shadow.filter(ImageFilter.GaussianBlur(7))
        frame = Image.alpha_composite(frame, shadow)
        frame.alpha_composite(eel, (12 + offset, 11 + (3 - i) // 2))
        frame = Image.alpha_composite(frame, rock)
        sheet.paste(frame, (i * FRAME_W, 0))
    os.makedirs(os.path.dirname(SHEET), exist_ok=True)
    quantized = sheet.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    quantized.save(SHEET, optimize=True)
    return sheet


def make_preview(sheet, path):
    tank = os.path.join(ROOT, "docs", "devlog", "15-tank-v0.17.jpg")
    background = Image.open(tank).convert("RGBA")
    frame = sheet.crop((3 * FRAME_W, 0, 4 * FRAME_W, FRAME_H))
    frame = frame.resize((FRAME_W * 3 // 4, FRAME_H * 3 // 4), Image.Resampling.LANCZOS)
    background.alpha_composite(frame, ((908 + ROCK_X) * 3 // 4, (496 + ROCK_Y) * 3 // 4))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    background.convert("RGB").save(path, quality=94)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", default=os.path.join(ROOT, "dist", "moray-preview.jpg"))
    args = parser.parse_args()
    cutout = make_cutout()
    sheet = build_sheet(cutout)
    make_preview(sheet, args.preview)
    print(f"moray: {FRAMES} frames {FRAME_W}x{FRAME_H}, decoded {FRAME_W * FRAME_H * FRAMES * 4 // 1024} KiB")
    print(f"moray: sheet {os.path.getsize(SHEET)} bytes; preview {args.preview}")


if __name__ == "__main__":
    main()
