#!/usr/bin/env python3
"""LIFE-01 garden eel film rig: 4 negatives for the creature sheet.

Not the swim rig: the eel is a fixed-base vertical body. Runtime contract
(source/main.brs updateCreature): f0=peek, f1/f2=extended sway pair (the gait
alternation), f3=retract AND hidden -> the shared frame, filmed EMPTY per the
ground-plate law (a hidden frame must not paint sand; burrow contact is a
separate substrate element). The bend IS the canonical spine wave (uPhase),
reoriented: mesh scaled and rotated ZYX (Ry then Rz) so the nose (+Z loft
convention) points up and the wave sways it laterally.

No pixel guessing: the four cells share ONE fixed film window (fixed base, no
sliding sprite), defined analytically - the burrow line is a fixed canvas row
and each pose's mesh height is solved by projecting the nose through the live
camera matrices (window.__camera). eel_sheet.py crops the window from the sidecar.

Run: system python3 (playwright); needs serve.py :8091 + shot server :8082.
Writes LIFE01-eel-f{0..3}.png + LIFE01-eel-calib.json (window law) to shots/.
"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import time

from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
URL = "http://127.0.0.1:8091/tools/webgl/index.html"
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SCALE = 0.3                    # eel world len 11.9 -> film span ~3.6u
WORLD_W, WORLD_H = 2.2, 6.4    # film window in FULL-scale eel world units
EMERGE = {'f0': 2.0, 'f1': 4.6, 'f2': 4.6, 'f3': None}   # nose above burrow, world u
PHASE = {'f0': 0.5, 'f1': 0.25, 'f2': 0.75, 'f3': 0.0}
POSES = ('f0', 'f1', 'f2', 'f3')

PROJECT = """(a) => {
    const V = window.__camera.matrixWorldInverse.elements;
    const P = window.__camera.projectionMatrix.elements;
    const mulv = (m, v) => [0,1,2,3].map(r =>
        m[r]*v[0] + m[4+r]*v[1] + m[8+r]*v[2] + m[12+r]*v[3]);
    let q = mulv(V, [a.x, a.y, a.z, 1]);
    q = mulv(P, q);
    const el = window.__renderer.domElement;
    return {x: (q[0]/q[3] + 1) / 2 * el.width, y: (1 - q[1]/q[3]) / 2 * el.height, w: q[3]};
}"""


def main():
    with sync_playwright() as p:
        launch_kwargs = {'headless': True, 'args': ARGS}
        if os.path.exists('/usr/bin/chromium'):
            launch_kwargs['executable_path'] = '/usr/bin/chromium'
        try:
            b = p.chromium.launch(**launch_kwargs)
        except Exception:
            launch_kwargs.pop('executable_path', None)
            try:
                b = p.chromium.launch(**launch_kwargs)
            except Exception:
                launch_kwargs['channel'] = 'chrome'
                b = p.chromium.launch(**launch_kwargs)
        pg = b.new_page(viewport={"width": 1600, "height": 900})
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:90]) if "Shader Error" in m.text else None)
        strip_live_reload(pg, URL)
        pg.goto(URL + "?bake=garden_eel&frames=1", wait_until="load", timeout=120000)
        t0 = time.time()
        while time.time() - t0 < 240:
            if pg.evaluate("() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)"):
                break
        time.sleep(2)
        pg.evaluate("""(s) => {
            const f = window.__fleet[0];
            window.pauseAll(true);
            window.setShotSize(700, 4000);
            // creature film law: the eel is the ONLY geometry - reef/backdrop/sand
            // objects fall inside this tall window and would bake into the sprite
            // (the swim rig's wide crop never touched them). Substrate contact is a
            // separate element per LIFE-01; cells must be pure fish + transparent.
            const has = (root, obj) => { for (let q = obj; q; q = q.parent) if (q === root) return true; return false; };
            for (const o of window.__scene.children)
                if (!o.isLight && !has(o, f.mesh)) o.visible = false;
            f.mesh.rotation.order = 'ZYX';
            f.mesh.rotation.set(0, Math.PI/2, Math.PI/2);   // nose +Z -> +Y (up)
            f.mesh.scale.setScalar(s);
            window.__nose = () => {   // true snout tip, world coords: the mesh
                const f = window.__fleet[0];   // origin is body CENTRE (node
                const g = f.mesh.geometry;      // offset), not the nose end
                g.computeBoundingBox();
                const bb = g.boundingBox;
                const v = new bb.max.constructor(0, 0, bb.max.z);
                f.mesh.updateWorldMatrix(true, false);
                v.applyMatrix4(f.mesh.matrixWorld);
                return {x: v.x, y: v.y, z: v.z};
            };
            window.__setEel = (meshY, phase, vis) => {
                // coral/reef populate asynchronously AFTER the boot-time pass:
                // re-hide every non-fish, non-light object before each render.
                for (const o of window.__scene.children) {
                    if (o.isLight) continue;
                    let onpath = false;
                    for (let q = f.mesh; q; q = q.parent) if (q === o) onpath = true;
                    o.visible = onpath;
                }
                f.mesh.visible = vis;
                f.mesh.position.y = meshY;
                window.setPhase(phase);
                window.__renderer && window.__composer.render();
            };
        }""", SCALE)
        time.sleep(1.0)
        n0 = pg.evaluate("() => window.__nose()")                    # snout tip now
        y_start = pg.evaluate("() => window.__fleet[0].mesh.position.y")
        a = pg.evaluate(PROJECT, n0)                                  # nose pixel
        c = pg.evaluate(PROJECT, {'x': n0['x'], 'y': n0['y'] + 1.0, 'z': n0['z']})
        ppu = a['y'] - c['y']                                          # px per FULL-scale world u
        burrow_py = a['y'] + (WORLD_H - 0.6) * SCALE * ppu            # 0.6u margin above nose-max
        calib = {'ppu': ppu, 'scale': SCALE, 'nose0': a, 'burrow_py': burrow_py,
                 'canvas': pg.evaluate("() => [window.__renderer.domElement.width, window.__renderer.domElement.height]"),
                 'window_px': [WORLD_W * SCALE * ppu, WORLD_H * SCALE * ppu],
                 'z': n0['z']}
        for tag in POSES:
            e = EMERGE[tag]
            if e is None:
                pg.evaluate("(a) => window.__setEel(a.y, a.ph, false)", {'y': 0.0, 'ph': 0.0})
            else:
                # world lift so the snout tip pixel lands e*SCALE*ppu above the burrow row
                nose_dy = (a['y'] - (burrow_py - e * SCALE * ppu)) / ppu
                pg.evaluate("(o) => window.__setEel(o.y, o.ph, true)",
                            {'y': y_start + nose_dy, 'ph': PHASE[tag]})
                calib['pose_world_y_' + tag] = y_start + nose_dy
            pg.evaluate("(t) => window.grab('LIFE01-eel-' + t)", tag)
            time.sleep(0.6)
        with open(os.path.join(ROOT, 'tools/webgl/shots/LIFE01-eel-calib.json'), 'w') as fp:
            json.dump(calib, fp, indent=1)
        print(json.dumps({'errors': errs, 'ppu': round(ppu, 2),
                          'canvas': calib['canvas'], 'window_px': [round(v) for v in calib['window_px']]}))
        b.close()


if __name__ == '__main__':
    main()
