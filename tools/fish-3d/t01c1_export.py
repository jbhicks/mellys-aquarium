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

os.environ['FISH_GLTF'] = '1'
os.environ['FISH_GLTF_ONLY'] = '1'
os.environ['FISH_GLTF_OUT'] = out
os.makedirs(os.path.dirname(out), exist_ok=True)
sys.argv = [stem, '--', stem, '/tmp/opencode/tang-01/S2a/frames_' + stem]
runpy.run_path(os.path.join(REPO, 'tools', 'fish-3d', 'render_fish.py'),
               run_name='__main__')
