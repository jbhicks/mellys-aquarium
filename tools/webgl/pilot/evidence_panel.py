#!/usr/bin/env python3
"""evidence_panel.py - render measured numbers as a reviewable image for a hub card.

WHY. `review_page.py --check` fails any card with no image evidence ("NO IMAGE"): a verdict the
human can only read as prose is not a verdict they can *look at*. Most of those cards are about
numbers - zip identities, byte budgets, gate counts, git facts - and the honest picture for a
number is a typeset panel of the measurement, not an invented illustration. Nothing here is drawn
by imagination: every character comes from a rows file the caller produced with a script.

rows file format (plain text, one instruction per line):
    # SECTION HEADING
    key \t value                      a label/value row (value wraps)
    | bar label \t value \t max      a horizontal bar, value/max, with the numbers printed
    (a blank line adds spacing)

usage: evidence_panel.py OUT.png --title T [--sub S] [--footer F] [--width N] ROWS.txt
"""
import argparse
import datetime
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BG = (16, 22, 28)
FG = (226, 238, 246)
DIM = (150, 176, 194)
ACCENT = (255, 226, 120)
BAR = (94, 200, 170)
BAR_BAD = (232, 128, 116)
PAD = 26


def fonts():
    """Exactly four fonts, always. The first version of this ended in `while True: yield default`,
    and `list(fonts())` on it grew until the OOM killer stopped the process - a generator that
    never ends must never be materialised."""
    out = []
    for name, size in (("DejaVuSans-Bold.ttf", 25), ("DejaVuSans-Bold.ttf", 17),
                       ("DejaVuSans.ttf", 15), ("DejaVuSansMono.ttf", 15)):
        try:
            out.append(ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size))
        except OSError:
            out.append(None)
    default = ImageFont.load_default()
    return [f if f is not None else default for f in out]


def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def render(out, title, sub, footer, rows_path, width):
    raw = open(rows_path, encoding="utf-8").read().splitlines()
    big, h2, body, mono = fonts()
    probe = Image.new("RGB", (8, 8))
    d0 = ImageDraw.Draw(probe)

    # pass 1: lay the lines out so the canvas fits exactly. The rows must start BELOW the title
    # block - the first version laid them out from PAD and so drew them underneath the heading,
    # with the divider landing in the middle of the content.
    inner = width - 2 * PAD
    sub_lines = wrap(d0, sub, body, inner) if sub else []
    header_h = 34 + (24 * len(sub_lines)) + 14
    layout = []          # (kind, payload...)
    y = PAD + header_h
    for line in raw:
        if not line.strip():
            y += 8
            continue
        if line.startswith("# "):
            y += 10
            layout.append(("head", line[2:], y))
            y += 30
        elif line.startswith("| "):
            # the line BEGINS with the label ("| label\tvalue\tmax"), so the split has no empty
            # leading field. An earlier version unpacked it as if it did and silently drew the
            # VALUE as the label, with the max landing in the value slot: bars that said 0%.
            parts = (line[2:] + "\t\t\t").split("\t")
            label, val, mx = parts[0].strip(), parts[1].strip(), parts[2].strip()
            layout.append(("bar", label, val, mx, y))
            y += 46
        else:
            k, _, v = line.partition("\t")
            v = v.strip() or k.strip()
            key = k.strip() if _ else ""
            lines = wrap(d0, v, mono, inner - (230 if key else 0))
            layout.append(("kv", key, lines, y))
            y += 22 * len(lines) + 6
    canvas = Image.new("RGB", (width, y + PAD + 34), BG)
    d = ImageDraw.Draw(canvas)

    d.text((PAD, PAD - 6), title, font=big, fill=ACCENT)
    for i, chunk in enumerate(sub_lines):
        d.text((PAD, PAD + 30 + i * 22), chunk, font=body, fill=DIM)
    d.line([(PAD, PAD + header_h - 6), (width - PAD, PAD + header_h - 6)], fill=(48, 66, 80))

    for item in layout:
        if item[0] == "head":
            d.text((PAD, item[2]), item[1], font=h2, fill=(160, 220, 255))
        elif item[0] == "kv":
            _, key, lines, yy = item
            if key:
                d.text((PAD, yy), key, font=mono, fill=DIM)
            for i, chunk in enumerate(lines):
                d.text((PAD + (230 if key else 0), yy + i * 22), chunk, font=mono, fill=FG)
        else:
            _, label, val, mx, yy = item
            d.text((PAD, yy), label, font=body, fill=FG)
            try:
                f = float(val.replace(",", ""))
                m = float(mx.replace(",", ""))
            except ValueError:
                f = m = 0.0
            frac = 0.0 if not m else max(0.0, min(1.0, f / m))
            bx, by, bw, bh = PAD, yy + 24, inner - 240, 13
            d.rounded_rectangle((bx, by, bx + bw, by + bh), 4, outline=(70, 92, 108))
            d.rounded_rectangle((bx, by, bx + max(3, int(bw * frac)), by + bh), 4,
                                fill=BAR if frac < 0.9 else BAR_BAD)
            d.text((bx + bw + 12, yy + 18), "%s / %s  (%.0f%%)" % (val, mx, 100 * frac),
                   font=mono, fill=FG if frac < 0.9 else BAR_BAD)

    foot = footer or "measured %s  tree %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        os.popen("git -C %s rev-parse --short HEAD" % ROOT).read().strip() or "unknown")
    d.text((PAD, y + 8), foot, font=body, fill=DIM)
    canvas.save(out)
    return {"path": out, "px": canvas.size, "rows": len(raw)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--title", required=True)
    ap.add_argument("--sub", default="")
    ap.add_argument("--footer", default="")
    ap.add_argument("--width", type=int, default=980)
    ap.add_argument("rows")
    a = ap.parse_args()
    info = render(a.out, a.title, a.sub, a.footer, a.rows, a.width)
    print("PANEL %s %dx%d from %d rows" % (info["path"], info["px"][0], info["px"][1], info["rows"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
