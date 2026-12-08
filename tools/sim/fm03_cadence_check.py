#!/usr/bin/env python3
"""Pin FISH-MOVE-03 updateTailCadence effort ratios in shipped BrightScript.

FM03-CADENCE (2026-12-02) already proves the ratios under brs-node in
fish_motion_laws.py (FULL suite). That stage is heavy and its docstring
claimed rest/graze/clean while the live law only asserted rest until the
2026-12-08 selftest expansion. Nothing in the QUICK suite pinned the
literals themselves, so a silent rewrite of the dash/fear/glide/rest
constants (or the 0.15 floor / 0.35 slow threshold) could land without
reddening check_all --quick.

This stage keeps the SHIPPED SOURCE:

  * source/fish_behavior.brs — sub updateTailCadence
      dash 1.65x (1.0 + 0.65), fear 1.55x (1.0 + 0.55),
      glide 0.82x (1.0 - 0.18), rest/graze/clean 0.55x,
      slow threshold cruise*0.35 with effort 0.55 + 0.45*slowK,
      monotonic floor (0.6 + spd*modK) >= 0.15 via minK = -0.45/effSpd

Live brs-node cadence proof stays with fish_motion_laws.py (FULL).
Step-6 stroke-state art remains deferred (APPROVALS 17).

Usage:
  python tools/sim/fm03_cadence_check.py
  python tools/sim/fm03_cadence_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BEHAVIOR_BRS = os.path.join(ROOT, "source", "fish_behavior.brs")

# Measured / shipped effort law (fish_motion.md FISH-MOVE-03; FM03-CADENCE).
PIN = {
    "dash_gain": "0.65",       # -> 1.65x
    "fear_gain": "0.55",       # -> 1.55x
    "fear_enter": "0.35",
    "glide_drop": "0.18",      # -> 0.82x
    "glide_dur": "1.1",
    "calm_floor": "0.55",      # rest/graze/clean
    "slow_frac": "0.35",       # spd < cruise * 0.35
    "slow_base": "0.55",
    "slow_span": "0.45",       # 0.55 + 0.45 * slowK
    "rate_floor": "0.15",      # (0.6 + spd*modK) >= 0.15
    "mink_num": "-0.45",       # minK = -0.45 / effSpd
}


UPDATE_TAIL_RE = re.compile(
    r"sub\s+updateTailCadence\s*\(.*?\)\s*\n(.*?\n)end\s+sub",
    re.S | re.I,
)


def extract_body(src: str) -> str | None:
    m = UPDATE_TAIL_RE.search(src)
    return m.group(1) if m else None


def check_body(body: str, label: str) -> list[str]:
    """Assert the effort-ratio literals inside updateTailCadence."""
    errors: list[str] = []

    def need(pat: str, why: str):
        if not re.search(pat, body):
            errors.append("%s: %s" % (label, why))

    # Dash boost: effort = 1.0 + 0.65 * dashK
    need(
        r"effort\s*=\s*1\.0\s*\+\s*0\.65\s*\*\s*dashK",
        "dash gain 0.65 (1.65x) missing",
    )
    # Fear boost: fear enter 0.35, gain 0.55 -> 1.55x
    need(
        r"f\.fear\s*>\s*0\.35",
        "fear enter threshold 0.35 missing",
    )
    need(
        r"fearEffort\s*=\s*1\.0\s*\+\s*0\.55\s*\*\s*fearK",
        "fear gain 0.55 (1.55x) missing",
    )
    # Calm floor 0.55 for graze/clean/rest (exact assignment — not the
    # slow-blend `0.55 + 0.45 * slowK` line, which also starts 0.55).
    need(
        r"isGrazing\s+or\s+isCleaning\s+or\s+isResting",
        "graze/clean/rest calm branch missing",
    )
    need(
        r"effort\s*=\s*0\.55\s*(?:\n|$)",
        "calm effort floor 0.55 missing",
    )
    # Glide: glideT / 1.1, effort = 1.0 - 0.18 * glideK
    need(
        r"glideK\s*=\s*f\.glideT\s*/\s*1\.1",
        "glide duration 1.1 missing",
    )
    need(
        r"effort\s*=\s*1\.0\s*-\s*0\.18\s*\*\s*glideK",
        "glide drop 0.18 (0.82x) missing",
    )
    # Slow hover: cruise * 0.35, effort = 0.55 + 0.45 * slowK
    need(
        r"spd\s*<\s*f\.cruise\s*\*\s*0\.35",
        "slow threshold cruise*0.35 missing",
    )
    need(
        r"slowThreshold\s*=\s*f\.cruise\s*\*\s*0\.35",
        "slowThreshold cruise*0.35 missing",
    )
    need(
        r"effort\s*=\s*0\.55\s*\+\s*0\.45\s*\*\s*slowK",
        "slow blend 0.55+0.45*slowK missing",
    )
    # Monotonic floor: minK = -0.45 / effSpd  => rate >= 0.15
    need(
        r"minK\s*=\s*-0\.45\s*/\s*effSpd",
        "rate-floor minK -0.45/effSpd missing",
    )
    # Stale grazeT/cleanT clear when task not active (cadence-leak hygiene)
    need(
        r"f\.grazeT\s*=\s*0\.0",
        "stale grazeT clear missing",
    )
    need(
        r"f\.cleanT\s*=\s*0\.0",
        "stale cleanT clear missing",
    )
    return errors


def check_src(src: str, label: str) -> list[str]:
    body = extract_body(src)
    if body is None:
        return ["%s: sub updateTailCadence missing" % label]
    return check_body(body, label)


def selftest() -> int:
    """Plant forged updateTailCadence bodies: each regression class must be caught."""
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

    good = r"""
sub updateTailCadence(ctx as object, f as object, spd as float)
    if f = invalid then return
    if f.baseAnimK = invalid then
        f.baseAnimK = f.animK
    end if
    baseK = f.baseAnimK
    if baseK = invalid or baseK <= 0.0 then return
    effort = 1.0
    if f.dashT <> invalid and f.dashT > 0.0 then
        maxT = 1.0
        if f.aggr <> invalid and f.aggr > 0.0 then maxT = 1.0 + f.aggr * 1.0
        dashK = f.dashT / maxT
        if dashK > 1.0 then dashK = 1.0
        if dashK < 0.0 then dashK = 0.0
        effort = 1.0 + 0.65 * dashK
    end if
    if f.fear <> invalid and f.fear > 0.35 then
        fearK = (f.fear - 0.35) / 0.65
        if fearK > 1.0 then fearK = 1.0
        if fearK < 0.0 then fearK = 0.0
        fearEffort = 1.0 + 0.55 * fearK
        if fearEffort > effort then effort = fearEffort
    end if
    if effort <= 1.0 then
        isGrazing = false
        if f.task <> invalid and f.task.kind = "graze" and f.task.phase = 1 then
            isGrazing = true
        else if f.grazeT <> invalid and f.grazeT > 0 then
            f.grazeT = 0.0
        end if
        isCleaning = false
        if f.task <> invalid and f.task.kind = "clean" and f.task.phase = 1 then
            isCleaning = true
        else if f.cleanT <> invalid and f.cleanT > 0 then
            f.cleanT = 0.0
        end if
        isResting = (f.resting = true)
        isSlow = false
        if f.cruise <> invalid and f.cruise > 0.0 then
            if spd < f.cruise * 0.35 then isSlow = true
        end if
        if isGrazing or isCleaning or isResting then
            effort = 0.55
        else if f.glideT <> invalid and f.glideT > 0.0 then
            glideK = f.glideT / 1.1
            if glideK > 1.0 then glideK = 1.0
            if glideK < 0.0 then glideK = 0.0
            effort = 1.0 - 0.18 * glideK
        else if isSlow then
            slowThreshold = f.cruise * 0.35
            slowK = spd / slowThreshold
            if slowK < 0.0 then slowK = 0.0
            if slowK > 1.0 then slowK = 1.0
            effort = 0.55 + 0.45 * slowK
        end if
    end if
    effSpd = spd
    if effSpd < 1.0 then effSpd = 1.0
    modK = baseK * effort + 0.6 * (effort - 1.0) / effSpd
    minK = -0.45 / effSpd
    if modK < minK then modK = minK
    f.animK = modK
end sub
"""
    one("shipped updateTailCadence shape PASSES", check_src(good, "plant"), False)

    dash = good.replace("1.0 + 0.65 * dashK", "1.0 + 0.40 * dashK")
    one("dash gain rewrite FAILS", check_src(dash, "plant"), True)

    fear = good.replace("1.0 + 0.55 * fearK", "1.0 + 0.30 * fearK")
    one("fear gain rewrite FAILS", check_src(fear, "plant"), True)

    calm = good.replace("effort = 0.55", "effort = 0.70", 1)
    one("calm floor rewrite FAILS", check_src(calm, "plant"), True)

    glide = good.replace("1.0 - 0.18 * glideK", "1.0 - 0.05 * glideK")
    one("glide drop rewrite FAILS", check_src(glide, "plant"), True)

    slow = good.replace("f.cruise * 0.35", "f.cruise * 0.50")
    one("slow threshold rewrite FAILS", check_src(slow, "plant"), True)

    floor = good.replace("minK = -0.45 / effSpd", "minK = -0.20 / effSpd")
    one("rate-floor rewrite FAILS", check_src(floor, "plant"), True)

    nograze = good.replace("f.grazeT = 0.0", "f.grazeT = f.grazeT")
    one("stale grazeT clear removed FAILS", check_src(nograze, "plant"), True)

    noclean = good.replace("f.cleanT = 0.0", "f.cleanT = f.cleanT")
    one("stale cleanT clear removed FAILS", check_src(noclean, "plant"), True)

    missing = "sub other()\nend sub\n"
    one("missing updateTailCadence FAILS", check_src(missing, "plant"), True)

    print(
        "fm03_cadence_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read fish_behavior.brs",
    )
    ap.add_argument(
        "--path",
        default=BEHAVIOR_BRS,
        help="fish_behavior.brs path (default: shipped source/fish_behavior.brs)",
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
        print("fm03-cadence FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors = check_src(src, path)

    if errors:
        print("fm03-cadence FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("fm03-cadence PASS")
    print("  path=%s" % path)
    print(
        "  dash=1+%s fear=1+%s@>%s glide=1-%s/%s calm=%s "
        "slow=<%s*%s blend=%s+%s*k floor=minK=%s/effSpd (>=%s)"
        % (
            PIN["dash_gain"],
            PIN["fear_gain"],
            PIN["fear_enter"],
            PIN["glide_drop"],
            PIN["glide_dur"],
            PIN["calm_floor"],
            "cruise",
            PIN["slow_frac"],
            PIN["slow_base"],
            PIN["slow_span"],
            PIN["mink_num"],
            PIN["rate_floor"],
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
