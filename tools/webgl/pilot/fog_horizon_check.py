#!/usr/bin/env python3
"""Pin the VERIFY-09 fog / backdrop seamless-horizon quad.

VERIFY-09 (SIGNED 2026-11-24, APPROVALS row 9): apply palette deltas 2-5 and
keep the violet ceiling. Delta 5 moved the fog quad to 0x6e98ad with
uMid == uLow == fog == background — the seamless-horizon law (AGENTS.md
quality-loop law #2; water.js / main.js comments). A silent split between
any of those four values reintroduces a horizon seam without reddening the
suite; nothing else in check_all pins the equality.

This stage keeps the SHIPPED SOURCE:

  * tools/webgl/water.js — backdrop uniforms uMid and uLow Color(0x6e98ad)
  * tools/webgl/main.js  — scene.background Color(0x6e98ad) and
    FogExp2(0x6e98ad, 0.010)

Cross-file: the water hexes must equal the main.js fog/background hexes.
Live browser horizon re-probe stays hand-run (prior palette-ab2 / PALETTE-POST
witnesses stand).

Usage:
  python tools/webgl/pilot/fog_horizon_check.py
  python tools/webgl/pilot/fog_horizon_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WATER_JS = os.path.join(ROOT, "tools", "webgl", "water.js")
MAIN_JS = os.path.join(ROOT, "tools", "webgl", "main.js")

PIN_HEX = "0x6e98ad"
PIN_DENSITY = "0.010"

UMID_RE = re.compile(
    r"uMid\s*:\s*\{\s*value\s*:\s*new\s+THREE\.Color\((0x[0-9a-fA-F]+)\)\s*\}",
)
ULOW_RE = re.compile(
    r"uLow\s*:\s*\{\s*value\s*:\s*new\s+THREE\.Color\((0x[0-9a-fA-F]+)\)\s*\}",
)
BG_RE = re.compile(
    r"scene\.background\s*=\s*new\s+THREE\.Color\((0x[0-9a-fA-F]+)\)\s*;",
)
FOG_RE = re.compile(
    r"scene\.fog\s*=\s*new\s+THREE\.FogExp2\(\s*(0x[0-9a-fA-F]+)\s*,\s*"
    r"([0-9]+(?:\.[0-9]+)?)\s*\)\s*;",
)


def check_water(src: str, label: str) -> list[str]:
    errors: list[str] = []
    mid = UMID_RE.search(src)
    low = ULOW_RE.search(src)
    if not mid:
        errors.append("%s: uMid Color(...) assignment missing" % label)
    if not low:
        errors.append("%s: uLow Color(...) assignment missing" % label)
    if not mid or not low:
        return errors
    mid_h = mid.group(1).lower()
    low_h = low.group(1).lower()
    if mid_h != PIN_HEX:
        errors.append(
            "%s: uMid is %s (VERIFY-09 pin is %s)" % (label, mid_h, PIN_HEX)
        )
    if low_h != PIN_HEX:
        errors.append(
            "%s: uLow is %s (VERIFY-09 pin is %s)" % (label, low_h, PIN_HEX)
        )
    if mid_h != low_h:
        errors.append(
            "%s: uMid (%s) != uLow (%s) — seamless-horizon law broken"
            % (label, mid_h, low_h)
        )
    return errors


def check_main(src: str, label: str) -> list[str]:
    errors: list[str] = []
    bg = BG_RE.search(src)
    fog = FOG_RE.search(src)
    if not bg:
        errors.append("%s: scene.background Color(...) missing" % label)
    if not fog:
        errors.append("%s: scene.fog FogExp2(...) missing" % label)
    if not bg or not fog:
        return errors
    bg_h = bg.group(1).lower()
    fog_h = fog.group(1).lower()
    dens = fog.group(2)
    if bg_h != PIN_HEX:
        errors.append(
            "%s: scene.background is %s (VERIFY-09 pin is %s)"
            % (label, bg_h, PIN_HEX)
        )
    if fog_h != PIN_HEX:
        errors.append(
            "%s: FogExp2 colour is %s (VERIFY-09 pin is %s)"
            % (label, fog_h, PIN_HEX)
        )
    if dens != PIN_DENSITY:
        errors.append(
            "%s: FogExp2 density is %s (shipped pin is %s)"
            % (label, dens, PIN_DENSITY)
        )
    if bg_h != fog_h:
        errors.append(
            "%s: background (%s) != fog (%s) — seamless-horizon law broken"
            % (label, bg_h, fog_h)
        )
    return errors


def check_cross(water_src: str, main_src: str) -> list[str]:
    """All four live hexes must agree (law #2 across the two modules)."""
    errors: list[str] = []
    mid = UMID_RE.search(water_src)
    low = ULOW_RE.search(water_src)
    bg = BG_RE.search(main_src)
    fog = FOG_RE.search(main_src)
    if not (mid and low and bg and fog):
        return errors  # missing pieces already reported per-file
    hexes = {
        "uMid": mid.group(1).lower(),
        "uLow": low.group(1).lower(),
        "background": bg.group(1).lower(),
        "fog": fog.group(1).lower(),
    }
    vals = set(hexes.values())
    if len(vals) != 1:
        errors.append(
            "cross-file fog quad disagree: %s (law requires one hex)"
            % (", ".join("%s=%s" % (k, v) for k, v in hexes.items()))
        )
    elif next(iter(vals)) != PIN_HEX:
        errors.append(
            "cross-file fog quad is %s (VERIFY-09 pin is %s)"
            % (next(iter(vals)), PIN_HEX)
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
      uTop: { value: new THREE.Color(0x8630f0) },
      uMid: { value: new THREE.Color(0x6e98ad) },
      uLow: { value: new THREE.Color(0x6e98ad) },
      uTime: { value: 0 },
"""
    good_main = """
  scene.background = new THREE.Color(0x6e98ad);
  scene.fog = new THREE.FogExp2(0x6e98ad, 0.010);
"""
    one("shipped water.js shape PASSES", check_water(good_water, "plant"), False)
    one("shipped main.js shape PASSES", check_main(good_main, "plant"), False)
    one(
        "cross-file quad PASSES",
        check_cross(good_water, good_main),
        False,
    )

    split_water = good_water.replace(
        "uLow: { value: new THREE.Color(0x6e98ad) }",
        "uLow: { value: new THREE.Color(0x0f8fa8) }",
        1,
    )
    one("uMid != uLow FAILS", check_water(split_water, "plant"), True)

    retired_mid = good_water.replace("0x6e98ad", "0x0f8fa8")
    one("uMid/uLow retired teal FAILS", check_water(retired_mid, "plant"), True)

    missing_mid = good_water.replace("uMid:", "uMidX:")
    one("missing uMid FAILS", check_water(missing_mid, "plant"), True)

    retired_fog = good_main.replace(
        "FogExp2(0x6e98ad, 0.010)",
        "FogExp2(0x0f8fa8, 0.010)",
    )
    one("FogExp2 retired colour FAILS", check_main(retired_fog, "plant"), True)

    bad_dens = good_main.replace("0.010", "0.020")
    one("FogExp2 density drift FAILS", check_main(bad_dens, "plant"), True)

    split_main = good_main.replace(
        "background = new THREE.Color(0x6e98ad)",
        "background = new THREE.Color(0x0f8fa8)",
        1,
    )
    one("background != fog FAILS", check_main(split_main, "plant"), True)

    # Cross-file: water stays pin, main fog drifts — per-file main fails AND cross fails.
    drift_main = good_main.replace("0x6e98ad", "0xabcdef")
    one(
        "cross-file water vs main disagree FAILS",
        check_cross(good_water, drift_main),
        True,
    )

    print(
        "fog_horizon_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read water.js / main.js",
    )
    ap.add_argument(
        "--water",
        default=WATER_JS,
        help="water.js path (default: shipped tools/webgl/water.js)",
    )
    ap.add_argument(
        "--main",
        default=MAIN_JS,
        help="main.js path (default: shipped tools/webgl/main.js)",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    errors: list[str] = []
    for path, checker in ((args.water, check_water), (args.main, check_main)):
        if not os.path.isfile(path):
            print("fog-horizon FAIL: missing %s" % path)
            return 2
    water_src = open(args.water, encoding="utf-8").read()
    main_src = open(args.main, encoding="utf-8").read()
    errors.extend(check_water(water_src, args.water))
    errors.extend(check_main(main_src, args.main))
    errors.extend(check_cross(water_src, main_src))

    if errors:
        print("fog-horizon FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("fog-horizon PASS")
    print("  water=%s" % args.water)
    print("  main=%s" % args.main)
    print("  quad=%s; FogExp2 density=%s" % (PIN_HEX, PIN_DENSITY))
    return 0


if __name__ == "__main__":
    sys.exit(main())
