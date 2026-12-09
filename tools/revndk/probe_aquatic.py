"""Aquatic Life (123095) - live characterization + package-URL recon.

§18y said it is a native NDK app, yet /query/apps reports type="appl"
like any channel. Evidence gathered here:

 1. scan the dev-installer HTML+JS for any per-app DOWNLOAD route (the
    installer keeps installed apps - maybe it can serve store pkgs too);
 2. launch 123095, watch device-info power/video state while it runs
    (real-time GL vs video loop vs SceneGraph differ in media-player and
    video-mode hints), then read active-app;
 3. return to home.

Launch/observe only - the app is free and already installed. Uses the
urllib digest-opener pattern from tools/re/query_device.py (subprocess
curl loses the digest handshake on POSTs).
"""
import http.cookiejar
import json
import re
import sys
import time
import urllib.parse
import urllib.request

import keyring

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import roku_config as _rcfg
IP = sys.argv[1] if len(sys.argv) > 1 else _rcfg.die_if_missing_ip("probe_aquatic.py")
pwd = keyring.get_password("roku_dev", "api")

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(
    urllib.request.HTTPDigestAuthHandler(
        urllib.request.HTTPPasswordMgrWithDefaultRealm()),
    urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", "revndk-probe")]


def req(url, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    try:
        return op.open(url, data=body, timeout=15).read().decode("utf-8", "replace")
    except Exception as e:
        return "ERR " + str(e)


def ecp(path, data=None):
    return req("http://%s:8060%s" % (IP, path), data)


def dev_http(path, data=None):
    return req("http://%s%s" % (IP, path), data)


print("== 1. installer routes ==")
h = dev_http("/plugin_install")
print("page chars:", len(h))
print("hrefs:", sorted(set(re.findall(r"""['"](/[a-zA-Z_/.]+)['"]""", h)))[:30])
for js in ("js/common.js", "js/external.js"):
    t = dev_http("/" + js)
    hits = sorted(set(re.findall(r"""["'`/]*(\w*(?:package|download|show|export)\w*)"""
                             r"""["'`]?\s*["')]?\s*\+?\s*["']?([\w${}/.-]*)""",
                             t, re.I)))
    print("%-16s -> %s" % (js, hits[:20] if t[:3] != "ERR" else t[:60]))

print("\n== 2. launch Aquatic Life, observe ==")


def dev(tag):
    info = ecp("/query/device-info")
    d = dict(re.findall(r"<([a-z-]+)>(.*?)</\1>", info))
    interesting = {k: v for k, v in d.items()
                   if any(w in k for w in ("power", "video", "playback", "media", "app"))}
    print("%-10s %s" % (tag, interesting))


dev("before")
print("launch:", ecp("/launch/123095", {"params": ""}).strip()[:80] or "ok")
for t in range(5):
    time.sleep(5)
    dev("t+%ds" % (5 * (t + 1)))
print("active-app:", re.sub(r"\s+", " ", ecp("/query/active-app")).strip()[:220])
print("media-player:", re.sub(r"\s+", " ", ecp("/query/media-player")).strip()[:220])
ecp("/buttonpress/Home", {"params": ""})
time.sleep(3)
print("after Home:", re.sub(r"\s+", " ", ecp("/query/active-app")).strip()[:150])
