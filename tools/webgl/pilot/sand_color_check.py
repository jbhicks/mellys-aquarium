#!/usr/bin/env python3
"""Pin the VERIFY-09 warm sand albedo in shipped water.js.

VERIFY-09 (SIGNED 2026-11-24, APPROVALS row 9): apply palette deltas 2-5 and
keep the violet ceiling. Delta 2 moved sandMat albedo to 0xf7ddbe (warm pale
sand toward the anchor photos). Pre-fix tint was 0x74b3b0. A silent return
to that teal (or any other hex) undoes the signed warm-sand delta without
reddening the suite; nothing else in check_all pins sandMat.color.

This stage keeps the SHIPPED SOURCE:

  * tools/webgl/water.js — sandMat MeshStandardMaterial color: 0xf7ddbe

Live browser sand / palette re-probe stays hand-run (prior palette-ab2 /
PALETTE-POST witnesses stand). Sibling VERIFY-09 shaft amp / lattice-v2
remain separate pin classes.

Usage:
  python tools/webgl/pilot/sand_color_check.py
  python tools/webgl/pilot/sand_color_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WATER_JS = os.path.join(ROOT, "tools", "webgl", "water.js")

PIN_HEX = "0xf7ddbe"
RETIRED_HEX = "0x74b3b0"

# Bound to the sandMat MeshStandardMaterial so backdrop Color(...) hexes
# cannot satisfy the pin by coincidence.
SAND_MAT_RE = re.compile(
    r"const\s+sandMat\s*=\s*new\s+THREE\.MeshStandardMaterial\(\s*\{(.*?)\}\s*\)\s*;",
    re.DOTALL,
)
COLOR_RE = re.compile(r"\bcolor\s*:\s*(0x[0-9a-fA-F]+)\b")


def check_water(src: str, label: str) -> list[str]:
    errors: list[str] = []
    m = SAND_MAT_RE.search(src)
    if not m:
        errors.append(
            "%s: sandMat MeshStandardMaterial(...) assignment missing" % label
        )
        return errors
    body = m.group(1)
    c = COLOR_RE.search(body)
    if not c:
        errors.append("%s: sandMat color: 0x... assignment missing" % label)
        return errors
    hex_v = c.group(1).lower()
    if hex_v != PIN_HEX:
        errors.append(
            "%s: sandMat color is %s (VERIFY-09 pin is %s)"
            % (label, hex_v, PIN_HEX)
        )
    if hex_v == RETIRED_HEX:
        errors.append(
            "%s: sandMat color still assigned pre-fix %s "
            "(silent teal-sand regression)" % (label, RETIRED_HEX)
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
  const sandMat = new THREE.MeshStandardMaterial({
    map: sandTex,
    // VERIFY-09 delta 2 (2026-11-24): warm pale sand toward the anchor photos.
    color: 0xf7ddbe,
    roughness: 1.0,
  });
"""
    one("shipped water.js shape PASSES", check_water(good_water, "plant"), False)

    retired = good_water.replace("0xf7ddbe", "0x74b3b0")
    one("sand color retired 0x74b3b0 FAILS", check_water(retired, "plant"), True)

    other = good_water.replace("0xf7ddbe", "0xffffff")
    one("sand color other hex FAILS", check_water(other, "plant"), True)

    missing = good_water.replace("color: 0xf7ddbe,", "")
    one("missing sandMat color FAILS", check_water(missing, "plant"), True)

    no_mat = good_water.replace("sandMat", "floorMat")
    one("missing sandMat FAILS", check_water(no_mat, "plant"), True)

    # Backdrop Color hexes must not satisfy the sand pin.
    decoy = """
  uMid: { value: new THREE.Color(0xf7ddbe) },
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0xf7ddbe,
    roughness: 1.0,
  });
"""
    one("decoy Color/non-sandMat FAILS", check_water(decoy, "plant"), True)

    print(
        "sand_color_check selftest: %s (%d of %d checks)"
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
        print("sand-color FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors = check_water(src, path)

    if errors:
        print("sand-color FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("sand-color PASS")
    print("  path=%s" % path)
    print("  sandMat color=%s" % PIN_HEX)
    return 0


if __name__ == "__main__":
    sys.exit(main())
