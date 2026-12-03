#!/usr/bin/env python3
"""deploy_safety_test.py - offline positive & negative controls for:
  1. tools/deploy_roku.py safety laws (INCIDENTS #15 / V-51):
       - Fresh-package law (refuses stale build_version, stale file bytes, or --sim zip)
       - Explicit build-word law (refuses mismatched or missing --confirm-build/--expect-build)
       - Device readback law (refuses /plugin_install md5 mismatch, /query/apps version
         mismatch, or missing id="dev" readback; passes on exact match with witness line)
       - DEPLOY-GUARD-END network-free exec contract
  2. tools/sim/cleaner_behavior_test.py loud-failure guarantees (V48-LANE-REPORTS):
       - Missing required .brs file exits non-zero loudly
       - Missing/corrupted expected function exits non-zero loudly
       - Corrupted contract token exits non-zero loudly
       - Corrupted fishFrames() exits non-zero loudly (no silent fallback to 12)
       - Missing cleaner_wrasse_r.png exits non-zero loudly (no silent fallback to 100x31)
       - Live repo tree passes cleanly (exit 0)

Strictly offline: binds ONLY 127.0.0.1 on an ephemeral port (never touches any LAN IP
or real Roku hardware) and uses temp directories (never mutates dist/ or source/).
Pure stdlib.
"""
import hashlib
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS_DIR = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS_DIR)

import deploy_roku  # noqa: E402
import package  # noqa: E402


MANIFEST_TEMPLATE = (
    "title=Aquarium\n"
    "subtitle=Offline deploy-safety test fixture\n"
    "major_version=0\n"
    "minor_version=25\n"
    "build_version=%d\n"
    "ui_resolutions=hd,fhd\n"
    "screensaver_title=Aquarium\n"
    "screensaver_private=0\n"
)


class MockRokuState:
    def __init__(self):
        self.reset()

    def reset(self):
        self.total_requests = 0
        self.install_uploads = 0
        self.pkg_queries = 0
        self.apps_queries = 0
        self.active_queries = 0
        self.install_body = "Install Success"
        self.reported_md5 = ""
        self.reported_size = 0
        self.apps_xml = "<apps></apps>"
        self.active_xml = "<active-app><app>Roku</app></active-app>"


class MockRokuServer:
    """Local 127.0.0.1 ephemeral-port mock of Roku /plugin_install + ECP."""

    def __init__(self):
        self.state = MockRokuState()
        state = self.state

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def _send_text(self, code, body, ctype="text/plain; charset=utf-8"):
                raw = body.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(raw)

            def handle_expect_100(self):
                self.send_response_only(100)
                self.end_headers()
                return True

            def do_POST(self):
                state.total_requests += 1
                n = int(self.headers.get("Content-Length", "0") or "0")
                if n > 0:
                    _ = self.rfile.read(n)
                if self.path == "/plugin_install":
                    if n > 0:
                        state.install_uploads += 1
                    self._send_text(200, state.install_body, "text/html; charset=utf-8")
                else:
                    self._send_text(404, "not found")

            def do_GET(self):
                state.total_requests += 1
                if self.path == "/plugin_install":
                    state.pkg_queries += 1
                    payload = json.dumps({
                        "packages": [{
                            "appType": "ssvr",
                            "md5": state.reported_md5,
                            "size": state.reported_size,
                        }]
                    })
                    html = "<html><script>var d = JSON.parse('%s');</script></html>" % payload
                    self._send_text(200, html, "text/html; charset=utf-8")
                elif self.path == "/query/apps":
                    state.apps_queries += 1
                    self._send_text(200, state.apps_xml, "text/xml; charset=utf-8")
                elif self.path == "/query/active-app":
                    state.active_queries += 1
                    self._send_text(200, state.active_xml, "text/xml; charset=utf-8")
                else:
                    self._send_text(404, "not found")

            def log_message(self, fmt, *args):
                pass

        self._server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self._server.shutdown()
        self._server.server_close()


def _make_fixture_tree(base_dir, build_version=47, main_code="sub RunScreenSaver()\nend sub\n"):
    os.makedirs(os.path.join(base_dir, "source"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "components"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "images"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "dist"), exist_ok=True)
    with open(os.path.join(base_dir, "manifest"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(MANIFEST_TEMPLATE % build_version)
    with open(os.path.join(base_dir, "source", "main.brs"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(main_code)
    with open(os.path.join(base_dir, "components", "Main.xml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('<component name="Main" extends="Scene"></component>\n')
    with open(os.path.join(base_dir, "images", "pixel.png"), "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)


def _package_fixture(base_dir, zip_path, include_sim_entry=False):
    entries, _ = package.collect_entries(base_dir, sim_mode=False, store_mode=False)
    if include_sim_entry:
        entries = sorted(entries + [("source/sim_entry.brs", b"sub Main()\nend sub\n")],
                         key=lambda e: e[0])
    package.build_zip(entries, zip_path)
    raw = open(zip_path, "rb").read()
    return hashlib.md5(raw).hexdigest(), len(raw)


def _copy_cleaner_fixture(dest_dir):
    """Copy only the files needed by cleaner_behavior_test.py into dest_dir."""
    rel_files = [
        os.path.join("source", "fish_behavior.brs"),
        os.path.join("source", "reef_anchors.brs"),
        os.path.join("source", "main.brs"),
        os.path.join("source", "fish_catalog.brs"),
        os.path.join("images", "fish", "cleaner_wrasse_r.png"),
    ]
    for rel in rel_files:
        src = os.path.join(ROOT, rel)
        dst = os.path.join(dest_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


def run_all_controls():
    curl_bin = shutil.which("curl.exe") or shutil.which("curl")
    if not curl_bin:
        print("FAIL: curl not found on PATH (required for loopback deploy controls)")
        return 1

    results = []

    def record(cid, ok, detail):
        results.append((cid, ok, detail))
        print("  [%s] %-42s %s" % ("PASS" if ok else "FAIL", cid, detail))

    print("deploy_safety_test (strictly offline loopback 127.0.0.1, zero LAN calls):")

    with MockRokuServer() as mock, tempfile.TemporaryDirectory(prefix="aq_deploy_safe_") as tmp:
        # ---- Control 1a: stale zip (build_version 46 in zip vs 47 in tree) ----
        t1a = os.path.join(tmp, "c1a")
        _make_fixture_tree(t1a, build_version=46)
        z1a = os.path.join(t1a, "dist", "aquarium.zip")
        _package_fixture(t1a, z1a)
        # Advance tree manifest to 47 WITHOUT re-packaging dist/aquarium.zip
        with open(os.path.join(t1a, "manifest"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(MANIFEST_TEMPLATE % 47)
        mock.state.reset()
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z1a, "mock-pwd", curl_bin, root=t1a,
            confirm_build=47, installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        c1a_ok = (not ok and rc == 4 and mock.state.total_requests == 0
                  and "STALE ZIP REFUSED" in msg and "46" in msg and "47" in msg)
        record("C1a stale zip (build 46 vs tree 47)", c1a_ok,
               "rc=%d reqs=%d msg=%s" % (rc, mock.state.total_requests, msg[:95]))

        # ---- Control 1b: stale zip (same build 47, edited source/main.brs) ----
        t1b = os.path.join(tmp, "c1b")
        _make_fixture_tree(t1b, build_version=47, main_code="sub RunScreenSaver()\n  x = 1\nend sub\n")
        z1b = os.path.join(t1b, "dist", "aquarium.zip")
        _package_fixture(t1b, z1b)
        with open(os.path.join(t1b, "source", "main.brs"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("sub RunScreenSaver()\n  x = 2\nend sub\n")
        mock.state.reset()
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z1b, "mock-pwd", curl_bin, root=t1b,
            confirm_build=47, installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        c1b_ok = (not ok and rc == 4 and mock.state.total_requests == 0
                  and "STALE ZIP REFUSED" in msg and "source/main.brs" in msg)
        record("C1b stale zip (modified source bytes)", c1b_ok,
               "rc=%d reqs=%d msg=%s" % (rc, mock.state.total_requests, msg[:95]))

        # ---- Control 1c: --sim archive refused before upload ----
        t1c = os.path.join(tmp, "c1c")
        _make_fixture_tree(t1c, build_version=47)
        z1c = os.path.join(t1c, "dist", "aquarium.zip")
        _package_fixture(t1c, z1c, include_sim_entry=True)
        mock.state.reset()
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z1c, "mock-pwd", curl_bin, root=t1c,
            confirm_build=47, installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        c1c_ok = (not ok and rc == 4 and mock.state.total_requests == 0
                  and "SIM ARCHIVE REFUSED" in msg)
        record("C1c --sim zip refused before upload", c1c_ok,
               "rc=%d reqs=%d msg=%s" % (rc, mock.state.total_requests, msg[:95]))

        # ---- Prepare valid fresh build-47 fixture for C2/C3/C4 ----
        t47 = os.path.join(tmp, "fresh47")
        _make_fixture_tree(t47, build_version=47)
        z47 = os.path.join(t47, "dist", "aquarium.zip")
        md5_47, size_47 = _package_fixture(t47, z47)

        # ---- Control 2a: mismatched --expect-build refused ----
        mock.state.reset()
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z47, "mock-pwd", curl_bin, root=t47,
            expect_build=46, installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        c2a_ok = (not ok and rc == 4 and mock.state.total_requests == 0
                  and "build mismatch" in msg.lower() and "46" in msg and "47" in msg)
        record("C2a mismatched --expect-build refused", c2a_ok,
               "rc=%d reqs=%d msg=%s" % (rc, mock.state.total_requests, msg[:95]))

        # ---- Control 2b: missing explicit build confirmation refused ----
        mock.state.reset()
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z47, "mock-pwd", curl_bin, root=t47,
            expect_build=None, confirm_build=None,
            installer_port=mock.port, ecp_port=mock.port,
            require_explicit_build=True,
            log=logs.append,
        )
        c2b_ok = (not ok and rc == 4 and mock.state.total_requests == 0
                  and "build-word guard" in msg.lower() and "--confirm-build" in msg)
        record("C2b missing build confirmation refused", c2b_ok,
               "rc=%d reqs=%d msg=%s" % (rc, mock.state.total_requests, msg[:95]))

        # ---- Control 3a: mock device readback returning wrong version (0.25.46 vs 0.25.47) ----
        mock.state.reset()
        mock.state.reported_md5 = md5_47
        mock.state.reported_size = size_47
        mock.state.apps_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<apps><screensaver id="dev" type="ssvr" version="0.25.46">Aquarium</screensaver></apps>'
        )
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z47, "mock-pwd", curl_bin, root=t47,
            confirm_build=47, installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        c3a_ok = (not ok and rc == 1 and mock.state.install_uploads == 1
                  and mock.state.apps_queries == 1
                  and "DEVICE VERSION MISMATCH" in msg
                  and "0.25.46" in msg and "0.25.47" in msg)
        record("C3a device /query/apps version mismatch", c3a_ok,
               "rc=%d uploads=%d apps_q=%d msg=%s" % (rc, mock.state.install_uploads, mock.state.apps_queries, msg[:90]))

        # ---- Control 3b: mock device /plugin_install md5 mismatch ----
        mock.state.reset()
        mock.state.reported_md5 = "0" * 32
        mock.state.reported_size = size_47
        mock.state.apps_xml = (
            '<apps><screensaver id="dev" type="ssvr" version="0.25.47">Aquarium</screensaver></apps>'
        )
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z47, "mock-pwd", curl_bin, root=t47,
            confirm_build=47, installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        c3b_ok = (not ok and rc == 1 and "IDENTITY MISMATCH" in msg)
        record("C3b device /plugin_install md5 mismatch", c3b_ok,
               "rc=%d msg=%s" % (rc, msg[:95]))

        # ---- Control 3c: mock device missing id="dev" in ECP readback ----
        mock.state.reset()
        mock.state.reported_md5 = md5_47
        mock.state.reported_size = size_47
        mock.state.apps_xml = "<apps></apps>"
        mock.state.active_xml = "<active-app><app>Roku</app></active-app>"
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z47, "mock-pwd", curl_bin, root=t47,
            confirm_build=47, installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        c3c_ok = (not ok and rc == 1 and "DEVICE VERSION READBACK MISSING" in msg)
        record("C3c device ECP missing id=dev readback", c3c_ok,
               "rc=%d msg=%s" % (rc, msg[:95]))

        # ---- Control 4: valid fresh zip + matching mock readback PASSES + witness line ----
        mock.state.reset()
        mock.state.reported_md5 = md5_47
        mock.state.reported_size = size_47
        mock.state.apps_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<apps><screensaver id="dev" type="ssvr" version="0.25.47">Aquarium</screensaver></apps>'
        )
        logs = []
        ok, rc, msg = deploy_roku.deploy_package(
            "127.0.0.1", z47, "mock-pwd", curl_bin, root=t47,
            expect_build=47, confirm_build=47,
            installer_port=mock.port, ecp_port=mock.port,
            log=logs.append,
        )
        witness_lines = [ln for ln in logs if ln.startswith("DEPLOY WITNESS OK:")]
        c4_ok = (
            ok and rc == 0
            and mock.state.install_uploads == 1
            and mock.state.pkg_queries == 1
            and mock.state.apps_queries == 1
            and len(witness_lines) == 1
            and ("md5=%s" % md5_47) in witness_lines[0]
            and "build_version=47" in witness_lines[0]
            and "version=0.25.47" in witness_lines[0]
            and "device_readback=0.25.47" in witness_lines[0]
        )
        record("C4 valid fresh zip + matching readback", c4_ok,
               witness_lines[0] if witness_lines else ("NO WITNESS LINE: %s" % msg))

        # ---- Control 5: DEPLOY-GUARD-END offline exec contract preserved ----
        src = open(os.path.join(TOOLS_DIR, "deploy_roku.py"), encoding="utf-8").read()
        prefix, sep, _ = src.partition("DEPLOY-GUARD-END")
        ns = {"__file__": os.path.join(TOOLS_DIR, "deploy_roku.py"), "__name__": "_deploy_guard_test"}
        exec(compile(prefix, "deploy_roku.py", "exec"), ns)
        req_syms = ("_gate_preflight", "verify_fresh_zip", "check_build_expectation",
                    "readback_device_version", "format_deploy_witness", "deploy_package")
        c5_ok = bool(sep) and all(k in ns and callable(ns[k]) for k in req_syms)
        record("C5 DEPLOY-GUARD-END offline exec intact", c5_ok,
               "found=%d/%d guard callables" % (sum(k in ns for k in req_syms), len(req_syms)))

        # ---- Control 6: cleaner_behavior_test.py loud-failure subprocess controls ----
        cbt = os.path.join(ROOT, "tools", "sim", "cleaner_behavior_test.py")

        # 6a: missing required .brs file
        f6a = os.path.join(tmp, "clean_missing_brs")
        _copy_cleaner_fixture(f6a)
        os.remove(os.path.join(f6a, "source", "fish_behavior.brs"))
        r6a = subprocess.run([sys.executable, cbt, "--root", f6a], capture_output=True, text=True)
        out6a = (r6a.stdout or "") + (r6a.stderr or "")
        c6a_ok = r6a.returncode != 0 and "MISSING REQUIRED SOURCE" in out6a and "fish_behavior.brs" in out6a
        record("C6a cleaner_behavior missing .brs fails", c6a_ok,
               "rc=%d out=%s" % (r6a.returncode, out6a.strip().splitlines()[-1][:90] if out6a.strip() else ""))

        # 6b: expected function corrupted/renamed
        f6b = os.path.join(tmp, "clean_bad_fn")
        _copy_cleaner_fixture(f6b)
        p6b = os.path.join(f6b, "source", "fish_behavior.brs")
        txt6b = open(p6b, encoding="utf-8").read().replace("sub updateCleaner(", "sub brokenUpdateCleaner(", 1)
        open(p6b, "w", encoding="utf-8").write(txt6b)
        r6b = subprocess.run([sys.executable, cbt, "--root", f6b], capture_output=True, text=True)
        out6b = (r6b.stdout or "") + (r6b.stderr or "")
        c6b_ok = (r6b.returncode != 0 and "SOURCE CONTRACT FAILED" in out6b
                  and "updateCleaner" in out6b)
        record("C6b cleaner_behavior missing fn fails", c6b_ok,
               "rc=%d convicted=updateCleaner" % r6b.returncode)

        # 6c: expected token corrupted
        f6c = os.path.join(tmp, "clean_bad_tok")
        _copy_cleaner_fixture(f6c)
        p6c = os.path.join(f6c, "source", "fish_behavior.brs")
        txt6c = open(p6c, encoding="utf-8").read().replace(
            'if c.cd <= 0 and c.mode = "station" then', 'if c.cd <= 0 then', 1
        )
        open(p6c, "w", encoding="utf-8").write(txt6c)
        r6c = subprocess.run([sys.executable, cbt, "--root", f6c], capture_output=True, text=True)
        out6c = (r6c.stdout or "") + (r6c.stderr or "")
        c6c_ok = (r6c.returncode != 0 and "SOURCE CONTRACT FAILED" in out6c
                  and "FAIL C1 picker" in out6c)
        record("C6c cleaner_behavior bad token fails", c6c_ok,
               "rc=%d convicted=C1 picker" % r6c.returncode)

        # 6d: fishFrames() corrupted (must NOT silently fall back to 12)
        f6d = os.path.join(tmp, "clean_bad_frames")
        _copy_cleaner_fixture(f6d)
        p6d = os.path.join(f6d, "source", "fish_catalog.brs")
        txt6d = open(p6d, encoding="utf-8").read().replace("function fishFrames(", "function brokenFrames(", 1)
        open(p6d, "w", encoding="utf-8").write(txt6d)
        r6d = subprocess.run([sys.executable, cbt, "--root", f6d], capture_output=True, text=True)
        out6d = (r6d.stdout or "") + (r6d.stderr or "")
        c6d_ok = r6d.returncode != 0 and "fishFrames()" in out6d
        record("C6d cleaner_behavior bad fishFrames fails", c6d_ok,
               "rc=%d no silent fallback to 12" % r6d.returncode)

        # 6e: missing cleaner_wrasse_r.png (must NOT silently fall back to 100x31)
        f6e = os.path.join(tmp, "clean_missing_png")
        _copy_cleaner_fixture(f6e)
        os.remove(os.path.join(f6e, "images", "fish", "cleaner_wrasse_r.png"))
        r6e = subprocess.run([sys.executable, cbt, "--root", f6e], capture_output=True, text=True)
        out6e = (r6e.stdout or "") + (r6e.stderr or "")
        c6e_ok = r6e.returncode != 0 and "MISSING REQUIRED ART" in out6e
        record("C6e cleaner_behavior missing PNG fails", c6e_ok,
               "rc=%d no silent fallback to 100x31" % r6e.returncode)

        # 6f: live repo positive control passes
        r6f = subprocess.run([sys.executable, cbt], capture_output=True, text=True)
        out6f = (r6f.stdout or "") + (r6f.stderr or "")
        c6f_ok = r6f.returncode == 0 and "cleaner_behavior_test: PASS" in out6f
        record("C6f cleaner_behavior live repo PASS", c6f_ok,
               "rc=%d" % r6f.returncode)

    passed = sum(1 for _, ok, _ in results if ok)
    failed = sum(1 for _, ok, _ in results if not ok)
    print("deploy_safety_test: %s (%d pass, %d fail)"
          % ("PASS" if failed == 0 else "FAIL", passed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(run_all_controls())
