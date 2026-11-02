#!/usr/bin/env python3
"""Composite rendered sprites over a procedural sunlit reef-water backdrop.
Writes preview/preview_sample.png, preview/frames_<species>.png, preview/swim.gif
usage: .venv/bin/python preview.py [species ...] [--frames 6]
"""
import argparse, glob, os
import numpy as np
from PIL import Image, ImageFilter
from fishcore import fbm, smoothstep

def backdrop(W, H, seed=0):
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    top = np.array([96, 214, 226]) / 255; mid = np.array([30, 160, 196]) / 255; deep = np.array([12, 92, 140]) / 255
    t = y + 0 * x
    col = np.where((t < 0.5)[..., None], top + (mid - top) * (t / 0.5)[..., None],
                   mid + (deep - mid) * ((t - 0.5) / 0.5)[..., None])
    X, Y = np.meshgrid(np.linspace(0, W / H, W), np.linspace(0, 1, H))
    # god rays
    rays = fbm((X - 0.35 * Y) * 6, np.zeros_like(X) + seed, 1.0, 3, 5)
    col += (0.10 * smoothstep(0.45, 0.8, rays) * (1 - Y) ** 1.5)[..., None]
    # surface shimmer
    col += (0.06 * fbm(X * 3, Y * 12, 2.0, 3, 9) * smoothstep(0.15, 0.0, Y))[..., None]
    # sandy bottom + soft out-of-focus reef shapes
    sand = smoothstep(0.80, 0.9, Y + 0.05 * (fbm(X, Y, 3, 2, 2) - 0.5))
    col = col * (1 - sand[..., None]) + np.array([150, 190, 175]) / 255 * sand[..., None]
    reef = smoothstep(0.55, 0.62, fbm(X * 1.2, Y * 0.6, 3, 4, 21) + 0.6 * (Y - 0.75))
    col = col * (1 - 0.5 * reef[..., None]) + np.array([40, 95, 110]) / 255 * 0.5 * reef[..., None]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    return img.filter(ImageFilter.GaussianBlur(2)).convert("RGBA")

def load(name, n):
    return [Image.open(f'out/{name}/{name}_{i}.png').convert('RGBA') for i in range(n)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('species', nargs='*', default=None)
    ap.add_argument('--frames', type=int, default=6)
    a = ap.parse_args()
    names = a.species or sorted(os.path.basename(p) for p in glob.glob('out/*') if os.path.isdir(p))
    os.makedirs('preview', exist_ok=True)
    sets = {n: load(n, a.frames) for n in names}
    # 1) 1280x720 scene: every fish at native 720p size, some mirrored
    W, H = 1280, 720
    scene = backdrop(W, H)
    rng = np.random.default_rng(3)
    n = len(names)
    cols = 4
    for k, nm in enumerate(names):
        f = sets[nm][k % len(sets[nm])]
        if k % 3 == 1:
            f = f.transpose(Image.FLIP_LEFT_RIGHT)
        row, col = divmod(k, cols)
        cx = int((col + 0.5) * W / cols + rng.integers(-40, 40) + (row % 2) * 60)
        cy = int(110 + row * 215 + rng.integers(-25, 25))
        scene.alpha_composite(f, (int(np.clip(cx - f.width / 2, 0, W - f.width)),
                                  int(np.clip(cy - f.height / 2, 0, H - f.height))))
    scene.convert('RGB').save('preview/preview_sample.png')
    # 2) per-species frame strip on backdrop, and 2x zoom of frame 0
    for n, fr in sets.items():
        w, h = fr[0].size
        strip = backdrop(w * len(fr) + 20 * (len(fr) + 1), h + 40)
        for i, f in enumerate(fr):
            strip.alpha_composite(f, (20 + i * (w + 20), 20))
        strip.convert('RGB').save(f'preview/frames_{n}.png')
        z = backdrop(w * 2 + 40, h * 2 + 40)
        z.alpha_composite(fr[0].resize((w * 2, h * 2), Image.LANCZOS), (20, 20))
        z.convert('RGB').save(f'preview/zoom2x_{n}.png')
    # 3) animated GIF: fish swimming across at different depths/speeds/directions
    GW, GH = 960, 540
    bgg = backdrop(GW, GH)
    gif = []
    nF = 48
    rng = np.random.default_rng(5)
    lanes = []
    for k, nm in enumerate(names):
        lanes.append(dict(nm=nm, y=int(rng.uniform(-30, GH - 200)), off=rng.uniform(0, 1),
                          speed=1 if k % 2 == 0 else 2, left=(k % 3 == 1)))
    for t in range(nF):
        im = bgg.copy()
        for L in lanes:
            fr = sets[L['nm']]
            f = fr[(t * L['speed'] // 1) % len(fr)]
            span = GW + 2 * 270
            u = ((t / nF) * L['speed'] * 0.5 + L['off']) % 1.0
            x = int(-270 + span * u) if not L['left'] else int(GW + 270 - span * u - f.width)
            if L['left']:
                f = f.transpose(Image.FLIP_LEFT_RIGHT)
            y = L['y'] + int(6 * np.sin(2 * np.pi * (t / nF + L['off'])))
            im.alpha_composite(f, (x, y))
        gif.append(im.convert('RGB').quantize(colors=255, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG))
    gif[0].save('preview/swim.gif', save_all=True, append_images=gif[1:], duration=90, loop=0, optimize=True)
    # in-place swim cycle gif (no travel) — easier to judge the motion
    for n, fr in sets.items():
        w, h = fr[0].size
        b = backdrop(w + 40, h + 40)
        seq = []
        for f in fr:
            im = b.copy(); im.alpha_composite(f, (20, 20))
            seq.append(im.convert('RGB').quantize(colors=255, method=Image.MEDIANCUT))
        seq[0].save(f'preview/cycle_{n}.gif', save_all=True, append_images=seq[1:], duration=110, loop=0)
    print('wrote preview/')

if __name__ == '__main__':
    main()
