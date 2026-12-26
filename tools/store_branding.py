#!/usr/bin/env python3
"""REL-05 in-package icons and splash screens, plus Roku Store posters.

Generates crisp, rich-color channel branding from a live aquarium capture
(no boxy pixelation, no 32-colour banding):

In-package files (official developer.roku.com sizes, < 250 KiB combined):
  images/icon_hd.png     290x218   (full-bleed live reef + bold lockup)
  images/icon_fhd.png    540x405   (full-bleed live reef + full lockup)
  images/splash_hd.png   1280x720  (editorial TV launch splash + live reef card)
  images/splash_fhd.png  1920x1080 (editorial TV launch splash + live reef card)

Store portal posters (full 24-bit RGB PNG, not included in the channel zip):
  docs/store-assets/poster_540x405.png
  docs/store-assets/poster_1920x1080.png

Usage:
  python tools/store_branding.py --check
  python tools/store_branding.py --write --source <live_1280x720.png>
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflight  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTER_DIR = os.path.join(ROOT, "docs", "store-assets")

SERIF_CANDIDATES = (
    "/usr/share/fonts/noto/NotoSerifDisplay-Bold.ttf",
    "/usr/share/fonts/noto/NotoSerif-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
)
SANS_CANDIDATES = (
    "/usr/share/fonts/noto/NotoSans-SemiBold.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
)

IVORY = (250, 247, 240, 255)
GOLD_BAR = (235, 213, 148, 255)
CREAM_SUB = (244, 232, 196, 255)
SPLASH_BG = (5, 27, 48)
SPLASH_CARD_BORDER = (232, 208, 142, 235)
SPLASH_OUTER_FRAME = (26, 76, 114, 180)


def _load_font(candidates, size):
    from PIL import ImageFont
    for path in candidates:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    raise RuntimeError("No suitable brand font found in %s" % (candidates,))


def _draw_tracked_text(draw, xy, text, font, fill, tracking, shadow=True, anchor_center=False):
    """Draw uppercase tracked sans-serif text with optional subtle drop shadow."""
    widths = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x0, y0 = xy
    if anchor_center:
        x0 = x0 - total_w / 2.0
    x = float(x0)
    for ch, w in zip(text, widths):
        if shadow:
            draw.text((x + 1, y0 + 2), ch, font=font, fill=(2, 10, 20, 210))
        draw.text((x, y0), ch, font=font, fill=fill)
        x += w + tracking
    return total_w


def _apply_poster_scrim(rgba, strength=0.68):
    """Smooth bottom-left + bottom-edge dark scrim so ivory title & cream subtitle pop cleanly."""
    import numpy as np
    from PIL import Image
    w, h = rgba.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / float(w)
    ny = yy / float(h)
    # Main radial scrim behind Melly's Aquarium lockup (bottom-left)
    dx1 = (nx - 0.16) / 0.54
    dy1 = (ny - 0.88) / 0.44
    a1 = np.clip(1.0 - (dx1 * dx1 + dy1 * dy1), 0.0, 1.0)
    a1 = (a1 * a1) * float(strength)
    # Gentle horizontal bottom band under full subtitle width (x=0..0.78, y=0.80..1.0)
    bx = np.clip(1.0 - np.maximum(0.0, nx - 0.58) / 0.30, 0.0, 1.0)
    by = np.clip((ny - 0.78) / 0.22, 0.0, 1.0)
    a2 = (bx * by * by) * (float(strength) * 0.78)
    alpha = np.maximum(a1, a2)
    scrim = np.zeros((h, w, 4), dtype=np.uint8)
    scrim[:, :, 0] = 3
    scrim[:, :, 1] = 14
    scrim[:, :, 2] = 26
    scrim[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return Image.alpha_composite(rgba, Image.fromarray(scrim, "RGBA"))


def _crop_43(src):
    """Crop 16:9 capture cleanly to 4:3, keeping hero fish schools + Moorish idol framed."""
    sw, sh = src.size
    tw = int(round(sh * 4.0 / 3.0))
    if tw >= sw:
        return src
    # Balanced right bias (+3.0% of width) so both left chromis and right Moorish idol have breathing room
    left = min(sw - tw, max(0, (sw - tw) // 2 + int(round(sw * 0.030))))
    return src.crop((left, 0, left + tw, sh))


def render_poster_1920(src):
    from PIL import Image, ImageDraw, ImageFilter
    base = src.convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    base = base.filter(ImageFilter.UnsharpMask(radius=1.0, percent=65, threshold=2))
    canvas = _apply_poster_scrim(base.convert("RGBA"), strength=0.68)

    sh_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    f_title = _load_font(SERIF_CANDIDATES, 146)
    f_sub = _load_font(SANS_CANDIDATES, 26)

    x_left = 110
    y_l1 = 548
    y_l2 = 686
    for dx, dy in ((0, 5), (2, 7)):
        sh_draw.text((x_left + dx, y_l1 + dy), "Melly\u2019s", font=f_title, fill=(2, 10, 20, 185))
        sh_draw.text((x_left + dx, y_l2 + dy), "Aquarium", font=f_title, fill=(2, 10, 20, 185))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=7))
    canvas = Image.alpha_composite(canvas, sh_layer)

    draw = ImageDraw.Draw(canvas)
    draw.text((x_left, y_l1), "Melly\u2019s", font=f_title, fill=IVORY)
    draw.text((x_left, y_l2), "Aquarium", font=f_title, fill=IVORY)
    # Cleared comfortably below the 'q' descender
    draw.rectangle([x_left, 898, x_left + 176, 903], fill=GOLD_BAR)
    _draw_tracked_text(
        draw, (x_left, 936),
        "A LIVING HAWAIIAN CORAL REEF SCREENSAVER",
        font=f_sub, fill=CREAM_SUB, tracking=6.5, shadow=True,
    )
    return canvas.convert("RGB")


def render_poster_540(src, include_subtitle=True):
    from PIL import Image, ImageDraw, ImageFilter
    crop = _crop_43(src.convert("RGB"))
    base = crop.resize((540, 405), Image.Resampling.LANCZOS)
    base = base.filter(ImageFilter.UnsharpMask(radius=0.8, percent=55, threshold=2))
    canvas = _apply_poster_scrim(base.convert("RGBA"), strength=0.72)

    sh_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    f_title = _load_font(SERIF_CANDIDATES, 54 if include_subtitle else 64)
    f_sub = _load_font(SANS_CANDIDATES, 11)

    x_left = 30
    y_l1 = 196 if include_subtitle else 200
    y_l2 = 248 if include_subtitle else 260
    sh_draw.text((x_left + 1, y_l1 + 3), "Melly\u2019s", font=f_title, fill=(2, 10, 20, 195))
    sh_draw.text((x_left + 1, y_l2 + 3), "Aquarium", font=f_title, fill=(2, 10, 20, 195))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=4))
    canvas = Image.alpha_composite(canvas, sh_layer)

    draw = ImageDraw.Draw(canvas)
    draw.text((x_left, y_l1), "Melly\u2019s", font=f_title, fill=IVORY)
    draw.text((x_left, y_l2), "Aquarium", font=f_title, fill=IVORY)
    if include_subtitle:
        draw.rectangle([x_left, 334, x_left + 68, 337], fill=GOLD_BAR)
        _draw_tracked_text(
            draw, (x_left, 352),
            "A LIVING HAWAIIAN CORAL REEF SCREENSAVER",
            font=f_sub, fill=CREAM_SUB, tracking=1.8, shadow=True,
        )
    else:
        draw.rectangle([x_left, 358, x_left + 86, 362], fill=GOLD_BAR)
    return canvas.convert("RGB")


def render_icon_hd(src):
    """290x218 HD Roku Home Screen tile: bold legible lockup over crisp live reef."""
    from PIL import Image
    big = render_poster_540(src, include_subtitle=False)
    return big.resize((290, 218), Image.Resampling.LANCZOS)


def render_splash(src, size):
    """Editorial Roku TV launch splash: solid abyssal navy canvas + crisp unpixelated reef showcase + lockup."""
    from PIL import Image, ImageDraw, ImageFilter

    W, H = size
    scale = W / 1920.0

    # Clean solid deep-ocean navy: zero gradient banding AND saves full palette + byte budget for the reef card!
    canvas = Image.new("RGBA", (W, H), SPLASH_BG + (255,))
    draw = ImageDraw.Draw(canvas)

    # Subtle architectural TV-safe outer frame hairline
    margin = int(round(44 * scale))
    draw.rounded_rectangle(
        [margin, margin, W - margin - 1, H - margin - 1],
        radius=max(10, int(round(24 * scale))),
        outline=SPLASH_OUTER_FRAME,
        width=max(1, int(round(2 * scale))),
    )

    # Crisp unpixelated 16:9 live reef showcase card centered in upper-middle
    cw = int(round(W * 0.375))
    ch = int(round(cw * 9.0 / 16.0))
    cx = (W - cw) // 2
    cy = int(round(H * 0.145))
    rad = max(8, int(round(18 * scale)))

    # Crisp double-bezel dark matte behind card (no muddy banded blur!)
    matte = max(4, int(round(10 * scale)))
    draw.rounded_rectangle(
        [cx - matte, cy - matte, cx + cw + matte - 1, cy + ch + matte - 1],
        radius=rad + matte // 2,
        fill=(2, 15, 28, 255),
        outline=(18, 62, 98, 220),
        width=max(1, int(round(2 * scale))),
    )

    hero = src.convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
    hero = hero.filter(ImageFilter.UnsharpMask(radius=0.7, percent=45, threshold=2))
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=rad, fill=255)
    card_rgba = hero.convert("RGBA")
    card_rgba.putalpha(mask)
    canvas.alpha_composite(card_rgba, (cx, cy))

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [cx, cy, cx + cw - 1, cy + ch - 1],
        radius=rad,
        outline=SPLASH_CARD_BORDER,
        width=max(1, int(round(2 * scale))),
    )

    # Centered editorial lockup cleanly below showcase card
    f_title = _load_font(SERIF_CANDIDATES, max(24, int(round(106 * scale))))
    f_sub = _load_font(SANS_CANDIDATES, max(12, int(round(24 * scale))))
    title = "Melly\u2019s Aquarium"
    tw = draw.textlength(title, font=f_title)
    tx = (W - tw) / 2.0
    ty = cy + ch + int(round(56 * scale))

    draw.text((tx + max(1, int(round(2 * scale))), ty + max(2, int(round(4 * scale)))),
              title, font=f_title, fill=(2, 12, 24, 220))
    draw.text((tx, ty), title, font=f_title, fill=IVORY)

    # Gold bar cleanly below the 'q' descender!
    bar_w = int(round(150 * scale))
    bar_h = max(2, int(round(4 * scale)))
    bar_y = ty + int(round(156 * scale))
    draw.rectangle([(W - bar_w) // 2, bar_y, (W + bar_w) // 2, bar_y + bar_h], fill=GOLD_BAR)

    sub_y = bar_y + int(round(30 * scale))
    _draw_tracked_text(
        draw, (W / 2.0, sub_y),
        "A LIVING HAWAIIAN CORAL REEF SCREENSAVER",
        font=f_sub, fill=CREAM_SUB, tracking=6.0 * scale, shadow=False, anchor_center=True,
    )
    return canvas.convert("RGB")


def _quantize_rich(im, colors, dither=False):
    """Vivid rich-colour indexed PNG: MEDIANCUT base + reserved high-saturation fish accents.

    Pure MEDIANCUT allocates by pixel area, which can mute small vibrant tropical
    fish (anthias orange/magenta, chromis emerald/gold). Reserving ~22% of the
    palette for high-saturation pixels keeps both water smooth and fish electric.
    """
    import numpy as np
    from PIL import Image

    rgb = im.convert("RGB")
    arr = np.asarray(rgb, dtype=np.uint8)
    # Identify vibrant high-saturation pixels (tropical fish & accents)
    cmax = arr.max(axis=2).astype(np.int16)
    cmin = arr.min(axis=2).astype(np.int16)
    chroma = cmax - cmin
    # Exclude pure ocean-blue water (where B dominates strongly over R and G)
    r, g, b = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16)
    vivid_mask = (chroma >= 75) & ((r >= b - 10) | ((g >= b - 15) & (g >= 140)))
    vivid_px = arr[vivid_mask]

    n_accent = min(24, max(12, colors // 4)) if len(vivid_px) >= 64 else 0
    n_base = colors - n_accent

    base_q = rgb.quantize(colors=n_base, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    base_pal = base_q.getpalette()[: n_base * 3]

    accent_pal = []
    if n_accent > 0:
        # Pack vivid pixels into a small 2D strip so MEDIANCUT quantizes them cleanly
        step = max(1, len(vivid_px) // 8192)
        sample = vivid_px[::step]
        w_s = min(128, len(sample))
        h_s = max(1, len(sample) // w_s)
        strip = Image.fromarray(sample[: w_s * h_s].reshape(h_s, w_s, 3), "RGB")
        acc_q = strip.quantize(colors=n_accent, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        accent_pal = acc_q.getpalette()[: n_accent * 3]

    full_pal = base_pal + accent_pal
    if len(full_pal) < 768:
        full_pal = full_pal + [0] * (768 - len(full_pal))
    pal_img = Image.new("P", (1, 1))
    pal_img.putpalette(full_pal[:768])
    d = Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE
    return rgb.quantize(palette=pal_img, dither=d)


def _save_png(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)


def write_from_capture(src_path):
    from PIL import Image
    src = Image.open(src_path).convert("RGB")

    # 1. Store portal posters (full 24-bit RGB PNG, not in channel zip)
    os.makedirs(POSTER_DIR, exist_ok=True)
    p1920 = render_poster_1920(src)
    p540 = render_poster_540(src, include_subtitle=True)
    _save_png(p1920, os.path.join(POSTER_DIR, "poster_1920x1080.png"))
    _save_png(p540, os.path.join(POSTER_DIR, "poster_540x405.png"))

    # 2. In-package icons & splashes (rich-colour indexed PNG, zero pixelation, < 250 KiB total)
    icon_fhd = render_poster_540(src, include_subtitle=True)
    icon_hd = render_icon_hd(src)
    splash_fhd = render_splash(src, (1920, 1080))
    splash_hd = render_splash(src, (1280, 720))

    specs = [
        ("images/icon_hd.png", icon_hd),
        ("images/icon_fhd.png", icon_fhd),
        ("images/splash_hd.png", splash_hd),
        ("images/splash_fhd.png", splash_fhd),
    ]
    # Pick highest rich-color palette that fits comfortably under the 250 KiB cap
    chosen_cols = None
    for cols in (192, 160, 144, 128, 112, 96):
        total = 0
        for rel, img in specs:
            out_p = os.path.join(ROOT, rel.replace("/", os.sep))
            _save_png(_quantize_rich(img, cols, dither=False), out_p)
            total += os.path.getsize(out_p)
        chosen_cols = cols
        if total <= preflight.STORE_BRAND_MAX - 10240:
            break

    errs = preflight.check_brand_images(ROOT)
    if errs:
        raise SystemExit("branding over budget: %s" % errs)

    print("store-branding wrote from %s (rich %d-colour MEDIANCUT, zero pixelation):" % (src_path, chosen_cols))
    total = 0
    for rel, w, h in preflight.STORE_BRAND:
        path = os.path.join(ROOT, rel.replace("/", os.sep))
        n = os.path.getsize(path)
        total += n
        print("  %s %dx%d %d B" % (rel, w, h, n))
    print("  package total %d B (budget %d B)" % (total, preflight.STORE_BRAND_MAX))
    for name in ("poster_540x405.png", "poster_1920x1080.png"):
        path = os.path.join(POSTER_DIR, name)
        print("  docs/store-assets/%s %d B" % (name, os.path.getsize(path)))
    return 0


def check():
    errs = preflight.check_brand_images(ROOT)
    total = 0
    for rel, _w, _h in preflight.STORE_BRAND:
        path = os.path.join(ROOT, rel.replace("/", os.sep))
        if os.path.isfile(path):
            n = os.path.getsize(path)
            total += n
            print("  %s %d B" % (rel, n))
    print("  package total %d B (budget %d B)" % (total, preflight.STORE_BRAND_MAX))
    if errs:
        print("store-branding CHECK FAIL")
        for e in errs:
            print("  -", e)
        return 1
    print("store-branding CHECK PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Roku Store branding generator and checker")
    ap.add_argument("--write", action="store_true", help="Write posters, icons, and splashes")
    ap.add_argument("--check", action="store_true", help="Verify sizes and 250 KiB budget")
    ap.add_argument("--source", help="Live 1280x720 tank capture PNG for --write")
    args = ap.parse_args()
    if args.write:
        if not args.source or not os.path.isfile(args.source):
            raise SystemExit("--write requires --source <live_capture.png>")
        return write_from_capture(args.source)
    return check()


if __name__ == "__main__":
    sys.exit(main())
