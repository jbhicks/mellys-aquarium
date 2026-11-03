#!/usr/bin/env python3
"""Tiny web server for tools/sim/web with COOP/COEP headers so brs-engine can
use SharedArrayBuffer (cross-origin isolation).

Usage: python tools/sim/web/server.py [port] [directory]
"""
import http.server
import sys


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8665
    directory = sys.argv[2] if len(sys.argv) > 2 else "tools/sim/web"
    handler = __import__("functools").partial(Handler, directory=directory)
    Handler.extensions_map.update({".wasm": "application/wasm"})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    print("serving %s on http://127.0.0.1:%d/ (Ctrl+C to stop)" % (directory, port))
    server.serve_forever()
