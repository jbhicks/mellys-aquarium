"""Why does /launch/dev bounce to home on the stick today? Check launch
response codes verbosely, dev-slot presence in /query/apps, and whether the
installed-but-unlaunchable pattern is specific to dev."""
import re
import subprocess

import keyring

pwd = keyring.get_password("roku_dev", "api")
B = "http://%s:8060" % (__import__("roku_config", fromlist=["die_if_missing_ip"]).die_if_missing_ip("probe_launch_bounce.py"))


def c(args):
    r = subprocess.run(["curl.exe", "-sS", "--max-time", "15"] + args,
                       capture_output=True, text=True, encoding="utf8",
                       errors="replace")
    return r.stdout or ""


def act(tag):
    a = re.sub(r"\s+", " ", c([B + "/query/active-app"]))
    print("%-28s %s" % (tag, a[:200]))


apps = c(["--digest", "-u", "rokudev:" + pwd, B + "/query/apps"])
print("dev in app list:", "dev" in apps, "| Aquatic:", "123095" in apps)
r = c(["-i", B + "/launch/dev"])
print("launch/dev:", r.splitlines()[0] if r else "(no response)")
import time
for t in (4, 8, 14):
    time.sleep(4)
    act("t+%ds" % t)
r = c(["-i", B + "/launch/123095"])
print("launch 123095:", r.splitlines()[0] if r else "(no response)")
time.sleep(6)
act("after AL launch")
c([B + "/buttonpress/Home"])
