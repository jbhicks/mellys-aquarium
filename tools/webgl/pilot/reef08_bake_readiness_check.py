#!/usr/bin/env python3
"""Pin REEF-08 32f@9.6fps art re-bake readiness (tooling/doc checklist only).

The story's Concrete Art-Promotion Plan names a bake recipe, smooth-surge
baker, probe floors, mixed-fps runtime unlock, and a promotion-gate tool list.
Those lived as prose only — a silent loss of `_surge_smooth`, the 32f@9.6
positive-control selftest, `fps_hint` / `buildSwayPP`, or a named gate path
would not redden the suite until someone attempted the human-gated re-bake.

This stage attests the readiness *contracts* against
`pilot/fixtures/reef08_bake_readiness_v1.txt` and the live source tree.
It does NOT re-bake plant sheets. It does NOT change Option-A placement.
Art re-bake + placement remain human-gated.

Usage:
  python tools/webgl/pilot/reef08_bake_readiness_check.py
  python tools/webgl/pilot/reef08_bake_readiness_check.py --fixture PATH
  python tools/webgl/pilot/reef08_bake_readiness_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT = os.path.join(HERE, "fixtures", "reef08_bake_readiness_v1.txt")

PIN = {
    "MEASURED_PROBE_RUN": "yes",
    "STORY": "REEF-08",
    "INSTRUMENT": "reef08_bake_readiness_check.py",
    "CANDIDATE_SEAGRASS_FRAMES": "32",
    "CANDIDATE_SEAGRASS_FPS": "9.6",
    "CANDIDATE_SEAGRASS_AMP": "0.17",
    "CANDIDATE_SEAGRASS_LAG": "1.40",
    "CANDIDATE_LIMU_A_FRAMES": "32",
    "CANDIDATE_LIMU_A_FPS": "9.6",
    "CANDIDATE_LIMU_A_AMP": "0.13",
    "CANDIDATE_LIMU_A_H": "110",
    "CANDIDATE_ANEMONE_FRAMES": "16",
    "CANDIDATE_ANEMONE_FPS": "4.8",
    "SURGE_MODE": "smooth",
    "LAW_MIN_FPS": "8.0",
    "LAW_MAX_TIP_JUMP_PX": "3.5",
    "LAW_MAX_SIL_CHURN_PCT": "32.0",
    "LAW_RAM_BUDGET_BYTES": "2560192",
    "GATE_TOOLS": (
        "tools/fish-render/scenery/plant_motion_probe.py,"
        "tools/sim/sway_rate_test.py,"
        "tools/fish-render/scenery/floor_gate.py,"
        "tools/fish-render/scenery/caustics_gate.py,"
        "tools/webgl/pilot/ram_budget_audit.py"
    ),
    "SUITE_STAGES": "plant-motion-selftest,environment-laws",
    "ART_REBAKE": "human-gated",
    "OPTION_A_PLACEMENT": "human-gated",
}

PROBE_LAW_RES = {
    "LAW_MIN_FPS": re.compile(r"^LAW_MIN_FPS\s*=\s*8\.0\b", re.M),
    "LAW_MAX_TIP_JUMP_PX": re.compile(r"^LAW_MAX_TIP_JUMP_PX\s*=\s*3\.5\b", re.M),
    "LAW_MAX_SIL_CHURN_PCT": re.compile(r"^LAW_MAX_SIL_CHURN_PCT\s*=\s*32\.0\b", re.M),
    "LAW_RAM_BUDGET_BYTES": re.compile(r"^LAW_RAM_BUDGET_BYTES\s*=\s*2560192\b", re.M),
}

POS_CONTROL_RE = re.compile(
    r"Positive control:.*\b32f\b.*\b9\.6\s*fps",
    re.I,
)
SYNTH_32_RE = re.compile(
    r"_synth_plant_frames\(\s*32\s*,.*smooth\s*=\s*True.*\)\s*,\s*fps\s*=\s*9\.6",
    re.S,
)
SURGE_FN_RE = re.compile(r"^def\s+_surge_smooth\s*\(", re.M)
SURGE_MODE_RE = re.compile(
    r"surge_fn\s*=\s*_surge_smooth\s+if\s+surge_mode\s*==\s*['\"]smooth['\"]",
    re.M,
)
BUILD_SWAY_RE = re.compile(r"function\s+buildSwayPP\s*\(", re.I)
SWAY_FPS_RE = re.compile(r"function\s+swayItemFps\s*\(", re.I)
FPS_HINT_RE = re.compile(r"\bfps_hint\b")
E5_32_RE = re.compile(r"frames:\s*32")
E5_96_RE = re.compile(r"\b9\.6\b")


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


def check_fixture(path: str) -> list[str]:
    if not os.path.isfile(path):
        return ["MISSING fixture: %s" % path]
    d = parse(path)
    errors: list[str] = []
    verdict = d.get("VERDICT", "")
    if not re.match(r"PASS\b", verdict, re.I):
        errors.append("VERDICT must claim PASS tooling readiness (got %r)" % verdict)
    for k, want in PIN.items():
        got = d.get(k, "")
        if got != want:
            errors.append("%s must be %r (got %r)" % (k, want, got))
    return errors


def check_gate_tools(d: dict[str, str] | None = None) -> list[str]:
    tools = (d or PIN)["GATE_TOOLS"].split(",")
    errors: list[str] = []
    for rel in tools:
        rel = rel.strip()
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            errors.append("MISSING gate tool: %s" % rel)
    return errors


def check_plants_photo(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not SURGE_FN_RE.search(src):
        errors.append("%s: missing def _surge_smooth (REEF-08 smooth baker)" % label)
    if not SURGE_MODE_RE.search(src):
        errors.append(
            "%s: sway_frames must select _surge_smooth when surge_mode=='smooth'"
            % label
        )
    return errors


def check_plant_probe(src: str, label: str) -> list[str]:
    errors: list[str] = []
    for name, rx in PROBE_LAW_RES.items():
        if not rx.search(src):
            errors.append("%s: %s literal drifted from readiness pin" % (label, name))
    if not POS_CONTROL_RE.search(src):
        errors.append(
            "%s: --selftest must name Positive control 32f @ 9.6 fps" % label
        )
    if not SYNTH_32_RE.search(src):
        errors.append(
            "%s: --selftest must measure _synth_plant_frames(32, smooth=True) at fps=9.6"
            % label
        )
    return errors


def check_environment_brs(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not BUILD_SWAY_RE.search(src):
        errors.append("%s: missing buildSwayPP (mixed-fps unlock)" % label)
    if not SWAY_FPS_RE.search(src):
        errors.append("%s: missing swayItemFps (fps_hint unlock)" % label)
    if not FPS_HINT_RE.search(src):
        errors.append("%s: missing fps_hint read path" % label)
    return errors


def check_environment_laws(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if "E5" not in src:
        errors.append("%s: missing E5 per-item sway section" % label)
    if not E5_32_RE.search(src):
        errors.append("%s: E5 must exercise frames: 32" % label)
    if not E5_96_RE.search(src):
        errors.append("%s: E5 must exercise 9.6 fps" % label)
    return errors


def check_suite_wiring(src: str, label: str) -> list[str]:
    errors: list[str] = []
    for stage in PIN["SUITE_STAGES"].split(","):
        stage = stage.strip()
        # Quoted stage name inside the QUICK tuple.
        if ('"%s"' % stage) not in src and ("'%s'" % stage) not in src:
            errors.append("%s: missing QUICK stage %r" % (label, stage))
    return errors


def check_tree(fixture: str) -> list[str]:
    errors = check_fixture(fixture)
    errors.extend(check_gate_tools())

    pairs = (
        (
            os.path.join(ROOT, "tools/fish-render/scenery/plants_photo.py"),
            check_plants_photo,
            "plants_photo.py",
        ),
        (
            os.path.join(ROOT, "tools/fish-render/scenery/plant_motion_probe.py"),
            check_plant_probe,
            "plant_motion_probe.py",
        ),
        (
            os.path.join(ROOT, "source/environment.brs"),
            check_environment_brs,
            "environment.brs",
        ),
        (
            os.path.join(ROOT, "tools/sim/environment_laws.py"),
            check_environment_laws,
            "environment_laws.py",
        ),
        (
            os.path.join(ROOT, "tools/check_all.py"),
            check_suite_wiring,
            "check_all.py",
        ),
    )
    for path, checker, label in pairs:
        if not os.path.isfile(path):
            errors.append("MISSING %s" % label)
            continue
        src = open(path, encoding="utf-8").read()
        errors.extend(checker(src, label))
    return errors


def _write_tmp_fixture(text: str) -> str:
    fd, path = tempfile.mkstemp(prefix="reef08_ready_", suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def selftest() -> int:
    """Plant forged fixtures/snippets: each regression class must be caught."""
    bad = 0
    n = 0

    def one(label: str, errs: list[str], expect_fail: bool):
        nonlocal bad, n
        n += 1
        failed = bool(errs)
        ok = failed == expect_fail
        print(
            "%-6s %-58s expect_fail=%s got_fail=%s errs=%d"
            % ("ok" if ok else "BROKEN", label, expect_fail, failed, len(errs))
        )
        if not ok:
            bad += 1
            for e in errs[:4]:
                print("        -", e)

    # Good fixture matches PIN.
    good_lines = ["VERDICT: PASS tooling readiness (no art re-bake)", ""]
    for k, v in PIN.items():
        good_lines.append("%s=%s" % (k, v))
    good_fx = _write_tmp_fixture("\n".join(good_lines) + "\n")
    try:
        one("shipped-shape fixture PASSES", check_fixture(good_fx), False)
    finally:
        os.unlink(good_fx)

    bad_fx = _write_tmp_fixture(
        "VERDICT: PASS tooling readiness (no art re-bake)\n"
        "MEASURED_PROBE_RUN=yes\n"
        "CANDIDATE_SEAGRASS_FRAMES=16\n"
    )
    try:
        one("recipe drift FAILS", check_fixture(bad_fx), True)
    finally:
        os.unlink(bad_fx)

    good_photo = (
        "def _surge_smooth(ph):\n"
        "    return ph\n"
        "def sway_frames(pm, surge_mode='legacy'):\n"
        "    surge_fn = _surge_smooth if surge_mode == 'smooth' else _surge\n"
    )
    one("plants_photo smooth path PASSES", check_plants_photo(good_photo, "plant"), False)
    one(
        "plants_photo without smooth FAILS",
        check_plants_photo("def sway_frames():\n    pass\n", "plant"),
        True,
    )

    good_probe = (
        "LAW_MIN_FPS = 8.0\n"
        "LAW_MAX_TIP_JUMP_PX = 3.5\n"
        "LAW_MAX_SIL_CHURN_PCT = 32.0\n"
        "LAW_RAM_BUDGET_BYTES = 2560192\n"
        'print("[selftest] 1. Positive control: synthetic smooth 32f @ 9.6 fps")\n'
        "pos = measure_sheet_frames(_synth_plant_frames(32, amp_px=10.0, smooth=True), fps=9.6)\n"
    )
    one("plant_motion 32f@9.6 selftest PASSES", check_plant_probe(good_probe, "plant"), False)
    drift = good_probe.replace("LAW_MIN_FPS = 8.0", "LAW_MIN_FPS = 4.0")
    one("probe floor drift FAILS", check_plant_probe(drift, "plant"), True)

    good_brs = (
        "function buildSwayPP(nf as integer, loopMode as boolean) as object\n"
        "end function\n"
        "function swayItemFps(sp as object, defaultFps as float) as float\n"
        "    if sp <> invalid and sp.fps_hint <> invalid then\n"
        "end function\n"
    )
    one("environment.brs unlock PASSES", check_environment_brs(good_brs, "plant"), False)
    one(
        "environment.brs without fps_hint FAILS",
        check_environment_brs("function buildSwayPP():\nend function\n", "plant"),
        True,
    )

    good_e5 = "# E5 mixed\n    fpsA = 9.6\n    {frames: 32, fps: 9.6}\n"
    one("environment_laws E5 PASSES", check_environment_laws(good_e5, "plant"), False)
    one(
        "environment_laws without 9.6 FAILS",
        check_environment_laws("# E5\n    frames: 32\n", "plant"),
        True,
    )

    good_suite = (
        '("plant-motion-selftest", [PY, "tools/fish-render/scenery/plant_motion_probe.py", "--selftest"], 60),\n'
        '("environment-laws", [PY, "tools/sim/environment_laws.py"], 300),\n'
    )
    one("check_all stages PASSES", check_suite_wiring(good_suite, "plant"), False)
    one(
        "check_all missing plant-motion FAILS",
        check_suite_wiring('("environment-laws", [], 1),\n', "plant"),
        True,
    )

    # Gate-tool existence against the real tree (positive only).
    one("gate tools exist on tree", check_gate_tools(), False)

    print(
        "reef08_bake_readiness_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fixture", default=DEFAULT)
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged fixtures/snippets only; do not attest the live tree",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    errors = check_tree(args.fixture)
    if errors:
        print("reef08-bake-readiness FAIL")
        for e in errors:
            print(" -", e)
        return 1

    print("reef08-bake-readiness PASS")
    print("  fixture=%s" % args.fixture)
    print(
        "  recipe=seagrass 32f@9.6 amp=0.17 lag=1.40; "
        "limu_a 32f@9.6 amp=0.13 h=110; anemone keep 16f@4.8"
    )
    print("  surge=smooth; gates=%d; art/placement=human-gated"
          % len(PIN["GATE_TOOLS"].split(",")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
