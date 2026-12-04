#!/usr/bin/env python3
"""Where the picker's circle actually landed on the four palest fish, beside the eye in the source render.

WHY. VERIFY-53 asked a person to read four squares off a grid. The answer came back: the yellow tang is
right, and on the other three there is no eye to point at. That is only checkable if you can see the spot and
the thing it landed on, at the same time, so this draws both - the shipped head-on frame with the rule's own
disc and band on the spot the auto-detector chose, and the source render cropped on the eye a person
named in it.

WHAT IT MEASURES PER FISH. The rule's published disc is drawn, and its core and band luma are read back, so
the numbers on the caption are the numbers the rule got, not a paraphrase. The dark structure under the disc
is described by its shape - a compact disc, or a bar - because a stripe and a pupil can be equally dark and
equally small, and only the shape tells them apart.

CONTROLS (--selftest). A planted round blob is a disc; a planted vertical stripe and a planted diagonal
stripe are bars; an eye painted BESIDE a stripe is still a disc, which is what proves the probe reads the eye
and not the stripe; an eye painted JOINED to a stripe is a bar, which is the merge this probe exists to catch.
The disc and band read-back must return the exact painted values, including a disc at the frame edge where
part of its band falls off the fish.

Report-only. No gate, no threshold, no art moves because of this file.

Usage:  .venv/bin/python tools/webgl/pilot/eye_pale_spot_check.py [--selftest] [--panel]
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_DIR = os.path.join(REPO, "tools", "webgl", "shots", "EYE-BAKE")
PAL = ("yellow_tang", "convict_tang", "humuhumu", "hawaiian_sergeant")
# The pupil in the SOURCE RENDER - the magenta-keyed render of our own GLB that the planar skin is cut from
# (CREDITS.md 2026-11-16 and the note under it: these are not photographs of wild fish). NAMED BY THE
# ORCHESTRATOR looking at a crop on 2026-12-04, not human-verified; a correction from the human replaces them.
PHOTO_EYE = {"humuhumu": (811, 327), "hawaiian_sergeant": (808, 532),
             "convict_tang": (897, 372), "yellow_tang": (849, 382)}


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def shape_of_dark_thing(L, M, x, y, half=30, seed_r=6):
    """'disc' or 'bar' for the dark structure that the named point actually sits in.

    A stripe and a pupil can share a colour and an area, so shape is the only thing that separates them. The
    structure is found by seeding at the darkest opaque pixel within seed_r of the point and taking THAT
    connected component - not the largest dark thing in the window, which on a striped fish is the stripe, so
    an earlier version of this probe called every fish a bar. If an eye's pigment runs into a stripe the
    component takes in the stripe and the answer is 'bar': on these fish that merge is the finding, and the
    row prints the component size beside the window size so the merge is visible and not silent.
    """
    y0, y1 = max(0, y - half), min(L.shape[0], y + half)
    x0, x1 = max(0, x - half), min(L.shape[1], x + half)
    sub_L, sub_M = L[y0:y1, x0:x1], M[y0:y1, x0:x1]
    if sub_M.sum() < 6:
        return {"shape": "off-fish", "px": 0}
    med = float(np.median(sub_L[sub_M]))
    bound = 0.45 * med
    dark = sub_M & (sub_L < bound)
    out = {"local_median": round(med, 1), "bound": round(bound, 1), "px_under_bound": int(dark.sum())}
    lab, n = ndimage.label(dark)
    if n == 0:
        return dict(out, shape="none", px=0)
    ry, rx = np.ogrid[0:sub_L.shape[0], 0:sub_L.shape[1]]
    near = ((ry - (y - y0)) ** 2 + (rx - (x - x0)) ** 2) <= seed_r ** 2
    cand = np.where(near & sub_M, sub_L, np.inf)
    if not np.isfinite(cand).any():
        return dict(out, shape="no-opaque-pixel-near-point", px=0)
    sy, sx = np.unravel_index(np.argmin(cand), cand.shape)
    seed_off = round(float(((sy - (y - y0)) ** 2 + (sx - (x - x0)) ** 2) ** 0.5), 1)
    i = lab[sy, sx]
    if i == 0:
        return dict(out, shape="no-dark-thing-at-the-point", px=0, seed_luma=round(float(sub_L[sy, sx]), 1),
                    seed_offset_px=seed_off)
    ys, xs = np.where(lab == i)
    h = int(ys.max() - ys.min() + 1)
    w = int(xs.max() - xs.min() + 1)
    fill = round(len(ys) / float(h * w), 2)
    long_side, short_side = max(h, w), min(h, w)
    shape = ("disc" if long_side <= max(14, 0.35 * 2 * half) and fill >= 0.55 and short_side >= 0.55 * long_side
             else "bar")
    return dict(out, shape=shape, px=int(len(ys)), bbox=[w, h], fill=fill,
                luma=round(float(L[ys + y0, xs + x0].mean()), 1),
                at=[int(xs.mean()) + x0, int(ys.mean()) + y0], seed_offset_px=seed_off)


def core_and_band(L, M, disc, r):
    """The rule's own two numbers at the published disc: core mean, and the 1-2 radius band mean."""
    cy, cx = int(disc[1]), int(disc[0])
    core = [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if max(abs(dy), abs(dx)) <= r]
    band = [(dy, dx) for dy in range(-2 * r, 2 * r + 1) for dx in range(-2 * r, 2 * r + 1)
            if r < max(abs(dy), abs(dx)) <= 2 * r]

    def mean(offsets):
        vals = [L[cy + dy, cx + dx] for dy, dx in offsets
                if 0 <= cy + dy < L.shape[0] and 0 <= cx + dx < L.shape[1] and M[cy + dy, cx + dx]]
        return round(float(np.mean(vals)), 1) if vals else None
    return mean(core), mean(band)


def selftest():
    """Shape test on planted discs and stripes; core/band read-back on painted values."""
    fails = []
    L = np.full((120, 120), 190.0)
    M = np.ones((120, 120), bool)
    ys, xx = np.ogrid[:120, :120]
    L[(ys - 60) ** 2 + (xx - 60) ** 2 <= 5 ** 2] = 10.0      # the planted pupil
    got = shape_of_dark_thing(L, M, 60, 60)
    if got["shape"] != "disc":
        fails.append("a planted round blob was not called a disc: %s" % got)
    if not (got["px"] > 0 and got["bbox"] and got["px"] <= got["bbox"][0] * got["bbox"][1]):
        fails.append("a planted disc reported more pixels than its own box, so the box is wrong: %s" % got)
    L2 = L.copy()
    L2[(np.abs(ys - 60) <= 30) & (np.abs(xx - 60) <= 4)] = 10.0
    if shape_of_dark_thing(L2, M, 60, 60)["shape"] != "bar":
        fails.append("a planted vertical stripe was not called a bar")
    L3 = L.copy()
    L3[np.abs((ys - 60) - (xx - 60)) <= 4] = 10.0
    if shape_of_dark_thing(L3, M, 60, 60)["shape"] != "bar":
        fails.append("a planted diagonal stripe was not called a bar")
    L4 = L.copy()                                       # an eye NEAR a stripe, not joined to it
    L4[(ys - 60) ** 2 + (xx - 84) ** 2 <= 5 ** 2] = 10.0
    L4[(np.abs(ys - 60) <= 30) & (np.abs(xx - 40) <= 4)] = 10.0
    got = shape_of_dark_thing(L4, M, 84, 60)
    if got["shape"] != "disc":
        fails.append("an eye beside a stripe was not called a disc, so the probe is grabbing the stripe: %s"
                     % got)
    L5 = L.copy()                                       # an eye whose pigment RUNS into the stripe
    L5[(np.abs(ys - 60) <= 30) & (np.abs(xx - 60) <= 4)] = 10.0
    L5[(ys - 60) ** 2 + (xx - 70) ** 2 <= 5 ** 2] = 10.0
    L5[56:65, :] = 10.0        # a bridge of pigment joining the eye to the stripe
    got = shape_of_dark_thing(L5, M, 70, 60)
    if got["shape"] != "bar":
        fails.append("an eye merged into a stripe was called a disc: %s" % got)
    L6 = np.full((60, 60), 100.0)
    M6 = np.ones((60, 60), bool)
    y6, x6 = np.ogrid[:60, :60]
    d6 = np.maximum(np.abs(y6 - 30), np.abs(x6 - 30))
    L6[d6 <= 4] = 20.0                                  # paint the core one value...
    L6[(d6 > 4) & (d6 <= 8)] = 200.0                    # ...and the band another
    core, band = core_and_band(L6, M6, [30, 30], 4)
    if core != 20.0:
        fails.append("core read-back gave %s, expected the 20.0 painted inside r" % core)
    if band != 200.0:
        fails.append("band read-back gave %s, expected the 200.0 painted between r and 2r" % band)
    core_e, band_e = core_and_band(np.full((20, 20), 60.0), np.ones((20, 20), bool), [19, 19], 4)
    if band_e is None or abs(band_e - 60.0) > 0.01:
        fails.append("a disc at the frame edge did not read its in-fish band: %s" % band_e)
    print("SELFTEST eye_pale_spot_check: 8 controls, %d fail" % len(fails))
    for f in fails:
        print("  FAIL", f)
    return 1 if fails else 0


def rows():
    """One row per pale fish: published disc, the rule's numbers, the shape under it, and the photo's eye."""
    bl = _mod("eye_pale_bake_loss")
    lr = _mod("eye_pale_law_reach")
    law = {r["stem"]: r for r in lr.reach_rows(set(PAL))}
    out = []
    for stem in PAL:
        arr, rec, hoc, sheet = bl.shipped_frame(stem)
        L, M = bl.luma_m(arr)
        r = law[stem]
        core, band = core_and_band(L, M, r["disc"], r["r"])
        shape = shape_of_dark_thing(L, M, r["disc"][0], r["disc"][1])
        photo, ppath = bl.source_photo(stem)
        pL, pM = bl.luma_m(photo) if photo is not None else (None, None)
        pshape = shape_of_dark_thing(pL, pM, *PHOTO_EYE[stem], half=45) if photo is not None else None
        out.append({"stem": stem, "arr": arr, "photo": photo, "disc": r["disc"], "r": r["r"],
                    "core": core, "band": band, "shape": shape, "demand": r["demand"],
                    "head": r["head"], "brightest": r["brightest"], "gate": r["gate_verdict"],
                    "pshape": pshape,
                    "pupil": PHOTO_EYE[stem], "sheet": sheet,
                    "frame_w": int(arr.shape[1])})
    return out


def panel(path_png, path_txt):
    import panel_font
    bl = _mod("eye_pale_bake_loss")
    pk = _mod("eye_pale_anchor_picker")
    art = json.load(open(pk.SRC_JSON, encoding="utf-8"))
    up, cells = pk.probe_constants()
    head = panel_font.load(panel_font.SANS_BOLD, 26, "heading")
    body = panel_font.load(panel_font.SANS, 18, "body")
    mono = panel_font.load(panel_font.MONO, 15, "legend")
    data = rows()
    for d in data:
        d["square"] = pk.square_label(d["disc"][0], d["disc"][1], d["frame_w"])
    lead = ["Left: the shipped head-on frame, zoomed on the spot the eye rule's auto-detector chose. The red",
            "circle is its disc; the green box is the band it reads for a brighter ring. Right: the same",
            "species' reference photograph, cropped on the eye a person pointed at in it. The numbers under",
            "each pair are the rule's own readings, so the ask can be checked against the pixels it quotes."]
    tile, pad, gap, cap = 300, 26, 34, 132
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    # Measure the lines as they are really rendered, with the longest plausible words in them: a fixed
    # canvas clipped "rule said OUT-OF-RANGE" off the right-hand edge on the first build.
    cap_a = "0000_00000000 core 000.0   band 000.0   bar needed 000.0   brightest pixel in frame 000.0   "             "rule said OUT-OF-RANGE"
    cap_b = "under the disc: 0000 px [000, 000] fill 0.00 luma 000.0 -> disc (pupil-like)"
    W = int(max(pad + 2 * tile + gap + pad,
                max(probe.textlength(t, font=body) for t in lead + ["WHERE THE PICKER'S CIRCLE ACTUALLY LANDED"]),
                probe.textlength(cap_a, font=mono) + 2 * pad, probe.textlength(cap_b, font=mono) + 2 * pad,
                max(probe.textlength(t, font=mono) for t in (cap_a, cap_b)) + 2 * pad))
    H = 200 + len(data) * (tile + cap + pad) + pad
    sheet_img = Image.new("RGB", (W, H), (16, 22, 28))
    d = ImageDraw.Draw(sheet_img)
    d.text((pad, 26), "WHERE THE PICKER'S CIRCLE ACTUALLY LANDED", font=head, fill=(255, 226, 138))
    for n, line in enumerate(lead):
        d.text((pad, 66 + 27 * n), line, font=body, fill=(196, 208, 224))
    lines = ["WHERE THE PICKER'S CIRCLE LANDED - the rule's own disc and band on the shipped frame, beside",
             "the eye a person named in the source render. core/band are read back from the frame with",
             "the rule's geometry (Chebyshev disc of radius r, then the band from r to 2r). 'bar' means the",
             "dark thing under the disc is a stripe, not a pupil, judged on its box and fill.", ""]
    y = 200
    for r in data:
        arr = r["arr"]
        L, M = bl.luma_m(arr)
        rr = r["r"]
        disc = r["disc"]
        side = 105
        left = bl.zoom_tile(arr, disc[0], disc[1], side, tile, tile,
                            rings=[(rr, (255, 60, 60)), (2 * rr, (80, 230, 140))], resample=Image.NEAREST)
        photo = r["photo"]
        right = bl.zoom_tile(photo, r["pupil"][0], r["pupil"][1], 120, tile, tile,
                             rings=[(max(r["pshape"]["bbox"]) / 2.0 if r["pshape"].get("bbox") else 12,
                                     (80, 230, 140))])
        sheet_img.paste(left, (pad, y))
        sheet_img.paste(right, (pad + tile + gap, y))
        d.text((pad, y + tile + 8), "%s   square %s   shipped frame left, source render right"
               % (r["stem"], r["square"]), font=body, fill=(236, 240, 248))
        d.text((pad, y + tile + 34),
               "core %.1f   band %.1f   bar needed %.1f   brightest pixel in frame %.1f   rule said %s"
               % (r["core"], r["band"], r["demand"], r["brightest"], r["gate"]), font=mono, fill=(150, 190, 230))
        d.text((pad, y + tile + 58),
               "under the disc: %s px %s fill %.2f luma %.1f -> %s"
               % (r["shape"]["px"], r["shape"].get("bbox"), r["shape"].get("fill", 0),
                  r["shape"].get("luma", 0), r["shape"]["shape"]), font=mono, fill=(120, 160, 200))
        d.text((pad, y + tile + 82),
               "in the source render: %s px %s fill %.2f luma %.1f -> %s"
               % (r["pshape"]["px"], r["pshape"].get("bbox"), r["pshape"].get("fill", 0),
                  r["pshape"].get("luma", 0), r["pshape"]["shape"]), font=mono, fill=(120, 160, 200))
        lines.append("%s square %s: core %.1f band %.1f (bar %.1f, brightest %.1f) gate %s; under disc %s "
                     "%s px luma %s -> %s; photo eye %s px luma %s -> %s"
                     % (r["stem"], r["square"], r["core"], r["band"], r["demand"], r["brightest"], r["gate"],
                        r["shape"].get("bbox"), r["shape"]["px"], r["shape"].get("luma"), r["shape"]["shape"],
                        r["pshape"].get("bbox"), r["pshape"].get("luma"), r["pshape"]["shape"]))
        y += tile + cap + pad
    open(path_txt, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    sheet_img.save(path_png)
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--panel", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.panel:
        os.makedirs(OUT_DIR, exist_ok=True)
        for line in panel(os.path.join(OUT_DIR, "picker_vs_eye.png"),
                          os.path.join(OUT_DIR, "picker_vs_eye.txt")):
            print(line)
        print("wrote %s" % os.path.join(OUT_DIR, "picker_vs_eye.png"))
        return 0
    for r in rows():
        print("%s: core %s band %s shape %s | photo %s" % (r["stem"], r["core"], r["band"],
                                                           r["shape"]["shape"], r["pshape"]["shape"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
