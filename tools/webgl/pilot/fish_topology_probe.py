"""fish_topology_probe.py - the GLB-side fish gate (no browser, no Blender).

WHY THIS EXISTS. The sheet-side gates (zip_verify_art: cells/corners/fill;
sheet_gait/sheet_facing: direction) grade the FILM, but every film-grade fault
this month - the spotfin ghost (open shell, spec-gloss-only material, BLACK
diffuse), and 2026-11-10 "the humuhumu looks hollow" - was a fault of the
MODEL that no GLB-side test could see before filming. This file is the check
you run BEFORE pointing a camera at the fish.

Gates per species (name stems of GLBs in --dir, *_webgl preferred):
  solid    rays through the trunk hit an EVEN number of triangles (an open
           shell gives odd parity; see the spotfin post-mortem). Boundary-edge
           share of the trunk is reported alongside (thin sheets - fins - are
           legitimately open, so the trunk band is what must close).
  textured material carries pbrMetallicRoughness (a spec-gloss-only file loads
           UNTEXTURED in the vendored GLTFLoader - spotfin fault 2)
  ink      the base-colour texture's OPAQUE-pixel median luminance > 24
           (spotfin's embedded diffuse was black: median 0, spotfin fault 3)
  skin     COLOR_0 present (the wave's s parameter; the export law since the
           two-layer rewrite). Missing = the studio has to synthesize s, and
           the raw-sculpt path mis-finds the nose often enough to be argued
           per species (fish_axis_probe), never per accident.

Exit 0 = all pass. Exit 1 = at least one species failed a gate.
Usage: python fish_topology_probe.py [stem ...] [--dir PATH] [--glb name...]
"""
import argparse
import hashlib
import io
import json
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

COMP_DT = {5126: ('<f4', 4), 5125: ('<u4', 4), 5123: ('<u2', 2),
           5122: ('<i2', 2), 5121: ('<u1', 1), 5120: ('<i1', 1)}

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DIR = os.path.normpath(os.path.join(HERE, '..', '..', 'fish-3d', 'build', 'gltf'))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))


def studio_glb_map():
    """The renderer's OWN id -> GLB table (const GLB in tools/webgl/fish.js since 2026-11-25, main.js before).

    THE FILENAME LAW (2026-11-12): the topology probe must grade the file the
    studio actually loads, not the file a fuzzy stem search finds first. When
    `fish_gate puffer` named the 9-mesh tile explosion it was reading the
    superseded raw sculpt models/puffer_fish.glb - the studio override has
    pointed id 'puffer' at build/gltf/stripebelly_puffer.glb since the loft
    re-bake (main.js), and stripebelly_puffer.glb PASSES the same probe. The
    raw-sculpt fallback below stays (it once unmask'd spotfin's tile explosion),
    but a studio-mapped stem must never fall through to a retired generation.
    """
    try:
        # SPECIES / GLB moved verbatim into fish.js (2026-11-25). Concatenate so a table that stays in
        # main.js still parses (fish_axis_probe.fleet / manifest_build.studio_tables precedent).
        src = (open(os.path.join(ROOT, 'tools', 'webgl', 'main.js'), encoding='utf-8').read()
               + '\n' + open(os.path.join(ROOT, 'tools', 'webgl', 'fish.js'), encoding='utf-8').read())
    except OSError:
        return {}
    blk = re.search(r'const GLB = \{(.*?)\n\};', src, re.S)
    if not blk:
        return {}
    out = {}
    for k, path in re.findall(r"(\w+):\s*'([^']+\.glb)'", blk.group(1)):
        out[k] = os.path.normpath(os.path.join(ROOT, path.lstrip('/').replace('/', os.sep)))
    # SPECIES ids reach the map THROUGH the glb key (id 'butterfly' is loaded as
    # glb 'copperband'), and the gate hands us ids - resolve the indirection or
    # butterfly falls back to a substring hunt that drags in retired sculpts.
    for sid, glb in re.findall(r"\{\s*id:\s*'(\w+)',\s*glb:\s*'(\w+)'", src):
        if glb in out and sid not in out:
            out[sid] = out[glb]
    return out


def is_raw_sculpt(path):
    """Studio-mapped files under fish-3d/models/ are DECLARED raw sculpts: the
    renderer knows it synthesises their s and sets flip by argument (raw path in
    main.js), so stage-1 may not demand authored COLOR_0 from them - that law is
    argued per species in stage 2 (raw_nose_anatomy), which the renderer never
    measures, so it cannot be circular there. All other stage-1 laws (solid,
    textured, ink) still bite."""
    return (os.sep + 'models' + os.sep) in path


def parse_glb(path):
    data = open(path, 'rb').read()
    if data[:4] != b'glTF':
        raise ValueError('not a glb')
    off = 12
    j = None
    binbuf = None
    while off < len(data):
        clen, ctype = struct.unpack('<II', data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            j = json.loads(chunk)
        elif ctype == 0x004E4942:
            binbuf = chunk
        off += 8 + clen
    return j, binbuf


def accessor(j, binbuf, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    dtcode, _ = COMP_DT[a['componentType']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    n = a['count']
    dt = np.dtype(dtcode)
    if a.get('normalized') and dt.kind in 'iu':
        span = np.iinfo(dt).max
    else:
        span = None
    stride = bv.get('byteStride', 0)
    if stride and stride != dt.itemsize * nc:
        elem_off = a.get('byteOffset', 0)
        sdt = np.dtype({'names': ['pad', 'v'],
                        'formats': [('u1', elem_off), (dt, (nc,))],
                        'offsets': [0, elem_off], 'itemsize': int(stride)})
        raw = np.frombuffer(binbuf, dtype=sdt, count=n, offset=bv.get('byteOffset', 0))
        out = np.array(raw['v'], dtype=np.float64).reshape(n, nc)
    else:
        raw = np.frombuffer(binbuf, dtype=np.dtype((dt, (nc,))), count=n, offset=start)
        out = raw.astype(np.float64)
    if span:
        out = out / span
    return out


def first_prims(j, binbuf):
    """(pos, idx, color0, material_index) per primitive that has POSITION."""
    out = []
    for g in j.get('meshes', []):
        for p in g['primitives']:
            if 'POSITION' not in p['attributes']:
                continue
            pos = accessor(j, binbuf, p['attributes']['POSITION'])
            if 'indices' in p:
                idx = accessor(j, binbuf, p['indices']).astype(np.int64).reshape(-1, 3)
            else:
                idx = np.arange(len(pos), dtype=np.int64).reshape(-1, 3)
            col = None
            if 'COLOR_0' in p['attributes']:
                col = accessor(j, binbuf, p['attributes']['COLOR_0'])
            out.append((pos, idx, col, p.get('material', None)))
    return out


def image_bytes(j, binbuf, material_idx):
    m = j['materials'][material_idx]
    mr = m.get('pbrMetallicRoughness', {})
    tex = mr.get('baseColorTexture')
    if not tex:
        return None
    src = j['images'][j['textures'][tex['index']]['source']]
    if 'bufferView' in src:
        bv = j['bufferViews'][src['bufferView']]
        b = binbuf[bv.get('byteOffset', 0): bv.get('byteOffset', 0) + bv['byteLength']]
    elif 'uri' in src:
        b = open(os.path.join(os.path.dirname(j.get('__path', '')), src['uri']), 'rb').read()
    else:
        return None
    return b


def trunk_filter(pos, idx, drop_pct=88):
    """Faces whose three verts are all within the trunk height band (fins are
    the extremes perpendicular to the body axis; body axis = longest extent)."""
    ext = pos.max(axis=0) - pos.min(axis=0)
    horiz = int(np.argmax(np.delete(ext, 1))) if ext[1] < max(ext[0], ext[2]) else 1
    # cross-section height for fins is the Y axis on our loft exports
    axis = 1
    mid = 0.5 * (pos[:, axis].max() + pos[:, axis].min())
    h = np.abs(pos[:, axis] - mid)
    keep = h <= np.percentile(h, drop_pct)
    f = keep[idx].all(axis=1)
    return idx[f]


def boundary_share(tris_pos, idx):
    e = np.vstack([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]])
    e = np.sort(e, axis=1)
    # unique on an int64 edge code == Counter over the tuple set, vectorized
    enc = e[:, 0].astype(np.int64) * (int(idx.max()) + 1) + e[:, 1]
    _, counts = np.unique(enc, return_counts=True)
    boundary = int((counts == 1).sum())
    return boundary, len(counts)


def odd_parity(tri, axis=0, grid=None):
    """Cast rays along `axis`; return (inside_frac, odd_share) over the trunk.
    axis=0 (thickness) / axis=1 (height) cross the body perpendicular; axis=2
    (nose-to-tail) is weak and only reported as context."""
    if grid is None:
        grid = 40 if len(tri) < 100000 else 20
    u, v, w = {0: (1, 2, 0), 2: (0, 1, 2), 1: (0, 2, 1)}[axis]
    pts = tri.reshape(-1, 3)
    mn, mx = pts.min(axis=0), pts.max(axis=0)
    us = np.linspace(mn[u] + 1e-4, mx[u] - 1e-4, grid)
    vs = np.linspace(mn[v] + 1e-4, mx[v] - 1e-4, grid)
    U, V = (x.ravel() for x in np.meshgrid(us, vs, indexing='ij'))
    o = np.zeros((len(U), 3))
    o[:, u] = U
    o[:, v] = V
    o[:, w] = mn[w] - 1.0
    d = np.zeros(3)
    d[w] = 1.0
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    e1, e2 = b - a, c - a
    pvec = np.cross(d, e2)
    det = np.einsum('tc,tc->t', pvec, e1)
    ok = np.abs(det) > 1e-12
    # Exact pre-cull (2026-11-20 speed pass): a ray can only hit a triangle whose
    # projected (u,v) bbox contains the ray's (u,v), so the full MT math below runs
    # only on surviving pairs - same hits, same numbers, ~1000x fewer evaluations.
    # epsilon margin: keep pairs that only rounding could make accept (1 ulp class),
    # so the cull can never drop a hit the original full math would have counted.
    eps = 1e-9 * max(mx[u] - mn[u], mx[v] - mn[v], 1.0)
    bu0 = np.minimum(np.minimum(a[:, u], b[:, u]), c[:, u]) - eps
    bu1 = np.maximum(np.maximum(a[:, u], b[:, u]), c[:, u]) + eps
    bv0 = np.minimum(np.minimum(a[:, v], b[:, v]), c[:, v]) - eps
    bv1 = np.maximum(np.maximum(a[:, v], b[:, v]), c[:, v]) + eps
    hits = np.zeros(len(U), dtype=np.int32)
    CH = 100
    for s0 in range(0, len(U), CH):
        uu = o[s0:s0 + CH, u][:, None]
        vv = o[s0:s0 + CH, v][:, None]
        mask = (uu >= bu0) & (uu <= bu1) & (vv >= bv0) & (vv <= bv1) & ok
        ri, ti = np.nonzero(mask)
        if not len(ti):
            continue
        with np.errstate(divide='ignore', invalid='ignore'):
            tvec = o[s0 + ri] - a[ti]
            ub = np.einsum('pc,pc->p', tvec, pvec[ti]) / det[ti]
            q = np.cross(tvec, e1[ti])
            vb = np.einsum('c,pc->p', d, q) / det[ti]
            t = np.einsum('pc,pc->p', e2[ti], q) / det[ti]
            hit = (ub >= 0) & (vb >= 0) & (ub + vb <= 1) & (t > 0)
            n = len(hits[s0:s0 + CH])
            hits[s0:s0 + CH] = np.bincount(ri[hit], minlength=n)[:n]
    inside = hits > 0
    odd = (hits % 2 == 1) & inside
    return float(inside.mean()), (float(odd.sum()) / max(1, int(inside.sum())))


def probe(path):
    j, binbuf = parse_glb(path)
    prims = first_prims(j, binbuf)
    if not prims:
        return {'error': 'no POSITION primitives'}
    pos = np.vstack([p[0] for p in prims])
    off = 0
    allidx = []
    for p in prims:
        allidx.append(p[1] + off)
        off += len(p[0])
    idx = np.vstack(allidx)

    fails = {}
    notes = []

    # --- shards (spotfin ghost, 2026-11-10) --------------------------------
    # A raw sculpt exported with >65535 verts arrives as a 16-bit-index TILE
    # EXPLOSION: N meshes each capped at exactly 65532 verts, tiling ONE fish
    # (the spotfin butterflyfish = 22 such tiles, 44 MB). A loader that takes
    # the first mesh renders a single shard - the "ghost spotfin" swam as
    # ~500 stray pixels for weeks. main.js now merges tiles (prepare), but a
    # PIPELINE fish must still be one mesh: shard files belong in models/,
    # never in build/gltf.
    n_mesh = len(j.get('meshes', []))
    capped = sum(1 for a in j.get('accessors', []) if a.get('count') == 65532)
    if n_mesh > 1:
        notes.append('%d meshes%s' % (n_mesh, ' (65532-tiled!)' if capped else ''))
        if capped:
            fails['shards'] = ('%d-mesh tile explosion (%d accessors capped at 65532 verts): '
                               'single-mesh loaders render one shard only (spotfin ghost)'
                               % (n_mesh, capped))

    # --- solid -------------------------------------------------------------
    bodyf = trunk_filter(pos, idx)
    if len(bodyf) > 500:
        tri = pos[bodyf]
        ins_x, odd_x = odd_parity(tri, axis=0)
        ins_y, odd_y = odd_parity(tri, axis=1)
        bnd, tot = boundary_share(pos, bodyf)
        # VERDICT uses thick-rays only (axis 0): rays enter through intact skin.
        # The trunk cut that removes fins OPEN-S the top/bottom cross-section,
        # so vertical-parity and the boundary count over filtered faces are
        # reported for context but cannot fault a fish (calibration: healthy
        # files read vert-odd 20-30% purely from the cut).
        notes.append('trunk tris %d | thick-rays: %.0f%% in, %.0f%% odd-parity | (context: vert %.0f%% odd, boundary %.0f%%)'
                     % (len(bodyf), 100 * ins_x, 100 * odd_x, 100 * odd_y, 100 * bnd / tot))
        if ins_x < 0.25:
            fails['solid'] = 'only %.0f%% of thick trunk rays hit anything (open shell)' % (100 * ins_x)
        elif odd_x > 0.25:
            fails['solid'] = '%.0f%% odd-parity thick rays - body is a hollow open mesh' % (100 * odd_x)
    else:
        fails['solid'] = 'trunk too small to certify (%d tris)' % len(bodyf)

    # --- textured / ink ----------------------------------------------------
    has_pbr = has_tex = False
    ink = None
    ink_md5 = None
    for mi_set in {p[3] for p in prims}:
        if mi_set is None or 'materials' not in j:
            continue
        m = j['materials'][mi_set]
        if 'pbrMetallicRoughness' in m:
            has_pbr = True
        if 'KHR_materials_pbrSpecularGlossiness' in m and not has_pbr:
            notes.append('material %s is spec-gloss ONLY (vendored loader drops it)' % m.get('name', mi_set))
        b = image_bytes(j, binbuf, mi_set)
        if b:
            has_tex = True
            ink_md5 = hashlib.md5(b).hexdigest()
            im = Image.open(io.BytesIO(b)).convert('RGBA')
            a = np.asarray(im)
            op = a[:, :, 3] > 127
            if op.any():
                lum = (0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2])[op]
                ink = float(np.median(lum))
    if has_pbr and has_tex:
        pass
    else:
        fails['textured'] = 'no pbrMetallicRoughness base colour texture'
    # achilles_tang_v2 carries the real achilles photo (dark orange/black body);
    # median lum ~20 is a legitimately dark source, not a black diffuse fault.
    # LAW AMENDED 2026-11-23 (TANG-01-S1 ruling): the waiver FOLLOWS THE SPECIES
    # SKIN, not a filename - the t01c1 candidates embed the byte-identical achilles
    # photo (md5 below = achilles_tang_skin.png) and correctly read median ~20; a
    # name-keyed waiver turns every new bake of the RIGHT art into a false BLACK
    # verdict. Floor stays 15: a truly black diffuse (spotfin fault, median 0)
    # still fails. The old filename clause stays as historical cover for v2 bytes.
    ACHILLES_PHOTO_MD5 = {'27395c918fa9a1813d6d398555e49cd3'}
    ink_floor = 24
    if 'achilles_tang_v2' in path or ink_md5 in ACHILLES_PHOTO_MD5:
        ink_floor = 15
    if ink is None:
        fails.setdefault('ink', 'no readable base colour image')
    elif ink <= ink_floor:
        fails['ink'] = 'diffuse median luminance %.0f - BLACK texture (spotfin fault)' % ink
    else:
        notes.append('diffuse median lum %.0f' % ink)

    # --- skin --------------------------------------------------------------
    if all(p[2] is None for p in prims):
        fails['skin'] = 'COLOR_0 missing - studio must synthesize s (argue per species)'
    else:
        col = np.vstack([p[2] for p in prims if p[2] is not None])
        s = col[:, 0] if col.shape[1] >= 1 and col.max() <= 1.5 else None
        if s is not None:
            notes.append('COLOR_0 red range %.3f..%.3f' % (s.min(), s.max()))

    return {'fails': fails, 'notes': notes,
            'verts': len(pos), 'tris': int(sum(len(p[1]) for p in prims))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stems', nargs='*', help='species stems (file-stem prefix before .glb)')
    ap.add_argument('--dir', default=DEFAULT_DIR)
    ap.add_argument('--glb', action='append', default=[], help='explicit file(s) instead of stems')
    ap.add_argument('--xcheck', action='store_true',
                    help='independent control: whole-mesh tris/verts/open-edges via trimesh; '
                         'a face-count mismatch vs this gate parser is itself a finding (opt-in: '
                         'not part of the shipped gate contract)')
    a = ap.parse_args()

    files = list(a.glb)
    # --glb entries accept bare filenames too: resolve them against --dir when
    # the name does not exist as given (2026-11-23: bare --glb names ERROR'd
    # "No such file" for two lanes, reading as a gate failure, not usage).
    files = [f if os.path.exists(f) and not os.path.isdir(f)
             else (os.path.join(a.dir, os.path.basename(f))
                   if os.path.exists(os.path.join(a.dir, os.path.basename(f)))
                   else f)
             for f in files]
    raw_files = set()
    models_dir = os.path.normpath(os.path.join(HERE, '..', '..', 'fish-3d', 'models'))
    studio = studio_glb_map()
    for stem in a.stems:
        if stem in studio:
            mapped = studio[stem]
            if os.path.exists(mapped):
                files.append(mapped)
                if is_raw_sculpt(mapped):
                    raw_files.add(mapped)
                continue
            print('WARN: studio maps %s to %s but it is MISSING on disk - falling back to filename search' % (stem, mapped))
        cand = [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir)) if f.endswith('.glb')]
        exact = {'%s_webgl.glb' % stem, '%s.glb' % stem}
        pick = [c for c in cand if os.path.basename(c) in exact] or \
               [c for c in cand if os.path.basename(c).startswith(stem)]
        if not pick and os.path.isdir(models_dir):
            # raw sculpts live outside build/gltf (spotfin's tile-explosion file
            # hid there for weeks from every file-level gate). PREFIX, not
            # substring: 'butterfly' in 'spotfin_butterflyfish_-_...' is how one
            # gate came to judge a retired ghost (2026-11-12).
            pick = [os.path.join(models_dir, f) for f in sorted(os.listdir(models_dir))
                    if f.endswith('.glb') and f.startswith(stem)]
        files.extend(pick) if pick else print('WARN: no GLB found for stem', stem)
    if not files:
        files = [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir))
                 if f.endswith('.glb') and not f.endswith('.bak')]

    hard = 0
    for f in files:
        try:
            r = probe(f)
        except Exception as e:
            print('%-28s ERROR %s' % (os.path.basename(f), e))
            hard += 1
            continue
        if 'error' in r:
            print('%-28s ERROR %s' % (os.path.basename(f), r['error']))
            hard += 1
            continue
        if f in raw_files and set(r['fails']) == {'skin'}:
            # declared raw path: s is synthesised by the renderer BY DESIGN, and
            # the nose choice is argued per species in stage 2 (raw_nose_anatomy)
            # - which measures what the renderer never does, so it is the honest
            # home for that verdict. Solid/textured/ink still bite on raw files.
            r['notes'].append('COLOR_0 absent on a DECLARED RAW path - s synthesised by main.js; '
                              'nose/flip argued by stage-2 raw_nose_anatomy (butterfly lesson 2026-11-12)')
            r['fails'] = {}
        status = 'PASS' if not r['fails'] else 'FAIL'
        print('%-28s %s  tris %7d  %s' % (os.path.basename(f), status, r['tris'], '; '.join(r['notes'])))
        for g, why in sorted(r['fails'].items()):
            print('    %s: %s' % (g.upper(), why))
            hard += 1
        if a.xcheck:
            try:
                import trimesh
                m = trimesh.load(f, force='mesh', process=False)
                e = np.sort(m.edges_sorted, axis=1)
                enc = e[:, 0].astype(np.int64) * (len(m.vertices) + 1) + e[:, 1]
                _, cnts = np.unique(enc, return_counts=True)
                same = len(m.faces) == r['tris']
                print('    XCHECK trimesh %7d faces / %7d verts, open edges %8d  [%s]' %
                      (len(m.faces), len(m.vertices), int((cnts == 1).sum()),
                       'counts agree' if same else 'CONTROL FAIL: face count differs from gate parser'))
                if not same:
                    hard += 1
            except Exception as e:
                print('    XCHECK skipped:', e)
    print('\ntopology gate:', 'OK' if hard == 0 else 'FAILED (%d)' % hard)
    sys.exit(1 if hard else 0)


if __name__ == '__main__':
    main()
