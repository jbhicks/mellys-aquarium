#!/usr/bin/env python3
"""eye_pale_route_check.py - for each pale fish: which file is its shipped art actually made FROM?

WHY THIS EXISTS. VERIFY-60 (signed 2026-12-05) chose road B: "One species painted in its cutout and re-baked
first". That is the photo-route recipe, and it only heals shipping bytes if the shipping bytes are a bake of
the cutout. The garibaldi showed what happens when that assumption is not tested first (hub V-64): an
unpainted bake of the keyed cutout matched 0 of 12 shipped cells, so painting it would have replaced the shipped
fish instead of healing its eye. This file asks the same question of the four pale species BEFORE any paint, and
writes a refusal rather than a guess.

WHAT IT CHECKS, per species:
  route      `class` + `provenance` read out of tools/fish-3d/fish_manifest.json, i.e. what we ourselves
           logged as the producer of these bytes.
  cutout     whether tools/fish-photo/cut/<stem>.png even exists, and whether a bake of it reproduces the
           shipped sheet. Reproduction is measured, not argued: identical cells out of twelve, opaque-pixel
           silhouette, and mean body colour. A route that is not a cutout bake always shows 0 of 12.
  eye        the pupil-like-disc count from `eye_pale_bake_loss.py` - the signed V-60 probe - at three stages:
           the tracked source photo, the GLB skin texture the film renders, and the shipped head-on cell.
           This says WHERE the eye is lost, which is what decides where paint would have to go.

Report-only: nothing here gates anything, writes no art, and promotes nothing.

Usage:
    .venv/bin/python tools/webgl/pilot/eye_pale_route_check.py
    .venv/bin/python tools/webgl/pilot/eye_pale_route_check.py --baked humuhumu=tmp/v60/humuhumu
"""
import argparse
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)

PAL = ("humuhumu", "hawaiian_sergeant", "convict_tang", "yellow_tang")   # the V-60 four, in the probe's own order
MANIFEST = os.path.join(REPO, "tools", "fish-3d", "fish_manifest.json")
CUT_PATH = os.path.join(REPO, "tools", "fish-photo", "cut", "%s.png")
SRC_PATH = os.path.join(REPO, "tools", "fish-photo", "src", "%s.jpg")
SKIN_PATH = os.path.join(REPO, "tools", "fish-3d", "build", "skins", "%s_v2_skin.png")
SHEET_PATH = os.path.join(REPO, "images", "fish", "%s_r.png")
CELLS = 12
ALPHA_MIN = 40


def _probe():
    """The signed V-60 instrument, loaded by path so the counts are the same probe, not a copy of it."""
    spec = importlib.util.spec_from_file_location("epbl", os.path.join(HERE, "eye_pale_bake_loss.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git_tracked(rel):
    """Is that path in the index? The garibaldi's whole V-64 finding was that its cutout is not."""
    return subprocess.run(["git", "-C", REPO, "ls-files", "--error-unmatch", rel],
                          capture_output=True, text=True).returncode == 0


def manifest_row(stem):
    d = json.load(io.open(MANIFEST, encoding="utf8"))
    fish = d.get("fish", d)
    if stem not in fish:
        raise SystemExit("%s is not in %s" % (stem, os.path.relpath(MANIFEST, REPO)))
    return fish[stem]


def sheet_cells(path, cells=CELLS):
    arr = np.asarray(Image.open(path).convert("RGBA"))
    cw = arr.shape[1] // cells
    return cw, [arr[:, i * cw:(i + 1) * cw] for i in range(cells)]


def bake_against_shipped(stem, baked_dir):
    """Compare a fresh bake of the cutout with the bytes that ship. None when no bake was passed."""
    cand = os.path.join(baked_dir, "%s_r.png" % stem)
    if not os.path.exists(cand):
        return {"baked": None, "note": "no bake passed, so reproduction is untested"}
    cw_c, ctl = sheet_cells(cand)
    cw_s, ship = sheet_cells(os.path.join(REPO, SHEET_PATH % stem))
    if cw_c != cw_s:
        return {"baked": os.path.relpath(cand, REPO), "cells_identical": 0,
                "note": "candidate cell is %d px, shipped is %d px - different frame law" % (cw_c, cw_s)}

    def stats(c):
        m = c[..., 3] > ALPHA_MIN
        return int(m.sum()), round(float(c[..., :3][m].mean()), 1)

    identical = sum(hashlib.md5(a.tobytes()).hexdigest() == hashlib.md5(b.tobytes()).hexdigest()
                    for a, b in zip(ctl, ship))
    a, b = stats(ctl[0]), stats(ship[0])
    return {"baked": os.path.relpath(cand, REPO), "cells_identical": identical, "cell_px": cw_c,
            "opaque_px_bake": a[0], "opaque_px_shipped": b[0],
            "mean_rgb_bake": a[1], "mean_rgb_shipped": b[1]}


def eye_counts(stem, pb):
    """Pupil-like discs at the three stages that could each be the paint target."""
    out = {}
    photo = SRC_PATH % stem
    if os.path.exists(photo):
        arr = np.asarray(Image.open(photo).convert("RGBA"))
        L, M = pb.luma_m(arr)
        out["photo"] = {"file": os.path.relpath(photo, REPO), "px": len(pb.pupil_like(L, M, max_side=pb.SIDE_PHOTO))}
    else:
        out["photo"] = {"file": os.path.relpath(photo, REPO), "px": None}
    skin = SKIN_PATH % stem
    if os.path.exists(skin):
        arr = np.asarray(Image.open(skin).convert("RGBA"))
        L, M = pb.luma_m(arr)
        out["skin"] = {"file": os.path.relpath(skin, REPO), "px": len(pb.pupil_like(L, M, max_side=pb.SIDE_PHOTO))}
    else:
        out["skin"] = {"file": os.path.relpath(skin, REPO), "px": None}
    try:
        big, rec, hoc, sheet = pb.shipped_frame(stem)
        L, M = pb.luma_m(big)
        out["shipped_head_on"] = {"file": sheet, "cell": hoc,
                                  "px": len(pb.pupil_like(L, M, head_ref=rec["head_mean_luma"]))}
    except SystemExit as exc:                      # not in the gate artifact: say so, never score it
        out["shipped_head_on"] = {"file": None, "px": None, "note": str(exc)[:90]}
    return out


def check(stem, baked_dir=None):
    row = manifest_row(stem)
    pb = _probe()
    cut = CUT_PATH % stem
    route = {"class": row.get("class"), "provenance": row.get("provenance"),
             "filmed_ids": row.get("filmed_ids"),
             "glb_live": (row.get("studio") or {}).get("glb_live")}
    return {"species": stem, "route": route,
            "cutout_on_disk": os.path.exists(cut),
            "cutout_tracked_in_git": git_tracked(os.path.relpath(cut, REPO)),
            "bake_vs_shipped": bake_against_shipped(stem, baked_dir) if baked_dir else
            {"baked": None, "note": "no bake passed"},
            "eye_pupil_like_discs": eye_counts(stem, pb)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--species", default=None, choices=PAL)
    ap.add_argument("--baked", nargs="*", default=[], metavar="STEM=DIR",
                    help="a bake of the cutout to compare with the shipped sheet, e.g. humuhumu=tmp/v60/humuhumu")
    a = ap.parse_args()
    baked = dict(x.split("=", 1) for x in a.baked)
    out = [check(s, baked.get(s)) for s in ((a.species,) if a.species else PAL)]
    print(json.dumps(out, indent=2))
    for r in out:
        e = r["eye_pupil_like_discs"]
        b = r["bake_vs_shipped"]
        print("%-19s %-15s cutout: on disk %s, tracked %s | bake reproduces shipping bytes: %s"
              % (r["species"], r["route"]["class"], r["cutout_on_disk"], r["cutout_tracked_in_git"],
                 ("%d of 12 cells" % b["cells_identical"]) if "cells_identical" in b else b.get("note")))
        print("%-19s pupil-like discs - photo %s, skin %s, shipped head-on cell %s"
              % ("", e["photo"]["px"], e["skin"]["px"], e["shipped_head_on"]["px"]))


if __name__ == "__main__":
    main()
