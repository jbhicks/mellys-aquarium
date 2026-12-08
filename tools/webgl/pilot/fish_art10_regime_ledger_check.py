#!/usr/bin/env python3
"""Refuse a PASS claim on the FISH-ART-10 regime ledger without measured fields.

Pins pilot/fixtures/fish_art10_regime_ledger_v1.txt — the 3 true in-domain art-lane
species (garibaldi_damselfish, mandarin_fish, stripebelly_puffer) measured under
eye_regime_pair's TURN2 / MISCUT regimes. Invented ratios are not accepted.
MISCUT must stay bannered as the v64 fact-4 instrument artifact (REPRODUCES=YES).

Does NOT run eye_regime_pair live (suite wiring of that runner is a human word).
Does NOT paint or promote art.

Usage:
  python tools/webgl/pilot/fish_art10_regime_ledger_check.py
  python tools/webgl/pilot/fish_art10_regime_ledger_check.py --fixture PATH
  python tools/webgl/pilot/fish_art10_regime_ledger_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "fixtures", "fish_art10_regime_ledger_v1.txt")

# Measured 2026-12-08 via eye_regime_pair (parent eye_regime_pair_v1.txt; tip b70f048
# remeasure confirmed garibaldi+mandarin TURN2/MISCUT; stripebelly TURN2).
PIN = {
    "MEASURED_PROBE_RUN": "yes",
    "INSTRUMENT": "eye_regime_pair.py",
    "PARENT_FIXTURE": "eye_regime_pair_v1.txt",
    "LAW_BAR": "1.35",
    "SPLITTER_TURN2_CELLS": "5",
    "SPLITTER_TURN2_HEAD_ON_CELL": "4",
    "RUNTIME_FRAMES": "12",
    "ART_LANE_SPECIES": "garibaldi_damselfish,mandarin_fish,stripebelly_puffer",
    "GARIBALDI_TURN2_VERDICT": "FAIL",
    "GARIBALDI_TURN2_HEAD": "82.5",
    "GARIBALDI_TURN2_RING": "110.1",
    "GARIBALDI_TURN2_RATIO": "1.334",
    "GARIBALDI_TURN2_NATIVE": "0.83",
    "GARIBALDI_MISCUT_HEAD": "89.0",
    "GARIBALDI_MISCUT_RATIO": "0.953",
    "GARIBALDI_MISCUT_NATIVE": "13.17",
    "GARIBALDI_MISCUT_REPRODUCES": "YES",
    "MANDARIN_TURN2_VERDICT": "FAIL",
    "MANDARIN_TURN2_HEAD": "83.1",
    "MANDARIN_TURN2_RING": "109.4",
    "MANDARIN_TURN2_RATIO": "1.317",
    "MANDARIN_TURN2_NATIVE": "1.0",
    "MANDARIN_MISCUT_HEAD": "91.1",
    "MANDARIN_MISCUT_RATIO": "0.853",
    "MANDARIN_MISCUT_NATIVE": "4.67",
    "MANDARIN_MISCUT_REPRODUCES": "YES",
    "PUFFER_TURN2_VERDICT": "FAIL",
    "PUFFER_TURN2_HEAD": "89.0",
    "PUFFER_TURN2_RING": "103.2",
    "PUFFER_TURN2_RATIO": "1.159",
    "PUFFER_TURN2_NATIVE": "0.67",
    "PUFFER_MISCUT_HEAD": "109.7",
    "PUFFER_MISCUT_RATIO": "0.931",
    "PUFFER_MISCUT_NATIVE": "4.33",
    "PUFFER_MISCUT_REPRODUCES": "YES",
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


def check_fixture(path: str) -> int:
    if not os.path.isfile(path):
        print("MISSING fixture:", path)
        return 2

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

    # Near-miss claim: garibaldi TURN2 sits under the 1.35 bar, not a remote miss.
    try:
        g_ratio = float(d.get("GARIBALDI_TURN2_RATIO", "nan"))
        bar = float(d.get("LAW_BAR", "nan"))
        if not (1.30 <= g_ratio < bar):
            bad.append(
                "garibaldi TURN2 ratio %s must be a near-miss under LAW_BAR %s"
                % (g_ratio, bar)
            )
    except ValueError:
        bad.append("garibaldi TURN2 ratio / LAW_BAR not numeric")

    if bad:
        print("REFUSED PASS:")
        for b in bad:
            print(" -", b)
        return 1

    print("OK: PASS claim carries measured FISH-ART-10 regime ledger pins")
    print(
        "  TURN2 ratios garibaldi=%s mandarin=%s puffer=%s (bar=%s); MISCUT all YES"
        % (
            d["GARIBALDI_TURN2_RATIO"],
            d["MANDARIN_TURN2_RATIO"],
            d["PUFFER_TURN2_RATIO"],
            d["LAW_BAR"],
        )
    )
    return 0


def _write_tmp(text: str) -> str:
    fd, path = tempfile.mkstemp(prefix="art10_ledger_", suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def selftest() -> int:
    """Planted controls: live PASS; forged ratio FAIL; dropped MISCUT FAIL."""
    with open(DEFAULT, encoding="utf-8") as f:
        live = f.read()

    cases = []
    # 1) live fixture must PASS
    rc = check_fixture(DEFAULT)
    cases.append(("live_pass", rc == 0))

    # 2) forged garibaldi ratio (re-quotes withdrawn 0.95 miscut as TURN2) must FAIL
    forged = re.sub(
        r"^GARIBALDI_TURN2_RATIO=.*$",
        "GARIBALDI_TURN2_RATIO=0.95",
        live,
        flags=re.M,
    )
    p = _write_tmp(forged)
    try:
        rc = check_fixture(p)
        cases.append(("forged_ratio_fail", rc == 1))
    finally:
        os.unlink(p)

    # 3) dropped MISCUT_REPRODUCES must FAIL
    dropped = re.sub(
        r"^GARIBALDI_MISCUT_REPRODUCES=.*$",
        "GARIBALDI_MISCUT_REPRODUCES=NO",
        live,
        flags=re.M,
    )
    p = _write_tmp(dropped)
    try:
        rc = check_fixture(p)
        cases.append(("miscut_banner_fail", rc == 1))
    finally:
        os.unlink(p)

    ok = all(v for _, v in cases)
    print("---")
    print(
        "fish_art10_regime_ledger_check selftest: %s (%d of %d checks)"
        % ("PASS" if ok else "FAIL", sum(1 for _, v in cases if v), len(cases))
    )
    for name, v in cases:
        print("  %s: %s" % (name, "PASS" if v else "FAIL"))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", default=DEFAULT)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    return check_fixture(args.fixture)


if __name__ == "__main__":
    sys.exit(main())
