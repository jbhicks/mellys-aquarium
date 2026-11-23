"""t01c1_export.py - TANG-01 S2 loft/export pass (chain step 3 reconstruction).

Reconstructs the step that produced achilles_tang_t01c1{,_webgl}.glb in the
2026-11-22 S1 round: loft the species' WARPED mask (.t01warp.npz sidecar,
chain step 2) through the exact production code path - loft_body.build +
render_fish.py FISH_GLTF export - under a candidate species stem, so the mesh
is named <stem>_loft, material 'skin', COLOR_0 authored by the fin law, and
the species skin PNG is embedded byte-identical (AUTO pass-through).

Run:  /usr/bin/blender -b -P t01c1_export.py -- <candidate_stem> [out.glb]
Reads the frozen spec table (/tmp/opencode/tang-01/S1/spec_table.json) for
the loft grid + thickness target of the BASE species (stem prefix before
_t01c1).

Scratch skin bundle for the candidate stem is materialised under build/skins/
(<stem>_skin.png / .png.json / .loft.npz = copy of species skin/meta/warp);
originals are read-only for this script. Never writes under build/gltf unless
the output path says so.
"""
import json
import os
import runpy
import shutil
import sys

import numpy as np

REPO = '/home/josh/mellys-aquarium'
S1 = '/tmp/opencode/tang-01/S1'
SKINS = os.path.join(REPO, 'tools', 'fish-3d', 'build', 'skins')
GLTF = os.path.join(REPO, 'tools', 'fish-3d', 'build', 'gltf')

args = sys.argv[sys.argv.index('--') + 1:]

# S2c geometry knob (orchestrator-approved 2026-11-23, rear-flank thick-scale):
# --thick-scale F widens the loft cross-section (local X, the mirror/thickness
# axis; exported file places it on Z) by factor F across a window of the
# ink-census axis u: the fraction counted from the TAIL edge of the (right-
# facing) swim sheet toward the nose (P2 frame; the identity_mark ink loss at
# u 0.5-0.95 lives there). The loft places the nose at local y=0, so
# u = 1 - (y - ymin)/(ymax - ymin). Default F=1.0: the wrapper is never
# installed and the export is byte-identical (md5 inert-proof law).
# --thick-window A B overrides the window bounds (tail->nose fraction).
thick_scale = 1.0
thick_window = (0.52, 0.92)
pos = []
i = 0
while i < len(args):
    if args[i] == '--thick-scale':
        thick_scale = float(args[i + 1]); i += 2
    elif args[i] == '--thick-window':
        thick_window = (float(args[i + 1]), float(args[i + 2])); i += 3
    else:
        pos.append(args[i]); i += 1
args = pos
stem = args[0]
out = args[1] if len(args) > 1 else os.path.join(GLTF, stem + '.glb')
base = stem[:stem.index('_t01c1')]

tbl = json.load(open(os.path.join(S1, 'spec_table.json')))
m = tbl['masks'][base]
t = tbl['targets'][base]
grid = tuple(m['grid'])
thick = t['thick_set']
nose = m['nose']
print('T01EXPORT', stem, 'base', base, 'grid', grid, 'thick', thick, 'nose', nose,
      'cell', t['cell'], flush=True)

# scratch candidate skin: production skin PNG + meta, mask = the t01 warp sidecar
dst_png = os.path.join(SKINS, stem + '_skin.png')
shutil.copyfile(os.path.join(SKINS, base + '_skin.png'), dst_png)
shutil.copyfile(os.path.join(SKINS, base + '_skin.png.json'), dst_png + '.json')
nz = np.load(os.path.join(SKINS, base + '_skin.t01warp.npz'))
np.savez_compressed(os.path.join(SKINS, stem + '_skin.loft.npz'),
                    mask=nz['mask'], crop=nz['crop'], aspect=nz['aspect'],
                    nose=nz['nose'], cw=nz['cw'], ch=nz['ch'])

sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-3d'))
import fish_cfg  # noqa: E402
# loft row mirroring the shipped tang loft convention (fish_cfg loft species):
# own silhouette mask, thick from the frozen §2b target, grid from the frozen
# spec table's runtime-weight _grid law, nose from the mask's declared nose.
fish_cfg.SPECIES[stem] = dict(loft=True, src=base + '.jpg', thick=thick,
                              grid=grid, nose=nose)

# The S2c knob itself: wrap the loft so the cross-section (local X, the
# thickness/mirror axis) is widened by F across the approved window of the
# nose-counted body fraction u (loft places the nose at local -Y: mask is
# flipped so nose = column 0, and u = (y - ymin)/(ymax - ymin) counts nose
# -> tail, the same frame as the identity_mark sheet census). Cosine taper
# of half-width h at both window edges keeps the shell C1-smooth; with
# F = 1.0 the wrapper is never installed and the export stays byte-identical.
if thick_scale != 1.0:
    import loft_body
    _orig_build = loft_body.build

    def _thick_build(sp, skin_path, cfg, _s=thick_scale, _win=thick_window):
        ob = _orig_build(sp, skin_path, cfg)
        a, b = _win
        h = 0.06
        n = len(ob.data.vertices)
        P = np.empty(n * 3)
        ob.data.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3)
        ymin, ymax = P[:, 1].min(), P[:, 1].max()
        # u in the APPROVED window frame: the identity_mark/sheet ink axis,
        # counted from the TAIL edge of the (right-facing) swim sheet toward
        # the nose. The loft places the nose at local y=0, so tail->nose is
        # 1 - (y - ymin)/(ymax - ymin).
        u = 1.0 - (P[:, 1] - ymin) / (ymax - ymin)
        w = np.ones_like(u)
        lo, hi = u < a, u > b
        w[lo] = np.where(u[lo] > a - h,
                         0.5 - 0.5 * np.cos(np.pi * np.clip(u[lo] - (a - h), 0, h) / h),
                         0.0)
        w[hi] = np.where(u[hi] < b + h,
                         0.5 + 0.5 * np.cos(np.pi * np.clip(u[hi] - b, 0, h) / h),
                         0.0)
        P[:, 0] *= 1.0 + (_s - 1.0) * w
        ob.data.vertices.foreach_set("co", P.ravel())
        ob.data.update()
        print("T01EXPORT thick-scale %.2f window %.2f-%.2f on %d verts"
              % (_s, a, b, int((w > 0).sum())), flush=True)
        return ob

    loft_body.build = _thick_build

os.environ['FISH_GLTF'] = '1'
os.environ['FISH_GLTF_ONLY'] = '1'
os.environ['FISH_GLTF_OUT'] = out
os.makedirs(os.path.dirname(out), exist_ok=True)
sys.argv = [stem, '--', stem, '/tmp/opencode/tang-01/S2a/frames_' + stem]
runpy.run_path(os.path.join(REPO, 'tools', 'fish-3d', 'render_fish.py'),
               run_name='__main__')
