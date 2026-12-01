"""ROKU-04 stale-server witness for the sim page.

Compares served bytes (HTTPS) to disk bytes to prove the zip the server
hands out is byte-identical to the zip on disk.

Usage:
  python tools/sim/web/witness.py [--port 8665] [--zip PATH]   # live check
  python tools/sim/web/witness.py --selftest                   # hermetic proof

--selftest starts an ephemeral TLS stub on 127.0.0.1 (reusing the sim
server's certs) and drives the SAME code path three times: mismatched
bytes must FAIL the sha check, byte-identical bytes must PASS, and a
closed port must FAIL as unreachable. That exercises the sha-mismatch
branch, which a healthy server can never demonstrate. Needs no running
server and no 13 MB zip, so check_all can run it every round.
"""

import argparse
import functools
import hashlib
import http.server
import os
import re
import ssl
import sys
import tempfile
import threading
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
CERTS = os.path.join(HERE, "certs")


def witness(port, zip_path, scheme="https", timeout=15):
    """Return (ok, message). Pure: no prints, no exit codes."""
    if not os.path.isfile(zip_path):
        return False, "no zip on disk"
    with open(zip_path, "rb") as f:
        disk_sha = hashlib.sha256(f.read()).hexdigest()

    build_version = "?"
    try:
        with open(os.path.join(ROOT, "manifest"), "r") as f:
            m = re.search(r"^build_version=(\d+)", f.read(), re.M)
        if m:
            build_version = m.group(1)
    except OSError:
        pass

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    try:
        resp = urllib.request.urlopen(
            f"{scheme}://127.0.0.1:{port}/aquarium.zip", timeout=timeout, context=ctx
        )
    except Exception as exc:
        return False, f"unreachable {type(exc).__name__}: {str(exc)[:60]}"

    if resp.status != 200:
        return False, f"http {resp.status}"
    body = resp.read()
    if len(body) == 0:
        return False, "empty body"
    served_sha = hashlib.sha256(body).hexdigest()
    if served_sha != disk_sha:
        return False, f"sha mismatch served={served_sha[:8]} disk={disk_sha[:8]}"
    return True, (
        f"build={build_version}  served-sha={served_sha[:8]} disk-sha={disk_sha[:8]}  "
        f"bytes={len(body)}  port={port}"
    )


def _stub_server(body):
    """Ephemeral TLS server that always answers /aquarium.zip with `body`."""

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(os.path.join(CERTS, "cert.pem"), os.path.join(CERTS, "key.pem"))
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def selftest():
    """Prove all three outcomes with an ephemeral local server. Return exit code."""
    if not (os.path.isfile(os.path.join(CERTS, "cert.pem")) and
            os.path.isfile(os.path.join(CERTS, "key.pem"))):
        print("SIM-WITNESS-SELFTEST SKIP  no certs under tools/sim/web/certs")
        return 0

    good = b"PK\x03\x04 witness-selftest " + b"x" * 512
    bad = b"PK\x03\x04 witness-selftest " + b"x" * 511 + b"y"
    failures = []

    with tempfile.TemporaryDirectory() as td:
        zip_path = os.path.join(td, "aquarium.zip")
        with open(zip_path, "wb") as f:
            f.write(good)

        for name, body, expect_ok in (("mismatch", bad, False), ("match", good, True)):
            httpd, port = _stub_server(body)
            try:
                ok, msg = witness(port, zip_path)
            finally:
                httpd.shutdown()
                httpd.server_close()
            mark = "ok" if ok == expect_ok else "WRONG"
            if ok != expect_ok:
                failures.append(f"{name}: expected ok={expect_ok} got {ok} ({msg})")
            print(f"  {name:9s} -> ok={str(ok):5s} {mark:5s}  {msg}")

        # Still inside the tempdir, so this exercises the UNREACHABLE branch,
        # not the missing-zip one. Nothing listens on :1.
        ok, msg = witness(1, zip_path)
        if ok:
            failures.append(f"closed-port: expected FAIL, got PASS ({msg})")
        elif not msg.startswith("unreachable"):
            failures.append(f"closed-port: expected unreachable, got '{msg}'")
        print(f"  closed    -> ok={str(ok):5s} {'ok' if not ok else 'WRONG':5s}  {msg}")

    if failures:
        print("SIM-WITNESS-SELFTEST FAIL\n  " + "\n  ".join(failures))
        return 1
    print("SIM-WITNESS-SELFTEST PASS  mismatch fails loud, match passes, closed port fails")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Roku-04 stale-server witness")
    parser.add_argument("--port", type=int, default=8665)
    parser.add_argument("--zip", default=os.path.join(HERE, "aquarium.zip"))
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    if args.selftest:
        return selftest()

    ok, msg = witness(args.port, args.zip)
    print(("SIM-WITNESS PASS  " if ok else "SIM-WITNESS FAIL  ") + msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
