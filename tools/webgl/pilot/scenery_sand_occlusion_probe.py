#!/usr/bin/env python3
"""scenery_sand_occlusion_probe.py - Regression probe preventing sand from occluding fish.

WHY (2026-12-09 visual audit): Option A's foreground/mid occluder PNGs
(`mid_reef.png` z=15, `fg_left.png` z=36, `fg_right.png` z=37) inherited
pre-Option-A masks containing opaque flat sand patches (43,020 px / 48.8% in
`mid_reef`, plus bottom corner sand aprons in `fg_left` and `fg_right`) and
Swiss-cheese interior holes in the solid foreground boulders. Fish swimming
over open sand vanished behind the sand floor, while fish behind solid rocks
bled through interior pinholes.

This standalone report-only probe guards four measured invariants on any
scenery directory:
  1. `mid_reef` open-sand corridor (screen x=365..960, y=508..663): 0 opaque px
     so far/hiding fish and sleeping cleaners never vanish behind open sand.
  2. `fg_left` bottom-right sand zone (screen x=255..306, y=675..720) and
     `fg_right` bottom-left sand zone (screen x=908..995, y=595..718): 0 opaque px
     so near/mid fish over open sand are never clipped by ground aprons.
  3. Solid foreground rock/coral integrity: 0 enclosed interior alpha holes
     (>= 16 px^2) inside `fg_left` and `fg_right` (no Swiss-cheese bleed-through).
  4. Fish-over-sand visibility: synthetic 40x30 fish silhouettes placed over all
     four open-sand zones must remain 100% unoccluded (<= 0.0% alpha cover).

Usage:
  python tools/webgl/pilot/scenery_sand_occlusion_probe.py
  python tools/webgl/pilot/scenery_sand_occlusion_probe.py --selftest
  python tools/webgl/pilot/scenery_sand_occlusion_probe.py --record PATH
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_SCENERY = os.path.join(ROOT, "images", "scenery")
W, H = 1280, 720

# Screen-space ROIs of open flat sand where occluders must be transparent (alpha <= 128).
# Clear of left pink finger-coral tip (x<=368) and right Porites cheek (x>=987).
MID_SAND_ROI = (370, 508, 960, 663)      # (x0, y0, x1, y1)
FGL_SAND_ROI = (255, 675, 306, 720)
FGR_SAND_ROI = (908, 595, 986, 718)

# Four open-sand test probe boxes (x0, y0, w, h) where fish must be 100% unoccluded.
FISH_TEST_BOXES = [
    ("mid_center_left", "mid_reef", 590, 512, 48, 30),
    ("mid_center_right", "mid_reef", 735, 512, 48, 30),
    ("fg_left_sand", "fg_left", 258, 678, 44, 34),
    ("fg_right_sand", "fg_right", 920, 635, 56, 36),
]

ALPHA_OPAQUE = 128
MAX_INTERIOR_HOLE_PX = 16


def _sha12(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]


def _load_screen_alpha(scenery_dir: str, man: dict, name: str) -> tuple[np.ndarray, np.ndarray]:
    """Return (full_screen_alpha_u8, local_alpha_u8) for layer `name`."""
    L = man["layers"][name]
    im = Image.open(os.path.join(scenery_dir, L["file"])).convert("RGBA")
    loc_a = np.asarray(im)[..., 3]
    full = np.zeros((H, W), dtype=np.uint8)
    x0, y0 = int(L["x"]), int(L["y"])
    h = min(loc_a.shape[0], H - y0)
    w = min(loc_a.shape[1], W - x0)
    full[y0 : y0 + h, x0 : x0 + w] = loc_a[:h, :w]
    return full, loc_a


def _interior_holes_px(local_a: np.ndarray, pad_left: bool = False, pad_right: bool = False) -> int:
    """Count pixels inside enclosed interior holes of the solid foreground silhouette."""
    h, w = local_a.shape
    m = local_a > ALPHA_OPAQUE
    pad = np.zeros((h + 2, w + 2), dtype=bool)
    pad[1 : h + 1, 1 : w + 1] = m
    if pad_left:
        pad[1 : h + 1, 0] = m[:, 0]
    if pad_right:
        pad[1 : h + 1, w + 1] = m[:, w - 1]
    pad[h + 1, 1 : w + 1] = m[h - 1, :]
    filled = ndimage.binary_fill_holes(pad)[1 : h + 1, 1 : w + 1]
    holes = filled & (~m)
    lbl, n = ndimage.label(holes)
    total = 0
    for i in range(1, n + 1):
        sz = int((lbl == i).sum())
        if sz >= MAX_INTERIOR_HOLE_PX:
            total += sz
    return total


def evaluate(scenery_dir: str) -> dict:
    man = json.load(open(os.path.join(scenery_dir, "manifest.json"), encoding="utf-8"))
    alphas = {}
    locals_a = {}
    shas = {}
    for nm in ("mid_reef", "fg_left", "fg_right"):
        full, loc = _load_screen_alpha(scenery_dir, man, nm)
        alphas[nm] = full
        locals_a[nm] = loc
        shas[nm] = _sha12(os.path.join(scenery_dir, man["layers"][nm]["file"]))

    def roi_opaque(nm: str, roi: tuple[int, int, int, int]) -> int:
        x0, y0, x1, y1 = roi
        return int((alphas[nm][y0:y1, x0:x1] > ALPHA_OPAQUE).sum())

    mid_sand_px = roi_opaque("mid_reef", MID_SAND_ROI)
    fgl_sand_px = roi_opaque("fg_left", FGL_SAND_ROI)
    fgr_sand_px = roi_opaque("fg_right", FGR_SAND_ROI)
    fgl_holes_px = _interior_holes_px(locals_a["fg_left"], pad_left=True)
    fgr_holes_px = _interior_holes_px(locals_a["fg_right"], pad_right=True)

    fish_checks = {}
    for label, layer, x0, y0, bw, bh in FISH_TEST_BOXES:
        occ = int((alphas[layer][y0 : y0 + bh, x0 : x0 + bw] > ALPHA_OPAQUE).sum())
        tot = bw * bh
        fish_checks[label] = {
            "layer": layer,
            "occluded_px": occ,
            "total_px": tot,
            "visible_pct": round(100.0 * (tot - occ) / tot, 2),
        }

    problems = []
    if mid_sand_px > 0:
        problems.append("mid_reef open-sand corridor has %d opaque px" % mid_sand_px)
    if fgl_sand_px > 0:
        problems.append("fg_left bottom-right sand zone has %d opaque px" % fgl_sand_px)
    if fgr_sand_px > 0:
        problems.append("fg_right bottom-left sand zone has %d opaque px" % fgr_sand_px)
    if fgl_holes_px > 0:
        problems.append("fg_left has %d Swiss-cheese interior hole px" % fgl_holes_px)
    if fgr_holes_px > 0:
        problems.append("fg_right has %d Swiss-cheese interior hole px" % fgr_holes_px)
    for label, info in fish_checks.items():
        if info["occluded_px"] > 0:
            problems.append("fish probe %s occluded %d/%d px by %s" % (
                label, info["occluded_px"], info["total_px"], info["layer"]))

    return {
        "scenery_dir": os.path.relpath(scenery_dir, ROOT).replace("\\", "/")
        if os.path.abspath(scenery_dir).startswith(os.path.abspath(ROOT))
        else scenery_dir,
        "shas": shas,
        "mid_sand_opaque_px": mid_sand_px,
        "fg_left_sand_opaque_px": fgl_sand_px,
        "fg_right_sand_opaque_px": fgr_sand_px,
        "fg_left_interior_holes_px": fgl_holes_px,
        "fg_right_interior_holes_px": fgr_holes_px,
        "fish_checks": fish_checks,
        "problems": problems,
        "verdict": "PASS" if not problems else "FAIL",
    }


def format_report(rep: dict) -> str:
    lines = [
        "# scenery_sand_occlusion_v1.txt — Option A rock/coral-only occluder attestation",
        "INSTRUMENT=scenery_sand_occlusion_probe.py",
        "SCENERY_DIR=%s" % rep["scenery_dir"],
        "LAYER_MID_REEF_SHA12=%s" % rep["shas"]["mid_reef"],
        "LAYER_FG_LEFT_SHA12=%s" % rep["shas"]["fg_left"],
        "LAYER_FG_RIGHT_SHA12=%s" % rep["shas"]["fg_right"],
        "MID_SAND_OPAQUE_PX=%d" % rep["mid_sand_opaque_px"],
        "FG_LEFT_SAND_OPAQUE_PX=%d" % rep["fg_left_sand_opaque_px"],
        "FG_RIGHT_SAND_OPAQUE_PX=%d" % rep["fg_right_sand_opaque_px"],
        "FG_LEFT_INTERIOR_HOLES_PX=%d" % rep["fg_left_interior_holes_px"],
        "FG_RIGHT_INTERIOR_HOLES_PX=%d" % rep["fg_right_interior_holes_px"],
    ]
    for label, info in rep["fish_checks"].items():
        lines.append("FISH_%s_VISIBLE_PCT=%.2f (occluded=%d/%d)" % (
            label.upper(), info["visible_pct"], info["occluded_px"], info["total_px"]))
    for p in rep["problems"]:
        lines.append("PROBLEM=%s" % p)
    lines.append("VERDICT: %s" % rep["verdict"])
    return "\n".join(lines) + "\n"


def _copy_scenery(dst: str) -> None:
    os.makedirs(dst, exist_ok=True)
    for fn in ("manifest.json", "mid_reef.png", "fg_left.png", "fg_right.png"):
        shutil.copy2(os.path.join(DEFAULT_SCENERY, fn), os.path.join(dst, fn))


def selftest() -> int:
    checks = []

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok))
        print("SAND-OCC-SELFTEST %-4s %-34s %s" % ("PASS" if ok else "FAIL", name, detail))

    # 1. Clean shipped scenery must PASS.
    r0 = evaluate(DEFAULT_SCENERY)
    rec("pos_shipped_scenery_clean", r0["verdict"] == "PASS",
        "verdict=%s problems=%d" % (r0["verdict"], len(r0["problems"])))

    with tempfile.TemporaryDirectory() as td:
        # 2. Planted flat sand patch in mid_reef open sand corridor -> FAIL.
        d1 = os.path.join(td, "mid_sand")
        _copy_scenery(d1)
        p = os.path.join(d1, "mid_reef.png")
        arr = np.array(Image.open(p).convert("RGBA"))
        arr[90:130, 500:650, 3] = 255  # screen y=514..554, x=601..751
        Image.fromarray(arr).save(p)
        r1 = evaluate(d1)
        rec("neg_planted_mid_reef_sand_caught",
            r1["verdict"] == "FAIL" and r1["mid_sand_opaque_px"] > 0,
            "mid_sand_px=%d verdict=%s" % (r1["mid_sand_opaque_px"], r1["verdict"]))

        # 3. Planted sand wedge in fg_left bottom-right corner -> FAIL.
        d2 = os.path.join(td, "fgl_sand")
        _copy_scenery(d2)
        p = os.path.join(d2, "fg_left.png")
        arr = np.array(Image.open(p).convert("RGBA"))
        arr[175:210, 260:300, 3] = 255
        Image.fromarray(arr).save(p)
        r2 = evaluate(d2)
        rec("neg_planted_fg_left_sand_caught",
            r2["verdict"] == "FAIL" and r2["fg_left_sand_opaque_px"] > 0,
            "fg_left_sand_px=%d verdict=%s" % (r2["fg_left_sand_opaque_px"], r2["verdict"]))

        # 4. Planted sand apron in fg_right bottom-left corner -> FAIL.
        d3 = os.path.join(td, "fgr_sand")
        _copy_scenery(d3)
        p = os.path.join(d3, "fg_right.png")
        arr = np.array(Image.open(p).convert("RGBA"))
        arr[140:190, 20:70, 3] = 255
        Image.fromarray(arr).save(p)
        r3 = evaluate(d3)
        rec("neg_planted_fg_right_sand_caught",
            r3["verdict"] == "FAIL" and r3["fg_right_sand_opaque_px"] > 0,
            "fg_right_sand_px=%d verdict=%s" % (r3["fg_right_sand_opaque_px"], r3["verdict"]))

        # 5. Planted Swiss-cheese interior holes in solid fg_left boulder -> FAIL.
        d4 = os.path.join(td, "fgl_holes")
        _copy_scenery(d4)
        p = os.path.join(d4, "fg_left.png")
        arr = np.array(Image.open(p).convert("RGBA"))
        arr[100:115, 50:65, 3] = 0
        Image.fromarray(arr).save(p)
        r4 = evaluate(d4)
        rec("neg_planted_fg_left_holes_caught",
            r4["verdict"] == "FAIL" and r4["fg_left_interior_holes_px"] >= 200,
            "holes_px=%d verdict=%s" % (r4["fg_left_interior_holes_px"], r4["verdict"]))

    n_ok = sum(1 for _, ok in checks if ok)
    print("SAND-OCC-SELFTEST %s (%d/%d controls)" % (
        "PASS" if n_ok == len(checks) else "FAIL", n_ok, len(checks)))
    return 0 if n_ok == len(checks) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenery-dir", default=DEFAULT_SCENERY)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--record", default=None, help="write report to PATH")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    rep = evaluate(args.scenery_dir)
    text = format_report(rep)
    sys.stdout.write(text)
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        with open(args.record, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(text)
    return 0 if rep["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
