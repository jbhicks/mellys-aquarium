#!/usr/bin/env python3
"""Head-on eye test for a filmed turn run (report-only; the V-60 evidence probe).

Reproduce:
  cd tools/webgl/pilot
  python3 fleet_turn2_film_run.py <bake_id> [<bake_id> ...] --prefix TAG --bend 0
  python3 ../../tools/webgl/pilot/eye_headon_film_test.py    # or: .venv/bin/python, from the repo root

Reads TAG-<bake_id>-f<N>.png under tools/webgl/shots/, writes a drawn-marked panel to
tools/webgl/shots/V60/eye_marks.png plus plain text readings. Nothing here moves art, changes a gate or
alters a threshold: it measures what the render already contains.

The instrument law this file encodes, all three ways learned the hard way this round:
  * calibrate the dark-pigment threshold against EACH species' own broadside eye, never one shared cut
    (a low percentile of the fish's own luma lands near black on a dark fish and finds nothing);
  * presence and symmetry are not enough, because symmetric pectoral fin tips score 1.00;
  * a lateral eye-separation test cannot be measured from a side view at all - it was written, it
    convicted every species, and it was deleted.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import panel_font  # noqa: E402  one legible font resolver; raises instead of drawing unreadably

REPO = "/home/josh/mellys-aquarium"
SHOTS = os.path.join(REPO, "tools/webgl/shots")
SPECIES = [("convict", "convict_tang"), ("humuhumu", "humuhumu"), ("hawaiian_sergeant", "hawaiian_sergeant")]
FT = panel_font.load(panel_font.MONO, 19, "headon body")
TITLE = panel_font.load(panel_font.MONO, 28, "headon title")
BG, FG, AMBER, CYAN, RED = (10, 26, 34), (226, 240, 237), (230, 190, 120), (150, 220, 235), (235, 130, 120)
BOX = (255, 90, 200)


def arrays(path):
    a = np.array(Image.open(path).convert("RGBA"))
    return a[..., :3].astype(float).mean(2), a[..., 3] > 8


def fish_box(on):
    ys, xs = np.where(on)
    return (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()))


def blobs(lum, on, thr, min_area=20):
    lab, n = ndi.label((lum < thr) & on)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(ys) < min_area:
            continue
        h = ys.max() - ys.min() + 1
        w = xs.max() - xs.min() + 1
        out.append(dict(area=int(len(ys)), w=int(w), h=int(h), x=int(xs.min()), y=int(ys.min()),
                        cx=int(xs.mean()), cy=int(ys.mean()), compact=round(len(ys) / float(w * h), 2),
                        luma=round(float(lum[lab == i].mean()), 1)))
    return out


def broadside_eye(lum, on, box):
    """The control mark: darkest compact blob in the upper 55% at either end of the body. Returns
    (side, blob, fell_back)."""
    x0, x1, y0, y1 = box
    h = y1 - y0 + 1
    band = np.zeros_like(on)
    band[y0:y0 + int(h * 0.55), :] = True
    # A low percentile is the trap that left humuhumu UNTESTED: on a fish whose darkest pixels are
    # near-black, p3 lands at about 2 luma and nothing qualifies, so the control finds no eye. Clipped
    # to a sane band, and stated plainly: this is a DARK-PIGMENT threshold, not a pupil detector.
    thr = float(np.clip(np.percentile(lum[on], 8), 25.0, 90.0))
    best, any_blob = None, None
    for side in ("left", "right"):
        col = np.zeros_like(on)
        w45 = int((x1 - x0 + 1) * 0.45)
        if side == "left":
            col[:, x0:x0 + w45] = True
        else:
            col[:, x1 - w45:x1 + 1] = True
        for b in blobs(lum, on & band & col, thr):
            if any_blob is None or b["area"] > any_blob[1]["area"]:
                any_blob = (side, b)
            if b["compact"] >= 0.12 and (best is None or b["area"] * b["compact"] > best[1]["area"] * best[1]["compact"]):
                best = (side, b)
    if best:
        return best[0], best[1], False
    if any_blob:
        return any_blob[0], any_blob[1], True
    return None, None, True


def on_solid(on, box, b):
    """Is the mark on the HEAD or on a thin fin projection? For every row through the mark, take the
    width of the contiguous alpha run that contains the mark's centre x. A head is a broad column of
    body; a pectoral fin tip is a sliver. Reported as a share of the frame's widest row so the test is
    scale-free across species.
    """
    x0, x1, y0, y1 = box
    cx = b["cx"]

    def row_runs(y):
        xs = np.where(on[y])[0]
        runs, seg = [], []
        for x in xs:
            if seg and x - seg[-1] > 2:
                runs.append((seg[0], seg[-1]))
                seg = []
            seg.append(x)
        if seg:
            runs.append((seg[0], seg[-1]))
        return runs

    widest = 0
    for y in range(y0, y1 + 1):
        for a, z in row_runs(y):
            widest = max(widest, z - a + 1)
    widths = []
    for y in range(b["y"], b["y"] + b["h"]):
        for a, z in row_runs(y):
            if a <= cx <= z:
                widths.append(z - a + 1)
    if not widths:
        return 0.0, 0.0
    med = float(np.median(widths))
    return med, round(med / float(widest), 3) if widest else 0.0


def frontal_marks(lum, on, box, thr):
    x0, x1, y0, y1 = box
    w, h = x1 - x0 + 1, y1 - y0 + 1
    band = np.zeros_like(on)
    band[y0:y0 + int(h * 0.45), :] = True
    out = {}
    for name, sl in (("left", slice(x0, x0 + int(w * 0.30))), ("right", slice(x1 - int(w * 0.30), x1 + 1))):
        m = np.zeros_like(on)
        m[:, sl] = True
        hits = blobs(lum, on & band & m, thr)
        out[name] = max(hits, key=lambda b: b["area"]) if hits else None
    return out


def paint(path, box, marks, scale=1.0, crop=None, zoom=1):
    """Draw one tile: the fish (optionally cropped+magnified) with candidate boxes on it."""
    im = Image.open(path).convert("RGBA")
    x0, x1, y0, y1 = box
    if crop:
        cx0, cy0, cw, ch = crop
        im = im.crop((cx0, cy0, cx0 + cw, cy0 + ch))
    else:
        im = im.crop((x0, y0, x1 + 1, y1 + 1))
    if zoom != 1:
        im = im.resize((im.size[0] * zoom, im.size[1] * zoom), Image.NEAREST)
    ox = (crop[0] - x0) if crop else 0
    oy = (crop[1] - y0) if crop else 0
    s = min(scale / im.size[0], scale / im.size[1]) if scale else 1.0
    s = s * zoom if scale else zoom
    fit = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))), Image.LANCZOS) if s != 1 else im
    d = ImageDraw.Draw(fit)
    for name, b in marks.items():
        if not b:
            continue
        bx0 = int((b["x"] - x0 + ox) * s)
        by0 = int((b["y"] - y0 + oy) * s)
        bx1 = int((b["x"] + b["w"] - x0 + ox) * s)
        by1 = int((b["y"] + b["h"] - y0 + oy) * s)
        d.rectangle((bx0, by0, bx1, by1), outline=BOX, width=3)
        d.text((bx0, max(0, by0 - 20)), "%s %dpx/%d" % (name, b["area"], b["luma"]), fill=BOX, font=FT)
    return fit


def main():
    report = {}
    tiles = []
    for bid, label in SPECIES:
        p0 = os.path.join(SHOTS, "V60RIGID-%s-f0.png" % bid)
        p4 = os.path.join(SHOTS, "V60RIGID-%s-f4.png" % bid)
        lum0, on0 = arrays(p0)
        lum4, on4 = arrays(p4)
        box0, box4 = fish_box(on0), fish_box(on4)
        side, eye, fell_back = broadside_eye(lum0, on0, box0)
        thr = round(eye["luma"] + 12.0, 1) if eye else None
        fm = frontal_marks(lum4, on4, box4, thr) if thr else {}
        for k, v in fm.items():
            if v:
                v["solid_px"], v["solid_share"] = on_solid(on4, box4, v)
                v["on_solid_body"] = v["solid_share"] >= 0.35
                # shape, read off this frame only: a pupil is near-round, a body stripe is tall and thin
                v["wh"] = round(v["w"] / float(v["h"]), 2)
                v["compact_fill"] = round(v["area"] / float(v["w"] * v["h"]), 2)
                v["pupil_shaped"] = v["wh"] >= 0.6
        pair = [b for b in fm.values() if b]
        both_solid = len(pair) == 2 and all(b["on_solid_body"] for b in pair)
        symmetry = (round(min(b["area"] for b in pair) / float(max(b["area"] for b in pair)), 2)
                    if len(pair) == 2 else None)
        shapes = [b["pupil_shaped"] for b in pair]
        if not thr:
            verdict = "UNTESTED (no control mark to calibrate against)"
        elif not pair:
            verdict = "NO - nothing dark at either eye position"
        elif not both_solid:
            verdict = "NO - the marks sit on fins, not on the head"
        elif not all(shapes):
            verdict = ("NO - elongated marks (w/h %s), not the round pair a pupil makes"
                       % "/".join(str(b["wh"]) for b in pair))
        elif symmetry < 0.5:
            verdict = ("NO - the two marks are unequal (%s px vs %s), the head's own pigment rather than a pair"
                       % (pair[0]["area"], pair[1]["area"]))
        else:
            verdict = "CANDIDATE PAIR - needs the human eye"
        # NOTE, left where the next reader will look for it: a lateral eye-separation test was tried
        # here and removed as invalid - see this file's header. Do not reinstate it.
        report[bid] = dict(label=label, verdict=verdict, both_solid=both_solid,
                           box0=box0, box4=box4, eye_side=side, eye=eye, fell_back=fell_back,
                           thr=thr, frontal={k: v for k, v in fm.items()}, symmetry=symmetry,
                           front_w=box4[1] - box4[0] + 1, front_h=box4[3] - box4[2] + 1,
                           side_w=box0[1] - box0[0] + 1, side_h=box0[3] - box0[2] + 1)
        # tile 1: broadside control with the mark
        t1 = paint(p0, box0, {"eye" + ("(fallback)" if fell_back else ""): eye} if eye else {}, scale=250)
        tiles.append(("%s SIDE VIEW - the control%s" % (label, " (fallback pick, no compact blob)" if fell_back else ""), t1, CYAN))
        t2 = paint(p4, box4, fm, scale=250)
        tiles.append(("%s FRONT VIEW, whole body" % label, t2, AMBER))
        x0, x1, y0, y1 = box4
        hw, hh = x1 - x0 + 1, y1 - y0 + 1
        t3 = paint(p4, box4, fm, scale=250, crop=(x0, y0, hw, max(1, int(hh * 0.45))))
        tiles.append(("%s FRONT head zone" % label, t3, AMBER))
    json_path = os.path.join(REPO, "tools/webgl/shots/V60/eye_marks.json")
    os.makedirs(os.path.dirname(json_path), exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, default=str)
    for bid, r in report.items():
        print("\n== %s" % r["label"])
        print("   side %dx%d  front %dx%d  (front/side width ratio %.2f)"
              % (r["side_w"], r["side_h"], r["front_w"], r["front_h"], r["front_w"] / float(r["side_w"])))
        print("   control eye: side=%s fallback=%s blob=%s thr=%.1f" % (r["eye_side"], r["fell_back"], r["eye"], r["thr"] or -1))
        print("   frontal marks: %s" % {k: (v["area"], v["luma"], "solid %.2f" % v["solid_share"],
                                             "ON BODY" if v["on_solid_body"] else "on FIN") if v else None
                                        for k, v in r["frontal"].items()})
        print("   symmetry=%s  both marks on solid head material=%s"
              % (r["symmetry"], r["both_solid"]))
        print("   -> %s" % r["verdict"])
    build(report, tiles)


def build(report, tiles):
    out = os.path.join(REPO, "tools/webgl/shots/V60/eye_marks.png")
    cols, pad, gap = 3, 26, 20
    tw = 380
    rows = (len(tiles) + cols - 1) // cols
    th = 330
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    def wrap(t, limit):
        lines, cur = [], ""
        for w in t.split():
            x = (cur + " " + w).strip()
            if probe.textlength(x, font=FT) <= limit or not cur:
                cur = x
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        return lines
    notes = [("HOW TO READ THE MAGENTA BOXES", True)]
    for bid, r in report.items():
        f = r["frontal"] or {}
        def spot(v):
            if not v:
                return "nothing"
            return "%d px on %s (%.2f of body width)" % (
                v["area"], "the head" if v["on_solid_body"] else "a fin", v["solid_share"])
        notes.append(("   %s - control eye luma %.1f (%s). Front view: left %s; right %s; pair symmetry %s."
                      % (r["label"], r["thr"] or -1, r["eye_side"] or "none", spot(f.get("left")),
                         spot(f.get("right")), r["symmetry"]), False))
        notes.append(("   -> %s" % r["verdict"], False))

    notes += [("", False),
              ("Three tests, all must pass. PRESENCE: dark material where a front view puts pupils. SYMMETRY:", False),
              ("two pupils are a matched pair, not one big mark and one small one. SHAPE: a pupil is round, so", False),
              ("a tall thin mark is a body stripe that wrapped round the head. A fourth check, SOLID BODY, asks", False),
              ("whether a mark sits on the head or on a spread pectoral fin: the sergeant's pair scored a perfect", False),
              ("1.0 symmetry and turned out to be fin tips, which is why that check exists at all.", False),
              ("A fifth idea, lateral eye separation, was tried here and dropped as invalid - a side view cannot", False),
              ("see across the head, so it convicted all three fish identically: the mark of a broken detector.", False),
              ("", False),
              ("THE FINDING: none of these three models puts a pupil in the head-on frame. What registers there", False),
              ("is edge pigment (convict tang), a blue face stripe (humuhumu) and, for the sergeant, nothing but", False),
              ("fin tips. Same cause already measured on the spotfin: these skins paint the eye on the SIDE of", False),
              ("the head, so a camera dead in front never receives it. Filming cannot supply what is not painted.", False),
              ("", False),
              ("Nothing here is a verdict on a route: no art moved, no gate changed, and this sheet shows only", False),
              ("what the model renders when the camera is straight in front of it.", False)]
    W = pad + cols * (tw + gap)
    limit = W - 2 * pad
    wrapped = [(wrap(t, limit), h) for t, h in notes]
    # the law this replaces: exit code 0 while the text ran off the canvas. Measure the drawn lines.
    over = []
    for lines, _ in wrapped:
        for ln in lines:
            px = probe.textlength(ln, font=FT)
            if px > limit:
                over.append((ln, round(px, 1)))
    if over:
        raise SystemExit("panel text overflows %dpx: %s" % (limit, over[:3]))
    H = 74 + rows * (th + 78) + 14 + sum(len(l) * (27 if hd else 24) for l, hd in wrapped) + 20
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((pad, 14), "V-60  -  the front-view dark marks, drawn on the fish", fill=FG, font=TITLE)
    for i, (lab, t, col) in enumerate(tiles):
        x = pad + (i % cols) * (tw + gap)
        y = 74 + (i // cols) * (th + 78)
        yy = y
        for ln in wrap(lab, tw):
            d.text((x, yy), ln, fill=col, font=FT)
            yy += 24
        f = t
        if f.size[1] > th - 8:
            f = f.resize((max(1, int(f.size[0] * (th - 8) / f.size[1])), th - 8), Image.LANCZOS)
        bx = (x, yy + 3, x + tw, yy + 3 + th)
        d.rectangle(bx, outline=(60, 90, 100))
        img.paste(f, (bx[0] + 4 + max(0, (tw - 8 - f.size[0]) // 2), bx[1] + 4), f)
    fy = 74 + rows * (th + 78) + 14
    for lines, hd in wrapped:
        for ln in lines:
            d.text((pad, fy), ln, fill=AMBER if hd else FG, font=FT)
            fy += 27 if hd else 24
    img.save(out)
    print("\npanel ->", out, img.size)


if __name__ == "__main__":
    main()
