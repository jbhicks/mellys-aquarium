#!/usr/bin/env python3
"""frames_law_selftest.py - locks the ONE-COPY law for the swim cell count (V-38).

The F12 frame diet (VERIFY-38, promoted 2026-11-30) halved the sheets at an UNCHANGED
cell size, so `width // 24` did not raise, it just quietly returned half-cells: the same
arithmetic is valid on both byte sets. Eleven tools carried the literal and each one was
a separate silent-failure class (a legend of half-fish, a manifest half-cell, a RAM law
that double-counted, a turn bake at the wrong scale). `frames_law.py` is now the single
source, reading `fishFrames()` out of the shipped BrightScript.

These controls fail if anyone (including a future me) re-inlines the law, re-hard-codes
a cell count in the gate path, or points the shared module at something other than the
runtime. Run: python tools/webgl/pilot/frames_law_selftest.py
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frames_law  # noqa: E402

# Every gate/pipeline path that slices swim sheets. Adding a slicer? Put it here, or the
# selftest cannot see it and the law is unenforced for that file.
IMPORTERS = [
    'bake_contract.py', 'fish_bob_vs_propulsion.py', 'fish_fin_travel_probe.py',
    'fleet_legend_sheets.py', 'lib_manifest_build.py', 'manifest_build.py',
    'manifest_emit.py', 'pigment_gate.py', 'promote.py', 'ram_budget_audit.py',
    'sheet_facing_probe.py', 'sheet_holes_probe.py', 'turn2_bake.py', 'turn2_check.py',
    'zip_verify_art.py',
]

# The exact bug classes the diet exposed, as forbidden text on CODE lines of the gate
# path. `% 24 == 0 else 12` is the silent fallback; `// 24` is the half-cell divisor.
FORBIDDEN = (re.compile(r'%\s*24\s*==\s*0\s+else\s+12'), re.compile(r'//\s*24\b'))

bad = []


def ok(cond, name, detail=''):
    print('%-5s %s%s' % ('OK' if cond else 'FAIL', name, (' | ' + detail) if detail else ''))
    if not cond:
        bad.append(name)


def code_lines(path):
    """Source lines with comment text stripped (prose may lawfully describe the old law)."""
    out = []
    for line in open(path, encoding='utf-8'):
        out.append(line.split('#', 1)[0])
    return out


print('== A: the parser follows the FILE, not a constant ==')
with tempfile.TemporaryDirectory() as td:
    for n in (24, 12, 17, 1):
        p = os.path.join(td, 'cat%d.brs' % n)
        with open(p, 'w', encoding='utf-8') as f:
            f.write('function fishFrames() as integer\n    return %d\nend function\n' % n)
        got = frames_law.runtime_frames(p)
        ok(got == n, 'A: temp catalog return %d parsed' % n, 'got %s' % got)

print('\n== B: a catalog WITHOUT the law is fatal ==')
with tempfile.TemporaryDirectory() as td:
    p = os.path.join(td, 'silent.brs')
    with open(p, 'w', encoding='utf-8') as f:
        f.write('function fishFramesCount() as integer\nend function\n')
    try:
        frames_law.runtime_frames(p)
        ok(False, 'B: missing fishFrames() raises SystemExit', 'it returned silently')
    except SystemExit as e:
        ok('fishFrames' in str(e), 'B: missing fishFrames() raises SystemExit', str(e)[:56])

print('\n== C: the shipped runtime and the import-time constant agree ==')
live = frames_law.runtime_frames()
ok(isinstance(live, int) and live >= 1, 'C: runtime count is a positive int', str(live))
ok(live == frames_law.FISH_FRAMES, 'C: FISH_FRAMES equals a fresh read',
   'import-time %s' % frames_law.FISH_FRAMES)
ok(re.search(r'function fishFrames\(\) as integer.*?return \d+',
             open(frames_law.CATALOG, encoding='utf-8').read(), re.S) is not None,
   'C: the catalog it reads is the shipped one', os.path.relpath(frames_law.CATALOG, frames_law.ROOT))

print('\n== D: every swim-sheet slicer imports the shared law ==')
for name in IMPORTERS:
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        ok(False, 'D: %s present' % name, 'file missing')
        continue
    src = open(p, encoding='utf-8').read()
    ok('from frames_law import runtime_frames' in src,
       'D: %s imports frames_law' % name)

print('\n== E: nobody re-inlines the regex ==')
inliners = [n for n in ['frames_law.py'] + IMPORTERS
            if 'function fishFrames' in open(os.path.join(HERE, n), encoding='utf-8').read()]
ok(inliners == ['frames_law.py'], 'exactly one file holds the fishFrames() pattern',
   'found in: %s' % (inliners or 'NONE'))

print('\n== F: the half-cell literals are gone from the gate path ==')
for name in IMPORTERS:
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        continue
    hits = [(i + 1, ln.strip()[:58]) for i, ln in enumerate(code_lines(p))
            for rx in FORBIDDEN if rx.search(ln)]
    ok(not hits, 'F: %s free of literal-24 slicing' % name, str(hits[:2]) if hits else '')

print()
if bad:
    print('frames_law selftest: %d FAILURE(S) - %s' % (len(bad), ', '.join(bad)))
    sys.exit(1)
print('frames_law selftest: ALL CONTROLS PASSED')
