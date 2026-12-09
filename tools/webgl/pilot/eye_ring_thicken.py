#!/usr/bin/env python3
"""eye_ring_thicken.py - paint the approved periocular-ring spec into a CANDIDATE keyed cutout (V-61 A).

WHAT THE HUMAN SIGNED (2026-12-05 queue walk, hub V-61 = A): "thicken the ring in the keyed cutout at the
measured spec and re-bake, garibaldi first". The keyed cutout is `tools/fish-photo/cut/<stem>.png`.

WHAT "THE MEASURED SPEC" IS. `eye_ring_source_trace.py` measured survival by COVERING an annulus around the pupil
and reducing, and its own note records why coverage and not width: "a width sweep was tried first and bounded
nothing: even a 0.22 native px solid band survived, because the real periocular ring is not thin, it is a broken
highlight". The annulus is `rp < Chebyshev(d) <= 2rp` about the named eye point, and coverage 1.0 - the whole band -
left 22 px of pigment at sprite scale where the shipped frame keeps single digits. Coverage 1.0 is therefore the
approved spec, and `--selftest` refuses to pass unless it reproduces that 22 from the instrument that produced it:
an instrument that cannot repeat the number the human decided on is measuring something else.

READ THIS BEFORE TRUSTING A CANDIDATE (measured 2026-12-05, the reason this file is not simply a bake recipe):
the shipped garibaldi sheet is NOT a bake of the tracked-repository cutout. `tools/fish-photo/cut/` is
gitignored (0 tracked files), and a fresh 12-frame bake of the local cutout matches the shipped sheet on 0 of 12
cells, differs by ~100 opaque px of silhouette, and is far darker at either grade setting (mean rgb on the fish
64.5 at `--grade 0.0` and 73.7 at the default, against 94.4 shipped). So re-baking a painted cutout does not
"thicken the ring in the shipped art" - it replaces the shipped fish with a different fish. `--baked` exists to
show exactly that, and the control row (an UNPAINTED bake) is the tile that proves it.

CANDIDATE, NOT ART. Nothing tracked is written here: painted cutouts land in gitignored `tmp/v61/cut/<mode>/` and
bakes in `tmp/v61/`, and the bake carries `--no-provenance`, so the shipped sheet, `bake_provenance.json` and the
manifest keep their bytes until the separate promotion word.

TWO PAINTS, BECAUSE ONE IS A SPEC AND ONE MIGHT BE ART:
  coverage  the flat annulus the measurement was made with. Exactly reproducible, and it is what "22 px" means.
            Look at the panel before believing it is usable: painted flat it is a square donut over the eye.
  dilate    the fish's OWN ring pixels grown outward, keeping their colour variance. Reaches the spec by growing
            the marking rather than covering the band; needs `--sweep` to find the growth that clears it.
Both are measured on the cutout (`--mode`) and on the bytes that would ship (`--baked`).

Usage:
    .venv/bin/python tools/webgl/pilot/eye_ring_thicken.py --selftest
    .venv/bin/python tools/webgl/pilot/eye_ring_thicken.py --sweep
    .venv/bin/python tools/webgl/pilot/eye_ring_thicken.py --mode coverage
    .venv/bin/python tools/webgl/pilot/eye_ring_thicken.py --mode dilate --dilate-px 10
    .venv/bin/python tools/webgl/pilot/eye_ring_thicken.py --baked tmp/v61/g0/control/garibaldi_damselfish_r.png
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import maximum_filter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import eye_ring_source_trace as tr  # noqa: E402  the instrument the signed spec was measured with

CAND_CUT_DIR = os.path.join(REPO, "tmp", "v61", "cut")
PANEL_DIR = os.path.join(REPO, "tools", "webgl", "shots", "V61")
APPROVED_FULL_BAND_PX = 22      # the trace's coverage-1.0 result: the number quoted in the signed verdict
CELL_PX = 110                   # a swim sheet is 12 cells of this width for the species this measures
import panel_font  # noqa: E402  one legible font resolver; raises instead of drawing unreadably
FT = panel_font.load(panel_font.MONO, 16, "ring thicken body")
FT_SMALL = panel_font.load(panel_font.MONO, 13, "ring thicken small")
# Which bake is which, in words a human reads on the panel. Keyed by the bake's directory name, because that is
# how candidate bakes are laid out (tmp/v61/g0/<mode>), so a new bake needs one row here.
BAKED_LABELS = {"control": "UNPAINTED cutout, baked here (the control)",
                "coverage": "the signed flat-band paint",
                "dilate": "the fish's own ring, grown 10 px"}


def prepare(stem):
    """The trace's reading of this species, plus the bake input and the named eye point.

    Refusals are explicit, never silent: `error` means the instrument could not measure the species at all, and
    `colour_refusal` means the band is not one colour, which is the case the fleet rule says must not be judged
    by a colour probe at any threshold.
    """
    geo = tr.trace(stem)
    if geo.get("error"):
        raise SystemExit("%s: the trace could not measure this species: %s" % (stem, geo["error"]))
    if geo.get("colour_refusal"):
        raise SystemExit("%s is colour-refused by the trace: %s" % (stem, geo["colour_refusal"]))
    if stem not in tr.CUT_EYE:
        raise SystemExit("%s: no eye point is named for this species in the bake input" % stem)
    cut = np.asarray(Image.open(cut_path(stem)).convert("RGBA")).astype(float)
    return geo, cut, tr.CUT_EYE[stem]


def cut_path(stem):
    return os.path.join(REPO, tr.CUT_PATH % stem)


def scale_of(geo):
    """The exact bake-input-to-sprite ratio the signed sweep reduced with.

    Two derived candidates were measured and both are wrong. `reduction.factor` is rounded to 0.1; inverting it
    halved the reduction and scored 90 px against a signed 22. Deriving the scale from `pupil_native_px / (2 rp)`
    is closer but still guesses through a 2-decimal rounding, and the leftover slop scored 25. Only the
    instrument's own float reproduces the number the human decided on, which is why `reduction.scale` exists.
    """
    scale = geo["reduction"].get("scale")
    if scale is None:
        raise SystemExit("the trace reported no exact `reduction.scale`; re-run it, do not derive one")
    return scale


def ring_radius(geo, stem):
    """The pupil radius, in bake-input pixels, that the signed sweep painted its band at.

    Taken from the instrument's own stage-2 `pupil_r` rather than derived, for the same reason as scale_of. The
    reported band area is then a CROSS-CHECK that this script paints exactly the measured band: `rp <
    Chebyshev(d) <= 2rp` about one point is (4rp+1)^2 - (2rp+1)^2 = 12rp^2 + 4rp pixels. A first cut solved
    3rp^2 + 2rp instead and took rp = 30 from a 2,760 px band, i.e. it painted a ring at twice the signed radius -
    the kind of error a selftest exists to catch, and did.
    """
    stage_cut = next(s for s in geo["stages"] if s["stage"] == tr.STAGE_CUT)
    rp = stage_cut.get("pupil_r")
    if not rp:
        raise SystemExit("%s: the trace named no pupil radius in the bake input" % stem)
    band_px = geo["survival_sweep"][0]["band_px"]
    if 12 * rp * rp + 4 * rp != band_px:
        raise SystemExit("%s: rp %d does not paint the measured band (%d px, expected %d)"
                         % (stem, rp, band_px, 12 * rp * rp + 4 * rp))
    return rp


def annulus(shape, pt, rp):
    """The band the spec is defined on: rp < Chebyshev distance to the eye point <= 2rp."""
    yy, xx = np.ogrid[0:shape[0], 0:shape[1]]
    d = np.maximum(np.abs(yy - pt[1]), np.abs(xx - pt[0]))
    return (d > rp) & (d <= 2.0 * rp)


def pupil_shield(shape, pt, rp):
    """Where paint may go: everywhere except the pupil disc.

    `rp` is the trace's `pupil_r`, a measurement of the dark disc itself, so `d <= rp` is the pupil and is
    untouchable. Outward there is no limit, because a thicker ring grows into the tissue around the eye.
    """
    yy, xx = np.ogrid[0:shape[0], 0:shape[1]]
    return np.maximum(np.abs(yy - pt[1]), np.abs(xx - pt[0])) > rp


def reduce_and_count(rgb, pt, query, scale, box=6):
    """Reduce a bake input to sprite scale and count pigment near the pupil: the sweep's own yardstick."""
    px, py = pt
    small = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize(
        (max(2, int(round(rgb.shape[1] * scale))), max(2, int(round(rgb.shape[0] * scale)))), Image.LANCZOS)
    b = np.asarray(small)[..., :3].astype(float)
    mx, my = int(round(px * scale)), int(round(py * scale))
    return int(tr.count_colour(b, np.ones(b.shape[:2], bool), query,
                               box=(mx - box, my - box, mx + box, my + box)).sum())


def paint_coverage(rgb, band, query):
    """The spec itself: every pixel of the measured band, one flat colour."""
    out = rgb.copy()
    out[band] = np.asarray(query, float)
    return out


def pigment_mask(rgb, query, spread, region):
    """The fish's own ring pixels: colour within the measured spread of the median ring colour.

    The metric is the instrument's, not a fresh one. `pigment_spread` is the median 3-channel ABS-SUM deviation of
    the band (`dev = abs(cols - med).sum(1)` in the trace), so the seed is taken with `count_colour` at tol equal to
    that spread. A Euclidean radius would silently admit pixels ~1.7x further from the ring colour than what the
    trace calls "one colour", and the dilated paint would be built from pigment the instrument never counted.
    """
    return tr.count_colour(rgb, region, list(map(float, query)), tol=spread)


def paint_dilate(rgb, seed, iters, allowed):
    """Thicken the fish's OWN ring pigment outward by `iters` px, keeping every colour it already had.

    Growth is a Chebyshev maximum filter over the seed. Two rules make it safe:
      * `allowed` keeps paint out of the pupil - a thick ring that half-covers the pupil is a worse fish than an
        eyeless one;
      * every new pixel copies the colour of its nearest SEED pixel, never a flat query colour, so the thickened
        ring keeps the band's own variance instead of a hue nobody measured.
    """
    have = seed & allowed
    ys, xs = np.where(have)
    if not len(ys):
        raise SystemExit("no ring pigment to dilate: this source has no marking to thicken")
    src = rgb[ys, xs]
    painted = rgb.copy()
    grow = have.astype(float)
    added = 0
    for _ in range(iters):
        grown = (maximum_filter(grow, size=3, mode="nearest") > 0) & allowed
        newly = grown & ~have
        if not newly.any():
            break
        ny, nx = np.where(newly)
        d2 = (ny[:, None] - ys[None, :]) ** 2 + (nx[:, None] - xs[None, :]) ** 2
        painted[ny, nx] = src[np.argmin(d2, axis=1)]
        added += len(ny)
        have = grown
        grow = have.astype(float)
    return painted, added


def candidate(stem, mode, dilate_px=3):
    """Write one painted cutout plus its before/after panel, and report what the paint scored."""
    geo, cut, pt = prepare(stem)
    query = geo["pigment_rgb"]
    rp = ring_radius(geo, stem)
    scale = scale_of(geo)
    band = annulus(cut.shape, pt, rp)
    before = reduce_and_count(cut[..., :3], pt, query, scale)
    if mode == "coverage":
        painted = paint_coverage(cut[..., :3], band, query)
        touched = int(band.sum())
    else:
        seed = pigment_mask(cut[..., :3], query, geo["pigment_spread"], band)
        painted, touched = paint_dilate(cut[..., :3], seed, dilate_px, pupil_shield(cut.shape, pt, rp))
    after = reduce_and_count(painted, pt, query, scale)
    out = cut.copy()
    out[..., :3] = painted
    cand_dir = os.path.join(CAND_CUT_DIR, mode)
    os.makedirs(cand_dir, exist_ok=True)
    # named <stem>.png because that is the path swim.py builds from its species table; a suffixed name would be
    # ignored, and the bake would silently re-render the shipped cutout and look like a pass.
    cand = os.path.join(cand_dir, "%s.png" % stem)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(cand)
    label = ("%d px growth of the fish's own ring" % dilate_px) if mode == "dilate" else "the signed spec, flat band"
    panel = write_cutout_panel(cut, out, pt, rp, stem, label, before, after)
    return {"species": stem, "mode": mode, "dilate_px": dilate_px if mode == "dilate" else 0,
            "eye_point_bake_input": list(pt), "pupil_rp_px": rp, "annulus_px": int(band.sum()),
            "pigment_rgb": [int(v) for v in query], "pigment_spread": geo["pigment_spread"],
            "painted_px": touched, "reduction_factor": geo["reduction"]["factor"], "reduction_scale": scale,
            "px_at_sprite_before": before, "px_at_sprite_after": after,
            "approved_full_band_px": APPROVED_FULL_BAND_PX,
            "candidate_cutout": os.path.relpath(cand, REPO), "panel": os.path.relpath(panel, REPO)}


def sweep(stem, dilate_px=(1, 2, 3, 4, 6, 8, 10, 12, 16, 20)):
    """What each growth step costs and buys, writing nothing. This table sets the art spec.

    `coverage` has no thickness knob - it is the signed measurement - so the sweep varies only the
    pigment-preserving paint, which is the one that has to reach the signed survival number while still looking
    like a fish.
    """
    geo, cut, pt = prepare(stem)
    query = geo["pigment_rgb"]
    rp = ring_radius(geo, stem)
    scale = scale_of(geo)
    band = annulus(cut.shape, pt, rp)
    seed = pigment_mask(cut[..., :3], query, geo["pigment_spread"], band)
    base = reduce_and_count(cut[..., :3], pt, query, scale)
    rows = [{"growth_px": 0, "painted_px": 0, "px_at_sprite": base, "meets_spec": base >= APPROVED_FULL_BAND_PX}]
    for k in dilate_px:
        painted, touched = paint_dilate(cut[..., :3], seed.copy(), k, pupil_shield(cut.shape, pt, rp))
        got = reduce_and_count(painted, pt, query, scale)
        rows.append({"growth_px": k, "painted_px": touched, "px_at_sprite": got,
                     "meets_spec": got >= APPROVED_FULL_BAND_PX})
    return {"species": stem, "pupil_rp_px": rp, "seed_px": int(seed.sum()), "band_px": int(band.sum()),
            "approved_full_band_px": APPROVED_FULL_BAND_PX, "curve": rows}


def baked(stem, sheets, panel=None):
    """Ask the SHIPPED-SHEET question of one or more baked sheets, with the trace's own stage yardstick.

    `reduce_and_count` predicts survival from a Lanczos resize of the cutout, and that is only a prediction: the
    real bake warps the fish per frame and grades the colour, either of which can move the pigment out of the ring
    colour. This measures the bytes that would ship, using `stage()` - the same call that produced the "2 of 353
    pixels" figure in the verdict the human signed - on cell 0 of a 12-frame swim sheet, which is what the
    shipping sheets are.
    """
    geo, _cut, _pt = prepare(stem)
    query = list(map(float, geo["pigment_rgb"]))
    out = []
    for label, path in sheets:
        arr = np.asarray(Image.open(path).convert("RGBA"))
        cw = arr.shape[1] // 12
        if cw != CELL_PX:
            raise SystemExit("%s: a %d px cell, expected %d - this measures cell 0 of a 12-frame swim sheet"
                             % (path, cw, CELL_PX))
        a_cell = np.zeros(arr.shape[:2], bool)
        a_cell[:, :cw] = arr[..., 3][:, :cw] > 40
        st = tr.stage("cell 0", os.path.relpath(path, REPO), arr, a_cell, tr.SHEET_EYE[stem], query,
                      tr.fish_extent(arr[..., :3], a_cell))
        out.append({"sheet": label, "file": os.path.relpath(path, REPO), "species": stem,
                    "ring_px_near_pupil": st["ring_colour_px_near_pupil"],
                    "ring_px_in_head": st["ring_colour_px_in_head"],
                    "ring_px_anywhere": st["ring_colour_px_anywhere"],
                    "pupil_r": st["pupil_r"], "ring_step": st["ring_step"]})
    if panel:
        write_baked_panel(out, panel)
    return {"species": stem, "sheets": out}


def write_cutout_panel(cut_before, cut_after, pt, rp, stem, label, base, after):
    """The eye before and after, from the bytes this script wrote - never redrawn.

    A real font, not the 6-pixel bitmap default: the first panel glued its own captions ("BAKE INPUTas shipped",
    "piga tsprite") and was unreadable. That is the same fault class hub_text_integrity law 1 convicts in the
    hub's prose, and evidence a human cannot read is not evidence.
    """
    x, y = pt
    w = int(3.2 * rp)                      # the band is a known size now; no guessed constant in the crop
    box = (max(0, x - w), max(0, y - w), min(cut_before.shape[1], x + w), min(cut_before.shape[0], y + w))
    tiles = []
    for src, title, colr in ((cut_before, "the bake input as shipped", (226, 232, 240, 255)),
                             (cut_after, label, (126, 231, 135, 255))):
        tile = Image.fromarray(np.clip(src, 0, 255).astype(np.uint8)).crop(box)
        tile = tile.resize((4 * tile.width, 4 * tile.height), Image.NEAREST)
        tiles.append((tile, title, colr))
    a, b = tiles
    head, foot = 46, 26
    sheet = Image.new("RGBA", (a[0].width + b[0].width + 24, head + max(a[0].height, b[0].height) + foot),
                      (24, 32, 40, 255))
    sheet.paste(a[0], (8, head), a[0])
    sheet.paste(b[0], (a[0].width + 16, head), b[0])
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), "%s - %s" % (stem, a[1]), fill=a[2], font=FT)
    d.text((8, 27), "%d pigment px at sprite" % base, fill=(150, 163, 178, 255), font=FT_SMALL)
    d.text((a[0].width + 16, 6), b[1], fill=b[2], font=FT)
    d.text((a[0].width + 16, 27), "%d px at sprite (signed spec: %d)" % (after, APPROVED_FULL_BAND_PX),
           fill=(150, 163, 178, 255), font=FT_SMALL)
    d.text((8, head + max(a[0].height, b[0].height) + 7),
           "count = the trace's own yardstick: pixels of ring colour within 6 px of the mapped pupil",
           fill=(120, 133, 150, 255), font=FT_SMALL)
    os.makedirs(PANEL_DIR, exist_ok=True)
    return os.path.join(PANEL_DIR, "thicken_%s.png" % ("dilate" if "growth" in label else "coverage"))


def write_baked_panel(rows, dest):
    """Cell 0 of each measured sheet at tank scale and at eye zoom, with the numbers that were measured.

    Both scales answer different questions: at 3x the fish is about the size the television shows, which is the
    only place a painted artefact can be judged as it will actually be seen; the zoom is where the ring itself can
    be read. Row spacing is computed from the tiles, not guessed - the first panel overran its own captions and
    dropped the head crops on top of the next row's text.
    """
    tiles = []
    for row in rows:
        arr = np.asarray(Image.open(os.path.join(REPO, row["file"])).convert("RGBA"))
        cell = arr[:, :CELL_PX]
        whole = Image.fromarray(cell).resize((3 * CELL_PX, 3 * cell.shape[0]), Image.NEAREST)
        x, y = tr.SHEET_EYE[row["species"]]
        w = 11
        head = Image.fromarray(cell).crop((max(0, x - w), max(0, y - w), x + w, y + w))
        head = head.resize((6 * head.width, 6 * head.height), Image.NEAREST)
        tiles.append((row, whole, head))
    caption, sub_h, gap = 26, 22, 20
    tall = max(max(w0.height for _, w0, _ in tiles), max(h0.height for _, _, h0 in tiles))
    row_h = caption + tall + sub_h + gap
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    row_texts = ["%s - %s ring px near the pupil, %s in the head, ring step %s vs the body band"
                 % (row["sheet"], row["ring_px_near_pupil"], row["ring_px_in_head"], row["ring_step"])
                 for row, _, _ in tiles]
    tile_wide = max(w0.width + 40 + h0.width for _, w0, h0 in tiles)
    # width = whatever is wider, the tiles or the longest measured caption
    wide = 8 + max(tile_wide, int(max(probe.textlength(s, font=FT) for s in row_texts))) + 8
    sheet = Image.new("RGBA", (wide, 8 + row_h * len(tiles)), (24, 32, 40, 255))
    d = ImageDraw.Draw(sheet)
    for i, (row, whole, head) in enumerate(tiles):
        oy = 8 + i * row_h
        d.text((8, oy), "%s - %s ring px near the pupil, %s in the head, ring step %s vs the body band"
               % (row["sheet"], row["ring_px_near_pupil"], row["ring_px_in_head"], row["ring_step"]),
               fill=(226, 232, 240, 255), font=FT)
        sheet.paste(whole, (8, oy + caption), whole)
        hx = 8 + whole.width + 40
        sheet.paste(head, (hx, oy + caption), head)
        fy = oy + caption + tall + 4
        d.text((8, fy), "cell 0 at 3x (tank size)", fill=(120, 133, 150, 255), font=FT_SMALL)
        d.text((hx, fy), "the eye at 6x", fill=(120, 133, 150, 255), font=FT_SMALL)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    sheet.save(dest)
    return dest


def selftest():
    """Prove the painter reproduces the signed number, and that it cannot be fooled.

    The risk here is not crashing: it is shipping a candidate whose "22" means something other than the 22 the
    human read. Control 1 asks the instrument to repeat its own published figure. Control 2 demands that this
    file's yardstick agrees with the instrument's, pixel for pixel, so the two cannot drift apart later. The plants
    are the two ways a bad paint could look like a good one: too thin to be the spec, or painted somewhere else.
    """
    bad = 0
    stem = "garibaldi_damselfish"
    geo, cut, pt = prepare(stem)
    query = geo["pigment_rgb"]
    rp = ring_radius(geo, stem)
    scale = scale_of(geo)
    band = annulus(cut.shape, pt, rp)
    base = reduce_and_count(cut[..., :3], pt, query, scale)

    ref = tr._sweep(cut[..., :3], pt, rp, query, scale, fractions=(1.0,))[0]["px_at_sprite"]
    print("  CONTROL the trace repeats its own signed number   -> %d px (signed %d): %s"
          % (ref, APPROVED_FULL_BAND_PX, "match" if ref == APPROVED_FULL_BAND_PX
             else "DRIFT - the instrument moved, re-read it"))
    bad += 0 if ref == APPROVED_FULL_BAND_PX else 1

    got = reduce_and_count(paint_coverage(cut[..., :3], band, query), pt, query, scale)
    print("  CONTROL this painter scores the same paint        -> %d px vs the trace's %d: %s"
          % (got, ref, "agree" if got == ref else "DISAGREE - two rulers, one verdict"))
    bad += 0 if got == ref else 1

    yy, xx = np.ogrid[0:cut.shape[0], 0:cut.shape[1]]
    d = np.maximum(np.abs(yy - pt[1]), np.abs(xx - pt[0]))
    thin = reduce_and_count(paint_coverage(cut[..., :3], band & (d <= 1.15 * rp), query), pt, query, scale)
    print("  PLANTED a band 15%% wide, claimed as the spec      -> %d px: %s"
          % (thin, "scores under the spec, so the claim fails" if thin < got
             else "MISSED - a thin band scored the fat one"))
    bad += 0 if thin < got else 1

    far = reduce_and_count(paint_coverage(cut[..., :3], annulus(cut.shape, (pt[0] + 12 * rp, pt[1]), rp), query),
                           pt, query, scale)
    print("  PLANTED the same paint 12 pupil-radii off the eye -> %d px: %s"
          % (far, "does not score: the count follows the eye, not the pigment" if far <= base + 1
             else "FALSE POSITIVE - paint anywhere would do"))
    bad += 0 if far <= base + 1 else 1

    print("eye-ring-thicken selftest: %s" % ("PASS" if not bad else "FAIL (%d)" % bad))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--species", default="garibaldi_damselfish")
    ap.add_argument("--mode", choices=("coverage", "dilate"), default="coverage")
    ap.add_argument("--dilate-px", type=int, default=3)
    ap.add_argument("--sweep", action="store_true", help="report the growth curve, write nothing")
    ap.add_argument("--baked", nargs="*", default=None, metavar="PNG",
                    help="measure baked sheets against the shipped one, with the trace's stage yardstick")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.baked is not None:
        rows = [("the SHIPPED sheet", os.path.join(REPO, tr.SHEET_PATH % a.species))]
        for pth in a.baked:
            key = os.path.basename(os.path.dirname(os.path.abspath(pth)))
            rows.append((BAKED_LABELS.get(key, key), pth))
        panel = os.path.join(PANEL_DIR, "baked_cells.png")
        print(json.dumps(baked(a.species, rows, panel), indent=2))
        print("panel: %s" % os.path.relpath(panel, REPO), file=sys.stderr)
        return
    if a.sweep:
        print(json.dumps(sweep(a.species), indent=2))
        return
    print(json.dumps(candidate(a.species, a.mode, a.dilate_px), indent=2))


if __name__ == "__main__":
    main()
