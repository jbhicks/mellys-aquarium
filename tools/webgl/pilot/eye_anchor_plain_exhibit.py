#!/usr/bin/env python3
"""eye_anchor_plain_exhibit.py - explain the eye-law evidence to a reader who has never seen it.

WHY THIS EXISTS. The V-44 card shipped anchor_vs_law.png / anchor_exhibit.png / four_defects.png,
and the honest response was "are the circles supposed to be showing where the eyes are supposed to
be? I don't understand what I'm being told here." That is a defect in MY exhibit: same-sized circles
on a tiny fish under a one-line caption is not self-explanatory, and a reviewer who cannot tell which
ring is which cannot give a verdict at all.

So this sheet says the whole thing in words on the image and, per species, shows:

  1. the probe's OWN published overlay (eye_readability_probe.evidence_png - red = the disc it
     measured, amber = the law's annulus, green = the eye-row band), reused rather than redrawn, so
     the geometry on this sheet is by construction the geometry the finding was measured with;
  2. a blow-up of exactly the measured spot, so a reader can judge pupil vs fin ray vs background;
  3. a green cross at a spot the checker's own law would accept (full_law_at_anchor.json), which is
     what separates "the aim was wrong" from "the art is wrong" - and its absence is the answer to
     that question too, so a fish with no legal spot is drawn without one and says so.

THREE BUGS THIS FILE HAS ALREADY HAD, AND WHAT EACH ONE COST

1. It read `tmp/eye4/fleet_ev.json`, a scratch replay from the day before. When the anchor-aim law
   changed, the scratch file did not move, and the sheet went on printing "anthias: the CHECKER IS
   WRONG" after the amended gate had started PASSing anthias. A human was told the opposite of the
   truth, by an instrument. It now reads the TRACKED published snapshot
   (`tools/webgl/pilot/eye_readability_probe.json`, the file the gate itself runs on) and refuses to
   draw if that snapshot was measured under different law constants from the code drawing the sheet.
2. Its verdict sentence was hard-coded English per species. Now the sentence is chosen by the
   MEASURED state (published verdict, plus how many legal anchors exist), so prose cannot age out of
   agreement with the data it describes. There is a control for this in --selftest.
3. With real fonts (panel_font), the caption block crept up into the value column and printed through
   it. Both layout checks below are position assertions, per docs/SIGNOFF-ASSETS.md section 5, and
   both are given a planted collision in --selftest, because a check that cannot fail is decoration.

usage: eye_anchor_plain_exhibit.py [OUT.png]
       eye_anchor_plain_exhibit.py --selftest
"""
import importlib.util
import json
import os
import sys
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably


import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
EYE4 = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4")
PUBLISHED = os.path.join(ROOT, "tools", "webgl", "pilot", "eye_readability_probe.json")

SPECIES = ["anthias", "stripebelly_puffer", "garibaldi_damselfish", "mandarin_fish"]
UP = 6      # the probe's NEAREST scale: pos/r are in this space
DISPLAY = 1  # the published overlay is already 6x; scaling it further pushed the close-up
# panel off the canvas, and 6x is what the close-up exists to make unnecessary
FRAME = 16   # background margin drawn AROUND the published overlay. The law's best admitted spot on the
             # puffer is at y=356 of a 360 px overlay, so an unclipped marker needs room outside the
             # frame; without it PIL silently cut the marker into a half-moon at exit code 0.
ARM = 13     # half-length of the cross arms, in canvas px (must be <= FRAME + overlay slack)
BLOW = 8    # extra zoom on the close-up (so it is 48x native)
LEAD = 24   # px between the media block and the caption block under it
ROW_LH = 22
# The eye-row law counts a segment as an eye when there are at least this many (eye_readability_probe
# measure_cell: `n >= max(2, round(SEG_MIN_W * row_opaque))`, with SEG_MIN_W = 0.08 of head-row width).
# The floor of 2 is what the caption quotes, so it is stated here rather than remembered per string.
SEG_FLOOR = 2

# Sentences keyed by the MEASURED state, not by the species. `state_of` derives the key from the
# published record, so a verdict change moves the words with it. {..} fields are filled per species.
PLAIN = {
    "aim_fixed": (
        "VERDICT: the ART was never the problem, and the gate now agrees. Its own search admits",
        "{n_legal} spots on this head-on view. {n_pass} of them score a real PASS. The best has arc",
        "{best_arc} and {best_segs} eye segments, which is a pupil plus a lighter ring. The dot it",
        "finally published is one of those. Its arc is {gate_arc}, and {bg_pct}% of its halo sits on",
        "open water. Before the aim fix, this fish was filed as a defect. It was the checker."),
    "no_legal_spot": (
        "VERDICT: a real defect, and NOT a matter of aim. Every position in this head-on view was",
        "tested against the law's own admission floor. Not one qualified, so no choice of spot could",
        "clear this fish. Its published dot scored arc {gate_arc}, against the {floor} floor. The eye",
        "you can see is real. It simply does not form a pupil plus a lighter ring at this pixel size,",
        "which is why the fix here is art, not a threshold."),
    "legal_but_no_pass": (
        "VERDICT: a real defect, and NOT a matter of aim. {n_legal} spots here clear the admission floor",
        "and the arc law. The best of them is the green cross, at arc {best_arc}. But none of them",
        "passes the eye-row test. That test wants {want_segs} bright segments, and this one finds",
        "{best_segs}. Re-aiming the checker cannot rescue this fish. Only an eye that reads as one will."),
}

RED = (255, 92, 74)
AMBER = (255, 208, 92)
CYAN = (110, 226, 255)
GREEN = (150, 240, 170)
FG = (228, 240, 248)
DIM = (158, 182, 200)
BG = (13, 19, 25)


def fonts():
    """The four roles from the one resolver (INCIDENTS #14: never a silent smaller-face fallback)."""
    return panel_font.fonts()


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


_M = {}


def probe_module():
    """The eye probe, imported ONCE.

    This used to re-exec the module inside load_probe(), which had two costs: it was slow, and it made
    the stale-law guard untestable, because a control that patched the module's constants was patching
    an object that the next call threw away and re-read from disk. One instance, so the guard compares
    against the same values the sheet is drawn with, and --selftest can genuinely move one.
    """
    if "erp" not in _M:
        spec = importlib.util.spec_from_file_location(
            "erp", os.path.join(HERE, "eye_readability_probe.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _M["erp"] = mod
    return _M["erp"]


def load_probe():
    """The tracked published snapshot, refused if it was measured under different law than this sheet.

    This is the guard against the bug that shipped: the exhibit once read a scratch replay, kept
    printing a superseded verdict, and put it in front of a human. `law` in the snapshot is the
    probe's own record of the constants it measured with, so comparing it to the module's current
    values turns "is this evidence current?" into a measured fact rather than a memory.
    """
    erp = probe_module()
    if not os.path.exists(PUBLISHED):
        sys.exit("missing %s - the tracked fleet snapshot. Regenerate: eye_readability_probe.py --fleet"
                 % PUBLISHED)
    d = json.load(open(PUBLISHED))
    law = d.get("law") or {}
    drift = []
    for json_key, attr in (("ring_bg_max", "RING_BG_MAX"), ("upscale", "UP"), ("alpha_floor", "ALPHA")):
        want = getattr(erp, attr)
        if json_key not in law:
            drift.append("%s absent from the snapshot (code says %s)" % (json_key, want))
        elif abs(float(law[json_key]) - float(want)) > 1e-9:
            drift.append("%s: snapshot %.3f vs code %.3f" % (json_key, law[json_key], want))
    if drift:
        sys.exit("stale snapshot: %s\n%s was measured under different law than the code drawing this "
                 "sheet. Re-run: .venv/bin/python tools/webgl/pilot/eye_readability_probe.py --fleet"
                 % ("; ".join(drift), PUBLISHED))
    return erp, d


def state_of(verdict, n_legal, n_pass):
    """Which sentence this fish gets, decided by measurement."""
    if verdict == "PASS":
        return "aim_fixed"
    if n_legal == 0:
        return "no_legal_spot"
    assert n_pass == 0, ("a legal anchor that fully passes is still published as FAIL - the gate "
                         "disagrees with its own replay, so this sheet must not editorialise")
    return "legal_but_no_pass"


def header_lines(erp, d):
    """The header, counted off the same snapshot the panels are drawn from (no remembered numbers)."""
    sp = d["species"]
    gated = {k: v for k, v in sp.items() if (v.get("class") or "") == "gated"}
    fails = sorted(k[:-2] for k, v in gated.items() if v["verdict"] == "FAIL")
    passes = sorted(k[:-2] for k, v in gated.items() if v["verdict"] == "PASS")
    diam = [v["measure"]["disc"]["r"] * 2.0 / UP for v in sp.values() if v.get("measure", {}).get("disc")]
    counts = d["summary"]
    return [
        "Every shipped fish has a head-on view, and a viewer must be able to see its eye.",
        "A checker hunts for a dark pupil ringed by something lighter. This sheet shows where it looked.",
        "",
        "The RED ring is the dot the checker measured. The AMBER ring is the halo it demanded around",
        "it. Green lines bracket the band of rows it was allowed to search. A GREEN CROSS marks the",
        "best spot the law's own search admits on that fish. It is NOT a claim about where the eye",
        "is. That is the question under review.",
        "",
        'The word "arc" means how much of the amber ring is genuinely lighter than the dot inside it.',
        "The floor is %.2f. A real eye scores high, while a fin ray or open water scores whatever it" % erp.ARC_MIN,
        "happens to score.",
        "",
        "MEASURED ON THIS SNAPSHOT (generated %s): %d species, %d judged, %d PASS, %d FAIL%s."
        % (d["generated"], counts["species"], len(gated), len(passes), len(fails),
           ": " + ", ".join(s.replace("_", " ") for s in fails) if fails else ""),
        "The other %d get no verdict on this sheet. The law's own admission tests hold them out for"
        % (counts["species"] - len(gated),),
        "a reason upstream of the eye. Breakdown: %d no usable head-on face, %d outside the"
        % (counts.get("no_face", 0), counts.get("out_of_range", 0)),
        "searchable range, %d bright-head calibration gap." % counts.get("law_gap", 0),
        "",
        "SIZE: every head-on eye in this fleet measures %.1f-%.1f pixels across at native resolution"
        % (min(diam), max(diam)),
        "(%d species measured). The blocks you see are single pixels magnified, not a low-quality"
        % len(diam),
        "image. That is the real issue this sheet is about.",
    ]


def rects_clear(rects, gap=2):
    """Pairs of drawn-text boxes that overlap - the overprint that shipped, caught before it draws."""
    bad = []
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if a["kind"] == b["kind"]:
                continue
            if (a["x0"] - gap < b["x1"] and b["x0"] - gap < a["x1"]
                    and a["y0"] - gap < b["y1"] and b["y0"] - gap < a["y1"]):
                bad.append("%s@%d vs %s@%d" % (a["kind"], a["y0"], b["kind"], b["y0"]))
    return bad


def rects_off_canvas(rects, W, H, edge=4):
    """Text that ran past the canvas: a value column that outgrew its remaining width used to be
    silently cut off the right edge by PIL, at exit code 0, and the cut-off words were the reason the
    checker failed. `edge` allows the 1-2 px that antialiasing puts past the nominal box."""
    bad = []
    for r in rects:
        if r["x1"] > W - edge or r["y1"] > H - edge or r["x0"] < edge or r["y0"] < edge:
            bad.append("%s@(%d,%d) w%.0f" % (r["kind"], r["x0"], r["y0"], r["x1"] - r["x0"]))
    return bad


def band_ink(canvas, band):
    """Non-background pixels in a strip that layout promised to leave empty."""
    strip = canvas.crop(band)
    raw = strip.tobytes()
    bgr = bytes(BG)
    return sum(1 for i in range(0, len(raw), 3) if raw[i:i + 3] != bgr)


def build(out_path, erp, cap_lift=0, quiet=False):
    """Render the sheet. `cap_lift` exists ONLY for --selftest: it drags the caption block up into the
    media block so the two layout checks have a planted collision to catch."""
    ev = load_probe_cached()[1]["species"]
    law = json.load(open(os.path.join(EYE4, "full_law_at_anchor.json")))["species"]
    integ = {x["stem"]: x for x in
             json.load(open(os.path.join(EYE4, "anchor_integrity.json")))}
    raw = os.path.join(EYE4, "probe_overlays")
    os.makedirs(raw, exist_ok=True)

    big, h2, body, mono = fonts()
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    W, PAD = 1240, 44
    inner = W - 2 * PAD

    rows = []
    for stem in SPECIES:
        rec = ev[stem + "_r"]
        m = rec["measure"]
        dc = m["disc"]
        overlay_path = erp.evidence_png(stem, "r", m, raw)
        if not overlay_path:
            sys.exit("probe emitted no overlay for %s" % stem)
        overlay = Image.open(overlay_path).convert("RGB")
        disp = overlay.resize((overlay.width * DISPLAY, overlay.height * DISPLAY), Image.NEAREST)
        # Draw the overlay inside a background margin. The law's best admitted spot on the puffer is at
        # y=356 of a 360 px overlay, and an unclipped marker needs room outside the frame: PIL cut the
        # old ring into a half-moon, at exit code 0, and the sheet still printed its "marker verified"
        # line because the colour it sampled was its own ink.
        pad = Image.new("RGB", (disp.width + 2 * FRAME, disp.height + 2 * FRAME), BG)
        pad.paste(disp, (FRAME, FRAME))

        cell = erp.load_cell(os.path.join(FISH, rec["sheet"]))
        # ONE upscale, kept as RGBA: the crop needs the three colour channels, the mask needs the
        # alpha, and converting to RGB first is what made an earlier draft of this line index a
        # channel that no longer existed.
        big6 = np.asarray(Image.fromarray(cell).resize(
            (cell.shape[1] * UP, cell.shape[0] * UP), Image.NEAREST))
        arr = big6[..., :3]
        mask = big6[..., 3] > erp.ALPHA          # the same content floor the probe scores with
        px, py = int(dc["pos"][0]), int(dc["pos"][1])
        half = 12
        x0, x1 = max(0, px - half), min(arr.shape[1], px + half)
        y0, y1 = max(0, py - half), min(arr.shape[0], py + half)
        crop = Image.fromarray(arr[y0:y1, x0:x1]).resize(((x1 - x0) * BLOW, (y1 - y0) * BLOW),
                                                        Image.NEAREST)
        L = law[stem]
        best = L.get("best") or {}
        bp = [int(v) for v in best["pos"]] if best.get("pos") else None
        st = state_of(rec["verdict"], L["n_legal"], L.get("n_pass") or 0)
        # The cross is drawn only where it ARGUES the defect: "even the best spot its own search admits
        # still fails". On a PASS fish the published dot is itself an admitted spot, so a second ring
        # elsewhere (here, at anthias' arc 0.71 anchor 38% off the fish) only reads as "is THAT the
        # eye?" - which is the confusion this whole sheet exists to remove.
        key = {"aim_fixed": "no green cross: the dot above is itself one the law admits, and it passes",
               "no_legal_spot": "no green cross: the law admits NO spot on this fish",
               "legal_but_no_pass": "green cross = the best spot the law admits here, and it still fails"}
        bxp = PAD + pad.width + 78
        avail = W - PAD - bxp - 8
        if avail < 240:
            sys.exit("no room for the value column beside a %d px overlay (%d px left): widen W or move"
                     " the close-up, do not let the text run off the canvas" % (pad.width, avail))
        raw_vals = (("this is the dot it chose, magnified", AMBER),
                    ("arc %.2f  (needs %.2f)" % (dc["arc"], erp.ARC_MIN), FG),
                    ("eye segments %d  (wants %d)" % (m["eye_row"]["n_segments"], SEG_FLOOR), FG),
                    ("spots the law admits: %d" % L["n_legal"], FG),
                    ("%.0f%% of that halo is open water" % (100 * integ[stem]["bg_in_ring"]), FG),
                    ("dot sits %.2f radii from the body edge" % integ[stem]["edge_over_r"], FG),
                    ("its own words: %s" % " ".join((m.get("reason") or "passed").split()), DIM))
        vals, val_lines = [], 0
        for txt, col in raw_vals:
            got = wrap(probe, txt, mono, avail)
            val_lines += len(got)
            vals.append((got, col))
        rows.append(dict(stem=stem, rec=rec, disp=pad, fish=disp, crop=crop, px=px, py=py,
                         r=int(dc["r"]),
                         bp=bp, arc=dc["arc"], reason=m.get("reason"), state=st, bxp=bxp,
                         mask=mask, n_legal=L["n_legal"], n_pass=L.get("n_pass") or 0, best=best,
                         vals=vals,
                         key=key[st], key_lines=len(wrap(probe, key[st], mono, bxp - PAD - 16)),
                         val_lines=val_lines,
                         # A legal anchor keeps at least half its halo on the fish, so its CENTRE is
                         # fish content. When it is not, the coordinates are wrong: this is the check
                         # that convicts a transposed (y, x) position, which is how the puffer's marker
                         # landed in open water at the bottom-left of the cell while the sheet still
                         # reported its marker as verified.
                         bp_on_fish=on_fish(mask, bp),
                         bg=integ[stem]["bg_in_ring"], edge=integ[stem]["edge_over_r"]))
        if not quiet:
            print("GEO %-22s overlay=%dx%d  dot=(%d,%d) r=%d  verdict=%-5s state=%-17s legal=%-3d"
                  " pass=%-3d val_lines=%d  cross=%s"
                  % (stem, overlay.size[0], overlay.size[1], px, py, dc["r"], rec["verdict"], st,
                     L["n_legal"], L.get("n_pass") or 0, val_lines, st == "legal_but_no_pass"))

    caps_all = []
    for r in rows:
        txt = [s.format(n_legal=r["n_legal"], n_pass=r["n_pass"],
                        best_arc="%.2f" % r["best"].get("arc", 0.0),
                        best_segs=r["best"].get("segs", 0), gate_arc="%.2f" % r["arc"],
                        bg_pct=int(round(100 * r["bg"])), floor="%.2f" % erp.ARC_MIN,
                        want_segs=SEG_FLOOR)
               for s in PLAIN[r["state"]]]
        lines = []
        for s in txt:
            lines.extend(wrap(probe, s, body, inner))
        caps_all.append(lines)

    head = header_lines(erp, load_probe_cached()[1])
    # The header block is measured from the line count the loop will actually draw, and the rule sits
    # BELOW the last line's glyphs. It used to sit at `last_y + 16`, which is inside a 15 px face's own
    # box, so the divider printed through the last sentence and no exit code could see it.
    head_last = 22 + 40 + ROW_LH * len(head)
    rule_y = head_last + ROW_LH + 8
    head_h = rule_y - 22 + 26
    # Row height is measured from the real line counts, not a constant: the key line wraps with the
    # font, and a value block that ran past `media_h` is exactly what printed through the caption.
    media_h = 0
    for r in rows:
        r["media_h"] = max(r["disp"].size[1] + 6 + 20 * r["key_lines"] + 6,
                           r["crop"].size[1] + 18 + 20 * r["val_lines"] + 6)
        media_h = max(media_h, r["media_h"])
    cap_h = max(len(c) for c in caps_all) * ROW_LH
    row_h = 32 + media_h + LEAD + cap_h + 34
    canvas = Image.new("RGB", (W, int(head_h + row_h * len(rows) + PAD)), BG)
    d = ImageDraw.Draw(canvas)
    rects, bands = [], []

    def put(xy, txt, font, fill, kind):
        x, y = xy
        d.text((x, y), txt, font=font, fill=fill)
        rects.append(dict(kind=kind, x0=x, y0=y, x1=x + d.textlength(txt, font=font),
                          y1=y + ROW_LH))

    put((PAD, 22), "WHERE THE EYE CHECKER LOOKED, IN PLAIN TERMS", big, (255, 226, 120), "title")
    y = 22 + 40
    for line in head:
        y += ROW_LH
        if line:
            put((PAD, y), line, body, FG, "header")
    d.line([(PAD, rule_y), (W - PAD, rule_y)], fill=(56, 76, 94))
    # A drawn rule is layout too: registered as a box so a future header that grows into it fails the
    # same collision test as text, instead of becoming the next invisible overprint.
    rects.append(dict(kind="rule", x0=PAD, y0=rule_y, x1=W - PAD, y1=rule_y + 2))
    y = 22 + head_h

    for r, caps in zip(rows, caps_all):
        put((PAD, y), "%s   -   the checker's verdict: %s"
            % (r["stem"].replace("_", " "), r["rec"]["verdict"]), h2, CYAN, "rowhead")
        base = y + 32
        canvas.paste(r["disp"], (PAD, base))
        ox, oy = PAD, base
        # The frame the reader knows is the FISH cell, so the rule traces the inner image, not the
        # margin that exists to hold the marker.
        fx, fy = ox + FRAME, oy + FRAME
        d.rectangle((fx - 2, fy - 2, fx + r["fish"].size[0] + 2, fy + r["fish"].size[1] + 2),
                    outline=(74, 96, 112), width=2)
        if (r["bp"] and r["state"] == "legal_but_no_pass"
                and 0 <= r["bp"][0] < r["fish"].width and 0 <= r["bp"][1] < r["fish"].height):
            # fish-relative, not canvas-relative: an earlier version omitted ox/oy and drew this
            # marker up in the header, where a colour check still "passed" by sampling its own ink
            bx, by = fx + r["bp"][0] * DISPLAY, fy + r["bp"][1] * DISPLAY
            # a CROSS, because that is the word the legend uses. It used to be a circle: on the puffer
            # the spot is at y=356 of 360, so the ring became a half-moon clipped by the frame edge.
            d.line((bx - ARM, by, bx + ARM, by), fill=GREEN, width=3)
            d.line((bx, by - ARM, bx, by + ARM), fill=GREEN, width=3)
            r["marker_in_frame"] = (ARM <= bx - ox and bx + ARM <= ox + r["disp"].size[0]
                                    and ARM <= by - oy and by + ARM <= oy + r["disp"].size[1])
            r["marker_xy"] = (bx, by)
        # The meaning of the cross is printed ONCE, under the overlay, in a column of its own: an
        # inline label beside the cross had no reserved zone and landed on top of this very line.
        ky = base + r["disp"].size[1] + 6
        for i, line in enumerate(wrap(probe, r["key"], mono, r["bxp"] - ox - 16)):
            put((ox, ky + i * 20), line, mono, DIM, "imgkey")

        bxp = r["bxp"]
        canvas.paste(r["crop"], (bxp, base))
        cw, ch = r["crop"].size
        d.rectangle((bxp - 3, base - 3, bxp + cw + 3, base + ch + 3), outline=AMBER, width=3)
        cy = base + ch + 18
        for lines, col in r["vals"]:
            for line in lines:
                put((bxp, cy), line, mono, col, "value")
                cy += 20

        # This row's own media height, so a short overlay does not leave the caption 100 px below it.
        ty = base + r["media_h"] + LEAD - cap_lift
        # The strip between where the caption was promised and where it actually starts. Drawn
        # correctly it is the LEAD gap and must be empty; if the caption is lifted into the media
        # block the same box spans the lifted lines, so it fills with ink. One box, both directions.
        bands.append((PAD, min(ty, base + r["media_h"] + 2), W - PAD, max(ty, base + r["media_h"] + 2)))
        for i, line in enumerate(caps):
            put((PAD, ty + i * ROW_LH), line, body, FG, "caption")
        # The rule goes just under this row's caption, not a fixed offset from the row box: the pitch
        # is row_h, so a rule at `row_h - 30` would sit inside the NEXT row's heading.
        row_rule_y = ty + len(caps) * ROW_LH + 12
        d.line([(PAD, row_rule_y), (W - PAD, row_rule_y)], fill=(38, 54, 68))
        rects.append(dict(kind="rule", x0=PAD, y0=row_rule_y, x1=W - PAD, y1=row_rule_y + 2))
        # Pitch is `row_h` measured from the row heading, and row_h ALREADY counts those 32 px. Adding
        # them again on the way out moved every row 32 px below its budget, so the last caption ran off
        # the bottom of the canvas - the same fault class as measuring a column in one place and using
        # another, and the reason the bounds check exists.
        y = base + row_h - 32

    canvas.save(out_path)
    return canvas, rects, bands, rows


_L = {}


def load_probe_cached():
    if not _L:
        _L.update(v=load_probe())
    return _L["v"]


def audit(canvas, rects, bands):
    """Every geometry promise this sheet makes, in one place, so the render and the selftest cannot
    drift apart the way `layout measured a column / the draw site kept 230 px` did.

    Returns findings as (kind, detail); an empty list is a clean sheet. Three checks: no two text boxes
    overlap, nothing runs off the canvas, and the gap above each caption block stays empty of ink.
    """
    W, H = canvas.size
    over, off = rects_clear(rects), rects_off_canvas(rects, W, H)
    return ([("overlap", m) for m in over]
            + [("off-canvas", m) for m in off]
            + [("gap-ink", "row %d: %d ink px where layout promised none" % (i, n))
               for i, n in enumerate(band_ink(canvas, b) for b in bands) if n])


def on_fish(mask, pos):
    """Is this (x, y) point fish content? A legal anchor must be, because the halo law demands at
    least half the annulus on the silhouette, so the centre is inside it."""
    if not pos:
        return None
    x, y = int(pos[0]), int(pos[1])
    return bool(mask[y, x]) if 0 <= y < mask.shape[0] and 0 <= x < mask.shape[1] else False


def _is_green(px):
    return px[1] >= GREEN[1] - 60 and sum(px) > sum(GREEN) - 90


def cross_missing_ink(canvas, bx, by):
    """Arm-tip positions of the green cross that carry no green ink - i.e. a marker that was clipped,
    mis-centred, or never drawn.

    Sampling the four TIPS (not the centre) is the point: the puffer's admitted spot is at y=356 of a
    360 px overlay, which is exactly where the old circle lost its bottom half to the frame edge while
    the sheet still reported its marker as verified. A tip outside the canvas counts as missing too.
    """
    W, H = canvas.size
    missing = []
    for x, y in ((bx - ARM, by), (bx + ARM, by), (bx, by - ARM), (bx, by + ARM)):
        if not (0 <= x < W and 0 <= y < H) or not _is_green(canvas.getpixel((x, y))):
            missing.append((x, y))
    return missing


def main():
    if "--selftest" in sys.argv:
        return selftest()
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(EYE4, "anchor_plain_exhibit.png")
    erp = load_probe_cached()[0]
    canvas, rects, bands, rows = build(out_path, erp)
    findings = audit(canvas, rects, bands)
    for kind in ("overlap", "off-canvas", "gap-ink"):
        hits = [d for k, d in findings if k == kind]
        print("%-10s %s" % (kind.upper(), "PASS  %s" % {
            "overlap": "no text block overlaps another",
            "off-canvas": "every text box is inside the %dx%d canvas" % canvas.size,
            "gap-ink": "the strip above all %d caption blocks is empty" % len(bands)}[kind]
            if not hits else "FAIL  " + "; ".join(hits[:3])))

    n_cross = 0
    for r in rows:
        hit = pos_ok = None
        if "marker_xy" in r:
            n_cross += 1
            bx, by = r["marker_xy"]
            missing = cross_missing_ink(canvas, bx, by)
            hit = not missing
            pos_ok = bool(r.get("marker_in_frame")) and r.get("bp_on_fish") is not False
            r["bad"] = not (hit and pos_ok)
            if missing:
                r["missing_tips"] = missing
        print("CROSS  %-22s verdict=%-5s state=%-17s all-arms-inked=%s inside-frame=%s on-fish=%s"
              % (r["stem"], r["rec"]["verdict"], r["state"], hit, pos_ok, r.get("bp_on_fish")))
    n_bad_cross = sum(1 for r in rows if r.get("bad"))
    print("EXHIBIT %s  crosses drawn: %d (%d misdrawn); sentences by state: %s"
          % (out_path, n_cross, n_bad_cross,
             ", ".join("%s=%d" % (s, sum(1 for r in rows if r["state"] == s))
                       for s in ("aim_fixed", "no_legal_spot", "legal_but_no_pass"))))
    print(json.dumps({"path": out_path, "px": list(canvas.size),
                      "findings": [k for k, _ in findings] or "none",
                      "crosses": n_cross, "crosses_misdrawn": n_bad_cross}))
    return 1 if (findings or n_bad_cross) else 0


def selftest():
    """Prove the two guards have teeth, then prove the sheet does not contradict its own snapshot."""
    import tempfile
    msgs = []
    erp = load_probe_cached()[0]
    out = os.path.join(tempfile.gettempdir(), "exhibit_selftest.png")
    canvas, rects, bands, rows = build(out, erp, quiet=True)
    clean = audit(canvas, rects, bands)
    msgs.append("PASS  renders from the tracked snapshot: no overlap, nothing off-canvas, gaps empty"
                if not clean else "FAIL  the shipped sheet breaks its own layout rules: "
                + "; ".join("%s(%s)" % f for f in clean[:3]))

    # Teeth, check 0: the off-canvas detector. Feed it a box 40 px past the right edge - what a value
    # column does when an overlay is wide - and require it to say so. PIL clips silently, so without
    # this the sheet loses the tail of a sentence at exit code 0, which is how the reason text shipped
    # truncated for a whole draft of this file.
    W, H = canvas.size
    ghost = dict(kind="value", x0=W - 260, y0=100, x1=W + 40, y1=122)
    msgs.append("PASS  the bounds test convicts a box past the canvas edge"
                if rects_off_canvas([ghost], W, H)
                else "FAIL  text ran off the canvas and the bounds test stayed silent")

    # Teeth, check 1: drag the caption block up into the media block (the bug real fonts caused) and
    # require both the box test and the pixel test to notice.
    c2 = os.path.join(tempfile.gettempdir(), "exhibit_selftest_collision.png")
    canvas2, rects2, bands2, _ = build(c2, erp, cap_lift=120, quiet=True)
    got_rects = rects_clear(rects2)
    got_ink = any(band_ink(canvas2, b) for b in bands2)
    msgs.append("PASS  a lifted caption is caught by the box test" if got_rects
                else "FAIL  boxes overlapped and the test stayed silent (decorative)")
    msgs.append("PASS  a lifted caption is caught by the pixel test" if got_ink
                else "FAIL  ink printed into an empty-gap band and the scan missed it")

    # Teeth, check 2: the prose is chosen by measurement, so a flip must flip the sentence. Feed it
    # the three states the fleet can be in and require three different sentences.
    got = {state_of("PASS", 32, 20), state_of("FAIL", 0, 0), state_of("FAIL", 5, 0)}
    msgs.append("PASS  prose keys off measurement (PASS->aim_fixed, FAIL+0 legal->no_legal_spot, "
                "FAIL+legal->legal_but_no_pass)" if got == set(PLAIN)
                else "FAIL  verdict states collapse: %s" % sorted(got))
    try:
        state_of("FAIL", 5, 3)
        msgs.append("FAIL  accepted a replay that says an anchor fully passes while the gate says FAIL")
    except AssertionError:
        msgs.append("PASS  refuses to editorialise when the gate and its own replay disagree")

    # Teeth, check 3: the coordinate-order invariant. This sheet's own history: eye_verdict_at_anchor
    # serialised best-anchor positions as [y, x] while every other record in the lane is [x, y], so the
    # puffer's cross was drawn 200+ px away in open water and the sheet still called the marker verified.
    # The halo law guarantees a legal anchor's centre is fish content, so a swap is measurable. Asserted
    # on both species that have an anchor: correct position on, swapped position off.
    with_anchor = [r for r in rows if r["bp"] and r["bp_on_fish"] is not None]
    swap_caught = [r["stem"] for r in with_anchor
                   if r["bp_on_fish"] and not on_fish(r["mask"], [r["bp"][1], r["bp"][0]])]
    msgs.append("PASS  the on-fish invariant convicts a transposed anchor (%s)"
                % ", ".join(swap_caught)
                if len(swap_caught) == len(with_anchor) and with_anchor
                else "FAIL  transposition would slip through: convicted %s of %s"
                % (len(swap_caught), len(with_anchor)))

    # Teeth, check 4: the cross probe. Paint out one arm of the real marker, and separately plant a
    # cross whose arm hangs off the canvas (the puffer's clipping, in miniature). Both must convict,
    # because the check exists precisely to catch a marker that is drawn but not fully there.
    bx, by = next(r["marker_xy"] for r in rows if "marker_xy" in r)
    before = cross_missing_ink(canvas, bx, by)
    ImageDraw.Draw(canvas).polygon([(bx + ARM - 3, by - 3), (bx + ARM + 3, by - 3),
                                    (bx + ARM + 3, by + 3), (bx + ARM - 3, by + 3)], fill=BG)
    after = cross_missing_ink(canvas, bx, by)
    msgs.append("PASS  painting out one arm is caught (%d tip(s) now bare)" % len(after)
                if not before and len(after) == 1
                else "FAIL  arm probe is decorative: before=%d after=%d" % (len(before), len(after)))
    msgs.append("PASS  a cross with an arm off the canvas is convicted"
                if cross_missing_ink(canvas, 6, by) else "FAIL  off-canvas arm tip went unnoticed")

    # Teeth, check 5: the stale-snapshot guard. Move a law constant under the snapshot's feet (the
    # real situation after e587b1e changed RING_BG_MAX) and require the sheet to refuse to draw.
    erp = probe_module()
    keep = erp.RING_BG_MAX
    try:
        erp.RING_BG_MAX = keep + 0.25
        try:
            load_probe()
            msgs.append("FAIL  drew the sheet from a snapshot measured under different law")
        except SystemExit as exc:
            msgs.append("PASS  stale law refuses to draw (%s)" % str(exc).splitlines()[0][:56])
    finally:
        erp.RING_BG_MAX = keep
    print("exhibit-selftest: " + " | ".join(msgs))
    return 0 if all(m.startswith("PASS") for m in msgs) else 1


if __name__ == "__main__":
    main()
