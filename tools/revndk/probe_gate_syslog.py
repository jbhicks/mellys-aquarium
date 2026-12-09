"""Capture the stick's own console across an IDK demo relaunch (gate probe pt 4).

The dev machine can tail the Roku's log-and-debug socket: GET /dev/input as
rokudev streams the firmware console live. Relaunching the installed IDK
demo while tailing it may show exactly what the 12.5+ firmware says about
the native-app start (refusal text, roIDK errors, silent nothing - all
answers). Observation only. DEVLOG 18aa gate experiment.

Usage: python tools/revndk/probe_gate_syslog.py [seconds]
"""
import re
import subprocess
import sys
import threading
import time

import keyring

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import roku_config as _rcfg
IP = _rcfg.die_if_missing_ip("probe_gate_syslog.py")
SECS = int(sys.argv[1]) if len(sys.argv) > 1 else 25
pwd = keyring.get_password("roku_dev", "api")

lines = []


def curl_log(stop):
    p = subprocess.Popen(
        ["curl.exe", "-sS", "-N", "--max-time", str(SECS + 10), "--digest",
         "-u", "rokudev:" + pwd, "http://%s/dev/input" % IP],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
    t0 = time.time()
    while time.time() - t0 < SECS and p.poll() is None:
        chunk = p.stdout.read(1)
        if not chunk:
            break
        lines.append(chunk)
    p.kill()


th = threading.Thread(target=curl_log, args=(None,), daemon=True)
th.start()
time.sleep(2)
print(">> launching dev (IDK demo)")
subprocess.run(["curl.exe", "-sS", "--max-time", "10",
                "http://%s:8060/launch/dev" % IP], capture_output=True)
for t in range(3):
    time.sleep(6)
    a = subprocess.run(["curl.exe", "-sS", "--max-time", "10",
                        "http://%s:8060/query/active-app" % IP],
                       capture_output=True, text=True).stdout
    m = re.search(r'<app id="([^"]+)"[^>]*>(.*?)</app>', a, re.S)
    print("t+%2ds active: %s" % (6 * (t + 1), m.group(2).strip() if m else a.strip()[:80]))
th.join(timeout=SECS + 15)

buf = b"".join(lines).decode("utf-8", "replace")
print("\n--- console (%d chars) ---" % len(buf))
keep = [l for l in buf.splitlines()
        if re.search(r"idk|roku|gl|egl|brs|error|fail|plugin|native|splash|crash",
                     l, re.I)]
print("\n".join(keep[-80:]) if keep else buf[-4000:] or "(nothing streamed)")
