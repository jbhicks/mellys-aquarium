"""Old vs new contact sheet for the fish sheets.

Compares the working-tree sheet against a committed one, so a re-render
can be judged frame by frame: the old art on top, the new art below, for
each species.

Usage: python tools/fish-3d/compare_sheet.py [--base REF] [species ...]
  --base REF   git ref to compare against (default HEAD)
Writes tools/fish-3d/build/sheet_compare.png.
"""
import glob
import io
import os
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "fish-3d", "build")

BASE = "HEAD"


def git_show(rel, ref):
    r = subprocess.run(["git", "show", ref + ":" + rel], cwd=ROOT,
                       capture_output=True)
    if r.returncode != 0:
        return None
    return Image.open(io.BytesIO(r.stdout)).convert("RGBA")


def cell0(im):
    cw = im.size[0] // 6
    return im.crop((0, 0, cw, im.size[1]))


def trim(im):
    b = im.getchannel("A").getbbox()
    return im.crop(b) if b else im


def stack(old, new, sp):
    h = 150
    tiles = []
    for im in (old, new):
        t = trim(im)
        s = min(h / t.size[1], 190 / t.size[0])
        tiles.append(t.resize((max(1, int(t.size[0] * s)), max(1, int(t.size[1] * s))),
                              Image.LANCZOS))
    w = sum(t.size[0] for t in tiles) + 30
    out = Image.new("RGB", (w, h + 44), (18, 44, 74))
    d = ImageDraw.Draw(out)
    d.text((8, 6), sp, fill=(255, 230, 90))
    d.text((8, 24), "old (HEAD)", fill=(180, 200, 220))
    x = 8
    for i, t in enumerate(tiles):
        out.paste(t, (x, 44), t)
        x += t.size[0] + 14
    return out


def main():
    args = sys.argv[1:]
    global BASE
    if "--base" in args:
        i = args.index("--base")
        BASE = args[i + 1]
        del args[i:i + 2]
    species = args
    if not species:
        species = sorted(os.path.basename(p)[:-len("_r.png")]
                         for p in glob.glob(os.path.join(ROOT, "images", "fish", "*_r.png"))
                         if not os.path.basename(p).startswith("turn_"))
    rows = []
    for sp in species:
        rel = "images/fish/%s_r.png" % sp
        new_path = os.path.join(ROOT, rel)
        if not os.path.exists(new_path):
            continue
        old = git_show(rel, BASE)
        new = Image.open(new_path).convert("RGBA")
        if old is None:
            continue
        rows.append(stack(cell0(old), cell0(new), sp))
    if not rows:
        print("nothing to compare")
        return
    W = max(r.size[0] for r in rows)
    H = sum(r.size[1] for r in rows)
    sheet = Image.new("RGB", (W, H), (18, 44, 74))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.size[1]
    p = os.path.join(OUT, "sheet_compare.png")
    sheet.save(p)
    print("wrote", p, sheet.size, len(rows), "species")


if __name__ == "__main__":
    main()
