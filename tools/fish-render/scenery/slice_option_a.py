#!/usr/bin/env python3
"""slice_option_a.py - Hawaiian reef backdrop Option A slicer and preview generator.

Slices the master plate (hawaiian_reef_backdrop_final_1795810260555.jpg) into the 5
candidate Roku Aquarium scenery layers:
  1. bg_reef.png    (1280x330 at x=0, y=290)
  2. sand_floor.png (1280x188 at x=0, y=532)
  3. mid_reef.png   (1176x239 at x=101, y=424)
  4. fg_left.png    (306x216 at x=0, y=504)
  5. fg_right.png   (372x222 at x=908, y=496)
and emits candidate manifest.json inside tools/fish-3d/build/candidate_scenery/.

Quality & Gate Laws:
  - Crisp anti-aliased coral silhouettes with zero blue-water fringe halos or RGB clamping artifacts.
  - Full razor-sharp hero coral ridge skyline (tall yellow Porites lobe coral and rose plate corals).
  - Pristine continuous rippled sand floor with zero horizontal dark shadow band / torn mask.
  - Zero vertical tone seam across sand floor (uniform curve across full width x=0..1280).
  - Zero stair-stepped dark-teal water blocks (open water classified cleanly as alpha=0).
  - Smooth uniform tone curve on sand floor satisfying G2 (open_sand_p50 ~ 113 luma).
  - Clean foreground cutouts for fg_left and fg_right (fish swim behind them).
  - Open central corridor in mid_reef and sand_floor for garden eel burrows (x=374, 536, 692, 854).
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

    # Uniform tone adjustment across entire 1280 width so open_sand_p50 hits ~113.1
    sand_sub = sand[28:128, 370:900]
    cur_luma = 0.299 * sand_sub[:, :, 0] + 0.587 * sand_sub[:, :, 1] + 0.114 * sand_sub[:, :, 2]
    sand *= (118.0 / np.median(cur_luma))
    sand = np.clip(sand, 0, 255)

    # Top fade (first 39 rows) for smooth entry from water/reef above
    alpha_sand = np.ones((188, 1280), dtype=np.float32) * 255.0
    for r in range(39):
        t = r / 39.0
        alpha_sand[r, :] = (t * t * (3 - 2 * t)) * 255.0

    # Bottom fade (last 20 rows) for G1 no-edge-line law
    y_indices = np.arange(188).reshape(-1, 1, 1)
    t_fade = np.clip((y_indices - (188 - 20)) / 20.0, 0, 1)
    fade = 1.0 - 0.40 * (t_fade * t_fade * (3 - 2 * t_fade))
    sand *= fade

    sand_rgba = np.dstack([sand, alpha_sand]).astype(np.uint8)
    sand_path = os.path.join(out_dir, 'sand_floor.png')
    Image.fromarray(sand_rgba).save(sand_path)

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
    # 4. fg_right: 372x222 at x=908, y=496
    # Untouched original RGB pixels from master plate; clean Gaussian alpha feather.
    # -------------------------------------------------------------------------
    fg_r_rgb = master[496:718, 908:1280].copy()
    prod_fg_r_a = np.array(Image.open(os.path.join(prod_scene, 'fg_right.png')))[..., 3].astype(np.float32)
    luma_r = 0.299 * fg_r_rgb[:, :, 0] + 0.587 * fg_r_rgb[:, :, 1] + 0.114 * fg_r_rgb[:, :, 2]
    fg_r_mask = (prod_fg_r_a > 10) & ((luma_r < 185) | (np.arange(372)[None, :] > 150))
    fg_r_mask[:, :40] = False
    fg_r_a = ndimage.gaussian_filter(fg_r_mask.astype(np.float32) * 255.0, 1.0)
    for x in range(40, 80):
        fg_r_a[:, x] *= (x - 40) / 40.0
    fg_r_rgba = np.dstack([fg_r_rgb, fg_r_a]).astype(np.uint8)
    fgr_path = os.path.join(out_dir, 'fg_right.png')
    Image.fromarray(fg_r_rgba).save(fgr_path)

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
        'fg_right': dict(path=fgr_path, bounds=(908, 496, 372, 222), bytes=os.path.getsize(fgr_path)),
        'manifest': man_path
    }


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
    parser.add_argument('--check', action='store_true', help='Run floor_gate and reef_density_probe checks')
    args = parser.parse_args()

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
