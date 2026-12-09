#!/usr/bin/env python3
"""Refuse a PASS claim on a REEF-09 mid-fan fixture without a real probe run.

Reads one or more pilot/fixtures/reef09_mid_fan_v*.txt files and exits
non-zero if any file asserts PASS while MEASURED_PROBE_RUN is not yes, or
while BEFORE_TRIS / AFTER_TRIS are empty / non-numeric. Invented density
numbers are not accepted.

Usage:
  python tools/webgl/pilot/reef09_mid_fan_check.py
  python tools/webgl/pilot/reef09_mid_fan_check.py --fixture PATH
  python tools/webgl/pilot/reef09_mid_fan_check.py --all
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE_DIR = os.path.join(HERE, "fixtures")
DEFAULT = os.path.join(FIXTURE_DIR, "reef09_mid_fan_v1.txt")


def parse(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("VERDICT:"):
                out["VERDICT"] = s[len("VERDICT:"):].strip()
                continue
            if "=" in s:
                k, _, v = s.partition("=")
                out[k.strip()] = v.strip()
    return out


def is_number(s: str) -> bool:
    return bool(re.fullmatch(r"[-+]?\d+(\.\d+)?", s or ""))


def check_one(path: str) -> int:
    if not os.path.isfile(path):
        print("MISSING fixture:", path)
        return 2
    d = parse(path)
    verdict = d.get("VERDICT", "")
    run = (d.get("MEASURED_PROBE_RUN") or "").lower()
    before = d.get("BEFORE_TRIS", "")
    after = d.get("AFTER_TRIS", "")
    print("fixture:", path)
    print("MEASURED_PROBE_RUN=%s" % run)
    print("BEFORE_TRIS=%r AFTER_TRIS=%r" % (before, after))
    print("VERDICT:", verdict or "(none)")

    # Affirmative PASS only: the whole verdict token starts with PASS.
    # A refuse line that says "do not claim PASS" must not trip this.
    claims_pass = bool(re.match(r"PASS\b", verdict, re.I))
    if not claims_pass:
        print("OK: no PASS claim (stub/refuse is legal)")
        return 0

    bad = []
    if run != "yes":
        bad.append("MEASURED_PROBE_RUN must be 'yes' to claim PASS (got %r)" % run)
    if not is_number(before):
        bad.append("BEFORE_TRIS must be numeric from a probe (got %r)" % before)
    if not is_number(after):
        bad.append("AFTER_TRIS must be numeric from a probe (got %r)" % after)
    if bad:
        print("REFUSED PASS:")
        for b in bad:
            print(" -", b)
        return 1
    print("OK: PASS claim carries measured probe fields")
    return 0



def selftest() -> int:
    """Real fixtures PASS; forged PASS without MEASURED_PROBE_RUN=yes refused."""
    import tempfile
    paths = sorted(glob.glob(os.path.join(FIXTURE_DIR, "reef09_mid_fan_v*.txt"))) or [DEFAULT]
    for path in paths:
        if check_one(path) != 0:
            print("SELFTEST FAIL: real fixture does not PASS:", path)
            return 1
    d = parse(paths[0])
    lines = ["VERDICT: PASS forged", "MEASURED_PROBE_RUN=no"]
    for k, v in d.items():
        if k in ("VERDICT", "MEASURED_PROBE_RUN"):
            continue
        lines.append("%s=%s" % (k, v))
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write(chr(10).join(lines) + chr(10))
    try:
        rc = check_one(path)
    finally:
        os.unlink(path)
    if rc == 0:
        print("SELFTEST FAIL: forged PASS accepted")
        return 1
    print("reef09_mid_fan_check --selftest PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", default=None,
                    help="single fixture path (default: v1 when not --all)")
    ap.add_argument("--all", action="store_true",
                    help="check every fixtures/reef09_mid_fan_v*.txt")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.all:
        paths = sorted(glob.glob(os.path.join(FIXTURE_DIR, "reef09_mid_fan_v*.txt")))
        if not paths:
            print("MISSING: no reef09_mid_fan_v*.txt under", FIXTURE_DIR)
            return 2
    elif args.fixture:
        paths = [args.fixture]
    else:
        paths = [DEFAULT]

    rc = 0
    for i, path in enumerate(paths):
        if i:
            print("---")
        r = check_one(path)
        if r != 0:
            rc = r
    return rc


if __name__ == "__main__":
    sys.exit(main())
