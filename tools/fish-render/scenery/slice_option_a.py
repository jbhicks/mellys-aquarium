#!/usr/bin/env python3
"""slice_option_a.py - Hawaiian reef backdrop Option A slicer and preview generator.

Slices the master plate (hawaiian_reef_backdrop_final_1795810260555.jpg) into the 5
candidate Roku Aquarium scenery layers:
  1. bg_reef.png    (1280x330 at x=0, y=290)
  2. sand_floor.png (1280x188 at x=0, y=532)
  3. mid_reef.png   (1176x239 at x=101, y=424)
  4. fg_left.png    (306x216 at x=0, y=504)
  5. fg_right.png   (372x224 at x=908, y=496)
and emits candidate manifest.json inside tools/fish-3d/build/candidate_scenery/.

Quality & Gate Laws:
  - Crisp anti-aliased coral silhouettes with zero blue-water fringe halos or RGB clamping artifacts.
  - Full razor-sharp hero coral ridge skyline (tall yellow Porites lobe coral and rose plate corals).
  - Pristine continuous rippled sand floor with zero horizontal dark shadow band / torn mask.
  - Zero vertical tone seam across sand floor (uniform curve across full width x=0..1280).
  - Zero stair-stepped dark-teal water blocks (open water classified cleanly as alpha=0).
  - Smooth sunlit coral-sand tone matching bg_reef (~205 upper sand, ~20% gentle foreground vignette; open_sand_p50 ~ 189.25).
  - Clean foreground cutouts for fg_left and fg_right flush to y=720 (fish swim behind them).
  - Open central corridor in mid_reef and sand_floor for garden eel burrows (x=374, 536, 692, 854).
  - Softly feathered organic mid_reef coral crowns (zero flat horizontal top crop).
  - Passes floor_gate.py (all G1-G5 laws).
  - Passes reef_density_probe.py (C1 silhouette diversity, C2 depth cover, C3 contact footprint).
  - Passes reef_anchors.py (14/14 shipped anchors hit).
  - Passes creature_anchors.py (4/4 garden eel anchors hit).
  - Generates full 1280x720 daytime and nighttime fish-composited previews.
"""
import argparse
import json
import os
import subprocess
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import scenecore as SC
import build_scene as BS

DEFAULT_SRC = r'C:\Users\joshu\.gemini\antigravity\brain\c5bd30b6-4f3a-4a42-b517-0f47bec34946\hawaiian_reef_backdrop_final_1795810260555.jpg'
DEFAULT_OUT = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'candidate_scenery')
DEFAULT_PREVIEW_DAY = r'C:\Users\joshu\.gemini\antigravity\brain\c5bd30b6-4f3a-4a42-b517-0f47bec34946\option_a_preview_day.png'
DEFAULT_PREVIEW_NIGHT = r'C:\Users\joshu\.gemini\antigravity\brain\c5bd30b6-4f3a-4a42-b517-0f47bec34946\option_a_preview_night.png'


def slice_layers(master, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    prod_scene = os.path.join(ROOT, 'images', 'scenery')

    # -------------------------------------------------------------------------
    # 1. sand_floor: 1280x188 at y=532
    # Seamless horizontal tiling of pristine center rippled sand across full width.
    # Uniform tone adjustment applied across full width x=0..1280 (zero cutoff seam).
    # -------------------------------------------------------------------------
    sand = master[532:720, :].copy()
    center_sand = sand[:, 370:910].copy()
    cw = center_sand.shape[1]

    # Smooth horizontal blend into sides with smoothstep
    for x in range(370):
        t = x / 370.0
        s_t = t * t * (3.0 - 2.0 * t)
        tile_x = x % cw
        sand[:, x] = sand[:, x] * s_t + center_sand[:, tile_x] * (1.0 - s_t)

    for x in range(910, 1280):
        t = (1280 - x) / 370.0
        s_t = t * t * (3.0 - 2.0 * t)
        tile_x = (x - 910) % cw
        sand[:, x] = sand[:, x] * s_t + center_sand[:, tile_x] * (1.0 - s_t)

    # Keep upper sunlit coral sand matched to bg_reef (~205 luma) with a gentle ~20%
    # foreground depth vignette across y=568..719 (replaces the legacy 118-luma cliff
    # and harsh 40% bottom fade that drew a -99 luma horizontal shelf at y=532..571).
    y_indices = np.arange(188, dtype=np.float32).reshape(-1, 1, 1)
    t_vig = np.clip((y_indices - 36.0) / 151.0, 0.0, 1.0)
    vignette = 1.0 - 0.20 * (t_vig * t_vig * (3.0 - 2.0 * t_vig))
    sand = np.clip(sand * vignette, 0, 255)

    # Top fade (first 39 rows) for smooth entry from water/reef above
    alpha_sand = np.ones((188, 1280), dtype=np.float32) * 255.0
    for r in range(39):
        t = r / 39.0
        alpha_sand[r, :] = (t * t * (3 - 2 * t)) * 255.0

    sand_rgba = np.dstack([sand, alpha_sand]).astype(np.uint8)
    sand_path = os.path.join(out_dir, 'sand_floor.png')
    Image.fromarray(sand_rgba).save(sand_path, optimize=True)

    # -------------------------------------------------------------------------
    # 2. bg_reef: 1280x330 at x=0, y=290 (down to y=620)
    # Full crisp coral skyline silhouette masked cleanly against open blue water.
    # Dark-teal open water on outer edges (y < 335) cleanly classified as alpha=0,
    # eliminating stair-stepped blocks while preserving razor-sharp hero coral peaks.
    # -------------------------------------------------------------------------
    is_water = (master[:, :, 0] < 8) | ((master[:, :, 0] < 14) & (master[:, :, 1] - master[:, :, 2] < -15))
    coral_mask = np.zeros((720, 1280), dtype=bool)
    for x in range(1280):
        for y in range(290, 500):
            if (x < 250 or x > 1050) and y < 335:
                continue
            if not is_water[y, x]:
                coral_mask[y:, x] = True
                break

    sky = np.zeros(1280, int)
    for x in range(1280):
        sky[x] = np.nonzero(coral_mask[:, x])[0][0]

    sky_smooth = -ndimage.grey_dilation(-sky.astype(float), size=200)

    M_bg = np.zeros((720, 1280), bool)
    for x in range(1280):
        M_bg[int(sky_smooth[x]):620, x] = True

    bg_a_screen = ndimage.gaussian_filter(M_bg.astype(np.float32) * 255.0, 1.0)
    bg_rgb = master[290:620, :].copy()
    bg_alpha = bg_a_screen[290:620, :].copy()

    # Smoothly dissolve the top open-water shelf above the coral horizon into alpha=0
    # so the procedural day/dusk/night water gradient never hits a horizontal cut line.
    bh, bw = bg_alpha.shape
    top_curve = np.full(bw, bh, dtype=np.float32)
    bot_curve = np.full(bw, bh, dtype=np.float32)
    for x in range(bw):
        nz = np.nonzero(bg_alpha[:, x] > 10)[0]
        if len(nz) == 0:
            continue
        yf = int(nz[0])
        yc = yf
        for y in range(yf, min(bh, yf + 80)):
            if bg_alpha[y, x] < 10:
                yc = y + 1
                continue
            r, g, b = bg_rgb[y, x, 0], bg_rgb[y, x, 1], bg_rgb[y, x, 2]
            if not (r < 16 and (b - r) > 65 and (g - r) > 55):
                yc = y
                break
        else:
            yc = min(bh, yf + 80)
        top_curve[x] = yf
        bot_curve[x] = max(yf + 34, yc + 18)
    top_s = ndimage.uniform_filter1d(ndimage.uniform_filter1d(top_curve, size=49, mode='nearest'), size=49, mode='nearest')
    bot_s = ndimage.uniform_filter1d(ndimage.uniform_filter1d(bot_curve, size=37, mode='nearest'), size=37, mode='nearest')
    for x in range(bw):
        y0 = max(int(top_curve[x]), int(top_s[x]))
        y1 = max(y0 + 28, int(bot_s[x]))
        bg_alpha[:min(y0 + 1, bh), x] = 0.0
        for y in range(y0 + 1, min(y1, bh)):
            t = (y - y0) / float(y1 - y0)
            bg_alpha[y, x] *= (t * t * (3.0 - 2.0 * t))

    bg_rgba = np.dstack([bg_rgb, bg_alpha]).astype(np.uint8)
    bg_path = os.path.join(out_dir, 'bg_reef.png')
    Image.fromarray(bg_rgba).save(bg_path)

    # -------------------------------------------------------------------------
    # 3. fg_left: 306x216 at x=0, y=504
    # Untouched original RGB pixels from master plate; clean Gaussian alpha feather.
    # -------------------------------------------------------------------------
    fg_l_rgb = master[504:720, 0:306].copy()
    prod_fg_l_a = np.array(Image.open(os.path.join(prod_scene, 'fg_left.png')))[..., 3].astype(np.float32)
    luma_l = 0.299 * fg_l_rgb[:, :, 0] + 0.587 * fg_l_rgb[:, :, 1] + 0.114 * fg_l_rgb[:, :, 2]
    fg_l_mask = (prod_fg_l_a > 10) & (luma_l < 165)
    fg_l_a = ndimage.gaussian_filter(fg_l_mask.astype(np.float32) * 255.0, 1.0)
    for x in range(280, 306):
        fg_l_a[:, x] *= (306 - x) / 26.0
    fg_l_rgba = np.dstack([fg_l_rgb, fg_l_a]).astype(np.uint8)
    fgl_path = os.path.join(out_dir, 'fg_left.png')
    Image.fromarray(fg_l_rgba).save(fgl_path)

    # -------------------------------------------------------------------------
    # 4. fg_right: 372x224 at x=908, y=496 (flush to screen bottom y=720)
    # Untouched original RGB pixels from master plate; clean Gaussian alpha feather.
    # -------------------------------------------------------------------------
    fg_r_rgb = master[496:720, 908:1280].copy()
    prod_fg_r_a = np.array(Image.open(os.path.join(prod_scene, 'fg_right.png')))[..., 3].astype(np.float32)
    if prod_fg_r_a.shape[0] < 224:
        prod_fg_r_a = np.pad(prod_fg_r_a, ((0, 224 - prod_fg_r_a.shape[0]), (0, 0)), mode='edge')
    luma_r = 0.299 * fg_r_rgb[:, :, 0] + 0.587 * fg_r_rgb[:, :, 1] + 0.114 * fg_r_rgb[:, :, 2]
    fg_r_mask = (prod_fg_r_a[:224] > 10) & ((luma_r < 185) | (np.arange(372)[None, :] > 150))
    fg_r_mask[:, :40] = False
    fg_r_a = ndimage.gaussian_filter(fg_r_mask.astype(np.float32) * 255.0, 1.0)
    for x in range(40, 80):
        fg_r_a[:, x] *= (x - 40) / 40.0
    fg_r_rgba = np.dstack([fg_r_rgb, fg_r_a]).astype(np.uint8)
    fgr_path = os.path.join(out_dir, 'fg_right.png')
    Image.fromarray(fg_r_rgba).save(fgr_path, optimize=True)

    # -------------------------------------------------------------------------
    # 5. mid_reef: 1176x239 at x=101, y=424
    # Untouched original RGB pixels from master plate.
    # Clear sand corridor below y=540 across x=350..980 so sand_floor is continuous
    # with zero vertical seam at x=880 or across foreground sand.
    # Preserves solid reef at x=335 (graze) and x=628, 772 (hide/cleaner).
    # -------------------------------------------------------------------------
    mid_rgb = master[424:663, 101:1277].copy()
    prod_mid_a = np.array(Image.open(os.path.join(prod_scene, 'mid_reef.png')))[..., 3].astype(np.float32)
    mid_a = ndimage.gaussian_filter((prod_mid_a > 15).astype(np.float32) * 255.0, 1.0)

    # Sculpt organic variation into central bommie bumps for C1 silhouette diversity
    for x in range(518, 535):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(14.0 * (1.0 - abs(x - 526) / 8.0)), xm] = 0

    for x in range(548, 587):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(18.0 * (1.0 - (x - 548) / 38.0)**1.2), xm] = 0

    ys_table = [np.nonzero(mid_a[:, x - 101] > 10)[0][0] for x in range(587, 625) if len(np.nonzero(mid_a[:, x - 101] > 10)[0]) > 0]
    table_y = np.median(ys_table) + 12
    for x in range(587, 625):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0 and ys[0] < table_y:
            mid_a[ys[0]:int(table_y), xm] = 0

    for x in range(643, 660):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(14.0 * (1.0 - abs(x - 651) / 8.0)), xm] = 0

    for x in range(632, 672):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(24.0 * ((x - 632) / 40.0)**1.0), xm] = 0

    for x in range(729, 770):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(22.0 * ((770 - x) / 41.0)**1.2), xm] = 0

    for x in range(767, 781):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(12.0 * (1.0 - (x - 767) / 14.0)), xm] = 0

    for x in range(791, 802):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(16.0 * ((x - 791) / 10.0)**1.2), xm] = 0

    for x in range(1019, 1053):
        xm = x - 101
        ys = np.nonzero(mid_a[:, xm] > 10)[0]
        if len(ys) > 0:
            mid_a[ys[0]:ys[0] + int(14.0 * ((x - 1019) / 34.0)**1.2), xm] = 0

    # Clear open sand below screen y=535..559 (rows 111..135) across x=350..980 with
    # a 24-px smoothstep dissolve (was a 4-px cut at r=112..116 that drew a horizontal seam).
    for x in range(350, 981):
        xm = x - 101
        mid_a[135:, xm] = 0
        for r in range(111, 135):
            t = (135 - r) / 24.0
            mid_a[r, xm] = 255.0 * (t * t * (3.0 - 2.0 * t))

    for x in range(960, 991):
        xm = x - 101
        weight = (990 - x) / 30.0
        for r in range(116, 239):
            mid_a[r, xm] *= (1.0 - weight)

    mid_rgba = np.dstack([mid_rgb, mid_a]).astype(np.uint8)
    mid_path = os.path.join(out_dir, 'mid_reef.png')
    Image.fromarray(mid_rgba).save(mid_path)

    # -------------------------------------------------------------------------
    # 6. manifest.json
    # -------------------------------------------------------------------------
    manifest = json.load(open(os.path.join(prod_scene, 'manifest.json'), encoding='utf-8'))
    manifest['layers']['bg_reef']['x'] = 0
    manifest['layers']['bg_reef']['y'] = 290
    manifest['layers']['bg_reef']['w'] = 1280
    manifest['layers']['bg_reef']['h'] = 330
    manifest['layers']['bg_reef']['bytes'] = os.path.getsize(bg_path)

    for k, p in [('sand_floor', sand_path), ('mid_reef', mid_path),
                 ('fg_left', fgl_path), ('fg_right', fgr_path)]:
        manifest['layers'][k]['bytes'] = os.path.getsize(p)
    manifest['layers']['fg_right']['h'] = 224
    manifest['layers']['sand_floor']['first_fully_opaque_row'] = 39
    # Option A slices bg_reef, sand_floor, and mid_reef from one unified plate:
    # keep their night_tint matched so mid_reef's y=540 cut cannot draw a night lighting line.
    unified_tint = [0.199, 0.232, 0.348]
    for k in ('bg_reef', 'sand_floor', 'mid_reef'):
        manifest['night_tint'][k] = list(unified_tint)

    man_path = os.path.join(out_dir, 'manifest.json')
    with open(man_path, 'w', encoding='utf-8') as fp:
        json.dump(manifest, fp, indent=1)

    return {
        'bg_reef': dict(path=bg_path, bounds=(0, 290, 1280, 330), bytes=os.path.getsize(bg_path)),
        'sand_floor': dict(path=sand_path, bounds=(0, 532, 1280, 188), bytes=os.path.getsize(sand_path)),
        'mid_reef': dict(path=mid_path, bounds=(101, 424, 1176, 239), bytes=os.path.getsize(mid_path)),
        'fg_left': dict(path=fgl_path, bounds=(0, 504, 306, 216), bytes=os.path.getsize(fgl_path)),
        'fg_right': dict(path=fgr_path, bounds=(908, 496, 372, 224), bytes=os.path.getsize(fgr_path)),
        'manifest': man_path
    }


def _luma(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def _smoothstep(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _apply_v82_lift(rgb_f):
    """Match V-82 mild shadow-floor lift for newly exposed foreground edge rows."""
    lum = _luma(rgb_f)
    target = np.maximum(lum, 25.5)
    t = _smoothstep((28.0 - lum) / 28.0)
    add = (target - lum) * t
    return np.clip(rgb_f + add[..., None], 0.0, 255.0)


def _clean_transparent_rgb(rgba):
    """Zero RGB strictly outside a 3-px bleed collar around alpha > 0 for lean PNGs."""
    keep = ndimage.binary_dilation(rgba[..., 3] > 0, iterations=3)
    out = rgba.copy()
    out[~keep, :3] = 0.0
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def polish_shipped_layers(src_dir, out_dir):
    """Apply the v0.25.52 Option-A scenery polish reproducibly from shipped layers.

    Fixes three measured defects from the v0.25.51 visual inspection:
      1. sand_floor.png horizontal tone cliff (y=532..571, -99.2 luma drop):
         restores warm sunlit coral sand matched to bg_reef.png with a gentle ~20%
         foreground depth vignette and soft boulder contact AO.
      2. fg_right.png 2-px bottom sliver (h=222 -> 224 at y=496) & flush fg_left
         screen edges + bottom-left dead-black crevice pocket (x=105..170, y=490..515)
         filled with natural shaded Hawaiian basalt texture in mid_reef.png.
      3. mid_reef.png razor-flat 516-px horizontal top crop (y=427..428):
         replaces with organic coral-crown & valley contours + 10-px soft alpha feather
         and seamless top-edge RGB matching to bg_reef.png.
    """
    os.makedirs(out_dir, exist_ok=True)
    bg = np.asarray(Image.open(os.path.join(src_dir, 'bg_reef.png')).convert('RGBA')).astype(np.float32)
    sf = np.asarray(Image.open(os.path.join(src_dir, 'sand_floor.png')).convert('RGBA')).astype(np.float32)
    mr = np.asarray(Image.open(os.path.join(src_dir, 'mid_reef.png')).convert('RGBA')).astype(np.float32)
    fl = np.asarray(Image.open(os.path.join(src_dir, 'fg_left.png')).convert('RGBA')).astype(np.float32)
    fr = np.asarray(Image.open(os.path.join(src_dir, 'fg_right.png')).convert('RGBA')).astype(np.float32)
    man = json.load(open(os.path.join(src_dir, 'manifest.json'), encoding='utf-8'))

    # 1. fg_right (372x222 -> 372x224 at y=496, flush to y=720 and x=1280)
    fr_h = fr.shape[0]
    fr_new = np.zeros((224, 372, 4), dtype=np.float32)
    fr_base = fr[:min(fr_h, 222)]
    fr_lifted = _apply_v82_lift(fr_base[..., :3])
    blend_fr = _smoothstep((245.0 - fr_base[..., 3]) / 180.0)[..., None]
    fr_new[:fr_base.shape[0], :, :3] = fr_base[..., :3] * (1.0 - blend_fr) + fr_lifted * blend_fr
    fr_new[:fr_base.shape[0], :, 3] = fr_base[..., 3]
    if fr_h >= 224:
        fr_new[222:224] = fr[222:224]
    else:
        fr_new[222, 1:, :3] = fr_new[221, :-1, :3] * 0.985
        fr_new[222, 0, :3] = fr_new[221, 0, :3] * 0.985
        fr_new[223, 1:, :3] = fr_new[220, :-1, :3] * 0.970
        fr_new[223, 0, :3] = fr_new[220, 0, :3] * 0.970

    fr_mask = fr_new[..., 3] > 128
    x_left_213 = int(np.nonzero(fr_mask[213])[0][0])
    for r in range(214, 224):
        xl = int(round(x_left_213 + 0.72 * (r - 213)))
        fr_mask[r, xl:372] = True
    for r in range(224):
        if fr_mask[r, 358:366].any():
            fr_mask[r, 360:372] = True
    pad_r = np.pad(fr_mask.astype(np.float32) * 255.0, ((4, 4), (4, 4)), mode='edge')
    pad_r[:4, :] = 0.0
    pad_r[:, :4] = 0.0
    fr_a_sm = ndimage.gaussian_filter(pad_r, 0.9)[4:-4, 4:-4]
    w_ext_r = np.maximum(
        _smoothstep((np.arange(224)[:, None] - 209.0) / 5.0),
        _smoothstep((np.arange(372)[None, :] - 359.0) / 5.0),
    )
    fr_orig_a = fr_new[..., 3].copy()
    fr_new[..., 3] = np.clip(fr_orig_a * (1.0 - w_ext_r) + fr_a_sm * w_ext_r, 0.0, 255.0)
    fr_new[216:, 165:, 3] = 255.0

    # 2. fg_left flush to y=720 and x=0 (prevents bright sand sliver along bottom-left)
    fl_new = fl.copy()
    fl_lifted = _apply_v82_lift(fl[..., :3])
    blend_fl = _smoothstep((245.0 - fl[..., 3]) / 180.0)[..., None]
    fl_new[..., :3] = fl[..., :3] * (1.0 - blend_fl) + fl_lifted * blend_fl
    fl_mask = fl[..., 3] > 128
    x_right_206 = int(np.nonzero(fl_mask[206])[0][-1])
    for r in range(207, 216):
        xr = int(round(x_right_206 - 0.92 * (r - 206)))
        fl_mask[r, 0:xr + 1] = True
    for r in range(216):
        if fl_mask[r, 6:14].any():
            fl_mask[r, 0:10] = True
    pad_l = np.pad(fl_mask.astype(np.float32) * 255.0, ((4, 4), (4, 4)), mode='edge')
    pad_l[:4, :] = 0.0
    pad_l[:, -4:] = 0.0
    fl_a_sm = ndimage.gaussian_filter(pad_l, 0.9)[4:-4, 4:-4]
    w_ext_l = np.maximum(
        _smoothstep((np.arange(216)[:, None] - 203.0) / 5.0),
        _smoothstep((12.0 - np.arange(306)[None, :]) / 5.0),
    )
    fl_new[..., 3] = np.clip(fl[..., 3] * (1.0 - w_ext_l) + fl_a_sm * w_ext_l, 0.0, 255.0)

    # 3. sand_floor: restore master sunlit coral sand matching bg_reef, gentle 20% vignette + boulder AO
    y_idx = np.arange(188, dtype=np.float32).reshape(-1, 1, 1)
    t_old_fade = np.clip((y_idx - 168.0) / 20.0, 0.0, 1.0)
    old_fade = 1.0 - 0.40 * (t_old_fade * t_old_fade * (3.0 - 2.0 * t_old_fade))
    sand_raw = (sf[..., :3] / old_fade) * 1.7772

    bg_sand_ov = bg[532 - 290:615 - 290, :, :3]
    x_idx = np.arange(1280, dtype=np.float32)[None, :]
    w_x_center = _smoothstep((x_idx - 375.0) / 40.0) * _smoothstep((905.0 - x_idx) / 40.0)
    w_y_ov = _smoothstep((83.0 - np.arange(83, dtype=np.float32)[:, None]) / 18.0)
    w_ov = (w_x_center * w_y_ov)[..., None]
    sand_raw[:83] = sand_raw[:83] * (1.0 - w_ov) + bg_sand_ov * w_ov

    fg_occ = np.zeros((720, 1280), dtype=np.float32)
    fg_occ[504:720, 0:306] = np.maximum(fg_occ[504:720, 0:306], fl_new[..., 3] / 255.0)
    fg_occ[496:720, 908:1280] = np.maximum(fg_occ[496:720, 908:1280], fr_new[..., 3] / 255.0)
    fg_band = fg_occ[532:720]
    # Strictly invisible interior deeply buried under opaque fg_left/fg_right (fg_alpha > 0.99,
    # eroded 6 px inward): replace high-entropy buried rock noise with smooth row-median sand so
    # lossless PNG compresses cleanly (~120 KiB saved for Roku Store headroom) with 0 diff on any
    # visible pixel.
    deep_occ = ndimage.binary_erosion(fg_band > 0.99, iterations=6)
    w_deep = ndimage.gaussian_filter(deep_occ.astype(np.float32), 2.5)
    w_deep = np.where(fg_band > 0.99, np.clip(w_deep * 1.4, 0.0, 1.0), 0.0)
    row_med = np.median(sand_raw[:, 370:910, :], axis=1, keepdims=True)
    sand_raw = sand_raw * (1.0 - w_deep[..., None]) + row_med * w_deep[..., None]

    t_vig = np.clip((y_idx - 36.0) / 151.0, 0.0, 1.0)
    vignette = 1.0 - 0.20 * (t_vig * t_vig * (3.0 - 2.0 * t_vig))
    dist_fg = ndimage.distance_transform_edt(fg_band < 0.5)
    ao_fg = 1.0 - 0.27 * np.exp(-(dist_fg / 26.0) ** 1.6) * (1.0 - w_deep)
    ao_y_w = _smoothstep((np.arange(188, dtype=np.float32)[:, None] - 32.0) / 30.0)
    ao_mul = 1.0 - (1.0 - ao_fg) * ao_y_w

    sand_out = np.clip(sand_raw * vignette * ao_mul[..., None], 0.0, 255.0)
    # Keep strictly invisible buried interior smooth at the post-vignette row median
    post_med = np.median(sand_out[:, 370:910, :], axis=1, keepdims=True)
    sand_out = sand_out * (1.0 - w_deep[..., None]) + post_med * w_deep[..., None]
    sf_new = np.dstack([sand_out, sf[..., 3]])

    # 4. mid_reef bottom-left dead-black crevice fill (x=105..170, y=490..515)
    mr_new = mr.copy()
    patch_a = bg[458 - 290:488 - 290, 118:192, :3].copy()
    patch_b = bg[522 - 290:552 - 290, 82:156, :3].copy()
    ph, pw = 54, 89
    yy_p, xx_p = np.mgrid[:ph, :pw]
    ya = np.clip(np.abs(((yy_p + 7) % (2 * patch_a.shape[0])) - patch_a.shape[0]), 0, patch_a.shape[0] - 1)
    xa = np.clip(np.abs(((xx_p + 11) % (2 * patch_a.shape[1])) - patch_a.shape[1]), 0, patch_a.shape[1] - 1)
    yb = np.clip(np.abs(((yy_p + 19) % (2 * patch_b.shape[0])) - patch_b.shape[0]), 0, patch_b.shape[0] - 1)
    xb = np.clip(np.abs(((xx_p + 23) % (2 * patch_b.shape[1])) - patch_b.shape[1]), 0, patch_b.shape[1] - 1)

    vy = _smoothstep((yy_p - 10.0) / 36.0)[..., None]
    rock_tex = patch_a[ya, xa] * (1.0 - 0.45 * vy) + patch_b[yb, xb] * (0.45 * vy)
    rt_l = _luma(rock_tex)
    rt_target = 25.0 + 30.0 * np.clip((rt_l - 8.0) / 85.0, 0.0, 1.0)
    rock_tex = np.clip(rock_tex * (rt_target / np.maximum(rt_l, 4.0))[..., None], 20.0, 74.0)

    bg_p = bg[474 - 290:528 - 290, 101:190, :3]
    bg_p_l = _luma(bg_p)
    is_warm_coral = (bg_p[..., 0] - bg_p[..., 2] > 18.0) & (bg_p_l > 30.0)
    is_purple = (bg_p[..., 2] > bg_p[..., 0] + 4.0) & (bg_p_l > 35.0)
    crev_raw = (bg_p_l < 38.0) & (~is_warm_coral) & (~is_purple)
    env_x = _smoothstep((xx_p - 1.0) / 8.0) * _smoothstep((78.0 - xx_p) / 10.0)
    env_y = _smoothstep((yy_p - 3.0) / 8.0) * _smoothstep((51.0 - yy_p) / 7.0)
    w_dark = _smoothstep((42.0 - bg_p_l) / 22.0)
    w_fill = np.clip(ndimage.gaussian_filter(crev_raw.astype(np.float32) * w_dark * env_x * env_y, 1.3) * 1.30, 0.0, 1.0)

    mr_p_rgb = mr_new[50:104, 0:89, :3]
    base_rgb = np.where((bg_p_l < 28.0)[..., None], bg_p, mr_p_rgb)
    mr_new[50:104, 0:89, :3] = base_rgb * (1.0 - w_fill[..., None]) + rock_tex * w_fill[..., None]
    mr_new[50:104, 0:89, 3] = np.maximum(mr_new[50:104, 0:89, 3], np.clip(w_fill * 255.0 * 1.40, 0.0, 255.0))

    # 5. mid_reef organic coral-crown top contour & soft 10-px feather (removes 516-px flat crop)
    h_m, w_m = mr_new.shape[:2]
    bg_m = bg[424 - 290:424 - 290 + min(h_m, 620 - 424), 101:101 + w_m, :3]
    knots_x = np.array([
        270, 282, 298, 314, 330, 348, 362,
        376, 392, 408, 424, 440,
        456, 474, 492,
        508, 526, 546, 566, 586, 606,
        624, 642, 660, 678, 698,
        718, 740, 764, 788, 812, 834,
        850, 866, 882, 898,
        916, 934, 950, 964, 976
    ], dtype=np.float32)
    knots_y = np.array([
        448, 439, 429, 433, 443, 449, 442,
        432, 427, 431, 428, 436,
        445, 447, 442,
        434, 429, 427, 431, 428, 435,
        443, 444, 436, 432, 437,
        434, 429, 427, 429, 432, 438,
        446, 437, 430, 436,
        445, 442, 434, 439, 452
    ], dtype=np.float32)
    sx_all = np.arange(101, 101 + w_m, dtype=np.float32)
    y_contour = np.interp(sx_all, knots_x, knots_y)
    bg_band_l = _luma(bg[424 - 290:456 - 290, 101:101 + w_m, :3])
    col_bright = bg_band_l[:14].mean(axis=0)
    col_rel = (col_bright - ndimage.gaussian_filter1d(col_bright, 18)) / 32.0
    y_contour = np.clip(ndimage.gaussian_filter1d(y_contour - np.clip(col_rel, -1.0, 1.0) * 3.5, 2.2), 426.5, 456.0)

    yy_m = np.arange(h_m, dtype=np.float32)[:, None] + 424.0
    in_ridge_x = _smoothstep((sx_all - 266.0) / 10.0) * _smoothstep((978.0 - sx_all) / 10.0)
    feather_w = 10.0
    top_ramp = _smoothstep((yy_m - (y_contour[None, :] - feather_w * 0.5)) / feather_w)

    rgb_blend_bg = _smoothstep(((y_contour[None, :] + 18.0) - yy_m) / 18.0) * in_ridge_x[None, :]
    y_ov = bg_m.shape[0]
    mr_new[:y_ov, :, :3] = mr_new[:y_ov, :, :3] * (1.0 - rgb_blend_bg[:y_ov, :, None]) + bg_m * rgb_blend_bg[:y_ov, :, None]

    orig_a = mr_new[..., 3].copy()
    has_ridge_col = (orig_a[4:12].max(axis=0) > 128) & (sx_all >= 274) & (sx_all <= 964)
    a_ridge = orig_a.copy()
    for xm in np.nonzero(has_ridge_col)[0]:
        solid_rs = np.nonzero(orig_a[:20, xm] > 200)[0]
        if len(solid_rs):
            a_ridge[:solid_rs[0] + 1, xm] = 255.0
    mr_new[..., 3] = np.clip(orig_a * (1.0 - in_ridge_x[None, :]) + (a_ridge * top_ramp) * in_ridge_x[None, :], 0.0, 255.0)

    outputs = {
        'sand_floor': np.clip(np.round(sf_new), 0, 255).astype(np.uint8),
        'fg_left': _clean_transparent_rgb(fl_new),
        'fg_right': _clean_transparent_rgb(fr_new),
        'mid_reef': _clean_transparent_rgb(mr_new),
    }
    stats = {}
    for nm, arr in outputs.items():
        p = os.path.join(out_dir, f'{nm}.png')
        Image.fromarray(arr).save(p, optimize=True)
        man['layers'][nm]['bytes'] = os.path.getsize(p)
        stats[nm] = dict(path=p, bounds=(man['layers'][nm]['x'], man['layers'][nm]['y'], arr.shape[1], arr.shape[0]),
                         bytes=os.path.getsize(p))

    old_fgr_h = int(man['layers']['fg_right']['h'])
    man['layers']['fg_right']['h'] = 224
    if old_fgr_h != 224:
        man['total_decoded_bytes'] = int(man.get('total_decoded_bytes', 6832448)) + (372 * (224 - old_fgr_h) * 4)
        man['total_decoded_MiB'] = round(man['total_decoded_bytes'] / (1024.0 * 1024.0), 2)

    man_path = os.path.join(out_dir, 'manifest.json')
    with open(man_path, 'w', encoding='utf-8', newline='\n') as fp:
        json.dump(man, fp, indent=1)
        fp.write('\n')
    stats['manifest'] = man_path
    return stats


def render_previews(out_dir, preview_day_path, preview_night_path):
    manifest = json.load(open(os.path.join(out_dir, 'manifest.json'), encoding='utf-8'))
    tints = manifest['night_tint']
    prod_scene = os.path.join(ROOT, 'images', 'scenery')

    layers = {}
    for nm in ['bg_reef', 'sand_floor', 'mid_reef', 'fg_left', 'fg_right']:
        im = Image.open(os.path.join(out_dir, nm + '.png'))
        layers[nm] = (manifest['layers'][nm]['x'], manifest['layers'][nm]['y'], np.array(im))

    def over_lin(dst, src_rgba, x, y, tint=None):
        if src_rgba is None: return
        src_rgb = SC.srgb_to_lin(src_rgba[:, :, :3].astype(np.float32) / 255.0)
        if tint is not None:
            src_rgb = src_rgb * np.array(tint, dtype=np.float32)[None, None, :]
        alpha = src_rgba[:, :, 3].astype(np.float32) / 255.0
        sh, sw = alpha.shape
        dh, dw, _ = dst.shape
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(dw, x + sw), min(dh, y + sh)
        if x1 <= x0 or y1 <= y0: return
        sx0, sy0 = x0 - x, y0 - y
        sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
        a = alpha[sy0:sy1, sx0:sx1, None]
        dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1.0 - a) + src_rgb[sy0:sy1, sx0:sx1] * a

    def fish_cell(species, facing='r', frame_idx=0, scale=1.0):
        fn = os.path.join(ROOT, 'images', 'fish', f'{species}_{facing}.png')
        if not os.path.exists(fn): return None
        im = Image.open(fn)
        cw = im.width // 24
        cell = im.crop((frame_idx * cw, 0, (frame_idx + 1) * cw, im.height))
        if scale != 1.0:
            nw = max(1, int(cell.width * scale))
            nh = max(1, int(cell.height * scale))
            cell = cell.resize((nw, nh), Image.Resampling.LANCZOS)
        return np.array(cell)

    caus_a = np.array(Image.open(os.path.join(prod_scene, 'caustic_a.png')))
    caus_b = np.array(Image.open(os.path.join(prod_scene, 'caustic_b.png')))

    def render(night=False):
        img = BS.water_backdrop(night=night)
        # 1. bg_reef
        x, y, arr = layers['bg_reef']
        over_lin(img, arr, x, y, tints['bg_reef'] if night else None)
        # 2. sand_floor
        x, y, arr = layers['sand_floor']
        over_lin(img, arr, x, y, tints['sand_floor'] if night else None)
        # 3. Caustic A
        if not night:
            for k in range(-1, 5):
                BS.over_gamma(img, caus_a, k * 320, 536)
        # 4. Far fish
        over_lin(img, fish_cell('achilles_tang', 'r', 0, 0.75), 220, 360, (0.55, 0.60, 0.70) if night else None)
        over_lin(img, fish_cell('ornate_butterfly', 'l', 4, 0.70), 980, 340, (0.55, 0.60, 0.70) if night else None)
        # 5. mid_reef
        x, y, arr = layers['mid_reef']
        over_lin(img, arr, x, y, tints['mid_reef'] if night else None)
        # 6. Caustic B
        if not night:
            for k in range(-1, 5):
                BS.over_gamma(img, caus_b, k * 320 + 137, 536)
        # 7. Mid fish
        over_lin(img, fish_cell('yellow_tang', 'r', 6, 1.0), 480, 440, (0.55, 0.60, 0.70) if night else None)
        over_lin(img, fish_cell('moorish_idol', 'l', 12, 1.0), 750, 370, (0.55, 0.60, 0.70) if night else None)
        over_lin(img, fish_cell('humuhumu', 'r', 2, 0.9), 350, 510, (0.55, 0.60, 0.70) if night else None)
        over_lin(img, fish_cell('green_chromis', 'r', 8, 0.85), 630, 390, (0.55, 0.60, 0.70) if night else None)
        # 8. fg_left & fg_right
        x, y, arr = layers['fg_left']
        over_lin(img, arr, x, y, tints['fg_left'] if night else None)
        x, y, arr = layers['fg_right']
        over_lin(img, arr, x, y, tints['fg_right'] if night else None)
        # 9. Near fish
        over_lin(img, fish_cell('parrotfish', 'r', 16, 1.1), 120, 560, (0.55, 0.60, 0.70) if night else None)
        over_lin(img, fish_cell('stripebelly_puffer', 'r', 20, 1.05), 920, 570, (0.55, 0.60, 0.70) if night else None)

        srgb = SC.lin_to_srgb(np.clip(img, 0, 1))
        return Image.fromarray((srgb * 255 + 0.5).astype(np.uint8))

    os.makedirs(os.path.dirname(os.path.abspath(preview_day_path)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(preview_night_path)), exist_ok=True)
    im_day = render(night=False)
    im_day.save(preview_day_path)
    im_night = render(night=True)
    im_night.save(preview_night_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source', default=DEFAULT_SRC, help='Master plate JPG path')
    parser.add_argument('--out-dir', default=DEFAULT_OUT, help='Candidate scenery output directory')
    parser.add_argument('--preview-day', default=DEFAULT_PREVIEW_DAY, help='Daytime preview output path')
    parser.add_argument('--preview-night', default=DEFAULT_PREVIEW_NIGHT, help='Nighttime preview output path')
    parser.add_argument('--polish-shipped', action='store_true',
                        help='Apply v0.25.52 Option-A polish directly to shipped scenery dir (--src-dir -> --out-dir)')
    parser.add_argument('--src-dir', default=os.path.join(ROOT, 'images', 'scenery'),
                        help='Shipped scenery input directory for --polish-shipped')
    parser.add_argument('--no-preview', action='store_true', help='Skip preview image generation')
    parser.add_argument('--check', action='store_true', help='Run floor_gate and reef_density_probe checks')
    args = parser.parse_args()

    if args.polish_shipped:
        print(f'Polishing shipped Option-A layers: {args.src_dir} -> {args.out_dir}')
        stats = polish_shipped_layers(args.src_dir, args.out_dir)
    else:
        if not os.path.exists(args.source):
            print(f'ERROR: Source file {args.source} not found.', file=sys.stderr)
            return 1

        print(f'Loading master plate: {args.source}')
        im = Image.open(args.source).resize((1280, 720), Image.Resampling.LANCZOS)
        master = np.array(im).astype(np.float32)

        print(f'Slicing layers to: {args.out_dir}')
        stats = slice_layers(master, args.out_dir)

    for k, v in stats.items():
        if k == 'manifest':
            print(f'  {k:12s}: {v}')
        else:
            bounds = v['bounds']
            b_bytes = v['bytes']
            print(f'  {k:12s}: {bounds} -> {b_bytes} bytes')

    if not args.no_preview:
        print(f'Rendering day preview -> {args.preview_day}')
        print(f'Rendering night preview -> {args.preview_night}')
        render_previews(args.out_dir, args.preview_day, args.preview_night)

    if args.check:
        print('\n--- Running floor_gate.py on candidate ---')
        p1 = subprocess.run([sys.executable, os.path.join(HERE, 'floor_gate.py'), '--cand', args.out_dir],
                            capture_output=True, text=True)
        print(p1.stdout)
        if p1.returncode != 0:
            print(p1.stderr, file=sys.stderr)
            return p1.returncode

        print('\n--- Running reef_density_probe.py on candidate ---')
        p2 = subprocess.run([sys.executable, os.path.join(HERE, 'reef_density_probe.py'), '--candidate', args.out_dir],
                            capture_output=True, text=True)
        print(p2.stdout)
        if p2.returncode != 0:
            print(p2.stderr, file=sys.stderr)
            return p2.returncode

        print('\n--- Running reef_anchors.py on candidate ---')
        p3 = subprocess.run([sys.executable, os.path.join(HERE, 'reef_anchors.py'), '--check', '--scenery-dir', args.out_dir],
                            capture_output=True, text=True)
        print(p3.stdout)
        if p3.returncode != 0:
            print(p3.stderr, file=sys.stderr)
            return p3.returncode

        print('\n--- Running creature_anchors.py on candidate ---')
        p4 = subprocess.run([sys.executable, os.path.join(HERE, 'creature_anchors.py'), '--check', '--scenery-dir', args.out_dir],
                            capture_output=True, text=True)
        print(p4.stdout)
        if p4.returncode != 0:
            print(p4.stderr, file=sys.stderr)
            return p4.returncode

    print('\nOption A slicing and preview generation complete.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
