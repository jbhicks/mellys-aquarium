# fish_wave_modelspace.py - FISH-MOVE-05 step 1: model-space wave probe.
# For every species the studio can load, take the REAL GLB vertex set + the
# REAL resolved uniforms (uFlip/uLen) from the live page, port the shader's
# body-wave maths (main.js L748-761) to CPU, sample 24 phases, and
# cross-correlate the peduncle->caudal and peduncle->tail-tip band series.
# Canonical law expects +5.9f (ped->caudal, dS=0.06+0.20 lag term) and ~+9f to
# the tail-tip band - always under half a cycle, so the SIGN is unambiguous.
# Head band is excluded: amp ramps from s=0.16, the head barely moves.
# Fin MEMBRANE vertices are excluded from the x-series (own 3.4x ripple law).
# Usage: python3 tools/webgl/pilot/fish_wave_modelspace.py [url]
import os, sys, json
from playwright.sync_api import sync_playwright
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8091/tools/webgl/"

PROBE = """
async (ids) => {
  const out = [];
  window.pauseAll(true);
  window.__pauseSpawn = true;                       // stop auto-refill fighting us
  while (window.__fleet.length) {
    const f = window.__fleet.pop(); window.__scene.remove(f.mesh);
  }
  const law = (px, py, pz, fin, s0, flip, len, ph) => {
    const s = flip ? 1 - s0 : s0;
    const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
    const amp = 0.26 * 1.0 * Math.pow(clamp((s - 0.16) / 0.84, 0, 1), 2.2) * len;
    const lag = 0.13 * Math.pow(clamp((s - 0.86) / 0.14, 0, 1), 1.4);
    let x = px + amp * Math.sin(6.2831853 * (ph - 0.80 * s - lag));
    let y = py + clamp((s - 0.88) / 0.12, 0, 1) * 0.02 * len
                * Math.sin(6.2831853 * (ph - 0.90 * s - lag * 0.6));
    return [x, y, s];
  };
  for (const id of ids) {
    if (window.__probeFish) {                       // free the pool between species
      window.__scene.remove(window.__probeFish.mesh);
      const k = window.__fleet.indexOf(window.__probeFish);
      if (k >= 0) window.__fleet.splice(k, 1);
      window.__probeFish = null;
    }
    const before = new Set(window.__fleet.map(f => f.mesh));
    window.__spawnSchool(id, false);
    let fish;
    for (let w = 0; w < 240 && !fish; w++) {   // wait for the mesh to load
      await new Promise(r => setTimeout(r, 50));
      fish = window.__fleet.filter(f => !before.has(f.mesh)).pop();
    }
    if (!fish) { out.push({ id, err: 'no spawn' }); continue; }
    window.__probeFish = fish;
    let geo = null, mat = fish.mesh;
    fish.mesh.traverse(ch => { if (ch.geometry?.attributes?.aFish) geo = ch.geometry; });
    if (!geo) { out.push({ id, err: 'no aFish attribute' }); continue; }
    const pos = geo.attributes.position.array, af = geo.attributes.aFish.array;
    const flip = !!fish.flip, len = fish.uniforms.uLen?.value ?? 1;
    const n = geo.attributes.position.count;
    const BANDS = { ped: [0.55, 0.70], caud: [0.84, 0.90], tip: [0.955, 1.0] };
    const idx = {};
    for (const k in BANDS) idx[k] = [];
    for (let i = 0; i < n; i++) {
      const fin = af[i * 2], s0 = af[i * 2 + 1];
      const s = flip ? 1 - s0 : s0;   // bands are in FLIP-CORRECTED body space (nose s=0)
      for (const k in BANDS)
        if (s >= BANDS[k][0] && s <= BANDS[k][1] && (k === 'tip' || fin < 0.5))
          idx[k].push(i);
    }
    const F = 24, ser = { ped: [], caud: [], tiy: [] };
    for (let f = 0; f < F; f++) {
      const ph = f / F;
      const acc = { ped: [0, 0], caud: [0, 0], tip: [0, 0] };
      for (const k in idx) for (const i of idx[k]) {
        const [x, y] = law(pos[i*3], pos[i*3+1], pos[i*3+2], af[i*2], af[i*2+1], flip, len, ph);
        acc[k][0] += x; acc[k][1] += y;
      }
      ser.ped.push(acc.ped[0] / idx.ped.length);
      ser.caud.push(acc.caud[0] / idx.caud.length);
      ser.tiy.push(acc.tip[1] / (idx.tip.length || 1));   // tail-tip Y: the y-law is the tail term
    }
    const xlag = (a, b) => {
      a = a.map(v => v - a.reduce((x, y) => x + y) / F); b = b.map(v => v - b.reduce((x, y) => x + y) / F);
      let best = 0, bv = -1e9;
      for (let k = 0; k < F; k++) {
        let d = 0; for (let i = 0; i < F; i++) d += a[(i - k + F) % F] * b[i];
        if (d > bv) { bv = d; best = k; }
      }
      const na = Math.hypot(...a), nb = Math.hypot(...b);
      return [best > F / 2 ? best - F : best, bv / (na * nb + 1e-9)];
    };
    const [l1, c1] = xlag(ser.ped, ser.caud);
    const [l2, c2] = idx.tip.length ? xlag(ser.ped, ser.tiy) : [null, null];
    out.push({ id, verts: { ...Object.fromEntries(Object.entries(idx).map(([k, v]) => [k, v.length])) },
               flip, len, ped_caud: [l1, +c1.toFixed(2)], ped_tipY: [l2, c2 && +c2.toFixed(2)] });
  }
  return out;
}
"""

SPECIES = ["yellow", "convict", "achilles", "humuhumu", "parrot", "moorish",
           "raccoon", "ornate", "saddle", "anthias", "puffer", "cleaner",
           "garibaldi_damselfish", "mandarin_fish", "queen_angelfish",
           "green_chromis", "hawaiian_sergeant", "pacific_blue_tang",
           "spotfin", "butterfly"]

args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
with sync_playwright() as p:
    try:
        b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=args)
    except Exception:
        b = p.chromium.launch(headless=True, args=args)
    pg = b.new_page(viewport={"width": 700, "height": 450})
    strip_live_reload(pg, URL)
    pg.goto(URL, wait_until="load", timeout=120_000)
    pg.wait_for_function("window.__scene && window.__fleet && window.__fleet.length > 0",
                          timeout=180_000)
    pg.wait_for_timeout(6_000)
    res = pg.evaluate(PROBE, SPECIES)
    b.close()

print(f"{'species':12} {'flip':5} {'len':5}  ped->caud x   ped->tipY x   bands        verdict")
for r in res:
    if "err" in r:
        print(f"{r['id']:12} SKIP {r['err']}"); continue
    l1, c1 = r["ped_caud"]; l2, c2 = r["ped_tipY"]
    ok = isinstance(l1, int) and l1 >= 3 and (l2 is None or l2 >= 5)
    v = "head->tail OK" if ok else "CHECK SIGN"
    print(f"{r['id']:12} {str(r['flip'])[:5]:5} {r['len']:5.1f}  {l1:+3d} ({c1:+.2f})   "
          f"{str(l2):>3} ({str(c2):>5})   {r['verts']}  {v}")
