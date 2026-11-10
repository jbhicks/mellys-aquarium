"""Which end of a RAW-sculpt GLB is the head - measured from thickness, not from the rule under test.

WHY. Two species still carry `flip: true` and they are the two on the RAW path (butterfly/copperband, spotfin),
so the live rig reports them as travelling toward the end main.js calls the tail. That number cannot be trusted
as evidence of a bug, because it is CIRCULAR on that path: main.js L519-533 permutes the axes by extent, then
auto-orients the mesh so the end with the SMALLER vertical cross-section becomes +Z, and L547 then SYNTHESISES
s = 0 at that same +Z end. So the "art" the live probe compares the flag against IS the cross-section rule's own
output - the probe is checking flip against flip. Only an independent reading of the animal can break the
circularity, and it must not be the same quantity the renderer used.

THE INDEPENDENT SIGNAL: THICKNESS. main.js's rule looks only at the VERTICAL section (mean |y - centre|). The
end that wins that test is the one with the smaller HEIGHT. But a caudal fin is a tall, almost two-dimensional
membrane: large in Y, essentially zero in X (the left-right axis). A head is a body: it keeps real thickness. So
the discriminator is the THICKNESS-to-HEIGHT ratio at each end, which the rule never computes - height alone
mislabels a deep-bodied butterflyfish (blunt head, huge dorsal+anal fin spread), and thickness cannot: no fish
has a fin on its nose.

The two butterflyfish here are the worst case for the original rule and the best case for this one: both are
disc-shaped, so their head and tail ends can be close in HEIGHT while differing enormously in thickness.

Reads the GLBs directly (no browser, no renderer). Compares its verdict with (a) what main.js's rule chose and
(b) what `flip` then does with it, and says which of the two the flag is therefore correcting.

usage: raw_nose_anatomy.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fish_axis_probe as fap  # same GLB decoder + fleet parser: one source of truth for the table


def slab(p, axis, end, frac=0.12):
    span = p[:, axis].max() - p[:, axis].min()
    cut = p[:, axis].max() - span * frac if end == 'max' else p[:, axis].min() + span * frac
    sel = (p[:, axis] >= cut) if end == 'max' else (p[:, axis] <= cut)
    return p[sel] if sel.any() else None


def main():
    rows = [r for r in fap.fleet()]
    print('RAW-path species: main.js L519-533 orients the mesh by the end with the smaller VERTICAL section,')
    print('then synthesises s=0 there. So flip on these species is checked against the rule, not against the')
    print('animal. This file asks a question the rule never asks: THICKNESS (X extent) at each end.')
    print('')
    print('%-10s %-9s %-9s | %-27s | %-27s | %s'
          % ('id', 'rule nose', 'flip', 'end +Z: height / thick / t:h', 'end -Z: height / thick / t:h', 'anatomy'))
    for row in rows:
        if not row['path']:
            print('%-10s no GLB path' % row['id'])
            continue
        path = os.path.join(fap.ROOT, row['path'].lstrip('/').replace('/', os.sep))
        if not os.path.exists(path):
            print('%-10s MISSING %s' % (row['id'], row['path']))
            continue
        pos, col, note = fap.glb_arrays(path)
        if pos is None:
            print('%-10s unreadable: %s' % (row['id'], note))
            continue
        if col is not None:
            print('%-10s not a raw sculpt (has COLOR_0): settled by fish_axis_probe.py' % row['id'])
            continue
        # reproduce main.js's permutation: new X = thinnest, new Y = tallest, new Z = longest
        size0 = pos.max(axis=0) - pos.min(axis=0)
        order = np.argsort(size0)
        perm = np.zeros((3, 3))
        for r_i, c in enumerate([order[0], order[1], order[2]]):
            perm[r_i, c] = 1.0
        if np.linalg.det(perm) < 0:
            perm[0] *= -1
        q = pos @ perm.T
        q -= q.mean(axis=0)
        # what the renderer's rule decides (before its own auto-rotate), for the comparison column
        sec_hi, sec_lo = fap.section(q, 2, 'max'), fap.section(q, 2, 'min')
        rule_nose = '+Z' if sec_hi < sec_lo else '-Z'
        st = {}
        for end in ('max', 'min'):
            s = slab(q, 2, end)
            h = float(s[:, 1].max() - s[:, 1].min())          # vertical (height) - the ONLY thing the rule sees
            t = float(s[:, 0].max() - s[:, 0].min())          # thickness         - what the rule ignores
            st[end] = (h, t, t / h if h > 1e-9 else 0.0)
        # a fin end is thin-for-its height; a head end is thick-for-its height. Higher t:h = head.
        anatomy_nose = '+Z' if st['max'][2] > st['min'][2] else '-Z'
        agrees = anatomy_nose == rule_nose
        # flip adds PI to yaw, i.e. makes the fish travel toward the end the rule called the TAIL.
        travels = rule_nose if not row['flip'] else ('-Z' if rule_nose == '+Z' else '+Z')
        verdict = ('rule AGREES with anatomy -> flip=%s is %s'
                   % (row['flip'], 'CORRECT (compensates a rule miss)' if (row['flip'] != agrees) else
                      'WRONG (rule was already right)')
                   if agrees else
                   'rule CONTRADICTS anatomy -> rule chose %s, fin is at %s; flip=%s makes it travel %s'
                   % (rule_nose, ('-Z' if rule_nose == '+Z' else '+Z'), row['flip'], travels))
        print('%-10s %-9s %-9s | h %5.3f t %5.3f r %5.3f | h %5.3f t %5.3f r %5.3f | %s'
              % (row['id'], rule_nose, row['flip'],
                 st['max'][0], st['max'][1], st['max'][2],
                 st['min'][0], st['min'][1], st['min'][2], verdict))
    print('')
    print('t:h = thickness/height over the outer 12% of the body. Higher = the HEAD end (a caudal fin is a')
    print('near-2D sheet: tall but almost zero thickness). This quantity is not used anywhere in main.js, so')
    print('it is independent evidence about the mesh, not about the renderer.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
