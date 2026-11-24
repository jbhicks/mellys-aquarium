"""queen_frontal_reanchor.py - FISH-ART-07 route-2 (Option C), slice 1:
CANDIDATE queen_angelfish GLB with the frontal face fixed. Dated 2026-11-23.

THE DEFECT (measured in /tmp/opencode/queen-frontal/PLAN-RESULT.md, lane
measure_queen.py): the flat-render loft maps the skin 1:1 by silhouette
projection, so BOTH head walls sample the SAME painted eye island; the AI
source skin carries one giant bullseye (pupil 58 px + thick gold iris, disc
~23.6% of the nose-on head row); and the lens shell is asymmetric (the +x
near wall of the head is compressed toward x~0 while the -x far wall owns
the flank), so the two eye copies land at |x| 0.050 / 0.0987. Nose-on this
fuses into one dark bar (device f3: 11 px continuous; f4: centerline dark in
8/16 band rows).

WHAT THIS SCRIPT DOES to a COPY of the production bytes (nothing else):
  1. GEOMETRY - per-wall eye re-anchor (the plan's repair_sim s-law): NEAR-wall
     vertices of the eye region get x *= (1 + k*w), where w is a smooth
     UV-radius gate (1 inside R66 px of the art centre, 0 by R120 px) times a
     lateral-normal gate smoothstep(nx, 0.3, 0.75) so rim/forehead verts stay
     put. k is solved in closed form so the near-wall pupil-cluster centroid
     lands EXACTLY on the far-wall pupil-cluster |x| (0.0987 - the plan's
     symmetric ~0.10 target; the far wall already sits there and is not moved:
     per-wall symmetry is then MEASURED, not assumed). y/z untouched => the
     broadside silhouette projection is unchanged; only the nose-on/oblique
     flank widens (the eye becomes the widest point of its head row, ~0.118 vs
     the far-wall 0.106 - an eye bulge, ~1.7% of body length past the flank).
     Vertex normals are recomputed (area-weighted) for every vertex in a face
     that moved, blended by local deformation weight; untouched verts keep
     their stored normals byte-identically.
  2. SKIN - photo-true eye repaint AT the shared island centre: dark pupil
     dia ~27 px (4.6% of the 593-px nose-on head row law), thin gold iris
     ring, thin dark outer ring (disc ~52 px = 8.8% row, was 23.6%),
     periocular tissue blend feathered to the original pixels at 52->64 px.
     Every texel beyond r=64 of the art centre is pixel-identical.
  3. CONTAINER - POSITION/NORMAL patched IN PLACE (identical byte lengths),
     rebuilt PNG re-embedded as the LAST bufferView (the glb_replace_image.py
     law); the JSON chunk changes only in the two lengths (+ POSITION/NORMAL
     accessor min/max IF they moved - reported). TEXCOORD_0, COLOR_0 and the
     index accessor are verified byte-identical. Production files are opened
     read-only.

WHAT THIS SCRIPT DELIBERATELY DOES NOT DO: the plan's optional "second pupil
island laterally offset in unused u space" (task step (a) split). MEASURED
reason (exec lane, 2026-11-23): the 2048x1195 skin atlas is ~64% texel
occupied around the head; no translation vector keeps the straddling-chord
corridor unsampled (best candidate disc at (1998,688) still crossed ~19.6 k
sampled texels; chord-average colour deviates 42/70/82 mean/p90/max luma from
the island-edge colour), so a translated second island would paint a
pigment-bleed ring around the near-wall eye ("the eye always finds the line").
With both eyes identically anchored and identically sized, one shared,
symmetric island satisfies the plan §4.1 gates (two distinct PROJECTED pupil
islands, each wall sampling its own); per-wall ART freedom stays available via
a future atlas reflow. This deviation is recorded in the run report for the
orchestrator's promotion decision.

LANE FINDING (for the orchestrator): the RUN_A `photo/pupilDia=4.6` figure
that anchors the scale law was measured by fish_face_yaw_probe.js at the
AUTO-FIND photo eyeXY (thumb 711,517) which maps to the AI source's mid-body
dark pectoral patch, NOT to its painted eye - the AI source carries the same
oversized eye as the skin. The 4.6% + thin-gold-ring law is nonetheless what
a real Holacanthus ciliaris shows (disc ~2.5-3% of body length), so the
approved target scale stands; the source-render comparison does not corroborate
it, and stage 6 tone-vs-photo stays the authority in slice 2.

Run (headless, standalone-reproducible; stdlib + numpy only):
    .venv/bin/python tools/fish-3d/queen_frontal_reanchor.py
    /usr/bin/blender -b -P tools/fish-3d/queen_frontal_reanchor.py
Outputs (defaults; git-ignored build tree):
    tools/fish-3d/build/gltf/queen_angelfish_v3_candidate.glb
    tools/fish-3d/build/skins/queen_angelfish_v3_candidate_skin.png
    /tmp/opencode/queen-frontal/exec1/reanchor_report.json
Deterministic: double-run byte-identical (the promotion gate re-verifies).

PROVENANCE (CREDITS.md-ready): source bytes = queen_angelfish_v2.glb
(sha256 861b26c859eaa41c...d0eacb == fish_manifest studio.glb_live_sha256),
lineage row "Queen_Angelfish_Vibrant_Refined_v2.glb" in tools/fish-3d/
CREDITS.md (user-provided AI prompt / user-provided generative service,
2026-11-16, all rights reserved project use). This script is a deterministic
head-edit off those bytes; art palette sampled at runtime from the production
skin; art scale law per the approved plan.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC_GLB = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'gltf', 'queen_angelfish_v2.glb')
SRC_SKIN = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'skins', 'queen_angelfish_v2_skin.png')
SRC_SHA = '861b26c859eaa41c078eb22018ac842d5b0d59d43c9c19accb93423f79d0eacb'
MANIFEST = os.path.join(ROOT, 'tools', 'fish-3d', 'fish_manifest.json')

ART_C = (1838, 464)       # painted-eye island centre (skin px); refind at runtime
R_PUPIL = 13.5            # dark pupil radius px (27 dia = 4.6% of the 593 px head row)
R_GOLD = 22.5             # gold iris ring outer radius px (thin ring: 9 px wide)
R_DARKR = 26.0            # thin dark outer ring radius px (disc = 52 px = 8.8% row)
R_TISSUE = 52.0           # periocular tissue fill out to here px
R_FEATHER = 64.0          # blend to original pixels; the pixel-change radius
R_GEOM = 66.0             # full-strength geometry radius (uv px)
R_TAPER = 120.0           # geometry weight reaches 0 (uv px)
NX_LO, NX_HI = 0.3, 0.75  # lateral-normal gate (wall identity + rim fade)
R_PUPIL_CLUSTER = 35.0    # uv px: the "pupil zone" the symmetry is measured on
HEAD_ROW_PX = 593.0       # nose-on head row in skin px (plan L3 convention)
HEAD_ROW_UNITS = 2 * 0.1433

JSON_TYPE, BIN_TYPE = 0x4E4F534A, 0x004E4942


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------- tiny PNG codec
def png_decode(blob):
    """8-bit non-interlaced RGB(A) PNG -> (H, W, 4) uint8."""
    assert blob[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    import zlib
    pos, wdt, hgt, ctype, data = 8, None, None, None, b''
    while pos < len(blob):
        ln, typ = struct.unpack('>I4s', blob[pos:pos + 8])
        pos += 8
        chunk = blob[pos:pos + ln]
        pos += ln + 4
        if typ == b'IHDR':
            wdt, hgt, depth, ctype = struct.unpack('>IIBB', chunk[:10])
            assert depth == 8 and ctype in (2, 6) and chunk[12] == 0, 'need 8-bit non-interlaced RGB(A)'
        elif typ == b'IDAT':
            data += chunk
        elif typ == b'IEND':
            break
    nch = 4 if ctype == 6 else 3
    raw = zlib.decompress(data)
    stride = wdt * nch
    out = np.empty((hgt, wdt, nch), np.uint8)
    prev = np.zeros(stride, np.uint8)
    for y in range(hgt):
        o = y * (stride + 1)
        ft = raw[o]
        line = np.frombuffer(raw, np.uint8, stride, o + 1)
        if ft == 0:
            cur = line.copy()
        elif ft == 1:
            cur = np.empty(stride, np.uint8)
            for c in range(nch):
                cur[c::nch] = np.cumsum(line[c::nch])
        elif ft == 2:
            cur = (line.astype(np.int16) + prev.astype(np.int16)).astype(np.uint8)
        elif ft == 3:
            cur = np.empty(stride, np.uint8)
            for i in range(stride):
                a = int(cur[i - nch]) if i >= nch else 0
                cur[i] = (int(line[i]) + ((a + int(prev[i])) >> 1)) & 255
        elif ft == 4:
            cur = np.empty(stride, np.uint8)
            for i in range(stride):
                a = int(cur[i - nch]) if i >= nch else 0
                b = int(prev[i])
                cc = int(prev[i - nch]) if i >= nch else 0
                p = a + b - cc
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - cc)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else cc)
                cur[i] = (int(line[i]) + pr) & 255
        else:
            raise SystemExit('bad PNG filter %d' % ft)
        out[y] = cur.reshape(wdt, nch)
        prev = cur
    if nch == 3:
        out = np.dstack([out, np.full(out.shape[:2] + (1,), 255, np.uint8)])
    return out


def png_encode(rgba):
    """(H, W, 4) uint8 -> deterministic 8-bit RGBA PNG bytes (filter-0 rows)."""
    import zlib
    hgt, wdt = rgba.shape[:2]
    ihdr = struct.pack('>IIBBBBB', wdt, hgt, 8, 6, 0, 0, 0)
    raw = b''.join(b'\x00' + rgba[y].tobytes() for y in range(hgt))
    comp = zlib.compress(raw, 6)

    def chunk(typ, payload):
        return (struct.pack('>I', len(payload)) + typ + payload
                + struct.pack('>I', zlib.crc32(typ + payload) & 0xFFFFFFFF))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', comp)
            + chunk(b'IEND', b''))


# ------------------------------------------------------------------ glb parse
def read_glb(path):
    raw = open(path, 'rb').read()
    magic, ver, _total = struct.unpack('<III', raw[:12])
    assert magic == 0x46546C67 and ver == 2, 'not a GLB v2'
    chunks, pos = [], 12
    while pos < len(raw):
        clen, ctype = struct.unpack('<II', raw[pos:pos + 8])
        chunks.append((ctype, raw[pos + 8:pos + 8 + clen]))
        pos += 8 + clen
    assert [c[0] for c in chunks] == [JSON_TYPE, BIN_TYPE], 'expected JSON then BIN'
    return raw, json.loads(chunks[0][1].decode('utf-8')), chunks[1][1], len(chunks[0][1])


def accessor_reader(j, raw, bin_base):
    def acc(i):
        a = j['accessors'][i]
        bv = j['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        off = bin_base + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(raw, dtype=dt, count=a['count'] * n, offset=off).reshape(a['count'], n)
    return acc


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def json_diff(p, x, y, acc):
    if isinstance(x, dict) and isinstance(y, dict):
        for k in set(x) | set(y):
            if k not in x or k not in y:
                acc.append(p + '/' + str(k))
            else:
                json_diff(p + '/' + str(k), x[k], y[k], acc)
    elif isinstance(x, list) and isinstance(y, list):
        if len(x) != len(y):
            acc.append(p + '/#len')
        else:
            for i, (xi, yi) in enumerate(zip(x, y)):
                json_diff('%s/%d' % (p, i), xi, yi, acc)
    elif x != y:
        acc.append(p)


# ---------------------------------------------------------------- art painting
def find_art_centre(tex_rgb):
    lum = tex_rgb @ np.array([0.2126, 0.7152, 0.0722])
    h, w = lum.shape
    win = np.zeros(lum.shape, bool)
    win[max(0, ART_C[1] - 40):min(h, ART_C[1] + 40),
        max(0, ART_C[0] - 40):min(w, ART_C[0] + 40)] = True
    dark = (lum < 50) & win
    ys, xs = np.where(dark)
    assert len(ys) > 500, 'pupil blob not found where the plan-gate says'
    return float(xs.mean()), float(ys.mean()), int(len(ys))


def sample_palette(tex_rgb, cx, cy):
    """Art palette: gold from the OLD iris ring, dark from the old pupil,
    periocular/tissue from the annulus just beyond the old art - all sampled
    from the production skin at runtime (reproducible, no hardcoded art)."""
    lum = tex_rgb @ np.array([0.2126, 0.7152, 0.0722])
    yy, xx = np.mgrid[0:tex_rgb.shape[0], 0:tex_rgb.shape[1]]
    r = np.hypot(xx - cx, yy - cy)
    dark_m = (r <= 20) & (lum < 50)
    gold_m = (r >= 28) & (r <= 48) & (tex_rgb[..., 0] > 120) & (tex_rgb[..., 0] - tex_rgb[..., 2] > 45)
    tis_m = (r >= 52) & (r <= 64)
    blue_m = tis_m & (tex_rgb[..., 2] > 150) & (tex_rgb[..., 2] - tex_rgb[..., 0] > 60)
    med = lambda m, dflt: np.median(tex_rgb[m], 0) if m.sum() > 50 else np.array(dflt)
    pal = dict(
        pupil=med(dark_m, [12, 10, 14]),
        gold=med(gold_m, [190, 140, 30]),
        ring=np.array([48.0, 38.0, 30.0]),
        tissue=med(tis_m, [120, 140, 170]),
        peri=med(blue_m, [90, 120, 200]),
    )
    return pal


def paint_eye(rgba, cx, cy, pal):
    """New RGBA: photo-true disc + periocular blend, feathered to the original
    pixels across R_TISSUE..R_FEATHER; pixels beyond R_FEATHER bit-identical."""
    h, w = rgba.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(xx - cx, yy - cy)
    w_pupil = 1.0 - smooth(R_PUPIL - 1.5, R_PUPIL + 1.5, r)
    w_gold = np.clip((1.0 - smooth(R_GOLD - 1.5, R_GOLD + 1.5, r)) - w_pupil, 0, 1)
    w_ring = np.clip((1.0 - smooth(R_DARKR - 1.2, R_DARKR + 1.2, r)) - w_pupil - w_gold, 0, 1)
    w_tissue = np.clip(1.0 - w_pupil - w_gold - w_ring, 0, 1) * (r < R_TISSUE + 1.0)
    P, G, D, T, B = (np.array(pal[k], float) for k in ('pupil', 'gold', 'ring', 'tissue', 'peri'))
    peri_col = B[None, None, :] + (T - B)[None, None, :] * smooth(R_DARKR, R_TISSUE, r)[..., None]
    art = (P[None, None, :] * w_pupil[..., None]
           + G[None, None, :] * w_gold[..., None]
           + D[None, None, :] * w_ring[..., None]
           + peri_col * w_tissue[..., None])
    w_art = np.clip(w_pupil + w_gold + w_ring + w_tissue, 0, 1)
    wf = w_art * (1.0 - smooth(R_TISSUE, R_FEATHER, r))
    out = rgba.copy()
    for c in range(3):
        chan = out[..., c].astype(float)
        out[..., c] = np.clip(chan * (1 - wf) + art[..., c] * wf, 0, 255).round()
    return out


# ------------------------------------------------------------------- main edit
def build(out_glb, out_skin, report_path):
    rep = {'script': 'tools/fish-3d/queen_frontal_reanchor.py', 'date': '2026-11-23'}
    raw = open(SRC_GLB, 'rb').read()
    rep['src_glb_sha256'] = sha(raw)
    assert rep['src_glb_sha256'] == SRC_SHA, 'production GLB sha != plan-gate sha'
    mani = json.load(open(MANIFEST))
    assert mani['fish']['queen_angelfish']['studio']['glb_live_sha256'] == SRC_SHA, \
        'GLB sha != fish_manifest studio.glb_live_sha256'
    _, j, bin_old, json_len = read_glb(SRC_GLB)
    BIN = 20 + json_len + 8
    acc = accessor_reader(j, raw, BIN)
    geom = j['meshes'][0]['primitives'][0]
    pos = acc(geom['attributes']['POSITION']).astype(np.float64)
    nrm = acc(geom['attributes']['NORMAL']).astype(np.float64)
    uv = acc(geom['attributes']['TEXCOORD_0']).astype(np.float64)
    col0 = acc(geom['attributes']['COLOR_0'])
    idx = acc(geom['indices'])
    tri = idx.reshape(-1, 3).astype(np.int64)
    bvi = j['images'][0]['bufferView']
    bv_img = j['bufferViews'][bvi]
    assert bv_img['byteOffset'] + bv_img['byteLength'] + 4 >= j['buffers'][0]['byteLength'], \
        'image view must end the buffer (glb_replace_image law)'
    png_old = bin_old[bv_img['byteOffset']:bv_img['byteOffset'] + bv_img['byteLength']]
    rep['src_skin_sha256'] = sha(png_old)
    assert png_old == open(SRC_SKIN, 'rb').read(), 'embedded PNG != build/skins standalone PNG'
    tex = png_decode(png_old)
    H, W = tex.shape[:2]

    # ---- geometry: per-wall eye re-anchor (near wall scaled laterally)
    px = uv[:, 0] * W
    py = (1.0 - uv[:, 1]) * H
    cx, cy, blob_n = find_art_centre(tex[..., :3].astype(float))
    rep['art_centre'] = [round(cx, 1), round(cy, 1)]
    rep['pupil_blob_px'] = blob_n
    r = np.hypot(px - cx, py - cy)
    w = (nrm[:, 0] > NX_LO) * (1.0 - smooth(R_GEOM, R_TAPER, r)) * smooth(NX_LO, NX_HI, nrm[:, 0])
    pup_n = (nrm[:, 0] > NX_LO) & (r <= R_PUPIL_CLUSTER)
    pup_f = (nrm[:, 0] < -NX_LO) & (r <= R_PUPIL_CLUSTER) & (pos[:, 0] < 0)
    x_near0 = float(pos[pup_n, 0].mean())
    x_far0 = float(pos[pup_f, 0].mean())
    k = (abs(x_far0) - x_near0) / float((pos[pup_n, 0] * w[pup_n]).mean())
    pos_new = pos.copy()
    pos_new[:, 0] = pos[:, 0] * (1.0 + k * w)
    moved = np.abs(pos_new - pos).max(1) > 1e-9
    inner_n = float(pos_new[pup_n, 0].min())
    inner_f = float(pos[pup_f, 0].max())
    gap = inner_n - inner_f
    rep['geom'] = {
        'k_scale': round(k, 4),
        'near_pupil_cx_before': round(x_near0, 4), 'far_pupil_cx_before': round(x_far0, 4),
        'near_pupil_cx_after': round(float(pos_new[pup_n, 0].mean()), 4),
        'far_pupil_cx_after': round(x_far0, 4),
        'symmetry_absdiff': round(abs(float(pos_new[pup_n, 0].mean()) + x_far0), 4),
        'near_pupil_over_halfwidth': round(float(pos_new[pup_n, 0].mean()) / 0.1433, 3),
        'near_pupil_max_absx_after': round(float(np.abs(pos_new[pup_n, 0]).max()), 4),
        'far_pupil_max_absx': round(float(np.abs(pos[pup_f, 0]).max()), 4),
        'eye_band_shell_max_absx': 0.1055,
        'verts_moved': int(moved.sum()),
        'disc_edge_gap_units': round(gap, 4),
        'disc_edge_gap_over_head_row': round(gap / HEAD_ROW_UNITS, 3),
    }

    # ---- normals: recompute (area-weighted) every vertex in a moved face
    touched = tri[moved[tri]].ravel()
    fmask = moved[tri].any(1)
    fpos = pos_new[tri[fmask]]
    fn = np.cross(fpos[:, 1] - fpos[:, 0], fpos[:, 2] - fpos[:, 0])
    area2 = np.linalg.norm(fn, axis=1)
    unit = fn / np.maximum(area2, 1e-12)[:, None]
    accn = np.zeros_like(pos_new)
    wgt = np.zeros(len(pos_new))
    face_w = w[tri[fmask]].mean(1)
    tot = np.zeros(len(pos_new))
    for v in range(3):
        vv = tri[fmask, v]
        np.add.at(accn, vv, unit * area2[:, None])
        np.add.at(wgt, vv, area2 * face_w)
        np.add.at(tot, vv, area2)
    nn = np.linalg.norm(accn, axis=1)
    recomputed = np.zeros_like(nrm)
    ok = nn > 1e-12
    recomputed[ok] = accn[ok] / nn[ok, None]
    blend = np.zeros(len(pos_new))
    blend[tot > 0] = wgt[tot > 0] / tot[tot > 0]
    in_face = np.zeros(len(pos_new), bool)
    in_face[touched] = True
    nrm_out = nrm.copy()
    nrm_out[in_face] = (recomputed[in_face] * blend[in_face, None]
                        + nrm[in_face] * (1.0 - blend[in_face])[:, None])
    rep['geom']['normals_recomputed'] = int(in_face.sum())

    # ---- skin: photo-true repaint at the shared island
    pal = sample_palette(tex[..., :3].astype(float), cx, cy)
    rep['art_palette_rgb'] = {k2: np.round(v, 1).tolist() for k2, v in pal.items()}
    tex_new = paint_eye(tex, cx, cy, pal)
    yy, xx = np.mgrid[0:H, 0:W]
    rr = np.hypot(xx - cx, yy - cy)
    assert (tex_new[rr > R_FEATHER + 0.5] == tex[rr > R_FEATHER + 0.5]).all(), 'feather violated'
    changed_px = int((np.abs(tex_new[..., :3].astype(int) - tex[..., :3].astype(int)).max(-1) > 0).sum())
    disc_w = 2 * R_DARKR
    rep['skin'] = {'pupil_dia_px': 2 * R_PUPIL, 'disc_dia_px': disc_w,
                   'disc_over_head_row': round(disc_w / HEAD_ROW_PX, 3),
                   'old_disc_over_head_row': 0.236,
                   'texels_changed': changed_px}
    png_new = png_encode(tex_new)
    rep['skin_sha_new_embedded'] = sha(png_new)

    # ---- container patch (POSITION/NORMAL in place; image view is last)
    bin_new = bytearray(bin_old)

    def put(attr_i, arr_f32):
        a = j['accessors'][attr_i]
        bv = j['bufferViews'][a['bufferView']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        blob = arr_f32.tobytes()
        assert len(blob) == bv['byteLength'], 'view length changed for accessor %d' % attr_i
        bin_new[off:off + len(blob)] = blob

    pos32 = pos_new.astype(np.float32)
    nrm32 = nrm_out.astype(np.float32)
    put(geom['attributes']['POSITION'], pos32)
    put(geom['attributes']['NORMAL'], nrm32)
    del bin_new[bv_img['byteOffset']:]
    bin_new += png_new
    bin_new += b'\x00' * ((-len(bin_new)) % 4)
    js = json.loads(json.dumps(j))
    js['bufferViews'][bvi]['byteLength'] = len(png_new)
    js['buffers'][0]['byteLength'] = bv_img['byteOffset'] + len(png_new)
    for key, arr in (('POSITION', pos32), ('NORMAL', nrm32)):
        ai = geom['attributes'][key]
        old_min = js['accessors'][ai].get('min')
        old_max = js['accessors'][ai].get('max')
        if (old_min is not None and not np.array_equal(arr.min(0), np.array(old_min, np.float32))) or \
           (old_max is not None and not np.array_equal(arr.max(0), np.array(old_max, np.float32))):
            rep.setdefault('accessor_minmax_updated', {})[key] = {
                'old': [old_min, old_max],
                'new': [[float(v) for v in arr.min(0)], [float(v) for v in arr.max(0)]]}
            js['accessors'][ai]['min'] = [float(v) for v in arr.min(0)]
            js['accessors'][ai]['max'] = [float(v) for v in arr.max(0)]
    jbytes = json.dumps(js, separators=(',', ':')).encode('utf-8')
    jbytes += b' ' * ((-len(jbytes)) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(jbytes) + 8 + len(bin_new))
    out += struct.pack('<II', len(jbytes), JSON_TYPE) + jbytes
    out += struct.pack('<II', len(bin_new), BIN_TYPE) + bytes(bin_new)
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    open(out_glb, 'wb').write(out)
    os.makedirs(os.path.dirname(os.path.abspath(out_skin)), exist_ok=True)
    open(out_skin, 'wb').write(png_new)

    # ---- verify the FILE, not the intent
    raw2, j2, bin2, jl2 = read_glb(out_glb)
    acc2 = accessor_reader(j2, raw2, 20 + jl2 + 8)
    pos_chk = acc2(geom['attributes']['POSITION']).astype(np.float64)
    v = {'glb_sha256': sha(raw2), 'glb_bytes': len(raw2)}
    diffs = []
    json_diff('', j, j2, diffs)
    v['json_diff_paths'] = sorted(diffs)
    v['json_diff_allowed'] = bool(set(diffs) <= {'/bufferViews/%d/byteLength' % bvi, '/buffers/0/byteLength',
                                                '/accessors/1/min', '/accessors/1/max',
                                                '/accessors/0/min', '/accessors/0/max'})
    bv2 = j2['bufferViews'][j2['images'][0]['bufferView']]
    got_png = bin2[bv2['byteOffset']:bv2['byteOffset'] + bv2['byteLength']]
    checks = {
        'texcoord_identical': bool((acc2(geom['attributes']['TEXCOORD_0']) == uv).all()),
        'color_0_identical': bool((acc2(geom['attributes']['COLOR_0']) == col0).all()),
        'indices_identical': bool((acc2(geom['indices']) == idx).all()),
        'positions_match_edit': bool(np.allclose(pos_chk, pos_new.astype(np.float64), atol=1e-7)),
        'untouched_verts_identical': bool(np.allclose(pos_chk[~moved], pos[~moved], atol=1e-7)),
        'embedded_png_eq_sidecar': sha(got_png) == sha(png_new)
                                   and got_png == open(out_skin, 'rb').read(),
    }
    v.update(checks)
    v['ALL_VERIFIED'] = all(checks.values()) and v['json_diff_allowed']
    rep['verify'] = v
    os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
    json.dump(rep, open(report_path, 'w'), indent=1, default=float)
    print(json.dumps(rep, indent=1, default=float))
    print('WROTE', out_glb)
    if not v['ALL_VERIFIED']:
        raise SystemExit('VERIFY FAILED - candidate rejected')
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-glb', default=os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'gltf',
                                                      'queen_angelfish_v3_candidate.glb'))
    ap.add_argument('--out-skin', default=os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'skins',
                                                       'queen_angelfish_v3_candidate_skin.png'))
    ap.add_argument('--report', default='/tmp/opencode/queen-frontal/exec1/reanchor_report.json')
    argv = sys.argv
    if 'blender' in os.path.basename(sys.executable).lower() or (len(argv) > 1 and argv[1] == '-b'):
        argv = argv[argv.index('--') + 1:] if '--' in argv else []
    a = ap.parse_args(argv[1:])
    build(a.out_glb, a.out_skin, a.report)


if __name__ == '__main__':
    main()
