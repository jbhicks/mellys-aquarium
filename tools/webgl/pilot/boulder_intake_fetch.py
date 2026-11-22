#!/usr/bin/env python3
"""REEF-06a-P1: fetch CC0 boulder candidates from Poly Haven into the intake dir.

Poly Haven distributes models as .gltf (manifest) + shared .bin (geometry, same
bytes at every resolution) + texture maps; there is NO direct .glb. This script
lands the 1k gltf + .bin + the 1k jpg textures the gltf references, so each
intake folder is a self-contained glTF package, plus a meta.json with the API
record (authors, dates, map availability, file URLs/md5).

Everything downloaded is CC0 per https://polyhaven.com/license (whole-library
policy; the API exposes no per-asset license field - stated honestly here and
in PROVENANCE.json).

Usage: python3 boulder_intake_fetch.py [OUTDIR]
Deterministic order; writes PROVENANCE.json sidecar to /tmp/opencode/reef06a/.
"""
import hashlib
import json
import os
import sys
import urllib.request

UA = {"User-Agent": "aquarium-intake/1.0 (rokuaquarium reef source vetting)"}
API = "https://api.polyhaven.com"
DL = "https://dl.polyhaven.org/file/ph-assets"

# Shortlist: single-boulder families first (closed-exterior candidates), plus
# two multi/scatter candidates to let the vet reject them on measurement.
# Silhouette variety vs rock_09 (green porous verdant-trail boulder) is the C1
# concern: namaqualand = brown karoo granite, moon = grey regolith, coast =
# coastal stacks. Excluded on inspection: cliffs/rock_faces (slab law), walls,
# ground/terrain materials (type=textures), debris-field "rocks_ground_*".
SHORTLIST = [
    "boulder_01",               # verdant_trail lichen boulder
    "rock_07",                  # verdant_trail weathered boulder
    "namaqualand_boulder_02",   # karoo granite boulder
    "namaqualand_boulder_03",
    "namaqualand_boulder_04",
    "namaqualand_boulder_05",
    "namaqualand_boulder_06",
    "stone_01",                 # verdant_trail quartz stone
    "coast_rocks_05",           # tagged "reef"; likely multi-rock scatter
    "moon_rock_01",             # grey angular regolith rock
]

RES = "1k"  # smallest offered resolution; geometry .bin is res-independent


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    return data if binary else json.loads(data)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    out_root = sys.argv[1] if len(sys.argv) > 1 else \
        "tools/webgl/assets/reef/intake"
    prov_path = "/tmp/opencode/reef06a/PROVENANCE.json"
    os.makedirs(out_root, exist_ok=True)
    all_assets = get(f"{API}/assets")
    provenance = {
        "source": "Poly Haven (https://polyhaven.com)",
        "license_policy": "All Poly Haven assets are CC0 per "
                          "https://polyhaven.com/license; the assets API exposes "
                          "no per-asset license field, so CC0 is recorded at "
                          "library level plus per-asset page/author/date below.",
        "fetched_by": "tools/webgl/pilot/boulder_intake_fetch.py (REEF-06a-P1)",
        "assets": {},
    }
    for slug in SHORTLIST:
        ad = all_assets.get(slug)
        if ad is None:
            print(f"!! {slug}: not in assets API, skipping")
            continue
        files = get(f"{API}/files/{slug}")
        adir = os.path.join(out_root, slug)
        os.makedirs(os.path.join(adir, "textures"), exist_ok=True)
        # geometry package: gltf manifest + shared .bin
        g_entry = files["gltf"][RES]["gltf"]
        gltf_bytes = get(g_entry["url"], binary=True)
        gltf_path = os.path.join(adir, f"{slug}_{RES}.gltf")
        with open(gltf_path, "wb") as f:
            f.write(gltf_bytes)
        bin_url = f"{DL}/Models/gltf/{RES}/{slug}/{slug}.bin"
        bin_bytes = get(bin_url, binary=True)
        bin_path = os.path.join(adir, f"{slug}.bin")
        with open(bin_path, "wb") as f:
            f.write(bin_bytes)
        # textures the gltf itself references (diff/nor_gl/arm at this res)
        manifest = json.loads(gltf_bytes)
        tex_refs = []
        for img in manifest.get("images", []):
            uri = img.get("uri", "")
            tex_refs.append(uri)
            name = os.path.basename(uri)
            url = f"{DL}/Models/jpg/{RES}/{slug}/{name}"
            with open(os.path.join(adir, uri), "wb") as f:
                f.write(get(url, binary=True))
        # map availability summary from the files API
        maps = {}
        for map_name, by_res in files.items():
            if map_name in ("thumbnails", "gltf", "blend", "fbx", "usd", "usdz"):
                continue
            maps[map_name] = {res: sorted(fmts.keys()) for res, fmts in
                              sorted(by_res.items())}
        meta = {
            "slug": slug,
            "name": ad.get("name"),
            "page_url": f"https://polyhaven.com/a/{slug}",
            "authors": sorted(ad.get("authors", {}).keys()),
            "license": "CC0 (Poly Haven whole-library policy)",
            "date_published": ad.get("date_published"),
            "categories": ad.get("categories"),
            "tags": ad.get("tags"),
            "gltf_file": f"{slug}_{RES}.gltf",
            "gltf_md5_api": g_entry.get("md5"),
            "gltf_sha256": sha256(gltf_path),
            "bin_url": bin_url,
            "bin_sha256": sha256(bin_path),
            "textures_referenced": sorted(tex_refs),
            "maps_available": maps,
        }
        with open(os.path.join(adir, "meta.json"), "w") as f:
            json.dump(meta, f, indent=2, sort_keys=True)
        provenance["assets"][slug] = meta
        sizes = os.path.getsize(gltf_path) + os.path.getsize(bin_path)
        print(f"ok {slug}: gltf+bin {sizes/1e6:.1f}MB, "
              f"maps={sorted(maps.keys())}", flush=True)
    with open(prov_path, "w") as f:
        json.dump(provenance, f, indent=2, sort_keys=True)
    print(f"wrote {prov_path}", flush=True)


if __name__ == "__main__":
    main()
