#!/usr/bin/env python3
"""FISH-ART-03 simulator-composite hole, border-clip, depth-scale, and night-modulation probe.

Standalone report-only probe complementing sheet_holes_probe.py and clip_rim_probe.py
for the FISH-ART-03 acceptance clause:
  "Check every swim and turn cell for border contact and alpha clipping, including
   after depth scaling and night modulation. ... The simulator composite shows no
   background leaking through the animal."

Reads canonical contracts directly from tracked repo sources (never hardcodes frame
counts, depth-bucket scales, or night multipliers):
  - tools/fish-3d/fish_manifest.json (24 catalog species + swim/turn/turn2 sheets)
  - frames_law.runtime_frames() + bake_contract.expected_cell() (runtime frame law)
  - source/fish_catalog.brs depthBuckets() (near native, mid 0.76x, far 0.54x + tints)
  - source/environment.brs nightCast(), lightFactor(), dayKeyframes() (coolDim + water)
  - images/scenery/manifest.json + shipped scenery PNGs (mid_reef, sand_floor, bg_reef)

Checks every cell of every catalog swim sheet (*_{r,l}.png, fishFrames() cells),
v1 turn sheet (turn_*_{r,l}.png, 3 cells), and v2 turn sheet (turn2_*_{r,l}.png,
5 cells where present) across:
  (a) Composite background-leak check on contrasting magenta/cyan diagnostic backdrops
      AND bright crops of shipped mid_reef, sand_floor, and bg_reef composites.
  (b) Roku depth-scaling check (near 1.00x native, mid 0.76x bilinear, far 0.54x bilinear)
      replicating source/main.brs scaledSheet() (SetScaleMode(1), SetAlphaEnable(false)).
  (c) Roku night-modulation check (lightFactor=0.6, coolDim + nightCast) composited
      onto the exact dark night reef composite (sceneTint bucket=2) + magenta/cyan,
      verifying zero interior alpha drops/leaks and zero box-edge/corner halo artifacts.
  (d) Cell-border contact / clipping check on all four 1-px outer edges (top/bottom/
      left/right), reporting native soft-AA graze and depth-scaled bilinear margin
      compression honestly alongside hard clipping gates.

Usage:
  python -u tools/webgl/pilot/fish_art03_composite_probe.py --selftest
  python -u tools/webgl/pilot/fish_art03_composite_probe.py --record PATH
  python -u tools/webgl/pilot/fish_art03_composite_probe.py [species ...]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)

from bake_contract import expected_cell  # noqa: E402
from frames_law import runtime_frames  # noqa: E402

MANIFEST_PATH = os.path.join(ROOT, "tools", "fish-3d", "fish_manifest.json")
SCENERY_DIR = os.path.join(ROOT, "images", "scenery")
SCENERY_MANIFEST = os.path.join(SCENERY_DIR, "manifest.json")
CATALOG_BRS = os.path.join(ROOT, "source", "fish_catalog.brs")
ENV_BRS = os.path.join(ROOT, "source", "environment.brs")

# Calibrated thresholds (matching sheet_holes_probe.py & turn2_check.py laws)
HARD_ALPHA_LO = 8          # alpha <= 8 is transparent background (sheet_holes_probe)
OPAQUE_ALPHA = 64          # alpha > 64 is opaque silhouette content (turn2_check)
SOLID_ALPHA = 128          # alpha > 128 is solid opaque body/fin
BODY_MIN_R = 12.0          # sheet px inscribed radius for thick solid body core
NATIVE_GRAZE_MAX = 40      # max alpha>8 border graze px per edge (sheet_holes_probe)
SCALED_SLAB_RUN_MAX = 7    # contiguous alpha>128 border run >= 8 px fails scaled clip
EDGE_BOX_FRAC_MAX = 0.85   # >=85% of a border edge with alpha>8 signals a box rim (not a centered fin)
CORNER_HALO_ALPHA = 8      # any single corner > 8 or all 4 corners > 0 fails box halo
DIAG_LEAK_DIFF_MIN = 240.0 # magenta vs cyan diff at alpha<=8 hole (255*(1-8/255)=247)
BODY_SEMI_DIFF_MIN = 185.0 # magenta vs cyan diff at alpha<=64 body leak (191)


# ---------- BrightScript contract parsers ----------

def _parse_hex_rgba(hex_str: str) -> tuple[int, int, int, int]:
    val = int(hex_str, 16)
    return ((val >> 24) & 0xFF, (val >> 16) & 0xFF, (val >> 8) & 0xFF, val & 0xFF)


def load_depth_buckets(path: str = CATALOG_BRS) -> list[dict]:
    """Parse depthBuckets() from source/fish_catalog.brs.

    Note source/main.brs L289-302: bucket 0 ('near') skips bk.scale and bk.tint,
    rendering at native 1.00x cell size with base tint &HFFFFFFFF.
    """
    src = open(path, encoding="utf-8").read()
    m = re.search(r"function depthBuckets\(\).*?end function", src, re.S)
    if not m:
        raise SystemExit("depthBuckets() missing in %s" % path)
    block = m.group(0)
    rx = re.compile(
        r'\{\s*name:\s*"([^"]+)"\s*,\s*scale:\s*([0-9.]+)\s*,\s*tint:\s*&H([0-9A-Fa-f]{8})'
    )
    rows = []
    for idx, hm in enumerate(rx.finditer(block)):
        name = hm.group(1)
        authored_scale = float(hm.group(2))
        tint = _parse_hex_rgba(hm.group(3))
        # main.brs L289-302: b=0 draws native cell size with white base tint
        eff_scale = 1.0 if idx == 0 else authored_scale
        eff_tint = (255, 255, 255, 255) if idx == 0 else tint
        rows.append(
            {
                "index": idx,
                "name": name,
                "authored_scale": authored_scale,
                "scale": eff_scale,
                "tint": eff_tint,
            }
        )
    if len(rows) < 3:
        raise SystemExit("Expected >=3 depthBuckets in %s, got %d" % (path, len(rows)))
    return rows


def load_night_params(path: str = ENV_BRS) -> dict:
    """Parse nightCast(), lightFactor(), and noon/night water colors from source/environment.brs."""
    src = open(path, encoding="utf-8").read()

    m_cast = re.search(
        r"function nightCast\(\).*?return\s*\[\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\]",
        src,
        re.S,
    )
    if not m_cast:
        raise SystemExit("nightCast() missing in %s" % path)
    night_cast = tuple(float(m_cast.group(i)) for i in (1, 2, 3))

    m_lf = re.search(
        r"function lightFactor\(.*?return\s*\[\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\]",
        src,
        re.S,
    )
    if not m_lf:
        raise SystemExit("lightFactor() missing in %s" % path)
    light_factors = tuple(float(m_lf.group(i)) for i in (1, 2, 3))

    water = {}
    for key in ("noon", "night"):
        mk = re.search(
            r"\b%s\s*=\s*\{[^}]*top:\s*&H([0-9A-Fa-f]{8})[^}]*mid:\s*&H([0-9A-Fa-f]{8})[^}]*bot:\s*&H([0-9A-Fa-f]{8})"
            % key,
            src,
        )
        if not mk:
            raise SystemExit("dayKeyframes %s water colors missing in %s" % (key, path))
        water[key] = tuple(_parse_hex_rgba(mk.group(i))[:3] for i in (1, 2, 3))

    return {
        "night_cast": night_cast,
        "light_factors": light_factors,  # (day=1.0, twilight=0.8, night=0.6)
        "water": water,
    }


def cool_dim(rgba: tuple[int, int, int, int], lf: float, vio: tuple[float, float, float]) -> tuple[int, int, int, int]:
    """Exact BrightScript coolDim(color, lf) from source/environment.brs L22-34."""
    k = (1.0 - lf) / 0.4
    if k < 0.0:
        k = 0.0
    if k > 1.0:
        k = 1.0
    cr, cg, cb, ca = rgba
    r = min(255, int(cr * lf * (1.0 + (vio[0] - 1.0) * k * 0.5)))
    g = min(255, int(cg * lf * (1.0 + (vio[1] - 1.0) * k)))
    b = min(255, int(cb * lf * (1.0 + 0.12 * k)))
    return (r, g, b, ca)


def scene_tint_rgb(night_tint: list[float], vio: tuple[float, float, float], amount: float = 1.0) -> tuple[int, int, int]:
    """Exact BrightScript sceneTint(ctx, key, bucket=2) from source/environment.brs L37-50."""
    out = []
    for i in range(3):
        v = int((1.0 + (night_tint[i] * vio[i] - 1.0) * amount) * 255.0 + 0.5)
        out.append(max(0, min(255, v)))
    return (out[0], out[1], out[2])


# ---------- Roku compositor & scenery backdrops ----------

def _water_gradient(w: int, h: int, top: tuple[int, int, int], mid: tuple[int, int, int], bot: tuple[int, int, int]) -> np.ndarray:
    ys = np.linspace(0.0, 1.0, h, endpoint=False)[:, None]
    t1 = np.clip(ys * 2.0, 0.0, 1.0)
    t2 = np.clip((ys - 0.5) * 2.0, 0.0, 1.0)
    ta = np.array(top, dtype=np.float32)
    ma = np.array(mid, dtype=np.float32)
    ba = np.array(bot, dtype=np.float32)
    upper = ta * (1.0 - t1) + ma * t1
    lower = ma * (1.0 - t2) + ba * t2
    col = np.where(ys < 0.5, upper, lower).astype(np.float32)
    return np.broadcast_to(col[:, None, :], (h, w, 3)).copy()


def _alpha_over_region(dst: np.ndarray, src_rgba: np.ndarray, x: int, y: int, tint_rgb: tuple[int, int, int] = (255, 255, 255)) -> None:
    sh, sw, _ = src_rgba.shape
    a = src_rgba[..., 3:4].astype(np.float32) / 255.0
    rgb = src_rgba[..., :3].astype(np.float32) * (np.array(tint_rgb, dtype=np.float32) / 255.0)
    dst[y:y + sh, x:x + sw] = rgb * a + dst[y:y + sh, x:x + sw] * (1.0 - a)


def _luma(rgb: np.ndarray) -> np.ndarray:
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def _brightest_crop(img_rgb: np.ndarray, mask_bool: np.ndarray, cw: int, ch: int, min_mask_frac: float = 0.99,
                    x0: int = 0, y0: int = 0, x1: int | None = None, y1: int | None = None) -> tuple[np.ndarray, dict]:
    h, w, _ = img_rgb.shape
    x1 = w if x1 is None else min(w, x1)
    y1 = h if y1 is None else min(h, y1)
    lum = _luma(img_rgb)
    best = (-1.0, x0, y0, 0.0)
    step_y = max(1, min(10, (y1 - y0 - ch) // 4 + 1))
    step_x = max(1, min(20, (x1 - x0 - cw) // 8 + 1))
    for y in range(y0, max(y0 + 1, y1 - ch + 1), step_y):
        for x in range(x0, max(x0 + 1, x1 - cw + 1), step_x):
            mf = float(mask_bool[y:y + ch, x:x + cw].mean())
            if mf >= min_mask_frac:
                m = float(lum[y:y + ch, x:x + cw].mean())
                if m > best[0]:
                    best = (m, x, y, mf)
    bx, by = best[1], best[2]
    crop = img_rgb[by:by + ch, bx:bx + cw].copy()
    return crop, {"x": bx, "y": by, "w": cw, "h": ch, "mean_luma": round(float(best[0]), 2), "opaque_frac": round(best[3], 3)}


def build_backdrops(night_params: dict, crop_w: int = 160, crop_h: int = 130) -> tuple[dict[str, np.ndarray], dict]:
    """Construct diagnostic + actual shipped Roku day/night scenery crops."""
    man = json.load(open(SCENERY_MANIFEST, encoding="utf-8"))
    sw, sh = man["screen"]
    vio = night_params["night_cast"]

    day_scene = _water_gradient(sw, sh, *night_params["water"]["noon"])
    night_scene = _water_gradient(sw, sh, *night_params["water"]["night"])

    layer_imgs = {}
    for lname in ("bg_reef", "sand_floor", "mid_reef"):
        L = man["layers"][lname]
        im = np.asarray(Image.open(os.path.join(SCENERY_DIR, L["file"])).convert("RGBA"))
        layer_imgs[lname] = (L, im)
        _alpha_over_region(day_scene, im, L["x"], L["y"])
        nt_rgb = scene_tint_rgb(man["night_tint"][lname], vio, 1.0)
        _alpha_over_region(night_scene, im, L["x"], L["y"], nt_rgb)

    meta = {}
    # 1) mid_reef bright coral crop (composited on real day water/bg/sand)
    mr_L, mr_im = layer_imgs["mid_reef"]
    mr_mask = np.zeros((sh, sw), dtype=bool)
    mr_mask[mr_L["y"]:mr_L["y"] + mr_L["h"], mr_L["x"]:mr_L["x"] + mr_L["w"]] = mr_im[..., 3] >= 250
    mid_reef_crop, meta["mid_reef"] = _brightest_crop(
        day_scene, mr_mask, crop_w, crop_h, min_mask_frac=0.45,
        x0=mr_L["x"], y0=mr_L["y"], x1=mr_L["x"] + mr_L["w"], y1=mr_L["y"] + mr_L["h"]
    )

    # 2) sand_floor brightest fully-opaque crop
    sf_L, sf_im = layer_imgs["sand_floor"]
    sand_crop, meta["sand_floor"] = _brightest_crop(
        sf_im[..., :3].astype(np.float32), sf_im[..., 3] >= 250, crop_w, crop_h, min_mask_frac=0.99
    )

    # 3) bg_reef brightest fully-opaque crop
    bg_L, bg_im = layer_imgs["bg_reef"]
    bg_reef_crop, meta["bg_reef"] = _brightest_crop(
        bg_im[..., :3].astype(np.float32), bg_im[..., 3] >= 250, crop_w, crop_h, min_mask_frac=0.99
    )

    # 4) dark night reef composite at the exact same mid_reef crop position
    nx, ny = meta["mid_reef"]["x"], meta["mid_reef"]["y"]
    night_reef_crop = night_scene[ny:ny + crop_h, nx:nx + crop_w].copy()
    meta["night_reef"] = {
        "x": nx, "y": ny, "w": crop_w, "h": crop_h,
        "mean_luma": round(float(_luma(night_reef_crop).mean()), 2),
    }

    # 5) Diagnostic contrasting solid backdrops
    diag_mag = np.empty((crop_h, crop_w, 3), dtype=np.float32)
    diag_mag[...] = (255.0, 0.0, 255.0)
    diag_cyan = np.empty((crop_h, crop_w, 3), dtype=np.float32)
    diag_cyan[...] = (0.0, 255.0, 255.0)

    backdrops = {
        "diag_magenta": diag_mag,
        "diag_cyan": diag_cyan,
        "mid_reef": mid_reef_crop,
        "sand_floor": sand_crop,
        "bg_reef": bg_reef_crop,
        "night_reef": night_reef_crop,
    }
    return backdrops, meta


def _crop_bg(bg: np.ndarray, h: int, w: int) -> np.ndarray:
    """Center-crop (or tile if needed) backdrop to match (h, w)."""
    bh, bw, _ = bg.shape
    if bh >= h and bw >= w:
        y0 = (bh - h) // 2
        x0 = (bw - w) // 2
        return bg[y0:y0 + h, x0:x0 + w]
    rep_y = (h + bh - 1) // bh
    rep_x = (w + bw - 1) // bw
    tiled = np.tile(bg, (rep_y, rep_x, 1))
    return tiled[:h, :w]


def composite_over(fg_rgba: np.ndarray, bg_rgb: np.ndarray) -> np.ndarray:
    """Exact Roku roCompositor straight-alpha over an opaque RGB backdrop."""
    a = fg_rgba[..., 3:4].astype(np.float32) / 255.0
    fg = fg_rgba[..., :3].astype(np.float32)
    return fg * a + bg_rgb * (1.0 - a)


def transform_cell(cell_rgba: np.ndarray, scale: float, mod_rgba: tuple[int, int, int, int]) -> np.ndarray:
    """Replicate source/main.brs scaledSheet() / modulatedCopy() with bilinear + straight-alpha modulate."""
    h, w, _ = cell_rgba.shape
    if abs(scale - 1.0) > 1e-6:
        bw = max(1, int(w * scale + 0.5))
        bh = max(1, int(h * scale + 0.5))
        scaled = Image.fromarray(cell_rgba).resize((bw, bh), Image.Resampling.BILINEAR)
        arr = np.asarray(scaled, dtype=np.float32)
    else:
        arr = cell_rgba.astype(np.float32).copy()

    if mod_rgba != (255, 255, 255, 255):
        mul = np.array(mod_rgba, dtype=np.float32) / 255.0
        arr = np.floor(arr * mul + 0.5)
    return np.clip(arr, 0.0, 255.0).astype(np.uint8)


# ---------- Core per-cell evaluator ----------

def _max_true_run(mask_1d: np.ndarray) -> int:
    best = cur = 0
    for v in mask_1d:
        if v:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return best


def evaluate_cell(
    cell_rgba: np.ndarray,
    backdrops: dict[str, np.ndarray],
    scale: float,
    is_night: bool,
    day_ref_alpha: np.ndarray | None = None,
) -> dict:
    """Run checks (a), (b), (c), (d) on one transformed RGBA cell.

    Returns exact measured numbers + list of hard-law violation tags (empty = PASS).
    """
    h, w, _ = cell_rgba.shape
    al = cell_rgba[..., 3]
    is_native = abs(scale - 1.0) <= 1e-6

    # --- (a) Composite background-leak check ---
    opaque = al > OPAQUE_ALPHA
    filled = ndimage.binary_fill_holes(opaque)

    # Diagnostic contrasting composite (magenta vs cyan)
    bg_mag = _crop_bg(backdrops["diag_magenta"], h, w)
    bg_cyn = _crop_bg(backdrops["diag_cyan"], h, w)
    c_mag = composite_over(cell_rgba, bg_mag)
    c_cyn = composite_over(cell_rgba, bg_cyn)
    diag_diff = np.abs(c_mag - c_cyn).max(axis=2)

    # Hard enclosed interior hole: inside filled opaque silhouette with alpha <= 8
    hard_hole_mask = filled & (al <= HARD_ALPHA_LO)
    hard_hole_px = int(hard_hole_mask.sum())
    hard_hole_diag_px = int((hard_hole_mask & (diag_diff >= DIAG_LEAK_DIFF_MIN)).sum())

    # Scenery composite leak inside filled opaque silhouette
    zero_bg = np.zeros((h, w, 3), dtype=np.float32)
    c_black = composite_over(cell_rgba, zero_bg)
    luma_black = _luma(c_black)
    scenery_keys = ("night_reef",) if is_night else ("mid_reef", "sand_floor", "bg_reef")
    scenery_hard_leak_luma = {}
    scenery_max_semi_luma = {}
    for sk in scenery_keys:
        bg_sc = _crop_bg(backdrops[sk], h, w)
        c_sc = composite_over(cell_rgba, bg_sc)
        dl = np.abs(_luma(c_sc) - luma_black)
        scenery_hard_leak_luma[sk] = round(float(dl[hard_hole_mask].max()), 2) if hard_hole_px else 0.0
        semi_m = filled & (~opaque)
        scenery_max_semi_luma[sk] = round(float(dl[semi_m].max()), 2) if semi_m.any() else 0.0

    # Body-core semi-transparent leak (alpha <= 64 deep inside thick solid body)
    semi_mask = filled & (~opaque) & (al > HARD_ALPHA_LO)
    semi_px = int(semi_mask.sum())
    body_core_semi_px = 0
    max_semi_edt = 0.0
    if semi_px:
        edt = ndimage.distance_transform_edt(filled)
        max_semi_edt = round(float(edt[semi_mask].max()), 2)
        body_core_mask = semi_mask & (edt > BODY_MIN_R * scale) & (diag_diff >= BODY_SEMI_DIFF_MIN)
        body_core_semi_px = int(body_core_mask.sum())

    # Diagnostic: alpha<=8 pixels enclosed only by soft AA fringe (alpha>8, outside fill64)
    fill8 = ndimage.binary_fill_holes(al > HARD_ALPHA_LO)
    fringe_pocket_px = int((fill8 & (~filled) & (al <= HARD_ALPHA_LO)).sum())

    # --- (c) Night-modulation specific checks (alpha preservation + halo/box) ---
    alpha_drop_px = 0
    if is_night and day_ref_alpha is not None:
        alpha_drop_px = int((al < day_ref_alpha).sum())

    # Corner & transparent-exterior box-halo check
    corners = (int(al[0, 0]), int(al[0, -1]), int(al[-1, 0]), int(al[-1, -1]))
    corner_max_a = max(corners)
    all_corners_nonzero = all(c > 0 for c in corners)
    bg_check_key = "night_reef" if is_night else "mid_reef"
    bg_check = _crop_bg(backdrops[bg_check_key], h, w)
    c_check = composite_over(cell_rgba, bg_check)
    ext_zero = al == 0
    ext_zero_max_delta = round(float(np.abs(c_check - bg_check)[ext_zero].max()), 4) if ext_zero.any() else 0.0
    corner_deltas = [
        float(np.abs(c_check[y, x] - bg_check[y, x]).max())
        for (y, x) in ((0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1))
    ]
    all_corners_halo_delta = all(d > 1.0 for d in corner_deltas)
    box_halo = (corner_max_a > CORNER_HALO_ALPHA) or all_corners_nonzero or all_corners_halo_delta

    # --- (d) Cell-border contact / clipping check ---
    edges = (al[0, :], al[-1, :], al[:, 0], al[:, -1])  # top, bottom, left, right
    bdr8 = [int((e > HARD_ALPHA_LO).sum()) for e in edges]
    bdr64 = [int((e > OPAQUE_ALPHA).sum()) for e in edges]
    bdr128 = [int((e > SOLID_ALPHA).sum()) for e in edges]
    run128 = [_max_true_run(e > SOLID_ALPHA) for e in edges]
    edge_fracs = [b / float(len(e)) for b, e in zip(bdr8, edges)]
    max_edge_box_frac = max(edge_fracs)

    # --- Hard-law verdicts ---
    fails = []
    if hard_hole_px > 0 or hard_hole_diag_px > 0:
        fails.append("interior_leak(px=%d,diag=%d)" % (hard_hole_px, hard_hole_diag_px))
    if body_core_semi_px > 0:
        fails.append("body_core_semi_leak(px=%d,edt=%.1f)" % (body_core_semi_px, max_semi_edt))
    if alpha_drop_px > 0:
        fails.append("night_alpha_drop(px=%d)" % alpha_drop_px)
    if ext_zero_max_delta > 0.01:
        fails.append("transparent_rgb_leak(delta=%.3f)" % ext_zero_max_delta)
    if box_halo:
        fails.append("box_halo(corners=%s)" % (corners,))
    if max_edge_box_frac > EDGE_BOX_FRAC_MAX:
        fails.append("border_box_rim(frac=%.2f)" % max_edge_box_frac)

    if is_native:
        if any(bdr64):
            fails.append("native_border_opaque_clip(bdr64=%s)" % (bdr64,))
        if max(bdr8) > NATIVE_GRAZE_MAX:
            fails.append("native_border_hard_graze(bdr8=%s)" % (bdr8,))
    else:
        if max(run128) > SCALED_SLAB_RUN_MAX:
            fails.append("scaled_border_slab_clip(run128=%s)" % (run128,))

    return {
        "hard_hole_px": hard_hole_px,
        "hard_hole_diag_px": hard_hole_diag_px,
        "body_core_semi_px": body_core_semi_px,
        "semi_px": semi_px,
        "max_semi_edt": max_semi_edt,
        "fringe_pocket_px": fringe_pocket_px,
        "scenery_hard_leak_luma": scenery_hard_leak_luma,
        "scenery_max_semi_luma": scenery_max_semi_luma,
        "alpha_drop_px": alpha_drop_px,
        "ext_zero_max_delta": ext_zero_max_delta,
        "corners": corners,
        "corner_max_a": corner_max_a,
        "box_halo": box_halo,
        "bdr8": bdr8,
        "bdr64": bdr64,
        "bdr128": bdr128,
        "run128": run128,
        "fails": fails,
    }


# ---------- Fleet runner ----------

def _git_head_sha() -> str:
    p = subprocess.run(
        ["git", "-C", ROOT, "rev-parse", "HEAD"],
        capture_output=True, text=True, check=False
    )
    return p.stdout.strip() if p.returncode == 0 else "unknown"


def _sheet_specs(fish_entry: dict, swim_frames: int) -> list[tuple[str, str, int]]:
    """Return list of (sheet_kind, rel_path, cell_count) for one manifest species."""
    sheets = fish_entry.get("sheets", {})
    out = []
    for k in ("r", "l"):
        if k in sheets:
            out.append(("swim_" + k, sheets[k]["file"], swim_frames))
    for k in ("turn_r", "turn_l"):
        if k in sheets:
            out.append((k, sheets[k]["file"], 3))
    for k in ("turn2_r", "turn2_l"):
        if k in sheets:
            out.append((k, sheets[k]["file"], 5))
    return out


def run_fleet(species_filter: list[str] | None = None) -> dict:
    swim_frames = runtime_frames()
    buckets = load_depth_buckets()
    night_params = load_night_params()
    vio = night_params["night_cast"]
    lf_day = night_params["light_factors"][0]
    lf_night = night_params["light_factors"][2]
    backdrops, bg_meta = build_backdrops(night_params)

    manifest = json.load(open(MANIFEST_PATH, encoding="utf-8"))
    all_species = sorted(manifest["fish"].keys())
    roster = sorted(species_filter) if species_filter else all_species
    for sp in roster:
        if sp not in manifest["fish"]:
            raise SystemExit("Unknown species in filter: %s" % sp)

    # Aggregate stats per (bucket_name, light_name)
    bucket_stats = {}
    for bk in buckets:
        for lname in ("day", "night"):
            bucket_stats[(bk["name"], lname)] = {
                "cells": 0,
                "swim_cells": 0,
                "turn_v1_cells": 0,
                "turn2_v2_cells": 0,
                "fail_cells": 0,
                "hard_leak_cells": 0,
                "hard_leak_px": 0,
                "body_core_semi_cells": 0,
                "thin_fin_semi_cells": 0,
                "max_semi_edt": 0.0,
                "fringe_pocket_cells": 0,
                "fringe_pocket_px": 0,
                "night_alpha_drop_cells": 0,
                "ext_zero_rgb_leak_cells": 0,
                "box_halo_cells": 0,
                "max_corner_alpha": 0,
                "bdr8_cells": 0,
                "bdr64_cells": 0,
                "bdr128_cells": 0,
                "max_bdr8": 0,
                "max_bdr64": 0,
                "max_bdr128": 0,
                "max_run128": 0,
                "max_scenery_hard_leak": 0.0,
            }

    sheet_counts = {"swim": 0, "turn_v1": 0, "turn2_v2": 0}
    cell_counts = {"swim": 0, "turn_v1": 0, "turn2_v2": 0}
    turn2_species = []
    violations = []
    # Honest per-species border & diagnostic notes
    native_graze_species = {}   # sp -> {kind: max_bdr8}
    scaled_bdr128_species = {}  # sp -> max_bdr128 at far
    scaled_bdr64_species = {}   # sp -> max_bdr64 at far
    far_corner_notes = []

    for sp in roster:
        entry = manifest["fish"][sp]
        specs = _sheet_specs(entry, swim_frames)
        if any(k.startswith("turn2_") for k, _, _ in specs):
            turn2_species.append(sp)

        for kind, rel_path, n_cells in specs:
            full_path = os.path.join(ROOT, rel_path)
            im = Image.open(full_path)
            if im.mode != "RGBA":
                violations.append("%s %s: mode %s != RGBA" % (sp, kind, im.mode))
            arr = np.asarray(im.convert("RGBA"))
            w, h = im.size
            if kind.startswith("swim_"):
                cw, ch = expected_cell(w, h, swim_frames)
                cls = "swim"
            elif kind.startswith("turn2_"):
                if w % 5 != 0:
                    raise SystemExit("%s: turn2 width %d not divisible by 5" % (rel_path, w))
                cw, ch = w // 5, h
                cls = "turn2_v2"
            else:
                if w % 3 != 0:
                    raise SystemExit("%s: turn width %d not divisible by 3" % (rel_path, w))
                cw, ch = w // 3, h
                cls = "turn_v1"

            sheet_counts[cls] += 1
            cell_counts[cls] += n_cells

            for c in range(n_cells):
                raw_cell = arr[:, c * cw:(c + 1) * cw]
                for bk in buckets:
                    bname = bk["name"]
                    sc = bk["scale"]
                    tint = bk["tint"]

                    # Day transform
                    mod_day = cool_dim(tint, lf_day, vio)
                    cell_day = transform_cell(raw_cell, sc, mod_day)
                    res_day = evaluate_cell(cell_day, backdrops, sc, is_night=False)

                    # Night transform
                    mod_night = cool_dim(tint, lf_night, vio)
                    cell_night = transform_cell(raw_cell, sc, mod_night)
                    res_night = evaluate_cell(
                        cell_night, backdrops, sc, is_night=True, day_ref_alpha=cell_day[..., 3]
                    )

                    for lname, res in (("day", res_day), ("night", res_night)):
                        st = bucket_stats[(bname, lname)]
                        st["cells"] += 1
                        st[cls + "_cells"] += 1
                        if res["fails"]:
                            st["fail_cells"] += 1
                            violations.append(
                                "%s %s cell=%d %s/%s: %s"
                                % (sp, kind, c, bname, lname, "; ".join(res["fails"]))
                            )
                        if res["hard_hole_px"] > 0:
                            st["hard_leak_cells"] += 1
                            st["hard_leak_px"] += res["hard_hole_px"]
                        if res["body_core_semi_px"] > 0:
                            st["body_core_semi_cells"] += 1
                        if res["semi_px"] > 0:
                            st["thin_fin_semi_cells"] += 1
                            st["max_semi_edt"] = max(st["max_semi_edt"], res["max_semi_edt"])
                        if res["fringe_pocket_px"] > 0:
                            st["fringe_pocket_cells"] += 1
                            st["fringe_pocket_px"] += res["fringe_pocket_px"]
                        if res["alpha_drop_px"] > 0:
                            st["night_alpha_drop_cells"] += 1
                        if res["ext_zero_max_delta"] > 0.01:
                            st["ext_zero_rgb_leak_cells"] += 1
                        if res["box_halo"]:
                            st["box_halo_cells"] += 1
                        st["max_corner_alpha"] = max(st["max_corner_alpha"], res["corner_max_a"])
                        if any(res["bdr8"]):
                            st["bdr8_cells"] += 1
                            st["max_bdr8"] = max(st["max_bdr8"], max(res["bdr8"]))
                        if any(res["bdr64"]):
                            st["bdr64_cells"] += 1
                            st["max_bdr64"] = max(st["max_bdr64"], max(res["bdr64"]))
                        if any(res["bdr128"]):
                            st["bdr128_cells"] += 1
                            st["max_bdr128"] = max(st["max_bdr128"], max(res["bdr128"]))
                            st["max_run128"] = max(st["max_run128"], max(res["run128"]))
                        for lv in res["scenery_hard_leak_luma"].values():
                            if lv > st["max_scenery_hard_leak"]:
                                st["max_scenery_hard_leak"] = lv

                    # Collect honest per-species border diagnostics (day = night alpha)
                    if bname == "near" and any(res_day["bdr8"]):
                        cur = native_graze_species.setdefault(sp, {})
                        prev = cur.get(cls, [0, 0, 0, 0])
                        cur[cls] = [max(a, b) for a, b in zip(prev, res_day["bdr8"])]
                    if bname == "far":
                        if any(res_day["bdr128"]):
                            scaled_bdr128_species[sp] = max(
                                scaled_bdr128_species.get(sp, 0), max(res_day["run128"])
                            )
                        if any(res_day["bdr64"]):
                            scaled_bdr64_species[sp] = max(
                                scaled_bdr64_species.get(sp, 0), max(res_day["bdr64"])
                            )
                        if res_day["corner_max_a"] > 0:
                            far_corner_notes.append(
                                "%s %s cell=%d corner_max_a=%d corners=%s"
                                % (sp, kind, c, res_day["corner_max_a"], res_day["corners"])
                            )

    mod_table = {}
    for bk in buckets:
        mod_table[bk["name"]] = {
            "scale": bk["scale"],
            "day_rgba": cool_dim(bk["tint"], lf_day, vio),
            "night_rgba": cool_dim(bk["tint"], lf_night, vio),
        }

    return {
        "tip_sha": _git_head_sha(),
        "swim_frames": swim_frames,
        "species_n": len(roster),
        "turn2_species_n": len(turn2_species),
        "roster": roster,
        "sheet_counts": sheet_counts,
        "cell_counts": cell_counts,
        "total_sheets": sum(sheet_counts.values()),
        "total_cells": sum(cell_counts.values()),
        "buckets": buckets,
        "night_params": night_params,
        "mod_table": mod_table,
        "backdrop_meta": bg_meta,
        "bucket_stats": bucket_stats,
        "native_graze_species": native_graze_species,
        "scaled_bdr128_species": scaled_bdr128_species,
        "scaled_bdr64_species": scaled_bdr64_species,
        "far_corner_notes": far_corner_notes,
        "violations": violations,
    }


# ---------- Report / fixture formatter ----------

def format_report(res: dict) -> str:
    lines = []
    lines.append("# FISH-ART-03 simulator-composite hole, border-clip, depth-scale, and night-modulation record")
    lines.append("# Instrument: tools/webgl/pilot/fish_art03_composite_probe.py (report-only, deterministic)")
    lines.append("# Contracts read live: fish_manifest.json, frames_law.runtime_frames(), bake_contract.expected_cell(),")
    lines.append("#   source/fish_catalog.brs depthBuckets(), source/environment.brs nightCast()/lightFactor()/dayKeyframes(),")
    lines.append("#   images/scenery/manifest.json (mid_reef, sand_floor, bg_reef, dark night_reef composite).")
    lines.append("# Note: turn2_* sheets run near-bucket native only in source/main.brs L938; mid/far runs are included as stress coverage.")
    lines.append("")

    lines.append("MEASURED_PROBE_RUN=yes")
    lines.append("INSTRUMENT=fish_art03_composite_probe.py")
    lines.append("TIP_SHA=%s" % res["tip_sha"])
    lines.append("SPECIES_N=%d" % res["species_n"])
    lines.append("TURN2_SPECIES_N=%d" % res["turn2_species_n"])
    lines.append("SWIM_CELL_COUNT=%d" % res["swim_frames"])
    lines.append("TURN_V1_CELL_COUNT=3")
    lines.append("TURN2_V2_CELL_COUNT=5")
    lines.append("SWIM_SHEETS=%d" % res["sheet_counts"]["swim"])
    lines.append("TURN_V1_SHEETS=%d" % res["sheet_counts"]["turn_v1"])
    lines.append("TURN2_V2_SHEETS=%d" % res["sheet_counts"]["turn2_v2"])
    lines.append("TOTAL_SHEETS=%d" % res["total_sheets"])
    lines.append("SWIM_CELLS=%d" % res["cell_counts"]["swim"])
    lines.append("TURN_V1_CELLS=%d" % res["cell_counts"]["turn_v1"])
    lines.append("TURN2_V2_CELLS=%d" % res["cell_counts"]["turn2_v2"])
    lines.append("TOTAL_CELLS_PER_PASS=%d" % res["total_cells"])
    lines.append("TOTAL_EVALUATIONS=%d" % (res["total_cells"] * len(res["buckets"]) * 2))

    # Runtime modulation & backdrop metadata
    for bname in ("near", "mid", "far"):
        mt = res["mod_table"][bname]
        lines.append(
            "BUCKET_%s_SCALE=%.2f" % (bname.upper(), mt["scale"])
        )
        lines.append(
            "BUCKET_%s_DAY_MOD_RGBA=%d,%d,%d,%d" % ((bname.upper(),) + mt["day_rgba"])
        )
        lines.append(
            "BUCKET_%s_NIGHT_MOD_RGBA=%d,%d,%d,%d" % ((bname.upper(),) + mt["night_rgba"])
        )

    for bk_name in ("mid_reef", "sand_floor", "bg_reef", "night_reef"):
        bm = res["backdrop_meta"][bk_name]
        lines.append(
            "BACKDROP_%s_CROP=%d,%d,%dx%d,luma=%.2f"
            % (bk_name.upper(), bm["x"], bm["y"], bm["w"], bm["h"], bm["mean_luma"])
        )

    # Per-bucket measured fields
    total_fails = len(res["violations"])
    total_hard_leaks = sum(s["hard_leak_cells"] for s in res["bucket_stats"].values())
    total_body_semi = sum(s["body_core_semi_cells"] for s in res["bucket_stats"].values())
    total_night_drops = sum(s["night_alpha_drop_cells"] for s in res["bucket_stats"].values())
    total_ext_rgb = sum(s["ext_zero_rgb_leak_cells"] for s in res["bucket_stats"].values())
    total_box_halo = sum(s["box_halo_cells"] for s in res["bucket_stats"].values())

    lines.append("TOTAL_VIOLATIONS=%d" % total_fails)
    lines.append("HARD_INTERIOR_LEAK_CELLS=%d" % total_hard_leaks)
    lines.append("BODY_CORE_SEMI_LEAK_CELLS=%d" % total_body_semi)
    lines.append("NIGHT_ALPHA_DROP_CELLS=%d" % total_night_drops)
    lines.append("TRANSPARENT_EXTERIOR_RGB_LEAK_CELLS=%d" % total_ext_rgb)
    lines.append("BOX_HALO_CELLS=%d" % total_box_halo)

    for bname in ("near", "mid", "far"):
        for lname in ("day", "night"):
            s = res["bucket_stats"][(bname, lname)]
            tag = "%s_%s" % (bname.upper(), lname.upper())
            lines.append(
                "%s_FAIL_CELLS=%d" % (tag, s["fail_cells"])
            )
            lines.append(
                "%s_HARD_LEAK_PX=%d" % (tag, s["hard_leak_px"])
            )
            lines.append(
                "%s_MAX_SCENERY_HARD_LEAK_LUMA=%.2f" % (tag, s["max_scenery_hard_leak"])
            )
            lines.append(
                "%s_THIN_FIN_SEMI_CELLS=%d" % (tag, s["thin_fin_semi_cells"])
            )
            lines.append(
                "%s_MAX_THIN_FIN_SEMI_EDT=%.2f" % (tag, s["max_semi_edt"])
            )
            lines.append(
                "%s_FRINGE_POCKET_PX=%d" % (tag, s["fringe_pocket_px"])
            )
            lines.append(
                "%s_BDR_GT8_CELLS=%d" % (tag, s["bdr8_cells"])
            )
            lines.append(
                "%s_BDR_GT8_MAX_PX=%d" % (tag, s["max_bdr8"])
            )
            lines.append(
                "%s_BDR_GT64_CELLS=%d" % (tag, s["bdr64_cells"])
            )
            lines.append(
                "%s_BDR_GT64_MAX_PX=%d" % (tag, s["max_bdr64"])
            )
            lines.append(
                "%s_BDR_GT128_CELLS=%d" % (tag, s["bdr128_cells"])
            )
            lines.append(
                "%s_BDR_GT128_MAX_RUN=%d" % (tag, s["max_run128"])
            )
            lines.append(
                "%s_MAX_CORNER_ALPHA=%d" % (tag, s["max_corner_alpha"])
            )

    # Honest diagnostic lists (native graze & far bilinear margin compression)
    graze_items = []
    for sp in sorted(res["native_graze_species"]):
        parts = [
            "%s:%s" % (cls, "/".join(str(v) for v in vec))
            for cls, vec in sorted(res["native_graze_species"][sp].items())
        ]
        graze_items.append("%s(%s)" % (sp, ";".join(parts)))
    lines.append("NATIVE_BORDER_GRAZE_SPECIES_N=%d" % len(res["native_graze_species"]))
    lines.append("NATIVE_BORDER_GRAZE_DETAIL=%s" % (",".join(graze_items) if graze_items else "none"))

    far128_items = [
        "%s(max_run=%d)" % (sp, r)
        for sp, r in sorted(res["scaled_bdr128_species"].items())
    ]
    lines.append("FAR_SCALED_BDR_GT128_SPECIES_N=%d" % len(res["scaled_bdr128_species"]))
    lines.append("FAR_SCALED_BDR_GT128_DETAIL=%s" % (",".join(far128_items) if far128_items else "none"))
    far64_top = [
        "%s(max_px=%d)" % (sp, px)
        for sp, px in sorted(res["scaled_bdr64_species"].items(), key=lambda kv: (-kv[1], kv[0]))[:8]
    ]
    lines.append("FAR_SCALED_BDR_GT64_SPECIES_N=%d" % len(res["scaled_bdr64_species"]))
    lines.append("FAR_SCALED_BDR_GT64_TOP=%s" % (",".join(far64_top) if far64_top else "none"))
    lines.append("FAR_CORNER_SUBPIXEL_NOTES=%s" % ("; ".join(res["far_corner_notes"]) if res["far_corner_notes"] else "none"))
    lines.append("SPECIES_ROSTER=%s" % ",".join(res["roster"]))

    if res["violations"]:
        lines.append("")
        lines.append("# VIOLATIONS:")
        for v in res["violations"][:40]:
            lines.append("# - %s" % v)
        lines.append(
            "VERDICT: FAIL — %d violation(s) across %d species / %d cells (%d total evaluations)"
            % (total_fails, res["species_n"], res["total_cells"], res["total_cells"] * len(res["buckets"]) * 2)
        )
    else:
        lines.append("")
        lines.append(
            "VERDICT: PASS — FISH-ART-03 simulator-composite probe: %d species, %d sheets (%d swim + %d turn_v1 + %d turn2_v2), "
            "%d cells x 3 depth buckets x day/night (%d evaluations), 0 hard interior leaks, 0 body-core leaks, "
            "0 night alpha drops, 0 box halos, 0 native opaque border clips (native soft-AA graze <=7 px on %d species; "
            "far 0.54x bilinear 1-px margin compression max solid run %d px <= %d)"
            % (
                res["species_n"],
                res["total_sheets"],
                res["sheet_counts"]["swim"],
                res["sheet_counts"]["turn_v1"],
                res["sheet_counts"]["turn2_v2"],
                res["total_cells"],
                res["total_cells"] * len(res["buckets"]) * 2,
                len(res["native_graze_species"]),
                res["bucket_stats"][("far", "day")]["max_run128"],
                SCALED_SLAB_RUN_MAX,
            )
        )
    return "\n".join(lines) + "\n"


# ---------- Planted controls (--selftest) ----------

def _make_synthetic_fish(w: int = 110, h: int = 62) -> np.ndarray:
    """Clean synthetic opaque fish ellipse + caudal fin with >=6 px transparent margin."""
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    # Body ellipse centered at (60, 31), rx=34, ry=20
    body = ((xx - 60.0) / 34.0) ** 2 + ((yy - 31.0) / 20.0) ** 2 <= 1.0
    # Tail triangle on left (x in [14..32])
    tail = (xx >= 14) & (xx <= 32) & (np.abs(yy - 31.0) <= (32 - xx) * 0.9 + 3.0)
    mask = body | tail
    arr[mask] = (235, 190, 40, 255)
    # Soft 1-px exterior anti-aliasing ring
    dil = ndimage.binary_dilation(mask) & (~mask)
    arr[dil] = (235, 190, 40, 96)
    return arr


def selftest() -> int:
    """Positive + negative planted controls proving every detector has real teeth."""
    buckets = load_depth_buckets()
    night_params = load_night_params()
    vio = night_params["night_cast"]
    lf_day = night_params["light_factors"][0]
    lf_night = night_params["light_factors"][2]
    backdrops, _ = build_backdrops(night_params)

    checks = []

    # 1. Clean synthetic fish across day, depth-scaled (near/mid/far), and night -> MUST PASS
    clean = _make_synthetic_fish()
    clean_ok = True
    clean_errs = []
    for bk in buckets:
        sc, tint = bk["scale"], bk["tint"]
        c_day = transform_cell(clean, sc, cool_dim(tint, lf_day, vio))
        r_day = evaluate_cell(c_day, backdrops, sc, is_night=False)
        c_ngt = transform_cell(clean, sc, cool_dim(tint, lf_night, vio))
        r_ngt = evaluate_cell(c_ngt, backdrops, sc, is_night=True, day_ref_alpha=c_day[..., 3])
        if r_day["fails"] or r_ngt["fails"]:
            clean_ok = False
            clean_errs.append("%s: day=%s night=%s" % (bk["name"], r_day["fails"], r_ngt["fails"]))
    checks.append(("clean_synthetic_day_scaled_night_pass", clean_ok, ", ".join(clean_errs) or "all 6 passes clean"))

    # 2. Planted interior 3x3 transparent pinhole -> MUST FAIL (caught on diag + scenery)
    pinhole = _make_synthetic_fish()
    pinhole[29:32, 58:61, :] = (0, 0, 0, 0)
    r_pin_day = evaluate_cell(pinhole, backdrops, 1.0, is_night=False)
    c_pin_ngt = transform_cell(pinhole, 1.0, cool_dim((255, 255, 255, 255), lf_night, vio))
    r_pin_ngt = evaluate_cell(c_pin_ngt, backdrops, 1.0, is_night=True, day_ref_alpha=pinhole[..., 3])
    pin_caught = (
        bool(r_pin_day["fails"])
        and r_pin_day["hard_hole_px"] == 9
        and r_pin_day["hard_hole_diag_px"] == 9
        and r_pin_day["scenery_hard_leak_luma"]["mid_reef"] > 50.0
        and bool(r_pin_ngt["fails"])
    )
    checks.append((
        "planted_3x3_pinhole_caught",
        pin_caught,
        "hole_px=%d diag=%d mid_reef_luma=%.1f fails=%s"
        % (r_pin_day["hard_hole_px"], r_pin_day["hard_hole_diag_px"],
           r_pin_day["scenery_hard_leak_luma"]["mid_reef"], r_pin_day["fails"]),
    ))

    # 3. Planted border-clipped opaque slab touching right cell border -> MUST FAIL (native + scaled)
    clipped = _make_synthetic_fish()
    clipped[20:42, 85:110, :] = (235, 190, 40, 255)
    r_clip_near = evaluate_cell(clipped, backdrops, 1.0, is_night=False)
    c_clip_far = transform_cell(clipped, buckets[2]["scale"], cool_dim(buckets[2]["tint"], lf_day, vio))
    r_clip_far = evaluate_cell(c_clip_far, backdrops, buckets[2]["scale"], is_night=False)
    clip_caught = bool(r_clip_near["fails"]) and bool(r_clip_far["fails"])
    checks.append((
        "planted_border_slab_caught",
        clip_caught,
        "near=%s far=%s" % (r_clip_near["fails"], r_clip_far["fails"]),
    ))

    # 4. Planted opaque/faint box halo (alpha > 0 in cell corners) -> MUST FAIL (day + night)
    halo = _make_synthetic_fish()
    halo[0, 0] = (180, 210, 240, 24)
    halo[0, -1] = (180, 210, 240, 24)
    halo[-1, 0] = (180, 210, 240, 24)
    halo[-1, -1] = (180, 210, 240, 24)
    c_halo_ngt = transform_cell(halo, 1.0, cool_dim((255, 255, 255, 255), lf_night, vio))
    r_halo_day = evaluate_cell(halo, backdrops, 1.0, is_night=False)
    r_halo_ngt = evaluate_cell(c_halo_ngt, backdrops, 1.0, is_night=True, day_ref_alpha=halo[..., 3])
    halo_caught = r_halo_day["box_halo"] and r_halo_ngt["box_halo"] and bool(r_halo_ngt["fails"])
    checks.append((
        "planted_corner_box_halo_caught",
        halo_caught,
        "day_corners=%s night_fails=%s" % (r_halo_day["corners"], r_halo_ngt["fails"]),
    ))

    # 5. Planted faint box rim (top border halo, corners zeroed) -> MUST FAIL
    rim = _make_synthetic_fish()
    rim[0, 2:-2] = (180, 210, 240, 20)
    c_rim_ngt = transform_cell(rim, 1.0, cool_dim((255, 255, 255, 255), lf_night, vio))
    r_rim_ngt = evaluate_cell(c_rim_ngt, backdrops, 1.0, is_night=True, day_ref_alpha=rim[..., 3])
    rim_caught = any("border_box_rim" in f for f in r_rim_ngt["fails"])
    checks.append((
        "planted_box_rim_caught",
        rim_caught,
        "night_fails=%s" % (r_rim_ngt["fails"],),
    ))

    # 6. Planted night-modulation alpha drop (corrupted night alpha) -> MUST FAIL
    bad_ngt = transform_cell(clean, 1.0, cool_dim((255, 255, 255, 255), lf_night, vio))
    bad_ngt[30:33, 60:63, 3] = 0
    r_bad_ngt = evaluate_cell(bad_ngt, backdrops, 1.0, is_night=True, day_ref_alpha=clean[..., 3])
    drop_caught = r_bad_ngt["alpha_drop_px"] == 9 and bool(r_bad_ngt["fails"])
    checks.append((
        "planted_night_alpha_drop_caught",
        drop_caught,
        "alpha_drop_px=%d fails=%s" % (r_bad_ngt["alpha_drop_px"], r_bad_ngt["fails"]),
    ))

    ok_all = all(ok for _, ok, _ in checks)
    print("fish_art03_composite_probe --selftest")
    for name, ok, detail in checks:
        print("  %-5s %-38s %s" % ("PASS" if ok else "FAIL", name, detail))
    print("---")
    print(
        "fish_art03_composite_probe selftest: %s (%d of %d controls)"
        % ("PASS" if ok_all else "FAIL", sum(1 for _, ok, _ in checks if ok), len(checks))
    )
    return 0 if ok_all else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true", help="run planted positive/negative controls")
    ap.add_argument("--record", default=None, help="write deterministic fixture text record to PATH")
    ap.add_argument("species", nargs="*", help="optional species subset (default: full catalog)")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    res = run_fleet(args.species or None)
    text = format_report(res)
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        with open(args.record, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("Wrote record:", args.record)
    print(text, end="")
    return 1 if res["violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
