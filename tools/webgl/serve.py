"""Serve the WebGL aquarium to this machine and the LAN.

The page needs the repo root (it loads the GLB from tools/fish-3d/build/gltf
and the scene art from images/scenery), so this serves the whole repository
and prints the URL a Shield or phone on the same network can open.

Auto-reload: watches tools/webgl + key asset dirs and sends an SSE event so an
open browser refreshes on changes (JS/modules have no-store; a page refresh is
enough). For a running server started before this feature, restart it.

Usage: python tools/webgl/serve.py [port]

The default is slot A's page port per coord/README.md v2.2 (8091). Do not use
8081 on this host — it is held by the strixite LLM shim (INCIDENTS #8).
"""
import base64
import json
import os
import socket
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SHOTS_DIR = os.path.join(ROOT, "tools", "webgl", "shots")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8091
WATCH_PATHS = [
    os.path.join(ROOT, "tools", "webgl"),
    os.path.join(ROOT, "images", "scenery"),
    os.path.join(ROOT, "images", "fish"),
    os.path.join(ROOT, "tools", "webgl", "assets"),
    os.path.join(ROOT, "tools", "fish-3d", "build", "gltf"),
]
WATCH_IGNORE_DIRS = {".git", "__pycache__", "shots"}
WATCH_IGNORE_EXT = {".pyc", ".swp", ".tmp", ".log"}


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


def _max_mtime(paths):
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
            dirs[:] = [x for x in dirs if x not in WATCH_IGNORE_DIRS]
            for f in files:
                _, ext = os.path.splitext(f)
                if ext.lower() in WATCH_IGNORE_EXT:
                    continue
                try:
                    mt = max(mt, os.path.getmtime(os.path.join(d, f)))
                except OSError:
                    pass
    return mt


def _watch():
    last = _max_mtime(WATCH_PATHS)
    while True:
        try:
            cur = _max_mtime(WATCH_PATHS)
            if cur > last:
                last = cur
                BUS.bump("webgl/assets changed")
        except Exception as e:
            print("[live-reload] watch:", e)
        time.sleep(1.0)


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
        ".js": "text/javascript",
        ".mjs": "text/javascript",
    }
    _INJECT = (
        b'<script>(function(){if(!/\\/tools\\/webgl(\\/|$)/.test(location.pathname))return;'
        b'var v=0,es;function go(){if(es)try{es.close()}catch(e){};'
        b'es=new EventSource("/__webgl_reload__");'
        b'es.onmessage=function(e){try{var n=+JSON.parse(e.data).v||0;'
        b'if(v&&n>v){console.log("[live-reload] #"+n);location.reload();}v=n;}catch(x){}};'
        b'es.onerror=function(){try{es.close()}catch(e){};setTimeout(go,1500);};'
        b'}go();})();</script>'
    )

    def end_headers(self):
        # iteration matters more than bandwidth on the LAN
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path.startswith("/__webgl_reload__"):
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
        if self.path.split("?")[0].endswith("/tools/webgl/") or self.path.split("?")[0].endswith("/tools/webgl/index.html"):
            path = self.translate_path(self.path.split("?")[0])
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

    def _cors(self):
        # do_POST used to call this undefined method: every /save_shot POST on
        # 8081 died mid-connection (2026-11-12 - the reason the J-rigs moved
        # to the :8082 receiver, which Chrome's PNA later ate alive).
        self.send_header("Access-Control-Allow-Origin", "*")

    def do_POST(self):
        if self.path.split("?")[0] == "/save_shot":
            import base64
            name = "frame"
            if "?" in self.path:
                q = self.path.split("?", 1)[1]
                for part in q.split("&"):
                    if part.startswith("name="):
                        name = part[5:].replace("/", "_").replace("?", "_")
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8", "replace")
            if body.startswith("data:"):
                body = body.split(",", 1)[1]
            os.makedirs(SHOTS_DIR, exist_ok=True)
            path = os.path.join(SHOTS_DIR, name + ".png")
            with open(path, "wb") as f:
                f.write(base64.b64decode(body))
            self.send_response(200)
            self._cors()
            self.end_headers()
            self.wfile.write(b"ok")
            print("wrote", path, os.path.getsize(path), "bytes")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        if args and "/__webgl_reload__" in str(args[0]):
            return
        super().log_message(format, *args)


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main():
    handler = partial(Handler, directory=ROOT)
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), handler)
    ip = lan_ip()
    threading.Thread(target=_watch, daemon=True).start()
    print("WebGL aquarium (auto-reload enabled)")
    print("  this machine: http://127.0.0.1:%d/tools/webgl/" % PORT)
    print("  on the LAN:   http://%s:%d/tools/webgl/" % (ip, PORT))
    print("  watching: %s" % ", ".join([p for p in WATCH_PATHS if os.path.exists(p)]))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from identity import git_identity, dirty_note
    print("  checkout: %s%s  tree: %s" % (git_identity(ROOT), dirty_note(ROOT), ROOT))
    print("  (open that URL on the Shield's browser; Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()

