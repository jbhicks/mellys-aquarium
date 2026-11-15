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
#   4. expected_cell divides 12f legacy sheets by 12 and 24f sheets by 24.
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
        bake_contract.check_row('convict_tang', row,
                                bake_contract.expected_cell(*sheet))
        check(False, 'stale row rejected', '%s passed silently!' % (row,))
    except SystemExit as e:
        # SystemExit carries the message itself; the law's contract is that it is
        # loud (non-zero code) and names the fault. str() of it is the message.
        msg = str(e)
        check('STALE REPORT ROW' in msg and msg != 'None',
              'stale row rejected (as measured 2026-11-14)',
              'row %sx%s vs promoted %s -> loud FAIL: %s' % (row[0], row[1], sheet, msg[:60]))

# 2: matching row passes
r = bake_contract.check_row('convict_tang', (100, 71), bake_contract.expected_cell(2400, 71))
check(r is None, 'matching row passes', 'no note')

# 3: declared divergence passes with a provenance note
note = bake_contract.check_row('stripebelly_puffer', (120, 60),
                               bake_contract.expected_cell(2160, 45),
                               allowed_divergence='stage (a) candidate cell')
check(bool(note) and 'DIVERGENCE' in note, 'declared divergence allowed', note or 'NO NOTE')

# 4: frame-count law. The production fleet is ALL 24f; the /12 fallback only ever
# meets 6f-era or odd-width legacy sheets (a 12f sheet whose width is also 24-
# divisible is inherently ambiguous - documented, never produced by this pipeline).
check(bake_contract.expected_cell(2400, 71) == (100, 71), '24f divides by 24', '')
check(bake_contract.expected_cell(660, 60, frames=24) == (55, 60),
      'odd (6f-era 110px cell) sheet falls back to /12', '660 % 24 != 0')

print()
print('bake_contract regression: %d law(s) failed' % fails)
sys.exit(1 if fails else 0)
