# PROVENANCE (archived 2026-11-27, ACHILLES-T04 recipe preservation task):
# Verbatim copy of the composite_t04.py used for the Achilles Tang t04 rebuild arc, taken from
# /tmp/opencode/achilles-t04/ (the t04 working dir; GLB evidence: tools/webgl/shots/
# ACHILLES_T04/, shipped t01c1 comparison, gates green 2026-11-27).
# Stage: PIL compositing of the Blender frames into A/B cards
# WARNING for reuse on other species: this file HARD-CODES Achilles constants
# (NPZ mask shape 521x1026, L=11.84, ASPECT, fin s-ranges, fin geometry tables,
# eye/snout anchors, md5 27395c91...). Derive per-species tables from that species'
# own loft NPZ + live GLB; do NOT sed-replace numbers. See tools/fish-3d/rebuild/
# (moorish_t04 lane derives its own tables) and tools/webgl/pilot/GATES.md.
# composite_evidence.py — PIL composites of the Blender frames (run with .venv python).
import os

from PIL import Image, ImageDraw

R = "/tmp/opencode/achilles-t04/render"
D = "/tmp/opencode/achilles-t04"
BG = (24, 28, 32)
FG = (235, 235, 235)


def load(name):
    im = Image.open(os.path.join(R, name)).convert("RGBA")
    canvas = Image.new("RGBA", im.size, BG + (255,))
    canvas.alpha_composite(im)
    return canvas.convert("RGB")


def grid(path, cells, labels, cols):
    w, h = cells[0].size
    pad, lab = 14, 30
    gw = cols * w + (cols + 1) * pad
    rows = (len(cells) + cols - 1) // cols
    gh = rows * (h + lab) + (rows + 1) * pad
    out = Image.new("RGB", (gw, gh), BG)
    dr = ImageDraw.Draw(out)
    for i, (im, tx) in enumerate(zip(cells, labels)):
        cx, cy = i % cols, i // cols
        x, y = pad + cx * (w + pad), pad + cy * (h + lab + pad)
        out.paste(im, (x, y))
        dr.text((x + 6, y + h + 6), tx, fill=FG)
    out.save(path)
    print("wrote", path, out.size)


C = [load("t04_%s.png" % n) for n in ("side", "34front", "headon", "top")]
grid(os.path.join(D, "turntable.png"), C,
     ["side (+X)", "3/4 front", "head-on (-Y)", "top (+Z)"], 2)

F = [load("t04_fin_%s.png" % n) for n in ("side", "34front")]
grid(os.path.join(D, "fin_mask_debug.png"), F,
     ["fin mask side (+X)", "fin mask 3/4 front"], 2)

cell = lambda n: (load(n), n)
grid(os.path.join(D, "compare_vs_t01c1.png"),
     [load("t01_headon.png"), load("t04_headon.png"),
      load("t01_34front.png"), load("t04_34front.png")],
     ["t01c1 head-on", "t04 head-on", "t01c1 3/4", "t04 3/4"], 2)
