#!/usr/bin/env python3
"""fin_flutter_witness.py — FISH-ART-02 studio fin-flutter A/B witness.

The BOARD wants proof that the fin ripple (fish-shader.js `if (fin > 0.5)`) is
actually ALIVE in the studio and only touches fins: freeze the swim phase,
render fin=ON, then zero ONLY the aFish.x channel of the live geometry (the
`fin` scalar — s/aFish.y, uAmp, uSpd, uPhase, lights and camera stay 100%
identical) and re-render the exact same phases. Every differing pixel is then
fin ripple + ray tint, by construction.

Subjects:
  * anthias       — live fleet member; non-black membrane + ray tint expected.
  * achilles_t04  — candidate GLB routed in via Playwright intercept of
                    **/achilles_tang*.glb (the BAKE_GLB fetch); dark fin web
                    must stay black while the rim/crescent ripple.

Two interpreters, one command (same pattern as pilot/reef06c_bake.py):
system python3 has Playwright, the aquarium venv has PIL+numpy. This script
captures with Playwright, then re-runs itself under the venv with --compose
to measure and draw the evidence.

usage:  python3 tools/webgl/pilot/fin_flutter_witness.py
raw frames + metrics -> /tmp/opencode/fin-witness/
evidence            -> tools/webgl/shots/FISHART02/  (git-ignored)
"""
import base64
import json
import os
import signal
import socket
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import time
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TMP = os.path.join(tempfile.gettempdir(), 'fin-witness')
SHOTS = os.path.join(REPO, 'tools', 'webgl', 'shots', 'FISHART02')
VENV_PY = '/home/josh/mellys-aquarium/.venv/bin/python'
_local_t04 = os.path.join(REPO, 'tools', 'fish-3d', 'build', 'gltf', 'achilles_tang_t04.glb')
T04_GLB = _local_t04 if os.path.exists(_local_t04) else '/tmp/opencode/achilles-t04/achilles_tang_t04.glb'
PHASES = [0.0, 0.25, 0.50, 0.75]
PREF = {'anthias': 'anthias', 'achilles_t04': 'achilles'}   # label -> bake id
AMP, SPD = 0.615, 2.6                                        # film swim amp, dash speed
W, H = 1920, 1080                                            # bake renderer size (main.js L496)

# ---------------------------------------------------------------- capture side
JS_SETUP = """
(cfg) => {
  const f = window.__fleet[0];
  let mesh = null, geo = null;
  f.mesh.traverse(o => { if (!mesh && o.geometry && o.geometry.attributes
                              && o.geometry.attributes.aFish) { mesh = o; geo = o.geometry; } });
  if (!mesh) return { err: 'no aFish attribute on the bake fish mesh' };
  const af = geo.attributes.aFish;
  f.uniforms.uAmp.value = cfg.amp;
  f.uniforms.uSpd.value = cfg.spd;
  window.pauseAll(true);
  const keep = new Set();
  for (let p = f.mesh; p; p = p.parent) keep.add(p);
  f.mesh.traverse(c => keep.add(c));
  window.__scene.traverse(o => {
    if (!keep.has(o) && !o.isLight && !o.isScene) o.visible = false;
  });
  if (window.__scene.background) window.__scene.background = null;
  window.__renderer.setClearColor(0x000000, 0);
  let finVerts = 0;
  for (let i = 0; i < af.count; i++) if (af.array[i * 2] > 0.5) finVerts++;
  window.__fw = { f, mesh, geo, af, keep, flip: (f.spec && f.spec.flip) ? 1 : 0 };
  return { verts: af.count, finVerts,
           uAmp: f.uniforms.uAmp.value, uSpd: f.uniforms.uSpd.value,
           uLen: +f.uniforms.uLen.value.toFixed(3),
           uBob: f.uniforms.uBob ? +f.uniforms.uBob.value.toFixed(4) : null,
           species: window.__dbg.species, len: window.__dbg.len, hasMap: window.__dbg.hasMap };
}
"""

JS_CAPTURE = """
(ph) => {
  const fw = window.__fw;
  if (fw && fw.keep) {
    window.__scene.traverse(o => {
      if (!fw.keep.has(o) && !o.isLight && !o.isScene) o.visible = false;
    });
  }
  window.setPhase(ph, 0);                       // freezes uPhase + synchronous composer.render()
  return window.grab();                         // transparent PNG data URL
}
"""

# Project every fin vertex (fin > 0.5) to screen pixels, running the SAME body
# wave the shader runs (main.js header formulas, sans the fin ripple) so the
# mask sits where the membrane actually is at this phase. Stamped into a half
# resolution mask with a 16 px (full-res) radius; b64 returned.
JS_FINMASK = """
(ph) => {
  const fw = window.__fw, f = fw.f, msh = fw.mesh, u = f.uniforms;
  const pos = fw.geo.attributes.position.array, af = fw.af.array, nVerts = fw.af.count;
  const idx = fw.geo.index ? fw.geo.index.array : null;
  const V = msh.position.constructor;
  const cam = window.__camera;
  msh.updateWorldMatrix(true, false);
  cam.updateMatrixWorld();
  cam.updateProjectionMatrix();
  const uLen = u.uLen.value, uAmp = u.uAmp.value,
        uBob = u.uBob ? u.uBob.value : 0.026, ph2 = ph % 1.0, flip = fw.flip;
  const HW = __HW__, HH = __HH__, R = __R__;   // half-res mask, stamp radius
  const m = new Uint8Array(HW * HH);
  const v = new V(0, 0, 0);
  const proj = (i) => {
    let s = af[i * 2 + 1];
    if (flip) s = 1.0 - s;
    const amp = 0.26 * uAmp * Math.pow(Math.max(0.0, Math.min(1.0, (s - 0.16) / 0.84)), 2.2) * uLen;
    const lag = 0.13 * Math.pow(Math.max(0.0, Math.min(1.0, (s - 0.86) / 0.14)), 1.4);
    const tail = Math.max(0.0, Math.min(1.0, (s - 0.88) / 0.12)) * 0.02 * uLen;
    let x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
    x += amp * Math.sin(6.2831853 * (ph2 - 0.80 * s - lag));
    y += tail * Math.sin(6.2831853 * (ph2 - 0.90 * s - lag * 0.6))
       + uBob * uLen * Math.sin(6.2831853 * ph2);
    const thp = (2.1 * Math.PI / 180) * Math.sin(6.2831853 * (ph2 + 0.12));
    const thy = (4.0 * Math.PI / 180) * Math.sin(6.2831853 * ph2);
    const cp = Math.cos(thp), sp = Math.sin(thp);
    const y2 = y * cp - z * sp, z2 = y * sp + z * cp;
    const cy = Math.cos(thy), sy = Math.sin(thy);
    const x3 = x * cy + z2 * sy, z3 = -x * sy + z2 * cy;
    v.set(x3, y2, z3).applyMatrix4(msh.matrixWorld)
     .applyMatrix4(cam.matrixWorldInverse).applyMatrix4(cam.projectionMatrix);
    if (v.z < -1 || v.z > 1) return null;
    return [Math.round((v.x * 0.5 + 0.5) * HW), Math.round((1.0 - (v.y * 0.5 + 0.5)) * HH)];
  };
  const stamp = (px, py) => {
    for (let dy = -R; dy <= R; dy++) {
      const yy = py + dy; if (yy < 0 || yy >= HH) continue;
      for (let dx = -R; dx <= R; dx++) {
        const xx = px + dx; if (xx < 0 || xx >= HW) continue;
        m[yy * HW + xx] = 1;
      }
    }
  };
  // Rasterize every triangle that touches a fin vertex (covers the exact Shader interpolated fin-triangle surface)
  const nTris = idx ? idx.length / 3 : nVerts / 3;
  for (let t = 0; t < nTris; t++) {
    const i0 = idx ? idx[t * 3] : t * 3, i1 = idx ? idx[t * 3 + 1] : t * 3 + 1, i2 = idx ? idx[t * 3 + 2] : t * 3 + 2;
    if (af[i0 * 2] <= 0.5 && af[i1 * 2] <= 0.5 && af[i2 * 2] <= 0.5) continue;
    const p0 = proj(i0), p1 = proj(i1), p2 = proj(i2);
    if (!p0 || !p1 || !p2) continue;
    for (const [a, b] of [[p0, p1], [p1, p2], [p2, p0]]) {
      const steps = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 4));
      for (let k = 0; k <= steps; k++) {
        const u = k / steps;
        stamp(Math.round(a[0] + (b[0] - a[0]) * u), Math.round(a[1] + (b[1] - a[1]) * u));
      }
    }
    const x0 = Math.max(0, Math.min(p0[0], p1[0], p2[0])), x1 = Math.min(HW - 1, Math.max(p0[0], p1[0], p2[0]));
    const y0 = Math.max(0, Math.min(p0[1], p1[1], p2[1])), y1 = Math.min(HH - 1, Math.max(p0[1], p1[1], p2[1]));
    const area = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]);
    if (Math.abs(area) >= 1) {
      for (let py = y0; py <= y1; py++) {
        for (let px = x0; px <= x1; px++) {
          const w0 = ((p1[0] - px) * (p2[1] - py) - (p1[1] - py) * (p2[0] - px)) / area;
          const w1 = ((p2[0] - px) * (p0[1] - py) - (p2[1] - py) * (p0[0] - px)) / area;
          const w2 = 1 - w0 - w1;
          if (w0 >= -0.05 && w1 >= -0.05 && w2 >= -0.05) stamp(px, py);
        }
      }
    }
  }
  let bin = '';
  for (let i = 0; i < m.length; i += 8192)
    bin += String.fromCharCode.apply(null, m.subarray(i, i + 8192));
  return btoa(bin);
}
""".replace('__HW__', str(W // 2)).replace('__HH__', str(H // 2)).replace('__R__', '8')

JS_ZERO = """
() => {
  const af = window.__fw.af;
  for (let i = 0; i < af.count; i++) af.array[i * 2] = 0;   // fin scalar only; s untouched
  af.needsUpdate = true;
  let finVerts = 0;
  for (let i = 0; i < af.count; i++) if (af.array[i * 2] > 0.5) finVerts++;
  return { remainingFinVerts: finVerts, uAmp: window.__fw.f.uniforms.uAmp.value,
           uSpd: window.__fw.f.uniforms.uSpd.value };
}
"""


def free_port(start=8141):
    for p in range(start, start + 40):
        with socket.socket() as s:
            try:
                s.bind(('127.0.0.1', p))
                return p
            except OSError:
                continue
    raise SystemExit('no free port near %d' % start)


def wait_server(url, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise SystemExit('serve.py never answered at ' + url)


def capture():
    os.makedirs(TMP, exist_ok=True)
    port = free_port()
    serve_log = open(os.path.join(TMP, 'serve.log'), 'wb')
    pop_kwargs = {}
    if os.name != 'nt':
        pop_kwargs['preexec_fn'] = os.setsid
    srv = subprocess.Popen([sys.executable, os.path.join(REPO, 'tools', 'webgl', 'serve.py'),
                            str(port)], cwd=REPO, stdout=serve_log, stderr=subprocess.STDOUT,
                           **pop_kwargs)
    try:
        wait_server('http://127.0.0.1:%d/tools/webgl/index.html' % port)
        from playwright.sync_api import sync_playwright
        launch = dict(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage',
                            '--use-gl=angle', '--use-angle=swiftshader',
                            '--enable-unsafe-swiftshader'])
        metas = {}
        with sync_playwright() as p:
            launch['executable_path'] = '/usr/bin/chromium'
            b = p.chromium.launch(**launch)
            try:
                for label, bake in PREF.items():
                    d = os.path.join(TMP, label)
                    os.makedirs(d, exist_ok=True)
                    errs = []
                    pg = b.new_page(viewport={'width': 1600, 'height': 900})
                    pg.on('console', lambda m, e=errs: e.append('console:' + m.type + ':' + m.text[:200])
                          if m.type == 'error' and 'favicon' not in (m.text + str(m.location.get('url', '')))
                          and 'Failed to load resource' not in m.text else None)
                    pg.route('**/favicon.ico', lambda route: route.fulfill(status=204, body=b''))
                    pg.on('pageerror', lambda ex, e=errs: e.append('pageerror:' + str(ex)[:300]))
                    if bake == 'achilles':
                        body = open(T04_GLB, 'rb').read()
                        pg.route('**/achilles_tang*.glb',
                                lambda route: route.fulfill(status=200, body=body,
                                                            content_type='model/gltf-binary'))
                    url = ('http://127.0.0.1:%d/tools/webgl/index.html?bake=%s&frames=1'
                           % (port, bake))
                    t0 = time.time()
                    strip_live_reload(pg, url)
                    pg.goto(url, wait_until='load', timeout=120_000)
                    deadline = time.time() + 240.0
                    while time.time() < deadline:
                        if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)'):
                            break
                        time.sleep(1.0)
                    else:
                        raise SystemExit(label + ': fish page never booted')
                    pg.evaluate('() => window.pauseAll(true)')
                    meta = pg.evaluate(JS_SETUP, {'amp': AMP, 'spd': SPD})
                    if meta.get('err'):
                        raise SystemExit(label + ': ' + meta['err'])
                    print('[%s] loaded in %.1fs  verts=%d finVerts=%d uAmp=%.3f uSpd=%.2f'
                          % (label, time.time() - t0, meta['verts'], meta['finVerts'],
                             meta['uAmp'], meta['uSpd']))
                    if meta['finVerts'] < 500:
                        raise SystemExit(label + ': too few fin vertices (%r) — wrong GLB?'
                                         % meta['finVerts'])
                    for k, ph in enumerate(PHASES):
                        png = pg.evaluate(JS_CAPTURE, ph)
                        open(os.path.join(d, 'ON_f%d.png' % k), 'wb').write(
                            base64.b64decode(png.split(',', 1)[1]))
                        open(os.path.join(d, 'finmask_f%d.b64' % k), 'w').write(
                            pg.evaluate(JS_FINMASK, ph))
                        print('[%s] ON  f%d @phase %.2f captured' % (label, k, ph))
                    zero = pg.evaluate(JS_ZERO)
                    if zero['remainingFinVerts'] != 0 or zero['uAmp'] != AMP or zero['uSpd'] != SPD:
                        raise SystemExit(label + ': zeroing not clean: %r' % zero)
                    meta['zeroing'] = zero
                    for k, ph in enumerate(PHASES):
                        png = pg.evaluate(JS_CAPTURE, ph)
                        open(os.path.join(d, 'OFF_f%d.png' % k), 'wb').write(
                            base64.b64decode(png.split(',', 1)[1]))
                        print('[%s] OFF f%d @phase %.2f captured (aFish.x == 0)' % (label, k, ph))
                    meta['consoleErrors'] = list(errs)
                    metas[label] = meta
                    pg.close()
            finally:
                b.close()
        json.dump(metas, open(os.path.join(TMP, 'capture_meta.json'), 'w'), indent=1)
        bad = {k: m['consoleErrors'] for k, m in metas.items() if m['consoleErrors']}
        if bad:
            print('CONSOLE/PAGE ERRORS:', json.dumps(bad, indent=1))
            return 1
        print('capture clean: 0 console/page errors')
        return 0
    finally:
        try:
            if os.name != 'nt':
                os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
            else:
                srv.terminate()
            srv.wait(timeout=5)
        except Exception:
            try:
                if os.name != 'nt':
                    os.killpg(os.getpgid(srv.pid), signal.SIGKILL)
                else:
                    srv.kill()
            except Exception:
                pass
        serve_log.close()


# ---------------------------------------------------------------- compose side
def compose():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    # Hand-patched, not swept: this was the sweep's one "needs a human look" site. The old fallback
    # collapsed three sizes into one at 0.19 em spaces; the resolver keeps the sizes and raises if
    # nothing legible is installed, because an unreadable witness image is not evidence.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import panel_font
    f_big = panel_font.load(panel_font.MONO, 22, "flutter mono")
    f_sm = panel_font.load(panel_font.MONO, 15, "flutter mono")
    f_tiny = panel_font.load(panel_font.MONO, 13, "flutter mono")

    def dilate(mask, size):
        return np.asarray(Image.fromarray(mask.astype(np.uint8) * 255)
                          .filter(ImageFilter.MaxFilter(size))) > 64

    def erode(mask, size):
        return np.asarray(Image.fromarray(mask.astype(np.uint8) * 255)
                          .filter(ImageFilter.MinFilter(size))) > 64

    metas = json.load(open(os.path.join(TMP, 'capture_meta.json')))
    out = {}
    tiles = {}
    for label in PREF:
        d = os.path.join(TMP, label)
        on = [np.asarray(Image.open(os.path.join(d, 'ON_f%d.png' % k)).convert('RGBA'))
              for k in range(len(PHASES))]
        off = [np.asarray(Image.open(os.path.join(d, 'OFF_f%d.png' % k)).convert('RGBA'))
               for k in range(len(PHASES))]
        masks = []
        for k in range(len(PHASES)):
            raw = base64.b64decode(open(os.path.join(d, 'finmask_f%d.b64' % k)).read().strip())
            m = np.frombuffer(raw, np.uint8).reshape(H // 2, W // 2)
            m_full = np.asarray(Image.fromarray(m * 255).resize((W, H), Image.NEAREST)) > 64
            masks.append(dilate(m_full, 5))       # +2 px full-res safety margin
        diff_px = max_rgb = edge_px = leak_px = core_px = 0
        lum_on_sel, lum_off_sel = [], []
        per_phase = []
        for k in range(len(PHASES)):
            dd = np.abs(on[k].astype(np.int16) - off[k].astype(np.int16))
            dmax = dd.max(axis=2)
            n = int((dmax > 8).sum())
            diff_px += n
            max_rgb = max(max_rgb, int(dd[..., :3].max()))
            a_on = on[k][..., 3] > 8
            a_off = off[k][..., 3] > 8
            edge = int(np.logical_xor(a_on, a_off).sum())
            edge_px += edge
            # body core: opaque in OFF, >=12 px inside the silhouette, and outside
            # the projected fin region — pure fin=0 trunk surface. Any geometry
            # change bleeding into the trunk shows up here.
            core = np.logical_and(erode(a_off, 25), np.logical_not(masks[k]))
            lp = int((dmax[core] > 0).sum())
            leak_px += lp
            core_px += int(core.sum())
            reg = np.logical_and(masks[k], a_off)
            lum_on_sel.append((0.299 * on[k][..., 0] + 0.587 * on[k][..., 1]
                               + 0.114 * on[k][..., 2])[reg])
            lum_off_sel.append((0.299 * off[k][..., 0] + 0.587 * off[k][..., 1]
                                + 0.114 * off[k][..., 2])[reg])
            per_phase.append({'phase': PHASES[k], 'fin_diff_px': n, 'edge_xor_px': edge,
                              'body_core_px': int(core.sum()), 'body_leak_px': lp})
        lum_on = np.concatenate(lum_on_sel)
        lum_off = np.concatenate(lum_off_sel)
        out[label] = {
            'meta': metas[label],
            'fin_diff_px': diff_px, 'max_rgb_diff': max_rgb, 'edge_travel_px': edge_px,
            'body_interior_unchanged': leak_px == 0, 'body_interior_leak_px': leak_px,
            'body_core_px': core_px, 'per_phase': per_phase,
            'fin_region_mean_luma_on': round(float(lum_on.mean()), 1),
            'fin_region_mean_luma_off': round(float(lum_off.mean()), 1),
            'fin_region_nearblack_frac_on': round(float((lum_on < 12).mean()), 3),
            'fin_region_nearblack_frac_off': round(float((lum_off < 12).mean()), 3),
        }
        # shared crop box from the union silhouette (both states, all phases)
        alpha_u = np.logical_or.reduce([o[..., 3] > 8 for o in on] + [o[..., 3] > 8 for o in off])
        ys, xs = np.nonzero(alpha_u)
        pad_ = 14
        box = (max(int(xs.min()) - pad_, 0), max(int(ys.min()) - pad_, 0),
               min(int(xs.max()) + pad_ + 1, W), min(int(ys.max()) + pad_ + 1, H))
        tiles[label] = {'on': on, 'off': off, 'box': box}
        print('[%s] fin_diff_px=%d max_rgb=%d edge=%d leak=%d core=%d lumaON=%.1f lumaOFF=%.1f'
              % (label, diff_px, max_rgb, edge_px, leak_px, core_px,
                 out[label]['fin_region_mean_luma_on'], out[label]['fin_region_mean_luma_off']))

    # ---- evidence PNG: rows species x phase, cols ON / OFF / 5x diff --------
    TH = 260
    COLS = ['fin=ON', 'fin=OFF', '5x |ON-OFF| diff (magenta = outline only)']
    gray_bg = np.zeros((H, W, 3), np.uint8)
    gray_bg[...] = 46

    def over_gray(a):
        return np.where(a[..., 3:4] > 8, a[..., :3], gray_bg).astype(np.uint8)

    tiles_w = {}
    for label in PREF:
        box = tiles[label]['box']
        aspect = (box[2] - box[0]) / float(box[3] - box[1])
        tw_li = min(520, max(220, int(TH * aspect)))
        row = []
        for k in range(len(PHASES)):
            a_on, a_off = tiles[label]['on'][k], tiles[label]['off'][k]
            dif = np.abs(a_on.astype(np.int16) - a_off.astype(np.int16))
            heat = np.clip(dif[..., :3] * 5, 0, 255).astype(np.uint8)   # 5x amplified
            heat = np.where(dif[..., 3:4] > 8, np.array([255, 40, 255], np.uint8), heat)
            row.append([np.asarray(Image.fromarray(x).crop(box).resize((tw_li, TH)))
                        for x in (over_gray(a_on), over_gray(a_off), heat)])
        tiles_w[label] = row
    colw = max(tiles_w[l][0][0].shape[1] for l in PREF)
    pad = 8
    hdr = 40
    rows_total = len(PHASES) * len(PREF)
    table_h = 470
    cw = 3 * colw + 4 * pad
    canvas = Image.new('RGB', (cw + 2 * pad, hdr + rows_total * (TH + pad) + table_h + 2 * pad),
                       (16, 20, 26))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 8), 'FISHART02 fin-flutter A/B — fin=ON vs aFish.x=0 at identical frozen '
            'phases (uAmp %.3f uSpd %.2f, transparent bake rig)' % (AMP, SPD),
            fill=(235, 240, 245), font=f_big)
    y = hdr
    for label in PREF:
        for ci, cn in enumerate(COLS):
            dr.text((2 * pad + ci * (colw + pad), y + 2), '%s — %s' % (label, cn),
                    fill=(160, 200, 235), font=f_sm)
        y += 22
        for k in range(len(PHASES)):
            for ci in range(3):
                im = Image.fromarray(tiles_w[label][k][ci])
                off_x = (colw - im.width) // 2
                canvas.paste(im, (int(1.5 * pad) + off_x + ci * (colw + pad), y + k * (TH + pad)))
            dr.text((2 * pad + 3 * (colw + pad) - 90, y + k * (TH + pad) + 4),
                    'phase %.2f' % PHASES[k], fill=(200, 205, 210), font=f_sm)
        y += len(PHASES) * (TH + pad) + pad
    lines = ['', 'MEASUREMENTS (opaque = alpha>8; diff threshold 8; per-phase sums over 4 phases)']
    for label in PREF:
        m = out[label]
        lines.append('%s: verts %d, fin verts %d, uLen %s'
                     % (label, m['meta']['verts'], m['meta']['finVerts'], m['meta']['uLen']))
        lines.append('  fin_diff_px (ON vs OFF) = %d   max_rgb_diff = %d   edge_travel_px = %d'
                     % (m['fin_diff_px'], m['max_rgb_diff'], m['edge_travel_px']))
        lines.append('  body interior (fin=0 core, %d px): leak = %d px -> UNCHANGED = %s'
                     % (m['body_core_px'], m['body_interior_leak_px'],
                        m['body_interior_unchanged']))
        lines.append('  fin-region mean luma ON/OFF = %.1f / %.1f   near-black frac ON/OFF = %.3f / %.3f'
                     % (m['fin_region_mean_luma_on'], m['fin_region_mean_luma_off'],
                        m['fin_region_nearblack_frac_on'], m['fin_region_nearblack_frac_off']))
    lines.append('anthias: positive luma lift on the membrane = ripple + ray tint alive.')
    lines.append('achilles_t04: dark web stays near-black while rim + caudal crescent ripple.')
    dr.multiline_text((2 * pad, y + pad), '\n'.join(lines), fill=(215, 222, 230), font=f_tiny)
    os.makedirs(SHOTS, exist_ok=True)
    png_path = os.path.join(SHOTS, 'FISHART02-fin-flutter-ab.png')
    canvas.save(png_path)
    print('wrote', png_path, canvas.size)

    # ---- GIF: loop 4 phases, ON vs OFF side by side, both species rows ------
    gif_h = 24 + len(PREF) * (TH + 2 * pad + 18)
    frames = []
    for k in range(len(PHASES)):
        cell = Image.new('RGB', (cw, gif_h), (16, 20, 26))
        cd = ImageDraw.Draw(cell)
        cd.text((pad, 4), 'phase %.2f — left: fin=ON   right: fin=OFF (aFish.x zeroed)'
                % PHASES[k], fill=(235, 240, 245), font=f_sm)
        yy = 24
        for label in PREF:
            cd.text((2 * pad, yy), label, fill=(160, 200, 235), font=f_sm)
            yy += 16
            for ci in range(2):
                im = Image.fromarray(tiles_w[label][k][ci])
                cell.paste(im, (2 * pad + ci * (colw + pad), yy))
            yy += TH + pad
        frames.append(cell)
    gif_path = os.path.join(SHOTS, 'FISHART02-fin-flutter.gif')
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=450, loop=0,
                   optimize=False)
    print('wrote', gif_path)

    json.dump(out, open(os.path.join(TMP, 'metrics.json'), 'w'), indent=1)
    ok = all(out[l]['fin_diff_px'] > 0 and out[l]['body_interior_unchanged'] and
             out[l]['max_rgb_diff'] > 8 for l in PREF)
    print('VERDICT:', 'PASS' if ok else 'FAIL',
          '| fin_diff_px:', {l: out[l]['fin_diff_px'] for l in PREF},
          '| body interior unchanged:', {l: out[l]['body_interior_unchanged'] for l in PREF})
    return 0 if ok else 1


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--compose':
        sys.exit(compose())
    rc = capture()
    if rc != 0:
        sys.exit(rc)
    py = VENV_PY if os.path.exists(VENV_PY) else sys.executable
    sys.exit(subprocess.run([py, os.path.abspath(__file__), '--compose']).returncode)
