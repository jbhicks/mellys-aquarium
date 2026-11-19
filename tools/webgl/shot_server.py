"""Tiny receiver for WebGL frame grabs.

The page renders a frame and POSTs the PNG data URL here; we write it to
disk so it can be looked at.

Usage: python tools/webgl/shot_server.py [port]
"""
import base64
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8082


class Handler(BaseHTTPRequestHandler):
    # a half-abandoned browser POST must never block the (single) accept loop:
    # the plain HTTPServer froze on one such connection and every grab after it
    # hung in the backlog (observed 2026-11-12, cost three J-shoot rounds).
    timeout = 10  # socket timeout for reads/writes of every handler

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        # Chrome >=138 runs the Private Network Access preflight even for
        # loopback->loopback; without this grant the page's fetch/XHR to the
        # shot server hangs forever (nav and curl unaffected) - 2026-11-12.
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "600")

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_POST(self):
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
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, name + ".png")
        with open(path, "wb") as f:
            f.write(base64.b64decode(body))
        # capture provenance (ROKU-04): every shot names the checkout it was
        # painted from, in the console line AND a .id sidecar that outlives it
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from identity import git_identity, dirty_note
        ident = "%s%s" % (git_identity(os.path.dirname(OUT)), dirty_note(os.path.dirname(OUT)))
        with open(path[:-4] + ".id", "w") as f:
            f.write(ident + "\n")
        self.send_response(200)
        self._cors()
        self.end_headers()
        self.wfile.write(b"ok")
        print("wrote", path, os.path.getsize(path), "bytes @", ident)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("shot server on http://127.0.0.1:%d/shot?name=NAME" % PORT)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
