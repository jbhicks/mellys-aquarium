#!/usr/bin/env python3
"""Static LAN server for the human-review hub (tools/review_page/index.html).

Stdlib only; binds 0.0.0.0:8094 (8083 is taken by the embedding llama-server).
URL layout mirrors the ROUTES table in tools/review_page.py — keep in sync:
  /               -> tools/review_page/ (index.html)
  /shots/...      -> tools/webgl/shots/
  /pilot/...      -> tools/webgl/pilot/
  /refs/...       -> tools/creatures-photo/ref/
  /creatures/...  -> images/creatures/
  /scenery/...    -> tools/fish-render/scenery/
Path traversal is refused. Run: python3 tools/review_page/server.py
"""
import functools
import http.server
import os
import socketserver
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ROOTS = {
    "": REPO / "tools" / "review_page",
    "shots": REPO / "tools" / "webgl" / "shots",
    "pilot": REPO / "tools" / "webgl" / "pilot",
    "refs": REPO / "tools" / "creatures-photo" / "ref",
    "creatures": REPO / "images" / "creatures",
    "scenery": REPO / "tools" / "fish-render" / "scenery",
    "dist": REPO / "dist",
}
PORT = int(os.environ.get("REVIEW_PORT", "8094"))


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = path.split("?", 1)[0].split("#", 1)[0].lstrip("/")
        head, _, rest = path.partition("/")
        if not rest and "/" not in path:  # bare files (index.html, verify.html) live in the hub root
            root, rest = ROOTS[""], head
        else:
            root = ROOTS.get(head)
        if root is None or ".." in Path(rest or ".").parts:
            return ""
        return str(root / rest) if rest else str(root / "index.html")

    def do_GET(self):
        if not self.translate_path(self.path):
            self.send_error(404)
            return
        super().do_GET()


def main():
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    with Server(("0.0.0.0", PORT), Handler) as httpd:
        print(f"review hub on http://0.0.0.0:{PORT}/ (pid {os.getpid()})")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
