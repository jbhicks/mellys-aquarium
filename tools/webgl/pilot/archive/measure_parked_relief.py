"""Quantify what the parked rock_09 displacement candidate actually did: relief on the height axis and flank
excursion on the footprint axes, per file unit and at world scale - and what relief FRACTION that implies.

WHY THIS EXISTS. displace_rock.py prices relief ANALYTICALLY (height-map span x instance scale) and ABORTs above
a 0.35 u hero budget; nobody had measured what a real baked candidate file moved per vertex. This instrument
answers two questions with bytes: (1) what is the true flank excursion, the quantity that threatens junction
gaps, since the analytic budget only prices the height axis; (2) what amplitude does the parked UNSAFE file
actually carry - the tool's own f=0.5 report said 0.007101 file-u applied (1.4202e-2 at f=1.0), so the measured
displacement names the parked file's real fraction instead of trusting its filename.

HOW VERTEX IDENTITY IS ESTABLISHED. The candidate is a x1 subdivision of the shipped mesh: originals survive,
edge midpoints are added. Identity needs the JOINT (position, uv) nearest neighbour, and both parts matter:
- position residual must stay under half an edge (median edge ~2.1e-3 file-u) or a match could be a midpoint;
- UV is the tie-breaker at TEXTURE SEAMS, where two shipped verts share one position: position-only matching
  pairs a copy with the wrong copy and reports a UV delta of O(0.5) - measured, and NOT evidence of remesh.
In joint space the same pairs come back with UV deltas at float round-trip scale, which is the proof that
subdivision preserved the originals seam-for-seam. The matched pair's position delta is then the displacement.

usage: measure_parked_relief.py [candidate.glb]   - default: the parked UNSAFE file; any baked candidate
                                                  (rock_09_disp_2k_*.glb) gets the same verdict.
"""
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
RK = os.path.join(ROOT, 'tools', 'webgl', 'assets', 'reef', 'rock_09')

BH = 0.0329      # shipped Y span = the instance scale law's denominator (scale = h / bh)
FADE_LO = 0.52   # displace_rock.py sand-line law: verts below this normalized height are frozen
AMP_FULL = 1.4202e-2  # file-unit displacement amplitude at RELIEF_FRACTION=1.0 (tool report, f0.5: 0.007101)


def read_glb(path):
    """(json, bin) for the single-JSON + single-BIN case we control end-to-end."""
    b = open(path, 'rb').read()
    assert b[:4] == b'glTF', path
    off, j, bin_ = 12, None, None
    while off + 8 <= len(b):
        ln, typ = struct.unpack_from('<II', b, off)
        off += 8
        data = b[off:off + ln]
        off += ln
        if typ == 0x4E4F534A:
            j = json.loads(data.decode('utf-8'))
        elif typ == 0x004E4942:
            bin_ = data
    return j, bin_


def read_gltf(path):
    """(json, bin) for the shipped .gltf + sibling .bin."""
    j = json.load(open(path, encoding='utf-8'))
    buf = j['buffers'][0]
    assert 'uri' in buf, 'embedded base64 not supported here'
    bin_ = open(os.path.join(os.path.dirname(path), buf['uri']), 'rb').read()
    return j, bin_


def acc_f32(j, bin_, idx):
    a = j['accessors'][idx]
    assert a['componentType'] == 5126 and a['type'] in ('VEC2', 'VEC3'), a
    bv = j['bufferViews'][a['bufferView']]
    assert bv.get('byteStride') in (None, 0), 'strided accessor'
    n = a['count'] * {'VEC2': 2, 'VEC3': 3}[a['type']]
    return np.frombuffer(bin_, np.float32, n, bv.get('byteOffset', 0)).reshape(a['count'], -1)


def acc_u16(j, bin_, idx):
    a = j['accessors'][idx]
    assert a['componentType'] == 5123 and a['type'] == 'SCALAR', a
    bv = j['bufferViews'][a['bufferView']]
    assert bv.get('byteStride') in (None, 0), 'strided accessor'
    return np.frombuffer(bin_, np.uint16, a['count'], bv.get('byteOffset', 0))


def mesh_arrays(path):
    """pos, uv, idx - ALL through the JSON accessors. bin offsets were hardcoded once (the old shipped file's
    layout) and that expired the day the shipped slot got promoted relief geometry."""
    j, bin_ = read_glb(path) if path.endswith('.glb') else read_gltf(path)
    p = j['meshes'][0]['primitives'][0]
    pos = acc_f32(j, bin_, p['attributes']['POSITION']).astype(np.float64)
    uv = acc_f32(j, bin_, p['attributes']['TEXCOORD_0']).astype(np.float64)
    idx = acc_u16(j, bin_, p['indices'])
    return pos, uv, idx


def nn_joint(pos0, uv0, pos1, uv1):
    """Chunked joint (position, uv) NN: returns position-part and uv-part residuals of the matched pairs."""
    key0 = np.concatenate([pos0, uv0], axis=1)
    key1 = np.concatenate([pos1, uv1], axis=1)
    g1 = (key1 ** 2).sum(1)
    idx = np.empty(len(pos0), int)
    dpos = np.empty(len(pos0))
    duv = np.empty(len(pos0))
    step = 1024
    for s in range(0, len(pos0), step):
        k = key0[s:s + step]
        d2 = (k * k).sum(1)[:, None] + g1[None, :] - 2.0 * (k @ key1.T)
        m = d2.argmin(1)
        idx[s:s + step] = m
        dp = pos1[m] - pos0[s:s + step]
        dv = uv1[m] - uv0[s:s + step]
        dpos[s:s + step] = np.linalg.norm(dp, axis=1)
        duv[s:s + step] = np.linalg.norm(dv, axis=1)
    return idx, dpos, duv


def main():
    cand = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RK, 'rock_09_disp_2k.UNSAFE-do-not-wire.glb')
    if not os.path.isabs(cand):
        cand = os.path.join(RK, cand)
    pos0, uv0, idx0 = mesh_arrays(os.path.join(RK, 'rock_09_2k.gltf'))
    pos1, uv1, _ = mesh_arrays(cand)
    tris0 = idx0.reshape(-1, 3)
    e = np.concatenate([pos0[tris0[:, 1]] - pos0[tris0[:, 0]], pos0[tris0[:, 2]] - pos0[tris0[:, 1]],
                        pos0[tris0[:, 0]] - pos0[tris0[:, 2]]])
    edge_med = np.median(np.linalg.norm(e, axis=1))
    print('shipped %d verts, %d tris, median edge %.2e   candidate %d verts' % (
        len(pos0), len(tris0), edge_med, len(pos1)))

    i1, dpos, duv = nn_joint(pos0, uv0, pos1, uv1)
    print('joint NN: position residual max %.2e (%.0f%% half-edge)   UV residual max %.2e' % (
        dpos.max(), 100 * dpos.max() / (0.5 * edge_med), duv.max()))
    if dpos.max() > 0.5 * edge_med or duv.max() > 1e-3:
        print('!! identity NOT established (match is a midpoint or a wrong seam copy) - verdict refused')
        return 1
    print('identity proven: every shipped vert (seam copies included) has a parked partner within displacement'
          ' distance and round-trip UV')

    disp = pos1[i1] - pos0
    horiz = np.hypot(disp[:, 0], disp[:, 2])
    vert = disp[:, 1]
    t = (pos0[:, 1] - pos0[:, 1].min()) / np.ptp(pos0[:, 1])
    band = t <= FADE_LO
    top = t >= 0.80
    hero = 4.8 / BH
    rubble = 0.55 / BH

    print('\nheight-axis (Y) disp: p2..p98 [%+.6f, %+.6f]  max|.| %.6f file-u' % (
        np.percentile(vert, 2), np.percentile(vert, 98), np.abs(vert).max()))
    print('   upper (t>=0.80, %d v): mean %+.6f  |.| p99 %.6f   band (t<=%.2f, %d v): max|.| %.9f (law: frozen ~0)'
          % (top.sum(), vert[top].mean(), np.percentile(np.abs(vert[top]), 99), FADE_LO, band.sum(),
             np.abs(vert[band]).max()))
    print('flank excursion (XZ): mean %.6f  p99 %.6f  max %.6f file-u' % (
        horiz.mean(), np.percentile(horiz, 99), horiz.max()))
    print('   -> hero (x%.0f): flank mean %.4f u  p99 %.4f u  max %.4f u | rubble (x%.0f): max %.4f u' % (
        hero, horiz.mean() * hero, np.percentile(horiz, 99) * hero, horiz.max() * hero, rubble, horiz.max() * rubble))

    relief = np.ptp(vert)
    print('\nrelief peak-to-valley %.6f file-u -> hero %.3f u   (AMP_FULL %.1e => implied fraction %.4f;'
          ' budget 0.35u => fraction cap ~%.3f)' % (
        relief, relief * hero, AMP_FULL, relief / AMP_FULL, 0.35 / (AMP_FULL * hero)))
    sp0 = np.ptp(pos0[:, [0, 2]], axis=0)
    sp1 = np.ptp(pos1[:, [0, 2]], axis=0)
    print('footprint span: shipped [%.6f, %.6f]  parked [%.6f, %.6f]  (growth = two-sided flank)' % (
        sp0[0], sp0[1], sp1[0], sp1[1]))
    y0, y1 = np.ptp(pos0[:, 1]), np.ptp(pos1[:, 1])
    print('height span: shipped %.6f  parked %.6f  (scale=h/bh law: %.3f%% growth)' % (y0, y1, 100 * (y1 / y0 - 1)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
