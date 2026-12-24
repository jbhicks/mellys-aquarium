# reef03_tint_ab.py — REEF-03 promotion slice step 1: derive the per-family scan TINT from pixels.
# Three-frame isolation at one slot per family (everything frozen by pauseAll BEFORE the first
# frame): BG = both corals hidden, DEP = deployed instance only, BONE = CC0 scan only (law
# height-fit at the same slot). mask = (|DEP-BG|>40) AND (|BONE-BG|>40) -> exactly the pixels that
# are coral in BOTH frames (one-sided silhouette/sand pixels excluded). Tint multiplier =
# deployed median RGB / bone median RGB (channel-wise, clipped [0.25,4]) — a measurement, not taste.
# Then the tinted scan is re-shot; montage triple POSTed to the shot server. All pixel math runs
# in-page (canvas) so this runs on the playwright python. In-page only; zero bytes.
# usage: python3 reef03_tint_ab.py   (serve :8091 + shot server :8082)
import os, sys, json, time
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

PROBES = [
    dict(fam='porites', x=-8, z=29, file='porites/Porites_compressa_divaricans_SI_CC0_150k.glb'),
    dict(fam='montipora', x=-21, z=22, file='montipora/Montipora_verrilli_auaensis_SI_CC0_150k.glb'),
    dict(fam='coral_piece', x=-14, z=-9, file='coral_piece/Spongia_graminea_tampa_SI_CC0_150k.glb'),
]

JS = {
    # freeze the world, find the deployed instance, park any old candidate
    'setup': """([x, z]) => {
      window.pauseAll();
      const dep = (window.__corals || []).find(g =>
        Math.abs(g.position.x - x) < 0.05 && Math.abs(g.position.z - z) < 0.05);
      window.__tdep = dep;
      const cam = window.__camera;
      cam.position.set(x + 2.0, -7.2, z + 2.4); cam.lookAt(x, -7.6, z);
      if (window.__tcand) { window.__scene.remove(window.__tcand); window.__tcand = null; }
      if (dep) dep.visible = false;
      return !!dep;
    }""",
    'show_dep': "() => { window.__tdep.visible = true; }",
    'hide_dep': "() => { window.__tdep.visible = false; }",
    # place the bone scan (optionally tinted) at the slot, law height-fit to the deployed box
    'place': """async ([file, x, z, tint]) => {
      const T = await import('three');
      const { GLTFLoader } = await import('/tools/webgl/vendor/GLTFLoader.js');
      const { tuneScanMaterial } = await import('/tools/webgl/coral.js');
      const { patchCausticField } = await import('/tools/webgl/water.js');
      const gltf = await new Promise((res, rej) => new GLTFLoader().load(
        '/tools/webgl/assets/reef/coral/' + file, res, undefined, rej));
      const bb = new T.Box3().setFromObject(window.__tdep);
      const size = bb.getSize(new T.Vector3());
      const root = gltf.scene;
      root.updateMatrixWorld(true);
      let cbb = new T.Box3().setFromObject(root);
      const cs = cbb.getSize(new T.Vector3());
      const s = size.y / cs.y;
      root.scale.setScalar(s);
      cbb = new T.Box3().setFromObject(root);
      const cc = cbb.getCenter(new T.Vector3());
      root.position.set((bb.min.x + bb.max.x) / 2 - cc.x, bb.min.y - cbb.min.y,
                        (bb.min.z + bb.max.z) / 2 - cc.z);
      root.traverse(o => {
        if (!o.isMesh) return;
        o.castShadow = true; o.receiveShadow = true;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) if (m) {
          tuneScanMaterial(m); patchCausticField(m, window.__shared);
          if (tint) { m.color.r *= tint[0]; m.color.g *= tint[1]; m.color.b *= tint[2]; }
        }
      });
      if (window.__tcand) window.__scene.remove(window.__tcand);
      window.__scene.add(root);
      window.__tcand = root;
      return true;
    }""",
    # three-frame analysis: intersection silhouette mask + per-channel medians + tint
    'analyze': """async ([uBG, uA, uB]) => {
      const load = u => new Promise(res => { const im = new Image(); im.onload = () => res(im); im.src = u; });
      const [i0, ia, ib] = await Promise.all([load(uBG), load(uA), load(uB)]);
      const c = document.createElement('canvas'); c.width = ia.width; c.height = ia.height;
      const g = c.getContext('2d', { willReadFrequently: true });
      const grab = im => { g.clearRect(0, 0, c.width, c.height); g.drawImage(im, 0, 0);
        return g.getImageData(0, 0, c.width, c.height).data; };
      const d0 = grab(i0), da = grab(ia), db = grab(ib);
      const sa = [[], [], []], sb = [[], [], []];
      for (let i = 0; i < d0.length; i += 4) {
        let ea = 0, eb = 0;
        for (let ch = 0; ch < 3; ch++) {
          ea += Math.abs(da[i + ch] - d0[i + ch]);
          eb += Math.abs(db[i + ch] - d0[i + ch]);
        }
        if (ea <= 40 || eb <= 40) continue;   // coral in BOTH frames only
        for (let ch = 0; ch < 3; ch++) { sa[ch].push(da[i + ch]); sb[ch].push(db[i + ch]); }
      }
      const med = arr => { if (!arr.length) return 0; arr.sort((x, y) => x - y); return arr[arr.length >> 1]; };
      const mA = sa.map(med), mB = sb.map(med);
      const tint = mA.map((v, i) => Math.min(4, Math.max(0.25, v / Math.max(mB[i], 1))));
      return { deployed: mA, bone: mB, tint: tint.map(v => +v.toFixed(3)), mask_px: sa[0].length };
    }""",
    # triple montage, POSTed to the shot server
    'montage': """async (names) => {
      const load = u => new Promise(res => { const im = new Image(); im.onload = () => res(im); im.src = '/tools/webgl/shots/' + u; });
      const ims = await Promise.all(names.map(load));
      const cw = Math.min(...ims.map(i => i.width)), chh = Math.min(...ims.map(i => i.height));
      const x0 = Math.round(cw * 0.30), y0 = Math.round(chh * 0.35), w = Math.round(cw * 0.42), h = Math.round(chh * 0.60);
      const c = document.createElement('canvas'); c.width = w * 3 + 20; c.height = h;
      const g = c.getContext('2d');
      g.fillStyle = '#f0f0f5'; g.fillRect(0, 0, c.width, c.height);
      ims.forEach((im, i) => g.drawImage(im, x0, y0, w, h, i * (w + 10), 0, w, h));
      const blob = await new Promise(res => c.toBlob(res, 'image/png'));
      const u8 = new Uint8Array(await blob.arrayBuffer());
      let bin = ''; for (let k = 0; k < u8.length; k += 8192) bin += String.fromCharCode.apply(null, u8.subarray(k, k + 8192));
      const name = 'REEF03_tinttrip_' + names[0].split('/').pop().replace('TINTDEP_', '').replace('.png', '');
      return await (await fetch('http://127.0.0.1:8082/shot?name=' + name,
        { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
    }""",
}


def shot(pg, name):
    pg.evaluate('(n) => window.grab(n)', name)
    p = os.path.join(REPO, 'tools/webgl/shots/%s.png' % name)
    for _ in range(40):
        if os.path.exists(p) and time.time() - os.path.getmtime(p) < 60:
            return p
        time.sleep(1)
    return None


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        pg = b.new_page(viewport={'width': 1280, 'height': 800})
        pg.set_default_timeout(240000)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        strip_live_reload(pg, 'http://127.0.0.1:8091/tools/webgl/')
        pg.goto('http://127.0.0.1:8091/tools/webgl/?tag=tintderive', wait_until='load', timeout=60000)
        for _ in range(240):
            if pg.evaluate('() => (window.__corals||[]).length') >= 68:
                break
            time.sleep(0.5)
        # scans load per-family async — wait until ALL probe slots exist before hiding anything
        for pr in PROBES:
            for _ in range(240):
                if pg.evaluate('''([x, z]) => (window.__corals || []).some(g =>
                  Math.abs(g.position.x - x) < 0.05 && Math.abs(g.position.z - z) < 0.05)''',
                               [pr['x'], pr['z']]):
                    break
                time.sleep(0.5)
        out = {}
        for pr in PROBES:
            if not pg.evaluate(JS['setup'], [pr['x'], pr['z']]):
                print('MISS slot', pr['fam'])
                continue
            time.sleep(0.6)
            shot(pg, 'TINTBG_%s' % pr['fam'])
            pg.evaluate(JS['show_dep'])
            time.sleep(0.6)
            shot(pg, 'TINTDEP_%s' % pr['fam'])
            pg.evaluate(JS['hide_dep'])
            pg.evaluate(JS['place'], [pr['file'], pr['x'], pr['z'], None])
            time.sleep(0.6)
            shot(pg, 'TINTBONE_%s' % pr['fam'])
            r = pg.evaluate(JS['analyze'], ['/tools/webgl/shots/TINTBG_%s.png' % pr['fam'],
                                             '/tools/webgl/shots/TINTDEP_%s.png' % pr['fam'],
                                             '/tools/webgl/shots/TINTBONE_%s.png' % pr['fam']])
            print(pr['fam'], json.dumps(r))
            if r['mask_px'] < 500:
                print('WARN %s: tiny intersection mask %d' % (pr['fam'], r['mask_px']))
                continue
            out[pr['fam']] = r
            pg.evaluate(JS['place'], [pr['file'], pr['x'], pr['z'], r['tint']])
            time.sleep(0.6)
            shot(pg, 'TINTFIX_%s' % pr['fam'])
            st = pg.evaluate(JS['montage'], ['TINTDEP_%s.png' % pr['fam'],
                                              'TINTBONE_%s.png' % pr['fam'],
                                              'TINTFIX_%s.png' % pr['fam']])
            print('montage', pr['fam'], st)
        with open('/tmp/opencode/tint_derived.json', 'w') as f:
            json.dump(out, f)
        print('pageerrors:', errs)
        b.close()
    print('wrote /tmp/opencode/tint_derived.json')


if __name__ == '__main__':
    sys.exit(main())
