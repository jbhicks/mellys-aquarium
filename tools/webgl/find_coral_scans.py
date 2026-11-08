"""Look for openly-licensed coral / shell scans on Sketchfab.

Usage: python tools/webgl/find_coral_scans.py [query ...]

Prints the CC0 and CC-BY candidates with their download size, so the reef can
use real geometry where the licence allows it.
"""
import json
import sys
import urllib.parse
import urllib.request

import keyring

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOKEN = keyring.get_password("sketchfab", "api")
if not TOKEN:
    print("no sketchfab token in credential store")
    sys.exit(1)


def api(url):
    req = urllib.request.Request(url)
    req.add_header("Authorization", "Token " + TOKEN)
    return json.load(urllib.request.urlopen(req))


QUERIES = sys.argv[1:] or ["coral", "coral reef", "staghorn coral", "brain coral", "shell"]

for q in QUERIES:
    url = ("https://api.sketchfab.com/v3/search?type=models&downloadable=true"
           "&count=20&q=" + urllib.parse.quote(q))
    try:
        data = api(url)
    except Exception as exc:  # noqa: BLE001
        print("=== %s (search failed: %s)" % (q, exc))
        continue
    print("=== %s" % q)
    for m in data.get("results", []):
        lic = m.get("license") or {}
        label = lic.get("label") or "?"
        if "Attribution" not in label and "CC0" not in label and "Public" not in label:
            continue
        uid = m.get("uid")
        try:
            detail = api("https://api.sketchfab.com/v3/models/%s" % uid)
            faces = detail.get("faceCount")
            size = ""
            for f in detail.get("archives", {}).get("gltf", {}).get("options", []):
                if f.get("name") == "glb":
                    size = "%.1f MB" % (f.get("size", 0) / 1e6)
        except Exception:  # noqa: BLE001
            faces, size = "?", ""
        print("  %-54s | %-18s | %-22s | %s faces %s | %s" % (
            (m.get("name") or "")[:54], label,
            (m.get("user") or {}).get("displayName"),
            faces, size, uid))
