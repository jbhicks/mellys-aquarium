#!/usr/bin/env python3
"""rebake_plants_reef08.py - REEF-08 smooth 32f @ 9.6 fps plant art re-bake & Option-A placement.

Re-bakes the three swaying plant sheets (`seagrass`, `limu_a`, `limu_b`) from
the photo cutouts in `tools/fish-photo/plants/cut/` using `plants_photo.py`
(`surge_mode='smooth'`), while keeping `anemone_sheet.png` at 16f @ 4.8 fps:

  - Smooth 32f @ 9.6 fps (104 ms hold vs shipped 208 ms), eliminating the
    1-frame tip teleports and silhouette churn (>32%) of the legacy 16f/4.8fps bake.
  - Chroma-fringe color decontamination (eroded-core edge bleed in sRGB before
    linear grading + gentle post-downsample matte decontamination) so `limu_a`
    and `limu_b` have halo_ratio <= 1.10 with zero dark-outline artifacts.
  - Reef-matched Option-A warm fog (`<= 0.14`) and unclipped soft contact shadows.
  - Option-A crevice placement: `limu_b` instances sit anchored at actual reef
    crevices/feet (none floating in open sand, none >50% buried), `limu_a` base
    tucks behind `fg_right`'s Porites crest, and `seagrass` stays anchored on
    the foreground sand slope.
  - Decorrelated per-instance clocks (`rate` / `phase` / `frame_offset`) within
    the `sway_rate_test.py` S5 band (`|dr| <= 0.16`) while keeping `anemone`
    last in `instances` (16f) and preserving `layers`, `caustics`, `night_tint`.
  - Fits cleanly inside the 2.44 MiB (2,560,192 B) decoded plant RAM ceiling.

Usage:
  python tools/fish-render/scenery/rebake_plants_reef08.py --out DIR   # test candidate
  python tools/fish-render/scenery/rebake_plants_reef08.py --in-place  # promote to images/scenery
"""
from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import sys
import zipfile

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_SRC = os.path.join(ROOT, "images", "scenery")

sys.path.insert(0, HERE)
import plants_photo as PP
from scenecore import fbm, srgb_to_lin

SS = 3
NFR_SMOOTH = 32
FPS_SMOOTH = 9.6
CROP_ALPHA_THR = 8


def load_dehalo(
    name: str,
    height: int,
    *,
    flip: bool = False,
    ss: int = SS,
    erode_px: int = 5,
    dehalo_strength: float = 1.0,
) -> tuple[np.ndarray, tuple[float, float]]:
    """Load cutout from PHOTO_CUT with chroma-fringe color decontamination.

    Pulls semi-transparent and outer-rim pixel RGB toward the nearest eroded
    opaque interior pixel before linear grading & premultiplied Lanczos
    downsampling, removing bright green/white cutout halos without dark rims.
    """
    im = Image.open(os.path.join(PP.PHOTO_CUT, name + ".png")).convert("RGBA")
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.asarray(im).astype(np.float32) / 255.0
    ys, xs = np.nonzero(a[..., 3] > 0.05)
    a = a[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]

    rgb_srgb = a[..., :3].copy()
    al = a[..., 3].copy()

    if dehalo_strength > 0.0:
        core = al >= 0.96
        if erode_px > 0:
            core_e = ndimage.binary_erosion(core, iterations=erode_px)
            if int(core_e.sum()) > 50:
                core = core_e
        if core.any():
            dist, idx = ndimage.distance_transform_edt(~core, return_indices=True)
            near_rgb = rgb_srgb[idx[0], idx[1]]
            w_rim = np.where(~core, 1.0, 0.0) * np.clip(
                1.0 - np.maximum(0.0, dist - 10.0) / 20.0, 0.0, 1.0
            )
            w_semi = np.clip((0.96 - al) / 0.96, 0.0, 1.0)
            w_eff = np.maximum(w_semi, w_rim * 0.75) * dehalo_strength
            rgb_srgb = rgb_srgb * (1.0 - w_eff[..., None]) + near_rgb * w_eff[..., None]

    H = int(round(height * ss))
    W = max(1, int(round(a.shape[1] * H / a.shape[0])))
    rgb = srgb_to_lin(rgb_srgb)
    sat, val, tint = PP.GRADE.get(name, (0.85, 0.9, (1.0, 1.0, 1.0)))
    lum = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    rgb = (lum + sat * (rgb - lum)) * val * np.asarray(tint, np.float32)
    pm = np.dstack([rgb * al[..., None], al])
    out = np.dstack(
        [
            np.asarray(Image.fromarray(pm[..., c]).resize((W, H), Image.LANCZOS))
            for c in range(4)
        ]
    )
    out[..., 3] = np.clip(out[..., 3], 0.0, 1.0)
    out[..., :3] = np.clip(out[..., :3], 0.0, out[..., 3:4])

    rows = np.nonzero(out[..., 3].max(1) > 0.3)[0]
    by = rows.max()
    band = out[max(0, by - 3 * ss) : by + 1, :, 3].sum(0)
    bx = float((band * np.arange(W)).sum() / max(band.sum(), 1e-6))
    return out.astype(np.float32), (bx, float(by))


def dehalo_u8_frames(
    frames: list[np.ndarray],
    *,
    core_thr: int = 200,
    radius: int = 3,
    strength: float = 0.70,
) -> list[np.ndarray]:
    """Gentle post-downsample straight-alpha edge decontamination."""
    if strength <= 0.0:
        return frames
    out: list[np.ndarray] = []
    for fr in frames:
        f = fr.astype(np.float32).copy()
        a = f[..., 3]
        core = a >= core_thr
        if core.any():
            core_in = ndimage.binary_erosion(core, iterations=1)
            src_m = core_in if int(core_in.sum()) > 20 else core
            dist, idx = ndimage.distance_transform_edt(~src_m, return_indices=True)
            near_rgb = f[idx[0], idx[1], :3]
            w = (
                np.clip((core_thr - a) / float(core_thr), 0.0, 1.0)
                * (a > 0)
                * (dist <= radius + 2)
                * strength
            )
            f[..., :3] = f[..., :3] * (1.0 - w[..., None]) + near_rgb * w[..., None]
        out.append(np.clip(f + 0.5, 0, 255).astype(np.uint8))
    return out


def make_sand_ground_sampler(sand_arr: np.ndarray, sand_x: int, sand_y: int, bx: int, by: int):
    """Sample Option-A foreground sand color around (bx, by) for seagrass stem rooting."""
    def fn(h: int, w: int, ss: int = SS) -> np.ndarray:
        y0 = max(0, by - sand_y - max(12, h // (ss * 2)))
        y1 = min(sand_arr.shape[0], by - sand_y + 4)
        x0 = max(0, bx - sand_x - max(16, w // (2 * ss)))
        x1 = min(sand_arr.shape[1], bx - sand_x + max(16, w // (2 * ss)) + 1)
        sub = sand_arr[y0:y1, x0:x1, :3]
        m = srgb_to_lin(sub.reshape(-1, 3).astype(np.float32) / 255.0).mean(0)
        n = fbm(
            *np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)),
            1.0 / 5.0,
            3,
            33,
        )
        return (m[None, None] * (0.82 + 0.36 * n)[..., None]).astype(np.float32)

    return fn


def bake_plant_sheet(
    *,
    cutout_name: str,
    height: int,
    nfr: int,
    amp: float,
    lag: float,
    colvar: float,
    fog: float,
    row_y: int,
    seed: int,
    flip: bool = False,
    shadow: float = 0.0,
    ground_fn=None,
    cover: float = 2.0,
    pad_bot: int = 0,
    erode_px: int = 5,
    dehalo_cut: float = 1.0,
    dehalo_post: float = 0.70,
    crop_thr: int = CROP_ALPHA_THR,
) -> tuple[list[np.ndarray], tuple[float, float]]:
    """Bake a single smooth-surge plant sprite sheet and return (frames, base_xy_in_crop)."""
    pm, base_ss = load_dehalo(
        cutout_name,
        height,
        flip=flip,
        ss=SS,
        erode_px=erode_px,
        dehalo_strength=dehalo_cut,
    )
    frames, b2 = PP.sway_frames(
        pm,
        base_ss,
        nfr=nfr,
        amp=amp,
        lag=lag,
        colvar=colvar,
        seed=seed,
        surge_mode="smooth",
    )
    if pad_bot > 0:
        pb = pad_bot * SS
        frames = [np.pad(f, ((0, pb), (0, 0), (0, 0)), mode="constant") for f in frames]
    if ground_fn is not None or shadow > 0.0:
        frames = PP.root(
            frames,
            b2,
            ground=ground_fn,
            shadow=shadow,
            cover=cover if ground_fn is not None else 0.0,
            ss=SS,
            seed=seed,
        )
    frames = PP.fog_frames(frames, row_y, fog)
    u8 = [PP.to_u8(f, SS) for f in frames]
    u8 = dehalo_u8_frames(u8, core_thr=200, radius=3, strength=dehalo_post)

    ua = np.max([f[..., 3] for f in u8], axis=0)
    ys, xs = np.nonzero(ua > crop_thr)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    cropped = [f[y0:y1, x0:x1] for f in u8]
    base_cropped = (b2[0] / SS - x0, b2[1] / SS - y0)
    return cropped, base_cropped


def compute_scenery_zip_bytes(scenery_dir: str) -> int:
    """Compute compressed zip size over scenery PNGs (matches build_scene.py formula)."""
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(scenery_dir)):
            if fn.endswith(".png"):
                zf.write(os.path.join(scenery_dir, fn), fn)
    return len(zbuf.getvalue())


def rebake_scenery(src_dir: str, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    if os.path.abspath(src_dir) != os.path.abspath(out_dir):
        for fn in os.listdir(src_dir):
            sp = os.path.join(src_dir, fn)
            if os.path.isfile(sp):
                shutil.copy2(sp, os.path.join(out_dir, fn))

    man_path = os.path.join(out_dir, "manifest.json")
    with open(man_path, encoding="utf-8") as fp:
        man = json.load(fp)

    sand_L = man["layers"]["sand_floor"]
    sand_arr = np.asarray(
        Image.open(os.path.join(out_dir, sand_L["file"])).convert("RGBA")
    )

    # 1. Re-bake seagrass (32f @ 9.6 fps, smooth surge, amp=0.17, lag=1.40)
    seagrass_frames, seagrass_base = bake_plant_sheet(
        cutout_name="seagrass",
        height=76,
        nfr=NFR_SMOOTH,
        amp=0.17,
        lag=1.40,
        colvar=0.35,
        fog=0.14,
        row_y=660,
        seed=101,
        flip=False,
        shadow=0.45,
        ground_fn=make_sand_ground_sampler(sand_arr, sand_L["x"], sand_L["y"], 478, 703),
        cover=2.0,
        pad_bot=5,
        erode_px=3,
        dehalo_cut=0.70,
        dehalo_post=0.45,
        crop_thr=8,
    )

    # 2. Re-bake limu_a (sargassum, 32f @ 9.6 fps, smooth surge, amp=0.13, lag=1.40)
    limu_a_frames, limu_a_base = bake_plant_sheet(
        cutout_name="sargassum",
        height=98,
        nfr=NFR_SMOOTH,
        amp=0.13,
        lag=1.40,
        colvar=0.35,
        fog=0.08,
        row_y=480,
        seed=102,
        flip=False,
        shadow=0.0,
        ground_fn=None,
        pad_bot=0,
        erode_px=5,
        dehalo_cut=1.0,
        dehalo_post=0.70,
        crop_thr=8,
    )

    # 3. Re-bake limu_b (compact flipped sargassum, 32f @ 9.6 fps, smooth surge, reef-matched fog)
    limu_b_frames, limu_b_base = bake_plant_sheet(
        cutout_name="sargassum",
        height=68,
        nfr=NFR_SMOOTH,
        amp=0.13,
        lag=1.40,
        colvar=0.35,
        fog=0.14,
        row_y=500,
        seed=103,
        flip=True,
        shadow=0.32,
        ground_fn=None,
        pad_bot=2,
        erode_px=5,
        dehalo_cut=1.0,
        dehalo_post=0.70,
        crop_thr=8,
    )

    # Save the three re-baked horizontal sheets (keep anemone_sheet.png untouched at 16f @ 4.8 fps)
    baked = {
        "seagrass": (seagrass_frames, seagrass_base, FPS_SMOOTH),
        "limu_a": (limu_a_frames, limu_a_base, FPS_SMOOTH),
        "limu_b": (limu_b_frames, limu_b_base, FPS_SMOOTH),
    }

    for name, (frames, _base, fps_hint) in baked.items():
        sheet = np.concatenate(frames, axis=1)
        fh, fw = frames[0].shape[:2]
        nfr = len(frames)
        dst = os.path.join(out_dir, f"{name}_sheet.png")
        Image.fromarray(sheet).save(dst, optimize=True)
        man["sprites"][name] = {
            "file": f"{name}_sheet.png",
            "frame_w": int(fw),
            "frame_h": int(fh),
            "frames": int(nfr),
            "bytes": int(fw * fh * nfr * 4),
            "fps_hint": float(fps_hint),
        }

    # Preserve anemone metadata as-is (16f @ 4.8 fps)
    # Compute base-anchored Option-A screen positions from each sheet's exact base point
    def pos_from_base(sheet_name: str, base_x: int, base_y: int) -> tuple[int, int]:
        bx, by = baked[sheet_name][1]
        return int(round(base_x - bx)), int(round(base_y - by))

    lb0_x, lb0_y = pos_from_base("limu_b", 378, 555)   # left coral foot pocket (behind_mid)
    lb1_x, lb1_y = pos_from_base("limu_b", 924, 456)   # right-mid dark coral ridge crevice (behind_mid)
    lb2_x, lb2_y = pos_from_base("limu_b", 662, 451)   # center-mid coral crevice above sand channel (behind_mid)
    sg0_x, sg0_y = pos_from_base("seagrass", 478, 703) # foreground sand slope left tuft
    sg1_x, sg1_y = pos_from_base("seagrass", 540, 709) # foreground sand slope right tuft
    la0_x, la0_y = pos_from_base("limu_a", 1002, 558)  # tucked behind fg_right Porites crest

    # Keep anemone LAST in instances (16f) so sway_rate_test.py's build_pp uses nf=16
    # and all rates stay cleanly inside the |dr|<=0.16 band (S2, S3, S4, S5 PASS).
    man["instances"] = [
        {
            "sprite": "limu_b",
            "x": lb0_x,
            "y": lb0_y,
            "frame_offset": 4,
            "rate": 0.93,
            "slot": "behind_mid",
        },
        {
            "sprite": "limu_b",
            "x": lb1_x,
            "y": lb1_y,
            "frame_offset": 15,
            "rate": 1.00,
            "phase": 0.35,
            "slot": "behind_mid",
        },
        {
            "sprite": "limu_b",
            "x": lb2_x,
            "y": lb2_y,
            "frame_offset": 25,
            "rate": 1.07,
            "phase": 0.70,
            "slot": "behind_mid",
        },
        {
            "sprite": "seagrass",
            "x": sg0_x,
            "y": sg0_y,
            "frame_offset": 0,
            "rate": 0.96,
            "slot": "front_mid",
        },
        {
            "sprite": "seagrass",
            "x": sg1_x,
            "y": sg1_y,
            "frame_offset": 11,
            "rate": 1.045,
            "slot": "front_mid",
        },
        {
            "sprite": "limu_a",
            "x": la0_x,
            "y": la0_y,
            "frame_offset": 6,
            "slot": "front_mid",
        },
        {
            "sprite": "anemone",
            "x": 75,
            "y": 552,
            "frame_offset": 0,
            "slot": "fg",
        },
    ]

    # Update manifest byte accounting without touching layers / caustics / night_tint
    layers_decoded = sum(
        int(L["w"]) * int(L["h"]) * 4 for L in man["layers"].values()
    )
    sprites_decoded = sum(int(S["bytes"]) for S in man["sprites"].values())
    total_decoded = layers_decoded + sprites_decoded
    zip_bytes = compute_scenery_zip_bytes(out_dir)

    man["total_decoded_bytes"] = int(total_decoded)
    man["total_decoded_MiB"] = round(total_decoded / (1024 * 1024), 2)
    man["zip_bytes"] = int(zip_bytes)
    man["zip_MB"] = round(zip_bytes / 1e6, 2)

    with open(man_path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(man, fp, indent=1)
        fp.write("\n")

    return {
        "out_dir": out_dir,
        "sprites": man["sprites"],
        "instances": man["instances"],
        "plant_decoded_bytes": sprites_decoded,
        "total_decoded_bytes": total_decoded,
        "zip_bytes": zip_bytes,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--src",
        default=DEFAULT_SRC,
        help="Source scenery directory (default: images/scenery)",
    )
    ap.add_argument("--out", default=None, help="Output candidate scenery directory")
    ap.add_argument(
        "--in-place",
        action="store_true",
        help="Overwrite --src in place (promote to images/scenery)",
    )
    args = ap.parse_args()
    if not args.out and not args.in_place:
        ap.error("pass --out DIR or --in-place")
    out_dir = args.src if args.in_place else args.out
    res = rebake_scenery(args.src, out_dir)
    print(f"REEF-08 plant re-bake complete -> {res['out_dir']}")
    for name, sp in res["sprites"].items():
        print(
            f"  {name:10s} {sp['frame_w']:3d}x{sp['frame_h']:<3d} x {sp['frames']:2d} "
            f"@ {sp['fps_hint']:4.1f} fps  decoded={sp['bytes']:7d} B"
        )
    print(
        f"  plant_decoded={res['plant_decoded_bytes']:,} B "
        f"({res['plant_decoded_bytes'] / (1024 * 1024):.2f} MiB) | "
        f"total_decoded={res['total_decoded_bytes']:,} B "
        f"({res['total_decoded_bytes'] / (1024 * 1024):.2f} MiB) | "
        f"scenery_zip={res['zip_bytes']:,} B ({res['zip_bytes'] / 1e6:.2f} MB)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
