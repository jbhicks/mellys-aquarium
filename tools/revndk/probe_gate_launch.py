"""Follow-up: does the installed IDK demo actually RUN (native) or is it a
hanging BrightScript shell? Poll active-app, relaunch via /launch/dev, poll.

The definitive tell is visual (shader animation on the TV), so this script
also reminds us to look at the screen. DEVLOG 18aa gate experiment.
"""
import re
import subprocess
import time

import keyring

pwd = keyring.get_password("roku_dev", "api")
BASE = "http://%s:8060" % (__import__("roku_config", fromlist=["die_if_missing_ip"]).die_if_missing_ip("probe_gate_launch.py"))


def g(path):
    r = subprocess.run(["curl.exe", "-sS", "--max-time", "20", "--digest",
                        "-u", "rokudev:" + pwd, BASE + path],
                       capture_output=True, text=True, timeout=30,
                       encoding="utf8", errors="replace")
    return r.stdout


def act():
    a = g("/query/active-app")
    m = re.search(r'<app id="([^"]+)"[^>]*>(.*?)</app>', a, re.S)
    if m:
        nm = re.search(r"<name>(.*?)</name>", m.group(2)) if "<name>" in m.group(2) else None
        return "%s %r" % (m.group(1), m.group(2).strip() if not nm else nm.group(1))
    return a.strip()[:120]


print("pre-observe: ", act())
for i in range(3):
    time.sleep(7)
    print("t+%2ds      : " % (7 * (i + 1)), act())
print("GET /launch/dev")
g("/launch/dev")
for i in range(5):
    time.sleep(6)
    print("launch t+%2ds: " % (6 * (i + 1)), act())
