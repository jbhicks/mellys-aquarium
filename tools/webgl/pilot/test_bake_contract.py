# test_bake_contract.py - the STALE-REPORT cell law with its founding fault as
# the negative control (stage 3d, v0.25.25 round). The stale rows are MEASURED
# history: pilot/REPORT.json carried turn-cell rows 100x68 / 110x74 for the tang
# family while the promoted sheets are 100x71 / 110x79 (found 2026-11-14 during
# the PART A reproducibility proof - a turn bake consuming them regenerates the
# stale cell silently). Laws:
#   1. a row whose cell disagrees with the promoted geometry raises SystemExit(2);
#   2. an agreeing row passes;
#   3. a DECLARED divergence (pre-promotion candidate cell) passes and returns the
#      note that belongs in provenance;
#   4. expected_cell divides by the RUNTIME frame law fishFrames(), refuses a width
#      that is not a whole number of runtime cells, and takes an explicit `frames`
#      only for judging HISTORICAL byte sets.
# REVISED 2026-11-30 (V-38 frame diet). The old law 4 read "divides 12f legacy sheets
# by 12 and 24f sheets by 24" and its comment declared the trap impossible: "a 12f
# sheet whose width is also 24-divisible is inherently ambiguous - documented, never
# produced by this pipeline". The F12 diet shipped precisely that (12 cells x 110 px =
# 1320, still 24-divisible), so the old fallback silently read every promoted sheet as
# 24 HALF-cells. Law 4 is now the runtime-derived divisor, and the 24f-era fixtures
# below carry an explicit frames=24 because they are history, not the contract.
# Run:  python tools/webgl/pilot/test_bake_contract.py
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake_contract  # noqa: E402

fails = 0


def check(ok, name, detail):
    global fails
    print('%-4s %s | %s' % ('PASS' if ok else 'FAIL', name, detail))
    if not ok:
        fails += 1


# control 1: the real stale tang rows vs the real promoted geometry
for row, sheet in (((100, 68), (2400, 71)), ((110, 74), (2640, 79))):
    try:
        # 24f-era fixtures: judged under the law of THEIR bytes, not today's runtime
        bake_contract.check_row('convict_tang', row,
                                bake_contract.expected_cell(*sheet, frames=24))
        check(False, 'stale row rejected', '%s passed silently!' % (row,))
    except SystemExit as e:
        # SystemExit carries the message itself; the law's contract is that it is
        # loud (non-zero code) and names the fault. str() of it is the message.
        msg = str(e)
        check('STALE REPORT ROW' in msg and msg != 'None',
              'stale row rejected (as measured 2026-11-14)',
              'row %sx%s vs promoted %s -> loud FAIL: %s' % (row[0], row[1], sheet, msg[:60]))

# 2: matching row passes
r = bake_contract.check_row('convict_tang', (100, 71),
                               bake_contract.expected_cell(2400, 71, frames=24))
check(r is None, 'matching row passes', 'no note')

# 3: declared divergence passes with a provenance note
# current-law geometry: a real promoted sheet (12 cells x 110 px) vs a wider candidate
note = bake_contract.check_row('stripebelly_puffer', (120, 78),
                               bake_contract.expected_cell(1320, 78),
                               allowed_divergence='stage (a) candidate cell')
check(bool(note) and 'DIVERGENCE' in note, 'declared divergence allowed', note or 'NO NOTE')

# 4: frame-count law. The production fleet is ALL 24f; the /12 fallback only ever
# meets 6f-era or odd-width legacy sheets (a 12f sheet whose width is also 24-
# divisible is inherently ambiguous - documented, never produced by this pipeline).
check(bake_contract.expected_cell(2400, 71, frames=24) == (100, 71),
      'historical 24f sheet judged under its own 24 law', '')
check(bake_contract.expected_cell(1320, 78) == (110, 78),
      'F12 trap control: 12x110 promoted sheet is ONE cell of 110, not 24 of 55',
      'runtime law = %d' % bake_contract.runtime_frames())
check(bake_contract.expected_cell(1320, 78) != (55, 78),
      'the old half-cell answer is unreachable', '55 would be a 24-slice of 1320')
try:
    bake_contract.expected_cell(1321, 78)
    check(False, 'ambiguous width is fatal', 'it passed silently')
except SystemExit as e:
    check('not a whole number of runtime cells' in str(e),
          'ambiguous width is fatal (no silent /12 fallback)', str(e)[:56])

print()
print('bake_contract regression: %d law(s) failed' % fails)
sys.exit(1 if fails else 0)
