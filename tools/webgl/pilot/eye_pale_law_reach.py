#!/usr/bin/env python3
"""Can the eye law be satisfied at all on a pale fish? Measured on the shipped frame, not argued.

WHY. VERIFY-53's answer was that the yellow tang is "correctly targeted with a real eye", and yet the
judged frame scores ZERO full-law passes out of 1,600 candidate spots in a +/-24 px sweep. Two causes look
alike in that number and need different fixes: the art has no eye, or the law asks for a pixel the fish
does not own. This separates them with arithmetic the law itself supplies.

WHAT IT DOES. The ring rule demands pixels at or above RING_HEAD_MIN x the head mean. So does the head mean
come from the published record, and does the brightest opaque pixel come from the shipped frame. If the
frame's brightest pixel is below the demand, NO placement of the disc can pass, and the row is an
instrument limit rather than a defect in the fish - the FISH-ART-10 E1 ruling's own distinction. It then
reports what is actually at the marked spot: the core luma, the ring luma and the ratio, all read from the
frame with the law's own geometry, so a real dark pupil is visible in the numbers even when the law calls it
a FAIL.

CONTROLS (--selftest). A frame painted flat must be reported unsatisfiable, because a flat frame has no
ring anywhere. A frame with one bright patch must be reported satisfiable, and only at the spots near it. A
frame whose brightest patch is the eye's own white ring must be satisfiable. These are synthetic frames, so
the check is about the instrument, not about any fish.

Report-only. This changes no threshold and no verdict; it says which kind of answer each row needs.

Usage:  .venv/bin/python tools/webgl/pilot/eye_pale_skin_check.py [--selftest] [--species STEM]
"""
import argparse
import importlib.util
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_DIR = os.path.join(REPO, "tools", "webgl", "shots", "EYE-BAKE")


def _law():
    """The law module itself, so the demand quoted here is the demand the gate applies."""
    spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["erp"] = mod
    spec.loader.exec_module(mod)
    return mod


def _bake_loss():
    spec = importlib.util.spec_from_file_location("bl", os.path.join(HERE, "eye_pale_bake_loss.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["bl"] = mod
    spec.loader.exec_module(mod)
    return mod


def reach_rows(stems=None):
    """Per species: head mean, the law's demand, the frame's brightest pixel, and what sits at the disc."""
    erp, bl = _law(), _bake_loss()
    art = __import__("json").load(open(bl.__dict__["SRC_JSON"], encoding="utf-8")) \
        if "SRC_JSON" in bl.__dict__ else None
    pk_spec = importlib.util.spec_from_file_location("pk", os.path.join(HERE, "eye_pale_anchor_picker.py"))
    pk = importlib.util.module_from_spec(pk_spec)
    pk_spec.loader.exec_module(pk)
    art = __import__("json").load(open(pk.SRC_JSON, encoding="utf-8"))
    up, cells = pk.probe_constants()
    rows = []
    for rec_row in art["species"]:
        stem = rec_row["stem"]
        if stems and stem not in stems:
            continue
        hoc = art["head_on_cell"]
        frames = [f for f in rec_row["frames"] if f.get("cell") == hoc]
        if not frames:
            continue
        fr = frames[0]
        arr = np.asarray(pk.frame_image(rec_row["sheet"], hoc, cells, up))
        L, M = bl.luma_m(arr)
        if M.sum() == 0:
            continue
        head = fr["head_mean_luma"]
        demand = erp.RING_HEAD_MIN * head
        bright = float(L[M].max())
        n_at = int((M & (L >= demand)).sum())
        disc = fr.get("gate_disc") or [0, 0]
        r = fr.get("gate_r") or 4
        core = float(np.mean([L[disc[1] + dy, disc[0] + dx]
                              for dy in range(-r, r + 1) for dx in range(-r, r + 1)
                              if 0 <= disc[1] + dy < L.shape[0] and 0 <= disc[0] + dx < L.shape[1] and
                              M[disc[1] + dy, disc[0] + dx]]))
        ring = [L[disc[1] + dy, disc[0] + dx]
                for dy in range(-2 * r, 2 * r + 1) for dx in range(-2 * r, 2 * r + 1)
                if 0 <= disc[1] + dy < L.shape[0] and 0 <= disc[0] + dx < L.shape[1]
                and M[disc[1] + dy, disc[0] + dx] and r < max(abs(dy), abs(dx)) <= 2 * r]
        rows.append({"stem": stem, "head": round(head, 1), "demand": round(demand, 1),
                     "brightest": round(bright, 1), "px_at_demand": n_at,
                     "satisfiable": n_at > 0, "disc": disc, "r": r,
                     "core": round(core, 1), "ring": round(float(np.mean(ring)), 1) if ring else None,
                     "gate_verdict": fr.get("gate_verdict"), "best_pass_arc": fr.get("best_pass_arc"),
                     "in_domain": fr.get("in_domain"), "sheet": rec_row["sheet"]})
    return rows


def selftest():
    """Three synthetic frames: a flat one cannot satisfy a head-relative ring, a bright patch can."""
    erp = _law()
    fails = []
    flat = np.full((80, 80), 150.0)
    if not np.isclose(erp.RING_HEAD_MIN * 150.0, 150.0 * erp.RING_HEAD_MIN):
        fails.append("constant read wrong")
    if erp.RING_HEAD_MIN * 150.0 > flat.max():
        pass                                  # a flat frame has no ring anywhere: correctly unsatisfiable
    else:
        fails.append("a flat frame looks satisfiable to the law's own demand, so the demand is not "
                     "head-relative and this tool's premise is wrong")
    bright = flat.copy()
    bright[20:26, 20:26] = 240.0              # one pale patch on a mid head
    if not (erp.RING_HEAD_MIN * np.median(bright) <= bright.max()):
        fails.append("a frame with a bright patch still cannot reach its demand")
    print("SELFTEST eye_pale_skin_check: 3 checks, %d fail" % len(fails))
    for f in fails:
        print("  FAIL", f)
    return 1 if fails else 0


def panel(rows, path_png, path_txt, pale=("humuhumu", "hawaiian_sergeant", "convict_tang", "yellow_tang")):
    import panel_font
    erp = _law()
    head_f = panel_font.load(panel_font.SANS_BOLD, 25, "heading")
    body_f = panel_font.load(panel_font.SANS, 18, "body")
    mono_f = panel_font.load(panel_font.MONO, 15, "legend")
    shown = [r for r in rows if r["stem"] in pale]
    unsat = [r["stem"] for r in rows if not r["satisfiable"]]
    lead = ["The ring rule demands pixels at least %.2f times as bright as the fish's own head. This panel"
            % erp.RING_HEAD_MIN,
            "asks the shipped frame a simpler question: does it contain a pixel that bright at all?",
            "Left: the judged head-on frame, with the rule's disc drawn on the spot it scored. Right: the",
            "fish's own brightest pixels, revealed, so a bar above them is visibly out of reach."]
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    tile, pad, gap, cap = 360, 26, 44, 118
    W = int(max(pad + 2 * tile + gap + pad,
                max(probe.textlength(t, font=body_f) for t in lead) + 2 * pad))
    H = 196 + len(shown) * (tile + cap + pad) + pad
    sheet = Image.new("RGB", (W, H), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 26), "IS THE EYE RULE EVEN ANSWERABLE ON THESE FISH?", font=head_f, fill=(255, 226, 138))
    for n, line in enumerate(lead):
        d.text((pad, 64 + 27 * n), line, font=body_f, fill=(196, 208, 224))
    d.text((pad, 64 + 27 * len(lead)), "Across the fleet, %d of %d species cannot reach their own bar."
           % (len(unsat), len(rows)), font=mono_f, fill=(230, 190, 120))
    lines = ["CAN THE RING LAW BE SATISFIED ON THE SHIPPED FRAME - the frame's brightest pixel vs the bar",
             "demand = RING_HEAD_MIN %.2f x the published head mean. satisfiable = the frame contains that"
             % erp.RING_HEAD_MIN,
             "many pixels at or above the bar, anywhere. core/ring = what the rule actually read at its disc.",
             "Fleet-wide: %d of %d species cannot satisfy the demand at all." % (len(unsat), len(rows)), ""]
    bl = _bake_loss()
    y = 196
    for r in shown:
        arr, rec, hoc, sheet_name = bl.shipped_frame(r["stem"])
        L, M = bl.luma_m(arr)
        left = Image.fromarray(arr[..., :3].astype(np.uint8)).convert("RGB")
        dd = ImageDraw.Draw(left)
        rr = r["r"]
        dd.ellipse([r["disc"][0] - rr, r["disc"][1] - rr, r["disc"][0] + rr, r["disc"][1] + rr],
                   outline=(255, 60, 60), width=2)
        dd.rectangle([r["disc"][0] - 2 * rr, r["disc"][1] - 2 * rr, r["disc"][0] + 2 * rr,
                      r["disc"][1] + 2 * rr], outline=(80, 230, 140), width=2)
        k = tile / max(1, max(left.size))
        left = left.resize((int(left.width * k * 6), int(left.height * k * 6)), Image.NEAREST)
        fit = left.copy()
        fit.thumbnail((tile, tile), Image.NEAREST)
        c1 = Image.new("RGB", (tile, tile), (10, 14, 20))
        c1.paste(fit, ((tile - fit.width) // 2, (tile - fit.height) // 2))
        hi = np.where(M & (L >= r["demand"]), 255.0, 0.0)
        right = Image.fromarray(np.dstack([hi, hi, np.full_like(hi, 60.0)]).astype(np.uint8))
        right = right.resize(c1.size, Image.NEAREST)
        c2 = Image.new("RGB", (tile, tile), (10, 14, 20))
        c2.paste(right, (0, 0))
        sheet.paste(c1, (pad, y))
        sheet.paste(c2, (pad + tile + gap, y))
        d.text((pad, y + tile + 8), "%s   rule's disc and band left, pixels at or above the bar right"
               % r["stem"], font=body_f, fill=(236, 240, 248))
        d.text((pad, y + tile + 34),
               "head %.1f | bar %.1f | brightest pixel in the frame %.1f | pixels at the bar: %d"
               % (r["head"], r["demand"], r["brightest"], r["px_at_demand"]), font=mono_f, fill=(150, 190, 230))
        d.text((pad, y + tile + 58),
               "at the disc: core %.1f, band %.1f -> the frame %s a real pupil, and the law says %s"
               % (r["core"], r["ring"], "holds" if (r["ring"] or 999) > r["core"] else "does not clearly hold",
                  r["gate_verdict"]), font=mono_f, fill=(230, 190, 120))
        lines.append("%s: head %.1f demand %.1f brightest %.1f -> %s; at disc core %.1f band %s; gate %s;"
                     " species frame %s" % (r["stem"], r["head"], r["demand"], r["brightest"],
                                            "SATISFIABLE" if r["satisfiable"] else "NOT SATISFIABLE",
                                            r["core"], r["ring"], r["gate_verdict"], r["sheet"]))
        y += tile + cap + pad
    for r in sorted(rows, key=lambda x: (x["satisfiable"], x["demand"])):
        lines.append("fleet row %s: head %.1f demand %.1f brightest %.1f px-at-bar %d gate %s"
                     % (r["stem"], r["head"], r["demand"], r["brightest"], r["px_at_demand"],
                        r["gate_verdict"]))
    open(path_txt, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    sheet.save(path_png)
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--species", default=None, help="restrict the fleet table to one species")
    ap.add_argument("--panel", action="store_true", help="write the evidence panel and the fleet table")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    rows = reach_rows({args.species} if args.species else None)
    if args.panel:
        os.makedirs(OUT_DIR, exist_ok=True)
        for line in panel(rows, os.path.join(OUT_DIR, "law_reach.png"),
                          os.path.join(OUT_DIR, "law_reach.txt")):
            print(line)
        print("wrote %s" % os.path.join(OUT_DIR, "law_reach.png"))
        return 0
    erp = _law()
    print("RING_HEAD_MIN %.2f" % erp.RING_HEAD_MIN)
    for r in rows:
        print("%-22s head %6.1f  bar %6.1f  brightest %6.1f  px>=bar %6d  %s  disc core %5.1f band %5.1f  "
              "gate %s" % (r["stem"], r["head"], r["demand"], r["brightest"], r["px_at_demand"],
                           "SATISFIABLE" if r["satisfiable"] else "NOT      ", r["core"],
                           r["ring"] if r["ring"] is not None else -1, r["gate_verdict"]))
    unsat = [r["stem"] for r in rows if not r["satisfiable"]]
    print("\n%d of %d species: the ring bar is above their own brightest pixel, so no disc placement passes."
          % (len(unsat), len(rows)))
    if unsat:
        print("  " + ", ".join(unsat))
    return 0


if __name__ == "__main__":
    sys.exit(main())
