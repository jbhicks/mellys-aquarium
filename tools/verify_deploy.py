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
    /query/active-app as <app id="dev">; a registered standalone screensaver
    build shows up as <screensaver id="dev" type="ssvr" version=...> while it
    is running - or, in breakout/preview context, <breakout-app id="dev">;
    all are accepted, nothing else counts (id=dev required, and
    for the screensaver element also type=ssvr). Debug console: port 8087 is
    the screensaver-context telnet per Roku docs; 8085 is the app-context one
    - each build type tries its own port first, the other as fallback.
  * Roku exposes no screensaver-picker list, so a MANUAL CHECK REQUIRED line
    is always printed. First registration needs one human confirmation; after
    that, runtime evidence (active-app entry or live console stats) is enough.

Exit codes: 0 = identity + runtime evidence OK; 2 = identity OK but runtime
not yet observed (manual check/selection pending); 1 = wrong device, package
identity mismatch, or UI build failed to launch.

Usage: python tools/verify_deploy.py [zip] [--ip=<ROKU_DEV_IP>] [--observe=45]
                                     [--label=PRODUCTION|TEST]
The zip defaults to dist/aquarium.zip. --label stamps every verdict line with
WHICH package build this check is about: runtime evidence observed while a
test package is installed is TEST evidence, never production runtime proof.
Password: Windows credential store ("roku_dev"/"api"), never printed.
"""
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

try:
    import keyring
except Exception:
    keyring = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roku_config as _rcfg  # noqa: E402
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
    ip = _arg("ip", "") or _rcfg.default_roku_ip()
    if not ip:
        print("FAIL: set --ip=… or ROKU_IP / ROKU_HOST (no in-tree LAN default)")
        return 2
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
    label = _arg("label", "PRODUCTION")
    print("intended [%s]: %s v%s (%s build) %d bytes md5 %s" % (
        label, title, version, kind, size, md5))

    # ---- device identity (enforced: the Bedroom 3820R2 must never pass here)
    try:
        x = get("http://%s:8060/query/device-info" % ip)
    except Exception as e:
        print("FAIL: device unreachable at %s (%s)" % (ip, e))
        return 1
    g = lambda t: (re.search(r"<%s>(.*?)</%s>" % (t, t), x, re.S) or [None, ""])[1]
    model, friendly = g("model-number"), g("friendly-device-name")
    if not _rcfg.matches_target_device(model, friendly):
        print("FAIL: wrong device: %s / %s (expected %s / %s; set ROKU_ALLOW_ANY_DEVICE=1 to override)"
              % (model, friendly, _rcfg.target_model(), _rcfg.target_friendly()))
        return 1
    print("device:   %s (%s) OS %s" % (friendly, model, g("software-version")))

    # ---- installed-package identity, from the dev installer itself
    pwd = None
    if keyring is not None:
        pwd = keyring.get_password("roku_dev", "api")
    if not pwd:
        pwd = os.environ.get("ROKU_DEV_PASSWORD")
    if not pwd:
        print("FAIL: no roku_dev credential")
        return 1
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        print("FAIL: curl or curl.exe not found on PATH")
        return 1
    r = subprocess.run([curl, "-sS", "--max-time", "20", "--digest",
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
    def runtime_evidence(xml):
        """Return proof of OUR running instance only. Valid elements:
          <app id="dev">                      - UI-entry build running
          <screensaver id="dev" type="ssvr">  - registered screensaver running
          <breakout-app id="dev">             - breakout/preview context running
        Anything else (another channel's screensaver, a bare title) proves
        nothing about this package and returns ""."""
        m = re.search(r'<app id="dev"[^>]*>([^<]*)</app>', xml)
        if m:
            ver = re.search(r'version="([^"]+)"', m.group(0))
            return 'app id=dev v%s: %s' % (ver and ver.group(1), m.group(1))
        for tag, attrs_need in (('screensaver', 'type="ssvr"'), ('breakout-app', None)):
            for m in re.finditer(r'<%s([^>]*)>([^<]*)</%s>' % (tag, tag), xml):
                attrs, name = m.group(1), m.group(2).strip()
                if 'id="dev"' not in attrs:
                    continue
                if attrs_need and attrs_need not in attrs:
                    return ('ANOMALY: <%s id=dev> lacks %s - not a registered '
                            'screensaver element' % (tag, attrs_need))
                ver = re.search(r'version="([^"]+)"', attrs)
                v = ver.group(1) if ver else version  # breakout may omit version
                if v != version:
                    return ('RUNNING via <%s> id=dev, VERSION MISMATCH (%s vs %s)'
                            % (tag, v, version))
                return 'RUNNING via <%s> id=dev v%s: %s' % (tag, v, name)
        return ""

    active, stats_line, stats_port = "", "", None
    stats_startup, stats_live = "", False
    t0 = time.time()
    while time.time() - t0 < (30 if launched else observe):
        try:
            aa = get("http://%s:8060/query/active-app" % ip)
        except Exception:
            aa = ""
        active = runtime_evidence(aa)
        if active:
            break
        if launched and time.time() - t0 > 20:
            break
        time.sleep(2.0)
    # debug console: the authoritative "it is RUNNING and healthy" evidence.
    # Screensaver context logs to 8087 (Roku docs); app context to 8085.
    # The console REPLAYS BACKLOG on connect (measured 2026-11-13: a
    # screensaver that had been dead for ~5 min served frozen t=2700s stats
    # on a fresh connection and looked perfectly live). So liveness must be
    # proven by ADVANCING output inside the window: keep reading until the
    # stats uptime counter increases (the stats cycle is 60 s, so the window
    # is >60 s) or a boot line of this very connection arrives.
    for port in ((8087, 8085) if not has_ui_entry else (8085, 8087)):
        try:
            s = socket.create_connection((ip, port), timeout=4)
            buf = b""
            te = time.time() + 75
            uptimes = []
            startup = ""
            while time.time() < te:
                s.settimeout(max(0.2, te - time.time()))
                try:
                    d = s.recv(4096)
                except socket.timeout:
                    continue
                if not d:
                    break
                buf += d
                txt = buf.decode("utf8", "replace")
                uptimes = [int(x) for x in re.findall(r"stats t=(\d+)s", txt)]
                if not startup:
                    m = re.search(r"\[aquarium\] (v\S+ start[^\r\n]*)", txt)
                    if m:
                        startup = m.group(1)
                if len(uptimes) >= 2 and uptimes[-1] > uptimes[0]:
                    break  # advancing: the instance is alive RIGHT NOW
            s.close()
            lines = [l for l in buf.decode("utf8", "replace").splitlines() if "[aquarium]" in l]
            stats = [l for l in lines if "stats" in l]
            if lines:
                stats_line = stats[-1] if stats else lines[-1]
                stats_port = port
                stats_startup = startup
                stats_live = bool(startup) or (len(uptimes) >= 2
                                               and uptimes[-1] > uptimes[0])
                break
        except Exception:
            continue
    if active:
        print("runtime: %s" % active)
    version_stale = False
    if stats_line:
        fps = re.search(r"fps=([\d.]+)", stats_line)
        if stats_live:
            print("runtime: LIVE debug console on port %s, fps=%s (stats uptime"
                  " advancing or boot line seen this connection)" % (stats_port,
                                                                     fps and fps.group(1)))
            if stats_startup:
                print("runtime: boot line this connection: %s" % stats_startup)
                if not stats_startup.startswith("v%s " % version):
                    print("runtime: RUNNING VERSION IS NOT THE INSTALLED ONE "
                          "(boot v%s..., package v%s)" % (
                              stats_startup[1:].split()[0], version))
                    version_stale = True
        else:
            print("runtime: console on port %s showed ONLY BACKLOG (uptime frozen"
                  " in-window): a stale/dead instance's replay, NOT live proof" % stats_port)
            version_stale = True
        print("         " + stats_line[:180] + ("..." if len(stats_line) > 180 else ""))
    if not active and not stats_line:
        print("runtime: NOT observed in the window (screensaver only runs when the")
        print("         system starts it - idle timeout, or the moment it is first")
        print("         selected in the picker).")

    print("MANUAL CHECK REQUIRED: Settings > Theme > Screensavers - confirm "
          "'%s' is listed and selected (Roku exposes no picker-list API; this "
          "line is only ignorable once runtime evidence above is present)." % title)

    if (active or (stats_line and stats_live)) and not version_stale:
        print("VERIFY OK: identity + runtime evidence [%s]" % label)
        if label.upper() == "TEST":
            print("         NOTE: this is TEST-package runtime evidence only;")
            print("         production proof requires this same check passing")
            print("         with the production zip installed.")
        return 0
    print("VERIFY PENDING: package identity is proven, runtime evidence awaited")
    return 2


if __name__ == "__main__":
    sys.exit(main())
