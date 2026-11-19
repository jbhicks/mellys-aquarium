"""Re-render the whole fleet and rebuild its sheets (v0.24.1).

Renders every shipped species with the current light rig, rebuilds the swim
sheet and the turn sheet, and fixes the per-frame mirror on the `_r` sheets.

Usage:
  python tools/fish-3d/render_fleet.py [species ...]

Environment:
  FISH_RIG=scene   use the reef-matched light rig (default: studio)
  FISH_FRAMES=1    skip the turn sheets

Everything it writes is under images/fish/, so `git checkout -- images/fish`
puts the old art back.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from fish_cfg import SPECIES  # noqa: E402

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"

# the shipped fleet (the procedural bottom dwellers are not in the tank yet)
SHIPPED = [
    "yellow_tang", "convict_tang", "achilles_tang", "moorish_idol",
    "raccoon_butterfly", "ornate_butterfly", "humuhumu", "parrotfish",
    "stripebelly_puffer", "anthias", "saddle_wrasse", "cleaner_wrasse",
]

want = sys.argv[1:] or SHIPPED
frames = os.path.join(ROOT, "tools", "fish-3d", "build", "frames")
turns = os.path.join(ROOT, "tools", "fish-3d", "build", "turns")


def run(cmd, cwd=ROOT):
    print("  $ " + " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf8", errors="replace")
    if r.returncode != 0:
        print((r.stdout or "")[-1500:])
        print((r.stderr or "")[-1500:])
        raise SystemExit("FAILED: " + " ".join(str(c) for c in cmd))
    return r.stdout or ""


for sp in want:
    if sp not in SPECIES:
        print("skip unknown species", sp)
        continue
    print("=== %s ===" % sp, flush=True)
    run([BLENDER, "--background", "--python",
         os.path.join(HERE, "render_fish.py"), "--", sp, frames])
    run([sys.executable, os.path.join(HERE, "make_fish_sheet.py"), sp, frames])
    if not os.environ.get("FISH_FRAMES"):
        out = run([BLENDER, "--background", "--python",
                   os.path.join(HERE, "render_fish.py"), "--", sp, turns, "--turn"])
        run([sys.executable, os.path.join(HERE, "make_turn_sheet.py"), sp, turns])

print("=== fixing per-frame mirror order ===", flush=True)
run([sys.executable, os.path.join(HERE, "fix_sheet_order.py")])
print("FLEET RENDER DONE", flush=True)
