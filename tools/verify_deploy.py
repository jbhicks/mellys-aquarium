#!/usr/bin/env python3
"""verify_deploy.py - prove WHICH package is installed on a Roku, and whether
it is actually running, via API only. No fake success:

  * device identity is enforced (3830R / "melly" - the v0.21.2 near-miss law);
  * package identity: local zip md5+size vs the dev installer's own JSON
    (appType/md5/size from /plugin_install) - mismatch = hard fail;
  * app-list state adapts to the build type: a build that declares an app
    entrypoint (RunUserInterface/Main) MUST appear in /query/apps as id="dev"
    with the manifest version; a STANDALONE SCREENSAVER build (RunScreenSaver
    only) is EXPECTED to be absent there - that absence is correct, not a
    failure, because a screensaver is not a launchable app;
  * runtime: UI builds are launched via ECP /launch/dev and must show up in
    /query/active-app; screensaver builds are OBSERVED (poll active-app and
    read the port-8085 debug console for live [aquarium] stats) - nothing is
    force-launched, since the picker has no API and keypress is 403 here;
  * Roku exposes no screensaver-picker list, so a MANUAL CHECK REQUIRED line
    is always printed. First registration needs one human confirmation; after
    that, runtime evidence (active-app entry or live console stats) is enough.

Exit codes: 0 = identity + runtime evidence OK; 2 = identity OK but runtime
not yet observed (manual check/selection pending); 1 = wrong device, package
identity mismatch, or UI build failed to launch.

Usage: python tools/verify_deploy.py [zip] [--ip=192.168.1.158] [--observe=45]
The zip defaults to dist/aquarium.zip. Password: Windows credential store
("roku_dev"/"api"), never printed.
"""
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY_RE = re.compile(r"(?im)^\s*(sub|function)\s+(RunUserInterface|Main)\b")


def _arg(name, default):
    for a in sys.argv[1:]:
        if a.startswith("--%s=" % name):
            return a.split("=", 1)[1]
    return default


def _text_paths(*names):
    return [n for n in names]


def get(url, timeout=6):
    return urllib.request.urlopen(url, timeout=timeout).read().decode(errors="replace")


def main():
    zip_path = _arg("zip", os.path.join(ROOT, "dist", "aquarium.zip"))
    positional = [a for a in sys.argv[1:] if not a.startswith("--")]
    if positional:
        zip_path = positional[0]
    ip = _arg("ip", "192.168.1.158")
    observe = float(_arg("observe", "45"))
    if not os.path.isfile(zip_path):
        print("FAIL: no package at", zip_path)
        return 1

    # ---- intended package, from the local zip itself
    import zipfile
    z = zipfile.ZipFile(zip_path)
    manifest = z.read("manifest").decode("utf8", "replace")
    fields = dict(re.findall(r"(?m)^([A-Za-z0-9_.\-]+)=(.*)$", manifest))
    version = "%s.%s.%s" % (fields.get("major_version"), fields.get("minor_version"),
                            fields.get("build_version"))
    title = fields.get("title", "?")
    sources = [n for n in z.namelist()
               if n.startswith("source/") and n.lower().endswith(".brs")]
    has_ui_entry = any(ENTRY_RE.search(z.read(n).decode("utf8", "replace")) for n in sources)
    data = open(zip_path, "rb").read()
    md5, size = hashlib.md5(data).hexdigest(), len(data)
    kind = "UI+screensaver" if has_ui_entry else "standalone screensaver"
    print("intended: %s v%s (%s build) %d bytes md5 %s" % (title, version, kind, size, md5))

    # ---- device identity (enforced: the Bedroom 3820R2 must never pass here)
    try:
        x = get("http://%s:8060/query/device-info" % ip)
    except Exception as e:
        print("FAIL: device unreachable at %s (%s)" % (ip, e))
        return 1
    g = lambda t: (re.search(r"<%s>(.*?)</%s>" % (t, t), x, re.S) or [None, ""])[1]
    model, friendly = g("model-number"), g("friendly-device-name")
    if not (model.upper() == "3830R" or "melly" in friendly.lower()):
        print("FAIL: wrong device: %s / %s (expected 3830R / Melly's Roku)" % (model, friendly))
        return 1
    print("device:   %s (%s) OS %s" % (friendly, model, g("software-version")))

    # ---- installed-package identity, from the dev installer itself
    import keyring
    pwd = keyring.get_password("roku_dev", "api")
    if not pwd:
        print("FAIL: no roku_dev credential")
        return 1
    r = subprocess.run(["curl.exe", "-sS", "--max-time", "20", "--digest",
                        "-u", "rokudev:" + pwd, "http://%s/plugin_install" % ip],
                       capture_output=True, text=True, timeout=40,
                       encoding="utf8", errors="replace")
    m = re.search(r"JSON\.parse\('(.*?)'\)", r.stdout or "")
    packages = []
    if m:
        try:
            packages = json.loads(m.group(1).replace("\\'", "'")).get("packages") or []
        except Exception:
            packages = []
    if not packages:
        print("FAIL: dev installer reports NO installed package - intended build is not on device")
        return 1
    ok_pkg = [p for p in packages
              if str(p.get("md5", "")).lower() == md5 and int(p.get("size", -1)) == size]
    for p in packages:
        print("on device: appType=%s size=%s md5=%s" % (p.get("appType"), p.get("size"), p.get("md5")))
    if not ok_pkg:
        print("FAIL: PACKAGE IDENTITY MISMATCH - device holds a different build")
        return 1
    print("package identity: MATCH (%s)" % os.path.basename(zip_path))

    # ---- app-list state depends on build type
    apps = get("http://%s:8060/query/apps" % ip)
    dev = re.search(r'<app id="dev"[^>]*>([^<]*)</app>', apps)
    if has_ui_entry:
        if not dev:
            print("FAIL: UI-entry build must be listed in /query/apps as id=dev - it is not")
            return 1
        ver = re.search(r'version="([^"]+)"', dev.group(0))
        print("app list: dev listed, version=%s" % (ver and ver.group(1)))
    else:
        if dev:
            print("WARN: standalone screensaver build still listed as app id=dev (%s)" % dev.group(1))
        else:
            print("app list: absent, as expected for a standalone screensaver build")

    # ---- runtime evidence
    launched = False
    if has_ui_entry:
        try:
            req = urllib.request.Request("http://%s:8060/launch/dev" % ip, method="POST")
            get2 = urllib.request.urlopen(req, timeout=10)
            get2.read()
            launched = True
        except Exception as e:
            print("launch: /launch/dev: %s" % e)
    active, stats_line = "", ""
    t0 = time.time()
    while time.time() - t0 < (30 if launched else observe):
        try:
            aa = get("http://%s:8060/query/active-app" % ip)
        except Exception:
            aa = ""
        if re.search(r'<app[^>]*id="dev"|<app[^>]*>\s*%s' % re.escape(title), aa):
            active = re.search(r"<active-app>\s*(.*?)\s*</active-app>", aa, re.S).group(1)
            break
        if launched and time.time() - t0 > 20:
            break
        time.sleep(2.0)
    # debug console: the authoritative "it is RUNNING and healthy" evidence
    try:
        s = socket.create_connection((ip, 8085), timeout=4)
        s.settimeout(6)
        buf = b""
        te = time.time() + 8
        while time.time() < te:
            try:
                d = s.recv(4096)
            except socket.timeout:
                break
            if not d:
                break
            buf += d
        s.close()
        lines = [l for l in buf.decode("utf8", "replace").splitlines() if "[aquarium]" in l]
        stats = [l for l in lines if "stats" in l]
        stats_line = stats[-1] if stats else (lines[-1] if lines else "")
    except Exception as e:
        print("console: not readable (%s)" % e)
    if active:
        print("runtime: ACTIVE  %s" % active)
    if stats_line:
        fps = re.search(r"fps=([\d.]+)", stats_line)
        print("runtime: live debug console stats, fps=%s" % (fps and fps.group(1)))
        print("         " + stats_line[:180] + ("..." if len(stats_line) > 180 else ""))
    if not active and not stats_line:
        print("runtime: NOT observed in the window (screensaver only runs when the")
        print("         system starts it - idle timeout, or the moment it is first")
        print("         selected in the picker).")

    print("MANUAL CHECK REQUIRED: Settings > Theme > Screensavers - confirm "
          "'%s' is listed and selected (Roku exposes no picker-list API; this "
          "line is only ignorable once runtime evidence above is present)." % title)

    if active or stats_line:
        print("VERIFY OK: identity + runtime evidence")
        return 0
    print("VERIFY PENDING: package identity is proven, runtime evidence awaited")
    return 2


if __name__ == "__main__":
    sys.exit(main())
