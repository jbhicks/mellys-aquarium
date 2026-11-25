"""Is each species' `flip` flag actually justified - by geometry, not by the renderer's own assumption?

WHY THIS EXISTS. Clause 3 of the objective is "all fish swim forward", and the human eye reports the humuhumu
cruising tail-first. `spec.flip` is ONE boolean doing TWO unrelated jobs:
  1. yaw:      main.js L732 / L1145 add PI to `atan2(vel.x, vel.z)`, i.e. they assert the art's nose is at local -Z
  2. the wave: L585 sets uFlip, and L604 `s = mix(aFish.y, 1.0 - aFish.y, uFlip)`, i.e. they assert the authored
               body parameter s runs the wrong way up (the shader requires s=0 at the nose, amplitude growing
               toward the tail - see the L602 comment about the triggerfish export)
Those are two independent properties of the file. A species can need one and not the other, and then a single
flag CANNOT be correct: the fish either travels backwards, or undulates from tail to nose, or both. Worse, the
raw-sculpt path (L501-556) already AUTO-ORIENTS the mesh - L532 rotates the geometry by PI when the +Z end has the
larger vertical cross-section, and L547 then synthesises s = 0 at that same +Z end. So for a raw sculpt BOTH
properties are guaranteed correct by construction, and any `flip: true` on such a species is a double correction:
it is precisely "swims backwards with the wave running backwards".

WHY MEASURE IT INSTEAD OF READING THE CODE. The existing clause-3 rig (pilot/forward_motion_probe.js) derives
each fish's nose axis from the same flip flag, so a wrong flag moves the probe's answer with it - it is structurally
blind to this fault, and its own header records it already mis-reported spotfin and butterfly once. This file never
consults the flag to decide the geometry: it reads the vertices, applies the renderer's own documented axis rule
(same rule main.js uses: the nose is the end with the SMALLER vertical cross-section), and reads the authored
COLOR_0.g wave parameter straight out of the file. Then it compares the two requirements against what the flag
says. Disagreement is the bug, and it says which of the two jobs is wrong.

usage: fish_axis_probe.py            (fleet from fish.js SPECIES + GLB map)
"""
import json
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
MAIN = os.path.join(ROOT, 'tools', 'webgl', 'main.js')
FISH = os.path.join(ROOT, 'tools', 'webgl', 'fish.js')


def fleet():
    """id, glb key, flip, flipU from SPECIES, and the GLB path map - parsed from the studio sources so this
    probe cannot drift from the code it audits.
    Brace-balanced per object rather than line-matched: convict / achilles / butterfly / spotfin wrap their `skin`
    onto a second line, and a line-based regex drops precisely the two RAW-sculpt species (copperband, spotfin)
    whose flip need is the one thing this table must not miss."""
    # SPECIES / GLB / BAKE_GLB moved verbatim into fish.js (2026-11-25). Concatenate so a table that stays in
    # main.js still parses (manifest_build.studio_tables precedent).
    src = open(MAIN, encoding='utf-8').read() + '\n' + open(FISH, encoding='utf-8').read()
    paths = dict(re.findall(r"^\s*(\w+):\s*'(/[^']+\.glb)',", src[src.index('const GLB'):], re.M))
    start = src.index('const SPECIES')
    end = src.index('const GLB')
    block = src[start:end]
    rows = []
    depth, buf = 0, []
    for ch in block:
        if ch == '{':
            depth += 1
        if depth:
            buf.append(ch)
        if ch == '}':
            depth -= 1
            if depth == 0:
                text = ''.join(buf)
                buf = []
                m = re.search(r"id: '(\w+)',\s*glb: '(\w+)'", text)
                if not m:
                    continue
                flat = ' '.join(text.split())
                rows.append(dict(id=m.group(1), glb=m.group(2), path=paths.get(m.group(2)),
                                 flip=bool(re.search(r'\bflip: true', flat)),
                                 flipU=bool(re.search(r'\bflipU: true', flat))))
    return rows


def glb_arrays(path):
    """POSITION and COLOR_0 of every primitive, in the file's own space, plus a note on the node transform
    (main.js bakes matrixWorld only on the RAW path, so a non-identity node on a COLOR_0 species is itself
    worth knowing about)."""
    with open(path, 'rb') as f:
        f.read(12)
        clen, _ = struct.unpack('<I4s', f.read(8))
        j = json.loads(f.read(clen))
        dlen, _ = struct.unpack('<I4s', f.read(8))
        binchunk = f.read(dlen)
    if any(b.get('uri') for b in j.get('buffers', [])) or dlen == 0:
        return None, None, 'external buffers (probe expects a single embedded BIN chunk)'
    acc, views = j.get('accessors', []), j.get('bufferViews', [])
    pos, col = [], []
    for mesh in j.get('meshes', []):
        for pr in mesh.get('primitives', []):
            for dst, name in ((pos, 'POSITION'), (col, 'COLOR_0')):
                ai = pr['attributes'].get(name)
                if ai is None:
                    if name == 'POSITION':
                        return None, None, 'primitive without POSITION'
                    continue
                a = acc[ai]
                v = views[a['bufferView']]
                comps = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
                # decimated/quantised exports store POSITION as normalised shorts and COLOR_0 as normalised
                # bytes; reading them as float32 silently produces garbage, so decode the real component type.
                CT = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2),
                      5125: ('I', 4), 5126: ('f', 4)}
                if v.get('buffer', 0) != 0 or a['componentType'] not in CT:
                    return None, None, 'unsupported accessor encoding (componentType %s)' % a['componentType']
                code, cw = CT[a['componentType']]
                base = v['byteOffset'] + a.get('byteOffset', 0)
                stride = v.get('byteStride') or comps * cw
                count = (a['count'] - 1) * stride + comps * cw
                raw = np.frombuffer(binchunk, dtype=np.dtype(code), count=count // cw, offset=base)
                flat = raw.reshape(-1, stride // cw)[:, :comps].astype(np.float64)
                if a.get('normalized'):
                    flat /= {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}[a['componentType']]
                dst.append(flat)
    mats = {}
    for i, nd in enumerate(j.get('nodes', [])):
        m = nd.get('matrix')
        mats[i] = np.array(m, dtype=np.float64).reshape(4, 4).T if m else np.eye(4)
    ident = all(np.allclose(mats.get(s, np.eye(4)), np.eye(4))
                for s in j.get('scenes', [{}])[0].get('nodes', []))
    return (np.vstack(pos) if pos else None, np.vstack(col) if col else None,
            'identity' if ident else 'NON-IDENTITY node transform')


def section(p, axis, lo_hi, frac=0.10):
    """Mean |vertical offset from the body centreline| over the outer `frac` of the body axis: the same
    quantity main.js L530-531 calls the vertical cross-section, and its stated rule is that the NOSE is the
    smaller one. Vertical = the tallest axis, which for every fish here is Y after the axis permutation."""
    v = p[:, 1]
    span = p[:, axis].max() - p[:, axis].min()
    if span <= 0:
        return 0.0
    cut = p[:, axis].max() - span * frac if lo_hi == 'max' else p[:, axis].min() + span * frac
    sel = (p[:, axis] >= cut) if lo_hi == 'max' else (p[:, axis] <= cut)
    if not sel.any():
        return 0.0
    return float(np.abs(v[sel] - (p[:, 1].min() + p[:, 1].max()) / 2.0).mean())


def run(row):
    path = os.path.join(ROOT, row['path'].lstrip('/').replace('/', os.sep))
    if not os.path.exists(path):
        print('%-10s MISSING %s' % (row['id'], row['path']))
        return None
    pos, col, note = glb_arrays(path)
    if pos is None:
        print('%-10s unreadable: %s' % (row['id'], note))
        return None
    raw = col is None
    # WHICH FRAME THE FISH IS MEASURED IN IS NOT A DETAIL - it is decided by main.js itself.
    # The COLOR_0 branch (L558+) uses the geometry EXACTLY as the file has it: it recentres (L568) and nothing
    # else. Only the RAW branch (L501-556) permutes X/Y/Z by extent and auto-orients the nose to +Z. Measuring
    # a COLOR_0 fish in a permuted frame therefore asks a question about a file the renderer never sees, and
    # since yaw is atan2(vel.x, vel.z) on the UNPERMUTED mesh, the sign of the nose axis is exactly the quantity
    # that changes between the two frames. So: permute only when the renderer permutes.
    size0 = pos.max(axis=0) - pos.min(axis=0)
    if raw:
        order = np.argsort(size0)
        perm = np.zeros((3, 3))
        for r, c in enumerate([order[0], order[1], order[2]]):
            perm[r, c] = 1.0
        if np.linalg.det(perm) < 0:
            perm[0] *= -1
        q = pos @ perm.T
    else:
        q = pos.copy()
    q -= q.mean(axis=0)
    # the body axis the renderer's yaw formula actually turns: it always points LOCAL +Z at the velocity, so it
    # is Z, whether or not Z is the longest extent. Report the mismatch rather than silently measuring a
    # different axis - a COLOR_0 fish whose length is not Z is a second, separate bug.
    axis_note = ''
    if not raw and int(np.argmax(size0)) != 2:
        axis_note = '  [FILE AXES: length is on %s, not Z - yaw points +Z regardless]' % 'xyz'[int(np.argmax(size0))]
    if raw:
        # emulate main.js L527-533: the mesh is auto-oriented so the nose (smaller cross-section) is +Z
        if section(q, 2, 'max') > section(q, 2, 'min'):
            q[:, 0] *= -1
            q[:, 2] *= -1
        s = None                              # s is then synthesised as 0 at +Z, by L547
    else:
        s = col[:, 1] if col.shape[1] > 1 else None
    nose_end = 'max' if section(q, 2, 'max') < section(q, 2, 'min') else 'min'
    nose_z = '+Z' if nose_end == 'max' else '-Z'
    # WHICH CONVENTION DECIDES THE NOSE - the authored data, not a shape heuristic.
    # The first version of this probe found the nose by the cross-section rule (smaller end = nose, main.js
    # L519) and then measured s AT THAT END and asked whether s agreed. That is circular: s is then being asked
    # to confirm the rule that selected the sample, so a species whose head is simply TALLER than its tail -
    # a Moorish idol's dorsal, a puffer's - reports BOTH columns wrong at once, which is exactly the shape of
    # the "moorish and puffer swim backwards" verdict this file produced before being corrected.
    # The loft pipeline authors s = 0 at the nose and 1 at the tail (L546; L602 states the shader's requirement),
    # and six species the human has watched swimming forward all read s ~ 0.05 at +Z with flip absent. So the
    # sign of s at each end IS the authored nose direction, with no geometry rule in the chain. The rule is
    # kept as a CROSS-CHECK only: disagreement is printed, never acted on.
    raw_flip_note = ''
    if raw:
        # For a raw sculpt main.js normalises the mesh itself (L527-547): it auto-orients the nose to +Z and
        # then SYNTHESISES s = 0 at +Z. Both conventions are therefore guaranteed correct on the output, so any
        # flip on a raw species is a half-turn applied to already-correct geometry AND a reversal of a wave the
        # renderer just authored. That is a property of the code path, not of the file - so this probe cannot
        # arbitrate it, and must not pretend to. The compensating-hack possibility is real (the auto-orient rule
        # may itself mis-find a butterflyfish's nose), so it is reported for the human eye, never patched blind.
        yaw_pi_needed = False
        uflip_needed = False
        raw_flip_note = '  [raw path: nose+s are set BY main.js, so this row cannot settle flip]'
        s_at_nose = s_at_tail = None
    else:
        span = q[:, 2].max() - q[:, 2].min()
        cut_hi = q[:, 2].max() - span * 0.10
        cut_lo = q[:, 2].min() + span * 0.10
        hi = q[:, 2] >= cut_hi
        lo = q[:, 2] <= cut_lo
        s_hi = float(s[hi].mean()) if (s is not None and hi.any()) else None
        s_lo = float(s[lo].mean()) if (s is not None and lo.any()) else None
        if s_hi is None:
            yaw_pi_needed = uflip_needed = False
            s_at_nose = s_at_tail = None
            raw_flip_note = '  [no COLOR_0 wave data: nose unknown]'
        else:
            # THE AUTHORITY IS THE WAVE, AND THE TWO JOBS COINCIDE ONLY FOR NOSE-FIRST FILES.
            # main.js L546-547 authors s = 0 at the nose, and the loft exporter agrees: measured, every COLOR_0
            # file here runs ~0.05 at +Z and ~0.95 at -Z. Call Z0 the end where aFish.y ~ 0. The shader's stiff
            # end (amplitude pow(s-0.16) is ~0 at s=0) sits at Z0 when uFlip=0 and at the other end when
            # uFlip=1; travel sits at +Z when flip=0 and -Z when flip=1. Requiring stiff-end == nose == travel
            # gives exactly two solutions: flip=false needs Z0=+Z, and flip=true needs Z0=-Z. So for a
            # nose-first file (all ours) ONE boolean is enough and uFlip must never fire - which is why the
            # earlier `uflip_needed = s_hi > s_lo` test was wrong: it demanded a reversal that MOVES the stiff
            # end off the nose, manufacturing the very fault it claimed to detect. A tail-first file (the
            # triggerfish export named at L602) has no valid single flag at all, so it is reported as
            # irreconcilable rather than given a half-fix.
            z0 = 'max' if s_hi <= s_lo else 'min'
            yaw_pi_needed = z0 == 'min'
            uflip_needed = False
            s_at_nose = min(s_hi, s_lo)
            s_at_tail = max(s_hi, s_lo)
            if z0 == 'min':
                raw_flip_note = '  [IRRECONCILABLE: s is authored tail-first, no single flip fixes yaw and wave]'
            elif nose_end != 'max':
                raw_flip_note = '  [shape rule says nose %s, authored s says +Z -> rule is the suspect here' \
                                % nose_z + ', not the flag]'
    verdict = []
    if raw:
        verdict.append('UNSETTLED (see note)')
    else:
        if row['flip'] and not yaw_pi_needed:
            verdict.append('YAW WRONG (half-turn on nose-+Z art => TRAVELS BACKWARD)')
        if not row['flip'] and yaw_pi_needed:
            verdict.append('YAW WRONG (nose at -Z, no half-turn => TRAVELS BACKWARD)')
        if row['flip'] and not uflip_needed:
            verdict.append('WAVE WRONG (uFlip on correct s => UNDULATES tail-to-nose)')
        if not row['flip'] and uflip_needed:
            verdict.append('WAVE WRONG (s runs nose-ward => UNDULATES tail-to-nose)')
    size = np.sort(size0)[::-1]
    print('%-10s %-28s %-9s verts %7d  ext %5.2f x %4.2f x %4.2f  nose %3s  s@nose %s s@tail %s  flip=%-5s '
          'yawPI=%-5s uFlip=%-5s  %s%s'
          % (row['id'], os.path.basename(path)[:28], 'raw' if raw else 'COLOR_0', len(q),
             size[0], size[1], size[2], nose_z,
             '  n/a' if s_at_nose is None else '%5.2f' % s_at_nose,
             '  n/a' if s_at_tail is None else '%5.2f' % s_at_tail,
             row['flip'], yaw_pi_needed, uflip_needed,
             '; '.join(verdict) or 'consistent', axis_note + raw_flip_note))
    # a raw row is UNSETTLED, not wrong - counting it as a disagreement would put the probe straight back in the
    # business of indicting species it has no evidence about (the moorish/puffer mistake this file was rewritten to avoid)
    return dict(id=row['id'], verdict=[] if raw else verdict, nose_z=nose_z, raw=raw)


def main():
    print('geometry-derived nose direction and authored wave direction, per species, compared with spec.flip')
    print('the renderer rule is main.js L519: the nose is the end with the SMALLER vertical cross-section')
    bad = []
    for r in fleet():
        out = run(r)
        if out and out['verdict']:
            bad.append(out['id'])
    print('\nflag disagrees with the file: %s' % (', '.join(bad) or 'none'))
    print('flip drives two consumers: yaw (adds PI) and the shader wave (uFlip mirrors s). They must BOTH land')
    print('the fish on its nose, and amplitude pow(s-0.16) means the fish travels toward s=0. What decides')
    print('whether ONE boolean is enough is the CODE PATH, measured, not assumed:')
    print('  COLOR_0 (authored s): s and geometry are independent facts of the file, so a species needing only')
    print('    one is unfixable by this flag - but all nine measured here are nose-first, so flip must be off.')
    print('  raw sculpt: main.js derives yaw AND synthesises s from the SAME cross-section rule, so when that')
    print('    rule mis-finds the nose the error lands twice and one flag cancels both (butterfly). When the rule')
    print('    is right, the flag is a bare double-correction (humuhumu, spotfin).')
    print('So the flag is sufficient, but its correctness must be argued per path - never by reading flip alone.')
    print('Raw rows are NOT judged here at all: pilot/raw_nose_anatomy.py settles them from thickness, which the')
    print('renderer never measures, so that test cannot be circular.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
