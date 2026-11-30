#!/usr/bin/env python3
"""Overnight soak watchdog: alarms if the ROKU-03 recorder log goes stale.

Liveness law (AGENTS.md): verified by the watchdog's OWN output advancing,
never by a bare pgrep echo. Every STALL_LIMIT seconds without a new log line
(or a vanished log), this script appends an ALARM line to its own --log file
and keeps watching; a clean run to HOURS prints DONE and exits 0.
"""
import argparse
import os
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument("log")
ap.add_argument("--watchdog-log", required=True)
ap.add_argument("--hours", type=float, default=9.0)
ap.add_argument("--stall-minutes", type=float, default=12.0)
a = ap.parse_args()


def note(msg):
    with open(a.watchdog_log, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")


deadline = time.time() + a.hours * 3600
last_size = -1
last_growth = time.time()
note(f"START watching {a.log} stall={a.stall_minutes}m hours={a.hours}")
while time.time() < deadline:
    time.sleep(120)
    try:
        size = os.path.getsize(a.log)
    except OSError:
        note("ALARM log vanished")
        continue
    if size != last_size:
        last_growth = time.time()
        last_size = size
    elif time.time() - last_growth > a.stall_minutes * 60:
        note(f"ALARM no new lines for {a.stall_minutes:.0f} min at size {size}")
        last_growth = time.time()  # re-alarm each interval rather than spam
note("DONE watch window complete")
sys.exit(0)
