# psy_shots.py — baseline/candidate hero shots for the psychedelic color pass.
# Captures grab() frames + a JSON dump of every palette knob the pass touches.
# Usage: .venv/bin/python tools/webgl/pilot/psy_shots.py TAG [url]
import json, os, sys
from playwright.sync_api import sync_playwright
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "pre"
URL = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2].startswith("http") else "http://127.0.0.1:8091/tools/webgl/"
HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(os.path.dirname(HERE), "shots")
os.makedirs(SHOTS, exist_ok=True)

DUMP = """
() => {
  const hex = (v) => { try { return '#' + v.getHexString(); } catch (e) { return String(v); } };
  const out = {};
  const bd = window.__backdrop;
  if (bd && bd.material && bd.material.uniforms) {
    const u = bd.material.uniforms;
    out.backdrop = { top: hex(u.uTop.value), mid: hex(u.uMid.value), low: hex(u.uLow.value) };
  }
  out.fog = window.__scene.fog ? hex(window.__scene.fog.color) : null;
  out.scene = {};
  window.__scene.traverse(o => {
    if (!o.material) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (m.isMeshStandardMaterial && m.vertexColors) {
        out.scene[(o.name || o.type) + ':' + String(m.uuid || '').slice(0, 6)] = { color: hex(m.color), rough: m.roughness };
      }
    }
  });
  out.fish = (window.__fleet || []).slice(0, 3).map(f => ({
    species: f.species || f.id || '?',
    color: f.mesh && f.mesh.material && f.mesh.material.color ? hex(f.mesh.material.color) : null,
    emissive: f.mesh && f.mesh.material && f.mesh.material.emissiveIntensity,
  }));
  return out;
}
"""

GRAB = """
() => { const d = window.grab(); return d; }
"""

args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
with sync_playwright() as p:
    try:
        b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=args)
    except Exception:
        b = p.chromium.launch(headless=True, args=args)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    strip_live_reload(pg, URL)
    pg.goto(URL, wait_until="load", timeout=120_000)
    pg.wait_for_function("window.__scene && window.__fleet && window.__fleet.length > 0", timeout=180_000)
    pg.wait_for_timeout(10_000)  # textures + reef settle
    print("fish:", pg.evaluate("window.__fleet.length"))
    pg.evaluate("window.pauseAll(true)")
    pal = pg.evaluate(DUMP)
    with open(os.path.join(SHOTS, f"PSY-palette-{TAG}.json"), "w") as f:
        json.dump(pal, f, indent=1)
    print(json.dumps(pal, indent=1)[:600])
    for i in range(3):
        data = pg.evaluate(GRAB)
        raw = data.split(",", 1)[1]
        import base64
        with open(os.path.join(SHOTS, f"PSY-{TAG}-f{i}.png"), "wb") as f:
            f.write(base64.b64decode(raw))
        print(f"PSY-{TAG}-f{i}.png")
    b.close()
print("shots in", SHOTS)
