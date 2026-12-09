"""Studio asset audit - every asset URL declared in main.js, fish.js, or reef.js must exist on disk.

WHY. The 2026-11-15 machine transfer left three species skins out of the shared
artifact bundle. The studio 404'd them and kept rendering: convict_tang,
achilles_tang and ornate_butterfly became solid black fish, and no gate failed
because every gate measured the baked sheets, not the studio's asset table.
The law: a declared asset that cannot be served is a missing asset, whether or
not the page notices.

Checks:
  * every absolute '/tools/...' or '/images/...' URL in main.js + fish.js + reef.js
    (skins, scenery, fish GLBs, fan cutout, rock_09, scallop);
  * every CORAL_SCANS `file:` path under assets/reef/coral/.

Usage: python tools/webgl/pilot/studio_asset_audit.py [--json]
Exit 0 = all present, 1 = missing.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
MAIN = os.path.join(ROOT, "tools", "webgl", "main.js")
FISH = os.path.join(ROOT, "tools", "webgl", "fish.js")
REEF = os.path.join(ROOT, "tools", "webgl", "reef.js")
CORAL = os.path.join(ROOT, "tools", "webgl", "assets", "reef", "coral")

# SPECIES / GLB / BAKE_GLB moved verbatim into fish.js (2026-11-25);
# CORAL_SCANS / FAN_FAR_CARD_URL / rock_09 / scallop moved into reef.js.
# Concatenate so all studio assets stay visible to this audit (fish_axis_probe.fleet precedent).
src = open(MAIN, encoding="utf8").read() + "\n" + open(FISH, encoding="utf8").read()
if os.path.isfile(REEF):
    src += "\n" + open(REEF, encoding="utf8").read()
urls = sorted(set(re.findall(r"'((?:/tools|/images)[^']+\.(?:png|glb|gltf|jpg))'", src)))
coral = sorted(set(re.findall(r"file:\s*'([^']+\.glb)'", src)))

checks = [(u, os.path.join(ROOT, u.lstrip("/"))) for u in urls]
checks += [(f, os.path.join(CORAL, f)) for f in coral]
missing = [(u, p) for u, p in checks if not os.path.isfile(p)]

if "--json" in sys.argv:
    print(json.dumps({"checked": len(checks),
                      "missing": [{"url": u, "path": p} for u, p in missing]},
                     indent=2))
else:
    print("studio asset audit: %d declared, %d missing" % (len(checks), len(missing)))
    for u, p in missing:
        print("  MISSING %s  (%s)" % (u, os.path.relpath(p, ROOT)))

sys.exit(1 if missing else 0)
