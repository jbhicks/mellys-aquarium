#!/usr/bin/env python3
"""Does the strict halo rule change anything the retired one did not? (VERIFY-50, 2026-12-03)

The verdict given on the walk (APPROVALS row 59) was "require the whole halo inside the body",
`bg_in_ring == 0`, i.e. `RING_BG_MAX = 0.00` - and since that word, the strict value IS the
shipped one. The weaker VERIFY-44 bound (`RING_BG_MAX = 0.50` from `e587b1e`, at least half the
halo on the fish) now lives on only as `RING_BG_LOOSE_REF`, the reference that lets the probe
tell "this rule cannot measure the fish" (NO_LEGAL_SPOT) from "this fish has no eye" (FAIL).
This script measures the difference instead of arguing about it: it runs the fleet gate's own
selection once under the shipped strict bound, then once under the retired loose one, and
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
        # NO_LEGAL_SPOT carries no disc - there the reported spot is the near-legal
        # (loose-bound) one the verdict names, so both columns keep a spot to compare.
        d = m.get("disc") or m.get("near_legal") or {}
        out[stem] = (v, d.get("bg_in_ring"), d.get("arc"), (reason or "")[:34], d.get("pos"))
    return out


def main():
    shipped_max, retired_ref = probe.RING_BG_MAX, probe.RING_BG_LOOSE_REF  # before run() patches
    shipped = run(shipped_max)         # strict whole-halo rule, shipped 2026-12-03
    retired = run(retired_ref)         # the bound the law held until then
    flips = []
    print("halo floor: shipped strict RING_BG_MAX=%.2f vs retired RING_BG_MAX=%.2f "
          "(whole halo inside vs half)" % (shipped_max, retired_ref))
    print("%-24s %-13s %-8s %-7s | %-13s %-8s %-7s  %s"
          % ("species", "shipped 0.00", "halo_off", "arc", "retired 0.50", "halo_off", "arc",
             "change"))
    for stem in sorted(shipped):
        a, b = shipped[stem], retired[stem]
        mark = "" if a[0] == b[0] else "  <<< %s -> %s" % (b[0], a[0])   # retired -> shipped
        if mark:
            flips.append((stem, a, b))
        print("%-24s %-13s %-8s %-7s | %-13s %-8s %-7s %s"
              % (stem, a[0], a[1], a[2], b[0], b[1], b[2], mark))
    counts = lambda d: sum(1 for v in d.values() if v[0] == "FAIL")  # noqa: E731
    n_nls = lambda d: sum(1 for v in d.values() if v[0] == "NO_LEGAL_SPOT")  # noqa: E731
    print("\nFAILs: shipped %d, retired %d; NO_LEGAL_SPOT under the shipped strict rule: %d"
          % (counts(shipped), counts(retired), n_nls(shipped)))
    print("verdict flips: %d species" % len(flips))
    for stem, a, b in flips:
        print("  %-24s %s -> %s   halo-off %s -> %s, arc %s -> %s, spot %s -> %s"
              % (stem, b[0], a[0], b[1], a[1], b[2], a[2], b[4], a[4]))
    cleared = [s for s, v in retired.items() if v[0] == "PASS"]
    broken = [s for s in cleared if shipped[s][0] != "PASS"]
    print("PASS under the retired bound, no longer PASS under the shipped strict one: %s"
          % (", ".join("%s -> %s" % (s, shipped[s][0]) for s in broken)
             if broken else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
