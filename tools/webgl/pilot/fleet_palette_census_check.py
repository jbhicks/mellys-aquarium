#!/usr/bin/env python3
"""Refuse a PASS claim on the FLEET-01 Hawaii palette census without measured fields.

Pins pilot/fixtures/fleet_palette_census_v3.txt — the 24-species method-v2
body-pixel hue census (frame 6, equal-species weighted). Invented fleet totals
are not accepted. Optionally re-runs fleet_palette_census.census() live and
compares 1-decimal percentages so a silent sheet pigment drift reddens the suite.

Does NOT rename garibaldi display strings (human-gated device bytes).
Does NOT re-tone art / re-open V-74 (tone-fidelity already owns that residue).

Usage:
  python tools/webgl/pilot/fleet_palette_census_check.py
  python tools/webgl/pilot/fleet_palette_census_check.py --fixture PATH
  python tools/webgl/pilot/fleet_palette_census_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "fixtures", "fleet_palette_census_v3.txt")

# Measured 2026-12-08 America/Phoenix on tip e7fa161 via fleet_palette_census.py 6.
# Matches the 2026-12-02 post-F12 story table at 1-decimal %.
PIN = {
    "MEASURED_PROBE_RUN": "yes",
    "INSTRUMENT": "fleet_palette_census.py",
    "METHOD": "v2",
    "FRAME": "6",
    "WEIGHTING": "equal-species",
    "SPECIES_N": "24",
    "MEAN_CELL_H": "66",
    "YO_PCT": "34.8",
    "GREEN_PCT": "11.2",
    "CYAN_PCT": "21.6",
    "BLUE_VIOLET_PCT": "3.5",
    "PINK_PCT": "2.4",
    "RED_PCT": "8.3",
    "WHITE_GREY_PCT": "16.1",
    "DARK_PCT": "2.1",
    "TARGET_YO": "OPEN",
    "TARGET_GREEN": "OK",
    "TARGET_CYAN": "OK",
    "TARGET_PINK": "OPEN",
    "TARGET_RED": "OK",
    "TARGETS_MET": "3/5",
    "V74_TONE_RESIDUE": "CLOSED",
    "GARIBALDI_DISPLAY_RENAME": "QUEUED_HUMAN_GATED",
}

CATS = [
    "yellow/orange",
    "green",
    "cyan/blue",
    "blue/violet",
    "magenta/pink",
    "red",
    "white/grey",
    "dark",
]
PCT_KEYS = [
    "YO_PCT",
    "GREEN_PCT",
    "CYAN_PCT",
    "BLUE_VIOLET_PCT",
    "PINK_PCT",
    "RED_PCT",
    "WHITE_GREY_PCT",
    "DARK_PCT",
]


def parse(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("VERDICT:"):
                out["VERDICT"] = s[len("VERDICT:") :].strip()
                continue
            if "=" in s:
                k, _, v = s.partition("=")
                out[k.strip()] = v.strip()
    return out


def live_totals(frame: int = 6) -> tuple[int, int, dict[str, float]]:
    """Return (species_n, mean_cell_h, {band: pct_1dec}) from shipped sheets."""
    # Import beside this file so the suite does not need package install.
    sys.path.insert(0, HERE)
    from fleet_palette_census import census  # noqa: WPS433

    rows = census(frame)
    tot = np.zeros(len(CATS))
    hs: list[int] = []
    for _stem, share, ch in rows:
        if share is None:
            continue
        hs.append(int(ch))
        tot += np.array([share[c] for c in CATS], dtype=float)
    if not hs:
        raise RuntimeError("census returned zero species")
    tot /= tot.sum()
    pcts = {k: round(100.0 * float(v), 1) for k, v in zip(PCT_KEYS, tot)}
    return len(hs), int(round(float(np.mean(hs)))), pcts


def check_fixture(path: str, live: bool = True) -> int:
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

    bad: list[str] = []
    for k, want in PIN.items():
        got = d.get(k, "")
        if got != want:
            bad.append("%s must be %r (got %r)" % (k, want, got))

    # Target flags must agree with the pinned percentages (no silent flip).
    try:
        yo = float(d.get("YO_PCT", "nan"))
        green = float(d.get("GREEN_PCT", "nan"))
        cyan = float(d.get("CYAN_PCT", "nan"))
        pink = float(d.get("PINK_PCT", "nan"))
        red = float(d.get("RED_PCT", "nan"))
        if (yo > 30) != (d.get("TARGET_YO") == "OPEN"):
            bad.append("TARGET_YO inconsistent with YO_PCT=%s" % yo)
        if (green >= 8) != (d.get("TARGET_GREEN") == "OK"):
            bad.append("TARGET_GREEN inconsistent with GREEN_PCT=%s" % green)
        if (cyan >= 12) != (d.get("TARGET_CYAN") == "OK"):
            bad.append("TARGET_CYAN inconsistent with CYAN_PCT=%s" % cyan)
        if (pink < 5) != (d.get("TARGET_PINK") == "OPEN"):
            bad.append("TARGET_PINK inconsistent with PINK_PCT=%s" % pink)
        if (red >= 4) != (d.get("TARGET_RED") == "OK"):
            bad.append("TARGET_RED inconsistent with RED_PCT=%s" % red)
    except ValueError:
        bad.append("target percentage fields not numeric")

    if live:
        try:
            n, mean_h, pcts = live_totals(int(d.get("FRAME", "6")))
        except Exception as exc:  # noqa: BLE001 — surface instrument faults
            print("LIVE census failed:", exc)
            return 1
        if str(n) != d.get("SPECIES_N"):
            bad.append("live SPECIES_N=%s != fixture %s" % (n, d.get("SPECIES_N")))
        if str(mean_h) != d.get("MEAN_CELL_H"):
            bad.append("live MEAN_CELL_H=%s != fixture %s" % (mean_h, d.get("MEAN_CELL_H")))
        for k in PCT_KEYS:
            got = pcts[k]
            want = float(d[k])
            if got != want:
                bad.append("live %s=%.1f != fixture %s" % (k, got, d[k]))

    if bad:
        print("REFUSED PASS:")
        for b in bad:
            print(" -", b)
        return 1

    print("OK: PASS claim carries measured FLEET-01 Hawaii palette census pins")
    print(
        "  species=%s mean_cellH=%s y/o=%s pink=%s targets=%s (V-74 residue=%s; rename=%s)"
        % (
            d["SPECIES_N"],
            d["MEAN_CELL_H"],
            d["YO_PCT"],
            d["PINK_PCT"],
            d["TARGETS_MET"],
            d["V74_TONE_RESIDUE"],
            d["GARIBALDI_DISPLAY_RENAME"],
        )
    )
    return 0


def _write_tmp(text: str) -> str:
    fd, path = tempfile.mkstemp(prefix="fleet_palette_", suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def selftest() -> int:
    """Planted controls: live PASS; forged y/o FAIL; rename-touched FAIL."""
    with open(DEFAULT, encoding="utf-8") as f:
        live = f.read()

    cases = []
    # 1) live fixture must PASS (includes live sheet re-measure)
    rc = check_fixture(DEFAULT, live=True)
    cases.append(("live_pass", rc == 0))

    # 2) forged yellow/orange total must FAIL (even without live compare)
    forged = re.sub(r"^YO_PCT=.*$", "YO_PCT=29.9", live, flags=re.M)
    # Keep TARGET_YO=OPEN so the inconsistency OR pin mismatch both refuse.
    p = _write_tmp(forged)
    try:
        rc = check_fixture(p, live=False)
        cases.append(("forged_yo_fail", rc == 1))
    finally:
        os.unlink(p)

    # 3) claiming the garibaldi rename executed must FAIL (still human-gated)
    renamed = re.sub(
        r"^GARIBALDI_DISPLAY_RENAME=.*$",
        "GARIBALDI_DISPLAY_RENAME=DONE",
        live,
        flags=re.M,
    )
    p = _write_tmp(renamed)
    try:
        rc = check_fixture(p, live=False)
        cases.append(("rename_claim_fail", rc == 1))
    finally:
        os.unlink(p)

    ok = all(v for _, v in cases)
    print("---")
    print(
        "fleet_palette_census_check selftest: %s (%d of %d checks)"
        % ("PASS" if ok else "FAIL", sum(1 for _, v in cases if v), len(cases))
    )
    for name, v in cases:
        print("  %s: %s" % (name, "PASS" if v else "FAIL"))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", default=DEFAULT)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument(
        "--no-live",
        action="store_true",
        help="skip live sheet re-measure (fixture pin fields only)",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    return check_fixture(args.fixture, live=not args.no_live)


if __name__ == "__main__":
    sys.exit(main())
