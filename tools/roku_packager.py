#!/usr/bin/env python3
"""Package the Roku-installed dev app into a signed .pkg (RELEASE-RUNBOOK.md §5).

Automates the Development Application Installer "Packager" flow:
install an optional zip, POST mysubmit=Package to /plugin_package with the
genkey signing password, download the produced pkgs/<id>.pkg, and verify it
(Certification 3.7 size ceiling + Roku package magic).

Secrets (never printed, never committed):
  dev installer password:  Windows Credential Manager (roku_dev/api) ->
                           ROKU_DEV_PASSWORD -> ~/.config/roku_env.sh
  genkey signing password: ROKU_PKG_PASSWORD -> interactive prompt

Usage:
  python tools/roku_packager.py --name "Melly's Oceanarium" --version 1.0.0 \
      [--zip dist/aquarium-store.zip] [--host 192.168.1.158] \
      [--out dist/MellysOceanarium_1.0.0.pkg] [--max-bytes 4194304]

exit codes: 0 = pkg written and verified; 2 = missing secret/host; 3 = device
rejected the package request; 4 = downloaded pkg failed verification.
"""
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roku_config  # noqa: E402

try:
    import keyring
except Exception:  # pragma: no cover - optional dependency
    keyring = None

ECP_PORT = 8060
INSTALLER_PORT = 80
STORE_PKG_MAGIC = b"Roku"
DEFAULT_MAX_BYTES = 4194304  # Roku Certification Requirement 3.7


def emit(msg):
    print(msg, flush=True)


def dev_password():
    pwd = keyring.get_password("roku_dev", "api") if keyring is not None else None
    if not pwd:
        pwd = os.environ.get("ROKU_DEV_PASSWORD")
    if not pwd:
        envf = os.path.expanduser("~/.config/roku_env.sh")
        if os.path.exists(envf):
            with open(envf) as fh:
                for ln in fh:
                    if ln.startswith("export ROKU_DEV_PASSWORD="):
                        pwd = ln.split("=", 1)[1].strip().strip("'\"")
    return pwd


def signing_password():
    pwd = os.environ.get("ROKU_PKG_PASSWORD")
    if not pwd:
        envf = os.path.expanduser("~/.config/roku_env.sh")
        if os.path.exists(envf):
            with open(envf) as fh:
                for ln in fh:
                    if ln.startswith("export ROKU_PKG_PASSWORD="):
                        pwd = ln.split("=", 1)[1].strip().strip("'\"")
    if not pwd and sys.stdin.isatty():
        pwd = getpass.getpass("genkey signing password: ")
    return pwd


def curl(CURL, pwd, url, fields=None, timeout=240):
    """Digest-auth GET (fields=None) or multipart POST via curl. Returns stdout text."""
    cmd = [CURL, "-sS", "--max-time", str(timeout), "--digest",
           "-u", "rokudev:" + pwd]
    if fields:
        for k, v in fields:
            cmd += ["-F", "%s=%s" % (k, v)]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True,
                       timeout=timeout + 60, encoding="utf8", errors="replace")
    return (r.stdout or "") + (r.stderr or "")


def strip_tags(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def install_zip(CURL, pwd, host, zippath):
    emit("installing %s -> %s" % (zippath, host))
    out = curl(CURL, pwd, "http://%s:%d/plugin_install" % (host, INSTALLER_PORT),
               fields=[("mysubmit", "Install"), ("archive", "@" + zippath)])
    ok = ("Install Success" in out) or ("Identical to previous" in out)
    emit("install ok: %s" % ok)
    if not ok:
        emit("REASON: %s" % strip_tags(out)[-400:])
        return False
    return True


def device_state(CURL, pwd, host):
    """Report dev_key DevID and the installed archive name from /plugin_package."""
    out = curl(CURL, pwd, "http://%s:%d/plugin_package" % (host, INSTALLER_PORT),
               timeout=30)
    dev = re.search(r'"([0-9a-f]{40})"\s*,?\s*"dev_key":(true|false)', out)
    if not dev:
        dev = re.search(r'"([0-9a-f]{40})"', out)
        key = None
    else:
        key = dev.group(2)
    arc = re.search(r'"archiveFileName":"([^"]+)"', out)
    return (dev.group(1) if dev else None), key, (arc.group(1) if arc else None)


def package(CURL, pwd, host, app_label, sign_pwd, out_path, max_bytes):
    fields = [("mysubmit", "Package"),
              ("pkg_time", str(int(time.time() * 1000))),
              ("app_name", app_label),
              ("passwd", sign_pwd)]
    out = curl(CURL, pwd, "http://%s:%d/plugin_package" % (host, INSTALLER_PORT),
               fields=fields)
    m = re.search(r'(?:src|href)="(pkgs//[^"]+\.pkg)"', out) or \
        re.search(r'(?:src|href)="(pkgs/[^"]+\.pkg)"', out)
    if not m:
        emit("PACKAGE REJECTED: %s" % strip_tags(out)[-400:])
        return 3
    pkg_url = "http://%s:%d/%s" % (host, INSTALLER_PORT, m.group(1))
    emit("device produced %s" % m.group(1))
    r = subprocess.run([CURL, "-sS", "--max-time", "120", "--digest",
                        "-u", "rokudev:" + pwd, pkg_url],
                       capture_output=True, timeout=150)
    blob = r.stdout
    if not blob or r.returncode != 0:
        emit("download failed (rc=%d, %d bytes)" % (r.returncode, len(blob)))
        return 3
    with open(out_path, "wb") as fh:
        fh.write(blob)
    ok_size = len(blob) <= max_bytes
    ok_magic = blob[:4] == STORE_PKG_MAGIC
    emit("wrote %s (%d bytes)" % (out_path, len(blob)))
    emit("size <= %d: %s | Roku pkg magic: %s" % (max_bytes, ok_size, ok_magic))
    if not (ok_size and ok_magic):
        return 4
    return 0


def main(argv):
    args = dict.fromkeys(("--host", "--zip", "--name", "--version", "--out",
                          "--max-bytes"))
    i = 0
    while i < len(argv):
        a = argv[i]
        if a not in args:
            emit("unknown argument: %s" % a)
            return 2
        if i + 1 >= len(argv):
            emit("missing value for %s" % a)
            return 2
        args[a] = argv[i + 1]
        i += 2
    host = args["--host"] or roku_config.default_roku_ip()
    name = args["--name"] or "Melly's Oceanarium"
    version = args["--version"] or "1.0.0"
    max_bytes = int(args["--max-bytes"] or DEFAULT_MAX_BYTES)
    out_path = args["--out"] or os.path.join(
        "dist", "%s_%s.pkg" % (re.sub(r"[^A-Za-z0-9]", "", name), version))

    pwd = dev_password()
    if not pwd:
        emit("no roku_dev password in credential store, ROKU_DEV_PASSWORD, or ~/.config/roku_env.sh")
        return 2
    sign_pwd = signing_password()
    if not sign_pwd:
        emit("no signing password (set ROKU_PKG_PASSWORD or run on a tty)")
        return 2
    CURL = shutil.which("curl.exe") or shutil.which("curl")
    if not CURL:
        emit("curl or curl.exe not found on PATH")
        return 2

    if args["--zip"] and not install_zip(CURL, pwd, host, args["--zip"]):
        return 3

    devid, key, arc = device_state(CURL, pwd, host)
    emit("device dev_key: %s | DevID: %s | installed archive: %s" % (key, devid, arc))
    if not key or key == "false":
        emit("WARNING: device has no genkey identity (run genkey first)")

    return package(CURL, pwd, host, "%s/%s" % (name, version), sign_pwd,
                   out_path, max_bytes)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
