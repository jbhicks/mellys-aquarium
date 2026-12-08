#!/usr/bin/env python3
"""Refuse a PASS claim on the REEF-09 mid-fan fixture without a real probe run.

Reads pilot/fixtures/reef09_mid_fan_v1.txt and exits non-zero if the file
asserts PASS while MEASURED_PROBE_RUN is not yes, or while BEFORE_TRIS /
AFTER_TRIS are empty / non-numeric. Invented density numbers are not accepted.

Usage:
  python tools/webgl/pilot/reef09_mid_fan_check.py
  python tools/webgl/pilot/reef09_mid_fan_check.py --fixture PATH
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "fixtures", "reef09_mid_fan_v1.txt")


def parse(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    verdict = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("VERDICT:"):
                verdict = s[len("VERDICT:"):].strip()
                out["VERDICT"] = verdict
                continue
            if "=" in s:
                k, _, v = s.partition("=")
                out[k.strip()] = v.strip()
    return out


def is_number(s: str) -> bool:
    return bool(re.fullmatch(r"[-+]?\d+(\.\d+)?", s or ""))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", default=DEFAULT)
    args = ap.parse_args()
    if not os.path.isfile(args.fixture):
        print("MISSING fixture:", args.fixture)
        return 2
    d = parse(args.fixture)
    verdict = d.get("VERDICT", "")
    run = (d.get("MEASURED_PROBE_RUN") or "").lower()
    before = d.get("BEFORE_TRIS", "")
    after = d.get("AFTER_TRIS", "")
    print("fixture:", args.fixture)
    print("MEASURED_PROBE_RUN=%s" % run)
    print("BEFORE_TRIS=%r AFTER_TRIS=%r" % (before, after))
    print("VERDICT:", verdict or "(none)")

    # Affirmative PASS only: the whole verdict token starts with PASS.
    # A refuse line that says "do not claim PASS" must not trip this.
    claims_pass = bool(re.match(r"PASS\b", verdict, re.I))
    if not claims_pass:
        print("OK: no PASS claim (stub/refuse is legal)")
        return 0

    # PASS path — every measured field must be present from a real run.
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


if __name__ == "__main__":
    sys.exit(main())
