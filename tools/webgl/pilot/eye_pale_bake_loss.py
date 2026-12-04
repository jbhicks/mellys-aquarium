#!/usr/bin/env python3
"""Does the eye survive the bake? Count pupil-like discs in the SOURCE RENDER vs the SHIPPED frame.

WHY. VERIFY-53 asked a person where the eye is on the four palest fish. The answer came back as a
different question: on three of them there is no eye to point at, because the artwork lost it. That is
an art defect, not an instrument gap, so it has to be measured as one: same probe, both ends of the
pipeline, one number per side.

WHAT COUNTS AS A PUPIL. The anatomy the eye rule already trusts, applied to a whole frame instead of to a
nominated point: a compact dark blob (alpha-opaque, luma under 45% of the reference mean, filling at least
half of its own bounding box, no side longer than the scale's bound) with a ring 1 to 3 blob-radii out that
reads 30 luma brighter than the blob. A stripe fails the shape test; a bare hole in the silhouette fails
the bright-ring test. The bound is per-scale on purpose - the shipped frame is measured at 6x native and a
photograph is at its own resolution, so one fixed pixel limit would only ever fit one of them.

CONTROLS (--selftest). A blank pale frame must count zero. A planted synthetic eye - a dark disc on a pale
face - must count one, at the point it was planted. A planted STRIPE of the same area and the same darkness
must count zero, which is the exact confusion this probe has to survive. And a dark patch at the edge of
the silhouette, where there is nothing behind the fish, must count zero.

Report-only: nothing here gates anything, and no fleet verdict is taken from these counts alone. A count
of zero on the source side too would mean the probe is the problem, not the fish, and says so in the text.

Usage:  .venv/bin/python tools/webgl/pilot/eye_pale_bake_loss.py [--selftest] [--species STEM]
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
SRC_DIR = os.path.join(REPO, "tools", "fish-photo", "src")
PAL = ("humuhumu", "hawaiian_sergeant", "convict_tang", "yellow_tang")
MIN_PX, MIN_FILL, DARK_FRAC, RING_GAIN = 4, 0.5, 0.45, 30.0
SIDE_FRAME, SIDE_PHOTO = 14, 90      # per-scale bounds on the long side of the blob
OUT_DIR = os.path.join(REPO, "tools", "webgl", "shots", "EYE-BAKE")

# The point a person sees as the pupil in the source render. NAMED BY THE ORCHESTRATOR looking at
# a crop on 2026-12-04, NOT human-verified: they exist so the photo side of the panel measures the same
# feature every run, and a correction from the human replaces them the same way V-53's anchors will.
PHOTO_EYE = {"humuhumu": (811, 327), "hawaiian_sergeant": (808, 532),
             "convict_tang": (897, 372), "yellow_tang": (849, 382)}


def luma_m(arr):
    """(luma, opaque mask) from an RGBA array. Opaque means alpha > 127, the law's own convention."""
    return arr[..., :3].astype(float) @ [0.2126, 0.7152, 0.0722], arr[..., 3] > 127


def pupil_like(L, M, head_ref=None, max_side=SIDE_FRAME):
    """Every pupil-like disc in the image: mean luma, centre, bbox, px, ring luma, ring gain."""
    ref = float(np.median(L[M])) if head_ref is None else head_ref
    dark = M & (L < DARK_FRAC * ref)
    lab, n = ndimage.label(dark)
    cap = max_side ** 2                            # a solid square of the longest allowed side
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if not (MIN_PX <= len(ys) <= cap):
            continue
        h, w = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
        if max(h, w) > max_side or len(ys) / float(h * w) < MIN_FILL:
            continue
        cy, cx = int(round(ys.mean())), int(round(xs.mean()))
        r = max(2, int(round(max(h, w) / 2.0)))
        y0, y1 = max(0, cy - 2 * r), min(L.shape[0], cy + 2 * r + 1)
        x0, x1 = max(0, cx - 2 * r), min(L.shape[1], cx + 2 * r + 1)
        yy, xx = np.ogrid[y0:y1, x0:x1]
        d = np.maximum(np.abs(yy - cy), np.abs(xx - cx))
        sub_m = M[y0:y1, x0:x1]
        ann = sub_m & (d > r) & (d <= 2 * r)
        if ann.sum() < 6:
            continue
        # a pupil is ENCLOSED by skin, so every cardinal direction has to have skin in the band. A dark
        # patch at the top or the side of the silhouette has bare background on one side, and that is the
        # one false positive this probe must not have. Rays, not quadrants: a Chebyshev ring's "corner"
        # reaches sideways, so quadrants can be satisfied without any skin above the blob at all.
        rays = []
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            got = 0
            for t in range(r + 1, 3 * r + 1):
                ry, rx = cy + dy * t, cx + dx * t
                if 0 <= ry < M.shape[0] and 0 <= rx < M.shape[1] and M[ry, rx]:
                    got += 1
            rays.append(got)
        if min(rays) < 2:
            continue
        mean = float(L[ys, xs].mean())
        ring = float(L[y0:y1, x0:x1][ann].mean())
        if ring - mean < RING_GAIN:
            continue
        out.append({"luma": round(mean, 1), "at": [cx, cy], "bbox": [w, h], "px": int(len(ys)),
                    "ring": round(ring, 1), "gain": round(ring - mean, 1)})
    out.sort(key=lambda d: d["luma"])
    return out


def shipped_frame(stem):
    """The judged head-on cell at the scale the law measures, from the artifact the gate published."""
    spec = importlib.util.spec_from_file_location("pk", os.path.join(HERE, "eye_pale_anchor_picker.py"))
    pk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pk)
    art = json.load(open(pk.SRC_JSON, encoding="utf-8"))
    up, cells = pk.probe_constants()
    row = [r for r in art["species"] if r["stem"] == stem]
    if not row:
        raise SystemExit("%s is not in the gate artifact" % stem)
    hoc = art["head_on_cell"]
    frames = [f for f in row[0]["frames"] if f.get("cell") == hoc]
    if not frames:
        raise SystemExit("%s has no judged frame %d in the artifact" % (stem, hoc))
    big = np.asarray(pk.frame_image(row[0]["sheet"], hoc, cells, up))
    return big, frames[0], hoc, row[0]["sheet"]


def source_photo(stem):
    p = os.path.join(SRC_DIR, "%s.jpg" % stem)
    if not os.path.exists(p):
        return None, p
    return np.asarray(Image.open(p).convert("RGBA")), p


def blob_at(arr, pt, ref_frac=DARK_FRAC):
    """The dark blob that contains a named point: (bbox, mean luma, ring luma). The photo's own pupil."""
    L, M = luma_m(arr)
    ref = float(np.median(L[M]))
    lab, n = ndimage.label(M & (L < ref_frac * ref))
    i = lab[int(pt[1]), int(pt[0])]
    if i == 0:
        return None
    ys, xs = np.where(lab == i)
    cy, cx = int(round(ys.mean())), int(round(xs.mean()))
    r = max(2, int(round(max(ys.max() - ys.min(), xs.max() - xs.min()) / 2.0)))
    y0, y1 = max(0, cy - 3 * r), min(L.shape[0], cy + 3 * r + 1)
    x0, x1 = max(0, cx - 3 * r), min(L.shape[1], cx + 3 * r + 1)
    yy, xx = np.ogrid[y0:y1, x0:x1]
    d = np.maximum(np.abs(yy - cy), np.abs(xx - cx))
    ann = M[y0:y1, x0:x1] & (d > r) & (d <= 3 * r)
    ring = float(L[y0:y1, x0:x1][ann].mean()) if ann.sum() else float("nan")
    return {"bbox": [xs.max() - xs.min() + 1, ys.max() - ys.min() + 1], "at": [cx, cy],
            "luma": round(float(L[ys, xs].mean()), 1), "ring": round(ring, 1), "px": int(len(ys))}


def fish_height(arr):
    """The animal's own height in a magenta-background source photograph."""
    im = arr[..., :3].astype(int)
    bg = (np.abs(im[..., 0] - 205) < 45) & (np.abs(im[..., 1] - 40) < 60) & (np.abs(im[..., 2] - 120) < 60)
    ys, xs = np.where(~bg)
    return int(ys.max() - ys.min() + 1), int(xs.max() - xs.min() + 1), (xs.min(), ys.min(), xs.max(), ys.max())


def resolution_table():
    """How big the eye IS, against how big the frame could draw it. The arithmetic under the counts."""
    rows = []
    for stem in PAL:
        arr, rec, hoc, sheet = shipped_frame(stem)
        photo, ppath = source_photo(stem)
        if photo is None or stem not in PHOTO_EYE:
            continue
        pup = blob_at(photo, PHOTO_EYE[stem])
        fh, fw, bbox = fish_height(photo)
        nat_w, nat_h = rec["content_native"]
        dia = max(pup["bbox"])
        want = dia / float(fh) * nat_h                       # same proportion, sprite's own height
        rows.append({"stem": stem, "photo_pupil": pup, "photo_h": fh, "photo_w": fw, "photo_bbox": bbox,
                     "cell_native": [nat_w, nat_h], "want_px": round(want, 2), "cell": hoc, "sheet": sheet})
    return rows


def zoom_tile(arr, cx, cy, half, out_w, out_h, rings=(), resample=Image.LANCZOS):
    """A square crop centred on (cx, cy), scaled to the tile, with rings of TRUE radius drawn on it.

    The rings are drawn in crop space before the paste. Drawing them after the paste is how the first version
    of this panel put every marker 80 px below the eye it was meant to be marking.
    """
    im = Image.fromarray(arr[..., :3].astype(np.uint8))
    box = (max(0, cx - half), max(0, cy - half), min(im.width, cx + half), min(im.height, cy + half))
    crop = im.crop(box)
    side = min(crop.width, crop.height)
    crop = crop.crop(((crop.width - side) // 2, (crop.height - side) // 2,
                      (crop.width + side) // 2, (crop.height + side) // 2))
    crop = crop.resize((out_w, out_h), resample)
    d = ImageDraw.Draw(crop)
    k = out_w / float(side)
    for rr, col in rings:
        d.ellipse([out_w / 2.0 - rr * k, out_h / 2.0 - rr * k, out_w / 2.0 + rr * k, out_h / 2.0 + rr * k],
                  outline=col, width=3)
    return crop


CAPTION_A = ("real pupil 00x00 photo px | that eye = 0.00 native px | rule disc r=00 = 0.00 native px")
CAPTION_B = ("rule band spans 0.00 to 0.00 native px (r<db<=2r); cell is 000x000 native")
CAPTION_C = ("eye radius 0.00 native px vs band 0.00 to 0.00: the band lands INSIDE the eye")


def panel(path_png, path_txt):
    """One row per fish: the named pupil in the source, then the shipped frame the law judges."""
    import panel_font
    head, body, mono = (panel_font.load(panel_font.SANS_BOLD, 25, "heading"),
                        panel_font.load(panel_font.SANS, 18, "body"),
                        panel_font.load(panel_font.MONO, 15, "legend"))
    rows = resolution_table()
    tile, pad, gap, cap = 380, 26, 48, 124
    lead = ["Left: the pupil named in the source render, at the render's own scale. The green ring is",
            "the real eye. Right: the shipped head-on frame at the 6x scale the rule works at. There the red",
            "ring is the rule's own measuring disc and the green ring is that same real eye at sprite size.",
            "Green outside red means the rule is sampling skin around the eye, not the eye."]
    # Measure before choosing the width: a fixed canvas clipped the first build's header and both captions.
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    W_text = int(probe.textlength("THE EYE IS SMALLER THAN THE PIXEL THAT MEASURES IT", font=head))
    W_text = max(W_text, max(int(probe.textlength(t, font=body)) for t in lead))
    W_text = max(W_text, int(probe.textlength(CAPTION_A, font=mono)),
                 int(probe.textlength(CAPTION_B, font=mono)),
                 int(probe.textlength(CAPTION_C, font=mono)))
    W = max(pad + 2 * tile + gap + pad, W_text + 2 * pad)
    H = 200 + len(rows) * (tile + cap + pad) + pad
    sheet = Image.new("RGB", (W, H), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 26), "THE EYE IS SMALLER THAN THE PIXEL THAT MEASURES IT", font=head, fill=(255, 226, 138))
    for n, line in enumerate([
            "Left: the pupil named in the source render, at the render's own scale. The green ring is",
            "the real eye. Right: the shipped head-on frame at the 6x scale the rule works at. There the red",
            "ring is the rule's own measuring disc and the green ring is that same real eye at sprite size.",
            "Green outside red means the rule is sampling skin around the eye, not the eye."]):
        d.text((pad, 62 + 28 * n), line, font=body, fill=(196, 208, 224))
    lines = ["EYE SCALE AGAINST SPRITE RESOLUTION - the source photograph beside the shipped head-on frame",
             "The source-render eye points are ORCHESTRATOR-named (2026-12-04), pending the V-53 anchors.",
             "'that eye' = the photo pupil's own diameter, scaled by the fish's body height in the source render, applied to the",
             "head-on cell's native height. 'disc' = the disc the published gate actually used.", ""]
    y = 200
    for r in rows:
        arr, rec, hoc, sheet_name = shipped_frame(r["stem"])
        photo, _ = source_photo(r["stem"])
        pw, ph = r["photo_pupil"]["bbox"]
        cx, cy = r["photo_pupil"]["at"]
        left = zoom_tile(photo, cx, cy, int(2.8 * max(pw, ph)), tile, tile,
                         rings=[(max(pw, ph) / 2.0, (80, 230, 140))])
        nw, nh = r["cell_native"]
        want, disc_r = r["want_px"], rec.get("gate_r") or 0
        disc = rec.get("gate_disc") or [0, 0]
        right = zoom_tile(arr, disc[0], disc[1], 66, tile, tile,
                          rings=[(disc_r, (255, 60, 60)), (want * 6 / 2.0, (80, 230, 140))],
                          resample=Image.NEAREST)
        sheet.paste(left, (pad, y))
        sheet.paste(right, (pad + tile + gap, y))
        d.text((pad, y + tile + 8), "%s   source left, shipped frame right" % r["stem"], font=body,
               fill=(236, 240, 248))
        d.text((pad, y + tile + 34),
               "real pupil %dx%d photo px | that eye = %.2f native px | rule disc r=%d = %.2f native px"
               % (int(pw), int(ph), want, int(disc_r), disc_r / 6.0), font=mono, fill=(150, 190, 230))
        d.text((pad, y + tile + 58),
               "rule band spans %.2f to %.2f native px (the law\u2019s r<db<=2r); cell is %dx%d native"
               % (disc_r / 6.0, 2 * disc_r / 6.0, int(nw), int(nh)), font=mono, fill=(120, 160, 200))
        inner, outer, eye_r = disc_r / 6.0, 2 * disc_r / 6.0, want / 2.0
        where = ("INSIDE the eye" if outer <= eye_r else
                 "across the eye edge" if inner < eye_r else "outside the eye")
        d.text((pad, y + tile + 82),
               "eye radius %.2f native px vs band %.2f to %.2f: the band lands %s"
               % (eye_r, inner, outer, where), font=mono, fill=(230, 190, 120))
        lines.append("%s: render pupil %dx%d px (luma %s, ring %s) on a %dx%d source-render fish; head-on cell %dx%d native;"
                     " that eye = %.2f native px (radius %.2f); published disc r=%d = %.2f native px; band %.2f"
                     " to %.2f native px -> %s"
                     % (r["stem"], int(pw), int(ph), r["photo_pupil"]["luma"], r["photo_pupil"]["ring"],
                        r["photo_w"], r["photo_h"], int(nw), int(nh), want, want / 2.0, int(disc_r),
                        disc_r / 6.0, disc_r / 6.0, 2 * disc_r / 6.0,
                        "INSIDE the eye" if 2 * disc_r / 6.0 <= want / 2.0 else
                        "across the eye edge" if disc_r / 6.0 < want / 2.0 else "outside the eye"))
        y += tile + cap + pad
    open(path_txt, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    sheet.save(path_png)
    return lines


def selftest():
    """Planted eye must count; a stripe and a silhouette hole must not; blank frame must not.

    One limit is stated rather than tested away: at these resolutions a thin bar no longer than a pupil is
    NOT separable from a squashed pupil, which is one reason this probe reports and never gates.
    """
    L = np.full((120, 120), 190.0)                       # a pale face
    M = np.ones((120, 120), bool)
    ys, xx = np.ogrid[:120, :120]
    disc = (ys - 60) ** 2 + (xx - 60) ** 2 <= 4.5 ** 2
    fails, notes = [], []
    if pupil_like(L, M):
        fails.append("a blank pale frame counted pupils")
    L2 = L.copy()
    L2[disc] = 8.0
    got = pupil_like(L2, M)
    if len(got) != 1 or got[0]["at"] != [60, 60]:
        fails.append("planted eye not counted where it was planted: %s" % got)
    L3 = L.copy()                                        # the humuhumu's own stripe shape, same darkness
    L3[(np.abs(ys - 60) <= 30) & (np.abs(xx - 60) <= 12)] = 8.0
    if pupil_like(L3, M):
        fails.append("a 24x60 stripe of the same darkness counted as a pupil")
    L4 = L.copy()                                        # dark patch where the fish simply ends
    M4 = M.copy()
    M4[:70] = False
    M4[(ys - 74) ** 2 + (xx - 60) ** 2 <= 4.5 ** 2] = True
    L4[(ys - 74) ** 2 + (xx - 60) ** 2 <= 4.5 ** 2] = 8.0
    if pupil_like(L4, M4):
        fails.append("a dark patch with bare background above it counted as a pupil")
    L5 = L.copy()                                        # the documented limit, not a failure
    L5[(np.abs(ys - 60) <= 6) & (np.abs(xx - 60) <= 2)] = 8.0
    if pupil_like(L5, M):
        notes.append("a 13x5 bar counts as a pupil, and at 6x native a squashed pupil looks exactly like "
                     "one - stated limit, the probe reports and never gates")
    print("SELFTEST eye_pale_bake_loss: 4 controls, %d fail" % len(fails))
    for f in fails:
        print("  FAIL", f)
    for n in notes:
        print("  NOTE", n)
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--species", default=None, help="one of %s" % ", ".join(PAL))
    ap.add_argument("--panel", action="store_true",
                    help="write the source-beside-shipped evidence panel and the scale table")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.panel:
        os.makedirs(OUT_DIR, exist_ok=True)
        for line in panel(os.path.join(OUT_DIR, "eye_scale.png"), os.path.join(OUT_DIR, "scale.txt")):
            print(line)
        print("wrote %s" % os.path.join(OUT_DIR, "eye_scale.png"))
        return 0
    os.makedirs(OUT_DIR, exist_ok=True)
    stems = (args.species,) if args.species else PAL
    lines = ["EYE SURVIVAL ACROSS THE BAKE - one pupil probe, the source photograph and the shipped frame",
             "A count of 0 on the SHIPPED side with a count above 0 on the SOURCE side is the art losing the",
             "eye. A count of 0 on BOTH sides means this probe cannot see that fish's eye anywhere, which is",
             "an instrument limit and is written up as one, never as a defect in the fish.", ""]
    for stem in stems:
        arr, rec, hoc, sheet = shipped_frame(stem)
        L, M = luma_m(arr)
        hits = pupil_like(L, M, head_ref=rec["head_mean_luma"])
        photo, ppath = source_photo(stem)
        lines.append("%s" % stem)
        lines.append("  SHIPPED  %s cell %d, %dx%d measurement px, head mean %.1f  ->  %d pupil-like disc(s)%s"
                     % (sheet, hoc, arr.shape[1], arr.shape[0], rec["head_mean_luma"], len(hits),
                        "" if hits else "   <-- no eye in the frame the law judges"))
        for d in hits[:3]:
            lines.append("           luma %5.1f at %s bbox %s px %4d  ring %5.1f  gain %5.1f"
                         % (d["luma"], d["at"], d["bbox"], d["px"], d["ring"], d["gain"]))
        if photo is None:
            lines.append("  SOURCE   %s MISSING - no comparison possible" % os.path.relpath(ppath, REPO))
        else:
            pL, pM = luma_m(photo)
            ph = pupil_like(pL, pM, max_side=SIDE_PHOTO)
            lines.append("  SOURCE   %s (%dx%d px)  ->  %d pupil-like disc(s)"
                         % (os.path.relpath(ppath, REPO), photo.shape[1], photo.shape[0], len(ph)))
            for d in ph[:3]:
                lines.append("           luma %5.1f at %s bbox %s px %5d  ring %5.1f  gain %5.1f"
                             % (d["luma"], d["at"], d["bbox"], d["px"], d["ring"], d["gain"]))
        f = os.path.join(OUT_DIR, "%s_shipped_frame.png" % stem)
        im = Image.fromarray(arr[..., :3].astype(np.uint8))
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(f)
        lines.append("  frame image: %s" % os.path.relpath(f, REPO))
        lines.append("")
    txt = os.path.join(OUT_DIR, "readings.txt")
    open(txt, "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))
    print("wrote %s" % txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
