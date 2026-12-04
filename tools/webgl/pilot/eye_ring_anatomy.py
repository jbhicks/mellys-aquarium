#!/usr/bin/env python3
"""Why does a fish fail the eye RING rung: a genuinely partial ring, or a threshold its own
pixels cannot reach?  REPORT ONLY - this gates nothing, promotes nothing, and issues no verdict.

    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --species garibaldi_damselfish
    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --fleet
    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --selftest

The shipped law (eye_readability_probe.py) scores ONE number on the annulus
`r < Chebyshev <= 2r` on the silhouette: the fraction of its pixels at or above

    ring_thr = min(215, head + 0.75*(255-head), max(1.35*head, 2.5*disc))   [L446, L523, L525]

and fails the rung when that fraction (`arc`) is under ARC_MIN 0.35. One number cannot say two
different things, and these two look identical in it:

  * the pale marking really is a crescent, the rest of the circle is the fish's plain skin;
  * the marking goes most of the way round but sits under `ring_thr`, so the law cannot see it.

This tool separates them by measuring the DARK part of the circle against the fish's own
periocular skin (a ring of skin just outside the annulus - the reference is the animal, not a
constant), and by measuring how much of a full turn the bright paint actually covers.

Attestation-first, the same law as eye_anchor_neighbourhood.py: the annulus is replayed with the
RECORD's own threshold and the arc must match the published record, or the run hard-errors. A
report that cannot reproduce the number it is arguing about is worth nothing.

Relayed human readings (garibaldi [276,215], puffer [417,151]) are UNVERIFIED CALIBRATION DATA,
not signed anchors. Per the FISH-ART-10 E1 ruling a fleet verdict from a pixel heuristic needs
human-verified anchors first, so this file only ever reports per-species anatomy.
"""

import argparse
import importlib.util
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


erp = _load("erp_ringanatomy", "eye_readability_probe.py")
panel_font = _load("pf_ringanatomy", "panel_font.py")

ATTEST_TOL = 0.02      # arc replay tolerance, same as the other anchor tools
WRAP_DEG = 300.0       # bright paint over this much of a turn = the ring wraps the eye
PARTIAL_SPAN_DEG = 220.0   # and this little = a one-sided marking, i.e. a partial ring
SKIN_RATIO = 1.15      # annulus pixels this much brighter than that fish's own skin = "paint"
NO_PAINT_FRAC = 0.10   # under this fraction of the circle carrying paint: there is no ring


def ring_thr(Hm, core):
    """The law's own threshold, restated from the source lines named in the docstring."""
    cap = Hm + erp.RING_CEIL_K * (255.0 - Hm)
    return min(min(max(erp.RING_HEAD_MIN * Hm, erp.RING_DISC_MIN * core), cap), erp.RING_THR_CEIL)


def band_masks(L, M, cy, cx, r):
    """The law's annulus, and the skin ring just outside it, over the whole cell."""
    yy, xx = np.mgrid[0:L.shape[0], 0:L.shape[1]]
    cheb = np.maximum(np.abs(yy - cy), np.abs(xx - cx))
    ang = np.arctan2((yy - cy).astype(float), (xx - cx).astype(float))
    return {"ann": (cheb > r) & (cheb <= 2 * r) & M,
            "skin": (cheb > 2 * r) & (cheb <= 3.5 * r) & M,
            "ang": ang}


def circular_span_deg(angles):
    """Smallest arc of a full turn that contains every angle. 0 = one point, 360 = all round."""
    if len(angles) < 2:
        return 0.0
    a = np.sort(np.asarray(angles) % (2 * math.pi))
    gaps = np.diff(np.concatenate([a, a[:1] + 2 * math.pi]))
    return float(np.rad2deg(2 * math.pi - gaps.max()))


def octant_counts(angles, n=8):
    c = [0] * n
    for a in angles:
        c[int((math.degrees(a % (2 * math.pi)) // (360.0 / n)) % n)] += 1
    return c


def med_luma(a, mask):
    return None if not mask.any() else float(np.median(a[mask]))


def med_rgb(rgb, mask):
    return None if not mask.any() else [float(np.median(rgb[c][mask])) for c in range(3)]


def native_pixels(mask):
    """How many SOURCE pixels the lit paint really is.

    The law measures in a 6x NEAREST upscale, so a single painted pixel on the shipped sheet
    becomes a 36-pixel block and can dominate an annulus count. Reporting the 6x count alone
    lets a one-pixel speck read like a "ring", so every line below also says what it is made of.
    """
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return 0
    up = erp.UP
    return int(len(set(zip((ys // up).tolist(), (xs // up).tolist()))))


def band_full(L, M, cy, cx, r, thr):
    """The annulus over the whole cell, split lit / not-lit, for masking the RGB medians."""
    m = band_masks(L, M, cy, cx, r)
    lit = m["ann"] & (L >= thr)
    return {"lit": lit, "unlit": m["ann"] & ~lit}


def anatomy(L, M, rgb, cy, cx, r, thr):
    m2 = m = band_masks(L, M, cy, cx, r)
    ann, skin, ang = m["ann"], m["skin"], m["ang"]
    if ann.sum() == 0:
        return {"empty": True}
    v = L[ann]
    lit = v >= thr                                     # what the law counts
    # "paint" = annulus pixels brighter than this fish's own periocular skin, so the reference
    # is the animal rather than a constant (the law's failure mode on pale heads).
    paint = v >= SKIN_RATIO * (med_luma(L, skin) or 0.0)
    lit_ang, paint_ang = ang[ann][lit], ang[ann][paint]
    full = band_full(L, M, cy, cx, r, thr)
    lit_native = native_pixels(full["lit"])
    paint_m = m2["ann"] & (L >= SKIN_RATIO * (med_luma(L, m2["skin"]) or 0.0))
    return {
        "empty": False, "r": r, "thr": thr,
        "ann_px": int(ann.sum()), "lit_px": int(lit.sum()), "arc": float(lit.mean()),
        "lit_native_px": lit_native, "paint_native_px": native_pixels(paint_m),
        "paint_px": int(paint.sum()), "paint_frac": float(paint.mean()),
        "ann_max": float(v.max()), "reachable": bool(v.max() >= thr),
        "span_lit": circular_span_deg(lit_ang), "span_paint": circular_span_deg(paint_ang),
        "oct_lit": octant_counts(lit_ang),
        "med_lit": med_luma(L, full["lit"]), "med_unlit": med_luma(L, full["unlit"]),
        "med_ann": float(np.median(v)), "med_skin": med_luma(L, skin),
        "rgb_lit": med_rgb(rgb, full["lit"]), "rgb_unlit": med_rgb(rgb, full["unlit"]),
        "rgb_skin": med_rgb(rgb, skin),
    }


def classify(a):
    """One sentence of reading, straight from the measured fields, in a strict order.

    Skin-free arithmetic first (what the law itself can reach), then - and only then - the
    skin-relative shape tests, which need the surround to actually be the darker thing. Every
    branch has a planted frame in selftest() except NO-PAINT, which needs a lit pixel that is not
    paint, i.e. a surround brighter than the head, which is exactly the caution case.
    """
    if a.get("empty"):
        return "EMPTY - no opaque annulus, nothing to judge"
    if a["arc"] >= erp.ARC_MIN and a["span_lit"] >= WRAP_DEG:
        return ("RING WRAPS THE EYE - lit paint covers %.0f of 360 degrees and arc %.3f clears the "
                "rung: a clean eye by this law" % (a["span_lit"], a["arc"]))
    if a["arc"] >= erp.ARC_MIN:
        return ("RING PASSES THIN - arc %.3f clears the rung (needs %.2f) while the lit paint "
                "covers %.0f of 360 degrees: this rung never asks whether anything wraps the eye"
                % (a["arc"], erp.ARC_MIN, a["span_lit"]))
    if not a["reachable"]:
        base = ("THRESHOLD UNREACHABLE - the brightest pixel anywhere in the circle is %.1f and the "
                "law asks %.1f, so NO anchor in this circle can pass, whatever point is chosen"
                % (a["ann_max"], a["thr"]))
        return base + ("" if a["span_paint"] < WRAP_DEG else
                       ("; there IS paint going %.0f degrees round, it is simply under the bar "
                        "(median %.1f)" % (a["span_paint"], a["med_ann"])))
    if a["med_skin"] is not None and a["med_ann"] is not None and a["med_skin"] > a["med_ann"]:
        return ("SURROUND-BRIGHTER-CAUTION - the band outside the circle reads %.1f against the "
                "circle's own %.1f, so a skin-relative shape test inverts here and says nothing: "
                "trust the law's own arc %.3f, which is under the rung, and look at the panel"
                % (a["med_skin"], a["med_ann"], a["arc"]))
    if a["paint_frac"] < NO_PAINT_FRAC:
        return ("NO RING-LEVEL PAINT - only %.0f%% of the circle is brighter than this fish's own "
                "skin (median %.1f against skin %.1f): the circle IS periocular skin"
                % (100 * a["paint_frac"], a["med_unlit"], a["med_skin"]))
    if a["lit_px"] and a["lit_native_px"] <= 1:
        return ("ONE PAINTED PIXEL - the whole lit fraction is %d source px (arc %.3f, the rung "
                "needs %.2f of the circle): this sheet draws no periocular ring, just a speck "
                "beside the pupil" % (a["lit_native_px"], a["arc"], erp.ARC_MIN))
    if a["span_paint"] <= PARTIAL_SPAN_DEG:
        return ("RING IS PARTIAL - the paint covers only %.0f of 360 degrees (octants %s, %d source "
                "px), and the rest of the circle reads as this fish\'s ordinary skin (unlit median "
                "%.1f vs skin %.1f): a crescent, not a ring"
                % (a["span_paint"], a["oct_lit"], a["paint_native_px"], a["med_unlit"],
                   a["med_skin"]))
    return ("MIXED - paint spans %.0f degrees, arc %.3f, threshold reachable %s; pixels alone do not "
            "pick a single cause" % (a["span_paint"], a["arc"], "yes" if a["reachable"] else "no"))


def arrays(cell):
    """The cell in the space the law itself measures in.

    eye_readability_probe.measure_cell upscales the native cell by UP with NEAREST, masks on
    alpha > ALPHA, and takes its own Rec.709 luma - so every position and radius in the published
    record lives in THAT space. Measuring in native space would point this tool at a different
    pixel than the law did, which is the wrong-frame error class this project has been bitten by
    twice, so the resize, the mask and the luma all come from the probe rather than being
    restated here.
    """
    h, w = cell.shape[:2]
    big = np.asarray(Image.fromarray(cell).resize((w * erp.UP, h * erp.UP), Image.NEAREST))
    return erp.lum(big), big[..., 3] > erp.ALPHA, np.rollaxis(big[..., :3].astype(float), 2)


def species_rows(stem, snap):
    """Measure one species at its own recorded disc, in the cell the law actually judges."""
    key = stem if stem in snap["species"] else stem + "_r"
    rec = snap["species"][key]
    m = rec.get("measure") or {}
    d = m.get("disc")
    if not d:
        return None
    cell = erp.split_cells(os.path.join(REPO, "images", "fish", rec["sheet"]))[rec["head_on_cell"]]
    L, M, rgb = arrays(cell)
    cy, cx, r, thr = d["pos"][1], d["pos"][0], d["r"], d["ring_thr"]
    arc = erp.arc_fraction(L, M, cy, cx, r, thr)
    if abs(arc - d["arc"]) > ATTEST_TOL:
        raise SystemExit("ATTEST FAILED %s: replayed arc %.3f vs record %.3f - the published record "
                         "and this tool disagree, so neither may be quoted" % (key, arc, d["arc"]))
    print("ATTEST %s disc [%d,%d] r%d: arc %.3f (record %.3f)  -> faithful"
          % (key, cx, cy, r, arc, d["arc"]))
    a = anatomy(L, M, rgb, cy, cx, r, thr)
    a.update({"key": key, "verdict": m["verdict"], "reason": m.get("reason"),
              "head": m["head_mean_luma"], "disc": d["disc_luma"], "ring": d["ring_luma"],
              "pos": d["pos"], "cell": rec["head_on_cell"], "arc_record": d["arc"],
              "arc_rung": "PASS" if d["arc"] >= erp.ARC_MIN else "FAIL"})
    return a


def report(a):
    print("\n%s  cell %d  verdict %s  reason: %s" % (a["key"], a["cell"], a["verdict"], a["reason"]))
    print("  head %.1f  disc %.1f  ring %.1f  |  ring_thr %.1f = min(215, cap, max(1.35x%.1f=%.1f, "
          "2.5x%.1f=%.1f))" % (a["head"], a["disc"], a["ring"], a["thr"], a["head"],
                               erp.RING_HEAD_MIN * a["head"], a["disc"], erp.RING_DISC_MIN * a["disc"]))
    if a.get("empty"):
        print("  " + classify(a))
        return
    print("  circle %d px: %d lit by the law = %d SOURCE px (arc %.3f, record %.3f); %d px "
          "brighter than that fish's skin = %d source px"
          % (a["ann_px"], a["lit_px"], a["lit_native_px"], a["arc"], a["arc_record"],
             a["paint_px"], a["paint_native_px"]))
    print("  brightest pixel in the circle %.1f vs threshold %.1f -> %s"
          % (a["ann_max"], a["thr"], "reachable" if a["reachable"] else "NOT reachable"))
    print("  span: lit %.0f deg, brighter-than-skin %.0f deg, lit octants (E..NE) %s"
          % (a["span_lit"], a["span_paint"], a["oct_lit"]))
    print("  median luma  lit %s | unlit part of circle %s | whole circle %s | periocular skin %s"
          % (fmt(a["med_lit"]), fmt(a["med_unlit"]), fmt(a["med_ann"]), fmt(a["med_skin"])))
    print("  median RGB   lit %s | unlit %s | skin %s"
          % (rgbs(a["rgb_lit"]), rgbs(a["rgb_unlit"]), rgbs(a["rgb_skin"])))
    print("  arc rung (>= %.2f): %s" % (erp.ARC_MIN, a["arc_rung"]))
    print("  READING: " + classify(a))


def fmt(v):
    return "  n/a" if v is None else "%5.1f" % v


def rgbs(v):
    return "n/a" if v is None else "[%3d %3d %3d]" % tuple(int(round(x)) for x in v)


# --------------------------------------------------------------------------- planted fakes
def plant(kind):
    """Four synthetic frames, each a planted answer to the one question this tool asks."""
    S, C, R = 80, 40, 4
    rgb = np.full((S, S, 3), 120.0)   # a mid-grey "head", so a 250 surround really is brighter
    M = np.zeros((S, S), bool)
    yy, xx = np.mgrid[0:S, 0:S]
    cheb = np.maximum(np.abs(yy - C), np.abs(xx - C))
    ang = np.arctan2(yy - C, xx - C)
    M[cheb <= 30] = True
    disc = cheb <= R
    ring = (cheb > R) & (cheb <= 2 * R)
    if kind == "wrap":                       # textbook eye: dark disc, bright ring all round
        sel = ring
    elif kind == "crescent":                 # bright on one side only, the rest is plain skin
        sel = ring & (np.abs(ang) < math.radians(60))
    elif kind == "wide":                      # a wider crescent: still one-sided, yet it CLEARS
        sel = ring & (np.abs(ang) < math.radians(75))
    elif kind == "dim":                      # ring all round, but under the law's threshold
        sel = ring
    elif kind == "skin":                     # no ring: the circle is more skin
        sel = np.zeros_like(ring)
    elif kind == "bright_surround":           # thin bright arc AND a surround brighter than the
        sel = ring & (np.abs(ang) < math.radians(45))   # circle: only the caution is honest here
    elif kind == "none":
        sel = np.zeros_like(ring)
    out = rgb.copy()
    out[disc] = 20.0
    out[sel] = 150.0 if kind == "dim" else 235.0
    if kind == "bright_surround":
        out[(cheb > 2 * R) & (cheb <= 3.5 * R)] = 250.0      # brighter skin all around the eye
    rgba = np.dstack([out, np.where(M, 255.0, 0.0)])
    return rgba.astype("uint8")


def plant_plate(kind, S=260, C=130, R=14):
    """A synthetic reference plate with a pupil at the centre, so the photo path has fakes too."""
    rgb = np.zeros((S, S, 3)) + np.array([150.0, 50.0, 0.0])         # an orange "body"
    yy, xx = np.mgrid[0:S, 0:S]
    d = np.hypot(yy - C, xx - C)
    ang = np.arctan2(yy - C, xx - C)
    ring = (d > R) & (d <= 2.2 * R)
    if kind == "wrap":
        rgb[ring] = [205.0, 190.0, 60.0]                               # a gold ring, all the way round
    elif kind == "speck":
        rgb[(d > R) & (d <= 2.2 * R) & (np.abs(ang) < math.radians(18))] = [205.0, 190.0, 60.0]
    rgb[d <= R] = [4.0, 4.0, 4.0]
    if kind == "shadow":                                               # a darker, bigger blob elsewhere
        rgb[(np.hypot(yy - 60, xx - 60) <= 22)] = [2.0, 2.0, 2.0]
        rgb[ring] = [205.0, 190.0, 60.0]
    fish = np.ones((S, S), bool)
    return rgb, fish


def selftest():
    # "crescent" is the important one: a one-sided marking covering a third of the circle
    # CLEARS the arc rung (arc 0.36 from a 118-degree span). The rung asks how much of the
    # annulus is lit, not whether anything wraps the eye, so a crescent passes - which is why a
    # PASS is weak evidence of an eye and a FAIL cannot be read as "no eye" without this tool.
    # One planted fake per branch the classifier can print. "wide" is the important control: a
    # one-sided marking covering well under half the circle CLEARS the arc rung, because the rung
    # asks what FRACTION of the annulus is lit, never whether anything wraps the eye. A PASS is
    # therefore weak evidence of an eye, and a FAIL cannot be read as "no eye" without this tool.
    want = {"wrap": "RING WRAPS THE EYE", "crescent": "RING IS PARTIAL",
            "wide": "RING PASSES THIN", "dim": "THRESHOLD UNREACHABLE",
            "skin": "THRESHOLD UNREACHABLE", "bright_surround": "SURROUND-BRIGHTER-CAUTION"}
    got = fails = 0
    for kind, expect in want.items():
        L, M, rgb = arrays(plant(kind))
        thr = ring_thr(120.0, 20.0)
        a = anatomy(L, M, rgb, 40 * erp.UP, 40 * erp.UP, 4 * erp.UP, thr)
        txt = classify(a)
        # the crescent has to be measurable as partial but must never be called "no ring"
        cond = txt.startswith(expect)
        if kind == "wide":      # it must clear the rung while plainly one-sided
            cond = cond and a["arc"] >= erp.ARC_MIN and a["span_lit"] < PARTIAL_SPAN_DEG
        if kind == "crescent":  # and a narrower one must NOT be mistaken for a full ring
            cond = cond and a["paint_frac"] > NO_PAINT_FRAC and a["span_paint"] < WRAP_DEG
        if kind == "dim":       # dim-but-present must be told apart from paint-free
            cond = cond and "paint going" in txt
        if kind == "skin":
            cond = cond and "paint going" not in txt and a["lit_px"] == 0
        got += bool(cond)
        fails += 0 if cond else 1
        print("CONTROL %-10s thr %5.1f arc %.3f paint %3.0f%% span_lit %3.0f span_paint %3.0f  -> %s"
              "  [want %s]  %s" % (kind, thr, a["arc"], 100 * a["paint_frac"], a["span_lit"],
                                   a["span_paint"], txt[:40], expect, "PASS" if cond else "FAIL"))
    # --- the photo path, with fakes: a wrapping ring, our sheet's speck, and a shadow trap
    plate_w, fish_w = plant_plate("wrap")
    m_w = photo_measure(plate_w, fish_w, eye=(130, 130))
    # >= 0.6 and not ~1.0 because the radius is an integer: the band edge lands a pixel or two of
    # plain body inside the drawn ring, which is rounding, not a finding
    ok_w = bool(m_w) and m_w["span_deg"] >= 300 and m_w["span_ok"] and m_w["off_frac_ring"] >= 0.6
    plate_s, fish_s = plant_plate("speck")
    m_s = photo_measure(plate_s, fish_s, eye=(130, 130))
    ok_s = bool(m_s) and m_s["span_deg"] <= 120
    plate_h, fish_h = plant_plate("shadow")
    m_h = photo_measure(plate_h, fish_h, eye=(130, 130))
    m_auto = photo_measure(plate_h, fish_h)
    # the trap: a bigger, darker blob off to one side. Given the eye, the reading must match the
    # clean plate exactly; left to itself the detector must land on the shadow - which is precisely
    # why --eye is the documented path and an auto blob is only a candidate list.
    ok_h = bool(m_h) and bool(m_auto) and m_h["pupil"] == [130, 130] \
        and m_auto["pupil"] != [130, 130] and abs(m_h["span_deg"] - m_w["span_deg"]) < 1.0
    for name, cond, txt in (
            ("plate wrap", ok_w, "span %.0f, %.0f%% of the band off the body colour"
             % (m_w["span_deg"], 100 * m_w["off_frac_ring"]) if m_w else "no reading"),
            ("plate speck", ok_s, "span %.0f - a speck must not read as a ring"
             % m_s["span_deg"] if m_s else "no reading"),
            ("plate shadow", ok_h, "given eye wins [%s] over the auto blob [%s]"
             % (m_h["pupil"] if m_h else "-", m_auto["pupil"] if m_auto else "-"))):
        got += bool(cond)
        fails += 0 if cond else 1
        print("CONTROL %-13s %s  %s" % (name, txt, "PASS" if cond else "FAIL"))
    print("RING-ANATOMY SELFTEST %s (%d/%d controls)"
          % ("PASS" if not fails else "FAIL", got, got + fails))
    return 0 if not fails else 1


# ------------------------------------------------------------------ reference photographs
# The rule complains that a fish has too little bright paint around its eye. Before that becomes an
# art task, one has to know whether the REAL animal has the marking at all. Pixels of our own sheet
# cannot answer that; the source photograph plus a measurement can. Same posture as VERIFY-53: the
# photograph is not judged, it is a human-legible reference with numbers attached.
def _dark_discs(L, mask, top_frac=0.06, min_wh=6, max_wh=60):
    """Round dark clusters, biggest-score first: (score, x, y, w, h, fill, n_px)."""
    H, W = L.shape
    if not mask.any():
        return []
    # A percentile alone is not a pupil rule: on a flat-lit plate the darkest 6% IS most of the
    # image, so the threshold must also be relative to the fish's own luminance, or the whole body
    # comes back as one blob and every control silently measures nothing.
    lim = min(float(np.percentile(L[mask], top_frac * 100.0)), 0.40 * float(np.median(L[mask])))
    dark = (L <= lim) & mask
    seen = np.zeros_like(dark, bool)
    out = []
    ys, xs = np.where(dark)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        stack, seen[y0, x0] = [(y0, x0)], True
        pts = [(y0, x0)]
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < H and 0 <= nx < W and dark[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
                        pts.append((ny, nx))
        a = np.array(pts)
        w_, h_ = int(a[:, 1].max() - a[:, 1].min() + 1), int(a[:, 0].max() - a[:, 0].min() + 1)
        if not (min_wh <= w_ <= max_wh and min_wh <= h_ <= max_wh):
            continue
        fill = len(pts) / float(w_ * h_)
        out.append((fill * len(pts), int(a[:, 1].mean()), int(a[:, 0].mean()), w_, h_, fill, len(pts)))
    out.sort(reverse=True)
    return out


def _blob_at(dark, cx, cy, reach=40):
    """The dark component under a nominated point, as (w, h, n_px). Bbox, like every other radius
    law in this project, so the number can be checked against the crop."""
    H, W = dark.shape
    y0, y1 = max(0, cy - reach), min(H, cy + reach + 1)
    x0, x1 = max(0, cx - reach), min(W, cx + reach + 1)
    sub = dark[y0:y1, x0:x1]
    if not sub.any():
        return 0, 0, 0
    seen = np.zeros_like(sub, bool)
    stack = [(cy - y0, cx - x0)] if sub[cy - y0, cx - x0] else []
    if not stack:                                    # nominated point is not itself dark: nearest dark px
        ys, xs = np.where(sub)
        k = int(np.argmin((ys - (cy - y0)) ** 2 + (xs - (cx - x0)) ** 2))
        stack = [(int(ys[k]), int(xs[k]))]
    seen[stack[0][0], stack[0][1]] = True
    pts = []
    while stack:
        y, x = stack.pop()
        pts.append((y, x))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = y + dy, x + dx
                if 0 <= ny < sub.shape[0] and 0 <= nx < sub.shape[1] and sub[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
    a = np.array(pts)
    return int(a[:, 1].max() - a[:, 1].min() + 1), int(a[:, 0].max() - a[:, 0].min() + 1), len(pts)


def photo_measure(ph, fish, eye=None, r_fac=2.2, luma_floor=25.0, dist_cut=45.0):
    """Where the eye is in a reference plate, and how far its periocular marking wraps.

    `ph` is HxWx3 float, `fish` the non-background mask (already restricted to the head when a
    head box is used - the automatic search is NOT reliable on these plates, so every number quoted
    from this file names its box and the crop that was eyeballed).

    The marking test is a colour DISTANCE from that fish's own body median, in no fixed hue
    direction: the garibaldi's ring is yellower than an orange body while the mandarin's is warmer
    than a blue one, so a signed hue cut works for one animal and inverts on the other.
    """
    H, W = ph.shape[:2]
    L = 0.2126 * ph[..., 0] + 0.7152 * ph[..., 1] + 0.0722 * ph[..., 2]
    if eye is not None:
        # a person said where the eye is, so measure THERE. On these rendered plates the darkest
        # round thing is often a fin or belly shadow, which is exactly why the auto detector below
        # is only a candidate list and never a number: the FISH-ART-10 E1 law, applied to the
        # reference art rather than to our own sheets.
        cx, cy = int(eye[0]), int(eye[1])
        yy0, xx0 = np.mgrid[0:H, 0:W]
        # radius from the dark component that actually sits under the nominated point - the same
        # bbox convention the sheet law uses - because a percentile-derived radius wobbled between 8
        # and 15 on one fish, which is a threshold artefact wearing a measurement's clothes.
        lim = min(float(np.percentile(L[fish], 6.0)), 0.40 * float(np.median(L[fish])))
        w_, h_, npx = _blob_at(L <= lim, cx, cy)
        if max(w_, h_) < 4:
            return None
        r = max(3, max(w_, h_) // 2)
        fill = round(npx / float(w_ * h_), 2)
    else:
        discs = _dark_discs(L, fish)
        if not discs:
            return None
        _, cx, cy, w_, h_, fill, npx = discs[0]
        r = max(max(w_, h_) // 2, 2)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(yy - cy, xx - cx)
    band = (d > r) & (d <= r_fac * r) & (L > luma_floor)
    body = (d > 3 * r) & (d <= 5 * r) & (L > luma_floor) & fish
    if band.sum() < 8 or body.sum() < 8:
        return None
    med = np.array([float(np.median(ph[..., c][body & fish])) for c in range(3)])
    dist = np.abs(ph - med).sum(axis=2)
    ring_off = band & (dist > dist_cut)
    body_off = body & (dist > dist_cut)
    n_off = int(ring_off.sum())
    span = circular_span_deg(np.arctan2(yy - cy, xx - cx)[ring_off])
    # and it has to be worth the word "wrap": a handful of off-colour pixels spread thin is not a
    # ring, so below this the span is reported as unreliable rather than as a big number
    span_ok = n_off >= max(12, int(band.sum() * 0.05))
    fr_r = float(ring_off.sum()) / float(band.sum())
    fr_b = float(body_off.sum()) / float(body.sum())
    # a ratio against a body that carries none of that paint is not a number, it is a division by
    # almost zero: reported as None and said out loud, never as "enrichment 54122.6x"
    enrich = round(fr_r / fr_b, 2) if fr_b > 0.005 else None
    return {"pupil": [int(cx), int(cy)], "pupil_wh": [int(w_), int(h_)], "pupil_fill": round(fill, 2),
            "r": int(r), "pupil_luma": round(float(np.median(L[(d <= r)])), 1),
            "ring_luma": round(float(np.median(L[band])), 1),
            "body_luma": round(float(np.median(L[body])), 1),
            "body_rgb": [int(v) for v in med],
            "ring_rgb": [int(np.median(ph[..., c][band])) for c in range(3)],
            "off_frac_ring": round(fr_r, 3), "off_frac_body": round(fr_b, 3),
            "enrich": enrich, "span_deg": round(span, 1), "span_px": n_off, "span_ok": span_ok,
            "band_px": int(band.sum())}


def photo_report(stem, eye=None, headbox=None, show_candidates=False):
    """Print the reference-plate reading. Returns None when there is nothing to claim."""
    path = os.path.join(REPO, "tools", "fish-photo", "src", stem + ".jpg")
    if not os.path.exists(path):
        print("PHOTO %s: no reference photograph at %s"
              % (stem, os.path.relpath(path, REPO)))
        return None
    ph = np.asarray(Image.open(path).convert("RGB")).astype(float)
    bg = (ph[..., 0] > 150) & (ph[..., 1] < 90) & (ph[..., 2] > 90)     # the magenta cut-out plate
    fish = ~bg
    tag = "AUTO-detected darkest round blob - a candidate, not a measurement"
    if eye:
        tag = "eye at [%d,%d] as given by a person" % (int(eye[0]), int(eye[1]))
    elif headbox:
        x0, x1, y0, y1 = headbox
        H, W = ph.shape[:2]
        fish = fish & (xx_box(W, H) >= x0) & (xx_box(W, H) < x1) & (yy_box(W, H) >= y0) \
               & (yy_box(W, H) < y1)
        tag = "AUTO within hand box x%d-%d y%d-%d" % (x0, x1, y0, y1)
    if show_candidates:
        H, W = ph.shape[:2]
        if headbox:
            x0, x1, y0, y1 = headbox
            fish = fish & (xx_box(W, H) >= x0) & (xx_box(W, H) < x1) & (yy_box(W, H) >= y0) \
                   & (yy_box(W, H) < y1)
        Lu = 0.2126 * ph[..., 0] + 0.7152 * ph[..., 1] + 0.0722 * ph[..., 2]
        print("CANDIDATE dark round blobs in %s:" % os.path.basename(path))
        for sc, cx, cy, w_, h_, fl, npx in _dark_discs(Lu, fish)[:8]:
            print("   [%4d,%4d] %2dx%-2d fill %.2f %4d px" % (cx, cy, w_, h_, fl, npx))
    m = photo_measure(ph, fish, eye=tuple(eye) if eye else None)
    if m is None:
        print("PHOTO %s: no round dark disc with a measurable surround, so no photo-side number is "
              "claimed" % stem)
        return None
    print("PHOTO %s  (%s, %s)" % (stem, os.path.relpath(path, REPO), tag))
    print("  pupil %dx%d at [%d,%d] r%d, luma %.1f  [%s]"
          % (m["pupil_wh"][0], m["pupil_wh"][1], m["pupil"][0], m["pupil"][1], m["r"],
             m["pupil_luma"], tag))
    print("  body RGB %s luma %.1f | periocular band RGB %s luma %.1f"
          % (rgbs(m["body_rgb"]), m["body_luma"], rgbs(m["ring_rgb"]), m["ring_luma"]))
    print("  paint off that body colour: ring %.0f%% vs body %.0f%% -> %s"
          % (100 * m["off_frac_ring"], 100 * m["off_frac_body"],
             ("enrichment %.1fx" % m["enrich"]) if m["enrich"] is not None
             else "the body carries none of it, so no ratio is quoted"))
    print("  the marking spans %.0f of 360 degrees, carried by %d of %d band px%s"
          % (m["span_deg"], m["span_px"], m["band_px"],
             "" if m["span_ok"] else "  -> TOO THIN TO CALL A WRAP, the span is not a claim here"))
    # and the crop it measured, because a number from a disc nobody looked at is not evidence
    cx, cy = m["pupil"]
    k = max(4, 90 // max(1, m["r"]))
    crop = Image.open(path).convert("RGB").crop((max(0, cx - 5 * m["r"]), max(0, cy - 5 * m["r"]),
                                                cx + 5 * m["r"], cy + 5 * m["r"]))
    crop = crop.resize((crop.width * k, crop.height * k), Image.LANCZOS)
    out = os.path.join(REPO, "tools", "webgl", "shots", "EYE-ARTLANE", stem + "_photo_eye.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    crop.save(out)
    print("  CROP %s  <- look at this before quoting any number above" % os.path.relpath(out, REPO))
    if m["off_frac_body"] > 0.30:
        print("  CAUTION: %.0f%% of the BODY is off-colour too, so this fish's pattern is busier than "
              "the test can separate - trust the wrap only alongside a look"
              % (100 * m["off_frac_body"]))
    return m


def xx_box(W, H):
    return np.broadcast_to(np.arange(W)[None, :], (H, W))


def yy_box(W, H):
    return np.broadcast_to(np.arange(H)[:, None], (H, W))


# --------------------------------------------------------------------- evidence panels
def _annulus_masks(L, M, cy, cx, r):
    yy, xx = np.mgrid[0:L.shape[0], 0:L.shape[1]]
    cheb = np.maximum(np.abs(yy - cy), np.abs(xx - cx))
    return cheb, (cheb > r) & (cheb <= 2 * r) & M, (cheb <= r) & M


def panel(stem, snap, out_dir):
    """Two images for one species: the eye with the law's own circle painted by verdict, and
    the baked art beside the source photograph it came from.

    The second pair is what turns "the ring is weak" into a question a person can answer: is the
    pale periocular paint missing from OUR art, or is it something this species simply does not
    have? Pixels cannot say; the photograph plus a human look can (same posture as VERIFY-53).
    """
    key = stem if stem in snap["species"] else stem + "_r"
    rec = snap["species"][key]
    d = (rec.get("measure") or {}).get("disc")
    if not d:
        print("SKIP panel %s: no scored disc in the record" % key)
        return []
    a = species_rows(stem, snap)          # attests the published arc before drawing anything
    cell = erp.split_cells(os.path.join(REPO, "images", "fish", rec["sheet"]))[rec["head_on_cell"]]
    L, M, rgb = arrays(cell)
    big = np.asarray(Image.fromarray(cell).resize((cell.shape[1] * erp.UP, cell.shape[0] * erp.UP),
                                                 Image.NEAREST))
    cx, cy, r, thr = d["pos"][0], d["pos"][1], d["r"], d["ring_thr"]
    cheb, ann, disc = _annulus_masks(L, M, cx, cy, r)
    lit = ann & (L >= thr)

    # 1) the overlay: cyan = counted by the law, red = not, yellow = silhouette edge
    zoom, pad = 7, 6
    x0, x1 = cx - int(2.6 * r) - pad, cx + int(2.6 * r) + pad
    y0, y1 = cy - int(2.6 * r) - pad, cy + int(2.6 * r) + pad
    crop = Image.fromarray(big[y0:y1, x0:x1]).convert("RGB").resize(
        ((x1 - x0) * zoom, (y1 - y0) * zoom), Image.NEAREST)
    dr = ImageDraw.Draw(crop)
    for py in range(y0, y1):
        for px in range(x0, x1):
            if not ann[py, px]:
                continue
            col = (0, 255, 255) if lit[py, px] else (255, 70, 70)
            dr.rectangle([((px - x0) * zoom) + 1, ((py - y0) * zoom) + 1,
                          ((px - x0) + 1) * zoom - 2, ((py - y0) + 1) * zoom - 2], outline=col)
            if not M[py, px]:
                dr.rectangle([((px - x0) * zoom), ((py - y0) * zoom), ((px - x0) + 1) * zoom,
                              ((py - y0) + 1) * zoom], outline=(90, 90, 90))
            if M[py, px] and not M[min(L.shape[0] - 1, py + 1), px]:
                dr.line([((px - x0) * zoom), ((py - y0) + 1) * zoom, ((px - x0 + 1) * zoom),
                         ((py - y0) + 1) * zoom], fill=(255, 235, 0), width=2)
    files = []
    ov = os.path.join(out_dir, "%s_eye_overlay.png" % key)
    crop.save(ov)
    files.append(ov)

    # 2) photo | whole head-on cell | overlay, with the measured numbers
    head = panel_font.load(panel_font.SANS_BOLD, 18, "panel title")
    body = panel_font.load(panel_font.SANS, 15, "panel body")
    mono = panel_font.load(panel_font.MONO, 14, "panel numbers")
    photo_p = os.path.join(REPO, "tools", "fish-photo", "src", key[:-2] + ".jpg")
    tiles = []
    if os.path.exists(photo_p):
        ph = Image.open(photo_p).convert("RGB")
        sc = 300.0 / ph.height
        wide = ph.resize((int(ph.width * sc), 300), Image.LANCZOS)
        tiles.append(("source photograph", wide))
        # both ends, because we do not know which way the photograph faces and will not guess
        # Both ends, magnified: we do not know which way the photograph faces and will not guess,
        # and at the row height of a whole fish the eye is a dot. Cropping the head band and
        # scaling it back up to the same row height is what makes the ring a thing a person can
        # say yes or no about.
        cw, top, bot = max(70, int(wide.width * 0.26)), int(300 * 0.20), int(300 * 0.80)
        for label, x0 in (("photograph, left end, enlarged", 0),
                          ("photograph, right end, enlarged", wide.width - cw)):
            end = wide.crop((x0, top, x0 + cw, bot))
            k = 300.0 / end.height
            tiles.append((label, end.resize((int(end.width * k), 300), Image.LANCZOS)))
    else:
        tiles.append(("NO SOURCE PHOTOGRAPH IN tools/fish-photo/src",
                      Image.new("RGB", (300, 300), (40, 40, 46))))
    whole = Image.fromarray(big).convert("RGB")
    sc = 300.0 / whole.height
    tiles.append(("the shipped head-on frame", whole.resize((int(whole.width * sc), 300),
                                                           Image.LANCZOS)))
    tiles.append(("the law's circle on the eye", crop))
    W = sum(max(t.width, int(ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(lb, font=body)))
              for lb, t in tiles) + 26 * (len(tiles) + 1)
    img = Image.new("RGB", (W, 300 + 150), (13, 17, 23))
    dr = ImageDraw.Draw(img)
    dr.text((16, 12), "%s   head %.1f   ring_thr %.1f   arc %.3f (rung %.2f)   verdict %s"
            % (key[:-2], a["head"], thr, a["arc"], erp.ARC_MIN, a["verdict"]), fill=(235, 238, 245),
            font=head)
    x = 12
    for label, t in tiles:
        img.paste(t, (x, 46))
        dr.text((x, 46 + t.height + 8), label, fill=(150, 190, 255), font=body)
        # advance by whichever is wider, the tile or its own caption: captions that run into the
        # next image are a fault this hub has logged before, and a green render is not proof
        x += max(t.width, int(dr.textlength(label, font=body))) + 26
    dr.text((16, 46 + 300 + 34), "lit by the law: %d px in the 6x frame = %d SOURCE px, over %.0f of "
            "360 degrees" % (a["lit_px"], a["lit_native_px"], a["span_lit"]),
            fill=(120, 220, 160), font=mono)
    dr.text((16, 46 + 300 + 58), "the rest of the circle: median luma %.1f, RGB %s   |   that fish's "
            "periocular skin: %.1f, RGB %s"
            % (a["med_unlit"] or 0.0, rgbs(a["rgb_unlit"]), a["med_skin"] or 0.0, rgbs(a["rgb_skin"])),
            fill=(255, 170, 140), font=mono)
    dr.text((16, 46 + 300 + 82), classify(a), fill=(255, 225, 140), font=mono)
    pan = os.path.join(out_dir, "%s_photo_vs_sheet.png" % key)
    img.save(pan)
    files.append(pan)
    for f in files:
        print("wrote", os.path.relpath(f, REPO))
    return files


def main():
    ap = argparse.ArgumentParser(description="Why a ring rung fails: partial ring, or a threshold "
                                             "the fish's own pixels cannot reach. REPORT ONLY.")
    ap.add_argument("--species", help="species stem, e.g. garibaldi_damselfish")
    ap.add_argument("--fleet", action="store_true", help="every species the record scored a disc for")
    ap.add_argument("--selftest", action="store_true", help="planted wrap/crescent/dim/skin frames")
    ap.add_argument("--panel", action="store_true", help="write the evidence images for --species")
    ap.add_argument("--photo", metavar="STEM", help="measure the reference photograph of a species")
    ap.add_argument("--headbox", help="x0,x1,y0,y1 search box for --photo")
    ap.add_argument("--eye", help="x,y pupil centre for --photo: a person says where the eye is, "
                                  "and the tool measures there (E1 posture, applied to the "
                                  "reference art). Without it the blob is AUTO and only a candidate.")
    ap.add_argument("--candidates", action="store_true", help="list dark round blobs to choose from")
    ap.add_argument("--compare", action="store_true", help="with --species: sheet numbers beside the "
                                                           "reference photograph")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    snap = json.load(open(os.path.join(HERE, "eye_readability_probe.json")))
    if a.selftest:
        return selftest()
    box = None
    if a.headbox:
        box = [int(v) for v in a.headbox.split(",")]
        if len(box) != 4:
            raise SystemExit("--headbox wants x0,x1,y0,y1")
    eye = [int(v) for v in a.eye.split(",")] if a.eye else None
    if a.photo:
        photo_report(a.photo, eye=eye, headbox=box, show_candidates=a.candidates)
        return 0
    if a.compare:
        if not a.species:
            raise SystemExit("--compare needs --species")
        # pass the eye point through: dropping it here made --compare measure the auto blob, which on
        # the garibaldi is a fin shadow, and print 343 degrees where the real eye reads 357
        photo_report(a.species, eye=eye, headbox=box)
        print()
    if a.panel:
        if not a.species:
            raise SystemExit("--panel needs --species")
        out_dir = os.path.join(REPO, "tools", "webgl", "shots", "EYE-ARTLANE")
        os.makedirs(out_dir, exist_ok=True)
        panel(a.species, snap, out_dir)
        return 0
    stems = ([a.species] if a.species else
             sorted(k for k, r in snap["species"].items() if (r.get("measure") or {}).get("disc")))
    rows = []
    for s in stems:
        r = species_rows(s, snap)
        if r is None:
            print("SKIP %s: the record holds no scored disc for it (no-face or out-of-range)" % s)
            continue
        rows.append(r)
        if not a.json:
            report(r)
    if a.json:
        print(json.dumps({r.pop("key"): r for r in rows}, indent=1, sort_keys=True))
    print("\nREPORT ONLY - gates nothing, promotes nothing, no fleet verdict (E1 law).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
