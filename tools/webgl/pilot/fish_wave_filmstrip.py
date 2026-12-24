# fish_wave_filmstrip.py - FISH-MOVE-05 screen-space capture: one studio fish,
# 24 phases, both facings, close-up with scene isolation (film-driver law), for
# eye/GIF reading of body-wave and caudal-fin striation direction.
# Usage: python3 tools/webgl/pilot/fish_wave_filmstrip.py [species-id]
import base64, os, sys
from playwright.sync_api import sync_playwright
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

SHOTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shots")
URL = "http://127.0.0.1:8091/tools/webgl/"
ID = sys.argv[1] if len(sys.argv) > 1 else "yellow"

CAP = """
async (args) => {
  const [id, mirror] = args;
  window.pauseAll(true); window.__pauseSpawn = true;
  if (!window.__stripFish) {
    while (window.__fleet.length) { const f = window.__fleet.pop(); window.__scene.remove(f.mesh); }
    window.__spawnSchool(id, false);
    for (let w = 0; w < 200 && !window.__stripFish; w++) {
      await new Promise(r => setTimeout(r, 50)); window.__stripFish = window.__fleet[0];
    }
  }
  const fish = window.__stripFish;
  if (!fish) return 'no fish';
  fish.pos.set(0, 0.5, 20); fish.mesh.position.copy(fish.pos);
  fish.mesh.rotation.y = (mirror ? -1 : 1) * (Math.PI / 2 - 24 * Math.PI / 180);
  fish.dir = mirror ? -1 : 1; fish.vx = 0.001 * (mirror ? -1 : 1); fish.vy = 0;
  for (const ch of window.__scene.children) {     // scene isolation (film-driver law)
    if (ch === fish.mesh || ch.isLight || ch.isCamera) continue;
    if (ch.__wv === undefined) ch.__wv = ch.visible;
    ch.visible = false;
  }
  const C = window.__camera;
  const old = { p: C.position.clone(), fov: C.fov };
  // framing law: these GLBs are nose-up in local +Y (the film yaw brings them
  // broadside), so local y x world scale = body length and local x x scale =
  // fin span. Measured (frame_debug): raccoon yR 4.90 @ scale 0.272, yellow
  // 4.47 @ 0.330. Fit length to the 20 deg vertical with margin.
  let xR = 0, yR = 0, sc = 1;
  fish.mesh.updateMatrixWorld(true);
  fish.mesh.traverse(ch => {
    const p = ch.geometry?.attributes?.position;
    if (!p) return;
    const m = ch.matrixWorld.elements;
    sc = Math.hypot(m[0], m[1], m[2]);
    for (let i = 0; i < p.count; i++) {
      xR = Math.max(xR, Math.abs(p.getX(i)));
      yR = Math.max(yR, Math.abs(p.getY(i)));
    }
  });
  C.fov = 20;
  const tan = Math.tan(20 / 2 * Math.PI / 180), asp = 800 / 500;   // viewport ratio
  const d = Math.max((2 * yR * sc) / (2 * tan), (2 * xR * sc) / (2 * tan * asp)) * 1.15;
  C.position.set(0, 1.5, 20 + d); C.updateProjectionMatrix(); C.lookAt(0, 0.5, 20);
  const out = [];
  for (let i = 0; i < 24; i++) {
    fish.uniforms.uPhase.value = i / 24;
    window.__renderer.render(window.__scene, C);
    out.push(window.__renderer.domElement.toDataURL("image/png"));
  }
  C.position.copy(old.p); C.fov = old.fov; C.updateProjectionMatrix(); C.lookAt(0, -1.4, -8);
  for (const ch of window.__scene.children) if (ch.__wv !== undefined) ch.visible = ch.__wv;
  return out;
}
"""

args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
with sync_playwright() as p:
    try:
        b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=args)
    except Exception:
        b = p.chromium.launch(headless=True, args=args)
    pg = b.new_page(viewport={"width": 800, "height": 500})
    strip_live_reload(pg, URL)
    pg.goto(URL, wait_until="load", timeout=120_000)
    pg.wait_for_function("window.__scene && window.__renderer", timeout=180_000)
    pg.wait_for_timeout(8_000)
    for mirror, tag in ((False, "R"), (True, "L")):
        frames = pg.evaluate(CAP, [ID, mirror])
        if isinstance(frames, str):
            print(frames)
            break
        for i, d in enumerate(frames):
            open(os.path.join(SHOTS, f"C-wave2-{ID}-{tag}-f{i:02d}.png"), "wb").write(
                base64.b64decode(d.split(",", 1)[1]))
        print("captured", ID, tag, len(frames), "frames @24")
    b.close()
