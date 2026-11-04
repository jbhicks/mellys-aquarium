"""Deploys dist/aquarium.zip to Melly's Roku using the dev password from
Windows Credential Manager (service "roku_dev", account "api"). Never prints
the password.

Usage: python tools/deploy_roku.py [ip]
With no argument it tries 192.168.1.158, then discovers the Streaming Stick
4K (3830X) on the LAN if DHCP moved it.
"""
import keyring
import socket
import subprocess
import os
import urllib.request
import re
import sys
import time


def _device_info(ip, timeout=4):
    try:
        x = urllib.request.urlopen(
            "http://%s:8060/query/device-info" % ip, timeout=timeout
        ).read().decode(errors="replace")
        def g(tag):
            m = re.search(r"<%s>(.*?)</%s>" % (tag, tag), x, re.S)
            return m.group(1).strip() if m else ""
        return g("model-name") + " " + g("friendly-device-name")
    except Exception:
        return ""


def _dev_enabled(ip, timeout=4):
    """True/False from ECP device-info, or None if ECP can't answer."""
    try:
        x = urllib.request.urlopen(
            "http://%s:8060/query/device-info" % ip, timeout=timeout
        ).read().decode(errors="replace")
        m = re.search(r"<developer-enabled>(.*?)</developer-enabled>", x, re.S)
        return (m.group(1).strip().lower() == "true") if m else None
    except Exception:
        return None


def _reachable(ip, port=80, timeout=1.0):
    try:
        s = socket.socket()
        s.settimeout(timeout)
        ok = s.connect_ex((ip, port)) == 0
        s.close()
        return ok
    except Exception:
        return False


def _discover():
    # scan the /24 for ECP and pick the Streaming Stick 4K (3830X)
    import concurrent.futures

    def probe(i):
        ip = "192.168.1.%d" % i
        if _reachable(ip, 8060, 0.35):
            info = _device_info(ip, 3)
            if "3830" in info or "Streaming Stick 4K" in info:
                return ip
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=128) as ex:
        hits = [hit for hit in ex.map(probe, range(1, 255)) if hit]
    # Prefer one that actually accepts installs; a second Roku with
    # developer mode off must not shadow the real target.
    for ip in hits:
        if _reachable(ip, 80, 0.5):
            return ip
    return hits[0] if hits else None


IP = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "192.168.1.158"
WAIT = 1800 if "--wait" in sys.argv[1:] else 0
if len(sys.argv) <= 1 or sys.argv[1].startswith("-"):
    if not _reachable(IP):
        found = _discover()
        if not found:
            print("Roku not reachable at %s and no Streaming Stick 4K found" % IP)
            if not WAIT:
                sys.exit(1)
        else:
            IP = found
            print("discovered Roku at", IP)

deadline = time.time() + WAIT
next_scan = time.time() + 30
while True:
    dev = _dev_enabled(IP)
    if dev is True and _reachable(IP):
        break
    if time.time() >= deadline:
        if dev is False:
            print("Roku %s reports developer-enabled=false, so the installer on port 80" % IP)
            print("is closed. On that Roku: Home x3, Up x2, Right, Left, Right, Left, Right,")
            print("choose 'Enable developer mode', accept, and let it reboot. Then rerun")
            print("this script (it rediscovers the IP if DHCP moves it).")
        else:
            print("timed out waiting for Roku %s to accept installs" % IP)
        sys.exit(2)
    print("waiting for developer mode on %s (Ctrl+C to stop) ..." % IP)
    time.sleep(10)
    if time.time() >= next_scan or not _reachable(IP, 8060, 0.6):
        next_scan = time.time() + 30
        found = _discover()
        if found and found != IP:
            IP = found
            print("Roku moved to", IP)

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
