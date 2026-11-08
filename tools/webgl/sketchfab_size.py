"""Report the GLB size of a Sketchfab model without downloading it.

Usage: python tools/webgl/sketchfab_size.py <uid> [<uid> ...]
"""
import json
import sys
import urllib.request

import keyring

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOKEN = keyring.get_password("sketchfab", "api")


def api(url):
    req = urllib.request.Request(url)
    req.add_header("Authorization", "Token " + TOKEN)
    return json.load(urllib.request.urlopen(req))


for uid in sys.argv[1:]:
    d = api("https://api.sketchfab.com/v3/models/%s" % uid)
    opts = d.get("archives", {}).get("gltf", {}).get("options", [])
    glb = next((o for o in opts if o.get("name") == "glb"), None)
    lic = (d.get("license") or {}).get("label")
    print("%-46s | %-18s | %-9s faces | %6.1f MB | %s" % (
        (d.get("name") or "")[:46], lic, d.get("faceCount"),
        (glb or {}).get("size", 0) / 1e6, uid))
