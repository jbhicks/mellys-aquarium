#!/usr/bin/env python3
"""Pin ROKU-03 soak digest / recorder / rearm-watch readiness (no device).

Gaps measured 2026-12-08 (`.158` DEVICE_DOWN — file-only slice):

  1. `roku03_soak_digest.py --selftest` existed since the standing-rig promote
     (`002e7e2`) but was never a `check_all` stage, so a silent break in the
     digest (or its fishArtKiB vs artTotalKiB law) could not redden QUICK.
  2. Tracked fixture `pilot/fixtures/roku03_soak_digest_v02547_v1.txt` (the
     V-65 memory numbers: 1432 LIVE, fishArtKiB max 40337, margin 623) had no
     pin checker — a rewrite of those lines would not fail the suite.
  3. RELEASE-RUNBOOK quoted `roku03_soak_recorder.py --out …` while the
     recorder only accepted `--log` / bare PATH; an unknown flag fell into the
     connect loop and hung against a dead TV.
  4. The Dec-7 re-arm watcher lived only under gitignored `tmp/v71/soak/`, so
     a fresh clone had no standing way to wait out DEVICE_DOWN.

This stage pins (1)–(4) offline. It never deploys, never opens a console
socket, and never waits on hardware.

Usage:
  python tools/sim/roku03_soak_hygiene_check.py
  python tools/sim/roku03_soak_hygiene_check.py --selftest
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PY = sys.executable
DIGEST = os.path.join(HERE, "roku03_soak_digest.py")
RECORDER = os.path.join(HERE, "roku03_soak_recorder.py")
REARM = os.path.join(HERE, "soak_rearm_watcher.py")
WATCHDOG = os.path.join(HERE, "soak_watchdog.py")
FIXTURE = os.path.join(
    ROOT, "tools", "webgl", "pilot", "fixtures", "roku03_soak_digest_v02547_v1.txt"
)

# Key numbers from the tracked v0.25.47 soak digest fixture (hub V-65 / ROKU-03).
# Source log is untracked; the fixture is the attestation.
PIN = {
    "LIVE": 1432,
    "REPLAY": 4,
    "GAPS": 324,
    "FISH_MAX_KIB": 40337,
    "BUDGET_KIB": 40960,
    "MARGIN_KIB": 623,
    "EVICTIONS": 0,
    "ERRORS": 0,
}

CONN_RE = re.compile(
    r"connectivity:\s*(\d+)\s*LIVE stats,\s*(\d+)\s*REPLAY,\s*(\d+)\s*gaps"
)
FISH_RE = re.compile(
    r"fishArtKiB max (\d+) of (\d+) KiB, margin (-?\d+) KiB"
)
EVICT_RE = re.compile(r"evictions:\s*(\d+)\s*events")
ERR_RE = re.compile(r"error lines:\s*(\d+)")


def run(cmd: list[str], timeout: int = 60) -> tuple[int, str]:
    p = subprocess.run(  # noqa: S603
        cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout
    )
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out


def check_fixture(path: str) -> list[str]:
    errs: list[str] = []
    if not os.path.isfile(path):
        return ["MISSING fixture: %s" % path]
    text = open(path, encoding="utf-8").read()
    m = CONN_RE.search(text)
    if not m:
        errs.append("fixture missing connectivity line")
    else:
        live, replay, gaps = map(int, m.groups())
        if live != PIN["LIVE"]:
            errs.append("LIVE want %d got %d" % (PIN["LIVE"], live))
        if replay != PIN["REPLAY"]:
            errs.append("REPLAY want %d got %d" % (PIN["REPLAY"], replay))
        if gaps != PIN["GAPS"]:
            errs.append("GAPS want %d got %d" % (PIN["GAPS"], gaps))
    m = FISH_RE.search(text)
    if not m:
        errs.append("fixture missing fishArtKiB line")
    else:
        fish, budget, margin = map(int, m.groups())
        if fish != PIN["FISH_MAX_KIB"]:
            errs.append("FISH_MAX want %d got %d" % (PIN["FISH_MAX_KIB"], fish))
        if budget != PIN["BUDGET_KIB"]:
            errs.append("BUDGET want %d got %d" % (PIN["BUDGET_KIB"], budget))
        if margin != PIN["MARGIN_KIB"]:
            errs.append("MARGIN want %d got %d" % (PIN["MARGIN_KIB"], margin))
    m = EVICT_RE.search(text)
    if not m or int(m.group(1)) != PIN["EVICTIONS"]:
        errs.append("EVICTIONS want %d" % PIN["EVICTIONS"])
    m = ERR_RE.search(text)
    if not m or int(m.group(1)) != PIN["ERRORS"]:
        errs.append("ERRORS want %d" % PIN["ERRORS"])
    return errs


def check_recorder_cli() -> list[str]:
    errs: list[str] = []
    import importlib.util
    spec = importlib.util.spec_from_file_location("roku03_soak_recorder", RECORDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # --out alias (RELEASE-RUNBOOK flag) must resolve without touching ECP.
    called = {"n": 0}

    def boom():
        called["n"] += 1
        raise RuntimeError("identity must not run when --out is set")

    path, needs = mod.resolve_log_path(
        ["--out", os.path.join(ROOT, "tmp", "logs", "rc-hygiene.log")],
        identity_fn=boom,
    )
    if needs or called["n"]:
        errs.append("--out still consulted device identity")
    if not path.endswith("rc-hygiene.log"):
        errs.append("--out resolved wrong path: %s" % path)
    path2, needs2 = mod.resolve_log_path(
        ["--log", os.path.join(ROOT, "tmp", "logs", "rc-hygiene2.log")],
        identity_fn=boom,
    )
    if needs2 or not path2.endswith("rc-hygiene2.log"):
        errs.append("--log alias broken")
    try:
        mod.resolve_log_path(["--help-me"], identity_fn=boom)
        errs.append("unknown flag did not refuse")
    except ValueError as e:
        if "unknown flag" not in str(e):
            errs.append("unknown flag message wrong: %s" % e)
    # --help must print usage and exit 0 without connecting (timeout guards hang).
    rc_h, out_h = run([PY, RECORDER, "--help"], timeout=10)
    if rc_h != 0:
        errs.append("--help rc=%d (want 0)" % rc_h)
    if "usage:" not in out_h.lower():
        errs.append("--help missing usage text: %r" % out_h[:200])
    # Close-reason naming (2026-12-08): empty recv hid "already in use" peer text.
    empty = mod._peer_close_reason("")
    if empty != "closed by device":
        errs.append("empty peer close reason wrong: %r" % empty)
    busy = mod._peer_close_reason("Console connection is already in use.\r\n")
    if "already in use" not in busy.lower():
        errs.append("busy peer close reason missing already-in-use: %r" % busy)
    if not busy.startswith("closed by device"):
        errs.append("busy peer close reason lost closed-by-device prefix: %r" % busy)
    return errs


def main() -> int:
    failures: list[str] = []
    print("fixture:", FIXTURE)
    for e in check_fixture(FIXTURE):
        print("  FAIL fixture:", e)
        failures.append(e)
    if not failures:
        print("  fixture pin: PASS (LIVE=%d fishArtKiB=%d margin=%d)"
              % (PIN["LIVE"], PIN["FISH_MAX_KIB"], PIN["MARGIN_KIB"]))

    rc, out = run([PY, DIGEST, "--selftest"], timeout=30)
    print(out.rstrip())
    if rc != 0 or "SOAK-DIGEST PASS" not in out:
        failures.append("digest --selftest did not PASS")

    for e in check_recorder_cli():
        print("  FAIL recorder:", e)
        failures.append(e)
    if not any(f.startswith("recorder") or "flag" in f or "--out" in f or "--log" in f or "--help" in f
               for f in failures):
        # only print PASS if no recorder-related failure was appended this round
        pass
    print("  recorder CLI: %s" % ("PASS" if not any(
        x for x in failures if "flag" in x or "--out" in x or "--log" in x or "--help" in x
        or "identity" in x or "alias" in x) else "FAIL"))

    if not os.path.isfile(REARM):
        failures.append("MISSING soak_rearm_watcher.py")
        print("  FAIL rearm: missing", REARM)
    else:
        rc, out = run([PY, REARM, "--selftest"], timeout=30)
        print(out.rstrip())
        if rc != 0 or "SOAK-REARM PASS" not in out:
            failures.append("rearm --selftest did not PASS")

    if not os.path.isfile(WATCHDOG):
        failures.append("MISSING soak_watchdog.py")

    if failures:
        print("ROKU03-SOAK-HYGIENE FAIL (%d)" % len(failures))
        for f in failures:
            print("  -", f)
        return 1
    print("ROKU03-SOAK-HYGIENE PASS")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv[1:]:
        # Selftest = the check itself (all controls are offline).
        sys.exit(main())
    sys.exit(main())
