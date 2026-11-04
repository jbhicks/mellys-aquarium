"""Deploys dist/aquarium.zip to Melly's Roku (192.168.1.158) using the dev
password from Windows Credential Manager (service "roku_dev", account "api").
Never prints the password.

Usage: python tools/deploy_roku.py
"""
import keyring
import subprocess
import os
import sys

IP = "192.168.1.158"
pwd = keyring.get_password("roku_dev", "api")
if not pwd:
    print("no roku_dev password in credential store; set it first")
    sys.exit(1)

zippath = os.path.abspath("dist/aquarium.zip")
print("deploying", zippath, os.path.getsize(zippath), "bytes ->", IP)
r = subprocess.run(
    ["curl.exe", "-sS", "--max-time", "240", "--digest",
     "-u", "rokudev:" + pwd,
     "-F", "mysubmit=Install",
     "-F", "archive=@" + zippath,
     "http://%s/plugin_install" % IP],
    capture_output=True, text=True, timeout=300, encoding="utf8", errors="replace")
out = (r.stdout or "") + (r.stderr or "")
ok = ("Install Success" in out) or ("Identical to previous" in out)
print("install ok:", ok)
if not ok:
    print(out[-1200:])
    sys.exit(1)
