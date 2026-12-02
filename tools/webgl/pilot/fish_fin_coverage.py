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
Usage: python fish_fin_coverage.py [--glb FILE ...] [--selftest]
"""
import argparse
import json
import os
import re
import shutil
import struct
import sys
import tempfile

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


def grade_glb(path):
    """Grade one GLB against the coverage + raw-sculpt laws.

    Returns (ok: bool, status_tag: str, message: str, metrics: dict | None).
    """
    if not os.path.exists(path):
        return False, 'FAIL', 'mapped GLB missing on disk', None
    raw = is_raw_sculpt(path)
    r = fin_coverage(path)
    if raw and r is None:
        return True, 'RAW ', '(no COLOR_0; aFish synthesized by prepare())', None
    if r is None:
        return False, 'FAIL', 'pipeline GLB without COLOR_0 - fin attribute cannot exist', None
    tag = 'RAW ' if raw else 'PIPELINE'
    if r['fins'] == 0:
        return (False, tag + ' FAIL',
                'zero fin coverage: COLOR_0 red min=max=%.3f '
                '(the RGB-skin alpha bug - detector never fired)' % r['rmax'], r)
    if r['cov'] > 0.5:
        return (False, tag + ' FAIL',
                'fin coverage %.0f%% > 50%% - constant flag, not anatomy' % (100 * r['cov']), r)
    return (True, tag + ' ok  ',
            'fins %6d/%6d (%.2f%%) R %.3f..%.3f'
            % (r['fins'], r['verts'], 100 * r['cov'], r['rmin'], r['rmax']), r)


def _load_shader_source():
    for f in (('tools', 'webgl', 'fish-shader.js'), ('tools', 'webgl', 'main.js')):
        p = os.path.join(ROOT, *f)
        if os.path.exists(p):
            text = open(p, encoding='utf-8').read()
            if 'function injectFishShader' in text:
                return text
    return None


def uniform_wiring(src=None):
    """(declared, unwired) from injectFishShader's GLSL. LIVES IN fish-shader.js
    since the 2026-11-21 carve (64bb3a0, GLSL byte-identical move out of
    main.js); main.js stays the fallback so the probe keeps failing LOUDLY if
    the definition vanishes from both. Accepts optional `src` string for testing."""
    if src is None:
        src = _load_shader_source()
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


def _write_synthetic_glb(path, primitives):
    """Write a minimal valid glTF 2.0 binary (.glb) with given COLOR_0 primitives.

    Each item in `primitives` is either None (primitive without COLOR_0) or a dict:
      {'data': np.ndarray (N, C), 'componentType': int, 'type': 'VEC3'|'VEC4',
       'normalized': bool, 'stride': int (optional), 'elem_offset': int (optional)}
    """
    binbuf = bytearray()
    buffer_views = []
    accessors = []
    mesh_prims = []

    for spec in primitives:
        if spec is None:
            mesh_prims.append({'attributes': {}})
            continue
        arr = spec['data']
        n, nc = arr.shape
        stride = spec.get('stride', 0)
        elem_off = spec.get('elem_offset', 0)
        # 4-byte align bufferView start
        while len(binbuf) % 4:
            binbuf.append(0)
        bv_off = len(binbuf)
        if stride:
            row_bytes = arr.dtype.itemsize * nc
            assert elem_off + row_bytes <= stride
            chunk = bytearray(n * stride)
            for i in range(n):
                s = i * stride + elem_off
                chunk[s:s + row_bytes] = arr[i].tobytes()
            raw_bytes = bytes(chunk)
        else:
            raw_bytes = arr.tobytes()
        binbuf.extend(raw_bytes)
        bv = {'buffer': 0, 'byteOffset': bv_off, 'byteLength': len(raw_bytes)}
        if stride:
            bv['byteStride'] = stride
        bv_idx = len(buffer_views)
        buffer_views.append(bv)

        acc = {
            'bufferView': bv_idx,
            'componentType': spec['componentType'],
            'count': int(n),
            'type': spec['type'],
        }
        if elem_off:
            acc['byteOffset'] = elem_off
        if spec.get('normalized'):
            acc['normalized'] = True
        acc_idx = len(accessors)
        accessors.append(acc)
        mesh_prims.append({'attributes': {'COLOR_0': acc_idx}})

    while len(binbuf) % 4:
        binbuf.append(0)
    gltf = {
        'asset': {'version': '2.0'},
        'buffers': [{'byteLength': len(binbuf)}],
        'bufferViews': buffer_views,
        'accessors': accessors,
        'meshes': [{'primitives': mesh_prims}],
    }
    jbytes = json.dumps(gltf, separators=(',', ':')).encode('utf-8')
    while len(jbytes) % 4:
        jbytes += b' '
    total_len = 12 + 8 + len(jbytes) + 8 + len(binbuf)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total_len))
        f.write(struct.pack('<II', len(jbytes), 0x4E4F534A))
        f.write(jbytes)
        f.write(struct.pack('<II', len(binbuf), 0x004E4942))
        f.write(binbuf)


def selftest():
    """FISH-ART-02 selftest: positive + negative controls for normalized VEC3/VEC4
    COLOR_0 attributes (FLOAT, UNSIGNED_BYTE, UNSIGNED_SHORT, interleaved stride)
    and every injected uniform in injectFishShader."""
    fails = 0

    def check(label, cond, detail=''):
        nonlocal fails
        if not cond:
            fails += 1
        print('  %-52s %s%s' % (label, 'PASS' if cond else 'FAIL', ('  ' + detail) if detail else ''))

    print('fish_fin_coverage --selftest (FISH-ART-02)')
    tmp = tempfile.mkdtemp(prefix='fin_cov_selftest_')
    try:
        build_dir = os.path.join(tmp, 'build', 'gltf')
        models_dir = os.path.join(tmp, 'models')

        # --- Positive controls: VEC3 / VEC4 encodings + raw sculpt exception ---
        # 1. Float VEC3 (decimated webgl build, 3/10 = 30%)
        p_f3 = os.path.join(build_dir, 'pos_float_vec3.glb')
        d_f3 = np.zeros((10, 3), dtype='<f4')
        d_f3[:3, 0] = 1.0
        _write_synthetic_glb(p_f3, [{'data': d_f3, 'componentType': 5126, 'type': 'VEC3', 'normalized': False}])
        ok, _, msg, r = grade_glb(p_f3)
        check('pos float VEC3 (3/10 = 30%)', ok and r['fins'] == 3 and abs(r['cov'] - 0.30) < 1e-6, msg)

        # 2. Normalized UNSIGNED_BYTE VEC4 (loft export, 2/10 = 20%)
        p_u8v4 = os.path.join(build_dir, 'pos_u8_norm_vec4.glb')
        d_u8v4 = np.zeros((10, 4), dtype='<u1')
        d_u8v4[:2, 0] = 255
        d_u8v4[:, 3] = 255
        _write_synthetic_glb(p_u8v4, [{'data': d_u8v4, 'componentType': 5121, 'type': 'VEC4', 'normalized': True}])
        ok, _, msg, r = grade_glb(p_u8v4)
        check('pos norm u8 VEC4 (2/10 = 20%)', ok and r['fins'] == 2 and abs(r['rmax'] - 1.0) < 1e-6, msg)

        # 3. Normalized UNSIGNED_SHORT VEC4 (Blender glTF export, 3/8 = 37.5%)
        p_u16v4 = os.path.join(build_dir, 'pos_u16_norm_vec4.glb')
        d_u16v4 = np.zeros((8, 4), dtype='<u2')
        d_u16v4[:3, 0] = 65535
        d_u16v4[:, 3] = 65535
        _write_synthetic_glb(p_u16v4, [{'data': d_u16v4, 'componentType': 5123, 'type': 'VEC4', 'normalized': True}])
        ok, _, msg, r = grade_glb(p_u16v4)
        check('pos norm u16 VEC4 (3/8 = 37.5%)', ok and r['fins'] == 3 and abs(r['cov'] - 0.375) < 1e-6, msg)

        # 4. Normalized UNSIGNED_BYTE VEC3 with interleaved byteStride=12, byteOffset=4
        p_u8v3s = os.path.join(build_dir, 'pos_u8_norm_vec3_stride.glb')
        d_u8v3s = np.full((10, 3), 51, dtype='<u1')   # 51/255 = 0.200
        d_u8v3s[:2, 0] = 204                          # 204/255 = 0.800
        _write_synthetic_glb(p_u8v3s, [{
            'data': d_u8v3s, 'componentType': 5121, 'type': 'VEC3',
            'normalized': True, 'stride': 12, 'elem_offset': 4,
        }])
        ok, _, msg, r = grade_glb(p_u8v3s)
        check('pos norm u8 VEC3 interleaved stride (2/10)',
              ok and r['fins'] == 2 and abs(r['rmin'] - 0.2) < 1e-3 and abs(r['rmax'] - 0.8) < 1e-3, msg)

        # 5. Multi-primitive mix (Float VEC3 + Norm u8 VEC4 -> 3/10 = 30%)
        p_mix = os.path.join(build_dir, 'pos_multi_prim.glb')
        d_a = np.zeros((5, 3), dtype='<f4')
        d_a[:1, 0] = 1.0
        d_b = np.zeros((5, 4), dtype='<u1')
        d_b[:2, 0] = 255
        _write_synthetic_glb(p_mix, [
            {'data': d_a, 'componentType': 5126, 'type': 'VEC3', 'normalized': False},
            {'data': d_b, 'componentType': 5121, 'type': 'VEC4', 'normalized': True},
        ])
        ok, _, msg, r = grade_glb(p_mix)
        check('pos multi-prim float VEC3 + norm u8 VEC4', ok and r['verts'] == 10 and r['fins'] == 3, msg)

        # 6. Raw sculpt without COLOR_0 (reported RAW, not failed)
        p_raw = os.path.join(models_dir, 'raw_sculpt.glb')
        _write_synthetic_glb(p_raw, [None])
        ok, tag, msg, r = grade_glb(p_raw)
        check('pos raw sculpt exception (no COLOR_0)', ok and tag.strip() == 'RAW' and r is None, msg)

        # --- Negative controls: zero-fin, constant-flag, sub-threshold norm, missing COLOR_0 ---
        # N1a. Zero fin coverage (float VEC3)
        p_z3 = os.path.join(build_dir, 'neg_zero_f3.glb')
        _write_synthetic_glb(p_z3, [{'data': np.zeros((10, 3), dtype='<f4'), 'componentType': 5126, 'type': 'VEC3', 'normalized': False}])
        ok, _, msg, r = grade_glb(p_z3)
        check('neg zero-fin float VEC3 fails', (not ok) and r['fins'] == 0 and 'zero fin coverage' in msg, msg)

        # N1b. Zero fin coverage (normalized u8 VEC4)
        p_z4 = os.path.join(build_dir, 'neg_zero_u8v4.glb')
        _write_synthetic_glb(p_z4, [{'data': np.zeros((10, 4), dtype='<u1'), 'componentType': 5121, 'type': 'VEC4', 'normalized': True}])
        ok, _, msg, r = grade_glb(p_z4)
        check('neg zero-fin norm u8 VEC4 fails', (not ok) and r['fins'] == 0 and 'zero fin coverage' in msg, msg)

        # N2a. Constant/excessive fin flag (>50%, float VEC3 = 60%)
        p_c3 = os.path.join(build_dir, 'neg_const_f3.glb')
        d_c3 = np.zeros((10, 3), dtype='<f4')
        d_c3[:6, 0] = 1.0
        _write_synthetic_glb(p_c3, [{'data': d_c3, 'componentType': 5126, 'type': 'VEC3', 'normalized': False}])
        ok, _, msg, r = grade_glb(p_c3)
        check('neg >50% fin flag float VEC3 fails', (not ok) and r['cov'] > 0.5 and '> 50%' in msg, msg)

        # N2b. Constant/excessive fin flag (>50%, normalized u8 VEC4 = 80%)
        p_c4 = os.path.join(build_dir, 'neg_const_u8v4.glb')
        d_c4 = np.zeros((10, 4), dtype='<u1')
        d_c4[:8, 0] = 255
        _write_synthetic_glb(p_c4, [{'data': d_c4, 'componentType': 5121, 'type': 'VEC4', 'normalized': True}])
        ok, _, msg, r = grade_glb(p_c4)
        check('neg >50% fin flag norm u8 VEC4 fails', (not ok) and r['cov'] > 0.5 and '> 50%' in msg, msg)

        # N3a. Normalization active proof (u8 R=100 -> 0.392 <= 0.5 must NOT clip to 1.0)
        p_n8 = os.path.join(build_dir, 'neg_subthresh_u8v4.glb')
        d_n8 = np.zeros((10, 4), dtype='<u1')
        d_n8[:, 0] = 100
        _write_synthetic_glb(p_n8, [{'data': d_n8, 'componentType': 5121, 'type': 'VEC4', 'normalized': True}])
        ok, _, msg, r = grade_glb(p_n8)
        check('neg norm u8 R=100 (0.392<=0.5) not clipped',
              (not ok) and r['fins'] == 0 and abs(r['rmax'] - 100.0 / 255.0) < 1e-4, msg)

        # N3b. Normalization active proof (u16 R=20000 -> 0.305 <= 0.5 must NOT clip to 1.0)
        p_n16 = os.path.join(build_dir, 'neg_subthresh_u16v4.glb')
        d_n16 = np.zeros((8, 4), dtype='<u2')
        d_n16[:, 0] = 20000
        _write_synthetic_glb(p_n16, [{'data': d_n16, 'componentType': 5123, 'type': 'VEC4', 'normalized': True}])
        ok, _, msg, r = grade_glb(p_n16)
        check('neg norm u16 R=20000 (0.305<=0.5) not clipped',
              (not ok) and r['fins'] == 0 and abs(r['rmax'] - 20000.0 / 65535.0) < 1e-4, msg)

        # N4. Missing COLOR_0 on pipeline GLB
        p_no = os.path.join(build_dir, 'neg_no_color0.glb')
        _write_synthetic_glb(p_no, [None])
        ok, _, msg, r = grade_glb(p_no)
        check('neg pipeline GLB without COLOR_0 fails', (not ok) and r is None and 'without COLOR_0' in msg, msg)

        # --- Shader uniform wiring: live check + per-uniform negative controls ---
        src = _load_shader_source()
        declared, unwired = uniform_wiring(src)
        expected_core = {
            'uAmp', 'uBob', 'uCaustic', 'uFlip', 'uLen',
            'uNrmFix', 'uPhase', 'uPivot', 'uSpd', 'uTime', 'uTurnYaw',
        }
        check('pos live injectFishShader wiring (all uniforms)',
              declared is not None and expected_core.issubset(declared) and unwired == [],
              '%d declared (%s), %d unwired' % (
                  len(declared) if declared else 0,
                  ', '.join(sorted(declared)) if declared else 'NONE',
                  len(unwired) if unwired is not None else -1))

        if src is not None and declared:
            for u in sorted(declared):
                # Strip every `shader.uniforms.<u> = ...` assignment in-memory
                mutated = re.sub(r'shader\.uniforms\.' + re.escape(u) + r'\s*=',
                                 '// UNWIRED_' + u + ' =', src)
                dec_m, unw_m = uniform_wiring(mutated)
                check('neg unwired uniform %s caught' % u,
                      dec_m == declared and unw_m == [u],
                      'unwired=%s' % (unw_m,))

        dec_empty, unw_empty = uniform_wiring('// no injectFishShader here\n')
        check('neg missing injectFishShader fails loudly',
              dec_empty is None and unw_empty is None,
              'got (%r, %r)' % (dec_empty, unw_empty))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print('\nfish_fin_coverage selftest:', 'ALL PASS' if fails == 0 else 'FAILED (%d)' % fails)
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glb', action='append', default=[],
                    help='extra explicit GLB file(s) to grade (demo exports)')
    ap.add_argument('--selftest', action='store_true',
                    help='run positive + negative controls on normalized VEC3/VEC4 COLOR_0 and shader uniform wiring')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())

    studio = studio_glb_map()
    files = sorted(set(studio.values())) + list(a.glb)
    fails = 0
    print('fin coverage + uniform wiring | %d studio-mapped files' % len(files))
    for f in files:
        name = os.path.relpath(f, ROOT).replace('\\', '/')
        ok, tag, msg, _ = grade_glb(f)
        print('  %-52s %s %s' % (name, tag, msg))
        if not ok:
            fails += 1
    declared, unwired = uniform_wiring()
    if declared is None:
        print('  WIRING: injectFishShader not found in fish-shader.js/main.js - FAIL')
        fails += 1
    elif unwired is None:
        print('  WIRING: could not parse fish-shader.js/main.js - FAIL')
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
