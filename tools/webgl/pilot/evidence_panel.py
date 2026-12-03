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

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import panel_font                                       # noqa: E402  one legible font resolver
BG = (16, 22, 28)
FG = (226, 238, 246)
DIM = (150, 176, 194)
ACCENT = (255, 226, 120)
BAR = (94, 200, 170)
BAR_BAD = (232, 128, 116)
PAD = 26


def fonts():
    """Exactly four fonts, always, from the shared resolver.

    The first version of this ended in `while True: yield default`, and `list(fonts())` on it grew
    until the OOM killer stopped the process - a generator that never ends must never be materialised.
    The second version asked for DejaVu, which is not installed on this host, so every panel silently
    fell back to PIL's embedded default face - size 10 at a size-15 request, where a space is two
    pixels, 0.13 of the point size - and the evidence images read as glued words.
    Both failures are now the resolver's job: it returns an outline face or raises.
    """
    return panel_font.fonts()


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
    # Label column: measured, not assumed. The old fixed 230 px column happened to fit the shrunken
    # fallback, then silently overprinted long labels once a real font made them wider, drawing the
    # value straight through the words ("fish failing, shipped rule3"). So the column is sized from
    # the labels that are actually on this panel, and a label that still does not fit is an error
    # rather than a panel a human has to decipher.
    keys = []
    for line in raw:
        if line.strip() and not line.startswith(("# ", "| ")):
            k, sep, _ = line.partition("\t")
            if sep and k.strip():
                keys.append(k.strip())
    widest = max([d0.textlength(k, font=mono) for k in keys] or [0.0])
    key_w = max(150, min(int(inner * 0.52), int(widest) + 26))
    over = [k for k in keys if d0.textlength(k, font=mono) > key_w - 12]
    if over:
        raise SystemExit("label column collision: %s exceed %d px - shorten the label or widen "
                         "the panel (--width), do not let it overprint the value"
                         % (", ".join(repr(k) for k in over[:3]), key_w))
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
            lines = wrap(d0, v, mono, inner - (key_w if key else 0))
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
                d.text((PAD + (key_w if key else 0), yy + i * 22), chunk, font=mono, fill=FG)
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
    return {"path": out, "px": canvas.size, "rows": len(raw), "key_w": key_w,
            "font": getattr(mono, "path", "unknown"), "layout": layout, "keys": keys}


def find_overprint(canvas, info, mono):
    """Labels with ink in the gap between the label and its value column.

    The gap must be empty; anything in it is a value printing through words, which is what a fixed
    230 px column did once real fonts made labels wider (docs/SIGNOFF-ASSETS.md 5: assert position,
    not presence)."""
    bad = []
    for item in info["layout"]:
        if item[0] != "kv" or not item[1]:
            continue
        key, lines, yy = item[1], item[2], item[3]
        end = int(PAD + mono.getlength(key)) + 1
        stop = PAD + info["key_w"]
        if stop <= end:
            continue
        strip = canvas.crop((end, yy, stop, yy + 22 * len(lines)))
        raw = strip.tobytes()                       # tobytes, not getdata: no deprecation either way
        bgr = bytes(BG)
        n_ink = sum(1 for i in range(0, len(raw), 3) if raw[i:i + 3] != bgr)
        if n_ink:
            bad.append("%s (%d ink px in the gap)" % (key, n_ink))
    return bad


def selftest():
    """The panel tool has to prove it cannot draw an unreadable image (docs/SIGNOFF-ASSETS.md 5).

    Three controls: a normal rows file must lay every value clear of its label; an over-long label
    must be refused rather than overprinted; and a host with no outline font must fail loudly instead
    of falling back to PIL's size-10 default face, whose two-pixel space shipped glued words for a day.
    """
    import tempfile

    msgs = []
    rows = "ok label\tsome measured value\n| bar\t0.355\t0.40\n"
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(rows)
        good = fh.name
    out = os.path.join(tempfile.gettempdir(), "evidence_panel_selftest.png")
    info = render(out, "T", "sub", "f", good, 1080)
    msgs.append("PASS  a normal rows file renders")

    # Pixel proof, not arithmetic proof: the defect that shipped was layout computing one column and
    # the draw site using another, so the check looks at ink. Between the end of a label and the start
    # of its value there must be nothing but background, or the value is printing through the words.
    canvas = Image.open(out).convert("RGB")
    mono = fonts()[3]
    gap_bad = find_overprint(canvas, info, mono)
    msgs.append("PASS  no value ink in any label gap" if not gap_bad
                else "FAIL  value overprints label: " + "; ".join(gap_bad[:2]))

    # Teeth check for the detector itself. Claim the value column starts far to the right of where it
    # was actually drawn: correctly placed values then fall inside the "must be empty" band, so a scan
    # that stays green here is decoration and not a check.
    stale = dict(info, key_w=900)
    msgs.append("PASS  the scan convicts a stale column" if find_overprint(canvas, stale, mono)
                else "FAIL  the scan missed a forced collision (detector is decorative)")

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write("x\tv\n" + "z" * 140 + "\t1\n")
        bad = fh.name
    try:
        render(out, "T", "sub", "f", bad, 700)
        msgs.append("FAIL  an over-long label was accepted and overprinted")
    except SystemExit as exc:
        msgs.append("PASS  collision refused: %s" % str(exc)[:58])

    keep = panel_font.SANS, panel_font.MONO, panel_font.SANS_BOLD
    try:
        panel_font.SANS = panel_font.MONO = panel_font.SANS_BOLD = ("/nonexistent/font.ttf",)
        try:
            panel_font.fonts()
            msgs.append("FAIL  no fonts on the host still returned a font")
        except panel_font.FontError:
            msgs.append("PASS  no legible font on the host is a hard error, not a silent smaller-face fallback")
    finally:
        panel_font.SANS, panel_font.MONO, panel_font.SANS_BOLD = keep
    print("selftest-panel: " + " | ".join(msgs))
    return 0 if all(m.startswith("PASS") for m in msgs) else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--title", required=True)
    ap.add_argument("--sub", default="")
    ap.add_argument("--footer", default="")
    ap.add_argument("--width", type=int, default=980)
    ap.add_argument("rows")
    a = ap.parse_args()
    info = render(a.out, a.title, a.sub, a.footer, a.rows, a.width)
    print("PANEL %s %dx%d from %d rows  label column %d px  font %s"
          % (info["path"], info["px"][0], info["px"][1], info["rows"], info["key_w"],
             os.path.basename(info["font"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
