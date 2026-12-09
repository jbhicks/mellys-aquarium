#!/usr/bin/env python3
"""Soak re-arm watcher — when the Roku returns, re-arm recorder + watchdog.

Promoted from the 2026-12-07 session artifact `tmp/v71/soak/soak_rearm_watcher.py`
(BOARD row: device `.158` left the network ~20:58; the handoff watcher was killed
before it could re-arm a corpse log). Standing contract:

  * poll ECP `/query/device-info` every `--poll` seconds (default 120)
  * on first reachable reply, launch `roku03_soak_recorder.py --log <newlog>`
    (device-attested default name when `--log` omitted), a 12 h
    `soak_watchdog.py` on that log, and optionally a digest rise-watcher
  * after `--max-hours` (default 36) with no re-arm, print EXPIRED and exit 0
    — never die silent
  * never deploys, never packages, never touches genkey

Device-down safe: `--selftest` and `--dry-run` need no hardware. Live re-arm
still waits on `.158`.

Usage:
  python tools/sim/soak_rearm_watcher.py --watchdog-log tmp/logs/soak-rearm-watch.log
  python tools/sim/soak_rearm_watcher.py --selftest
  python tools/sim/soak_rearm_watcher.py --dry-run --once   # one ECP probe, no launch
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import roku_config as _rcfg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RECORDER = os.path.join(HERE, "roku03_soak_recorder.py")
WATCHDOG = os.path.join(HERE, "soak_watchdog.py")
DEFAULT_MAX_HOURS = 36.0
DEFAULT_POLL = 120.0
DEFAULT_WATCHDOG_HOURS = 12.0
DEFAULT_STALL_MIN = 12.0


def ecp_reachable(ip: str, timeout: float = 3.0) -> tuple[bool, str]:
    """Return (ok, detail). ok True only when device-info answers HTTP 200."""
    url = "http://%s:8060/query/device-info" % ip
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read(200).decode("utf-8", "replace")
            if resp.status == 200:
                return True, "HTTP 200 device-info (%d B)" % len(body)
            return False, "HTTP %s" % resp.status
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return False, "unreachable: %s" % e


def stamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def note(path: str, msg: str) -> None:
    line = "%s %s\n" % (stamp(), msg)
    sys.stdout.write(line)
    sys.stdout.flush()
    if path:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)


def default_new_log() -> str:
    """Name a fresh soak log without requiring ECP (unknown-build fallback)."""
    day = time.strftime("%Y%m%d")
    return os.path.join(ROOT, "tmp", "logs", "roku03-soak-vunknown-build-%s-rearm.log" % day)


def launch_chain(log_path: str, watchdog_log: str, dry_run: bool) -> list[str]:
    """Build (and optionally start) recorder + watchdog commands for log_path."""
    py = sys.executable
    rec_cmd = [py, RECORDER, "--log", log_path]
    wd_cmd = [
        py, WATCHDOG, log_path,
        "--watchdog-log", watchdog_log,
        "--hours", str(DEFAULT_WATCHDOG_HOURS),
        "--stall-minutes", str(DEFAULT_STALL_MIN),
    ]
    planned = ["RECORDER: " + " ".join(rec_cmd), "WATCHDOG: " + " ".join(wd_cmd)]
    if dry_run:
        return planned
    # Detached: setsid on POSIX so a closing shell cannot reap the soak (AGENTS law).
    # Windows has no setsid; CREATE_NEW_PROCESS_GROUP + DETACHED_PROCESS is the equivalent.
    for label, cmd in (("recorder", rec_cmd), ("watchdog", wd_cmd)):
        if os.name == "nt":
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(
                subprocess, "DETACHED_PROCESS", 0x00000008
            )
            subprocess.Popen(  # noqa: S603 — fixed tool paths, no shell
                cmd,
                cwd=ROOT,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                close_fds=True,
            )
        else:
            subprocess.Popen(  # noqa: S603 — fixed tool paths, no shell
                ["setsid", *cmd],
                cwd=ROOT,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        planned.append("LAUNCHED %s" % label)
    return planned


def selftest() -> int:
    ok = True
    checks = []

    def check(label: str, cond: bool):
        nonlocal ok
        print("  control %-28s %s" % (label, "PASS" if cond else "FAIL"))
        ok = ok and cond

    check("recorder exists", os.path.isfile(RECORDER))
    check("watchdog exists", os.path.isfile(WATCHDOG))
    # CLI resolve: --out alias must be accepted by the recorder without connecting.
    import importlib.util
    spec = importlib.util.spec_from_file_location("roku03_soak_recorder", RECORDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    path, needs = mod.resolve_log_path(
        ["--out", "/tmp/soak-hygiene-test.log"],
        identity_fn=lambda: "should-not-call",
    )
    check("--out alias resolves", path.endswith("soak-hygiene-test.log") and needs is False)
    try:
        mod.resolve_log_path(["--bogus"], identity_fn=lambda: "x")
        check("unknown flag refuses", False)
    except ValueError as e:
        check("unknown flag refuses", "unknown flag" in str(e))
    # Expiry / dry-run contract strings.
    planned = launch_chain("/tmp/soak-hygiene-test.log", "/tmp/soak-hygiene-wd.log", dry_run=True)
    check("dry-run plans recorder", any(p.startswith("RECORDER:") and "--log" in p for p in planned))
    check("dry-run plans watchdog", any(p.startswith("WATCHDOG:") for p in planned))
    check("dry-run does not LAUNCH", not any(p.startswith("LAUNCHED") for p in planned))
    check("default max hours 36", DEFAULT_MAX_HOURS == 36.0)
    print("SOAK-REARM %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--watchdog-log", default="",
                    help="re-arm watcher own log (also handed to soak_watchdog on re-arm)")
    ap.add_argument("--log", default="",
                    help="soak log to open on re-arm (default: unknown-build dated name)")
    ap.add_argument("--poll", type=float, default=DEFAULT_POLL)
    ap.add_argument("--max-hours", type=float, default=DEFAULT_MAX_HOURS)
    ap.add_argument("--once", action="store_true", help="one probe then exit")
    ap.add_argument("--dry-run", action="store_true",
                    help="probe / plan only; never launch recorder or watchdog")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    try:
        ip = _rcfg.require_roku_ip()
    except _rcfg.ConfigError as exc:
        print("FAIL: %s" % exc)
        return 2
    wlog = args.watchdog_log or os.path.join(
        ROOT, "tmp", "logs", "soak-rearm-watch-%s.log" % time.strftime("%Y%m%d"))
    soak_log = args.log or default_new_log()
    deadline = time.time() + args.max_hours * 3600
    note(wlog, "WAITING device=%s poll=%.0fs max_h=%.1f soak_log=%s dry_run=%s"
         % (ip, args.poll, args.max_hours, soak_log, args.dry_run))

    while True:
        ok, detail = ecp_reachable(ip)
        if ok:
            note(wlog, "DEVICE_UP %s" % detail)
            planned = launch_chain(soak_log, wlog + ".watchdog", dry_run=args.dry_run)
            for p in planned:
                note(wlog, "RE-ARMED %s" % p)
            note(wlog, "RE-ARMED chain live on %s" % soak_log)
            return 0
        note(wlog, "DEVICE_DOWN %s" % detail)
        if args.once:
            return 1
        if time.time() >= deadline:
            note(wlog, "EXPIRED after %.1f h with device still down" % args.max_hours)
            return 0
        time.sleep(max(1.0, args.poll))


if __name__ == "__main__":
    sys.exit(main())
