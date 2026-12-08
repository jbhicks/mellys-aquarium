#!/usr/bin/env python3
"""Pin the VERIFY-18 / witness-list bank cap in shipped fish.js.

VERIFY-18 (SIGNED 2026-11-26, APPROVALS row 26): adopt scan-geometry bars,
drop the ±16° bank rung, keep ±31°. The live runtime clamp that enforces the
~31° banked-turn witness (AGENTS.md "alive" list: banked turns on v·omega
~31° cap) is:

  const bankT = clamp(-f.turnRate * (0.18 + 0.10 * speed), -0.55, 0.55);

(±0.55 rad ≈ 31.5°). The 2026-11-19 live witness measured max bank 31.4°
against that clamp (DECISION-LOG). A silent return to ±0.28 (~±16°, the
dropped rung) or any other bound undoes the signed keep-±31 without
reddening the suite; nothing else in check_all pins the bankT clamp.

This stage keeps the SHIPPED SOURCE:

  * tools/webgl/fish.js — bankT = clamp(..., -0.55, 0.55)
  * tools/webgl/fish.js — v·omega gain (-f.turnRate * (0.18 + 0.10 * speed))

Live browser pitch/bank witness stays hand-run. Fleet ±31° bank ART
filming/promotion remains human-gated (FISH-MOVE-02) — this pin is the
runtime clamp only.

Usage:
  python tools/webgl/pilot/bank_cap_check.py
  python tools/webgl/pilot/bank_cap_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FISH_JS = os.path.join(ROOT, "tools", "webgl", "fish.js")

PIN_LO = "0.55"
PIN_HI = "0.55"
RETIRED_16 = "0.28"  # ~±16° dropped by VERIFY-18

# Bound the pin to the bankT assignment so pitch's * 0.55 / ± -0.38,0.38
# cannot satisfy it by coincidence.
BANKT_RE = re.compile(
    r"const\s+bankT\s*=\s*clamp\s*\(\s*"
    r"-f\.turnRate\s*\*\s*\(\s*0\.18\s*\+\s*0\.10\s*\*\s*speed\s*\)\s*,\s*"
    r"-([0-9]+(?:\.[0-9]+)?)\s*,\s*"
    r"([0-9]+(?:\.[0-9]+)?)\s*\)\s*;",
)
# Pre-fix ±16° class on any bankT clamp bounds.
BANKT_RETIRED_RE = re.compile(
    r"const\s+bankT\s*=\s*clamp\s*\([^;]*?,\s*-0\.28\s*,\s*0\.28\s*\)\s*;",
)


def check_fish(src: str, label: str) -> list[str]:
    errors: list[str] = []

    m = BANKT_RE.search(src)
    if not m:
        errors.append(
            "%s: bankT = clamp(-f.turnRate * (0.18 + 0.10 * speed), "
            "-0.55, 0.55) missing" % label
        )
        return errors

    lo, hi = m.group(1), m.group(2)
    if lo != PIN_LO or hi != PIN_HI:
        errors.append(
            "%s: bankT clamp is -%s, %s (VERIFY-18 / witness pin is -%s, %s)"
            % (label, lo, hi, PIN_LO, PIN_HI)
        )
    if BANKT_RETIRED_RE.search(src) or (lo == RETIRED_16 and hi == RETIRED_16):
        errors.append(
            "%s: bankT clamp still uses dropped ±0.28 (~±16°) "
            "(VERIFY-18 keep-±31 regression)" % label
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

    good_fish = """
      f.turnRate = (f.mesh.rotation.y - prevYaw) / Math.max(dt, 0.001);
      // banked turn on v·omega (~31° cap)
      const bankT = clamp(-f.turnRate * (0.18 + 0.10 * speed), -0.55, 0.55);
      f.bank += (bankT - f.bank) * Math.min(1, dt * 6.0);
      f.mesh.rotation.z = f.bank;
      const pitchT = (f.mode === 'hover' || f.mode === 'graze')
        ? 0.05 + 0.05 * Math.sin(elapsedTime * 2.1 + f.phase * 6.28)
        : clamp(-Math.asin(clamp(f.vel.y / speed, -1, 1)) * 0.55, -0.38, 0.38);
"""
    one("shipped fish.js shape PASSES", check_fish(good_fish, "plant"), False)

    retired = good_fish.replace("-0.55, 0.55", "-0.28, 0.28")
    one("bankT retired ±0.28 (~±16°) FAILS", check_fish(retired, "plant"), True)

    other = good_fish.replace("-0.55, 0.55", "-0.70, 0.70")
    one("bankT other bounds FAILS", check_fish(other, "plant"), True)

    bad_gain = good_fish.replace(
        "-f.turnRate * (0.18 + 0.10 * speed)",
        "-f.turnRate * 0.25",
    )
    one("bankT wrong v·omega gain FAILS", check_fish(bad_gain, "plant"), True)

    missing = good_fish.replace(
        "const bankT = clamp(-f.turnRate * (0.18 + 0.10 * speed), -0.55, 0.55);",
        "const bankT = 0;",
    )
    one("missing bankT clamp FAILS", check_fish(missing, "plant"), True)

    # Pitch's * 0.55 / ± ±0.38 must not satisfy the bank pin.
    decoy = """
      const pitchT = clamp(-Math.asin(clamp(f.vel.y / speed, -1, 1)) * 0.55, -0.38, 0.38);
      const other = clamp(x, -0.55, 0.55);
"""
    one("decoy pitch/other ±0.55 FAILS", check_fish(decoy, "plant"), True)

    print(
        "bank_cap_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read fish.js",
    )
    ap.add_argument(
        "--path",
        default=FISH_JS,
        help="fish.js path (default: shipped tools/webgl/fish.js)",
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
        print("bank-cap FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors = check_fish(src, path)

    if errors:
        print("bank-cap FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("bank-cap PASS")
    print("  path=%s" % path)
    print("  bankT clamp=-%s, %s; v·omega gain=(0.18 + 0.10 * speed)"
          % (PIN_LO, PIN_HI))
    return 0


if __name__ == "__main__":
    sys.exit(main())
