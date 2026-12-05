#!/usr/bin/env python3
"""crop_panel.py - a labelled side-by-side of the same pixels of two or more frames, for a hub card.

WHY. evidence_panel.py is for numbers; this is for "look at the same square in both renders". The witness
pass keeps producing findings that are a few pixels of a frame (a stippled sea fan, a pale fish), and a verdict
cannot be asked about an image the human has to open and squint at in a file manager. This crops the identical
box out of each frame, scales every tile by the same factor, labels each one under the tile in a real outline
font (panel_font - PIL's embedded bitmap face glues words), and puts the measured numbers in a footer band so
the claim and the pixels travel together. Optionally leads with a 1:1 context view of the whole frame with the
crop box marked, because "look at the speck" is useless if nobody can tell which speck.

LAYOUT LAWS THIS OBEYS (each was a shipped fault once):
  - every caption and footer line is word-wrapped to the width it actually owns, so nothing runs into a
    neighbour or off the right edge;
  - captions live in their own band below the tiles, sized from measured text height, never over the header;
  - every tile comes from a file the caller names, and a missing source is a hard error - the panel can only
    ever show bytes the rig already saved, so it cannot illustrate a claim that was never rendered.

usage:
    crop_panel.py OUT.png --title T --box x0,y0,x1,y1 --zoom 3 --tile frame.png="caption" [--tile ...]
                          [--context FRAME.png --context-box x0,y0,x1,y1] [--footer F] [--width N]
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import panel_font                                            # noqa: E402  shared legible-font resolver

BG = (16, 22, 28)
FG = (226, 238, 246)
DIM = (150, 176, 194)
ACCENT = (255, 226, 120)
MARK = (232, 128, 116)
GAP = 14
PAD = 24


def wrap(draw, text, font, max_w):
    """Greedy word wrap. Returns lines; an unbreakable word longer than max_w is left alone (never dropped)."""
    out, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w or not line:
            line = trial
        else:
            out.append(line)
            line = word
    if line:
        out.append(line)
    return out or [""]


def parse_tile(spec):
    """path or path=caption (the caption may contain spaces; '=' splits once)."""
    if "=" in spec:
        path, cap = spec.split("=", 1)
        return path, cap
    return spec, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out")
    ap.add_argument("--title", required=True)
    ap.add_argument("--box", required=True, help="x0,y0,x1,y1 in source-frame px, identical for every tile")
    ap.add_argument("--zoom", type=float, default=3.0)
    ap.add_argument("--tile", action="append", required=True, help="FRAME.png[=caption], repeated, left to right")
    ap.add_argument("--context", help="full frame to show 1:1 above the tiles, with --box marked")
    ap.add_argument("--context-box", help="region of --context to show; default: 3x the box, centred")
    ap.add_argument("--footer", default="", help="measured numbers, one per line")
    ap.add_argument("--width", type=int, default=1000)
    a = ap.parse_args()

    box = [int(v) for v in a.box.split(",")]
    src = Image.open(a.context).convert("RGB") if a.context else None
    if a.context and src.width < box[2]:
        print("CONTEXT frame %dx%d does not contain the box %s" % (src.width, src.height, box), file=sys.stderr)
        return 2

    fonts = panel_font.fonts()
    title_f = panel_font.load(panel_font.SANS_BOLD, 24, "title")
    cap_f = panel_font.load(panel_font.SANS_BOLD, 16, "caption")
    small_f = panel_font.load(panel_font.SANS, 13, "small")
    foot_f = panel_font.load(panel_font.MONO, 15, "footer")
    scr = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    cap_lh = int(scr.textbbox((0, 0), "Ay", font=cap_f)[3]) + 4
    small_lh = int(scr.textbbox((0, 0), "Ay", font=small_f)[3]) + 5
    foot_lh = int(scr.textbbox((0, 0), "Ay", font=foot_f)[3]) + 6

    tiles = []
    for spec in a.tile:
        path, cap = parse_tile(spec)
        if not os.path.exists(path):
            print("MISSING SOURCE FRAME: %s" % path, file=sys.stderr)
            return 2
        im = Image.open(path).convert("RGB").crop(box)
        im = im.resize((max(1, round(im.width * a.zoom)), max(1, round(im.height * a.zoom))), Image.LANCZOS)
        tiles.append((im, cap, path))
    tile_w = max(im.width for im, _, _ in tiles)

    # captions wrap to the tile they belong to, minus half the gutter, so two tiles can never glue together
    capped = []
    for im, cap, path in tiles:
        lines = wrap(scr, cap, cap_f, tile_w - GAP // 2) if cap else []
        capped.append((im, lines, path))
    cap_block = max((len(l) for _, l, _ in capped if l), default=0) * (cap_lh + small_lh) + 6

    ctx = None
    if a.context:
        cbox = [int(v) for v in a.context_box.split(",")] if a.context_box else [
            max(0, box[0] - (box[2] - box[0])), max(0, box[1] - (box[3] - box[1])),
            min(src.width, box[2] + (box[2] - box[0])), min(src.height, box[3] + (box[3] - box[1]))]
        ctx = src.crop(cbox)
        scale = min(1.0, (a.width - 2 * PAD) / ctx.width)
        ctx = ctx.resize((round(ctx.width * scale), round(ctx.height * scale)), Image.LANCZOS)
        ImageDraw.Draw(ctx).rectangle([(box[0] - cbox[0]) * scale, (box[1] - cbox[1]) * scale,
                                       (box[2] - cbox[0]) * scale, (box[3] - cbox[1]) * scale],
                                      outline=MARK, width=3)

    foot_lines = []
    for line in a.footer.splitlines():
        if line.strip():
            foot_lines += wrap(scr, line, foot_f, a.width - 2 * PAD)

    title_h = int(scr.textbbox((0, 0), "Ay", font=title_f)[3]) + 12
    ctx_h = ctx.height + 8 if ctx else 0
    per_row = max(1, (a.width - 2 * PAD + GAP) // (tile_w + GAP))
    rows = [capped[i:i + per_row] for i in range(0, len(capped), per_row)]
    tiles_h = sum(max(im.height for im, _, _ in r) + cap_block + 10 for r in rows)
    out_h = PAD + title_h + ctx_h + tiles_h + (len(foot_lines) * foot_lh + 18 if foot_lines else 0) + PAD
    out = Image.new("RGB", (a.width, out_h), BG)
    d = ImageDraw.Draw(out)

    d.text((PAD, PAD - 4), a.title, fill=FG, font=title_f)
    y = PAD + title_h
    if ctx:
        out.paste(ctx, (PAD, y))
        d.rectangle([(PAD - 1, y - 1), (PAD + ctx.width, y + ctx.height)], outline=(70, 92, 112))
        d.text((PAD + ctx.width + 12, y + 4),
               "where this is\n(frame %dx%d, box %s)" % (src.width, src.height, ",".join(str(v) for v in box)),
               fill=DIM, font=small_f)
        y += ctx.height + 14

    for r in rows:
        x = PAD
        bottom = y + max(im.height for im, _, _ in r)
        for im, cap_lines, path in r:
            out.paste(im, (x, y))
            d.rectangle([(x - 1, y - 1), (x + im.width, y + im.height)], outline=(70, 92, 112))
            cy = bottom + 6
            for cl in cap_lines:
                d.text((x, cy), cl, fill=ACCENT, font=cap_f)
                cy += cap_lh
            if cap_lines:
                d.text((x, cy), os.path.basename(path), fill=DIM, font=small_f)
            x += im.width + GAP
        y = bottom + cap_block + 14

    if foot_lines:
        d.line([(PAD, y - 4), (a.width - PAD, y - 4)], fill=(58, 78, 96))
        for line in foot_lines:
            d.text((PAD, y + 6), line, fill=DIM, font=foot_f)
            y += foot_lh
    out.save(a.out)
    print("wrote %s (%dx%d): %d tiles of box %s at %.1fx%s" % (
        a.out, out.width, out.height, len(tiles), box, a.zoom, ", context marked" if ctx else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
