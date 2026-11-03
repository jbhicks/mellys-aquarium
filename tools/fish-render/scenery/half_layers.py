#!/usr/bin/env python3
"""v0.14.0 memory trim: store the far background reef (bg_reef) at half
resolution; the channel draws it 2x with bilinear filtering (region scale
mode 1) when it composites the background bands.  Saves ~700 KiB decoded and
~180 KB of zip; the layer is far/hazy so the softening reads as depth.

Run after build_scene.py (idempotent: skips layers already scaled).
Manifest: layers[name].scale = 2; x/y/w/h stay in screen pixels."""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'images', 'scenery'))
HALF = ['bg_reef']

man = json.load(open(f'{OUT}/manifest.json'))
for nm in HALF:
    L = man['layers'][nm]
    if L.get('scale', 1) != 1:
        print(nm, 'already scale', L['scale']); continue
    im = Image.open(f"{OUT}/{L['file']}").convert('RGBA')
    assert im.size == (L['w'], L['h']) and L['h'] % 2 == 0 and L['y'] % 2 == 0  # band edges (48 px) land on even rows
    h = np.asarray(im.resize((L['w'] // 2, L['h'] // 2), Image.LANCZOS)).astype(np.float32)
    m = h[..., 3] > 5
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    rgb = np.where(m[..., None], h[..., :3], h[..., :3][idx[0], idx[1]])  # bleed colour for straight-alpha bilinear
    Image.fromarray(np.dstack([rgb, h[..., 3]]).clip(0, 255).astype(np.uint8), 'RGBA').save(f"{OUT}/{L['file']}", optimize=True)
    L['scale'] = 2
    old = L['bytes']; L['bytes'] = (L['w'] // 2) * (L['h'] // 2) * 4
    man['total_decoded_bytes'] -= old - L['bytes']
    man['total_decoded_MiB'] = round(man['total_decoded_bytes'] / 2 ** 20, 2)
    print(nm, 'half-res', L['w'] // 2, 'x', L['h'] // 2, 'saves', old - L['bytes'])
json.dump(man, open(f'{OUT}/manifest.json', 'w'), indent=1)
