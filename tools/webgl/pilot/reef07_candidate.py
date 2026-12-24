#!/usr/bin/env python3
"""REEF-07 hero-boulder candidate test (probe-only, live studio).

Same-session A/B of the reef gates: baseline aggregates, then the candidate
GLB placed as a coral-cluster hero boulder (rock-class material treatment +
shared caustic field), then post aggregates + hero frame. Verdict data for
the DECISION-LOG; NOTHING is registered in production code.

usage: python3 reef07_candidate.py [asset.glb]   (default reef_head.glb)
-> /tmp/opencode/reef07-cand.{json,png}
"""
import json
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
from playwright.sync_api import sync_playwright

ASSET = sys.argv[1] if len(sys.argv) > 1 else '/tools/webgl/assets/reef/reef_head.glb'

URL = 'http://127.0.0.1:8092/tools/webgl/index.html'
args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--disable-gpu-sandbox"]

AGG = """
async () => {
  for (const p of ['reef_integration_probe.js', 'reef_silhouette_probe.js'])
    eval(await (await fetch('/tools/webgl/pilot/' + p)).text());
  const integ = await window.__reefIntegration();
  const sil = await window.__reefSilhouette({ orbits: 1, maxJoins: 500 });
  const pick = (o, ks) => Object.fromEntries(ks.filter(k => k in o).map(k => [k, o[k]]));
  return {
    integration_root: pick(integ, ['bodies', 'kinds', 'joins', 'bands', 'junction',
                                   'offGroundCount', 'baseGapMedian', 'baseGapMin',
                                   'objectsFused', 'unfusedCount', 'isolatedCount',
                                   'floatingCount', 'intersectingCount']),
    seam_root: sil.seam,
  };
}
"""

PLACE = """
async () => {
  const T = await import('three');
  const { GLTFLoader } = await import('/tools/webgl/vendor/GLTFLoader.js');
  const { tuneScanMaterial } = await import('/tools/webgl/coral.js');
  const { patchCausticField } = await import('/tools/webgl/water.js');
  const S = window.__scene;
  const gltf = await new Promise((res, rej) =>
    new GLTFLoader().load('/tools/webgl/assets/reef/reef_head.glb', res, undefined, rej));
  const o = gltf.scene;
  o.name = 'reefhead_cand_boulder';

  // hero scale: ~1.7u crown above sand, 0.8 buried (rocks sink ~1.0)
  const bb0 = new T.Box3().setFromObject(o);
  const sz = bb0.getSize(new T.Vector3());
  const scale = (1.7 + 0.8) / sz.y;
  o.scale.setScalar(scale);
  o.updateMatrixWorld(true);
  const hb = new T.Box3().setFromObject(o);
  const hx = (hb.max.x - hb.min.x) / 2, hz = (hb.max.z - hb.min.z) / 2;

  // neighbour AABBs (mid-reef band only)
  const nb = [];
  for (const g of [...(window.__rocks || []), ...(window.__corals || [])]) {
    const b = new T.Box3().setFromObject(g);
    if (!isFinite(b.min.x) || b.max.x - b.min.x > 60) continue;
    nb.push({ c: b.getCenter(new T.Vector3()), hx: (b.max.x - b.min.x) / 2,
              hz: (b.max.z - b.min.z) / 2 });
  }
  const gapsAt = (x, z) => nb.map(n => {
    const dx = Math.max(0, Math.abs(x - n.c.x) - hx - n.hx);
    const dz = Math.max(0, Math.abs(z - n.c.z) - hz - n.hz);
    return Math.hypot(dx, dz);
  }).sort((a, b) => a - b);

  // grid search mid reef: >=1 body fused (0.05-0.30), no sliver <0.05, rest clear
  let best = null;
  for (let x = -16; x <= 16; x += 0.5) for (let z = -22; z <= -6; z += 0.5) {
    const g = gapsAt(x, z);
    if (g[0] < 0.05) continue;
    const fused = g.filter(d => d <= 0.30).length;
    if (fused < 1 || g[fused] < 0.45) continue;
    const sc = { fused, minGap: g[0], score: fused * 10 - Math.abs(z + 14) };
    if (!best || sc.score > best.sc.score) best = { x, z, g: g.slice(0, 5), sc };
  }
  if (!best) return { err: 'no legal placement found' };

  o.position.set(best.x, -8.8 - (hb.min.y), best.z);  // base buried at -8.8
  o.rotation.y = 0.6;
  o.updateMatrixWorld(true);
  o.traverse(m => { if (m.isMesh) m.name = 'reefhead_cand_boulder'; });

  // rock-class treatment (mirrors main.js scan-rock pass): de-light tune,
  // PSYCHE cool tint, shared caustic light field
  const mats = new Set();
  o.traverse(m => { if (m.isMesh) (Array.isArray(m.material) ? m.material : [m.material]).forEach(x => mats.add(x)); });
  for (const m of mats) { tuneScanMaterial(m); m.color.setRGB(0.95, 1.05, 1.18); patchCausticField(m, window.__shared); m.needsUpdate = true; }
  o.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  S.add(o);
  const hb2 = new T.Box3().setFromObject(o);
  (window.__reefHeads || (window.__reefHeads = [])).push({
    x: best.x, z: best.z, r: Math.max(hx, hz), h: hb2.max.y + 8.0,
    baseY: -8.0, top: hb2.max.y });
  return { at: [best.x, best.z], scale: +scale.toFixed(3),
    gaps: best.g.map(v => Math.round(v * 100) / 100),
    bb: [hb2.min.toArray(), hb2.max.toArray()].map(a => a.map(v => Math.round(v * 100) / 100)),
    mats: mats.size };
}
"""

HERO = """
async () => {
  const T = await import('three');
  const o = window.__scene.getObjectByName('reefhead_cand_boulder');
  const bb = new T.Box3().setFromObject(o);
  const c = bb.getCenter(new T.Vector3());
  const C = window.__camera;
  C.position.set(c.x + 3.5, c.y + 1.6, c.z + 5.5);
  C.lookAt(c); C.updateMatrixWorld(true); C.matrixWorldInverse.copy(C.matrixWorld).invert();
  return c.toArray().map(v => Math.round(v * 10) / 10);
}
"""

PLACE = PLACE.replace("'/tools/webgl/assets/reef/reef_head.glb'", json.dumps(ASSET))

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/chromium', args=args)
    pg = br.new_page(viewport={'width': 1280, 'height': 720})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    strip_live_reload(pg, URL)
    pg.goto(URL, wait_until='load', timeout=120000)
    last, stable = -1, 0
    for _ in range(180):
        pg.wait_for_timeout(1000)
        c = pg.evaluate("window.__scene ? window.__scene.children.length : -1")
        if c >= 0 and c == last:
            if ++stable >= 3: break
        else:
            stable = 0
        last = c
    pg.wait_for_timeout(4000)
    print('baseline gates...', flush=True)
    base = pg.evaluate(AGG)
    print('placing candidate...', flush=True)
    placed = pg.evaluate(PLACE)
    print('placed:', placed, flush=True)
    if 'err' in placed:
        json.dump({'base': base, 'placed': placed, 'errors': errs},
                  open('/tmp/opencode/reef07-cand.json', 'w'), indent=1, default=str)
        raise SystemExit('placement failed')
    print('post gates...', flush=True)
    post = pg.evaluate(AGG)
    hero = pg.evaluate(HERO)
    pg.wait_for_timeout(1500)
    pg.screenshot(path='/tmp/opencode/reef07-hero-cand.png', timeout=120000)
    json.dump({'base': base, 'placed': placed, 'post': post, 'hero_at': hero,
               'errors': errs}, open('/tmp/opencode/reef07-cand.json', 'w'), indent=1, default=str)
    print('wrote /tmp/opencode/reef07-cand.json + reef07-hero-cand.png')
    br.close()
