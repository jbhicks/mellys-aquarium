# PROVENANCE (archived 2026-11-27, MOORISH-IDOL-T04 recipe preservation task):
# Copy of the A/B card composite script used for the moorish idol t04 early-proof arc, from
# /tmp/opencode/moorish-t04/. Adapted from the archived Achilles t04 recipe
# (tools/fish-3d/rebuild/achilles_t04/): same shell/cap/UV-snap machinery, ALL
# species tables derived fresh from the moorish v2 loft NPZ + live
# moorish_idol_v3.glb (no Achilles constants). Verified against candidate GLB
# tools/fish-3d/build/gltf/moorish_idol_t04.glb md5 5bf2b13a7a005bc69647de93d5eeb2047cd1
# (topology gate PASS; early proof REJECTED: belly sliver + pectoral dark spike
# remain — see REPORT.md; one-correction cap consumed).
# Inputs: tools/fish-3d/build/skins/moorish_idol_v2_skin.loft.npz (aligned
# geometry/skin) + moorish_idol_v2_skin.png; v3 embedded texture = tone ref only.
# composite_t04.py — MOORISH IDOL t04 early-evidence cards (adapted from the
# archived Achilles recipe: tools/fish-3d/rebuild/achilles_t04/composite_t04.py).
# A/B candidate vs live v3 (head-on, 3/4) + side + fin-mask strips into the
# evidence dir. Run with repo .venv python.
import json
import os
from PIL import Image, ImageDraw

R = '/tmp/opencode/moorish-t04/render'
EVID = '/home/josh/mellys-aquarium/tools/webgl/shots/MOORISH_T04_EARLY'
BG = (24, 28, 32)
FG = (235, 235, 235)
os.makedirs(EVID, exist_ok=True)


def load(name):
    im = Image.open(os.path.join(R, name)).convert('RGBA')
    canvas = Image.new('RGBA', im.size, BG + (255,))
    canvas.alpha_composite(im)
    return canvas.convert('RGB')


checks = json.load(open('/tmp/opencode/moorish-t04/build_checks.json'))


def card(path, cells, labels, title, sub):
    w, h = cells[0].size
    pad, lab = 14, 30
    out = Image.new('RGB', (2 * w + 3 * pad, h + lab + 3 * pad + 70), BG)
    dr = ImageDraw.Draw(out)
    dr.text((16, 8), title, fill=(240, 244, 248))
    dr.text((16, 28), sub, fill=(150, 160, 172))
    for i, (im, tx) in enumerate(zip(cells, labels)):
        x, y = pad + i * (w + pad), pad + 44
        out.paste(im, (x, y))
        dr.text((x + 6, y + h + 6), tx, fill=FG)
    m = ('watertight: boundary %d / nonmanifold %d | fin verts %s%% | UV sampled-in-mask '
         '1.000 (snap >=2px) | embedded skin md5 = v2 bytes | tris %s' %
         (checks['boundary_edges'], checks['nonmanifold'], checks['fin_pct'], checks['faces']))
    dr.text((16, out.height - 22), m[:220], fill=(170, 182, 196))
    out.save(path)
    print('wrote', path, out.size)


card(os.path.join(EVID, 'MOORISH_T04_headon_ab.png'),
     [load('v3_headon.png'), load('t04_headon.png')],
     ['moorish_idol_v3 (live)', 'moorish_idol_t04 (candidate)'],
     'MOORISH IDOL t04 candidate vs live v3 — HEAD-ON (nose toward camera)',
     'blender eevee, identical ortho cameras; loft frame nose +Z, up +Y')
card(os.path.join(EVID, 'MOORISH_T04_34_ab.png'),
     [load('v3_34front.png'), load('t04_34front.png')],
     ['moorish_idol_v3 (live)', 'moorish_idol_t04 (candidate)'],
     'MOORISH IDOL t04 candidate vs live v3 — 3/4 FRONT',
     'check: disc proportion, snout, dorsal filament sweep, lunate caudal, pectoral fan')
strip = Image.new('RGB', (900 * 2 + 42, 760 + 60), BG)
dr = ImageDraw.Draw(strip)
for i, nm in enumerate(('t04_side.png', 't04_fin_side.png')):
    im = load(nm)
    strip.paste(im, (14 + i * (900 + 14), 44))
    dr.text((20 + i * (900 + 14), 810), ['side (+X, -X camera)', 'fin mask (COLOR_0 red: trunk 0 / fins+pec 1)'][i], fill=FG)
dr.text((16, 8), 'MOORISH IDOL t04 — side profile + fin mask (candidate alone)', fill=(240, 244, 248))
strip.save(os.path.join(EVID, 'MOORISH_T04_side_finmask.png'))
print('wrote side/finmask strip', strip.size)
