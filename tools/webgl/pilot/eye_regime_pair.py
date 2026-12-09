#!/usr/bin/env python3
"""eye_regime_pair.py - measure the eye law on BOTH shipped sheet regimes, correctly cut, per species.

WHY (minted 2026-12-08 by a fault in tracked evidence). `pilot/fixtures/v64_paint_transfer_ceiling_v1.txt`
fact 4 quotes per-species eye readings as "shipped-bytes truth (production 6-cell sheets, images/fish/*_r.png,
measured ... with the gate's own measure_cell)". Two measured problems:

  1. The production swim sheets are NOT 6 cells. They are `frames_law.runtime_frames()` cells (measured: 12;
     1320 px / 12 = 110, the same law `bake_contract.expected_cell` enforces).
  2. `eye_readability_probe.load_cell()` is the gate's ONLY splitter and it uses CELLS = 5 - the turn2
     contract. Applied to a 12-cell sheet, slice index 4 spans swim cells ~10-12, and the "eye" it reports is
     a head-sized blob: disc r 79 px on garibaldi, 28 px on mandarin. Divided by the probe's own 6x scale
     (UP), those are 13.17 and 4.67 - exactly the "eye r 13.2 / 4.7" the fixture quotes. The fixture's
     numbers are therefore readings of a MIS-CUT frame, not of any fish's eye.

This instrument reads the two regimes that actually exist and prints them side by side, plus the mis-cut
itself, so a record produced here is self-attesting: the superseded numbers reproduce ONLY under the wrong
splitter.

REGIMES
  TURN2  the gate's own head-on cell: split_cells(turn2_<stem>_r.png)[4], 5 cells by contract, yaw-90.
  SWIM   the shipped sprite sheet, <stem>_r.png, runtime_frames() cells. There is NO head-on frame in a swim
         cycle (every frame is broadside), so "the shipped eye" is reported over ALL cells: the PASS count,
         the largest-detected-disc cell (the reading MOST FAVOURABLE to the art - a max over frames, stated
         as such, never presented as a typical frame), and the first cell.
  MISCUT the gate's 5-way splitter applied to the swim sheet, reproduced per species to name the artifact.

Writes nothing; redirect stdout to a record path.

Suite wiring (QUICK stages `fish-art10-regime-ledger` + `fish-art10-regime-live`) was a human
word until Joshua lock 1a on 2026-12-09 America/Phoenix. The live stage re-measures TURN2 for
the three art-lane species and MISCUT for garibaldi + mandarin via
`fish_art10_regime_ledger_check.py`; stripebelly MISCUT stays fixture-pinned on constrained
hosts (MemoryError) — desktop attestation remains this runner on `stripebelly_puffer`.
Paint / promotion stay human-gated.

usage (repo root, interpreter needs PIL: .venv/bin/python; playwright is NOT used) :
    .venv/bin/python tools/webgl/pilot/eye_regime_pair.py                     # whole turn2 fleet roster
    .venv/bin/python tools/webgl/pilot/eye_regime_pair.py garibaldi_damselfish
    .venv/bin/python tools/webgl/pilot/eye_regime_pair.py stripebelly_puffer  # desktop MISCUT attest
"""

import importlib.util
import os
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("erp", os.path.join(HERE, "eye_readability_probe.py"))
FL = _load("fl", os.path.join(HERE, "frames_law.py"))

# fixture values this instrument supersedes (v64_paint_transfer_ceiling_v1.txt fact 4, verbatim)
V64_FACT4 = {
    "garibaldi_damselfish": (89.0, 0.95, 13.2),
    "mandarin_fish": (91.1, 0.85, 4.7),
    "stripebelly_puffer": (109.7, 0.93, 4.3),
}


def fields(m):
    d = m.get("disc") or {}
    return {"verdict": m.get("verdict"), "reason": m.get("reason") or "",
            "head": m.get("head_mean_luma"), "r": d.get("r"),
            "ring": d.get("ring_luma"), "ratio": d.get("ring_over_head"),
            "arc": d.get("arc"), "disc": d.get("disc_luma"), "pupil": d.get("disc_over_head")}


def p(*a):
    print(*a, flush=True)


def swim_cells(path, frames):
    a = np.asarray(Image.open(path).convert("RGBA"))
    cw = a.shape[1] // frames
    return [a[:, k * cw:(k + 1) * cw] for k in range(frames)]


def main():
    frames = FL.runtime_frames()
    p("eye_regime_pair v1 - the eye law's regimes on correctly cut frames (2026-12-08)")
    p("law constants: RING_HEAD_MIN=%s SUNLIT_HEAD_MAX=%s PUPIL_PASS_RATIO_MAX=%s | scale UP=%dx "
      "| gate CELLS=%d HEAD_ON_CELL=%d | runtime_frames()=%d"
      % (P.RING_HEAD_MIN, P.SUNLIT_HEAD_MAX, P.PUPIL_PASS_RATIO_MAX, P.UP, P.CELLS, P.HEAD_ON_CELL, frames))
    p("regimes: TURN2 = the gate's head-on (yaw-90) cell of turn2_<stem>_r.png; SWIM = the shipped sprite")
    p("         sheet images/fish/<stem>_r.png (%d cells, all broadside - no head-on frame exists in a swim" % frames)
    p("         cycle); MISCUT = the gate's 5-way splitter applied to that swim sheet, i.e. the instrument")
    p("         behind v64 fact 4")
    p("UNITS (corrected 2026-12-08): measure_cell() upscales the cell itself by UP (see")
    p("         eye_readability_probe.py:463), so disc_r and pos are in the probe's %dx ZOOM space," % P.UP)
    p("         not sheet px. The manifest runtime cell is [110, 62] - the sheet cell width (1320/12,")
    p("         550/5) - so 1 sheet px = 1 shipped px, and shipped-px RADIUS = disc_r / %d while the" % P.UP)
    p("         eye ACROSS (a diameter) = 2 * disc_r / %d. Column 'r' is zoom px; column 'native' is a" % P.UP)
    p("         shipped-px RADIUS, never a width.")
    p("")
    roster = sorted(os.path.basename(x)[6:-6] for x in
                    [f for f in os.listdir(FISH) if f.startswith("turn2_") and f.endswith("_r.png")])
    roster = [s for s in roster if s != "cleaner"]
    if len(sys.argv) > 1:
        roster = [s for s in sys.argv[1:] if s in roster] or roster
    p("roster: %d species (the gate's own --fleet list)" % len(roster))
    p("")
    hdr = ("  %-9s %-13s %-6s %-6s %-6s %-5s %-6s %-6s | %-11s %-6s %-6s %-5s | %s"
           % ("verdict", "head", "ring", "ratio", "arc", "r", "native", "pupil", "verdict", "head",
              "ratio", "r", "reason"))
    p("species                    %s" % hdr)
    summary = {"turn2_pass": 0, "swim_pass": 0, "n": 0, "mis_cut_reproduced": []}
    for stem in roster:
        t2 = os.path.join(FISH, "turn2_%s_r.png" % stem)
        sw = os.path.join(FISH, "%s_r.png" % stem)
        t = fields(P.measure_cell(P.load_cell(t2))) if os.path.exists(t2) else None
        cells = swim_cells(sw, frames) if os.path.exists(sw) else []
        meas = [fields(P.measure_cell(c)) for c in cells]
        best = None
        for f in meas:
            if isinstance(f["r"], (int, float)) and (best is None or f["r"] > best["r"]):
                best = f
        n_pass = sum(1 for f in meas if f["verdict"] == "PASS")
        summary["n"] += 1
        summary["turn2_pass"] += 1 if t and t["verdict"] == "PASS" else 0
        summary["swim_pass"] += 1 if n_pass else 0
        p("=== %s" % stem)
        p(hdr)
        p("  %-9s %-13s %-6s %-6s %-6s %-5s %-6s %-6s | %-11s %-6s %-6s %-5s | %s"
          % (_v(t, "verdict"), _v(t, "head"), _v(t, "ring"), _v(t, "ratio"), _v(t, "arc"), _v(t, "r"),
             _v(t, "r", native=True), _v(t, "pupil"),
             "PASSx%d" % n_pass if n_pass else (_v(best, "verdict") if best else "no disc"),
             _v(best, "head"), _v(best, "ratio"), _v(best, "r"),
             (best and best["reason"][:56]) or ""))
        if stem in V64_FACT4 and os.path.exists(sw):
            mc = fields(P.measure_cell(P.load_cell(sw)))
            quoted_head, quoted_ratio, quoted_r = V64_FACT4[stem]
            native = round(mc["r"] / P.UP, 2) if isinstance(mc["r"], (int, float)) else None
            hit = (mc["head"] == quoted_head and native is not None and abs(native - quoted_r) < 0.15)
            if hit:
                summary["mis_cut_reproduced"].append(stem)
            p("  MISCUT (v64 fact 4's instrument): head=%s ratio=%s disc_r=%s native=%s px; fixture quotes "
              "head=%s ratio=%s eye r=%s -> REPRODUCES %s"
              % (mc["head"], mc["ratio"], mc["r"], native, quoted_head, quoted_ratio, quoted_r,
                 "YES (the fixture's number is this mis-cut)" if hit else "no"))
        p("  swim PASS cells: %s of %d" % ([i for i, f in enumerate(meas) if f["verdict"] == "PASS"], frames))
        p("")
    p("SUMMARY: %d species | TURN2 head-on PASS on %d | SWIM has >=1 PASS cell on %d"
      % (summary["n"], summary["turn2_pass"], summary["swim_pass"]))
    p("MISCUT reproduces v64 fact 4 for: %s" % (summary["mis_cut_reproduced"] or "none"))
    p("EYE REGIME PAIR DONE")
    return 0


def _v(f, k, native=False):
    if not f:
        return "-"
    val = f.get(k)
    if native and isinstance(val, (int, float)):
        return round(val / P.UP, 2)
    return val if val is not None else "-"


if __name__ == "__main__":
    sys.exit(main())
