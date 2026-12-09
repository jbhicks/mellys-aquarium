#!/usr/bin/env python3
"""manifest_check.py - FISH-ART-01 slice 1: the gate over the asset manifest.

Enforces the story's acceptance sentence: "renaming or retiring an asset cannot
make a gate grade the wrong file". Measured checks, no new art law:
  C1 the manifest on disk is CURRENT (rebuilt from today's tables/bytes) -
     art or asset moved without a rebuild = FAIL (stale-manifest class)
  C2 every recorded file (sheets, live GLBs) exists with the recorded hash -
     rename/replace/retire = FAIL
  C3 3D-film/flat species resolve to a studio entry with a present GLB file
  C4 every film_registry 'current' round names a stem that is in the manifest
  C5 (BAKE-02) every *_webgl live-LOD in the manifest is the newest
     lod_provenance row and the on-disk bytes equal it (ledger law: rows are
     written when the bytes are produced)
Exit 0 = manifest is the truth; nonzero = every divergence is printed.

Usage:
  python tools/webgl/pilot/manifest_check.py
  python tools/webgl/pilot/manifest_check.py --selftest
"""
import copy
import json
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import manifest_build as MB  # noqa: E402


def _uncurated(section, src):
    rows = src.get(section)
    if not isinstance(rows, dict):
        return rows
    return {s: {k: v for k, v in row.items() if k != 'behavior'}
            if isinstance(row, dict) else row for s, row in rows.items()}


def c2_sheet_errors(fresh):
    """C2 only: every recorded sheet file exists with the recorded hash."""
    errs = []
    for stem, row in fresh['fish'].items():
        for tag, ent in row['sheets'].items():
            p = os.path.join(MB.ROOT, ent['file'])
            if not os.path.exists(p):
                errs.append('C2 %s sheet %s missing: %s' % (stem, tag, ent['file']))
            elif MB.sha(p) != ent['sha256']:
                errs.append('C2 %s sheet %s hash drift: %s' % (stem, tag, ent['file']))
    return errs


def collect_errors():
    errs = []
    if not os.path.exists(MB.OUT):
        return ['no manifest - run manifest_build.py'], {}
    on_disk = json.load(open(MB.OUT))
    fresh = MB.build()
    # C1: semantic equality (timestamps excluded). The per-fish `behavior` block
    # is curated manifest-owned data BAKE-05 half-2 will wire into the builder;
    # until then manifest_build rewrites cannot carry it, so it is exempted from
    # the staleness diff HERE and gate-convicted where it matters: C9 fails if
    # a rebuild dropped behaviour facts the shipped region still needs.
    # LAW FIX 2026-11-30 (V-38 promotion round): the exemption was applied to the
    # ON-DISK side only, so the moment a builder carried `behavior` forward the check
    # compared stripped disk vs unstripped fresh and cried STALE on a correct file.
    # Both sides are now stripped; C9 remains the conviction path for dropped facts.
    for key in ('fish', 'studio_only', 'runtime_special', 'visitors', 'creatures'):
        if _uncurated(key, on_disk) != _uncurated(key, fresh):
            diff = sorted(set(_uncurated(key, on_disk) or {}) ^ set(fresh.get(key, on_disk) or {})) or ['(content)']
            errs.append('C1 manifest section %r is STALE (rebuild): %s' % (key, diff))
    # C2 + C3 on the fresh build (it is the current truth if C1 passed)
    errs.extend(c2_sheet_errors(fresh))
    for stem, row in fresh['fish'].items():
        st = row.get('studio')
        if st and st.get('glb_live'):
            p = os.path.join(MB.ROOT, st['glb_live'].lstrip('/'))
            if st.get('glb_live_sha256') == 'FILE-MISSING':
                errs.append('C3 %s live GLB missing on disk: %s' % (stem, st['glb_live']))
            elif not os.path.exists(p):
                errs.append('C3 %s GLB path drift: %s' % (stem, st['glb_live']))
        if row['class'] in ('3d-film', 'flat-render-2d') and not st:
            errs.append('C3 %s class %s has no studio body' % (stem, row['class']))
    reg = json.load(open(os.path.join(HERE, 'film_registry.json')))['films']
    for fid, rec in reg.items():
        if rec.get('status') == 'current' and rec.get('species') \
                and rec['species'] not in fresh['fish']:
            errs.append('C4 registry round %r is current for stem %r not in the '
                        'manifest' % (fid, rec['species']))
    # C5 (BAKE-02): every *_webgl live-LOD the studio loads must be the newest
    # ledger row for that file, and the on-disk bytes must equal it. A promoted
    # LOD with no row is the achilles/uvfix class found 2026-11-19. Rows are
    # "written when the bytes are produced" (ledger law) - drift here means a
    # live-LOD byte promotion skipped the ledger.
    led = json.load(open(os.path.join(MB.ROOT, 'tools', 'webgl', 'lod_provenance.json')))
    for stem, row in fresh['fish'].items():
        st = row.get('studio') or {}
        live = st.get('glb_live') or ''
        if '_webgl' not in live:
            continue
        rows = [r for r in led['rows'] if r['out'].endswith(os.path.basename(live))]
        p = os.path.join(MB.ROOT, live.lstrip('/'))
        if not rows:
            errs.append('C5 %s live LOD %s has NO lod_provenance row' % (stem, live))
        elif os.path.exists(p) and MB.sha(p) != rows[-1]['out_sha256']:
            errs.append('C5 %s live LOD bytes != newest ledger row %s (stale row or '
                        'un-recorded promotion)' % (stem, rows[-1]['id']))
    # C6 (FISH-ART-01 slice 3): the generated runtime table must equal its own
    # regeneration from manifest + sheet bytes (emit exits nonzero on drift or
    # on a cell that contradicts the shipped PNG header).
    try:
        import manifest_emit as ME
        if os.path.exists(ME.OUT) and open(ME.OUT).read() != ME.emit_text():
            errs.append('C6 source/fish_art_table.brs stale vs manifest+sheet bytes '
                        '(run pilot/manifest_emit.py --write)')
    except SystemExit as e:
        errs.append('C6 emit refused: %s' % e)
    # C7 (FISH-MOVE-01 clause 3): the recorded turn contract must equal the
    # shipped turn-sheet bytes - frames x cell width vs the sheet's measured
    # width. Height is bound ONLY for v2 (the near-bucket region swap draws
    # turn2 cells at native swim-cell size - turn2_check G1); v1 cells were
    # baked at the studio12-era height (turn_bake.py continuity law) and may
    # lawfully differ for species re-cut since. A re-filmed sheet without a
    # manifest rebuild (the stale-contract class) fails here.
    for stem, row in fresh['fish'].items():
        cell = row.get('cell')
        for kind, pat in (('v1', 'turn_%s_r.png'), ('v2', 'turn2_%s_r.png')):
            ent = (row.get('turn') or {}).get(kind)
            p = os.path.join(MB.ROOT, 'images', 'fish', pat % stem)
            if ent is None or not os.path.exists(p):
                continue
            w, h = Image.open(p).size
            if cell is None or ent['cell'] != cell:
                errs.append('C7 %s %s contract cell %r != swim cell %r'
                            % (stem, kind, ent.get('cell'), cell))
            elif ent['frames'] * cell[0] != w:
                errs.append('C7 %s %s: %d frames x cell w %d != sheet width %d '
                            '(sheet moved without a manifest rebuild)'
                            % (stem, kind, ent['frames'], cell[0], w))
            elif kind == 'v2' and h != cell[1]:
                errs.append('C7 %s v2: sheet height %d != swim cell %d '
                            '(region-swap law, turn2_check G1)' % (stem, h, cell[1]))
    # C8 (BAKE-05 half-1): the in-file dims regions (swim.FRAME,
    # make_sheets.TARGET_W) must equal their regeneration from the manifest -
    # same emit-regeneration pattern as C6. Convicts per stem: value drift, a
    # stem in the region that is in NO manifest section, and a manifest fish
    # stem missing from FRAME or TARGET_W (the 12-key swim.FRAME drift class).
    import manifest_emit
    for path, block in manifest_emit.dims_regions().items():
        rel = os.path.relpath(path, MB.ROOT)
        cur = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        m = manifest_emit.GEN_PAT.search(cur)
        if m and m.group(0) == block:
            continue
        if not m:
            errs.append('C8 %s has NO generated dims region (run manifest_emit.py '
                        '--write)' % rel)
            continue
        pat = re.compile(r"^\s+'([a-z0-9_]+)':\s+(.+?),?\s*$", re.M)
        got = dict(pat.findall(m.group(0)))
        want = dict(pat.findall(block))
        for stem in sorted(set(want) | set(got)):
            if want.get(stem) != got.get(stem):
                errs.append('C8 %s %s: manifest says %s, tree says %s'
                            % (rel, stem, want.get(stem) or 'NOT-IN-MANIFEST',
                               got.get(stem) or 'MISSING'))
    # C9 (BAKE-05 half-2 behaviour pilot): same regeneration law as C6/C8 over
    # the behaviour region inside fishCatalog() - the region must equal its
    # regeneration from the manifest `behavior` facts; every recorded fact
    # (band included: gated before it is emitted) must equal the SHIPPED entry;
    # no key may appear twice in an entry; and behaviour keys the entry carries
    # from the schema (night/terr/bottom) must be recorded in the manifest.
    cat_p = os.path.relpath(manifest_emit.CATALOG, MB.ROOT)
    cat = open(manifest_emit.CATALOG, encoding='utf-8').read() \
        if os.path.exists(manifest_emit.CATALOG) else ''
    mc = re.compile(r'([a-z]+): (\[[^\]]*\]|"[^"]*"|[A-Za-z0-9.]+)')

    def c9val(s):
        s = s.strip()
        if s.startswith('['):
            return [float(x) for x in s[1:-1].split(',')]
        if s.startswith('"'):
            return s[1:-1]
        if s in ('true', 'false'):
            return s == 'true'
        return float(s)

    f0 = cat.find('function fishCatalog')
    f1 = cat.find('end function', f0)

    for stem, b in sorted(manifest_emit.behavior_facts(on_disk).items()):
        want = manifest_emit.behavior_entry(stem, b)
        pat = re.compile(re.escape(manifest_emit.BRS_GEN_BEGIN) +
                         r'\n\s*\{\s*name: "[^"]*", file: "' + re.escape(stem) +
                         r'".*?' + re.escape(manifest_emit.BRS_GEN_END) + r'\n', re.S)
        m = pat.search(cat)
        if not m:
            errs.append('C9 %s: NO generated behaviour region for %s (run '
                        'manifest_emit.py --write)' % (cat_p, stem))
        elif m.group(0) != want:
            errs.append('C9 %s behaviour region for %s stale vs manifest (run '
                        'manifest_emit.py --write)' % (cat_p, stem))
        elif not (0 <= f0 < m.start() and m.end() <= f1):
            errs.append('C9 %s behaviour region for %s is not inside '
                        'fishCatalog()' % (cat_p, stem))
    for stem, b in manifest_emit.behavior_facts(on_disk).items():
        em = re.search(r'\{\s*name: "[^"]*", file: "%s".*?\}' % re.escape(stem),
                       cat, re.S)
        if not em:
            errs.append('C9 %s: behaviour facts recorded but no fishCatalog() '
                        'entry found' % stem)
            continue
        keys = [k for k, _ in mc.findall(em.group(0))]
        dups = sorted({k for k in keys if keys.count(k) > 1})
        if dups:
            errs.append('C9 %s: duplicate keys %s in fishCatalog() entry'
                        % (stem, dups))
        entry = dict(mc.findall(em.group(0)))
        for k, v in sorted(b.items()):
            if k not in entry:
                errs.append('C9 %s: manifest behaviour %s=%r missing from the '
                            'shipped entry' % (stem, k, v))
                continue
            if isinstance(v, list):
                wantv = [float(x) for x in v]
            elif isinstance(v, bool) or isinstance(v, str):
                wantv = v
            else:
                wantv = float(v)
            if c9val(entry[k]) != wantv:
                errs.append('C9 %s: entry %s=%s != manifest behaviour %s'
                            % (stem, k, entry[k], v))
        for k in ('night', 'terr', 'bottom'):
            if k in entry and k not in b:
                errs.append('C9 %s: entry carries behaviour key %s that the '
                            'manifest does not record' % (stem, k))
    return errs, fresh


def selftest() -> int:
    """Live tip PASS; planted missing sheet path must convict C2."""
    errs, fresh = collect_errors()
    if errs:
        print('\n'.join(errs))
        print('SELFTEST FAIL: live tip manifest is not OK')
        return 1
    print('ok     live tip manifest (%d fish)' % len(fresh['fish']))

    planted = copy.deepcopy(fresh)
    stem = next(iter(planted['fish']))
    tag = next(iter(planted['fish'][stem]['sheets']))
    planted['fish'][stem]['sheets'][tag]['file'] = (
        'images/fish/__manifest_selftest_missing__.png'
    )
    forged = c2_sheet_errors(planted)
    if not forged:
        print('SELFTEST FAIL: planted missing sheet was not refused')
        return 1
    if not any('__manifest_selftest_missing__' in e for e in forged):
        print('SELFTEST FAIL: refusal did not name planted path')
        for e in forged:
            print(' -', e)
        return 1
    print('ok     refuse planted missing sheet (%s/%s)' % (stem, tag))
    print('manifest_check --selftest PASS')
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--selftest' in argv:
        return selftest()
    errs, fresh = collect_errors()
    if errs:
        print('\n'.join(errs))
        print('manifest check: %d FAIL' % len(errs))
        return 1
    print('manifest check: OK (%d fish, sheets+GLBs resolve, registry joins)'
          % len(fresh['fish']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
