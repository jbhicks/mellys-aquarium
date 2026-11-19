#!/usr/bin/env python3
"""Tiny web server for tools/sim/web with COOP/COEP headers so brs-engine can
use SharedArrayBuffer (cross-origin isolation).

Auto-reload: watches aquarium.zip and sends an SSE reload event so the page
re-runs with the latest package. With --build, also watches repo
source/components/images/manifest and runs tools/package.py (debounced) so the
zip stays current.

Usage:
  python tools/sim/web/server.py [port] [directory] [--build]
  python tools/sim/web/server.py --build
"""
import http.server
import json
import os
import ssl
import subprocess
import sys
import threading
import time
from functools import partial

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACKAGE_PY = os.path.join(ROOT, "tools", "package.py")
BUILD_WATCH = ["source", "components", "images", "manifest"]
BUILD_IGNORE_DIRS = {".git", "node_modules", "dist", "__pycache__", ".venv", "shots"}
BUILD_IGNORE_EXT = {".pyc", ".pyo", ".swp", ".tmp"}


class ReloadBus:
    def __init__(self):
        self._cv = threading.Condition()
        self.version = 0

    def bump(self, reason="change"):
        with self._cv:
            self.version += 1
            v = self.version
            self._cv.notify_all()
        print("[live-reload] #%d (%s)" % (v, reason))

    def wait(self, last, timeout=25):
        with self._cv:
            if self.version == last:
                self._cv.wait(timeout=timeout)
            return self.version


BUS = ReloadBus()


def _max_mtime(paths, ignore_dirs=None, ignore_ext=None):
    ignore_dirs = ignore_dirs or set()
    ignore_ext = ignore_ext or set()
    mt = 0.0
    for p in paths:
        if not os.path.exists(p):
            continue
        if os.path.isfile(p):
            try:
                mt = max(mt, os.path.getmtime(p))
            except OSError:
                pass
            continue
        for d, dirs, files in os.walk(p):
            dirs[:] = [x for x in dirs if x not in ignore_dirs]
            for f in files:
                _, ext = os.path.splitext(f)
                if ext.lower() in ignore_ext:
                    continue
                try:
                    mt = max(mt, os.path.getmtime(os.path.join(d, f)))
                except OSError:
                    pass
    return mt


def _watch_zip(zip_path):
    last = 0.0
    while True:
        try:
            mt = os.path.getmtime(zip_path) if os.path.exists(zip_path) else 0.0
            if last and mt and mt != last:
                BUS.bump("aquarium.zip updated")
            last = mt
        except Exception as e:
            print("[live-reload] zip watch:", e)
        time.sleep(0.8)


def _watch_and_build(zip_path):
    src_paths = [os.path.join(ROOT, p) for p in BUILD_WATCH]
    last_src = _max_mtime(src_paths, BUILD_IGNORE_DIRS, BUILD_IGNORE_EXT)
    pending = 0.0
    building = False
    while True:
        try:
            cur = _max_mtime(src_paths, BUILD_IGNORE_DIRS, BUILD_IGNORE_EXT)
            if cur > last_src:
                last_src = cur
                pending = time.time()
            if pending and not building and (time.time() - pending) >= 0.6:
                building = True
                pending = 0.0
                print("[live-reload] rebuilding dist/aquarium.zip ...")
                r = subprocess.run(
                    [sys.executable, PACKAGE_PY, "--sim"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=300,
                )
                if r.returncode == 0:
                    tail = (r.stdout or "").strip().splitlines()
                    print("[live-reload] build ok:", tail[-1] if tail else "ok")
                    # package.py syncs sim/web zip; zip watcher will bump, but
                    # force a bump too in case mtimes don't flip.
                    BUS.bump("package rebuilt")
                else:
                    msg = (r.stderr or r.stdout or "build failed")[-800:]
                    print("[live-reload] build failed:\n" + msg)
                building = False
        except Exception as e:
            building = False
            pending = 0.0
            print("[live-reload] build watch:", e)
        time.sleep(0.8)


class Handler(http.server.SimpleHTTPRequestHandler):
    _INJECT = (
        b'<script>(function(){var v=0,es=null;'
        b'function go(){if(es)try{es.close()}catch(e){};'
        b'es=new EventSource("/__reload__");'
        b'es.onmessage=function(e){try{var n=+JSON.parse(e.data).v||0;'
        b'if(v&&n>v){console.log("[live-reload] reloading #"+n);location.reload();}'
        b'v=n;}catch(x){}};'
        b'es.onerror=function(){try{es.close()}catch(e){};setTimeout(go,1500);};'
        b'}go();})();</script>'
    )

    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path == "/__reload__":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            last = BUS.version
            try:
                self.wfile.write(("data: %s\n\n" % json.dumps({"v": last})).encode())
                self.wfile.flush()
                while True:
                    last = BUS.wait(last, timeout=25)
                    self.wfile.write(("data: %s\n\n" % json.dumps({"v": last})).encode())
                    self.wfile.flush()
            except Exception:
                return
        if self.path in ("/", "/index.html"):
            path = os.path.join(self.directory, "index.html")
            try:
                with open(path, "rb") as f:
                    body = f.read()
                if b"</body>" in body:
                    body = body.replace(b"</body>", self._INJECT + b"</body>", 1)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception:
                super().do_GET()
            return
        super().do_GET()

    def log_message(self, format, *args):
        # SSE long-polls are noisy; keep other requests visible
        if "/__reload__" in (args[0] if args else ""):
            return
        super().log_message(format, *args)


if __name__ == "__main__":
    argv = sys.argv[1:]
    watch_build = False
    if "--build" in argv:
        watch_build = True
        argv = [a for a in argv if a != "--build"]
    port = int(argv[0]) if len(argv) > 0 and argv[0].isdigit() else 8665
    directory = argv[1] if len(argv) > 1 else (argv[0] if len(argv) == 1 and not argv[0].isdigit() else "tools/sim/web")
    if not os.path.isabs(directory):
        directory = os.path.join(ROOT, directory) if not os.path.exists(directory) else os.path.abspath(directory)
    zip_path = os.path.join(directory, "aquarium.zip")
    Handler.extensions_map.update({".wasm": "application/wasm"})
    handler = partial(Handler, directory=directory)
    server = http.server.ThreadingHTTPServer(("0.0.0.0", port), handler)

    cert = os.path.join(directory, "certs", "cert.pem")
    key = os.path.join(directory, "certs", "key.pem")
    scheme = "http"
    if os.path.isfile(cert) and os.path.isfile(key):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        scheme = "https"

    threading.Thread(target=_watch_zip, args=(zip_path,), daemon=True).start()
    if watch_build:
        threading.Thread(target=_watch_and_build, args=(zip_path,), daemon=True).start()
        print("[live-reload] watching source/components/images/manifest -> auto package.py")
    print("serving %s on %s://127.0.0.1:%d/ (Ctrl+C to stop)" % (directory, scheme, port))
    print("[live-reload] watching %s" % zip_path)
    # build identity (ROKU-04): name the checkout + the exact zip served, so a
    # stale server fails loud against the log's zip sha claim.
    sys.path.insert(0, os.path.join(os.path.abspath(os.path.dirname(__file__)),
                                    '..', '..', '..', 'tools', 'webgl'))
    from identity import git_identity, dirty_note, file_sha8
    print("[identity] checkout %s%s  zip sha256:%s"
          % (git_identity(directory), dirty_note(directory), file_sha8(zip_path)))
    server.serve_forever()

