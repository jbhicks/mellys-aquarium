"""Searches Wikimedia Commons for isolated/aquarium shots of the three
bottom-dweller species, license-filtered for usable keying."""
import json
import urllib.parse
import urllib.request

QUERIES = [
    ("moray", "whitemouth moray OR Gymnothorax meleagris aquarium"),
    ("moray2", "Gymnothorax undulatus"),
    ("garden_eel", "spotted garden eel Heteroconger"),
    ("crab", "Grapsus grapsus isolated OR sally lightfoot crab aquarium"),
    ("crab2", "\"Grapsus tenuicrustatus\""),
]
ACCEPT = {"CC0", "CC BY", "CC BY-SA", "Public domain", "CC BY 2.0",
          "CC BY 3.0", "CC BY-SA 3.0", "CC BY 4.0", "CC BY-SA 4.0"}
UA = {"User-Agent": "roku-aquarium-fish-3d/1.0 (asset sourcing; contact jbhicks)"}
for label, q in QUERIES:
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json"
           "&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=400"
           "&generator=search&gsrsearch=" + urllib.parse.quote(q) +
           "&gsrnamespace=6&gsrlimit=12")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            data = json.load(r)
    except Exception as e:
        print(label, "FAILED", e)
        continue
    rows = []
    for p in (data.get("query", {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = (md.get("LicenseShortName", {}) or {}).get("value", "?")
        if lic not in ACCEPT:
            continue
        w, hh = ii.get("width", 0), ii.get("height", 0)
        if w < 640:
            continue
        rows.append((p["title"][:52], lic, "%dx%d" % (w, hh), ii.get("thumburl", "")))
    print("==", label)
    for t, lic, size, thumb in rows[:5]:
        print("  %-54s %-16s %s" % (t, lic, size))
        print("      ", thumb)
