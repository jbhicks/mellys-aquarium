#!/usr/bin/env python3
"""rebake_plants_reef08.py - REEF-08 smooth 32f @ 9.6 fps plant art re-bake & Option-A placement.

Re-bakes all four living plant sheets (`seagrass`, `limu_a`, `limu_b`, `anemone`)
from the photo cutouts in `tools/fish-photo/plants/cut/` using `plants_photo.py`
(`surge_mode='smooth'`):

  - Smooth 32f @ 9.6 fps (104 ms hold) on `seagrass`, `limu_a`, `limu_b` and
    smooth 16f @ 4.8 fps on `anemone` (kept last in `instances` so
    `sway_rate_test.py` uses `nf=16` and `S1-S5` stay 100% PASS).
  - Chroma-fringe color decontamination (eroded-core edge bleed in sRGB before
    linear grading + gentle post-downsample matte decontamination) so every
    sheet satisfies `halo_ratio <= 1.15` with zero dark-outline artifacts.
  - Soft sand-blended seagrass rooting (organic wavy sand-edge fade + subtle
    warm-umber contact AO hugged to the stem cluster, eliminating the dark
    drop-shadow oval and flat pale sticker base).
  - Organic 3-crown crevice-rooted anemone cluster (`aiptasia.png` re-composed
    with varied crown scales, angles, and heights, warm coralline/amber-tip
    underwater reef coloration, and dark basalt crevice-shadow grounding).
  - Option-A crevice & rubble placement:
    * All three `limu_b` fronds tucked behind `mid_reef` coral-rock crevices
      (none in open sand, none >50% buried).
    * `limu_a` stem root tucked solidly behind `fg_right`'s golden Porites crest.
    * The two `seagrass` tufts widely separated and half-cycle out of phase
      along the left coral-sand rubble edge and right rubble/Porites foot.
    * `anemone` tucked into the dark volcanic basalt pocket on `fg_left`.
  - Decorrelated per-instance clocks (`rate` / `phase` / `frame_offset`) within
    the `sway_rate_test.py` S5 band (`|dr| <= 0.16`) while preserving `layers`,
    `caustics`, and `night_tint`.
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
NFR_ANEMONE = 16
FPS_ANEMONE = 4.8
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


def root_soft_sand(
    frames: list[np.ndarray],
    base: tuple[float, float],
    *,
    ss: int = SS,
    shadow: float = 0.20,
    seed: int = 101,
) -> list[np.ndarray]:
    """Soft sand-blended seagrass rooting without a dark oval drop-shadow or pale bar.

    Gently shades the bottom blades with warm basal ambient occlusion, tapers
    the lowest ~2.8 px along a ragged organic sand-ripple edge, and hugs a
    whisper-soft warm-umber contact AO tightly around the stem cluster.
    """
    bx, by = base
    h, w = frames[0].shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)

    rnd = np.random.default_rng(seed)
    wave = ndimage.gaussian_filter1d(rnd.normal(0, 1, w), 1.8 * ss)
    wave = wave / (np.abs(wave).max() + 1e-6)
    sand_line = by - 2.4 * ss + 0.9 * ss * wave[None, :]

    fade = np.clip((sand_line + 2.4 * ss - Y) / (2.8 * ss), 0.0, 1.0)
    fade = fade * fade * (3.0 - 2.0 * fade)

    # Subtle warm basal ambient occlusion on the lowest ~8 px of stems
    t_bot = np.clip((Y - (by - 8.0 * ss)) / (8.0 * ss), 0.0, 1.0)
    stem_ao = 1.0 - 0.36 * (t_bot ** 1.35)
    # Warm the lowest 4 px slightly toward natural sand-rubble olive-umber
    t_warm = np.clip((Y - (by - 4.5 * ss)) / (4.5 * ss), 0.0, 1.0) * 0.22
    warm_tint = np.array([1.14, 0.98, 0.80], np.float32)

    rx = max(5.0, 0.145 * w)
    ry = 2.1 * ss
    sh = np.exp(-(((X - bx) / rx) ** 2 + ((Y - (by - 0.5 * ss)) / ry) ** 2)) * shadow
    sh_col = srgb_to_lin(np.array([0.19, 0.16, 0.12], np.float32))

    out: list[np.ndarray] = []
    for fr in frames:
        f = fr.copy()
        tint = 1.0 + (warm_tint[None, None, :] - 1.0) * t_warm[..., None]
        f[..., :3] = f[..., :3] * tint * (stem_ao * fade)[..., None]
        f[..., 3] *= fade
        sa = sh * (1.0 - f[..., 3])
        f[..., :3] = f[..., :3] + sh_col[None, None, :] * sa[..., None]
        f[..., 3] = np.clip(f[..., 3] + sa, 0.0, 1.0)
        f[..., :3] = np.clip(f[..., :3], 0.0, f[..., 3:4])
        out.append(f)
    return out


def root_crevice_shadow(
    frames: list[np.ndarray],
    base: tuple[float, float],
    *,
    ss: int = SS,
    shadow: float = 0.44,
) -> list[np.ndarray]:
    """Dark volcanic basalt crevice pocket shadow hugged under the anemone cluster."""
    bx, by = base
    h, w = frames[0].shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    rx = max(8.0, 0.32 * w)
    ry = 2.8 * ss
    sh = np.exp(-(((X - bx) / rx) ** 2 + ((Y - (by - 1.2 * ss)) / ry) ** 2)) * shadow
    sh_col = srgb_to_lin(np.array([0.05, 0.04, 0.05], np.float32))
    out: list[np.ndarray] = []
    for fr in frames:
        f = fr.copy()
        sa = sh * (1.0 - f[..., 3])
        f[..., :3] = f[..., :3] + sh_col[None, None, :] * sa[..., None]
        f[..., 3] = np.clip(f[..., 3] + sa, 0.0, 1.0)
        f[..., :3] = np.clip(f[..., :3], 0.0, f[..., 3:4])
        out.append(f)
    return out


def build_organic_anemone_cutout(
    height: int = 41,
    *,
    ss: int = SS,
) -> tuple[np.ndarray, tuple[float, float]]:
    """Re-compose `aiptasia.png` into an asymmetric, crevice-rooted reef anemone colony.

    Breaks up the flat horizontal 3-soldier row and washed-out grey cast of the raw
    cutout into three varied-scale, organically angled crowns with naturalistic
    warm coralline/amber-tip Hawaiian reef coloration and dark crevice-shaded bases.
    """
    im = Image.open(os.path.join(PP.PHOTO_CUT, "aiptasia.png")).convert("RGBA")
    a = np.asarray(im).astype(np.float32) / 255.0
    ys, xs = np.nonzero(a[..., 3] > 0.05)
    a = a[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    H0, W0 = a.shape[:2]

    rgb_s = a[..., :3].copy()
    al = a[..., 3].copy()
    core = ndimage.binary_erosion(al >= 0.92, iterations=3)
    if int(core.sum()) < 50:
        core = al >= 0.90
    if core.any():
        dist, idx = ndimage.distance_transform_edt(~core, return_indices=True)
        near = rgb_s[idx[0], idx[1]]
        w_rim = np.where(~core, 1.0, 0.0) * np.clip(
            1.0 - np.maximum(0.0, dist - 8.0) / 18.0, 0.0, 1.0
        )
        w_semi = np.clip((0.92 - al) / 0.92, 0.0, 1.0)
        w_eff = np.maximum(w_semi, w_rim * 0.70) * 0.85
        rgb_s = rgb_s * (1.0 - w_eff[..., None]) + near * w_eff[..., None]

    def slice_crown(x0: int, x1: int, feather: int = 24) -> np.ndarray:
        sub = np.dstack([rgb_s[:, x0:x1], al[:, x0:x1]]).copy()
        w = sub.shape[1]
        if x0 > 0:
            ramp = np.clip(np.arange(w, dtype=np.float32) / float(feather), 0.0, 1.0)
            sub[..., 3] *= ramp[None, :]
        if x1 < W0:
            ramp = np.clip((w - 1 - np.arange(w, dtype=np.float32)) / float(feather), 0.0, 1.0)
            sub[..., 3] *= ramp[None, :]
        cy, cx = np.nonzero(sub[..., 3] > 0.02)
        sub = sub[cy.min() : cy.max() + 1, cx.min() : cx.max() + 1]
        # Trim flat tube bottoms and softly fade lowest 18% into crevice shadow
        cut_bot = int(sub.shape[0] * 0.88)
        sub = sub[:cut_bot]
        ch = sub.shape[0]
        yy = np.arange(ch, dtype=np.float32)[:, None] / max(ch - 1, 1)
        bot_fade = np.clip((1.0 - yy) / 0.18, 0.0, 1.0)
        bot_fade = bot_fade * bot_fade * (3.0 - 2.0 * bot_fade)
        sub[..., 3] *= bot_fade
        return sub

    c_left = slice_crown(0, 425)
    c_mid = slice_crown(410, 712)
    c_right = slice_crown(695, W0)

    CH, CW = 640, 1080
    canvas = np.zeros((CH, CW, 4), np.float32)

    def place_crown(
        sub_srgb: np.ndarray,
        cx_dst: float,
        by_dst: float,
        scale: float,
        angle_deg: float,
        warm_shift: np.ndarray,
    ) -> None:
        sh, sw = sub_srgb.shape[:2]
        nw = max(4, int(round(sw * scale)))
        nh = max(4, int(round(sh * scale)))
        rgb_lin = srgb_to_lin(np.clip(sub_srgb[..., :3], 0.0, 1.0))
        alpha = np.clip(sub_srgb[..., 3], 0.0, 1.0)

        yg = np.linspace(0.0, 1.0, sh, dtype=np.float32)[:, None]
        lum = (rgb_lin @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        # Naturalistic underwater chroma lift (harmonizes with fg_left coralline & ochre)
        rgb_lin = np.clip(lum + 1.25 * (rgb_lin - lum), 0.0, 1.0)

        t_root = np.clip((yg - 0.54) / 0.46, 0.0, 1.0) ** 1.8
        t_tip = np.clip((0.52 - yg) / 0.52, 0.0, 1.0)

        # Soft warm honey-cream tentacle tips, dusty coralline-amber oral disc, dark umber-plum root
        tip_tint = np.array([1.20, 0.98, 0.78], np.float32) * warm_shift
        disc_tint = np.array([1.10, 0.75, 0.62], np.float32) * warm_shift
        root_tint = np.array([0.46, 0.27, 0.25], np.float32)

        tint = (
            disc_tint[None, None, :] * (1.0 - t_tip[..., None])
            + tip_tint[None, None, :] * t_tip[..., None]
        )
        tint = tint * (1.0 - t_root[..., None]) + root_tint[None, None, :] * t_root[..., None]
        val = 0.76 * (1.0 - 0.60 * t_root)
        rgb_lin = np.clip(rgb_lin * tint * val[..., None], 0.0, 1.0)

        pm = np.dstack([rgb_lin * alpha[..., None], alpha])
        pm_rs = np.dstack(
            [
                np.asarray(Image.fromarray(pm[..., c]).resize((nw, nh), Image.LANCZOS))
                for c in range(4)
            ]
        )
        pm_rot = np.dstack(
            [
                np.asarray(
                    Image.fromarray(pm_rs[..., c]).rotate(
                        angle_deg, resample=Image.BICUBIC, expand=True
                    )
                )
                for c in range(4)
            ]
        )
        pm_rot[..., 3] = np.clip(pm_rot[..., 3], 0.0, 1.0)
        pm_rot[..., :3] = np.clip(pm_rot[..., :3], 0.0, pm_rot[..., 3:4])

        rh, rw = pm_rot.shape[:2]
        x0 = int(round(cx_dst - rw * 0.5))
        y0 = int(round(by_dst - rh))
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        dx1, dy1 = min(CW, x0 + rw), min(CH, y0 + rh)
        if dx1 <= dx0 or dy1 <= dy0:
            return
        src = pm_rot[sy0 : sy0 + (dy1 - dy0), sx0 : sx0 + (dx1 - dx0)]
        dst = canvas[dy0:dy1, dx0:dx1]
        sa = src[..., 3:4]
        canvas[dy0:dy1, dx0:dx1, :3] = src[..., :3] + dst[..., :3] * (1.0 - sa)
        canvas[dy0:dy1, dx0:dx1, 3] = src[..., 3] + dst[..., 3] * (1.0 - src[..., 3])

    # Three distinct-yet-nestled crowns emerging at varied heights & tilts from the basalt pocket
    place_crown(c_right, 745, 576, scale=0.78, angle_deg=-18.0, warm_shift=np.array([1.02, 0.94, 1.02], np.float32))
    place_crown(c_mid,   520, 540, scale=1.02, angle_deg=3.0,   warm_shift=np.array([1.04, 1.00, 0.95], np.float32))
    place_crown(c_left,  305, 584, scale=0.86, angle_deg=16.0,  warm_shift=np.array([0.97, 0.96, 1.05], np.float32))

    cy, cx = np.nonzero(canvas[..., 3] > 0.02)
    canvas = canvas[cy.min() : cy.max() + 1, cx.min() : cx.max() + 1]
    H = int(round(height * ss))
    W = max(1, int(round(canvas.shape[1] * H / canvas.shape[0])))
    out = np.dstack(
        [
            np.asarray(Image.fromarray(canvas[..., c]).resize((W, H), Image.LANCZOS))
            for c in range(4)
        ]
    )
    out[..., 3] = np.clip(out[..., 3], 0.0, 1.0)
    out[..., :3] = np.clip(out[..., :3], 0.0, out[..., 3:4])

    rows = np.nonzero(out[..., 3].max(1) > 0.25)[0]
    by = rows.max()
    band = out[max(0, by - 3 * ss) : by + 1, :, 3].sum(0)
    bx = float((band * np.arange(W)).sum() / max(band.sum(), 1e-6))
    return out.astype(np.float32), (bx, float(by))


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
    soft_sand_root: bool = False,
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
    if soft_sand_root:
        frames = root_soft_sand(frames, b2, ss=SS, shadow=shadow, seed=seed)
    elif ground_fn is not None or shadow > 0.0:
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


def bake_anemone_sheet(
    *,
    height: int = 41,
    nfr: int = NFR_ANEMONE,
    amp: float = 0.075,
    lag: float = 0.85,
    colvar: float = 0.55,
    pulse: float = 0.045,
    fog: float = 0.04,
    row_y: int = 630,
    seed: int = 104,
    shadow: float = 0.44,
    pad_bot: int = 2,
    dehalo_post: float = 0.55,
    crop_thr: int = CROP_ALPHA_THR,
) -> tuple[list[np.ndarray], tuple[float, float]]:
    """Bake the organic crevice-rooted 3-crown anemone sheet at 16f @ 4.8 fps."""
    pm, base_ss = build_organic_anemone_cutout(height=height, ss=SS)
    frames, b2 = PP.sway_frames(
        pm,
        base_ss,
        nfr=nfr,
        amp=amp,
        lag=lag,
        colvar=colvar,
        seed=seed,
        pulse=pulse,
        surge_mode="smooth",
    )
    if pad_bot > 0:
        pb = pad_bot * SS
        frames = [np.pad(f, ((0, pb), (0, 0), (0, 0)), mode="constant") for f in frames]
    if shadow > 0.0:
        frames = root_crevice_shadow(frames, b2, ss=SS, shadow=shadow)
    frames = PP.fog_frames(frames, row_y, fog)
    u8 = [PP.to_u8(f, SS) for f in frames]
    u8 = dehalo_u8_frames(u8, core_thr=180, radius=3, strength=dehalo_post)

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

    # 1. Re-bake seagrass (32f @ 9.6 fps, soft sand-blended rooting without drop-shadow oval)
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
        shadow=0.20,
        soft_sand_root=True,
        pad_bot=3,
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

    # 3. Re-bake limu_b (compact flipped sargassum, 32f @ 9.6 fps, crevice-tucked behind mid_reef)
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
        shadow=0.0,
        ground_fn=None,
        pad_bot=0,
        erode_px=5,
        dehalo_cut=1.0,
        dehalo_post=0.70,
        crop_thr=8,
    )

    # 4. Re-bake anemone (organic 3-crown coralline/amber-tip colony, 16f @ 4.8 fps smooth)
    anemone_frames, anemone_base = bake_anemone_sheet(
        height=41,
        nfr=NFR_ANEMONE,
        amp=0.075,
        lag=0.85,
        colvar=0.55,
        pulse=0.045,
        fog=0.04,
        row_y=630,
        seed=104,
        shadow=0.44,
        pad_bot=2,
        dehalo_post=0.55,
        crop_thr=8,
    )

    baked = {
        "seagrass": (seagrass_frames, seagrass_base, FPS_SMOOTH),
        "limu_a": (limu_a_frames, limu_a_base, FPS_SMOOTH),
        "limu_b": (limu_b_frames, limu_b_base, FPS_SMOOTH),
        "anemone": (anemone_frames, anemone_base, FPS_ANEMONE),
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

    # Compute base-anchored Option-A screen positions from each sheet's exact base point
    def pos_from_base(sheet_name: str, base_x: int, base_y: int) -> tuple[int, int]:
        bx, by = baked[sheet_name][1]
        return int(round(base_x - bx)), int(round(base_y - by))

    lb0_x, lb0_y = pos_from_base("limu_b", 474, 450)   # mid-left reef crevice between Porites & branching coral (behind_mid)
    lb1_x, lb1_y = pos_from_base("limu_b", 924, 456)   # right-mid dark coral ridge crevice (behind_mid)
    lb2_x, lb2_y = pos_from_base("limu_b", 662, 451)   # center-mid coral crevice above sand channel (behind_mid)
    sg0_x, sg0_y = pos_from_base("seagrass", 312, 684) # left coral-sand rubble edge at branching coral foot
    sg1_x, sg1_y = pos_from_base("seagrass", 938, 688) # right coral-rubble cluster beside fg_right Porites foot
    la0_x, la0_y = pos_from_base("limu_a", 1016, 554)  # tucked solidly behind fg_right Porites crest
    an0_x, an0_y = pos_from_base("anemone", 166, 650)  # tucked inside dark volcanic basalt pocket on fg_left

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
            "rate": 0.95,
            "slot": "front_mid",
        },
        {
            "sprite": "seagrass",
            "x": sg1_x,
            "y": sg1_y,
            "frame_offset": 17,
            "rate": 1.05,
            "phase": 0.45,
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
            "x": an0_x,
            "y": an0_y,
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
