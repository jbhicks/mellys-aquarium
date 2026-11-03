#!/usr/bin/env python3
"""Build a four-frame Hawaiian hermit-crab crawl from a public-domain photo."""
import os

from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SOURCE = os.path.join(HERE, "src", "calcinus_laevimanus.jpg")
CUT = os.path.join(HERE, "cut")
OUT = os.path.join(ROOT, "images", "critters")
FW, FH, FRAMES = 64, 52, 4

OUTLINE = [
    (103, 445), (110, 390), (135, 330), (165, 280), (195, 240),
    (215, 190), (228, 135), (250, 85), (290, 55), (340, 42),
    (400, 45), (435, 55), (450, 70), (465, 85), (500, 95),
    (535, 105), (570, 120), (600, 145), (620, 170), (625, 195),
    (610, 205), (600, 240), (585, 280), (565, 320), (545, 320),
    (525, 290), (510, 250), (490, 230), (480, 250), (470, 280),
    (450, 300), (440, 330), (445, 360), (470, 395), (490, 425),
    (470, 440), (440, 425), (420, 395), (400, 375), (390, 400),
    (380, 420), (360, 410), (345, 385), (330, 360), (325, 395),
    (340, 440), (370, 475), (350, 495), (300, 495), (240, 480),
    (180, 465), (130, 455),
]
LEG_REGION = [
    (315, 210), (350, 220), (375, 260), (405, 300), (430, 350),
    (470, 400), (490, 425), (470, 440), (435, 420), (405, 385),
    (380, 350), (355, 320), (340, 350), (330, 380), (315, 370),
    (305, 340), (300, 300), (305, 260),
]


def make_layers():
    source = Image.open(SOURCE).convert("RGBA")
    mask = Image.new("L", source.size, 0)
    ImageDraw.Draw(mask).polygon(OUTLINE, fill=255)
    leg_mask = Image.new("L", source.size, 0)
    ImageDraw.Draw(leg_mask).polygon(LEG_REGION, fill=255)
    alpha = source.getchannel("A")
    source.putalpha(mask)
    bbox = mask.getbbox()
    source = source.crop(bbox)
    leg_mask = leg_mask.crop(bbox)
    legs_alpha = Image.composite(mask.crop(bbox), Image.new("L", source.size, 0), leg_mask)
    body_alpha = Image.composite(mask.crop(bbox), Image.new("L", source.size, 0), Image.eval(leg_mask, lambda a: 255 - a))
    legs = source.copy()
    legs.putalpha(legs_alpha)
    body = source.copy()
    body.putalpha(body_alpha)
    os.makedirs(CUT, exist_ok=True)
    source.save(os.path.join(CUT, "hermit_crab.png"), optimize=True)
    return body, legs, (360 - bbox[0], 245 - bbox[1])


def build_sheets():
    body, legs, pivot = make_layers()
    right = Image.new("RGBA", (FW * FRAMES, FH), (0, 0, 0, 0))
    angles = (-7, 0, 7, 0)
    bobs = (0, 1, 0, -1)
    for i, (angle, bob) in enumerate(zip(angles, bobs)):
        moving = legs.rotate(angle, Image.Resampling.BICUBIC, center=pivot)
        frame = Image.new("RGBA", body.size, (0, 0, 0, 0))
        frame.alpha_composite(body, (0, bob))
        frame.alpha_composite(moving, (0, bob))
        bbox = frame.getbbox()
        frame = frame.crop(bbox)
        frame.thumbnail((FW - 2, FH - 2), Image.Resampling.LANCZOS)
        cell = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        cell.alpha_composite(frame, ((FW - frame.width) // 2, FH - frame.height - 1))
        right.paste(cell, (i * FW, 0))
    left = Image.new("RGBA", right.size, (0, 0, 0, 0))
    for i in range(FRAMES):
        cell = right.crop((i * FW, 0, (i + 1) * FW, FH)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        left.paste(cell, (i * FW, 0))
    os.makedirs(OUT, exist_ok=True)
    for suffix, sheet in (("r", right), ("l", left)):
        path = os.path.join(OUT, f"hermit_crab_{suffix}.png")
        sheet.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG).save(path, optimize=True)
        print(f"hermit_crab_{suffix}: {os.path.getsize(path)} bytes")
    return right


def make_preview(sheet):
    lineup = Image.new("RGBA", (FW * FRAMES + 16, FH + 16), (9, 47, 81, 255))
    lineup.alpha_composite(sheet, (8, 8))
    lineup.convert("RGB").save(os.path.join(ROOT, "dist", "hermit-crab-lineup.png"))
    tank = Image.open(os.path.join(ROOT, "docs", "devlog", "15-tank-v0.17.jpg")).convert("RGBA")
    crab = sheet.crop((0, 0, FW, FH)).resize((48, 39), Image.Resampling.LANCZOS)
    tank.alpha_composite(crab, (560, 488))
    path = os.path.join(ROOT, "dist", "hermit-crab-preview.jpg")
    tank.convert("RGB").save(path, quality=94)
    return path


def main():
    sheet = build_sheets()
    print("preview:", make_preview(sheet))
    print(f"decoded per direction: {FW * FH * FRAMES * 4 // 1024} KiB")


if __name__ == "__main__":
    main()
