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
    .venv/bin/python tools/webgl/pilot/eye_halo_floor_check.py --selftest
"""
import argparse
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


def _restore_probe_law():
    probe.RING_BG_MAX = 0.00
    probe.RING_BG_LOOSE_REF = 0.50
    probe.RING_FILL_MIN = 1.0 - probe.RING_BG_MAX


def selftest() -> int:
    """Offline: pin VERIFY-50 constants; plant strict/loose flip without sheet IO."""
    fails = 0

    def chk(name, ok, detail=""):
        nonlocal fails
        if not ok:
            fails += 1
        tag = "PASS" if ok else "FAIL"
        print("  %-48s %s%s" % (name, tag, ("  " + detail) if detail else ""))

    print("eye_halo_floor_check --selftest")
    shipped_max, retired_ref = 0.00, 0.50
    chk("shipped_max == 0.00", probe.RING_BG_MAX == shipped_max,
        "got %.2f" % probe.RING_BG_MAX)
    chk("retired_ref == 0.50", probe.RING_BG_LOOSE_REF == retired_ref,
        "got %.2f" % probe.RING_BG_LOOSE_REF)
    chk("RING_FILL_MIN tracks shipped bound",
        abs(probe.RING_FILL_MIN - (1.0 - shipped_max)) < 1e-9)

    orig_noface = set(probe.NO_FACE)
    fake_paths = [
        os.path.join(FISH, "turn2_planted_flip_r.png"),
        os.path.join(FISH, "turn2_planted_stable_r.png"),
        os.path.join(FISH, "turn2_planted_noface_r.png"),
    ]
    ctx = {"base": None}

    def fake_measure(_arr):
        base = ctx["base"]
        if base == "planted_flip":
            verdict = "PASS" if probe.RING_BG_MAX >= retired_ref - 1e-9 else "FAIL"
            return {
                "verdict": verdict,
                "disc": {"bg_in_ring": 0.33, "arc": 0.40, "pos": [1, 2]},
                "reason": "",
            }
        if base == "planted_stable":
            return {
                "verdict": "PASS",
                "disc": {"bg_in_ring": 0.0, "arc": 0.50, "pos": [3, 4]},
                "reason": "",
            }
        return {"verdict": "?", "reason": "unplanted base %r" % base}

    def planted_run(ring_bg_max):
        probe.RING_BG_MAX = ring_bg_max
        probe.RING_FILL_MIN = 1.0 - ring_bg_max
        out = {}
        for p in fake_paths:
            stem = os.path.basename(p)[len("turn2_"):-len(".png")]
            base = stem[:-2] if stem.endswith("_r") else stem
            ctx["base"] = base
            if base in probe.NO_FACE:
                out[stem] = ("NO-FACE", None, None, None, None)
                continue
            m = fake_measure(object())
            v = m.get("verdict", "?")
            reason = m.get("reason", "")
            d = m.get("disc") or {}
            out[stem] = (v, d.get("bg_in_ring"), d.get("arc"), (reason or "")[:34], d.get("pos"))
        return out

    probe.NO_FACE = orig_noface | {"planted_noface"}
    try:
        shipped = planted_run(shipped_max)
        retired = planted_run(retired_ref)
        flip_stems = [s for s in shipped if shipped[s][0] != retired[s][0]]
        chk("one planted verdict flip", flip_stems == ["planted_flip_r"], str(flip_stems))
        chk("stable species unchanged",
            shipped["planted_stable_r"][0] == retired["planted_stable_r"][0] == "PASS")
        chk("NO_FACE short-circuit",
            shipped["planted_noface_r"][0] == "NO-FACE")
        chk("loose bound wires RING_FILL_MIN",
            abs(probe.RING_FILL_MIN - (1.0 - retired_ref)) < 1e-9)
    finally:
        probe.NO_FACE = orig_noface
        _restore_probe_law()

    n_sheets = len(glob.glob(os.path.join(FISH, "turn2_*_r.png")))
    if n_sheets == 0:
        print("  SKIP (no images/fish/turn2_*_r.png sheets; planted controls only)")
    else:
        chk("law constants restored after plant",
            probe.RING_BG_MAX == 0.00 and probe.RING_BG_LOOSE_REF == 0.50)

    summary = "ALL PASS" if fails == 0 else "FAILED (%d)" % fails
    print("eye_halo_floor_check selftest: %s" % summary)
    return 1 if fails else 0


def main() -> int:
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
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="offline law pins + planted strict/loose flip detection",
    )
    args = ap.parse_args()
    sys.exit(selftest() if args.selftest else main())
