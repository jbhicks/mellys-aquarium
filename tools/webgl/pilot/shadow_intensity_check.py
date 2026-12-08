#!/usr/bin/env python3
"""Pin the V-69 softened topSun shadow intensity in shipped water.js.

VERIFY-69 (SIGNED, option B) set topSun.shadow.intensity to 0.40 so mean
shadow depth returns near the 2026 witness figure (ladder target 10.8%
mean / 2.42% cover on the pre-softening audit; chain3 re-witnessed 10.6%
mean over 2.33% of frame after the softener landed).

The live browser shadow_depth_audit stays hand-run. This stage keeps the
SHIPPED SOURCE from silently returning to 0.85 without reddening the
suite, and attests the measured intensity ladder that priced option B:

  * pilot/fixtures/shadow_depth_audit_v1.txt — 0.85 → 23.3%/2.62% (drift);
    0.40 → 10.8%/2.42% (signed B target). Header still quotes live
    intensity 0.85 (pre-softening) and carries a provenance banner.

Usage:
  python tools/webgl/pilot/shadow_intensity_check.py
  python tools/webgl/pilot/shadow_intensity_check.py --selftest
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
SHADOW_AUDIT = os.path.join(FIXTURES, "shadow_depth_audit_v1.txt")

# Live pin: topSun.shadow.intensity = 0.40
INTENSITY_ASSIGN_RE = re.compile(
    r"topSun\.shadow\.intensity\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*;",
)
# Pre-fix regression class on the live assignment.
INTENSITY_RETIRED_RE = re.compile(
    r"topSun\.shadow\.intensity\s*=\s*0\.85\s*;",
)


def check_water(src: str, label: str) -> list[str]:
    errors: list[str] = []
    m = INTENSITY_ASSIGN_RE.search(src)
    if not m:
        errors.append(
            "%s: topSun.shadow.intensity assignment missing" % label
        )
        return errors
    val = m.group(1)
    # Accept only the authored two-decimal form that ships today.
    if val != "0.40":
        errors.append(
            "%s: topSun.shadow.intensity is %s (signed V-69 pin is 0.40)"
            % (label, val)
        )
    if INTENSITY_RETIRED_RE.search(src):
        errors.append(
            "%s: topSun.shadow.intensity still assigned pre-fix 0.85 "
            "(silent 23.3%%-depth regression)" % label
        )
    return errors


def check_shadow_audit(text: str, label: str) -> list[str]:
    """Pricing ladder that justified signed option B."""
    errors: list[str] = []
    if not re.search(
        r"0\.85\s*->\s*mean\s+23\.3%\s*/\s*cover\s+2\.62%", text
    ):
        errors.append(
            "%s: missing measured 0.85 → 23.3%% / 2.62%% pricing row" % label
        )
    if not re.search(
        r"0\.40\s*->\s*mean\s+10\.8%\s*/\s*cover\s+2\.42%", text
    ):
        errors.append(
            "%s: missing measured 0.40 → 10.8%% / 2.42%% signed-target row"
            % label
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
  topSun.shadow.radius = 4;
  topSun.shadow.blurSamples = 6;
  if ('intensity' in topSun.shadow) topSun.shadow.intensity = 0.40;
  scene.add(topSun);
"""
    one("shipped water.js shape PASSES", check_water(good_water, "plant"), False)

    retired = good_water.replace("0.40", "0.85")
    one("intensity 0.85 FAILS", check_water(retired, "plant"), True)

    other = good_water.replace("0.40", "0.55")
    one("intensity other value FAILS", check_water(other, "plant"), True)

    short = good_water.replace("0.40", "0.4")
    one("intensity 0.4 (not 0.40) FAILS", check_water(short, "plant"), True)

    missing = good_water.replace("topSun.shadow.intensity", "coolFill.intensity")
    one("missing topSun intensity FAILS", check_water(missing, "plant"), True)

    good_audit = (
        "=== wide  (1280x800)  4 lights, 1 shadow casters, intensity 0.85, "
        "VSM radius 4, map [2048, 2048]\n"
        "  intensity curve (same shadow-free reference): "
        "0.85 -> mean 23.3% / cover 2.62%, 0.70 -> mean 18.9% / cover 2.58%, "
        "0.55 -> mean 14.7% / cover 2.52%, 0.40 -> mean 10.8% / cover 2.42%\n"
    )
    one(
        "shadow_depth_audit ladder PASSES",
        check_shadow_audit(good_audit, "plant"),
        False,
    )

    no_soft = good_audit.replace(
        "0.40 -> mean 10.8% / cover 2.42%",
        "0.40 -> mean 12.0% / cover 1.83%",
    )
    one(
        "audit without wide 10.8%/2.42% FAILS",
        check_shadow_audit(no_soft, "plant"),
        True,
    )

    no_drift = good_audit.replace(
        "0.85 -> mean 23.3% / cover 2.62%",
        "0.85 -> mean 25.8% / cover 2.02%",
    )
    one(
        "audit without wide 23.3%/2.62% FAILS",
        check_shadow_audit(no_drift, "plant"),
        True,
    )

    print(
        "shadow_intensity_check selftest: %s (%d of %d checks)"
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
        print("shadow-intensity FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors.extend(check_water(src, path))

    if not os.path.isfile(SHADOW_AUDIT):
        errors.append("missing fixture %s" % SHADOW_AUDIT)
    else:
        text = open(SHADOW_AUDIT, encoding="utf-8").read()
        errors.extend(check_shadow_audit(text, SHADOW_AUDIT))

    if errors:
        print("shadow-intensity FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("shadow-intensity PASS")
    print("  path=%s" % path)
    print("  intensity=0.40; fixture=shadow_depth_audit_v1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
