"""Authenticated Roku device query - what is ACTUALLY installed on the stick.

The unauthenticated /query/apps endpoint 403s on current firmware, but the
developer password (same keyring entry deploy_roku.py uses) logs in and
returns the full app list, including firmware-bundled screensavers. This is
how we find out whether Melly's stick really carries "Aquatic Life" - the
question raised when Joshua pointed out the original apparently runs on
this exact hardware.

Usage: python tools/re/query_device.py [ip]
"""
import http.cookiejar
import re
import sys
import urllib.parse
import urllib.request

import keyring

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import roku_config as _rcfg
IP = sys.argv[1] if len(sys.argv) > 1 else _rcfg.die_if_missing_ip("query_device.py")
BASE = "http://%s:8060" % IP

pwd = keyring.get_password("roku_dev", "api")
if not pwd:
    sys.exit("no roku_dev/api password in credential store")

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def get(path):
    return opener.open(BASE + path, timeout=10).read().decode("utf-8", "replace")


import base64
import subprocess


def curl(path):
    return subprocess.run(
        ["curl.exe", "-sS", "--max-time", "15", "--digest",
         "-u", "rokudev:" + pwd, BASE + path],
        capture_output=True, text=True, timeout=30,
        encoding="utf8", errors="replace").stdout


def get(path):
    return curl(path)


info = get("/query/device-info")
for tag in ("model-name", "model-number", "software-version", "is-tv",
            "active-video-mode", "ui-resolution", "hdr-capability",
            "platform", "serial-number", "developer-enabled"):
    m = re.search(r"<%s>(.*?)</%s>" % (tag, tag), info, re.S)
    if m:
        print("%-18s %s" % (tag, m.group(1).strip()))

body = get("/query/apps")
apps = re.findall(r'<app id="(\d+)" type="([a-z]+)"[^>]*>(.*?)</app>', body, re.S)
print("\ninstalled apps: %d" % len(apps))
for aid, kind, rest in apps:
    name = re.search(r"<name>(.*?)</name>", rest)
    print("  %-10s %-8s %s" % (aid, kind, name.group(1) if name else "?"))
