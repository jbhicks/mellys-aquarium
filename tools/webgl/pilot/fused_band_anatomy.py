#!/usr/bin/env python3
"""FUSED-BAND anatomy: is the puffer's eye row fused paint, or an eye the width rule cannot see?

The BOARD row says the cause is UNMEASURED. `stripebelly_puffer` is the only species left failing a
shipped eye rung, and it fails the misleadingly-named one: `fused band (eye row lacks bright gap)`. Its
ring rung PASSES. So either the paint really is one dark mass across the eye row, or the rule is being
mis-reported - and until somebody establishes which, no art may be touched.

Read the shipped rule first (probe.py:635-643): that literal is emitted for ANY cell that passes the
ring law and then has fewer than TWO dark segments wide enough to count as eyes. It does not assert
fusion; it asserts "too few qualifying segments". Two completely different causes print the same string:

  FUSED PAINT - the eye and its neighbour are one dark mass, so no bright gap splits them.
  BELOW FLOOR - an eye that is present and separated, but narrower than SEG_MIN_W x head-row width, so
               the rule never counts it as a segment at all.

This tool tells them apart, using the shipped rule's own arithmetic (it imports `eye_readability_probe`
and calls `_eval_eye_row`; it reimplements nothing) plus one quantity the published record does not hold:
how wide the pupil's OWN dark cluster is, measured against the eye diameter the ring law itself settled
on. A mass that runs 11x past the eye is fused paint. A cluster smaller than the eye is not paint at all -
it is an eye too small to be counted.

Attestation comes first and is strict: the replayed band, anchor, head width, segments and gap-column
count must equal the published gate record, or the tool stops rather than report.

Report-only. It writes a panel and a readings digest. It does not touch art, thresholds, the gate
record, or any verdict, and it does not change what the shipped rule prints for anybody else.

    .venv/bin/python tools/webgl/pilot/fused_band_anatomy.py             # anatomy + panel + readings
    .venv/bin/python tools/webgl/pilot/fused_band_anatomy.py --selftest  # planted controls
    .venv/bin/python tools/webgl/pilot/fused_band_anatomy.py --fleet     # cross-species check
"""

import importlib.util
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "tools", "webgl", "shots", "FUSED-BAND")
GATE = os.path.join(HERE, "eye_readability_gate.json")
SPECIES = "stripebelly_puffer_r"
# A dark cluster "runs past the eye" when it is this many times the disc diameter the ring law chose.
# Measured, not guessed: 11.6x for a planted fused band, 0.67-1.1x for eyes, see --selftest.
FUSED_OVER_EYE = 2.0
# Panel layout: the eye-band crop is only ~470 px wide, so a narrow canvas is what forced the first
# build's captions off its edge. 820 px is the width at which the longest caption wraps to two lines at
# 16 px bold (measured on the render); a caption that needs more than MAX_CAP_LINES is refused rather
# than turned into a paragraph nobody reads.
MIN_CANVAS_W = 820
MAX_CAP_LINES = 3


def _load_sibling(pname, fname):
    """Load another pilot tool by file name (they are scripts, not an installed package)."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    spec = importlib.util.spec_from_file_location(pname, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[pname] = mod
    spec.loader.exec_module(mod)
    return mod


def _probe():
    """The shipped rung as a module (it is a script, not an installed package)."""
    return _load_sibling("eye_readability_probe", "eye_readability_probe.py")


# Never ImageDraw's default face: `load` raises instead of falling back, and font-guard reads this file.
_pf = _load_sibling("pf_fusedband", "panel_font.py")


def load_species(rec_key=SPECIES):
    gate = json.load(open(GATE, encoding="utf-8"))
    return gate["species"][rec_key], gate


def scale_up(probe, arr):
    """6x the way the shipped probe does it, -> (luma, silhouette, head mean luma)."""
    big = np.asarray(Image.fromarray(arr).resize((arr.shape[1] * probe.UP, arr.shape[0] * probe.UP),
                                                 Image.NEAREST))
    M = big[..., 3] > probe.ALPHA
    L = probe.lum(big)
    return L, M, float(L[M].mean())


def bright_cols(probe, L, M, dark, y0, y1, Hm):
    """The rung's gap law over rows y0..y1: a column is bright when the MAX non-dark luma in the band
    clears GAP_HEAD_MIN x head mean. Note the `max` - that is the whole band voting, not the row."""
    bright = np.zeros(L.shape[1], bool)
    for x in range(L.shape[1]):
        sel = M[y0:y1 + 1, x] & ~dark[y0:y1 + 1, x]
        if sel.any():
            bright[x] = float(L[y0:y1 + 1, x][sel].max()) >= probe.GAP_HEAD_MIN * Hm
    return bright


def split_clusters(probe, dark, y0, y1, hw, bright):
    """-> (clusters, floor px). Mirrors the rung's loop exactly: raw dark column clusters, the bright
    columns falling INSIDE them, the pieces left after the gap law cuts them, and which pieces clear the
    floor. Exposed for reading, not re-derived with different rules."""
    floor = max(2, int(round(probe.SEG_MIN_W * hw)))
    out = []
    for (a, b, _n) in probe.clusters_in_band(dark, (y0, y1), hw):
        inside = [x for x in range(a, b + 1) if bright[x]]
        pieces, cur = [], None
        for x in range(a, b + 1):
            if bright[x]:
                if cur:
                    pieces.append(cur)
                cur = None
            else:
                cur = [x, x] if cur is None else [cur[0], x]
        if cur:
            pieces.append(cur)
        widths = [p[1] - p[0] + 1 for p in pieces]
        out.append({"x0": a, "x1": b, "w": b - a + 1, "bright_inside": len(inside),
                    "piece_widths": widths, "qualified": [w for w in widths if w >= floor]})
    return out, floor


def analyse_arrays(probe, L, M, Hm, cx, cy, r, band_rows=None):
    """Anatomy of an eye row from arrays + the L1 anchor. Shared by the shipped-art path and by the
    planted controls, so a control tests the classifier instead of a second copy of the arithmetic."""
    dark = M & (L <= probe.CORE_HEAD_MAX * Hm)
    b0, b1 = band_rows if band_rows is not None else (cy - r, cy + r)
    b0, b1 = max(0, b0), min(L.shape[0] - 1, b1)
    hw = int(M[b0:b1 + 1].any(axis=0).sum())
    bright = bright_cols(probe, L, M, dark, b0, b1, Hm)
    clusters, floor = split_clusters(probe, dark, b0, b1, hw, bright)
    pupil = next((c for c in clusters if c["x0"] <= cx <= c["x1"]), None)
    segs = [c for c in clusters if c["qualified"]]
    rows = []
    for y in range(max(0, b0 - 1), min(L.shape[0] - 1, b1 + 2)):
        # M[y:y+1], not M[y]: a single row sliced 1-D collapses under .any(axis=0) to a SCALAR, which
        # made every per-row head width here read 1 px until it was caught on the printed table.
        hw_y = int(M[y:y + 1].any(axis=0).sum())
        cl_y, floor_y = split_clusters(probe, dark, y, y, hw_y,
                                       bright_cols(probe, L, M, dark, y, y, Hm))
        rows.append({"y": y, "in_band": b0 <= y <= b1, "head_row_w": hw_y, "floor_px": floor_y,
                     "clusters": len(cl_y),
                     "qualified": sum(1 for c in cl_y if c["qualified"]),
                     "pupil_pieces": next((c["piece_widths"] for c in cl_y if c["x0"] <= cx <= c["x1"]),
                                          None)})
    return {"band_rows": (b0, b1), "head_row_w": hw, "bright": bright, "clusters": clusters,
            "floor_px": floor, "pupil_cluster": pupil, "segments": segs,
            "dark": dark,
            "seg_on_pupil": [c for c in segs if c["x0"] <= cx <= c["x1"]],
            "nearest_seg_dist": min((min(abs(cx - c["x0"]), abs(cx - c["x1"])) for c in segs),
                                    default=None),
            "disc_dia": 2 * r + 1,
            "pupil_over_disc": (pupil["w"] / (2 * r + 1.0)) if pupil else None,
            "rows": rows, "band_row_widths": sorted({rw["head_row_w"] for rw in rows})}


def analyse(probe, rec):
    """Replay the shipped rung on the shipped bytes, attesting the replay against the published record."""
    m = rec["measure"]
    cx, cy, r = m["disc"]["pos"][0], m["disc"]["pos"][1], m["disc"]["r"]
    arr = probe.split_cells(os.path.join(probe.FISH, rec["sheet"]))[rec["head_on_cell"]]
    L, M, Hm = scale_up(probe, arr)
    dark = M & (L <= probe.CORE_HEAD_MAX * Hm)
    eye_row, l2 = probe._eval_eye_row(L, M, dark, cy, r, Hm)

    pub = m["eye_row"]
    attest = {
        "band_rows": list(eye_row["band_rows"]) == list(pub["band_rows"]),
        "head_row_w": eye_row["head_row_w"] == pub["head_row_w"],
        "segments": eye_row["segments"] == pub["segments"],
        "gap_columns": eye_row["gap_columns"] == pub["gap_columns"],
        "head_mean_luma": round(Hm, 1) == m["head_mean_luma"],
        "verdict_l2": bool(l2) == (m["l2"] is True),
    }
    if not all(attest.values()):
        raise SystemExit("FUSED-BAND: replay does not match the published gate record (%s) - the art "
                         "bytes or the rule's constants moved, so nothing below this line can be quoted"
                         % ", ".join(k for k, v in attest.items() if not v))
    ana = analyse_arrays(probe, L, M, Hm, cx, cy, r, band_rows=tuple(eye_row["band_rows"]))
    ana.update({"eye_row": eye_row, "attestation": attest, "Hm": Hm, "anchor": (cx, cy, r),
                "published_segments": eye_row["segments"], "l2": bool(l2), "gate_reason": m.get("reason"),
                "l1": bool(m.get("l1"))})
    return ana


def classify_cell(probe, arr):
    """Classify any cell (used by the planted controls): run the shipped law, then read its anatomy."""
    m = probe.measure_cell(arr)
    L, M, Hm = scale_up(probe, arr)
    disc = m.get("disc") or {}
    if not disc.get("pos"):
        return m, None
    ana = analyse_arrays(probe, L, M, Hm, disc["pos"][0], disc["pos"][1], disc.get("r") or 0)
    ana.update({"anchor": (disc["pos"][0], disc["pos"][1], disc.get("r") or 0), "l2": bool(m.get("l2")),
                "gate_reason": m.get("reason"), "l1": bool(m.get("l1")), "eye_row": m.get("eye_row")})
    return m, ana


def verdict(a, probe):
    """Name the cause. Refuses to say 'fusion' unless the paint itself is the wide thing."""
    if a is None:
        return "no anchor", ("the ring law found no eye-sized dark disc, so there is no eye row to "
                             "measure - an instrument gap, never an art verdict")
    if not a["l2"] and not a["l1"]:
        return "not the eye row's fault", ("the RING rung failed first (%s), so this cell's label never "
                                          "came from the band at all" % str(a["gate_reason"])[:60])
    pup = a["pupil_cluster"]
    if pup is None:
        return "no dark cluster at the anchor", ("the L1 anchor does not sit in dark paint, so the eye-row "
                                                "law is aimed at the wrong pixel")
    if a["l2"]:
        return "row PASSES the rung", ("the pupil's cluster is %d px against a %d px floor and the row has "
                                       "two or more segments - no defect" % (pup["w"], a["floor_px"]))
    if pup["w"] >= a["floor_px"] and a["pupil_over_disc"] >= FUSED_OVER_EYE:
        return "fused paint", ("the pupil's dark cluster is %d px, %.1fx the eye diameter the ring law "
                               "chose, so the paint runs well past the eye into one mass: this is what the "
                               "rung's name actually means" % (pup["w"], a["pupil_over_disc"]))
    if pup["w"] < a["floor_px"]:
        return "eye below the width floor (not fusion)", (
            "the pupil's dark cluster is %d px at 6x (%.3f of the %d px head row) against a floor of %d "
            "px, which is SEG_MIN_W %.2f x HEAD width - so no band selection or gap tuning can make it a "
            "segment, and the rung's 'lacks bright gap' wording is not the cause. The nearest segment it "
            "did accept is %s px away" % (pup["w"], pup["w"] / a["head_row_w"], a["head_row_w"],
                                          a["floor_px"], probe.SEG_MIN_W, a["nearest_seg_dist"]))
    return "row lacks a second separate feature (not a fused mass)", (
        "the pupil's cluster is %d px, only %.2fx the eye, so it is an eye and not a mass; the row still "
        "fails because nothing else in it qualifies" % (pup["w"], a["pupil_over_disc"]))


# ------------------------------------------------------------------ fleet cross-check
def fleet(gate):
    """How general is the finding? Read the PUBLISHED records for every species (nothing re-measured).

    If the eye-row law were the eye-detecting test it is named as, every cell it passed would have an
    accepted segment sitting on its own measured pupil. Count the ones that do not.
    """
    rows = []
    for key, rec in sorted(gate["species"].items()):
        m = rec.get("measure") or {}
        if not isinstance(m, dict) or "eye_row" not in m or "disc" not in m:
            continue
        cx = m["disc"]["pos"][0]
        segs = m["eye_row"].get("segments") or []
        inside = any(s["x0"] <= cx <= s["x1"] for s in segs)
        dist = min((min(abs(cx - s["x0"]), abs(cx - s["x1"])) for s in segs), default=None)
        rows.append({"key": key, "n_seg": m["eye_row"].get("n_segments", 0), "seg_on_pupil": inside,
                     "dist": dist, "l2": m.get("l2"), "verdict": rec.get("verdict"),
                     "reason": m.get("reason")})
    passed = [r for r in rows if r["l2"] is True]
    fused_label = [r for r in rows if "fused band" in str(r["reason"])]
    return {"records": len(rows), "l2_pass": len(passed),
            "l2_pass_seg_on_pupil": sum(1 for r in passed if r["seg_on_pupil"]),
            "fused_band_label": [(r["key"], r["n_seg"], r["verdict"]) for r in fused_label],
            "rows": rows}


def fleet_table(path, gate):
    """Write the per-record fleet table (the numbers behind the headline count) and return the aggregates.

    `fleet()` is called once and its own rows are written, so the served table and the printed summary are
    the same computation - the reason the selftest plants a synthetic gate here is that a hardcoded headline
    would still print 16/10/5 on a fixture that says otherwise.
    """
    f = fleet(gate)
    when = subprocess.run(["date", "+%Y-%m-%d %H:%M"], capture_output=True, text=True).stdout.strip()
    lines = ["FUSED-BAND fleet: the eye-row law's own published records, per species",
             "Captured %s by tools/webgl/pilot/fused_band_anatomy.py --fleet (report-only)." % when,
             "Reads `eye_readability_gate.json` only: nothing here is re-measured, and no threshold is",
             "changed by this file.",
             "",
             "If the eye-row law were the eye test its name implies, every cell it passed would have a",
             "segment sitting on the pupil that the ring law (L1) measured for that same cell.",
             "",
             "%-22s %-6s %-5s %-4s %-11s %s" % ("species", "L2", "verdict", "segs", "seg on pupil",
                                                 "nearest accepted segment edge (6x px)"),
             "-" * 96]
    for r in f["rows"]:
        lines.append("%-22s %-6s %-5s %-4d %-11s %s"
                     % (r["key"], r["l2"], r["verdict"], r["n_seg"],
                        "YES" if r["seg_on_pupil"] else "no",
                        "-" if r["dist"] is None else str(r["dist"])))
    striped = sorted(r["key"] for r in f["rows"] if r["l2"] is True and not r["seg_on_pupil"])
    lines += ["", "TOTALS  %d records, %d pass the eye-row law, of those %d have an accepted segment on "
              "their own measured pupil" % (f["records"], f["l2_pass"], f["l2_pass_seg_on_pupil"]),
              "Carrying the 'fused band' label: %s" % (", ".join(x[0] for x in f["fused_band_label"])
                                                       or "none"),
              "Passing WITHOUT a segment on the pupil: %s" % (", ".join(striped) or "none"),
              "", "Read with the V-58 card on the review hub and DEVLOG 18az."]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return f, len(lines)


# ------------------------------------------------------------------ panel
def _wrap(draw, text, font, max_w):
    """Greedy word wrap measured with the SAME font that will draw it, so a caption can never be
    clipped by the canvas the way an unwrapped one was when this panel first shipped."""
    out, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return out


def panel(probe, rec, a, path, captions=None):
    """Three tiles of the SAME crop: the art, what the rung accepted, and how far short the eye is.

    Text is drawn through `panel_font`, which raises rather than falling back: the first build of this
    panel used ImageDraw's default bitmap face and its long captions ran off the narrow canvas, and both
    faults were invisible to the tool's own exit code (font-guard is what caught the face). A caption that
    still will not fit after wrapping is a hard error, never a clipped pixel.
    """
    cx, cy, r = a["anchor"]
    b0, b1 = a["eye_row"]["band_rows"]
    UP = probe.UP
    arr = probe.split_cells(os.path.join(probe.FISH, rec["sheet"]))[rec["head_on_cell"]]
    x0n, x1n = 165 // UP - 2, 452 // UP + 2
    y0n, y1n = max(0, b0 // UP - 5), min(arr.shape[0], b1 // UP + 6)
    scale = 9
    crop = arr[y0n:y1n, x0n:x1n]
    base = np.asarray(Image.fromarray(crop).convert("RGB").resize(
        ((x1n - x0n) * scale, (y1n - y0n) * scale), Image.NEAREST))
    W, H = base.shape[1], base.shape[0]

    def X(x6):
        return (x6 // UP - x0n) * scale

    default_caps = (
        "A  THE SHIPPED ART: the head-on cell, rows %d-%d of the eye band, 9x" % (b0, b1),
        "B  WHAT THE RUNG ACCEPTED: red is the one segment wide enough to count, blue is where the eye "
        "actually is",
        "C  WHAT THE FLOOR DEMANDS: blue is the eye, yellow brackets are the width a segment must reach "
        "to be counted")
    caps_in = list(captions) if captions else list(default_caps)
    tiles = []
    for cap, kind in zip(caps_in, ("art", "rung", "floor")):
        img = Image.fromarray(np.dstack([base, np.full(base.shape[:2], 255, np.uint8)]), "RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        if kind == "rung":
            for s in a["published_segments"]:
                d.rectangle([X(s["x0"]), 0, X(s["x1"] + 1), H], outline=(255, 90, 90, 255), width=4)
        if kind in ("rung", "floor"):
            px, py = X(cx) + scale // 2, (cy - y0n) * scale + scale // 2
            d.ellipse([px - 14, py - 14, px + 14, py + 14], outline=(90, 200, 255, 255), width=4)
            d.line([px, 0, px, H], fill=(90, 200, 255, 140), width=2)
        if kind == "floor":
            px = X(cx) + scale // 2
            half = a["floor_px"] // UP * scale / 2.0
            for sgn in (-1, 1):
                xx = px + sgn * half
                d.line([xx, 4, xx, H - 4], fill=(255, 215, 80, 255), width=4)
                d.line([px, 4, xx, 4], fill=(255, 215, 80, 255), width=4)
                d.line([px, H - 4, xx, H - 4], fill=(255, 215, 80, 255), width=4)
        tiles.append((cap, img))

    head_f = _pf.load(_pf.SANS_BOLD, 22, "band panel title")
    cap_f = _pf.load(_pf.SANS_BOLD, 16, "band panel caption")
    num_f = _pf.load(_pf.MONO, 15, "band panel numbers")
    pad = 18
    # The canvas width is decided BEFORE the text is wrapped, and the text area is derived from it - the
    # other order (wrap to a guessed width, then size the canvas to the lines) left a 4 px overhang that
    # the geometry control below caught, because the area the words were fitted to was wider than the
    # canvas that got built. The art is only ~470 px wide, so the panel is as wide as its words need.
    canvas_w = max(W + 2 * pad, MIN_CANVAS_W)
    text_w = canvas_w - 2 * pad
    measure = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    title = "FUSED-BAND LANE: what the eye-row rule rejected on %s" % rec["sheet"]
    sub = ("Eye %d px wide at 6x vs a %d px floor | head row %d px | accepted segment %s px from the eye"
           % (a["pupil_cluster"]["w"], a["floor_px"], a["head_row_w"], a["nearest_seg_dist"]))
    title_lines = _wrap(measure, title, head_f, text_w)
    sub_lines = _wrap(measure, sub, num_f, text_w)
    caps = [(cap, _wrap(measure, cap, cap_f, text_w)) for cap, _ in tiles]

    # Every line the panel will draw, measured with the face that draws it. A wrapped line can still be
    # too wide when it holds one unbreakable word, and the failure mode is a label drawn off the edge.
    plan = [(ln, head_f) for ln in title_lines] + [(ln, num_f) for ln in sub_lines]
    plan += [(ln, cap_f) for _, lines in caps for ln in lines]
    widths = [(ln, float(measure.textlength(ln, font=f))) for ln, f in plan]
    over = [x for x in widths if x[1] > text_w]
    if over:
        raise SystemExit("FUSED-BAND panel: %d text line(s) still wider (%.0f px) than the %d px text "
                         "area after wrapping, e.g. %r - that label would be drawn off the canvas edge"
                         % (len(over), over[0][1], text_w, over[0][0][:64]))
    deep = [(cap, len(lines)) for cap, lines in caps if len(lines) > MAX_CAP_LINES]
    if deep:
        raise SystemExit("FUSED-BAND panel: caption %r wraps to %d lines (bar %d) - shorten it rather "
                         "than bury the art under a paragraph" % (deep[0][0][:48], deep[0][1], MAX_CAP_LINES))

    def bar_h(lines, font):
        asc, desc = font.getmetrics()
        return len(lines) * (asc + desc) + 12

    bars = [(title_lines, head_f, bar_h(title_lines, head_f)),
            (sub_lines, num_f, bar_h(sub_lines, num_f))]
    total = pad
    for _, _, h in bars:
        total += h + 8
    for _, ls in caps:
        total += bar_h(ls, cap_f) + 4 + H + pad
    out = Image.new("RGBA", (canvas_w, total), (16, 42, 54, 255))
    d = ImageDraw.Draw(out, "RGBA")
    y = pad
    for lines, font, h in bars:
        for ln in lines:
            d.text((pad, y), ln, font=font, fill=(230, 242, 239) if font is head_f else (148, 205, 230))
            y += font.getmetrics()[0] + font.getmetrics()[1]
        y += 8
    for (cap, lines), (_t, img) in zip(caps, tiles):
        yy = y
        for ln in lines:
            d.text((pad, yy), ln, font=cap_f, fill=(167, 243, 208))
            yy += cap_f.getmetrics()[0] + cap_f.getmetrics()[1]
        y += bar_h(lines, cap_f) + 4
        out.alpha_composite(img, ((canvas_w - W) // 2, y))
        y += H + pad
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.convert("RGB").save(path)
    # Returned, not just drawn: a caption that cannot fit its own canvas is a layout fault an exit code
    # is blind to, so --selftest measures the geometry instead of trusting the render.
    return {"size": out.size, "canvas_w": canvas_w, "text_w": text_w,
            "max_line_px": max(w for _, w in widths), "n_lines": len(widths),
            "max_cap_lines": max(len(ls) for _, ls in caps)}


def digest(probe, rec, a, label, path):
    lab, why = verdict(a, probe)
    lines = ["FUSED-BAND anatomy readings - %s, cell %d, captured %s"
             % (rec["sheet"], rec["head_on_cell"],
                subprocess.run(["date", "+%Y-%m-%d %H:%M"], capture_output=True,
                               text=True).stdout.strip()),
             "Instrument: tools/webgl/pilot/fused_band_anatomy.py (report-only)",
             "", "ATTESTATION - replayed through the shipped _eval_eye_row, field for field:",
             "  band rows        %s" % (a["eye_row"]["band_rows"],),
             "  head-row width   %d px (6x space)" % a["eye_row"]["head_row_w"],
             "  segments         %s" % a["published_segments"],
             "  gap columns      %d" % a["eye_row"]["gap_columns"],
             "  head mean luma   %.1f   published gate reason: %s"
             % (a["Hm"], a["gate_reason"]),
             "  -> matches eye_readability_gate.json exactly: PASS",
             "", "THE EYE:",
             "  L1 anchor        x=%d y=%d r=%d  (disc diameter %d px = %.1f native px)"
             % (a["anchor"][0], a["anchor"][1], a["anchor"][2], a["disc_dia"],
                a["disc_dia"] / float(probe.UP)),
             "  pupil's own dark cluster in the band: %s px  (%.3f of head-row width)"
             % (a["pupil_cluster"]["w"], a["pupil_cluster"]["w"] / float(a["head_row_w"])),
             "  cluster / disc diameter = %.2f  (a fused mass runs past the eye; see FUSED_OVER_EYE)"
             % a["pupil_over_disc"],
             "", "THE FLOOR:",
             "  SEG_MIN_W %.2f x %d px head row = %d px a segment must reach"
             % (probe.SEG_MIN_W, a["head_row_w"], a["floor_px"]),
             "  the eye is %d px, i.e. %.2f x SHORT of the floor"
             % (a["pupil_cluster"]["w"], a["floor_px"] / float(a["pupil_cluster"]["w"])),
             "  accepted segment nearest the pupil: %s px away" % a["nearest_seg_dist"],
             "", "DARK CLUSTERS IN THE BAND (6x columns, bright-gap split applied):"]
    for c in a["clusters"]:
        tag = ""
        if a["pupil_cluster"] and c["x0"] == a["pupil_cluster"]["x0"]:
            tag = "   <== the eye"
        elif c["qualified"]:
            tag = "   <== the segment the rung accepted"
        lines.append("  x %4d-%4d  w=%3d  bright cols inside=%2d  pieces=%-12s%s"
                     % (c["x0"], c["x1"], c["w"], c["bright_inside"],
                        ",".join(str(w) for w in c["piece_widths"]) or "-", tag))
    lines += ["", "BAND vs SINGLE ROW (rows measured one at a time, same pixels):",
              "  %-5s %-10s %-8s %-9s %s" % ("row", "head_row_w", "floor", "qualifying",
                                             "pupil's pieces")]
    for rw in a["rows"]:
        lines.append("  %-5d %-10d %-8d %-9d %s%s"
                     % (rw["y"], rw["head_row_w"], rw["floor_px"], rw["qualified"], rw["pupil_pieces"],
                        "   <== pupil row" if rw["y"] == a["anchor"][1]
                        else ("" if rw["in_band"] else "   (context row, outside the published band)")))
    lines += ["  distinct head-row widths inside the published band: %s" % a["band_row_widths"],
              "", "VERDICT: %s" % lab, "  %s" % why, ""]
    open(path, "w", encoding="utf-8").write("\n".join(lines))
    return lab, why


def selftest(probe):
    st = importlib.util.spec_from_file_location(
        "eye_readability_selftest", os.path.join(HERE, "eye_readability_selftest.py"))
    stm = importlib.util.module_from_spec(st)
    st.loader.exec_module(stm)
    ok, notes = 0, []

    def check(label, cond, detail=""):
        nonlocal ok
        ok += 1 if cond else 0
        notes.append((label, bool(cond), detail))

    def lab_of(arr):
        _m, ana = classify_cell(probe, arr)
        return verdict(ana, probe)[0], ana

    # 1. A planted fused mass: the rung's label and this classifier must AGREE that it is fusion.
    (lab_f, _a_f) = lab_of(stm._make_synth_head(fused=True))
    m_f = probe.measure_cell(stm._make_synth_head(fused=True))
    c1 = lab_f == "fused paint" and "fused band" in str(m_f.get("reason"))
    check("planted fused mass is called fused paint by both the shipped rung and this classifier", c1,
          "%s / %s" % (lab_f, str(m_f.get("reason"))[:28]))

    # 2. THE DECIDING CONTROL. A planted cell with one eye, a bright ring, and NOTHING fused, at three
    #    head widths: the shipped rung prints the puffer's exact string for all of them, while this
    #    classifier must refuse to call any of them fusion. If it cannot, the label carries information
    #    I am not entitled to add.
    def head_with_eye(wid, exr=2):
        a2 = np.zeros((60, wid, 4), np.uint8)
        yy, xx = np.mgrid[:60, :wid]
        hd = ((xx - wid / 2.0) / (wid / 2.0 - 2.0)) ** 2 + ((yy - 30) / 22.0) ** 2 <= 1.0
        a2[hd] = [92, 92, 92, 255]
        ex = int(wid * 0.78)
        d2 = (xx - ex) ** 2 + (yy - 26) ** 2
        a2[hd & (d2 > 3.5 ** 2) & (d2 <= 7.0 ** 2)] = [200, 200, 200, 255]
        a2[hd & (np.abs(xx - ex) <= exr) & (np.abs(yy - 26) <= exr)] = [25, 25, 25, 255]
        return a2

    labs, reasons = [], []
    for wid in (60, 90, 120):
        (lab, _an) = lab_of(head_with_eye(wid))
        labs.append(lab)
        reasons.append(str(probe.measure_cell(head_with_eye(wid)).get("reason")))
    c2 = all("fused band" in x for x in reasons) and all(x != "fused paint" for x in labs)
    check("planted fault: an un-fused eye is printed as 'fused band' by the shipped rule at three head "
          "widths, and this classifier never calls it fusion", c2, "; ".join(labs))

    # 3. The floor scales with the HEAD, not the eye: identical painted eye, wider head, and the eye
    #    stops being countable. That is the puffer's cause if control 2 holds.
    _l60, a60 = lab_of(head_with_eye(60))
    _l120, a120 = lab_of(head_with_eye(120))
    eye60, eye120 = a60["pupil_cluster"]["w"], a120["pupil_cluster"]["w"]
    f60, f120 = a60["floor_px"], a120["floor_px"]
    c3 = (eye60 == eye120      # the identical painted eye measures the same width on both heads
          and f120 > f60       # while the floor grows with head width
          and eye60 >= f60     # so it counts as a segment on the narrow head
          and eye120 < f120)   # and does not on the wide one
    check("planted fault: the same painted eye measures the same width on both heads while the floor "
          "grows with head width, so 'below the floor' is a property of the head", c3,
          "eye %d/%d px, floor %d/%d px" % (a60["pupil_cluster"]["w"], a120["pupil_cluster"]["w"],
                                            a60["floor_px"], a120["floor_px"]))

    # 4. A passing fish must be classified as passing (the classifier must not manufacture defects).
    (lab_ok, _a_ok) = lab_of(stm._make_synth_head())
    c4 = lab_ok == "row PASSES the rung"
    check("planted control: the separated synthetic head PASSES and is not re-labelled as any defect",
          c4, lab_ok)

    # 5. Attestation must be able to fail: doctor the published record the tool compares itself against.
    rec, _gate = load_species()
    for field, mutate in (("gap_columns", lambda e: e.__setitem__("gap_columns", e["gap_columns"] + 7)),
                          ("segments", lambda e: e.__setitem__("segments", [])),
                          ("band_rows", lambda e: e.__setitem__("band_rows", [e["band_rows"][0] + 2,
                                                                              e["band_rows"][1]]))):
        bad = json.loads(json.dumps(rec))
        mutate(bad["measure"]["eye_row"])
        try:
            analyse(probe, bad)
            refused = False
        except SystemExit:
            refused = True
        check("planted fault: a published record doctored in %s makes the tool refuse to report" % field,
              refused)

    # 6. A cell the ring law cannot anchor is an instrument gap, never an art verdict.
    blank = np.zeros((40, 40, 4), np.uint8)
    blank[10:30, 10:30] = [90, 90, 90, 255]
    m_blank, ana_blank = classify_cell(probe, blank)
    c6 = verdict(ana_blank, probe)[0] == "no anchor"
    check("planted fault: a cell the ring law cannot anchor is reported as an instrument gap, not as bad "
          "art", c6, str(m_blank.get("reason"))[:40])

    # 7. Self-consistency of the row table, because a real bug lived there: slicing one row as M[y]
    #    (1-D) makes .any(axis=0) collapse it to a scalar, and every per-row head width printed 1 px.
    #    The invariant that catches it is geometry, not taste - a row's silhouette is a subset of the
    #    band's, and cannot be narrower than the dark cluster standing inside it.
    rec_sc, _gate_sc = load_species()
    a_sc = analyse(probe, rec_sc)
    widest_cluster = max(c["w"] for c in a_sc["clusters"])
    c7 = all(1 < rw["head_row_w"] <= a_sc["head_row_w"] and rw["head_row_w"] >= widest_cluster
             for rw in a_sc["rows"] if rw["in_band"])
    check("self-consistency: every per-row head width sits between the widest dark cluster and the "
          "band's own width, so a collapsed slice cannot masquerade as a measurement", c7,
          "rows %s" % [rw["head_row_w"] for rw in a_sc["rows"]][:4])

    # 8. Panel geometry, because the first build of this panel drew its long captions across Pillow's
    #    default bitmap face and let them run past a narrow canvas. Both faults were invisible to exit
    #    code 0 - font-guard found the face, these two find the clipping.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        pinfo = panel(probe, rec_sc, a_sc, os.path.join(td, "panel.png"))
    c8 = (pinfo["max_line_px"] <= pinfo["text_w"]
          and pinfo["canvas_w"] >= pinfo["text_w"] + 2 * 18 and pinfo["n_lines"] >= 5
          and pinfo["max_cap_lines"] <= MAX_CAP_LINES)
    check("self-consistency: every panel line fits the text area, the canvas is wide enough to hold it, "
          "and no caption has become a paragraph", c8,
          "canvas %d px, text area %d px, widest line %.0f px, %d lines, captions %d line(s)"
          % (pinfo["canvas_w"], pinfo["text_w"], pinfo["max_line_px"], pinfo["n_lines"],
             pinfo["max_cap_lines"]))
    # 8b. The planted fake for that control: one unbreakable word wider than the canvas must REFUSE to
    #     render, because a wrapped line that still overflows is exactly the clipping this guards.
    with tempfile.TemporaryDirectory() as td2:
        try:
            panel(probe, rec_sc, a_sc, os.path.join(td2, "panel.png"),
                  captions=["A " + "X" * 400, "B fine", "C fine"])
            refused = False
        except SystemExit:
            refused = True
    check("planted fault: a caption with one word wider than the canvas makes the panel refuse rather "
          "than draw a clipped label", refused)
    # 8c. And the face must be a real one: panel_font.load raises instead of falling back.
    c9 = _pf.load(_pf.SANS_BOLD, 16, "band panel caption").getlength(" ") >= 16 * _pf.MIN_SPACE_EM
    check("self-consistency: panel text resolves through panel_font at a legible size, never the default "
          "bitmap face", c9)
    # 13. The fleet table is served as evidence for the round's larger claim, so it is tested against a
    #     gate I wrote by hand with a KNOWN mix. A hardcoded 16/10/5 would sail past the real file and
    #     fail here, and a table that disagreed with its own headline would fail too.
    synth = {"species": {
        "a_pass_eye": {"verdict": "PASS", "measure": {"l2": True, "disc": {"pos": [10, 5]},
                        "eye_row": {"n_segments": 2, "segments": [{"x0": 8, "x1": 12},
                                                                  {"x0": 40, "x1": 60}]}}},
        "b_pass_stripe": {"verdict": "PASS", "measure": {"l2": True, "disc": {"pos": [10, 5]},
                        "eye_row": {"n_segments": 2, "segments": [{"x0": 40, "x1": 60},
                                                                  {"x0": 70, "x1": 90}]}}},
        "c_fail_fused": {"verdict": "FAIL", "measure": {"l2": False, "disc": {"pos": [10, 5]},
                        "reason": "fused band (eye row lacks bright gap)",
                        "eye_row": {"n_segments": 1, "segments": []}}},
    }}
    with tempfile.TemporaryDirectory() as td3:
        fsyn, n_syn = fleet_table(os.path.join(td3, "fleet.txt"), synth)
        tbl = open(os.path.join(td3, "fleet.txt"), encoding="utf-8").read()
    c13 = (fsyn["records"] == 3 and fsyn["l2_pass"] == 2 and fsyn["l2_pass_seg_on_pupil"] == 1
           and n_syn >= 10
           and len([ln for ln in tbl.splitlines() if ln.startswith(("a_pass", "b_pass", "c_fail"))]) == 3
           and "Passing WITHOUT a segment on the pupil: b_pass_stripe" in tbl
           and "Carrying the 'fused band' label: c_fail_fused" in tbl)
    check("planted fault: a synthetic gate with a known mix - three records, two passing, one of them "
          "passing on a stripe, one failing with the fused-band label - is counted that way in both the "
          "summary and the served table", c13)

    print("\nFUSED-BAND SELFTEST: %d/%d controls" % (ok, len(notes)))
    for label, cond, detail in notes:
        print("   %s  %s%s" % ("PASS" if cond else "FAIL", label, ("  [%s]" % detail) if detail else ""))
    return ok == len(notes)


def main():
    args = sys.argv[1:]
    probe = _probe()
    if "--selftest" in args:
        return 0 if selftest(probe) else 1
    rec, gate = load_species()
    a = analyse(probe, rec)
    if "--fleet" in args:
        ft, nlines = fleet_table(os.path.join(OUT, "fleet_eye_row.txt"), gate)
        print("FLEET CROSS-CHECK (published gate records, nothing re-measured)")
        print("  %d species records; %d pass the eye-row law; of those, %d have an accepted segment "
              "sitting on their own measured pupil" % (ft["records"], ft["l2_pass"],
                                                        ft["l2_pass_seg_on_pupil"]))
        print("  records carrying the 'fused band' label: %s" % ft["fused_band_label"])
        print("  wrote %s (%d lines, per-species table)"
              % (os.path.join(os.path.relpath(OUT, REPO), "fleet_eye_row.txt"), nlines))
    os.makedirs(OUT, exist_ok=True)
    lab, why = digest(probe, rec, a, SPECIES, os.path.join(OUT, "readings.txt"))
    size = panel(probe, rec, a, os.path.join(OUT, "band_anatomy.png"))["size"]
    print("ATTESTATION: replayed %s cell %d through the shipped _eval_eye_row - band, head width, "
          "segments, gap columns, head luma and L2 all equal the published gate record: PASS"
          % (rec["sheet"], rec["head_on_cell"]))
    print("\nTHE RUNG'S VIEW (all widths at its own 6x scale; head row = %d px)" % a["head_row_w"])
    print("  L1 pupil anchor x=%d y=%d r=%d -> disc %d px across (%.1f native px)"
          % (a["anchor"][0], a["anchor"][1], a["anchor"][2], a["disc_dia"],
             a["disc_dia"] / float(probe.UP)))
    print("  SEG_MIN_W %.2f x %d = a segment must reach %d px" % (probe.SEG_MIN_W, a["head_row_w"],
                                                                  a["floor_px"]))
    for c in a["clusters"]:
        tag = ""
        if a["pupil_cluster"] and c["x0"] == a["pupil_cluster"]["x0"]:
            tag = "   <== THE EYE"
        elif c["qualified"]:
            tag = "   <== accepted as a segment"
        print("   x %4d-%4d w=%3d (%.3f) bright cols inside=%2d pieces=%-14s%s"
              % (c["x0"], c["x1"], c["w"], c["w"] / a["head_row_w"], c["bright_inside"],
                 ",".join(str(w) for w in c["piece_widths"]) or "-", tag))
    print("\nBAND vs ROW (the same pixels, measured one row at a time)")
    for rw in a["rows"]:
        print("   y=%-4d head_row_w=%-4d floor=%-3dpx clusters=%d qualifying=%d pupil pieces=%s%s"
              % (rw["y"], rw["head_row_w"], rw["floor_px"], rw["clusters"], rw["qualified"],
                 rw["pupil_pieces"], "   <== pupil row" if rw["y"] == a["anchor"][1] else ""))
    print("   distinct head-row widths inside the published band: %s" % a["band_row_widths"])
    print("\nVERDICT: %s\n  %s" % (lab, why))
    print("\nwrote %s (%s) and %s" % (os.path.join(os.path.relpath(OUT, REPO), "band_anatomy.png"),
                                     size, os.path.join(os.path.relpath(OUT, REPO), "readings.txt")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
