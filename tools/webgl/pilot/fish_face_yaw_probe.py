"""fish_face_yaw_probe.py — FISH-ART-07 runner (measure-only diagnosis probe).

Drives the page-side probe pilot/fish_face_yaw_probe.js in headless chromium
over the studio served from THIS tree (tools/webgl/serve.py <port>), for the
queen angelfish and its two face-patterned controls (moorish idol, raccoon
butterflyfish). Evidence PNGs land in tools/webgl/shots/ with the FISH-ART-07
prefix; the measurement set lands in --json (default /tmp/opencode/fish-art-07/
measure-<tag>.json).

    python3 tools/webgl/pilot/fish_face_yaw_probe.py [--url URL]
        [--species queen_angelfish,moorish,raccoon] [--tag RUN_A]

Requires: system python playwright (repo .venv does not ship it) + the studio
serve on the port (default :8091). No edits to art/rig/main.js — this file and
the .js driver are the only new bytes outside /tmp.
"""
import argparse
import base64
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SHOTS = os.path.join(ROOT, "tools", "webgl", "shots")
DRIVER_URL = "/tools/webgl/pilot/fish_face_yaw_probe.js"

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8091/tools/webgl/")
ap.add_argument("--species", default="queen_angelfish,moorish,raccoon")
ap.add_argument("--tag", default="RUN")
ap.add_argument("--json", default=None)
A = ap.parse_args()
JSON_OUT = A.json or f"/tmp/opencode/fish-art-07/measure-{A.tag}.json"
os.makedirs(os.path.dirname(JSON_OUT), exist_ok=True)

# combined-sheet builder: stacks per-species fan rows and builds the 4x NN
# shipped-face-vs-photo zoom pair. Runs in-page (main world) so PNGs can be
# reloaded from the server; nothing else composites (system python has no PIL).
COMBINE = """
async (args) => {
  const [fanUrls, zoomCfg] = args;
  const load = u => new Promise((res, rej) => { const im = new Image();
    im.onload = () => res(im); im.onerror = () => rej(new Error('load ' + u)); im.src = u; });
  const out = [];
  // 1. combined fan: one row per species
  const rows = [];
  for (const u of fanUrls) rows.push(await load(u));
  const W = Math.max(...rows.map(r => r.width)) + 16;
  const H = rows.reduce((a, r) => a + r.height + 8, 8);
  let c = document.createElement('canvas'); c.width = W; c.height = H;
  let x = c.getContext('2d'); x.fillStyle = '#28303a'; x.fillRect(0, 0, W, H);
  let yy = 4;
  for (const r of rows) { x.drawImage(r, 8, yy); yy += r.height + 8; }
  out.push({ name: 'FISH-ART-07-fan-display-combined.png', dataUrl: c.toDataURL('image/png') });
  // 2. 4x NN zoom: shipped turn2 head-on + swim face vs source photo face
  const Z = zoomCfg;
  const parts = [];
  for (const z of Z) {
    const sheet = await load(z.turn2), swim = await load(z.swim), photo = await load(z.photo);
    const cw = Math.floor(sheet.width / z.t2cells);
    // crop helpers at 4x nearest
    const crop4 = (img, sx, sy, sw, sh, label) => {
      const q = document.createElement('canvas');
      q.width = sw * 4; q.height = sh * 4;
      const qx = q.getContext('2d'); qx.imageSmoothingEnabled = false;
      qx.drawImage(img, sx, sy, sw, sh, 0, 0, sw * 4, sh * 4);
      const cap = 18;
      const q2 = document.createElement('canvas');
      q2.width = q.width; q2.height = q.height + cap;
      const x2 = q2.getContext('2d'); x2.fillStyle = '#28303a'; x2.fillRect(0, 0, q2.width, q2.height);
      x2.drawImage(q, 0, cap); x2.fillStyle = '#e6e6e6'; x2.font = '12px monospace';
      x2.fillText(label, 4, 13);
      return q2;
    };
    // head-on face zone = content bbox of cell 4; face sw = eye at (ex,ey) +-r
    const bbox = (img, i, n) => {
      const w0 = Math.floor(img.width / n);
      const cc = document.createElement('canvas'); cc.width = w0; cc.height = img.height;
      const cx = cc.getContext('2d', { willReadFrequently: true });
      cx.drawImage(img, i * (img.width / n), 0, img.width / n, img.height, 0, 0, w0, img.height);
      const d = cx.getImageData(0, 0, w0, img.height).data;
      let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1;
      for (let y = 0; y < img.height; y++) for (let xx = 0; xx < w0; xx++) {
        if (d[(y * w0 + xx) * 4 + 3] > 8) { if (xx < x0) x0 = xx; if (xx > x1) x1 = xx;
          if (y < y0) y0 = y; if (y > y1) y1 = y; }
      }
      return [i * (img.width / n) + x0, y0, x1 - x0 + 1, y1 - y0 + 1];
    };
    const b4 = bbox(sheet, 4, z.t2cells);
    parts.push(crop4(sheet, b4[0], b4[1], b4[2], b4[3], z.label + ' shipped turn2 f4 (head-on)'));
    const bs = bbox(swim, 0, z.swimCells);
    parts.push(crop4(swim, bs[0], bs[1], bs[2], bs[3], z.label + ' shipped swim f0'));
    if (z.eyeXY && z.thumbW) {
      const s = photo.width / z.thumbW;          // eyeXY was found on the probe's thumbnail
      const r = Math.max(28, 60 * s);
      const ex = z.eyeXY[0] * s, ey = z.eyeXY[1] * s;
      const sx = Math.max(0, Math.min(photo.width - 2 * r, ex - r));
      const sy = Math.max(0, Math.min(photo.height - 2 * r, ey - r));
      parts.push(crop4(photo, sx, sy, 2 * r, 2 * r, z.label + ' SOURCE PHOTO face'));
    }
  }
  const W2 = parts.reduce((a, p) => a + p.width + 12, 12);
  const H2 = Math.max(...parts.map(p => p.height)) + 12;
  c = document.createElement('canvas'); c.width = W2; c.height = H2;
  x = c.getContext('2d'); x.fillStyle = '#28303a'; x.fillRect(0, 0, W2, H2);
  let xx2 = 12;
  for (const p of parts) { x.drawImage(p, xx2, 6); xx2 += p.width + 12; }
  out.push({ name: 'FISH-ART-07-zoom-sheet-vs-photo.png', dataUrl: c.toDataURL('image/png') });
  return out;
}
"""

args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
species = [s for s in A.species.split(",") if s]
measures = {}
img_count = 0
with sync_playwright() as p:
    try:
        b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=args)
    except Exception:
        b = p.chromium.launch(headless=True, args=args)
    pg = b.new_page(viewport={"width": 960, "height": 600})
    pg.set_default_timeout(240_000)
    for sp in species:
        url = A.url + "?bake=" + sp + "&frames=1"
        print("== species", sp, "->", url)
        strip_live_reload(pg, url)  # strip bus-reload script
        pg.goto(url, wait_until="load", timeout=180_000)
        pg.wait_for_function("window.__renderer && window.__fleet && window.__fleet.length === 1",
                             timeout=240_000)
        pg.wait_for_timeout(4000)                      # texture upload + bake autoloop settle
        pg.add_script_tag(path=os.path.join(HERE, "fish_face_yaw_probe.js"))
        pg.wait_for_function("typeof window.__fishFaceProbe === 'function'", timeout=30_000)
        r = pg.evaluate("(id) => window.__fishFaceProbe(id)", sp)
        if r.get("error"):
            print("  ERROR:", r["error"])
            continue
        measures[sp] = r["measures"]
        for im in r["images"]:
            with open(os.path.join(SHOTS, im["name"]), "wb") as f:
                f.write(base64.b64decode(im["dataUrl"].split(",", 1)[1]))
            img_count += 1
        print("  frames measured:", list(r["measures"]["fan"].keys()), "| images:", len(r["images"]))
    # combined deliverables (fan stack + zoom pair) built from the served PNGs
    cfg = pg.evaluate("window.__fishFaceCfg")
    fan_urls = ["/tools/webgl/shots/FISH-ART-07-fan-%s.png" % s for s in species if s in cfg]
    zoom_cfg = []
    for s in species:
        if s not in cfg:
            continue
        m = measures.get(s, {})
        eye = (m.get("photo") or {}).get("eyeXY")
        psize = (m.get("photo") or {}).get("size")
        c = cfg[s]
        thumb_w = ((m.get("photo") or {}).get("size") or [None])[0]
        zoom_cfg.append({"label": c["label"], "turn2": c["turn2"], "t2cells": c["t2cells"],
                         "swim": c["swim"], "swimCells": c["swimCells"], "photo": c["photo"],
                         "eyeXY": eye, "thumbW": thumb_w})
    combined = pg.evaluate(COMBINE, [fan_urls, zoom_cfg])
    for im in combined:
        with open(os.path.join(SHOTS, im["name"]), "wb") as f:
            f.write(base64.b64decode(im["dataUrl"].split(",", 1)[1]))
        img_count += 1
    print("combined:", [im["name"] for im in combined])
    b.close()

with open(JSON_OUT, "w") as f:
    json.dump(measures, f, indent=1)
print("wrote", JSON_OUT, "| shots written:", img_count)
