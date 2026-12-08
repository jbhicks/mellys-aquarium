#!/usr/bin/env python3
"""Refuse a PASS claim on the FISH-ART-03 hole/dust/clip census without measured fields.

Pins pilot/fixtures/fish_art03_holes_census_v1.txt — sheet_holes_probe fleet
census (24 species, 0 fail, 48/48 clean, dust/body/big/hard-edge all 0) plus
clip_rim_probe READING (resample fringe none, interior shading clip none).

Default also re-runs both instruments against live shipped sheets so a silent
dust/clip regression reddens the QUICK suite without waiting for --full
fish_gate. Does NOT rewrite art. Does NOT run render_holes_probe (browser SILs)
or the simulator-composite clause (human/device gate).

Usage:
  python tools/webgl/pilot/fish_art03_holes_census_check.py
  python tools/webgl/pilot/fish_art03_holes_census_check.py --fixture PATH
  python tools/webgl/pilot/fish_art03_holes_census_check.py --fixture-only
  python tools/webgl/pilot/fish_art03_holes_census_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DEFAULT = os.path.join(HERE, "fixtures", "fish_art03_holes_census_v1.txt")
PY = sys.executable

# Remeasured 2026-12-08 on tip e7fa161 (America/Phoenix afternoon).
PIN = {
    "MEASURED_PROBE_RUN": "yes",
    "INSTRUMENT_SHEET": "sheet_holes_probe.py",
    "INSTRUMENT_RIM": "clip_rim_probe.py",
    "TIP_SHA": "e7fa1616314ee65b927fc6eaf957518793ac4eb6",
    "SPECIES_N": "24",
    "FAIL_N": "0",
    "CLEAN_SHEETS": "48",
    "CLEAN_OF": "48",
    "DUST_TOTAL": "0",
    "BODY_TOTAL": "0",
    "BIG_TOTAL": "0",
    "HARD_EDGE_SHEETS": "0",
    "SWIM_CELL_COUNT": "12",
    "TURN_CELL_COUNT": "3",
    "CLIP_RESAMPLE_FRINGE": "none",
    "CLIP_INTERIOR_SHADING": "none",
    "SPECIES_ROSTER": (
        "achilles_tang,anthias,cleaner_wrasse,clown_wrasse,convict_tang,"
        "flame_angel,garibaldi_damselfish,green_chromis,hawaiian_sergeant,"
        "humuhumu,mandarin_fish,milletseed_butterfly,moorish_idol,"
        "ornate_butterfly,pacific_blue_tang,parrotfish,pink_maomao,"
        "pyramid_butterfly,queen_angelfish,raccoon_butterfly,saddle_wrasse,"
        "spotfin,stripebelly_puffer,yellow_tang"
    ),
}

SHEET_SUMMARY_RE = re.compile(
    r"holes \(sheet space\): (\d+) species checked, (\d+) fail"
)
CLEAN_RE = re.compile(r"clean sheets \((\d+)/(\d+)\)")
FRINGE_RE = re.compile(
    r"RESAMPLE FRINGE \(fix = pilot_bake\.downscale, one re-bake of the "
    r"affected species\): (.+)"
)
INTERIOR_RE = re.compile(
    r"REAL INTERIOR SHADING CLIP \(fix = the rig or the skin\): (.+)"
)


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

    roster = [s for s in d.get("SPECIES_ROSTER", "").split(",") if s]
    if len(roster) != int(PIN["SPECIES_N"]):
        bad.append(
            "SPECIES_ROSTER length %d must equal SPECIES_N %s"
            % (len(roster), PIN["SPECIES_N"])
        )
    if roster != sorted(roster):
        bad.append("SPECIES_ROSTER must be sorted alphabetically")

    if bad:
        print("REFUSED PASS:")
        for b in bad:
            print(" -", b)
        return 1

    print("OK: PASS claim carries measured FISH-ART-03 holes census pins")
    print(
        "  species=%s fail=%s clean=%s/%s dust=%s rim_fringe=%s interior=%s"
        % (
            d["SPECIES_N"],
            d["FAIL_N"],
            d["CLEAN_SHEETS"],
            d["CLEAN_OF"],
            d["DUST_TOTAL"],
            d["CLIP_RESAMPLE_FRINGE"],
            d["CLIP_INTERIOR_SHADING"],
        )
    )
    return 0


def _run(cmd: list[str]) -> tuple[str, int]:
    p = subprocess.run(
        cmd,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return p.stdout, p.returncode


def check_live() -> int:
    """Re-run sheet_holes + clip_rim against shipped bytes; must match pins."""
    sheet_out, sheet_rc = _run([PY, os.path.join(HERE, "sheet_holes_probe.py")])
    print(sheet_out.rstrip())
    m = SHEET_SUMMARY_RE.search(sheet_out)
    c = CLEAN_RE.search(sheet_out)
    if not m or not c:
        print("LIVE REFUSED: sheet_holes summary lines missing")
        return 1
    species_n, fail_n = m.group(1), m.group(2)
    clean_n, clean_of = c.group(1), c.group(2)
    bad = []
    if species_n != PIN["SPECIES_N"]:
        bad.append("live SPECIES_N %s != pin %s" % (species_n, PIN["SPECIES_N"]))
    if fail_n != PIN["FAIL_N"] or sheet_rc != 0:
        bad.append(
            "live FAIL_N %s (rc=%s) != pin %s" % (fail_n, sheet_rc, PIN["FAIL_N"])
        )
    if clean_n != PIN["CLEAN_SHEETS"] or clean_of != PIN["CLEAN_OF"]:
        bad.append(
            "live clean %s/%s != pin %s/%s"
            % (clean_n, clean_of, PIN["CLEAN_SHEETS"], PIN["CLEAN_OF"])
        )

    rim_out, _rim_rc = _run([PY, os.path.join(HERE, "clip_rim_probe.py")])
    print(rim_out.rstrip())
    fr = FRINGE_RE.search(rim_out)
    inn = INTERIOR_RE.search(rim_out)
    if not fr or not inn:
        print("LIVE REFUSED: clip_rim READING lines missing")
        return 1
    fringe = fr.group(1).strip()
    interior = inn.group(1).strip()
    if fringe != PIN["CLIP_RESAMPLE_FRINGE"]:
        bad.append(
            "live CLIP_RESAMPLE_FRINGE %r != pin %r"
            % (fringe, PIN["CLIP_RESAMPLE_FRINGE"])
        )
    if interior != PIN["CLIP_INTERIOR_SHADING"]:
        bad.append(
            "live CLIP_INTERIOR_SHADING %r != pin %r"
            % (interior, PIN["CLIP_INTERIOR_SHADING"])
        )

    if bad:
        print("LIVE REFUSED:")
        for b in bad:
            print(" -", b)
        return 1
    print(
        "OK: live sheet_holes %s/%s fail=%s + clip_rim fringe=%s interior=%s"
        % (clean_n, clean_of, fail_n, fringe, interior)
    )
    return 0


def _write_tmp(text: str) -> str:
    fd, path = tempfile.mkstemp(prefix="art03_holes_", suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def selftest() -> int:
    """Planted controls: live PASS; forged clean count FAIL; dropped fringe FAIL."""
    with open(DEFAULT, encoding="utf-8") as f:
        live = f.read()

    cases = []
    rc = check_fixture(DEFAULT)
    cases.append(("fixture_pass", rc == 0))

    forged = re.sub(
        r"^CLEAN_SHEETS=.*$",
        "CLEAN_SHEETS=46",
        live,
        flags=re.M,
    )
    p = _write_tmp(forged)
    try:
        rc = check_fixture(p)
        cases.append(("forged_clean_fail", rc == 1))
    finally:
        os.unlink(p)

    dropped = re.sub(
        r"^CLIP_RESAMPLE_FRINGE=.*$",
        "CLIP_RESAMPLE_FRINGE=convict_tang",
        live,
        flags=re.M,
    )
    p = _write_tmp(dropped)
    try:
        rc = check_fixture(p)
        cases.append(("forged_fringe_fail", rc == 1))
    finally:
        os.unlink(p)

    ok = all(v for _, v in cases)
    print("---")
    print(
        "fish_art03_holes_census_check selftest: %s (%d of %d checks)"
        % ("PASS" if ok else "FAIL", sum(1 for _, v in cases if v), len(cases))
    )
    for name, v in cases:
        print("  %s: %s" % (name, "PASS" if v else "FAIL"))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", default=DEFAULT)
    ap.add_argument(
        "--fixture-only",
        action="store_true",
        help="skip live sheet_holes/clip_rim re-run",
    )
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    rc = check_fixture(args.fixture)
    if rc != 0:
        return rc
    if args.fixture_only:
        return 0
    return check_live()


if __name__ == "__main__":
    sys.exit(main())
