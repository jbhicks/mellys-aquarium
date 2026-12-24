# reef03_fleet_swap_ab.py — REEF-03 hero-replacement FLEET-SWAP candidate batch.
# Places the three intaken CC0 scans (porites, montipora, Spongia coral_piece) under
# the EXACT production loader law (main.js loadCoralScans: normalizeCoral to family h,
# tuneScanMaterial pigment, patchCausticField, places with yaw/scale) IN-PAGE only —
# zero bytes changed. Evidence: wide A/B, per-family close-ups, grounding/min-y probe,
# base-band luminance probe (contact pool), porites height-vs-footprint fit probe.
# usage: python3 reef03_fleet_swap_ab.py   (needs serve.py :8091 + shot_server :8082)
import os, sys, time
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))  # repo root

# family defs copied from main.js CORAL_SCANS (cite lines 155-166 at promote time)
SWAPS = {
    'porites': dict(file='porites/Porites_compressa_divaricans_SI_CC0_150k.glb', h=1.1, stand=False,
                    worst=[-8.0, 29.0],
                    places=[[-3.0, -16.0, 2.0, 1.0], [23.0, -10.0, 0.7, 0.9], [-18.0, -2.0, 1.1, 0.85],
                            [16.0, 21.0, 2.6, 0.8], [-8.0, 29.0, 0.2, 0.7]]),
    'montipora': dict(file='montipora/Montipora_verrilli_auaensis_SI_CC0_150k.glb', h=1.5, stand=False,
                      worst=[-21.0, 22.0],
                      places=[[-15.0, -6.0, 0.8, 1.0], [14.0, 10.0, 2.1, 0.9], [-21.0, 22.0, 1.5, 0.8],
                              [7.0, -29.0, 0.4, 0.9], [26.0, -22.0, 2.8, 0.85]]),
    # coral_piece role split (batch 3 ruling): low-piece slots take the scan; the
    # front tube-bouquet showpiece at (12,3) keeps the CC-BY source mesh.
    'coral_piece': dict(file='coral_piece/Spongia_graminea_tampa_SI_CC0_150k.glb', h=1.9, stand=False,
                        worst=[-14.0, -9.0],
                        places=[[-14.0, -9.0, 1.0, 1.0], [-6.0, -24.0, 0.6, 0.8], [19.0, -8.0, 1.8, 0.85],
                                [-24.0, -28.0, 2.7, 0.9], [8.0, -24.0, 1.2, 0.8], [-2.0, 8.0, 2.1, 0.75],
                                [25.0, 4.0, 0.5, 0.7]]),
}

JS_SETUP = """
async () => {
  const T = await import('three');
  const { GLTFLoader } = await import('/tools/webgl/vendor/GLTFLoader.js');
  const { tuneScanMaterial } = await import('/tools/webgl/coral.js');
  const { patchCausticField } = await import('/tools/webgl/water.js');
  const shared = window.__shared;
  // EXACT copy of main.js normalizeCoral law (lines 172-202)
  function normalizeCoral(root, h, stand) {
    root.updateMatrixWorld(true);
    const inv = new T.Matrix4().copy(root.matrixWorld).invert();
    root.traverse((o) => {
      if (!o.isMesh) return;
      const m = new T.Matrix4().multiplyMatrices(inv, o.matrixWorld);
      o.geometry.applyMatrix4(m);
      o.position.set(0, 0, 0); o.quaternion.identity(); o.scale.set(1, 1, 1); o.updateMatrix();
    });
    root.position.set(0, 0, 0); root.quaternion.identity(); root.scale.set(1, 1, 1);
    root.updateMatrixWorld(true);
    if (stand) { const rot = new T.Matrix4().makeRotationX(-Math.PI / 2);
      root.traverse((o) => { if (o.isMesh) o.geometry.applyMatrix4(rot); }); }
    let box = new T.Box3().setFromObject(root);
    const size = box.getSize(new T.Vector3());
    const s = h / Math.max(size.y, 1e-6);
    const sc = new T.Matrix4().makeScale(s, s, s);
    root.traverse((o) => { if (o.isMesh) o.geometry.applyMatrix4(sc); });
    root.updateMatrixWorld(true);
    box = new T.Box3().setFromObject(root);
    const ctr = box.getCenter(new T.Vector3());
    const off = new T.Vector3(-ctr.x, -box.min.y, -ctr.z);
    root.traverse((o) => { if (o.isMesh) o.geometry.translate(off.x, off.y, off.z); });
    root.updateMatrixWorld(true);
  }
  window.pauseAll();
  const report = {};
  window.__swap = {};
  const defs = %s;
  for (const [fam, d] of Object.entries(defs)) {
    const gltf = await new Promise((res, rej) => new GLTFLoader().load(
      '/tools/webgl/assets/reef/coral/' + d.file, res, undefined, rej));
    const root = gltf.scene;
    normalizeCoral(root, d.h, d.stand);
    let tri = 0;
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true;
      tri += o.geometry.index ? o.geometry.index.count / 3 : o.geometry.attributes.position.count / 3;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) if (m) { tuneScanMaterial(m); patchCausticField(m, shared); }
    });
    const groups = [];
    report[fam] = { scanTris: tri, hidden: 0, placed: 0, grounding: [] };
    for (const [x, z, yaw, sc] of d.places) {
      const grp = (window.__corals || []).find(g =>
        Math.abs(g.position.x - x) < 0.05 && Math.abs(g.position.z - z) < 0.05);
      if (!grp) { report[fam].hidden++; continue; }
      grp.visible = false;
      const g = root.clone(true);
      g.position.set(x, -8.02, z); g.rotation.y = yaw; g.scale.setScalar(sc);
      window.__scene.add(g);
      groups.push(g);
      const bb = new T.Box3().setFromObject(g);
      report[fam].placed++;
      report[fam].grounding.push({ at: [x, z], minY: +bb.min.y.toFixed(3),
        h: +(bb.max.y - bb.min.y).toFixed(2), w: +(bb.max.x - bb.min.x).toFixed(2) });
    }
    window.__swap[fam] = groups;
    report[fam].hidden = d.places.length - report[fam].placed;
    // project the WORST-census slot base to screen for the contact-pool probe
    const gi = d.places.findIndex(([x, z]) => Math.abs(x - d.worst[0]) < 0.05 && Math.abs(z - d.worst[1]) < 0.05);
    if (gi >= 0 && groups[gi]) {
      const bb = new T.Box3().setFromObject(groups[gi]);
      const v = new T.Vector3((bb.min.x + bb.max.x) / 2, -8.0, (bb.min.z + bb.max.z) / 2);
      v.project(window.__camera);
      report[fam].proj = [Math.round((v.x + 1) / 2 * 1280), Math.round((1 - v.y) / 2 * 800)];
    }
  }
  return report;
}
"""


def shot(pg, name):
    pg.evaluate('(n) => window.grab(n)', name)
    p = os.path.join(REPO, 'tools/webgl/shots/%s.png' % name)
    for _ in range(30):
        if os.path.exists(p) and time.time() - os.path.getmtime(p) < 60:
            return p
        time.sleep(1)
    return None


def browser_phase():
    import json
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        pg = b.new_page(viewport={'width': 1280, 'height': 800})
        pg.set_default_timeout(240000)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        strip_live_reload(pg, 'http://127.0.0.1:8091/tools/webgl/')
        pg.goto('http://127.0.0.1:8091/tools/webgl/?tag=fleetswap', wait_until='load', timeout=60000)
        for _ in range(240):
            n = pg.evaluate('() => (window.__corals||[]).length')
            if n and n >= 68:
                break
            time.sleep(0.5)
        print('corals up:', pg.evaluate('() => (window.__corals||[]).length'))
        wide_ctl = shot(pg, 'REEF03_SWAP_CTL')
        rep = pg.evaluate(JS_SETUP % json.dumps(SWAPS))
        print(json.dumps(rep))
        wide_cand = shot(pg, 'REEF03_SWAP_CAND')
        # porites proportion probe at (-8,29): rebuild that one instance footprint-fit,
        # capped to <=1.15x the deployed height, second close-up
        porfit = pg.evaluate('''async () => {
          const T = await import('three');
          const { GLTFLoader } = await import('/tools/webgl/vendor/GLTFLoader.js');
          const { tuneScanMaterial } = await import('/tools/webgl/coral.js');
          const { patchCausticField } = await import('/tools/webgl/water.js');
          const gltf = await new Promise((res, rej) => new GLTFLoader().load(
            '/tools/webgl/assets/reef/coral/porites/Porites_compressa_divaricans_SI_CC0_150k.glb', res, undefined, rej));
          const grp = window.__swap.porites.find(g => Math.abs(g.position.x + 8) < 0.6 && Math.abs(g.position.z - 29) < 0.6);
          const dep = (window.__corals || []).find(g => Math.abs(g.position.x + 8) < 0.05 && Math.abs(g.position.z - 29) < 0.05 && !g.visible);
          const dbb = new T.Box3().setFromObject(dep);
          const ds = dbb.getSize(new T.Vector3());
          const root = gltf.scene;
          root.updateMatrixWorld(true);
          let cbb = new T.Box3().setFromObject(root);
          const cs = cbb.getSize(new T.Vector3());
          let s = Math.max(ds.x, ds.z) / Math.max(cs.x, cs.z);
          s = Math.min(s, (ds.y * 1.15) / cs.y);           // envelope cap: no new island
          root.scale.setScalar(s);
          cbb = new T.Box3().setFromObject(root);
          const cc = cbb.getCenter(new T.Vector3());
          root.position.set((dbb.min.x + dbb.max.x) / 2 - cc.x, dbb.min.y - cbb.min.y,
                            (dbb.min.z + dbb.max.z) / 2 - cc.z);
          root.traverse(o => {
            o.castShadow = true; o.receiveShadow = true;
            const mats = Array.isArray(o.material) ? o.material : [o.material];
            for (const m of mats) if (m) { tuneScanMaterial(m); patchCausticField(m, window.__shared); }
          });
          const gbb = new T.Box3().setFromObject(root);
          // remove the law-fit instance at this slot and add the capped-footprint fit
          const i = window.__swap.porites.indexOf(grp);
          window.__scene.remove(grp); window.__swap.porites.splice(i, 1);
          window.__scene.add(root); window.__swap.porites.push(root);
          return { deployed: ds.toArray().map(v => +v.toFixed(2)),
                   fitted: gbb.getSize(new T.Vector3()).toArray().map(v => +v.toFixed(2)) };
        }''')
        print('porites fit probe:', porfit)
        # per-family close-ups (camera moved to slot; swap law already live)
        for fam, (x, z) in {'porites': (-8, 29), 'montipora': (-21, 22), 'coral_piece': (-14, -9)}.items():
            pg.evaluate('''([x, z]) => {
              const cam = window.__camera;
              cam.position.set(x + 2.0, -7.2, z + 2.4);
              cam.lookAt(x, -7.6, z);
            }''', [x, z])
            time.sleep(0.6)
            print(fam, 'close shot', shot(pg, 'REEF03_SWAP_%s' % fam))
        print('pageerrors:', errs)
        rep['_err'] = errs
        rep['_porfit'] = porfit
        b.close()
    with open('/tmp/opencode/fleetswap_report.json', 'w') as f:
        json.dump(rep, f)


def probe_phase():
    import json
    import numpy as np
    from PIL import Image
    rep = json.load(open('/tmp/opencode/fleetswap_report.json'))
    wide_ctl = os.path.join(REPO, 'tools/webgl/shots/REEF03_SWAP_CTL.png')
    wide_cand = os.path.join(REPO, 'tools/webgl/shots/REEF03_SWAP_CAND.png')
    # contact-pool probe on the wide pair: crop a sand band below the projected slot
    A = np.asarray(Image.open(wide_ctl).convert('L')).astype(float)
    B = np.asarray(Image.open(wide_cand).convert('L')).astype(float)
    for fam, r in rep.items():
        if not isinstance(r, dict):
            continue
        p = r.get('proj')
        if not p:
            continue
        x, y = p
        box = (max(0, x - 70), max(0, min(A.shape[0] - 4, y)), min(A.shape[1], x + 70), min(A.shape[0], y + 34))
        ca, cb = A[box[1]:box[3], box[0]:box[2]], B[box[1]:box[3], box[0]:box[2]]
        print('%-12s base band mean %.1f -> %.1f, p05 %.1f -> %.1f (contact pool must not wash out)'
              % (fam, ca.mean(), cb.mean(), np.percentile(ca, 5), np.percentile(cb, 5)))
    m = Image.new('RGB', (A.shape[1], A.shape[0] * 2 + 8), (255, 255, 255))
    m.paste(Image.open(wide_ctl).convert('RGB'), (0, 0))
    m.paste(Image.open(wide_cand).convert('RGB'), (0, A.shape[0] + 8))
    m.save(os.path.join(REPO, 'tools/webgl/shots/REEF03_SWAP_ABwide.png'))
    print('wide montage written')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'probe':
        probe_phase()
    else:
        browser_phase()
