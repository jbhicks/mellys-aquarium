"""Tiny append-collector for the cleaner day-sim rig (and similar probes).

The browser page POSTs telemetry lines and screenshots here; both append and
overwrite modes are offered because a BrightScript print stream arrives in
chunks over the whole run.

  POST /push?name=FILE[&reset=1]   body: text -> appends FILE.txt (resets once)
  POST /shot?name=NAME             body: data:image/... URL -> writes NAME.png

Usage: python tools/sim/collect_server.py [port] [outdir]
"""
import base64
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8083


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "600")

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_POST(self):
        path, _, q = self.path.partition("?")
        params = dict(p.split("=", 1) for p in q.split("&") if "=" in p)
        name = params.get("name", "dump").replace("/", "_").replace("?", "_")
        os.makedirs(OUT, exist_ok=True)
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8", "replace")
        if path.startswith("/shot"):
            b64 = body.split(",", 1)[1] if body.startswith("data:") else body
            fp = os.path.join(OUT, name + ".png")
            with open(fp, "wb") as f:
                f.write(base64.b64decode(b64))
        else:
            fp = os.path.join(OUT, name + ".txt")
            mode = "w" if params.get("reset") == "1" else "a"
            with open(fp, mode, encoding="utf-8") as f:
                f.write(body)
        self.send_response(200)
        self._cors()
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("collector on http://127.0.0.1:%d/  (out: %s)" % (PORT, OUT))
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
