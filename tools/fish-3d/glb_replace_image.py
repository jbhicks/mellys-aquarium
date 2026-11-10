"""Swap the PNG embedded in a fish GLB, and PROVE nothing else in the file moved.

WHY A HAND-WRITTEN SWAPPER (and not Blender, not pygltflib). The retone campaign (pilot/skin_retone_probe.js) named
a per-species gamma for raccoon and humuhumu, and the fix has to live in the runtime asset: the studio page and the
baked sheet are one system, and a skin PNG that only the next Blender export would read leaves the live tank showing
the old art. pygltflib/trimesh are not installed here, and a Blender re-export would re-bake geometry, UVs and
metadata that a dozen gates depend on, to change one texture. Meanwhile the container makes this safe: in both
assets the image bufferView is the LAST thing in the BIN, so replacing it cannot shift any other view's offset, and
every byte before it can be compared instead of trusted.

WHAT IT REFUSES TO DO: it aborts unless (a) the file is a 2-chunk GLB (JSON then BIN), (b) the image bufferView ends
the buffer, so no other view can move, (c) the extracted old PNG decodes and matches --expect-file byte-for-byte when
given (the provenance link between build/skins/*.png and what the runtime actually samples), and (d) the ONLY JSON
differences are the two lengths it is allowed to change. After writing, it re-reads the new file from disk and
repeats the comparison: every other bufferView byte-identical, and the embedded PNG equal to the file it was given.

usage: python glb_replace_image.py <in.glb> --png new.png [--out FILE] [--image 0]
                                  [--expect-file old.png] [--gamma 0.70]
"""
import argparse
import io
import json
import struct
import sys

import numpy as np
from PIL import Image

JSON_TYPE, BIN_TYPE = 0x4E4F534A, 0x004E4942


def read_glb(path):
    raw = open(path, 'rb').read()
    magic, ver, total = struct.unpack('<III', raw[:12])
    if magic != 0x46546C67:
        raise SystemExit('not a GLB (magic %08x)' % magic)
    chunks, pos = [], 12
    while pos < len(raw):
        clen, ctype = struct.unpack('<II', raw[pos:pos + 8])
        chunks.append((ctype, raw[pos + 8:pos + 8 + clen]))
        pos += 8 + clen
    if ver != 2 or len(chunks) != 2 or [c[0] for c in chunks] != [JSON_TYPE, BIN_TYPE]:
        raise SystemExit('expected GLB v2 with a JSON chunk then a BIN chunk, got v%d / %d chunks %s'
                         % (ver, len(chunks), [hex(c[0]) for c in chunks]))
    js = json.loads(chunks[0][1].decode('utf-8'))
    return raw, js, chunks[1][1], len(chunks[0][1])


def png_size(b):
    im = Image.open(io.BytesIO(b))
    return im.size, im.mode


def pad4(n):
    return (n + 3) & ~3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('--png', required=True, help='the PNG bytes to embed')
    ap.add_argument('--out', default=None, help='default: report only, nothing written')
    ap.add_argument('--image', type=int, default=0)
    ap.add_argument('--expect-file', default=None, help='file the embedded PNG must equal, byte for byte')
    ap.add_argument('--gamma', type=float, default=None, help='recorded in the report for the log')
    a = ap.parse_args()

    raw, js, bin_old, json_len = read_glb(a.glb)
    imgs = js.get('images') or []
    if not imgs:
        raise SystemExit('no images in %s - this asset has no skin texture to swap' % a.glb)
    img = imgs[a.image]
    bvi = img.get('bufferView')
    if bvi is None:
        raise SystemExit('image %d is a URI/sparse image, not an embedded bufferView' % a.image)
    view = js['bufferViews'][bvi]
    buf = js['buffers'][view.get('buffer', 0)]
    off, ln = view['byteOffset'], view['byteLength']
    print('%s  file %d B   BIN %d B   image %d view[%d] @%d len %d   buffer.byteLength %d'
          % (a.glb, len(raw), len(bin_old), a.image, bvi, off, ln, buf['byteLength']))
    if off + ln != buf['byteLength'] and pad4(off + ln) != len(bin_old):
        raise SystemExit('ABORT: image view does not end the buffer (ends %d of %d) - another view would shift'
                         % (off + ln, buf['byteLength']))

    old_png = bin_old[off:off + ln]
    print('  embedded PNG: %s' % (png_size(old_png),))
    if a.expect_file:
        want = open(a.expect_file, 'rb').read()
        if old_png != want:
            raise SystemExit('ABORT: embedded PNG != %s (%d B vs %d B) - the asset and the build tree disagree; '
                             'fix provenance before patching' % (a.expect_file, len(old_png), len(want)))
        print('  PROVENANCE OK: embedded PNG is byte-identical to %s' % a.expect_file)

    new_png = open(a.png, 'rb').read()
    print('  new PNG: %s  (%d B, %+.1f%%)' % (png_size(new_png), len(new_png), 100.0 * (len(new_png) / ln - 1.0)))
    # the swap is a texture change only - the geometry it is mapped onto must be the same mesh
    if png_size(new_png)[0] != png_size(old_png)[0]:
        print('  NOTE: size changed %s -> %s; UVs are normalised so this is legal, but it is a resample'
              % (png_size(old_png), png_size(new_png)))

    bin_new = bin_old[:off] + new_png
    bin_new += b'\x00' * (pad4(len(bin_new)) - len(bin_new))
    js_new = json.loads(json.dumps(js))                       # deep copy
    js_new['bufferViews'][bvi]['byteLength'] = len(new_png)
    js_new['buffers'][view.get('buffer', 0)]['byteLength'] = off + len(new_png)

    def diff(p, x, y, acc):
        if type(x) is not type(y):
            acc.append(p); return
        if isinstance(x, dict):
            for k in set(x) | set(y):
                if k not in x or k not in y or json.dumps(x[k], sort_keys=True) != json.dumps(y[k], sort_keys=True):
                    if isinstance(x.get(k), dict) and isinstance(y.get(k), dict):
                        diff(p + '/' + k, x[k], y[k], acc)
                    elif isinstance(x.get(k), list) and isinstance(y.get(k), list):
                        diff(p + '/' + k, x[k], y[k], acc)
                    else:
                        acc.append(p + '/' + k)
        elif isinstance(x, list):
            if len(x) != len(y):
                acc.append(p + '/#len'); return
            for i, (xi, yi) in enumerate(zip(x, y)):
                if json.dumps(xi, sort_keys=True) != json.dumps(yi, sort_keys=True):
                    if isinstance(xi, dict) and isinstance(yi, dict):
                        diff('%s/%d' % (p, i), xi, yi, acc)
                    elif isinstance(xi, list) and isinstance(yi, list):
                        diff('%s/%d' % (p, i), xi, yi, acc)
                    else:
                        acc.append('%s/%d' % (p, i))
        elif x != y:
            acc.append(p)

    d = []
    diff('', js, js_new, d)
    allowed = {'/bufferViews/%d/byteLength' % bvi, '/buffers/0/byteLength'}
    if set(d) - allowed:
        raise SystemExit('ABORT: JSON diff touches more than the two lengths: %s' % sorted(d))
    print('  JSON diff = %s (the only legal changes)' % sorted(d))

    json_bytes = json.dumps(js_new, separators=(',', ':')).encode('utf-8')
    json_bytes += b' ' * (pad4(len(json_bytes)) - len(json_bytes))
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(json_bytes) + 8 + len(bin_new))
    out += struct.pack('<II', len(json_bytes), JSON_TYPE) + json_bytes
    out += struct.pack('<II', len(bin_new), BIN_TYPE) + bin_new

    if not a.out:
        print('  no --out: nothing written (%d B would be)' % len(out))
        return 0
    open(a.out, 'wb').write(out)

    # ---- verify the FILE, not the buffer we meant to write
    raw2, js2, bin2, _ = read_glb(a.out)
    v2 = js2['bufferViews'][js2['images'][a.image]['bufferView']]
    if bin2[:off] != bin_old[:off]:
        raise SystemExit('ABORT after write: bytes before the image view changed')
    for i, v in enumerate(js['bufferViews']):
        if i == bvi:
            continue
        if bin_old[v['byteOffset']:v['byteOffset'] + v['byteLength']] != \
           bin2[v['byteOffset']:v['byteOffset'] + v['byteLength']]:
            raise SystemExit('ABORT after write: bufferView %d changed' % i)
    got = bin2[v2['byteOffset']:v2['byteOffset'] + v2['byteLength']]
    if got != new_png:
        raise SystemExit('ABORT after write: embedded PNG is not the file it was given')
    # COLOR_0 (the fin/s attribute every gate reads) and the position accessor are untouched by construction,
    # but "by construction" is what this tool exists to stop being: read their accessors and compare.
    acc_old = {k: (ac['bufferView'], ac.get('byteOffset', 0), ac['count'], ac['type'], ac['componentType'])
               for k, ac in enumerate(js['accessors'])}
    if acc_old != {k: (ac['bufferView'], ac.get('byteOffset', 0), ac['count'], ac['type'], ac['componentType'])
                   for k, ac in enumerate(js2['accessors'])}:
        raise SystemExit('ABORT after write: the accessor table changed')
    print('  VERIFIED: %d B, %d bufferViews identical, %d accessors unchanged, PNG equal'
          % (len(raw2), len(js['bufferViews']) - 1, len(js2['accessors'])))
    if a.gamma is not None:
        print('  gamma recorded for the log: %.2f' % a.gamma)
    return 0


if __name__ == '__main__':
    sys.exit(main())
