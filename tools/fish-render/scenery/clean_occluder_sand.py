#!/usr/bin/env python3
"""clean_occluder_sand.py - Remove flat sand from foreground/mid occluder layers.

WHY (2026-12-09 visual audit): Option A's `fg_left.png` (z=36), `fg_right.png`
(z=37), and `mid_reef.png` (z=15) inherited pre-Option-A alpha masks that:
  1. Left 43,020 px (48.8%) of flat open white sand opaque in `mid_reef.png`,
     causing far fish (z=9), hiding fish (z=13), and sleeping cleaners (z=14)
     to vanish behind open sand (and pinning all 3 hide anchors onto open sand).
  2. Left shaded/bright sand aprons in the bottom corners of `fg_left.png` and
     `fg_right.png`, clipping near/mid fish (z=30/22) swimming over open sand.
  3. Punched interior Swiss-cheese holes through bright coralline/Porites
     highlights on `fg_left` and `fg_right` so fish bled through solid coral.

Because `bg_reef.png` (y=290..620) and `sand_floor.png` (y=532..720) already
composite the unified Option A sand floor behind all fish, removing flat sand
from the occluder layers keeps the static reef continuous while ensuring fish
only ever pass behind real coral and rock formations.

Usage:
  python tools/fish-render/scenery/clean_occluder_sand.py --out DIR
  python tools/fish-render/scenery/clean_occluder_sand.py --in-place
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_SRC = os.path.join(ROOT, "images", "scenery")


def rgb_luma_sat(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    r = rgb[..., 0].astype(np.float32)
    g = rgb[..., 1].astype(np.float32)
    b = rgb[..., 2].astype(np.float32)
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    return luma, sat


def _disk(rad: int) -> np.ndarray:
    yy, xx = np.mgrid[-rad : rad + 1, -rad : rad + 1]
    return (yy * yy + xx * xx) <= (rad * rad)


def _keep_largest(mask: np.ndarray) -> np.ndarray:
    lbl, n = ndimage.label(mask)
    if n <= 1:
        return mask
    sizes = ndimage.sum(mask, lbl, range(1, n + 1))
    return lbl == (int(np.argmax(sizes)) + 1)


def clean_fg_left(fl_rgba: np.ndarray) -> np.ndarray:
    """Rock/coral-only mask for fg_left (306x216 at x=0, y=504, z=36)."""
    h, w = fl_rgba.shape[:2]
    rgb = fl_rgba[..., :3]
    a0 = fl_rgba[..., 3] > 64
    yy, xx = np.mgrid[:h, :w]
    luma, _ = rgb_luma_sat(rgb)
    r = rgb[..., 0].astype(np.float32)
    b = rgb[..., 2].astype(np.float32)

    # Shaded sand apron lies bottom-right of the red-coral/lava-rock contour:
    # trace organically using color/darkness inside a transition band around the edge.
    x_mid = 278.0 - 0.92 * np.maximum(0.0, yy - 130.0)
    hard_sand = (yy >= 132) & (xx > (x_mid + 6.0))
    trans_band = (yy >= 132) & (xx >= (x_mid - 26.0)) & (~hard_sand)
    # Inside the transition band, real rock/red coral is either dark (luma < 48)
    # or warm coral (R - B > 22); smooth grey-tan sand fails both.
    mean_l = ndimage.uniform_filter(luma, 5)
    std_l = np.sqrt(np.maximum(0.0, ndimage.uniform_filter(luma * luma, 5) - mean_l * mean_l))
    is_rock_edge = (luma < 48.0) | ((r - b) > 22.0) | ((luma < 62.0) & (std_l > 11.0))
    soft_sand = trans_band & (~is_rock_edge)

    mask = a0 & (~hard_sand) & (~soft_sand)

    # Fill Swiss-cheese holes inside the solid lava rock (RGB already untouched under alpha=0).
    padded = np.zeros((h + 2, w + 2), dtype=bool)
    padded[1 : h + 1, 1 : w + 1] = mask
    padded[1 : h + 1, 0] = mask[:, 0]
    padded[h + 1, 1 : w + 1] = mask[h - 1, :]
    closed = ndimage.binary_closing(padded, structure=_disk(8))
    filled = ndimage.binary_fill_holes(closed)[1 : h + 1, 1 : w + 1]
    filled = filled & (~hard_sand) & (~soft_sand)

    # Smooth tiny jagged spurs along the newly carved sand boundary while keeping main rock solid.
    main = _keep_largest(filled)
    main = ndimage.binary_opening(main, structure=_disk(2))
    main = _keep_largest(ndimage.binary_fill_holes(main))

    a_new = np.clip(ndimage.gaussian_filter(main.astype(np.float32) * 255.0, 0.9), 0, 255).astype(np.uint8)
    out = fl_rgba.copy()
    out[..., 3] = a_new
    return out


def clean_fg_right(fr_rgba: np.ndarray) -> np.ndarray:
    """Coral-only mask for fg_right (372x222 at x=908, y=496, z=37)."""
    h, w = fr_rgba.shape[:2]
    rgb = fr_rgba[..., :3]
    a0 = fr_rgba[..., 3] > 64
    yy, xx = np.mgrid[:h, :w]
    luma, sat = rgb_luma_sat(rgb)
    r = rgb[..., 0].astype(np.float32)
    b = rgb[..., 2].astype(np.float32)

    # Left edge of the Porites brain coral + lower-left lobe curves smoothly down-right:
    #   yy < 95:  coral starts around xx=80 (screen 988)
    #   yy=100:   xx=82
    #   yy=135:   xx=100
    #   yy=170:   xx=114
    #   yy=222:   xx=154
    x_curve = np.where(
        yy < 95,
        78.0,
        np.where(
            yy < 150,
            80.0 + 0.56 * (yy - 95.0),
            110.8 + 0.72 * (yy - 150.0),
        ),
    )
    hard_left_sand = (xx < 78) | ((yy >= 95) & (xx < (x_curve - 4.0)))
    # In the left transition band (xx < x_curve + 28, yy >= 90), drop pale neutral sand
    # (Porites coral is warm golden-brown R - B >= 36 or deep crevice luma < 50).
    left_band = (yy >= 90) & (xx < (x_curve + 32.0))
    neutral_sand = left_band & (
        ((luma > 76.0) & ((r - b) < 28.0))
        | ((luma > 105.0) & ((r - b) < 38.0))
    )

    mask = a0 & (~hard_left_sand) & (~neutral_sand)

    # Fill Swiss-cheese holes on the sunlit upper-left Porites crest (untouched RGB present).
    padded = np.zeros((h + 2, w + 2), dtype=bool)
    padded[1 : h + 1, 1 : w + 1] = mask
    padded[1 : h + 1, w + 1] = mask[:, w - 1]
    padded[h + 1, 1 : w + 1] = mask[h - 1, :]
    closed = ndimage.binary_closing(padded, structure=_disk(7))
    filled = ndimage.binary_fill_holes(closed)[1 : h + 1, 1 : w + 1]
    filled = filled & (~hard_left_sand) & (~neutral_sand)

    main = _keep_largest(filled)
    main = ndimage.binary_opening(main, structure=_disk(2))
    main = _keep_largest(ndimage.binary_fill_holes(main))

    a_new = np.clip(ndimage.gaussian_filter(main.astype(np.float32) * 255.0, 0.9), 0, 255).astype(np.uint8)
    out = fr_rgba.copy()
    out[..., 3] = a_new
    return out


def clean_mid_reef(mr_rgba: np.ndarray, bg_rgba: np.ndarray) -> np.ndarray:
    """Coral/rock-only mask for mid_reef (1176x239 at x=101, y=424, z=15).

    Carves all flat open white sand out of mid_reef so far fish, hiding fish,
    and sleeping cleaners only ever pass behind real coral/rock masses.
    """
    h, w = mr_rgba.shape[:2]
    bg_h = bg_rgba.shape[0]
    rgb = mr_rgba[..., :3].copy()
    y_overlap = min(h, (290 + bg_h) - 424)
    bg_crop = bg_rgba[424 - 290 : 424 - 290 + y_overlap, 101 : 101 + w]
    use_bg = (mr_rgba[:y_overlap, :, 3] < 128) & (bg_crop[..., 3] > 200)
    rgb[:y_overlap][use_bg] = bg_crop[..., :3][use_bg]

    luma, sat = rgb_luma_sat(rgb)
    r = rgb[..., 0].astype(np.float32)
    b = rgb[..., 2].astype(np.float32)
    mean_l = ndimage.uniform_filter(luma, 7)
    std_l = np.sqrt(np.maximum(0.0, ndimage.uniform_filter(luma * luma, 7) - mean_l * mean_l))

    yy, xx = np.mgrid[:h, :w]
    sx = 101 + xx
    sy = 424 + yy
    a0 = mr_rgba[..., 3] > 64

    is_sand_px = (luma > 125.0) & (sat < 0.27) & ((r - b) < 35.0)
    is_bright_sand = (luma > 150.0) & (sat < 0.25)
    is_water = (b - r) > 16.0

    is_coral_or_rock = (
        (luma < 108.0)
        | ((luma < 132.0) & ((r - b) > 16.0))
        | ((luma < 175.0) & ((r - b) > 28.0))
        | ((luma < 125.0) & (std_l > 18.0))
    ) & (~is_water)

    mask = np.zeros((h, w), dtype=bool)

    # Region A: Left foreground/mid coral & dark lava rock (sx <= 368).
    reg_left = a0 & (sx <= 368) & (~is_bright_sand) & (~((sx > 315) & (sy < 515) & is_sand_px))
    # Fill small Swiss-cheese holes on the far-left lava rock edge (sx <= 180)
    pad_l = np.zeros((h + 2, w + 2), dtype=bool)
    pad_l[1 : h + 1, 1 : w + 1] = reg_left
    pad_l[1 : h + 1, 0] = reg_left[:, 0]
    reg_left_filled = ndimage.binary_fill_holes(ndimage.binary_closing(pad_l, structure=_disk(5)))[1 : h + 1, 1 : w + 1]
    reg_left = np.where(sx <= 180, reg_left_filled, reg_left)
    mask |= reg_left

    # Region B: Right massive Porites brain coral + finger coral (sx >= 975).
    reg_right = a0 & (sx >= 975) & (~((sx < 1075) & is_sand_px))
    mask |= reg_right

    # Region C: Mid-ground coral heads along the ridge (sx=280..960, sy=424..506),
    # pulling untouched master-plate RGB from bg_reef where real coral sits above open sand.
    reg_ridge = (sx >= 280) & (sx <= 960) & (sy >= 424) & (sy <= 506) & is_coral_or_rock
    reg_ridge = ndimage.binary_opening(reg_ridge, structure=_disk(3))
    reg_ridge = ndimage.binary_closing(reg_ridge, structure=_disk(4))
    reg_ridge = ndimage.binary_fill_holes(reg_ridge)
    lbl, n = ndimage.label(reg_ridge)
    for i in range(1, n + 1):
        comp = lbl == i
        if comp.sum() >= 450:
            mask |= comp

    # Final hole fill + tiny-speck prune (< 400 px).
    mask = ndimage.binary_fill_holes(mask)
    lbl, n = ndimage.label(mask)
    final_mask = np.zeros_like(mask)
    for i in range(1, n + 1):
        comp = lbl == i
        if comp.sum() >= 400:
            final_mask |= comp

    a_new = np.clip(ndimage.gaussian_filter(final_mask.astype(np.float32) * 255.0, 0.9), 0, 255).astype(np.uint8)
    return np.dstack([rgb, a_new]).astype(np.uint8)


def process_scenery(src_dir: str, out_dir: str) -> dict[str, dict]:
    os.makedirs(out_dir, exist_ok=True)
    if os.path.abspath(src_dir) != os.path.abspath(out_dir):
        for fn in os.listdir(src_dir):
            sp = os.path.join(src_dir, fn)
            if os.path.isfile(sp):
                shutil.copy2(sp, os.path.join(out_dir, fn))

    bg = np.array(Image.open(os.path.join(src_dir, "bg_reef.png")).convert("RGBA"))
    mr = np.array(Image.open(os.path.join(src_dir, "mid_reef.png")).convert("RGBA"))
    fl = np.array(Image.open(os.path.join(src_dir, "fg_left.png")).convert("RGBA"))
    fr = np.array(Image.open(os.path.join(src_dir, "fg_right.png")).convert("RGBA"))

    cleaned = {
        "fg_left": (fl, clean_fg_left(fl)),
        "fg_right": (fr, clean_fg_right(fr)),
        "mid_reef": (mr, clean_mid_reef(mr, bg)),
    }

    man_path = os.path.join(out_dir, "manifest.json")
    manifest = json.load(open(man_path, encoding="utf-8"))

    stats = {}
    for name, (old_arr, new_arr) in cleaned.items():
        dst = os.path.join(out_dir, f"{name}.png")
        Image.fromarray(new_arr).save(dst, optimize=True)
        manifest["layers"][name]["bytes"] = os.path.getsize(dst)
        old_op = int((old_arr[..., 3] > 128).sum())
        new_op = int((new_arr[..., 3] > 128).sum())
        stats[name] = {
            "old_opaque_px": old_op,
            "new_opaque_px": new_op,
            "bytes": os.path.getsize(dst),
        }

    with open(man_path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(manifest, fp, indent=1)
        fp.write("\n")

    return stats


def main() -> int:
    ap = argparse.ArgumentParser(description="Clean flat sand out of Option A occluder layers.")
    ap.add_argument("--src", default=DEFAULT_SRC, help="source scenery dir (default: images/scenery)")
    ap.add_argument("--out", default=None, help="output candidate scenery dir")
    ap.add_argument("--in-place", action="store_true", help="overwrite --src in place")
    args = ap.parse_args()
    if not args.out and not args.in_place:
        ap.error("pass --out DIR or --in-place")
    out_dir = args.src if args.in_place else args.out
    stats = process_scenery(args.src, out_dir)
    for nm, st in stats.items():
        print(f"{nm:10s}  opaque {st['old_opaque_px']:7d} -> {st['new_opaque_px']:7d}  bytes={st['bytes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
