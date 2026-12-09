"""Observe the 12.5+ IDK launch gate on Melly's 15.3.4 stick (DEVLOG 18aa).

We know from Roku's blog + staff posts that OS 12.5 (Sept 2023) stopped
launching IDK apps, and we now know exactly what an IDK app is
(squashfs.bin: shell channel + roIDK main.brs + ELF, tools/revndk). What
we only infer is WHERE the refusal happens. This script makes that an
observation:

  1. GET / (dev-installer home) - current dev-slot app, as baseline;
  2. POST the real idk_ShaderDemo_1.squashfs.bin to /plugin_install -
     does the installer reject the package, accept it, or not care?
  3. if accepted: GET /launch/<id>, then poll /query/active-app - does the
     native app hold the foreground or bounce to homescreen?

Nothing here alters or bypasses the check; it only watches the stock
firmware answer. The aquarium dev build is re-deployed afterwards
(deploy_roku.py) because the slot is single-tenant.

Usage: python tools/revndk/probe_idk_gate.py [ip]
"""
import re
import subprocess
import sys
import time

import keyring

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import roku_config as _rcfg
IP = sys.argv[1] if len(sys.argv) > 1 else _rcfg.die_if_missing_ip("probe_idk_gate.py")
BIN = r"tools/revndk/apps/idk_ShaderDemo_1.squashfs.bin"
BASE = "http://%s:8060" % IP      # ECP: queries, launch
DEV = "http://%s" % IP            # port 80: dev-installer pages + plugin_install

pwd = keyring.get_password("roku_dev", "api")
if not pwd:
    sys.exit("no roku_dev/api password in credential store")


def curl(args, timeout=30):
    return subprocess.run(
        ["curl.exe", "-sS", "--max-time", str(timeout), "--digest",
         "-u", "rokudev:" + pwd] + args,
        capture_output=True, text=True, timeout=timeout + 15,
        encoding="utf8", errors="replace").stdout


info = curl([BASE + "/query/device-info"])
for tag in ("software-version", "build-number", "model-number"):
    m = re.search(r"<%s>(.*?)</%s>" % (tag, tag), info)
    print("%-16s %s" % (tag, m.group(1) if m else "?"))

home = curl([DEV + "/"])
dev_apps = re.findall(r'/show/(\S+?)"[^>]*>\s*([^<]+)<', home)
print("\n--- step 1: dev slot baseline ---")
print("installed dev entries:", dev_apps or "none found in page")

print("\n--- step 2: POST %s to /plugin_install ---" % BIN)
out = curl(["-F", "mysubmit=Install", "-F", "archive=@" + BIN,
            DEV + "/plugin_install"], timeout=240)
plain = re.sub(r"<[^>]+>", " ", out)
plain = re.sub(r"\s+", " ", plain)
print("installer page text:", plain[:700])

launch_ok = "Install Success" in out or "Identical to previous" in out
print("install accepted by installer:", launch_ok)

if launch_ok:
    print("\n--- step 3: launch the dev app, poll active-app ---")
    home2 = curl([DEV + "/"])
    rows = re.findall(r'/show/(\S+?)"', home2)
    print("installed rows now:", rows)
    target = "/launch/" + rows[0] if rows else None
    if target:
        curl([BASE + target])
        for t in range(4):
            time.sleep(4)
            act = curl([BASE + "/query/active-app"])
            m = re.search(r'<app id="([^"]+)"[^>]*>(.*?)</app>', act, re.S)
            nm = re.search(r"<name>(.*?)</name>", m.group(2)) if m else None
            print("t+%2ds active app: %s %r" % (4 * (t + 1),
                                                m.group(1) if m else "?!",
                                                nm.group(1) if nm else "?"))
    else:
        print("no launchable id found")
