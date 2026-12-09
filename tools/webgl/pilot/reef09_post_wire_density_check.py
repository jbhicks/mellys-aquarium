#!/usr/bin/env python3
"""Refuse a PASS claim on the REEF-09 post-wire density close-out without measured fields.

Pins the V-72=E close-out census in pilot/fixtures/reef09_post_wire_density_v1.txt:
  mid 3×8 tris cutouts, far 3×8 tris cutouts, near [3,26] FanCoralSkin at 44998 tris,
  FAN_CARDS=6, page-load certificate CLEAN. Invented density numbers are not accepted.

Usage:
  python tools/webgl/pilot/reef09_post_wire_density_check.py
  python tools/webgl/pilot/reef09_post_wire_density_check.py --fixture PATH
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "fixtures", "reef09_post_wire_density_v1.txt")

# Measured on josh-desktop 2026-12-08 against tip cd128d7 (cert CLEAN).
PIN = {
    "MEASURED_PROBE_RUN": "yes",
    "PAGE_LOAD_CERTIFICATE": "1",
    "PAGE_LOAD_CERT": "CLEAN",
    "FAN_CARDS": "6",
    "BAND_MID_INSTANCES": "3",
    "BAND_MID_TRIS_TOTAL": "24",
    "BAND_MID_TRIS_EACH": "8,8,8",
    "BAND_MID_CUTOUT_TRUE": "3",
    "BAND_FAR_INSTANCES": "3",
    "BAND_FAR_TRIS_TOTAL": "24",
    "BAND_FAR_TRIS_EACH": "8,8,8",
    "BAND_FAR_CUTOUT_TRUE": "3",
    "BAND_NEAR_INSTANCES": "1",
    "BAND_NEAR_TRIS_TOTAL": "44998",
    "BAND_NEAR_XZ": "3,26",
    "BAND_NEAR_CUTOUT": "false",
}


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


def main_check(path: str) -> int:
    d = parse(path)
    verdict = d.get("VERDICT", "")
    print("fixture:", path)
    print("VERDICT:", verdict or "(none)")

    claims_pass = bool(re.match(r"PASS\b", verdict, re.I))
    if not claims_pass:
        print("OK: no PASS claim (stub/refuse is legal)")
        return 0

    bad = []
    for k, want in PIN.items():
        got = d.get(k, "")
        if got != want:
            bad.append("%s must be %r (got %r)" % (k, want, got))

    mid_want = {(-20.0, 12.0), (24.0, -2.0), (11.0, -11.0)}
    far_want = {(-6.0, -16.0), (14.0, -28.0), (-8.0, -30.0)}

    def xz_set(s: str):
        out = set()
        for part in (s or "").split(";"):
            part = part.strip()
            if not part:
                continue
            a, b = part.split(",", 1)
            out.add((float(a), float(b)))
        return out

    mid_got = xz_set(d.get("BAND_MID_XZ", ""))
    far_got = xz_set(d.get("BAND_FAR_XZ", ""))
    if mid_got != mid_want:
        bad.append("BAND_MID_XZ mismatch: got %s want %s" % (sorted(mid_got), sorted(mid_want)))
    if far_got != far_want:
        bad.append("BAND_FAR_XZ mismatch: got %s want %s" % (sorted(far_got), sorted(far_want)))

    if bad:
        print("REFUSED PASS:")
        for b in bad:
            print(" -", b)
        return 1

    print("OK: PASS claim carries measured post-wire census pins")
    print("  mid tris_total=%s far tris_total=%s near=%s@%s"
          % (d["BAND_MID_TRIS_TOTAL"], d["BAND_FAR_TRIS_TOTAL"],
             d["BAND_NEAR_TRIS_TOTAL"], d["BAND_NEAR_XZ"]))
    return 0


def selftest() -> int:
    import tempfile
    if main_check(DEFAULT) != 0:
        print("SELFTEST FAIL: real fixture does not PASS")
        return 1
    d = parse(DEFAULT)
    lines = ["VERDICT: PASS forged"]
    for k, v in d.items():
        if k == "VERDICT":
            continue
        if k == "BAND_NEAR_TRIS_TOTAL":
            v = "1"
        lines.append("%s=%s" % (k, v))
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    try:
        rc = main_check(path)
    finally:
        os.unlink(path)
    if rc == 0:
        print("SELFTEST FAIL: forged near-tris PASS was accepted")
        return 1
    print("reef09_post_wire_density --selftest PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", default=DEFAULT)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    path = args.fixture
    if not os.path.isfile(path):
        print("MISSING fixture:", path)
        return 2
    return main_check(path)


if __name__ == "__main__":
    sys.exit(main())
