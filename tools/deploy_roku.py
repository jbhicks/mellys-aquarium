"""Deploys dist/aquarium.zip to Melly's Roku using the dev password from
Windows Credential Manager (service "roku_dev", account "api"). Never prints
the password.

Usage: python tools/deploy_roku.py [ip] --confirm-build <N> [--expect-build <N>]
                              [--wait[=MINUTES]] [--witness[=MINUTES]]
                              [--preflight-only] [--selftest]
With no IP it requires ROKU_IP/ROKU_HOST (or discovers on ROKU_SUBNET for
the configured model/friendly guards). --wait polls for the Roku /
developer mode and deploys automatically (default 30 minutes).
--preflight-only runs the deploy-guard interpreter/deps check and exits 0
before any device contact or gate run (verification aid, see _gate_preflight).
--selftest runs the offline deploy-safety test suite against a local loopback
mock server (zero LAN contact).

Deploy-safety laws (INCIDENTS #15 / V-51):
  1. Explicit build-word law: live deploys require --confirm-build <N> (or
     --expect-build <N>) matching the tree manifest's build_version before
     any LAN contact or upload.
  2. Fresh-package law: right before upload, dist/aquarium.zip is checked
     byte-for-byte against a fresh deterministic in-memory build from
     tools/package.py; any build_version mismatch, stale file bytes vs
     source/components/manifest/images, or stray --sim entry is refused.
  3. Device readback law: after install + /plugin_install md5/size verify,
     the deployer reads back the installed version from :8060/query/apps
     (<screensaver id="dev" ... version="...">, fallback /query/active-app),
     fails loudly on mismatch/absence, and prints a single verifiable
     DEPLOY WITNESS OK line carrying md5 + build_version + device_readback.

This channel is a STANDALONE SCREENSAVER: it cannot be launched over the
network (/launch/dev -> 404 is correct behaviour, not a fault), and the old
/keydown/PowerOff "force relaunch" STRANDS this stick (no network wake). So
after a green install this script verifies package identity WITHOUT the
screensaver running, prints the one human action that starts it, and with
--witness waits a bounded time for the screensaver element to appear before
running the port-8087 runtime witness (verify_deploy.py). Exit codes:
0 = installed (and witnessed, with --witness); 2 = installed+verified but
timed out waiting for the screensaver to start (NOT a package failure), or
invalid CLI arguments; 3 = refused at deploy-guard preflight (gate interpreter
cannot import the gate's hard deps - run with .venv/bin/python); 4 = refused
at deploy-safety guard (missing/mismatched build word or stale zip).
"""
import importlib.util
import io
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
import xml.etree.ElementTree as ET
import zipfile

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


# ---------------------------------------------------------------------------
# DEPLOY-SAFETY LAWS (INCIDENTS #15 / V-51): pure offline-testable checks for
# manifest identity, explicit build-word confirmation, fresh deterministic zip
# bytes, device ECP version readback, and single-line witness emission.
# ---------------------------------------------------------------------------
def parse_manifest_text(text):
    """Parse Roku manifest key=value pairs and derive version/build_int."""
    fields = {}
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        fields[k.strip()] = v.strip()
    missing = [k for k in ("major_version", "minor_version", "build_version")
               if k not in fields or not fields[k]]
    if missing:
        raise ValueError("manifest missing required field(s): %s" % ", ".join(missing))
    try:
        maj = int(fields["major_version"])
        mnr = int(fields["minor_version"])
        bld = int(fields["build_version"])
    except ValueError as exc:
        raise ValueError("manifest version fields must be integers (%s)" % exc)
    fields["build_int"] = bld
    fields["version"] = "%d.%d.%d" % (maj, mnr, bld)
    return fields


def read_tree_manifest(root=None):
    """Read and parse <root>/manifest."""
    root = root or REPO_ROOT
    mpath = os.path.join(root, "manifest")
    if not os.path.isfile(mpath):
        raise FileNotFoundError("tree manifest missing: %s" % mpath)
    with open(mpath, "r", encoding="utf-8", errors="replace") as fh:
        return parse_manifest_text(fh.read())


def read_zip_manifest(zip_path):
    """Read and parse manifest inside zip_path; reject --sim archives."""
    if not os.path.isfile(zip_path):
        raise FileNotFoundError("package zip missing: %s" % zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        if "source/sim_entry.brs" in names:
            raise ValueError("SIM ARCHIVE REFUSED: %s contains source/sim_entry.brs "
                             "(re-package production build without --sim)" % zip_path)
        if "manifest" not in names:
            raise ValueError("INVALID ZIP: %s has no manifest at archive root" % zip_path)
        raw = zf.read("manifest").decode("utf-8", errors="replace")
    return parse_manifest_text(raw)


def _load_package_module():
    """Load tools/package.py without side effects."""
    pkg_path = os.path.join(REPO_ROOT, "tools", "package.py")
    spec = importlib.util.spec_from_file_location("_aquarium_package", pkg_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/package.py from %s" % pkg_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def compute_fresh_zip_bytes(root=None):
    """Build canonical production zip bytes in memory from <root> via package.py."""
    root = root or REPO_ROOT
    pkg = _load_package_module()
    entries, _notes = pkg.collect_entries(root, sim_mode=False, store_mode=False)
    buf = io.BytesIO()
    pkg.build_zip(entries, buf)
    blob = buf.getvalue()
    return blob, hashlib.md5(blob).hexdigest(), entries


def _diff_zip_against_entries(zip_path, expected_entries):
    """Return lists of (missing, extra, changed) entry paths vs expected_entries."""
    exp_map = dict(expected_entries)
    got_map = {}
    with zipfile.ZipFile(zip_path, "r") as zf:
        for name in zf.namelist():
            got_map[name] = zf.read(name)
    missing = sorted(k for k in exp_map if k not in got_map)
    extra = sorted(k for k in got_map if k not in exp_map)
    changed = sorted(k for k in exp_map if k in got_map and got_map[k] != exp_map[k])
    return missing, extra, changed


def verify_fresh_zip(zip_path, root=None):
    """Fresh-package law (INCIDENTS #15): verify zip_path matches a fresh
    deterministic build of <root> and its manifest build_version."""
    root = root or REPO_ROOT
    try:
        tree_m = read_tree_manifest(root)
    except Exception as exc:
        return {"ok": False, "reason": "TREE MANIFEST ERROR: %s" % exc}

    if not os.path.isfile(zip_path):
        return {
            "ok": False,
            "reason": "STALE/MISSING ZIP REFUSED: %s does not exist (re-package first)" % zip_path,
            "tree_manifest": tree_m,
        }

    try:
        zip_m = read_zip_manifest(zip_path)
    except Exception as exc:
        return {
            "ok": False,
            "reason": "STALE/INVALID ZIP REFUSED: %s" % exc,
            "tree_manifest": tree_m,
        }

    if zip_m["build_int"] != tree_m["build_int"] or zip_m["version"] != tree_m["version"]:
        return {
            "ok": False,
            "reason": (
                "STALE ZIP REFUSED: %s holds build_version=%s (%s) but tree manifest "
                "is build_version=%s (%s) - re-package first"
                % (zip_path, zip_m["build_version"], zip_m["version"],
                   tree_m["build_version"], tree_m["version"])
            ),
            "tree_manifest": tree_m,
            "zip_manifest": zip_m,
        }

    with open(zip_path, "rb") as fh:
        actual_bytes = fh.read()
    actual_md5 = hashlib.md5(actual_bytes).hexdigest()
    actual_size = len(actual_bytes)
    actual_sha256 = hashlib.sha256(actual_bytes).hexdigest()

    expected_bytes, expected_md5, expected_entries = compute_fresh_zip_bytes(root)
    expected_size = len(expected_bytes)

    if actual_bytes != expected_bytes:
        missing, extra, changed = _diff_zip_against_entries(zip_path, expected_entries)
        details = []
        if changed:
            details.append("changed=%s" % ", ".join(changed[:8]))
        if missing:
            details.append("missing=%s" % ", ".join(missing[:8]))
        if extra:
            details.append("extra=%s" % ", ".join(extra[:8]))
        if not details:
            details.append("zip headers/compression non-canonical")
        return {
            "ok": False,
            "reason": (
                "STALE ZIP REFUSED: %s md5=%s (%d B) disagrees with fresh tree build "
                "md5=%s (%d B) [%s] - re-package first"
                % (zip_path, actual_md5, actual_size, expected_md5, expected_size,
                   "; ".join(details))
            ),
            "tree_manifest": tree_m,
            "zip_manifest": zip_m,
            "actual_md5": actual_md5,
            "actual_size": actual_size,
            "expected_md5": expected_md5,
            "expected_size": expected_size,
            "diff": {"missing": missing, "extra": extra, "changed": changed},
        }

    return {
        "ok": True,
        "reason": "fresh zip verified",
        "zip_path": zip_path,
        "tree_manifest": tree_m,
        "zip_manifest": zip_m,
        "md5": actual_md5,
        "size": actual_size,
        "sha256": actual_sha256,
        "version": tree_m["version"],
        "build_version": tree_m["build_version"],
        "build_int": tree_m["build_int"],
    }


def _parse_build_num(val, flag_name):
    if val is None:
        return None
    try:
        n = int(str(val).strip())
        if n < 0:
            raise ValueError("negative")
        return n
    except ValueError:
        raise ValueError("%s expects a non-negative integer build number, got %r"
                         % (flag_name, val))


def check_build_expectation(tree_manifest, zip_manifest=None,
                            expect_build=None, confirm_build=None,
                            require_explicit=True):
    """Explicit build-word law (INCIDENTS #15): require explicit confirmation
    and exact build_version agreement across CLI, tree manifest, and zip."""
    try:
        exp_n = _parse_build_num(expect_build, "--expect-build")
        cfm_n = _parse_build_num(confirm_build, "--confirm-build")
    except ValueError as exc:
        return False, "DEPLOY REFUSED (invalid build flag): %s" % exc

    if require_explicit and exp_n is None and cfm_n is None:
        return False, (
            "DEPLOY REFUSED (build-word guard, INCIDENTS #15): live deploy requires "
            "--confirm-build %s (or --expect-build %s) matching manifest "
            "build_version=%s (%s); no network contact made"
            % (tree_manifest["build_version"], tree_manifest["build_version"],
               tree_manifest["build_version"], tree_manifest["version"])
        )

    if exp_n is not None and cfm_n is not None and exp_n != cfm_n:
        return False, (
            "DEPLOY REFUSED (build mismatch): --expect-build=%d disagrees with "
            "--confirm-build=%d" % (exp_n, cfm_n)
        )

    want = cfm_n if cfm_n is not None else exp_n
    tree_b = tree_manifest["build_int"]
    if want is not None and want != tree_b:
        return False, (
            "DEPLOY REFUSED (build mismatch): expected build_version=%d but tree "
            "manifest has build_version=%d (%s)"
            % (want, tree_b, tree_manifest["version"])
        )

    if zip_manifest is not None:
        zip_b = zip_manifest["build_int"]
        if want is not None and want != zip_b:
            return False, (
                "DEPLOY REFUSED (build mismatch): expected build_version=%d but zip "
                "manifest has build_version=%d (%s)"
                % (want, zip_b, zip_manifest["version"])
            )
        if zip_b != tree_b:
            return False, (
                "DEPLOY REFUSED (build mismatch): tree manifest build_version=%d (%s) "
                "disagrees with zip manifest build_version=%d (%s)"
                % (tree_b, tree_manifest["version"], zip_b, zip_manifest["version"])
            )

    return True, "build_version=%d (%s) confirmed" % (tree_b, tree_manifest["version"])


def parse_installer_packages(html_text):
    """Extract the installed packages list from Roku /plugin_install HTML."""
    m = re.search(r"JSON\.parse\('(.*?)'\)", html_text or "")
    if not m:
        return []
    try:
        return json.loads(m.group(1).replace("\\'", "'")).get("packages") or []
    except Exception:
        return []


def parse_ecp_dev_version(xml_text):
    """Parse <screensaver id="dev" ... version="..."> (or <app>/<breakout-app>)
    from Roku ECP XML. Returns (version_or_None, tag_or_None, error_or_None)."""
    raw = (xml_text or "").strip()
    if not raw:
        return None, None, "empty ECP XML response"
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        return None, None, "malformed ECP XML: %s" % exc

    matches = {}
    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower() if isinstance(elem.tag, str) else ""
        if tag in ("screensaver", "app", "breakout-app") and elem.attrib.get("id") == "dev":
            if tag not in matches:
                matches[tag] = elem.attrib.get("version")
    for pref in ("screensaver", "app", "breakout-app"):
        if pref in matches:
            return matches[pref], pref, None
    return None, None, None


def _default_http_get(url, timeout=4):
    return urllib.request.urlopen(url, timeout=timeout).read().decode("utf-8", errors="replace")


def readback_device_version(ip, expected_version, ecp_port=8060, timeout=4, http_get=None):
    """Device readback law: read installed dev version from :8060/query/apps
    (falling back to /query/active-app if unlisted) and fail loudly on mismatch."""
    getter = http_get or _default_http_get
    apps_url = "http://%s:%d/query/apps" % (ip, ecp_port)
    try:
        apps_xml = getter(apps_url, timeout=timeout)
    except Exception as exc:
        return False, None, "/query/apps", "DEVICE READBACK FAILED: GET %s error: %s" % (apps_url, exc)

    ver, tag, err = parse_ecp_dev_version(apps_xml)
    if err:
        return False, None, "/query/apps", "DEVICE READBACK FAILED: %s (%s)" % (apps_url, err)
    if tag is not None:
        if not ver:
            return False, None, "/query/apps", (
                "DEVICE READBACK FAILED: <%s id=\"dev\"> in /query/apps has no version attribute"
                % tag
            )
        if ver != expected_version:
            return False, ver, "/query/apps", (
                "DEVICE VERSION MISMATCH: uploaded manifest version=%s but device "
                "/query/apps <%s id=\"dev\"> reported version=%s"
                % (expected_version, tag, ver)
            )
        return True, ver, "/query/apps", "OK"

    active_url = "http://%s:%d/query/active-app" % (ip, ecp_port)
    try:
        active_xml = getter(active_url, timeout=timeout)
    except Exception as exc:
        return False, None, "/query/active-app", (
            "DEVICE READBACK MISSING: /query/apps listed no id=\"dev\" and GET %s failed: %s"
            % (active_url, exc)
        )
    ver2, tag2, err2 = parse_ecp_dev_version(active_xml)
    if err2:
        return False, None, "/query/active-app", "DEVICE READBACK FAILED: %s (%s)" % (active_url, err2)
    if tag2 is not None:
        if not ver2:
            return False, None, "/query/active-app", (
                "DEVICE READBACK FAILED: <%s id=\"dev\"> in /query/active-app has no version attribute"
                % tag2
            )
        if ver2 != expected_version:
            return False, ver2, "/query/active-app", (
                "DEVICE VERSION MISMATCH: uploaded manifest version=%s but device "
                "/query/active-app <%s id=\"dev\"> reported version=%s"
                % (expected_version, tag2, ver2)
            )
        return True, ver2, "/query/active-app", "OK"

    return False, None, "/query/apps", (
        "DEVICE VERSION READBACK MISSING: neither /query/apps nor /query/active-app "
        "reported an id=\"dev\" version (expected %s)" % expected_version
    )


def format_deploy_witness(ip, build_version, manifest_version, md5, size,
                          device_version, source="/query/apps"):
    """Single verifiable witness line combining uploaded md5, build_version,
    and device readback version."""
    return (
        "DEPLOY WITNESS OK: device=%s build_version=%s version=%s md5=%s "
        "size=%d device_readback=%s source=%s"
        % (ip, build_version, manifest_version, md5, size, device_version, source)
    )


def deploy_package(ip, zippath, pwd, curl_bin, root=None, expect_build=None,
                   confirm_build=None, installer_port=80, ecp_port=8060,
                   require_explicit_build=True, http_get=None,
                   gate_py=None, log=None):
    """Execute the guarded deploy upload + md5 verify + ECP version readback.

    Enforces (in strict order, BEFORE any HTTP upload):
      1. Explicit build-word confirmation matching tree manifest.
      2. Fresh-package byte/manifest verification against tools/package.py.
    Then uploads via curl to /plugin_install, verifies /plugin_install md5+size,
    verifies :ecp_port/query/apps version readback, and emits the single witness line.
    Returns (ok: bool, exit_code: int, message: str).
    """
    emit = log or print
    root = root or REPO_ROOT

    try:
        tree_m = read_tree_manifest(root)
    except Exception as exc:
        msg = "TREE MANIFEST ERROR: %s" % exc
        emit(msg)
        return False, 4, msg

    ok_bld, bld_msg = check_build_expectation(
        tree_m,
        zip_manifest=None,
        expect_build=expect_build,
        confirm_build=confirm_build,
        require_explicit=require_explicit_build,
    )
    if not ok_bld:
        emit(bld_msg)
        return False, 4, bld_msg

    fresh = verify_fresh_zip(zippath, root=root)
    if not fresh.get("ok"):
        emit(fresh["reason"])
        return False, 4, fresh["reason"]

    ok_bld2, bld_msg2 = check_build_expectation(
        tree_m,
        zip_manifest=fresh["zip_manifest"],
        expect_build=expect_build,
        confirm_build=confirm_build,
        require_explicit=require_explicit_build,
    )
    if not ok_bld2:
        emit(bld_msg2)
        return False, 4, bld_msg2

    md5 = fresh["md5"]
    size = fresh["size"]
    sha256 = fresh["sha256"]
    manifest_ver = fresh["version"]
    build_ver = fresh["build_version"]

    installer_url = ("http://%s/plugin_install" % ip) if installer_port == 80 else (
        "http://%s:%d/plugin_install" % (ip, installer_port)
    )

    emit("deploying %s %d bytes md5 %s sha256 %s (v%s build %s) -> %s"
         % (zippath, size, md5, sha256, manifest_ver, build_ver, ip))
    if gate_py:
        emit("identity: gate interpreter %s | device %s" % (gate_py, ip))

    r = subprocess.run(
        [curl_bin, "-sS", "--max-time", "240", "--digest",
         "-u", "rokudev:" + pwd,
         "-F", "mysubmit=Install",
         "-F", "archive=@" + zippath,
         installer_url],
        capture_output=True, text=True, timeout=300, encoding="utf8", errors="replace"
    )
    out = (r.stdout or "") + (r.stderr or "")
    ok = (r.returncode == 0) and (("Install Success" in out) or ("Identical to previous" in out))
    emit("install ok: %s" % ok)
    if not ok:
        for _m in re.finditer(r"(?s)(Install Failure.{0,80}?)(?:</p>|<br ?/?>|\\n\\n)", out):
            emit("REASON: %s" % " ".join(re.sub(r"<[^>]+>", " ", _m.group(1)).split()))
        for _m in re.finditer(r"(Syntax Error[^<\\]*(?:\\n[^<\\]*){0,4})", out):
            emit("COMPILE: %s" % _m.group(1).replace("\\n", " | "))
        if "Install Failure" not in out:
            emit(out[-1200:])
        return False, 1, "INSTALL FAILED"

    r2 = subprocess.run(
        [curl_bin, "-sS", "--max-time", "20", "--digest", "-u", "rokudev:" + pwd,
         installer_url],
        capture_output=True, text=True, timeout=40, encoding="utf8", errors="replace"
    )
    pkgs = parse_installer_packages(r2.stdout or "")
    emit("local zip: %d B md5 %s" % (size, md5))
    for p in pkgs:
        emit("on device: size=%s md5=%s" % (p.get("size"), p.get("md5")))
    if not any(str(p.get("md5", "")).lower() == md5 and int(p.get("size", -1)) == size
               for p in pkgs):
        msg = "IDENTITY MISMATCH: the device does not hold this exact zip (expected %d B md5 %s)" % (size, md5)
        emit(msg)
        return False, 1, msg

    rb_ok, dev_ver, rb_src, rb_detail = readback_device_version(
        ip, manifest_ver, ecp_port=ecp_port, timeout=4, http_get=http_get
    )
    if not rb_ok:
        emit(rb_detail)
        return False, 1, rb_detail

    witness = format_deploy_witness(
        ip, build_ver, manifest_ver, md5, size, dev_ver, source=rb_src
    )
    emit(witness)
    return True, 0, witness


def parse_cli_args(argv):
    """Parse deploy_roku.py CLI flags cleanly without touching network."""
    args = list(argv or [])
    opts = {
        "explicit_ip": False,
        "ip": None,
        "wait": 0,
        "witness": 0,
        "preflight_only": False,
        "selftest": False,
        "expect_build": None,
        "confirm_build": None,
    }
    i = 0
    if args and not args[0].startswith("-"):
        opts["explicit_ip"] = True
        opts["ip"] = args[0]
        i = 1
    while i < len(args):
        arg = args[i]
        if arg == "--wait":
            opts["wait"] = 1800
        elif arg.startswith("--wait="):
            try:
                opts["wait"] = max(0, int(arg.split("=", 1)[1]) * 60)
            except ValueError:
                raise ValueError("--wait=MINUTES expects an integer")
        elif arg == "--witness":
            opts["witness"] = 300
        elif arg.startswith("--witness="):
            try:
                opts["witness"] = max(0, int(arg.split("=", 1)[1]) * 60)
            except ValueError:
                raise ValueError("--witness=MINUTES expects an integer")
        elif arg == "--preflight-only":
            opts["preflight_only"] = True
        elif arg == "--selftest":
            opts["selftest"] = True
        elif arg == "--expect-build":
            if i + 1 >= len(args):
                raise ValueError("--expect-build requires a build number")
            i += 1
            opts["expect_build"] = args[i]
        elif arg.startswith("--expect-build="):
            opts["expect_build"] = arg.split("=", 1)[1]
        elif arg == "--confirm-build":
            if i + 1 >= len(args):
                raise ValueError("--confirm-build requires a build number")
            i += 1
            opts["confirm_build"] = args[i]
        elif arg.startswith("--confirm-build="):
            opts["confirm_build"] = arg.split("=", 1)[1]
        else:
            raise ValueError("unknown argument: %s" % arg)
        i += 1
    return opts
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
        ip = "%s.%d" % (_rcfg.require_roku_subnet(), i)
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


def main(argv=None):
    try:
        opts = parse_cli_args(sys.argv[1:] if argv is None else argv)
    except ValueError as exc:
        print(str(exc))
        return 2

    if opts["selftest"]:
        test_path = os.path.join(REPO_ROOT, "tools", "sim", "deploy_safety_test.py")
        if not os.path.isfile(test_path):
            print("FAIL: selftest script missing: %s" % test_path)
            return 1
        return subprocess.call([sys.executable, test_path])

    EXPLICIT = opts["explicit_ip"]
    IP = opts["ip"] if EXPLICIT else _rcfg.default_roku_ip()
    if not IP and not opts.get("wait") and not EXPLICIT:
        # Discovery needs a subnet; fail closed when neither IP nor subnet is configured.
        try:
            _rcfg.require_roku_subnet()
        except _rcfg.ConfigError as exc:
            print("FAIL: %s" % exc)
            return 2
    WAIT = opts["wait"]
    WITNESS = opts["witness"]
    PREFLIGHT_ONLY = opts["preflight_only"]
    EXPECT_BUILD = opts["expect_build"]
    CONFIRM_BUILD = opts["confirm_build"]

    # DEPLOY-GUARD: validate the gate interpreter FIRST - before discovery,
    # waiting, password reads, the gate subprocess, or any other device contact.
    GATE_PY = _gate_preflight()
    print("identity: gate interpreter -> %s" % GATE_PY)
    if PREFLIGHT_ONLY:
        print("preflight only: gate deps OK - stopping before any device contact.")
        return 0

    # INCIDENTS #15 build-word guard: verify explicit build confirmation against
    # the tree manifest BEFORE any LAN discovery, waiting, or gate work.
    try:
        tree_m = read_tree_manifest(REPO_ROOT)
    except Exception as exc:
        print("TREE MANIFEST ERROR: %s" % exc)
        return 4
    ok_bld, bld_msg = check_build_expectation(
        tree_m,
        zip_manifest=None,
        expect_build=EXPECT_BUILD,
        confirm_build=CONFIRM_BUILD,
        require_explicit=True,
    )
    if not ok_bld:
        print(bld_msg)
        return 4
    print("build-word guard: %s" % bld_msg)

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
                return 1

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
            return 2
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
        return 1

    CURL = shutil.which("curl.exe") or shutil.which("curl")
    if not CURL:
        print("curl or curl.exe not found on PATH")
        return 1

    # ROKU-01 blocking pre-upload gate: the deploy suite (tree gates + release-default
    # asserts + deterministic double-package + local-engine boot witness + zip-vs-tree
    # recheck) runs HERE, before a byte leaves this machine; the production zip it
    # rebuilds is the one uploaded below. A red gate - or a machine that cannot
    # compile BrightScript locally - never reaches Melly's stick.
    print("running ROKU-01 deploy gate (tools/check_all.py --deploy) with %s ..."
          % GATE_PY)
    _gate = subprocess.run([GATE_PY, "tools/check_all.py", "--deploy"],
                           cwd=REPO_ROOT, timeout=3600)
    if _gate.returncode != 0:
        print("deploy gate FAILED - nothing uploaded (see check_all output above;"
              " gate interpreter was %s)" % GATE_PY)
        return 1

    zippath = os.path.join(REPO_ROOT, "dist", "aquarium.zip")
    ok, rc, _msg = deploy_package(
        IP,
        zippath,
        pwd,
        CURL,
        root=REPO_ROOT,
        expect_build=EXPECT_BUILD,
        confirm_build=CONFIRM_BUILD,
        installer_port=80,
        ecp_port=8060,
        require_explicit_build=True,
        gate_py=GATE_PY,
    )
    if not ok:
        return rc

    print("installed; awaiting screensaver start")
    print("start it: Settings > Theme > Screensavers -> select Aquarium")
    print("          (or leave the TV idle ~2 min)")

    if WITNESS:
        want_ver = tree_m["version"]
        print("watching /query/active-app for up to %d min for <screensaver id=dev "
              "type=ssvr version=%s> ..." % (max(1, round(WITNESS / 60)), want_ver))
        end = time.time() + WITNESS
        seen = False
        while not seen and time.time() < end:
            try:
                x = urllib.request.urlopen(
                    "http://%s:8060/query/active-app" % IP, timeout=4
                ).read().decode(errors="replace")
                for m in re.finditer(r"<screensaver([^>]*)>", x):
                    attrs = m.group(1)
                    if 'id="dev"' in attrs and 'type="ssvr"' in attrs:
                        vm = re.search(r'version="([^"]+)"', attrs)
                        if vm and vm.group(1) != want_ver:
                            print("WITNESS VERSION MISMATCH: active screensaver reports %s "
                                  "(expected %s)" % (vm.group(1), want_ver))
                            return 1
                        seen = True
                        break
            except Exception:
                pass
            if not seen:
                time.sleep(5)
        if not seen:
            print("timed out waiting for the screensaver to start")
            print("NOT a failure: the package is installed and identity-verified; a")
            print("screensaver only runs when the system (or you) starts it.")
            return 2
        print("screensaver element is active -> runtime witness (verify_deploy.py:")
        print("boot line, fps, memory, exc=/roam= via the port-8087 debug console)")
        v = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_deploy.py")
        return subprocess.call([sys.executable, v, "--ip=" + IP])

    return 0


if __name__ == "__main__":
    sys.exit(main())
