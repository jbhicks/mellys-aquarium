"""Hero loop: the whole living tank — studio fleet swimming over the fused reef
under the moving light rig. Frames B-hero-f0..13.png come from window.grab() on
the live studio page POSTed to the shot sink (see BOARD hero-capture note).
Straight loop (the wave phase advances between grabs, so the fish are alive);
scaled down for the Review pane. Usage: python hero_review.py
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, '..', 'shots')
W_OUT = 1000
N = 14

frames = []
for k in range(N):
    p = os.path.join(SHOTS, f'B-hero-f{k}.png')
    if not os.path.exists(p):
        raise SystemExit(f'missing {p} — re-run the hero capture')
    im = Image.open(p).convert('RGB')
    if k == 0:
        h = round(im.height * W_OUT / im.width)
    frames.append(im.resize((W_OUT, h), Image.LANCZOS))
    print(f'f{k:02d} {im.width}x{im.height}')
out = os.path.join(HERE, 'hero_tank_review.gif')
frames[0].save(out, save_all=True, append_images=frames[1:], duration=170, loop=0)
print('wrote', out, f'{os.path.getsize(out) // 1024} KB')
