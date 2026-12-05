#!/usr/bin/env python3
"""Where does the painted eye ring go? Followed stage by stage into the shipped sprite cell.

WHY THIS EXISTS. VERIFY-56 was signed on a measurement: "the v2 skin holds only 593 px of that colour in 2.7M, its
densest patch a FIN EDGE, so the ring has to be painted into the source skin and re-baked". That number came from
searching a source file for a colour sampled from the SHIPPED sheet's lit pixel - which is the shading the bake
drew, not the pigment. Search for the wrong colour and an absence proves nothing. This tool re-asks the question
using each stage's own periocular colour, and then follows that colour through the files that actually make the
sheet. Report-only: it moves no threshold, no rule, no asset.

THE PIPELINE, MEASURED NOT ASSUMED. swim.py bakes from the keyed cutout, not from the GLB texture:

    1  tools/fish-photo/src/<stem>.jpg            the flat AI render
    2  tools/fish-photo/cut/<stem>.png            the keyed cutout - what swim.py reads     <- the pigment source
    3  tools/fish-3d/build/skins/<stem>_v2_skin.png  the GLB texture - NOT this sheet's input
    4  images/fish/<stem>_r.png                   the shipped sprite sheet

WHAT EACH STAGE IS ASKED, of its own pixels:
  - is there a periocular luma step at its pupil at all, against the body far away AND against the head immediately
    around it. The two are reported because they answer different questions and only the second is comparable
    across files: on a keyed cutout the far band lands on a dark lateral stripe, so a ring beats it by +50, while on
    a lit shipped sheet the far band lands on a bright flank and the same ring cannot beat it at all. A marking that
    reads as "there" and "not there" depending on the reference needs both numbers in front of the reader.
  - how many pixels of the pigment colour it holds, at the pupil, in the nose-ward head box and anywhere. The head
    box and whole-file counts need no named point, so a point named wrong cannot forge a zero.
Plus two experiments on the bake input: a plain reduction to the cell's own scale, recounted, and a coverage sweep
that paints the pigment over a shrinking share of the annulus to ask how much of it survives.

WHERE IT REFUSES, and why that is the point:
  - a pupil point off the fish: re-aiming it at the darkest head pixel is no good, because on the mandarin that is
    a gill shadow behind the eye, so the near-pupil count is refused and the point-free counts carry the claim.
  - a pupil point that lands in the bright part of a fish: a pupil is dark, so nothing measured "at" it is a
    measurement of the eye.
  - a periocular band whose own pixels are not one colour: counting a blend elsewhere on the fish measures nothing,
    so the colour counts, the reduction count and the paint sweep are all refused for that species. The luma steps
    are still measured.
  - a background that could not be separated from a fish in an inferred mask.

CONTROLS (--selftest), all planted, because a single-species-calibrated detector is not a fleet gate: a skin with no
ring reports none; a planted ring is read back as itself; a planted thin ring is LOST by the reduction, which is what
makes the sweep a measurement rather than a tautology; the coverage sweep tells a solid annulus from a nearly empty
one; the OLD method - querying a shipped sheet's shading colour on a skin that does carry a ring - reports "no
pigment", the historical bug demonstrated instead of asserted; a ring of another colour is not counted; a planted
pupil is measured from a point named a little off; the survival floor sits between one stray pixel and a marking; a
point off the fish is measured as off the fish; a proportional map lands where it should; a stage with no point keeps
its point-free counts and refuses the rest; the inferred mask keeps a dark pupil and drops a flat background; and an
incoherent band is refused where a coherent one is not.

Usage:  .venv/bin/python tools/webgl/pilot/eye_ring_source_trace.py [--selftest] [--panel] [--species STEM]
"""
import argparse
import json
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_DIR = os.path.join(REPO, "tools", "webgl", "shots", "EYE-TRACE")
LUM = np.array([.299, .587, .114])

COLOUR_TOL = 60          # total RGB distance: the tolerance the V-56 finding itself used, so its claim is re-tested
SURVIVAL_MIN_PX = 2      # pixels of the pigment that count as a marking; one is antialiasing residue
PIGMENT_SPREAD_MAX = 50.0    # total RGB distance: above this the periocular band is not one colour, so no query
MIN_FISH_FRACTION = 0.05     # an inferred mask holding less than this is a failed separation, not a small fish
MAP_DOUBT_PERCENTILE = 40    # a pupil is dark; a mapped point brighter than this is not one

# Pupil points, named by the orchestrator from gridded crops looked at on 2026-12-04 (tmp/v56/*.png). NOT
# human-verified anchors: a correction from the human replaces them, and every count that depends on one is
# labelled with the file it was read from.
CUT_EYE = {"garibaldi_damselfish": (890, 292), "mandarin_fish": (925, 292)}      # the bake input's own pixels
SKIN_EYE = {"garibaldi_damselfish": (1785, 586), "mandarin_fish": (1827, 608)}   # the GLB texture's own pixels
SHEET_EYE = {"garibaldi_damselfish": (92, 35), "mandarin_fish": (79, 26)}        # cruise cell 0 of the shipped sheet
SRC_PATH = "tools/fish-photo/src/%s.jpg"
CUT_PATH = "tools/fish-photo/cut/%s.png"
SKIN_PATH = "tools/fish-3d/build/skins/%s_v2_skin.png"
SHEET_PATH = "images/fish/%s_r.png"
STAGE_FLAT = "1 flat render (the cutout's ancestor)"
STAGE_CUT = "2 keyed cutout (what swim.py bakes)"
STAGE_SKIN = "3 GLB texture (NOT this sheet's input)"
STAGE_CELL = "4 shipped cell 0"


def luma(rgb):
    return np.asarray(rgb)[..., :3].astype(float) @ LUM


def annulus(shape, px, py, r0, r1):
    yy, xx = np.ogrid[0:shape[0], 0:shape[1]]
    d = np.maximum(np.abs(yy - py), np.abs(xx - px))
    return (d > r0) & (d <= r1)


def head_box(shape, alpha, box):
    """The nose-ward 38% of a fish's own box: where a periocular marking has to be, needing no named point.

    The 38% is simply the complement of the mid-body band that head_body_luma measures, so the two boxes tile the
    fish instead of overlapping. On a _r sheet the nose is to the right, which is the legend's facing law.
    """
    fx0, fx1, fy0, fy1 = box
    h = np.zeros(np.asarray(alpha).shape, bool)
    h[fy0:fy1 + 1, fx0 + int(0.62 * (fx1 - fx0 + 1)):fx1 + 1] = True
    return h & alpha


def fish_extent(rgb, alpha=None):
    """The fish's own box, x0, x1, y0, y1: from the alpha if it has one, else from the non-black pixels.

    Non-black is only a fallback and is not safe for a dark-pigmented fish on a black backdrop, which is why the
    stages that carry an alpha are given it. See chroma_fish_mask for the files that carry neither.
    """
    a = np.asarray(rgb)
    op = (a[..., :3].sum(2) > 150) if alpha is None else alpha
    cols = np.where(op.any(0))[0]
    rows = np.where(op.any(1))[0]
    if not len(cols) or not len(rows):
        return 0, a.shape[1] - 1, 0, a.shape[0] - 1
    return int(cols.min()), int(cols.max()), int(rows.min()), int(rows.max())


def point_off_fish(alpha, px, py):
    """None when the named point is on the fish, else its distance to the nearest covered pixel.

    A point named off the edge of a small cell makes every near-point count read zero, and that zero is
    indistinguishable from the real finding unless it is measured. So it is measured.
    """
    if 0 <= py < alpha.shape[0] and 0 <= px < alpha.shape[1] and alpha[py, px]:
        return None
    ys, xs = np.where(alpha)
    if not len(ys):
        return "no fish"
    return round(float(np.min((ys - py) ** 2 + (xs - px) ** 2) ** 0.5), 1)


def map_point(src_pt, src_box, dst_box):
    """Proportional map of a point from one file's fish box into another's. An estimate, and labelled one."""
    sx0, sx1, sy0, sy1 = src_box
    dx0, dx1, dy0, dy1 = dst_box
    return (int(round(dx0 + (src_pt[0] - sx0) / float(max(1, sx1 - sx0)) * (dx1 - dx0))),
            int(round(dy0 + (src_pt[1] - sy0) / float(max(1, sy1 - sy0)) * (dy1 - dy0))))


def map_is_suspect(rgb, alpha, pt, reach=3):
    """How dark the fish is at a point, as a percentile of that stage's own fish: a pupil is a dark pixel.

    High means the point is bright, which a pupil is not, so the map is doubted. Measured against the fish's pixels
    only, never the frame: on a flat render the water is darker than the fish, which is the mistake that made the
    first version of this probe refuse a correctly mapped pupil.
    """
    L = luma(rgb)
    if not (0 <= pt[1] < L.shape[0] and 0 <= pt[0] < L.shape[1]) or not alpha[pt[1], pt[0]]:
        return "off the fish"
    yy, xx = np.ogrid[0:L.shape[0], 0:L.shape[1]]
    near = (((yy - pt[1]) ** 2 + (xx - pt[0]) ** 2) <= reach ** 2) & alpha
    if not near.any():
        return "no covered pixel near it"
    local = float(np.min(L[near]))
    return round(100.0 * float((L[alpha] < local).mean()), 1)


def background_colour(rgb):
    """The median colour of a frame's own border, which for a flat render is its background."""
    a = np.asarray(rgb)[..., :3].astype(float)
    return np.median(np.concatenate([a[0, :], a[-1, :], a[:, 0], a[:, -1]]), axis=0)


def chroma_fish_mask(rgb, tol=45.0):
    """The fish in a flat file: the pixels that are not the picture's own background colour and not joined to it.

    A brightness cut cannot do this job - a dark pupil and a dark backdrop are equally dark, which is the mistake
    that made the first version of this probe report every planted pupil as missing.
    """
    a = np.asarray(rgb)[..., :3].astype(float)
    far = np.abs(a - background_colour(a)).sum(2) > tol
    lab, _ = ndimage.label(far)
    border_labels = set(np.unique(np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]])))
    border_labels.discard(0)
    if border_labels:
        far &= ~np.isin(lab, list(border_labels))
    return far


def flat_render_registration(cut_alpha, cut_pt, sidecar):
    """Where the skin's sidecar SAYS this fish came from, in the flat render's pixels: a comparison, not a map.

    Measured on 2026-12-04, the garibaldi's head falls outside the crop box that the sidecar records, so a pupil
    mapped by it lands on the flank (see tmp/v56/jpg_garibaldi_gridded.png). The render is therefore measured
    without a point, and this disagreement is reported rather than hidden.
    """
    pose = (sidecar or {}).get("pose") or {}
    crop = pose.get("crop")
    if not crop:
        return None
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    if cw < 4 or ch < 4:
        return None
    sx, sy = cw / float(cut_alpha.shape[1]), ch / float(cut_alpha.shape[0])
    return {"crop": list(crop),
            "pupil": (int(round(crop[0] + cut_pt[0] * sx)), int(round(crop[1] + cut_pt[1] * sy)))}


def head_body_luma(rgb, alpha, box):
    """Mean luma of the nose-ward head box and the mid-body box, in the same units at every stage.

    The bake does not only shrink: it relights. Comparing a flat-lit head with a lit one is how a shading gradient
    gets mistaken for pigment, so both boxes are measured by one function per stage and reported as a ratio.
    """
    L = luma(rgb)
    fx0, fx1, fy0, fy1 = box
    w = fx1 - fx0 + 1
    b = np.zeros(L.shape, bool)
    b[fy0:fy1 + 1, fx0 + int(0.25 * w):fx0 + int(0.62 * w)] = True
    h = head_box(L.shape, alpha, box)
    b &= alpha
    if h.sum() < 20 or b.sum() < 20:
        return None
    hl, bl = float(L[h].mean()), float(L[b].mean())
    return {"head_luma": round(hl, 1), "body_luma": round(bl, 1), "ratio": round(hl / max(bl, 0.01), 2),
            "head_rgb": [round(float(v)) for v in np.median(np.asarray(rgb)[..., :3][h], axis=0)],
            "head_px": int(h.sum())}


def pupil_of(rgb, px, py, alpha=None, seed_r=10):
    """The dark connected component a named point sits in: its area, radius and luma.

    Seeded at the darkest covered pixel within seed_r of the point, so a point named a little off still finds the
    pupil. The mask is alpha (or all-true on a flat file), never a luma cut: a pupil is as dark as the black
    backdrop of a skin, so a brightness threshold keeps the backdrop's opposite and throws away the very thing this
    function looks for. A first draft did exactly that and reported every planted pupil as missing.
    """
    L = luma(rgb)
    op = np.ones(L.shape, bool) if alpha is None else alpha
    if op.sum() < 50:
        return None
    med = float(np.median(L[op]))
    lab, n = ndimage.label(op & (L < 0.45 * med))
    if n == 0:
        return None
    yy, xx = np.ogrid[0:L.shape[0], 0:L.shape[1]]
    near = ((yy - py) ** 2 + (xx - px) ** 2) <= seed_r ** 2
    cand = np.where(near & op, L, np.inf)
    if not np.isfinite(cand).any():
        return None
    sy, sx = np.unravel_index(np.argmin(cand), cand.shape)
    i = lab[sy, sx]
    if i == 0:
        return None
    m = lab == i
    ys, xs = np.where(m)
    return {"r": (int(m.sum()) / float(np.pi)) ** 0.5, "px": int(m.sum()), "luma": float(L[m].mean()),
            "at": [int(xs.mean()), int(ys.mean())],
            "seed_offset_px": int(((sy - py) ** 2 + (sx - px) ** 2) ** 0.5)}


def ring_colour(rgb, px, py, rp, alpha=None):
    """The periocular pigment: the brightest tight band round the pupil, against the body AND against the head.

    An earlier draft took the largest connected bright blob in a wide annulus and was wrong in the same way as the
    check this tool audits: where a head is shaded, the largest bright region IS the shading. So the band hugs the
    pupil, and the reading is the band's brightest decile. It returns None when nothing round the pupil beats both
    references, which is the honest "never painted", different from "the colour I searched for is not here".
    `spread` is how far the band's own pixels sit from their median colour: a real ring is one colour, a band
    dragged across a blue stripe and an orange head is not, and a query colour that is a blend measures nothing.
    """
    L = luma(rgb)
    op = np.ones(L.shape, bool) if alpha is None else alpha
    band = annulus(L.shape, px, py, rp, 2.0 * rp) & op
    far = annulus(L.shape, px, py, 5 * rp, 10 * rp) & op
    near_head = annulus(L.shape, px, py, 2.2 * rp, 4.0 * rp) & op
    pupil = annulus(L.shape, px, py, -1, 0.7 * rp) & op
    if band.sum() < 30 or far.sum() < 200 or pupil.sum() < 6:
        return None
    body_luma = float(np.median(L[far]))
    head_luma = float(np.median(L[near_head])) if near_head.sum() >= 20 else None
    floor = float(np.percentile(L[band], 90))
    if floor < body_luma + 12.0 and not (head_luma is not None and floor >= head_luma + 8.0):
        return None
    ys, xs = np.where(band)
    vals = L[band]
    sel = np.zeros(band.shape, bool)
    sel[ys[vals >= floor], xs[vals >= floor]] = True
    cols = np.asarray(rgb)[..., :3][sel].astype(float)
    med = np.median(cols, axis=0)
    dev = np.abs(cols - med).sum(1)
    return {"rgb": med, "floor": floor, "body_luma": body_luma, "head_luma": head_luma,
            "luma_step": round(floor - body_luma, 1),
            "luma_step_local": round(floor - head_luma, 1) if head_luma is not None else None,
            "spread": round(float(np.median(dev)), 1), "spread_p90": round(float(np.percentile(dev, 90)), 1),
            "pupil_luma": float(np.median(L[pupil])), "selected": sel, "px": int(sel.sum())}


def count_colour(rgb, alpha, colour, tol=COLOUR_TOL, box=None):
    m = (np.abs(np.asarray(rgb)[..., :3].astype(float) - np.asarray(colour, float)).sum(2) < tol) & alpha
    if box is not None:
        keep = np.zeros(m.shape, bool)
        keep[max(0, box[1]):box[3], max(0, box[0]):box[2]] = True
        m &= keep
    return m


def stage(name, rel, arr, alpha, pt, query, box, mask_kind="alpha"):
    """One file in the pipeline, asked the same questions of its own pixels.

    `mask_kind` says where the fish mask came from, because only an inferred one can be wrong: "alpha" is a file
    that carries its own key, "chroma" is a background colour this tool measured and removed, and "frame" is a
    file with neither - a UV texture whose fish is dark enough that any colour cut eats its pigment - so the whole
    frame is taken and its counts are read as upper bounds. The failed-separation guard applies to "chroma" only.
    `pt` may be None, and `query` may be None: either one is a refusal to claim, and the reason is reported.
    """
    a = np.asarray(arr)[..., :3].astype(float)
    out = {"stage": name, "file": rel, "size": [int(a.shape[1]), int(a.shape[0])],
           "pupil_at": None if pt is None else list(pt), "mask_kind": mask_kind}
    out["ring_colour_px_near_pupil"] = None
    out["ring_colour_px_in_head"] = None
    out["ring_colour_px_anywhere"] = None
    out["ring_step"] = None
    out["ring_step_local"] = None
    if mask_kind == "chroma" and alpha.sum() < MIN_FISH_FRACTION * alpha.size:
        out["verdict"] = ("not measured: the background could not be separated from the fish here (the mask holds "
                          "%d px of %d)" % (alpha.sum(), alpha.size))
        out["head_px"] = int(alpha.sum())
        out["head_body"] = None
        out["map_percentile"] = None
        return out
    hb = head_box(a.shape, alpha, box)
    out["head_px"] = int(hb.sum())
    out["head_body"] = head_body_luma(a, alpha, box)
    if query is not None:
        out["ring_colour_px_anywhere"] = int(count_colour(a, alpha, query).sum())
        out["ring_colour_px_in_head"] = int((count_colour(a, alpha, query) & hb).sum())
    if pt is None:
        out["verdict"] = "no pupil point could be placed here, so nothing near an eye is claimed for this file"
        out["map_percentile"] = None
        return out
    off = point_off_fish(alpha, *pt)
    out["map_percentile"] = "off the fish" if off is not None else map_is_suspect(a, alpha, pt)
    if off is not None:
        out["pupil_off_fish_px"] = off
    p = pupil_of(a, *pt, alpha=alpha)
    if p:
        out["pupil_px"] = p["px"]
        out["pupil_r"] = int(round(max(6.0, min(80.0, p["r"]))))
        out["pupil_luma"] = round(p["luma"], 1)
    rp = out.get("pupil_r", 12)
    r = ring_colour(a, *pt, rp, alpha=alpha)
    if r is None:
        out["verdict"] = "no periocular luma step at this stage's pupil"
    else:
        out["ring_step"] = r["luma_step"]
        out["ring_step_local"] = r["luma_step_local"]
        out["ring_luma"] = round(r["floor"], 1)
        out["body_luma"] = round(r["body_luma"], 1)
        out["head_luma"] = None if r["head_luma"] is None else round(r["head_luma"], 1)
        out["ring_rgb"] = [round(float(v)) for v in r["rgb"]]
        out["ring_spread"] = r["spread"]
        out["ring_spread_p90"] = r["spread_p90"]
        out["ring_px_selected"] = r["px"]
        out["_sel"] = r["selected"]
        out["verdict"] = "periocular step %+.1f luma over the body band, %s over the head round it" % (
            r["luma_step"], "n/a" if r["luma_step_local"] is None else "%+.1f" % r["luma_step_local"])
    doubted = isinstance(out["map_percentile"], float) and out["map_percentile"] > MAP_DOUBT_PERCENTILE
    if doubted:
        # a point in the bright part of a fish is not a pupil, so nothing measured "at the pupil" measures the eye
        for k in ("ring_step", "ring_step_local", "ring_luma", "body_luma", "head_luma", "ring_rgb", "ring_spread",
                  "ring_px_selected"):
            out[k] = None
        out.pop("_sel", None)
        out["verdict"] = ("the mapped point reads in the brightest %s%% of this file, which a pupil is not, so the "
                          "near-pupil counts are refused and the head-box count carries the stage"
                          % out["map_percentile"])
    if query is not None and not doubted:
        win = max(8, int(round(2.5 * rp)))
        out["ring_colour_px_near_pupil"] = int(count_colour(
            a, alpha, query, box=(pt[0] - win, pt[1] - win, pt[0] + win, pt[1] + win)).sum())
    return out


def _sweep(base_rgb, pt, rp, query, scale, fractions=(1.0, 0.7, 0.5, 0.3, 0.15, 0.05), min_px=SURVIVAL_MIN_PX,
           seed=1234):
    """Paint the pigment over a shrinking share of the annulus, reduce, and report what still reads.

    A width sweep was tried first and bounded nothing: even a 0.22 native px solid band survived, because the real
    periocular ring is not thin, it is a broken highlight. So the variable is coverage, painted over the real bake
    input with a fixed seed. This is a paint specification and a survival limit of the pipeline, not a rendering
    of the fish. `survives` means at least min_px pixels of the pigment survive within 6 px of the mapped pupil,
    which is a DETECTION floor: a solid band and a 15% band both clear it, so the surviving count is the number to
    quote, not the boolean.
    """
    px, py = pt
    yy, xx = np.ogrid[0:base_rgb.shape[0], 0:base_rgb.shape[1]]
    d = np.maximum(np.abs(yy - py), np.abs(xx - px))
    band = (d > rp) & (d <= 2.0 * rp)
    ys, xs = np.where(band)
    rng = random.Random(seed)
    out = []
    for f in fractions:
        painted = base_rgb.copy()
        keep = int(round(len(ys) * f))
        for i in (range(len(ys)) if keep >= len(ys) else rng.sample(range(len(ys)), keep)):
            painted[ys[i], xs[i]] = np.asarray(query, float)
        small = Image.fromarray(np.clip(painted, 0, 255).astype(np.uint8)).resize(
            (max(2, int(round(painted.shape[1] * scale))), max(2, int(round(painted.shape[0] * scale)))),
            Image.LANCZOS)
        b = np.asarray(small)[..., :3].astype(float)
        mx, my = int(round(px * scale)), int(round(py * scale))
        m = count_colour(b, np.ones(b.shape[:2], bool), query, box=(mx - 6, my - 6, mx + 6, my + 6))
        out.append({"coverage": f, "band_px": int(band.sum()), "painted_px": keep,
                    "survives": bool(m.sum() >= min_px), "px_at_sprite": int(m.sum())})
    return out


def trace(stem):
    """Every stage of one species, in the order the bytes move through, plus the two experiments."""
    if stem not in CUT_EYE:
        return {"stem": stem, "error": "no pupil point has been named in this species' bake input"}
    cut_p = os.path.join(REPO, CUT_PATH % stem)
    sheet_p = os.path.join(REPO, SHEET_PATH % stem)
    skin_p = os.path.join(REPO, SKIN_PATH % stem)
    if not os.path.exists(cut_p) or not os.path.exists(sheet_p):
        return {"stem": stem, "error": "no bake input or shipped sheet for %s" % stem}
    cut = np.asarray(Image.open(cut_p).convert("RGBA"))
    sh = np.asarray(Image.open(sheet_p).convert("RGBA"))
    skin = np.asarray(Image.open(skin_p).convert("RGB")) if os.path.exists(skin_p) else None
    A_cut = cut[..., 3] > 40
    cw = sh.shape[1] // 12
    A_cell = np.zeros(sh.shape[:2], bool)
    A_cell[:, :cw] = sh[..., 3][:, :cw] > 40
    box_cut = fish_extent(cut, A_cut)
    box_cell = fish_extent(sh[..., :3], A_cell)
    pt_cut = CUT_EYE[stem]

    # stage 2 first: it is the file the bake reads, so its own band is the colour every other stage is asked for
    probe = stage(STAGE_CUT, CUT_PATH % stem, cut, A_cut, pt_cut, None, box_cut)
    if probe.get("ring_rgb") is None:
        return {"stem": stem, "error": "no periocular pigment readable in the bake input", "stages": [probe]}
    query = np.asarray(probe["ring_rgb"], float)
    spread = probe.get("ring_spread")
    judgeable = spread is not None and spread <= PIGMENT_SPREAD_MAX
    refusal = None if judgeable else (
        "not one colour: this band's own pixels sit a median %s and a 90th percentile %s of total RGB distance from "
        "their median, so no single query colour names it. Colour counts, reduction and sweep are refused here; the "
        "luma steps below are still measured." % (spread, probe.get("ring_spread_p90")))
    use = query if judgeable else None
    stages = [stage(STAGE_CUT, CUT_PATH % stem, cut, A_cut, pt_cut, use, box_cut)]
    stages[0]["ring_spread"] = spread
    stages[0]["ring_spread_p90"] = probe.get("ring_spread_p90")
    if refusal:
        stages[0]["refusal_note"] = refusal

    src_p = os.path.join(REPO, SRC_PATH % stem)
    if os.path.exists(src_p):
        jpg = np.asarray(Image.open(src_p).convert("RGB"))
        A_jpg = chroma_fish_mask(jpg)
        box_jpg = fish_extent(jpg, A_jpg)
        sidecar = None
        if os.path.exists(skin_p + ".json"):
            try:
                sidecar = json.load(open(skin_p + ".json", encoding="utf-8"))
            except ValueError:
                sidecar = None
        reg = flat_render_registration(A_cut, pt_cut, sidecar)
        # both boxes are MEASURED from pixels: the cutout's fish is 992x670, the render's is the same 992x670, so
        # the keyed cutout is this file cropped and keyed at 1:1, which is what makes the map below honest
        pt_jpg = map_point(pt_cut, box_cut, box_jpg)
        st = stage(STAGE_FLAT, SRC_PATH % stem, jpg, A_jpg, pt_jpg, use, box_jpg, mask_kind="chroma")
        st["pupil_basis"] = "the pupil mapped from the bake input's measured fish box into this file's measured " \
                            "fish box, both read from pixels: %s to %s" % (list(pt_cut), list(pt_jpg))
        st["registration"] = "the background was measured as this file's border colour %s and the fish is the " \
                             "connected rest" % [int(v) for v in background_colour(jpg)]
        st["fish_px"] = int(A_jpg.sum())
        st["fish_box"] = "%dx%d px of a %dx%d frame" % (box_jpg[1] - box_jpg[0] + 1, box_jpg[3] - box_jpg[2] + 1,
                                                        A_jpg.shape[1], A_jpg.shape[0])
        if reg:
            st["sidecar_map_px"] = list(reg["pupil"])
            st["provenance_note"] = ("the skin's sidecar records crop %s, and this file's fish occupies %s at "
                                     "(%d, %d): the same size box at a different origin, so the GLB texture was cut "
                                     "from another vintage of this source and cannot be registered to it by the crop "
                                     "box (the two boxes differ by at most %d px in size)" % (
                                         reg["crop"], "%dx%d" % (box_jpg[1] - box_jpg[0] + 1,
                                                                 box_jpg[3] - box_jpg[2] + 1),
                                         box_jpg[0], box_jpg[2],
                                         max(abs(reg["crop"][2] - reg["crop"][0] - (box_jpg[1] - box_jpg[0] + 1)),
                                             abs(reg["crop"][3] - reg["crop"][1] - (box_jpg[3] - box_jpg[2] + 1)))))
        stages.append(st)
    if skin is not None:
        st_skin = stage(STAGE_SKIN, SKIN_PATH % stem, skin, np.ones(skin.shape[:2], bool), SKIN_EYE[stem], use,
                        fish_extent(skin), mask_kind="frame")
        st_skin["registration"] = "no alpha, and a colour cut would eat this fish's dark pigment, so the whole " \
                                  "frame is taken: its counts are upper bounds, not shares of the fish"
        stages.append(st_skin)

    qx, qy = SHEET_EYE[stem]
    off = point_off_fish(A_cell, qx, qy)
    cell_pt, basis = [qx, qy], "named point, on the fish"
    if off is not None:
        cell_pt = list(map_point(pt_cut, box_cut, box_cell))
        basis = ("the named point was %s px off this %d px cell, so the point used is a proportional map of the "
                 "bake input's pupil, which is an estimate: the cell is a warp, not a scale. The point-free "
                 "counts carry the claim" % (off, box_cell[1] - box_cell[0] + 1))
    st_cell = stage(STAGE_CELL, SHEET_PATH % stem, sh, A_cell, cell_pt, use, box_cell)
    st_cell["pupil_basis"] = basis
    st_cell["pupil_named_off_fish_px"] = off
    stages.append(st_cell)
    stages.sort(key=lambda t: t["stage"])   # stage 2 is measured first because it sets the query colour

    scale = (box_cell[1] - box_cell[0] + 1) / float(box_cut[1] - box_cut[0] + 1)
    red = None
    sweep = None
    if judgeable:
        # `scale` is the exact ratio used by every reduction in this file, reported because `factor` is not
        # invertible: it is rounded to 0.1, and a consumer that inverts it lands the resize on a different
        # integer pixel count and gets a different pigment count (measured 2026-12-05 by eye_ring_thicken.py,
        # which reproduced 25 where the sweep says 22).
        red = {"factor": round(1.0 / scale, 1), "scale": scale, "reads_needs_px": SURVIVAL_MIN_PX,
               "pupil_native_px": round(probe.get("pupil_r", 12) * 2 * scale, 2)}
        for nm, res in (("lanczos", Image.LANCZOS), ("box", Image.BOX), ("nearest", Image.NEAREST)):
            small = Image.fromarray(cut).resize((max(2, int(round(cut.shape[1] * scale))),
                                                 max(2, int(round(cut.shape[0] * scale)))), res)
            b = np.asarray(small)[..., :3].astype(float)
            mx, my = int(round(pt_cut[0] * scale)), int(round(pt_cut[1] * scale))
            n = int(count_colour(b, np.ones(b.shape[:2], bool), query,
                                 box=(mx - 6, my - 6, mx + 6, my + 6)).sum())
            red[nm] = n
            red[nm + "_reads"] = n >= SURVIVAL_MIN_PX
        sweep = _sweep(cut[..., :3].astype(float), pt_cut, probe.get("pupil_r", 12), query, scale)
    return {"stem": stem, "pigment_rgb": [round(float(v)) for v in query], "pigment_spread": spread,
            "pigment_spread_p90": probe.get("ring_spread_p90"), "colour_judgeable": judgeable,
            "colour_refusal": refusal, "stages": stages, "reduction": red, "survival_sweep": sweep,
            "pupil_native_px": round(probe.get("pupil_r", 12) * 2 * scale, 2),
            "_cut_pt": pt_cut, "_cell_w": cw}


def selftest():
    """Planted cases. Each one can fail, and a failure means the report above it cannot be trusted."""
    fails = []
    W, H = 1200, 800
    body = np.full((H, W, 3), [222.0, 90.0, 16.0])
    px, py, rp = 1000, 400, 22
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.maximum(np.abs(yy - py), np.abs(xx - px))
    body[d <= rp] = [12.0, 10.0, 12.0]
    ring_rgb = np.array([236.0, 196.0, 92.0])

    def make(width, colour=ring_rgb):
        s = body.copy()
        s[(d > rp) & (d <= rp + width)] = colour
        return s

    if ring_colour(body.astype(float), px, py, rp) is not None:
        fails.append("a skin with NO ring was reported as carrying one")
    fat = make(40)
    got = ring_colour(fat.astype(float), px, py, rp)
    if got is None or np.linalg.norm(np.asarray(got["rgb"]) - ring_rgb) > 40:
        fails.append("a planted 40 px ring was not recovered from the skin: %s" % (got and got["rgb"]))
    if got is not None and got["spread"] > PIGMENT_SPREAD_MAX:
        fails.append("a planted single-colour ring was refused as incoherent (spread %s over the limit %s), so the "
                     "coherence guard rejects the thing it is meant to accept"
                     % (got["spread"], PIGMENT_SPREAD_MAX))
    scale = 96.0 / W

    def survives(img):
        small = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(
            (int(round(img.shape[1] * scale)), int(round(img.shape[0] * scale))), Image.LANCZOS)
        b = np.asarray(small)[..., :3].astype(float)
        mx, my = int(round(px * scale)), int(round(py * scale))
        return int(count_colour(b, np.ones(b.shape[:2], bool), ring_rgb,
                                box=(mx - 6, my - 6, mx + 6, my + 6)).sum())

    if survives(fat) < SURVIVAL_MIN_PX:
        fails.append("a planted 40 px ring vanished in the reduction, so the sweep can measure nothing")
    if survives(make(3)) >= SURVIVAL_MIN_PX:
        fails.append("a planted 3 px ring survived the reduction, so 'thin is lost' is not a finding this "
                     "instrument could make")
    cov = _sweep(body.astype(float), (px, py), rp, ring_rgb, scale, fractions=(1.0, 0.02))
    if cov[0]["survives"] is not True or cov[1]["survives"] is not False:
        fails.append("the coverage sweep cannot tell a solid annulus from a nearly empty one (solid %s, 2%% %s), so "
                     "it specifies nothing about paint" % (cov[0]["survives"], cov[1]["survives"]))
    shading = np.array([110.0, 45.0, 3.0])          # a shipped sheet's lit pixel: an inky orange, not a pigment
    if count_colour(fat.astype(float), np.ones((H, W), bool), shading,
                    box=(px - 40, py - 40, px + 40, py + 40)).sum() > 20:
        fails.append("the shading-colour query found the ring after all, so the historical method is not the flaw "
                     "this tool claims - re-read the V-56 finding before quoting this file")
    cyan = make(40, np.array([30.0, 200.0, 220.0]))
    if count_colour(cyan.astype(float), np.ones((H, W), bool), ring_rgb,
                    box=(px - 40, py - 40, px + 40, py + 40)).sum() > 20:
        fails.append("a cyan ring was counted as the yellow ring's colour, so the colour tolerance is too loose")
    two = body.copy()
    band = (d > rp) & (d <= rp + 30)
    ys, xs = np.where(band)
    # two hue families made to share a luma, so the probe's brightest decile samples both. Luma alone cannot tell
    # them apart - which is exactly the mandarin's case: its periocular band is a red crescent crossed by a blue
    # band over an orange head, and one median colour cannot name that
    rng = random.Random(7)
    family_a = np.array([205.0, 175.0, 70.0])
    raw_b = np.array([150.0, 200.0, 120.0])
    family_b = raw_b * (float(family_a @ LUM) / float(raw_b @ LUM))   # same brightness, different hue
    for i in range(len(ys)):
        base = family_a if i % 2 else family_b
        two[ys[i], xs[i]] = base + np.array([rng.uniform(-18, 18) for _ in range(3)])
    r2 = ring_colour(two.astype(float), px, py, rp)
    if r2 is None:
        fails.append("the two-family band was not read at all, so the control cannot check the coherence guard")
    elif r2["spread"] <= PIGMENT_SPREAD_MAX:
        fails.append("a band of two hue families passed as one colour (spread %s, limit %g), so the coherence guard "
                     "lets a blend through" % (r2["spread"], PIGMENT_SPREAD_MAX))
    p = pupil_of(fat.astype(float), px + 3, py - 3)
    if p is None or not (rp * 0.6 <= p["r"] <= rp * 1.8):
        fails.append("the planted pupil of radius %d was measured as %s, so the annulus would be mis-sized"
                     % (rp, p and p["r"]))
    stray = body.copy()
    stray[py - 3, px + 3] = ring_rgb
    n_stray = count_colour(stray.astype(float), np.ones((H, W), bool), ring_rgb,
                           box=(px - 6, py - 6, px + 6, py + 6)).sum()
    if n_stray < 1 or n_stray >= SURVIVAL_MIN_PX:
        fails.append("the survival floor %d does not sit between one stray pixel (%d) and a marking"
                     % (SURVIVAL_MIN_PX, n_stray))
    patch = np.zeros((40, 40), bool)
    patch[10:30, 5:25] = True
    if point_off_fish(patch, 15, 15) is not None:
        fails.append("a point inside the fish was reported as off it")
    if point_off_fish(patch, 38, 1) != 16.6:
        # (col 38, row 1) to the nearest covered pixel, (col 24, row 10): sqrt(14^2 + 9^2) = 16.55
        fails.append("a point outside the fish was not measured as far from it: %s" % point_off_fish(patch, 38, 1))
    if map_point((1000, 400), (0, 1999, 0, 1347), (0, 99, 0, 67)) != (50, 20):
        fails.append("the proportional map put the middle of a 2000 px fish at %s of a 100 px one, not (50, 20)"
                     % (map_point((1000, 400), (0, 1999, 0, 1347), (0, 99, 0, 67)),))
    boxed = (0, W - 1, 0, H - 1)
    no_pt = stage("x", "x", fat, np.ones((H, W), bool), None, ring_rgb, boxed)
    if no_pt["ring_step"] is not None or no_pt["ring_colour_px_near_pupil"] is not None:
        fails.append("a stage measured with no pupil point still reported a periocular step or a near-pupil count")
    if no_pt["ring_colour_px_in_head"] < SURVIVAL_MIN_PX:
        fails.append("a stage with no pupil point lost the point-free head-box count too, so the point-free half of "
                     "the report measures nothing")
    no_query = stage("x", "x", fat, np.ones((H, W), bool), (px, py), None, boxed)
    if no_query["ring_step"] is None:
        fails.append("a stage with no query colour lost the luma step as well, so refusal would erase a measurement "
                     "that does not depend on colour")
    framed = np.full((H, W, 3), [190.0, 20.0, 120.0])          # the flat chroma background these renders use
    framed[200:600, 300:1100] = body[200:600, 300:1100]
    mk = chroma_fish_mask(framed)
    if not mk[py, px]:
        fails.append("the chroma mask dropped the pupil, so a whole stage would be measured over the water")
    if mk[:100, :100].any():
        fails.append("the chroma mask kept the background, so the fish box would be the frame and not the fish")
    guarded = stage("x", "x", framed, np.zeros((H, W), bool), (px, py), ring_rgb, boxed, mask_kind="chroma")
    if "not measured" not in guarded["verdict"] or guarded["ring_colour_px_anywhere"] is not None:
        fails.append("a failed background separation was reported as a measurement")
    print("SELFTEST eye_ring_source_trace: %d fail" % len(fails))
    for f in fails:
        print("  FAIL", f)
    print("  NOTE pupil points are orchestrator-named crops, not human anchors; the sweep paints the pigment over "
          "the real bake input, so it is a survival limit of the pipeline, not a rendering of the fish; stage 3 "
          "is the GLB texture and is NOT this sheet's input; PIGMENT_SPREAD_MAX was set between the two spread "
          "values measured on 2026-12-04 (41 for a ring that reads as a ring, 66 for a band that does not), so it "
          "is calibrated on two fish and is not a fleet gate")
    return 1 if fails else 0


def fmt(v, suffix=""):
    return "n/a" if v is None else "%s%s" % (v, suffix)


def panel(rows, path_png, path_txt):
    """Six tiles per species plus one caption line per stage, drawn only after the canvas has been measured.

    Every caption is built as text and sized with textlength before the canvas exists: clipped captions have
    shipped out of a generator with exit code 0 before, so the canvas never decides what the report may say.
    """
    sys.path.insert(0, HERE)
    import panel_font
    fonts = {"head": panel_font.load(panel_font.SANS_BOLD, 26, "heading"),
             "body": panel_font.load(panel_font.SANS, 18, "body"),
             "mono": panel_font.load(panel_font.MONO, 15, "legend")}
    live = [r for r in rows if r.get("stages")]
    lead = ["Tiles 1 and 2 are the file swim.py actually bakes, the keyed cutout, zoomed on a pupil point named from",
            "a gridded crop; tile 2 paints the pixels this probe reads as that file's periocular ring in magenta,",
            "so every selection can be checked by eye before a number here is trusted. Tile 3 is that file shrunk",
            "to the shipped cell's own scale, tile 4 the shipped cell, tile 5 the shipped head box, tile 6 the GLB",
            "texture, which is not this sheet's input and is shown because the signed finding was about it.",
            "The red circle is the pupil, the green box the ring's search area."]
    tile, pad, gap, line_h = 190, 26, 16, 22
    blocks = []
    for r in live:
        caps = [("body", "%s - pigment RGB %s read off the bake input, spread %s (colour %s)" % (
            r["stem"], r["pigment_rgb"], fmt(r.get("pigment_spread")),
            "judgeable" if r.get("colour_judgeable") else "refused"), (236, 240, 248))]
        for st in r["stages"]:
            caps.append(("mono", "   %-36s pupil %s px: %s luma over the body band, %s over the head; %s px of the "
                                 "pigment at the pupil, %s px in the head box of %s, %s px anywhere" % (
                                     st["stage"], fmt(st.get("pupil_r")), fmt(st.get("ring_step"), ""),
                                     fmt(st.get("ring_step_local"), ""), fmt(st["ring_colour_px_near_pupil"]),
                                     fmt(st["ring_colour_px_in_head"]), fmt(st["head_px"]),
                                     fmt(st["ring_colour_px_anywhere"])),
                         (150, 190, 230) if st.get("ring_step") is not None else (240, 150, 140)))
            if st.get("refusal_note"):
                caps.append(("mono", "      " + st["refusal_note"], (240, 150, 140)))
            caps.append(("mono", "      " + st["verdict"], (150, 190, 230) if st.get("ring_step") is not None
                         else (240, 150, 140)))
            if st.get("pupil_basis"):
                caps.append(("mono", "      " + st["pupil_basis"], (240, 150, 140)))
        caps.append(("mono", "   head against mid-body, stage by stage: %s" % ", ".join(
            "%sx" % fmt((st["head_body"] or {}).get("ratio")) for st in r["stages"]), (230, 190, 120)))
        if r.get("reduction"):
            caps.append(("mono", "   reduction alone (x%.1f, the pupil is %.2f native px across): lanczos %d px, "
                                 "box %d px, nearest %d px; a marking needs %d px or more" % (
                                     r["reduction"]["factor"], r["reduction"]["pupil_native_px"],
                                     r["reduction"]["lanczos"], r["reduction"]["box"], r["reduction"]["nearest"],
                                     r["reduction"]["reads_needs_px"]), (230, 190, 120)))
            ok = [x["coverage"] for x in r["survival_sweep"] if x["survives"]]
            caps.append(("mono", "   paint spec, solid to sparse: %s px of the pigment left at sprite scale (a marking "
                             "needs %d, which is detection, not quality)" % (
                                 ", ".join("%d%%:%d" % (int(100 * x["coverage"]), x["px_at_sprite"])
                                           for x in r["survival_sweep"]), SURVIVAL_MIN_PX), (120, 200, 250)))
        else:
            caps.append(("mono", "   reduction and paint sweep refused: the pigment colour is not one colour",
                         (240, 150, 140)))
        blocks.append({"r": r, "caps": caps})
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    W = int(max(pad + 6 * tile + 5 * gap,
                max([probe.textlength(t, font=fonts["body"]) for t in lead]) + 2 * pad,
                max([probe.textlength(t, font=fonts[k]) for b in blocks for k, t, _ in b["caps"]] or [0]) + 2 * pad))
    header_h = 62 + len(lead) * 26 + 24
    cap_h = max(len(b["caps"]) for b in blocks) * line_h if blocks else 0
    row_h = tile + cap_h + pad
    H = header_h + len(blocks) * row_h + pad
    sheet = Image.new("RGB", (W, H), (16, 22, 28))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 26), "WHERE THE PAINTED EYE RING GOES MISSING", font=fonts["head"], fill=(255, 226, 138))
    for n, line in enumerate(lead):
        dr.text((pad, 62 + 26 * n), line, font=fonts["body"], fill=(196, 208, 224))
    lines = ["EYE RING SOURCE TRACE - each stage of the pipeline asked the same questions of its own pixels: is there",
             "a periocular luma step at its pupil, and how many pixels of the pigment does it hold. The pigment is",
             "read off tools/fish-photo/cut/<stem>.png, the keyed cutout, because that is the file swim.py bakes; the",
             "GLB texture is measured too and labelled as not this sheet's input. A step 'over the body band' is the",
             "ring against a band 5-10 pupil radii out, which is a different piece of anatomy in each file, so",
             "only the step 'over the head' compares files. Head-box and whole-file counts need no named point.",
             "Pupil points were named by the orchestrator from gridded crops on 2026-12-04 and are not",
             "human-verified anchors.", ""]
    y = header_h
    for b in blocks:
        r = b["r"]
        st = {x["stage"]: x for x in r["stages"]}
        cut, cell = st[STAGE_CUT], st[STAGE_CELL]
        cut_arr = np.asarray(Image.open(os.path.join(REPO, cut["file"])).convert("RGBA"))
        rp = cut.get("pupil_r") or 10
        px, py = cut["pupil_at"]
        side = max(14, int(3.2 * rp))
        box = (max(0, px - side), max(0, py - side), min(cut_arr.shape[1], px + side),
               min(cut_arr.shape[0], py + side))
        c1 = Image.fromarray(cut_arr[..., :3]).convert("RGB").crop(box)
        marked = np.asarray(cut_arr[..., :3]).copy()
        if "_sel" in cut:
            marked[cut["_sel"]] = [255, 0, 255]
        c2 = Image.fromarray(marked).convert("RGB").crop(box)
        red = r.get("reduction") or {}
        sc = red.get("factor", 1.0)
        small = Image.fromarray(cut_arr).resize((max(2, int(round(cut_arr.shape[1] / sc))),
                                                 max(2, int(round(cut_arr.shape[0] / sc)))), Image.LANCZOS)
        half = max(9, int(round(rp / sc)) + 6)
        mx, my = int(round(px / sc)), int(round(py / sc))
        c3 = small.convert("RGB").crop((max(0, mx - half), max(0, my - half), min(small.width, mx + half),
                                       min(small.height, my + half)))
        sh = np.asarray(Image.open(os.path.join(REPO, cell["file"])).convert("RGBA"))
        qx, qy = cell["pupil_at"]
        c4 = Image.fromarray(sh[..., :3]).convert("RGB").crop((qx - half, qy - half, qx + half, qy + half))
        A0 = np.zeros(sh.shape[:2], bool)
        A0[:, :r["_cell_w"]] = sh[..., 3][:, :r["_cell_w"]] > 40
        bx = fish_extent(sh[..., :3], A0)
        hm = head_box(sh.shape, A0, bx)
        ys, xs = np.where(hm)
        c5 = Image.fromarray(sh[..., :3][ys.min():ys.max() + 1, xs.min():xs.max() + 1]).convert("RGB")
        skin_key = [k for k in st if k == STAGE_SKIN]
        if skin_key:
            skb = st[skin_key[0]]
            sk = np.asarray(Image.open(os.path.join(REPO, skb["file"])).convert("RGB"))
            sx, sy = skb["pupil_at"]
            ss = max(14, int(3.2 * (skb.get("pupil_r") or 10)))
            c6 = Image.fromarray(sk).convert("RGB").crop((max(0, sx - ss), max(0, sy - ss),
                                                         min(sk.shape[1], sx + ss), min(sk.shape[0], sy + ss)))
        else:
            c6 = Image.new("RGB", (8, 8), (40, 40, 40))
        tiles = [(c1, "1 the file it bakes"), (c2, "2 its ring pixels"), (c3, "3 that at cell scale"),
                 (c4, "4 the shipped cell"), (c5, "5 the shipped head"), (c6, "6 the GLB texture")]
        for i, (im, lab) in enumerate(tiles):
            k = tile / max(1, max(im.size))
            t = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.NEAREST)
            canvas = Image.new("RGB", (tile, tile), (10, 14, 20))
            ox, oy = (tile - t.width) // 2, (tile - t.height) // 2
            canvas.paste(t, (ox, oy))
            d2 = ImageDraw.Draw(canvas)
            if i < 2:
                cx, cy, rad = ox + (px - box[0]) * k, oy + (py - box[1]) * k, max(3.0, rp * k)
            elif i == 2:
                cx = ox + (mx - max(0, mx - half)) * k
                cy = oy + (my - max(0, my - half)) * k
                rad = max(2.0, rp / max(sc, 1.0) * k)
            elif i == 3:
                cx, cy, rad = tile / 2.0, tile / 2.0, max(2.0, (red.get("pupil_native_px", 4) / 2.0) * k)
            elif i == 5 and skin_key:
                cx, cy = tile / 2.0, tile / 2.0
                rad = max(3.0, (st[STAGE_SKIN].get("pupil_r") or 10) * k)
            else:
                cx, cy, rad = tile / 2.0, tile / 2.0, max(2.0, (red.get("pupil_native_px", 4) / 2.0) * k)
            if i != 4:
                d2.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(255, 60, 60), width=2)
                d2.rectangle([cx - 2 * rad, cy - 2 * rad, cx + 2 * rad, cy + 2 * rad], outline=(80, 230, 140),
                             width=2)
            else:
                d2.rectangle([1, 1, canvas.width - 2, canvas.height - 2], outline=(80, 230, 140), width=2)
            d2.text((4, canvas.height - 20), lab, font=fonts["mono"], fill=(150, 190, 230))
            sheet.paste(canvas, (pad + i * (tile + gap), y))
        for n, (kind, text, colour) in enumerate(b["caps"]):
            dr.text((pad, y + tile + 6 + line_h * n), text, font=fonts[kind], fill=colour)
        lines.append("%s - pigment RGB %s read off the bake input's own periocular band, colour spread %s "
                     "(limit %g), so the colour is %s" % (r["stem"], r["pigment_rgb"], fmt(r.get("pigment_spread")),
                                                          PIGMENT_SPREAD_MAX,
                                                          "judgeable" if r.get("colour_judgeable") else "refused"))
        if r.get("colour_refusal"):
            lines.append("   REFUSAL " + r["colour_refusal"])
        for x in r["stages"]:
            lines.append("   %-40s pupil r %s px, luma %s: step %s over the body band (%s against %s), %s over the "
                         "head (%s against %s), %s px of the pigment at the pupil, %s px in the %s px head box, "
                         "%s px anywhere, head/body %s" % (
                             x["stage"], fmt(x.get("pupil_r")), fmt(x.get("pupil_luma")), fmt(x.get("ring_step")),
                             fmt(x.get("ring_luma")), fmt(x.get("body_luma")), fmt(x.get("ring_step_local")),
                             fmt(x.get("ring_luma")), fmt(x.get("head_luma")),
                             fmt(x["ring_colour_px_near_pupil"]), fmt(x["ring_colour_px_in_head"]),
                             fmt(x["head_px"]), fmt(x["ring_colour_px_anywhere"]),
                             fmt((x["head_body"] or {}).get("ratio"))))
            lines.append("      %s" % x["verdict"])
            lines.append("      mask: %s%s" % (x["mask_kind"], "" if x.get("registration") is None
                                               else "; " + x["registration"]))
            if x.get("pupil_basis"):
                lines.append("      " + x["pupil_basis"])
            if x.get("provenance_note"):
                lines.append("      PROVENANCE " + x["provenance_note"])
            if x.get("fish_box"):
                lines.append("      fish box %s" % x["fish_box"])
        if r.get("reduction"):
            lines.append("   reduction x%.1f of the bake input alone: lanczos %d px, box %d px, nearest %d px; a "
                         "marking needs at least %d px, which is detection, not quality"
                         % (r["reduction"]["factor"], r["reduction"]["lanczos"], r["reduction"]["box"],
                            r["reduction"]["nearest"], r["reduction"]["reads_needs_px"]))
            for x in r["survival_sweep"]:
                lines.append("   pigment painted over %3d%% of the annulus (%d px of %d): %d px of it left at "
                             "sprite scale, %s the %d px detection floor" % (
                                 int(100 * x["coverage"]), x["painted_px"], x["band_px"], x["px_at_sprite"],
                                 "clears" if x["survives"] else "under", SURVIVAL_MIN_PX))
        else:
            lines.append("   reduction and paint sweep refused: no single colour names this fish's marking")
        lines.append("")
        y += row_h
    for r in rows:
        if not r.get("stages"):
            lines.append("%s: %s" % (r["stem"], r.get("error") or "no reading"))
            lines.append("")
    open(path_txt, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    sheet.save(path_png)
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--panel", action="store_true")
    ap.add_argument("--species", default=None)
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    rows = [trace(s) for s in ([args.species] if args.species else sorted(CUT_EYE))]
    if args.panel:
        os.makedirs(OUT_DIR, exist_ok=True)
        for line in panel(rows, os.path.join(OUT_DIR, "ring_trace.png"), os.path.join(OUT_DIR, "ring_trace.txt")):
            print(line)
        print("wrote %s" % os.path.join(OUT_DIR, "ring_trace.png"))
        return 0
    clean = []
    for r in rows:
        rr = {k: v for k, v in r.items() if not k.startswith("_")}
        rr["stages"] = [{k: v for k, v in st.items() if not k.startswith("_")} for st in (r.get("stages") or [])]
        clean.append(rr)
    print(json.dumps(clean, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
