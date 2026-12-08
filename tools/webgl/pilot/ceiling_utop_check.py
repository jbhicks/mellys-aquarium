#!/usr/bin/env python3
"""Pin the V-70 pre-compensated ceiling uTop in shipped water.js.

VERIFY-70 (SIGNED, option A) set backdrop uTop to 0x8630f0 so the tone-mapped
top band lands near the authored violet (measured 274.8 deg / sat 0.607 on
the page-read attestation), instead of the pre-fix mauve (0x9b30f0 →
282.8 deg / 0.599).

The live browser ceiling_hue_probe stays hand-run. This stage keeps the
SHIPPED SOURCE from silently returning to 0x9b30f0 without reddening the
suite, and attests the measured post-promotion fixture:

  * pilot/fixtures/ceil_attest_v1.txt — page-read uTop 0x8630f0; top band
    hue 274.8 / sat 0.607 (probe header no longer hardcodes the retired
    uniform)

Usage:
  python tools/webgl/pilot/ceiling_utop_check.py
  python tools/webgl/pilot/ceiling_utop_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WATER_JS = os.path.join(ROOT, "tools", "webgl", "water.js")
FIXTURES = os.path.join(HERE, "fixtures")
CEIL_ATTEST = os.path.join(FIXTURES, "ceil_attest_v1.txt")

# Live pin: uTop: { value: new THREE.Color(0x8630f0) }
UTOP_ASSIGN_RE = re.compile(
    r"uTop\s*:\s*\{\s*value\s*:\s*new\s+THREE\.Color\s*\(\s*(0x[0-9a-fA-F]+)\s*\)\s*\}",
)
# Pre-fix regression class on the live assignment.
UTOP_RETIRED_RE = re.compile(
    r"uTop\s*:\s*\{\s*value\s*:\s*new\s+THREE\.Color\s*\(\s*0x9b30f0\s*\)\s*\}",
    re.I,
)


def check_water(src: str, label: str) -> list[str]:
    errors: list[str] = []
    m = UTOP_ASSIGN_RE.search(src)
    if not m:
        errors.append("%s: uTop THREE.Color(...) assignment missing" % label)
        return errors
    hex_val = m.group(1).lower()
    if hex_val != "0x8630f0":
        errors.append(
            "%s: uTop is %s (signed V-70 pin is 0x8630f0)" % (label, hex_val)
        )
    if UTOP_RETIRED_RE.search(src):
        errors.append(
            "%s: uTop still assigned pre-fix 0x9b30f0 "
            "(silent mauve-ceiling regression)" % label
        )
    return errors


def check_ceil_attest(text: str, label: str) -> list[str]:
    """Post-promotion page-read attestation under the signed uniform."""
    errors: list[str] = []
    if not re.search(
        r"uTop read from the PAGE:\s*0x8630f0\b", text
    ):
        errors.append(
            "%s: missing page-read uTop 0x8630f0 attestation line" % label
        )
    if not re.search(
        r"rows\s+0-\s*49:.*hue\s+274\.8\s+sat\s+0\.607", text
    ):
        errors.append(
            "%s: missing shipped top-band hue 274.8 / sat 0.607 row" % label
        )
    if "pre-compensated per V-70 A" not in text:
        errors.append("%s: missing V-70 A pre-compensation marker" % label)
    # Guard against a stale copy that still claims the retired hex as "shipped
    # in water.js" (that wording belongs to ceiling_hue_v1, pre-fix).
    if re.search(r"uTop as shipped in water\.js:\s*0x9b30f0\b", text):
        errors.append(
            "%s: still quotes retired 0x9b30f0 as shipped in water.js" % label
        )
    return errors


def selftest() -> int:
    """Plant forged snippets / fixture text: each regression class must be caught."""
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
      uTop: { value: new THREE.Color(0x8630f0) },
      uMid: { value: new THREE.Color(0x6e98ad) },
"""
    one("shipped water.js shape PASSES", check_water(good_water, "plant"), False)

    retired = good_water.replace("0x8630f0", "0x9b30f0")
    one("uTop 0x9b30f0 FAILS", check_water(retired, "plant"), True)

    other = good_water.replace("0x8630f0", "0x7230f0")
    one("uTop other hex FAILS", check_water(other, "plant"), True)

    missing = good_water.replace("uTop:", "uCeiling:")
    one("missing uTop assignment FAILS", check_water(missing, "plant"), True)

    good_attest = (
        "uTop read from the PAGE: 0x8630f0 = sRGB [134, 48, 240], hue 266.9, "
        "sat 0.8 | AUTHORED uniform 0x9b30f0 = sRGB [155, 48, 240], "
        "hue 273.4, sat 0.8 (pre-compensated per V-70 A)\n"
        "    rows   0- 49: RGB  168.3   88.7  225.8  hue  274.8  sat  0.607  |  "
        "brightest col x= 452 hue 271.2  darkest col x= 834 hue 275.9\n"
    )
    one(
        "ceil_attest fixture PASSES",
        check_ceil_attest(good_attest, "plant"),
        False,
    )

    bad_hex = good_attest.replace(
        "uTop read from the PAGE: 0x8630f0",
        "uTop read from the PAGE: 0x9b30f0",
    )
    one(
        "ceil_attest without page-read 0x8630f0 FAILS",
        check_ceil_attest(bad_hex, "plant"),
        True,
    )

    bad_hue = good_attest.replace("hue  274.8  sat  0.607", "hue  282.8  sat  0.599")
    one(
        "ceil_attest without 274.8/0.607 top band FAILS",
        check_ceil_attest(bad_hue, "plant"),
        True,
    )

    stale_shipped = (
        good_attest
        + "\nuTop as shipped in water.js: 0x9b30f0 = sRGB [155, 48, 240]\n"
    )
    one(
        "ceil_attest quoting retired as shipped FAILS",
        check_ceil_attest(stale_shipped, "plant"),
        True,
    )

    print(
        "ceiling_utop_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read water.js / fixtures",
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

    errors: list[str] = []
    path = args.path
    if not os.path.isfile(path):
        print("ceiling-utop FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors.extend(check_water(src, path))

    if not os.path.isfile(CEIL_ATTEST):
        errors.append("missing fixture %s" % CEIL_ATTEST)
    else:
        text = open(CEIL_ATTEST, encoding="utf-8").read()
        errors.extend(check_ceil_attest(text, CEIL_ATTEST))

    if errors:
        print("ceiling-utop FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("ceiling-utop PASS")
    print("  path=%s" % path)
    print("  uTop=0x8630f0; fixture=ceil_attest_v1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
