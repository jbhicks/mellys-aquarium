#!/usr/bin/env python3
"""Does the human's halo rule change anything the current one does not? (VERIFY-44, 2026-12-02)

The verdict given on the walk was "require the whole halo inside the body", which is `bg_in_ring == 0`,
i.e. `RING_BG_MAX = 0.0`. What shipped in `e587b1e` is the weaker `RING_BG_MAX = 0.50` (at least half
the halo on the fish), calibrated so no cleared anchor is retired. This script measures the difference
instead of arguing about it: it runs the fleet gate unchanged, then again with the strict value, and
prints every species whose outcome moves.

Read-only: it patches the module constant in memory, never the file. Nothing here promotes art.

    .venv/bin/python tools/webgl/pilot/eye_halo_floor_check.py
"""
import glob
import os
import sys

PILOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(PILOT, "..", "..", ".."))
sys.path.insert(0, PILOT)
import eye_readability_probe as probe   # noqa: E402

FISH = os.path.join(REPO, "images", "fish")


def run(ring_bg_max):
    """Fleet verdicts with the halo floor set to `ring_bg_max`, reusing the gate's own selection."""
    probe.RING_BG_MAX = ring_bg_max
    probe.RING_FILL_MIN = 1.0 - ring_bg_max
    out = {}
    for p in sorted(glob.glob(os.path.join(FISH, "turn2_*_r.png"))):
        stem = os.path.basename(p)[len("turn2_"):-len(".png")]
        base = stem[:-2] if stem.endswith("_r") else stem
        if base in probe.NO_FACE:
            out[stem] = ("NO-FACE", None, None, None, None)
            continue
        cell = probe.ADJ_HEAD_ON.get(base, probe.HEAD_ON_CELL)
        m = probe.measure_cell(probe.split_cells(p)[cell])
        v = m.get("verdict", "?")
        reason = probe._check_name(m) if v == "FAIL" else m.get("reason", "")
        d = m.get("disc") or {}
        out[stem] = (v, d.get("bg_in_ring"), d.get("arc"), (reason or "")[:34], d.get("pos"))
    return out


def main():
    shipped = run(0.50)
    strict = run(0.00)
    flips = []
    print("halo floor: shipped RING_BG_MAX=0.50 vs the walk's RING_BG_MAX=0.00 (whole halo inside)")
    print("%-24s %-8s %-8s %-7s | %-8s %-8s %-7s  %s"
          % ("species", "shipped", "halo_off", "arc", "strict", "halo_off", "arc", "change"))
    for stem in sorted(shipped):
        a, b = shipped[stem], strict[stem]
        mark = "" if a[0] == b[0] else "  <<< %s -> %s" % (a[0], b[0])
        if mark:
            flips.append((stem, a, b))
        print("%-24s %-8s %-8s %-7s | %-8s %-8s %-7s %s"
              % (stem, a[0], a[1], a[2], b[0], b[1], b[2], mark))
    counts = lambda d: sum(1 for v in d.values() if v[0] == "FAIL")  # noqa: E731
    print("\nFAILs: shipped %d, strict %d" % (counts(shipped), counts(strict)))
    print("verdict flips: %d species" % len(flips))
    for stem, a, b in flips:
        print("  %-24s %s -> %s   halo-off %s -> %s, arc %s -> %s, spot %s -> %s"
              % (stem, a[0], b[0], a[1], b[1], a[2], b[2], a[4], b[4]))
    cleared = [s for s, v in shipped.items() if v[0] == "PASS"]
    broken = [s for s in cleared if strict[s][0] != "PASS"]
    print("cleared PASS anchors retired by the strict floor: %s"
          % (", ".join(broken) if broken else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
