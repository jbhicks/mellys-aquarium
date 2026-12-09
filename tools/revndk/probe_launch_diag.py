"""ECP app-launch 404 diagnostic (post-18ad day).

Symptom: on the 15.3.4 stick, /launch/<any id> returns 404 in every ECP
mode (limited->permissive->enabled) even digest-authed, while queries and
/keypress work - and it survived a reboot. Try launch variants, confirm
the dev slot still exists, report uptime. Read-mostly (launch attempts are
harmless; 60831 = Roku Connection Tester).
"""
import re
import subprocess
import time

import keyring

B = "http://%s:8060" % (__import__("roku_config", fromlist=["die_if_missing_ip"]).die_if_missing_ip("probe_launch_diag.py"))
pwd = keyring.get_password("roku_dev", "api")


def code(u, extra=None):
    a = ["curl.exe", "-sS", "--max-time", "8", "--digest", "-u", "rokudev:" + pwd,
         "-o", "NUL", "-w", "%{http_code}"]
    if extra:
        a += extra
    return subprocess.run(a + [u], capture_output=True, text=True).stdout.strip()


def plain(u):
    return subprocess.run(["curl.exe", "-sS", "--max-time", "8", u],
                          capture_output=True, text=True).stdout or ""


apps = plain(B + "/query/apps")
print("dev slot present:", "<app id=\"dev\"" in apps)
print("app count:", len(re.findall(r"<app ", apps)))
print("GET  launch/dev          ", code(B + "/launch/dev"))
print("GET  launch/dev?x=1      ", code(B + "/launch/dev?x=1"))
print("POST launch/dev          ", code(B + "/launch/dev", ["-X", "POST"]))
print("POST keypress Select     ", code(B + "/keypress/Select", ["-X", "POST"]))
print("GET  launch/60831        ", code(B + "/launch/60831"))
time.sleep(6)
print("active:", re.sub(r"\s+", " ", plain(B + "/query/active-app"))[:200])
m = re.search(r"<uptime>(.*?)</", plain(B + "/query/device-info"))
print("uptime(s):", m.group(1) if m else "?")
