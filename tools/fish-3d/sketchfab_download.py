"""Sketchfab model downloader (fish 3D render pipeline).

Usage: python tools/fish-3d/sketchfab_download.py <model-uid> [outdir] [format]

Reads the Sketchfab personal API token from Windows Credential Manager
(keyring: service "sketchfab", account "api"). Prefers glb, falls back to
gltf (a zip) or the available formats returned by the API.
"""
import json
import os
import sys
import urllib.request

import keyring

TOKEN = keyring.get_password("sketchfab", "api")
if not TOKEN:
    print("no sketchfab token in credential store; set it with keyring first")
    sys.exit(1)


def api(url):
    req = urllib.request.Request(url)
    req.add_header("Authorization", "Token " + TOKEN)
    return json.load(urllib.request.urlopen(req))


uid = sys.argv[1]
outdir = sys.argv[2] if len(sys.argv) > 2 else "tools/fish-3d/models"
fmt = sys.argv[3] if len(sys.argv) > 3 else None

info = api("https://api.sketchfab.com/v3/models/%s" % uid)
print("model:", info["name"], "| author:", info["user"]["displayName"],
      "| license:", (info.get("license") or {}).get("label"),
      "| downloadable:", info.get("isDownloadable"))

dl = api("https://api.sketchfab.com/v3/models/%s/download" % uid)
os.makedirs(outdir, exist_ok=True)

order = ([fmt] if fmt else ["glb", "gltf", "usdz", "source"])
choice = next((f for f in order if f in dl), None)
if not choice:
    print("available:", list(dl.keys()))
    sys.exit(1)

url = dl[choice]["url"]
ext = "zip" if choice == "gltf" else ("glb" if choice == "glb" else choice)
safe_name = "".join(c for c in info["name"] if c.isalnum() or c in " -_").strip()
path = os.path.join(outdir, "%s.%s" % (safe_name.lower().replace(" ", "_"), ext))
print("fetching", choice, "size:", dl[choice]["size"], "bytes")
urllib.request.urlretrieve(url, path)

# keep provenance next to the model
meta = {
    "name": info["name"],
    "uid": uid,
    "author": info["user"]["displayName"],
    "license": (info.get("license") or {}).get("label"),
    "license_url": (info.get("license") or {}).get("url"),
    "url": info["viewerUrl"],
    "faces": info.get("faceCount"),
    "vertices": info.get("vertexCount"),
    "animated": info.get("isAnimated"),
    "downloaded_format": choice,
    "local_file": os.path.basename(path),
    "sketchfab_terms": "https://sketchfab.com/terms",
}
with open(path + ".json", "w") as f:
    json.dump(meta, f, indent=2)
print("saved", path)
print(json.dumps(meta, indent=2))
