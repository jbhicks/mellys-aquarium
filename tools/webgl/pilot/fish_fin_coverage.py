"""fish_fin_coverage.py - the FIN-ATTRIBUTE gate (stage 1c): COLOR_0 red-channel
truth on every studio-mapped GLB + injectFishShader uniform wiring.

WHY THIS EXISTS (2026-11-12, orchestrator review, confirmed by measurement):
the pipeline bakes `fin_s` into COLOR_0 (r = is-fin, g = body position s), but
the fin detector in render_fish.py reads the silhouette from the PRODUCTION
SKIN'S ALPHA CHANNEL - and prepared skins are RGB (prep_fish_skin.py keys the
background into a body-gradient fill and saves RGB). Alpha was 1.0 everywhere,
`outside` never fired, and every shipping pipeline GLB exported COLOR_0 red
min=max=0: the entire fin branch of the swim shader (vertex ripple + membrane
tint) has been dead code on every species. Nothing downstream could see it -
the sheets render the same fish either way - so only a file-level measurement
can hold this line.

LAWS
  coverage  a PIPELINE asset (COLOR_0 present, build/gltf) must have a nonzero
            share of vertices with red>0.5, and that share must be < 0.5 (more
            than half a fish is not fin membrane - a constant flag is as guilty
            as a zero flag). Read through the normalized VEC3/VEC4 encoding, so
            a UVEC4 (loft export) and a float VEC3 (decimated webgl build,
            alpha channel dropped) are graded on the same scale as the runtime
            reads them (three.js normalizes on upload).
  raw       studio-mapped files under fish-3d/models/ are declared RAW sculpts:
            prepare() synthesizes aFish with fin=0 BY DESIGN (there is no
            authored attribute to demand). They are reported, never failed -
            same exception law as fish_topology_probe's skin gate.
  wiring    every `uniform` declared inside injectFishShader's injected GLSL
            must be connected to a `shader.uniforms.<name>` assignment. The
            uSpd law exists because uSpd was declared, used by the fin ripple,
            and never wired - effort silently pinned at its shader default.

Exit 0 = all green. Exit 1 = failures (counted).
Usage: python fish_fin_coverage.py [--glb FILE ...]
"""
import argparse
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
from fish_topology_probe import (accessor, is_raw_sculpt, parse_glb,  # noqa: E402
                                 studio_glb_map)


def color0_files(path):
    """Normalized COLOR_0 arrays across all primitives of one GLB (or None)."""
    j, binbuf = parse_glb(path)
    cols = []
    for g in j.get('meshes', []):
        for p in g.get('primitives', []):
            ai = p.get('attributes', {}).get('COLOR_0')
            if ai is None:
                continue
            c = accessor(j, binbuf, ai)
            if c.shape[1] >= 1:
                cols.append(c[:, 0])
    if not cols:
        return None
    return np.concatenate(cols)


def fin_coverage(path):
    col = color0_files(path)
    if col is None:
        return None
    col = np.clip(col, 0.0, 1.0)
    n = len(col)
    fins = int((col > 0.5).sum())
    return {'verts': n, 'fins': fins, 'cov': fins / float(n),
            'rmin': float(col.min()), 'rmax': float(col.max())}


def uniform_wiring():
    """(declared, unwired) from injectFishShader's GLSL. LIVES IN fish-shader.js
    since the 2026-11-21 carve (64bb3a0, GLSL byte-identical move out of
    main.js); main.js stays the fallback so the probe keeps failing LOUDLY if
    the definition vanishes from both."""
    src = None
    for f in (('tools', 'webgl', 'fish-shader.js'), ('tools', 'webgl', 'main.js')):
        p = os.path.join(ROOT, *f)
        if os.path.exists(p) and 'function injectFishShader' in open(
                p, encoding='utf-8').read():
            src = open(p, encoding='utf-8').read()
            break
    if src is None:
        return None, None
    i0 = src.find('function injectFishShader')
    i1 = src.find('function fishMaterial')
    if i0 < 0 or i1 < 0:
        return None, None
    body = src[i0:i1]
    declared = set(re.findall(r'uniform\s+\w+\s+(\w+)\s*;', body))
    wired = set(re.findall(r'shader\.uniforms\.(\w+)\s*=', body))
    return declared, sorted(declared - wired)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', action='append', default=[],
                    help='extra explicit GLB file(s) to grade (demo exports)')
    a = ap.parse_args()
    studio = studio_glb_map()
    files = sorted(set(studio.values())) + list(a.glb)
    fails = 0
    print('fin coverage + uniform wiring | %d studio-mapped files' % len(files))
    for f in files:
        name = os.path.relpath(f, ROOT).replace('\\', '/')
        if not os.path.exists(f):
            print('  %-52s FAIL mapped GLB missing on disk' % name)
            fails += 1
            continue
        raw = is_raw_sculpt(f)
        r = fin_coverage(f)
        if raw and r is None:
            print('  %-52s RAW  (no COLOR_0; aFish synthesized by prepare())' % name)
            continue
        if r is None:
            print('  %-52s FAIL pipeline GLB without COLOR_0 - fin attribute cannot exist' % name)
            fails += 1
            continue
        tag = 'RAW ' if raw else 'PIPELINE'
        if r['fins'] == 0:
            print('  %-52s %s FAIL zero fin coverage: COLOR_0 red min=max=%.0f '
                  '(the RGB-skin alpha bug - detector never fired)' % (name, tag, r['rmax']))
            fails += 1
        elif r['cov'] > 0.5:
            print('  %-52s %s FAIL fin coverage %.0f%% > 50%% - constant flag, not anatomy'
                  % (name, tag, 100 * r['cov']))
            fails += 1
        else:
            print('  %-52s %s ok   fins %6d/%6d (%.2f%%) R %.3f..%.3f'
                  % (name, tag, r['fins'], r['verts'], 100 * r['cov'], r['rmin'], r['rmax']))
    declared, unwired = uniform_wiring()
    if declared is None:
        print('  WIRING: injectFishShader not found in main.js - FAIL')
        fails += 1
    elif unwired is None:
        print('  WIRING: could not parse main.js - FAIL')
        fails += 1
    elif unwired:
        print('  WIRING FAIL: declared but never connected: %s' % ', '.join(unwired))
        fails += 1
    else:
        print('  WIRING ok: all %d injected uniforms connected' % len(declared))
    print('\nfin-attribute gate:', 'OK' if fails == 0 else 'FAILED (%d)' % fails)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
