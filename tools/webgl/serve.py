"""Serve the WebGL aquarium to this machine and the LAN.

The page needs the repo root (it loads the GLB from tools/fish-3d/build/gltf
and the scene art from images/scenery), so this serves the whole repository
and prints the URL a Shield or phone on the same network can open.

Usage: python tools/webgl/serve.py [port]
"""
import os
import socket
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8081


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
        ".js": "text/javascript",
        ".mjs": "text/javascript",
    }

    def end_headers(self):
        # iteration matters more than bandwidth on the LAN
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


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
    print("WebGL aquarium")
    print("  this machine: http://127.0.0.1:%d/tools/webgl/" % PORT)
    print("  on the LAN:   http://%s:%d/tools/webgl/" % (ip, PORT))
    print("  (open that URL on the Shield's browser; Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
