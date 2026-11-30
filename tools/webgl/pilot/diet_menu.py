#!/usr/bin/env python3
"""V-30 byte-diet MENU (human word 2026-11-29: "CUT ART BYTES TO FIT" - Express is
the floor, the 40 MiB law STANDS, diet until the loaded fleet fits with margin).

Measured currency = LOADED RAM, per the ram_budget_audit engine law:
    loaded MiB = 3.7384 * (swim RGBA bytes + turn RGBA bytes) / 2**20
decoded RGBA is computed from the PNG's actual pixel dimensions, not file bytes.
Every number this script prints is derived from the shipped images/fish/ bytes;
no action cost is hardcoded.

Levers (all re-bake from retained full-res negatives, never resample shipped art):
  F12   frame-count halving: film art is 24 cells; the runtime contract
        fishFrames()==24 would drop to 12 (even frames - the exact
        <stem>_studio12 sheet already produced every bake round). Costs gait
        fidelity: the pacing floor comment (fish_catalog.brs) measured 33.1 fps
        on Melly's 3830X, so ~15 of 24 poses reach the screen today; a 12-frame
        gait verdict is a human act (motion strips + legend).
  W-k   width shrink: re-bake the species' swim+turn sheets at round(target_w*k).
        Same gait, smaller sprite on screen? NO - cells shrink, so the runtime
        must scale up by 1/k at draw (or the fish reads smaller on TV): a visual
        law change per species, human-witnessed via the fleet legend.
  RET   roster cap: not an art cut; listed only as context (V-36 sweep already
        guards the wall at 37 MiB loaded - diet's goal is ZERO evictions).

This script prints the menu; choosing species/actions and promoting bytes stays
gated (fish_gate per change + fleet legend + human verdict frame).

Usage: .venv/bin/python tools/webgl/pilot/diet_menu.py [--top 8]
"""
import glob
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
LAW = 3.7384  # loaded-RAM multiplier, same constant as ram_budget_audit.py
LAW_MIB = 40.0
TARGET_MIB = 37.0  # V-36 sweep target: diet goal = full fleet under this

# cell width per species as baked (pilot_bake --target-w of the promoted round);
# measured from the shipped sheet: width // cells, cells = width // most common
# recorded target width. Simpler and provable: the sheets are 24 equal cells, so
# cw = w // 24, and the bake contract width IS that (REPORT.json cell rows).
CELLS = 24


def loaded_mib(rgba_bytes):
    return LAW * rgba_bytes / 2 ** 20


def sheet_rgba_bytes(path):
    im = Image.open(path)
    return im.width * im.height * 4, im.size


def rows():
    out = []
    for p in sorted(glob.glob(os.path.join(FISH, "*_r.png"))):
        stem = os.path.basename(p)[:-6]
        if stem.startswith(("turn", "turn2")):
            continue
        sp = os.path.join(FISH, f"turn2_{stem}_r.png")
        sw_b, sw_px = sheet_rgba_bytes(p)
        tn_b, tn_px = sheet_rgba_bytes(sp) if os.path.exists(sp) else (0, (0, 0))
        out.append({
            "species": stem,
            "swim_px": sw_px, "turn_px": tn_px,
            "cw": sw_px[0] // CELLS,
            "swim_mib": loaded_mib(sw_b),
            "turn_mib": loaded_mib(tn_b),
            "mib": loaded_mib(sw_b + tn_b),
        })
    out.sort(key=lambda r: -r["mib"])
    return out


def scenario(rows, name, per_row_mib):
    tot = sum(per_row_mib(r) for r in rows)
    return name, tot


def main():
    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 99
    rws = rows()
    fleet = sum(r["mib"] for r in rws)
    n2 = sum(r["mib"] for r in sorted(rws, key=lambda x: -x["mib"])[:2])
    print(f"engine law: {LAW}x RGBA | 40 MiB trigger | diet target {TARGET_MIB} MiB "
          f"(V-36 sweep floor, so activation peaks clear with transient margin)")
    print(f"fleet loaded today: {fleet:.2f} MiB over {len(rws)} species "
          f"(= {fleet / LAW_MIB * 100:.0f}% of the 40 MiB law)")
    print(f"heaviest-2 share: {n2 / fleet * 100:.1f}%  "
          f"top-{min(10, len(rws))} share: "
          f"{sum(r['mib'] for r in rws[:10]) / fleet * 100:.1f}%\n")
    # F12 = swim halved (12 even frames); turn2 sheets are the 5-cell contract
    # and do not change. W-k scales sprite dimensions: area k^2, both sheets.
    def f12(r):
        return r["swim_mib"] / 2 + r["turn_mib"]

    def wk(r, k=0.87):
        return r["mib"] * k * k

    def f12w(r, k=0.87):
        # F12 + W-k on swim only (turn2 stays at the native-size contract):
        # swim halves (12 frames), then area k^2.
        return r["swim_mib"] / 2 * k * k + r["turn_mib"]

    hdr = (f"{'species':22s} {'swim':>10s} {'turn':>8s} {'total':>8s} "
           f"{'F12':>8s} {'W0.87':>8s} {'W0.87+F12':>10s}")
    print(hdr)
    print("-" * len(hdr))
    for r in rws[:top]:
        print(f"{r['species']:22s} {r['swim_mib']:7.2f}M {r['turn_mib']:6.2f}M "
              f"{r['mib']:7.2f}M {f12(r):7.2f}M {wk(r):7.2f}M "
              f"{wk(r) / 2 + r['turn_mib']:8.2f}M")
    print()
    scen = [
        scenario(rws, "F12 fleet-wide (12-frame gait, human verdict required)", f12),
        scenario(rws, "F12 + swim-only W0.87 fleet-wide", f12w),
        scenario(rws, "W0.75 swim+turn fleet-wide (deep shrink, gait kept)",
                 lambda r: wk(r, 0.75)),
        scenario(rws, "swim-only W0.75 fleet-wide (gait + turn native)",
                 lambda r: r["swim_mib"] * 0.75 ** 2 + r["turn_mib"]),
        scenario(rws, "W0.87 fleet-wide (-24% per species, same frames)",
                 lambda r: wk(r)),
        scenario(rws, "W0.87 top-6 only",
                 lambda r: wk(r) if r in rws[:6] else r["mib"]),
        scenario(rws, "F12 top-8 only",
                 lambda r: f12(r) if r in rws[:8] else r["mib"]),
    ]
    print("MENU (fleet loaded under each scenario):")
    for name, tot in scen:
        verdict = "FITS" if tot <= TARGET_MIB else f"short by {tot - TARGET_MIB:.2f} MiB"
        print(f"  {name:52s} {tot:6.2f} MiB  -> {verdict}")
    # combo: F12 fleet-wide AND W0.87 for the top-6 (swim+turn both shrink there):
    t = sum(f12(r) * (0.87 ** 2 if i < 6 else 1) for i, r in enumerate(rws))
    print(f"  {'F12 fleet-wide + W0.87 top-6':52s} {t:6.2f} MiB  -> "
          f"{'FITS' if t <= TARGET_MIB else 'short by %.2f MiB' % (t - TARGET_MIB)}")
    print("\nNote: costs are exact for the shipped bytes; re-bake output must be "
          "re-measured from the candidate sheets before any promotion (measured-"
          "numbers law). fish_gate six stages + fleet legend per changed species.")


if __name__ == "__main__":
    main()
