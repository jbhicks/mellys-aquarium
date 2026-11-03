"""Searches Sketchfab for downloadable CC0/CC-BY sculpts of the tank species.

Usage: python tools/fish-3d/find_species.py
Prints a candidate table (top hits per species, license-filtered).
"""
import json
import urllib.parse
import urllib.request

SPECIES = [
    ("convict tang", 'Acanthurus triostegus OR convict surgeonfish tang'),
    ("achilles tang", 'Acanthurus achilles'),
    ("anthias", 'anthias OR pseudanthias fish'),
    ("moorish idol", 'moorish idol OR Zanclus'),
    ("humuhumu", 'Rhinecanthus aculeatus OR picasso triggerfish OR humuhumu'),
    ("raccoon butterfly", 'Chaetodon lunula OR raccoon butterflyfish'),
    ("ornate butterfly", 'Chaetodon ornatissimus OR ornate butterflyfish'),
    ("saddle wrasse", 'Thalassoma duperrey OR wrasse fish'),
    ("parrotfish", 'parrotfish OR Scarus'),
    ("stripebelly puffer", 'Arothron hispidus OR whitestripe puffer OR puffer fish'),
    ("cleaner wrasse", 'Labroides OR cleaner wrasse'),
]

ACCEPT = {"CC0", "CC Attribution", "CC Attribution-ShareAlike"}

for label, query in SPECIES:
    url = ("https://api.sketchfab.com/v3/search?type=models&q=" +
           urllib.parse.quote(query) + "&downloadable=true&count=12")
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
    except Exception as e:
        print(label, "SEARCH FAILED", e)
        continue
    rows = []
    for m in data.get("results", []):
        lic = (m.get("license") or {}).get("label")
        if lic not in ACCEPT:
            continue
        rows.append({
            "name": m["name"][:44],
            "user": m["user"]["username"][:16],
            "license": lic,
            "tris": m.get("faceCount", 0),
            "uid": m["uid"],
        })
    print("==", label)
    for r in rows[:6]:
        print("  %-46s %-17s %-24s tris=%-7d %s" % (
            r["name"], r["user"], r["license"], r["tris"], r["uid"]))
    if not rows:
        print("  (no CC-blessed candidates)")
