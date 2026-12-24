#!/usr/bin/env python3
"""Refuse a PASS claim on the FISH-ART-10 regime ledger without measured fields.

Pins pilot/fixtures/fish_art10_regime_ledger_v1.txt — the 3 true in-domain art-lane
species (garibaldi_damselfish, mandarin_fish, stripebelly_puffer) measured under
eye_regime_pair's TURN2 / MISCUT regimes. Invented ratios are not accepted.
MISCUT must stay bannered as the v64 fact-4 instrument artifact (REPRODUCES=YES).

Default also re-runs eye_regime_pair's TURN2 path live against shipped sheets for
all three art-lane species, plus MISCUT for garibaldi + mandarin, so a silent
sheet drift reddens QUICK (Joshua lock 1a, authorized 2026-12-09 America/Phoenix).
stripebelly MISCUT stays fixture-pinned: the 5-way mis-cut of its swim sheet
MemoryErrors on constrained hosts; desktop attestation is
`.venv/bin/python tools/webgl/pilot/eye_regime_pair.py stripebelly_puffer`.
Does NOT paint or promote art.

Usage:
  python tools/webgl/pilot/fish_art10_regime_ledger_check.py
  python tools/webgl/pilot/fish_art10_regime_ledger_check.py --fixture PATH
  python tools/webgl/pilot/fish_art10_regime_ledger_check.py --fixture-only
  python tools/webgl/pilot/fish_art10_regime_ledger_check.py --selftest
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FISH = os.path.join(ROOT, "images", "fish")
DEFAULT = os.path.join(HERE, "fixtures", "fish_art10_regime_ledger_v1.txt")

# Measured 2026-12-24 via eye_regime_pair after v0.25.50 symmetric centered turn2 re-film
# (GARIBALDI/MANDARIN/PUFFER TURN2 remeasured; stripebelly_puffer TURN2 healed to PASS;
# MISCUT pins on 12-cell swim sheets unchanged).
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
    "GARIBALDI_TURN2_HEAD": "83.8",
    "GARIBALDI_TURN2_RING": "111.2",
    "GARIBALDI_TURN2_RATIO": "1.327",
    "GARIBALDI_TURN2_NATIVE": "0.83",
    "GARIBALDI_MISCUT_HEAD": "89.0",
    "GARIBALDI_MISCUT_RATIO": "0.953",
    "GARIBALDI_MISCUT_NATIVE": "13.17",
    "GARIBALDI_MISCUT_REPRODUCES": "YES",
    "MANDARIN_TURN2_VERDICT": "FAIL",
    "MANDARIN_TURN2_HEAD": "83.1",
    "MANDARIN_TURN2_RING": "99.7",
    "MANDARIN_TURN2_RATIO": "1.2",
    "MANDARIN_TURN2_NATIVE": "2.0",
    "MANDARIN_MISCUT_HEAD": "91.1",
    "MANDARIN_MISCUT_RATIO": "0.853",
    "MANDARIN_MISCUT_NATIVE": "4.67",
    "MANDARIN_MISCUT_REPRODUCES": "YES",
    "PUFFER_TURN2_VERDICT": "PASS",
    "PUFFER_TURN2_HEAD": "96.9",
    "PUFFER_TURN2_RING": "102.4",
    "PUFFER_TURN2_RATIO": "1.056",
    "PUFFER_TURN2_NATIVE": "0.5",
    "PUFFER_MISCUT_HEAD": "109.7",
    "PUFFER_MISCUT_RATIO": "0.931",
    "PUFFER_MISCUT_NATIVE": "4.33",
    "PUFFER_MISCUT_REPRODUCES": "YES",
}

ART_LANE = [
    ("garibaldi_damselfish", "GARIBALDI"),
    ("mandarin_fish", "MANDARIN"),
    ("stripebelly_puffer", "PUFFER"),
]
# MISCUT live is required only where the instrument finishes on constrained hosts.
# stripebelly MISCUT MemoryErrors (fixture + desktop attestation cover it).
MISCUT_LIVE = ("garibaldi_damselfish", "mandarin_fish")

V64_FACT4 = {
    "garibaldi_damselfish": (89.0, 0.95, 13.2),
    "mandarin_fish": (91.1, 0.85, 4.7),
    "stripebelly_puffer": (109.7, 0.93, 4.3),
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


def _load_mod(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load %s from %s" % (name, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_probe():
    """Load eye_readability_probe; missing PIL/scipy fails closed (not a soft skip)."""
    try:
        return _load_mod("erp_art10", os.path.join(HERE, "eye_readability_probe.py"))
    except ModuleNotFoundError as e:
        raise RuntimeError(
            "LIVE REFUSED: eye_regime_pair deps missing (%s). "
            "Install project venv with Pillow+scipy, or run with --fixture-only."
            % e.name
        ) from e


def _fields(m: dict) -> dict:
    d = m.get("disc") or {}
    return {
        "verdict": m.get("verdict"),
        "head": m.get("head_mean_luma"),
        "ring": d.get("ring_luma"),
        "ratio": d.get("ring_over_head"),
        "r": d.get("r"),
    }


def _num_close(got, want: str, places: int) -> bool:
    try:
        return round(float(got), places) == round(float(want), places)
    except (TypeError, ValueError):
        return False


def _native(probe, r) -> float | None:
    if not isinstance(r, (int, float)):
        return None
    return round(float(r) / float(probe.UP), 2)


def check_live() -> int:
    """Re-measure art-lane TURN2 (+ MISCUT where host-safe) against PIN."""
    try:
        probe = _load_probe()
    except RuntimeError as e:
        print(str(e))
        return 1

    bad: list[str] = []
    for stem, prefix in ART_LANE:
        t2 = os.path.join(FISH, "turn2_%s_r.png" % stem)
        if not os.path.isfile(t2):
            bad.append("MISSING TURN2 sheet %s" % t2)
            continue
        try:
            f = _fields(probe.measure_cell(probe.load_cell(t2)))
        except Exception as e:  # noqa: BLE001 — fail closed with the instrument error
            bad.append("%s TURN2 measure failed: %s" % (stem, e))
            continue
        native = _native(probe, f["r"])
        print(
            "LIVE TURN2 %s: verdict=%s head=%s ring=%s ratio=%s native=%s"
            % (stem, f["verdict"], f["head"], f["ring"], f["ratio"], native)
        )
        want_v = PIN["%s_TURN2_VERDICT" % prefix]
        if f["verdict"] != want_v:
            bad.append("%s TURN2 verdict %r != pin %r" % (stem, f["verdict"], want_v))
        if not _num_close(f["head"], PIN["%s_TURN2_HEAD" % prefix], 1):
            bad.append(
                "%s TURN2 head %r != pin %s"
                % (stem, f["head"], PIN["%s_TURN2_HEAD" % prefix])
            )
        if not _num_close(f["ring"], PIN["%s_TURN2_RING" % prefix], 1):
            bad.append(
                "%s TURN2 ring %r != pin %s"
                % (stem, f["ring"], PIN["%s_TURN2_RING" % prefix])
            )
        if not _num_close(f["ratio"], PIN["%s_TURN2_RATIO" % prefix], 3):
            bad.append(
                "%s TURN2 ratio %r != pin %s"
                % (stem, f["ratio"], PIN["%s_TURN2_RATIO" % prefix])
            )
        if native is None or not _num_close(
            native, PIN["%s_TURN2_NATIVE" % prefix], 2
        ):
            bad.append(
                "%s TURN2 native %r != pin %s"
                % (stem, native, PIN["%s_TURN2_NATIVE" % prefix])
            )

    for stem in MISCUT_LIVE:
        prefix = dict(ART_LANE)[stem]
        sw = os.path.join(FISH, "%s_r.png" % stem)
        if not os.path.isfile(sw):
            bad.append("MISSING SWIM sheet %s" % sw)
            continue
        try:
            f = _fields(probe.measure_cell(probe.load_cell(sw)))
        except MemoryError:
            bad.append(
                "%s MISCUT MemoryError — host cannot attest; "
                "rerun on desktop or free RAM" % stem
            )
            continue
        except Exception as e:  # noqa: BLE001
            bad.append("%s MISCUT measure failed: %s" % (stem, e))
            continue
        native = _native(probe, f["r"])
        quoted_head, _quoted_ratio, quoted_r = V64_FACT4[stem]
        hit = (
            f["head"] == quoted_head
            and native is not None
            and abs(native - quoted_r) < 0.15
        )
        print(
            "LIVE MISCUT %s: head=%s ratio=%s native=%s REPRODUCES=%s"
            % (stem, f["head"], f["ratio"], native, "YES" if hit else "NO")
        )
        if not _num_close(f["head"], PIN["%s_MISCUT_HEAD" % prefix], 1):
            bad.append(
                "%s MISCUT head %r != pin %s"
                % (stem, f["head"], PIN["%s_MISCUT_HEAD" % prefix])
            )
        if not _num_close(f["ratio"], PIN["%s_MISCUT_RATIO" % prefix], 3):
            bad.append(
                "%s MISCUT ratio %r != pin %s"
                % (stem, f["ratio"], PIN["%s_MISCUT_RATIO" % prefix])
            )
        if native is None or not _num_close(
            native, PIN["%s_MISCUT_NATIVE" % prefix], 2
        ):
            bad.append(
                "%s MISCUT native %r != pin %s"
                % (stem, native, PIN["%s_MISCUT_NATIVE" % prefix])
            )
        if not hit or PIN["%s_MISCUT_REPRODUCES" % prefix] != "YES":
            bad.append("%s MISCUT must REPRODUCE v64 fact 4 (got hit=%s)" % (stem, hit))

    print(
        "LIVE POLICY: stripebelly_puffer MISCUT stays fixture-pinned "
        "(MemoryError on constrained hosts); desktop attestation: "
        "eye_regime_pair.py stripebelly_puffer"
    )

    if bad:
        print("LIVE REFUSED:")
        for b in bad:
            print(" -", b)
        return 1

    print(
        "OK: live eye_regime_pair TURN2 x3 + MISCUT garibaldi/mandarin match ledger pins"
    )
    return 0


def _write_tmp(text: str) -> str:
    fd, path = tempfile.mkstemp(prefix="art10_ledger_", suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def selftest() -> int:
    """Planted controls: fixture PASS; forged ratio FAIL; dropped MISCUT FAIL."""
    with open(DEFAULT, encoding="utf-8") as f:
        live = f.read()

    cases = []
    # 1) live fixture must PASS (fixture-only; live sheet path is the sibling stage)
    rc = check_fixture(DEFAULT)
    cases.append(("fixture_pass", rc == 0))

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
    ap.add_argument(
        "--fixture-only",
        action="store_true",
        help="skip live eye_regime_pair re-measure (fixture pin fields only)",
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
