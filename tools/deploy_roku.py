"""Deploys dist/aquarium.zip to Melly's Roku using the dev password from
Windows Credential Manager (service "roku_dev", account "api"). Never prints
the password.

Usage: python tools/deploy_roku.py [ip] [--wait[=MINUTES]] [--witness[=MINUTES]]
                              [--preflight-only]
With no IP it tries 192.168.1.158, then scans the /24 for Melly's
Streaming Stick Plus (model-number 3830R). --wait polls for the Roku /
developer mode and deploys automatically (default 30 minutes).
--preflight-only runs the deploy-guard interpreter/deps check and exits 0
before any device contact or gate run (verification aid, see _gate_preflight).

This channel is a STANDALONE SCREENSAVER: it cannot be launched over the
network (/launch/dev -> 404 is correct behaviour, not a fault), and the old
/keydown/PowerOff "force relaunch" STRANDS this stick (no network wake). So
after a green install this script verifies package identity WITHOUT the
screensaver running, prints the one human action that starts it, and with
--witness waits a bounded time for the screensaver element to appear before
running the port-8087 runtime witness (verify_deploy.py). Exit codes:
0 = installed (and witnessed, with --witness); 2 = installed+verified but
timed out waiting for the screensaver to start (NOT a package failure);
3 = refused at deploy-guard preflight (gate interpreter cannot import the
gate's hard deps - run with .venv/bin/python).
"""
import json
import socket
import subprocess
import os
import urllib.request
import re
import sys
import time
import hashlib
import shutil

try:
    import keyring
except Exception:
    keyring = None

# ---------------------------------------------------------------------------
# DEPLOY-GUARD (incident 2026-11-22): the ROKU-01 gate below re-invokes
# tools/check_all.py with sys.executable. Under a system python that lacks
# PIL/numpy the gate produced 10 false-red ModuleNotFoundError stages and the
# deploy refused upload for the wrong reason. So: prefer the repo venv
# interpreter for the gate subprocess (same .venv idiom as
# tools/webgl/pilot/film.py), and fail fast - before ANY network/device
# contact or long gate run - if the chosen interpreter cannot import the
# gate's hard deps. Nothing above this block may touch the network; tests
# exec the source up to the guard-end sentinel line below.
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATE_DEPS = ("PIL", "numpy")  # hard imports of the gate suite's stages


def _venv_python(root=None):
    """Repo venv interpreter path if it exists, else None."""
    root = root or REPO_ROOT
    if os.name == "nt":
        cand = os.path.join(root, ".venv", "Scripts", "python.exe")
    else:
        cand = os.path.join(root, ".venv", "bin", "python")
    return cand if os.path.exists(cand) else None


def _resolve_gate_python(root=None):
    """Interpreter for the gate subprocess, plus a source label or warning."""
    venv = _venv_python(root)
    if venv:
        return venv, "repo venv"
    return sys.executable, ("WARNING: repo venv python not found under %s; "
                            "falling back to sys.executable %s"
                            % (os.path.join(root or REPO_ROOT, ".venv"),
                               sys.executable))


def _probe_gate_deps(py, deps=GATE_DEPS, timeout=60):
    """Import-probe `deps` inside interpreter `py`; return (ok, missing, detail).

    Local subprocess only - no network, no gate, no device contact.
    """
    code = (
        "import json, sys\n"
        "missing = []\n"
        "for _m in %r:\n"
        "    try:\n"
        "        __import__(_m)\n"
        "    except BaseException:\n"
        "        missing.append(_m)\n"
        "print(json.dumps({'exe': sys.executable, 'missing': missing}))\n"
    ) % (list(deps),)
    try:
        r = subprocess.run([py, "-c", code], capture_output=True,
                           text=True, timeout=timeout)
    except Exception as exc:
        return False, list(deps), "probe could not run %s (%s)" % (py, exc)
    try:
        payload = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return False, list(deps), "probe gave no verdict (exit %s): %s" % (
            r.returncode, (r.stderr or r.stdout).strip()[-200:])
    missing = payload.get("missing") or []
    return (not missing), missing, (payload.get("exe") or py)


def _gate_preflight():
    """Pick + validate the gate interpreter; loud actionable fail BEFORE any
    network/subprocess gate work. Returns the interpreter path."""
    py, how = _resolve_gate_python()
    if how != "repo venv":
        print(how)
    ok, missing, detail = _probe_gate_deps(py)
    if not ok:
        print("")
        print("DEPLOY REFUSED AT PREFLIGHT - no gate ran, no network, nothing")
        print("was uploaded. The ROKU-01 gate would run under %s, which cannot"
              % py)
        print("import: %s  (probe detail: %s)" % (", ".join(missing), detail))
        print("Run the deployer with the repo venv, from the repo root:")
        print("    .venv/bin/python tools/deploy_roku.py [args]")
        sys.exit(3)
    return py
# DEPLOY-GUARD-END: everything above is network-free defs; tests exec up to
# this line. Nothing above may call the flow (split on "DEPLOY-GUARD-END").

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roku_config as _rcfg  # noqa: E402


def _device_info(ip, timeout=4):
    try:
        x = urllib.request.urlopen(
            "http://%s:8060/query/device-info" % ip, timeout=timeout
        ).read().decode(errors="replace")
        def g(tag):
            m = re.search(r"<%s>(.*?)</%s>" % (tag, tag), x, re.S)
            return m.group(1).strip() if m else ""
        return "%s|%s|%s" % (
            g("model-number"), g("model-name"), g("friendly-device-name")
        )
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
    # Scan the /24 for ECP and pick Melly's Streaming Stick Plus 3830R.
    # Match the exact model-number: the Bedroom Roku is a 3820R2 and must
    # never be a deploy target (v0.21.2 nearly installed onto it).
    import concurrent.futures

    def probe(i):
        ip = "%s.%d" % (_rcfg.default_roku_subnet(), i)
        if _reachable(ip, 8060, 0.35):
            info = _device_info(ip, 3)
            parts = info.split("|")
            model = parts[0] if parts else ""
            friendly = parts[2] if len(parts) > 2 else info
            if _rcfg.matches_target_device(model, friendly):
                return ip
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=128) as ex:
        hits = [hit for hit in ex.map(probe, range(1, 255)) if hit]
    # Prefer one that actually accepts installs.
    for ip in hits:
        if _reachable(ip, 80, 0.5):
            return ip
    return hits[0] if hits else None


EXPLICIT = len(sys.argv) > 1 and not sys.argv[1].startswith("-")
IP = sys.argv[1] if EXPLICIT else _rcfg.default_roku_ip()
WAIT = 0
WITNESS = 0
PREFLIGHT_ONLY = False
for arg in sys.argv[1:]:
    if arg == "--wait":
        WAIT = 1800
    elif arg.startswith("--wait="):
        try:
            WAIT = max(0, int(arg.split("=", 1)[1]) * 60)
        except ValueError:
            print("--wait=MINUTES expects an integer")
            sys.exit(2)
    elif arg == "--witness":
        WITNESS = 300
    elif arg.startswith("--witness="):
        try:
            WITNESS = max(0, int(arg.split("=", 1)[1]) * 60)
        except ValueError:
            print("--witness=MINUTES expects an integer")
            sys.exit(2)
    elif arg == "--preflight-only":
        PREFLIGHT_ONLY = True
# DEPLOY-GUARD: validate the gate interpreter FIRST - before discovery,
# waiting, password reads, the gate subprocess, or any other device contact.
GATE_PY = _gate_preflight()
print("identity: gate interpreter -> %s" % GATE_PY)
if PREFLIGHT_ONLY:
    print("preflight only: gate deps OK - stopping before any device contact.")
    sys.exit(0)
if not EXPLICIT:
    info = _device_info(IP) if _reachable(IP, 8060, 0.6) else ""
    parts = info.split("|")
    is_target = bool(info) and _rcfg.matches_target_device(
        parts[0] if parts else "", parts[2] if len(parts) > 2 else info
    )
    if not is_target:
        found = _discover()
        if found:
            IP = found
            print("discovered Melly's Roku at", IP)
        elif not WAIT:
            print("Melly's Roku (Streaming Stick Plus 3830R) is not on the LAN.")
            print("It is USB-powered by the LG TV, so if that TV is off the Roku")
            print("has no power and no network. Turn the TV/Roku on and rerun this")
            print("script, or pass its IP explicitly.")
            sys.exit(1)

deadline = time.time() + WAIT
next_scan = time.time() + 30
ticks = 0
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
            print("timed out waiting for Melly's Roku (Streaming Stick Plus 3830R).")
            print("It is USB-powered by the LG TV; turn that TV on and rerun.")
        sys.exit(2)
    if ticks % 6 == 0:
        if dev is False:
            print("waiting for developer mode on %s (Ctrl+C to stop) ..." % IP)
        else:
            print("waiting for Melly's Roku (3830R) on the LAN (Ctrl+C to stop) ...")
    ticks += 1
    time.sleep(10)
    if time.time() >= next_scan or not _reachable(IP, 8060, 0.6):
        next_scan = time.time() + 30
        found = _discover()
        if found and found != IP:
            IP = found
            print("Roku moved to", IP)

pwd = None
if keyring is not None:
    pwd = keyring.get_password("roku_dev", "api")
if not pwd:
    pwd = os.environ.get("ROKU_DEV_PASSWORD")
if not pwd:
    # agents spawn non-login shells that never source ~/.bashrc, so read the
    # documented store directly (runbook: ~/.config/roku_env.sh, mode 600).
    _envf = os.path.expanduser("~/.config/roku_env.sh")
    if os.path.exists(_envf):
        with open(_envf) as _fh:
            for _ln in _fh:
                if _ln.startswith("export ROKU_DEV_PASSWORD="):
                    pwd = _ln.split("=", 1)[1].strip().strip("'\"")
if not pwd:
    print("no roku_dev password in credential store, ROKU_DEV_PASSWORD, or "
          "~/.config/roku_env.sh")
    sys.exit(1)

CURL = shutil.which("curl.exe") or shutil.which("curl")
if not CURL:
    print("curl or curl.exe not found on PATH")
    sys.exit(1)

# ROKU-01 blocking pre-upload gate: the deploy suite (tree gates + release-default
# asserts + deterministic double-package + local-engine boot witness + zip-vs-tree
# recheck) runs HERE, before a byte leaves this machine; the production zip it
# rebuilds is the one uploaded below. A red gate - or a machine that cannot
# compile BrightScript locally - never reaches Melly's stick.
print("running ROKU-01 deploy gate (tools/check_all.py --deploy) with %s ..."
      % GATE_PY)
_gate = subprocess.run([GATE_PY, "tools/check_all.py", "--deploy"], timeout=3600)
if _gate.returncode != 0:
    print("deploy gate FAILED - nothing uploaded (see check_all output above;"
          " gate interpreter was %s)" % GATE_PY)
    sys.exit(1)

zippath = os.path.abspath("dist/aquarium.zip")
_zipbytes = open(zippath, "rb").read()
print("deploying", zippath, len(_zipbytes), "bytes sha256 %s -> %s"
      % (hashlib.sha256(_zipbytes).hexdigest(), IP))
print("identity: gate interpreter %s | device %s" % (GATE_PY, IP))
r = subprocess.run(
    [CURL, "-sS", "--max-time", "240", "--digest",
     "-u", "rokudev:" + pwd,
     "-F", "mysubmit=Install",
     "-F", "archive=@" + zippath,
     "http://%s/plugin_install" % IP],
    capture_output=True, text=True, timeout=300, encoding="utf8", errors="replace")
out = (r.stdout or "") + (r.stderr or "")
ok = ("Install Success" in out) or ("Identical to previous" in out)
print("install ok:", ok)
if not ok:
    # The dev page wraps the real reason in HTML/JS chrome, so pull it out
    # explicitly: a BrightScript compile error used to look like a wall of
    # boilerplate while the device silently ended up with no package at all.
    import re as _re
    for _m in _re.finditer(r"(?s)(Install Failure.{0,80}?)(?:</p>|<br ?/?>|\\n\\n)", out):
        print("REASON:", " ".join(_re.sub(r"<[^>]+>", " ", _m.group(1)).split()))
    for _m in _re.finditer(r"(Syntax Error[^<\\]*(?:\\n[^<\\]*){0,4})", out):
        print("COMPILE:", _m.group(1).replace("\\n", " | "))
    if "Install Failure" not in out:
        print(out[-1200:])
    sys.exit(1)

# ---------------------------------------------------------------------------
# Post-install (v0.25.27 tooling): verify package identity WITHOUT the
# screensaver running, then print the one human action that starts it.
# NEVER /keydown/PowerOff here (strands the stick), never retry /launch/dev
# (404 is correct for a screensaver-only build).
data = open(zippath, "rb").read()
md5, size = hashlib.md5(data).hexdigest(), len(data)
r2 = subprocess.run(
    [CURL, "-sS", "--max-time", "20", "--digest", "-u", "rokudev:" + pwd,
     "http://%s/plugin_install" % IP],
    capture_output=True, text=True, timeout=40, encoding="utf8", errors="replace")
m = re.search(r"JSON\.parse\('(.*?)'\)", r2.stdout or "")
pkgs = []
if m:
    try:
        pkgs = json.loads(m.group(1).replace("\\'", "'")).get("packages") or []
    except Exception:
        pkgs = []
print("local zip: %d B md5 %s" % (size, md5))
for p in pkgs:
    print("on device: size=%s md5=%s" % (p.get("size"), p.get("md5")))
if not any(str(p.get("md5", "")).lower() == md5 and int(p.get("size", -1)) == size
           for p in pkgs):
    print("IDENTITY MISMATCH: the device does not hold this exact zip")
    sys.exit(1)
print("installed; awaiting screensaver start")
print("start it: Settings > Theme > Screensavers -> select Aquarium")
print("          (or leave the TV idle ~2 min)")

if WITNESS:
    print("watching /query/active-app for up to %d min for <screensaver id=dev "
          "type=ssvr> ..." % max(1, round(WITNESS / 60)))
    end = time.time() + WITNESS
    seen = False
    while not seen and time.time() < end:
        try:
            x = urllib.request.urlopen(
                "http://%s:8060/query/active-app" % IP, timeout=4
            ).read().decode(errors="replace")
            seen = any('id="dev"' in m.group(1) and 'type="ssvr"' in m.group(1)
                       for m in re.finditer(r"<screensaver([^>]*)>", x))
        except Exception:
            pass
        if not seen:
            time.sleep(5)
    if not seen:
        print("timed out waiting for the screensaver to start")
        print("NOT a failure: the package is installed and identity-verified; a")
        print("screensaver only runs when the system (or you) starts it.")
        sys.exit(2)
    print("screensaver element is active -> runtime witness (verify_deploy.py:")
    print("boot line, fps, memory, exc=/roam= via the port-8087 debug console)")
    v = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_deploy.py")
    sys.exit(subprocess.call([sys.executable, v, "--ip=" + IP]))
