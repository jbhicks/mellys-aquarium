#!/usr/bin/env python3
"""Evidence sheet for VERIFY-62: what the recorded eye anchor is, and the wrong mark it nearly became.

The V-62 card asks the human to approve one suite stage that guards a recorded anchor. To decide that you have
to see the thing being guarded, and see how close a wrong record could have looked, so this draws two marks:

  * GREEN - the recorded anchor: native (492, 36) of images/fish/turn2_yellow_tang_r.png. It is the darkest
    pixel of the head-on cell, and VERIFY-53 (signed 2026-12-04) recorded it from the human's own words
    ("correctly targeted with a real eye").
  * RED - the near-miss from the same session: the probe prints the pupil in 6x cell-relative pixels, and
    dividing by 6 without adding the cell offset lands on native (52, 36) - the wrong cell. That pixel is
    opaque and sits on the fish, so any check that only asks "is there a mark here" would have passed it.
    Only the luma shows it is not an eye.

Report-only: no art, probe, gate or threshold is touched. Deterministic - same input bytes, same PNG.

Usage: .venv/bin/python tools/webgl/pilot/eye_anchor_guard_evidence.py
Writes: tools/webgl/shots/V62/anchor_guard.png and tools/webgl/shots/V62/anchor_guard.txt
Last line: "ANCHOR-EVIDENCE OK <png path>"
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RECORD = os.path.join(HERE, "eye_anchors_human_verified.json")
SHEET = os.path.join(REPO, "images", "fish", "turn2_yellow_tang_r.png")
OUT_DIR = os.path.join(REPO, "tools", "webgl", "shots", "V62")

GREEN = (34, 200, 94)
RED = (232, 48, 96)
INK = (236, 242, 248)
DIM = (156, 172, 188)
BG = (14, 22, 31)
PANEL = (21, 32, 44)

import panel_font  # noqa: E402  one legible font resolver; raises instead of drawing unreadably
FT = panel_font.load(panel_font.MONO, 14, "anchor body")
FTH = panel_font.load(panel_font.MONO, 20, "anchor heading")

# captions live here so the wrap can be measured before the canvas is sized. %.1f order matters.
CAP_GREEN = ("The recorded mark: luma %.1f, the darkest pixel of the head-on cell. The checker re-derives that "
             "pixel's position, its brightness and the cell's floor from the shipped bytes. It does not claim "
             "the ring (%.1fx, a resample number), and the record says so.")
CAP_STRIP = "The whole 5-pose strip. Green is the recorded anchor; red is where the arithmetic put it."
CAP_RED = ("RED: where the arithmetic landed, luma %.1f. WHITE: this cell's own darkest pixel, luma %.1f, on "
           "the same row - it is the painted eye of that side view, so \"is it on the eye row\" would pass the "
           "wrong mark too. Brightness is what separates them.")


def rgba_from(lum, alpha):
    """Grey luma with the sheet's own alpha, as an RGBA image."""
    arr = np.zeros(lum.shape + (4,), dtype="uint8")
    v = np.clip(lum, 0, 255).astype("uint8")
    arr[..., 0] = arr[..., 1] = arr[..., 2] = v
    arr[..., 3] = (alpha * 255).astype("uint8")
    return Image.fromarray(arr, "RGBA")


def main():
    for p, what in ((SHEET, "shipped sheet"), (RECORD, "anchor record")):
        if not os.path.exists(p):
            raise SystemExit("ANCHOR-EVIDENCE FAIL: %s missing: %s" % (what, p))
    rec = json.load(open(RECORD, encoding="utf-8"))
    tan = rec["anchors"]["yellow_tang"]
    a = np.array(Image.open(SHEET).convert("RGBA")).astype(float)
    lum, alpha = a[..., :3].mean(2), a[..., 3] > 8
    H, W = lum.shape
    if [W, H] != list(tan["sheet_wh"]):
        raise SystemExit("ANCHOR-EVIDENCE FAIL: sheet is %dx%d, record says %s"
                         % (W, H, tan["sheet_wh"]))
    up = tan["upscale"]
    gx, gy = tan["native_sheet_xy"]
    rx = int(round(tan["probe_upscaled_cell_xy"][0] / float(up)))
    ry = int(round(tan["probe_upscaled_cell_xy"][1] / float(up)))
    if [gx, gy] == [rx, ry]:
        raise SystemExit("ANCHOR-EVIDENCE FAIL: the near-miss equals the anchor, so the trap is not real")
    gl, rl = float(lum[gy, gx]), float(lum[ry, rx])

    cw = int(round(W / float(tan["cells"])))
    cx0 = tan["cell"] * cw
    cell, cm = lum[:, cx0:cx0 + cw], alpha[:, cx0:cx0 + cw]
    floor_v, mean_v = float(cell[cm].min()), float(cell[cm].mean())
    if abs(floor_v - tan["measured"]["cell_min_luma"]) > 0.5:
        raise SystemExit("ANCHOR-EVIDENCE FAIL: cell floor %.1f vs record %.1f - art moved"
                         % (floor_v, tan["measured"]["cell_min_luma"]))

    # the darkest pixel of the cell the wrong arithmetic lands in. Measured, not interpreted: the point of
    # drawing it is that the wrong cell HAS a dark mark, on the same row as the wrong one.
    c0, m0 = lum[:, 0:cw], alpha[:, 0:cw]
    ys0, xs0 = np.where(m0)
    k = int(np.argmin(c0[ys0, xs0]))
    eye_x, eye_y = int(xs0[k]), int(ys0[k])
    eye_l = float(c0[eye_y, eye_x])
    same_row = (eye_y == ry)
    print("  wrong cell's darkest pixel (%d,%d) luma %.1f; same row as the near-miss: %s"
          % (eye_x, eye_y, eye_l, same_row))

    txt = [
        "V-62  -  the recorded eye anchor, and the wrong mark it nearly became",
        "Bytes read: %s (%dx%d) and %s"
        % (os.path.relpath(SHEET, REPO), W, H, os.path.relpath(RECORD, HERE)),
        "Report-only. Nothing here moves art, a threshold, a gate or a probe.",
        "",
        "GREEN   the recorded anchor, native (%d, %d): luma %.1f, opaque=%s" % (gx, gy, gl, bool(alpha[gy, gx])),
        "        it is the darkest pixel of the head-on cell: cell floor %.1f against a cell mean of %.1f."
        % (floor_v, mean_v),
        "        The checker re-derives the xy mapping, the opacity, the luma here and that floor. It does",
        "        NOT claim the ring (%.1fx, from the probe's 6x resample), which is not reproducible from"
        % tan["measured"]["ring_over_disc"],
        "        native pixels - the record's own _limits field says so, and the checker obeys it.",
        "        whose word: VERIFY-53, signed 2026-12-04 - \"correctly targeted with a real eye\".",
        "",
        "RED     the near-miss, native (%d, %d): luma %.1f, opaque=%s" % (rx, ry, rl, bool(alpha[ry, rx])),
        "        cause: the probe prints the pupil in %dx cell-relative pixels, and dividing by %d" % (up, up),
        "        without adding the cell offset lands on the wrong cell of the strip.",
        ("        that cell's own darkest pixel is at (%d, %d), luma %.1f, %s"
         % (eye_x, eye_y, eye_l, "on the SAME ROW as the near-miss," if same_row
            else "%d rows off the near-miss, but dark too," % abs(eye_y - ry))),
        "        so a check that only asked \"is this on the eye row\" would pass the wrong mark, and",
        "        that darker pixel is no help either: it is the painted eye of THIS pose, a side view,",
        "        not the head-on eye the anchor records. Same row, same dark, different anatomy.",
        "        Brightness against the cell floor is what separates a pupil from a shadow.",
        "        and the near-miss itself is on the fish and opaque, so a check that only asked \"is",
        "        there a mark here\" would have approved it too.",
        "",
        "WHAT THE PROPOSED STAGE BUYS",
        "One recorded fact: %d anchor, guarded by pilot/eye_anchor_record_check.py, which re-derives"
        % len(rec["anchors"]),
        "the pixel, its luma and the cell floor from the shipped bytes and fails on any drift.",
        "Measured cost of the stage: 0.10 s, the slowest of five runs. Today nothing runs it - you would",
        "have to type the command, and an unrun check is how a record goes stale with nobody noticing.",
        "",
        "WHAT IT CANNOT DO",
        "It judges no art and cannot put an eye back on a fish. It holds one point you verified. One",
        "anchor is one point: the guard is worth more the moment more anchors exist, and that picker",
        "is a separate ask, not this one.",
    ]
    text = "\n".join(txt) + "\n"
    for line in text.split("\n"):
        assert len(line) <= 100, "readings line too wide for a terminal: %d chars" % len(line)

    os.makedirs(OUT_DIR, exist_ok=True)
    png = os.path.join(OUT_DIR, "anchor_guard.png")
    build(png, text, lum, alpha, W, H, [gx, gy], [rx, ry], [eye_x, eye_y], cx0, cw, gl, rl, floor_v, eye_l,
          tan["measured"]["ring_over_disc"])
    with open(os.path.join(OUT_DIR, "anchor_guard.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)
    print("ANCHOR-EVIDENCE OK %s" % png)
    print("  anchor (%d,%d) luma %.1f | near-miss (%d,%d) luma %.1f | cell floor %.1f"
          % (gx, gy, gl, rx, ry, rl, floor_v))
    return png


def build(png, text, lum, alpha, W, H, green_xy, red_xy, dark0_xy, cx0, cw, gl, rl, floor_v, eye_l,
        ring_over):
    pad, head, gap = 24, 64, 20
    zoom = 9                      # cell zoom: a 78 px tall cell becomes 702 - too tall, so crop rows
    rows0, rows1 = 4, 74          # the whole cell is 78 tall; keep it, 9x = 702 px is too big
    zoom = 6
    zpane_w, zpane_h = cw * zoom, (rows1 - rows0) * zoom
    strip_up = 2
    strip_w, strip_h = W * strip_up, H * strip_up
    line_h = 19
    lines = text.rstrip("\n").split("\n")
    img_w = max(pad * 2 + zpane_w * 2 + gap + 40, 1000)
    scratch = ImageDraw.Draw(Image.new("RGB", (8, 8)))

    def wrap(s, wide, font=FT):
        """Split a caption to its column, measured with the real font. Raises if a single word cannot fit."""
        out, cur = [], ""
        for w in s.split():
            trial = (cur + " " + w).strip()
            if scratch.textlength(trial, font=font) <= wide or not cur:
                cur = trial
                continue
            out.append(cur)
            cur = w
        if cur:
            out.append(cur)
        for ln in out:
            if scratch.textlength(ln, font=font) > wide + 1:
                raise SystemExit("ANCHOR-EVIDENCE FAIL: word wider than its column: %r" % ln[:60])
        return out

    # captions are measured BEFORE the canvas is sized, so their real height reserves real space
    cap_green = wrap(CAP_GREEN % (gl, ring_over), zpane_w - 10)
    cap_red = wrap(CAP_RED % (rl, eye_l), zpane_w - 10)
    caption_h = max(len(cap_green), len(cap_red)) * line_h
    # the readings block starts below whichever is taller: the strip, or the caption beside it
    strip_note_w = img_w - pad - strip_w - gap - 30
    strip_block_h = max(strip_h, len(wrap(CAP_STRIP, strip_note_w)) * line_h + 12)
    img_h = (head + zpane_h + caption_h + 14 + strip_block_h + gap + 22 + len(lines) * line_h + pad + 16)
    img = Image.new("RGB", (img_w, img_h), BG)
    d = ImageDraw.Draw(img)

    def put(x, y, s, font=FT, col=INK):
        if d.textlength(s, font=font) > img_w - x - 6:
            raise SystemExit("ANCHOR-EVIDENCE FAIL: label runs past the canvas: %r" % s[:70])
        d.text((x, y), s, font=font, fill=col)

    def block(x, y, wrapped, font=FT, col=INK):
        """Draw pre-wrapped caption lines; the wrap was measured before the canvas was sized."""
        for i, ln in enumerate(wrapped):
            put(x, y + i * line_h, ln, font, col)

    put(pad, 18, "THE ONE EYE YOU VERIFIED, AND THE WRONG MARK IT ALMOST BECAME", FTH, INK)

    def cross(px, py, col, r=30):
        d.ellipse([px - r, py - r, px + r, py + r], outline=col, width=3)
        for dx, dy in ((1, 0), (0, 1)):
            d.line([px - (r + 9) * dx, py - (r + 9) * dy, px - r * dx, py - r * dy], fill=col, width=3)
            d.line([px + r * dx, py + r * dy, px + (r + 9) * dx, py + (r + 9) * dy], fill=col, width=3)

    y0 = head
    # GREEN pane: the head-on cell, zoomed
    sub = rgba_from(lum[:, cx0:cx0 + cw], alpha[:, cx0:cx0 + cw]).crop(
        (0, rows0, cw, rows1)).resize((zpane_w, zpane_h), Image.NEAREST)
    img.paste(sub, (pad, y0), sub)
    cross(pad + (green_xy[0] - cx0) * zoom, y0 + (green_xy[1] - rows0) * zoom, GREEN)
    put(pad, y0 - 22, "the head-on cell at %dx" % zoom, FT, GREEN)
    block(pad, y0 + zpane_h + 4, cap_green, FT, DIM)

    # RED pane: the wrong cell
    x_b = pad + zpane_w + gap
    sub2 = rgba_from(lum[:, 0:cw], alpha[:, 0:cw]).crop(
        (0, rows0, cw, rows1)).resize((zpane_w, zpane_h), Image.NEAREST)
    img.paste(sub2, (x_b, y0), sub2)
    cross(x_b + red_xy[0] * zoom, y0 + (red_xy[1] - rows0) * zoom, RED)
    # the same crop's own darkest pixel: proof the wrong cell has dark marks too, so "is there a mark here"
    # is not a test - which is the whole reason the guard compares luma against the cell floor.
    dx, dy = x_b + dark0_xy[0] * zoom, y0 + (dark0_xy[1] - rows0) * zoom
    d.ellipse([dx - 22, dy - 22, dx + 22, dy + 22], outline=INK, width=2)
    put(x_b, y0 - 22, "the wrong cell at %dx" % zoom, FT, RED)
    block(x_b, y0 + zpane_h + 4, cap_red, FT, DIM)

    # whole strip. ys comes from the measured caption block, not a guessed constant: the first render
    # used a fixed gap and the text ran into the fish.
    ys = y0 + zpane_h + caption_h + 14
    if caption_h < line_h:
        raise SystemExit("ANCHOR-EVIDENCE FAIL: captions reserved no space")
    whole = Image.open(SHEET).convert("RGBA").resize((strip_w, strip_h), Image.NEAREST)
    img.paste(whole, (pad, ys), whole)
    for (px, py), col in ((green_xy, GREEN), (red_xy, RED)):
        sx, sy = pad + px * strip_up, ys + py * strip_up
        d.rectangle([sx - 6, sy - 6, sx + 6, sy + 6], outline=col, width=2)
    block(pad + strip_w + gap, ys + 6, wrap(CAP_STRIP, strip_note_w), FT, DIM)

    # readings
    yr = ys + strip_h + gap + 22
    d.rectangle([pad - 8, yr - 10, img_w - pad + 8, yr + len(lines) * line_h + 8], fill=PANEL)
    for i, line in enumerate(lines):
        put(pad + 2, yr + i * line_h, line)
    img.save(png)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
