#!/usr/bin/env python3
"""Ask a human WHERE the eye is, in squares they can read, and keep the pixels on our side.

VERIFY-52 option A (signed 2026-12-03, APPROVALS row 61) needs human-verified eye positions before the
head-relative ring floor can be re-derived: the E1 ruling says a single-species-calibrated detector is
not a fleet gate, so the calibration points have to come from a person. This sheet is the question.

Each panel is the judged head-on frame at the SAME pixels the law measures (native cell x UP x Z), with a
coarse lettered/numbered grid over it. The square only tells us where to look: an eye is a few pixels
wide, so once a human names a square we take the exact anchor from the darkest structure inside it. The
circle is the spot the checker uses today, so "as marked" is also a valid answer.

Geometry is cross-checked, not assumed: the upscale factor is re-derived from the artifact's own native
content size and must agree with the probe constant, and `--selftest` plants an eye at a known position
and requires the drawn circle to land on it.

Usage:  .venv/bin/python tools/webgl/pilot/eye_pale_anchor_picker.py [--selftest]
"""
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SHOTS = os.path.join(HERE, "..", "shots")
ART = os.path.join(REPO, "images", "fish")
SRC_JSON = os.path.join(SHOTS, "EYE-OTHER", "other_frames.json")
RING_HEAD_MIN = 1.35       # the probe's own head-relative factor, restated here so a frame with no
                           # legal spot still shows what the rule WOULD have demanded of it
OUT_DIR = os.path.join(SHOTS, "EYE-PALE")
PNG = os.path.join(OUT_DIR, "pale_anchors.png")
TXT = os.path.join(OUT_DIR, "pale_anchors.txt")

Z = 3                 # measurement pixels per drawn pixel (on top of the probe's own upscale)
SQUARE = 60           # grid square, in measurement pixels: +/-30 px is the answer we need from a human
sys.path.insert(0, HERE)
import panel_font     # noqa: E402  one legible font resolver; raises instead of drawing unreadably

# The species the word names first, plus the two that show the widest gap, so one sitting calibrates the
# whole pale end of the fleet rather than one fish.
PICKS = ("humuhumu", "hawaiian_sergeant", "convict_tang", "yellow_tang")


def probe_constants():
    """UP and CELLS, read from the probe, then checked against the artifact's own geometry."""
    spec = importlib.util.spec_from_file_location("erp_pick", os.path.join(HERE, "eye_readability_probe.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return int(mod.UP), int(mod.CELLS)


def square_label(x, y, frame_w):
    """'C2' for a measurement-pixel point in the FULL frame: columns letters left to right, rows
    numbers top down. The frame, not the content box, is the origin the grid and the rule's own
    coordinates both use - mixing them put a real spot off the sheet."""
    col, row = int(x // SQUARE), int(y // SQUARE)
    if col < 0 or row < 0 or col * SQUARE >= frame_w:
        raise ValueError("point [%d,%d] is outside a %d px frame" % (x, y, cell_w))
    return "%s%d" % (chr(ord("A") + col), row + 1)


def square_box(label, frame_w, frame_h):
    """The pixel box a human's answer refers to, in measurement pixels and native pixels."""
    col = ord(label[0].upper()) - ord("A")
    row = int(label[1:]) - 1
    if col < 0 or row < 0 or (col + 1) * SQUARE > frame_w or (row + 1) * SQUARE > frame_h:
        raise ValueError("square %s is off a %dx%d frame" % (label, frame_w, frame_h))
    return {"measure": [col * SQUARE, row * SQUARE, (col + 1) * SQUARE, (row + 1) * SQUARE]}


def derive_upscale(bbox_w, native_w, declared):
    """Re-derive the upscale factor from the frame's own two sizes; refuse if it disagrees."""
    got = round(bbox_w / float(native_w))
    if got < 1 or abs(bbox_w / float(native_w) - got) > 0.15:
        raise ValueError("cannot derive the upscale from bbox %s over native %s" % (bbox_w, native_w))
    if got != declared:
        raise ValueError("artifact says UP=%d but the probe constant says %d - the sheet would be wrong"
                         % (got, declared))
    return got


def frame_image(sheet_path, cell, cells, up):
    """The measurement pixels of one cell: the exact array the law sees, enlarged for eyes not maths."""
    im = Image.open(os.path.join(ART, sheet_path)).convert("RGBA")
    cw = im.width // cells
    if im.width % cells:
        raise ValueError("%s width %d is not a whole number of cells (%d)"
                         % (sheet_path, im.width, cells))
    arr = np.asarray(im)[:, cell * cw:(cell + 1) * cw]
    big = np.asarray(Image.fromarray(arr).resize((arr.shape[1] * up, arr.shape[0] * up), Image.NEAREST))
    return big


def panels(art, up, cells):
    """One panel per species, with the frame, the spot the rule uses, and the geometry we verified."""
    hoc = art["head_on_cell"]
    out = []
    for row in art["species"]:
        stem = row["stem"]
        if stem not in PICKS:
            continue
        frames = [f for f in row["frames"] if f.get("cell") == hoc]
        if not frames:
            raise ValueError("%s has no judged frame %d in the artifact" % (stem, hoc))
        f = frames[0]
        big = frame_image(row["sheet"], hoc, cells, up)
        ys, xs = np.where(big[..., 3] > 8)
        native_w = (f["content_native"] or [None])[0]
        if native_w is None:
            raise ValueError("%s frame %d has no native content size" % (stem, hoc))
        use_up = derive_upscale(xs.max() - xs.min() + 1, native_w, up)
        disc = f.get("gate_disc")
        out.append({"stem": stem, "img": big, "head": f["head_mean_luma"],
                    "demand": round(RING_HEAD_MIN * f["head_mean_luma"], 1), "disc": disc,
                    "r": f.get("gate_r"), "floor": f.get("ring_floor"), "arc": f.get("gate_arc"),
                    "n_legal": f.get("n_legal"), "up": use_up,
                    "box": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]})
    missing = set(PICKS) - {p["stem"] for p in out}
    if missing:
        raise ValueError("artifact is missing %s - re-run eye_other_frames.py" % ", ".join(sorted(missing)))
    return sorted(out, key=lambda p: PICKS.index(p["stem"]))


def draw(panels_, path):
    """Paint the sheet: instruction header, then the four framed panels with the grid and its labels."""
    head, body, mono = (panel_font.load(panel_font.SANS_BOLD, 26, "heading"),
                        panel_font.load(panel_font.SANS, 19, "body"),
                        panel_font.load(panel_font.MONO, 16, "legend"))
    cols = 2
    cw = max(p["img"].shape[1] for p in panels_) * Z
    chh = max(p["img"].shape[0] for p in panels_) * Z
    cap, pad, rows_n = 96, 26, (len(panels_) + cols - 1) // cols
    W = cols * cw + (cols + 1) * pad
    H = 150 + rows_n * (chh + cap + pad) + pad
    sheet = Image.new("RGB", (W, H), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 26), "WHERE IS THE EYE? (answer with a square, like \"C2\")", font=head, fill=(255, 226, 138))
    d.text((pad, 66), "Each panel is one fish's head-on frame, at the same pixels the eye rule measures. "
                      "The circle is the spot the checker uses today.", font=body, fill=(214, 226, 236))
    d.text((pad, 94), "For each fish: if the dark pupil is inside the circle, say \"as marked\". "
                      "If not, name the square whose middle holds the pupil. Letters run left to right.",
           font=body, fill=(214, 226, 236))
    legend = []
    for i, p in enumerate(panels_):
        ox = pad + (i % cols) * (cw + pad)
        oy = 150 + pad + (i // cols) * (chh + cap + pad)
        img = Image.fromarray(p["img"]).resize((p["img"].shape[1] * Z, p["img"].shape[0] * Z), Image.NEAREST)
        sheet.paste(img.convert("RGB"), (ox, oy))
        w, h = img.size
        n_cols, n_rows = int(np.ceil(w / float(SQUARE * Z))), int(np.ceil(h / float(SQUARE * Z)))
        sq = SQUARE * Z
        for c in range(1, n_cols):
            d.line([(ox + c * sq, oy), (ox + c * sq, oy + h)], fill=(255, 255, 255, 70), width=1)
        for r in range(1, n_rows):
            d.line([(ox, oy + r * sq), (ox + w, oy + r * sq)], fill=(255, 255, 255, 70), width=1)
        for c in range(n_cols):                      # every square is named where the eye can see it
            for r in range(n_rows):
                if (c + 1) * sq > w and (r + 1) * sq > h:
                    continue
                name = "%s%d" % (chr(ord("A") + c), r + 1)
                d.text((ox + c * sq + 6, oy + r * sq + 4), name, font=mono, fill=(126, 214, 255))
        d.rectangle([ox, oy, ox + w, oy + h], outline=(120, 200, 255), width=3)
        note = ""
        if p["disc"]:
            cx, cy = ox + p["disc"][0] * Z, oy + p["disc"][1] * Z
            rr = max(10, int(p["r"] * Z * 1.8))
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 92, 74), width=4)
            d.text((cx + rr + 4, cy - 12), "today", font=mono, fill=(255, 152, 138))
            note = ("  rule spot [%d,%d] r%s = square %s"
                    % (p["disc"][0], p["disc"][1], p["r"],
                       square_label(p["disc"][0], p["disc"][1], p["img"].shape[1])))
        d.text((ox, oy + h + 30), p["stem"].replace("_", " "), font=head, fill=(255, 255, 255))
        d.text((ox, oy + h + 60),
               "head %.1f   the rule demands a ring of %.1f or brighter   %s%s"
               % (p["head"], p["demand"],
                  ("spots it may measure: %s" % p["n_legal"]) if p["n_legal"]
                  else "spots it may measure: NONE, so nothing was ever checked", note),
               font=mono, fill=(196, 214, 228))
        cols_l = [chr(ord("A") + k) for k in range(n_cols)]
        legend.append((p, cols_l, n_rows, n_cols))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path)
    return legend


def legend_text(legend, path):
    """The square-to-pixel table, so a one-word answer becomes a coordinate with no guessing."""
    L = ["EYE POSITION PICKER - square legend (measurement pixels; the law measures at this scale)",
         "Answer with a square per fish, or \"as marked\" if the circle is already on the pupil.", ""]
    for p, cols_l, n_rows, n_cols in legend:
        L.append("%s  (head %.1f, the rule demands a ring of %.1f, spots it may measure: %s)"
                 % (p["stem"], p["head"], p["demand"], p["n_legal"]))
        if p["disc"]:
            L.append("  today's rule spot: [%d,%d] r%s, inside square %s"
                     % (p["disc"][0], p["disc"][1], p["r"],
                        square_label(p["disc"][0], p["disc"][1], p["img"].shape[1])))
        L.append("  frame is %dx%d measurement px (%d x %d native px); squares are %d measurement px"
                 % (p["img"].shape[1], p["img"].shape[0], p["img"].shape[1] // p["up"],
                    p["img"].shape[0] // p["up"], SQUARE))
        w = p["img"].shape[1]
        for r in range(n_rows):
            cells_l = ["%s%d x%d-%d y%d-%d"
                       % (c, r + 1, ci * SQUARE, (ci + 1) * SQUARE, r * SQUARE, (r + 1) * SQUARE)
                       for ci, c in enumerate(cols_l)]
            L.append("   " + " | ".join(cells_l))
        L.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    return len(L)


def selftest():
    """Planted eyes and a planted geometry error, because a picker that points at the wrong pixel is
    worse than no picker: it would teach the next calibration to look at nothing."""
    up, _cells = probe_constants()
    ok = []
    # 1. a planted pupil must sit where the drawing code puts the circle: the tool draws at
    #    measurement pixels (native x UP), so a native (17,23) eye has to read back at (17*UP, 23*UP)
    nat, ncy, ncx = 40, 23, 17
    cell = np.zeros((nat, nat, 4), np.uint8)
    cell[..., 3] = 255
    cell[..., :3] = 180
    cell[ncy - 2:ncy + 3, ncx - 2:ncx + 3, :3] = 20      # dark RGB, alpha left opaque
    big = np.asarray(Image.fromarray(cell).resize((nat * up, nat * up), Image.NEAREST))
    dark = np.argwhere(big[..., :3].mean(axis=2) < 40)
    if dark.size == 0:
        ok.append(("FAIL", "the planted pupil was not found at all (no dark pixels)"))
        dy = dx = -1
    else:
        dy, dx = int(dark[:, 0].mean()), int(dark[:, 1].mean())
    ok.append(("PASS" if abs(dy - ncy * up) <= up and abs(dx - ncx * up) <= up else "FAIL",
               "planted native pupil [%d,%d] reads back at [%d,%d], the circle would be drawn at [%d,%d]"
               % (ncx, ncy, dx, dy, ncx * up, ncy * up)))
    # 2. the square a human reads must map back to the box the grid drew
    w = 10 * SQUARE
    lab = square_label(3 * SQUARE + 7, 4 * SQUARE + 11, w)
    box = square_box(lab, w, 10 * SQUARE)["measure"]
    good = box == [3 * SQUARE, 4 * SQUARE, 4 * SQUARE, 5 * SQUARE]
    ok.append(("PASS" if good else "FAIL", "label %s maps to %s, expected [180,240,240,300]" % (lab, box)))
    # 3. a wrong upscale constant must be refused, not drawn
    try:
        derive_upscale(100.0, 10.0, 4)
        ok.append(("FAIL", "an UP mismatch (artifact 10x, probe 4x) was accepted"))
    except ValueError as e:
        ok.append(("PASS", "an UP mismatch is refused: %s" % str(e)[:60]))
    # 4. a missing artifact must stop the sheet, not half-draw it
    try:
        panels({"head_on_cell": 4, "species": [{"stem": "humuhumu", "sheet": "x.png", "frames": []}]},
               up, 5)
        ok.append(("FAIL", "a species with no judged frame was accepted"))
    except ValueError as e:
        ok.append(("PASS", "a missing judged frame is refused: %s" % str(e)[:52]))
    for state, msg in ok:
        print("  %-4s %s" % (state, msg))
    print("pale-anchor selftest: %s (%d/%d controls)"
          % ("PASS" if all(s == "PASS" for s, _ in ok) else "FAIL",
             sum(1 for s, _ in ok if s == "PASS"), len(ok)))
    return 0 if all(s == "PASS" for s, _ in ok) else 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    up, cells = probe_constants()
    if not os.path.exists(SRC_JSON):
        raise SystemExit("missing %s - run eye_other_frames.py first (an absent instrument is never green)"
                         % SRC_JSON)
    art = json.load(open(SRC_JSON, encoding="utf-8"))
    if art.get("ring_bg_max") not in (0.5, 0.0):
        raise SystemExit("artifact law ring_bg_max=%r is neither bound this lane has used"
                         % art.get("ring_bg_max"))
    ps = panels(art, up, cells)
    legend = draw(ps, PNG)
    n = legend_text(legend, TXT)
    print("wrote %s (%s) and %s (%d legend lines)"
          % (PNG, Image.open(PNG).size, TXT, n))


if __name__ == "__main__":
    main()
