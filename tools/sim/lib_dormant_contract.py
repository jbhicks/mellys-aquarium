#!/usr/bin/env python3
"""Pin LIB-02 dormant-path contracts in shipped BrightScript (no live HTTPS).

LIB-02 is local-complete and stays OFF until HTTPS CDN hosting + S3b-dev
hardware witness (APPROVALS row 34). The FULL suite stage lib02-s3b-sim
boots a packaged zip with the flag off, but QUICK had no source pin: a
silent non-empty libBaseUrl() or an ungated libSpikeRun call could ship
without reddening check_all --quick, and without waiting on brs-node.

This stage keeps the SHIPPED SOURCE:

  * source/lib_flag.brs — libBaseUrl() returns exactly ""
  * source/main.brs — RunScreenSaver gates libSpikeRun on libBaseUrl() <> ""
  * source/lib_boot.brs — libSpikeRun early-returns when base = ""

No live HTTPS. No S3b-dev. No CDN host standup. No deploy.

Usage:
  python tools/sim/lib_dormant_contract.py
  python tools/sim/lib_dormant_contract.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FLAG_BRS = os.path.join(ROOT, "source", "lib_flag.brs")
MAIN_BRS = os.path.join(ROOT, "source", "main.brs")
BOOT_BRS = os.path.join(ROOT, "source", "lib_boot.brs")

FLAG_RE = re.compile(
    r"function\s+libBaseUrl\s*\(\s*\)\s+as\s+string\s*\n"
    r"\s*return\s+\"\"\s*\n"
    r"end\s+function",
    re.I,
)
# Non-empty HTTPS (or any non-empty) return — the silent enablement class.
FLAG_LIVE_RE = re.compile(
    r"function\s+libBaseUrl\s*\(\s*\)\s+as\s+string\s*\n"
    r"\s*return\s+\"[^\"]+\"\s*\n"
    r"end\s+function",
    re.I,
)
MAIN_GATE_RE = re.compile(
    r"sub\s+RunScreenSaver\s*\(\s*\)\s*\n"
    r"\s*if\s+libBaseUrl\s*\(\s*\)\s*<>\s*\"\"\s+then\s+libSpikeRun\s*\(\s*libDevTransport\s*\(\s*\)\s*\)\s*\n"
    r"\s*runAquarium\s*\(\s*\)\s*\n"
    r"end\s+sub",
    re.I,
)
# Ungated spike at screensaver entry — must stay absent.
MAIN_UNGATED_RE = re.compile(
    r"sub\s+RunScreenSaver\s*\(\s*\)\s*\n"
    r"\s*libSpikeRun\s*\(",
    re.I,
)
SPIKE_EARLY_RE = re.compile(
    r"sub\s+libSpikeRun\s*\(\s*tr\s+as\s+object\s*\)\s*\n"
    r"\s*base\s*=\s*libBaseUrl\s*\(\s*\)\s*\n"
    r"\s*if\s+base\s*=\s*\"\"\s+then\s+return\s*\n",
    re.I,
)


def check_flag(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not FLAG_RE.search(src):
        errors.append(
            "%s: libBaseUrl() must return \"\" (LIB-02 dormant / APPROVALS 34)"
            % label
        )
    if FLAG_LIVE_RE.search(src):
        errors.append(
            "%s: libBaseUrl() returns a non-empty URL "
            "(silent CDN enablement; S3b-dev + hosting still blocked)"
            % label
        )
    return errors


def check_main(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not MAIN_GATE_RE.search(src):
        errors.append(
            "%s: RunScreenSaver must gate libSpikeRun on libBaseUrl() <> \"\""
            % label
        )
    if MAIN_UNGATED_RE.search(src):
        errors.append(
            "%s: RunScreenSaver calls libSpikeRun ungated "
            "(dormant-path regression)"
            % label
        )
    return errors


def check_boot(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not SPIKE_EARLY_RE.search(src):
        errors.append(
            "%s: libSpikeRun must early-return when libBaseUrl() = \"\""
            % label
        )
    return errors


def check_tree() -> list[str]:
    errors: list[str] = []
    for path, checker, label in (
        (FLAG_BRS, check_flag, "source/lib_flag.brs"),
        (MAIN_BRS, check_main, "source/main.brs"),
        (BOOT_BRS, check_boot, "source/lib_boot.brs"),
    ):
        if not os.path.isfile(path):
            errors.append("MISSING %s" % label)
            continue
        src = open(path, encoding="utf-8").read()
        errors.extend(checker(src, label))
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

    good_flag = (
        "function libBaseUrl() as string\n"
        "    return \"\"\n"
        "end function\n"
    )
    one("shipped empty libBaseUrl PASSES", check_flag(good_flag, "plant"), False)

    live = good_flag.replace('return ""', 'return "https://cdn.example/lib/"')
    one("non-empty HTTPS libBaseUrl FAILS", check_flag(live, "plant"), True)

    http = good_flag.replace('return ""', 'return "http://lan/lib/"')
    one("non-empty cleartext libBaseUrl FAILS", check_flag(http, "plant"), True)

    good_main = (
        "sub RunScreenSaver()\n"
        "    if libBaseUrl() <> \"\" then libSpikeRun(libDevTransport())\n"
        "    runAquarium()\n"
        "end sub\n"
    )
    one("gated RunScreenSaver PASSES", check_main(good_main, "plant"), False)

    ungated = (
        "sub RunScreenSaver()\n"
        "    libSpikeRun(libDevTransport())\n"
        "    runAquarium()\n"
        "end sub\n"
    )
    one("ungated libSpikeRun FAILS", check_main(ungated, "plant"), True)

    good_boot = (
        "sub libSpikeRun(tr as object)\n"
        "    base = libBaseUrl()\n"
        "    if base = \"\" then return\n"
        "    print \"[lib] spike start \"; base\n"
        "end sub\n"
    )
    one("libSpikeRun early-return PASSES", check_boot(good_boot, "plant"), False)

    no_guard = (
        "sub libSpikeRun(tr as object)\n"
        "    base = libBaseUrl()\n"
        "    print \"[lib] spike start \"; base\n"
        "end sub\n"
    )
    one("libSpikeRun without empty-base return FAILS", check_boot(no_guard, "plant"), True)

    print("lib-dormant-contract selftest: %d/%d controls ok" % (n - bad, n))
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Pin LIB-02 dormant libBaseUrl=\"\" + gated spike contracts."
    )
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="Plant forged snippets only; do not read shipped source/.",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    errs = check_tree()
    if errs:
        print("LIB-DORMANT FAIL (%d):" % len(errs))
        for e in errs:
            print("  -", e)
        return 1
    print(
        "LIB-DORMANT PASS: libBaseUrl()=\"\" + RunScreenSaver gate + "
        "libSpikeRun empty-base return"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
