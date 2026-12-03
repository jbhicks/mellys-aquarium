#!/usr/bin/env python3
"""fa42_tank_ab.py - measure the flame angel AS THE CHANNEL RUNTIME DRAWS IT.

WHY. tools/webgl/pilot/fa42_ab.py grades the sprite SHEET. The sheet is not what the
viewer sees: the runtime scales each fish by depth, mirrors it with the _l sheet and
passes it through the day-light bucket and the ROKU-06 depth tint, so art that
measures well as a sheet can still render badly in the tank. The WebGL studio cannot
substitute: `grep flame_angel tools/webgl/*.js` is empty (a direct-2D species), so
`fish_tank_fidelity` can only ever print `flame_angel NO SHOT`. The channel runtime
under brs-node is the only tank this species has.

Captures come from a roster-pinned SIM build (`tools/package.py --sim
--sim-species=flame_angel`): the runtime draws each new species at random by weight
every speciesDelay() (90-150 s), so without the pin a species appears only by luck.

WHAT IT MEASURES
1. Profile: each fish's cell is 105x85 and the runtime scale is uniform in x and y,
   so bbox ASPECT is depth-invariant. Sheet aspects are the reference profiles, and
   every in-tank blob is classified against them. This is what catches a candidate
   whose TURN art was never re-cut: those blobs land on the shipped-turn profile.
2. Colour: the sheet-to-tank render delta (hue/sat/val), i.e. what the day-light and
   depth-tint pipeline does to each build's pigment.
Both builds are measured with ONE shared hue window (each build's own sheet hue would
bias the detector, which is a different fish per build by construction).

Usage:
  .venv/bin/python tools/webgl/pilot/fa42_tank_ab.py \
      tmp/fa_v32/tank_shipped tmp/fa_v32/tank_candidate \
      --sheet-a tmp/fa_v32/ship_backup/flame_angel_r.png \
      --sheet-b tools/fish-photo/out/flame_angel_r.png \
      --out tools/webgl/shots/FA42
"""
import argparse
import glob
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
from PIL import Image, ImageDraw
from scipy import ndimage

CELL_W, CELL_H = 105, 85          # fish_art_table.brs: flame_angel fw/fh (cruise, turn, turn2)
MERGE_MAX_ASPECT, MERGE_MAX_W = 2.30, 260   # widest real posture is 1.887; wider = two fish


def hsv(rgb):
    """rgb uint8 (...,3) -> hue deg (0..360), sat 0..1, val 0..1."""
    a = rgb.astype(np.float32) / 255.0
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.zeros(mx.shape, np.float32)
    live = d > 1e-6
    with np.errstate(invalid="ignore", divide="ignore"):
        seg = live & (mx == r)
        h[seg] = (60 * ((g[seg] - b[seg]) / d[seg])) % 360
        seg = live & (mx == g) & (r != g)
        h[seg] = 60 * ((b[seg] - r[seg]) / d[seg]) + 120
        seg = live & (mx == b) & (g != b)
        h[seg] = 60 * ((r[seg] - g[seg]) / d[seg]) + 240
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0).astype(np.float32)
    return h, s, mx


def sheet_stats(path):
    """What the runtime DRAWS: per-cell alpha extent + the colour of the opaque
    pixels. (The warm-mask extent is measured separately by warm_aspect(), below.)"""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im)
    cells = [a[:, i * CELL_W:(i + 1) * CELL_W] for i in range(a.shape[1] // CELL_W)]
    alpha_asp, alpha_h, alpha_w, hues, sats, vals = [], [], [], [], [], []
    for c in cells:
        m = c[..., 3] > 24
        if m.sum() < 200:
            continue
        ys, xs = np.where(m)
        alpha_asp.append((xs.max() - xs.min() + 1) / float(ys.max() - ys.min() + 1))
        alpha_h.append(int(ys.max() - ys.min() + 1))
        alpha_w.append(int(xs.max() - xs.min() + 1))
        hh, ss, vv = hsv(c[..., :3][m])
        hues.append(float(np.median(hh)))
        sats.append(float(np.mean(ss)))
        vals.append(float(np.mean(vv)))
    if not alpha_asp:
        raise SystemExit("no opaque cells found in %s" % path)
    return {
        "n_cells": len(alpha_asp),
        "aspect": round(float(np.median(alpha_asp)), 3),
        "drawn_h": round(float(np.median(alpha_h)), 1),
        "drawn_w": round(float(np.median(alpha_w)), 1),
        "aspect_iqr": [round(float(np.percentile(alpha_asp, 25)), 3),
                       round(float(np.percentile(alpha_asp, 75)), 3)],
        "hue": round(float(np.median(hues)), 1),
        "sat": round(float(np.mean(sats)) * 100, 1),
        "val": round(float(np.mean(vals)) * 100, 1),
    }


def warm_aspect(path, lo, hi):
    """Median per-cell bbox aspect of the sheet measured with the SAME warm mask the
    in-tank detector uses. Comparing a warm-mask in-tank blob to an alpha bbox is an
    apples-to-oranges error: the alpha bbox includes pigment the mask drops (the tall
    translucent dorsal/anal fins here), so the two never agree. The true drawn extent
    stays reported by sheet_stats()."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im)
    asp = []
    for i in range(a.shape[1] // CELL_W):
        c = a[:, i * CELL_W:(i + 1) * CELL_W]
        op = c[..., 3] > 24
        hh, ss, vv = hsv(c[..., :3])
        m = op & (hh >= lo) & (hh <= hi) & (ss > WARM_SAT) & (vv > WARM_VAL)
        if m.sum() < 120:
            continue
        ys, xs = np.where(m)
        asp.append((xs.max() - xs.min() + 1) / float(ys.max() - ys.min() + 1))
    return round(float(np.median(asp)), 3) if asp else None


DIFF_MIN = 26                     # per-channel abs difference from the median frame
WARM_SAT, WARM_VAL = 0.40, 0.30   # loose: the hue window does the species work


def median_bg(paths):
    """The static tank: per-pixel median over the whole capture. The reef, sand and
    backdrop never move, so a fish is whatever differs from this. Segmenting on MOTION
    rather than an absolute colour threshold is the only fair way to compare two
    pigments - a fixed val/sat gate calibrated on one fish's body shreds the other's
    silhouette into fragments (measured: 176 coherent blobs became 26)."""
    stack = [np.asarray(Image.open(p).convert("RGB")).astype(np.float32) for p in paths]
    return np.median(np.stack(stack), axis=0)


def blobs(path, bg, lo, hi):
    """Fish-sized moving warm blobs in one tank frame, under the shared hue window."""
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    diff = np.abs(rgb - bg).max(-1) > DIFF_MIN
    h, s, v = hsv(rgb.astype(np.uint8))
    mask = diff & (h >= lo) & (h <= hi) & (s > WARM_SAT) & (v > WARM_VAL)
    lab, n = ndimage.label(mask)
    out = []
    drop = {"small_or_big": 0, "shape": 0, "static": 0, "merge": 0}
    for i in range(1, n + 1):
        keep = lab == i
        area = int(keep.sum())
        if area < 250 or area > 60000:
            drop["small_or_big"] += 1
            continue
        ys, xs = np.where(keep)
        w = int(xs.max() - xs.min() + 1)
        hh = int(ys.max() - ys.min() + 1)
        if w < 12 or hh < 8 or w > 420 or hh > 300:
            drop["shape"] += 1
            continue
        if w / float(hh) > MERGE_MAX_ASPECT or w > MERGE_MAX_W:
            drop["merge"] += 1
            continue
        if float(diff[keep].mean()) < 0.5:
            drop["static"] += 1
            continue
        px = rgb[ys, xs].astype(np.uint8)
        bh, bs, bv = hsv(px)
        # THE REAR LOBE, facing-agnostic. The caudal fan is the only translucent part
        # of this fish, so over water it is always the LESS saturated end of the body -
        # which end it is depends on whether the runtime drew the _r or the _l sheet.
        # FA09's complaint was that this lobe is a dull brown mass, so its colour
        # against the body is the number that matters, not the sheet's own pixels.
        cols = np.arange(xs.min(), xs.max() + 1)
        band = max(2, int(round(0.22 * len(cols))))
        cl, cr = cols[:band], cols[-band:]
        sl = float(s[ys, xs][np.isin(xs, cl)].mean())
        sr = float(s[ys, xs][np.isin(xs, cr)].mean())
        side = cl if sl <= sr else cr
        fmask = np.isin(xs, side)
        fan_px = px[fmask]
        fh, fs, fv = hsv(fan_px)
        mid = (xs.max() + xs.min()) // 2
        body_px = px[np.abs(xs - mid) <= 0.25 * (xs.max() - xs.min())]
        bh2, bs2, bv2 = hsv(body_px)
        out.append({
            "fan_side": "L" if sl <= sr else "R",
            "fan_hue": round(float(np.median(fh)), 1), "fan_sat": round(float(np.mean(fs)), 3),
            "fan_val": round(float(np.mean(fv)), 3),
            "body_sat": round(float(np.mean(bs2)), 3), "body_val": round(float(np.mean(bv2)), 3),
            "fan_d_sat": round(float(np.mean(bs2) - np.mean(fs)), 3),
            "fan_d_val": round(float(np.mean(bv2) - np.mean(fv)), 3),
            "file": os.path.basename(path), "area": area, "w": w, "h": hh,
            "aspect": round(w / float(hh), 3), "fill": round(area / float(w * hh), 3),
            "diff": round(float(diff[keep].mean()), 3),
            "hue": round(float(np.median(bh)), 1), "sat": round(float(np.mean(bs)), 3),
            "val": round(float(np.mean(bv)), 3),
            "box": (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())),
        })
    return out, drop


def mark_isolated(frame):
    """Tag each blob with .solo = it has no other fish within 0.35 of its own size.
    Two fish swimming in line merge into one component (measured: the "broadside" pick
    for the candidate was a 135x60 two-fish blob), so only solitary fish are allowed
    into the size statistics."""
    for i, a in enumerate(frame):
        pad = 0.35 * max(a["w"], a["h"])
        l1, t1, r1, b1 = a["box"]
        l1, t1, r1, b1 = l1 - pad, t1 - pad, r1 + pad, b1 + pad
        solo = True
        for j, b2 in enumerate(frame):
            if i == j:
                continue
            l2, t2, r2, b2 = b2["box"]
            if l1 <= r2 and l2 <= r1 and t1 <= b2 and t2 <= b1:
                solo = False
                break
        a["solo"] = solo
    return frame


def med(rows, key):
    vals = [r[key] for r in rows]
    return round(float(np.median(vals)), 3) if vals else None


def pick_broadside(rows, ref_aspect):
    """The widest SOLITARY fish whose aspect is closest to the build's own cruise
    profile - a two-fish blob is not a specimen."""
    cands = [r for r in rows if r["area"] >= 600 and r.get("solo")]
    if not cands:
        return None
    near = [r for r in cands if abs(r["aspect"] - ref_aspect) <= 0.18]
    pool = near or cands
    return max(pool, key=lambda r: r["w"])


def crop(path, box, scale=4, pad=6):
    im = Image.open(path).convert("RGB")
    l, t, r, b = box
    im = im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad + 1),
                   min(im.height, b + pad + 1)))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def overlay(path, blbs, out, lo, hi):
    """Draw every detection box on the frame so a human can see WHAT was detected
    (a detector that quietly grades coral heads instead of fish is the classic
    single-species-calibrated-detector failure)."""
    im = Image.open(path).convert("RGB")
    rgb = np.asarray(im)
    h, s, v = hsv(rgb)
    dr = ImageDraw.Draw(im)
    tag_font = panel_font.load(panel_font.MONO, 14, "tag")
    for b in blbs:
        l, t, r, bt = b["box"]
        dr.rectangle([l, t, r, bt], outline=(0, 255, 140), width=2)
        lab = "%.2f" % b["aspect"]
        bb = dr.textbbox((0, 0), lab, font=tag_font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = min(max(2, l), max(2, im.width - tw - 4))
        ty = t - th - 6 if t - th - 6 >= 2 else min(bt + 4, max(2, im.height - th - 4))
        dr.rectangle([tx - 2, ty - 2, tx + tw + 2, ty + th + 2], fill=(14, 20, 28))
        dr.text((tx - bb[0], ty - bb[1]), lab, font=tag_font, fill=(255, 255, 0))
    im.save(out)
    return len(blbs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shipped")
    ap.add_argument("candidate")
    ap.add_argument("--sheet-a", default="tmp/fa_v32/ship_backup/flame_angel_r.png")
    ap.add_argument("--sheet-b", default="tools/fish-photo/out/flame_angel_r.png")
    ap.add_argument("--turn", default="images/fish/turn_flame_angel_r.png")
    ap.add_argument("--turn2", default="images/fish/turn2_flame_angel_r.png")
    ap.add_argument("--out", default="tools/webgl/shots/FA42")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    refs = {
        "shipped cruise": sheet_stats(a.sheet_a),
        "candidate cruise": sheet_stats(a.sheet_b),
        "shipped turn (both builds)": sheet_stats(a.turn),
        "shipped turn2 (both builds)": sheet_stats(a.turn2),
    }
    hues = [refs["shipped cruise"]["hue"], refs["candidate cruise"]["hue"]]
    lo, hi = min(hues) - 16.0, max(hues) + 16.0
    for k, p in (("shipped cruise", a.sheet_a), ("candidate cruise", a.sheet_b),
                 ("shipped turn (both builds)", a.turn),
                 ("shipped turn2 (both builds)", a.turn2)):
        refs[k]["warm"] = warm_aspect(p, lo, hi)

    lines = ["flame angel IN-TANK A/B - brs-node channel runtime, 1280x720, roster pinned",
             "segmentation: per-pixel motion vs the median frame (difference > %d) AND a"
             " shared hue window %.1f..%.1f deg (sat > %.2f, val > %.2f).\n"
             "The reef is static and the fish move, so motion - not an absolute colour"
             " threshold - is what separates fish from coral."
             % (DIFF_MIN, lo, hi, WARM_SAT, WARM_VAL),
             "", "REFERENCE PROFILES - the sheets the runtime draws. DRAWN = alpha extent (what",
             "is pasted); WARM = the subset the in-tank detector can see, i.e. the reference",
             "the in-tank blobs are actually comparable to:"]
    for k, r in refs.items():
        lines.append("  %-28s drawn aspect %.3f (IQR %.3f-%.3f)   warm-mask aspect %s   "
                     "hue %5.1f  sat %4.1f%%  val %4.1f%%  %d cells"
                     % (k, r["aspect"], r["aspect_iqr"][0], r["aspect_iqr"][1],
                        ("%.3f" % r["warm"]) if r["warm"] else "n/a",
                        r["hue"], r["sat"], r["val"], r["n_cells"]))
    lines += ["", "IN-TANK BLOBS (every fish-sized blob in every frame):", ""]

    rows = {}
    tail = {}
    fit = {}
    colour = {}
    per_frame = {}
    bgs = {}
    for name, d, key in (("shipped", a.shipped, "shipped cruise"),
                         ("candidate", a.candidate, "candidate cruise")):
        allb = []
        frames = sorted(glob.glob(os.path.join(d, "f*.png")))
        bg = median_bg(frames)
        bgs[name] = bg
        drops = {"small_or_big": 0, "shape": 0, "static": 0, "merge": 0}
        solo_n = 0
        for f in frames:
            fb, dr = blobs(f, bg, lo, hi)
            mark_isolated(fb)
            solo_n += sum(1 for r in fb if r["solo"])
            for k in drops:
                drops[k] += dr[k]
            per_frame.setdefault(name, []).append((f, len(fb)))
            for bl in fb:
                bl["dir"] = d
                allb.append(bl)
        n_drop = sum(drops.values())
        rows[name] = (key, allb)
        own = refs[key]["warm"]
        turn = refs["shipped turn (both builds)"]["warm"]
        n_own = sum(1 for r in allb if abs(r["aspect"] - own) <= 0.12)
        n_turn = sum(1 for r in allb if abs(r["aspect"] - turn) <= 0.12)
        n_other = len(allb) - n_own - n_turn
        lines.append("  %-10s frames with fish=%d  blobs=%d  median w x h = %s x %s  aspect %s"
                     % (name, len({r["file"] for r in allb}), len(allb),
                        med(allb, "w"), med(allb, "h"), med(allb, "aspect")))
        lines.append("      guards rejected %d warm component(s): %s"
                     % (n_drop, "  ".join("%s=%d" % (k, drops[k]) for k in sorted(drops))))
        lines.append("      median hue %s deg  sat %s%%  val %s%%   fill %s"
                     % (med(allb, "hue"), round(med(allb, "sat") * 100, 1),
                        round(med(allb, "val") * 100, 1), med(allb, "fill")))
        lines.append("      posture mix: %.0f%% match own cruise profile (%.2f), %.0f%% match the SHARED "
                     "shipped-turn profile (%.2f), %.0f%% neither"
                     % (100.0 * n_own / max(1, len(allb)), own, 100.0 * n_turn / max(1, len(allb)), turn,
                        100.0 * n_other / max(1, len(allb))))
        solo = [r for r in allb if r["solo"]]
        lines.append("      SOLITARY fish only (no neighbour within 0.35 body sizes): n=%d of %d"
                     % (len(solo), len(allb)))
        if solo:
            lines.append("      median w x h = %s x %s   aspect %s   hue %s  sat %s%%  val %s%%"
                         % (med(solo, "w"), med(solo, "h"), med(solo, "aspect"), med(solo, "hue"),
                            round(med(solo, "sat") * 100, 1), round(med(solo, "val") * 100, 1)))
            # THE CELL RULER. The runtime pastes a 105x85 CELL, identical for both
            # builds, so for a fish at depth scale s: rendered w = s * (that sheet's drawn
            # width). Therefore height in CELL px = h / s = h * drawn_w / w, a number both
            # builds can be compared on, and against the sheet, directly.
            # The sample is solitary fish AT their own cruise posture (aspect within 0.12
            # of the sheet's broadside extent). Yaw only ever LOWERS aspect, so a blob
            # ABOVE that reference cannot be one fish - it is a merged pair, which the
            # isolation test alone cannot catch because two touching fish are one
            # component (measured: a 137x73 candidate blob against a 104x57 single).
            dw = refs[key]["drawn_w"]
            best = [r for r in solo if abs(r["aspect"] - own) <= 0.12]
            over = [r for r in solo if r["aspect"] > own + 0.12]
            if best:
                implied = [r["h"] * dw / float(r["w"]) for r in best]
                fit[name] = (round(float(np.median(implied)), 1), len(best), dw,
                             round(float(np.percentile(implied, 25)), 1),
                             round(float(np.percentile(implied, 75)), 1))
                lines.append("      cell ruler - fish height in CELL px (both builds draw the same 105x85"
                             " cell, so this is depth-free):\n"
                             "        %.1f px (IQR %.1f-%.1f) from n=%d solitary fish at cruise posture"
                             "; the sheet's own alpha extent is %.1f px, ruler width %.1f px"
                             % (fit[name][0], fit[name][3], fit[name][4], len(best),
                                refs[key]["drawn_h"], dw))
                lines.append("        excluded as wider-than-broadside (merged pairs): %d of %d solitary"
                             " blobs; their median aspect %.2f vs the sheet's %.3f"
                             % (len(over), len(solo),
                                float(np.median([r["aspect"] for r in over])) if over else 0.0, own))
                fa_hue = med(best, "fan_hue")
                lines.append("        REAR LOBE (the FA09 defect, measured in the tank on n=%d fish):"
                             " hue %s deg  sat %s%%  val %s%%  vs body sat %s%%  val %s%%  -> the lobe is"
                             " %+.1f sat pts and %+.1f val pts vs the body"
                             % (len(best), fa_hue, round(med(best, "fan_sat") * 100, 1),
                                round(med(best, "fan_val") * 100, 1), round(med(best, "body_sat") * 100, 1),
                                round(med(best, "body_val") * 100, 1),
                                -100 * med(best, "fan_d_sat"), -100 * med(best, "fan_d_val")))
                colour[name] = (fa_hue, round(med(best, "fan_sat") * 100, 1),
                                round(med(best, "fan_val") * 100, 1),
                                round(med(best, "body_sat") * 100, 1))
        asp = [r["aspect"] for r in allb]
        lines.append("      aspect p50/p75/p90/max = %.2f / %.2f / %.2f / %.2f  "
                     "(upper tail = the broadside cruise posture)"
                     % (np.percentile(asp, 50), np.percentile(asp, 75), np.percentile(asp, 90), max(asp)))
        wide = sorted(allb, key=lambda r: -r["aspect"])[:max(1, len(allb) // 10)]
        lines.append("      broadside tail (top decile, n=%d): median aspect %.3f, median w x h %d x %d"
                     % (len(wide), med(wide, "aspect"), med(wide, "w"), med(wide, "h")))
        tail[name] = (med(wide, "aspect"), med(wide, "h"), len(wide))
        sh = refs[key]
        lines.append("      sheet->tank render delta: hue %+.1f deg  sat %+.1f%%  val %+.1f%%"
                     % (med(allb, "hue") - sh["hue"], med(allb, "sat") * 100 - sh["sat"],
                        med(allb, "val") * 100 - sh["val"]))
    sa, ca = med(rows["shipped"][1], "aspect"), med(rows["candidate"][1], "aspect")
    ta, tb = tail["shipped"], tail["candidate"]
    wa = refs["shipped cruise"]["warm"]
    wb = refs["candidate cruise"]["warm"]
    da, db = refs["shipped cruise"]["aspect"], refs["candidate cruise"]["aspect"]
    lines += ["", "PROFILE CHANGE AT RUNTIME SCALE (bbox aspect is depth-invariant: the runtime",
              "scales a fish uniformly, so only POSTURE moves it. Reference = the sheets'",
              "warm-mask aspect, i.e. the same measurement as the in-tank blobs):",
              "  drawn (alpha) extent   %.3f -> %.3f (%+.1f%%)  <- the real silhouette change"
              % (da, db, 100 * (db - da) / da),
              "  warm-mask reference    %.3f -> %.3f (%+.1f%%)" % (wa, wb, 100 * (wb - wa) / wa),
              "  in-tank, all postures  %.3f -> %.3f (%+.1f%%)" % (sa, ca, 100 * (ca - sa) / sa),
              "  in-tank, broadside     %.3f -> %.3f (%+.1f%%)   [n=%d / %d, tail vs own reference: "
              "%+.1f%% / %+.1f%%]"
              % (ta[0], tb[0], 100 * (tb[0] - ta[0]) / ta[0], ta[2], tb[2],
                 100 * (ta[0] - wa) / wa, 100 * (tb[0] - wb) / wb),
              "  broadside height in device px: %s -> %s (%+.1f%%)"
              % (ta[1], tb[1], 100 * (tb[1] - ta[1]) / ta[1])]
    if "shipped" in fit and "candidate" in fit:
        fa, fb = fit["shipped"], fit["candidate"]
        ha, hb = refs["shipped cruise"]["drawn_h"], refs["candidate cruise"]["drawn_h"]
        lines += ["", "HEIGHT ON THE RUNTIME'S OWN RULER (cell px; the runtime pastes the same 105x85",
                  "cell for both builds, so cell px is depth-free):",
                  "  shipped   in-tank %.1f px (IQR %.1f-%.1f, n=%d)   sheet extent %.1f px"
                  % (fa[0], fa[3], fa[4], fa[1], ha),
                  "  candidate in-tank %.1f px (IQR %.1f-%.1f, n=%d)   sheet extent %.1f px"
                  % (fb[0], fb[3], fb[4], fb[1], hb),
                  "  IN-TANK height change: %+.1f%%   (sheet extent says %+.1f%%)"
                  % (100 * (fb[0] - fa[0]) / fa[0], 100 * (hb - ha) / ha)]
    if "shipped" in colour and "candidate" in colour:
        ca_, cb_ = colour["shipped"], colour["candidate"]
        lines += ["", "THE CAUDAL FAN IN THE TANK (measured on solitary cruise-posture fish; the",
                  "sheet was measured over its own stored pixels, the tank puts water behind it):",
                  "  shipped   fan hue %s deg  sat %s%%  val %s%%   (body sat %s%%)" % ca_,
                  "  candidate fan hue %s deg  sat %s%%  val %s%%   (body sat %s%%)" % cb_,
                  "  change: hue %+.1f deg, sat %+.1f pts, val %+.1f pts"
                  % (cb_[0] - ca_[0], cb_[1] - ca_[1], cb_[2] - ca_[2])]
    digest = "\n".join(lines) + "\n"
    open(os.path.join(a.out, "tank_ab_digest.txt"), "w").write(digest)
    print(digest)

    picks = {n: pick_broadside(rows[n][1], refs[rows[n][0]]["warm"])
             for n in ("shipped", "candidate")}
    # detector self-check: box every detection on the busiest frame so the human can
    # see WHAT the numbers were measured on (detector-not-fish is the classic failure)
    for name in ("shipped", "candidate"):
        f, _ = max(per_frame[name], key=lambda t: t[1])
        bl, _ = blobs(f, bgs[name], lo, hi)
        n = overlay(f, bl, os.path.join(a.out, "tank_overlay_%s.png" % name), lo, hi)
        print("overlay %s: %d boxes on %s" % (name, n, os.path.basename(f)))
    tiles = []
    for name in ("shipped", "candidate"):
        p = picks[name]
        if not p:
            print("!! no fish blob detected for", name)
            continue
        src = os.path.join(rows[name][1][0]["dir"], p["file"])
        Image.open(src).convert("RGB").save(os.path.join(a.out, "tank_frame_%s.png" % name))
        c = crop(src, p["box"])
        c.save(os.path.join(a.out, "tank_crop_%s.png" % name))
        tiles.append((name, p, c, src))
    if len(tiles) == 2:
        cap_font = panel_font.load(panel_font.SANS_BOLD, 15, "caption")
        probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
        PAD, GAP, TOP = 20, 40, 12
        crop_caps = [
            "%s  %dx%d px  aspect %.2f  %s"
            % (name, p["w"], p["h"], p["aspect"], os.path.basename(src))
            for name, p, c, src in tiles
        ]
        crop_bbs = [probe.textbbox((0, 0), s, font=cap_font) for s in crop_caps]
        crop_col_ws = [max(t[2].width, bb[2] - bb[0]) for t, bb in zip(tiles, crop_bbs)]
        crop_cap_h = max(bb[3] - bb[1] for bb in crop_bbs)
        img_y = TOP + crop_cap_h + 12
        w = PAD + sum(crop_col_ws) + GAP * (len(tiles) - 1) + PAD
        ht = img_y + max(t[2].height for t in tiles) + PAD
        sheet = Image.new("RGB", (w, ht), (18, 24, 30))
        dr = ImageDraw.Draw(sheet)
        x = PAD
        for (name, p, c, src), cap, bb, cw in zip(tiles, crop_caps, crop_bbs, crop_col_ws):
            sheet.paste(c, (x, img_y))
            dr.text((x - bb[0], TOP - bb[1]), cap, font=cap_font, fill=(235, 240, 245))
            x += cw + GAP
        sheet.save(os.path.join(a.out, "tank_ab_crops.png"))
        # FAN EXHIBIT: the FA09 defect is the caudal lobe, so show one specimen per
        # build with the measured lobe region outlined - the number above it and the
        # eye get to agree or disagree on the same pixels.
        ex = []
        for name, p_, c, src in tiles:
            cru = [r for r in rows[name][1] if r.get("solo")
                   and abs(r["aspect"] - refs[rows[name][0]]["warm"]) <= 0.12]
            # a two-fish blob carries ~2x the pixels of a fish at the same depth, so the
            # area is the merge tell the aspect cannot catch (a pair stacked fore/aft keeps
            # a cruise-like aspect). Measured: the first exhibit pick was a 120x80 pair.
            if cru:
                ma = float(np.median([r["area"] for r in cru]))
                single = [r for r in cru if r["area"] <= 1.4 * ma] or cru
                big = max(single, key=lambda r: r["area"])
            else:
                big = p_
            cc = crop(os.path.join(big["dir"], big["file"]), big["box"], scale=6, pad=8)
            d2 = ImageDraw.Draw(cc)
            l, tp, r_, b_ = big["box"]
            w_ = r_ - l + 1
            band = max(2, int(round(0.22 * w_)))
            if big["fan_side"] == "L":
                x0, x1 = l - 8, l + band
            else:
                x0, x1 = r_ - band, r_ + 8
            d2.rectangle([(x0 - l + 8) * 6, 0, (x1 - l + 8) * 6, cc.height], outline=(90, 255, 255),
                         width=3)
            ex.append((name, big, cc))
        fan_caps = [
            "%s  caudal lobe outlined (cyan)  %dx%d px  %s"
            % (name, big["w"], big["h"], big["file"])
            for name, big, cc in ex
        ]
        fan_bbs = [probe.textbbox((0, 0), s, font=cap_font) for s in fan_caps]
        fan_col_ws = [max(e[2].width, bb[2] - bb[0]) for e, bb in zip(ex, fan_bbs)]
        fan_cap_h = max(bb[3] - bb[1] for bb in fan_bbs)
        fan_img_y = TOP + fan_cap_h + 12
        ew = PAD + sum(fan_col_ws) + GAP * (len(ex) - 1) + PAD
        eh = fan_img_y + max(e[2].height for e in ex) + PAD
        exi = Image.new("RGB", (ew, eh), (18, 24, 30))
        dr2 = ImageDraw.Draw(exi)
        x = PAD
        for (name, big, cc), cap, bb, cw in zip(ex, fan_caps, fan_bbs, fan_col_ws):
            exi.paste(cc, (x, fan_img_y))
            dr2.text((x - bb[0], TOP - bb[1]), cap, font=cap_font, fill=(235, 240, 245))
            x += cw + GAP
        exi.save(os.path.join(a.out, "tank_ab_fan.png"))
    print("wrote to %s: tank_ab_digest.txt tank_frame_<build>.png tank_crop_<build>.png "
          "tank_ab_crops.png" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
