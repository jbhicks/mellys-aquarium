#!/usr/bin/env python3
"""LIFE-02 giant moray film rig: 4 negatives for the creature sheet.

Horizontal crevice-emergence law (the eel lane's template, axis rotated):
runtime contract (source/fish_behavior.brs spawnCreature/updateCreature):
f0=peek, f1/f2=extended sway pair (canonical spine wave, uPhase alternation),
f3=retract AND hidden -> filmed EMPTY per the ground-plate law (a hidden
frame must not paint substrate; the crevice rock is a separate REEF-07-class
substrate element). The rear enters shadow in the PD source, so the crevice
chord is the FIXED canvas column (fixed base, no sliding sprite) and the nose
extends from it; the tail never paints past the chord.

Anchors are projected, not guessed: snout tip via the geometry bbox through
matrixWorld (mesh origin is body CENTRE - the eel lesson), plus a tail-tip
read that fixes the on-screen nose direction (the _r facing law is decided
from measurement, not assumption).

Run: system python3 (playwright); needs serve.py :8091 + shot server :8082.
Writes LIFE02-moray-f{0..3}.png + LIFE02-moray-calib.json (window law) to shots/.
"""
import json
import os
import time

from playwright.sync_api import sync_playwright  # noqa: E402
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
URL = "http://127.0.0.1:8091/tools/webgl/index.html"
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SCALE = 0.3                    # canonical world len 11.9 -> film span ~3.6u
WORLD_L, WORLD_H = 9.0, 6.6    # film window in FULL-SCALE fish-length units
EMERGE = {'f0': 3.5, 'f1': 8.4, 'f2': 8.4, 'f3': None}   # nose past crease chord, full-scale u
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

SETUP = """(s) => {
    const f = window.__fleet[0];
    window.pauseAll(true);
    window.setShotSize(4000, 2600);
    // creature film law (LIFE-01): the moray is the ONLY geometry - reef/
    // backdrop/sand would bake into the sprite; substrate is a separate element.
    const has = (root, obj) => { for (let q = obj; q; q = q.parent) if (q === root) return true; return false; };
    for (const o of window.__scene.children)
        if (!o.isLight && !has(o, f.mesh)) o.visible = false;
    f.mesh.rotation.order = 'ZYX';
    f.mesh.rotation.set(0, Math.PI/2, 0);   // nose +Z (loft convention) -> +X
    f.mesh.scale.setScalar(s);
    window.__tip = (end) => {   // 'nose' | 'tail': true tip in world coords
        const f = window.__fleet[0];
        const g = f.mesh.geometry;
        g.computeBoundingBox();
        const bb = g.boundingBox;
        const v = new bb.max.constructor(0, 0, end === 'nose' ? bb.max.z : bb.min.z);
        f.mesh.updateWorldMatrix(true, false);
        v.applyMatrix4(f.mesh.matrixWorld);
        return {x: v.x, y: v.y, z: v.z};
    };
    window.__setMoray = (meshX, phase, vis) => {
        // coral/reef populate asynchronously AFTER the boot-time pass:
        // re-hide every non-fish, non-light object before each render.
        for (const o of window.__scene.children) {
            if (o.isLight) continue;
            let onpath = false;
            for (let q = f.mesh; q; q = q.parent) if (q === o) onpath = true;
            o.visible = onpath;
        }
        f.mesh.visible = vis;
        f.mesh.position.x = meshX;
        window.setPhase(phase);
        window.__renderer && window.__composer.render();
    };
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
        pg.goto(URL + "?bake=moray&frames=1", wait_until="load", timeout=120000)
        t0 = time.time()
        while time.time() - t0 < 240:
            if pg.evaluate("() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)"):
                break
        time.sleep(2)
        pg.evaluate(SETUP, SCALE)
        time.sleep(1.0)
        n0 = pg.evaluate("() => window.__tip('nose')")
        tl = pg.evaluate("() => window.__tip('tail')")
        x_start = pg.evaluate("() => window.__fleet[0].mesh.position.x")
        a = pg.evaluate(PROJECT, n0)
        t = pg.evaluate(PROJECT, tl)
        # px per FULL-SCALE fish-length unit (nose-to-tail span is 11.9 units)
        ppu = (a['x'] - t['x']) / 11.9
        dirx = 1 if ppu > 0 else -1                 # nose direction on screen (px/u)
        # crease sits (WORLD_L - 0.6)u behind the nose START (eel law, axis rotated)
        crease_px = a['x'] - dirx * (WORLD_L - 0.6) * abs(ppu)
        calib = {'ppu': ppu, 'scale': SCALE, 'nose0': a, 'crease_px': crease_px,
                 'nose_dir': dirx,
                 'canvas': pg.evaluate("() => [window.__renderer.domElement.width, window.__renderer.domElement.height]"),
                 'window_px': [WORLD_L * abs(ppu), WORLD_H * abs(ppu)],
                 'z': n0['z']}
        for tag in POSES:
            e = EMERGE[tag]
            if e is None:
                pg.evaluate("(o) => window.__setMoray(o.x, o.ph, false)", {'x': 0.0, 'ph': 0.0})
            else:
                # world shift so the snout-tip pixel lands e full-scale u from the crease
                target_px = crease_px + dirx * e * abs(ppu)
                nose_dx = (target_px - a['x']) * SCALE / ppu
                pg.evaluate("(o) => window.__setMoray(o.x, o.ph, true)",
                            {'x': x_start + nose_dx, 'ph': PHASE[tag]})
                calib['pose_world_x_' + tag] = x_start + nose_dx
            pg.evaluate("(t) => window.grab('LIFE02-moray-' + t)", tag)
            time.sleep(0.6)
        with open(os.path.join(ROOT, 'tools/webgl/shots/LIFE02-moray-calib.json'), 'w') as fp:
            json.dump(calib, fp, indent=1)
        print(json.dumps({'errors': errs, 'ppu': round(ppu, 2), 'nose_dir': dirx,
                          'canvas': calib['canvas'],
                          'window_px': [round(v) for v in calib['window_px']]}))
        b.close()


if __name__ == '__main__':
    main()
