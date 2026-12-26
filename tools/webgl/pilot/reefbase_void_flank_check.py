#!/usr/bin/env python3
"""Pin the V-16 / REEF-06e Option A flank-overhang void baseline (V-82 = A re-pin).

VERIFY-16 (SIGNED 2026-11-25, "Lift shadow floor") was measured on pre-Option-A
scenery. After V-82 = A (mild floor lift, human-signed 2026-12-24, APPROVALS rows
117 and 121), candidate A layers were promoted on fg_left/fg_right/mid_reef.
Re-pinned 2026-12-24: open middle sand unchanged and clean (0.13% < luma 25,
0 void-class blobs); full_day reef-base <25 share dropped 10.54% -> 2.99%
(21 -> 9 void blobs). Prior pre-lift pins live in git history and
pilot/fixtures/reef06_floor_lift_cand_v1.txt (ctrl block).

This stage:
  1. Attests pilot/fixtures/reefbase_void_option_a_v1.txt (invented numbers
     are refused).
  2. Re-runs reefbase_void_recheck on images/scenery/ and refuses unless the
     live composite matches those pins (silent scenery drift reddens the suite).

Does NOT bake, promote, or lift shadow floors.

Usage:
  python tools/webgl/pilot/reefbase_void_flank_check.py
  python tools/webgl/pilot/reefbase_void_flank_check.py --fixture PATH
  python tools/webgl/pilot/reefbase_void_flank_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT = os.path.join(HERE, "fixtures", "reefbase_void_option_a_v1.txt")
DEFAULT_SCENERY = os.path.join(ROOT, "images", "scenery")

# Measured 2026-12-25 on d801ef1 after v0.25.53 Option-A scenery slice polish (building on V-82 = A mild floor lift,
# APPROVALS row 121): open middle sand improved (0.13% -> 0.04%, 0 voids); full_day reef_base <25 improved
# (2.99% -> 2.95%, 9 -> 6 voids; static 3.45% -> 3.07%, 11 -> 4 voids).
# Zero-tolerance exact-pin drift check; fixture_errors / live_errors logic unchanged.
PIN = {
    "MEASURED_PROBE_RUN": "yes",
    "INSTRUMENT": "reefbase_void_recheck.py",
    "SCENERY_DIR": "images/scenery",
    "LAYER_BG_REEF_SHA12": "f5d13009f95b",
    "LAYER_MID_REEF_SHA12": "3747d7fe4313",
    "LAYER_SAND_FLOOR_SHA12": "793ad3a4838f",
    "LAYER_FG_LEFT_SHA12": "f09399044249",
    "LAYER_FG_RIGHT_SHA12": "c335cfb86688",
    "OPEN_SAND_FULL_DAY_LT25_PX": "37",
    "OPEN_SAND_FULL_DAY_LT25_PCT": "0.04",
    "OPEN_SAND_FULL_DAY_VOID_COUNT": "0",
    "OPEN_SAND_FULL_DAY_SOFT_COUNT": "2",
    "REEF_BASE_STATIC_LT25_PX": "10062",
    "REEF_BASE_STATIC_LT25_PCT": "3.07",
    "REEF_BASE_STATIC_VOID_COUNT": "4",
    "REEF_BASE_STATIC_SOFT_COUNT": "12",
    "REEF_BASE_FULL_DAY_LT25_PX": "9677",
    "REEF_BASE_FULL_DAY_LT25_PCT": "2.95",
    "REEF_BASE_FULL_DAY_VOID_COUNT": "6",
    "REEF_BASE_FULL_DAY_SOFT_COUNT": "21",
    "REEF_BASE_FULL_DAY_TOP3_LAYERS": "bg_reef,bg_reef,fg_left",
    "ART_LIFT": "V-82=A-mild",
}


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


def fixture_errors(d: dict[str, str]) -> list[str]:
    bad: list[str] = []
    verdict = d.get("VERDICT", "")
    if not re.match(r"PASS\b", verdict, re.I):
        bad.append("VERDICT must claim PASS (got %r)" % (verdict or "(none)",))
        return bad
    for k, want in PIN.items():
        got = d.get(k, "")
        if got != want:
            bad.append("%s must be %r (got %r)" % (k, want, got))
    return bad


def live_snapshot(scenery_dir: str) -> dict[str, str]:
    # Import probe helpers only when measuring (keeps --selftest fixture arm light).
    sys.path.insert(0, HERE)
    import reefbase_void_recheck as RVR  # noqa: WPS433

    rep = RVR.run_probe(scenery_dir)
    layers = rep["layers"]
    static = rep["composites"]["bg_sand_mid_static"]
    day = rep["composites"]["full_day"]
    open_sand = day["open_sand_center_532_720"]
    base_static = static["reef_base_424_680"]
    base_day = day["reef_base_424_680"]
    top3 = ",".join(b["dominant_layer"] for b in base_day["top3_voids"][:3])
    return {
        "LAYER_BG_REEF_SHA12": layers["bg_reef"]["sha12"],
        "LAYER_MID_REEF_SHA12": layers["mid_reef"]["sha12"],
        "LAYER_SAND_FLOOR_SHA12": layers["sand_floor"]["sha12"],
        "LAYER_FG_LEFT_SHA12": layers["fg_left"]["sha12"],
        "LAYER_FG_RIGHT_SHA12": layers["fg_right"]["sha12"],
        "OPEN_SAND_FULL_DAY_LT25_PX": str(open_sand["lt25_px"]),
        "OPEN_SAND_FULL_DAY_LT25_PCT": str(open_sand["lt25_pct"]),
        "OPEN_SAND_FULL_DAY_VOID_COUNT": str(open_sand["void_class_count"]),
        "OPEN_SAND_FULL_DAY_SOFT_COUNT": str(open_sand["soft_shading_count"]),
        "REEF_BASE_STATIC_LT25_PX": str(base_static["lt25_px"]),
        "REEF_BASE_STATIC_LT25_PCT": str(base_static["lt25_pct"]),
        "REEF_BASE_STATIC_VOID_COUNT": str(base_static["void_class_count"]),
        "REEF_BASE_STATIC_SOFT_COUNT": str(base_static["soft_shading_count"]),
        "REEF_BASE_FULL_DAY_LT25_PX": str(base_day["lt25_px"]),
        "REEF_BASE_FULL_DAY_LT25_PCT": str(base_day["lt25_pct"]),
        "REEF_BASE_FULL_DAY_VOID_COUNT": str(base_day["void_class_count"]),
        "REEF_BASE_FULL_DAY_SOFT_COUNT": str(base_day["soft_shading_count"]),
        "REEF_BASE_FULL_DAY_TOP3_LAYERS": top3,
    }


def live_errors(snap: dict[str, str]) -> list[str]:
    bad: list[str] = []
    for k in (
        "LAYER_BG_REEF_SHA12",
        "LAYER_MID_REEF_SHA12",
        "LAYER_SAND_FLOOR_SHA12",
        "LAYER_FG_LEFT_SHA12",
        "LAYER_FG_RIGHT_SHA12",
        "OPEN_SAND_FULL_DAY_LT25_PX",
        "OPEN_SAND_FULL_DAY_LT25_PCT",
        "OPEN_SAND_FULL_DAY_VOID_COUNT",
        "OPEN_SAND_FULL_DAY_SOFT_COUNT",
        "REEF_BASE_STATIC_LT25_PX",
        "REEF_BASE_STATIC_LT25_PCT",
        "REEF_BASE_STATIC_VOID_COUNT",
        "REEF_BASE_STATIC_SOFT_COUNT",
        "REEF_BASE_FULL_DAY_LT25_PX",
        "REEF_BASE_FULL_DAY_LT25_PCT",
        "REEF_BASE_FULL_DAY_VOID_COUNT",
        "REEF_BASE_FULL_DAY_SOFT_COUNT",
        "REEF_BASE_FULL_DAY_TOP3_LAYERS",
    ):
        want = PIN[k]
        got = snap.get(k, "")
        if got != want:
            bad.append("live %s must be %r (got %r)" % (k, want, got))
    return bad


def write_fixture(path: str, overrides: dict[str, str] | None = None) -> None:
    d = dict(PIN)
    if overrides:
        d.update(overrides)
    lines = [
        "MEASURED_PROBE_RUN=%s" % d["MEASURED_PROBE_RUN"],
        "INSTRUMENT=%s" % d["INSTRUMENT"],
        "SCENERY_DIR=%s" % d["SCENERY_DIR"],
    ]
    for k, v in d.items():
        if k in ("MEASURED_PROBE_RUN", "INSTRUMENT", "SCENERY_DIR"):
            continue
        lines.append("%s=%s" % (k, v))
    lines.append(
        "VERDICT: PASS — middle sand clean 0.04%; V-82=A + d801ef1 Option-A polish: "
        "full_day base 2.95% under 25; art_lift=V-82=A-mild"
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def selftest() -> int:
    fails = 0

    def chk(name: str, ok: bool, det: str = "") -> None:
        nonlocal fails
        if not ok:
            fails += 1
        print("  %-52s %s%s" % (name, "PASS" if ok else "FAIL", ("  " + det) if det else ""))

    print("reefbase_void_flank_check --selftest")
    with tempfile.TemporaryDirectory() as td:
        good = os.path.join(td, "good.txt")
        write_fixture(good)
        bad_sand = os.path.join(td, "bad_sand.txt")
        write_fixture(
            bad_sand,
            {
                "OPEN_SAND_FULL_DAY_LT25_PCT": "7.14",
                "OPEN_SAND_FULL_DAY_VOID_COUNT": "16",
            },
        )
        bad_layer = os.path.join(td, "bad_layer.txt")
        write_fixture(
            bad_layer,
            {"REEF_BASE_FULL_DAY_TOP3_LAYERS": "sand_floor,sand_floor,sand_floor"},
        )
        stub = os.path.join(td, "stub.txt")
        with open(stub, "w", encoding="utf-8") as f:
            f.write("VERDICT: REFUSE — stub\n")

        chk("good fixture attests", fixture_errors(parse(good)) == [])
        chk(
            "dirty open-sand PASS is refused",
            any("OPEN_SAND_FULL_DAY_LT25_PCT" in e for e in fixture_errors(parse(bad_sand))),
        )
        chk(
            "non-flank top3 layers PASS is refused",
            any("REEF_BASE_FULL_DAY_TOP3_LAYERS" in e for e in fixture_errors(parse(bad_layer))),
        )
        stub_errs = fixture_errors(parse(stub))
        chk(
            "non-PASS verdict is refused",
            any("VERDICT" in e for e in stub_errs),
            str(stub_errs),
        )

    print(
        "reefbase_void_flank_check selftest:",
        "ALL PASS" if fails == 0 else "FAILED (%d)" % fails,
    )
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Pin V-16 Option A flank-overhang void baseline (no art lift)"
    )
    ap.add_argument("--fixture", default=DEFAULT)
    ap.add_argument("--scenery", default=DEFAULT_SCENERY)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument(
        "--fixture-only",
        action="store_true",
        help="attest fixture pins without live scenery re-measure",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    path = args.fixture
    if not os.path.isfile(path):
        print("MISSING fixture:", path)
        return 2

    d = parse(path)
    print("fixture:", path)
    print("VERDICT:", d.get("VERDICT", "(none)"))
    bad = fixture_errors(d)
    if bad:
        print("REFUSED PASS (fixture):")
        for b in bad:
            print(" -", b)
        return 1

    if not args.fixture_only:
        if not os.path.isdir(args.scenery):
            print("MISSING scenery:", args.scenery)
            return 2
        snap = live_snapshot(args.scenery)
        live_bad = live_errors(snap)
        if live_bad:
            print("REFUSED PASS (live scenery):")
            for b in live_bad:
                print(" -", b)
            return 1
        print("OK: live scenery matches Option A flank-overhang pins")
        print(
            "  open_sand=%s%% voids=%s | static_base=%s%% | full_day_base=%s%% layers=%s"
            % (
                snap["OPEN_SAND_FULL_DAY_LT25_PCT"],
                snap["OPEN_SAND_FULL_DAY_VOID_COUNT"],
                snap["REEF_BASE_STATIC_LT25_PCT"],
                snap["REEF_BASE_FULL_DAY_LT25_PCT"],
                snap["REEF_BASE_FULL_DAY_TOP3_LAYERS"],
            )
        )
    else:
        print("OK: fixture-only attestation (live skipped)")

    print("OK: PASS claim carries measured V-16 flank-overhang pins")
    print(
        "  open_sand=%s%% | flank static/full_day=%s%%/%s%% | art_lift=%s"
        % (
            d["OPEN_SAND_FULL_DAY_LT25_PCT"],
            d["REEF_BASE_STATIC_LT25_PCT"],
            d["REEF_BASE_FULL_DAY_LT25_PCT"],
            d["ART_LIFT"],
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
