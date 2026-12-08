#!/usr/bin/env python3
"""Pin VERIFY-09 backdrop shaft amp + lattice-v2 in shipped water.js.

VERIFY-09 (SIGNED 2026-11-24, APPROVALS row 9): apply palette deltas 2-5 and
keep the violet ceiling. Delta 3 moved shaft amplitude to 0.108 (superseding
the 2026-11-20 "0.045 stands" close). Delta 4 moved the painted columns to
lattice-v2: five columns, cx = 0.31 + 0.098*fi, falloff (0.9 - 0.13*fi).
A silent return to 0.045 or a 3-column lattice undoes the signed god-ray
deltas without reddening the suite; nothing else in check_all pins them.

This stage keeps the SHIPPED SOURCE:

  * tools/webgl/water.js — backdrop fragment shaft paint * 0.108
  * tools/webgl/water.js — for (int i = 0; i < 5; i++) lattice
  * tools/webgl/water.js — cx = 0.31 + 0.098 * fi
  * tools/webgl/water.js — falloff (0.9 - 0.13 * fi)

Live browser shaft / palette re-probe stays hand-run (prior palette-ab2 /
PALETTE-POST / AB3 witnesses stand). Bank ±0.55 rad is pinned by
`bank_cap_check.py` (suite stage `bank-cap`).

Usage:
  python tools/webgl/pilot/shaft_lattice_check.py
  python tools/webgl/pilot/shaft_lattice_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WATER_JS = os.path.join(ROOT, "tools", "webgl", "water.js")

PIN_AMP = "0.108"
RETIRED_AMP = "0.045"
PIN_COLS = "5"
PIN_CX = r"0\.31\s*\+\s*0\.098\s*\*\s*fi"
PIN_FALLOFF = r"\(0\.9\s*-\s*0\.13\s*\*\s*fi\)"

# Bound the amp to the shafts * shaftMask paint term so sand/caustic
# floats cannot satisfy the pin by coincidence.
AMP_RE = re.compile(
    r"shafts\s*\*\s*shaftMask\s*\*\s*([0-9]+(?:\.[0-9]+)?)",
)
LOOP_RE = re.compile(
    r"for\s*\(\s*int\s+i\s*=\s*0\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)",
)
CX_FRAG_RE = re.compile(PIN_CX)
FALLOFF_FRAG_RE = re.compile(PIN_FALLOFF)


def check_water(src: str, label: str) -> list[str]:
    errors: list[str] = []

    amp = AMP_RE.search(src)
    if not amp:
        errors.append(
            "%s: shafts * shaftMask * <amp> paint term missing" % label
        )
    else:
        amp_v = amp.group(1)
        if amp_v != PIN_AMP:
            errors.append(
                "%s: shaft amp is %s (VERIFY-09 pin is %s)"
                % (label, amp_v, PIN_AMP)
            )
        if amp_v == RETIRED_AMP:
            errors.append(
                "%s: shaft amp still assigned pre-fix %s "
                "(silent 0.045 regression)" % (label, RETIRED_AMP)
            )

    loop = LOOP_RE.search(src)
    if not loop:
        errors.append("%s: shaft lattice for (int i = 0; i < N; i++) missing" % label)
    else:
        cols = loop.group(1)
        if cols != PIN_COLS:
            errors.append(
                "%s: shaft lattice columns i < %s (VERIFY-09 lattice-v2 is i < %s)"
                % (label, cols, PIN_COLS)
            )

    if not CX_FRAG_RE.search(src):
        errors.append(
            "%s: lattice cx = 0.31 + 0.098 * fi missing "
            "(VERIFY-09 lattice-v2 spacing)" % label
        )

    if not FALLOFF_FRAG_RE.search(src):
        errors.append(
            "%s: lattice falloff (0.9 - 0.13 * fi) missing "
            "(VERIFY-09 lattice-v2 falloff)" % label
        )

    return errors


def selftest() -> int:
    """Plant forged snippets: each regression class must be caught."""
    bad = 0
    n = 0

    def one(label: str, errs: list[str], expect_fail: bool):
        nonlocal bad, n
        n += 1
        failed = bool(errs)
        ok = failed == expect_fail
        print(
            "%-6s %-55s expect_fail=%s got_fail=%s errs=%d"
            % ("ok" if ok else "BROKEN", label, expect_fail, failed, len(errs))
        )
        if not ok:
            bad += 1
            for e in errs:
                print("        -", e)

    good_water = """
        float shafts = 0.0;
        // VERIFY-09 delta 4 (2026-11-24): lattice v2
        for (int i = 0; i < 5; i++) {
          float fi = float(i);
          float cx = 0.31 + 0.098 * fi + 0.05 * sin(uTime * 0.05 + fi * 2.4);
          float xx = (vUv.x - cx + 0.09 * (0.5 - y)) / (0.030 + 0.016 * fi);
          float breath = 0.55 + 0.45 * sin(uTime * 0.037 + fi * 1.7);
          shafts += exp(-xx * xx) * (0.9 - 0.13 * fi) * breath;
        }
        float shaftMask = smoothstep(0.02, 0.42, y);
        float seam = smoothstep(0.43, 0.60, y);
        // VERIFY-09 delta 3: amplitude 0.108
        c += (vec3(0.70, 1.0, 0.92) * shafts * shaftMask * 0.108 + glow) * seam;
"""
    one("shipped water.js shape PASSES", check_water(good_water, "plant"), False)

    retired = good_water.replace("0.108", "0.045")
    one("shaft amp retired 0.045 FAILS", check_water(retired, "plant"), True)

    other_amp = good_water.replace("0.108", "0.200")
    one("shaft amp other value FAILS", check_water(other_amp, "plant"), True)

    three_col = good_water.replace("i < 5", "i < 3")
    one("lattice 3 columns FAILS", check_water(three_col, "plant"), True)

    bad_cx = good_water.replace("0.31 + 0.098 * fi", "0.25 + 0.15 * fi")
    one("lattice wrong cx spacing FAILS", check_water(bad_cx, "plant"), True)

    bad_fall = good_water.replace("(0.9 - 0.13 * fi)", "(1.0 - 0.25 * fi)")
    one("lattice wrong falloff FAILS", check_water(bad_fall, "plant"), True)

    missing_amp = good_water.replace(
        "shafts * shaftMask * 0.108", "shafts * shaftMask"
    )
    one("missing shaft amp term FAILS", check_water(missing_amp, "plant"), True)

    no_loop = good_water.replace("for (int i = 0; i < 5; i++)", "/* no loop */")
    one("missing lattice loop FAILS", check_water(no_loop, "plant"), True)

    # Decoy: a bare 0.108 elsewhere must not satisfy the shafts*shaftMask pin.
    decoy = """
        float other = 0.108;
        for (int i = 0; i < 5; i++) {
          float fi = float(i);
          float cx = 0.31 + 0.098 * fi + 0.01;
          shafts += exp(-xx * xx) * (0.9 - 0.13 * fi);
        }
"""
    one("decoy 0.108 without paint term FAILS", check_water(decoy, "plant"), True)

    print(
        "shaft_lattice_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read water.js",
    )
    ap.add_argument(
        "--path",
        default=WATER_JS,
        help="water.js path (default: shipped tools/webgl/water.js)",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    path = args.path
    if not os.path.isfile(path):
        print("shaft-lattice FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors = check_water(src, path)

    if errors:
        print("shaft-lattice FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("shaft-lattice PASS")
    print("  path=%s" % path)
    print(
        "  amp=%s; lattice i<%s; cx=0.31+0.098*fi; falloff=0.9-0.13*fi"
        % (PIN_AMP, PIN_COLS)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
