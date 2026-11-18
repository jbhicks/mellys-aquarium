"""glb_skin_identity.py - fleet-wide GLB-skin-vs-sheet identity probe.

WHY. The tank-fidelity J-gate caught anthias rendering as a red cichlid: the v2
GLB (switch ce9bc05) carries a WRONG SKIN - a different fish entirely - while
the shipped sheet and photo carry the violet-tailed anthias. Four species were
reverted off v2 GLBs in Nov (achilles/parrot/humuhumu/yellow) but the others
were never audited at the TEXTURE level. A live-LOD skin can silently drift
from the promoted sheet art; the file-level gates cannot see it (they grade
the sheet, not the GLB).

METHOD (pure heuristic, no browser): extract the embedded skin texture from
each GLB the fleet loads (main.js SPECIES `glb:` name -> GLB map path), and
compare its saturated-hue band signature to the shipped device sheet
(_r.png). Sheets are photo-baked art, so a species whose GLB skin is the same
fish must share the dominant chroma families. Distance metric: per-band share
of chroma pixels (hue families), cosine-ish + per-band delta. Reports a RANK
table; the operator decides (species with legitimately different live LOD art
- cleaner/spotfin fishcore - are listed, not fatalled).

Usage: python glb_skin_identity.py            (all fleet species)
       python glb_skin_identity.py anthias    (subset)
Exit 0 always (advisory probe; the gate verdicts stay with fish_tank_fidelity).
"""
import io
import json
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
MAIN = os.path.join(ROOT, 'tools', 'webgl', 'main.js')
SHEET_DIR = os.path.join(ROOT, 'images', 'fish')

BANDS = (('red', 0, 25), ('orange', 25, 70), ('yellow', 70, 160),
         ('cyan', 160, 200), ('blue', 200, 260), ('purple', 260, 330),
         ('pink', 330, 360))


def hue_bands(rgb):
    """Fraction of chromatic pixels per hue family for an RGB float array."""
    a = rgb
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    d = mx - mn + 1e-9
    hue = np.where(mx == r, 60 * (((g - b) / d) % 6),
                   np.where(mx == g, 60 * ((b - r) / d + 2), 60 * ((r - g) / d + 4)))
    chroma = sat > 0.15
    tot = max(float(chroma.sum()), 1.0)
    return np.array([float(((hue >= lo) & (hue < hi) & chroma).sum()) / tot
                     for _, lo, hi in BANDS])


def glb_skin(path):
    """First embedded image of a GLB as an RGB array (0..1), or None."""
    raw = open(path, 'rb').read()
    if len(raw) < 20 or raw[0:4] != b'glTF':
        return None
    jlen, = struct.unpack('<I', raw[12:16])
    j = json.loads(raw[20:20 + jlen])
    if not j.get('images'):
        return None
    img = next((i for i in j['images'] if 'bufferView' in i), None)
    if img is None:
        return None  # all textures external
    bv = j['bufferViews'][img['bufferView']]
    off = bv.get('byteOffset', 0)
    ln = bv['byteLength']
    bin_start = 20 + jlen + 8  # BIN chunk header
    data = raw[bin_start + off: bin_start + off + ln]
    im = Image.open(io.BytesIO(data)).convert('RGB')
    im.thumbnail((512, 512))
    return np.asarray(im, dtype=np.float32) / 255


def sheet_bands(sheet_id):
    p = os.path.join(SHEET_DIR, sheet_id + '_r.png')
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im, dtype=np.float32)
    rgb = a[..., :3] / 255
    keep = a[..., 3] > 128
    if keep.sum() < 50:
        return None
    return hue_bands(rgb[keep].reshape(-1, 1, 3))


def parse_main():
    """species id -> (glb key, glb path); species id -> sheet stem."""
    src = open(MAIN, encoding='utf8').read()
    paths = dict(re.findall(r"^\s*(\w+):\s*'(/tools/fish-3d/[^']+\.glb)'", src, re.M))
    live = {}
    for m in re.finditer(r"\{\s*id:\s*'([a-z_]+)'.*?glb:\s*'([a-z0-9_]+)'", src):
        live[m.group(1)] = m.group(2)
    return live, paths


def main():
    live, paths = parse_main()
    subset = set(sys.argv[1:])
    rows = []
    for sid, glb_key in sorted(live.items()):
        if subset and sid not in subset:
            continue
        path = os.path.join(ROOT, paths.get(glb_key, '')[1:] if paths.get(glb_key) else '')
        if not paths.get(glb_key) or not os.path.exists(path):
            rows.append((sid, glb_key, None, None, 'GLB-missing'))
            continue
        skin = glb_skin(path)
        sb = sheet_bands(sid)
        if skin is None or sb is None:
            rows.append((sid, glb_key, None, sb, 'no-texture/no-sheet'))
            continue
        gb = hue_bands(skin)
        # identity distance: sum of per-band share differences (0=identical)
        dist = float(np.abs(gb - sb).sum())
        rows.append((sid, glb_key, gb, sb, dist))
    print(f"{'species':9} {'live GLB':14} dist   GLB-skin bands vs SHEET bands (red/or/yel/cyn/blu/pur/pnk %)")
    for sid, key, gb, sb, d in sorted(rows, key=lambda r: -(r[4] if isinstance(r[4], float) else 99)):
        if isinstance(d, float):
            gbs = ' '.join(f'{v*100:3.0f}' for v in gb)
            sbs = ' '.join(f'{v*100:3.0f}' for v in sb)
            flag = '  <-- WRONG-FISH RISK' if d > 1.2 else ''
            print(f'{sid:9} {key:14} {d:.2f}  [{gbs}] vs [{sbs}]{flag}')
        else:
            print(f'{sid:9} {key:14} ---- {d}')


if __name__ == '__main__':
    main()
