#!/usr/bin/env python3
"""Pin the V-68 far-reef sheet width in shipped water.js.

VERIFY-68 (SIGNED, option A) widened the distant reef layer from 120 to 140
so its side edge leaves every traced camera. The knife edge is measured:
width 130 sits on the border; 140 is the first width with room
(pilot/fixtures/line_audit_width_tolerance_v1.txt). Browser witnesses
re-measured 0 in-frame edges at 140
(pilot/fixtures/line_audit_camera_sweep_v1.txt).

The live browser plane-edge probe stays hand-run. This stage keeps the
SHIPPED SOURCE from silently returning to 120 without reddening the suite,
and attests the measured fixtures that priced the fix.

Usage:
  python tools/webgl/pilot/far_reef_width_check.py
  python tools/webgl/pilot/far_reef_width_check.py --selftest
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
WIDTH_TOL_FIXTURE = os.path.join(FIXTURES, "line_audit_width_tolerance_v1.txt")
CAMERA_SWEEP_FIXTURE = os.path.join(FIXTURES, "line_audit_camera_sweep_v1.txt")

# Live far sheet: bgLayer('/images/scenery/bg_reef.png', 140, ...)
BG_REEF_CALL_RE = re.compile(
    r"bgLayer\s*\(\s*['\"]/images/scenery/bg_reef\.png['\"]\s*,\s*(\d+(?:\.\d+)?)\s*,",
)
# Pre-fix regression class on the live call.
BG_REEF_120_RE = re.compile(
    r"bgLayer\s*\(\s*['\"]/images/scenery/bg_reef\.png['\"]\s*,\s*120\s*,",
)
# mid_reef must stay commented (ghost-tube art kept off).
MID_REEF_LIVE_RE = re.compile(
    r"^[ \t]*bgLayer\s*\(\s*['\"]/images/scenery/mid_reef\.png['\"]",
    re.M,
)
MID_REEF_COMMENTED_RE = re.compile(
    r"^[ \t]*//[ \t]*bgLayer\s*\(\s*['\"]/images/scenery/mid_reef\.png['\"]",
    re.M,
)


def check_water(src: str, label: str) -> list[str]:
    errors: list[str] = []
    m = BG_REEF_CALL_RE.search(src)
    if not m:
        errors.append("%s: bgLayer(...bg_reef.png...) call missing" % label)
        return errors
    width = m.group(1)
    if width != "140":
        errors.append(
            "%s: bg_reef width is %s (signed V-68 width is 140)" % (label, width)
        )
    if BG_REEF_120_RE.search(src):
        errors.append(
            "%s: bg_reef still called at pre-fix width 120 "
            "(silent edge-in-frame regression)" % label
        )
    if MID_REEF_LIVE_RE.search(src):
        errors.append(
            "%s: mid_reef bgLayer is live (must stay commented; ghost-tube held off)"
            % label
        )
    elif not MID_REEF_COMMENTED_RE.search(src):
        # Soft: the comment may move; only require "not live" above. Missing
        # comment is a note, not a red — the live call is the fault class.
        pass
    return errors


def check_width_tol_fixture(text: str, label: str) -> list[str]:
    """Pricing table: 120 still faults; 140 clears."""
    errors: list[str] = []
    if not re.search(
        r"width\s+120\s+.*1 with a sheet edge inside the frame", text
    ):
        errors.append(
            "%s: missing measured 120-wide in-frame edge (pricing row)" % label
        )
    if not re.search(
        r"width\s+140\s+.*0 with a sheet edge inside the frame", text
    ):
        errors.append(
            "%s: missing measured 140-wide zero in-frame edges" % label
        )
    if "140 wide -> 0 view(s) with a sheet edge inside the picture" not in text:
        errors.append("%s: missing SWEEP ROLL-UP 140-wide clear line" % label)
    return errors


def check_camera_sweep_fixture(text: str, label: str) -> list[str]:
    """8-camera witness at width 140: zero in-frame edges."""
    errors: list[str] = []
    if not re.search(
        r"width\s+140\s+8 view\(s\) traced, 0 with a sheet edge inside the frame",
        text,
    ):
        errors.append(
            "%s: missing 140-wide / 8-view / 0-edge camera-sweep row" % label
        )
    if not re.search(
        r"width\s+120\s+8 view\(s\) traced, 1 with a sheet edge inside the frame",
        text,
    ):
        errors.append(
            "%s: missing 120-wide / 8-view / 1-edge control row" % label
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
  bgLayer('/images/scenery/bg_reef.png', 140, 140 * (95 / 640), 0, -5.4, -36, 0.12);
  // 140 wide: the plane's side edges must leave the frame
  // bgLayer('/images/scenery/mid_reef.png', 140, 140 * (183 / 1003), 0, -5.2, -26, 0.16);
"""
    one("shipped water.js shape PASSES", check_water(good_water, "plant"), False)

    w120 = good_water.replace(
        "bgLayer('/images/scenery/bg_reef.png', 140,",
        "bgLayer('/images/scenery/bg_reef.png', 120,",
    )
    one("bg_reef width 120 FAILS", check_water(w120, "plant"), True)

    missing = good_water.replace("bg_reef.png", "bg_reef_MISSING.png")
    one("missing bg_reef call FAILS", check_water(missing, "plant"), True)

    mid_live = good_water.replace(
        "// bgLayer('/images/scenery/mid_reef.png'",
        "bgLayer('/images/scenery/mid_reef.png'",
    )
    one("live mid_reef bgLayer FAILS", check_water(mid_live, "plant"), True)

    good_tol = (
        "width 120    1 view(s) traced, 1 with a sheet edge inside the frame (corner-left)\n"
        "width 140    1 view(s) traced, 0 with a sheet edge inside the frame\n"
        "SWEEP ROLL-UP: 120 wide -> 1 view(s) with a sheet edge inside the picture; "
        "140 wide -> 0 view(s) with a sheet edge inside the picture\n"
    )
    one("width-tolerance fixture PASSES", check_width_tol_fixture(good_tol, "plant"), False)

    bad_tol = good_tol.replace(
        "width 140    1 view(s) traced, 0 with a sheet edge",
        "width 140    1 view(s) traced, 1 with a sheet edge",
    ).replace(
        "140 wide -> 0 view(s) with a sheet edge inside the picture",
        "140 wide -> 1 view(s) with a sheet edge inside the picture",
    )
    one(
        "width-tolerance without 140-clear FAILS",
        check_width_tol_fixture(bad_tol, "plant"),
        True,
    )

    good_cam = (
        "width 120    8 view(s) traced, 1 with a sheet edge inside the frame (corner-left)\n"
        "width 140    8 view(s) traced, 0 with a sheet edge inside the frame\n"
    )
    one(
        "camera-sweep fixture PASSES",
        check_camera_sweep_fixture(good_cam, "plant"),
        False,
    )

    bad_cam = good_cam.replace(
        "width 140    8 view(s) traced, 0 with a sheet edge",
        "width 140    8 view(s) traced, 2 with a sheet edge",
    )
    one(
        "camera-sweep without 140-clear FAILS",
        check_camera_sweep_fixture(bad_cam, "plant"),
        True,
    )

    print(
        "far_reef_width_check selftest: %s (%d of %d checks)"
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
        print("far-reef-width FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors.extend(check_water(src, path))

    for fix_path, checker in (
        (WIDTH_TOL_FIXTURE, check_width_tol_fixture),
        (CAMERA_SWEEP_FIXTURE, check_camera_sweep_fixture),
    ):
        if not os.path.isfile(fix_path):
            errors.append("missing fixture %s" % fix_path)
            continue
        text = open(fix_path, encoding="utf-8").read()
        errors.extend(checker(text, fix_path))

    if errors:
        print("far-reef-width FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("far-reef-width PASS")
    print("  path=%s" % path)
    print("  bg_reef width=140; mid_reef commented; fixtures=width-tol+camera-sweep")
    return 0


if __name__ == "__main__":
    sys.exit(main())
