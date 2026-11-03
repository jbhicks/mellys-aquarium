"""Second-pass Sketchfab sweep: generic reef-fish terms, all locences,
marking license so permissive hits stand out."""
import json
import urllib.parse
import urllib.request

QUERIES = [
    "tropical fish",
    "triggerfish",
    "butterflyfish",
    "surgeonfish",
    "wrasse",
    "parrotfish",
    "puffer fish",
    "angel fish",
    "reef fish",
    "anthias",
]
permissive = {"CC0", "CC Attribution", "CC Attribution-ShareAlike"}
for q in QUERIES:
    url = ("https://api.sketchfab.com/v3/search?type=models&q=" +
           urllib.parse.quote(q) + "&downloadable=true&count=12")
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
    except Exception as e:
        print(q, "SEARCH FAILED", e)
        continue
    rows = [(m["name"][:42], m["user"]["username"][:15],
             (m.get("license") or {}).get("label"), m.get("faceCount", 0), m["uid"])
            for m in data.get("results", [])
            if (m.get("license") or {}).get("label") in permissive]
    if rows:
        print("== %s: %d hits" % (q, len(rows)))
        for name, user, lic, tris, uid in rows[:6]:
            print("   %-44s %-16s %-25s tris=%-7d %s" % (name, user, lic, tris, uid))
    else:
        print("== %s: none" % q)
