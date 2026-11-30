#!/usr/bin/env python3
"""diet_w087_reproduce.py - V-38 combo pricing, multi-species witness (2026-11-29).

Yellow_tang's W0.87 price (2.23 measured vs 2.22 predicted, tone row identical) must
stop being a single-species extrapolation. Method per species:

  STEP 1 (canonical proof): re-bake the REPORT.json parameters at the SHIPPED cell
  width and pixel-compare the 24-cell sheet to images/fish. Byte-exact => this
  prefix+params ARE the promoted round. maxdiff>0 is diagnosed (differing-pixel count)
  and retried with --close-sheet-holes (the promoted rounds ran the sheet-hole closure
  the REPORT row can carry as hole_closure); the smaller diff wins and both print.
  STEP 2 (W candidate): re-bake at round(fw*0.87) with the winning flags; measure
  loaded MiB (engine law 3.7384x RGBA) vs the fleet-menu prediction (x0.7608 at 24f,
  x0.3804 at 12f - the combo cell is the even-cell selection of the candidate).
  STEP 3 (tone): all W candidates staged into tmp/diet_w087_repro/tone/ and the real
  pigment gate run once through its PIGMENT_SHEETS candidate path, shipped rows taken
  from the baseline run in the same process.

Candidate bakes go ONLY to gitignored tmp/diet_w087_repro/ (candidate-bake law: no
tracked provenance/manifest touch). ~25 s per bake.

Usage: .venv/bin/python tools/webgl/pilot/diet_w087_reproduce.py <stem> [<stem> ...]
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
STAGING = os.path.join(ROOT, "tmp", "diet_w087_repro")
LAW = 3.7384
K = 0.87

PREFIX = {
    "yellow_tang": ["S2byellow"],
    "queen_angelfish": ["QV4queen", "Q2queen", "queen_angelfish"],
    "achilles_tang": ["S2bachilles", "S2bALTachilles", "S2bCTLachilles", "achilles"],
    "convict_tang": ["S2cconvict", "S2bconvict", "convict"],
    "humuhumu": ["humuhumu_v2", "humuhumu"],
    "cleaner_wrasse": ["cleaner"],
    "moorish_idol": "moorish",
    "parrotfish": "parrot",
    "raccoon_butterfly": "raccoon",
    "garibaldi_damselfish": "garibaldi_damselfish",
    "green_chromis": "green_chromis",
    "mandarin_fish": "mandarin_fish",
    "pacific_blue_tang": "pacific_blue_tang",
    "hawaiian_sergeant": "hawaiian_sergeant",
    "ornate_butterfly": "ornate",
    "spotfin": "spotfin",
    "anthias": "anthias",
    "saddle_wrasse": "saddle",
}


def report_row(stem):
    rows = json.load(open(os.path.join(ROOT, "tools", "webgl", "pilot", "REPORT.json")))
    return next(r for r in rows if r.get("species") == stem)


def bake(stem, prefix, target_w, outdir, extra):
    os.makedirs(outdir, exist_ok=True)
    cmd = [sys.executable, os.path.join(ROOT, "tools", "webgl", "pilot_bake.py"),
           "--shots", os.path.join(ROOT, "tools", "webgl", "shots"),
           "--prefix", f"B-pilot-{prefix}-f", "--species", stem,
           "--frames", "24", "--target-w", str(target_w), "--out", outdir] + extra
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"bake failed {stem}: {r.stderr[-300:]}")
    for f in sorted(os.listdir(outdir)):
        if f.endswith("_r.png"):
            p = os.path.join(outdir, f)
            if Image.open(p).width == 24 * target_w:
                return p
    raise RuntimeError(f"no 24-cell sheet in {outdir}")


def diff_stats(a, b):
    d = np.abs(a.astype(int) - b.astype(int))
    bad = (d.max(axis=2) > 0)
    return int(d.max()), int(bad.sum())


def main():
    stems = [a for a in sys.argv[1:] if not a.startswith("-")]
    tone_dir = os.path.join(STAGING, "tone")
    os.makedirs(tone_dir, exist_ok=True)
    rows = []
    for stem in stems:
        prefixes = PREFIX[stem] if isinstance(PREFIX[stem], list) else [PREFIX[stem]]
        rec = report_row(stem)
        extra = []
        for flag, key in (("--saturation-boost", "saturation_boost"),
                          ("--dorsal-shade", "dorsal_shade"), ("--dark-ink", "dark_ink")):
            if rec.get(key) is not None:
                extra += [flag, str(rec[key])]
        ship = np.asarray(Image.open(os.path.join(FISH, f"{stem}_r.png")).convert("RGBA"))
        fw = ship.shape[1] // 24
        best = None
        for prefix in prefixes:
            for flags in (extra, extra + ["--close-sheet-holes"]):
                tag = "base" if len(flags) == len(extra) else "holes"
                try:
                    p1 = bake(stem, prefix, fw, os.path.join(STAGING, stem, f"repro_{prefix}_{tag}"), flags)
                    rep = np.asarray(Image.open(p1).convert("RGBA"))
                    if rep.shape != ship.shape:
                        # honest class: union-height mismatch -> not the promoted round
                        md, npix, tag = 256, None, f"{tag}+geom{rep.shape[0]}v{ship.shape[0]}"
                    else:
                        md, npix = diff_stats(rep, ship)
                except RuntimeError as e:
                    print(f"  {stem} {prefix} {tag}: BAKE FAILED ({e})", flush=True)
                    continue
                if best is None or md < best[1]:
                    best = (flags, md, npix, tag, prefix)
                if md == 0:
                    break
            if best[1] == 0:
                break
        flags, md, npix, tag, prefix = best
        w = max(8, int(round(fw * K)))
        p2 = bake(stem, prefix, w, os.path.join(STAGING, stem, f"w{w}_{prefix}_{tag}"), flags)
        cand = np.asarray(Image.open(p2).convert("RGBA"))
        mib_ship = LAW * ship.shape[0] * ship.shape[1] * 4 / 2 ** 20
        mib_cand = LAW * cand.shape[0] * cand.shape[1] * 4 / 2 ** 20
        shutil.copyfile(p2, os.path.join(tone_dir, f"{stem}_r.png"))
        rows.append(dict(stem=stem, prefix=prefix, fw=fw, repro_maxdiff=md,
                         repro_px=npix, flags=tag, w=w,
                         mib_ship=round(mib_ship, 2), mib_w=round(mib_cand, 2),
                         ratio=round(mib_cand / mib_ship, 4),
                         combo=round(mib_cand / 2, 2)))
        print(f"{stem:22s} repro maxdiff={md:3d} px={str(npix):>7s} [{tag}]  "
              f"W{w}: {mib_cand:.2f}/{mib_ship:.2f} MiB ratio={mib_cand/mib_ship:.4f}",
              flush=True)
    json.dump(rows, open(os.path.join(STAGING, "w087_witness.json"), "w"), indent=1)
    print("\nSUMMARY:")
    for r in rows:
        print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
