"""Reports GLB texture/material stats for every downloaded model."""
import glob
import json
import struct

for g in sorted(glob.glob("tools/fish-3d/models/*.glb")):
    data = open(g, "rb").read()
    ln = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + ln])
    name = g.split("\\")[-1].replace(".glb", "")
    print("%-46s meshes=%2d tris=%-9s textures=%d mbtex=%s" % (
        name[:46], len(j.get("meshes", [])),
        sum(m.get("primitives", [{}])[0].get("indices", {}).get("count", 0) // 3 for m in j.get("meshes", [])),
        len(j.get("images", [])),
        "has" if j.get("extensions"))[:1],
    )
