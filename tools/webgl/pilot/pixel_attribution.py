#!/usr/bin/env python3
"""pixel_attribution.py - name the object that paints a given rectangle of the frame.

WHY. The eye finds a fault in a witness frame ("a stippled patch over the reef", "a dark line under this
fish") but it cannot say which object owns those pixels, and guessing costs correction loops. This asks
the live page: hide one candidate group at a time, re-render through the real composer, and measure how
many pixels inside the box changed. The group whose removal moves the box is the owner; groups that are
merely behind something else measure ~0. (Proven useful 2026-12-05: it showed the "marine snow confetti"
theory to be false - hiding 420 snow motes moved 1 pixel of the suspected patch.)

WHAT IT MEASURES. Frame bytes only, taken from the PNG the page itself saved through /save_shot, so the
numbers describe exactly what a human would look at. Nothing in the scene is written to disk: each group is
hidden, rendered, restored, in memory.

GROUPS. Name/regex based over the whole graph, plus the page's own probe handles (__corals, __rocks,
__reefFans, __fleet, __particles, __backdrop). Use --list to see what the page exposes, --groups to narrow.

Usage:
    python3 tools/webgl/pilot/pixel_attribution.py --box 478,468,548,522
    python3 tools/webgl/pilot/pixel_attribution.py --box 500,395,700,500 --view 0,2.6,48,0,0,-4 --list
"""
import argparse
import json
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

from playwright.sync_api import sync_playwright

ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader"]

# group -> predicate over a traversed object. Object groups are collected from the probe handles where they
# exist (authoritative) and by name elsewhere (the scan GLBs keep their authored mesh names).
GROUPS_JS = r"""
() => {
  const three_uuids = {};
  const mark = (o, g) => { if (!o) return; (three_uuids[o.uuid] = three_uuids[o.uuid] || []).push(g); };
  const collect = (o, g) => { if (!o) return;
    if (o.isObject3D) { mark(o, g); o.traverse(c => mark(c, g)); } };
  const H = window;
  collect(H.__backdrop, 'backdrop');
  collect(H.__particles && H.__particles.snow, 'snow');
  collect(H.__particles && H.__particles.bubbles, 'bubbles');
  (H.__corals || []).forEach(o => collect(o, 'corals_kit'));
  (H.__rocks || []).forEach(o => collect(o, 'rocks'));
  (H.__reefFans || []).forEach(o => collect(o, 'reefFans'));
  (H.__fleet || []).forEach(o => collect(o && (o.object || o.mesh || o.group || o), 'fish'));
  (H.__fishRoots || []).forEach(o => collect(o, 'fish'));
  // by authored name for the scan meshes (they arrive named from the GLB)
  const nameRules = [
    [/FanCoral/i, 'scan_fan_coral'],
    [/soft_coral|Spongia|porites|montipora|Acropora/i, 'scan_hard_coral'],
    [/rock_/i, 'scan_rock'],
  ];
  window.__scene.traverse(o => { for (const [re, g] of nameRules) if (re.test(o.name || '')) mark(o, g); });
  return three_uuids;
}
"""

VIEW = r"""
([pos, look, w, h]) => {
  window.pauseAll(true);
  window.setShotSize(w, h);
  const cam = window.__camera;
  cam.position.set(pos[0], pos[1], pos[2]);
  cam.lookAt(look[0], look[1], look[2]);
  cam.updateProjectionMatrix();
  window.__composer.render();
  return { camera: [...cam.position.toArray()], buffer: [window.__renderer.domElement.width,
          window.__renderer.domElement.height] };
}
"""

HIDE = r"""
([group, uuids]) => {
  const set = new Set(uuids);
  let n = 0, prev = [];
  window.__scene.traverse(o => {
    if (!set.has(o.uuid) || o === window.__scene) return;
    if (group === '__show__') { /* handled separately */ }
  });
  return n;
}
"""

RESTORE = r"""
() => null
"""


def build_script():
    """One page function per operation, kept together so the JS reads as a single instrument."""
    return {
        "groups": GROUPS_JS,
        "view": VIEW,
    }


SET_VISIBLE = r"""
([mode, group, uuids]) => {
  const set = new Set(uuids || []);
  let changed = 0;
  const apply = o => {
    if (!set.has(o.uuid)) return;
    if (mode === 'hide') { if (o.visible) { o.visible = false; changed++; } }
    else { o.visible = true; }
  };
  window.__scene.traverse(apply);
  if (mode === 'show') { /* restore happens from a saved list instead */ }
  window.__composer.render();
  return changed;
}
"""

# hiding must be perfectly reversible, so stash prior visibility on the objects themselves
HIDE_G = r"""
(uuids) => {
  const set = new Set(uuids);
  let n = 0;
  window.__scene.traverse(o => {
    if (!set.has(o.uuid)) return;
    if (o.__prevVis === undefined) o.__prevVis = o.visible;
    if (o.visible) { o.visible = false; n++; }
  });
  window.__composer.render();
  return n;
}
"""

SHOW_G = r"""
(uuids) => {
  const set = new Set(uuids);
  window.__scene.traverse(o => {
    if (!set.has(o.uuid) || o.__prevVis === undefined) return;
    o.visible = o.__prevVis; delete o.__prevVis;
  });
  window.__composer.render();
  return true;
}
"""

MEASURE = r"""
async ([base, shots, box]) => {
  const load = async u => {
    const img = await createImageBitmap(await (await fetch(u)).blob());
    const cv = new OffscreenCanvas(img.width, img.height);
    const ctx = cv.getContext('2d');
    ctx.drawImage(img, 0, 0);
    return { d: ctx.getImageData(0, 0, img.width, img.height).data, w: img.width, h: img.height };
  };
  const lumOf = f => { const L = new Float64Array(f.w * f.h);
    for (let i = 0, j = 0; i < f.d.length; i += 4, j++)
      L[j] = 0.2126 * f.d[i] + 0.7152 * f.d[i + 1] + 0.0722 * f.d[i + 2];
    return L; };
  const B = lumOf(await load(base));
  const [x0, y0, x1, y1] = box;
  const rows = [];
  for (const s of shots) {
    const f = await load(s.url);
    const A = lumOf(f);
    let n = 0, sum = 0, max = 0, pn = 0, psum = 0, pmax = 0;
    const area = (x1 - x0) * (y1 - y0);
    for (let y = 0; y < f.h; y++) {
      const rowIn = y >= y0 && y < y1;
      for (let x = 0; x < f.w; x++) {
        const dv = Math.abs(A[y * f.w + x] - B[y * f.w + x]);
        if (dv > 8) n++;
        sum += dv; if (dv > max) max = dv;
        if (rowIn && x >= x0 && x < x1) { psum += dv; if (dv > pmax) pmax = dv; if (dv > 8) pn++; }
      }
    }
    rows.push({ group: s.group, objects_hidden: s.hidden,
                box_px_changed_gt8: pn, box_pct_of_box: Math.round(pn / area * 1000) / 10,
                box_mean_delta: Math.round(psum / area * 100) / 100, box_max_delta: Math.round(pmax),
                frame_px_changed_gt8: n, frame_pct: Math.round(n / (f.w * f.h) * 10000) / 100 });
  }
  rows.sort((a, b) => b.box_px_changed_gt8 - a.box_px_changed_gt8);
  return { box: box, frame: [B.length ? 0 : 0], rows: rows };
}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://127.0.0.1:8091/tools/webgl/")
    ap.add_argument("--box", required=True, help="x0,y0,x1,y1 in frame px - the suspected region")
    ap.add_argument("--view", default="0,2.6,48,0,0,-4", help="camX,camY,camZ,lookX,lookY,lookZ")
    ap.add_argument("--size", default="1280,800")
    ap.add_argument("--tag", default="ATTR")
    ap.add_argument("--groups", default="", help="comma list to test; default all the page exposes")
    ap.add_argument("--list", action="store_true", help="print the groups found in the scene and exit")
    a = ap.parse_args()
    box = [int(v) for v in a.box.split(",")]
    w, h = [int(v) for v in a.size.split(",")]
    vp = [float(v) for v in a.view.split(",")]
    want = [g for g in a.groups.split(",") if g]

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": w, "height": h})
        strip_live_reload(pg, a.url)
        pg.goto(a.url, wait_until="load", timeout=120000)
        pg.wait_for_function("window.__scene && window.__fleet && window.__fleet.length > 0", timeout=180000)
        pg.wait_for_timeout(10000)
        print("view:", json.dumps(pg.evaluate(VIEW, [vp[:3], vp[3:6], w, h])))
        groups = pg.evaluate(GROUPS_JS)
        counts = {}
        for uuid, gs in groups.items():
            for g in gs:
                counts.setdefault(g, []).append(uuid)
        if a.list:
            print(json.dumps({k: len(v) for k, v in sorted(counts.items())}, indent=1))
            b.close()
            return 0
        names = [g for g in sorted(counts) if not want or g in want]
        base = "%s-base" % a.tag
        pg.evaluate("(n) => window.grab(n)", base)
        shots = []
        for g in names:
            hidden = pg.evaluate(HIDE_G, counts[g])
            name = "%s-%s" % (a.tag, g)
            pg.evaluate("(n) => window.grab(n)", name)
            pg.evaluate(SHOW_G, counts[g])
            shots.append({"group": g, "url": "/tools/webgl/shots/%s.png" % name, "hidden": hidden})
            print("  %-16s objects=%-5d hidden=%-5d -> %s" % (g, len(counts[g]), hidden, name))
        res = pg.evaluate(MEASURE, ["/tools/webgl/shots/%s.png" % base, shots, box])
        b.close()
    print("\n=== pixel attribution inside box %s (hide-one-group-at-a-time, frozen scene) ===" % box)
    print("%-16s %7s %10s %9s %9s %8s %9s" % ("group", "hidden", "box_px>8", "box_%", "box_mean", "box_max", "frame_px"))
    for r in res["rows"]:
        print("%-16s %7d %10d %9.1f %9.2f %8d %9d" % (r["group"], r["objects_hidden"], r["box_px_changed_gt8"],
                                                      r["box_pct_of_box"], r["box_mean_delta"], r["box_max_delta"],
                                                      r["frame_px_changed_gt8"]))
    print("\nBASE frame: tools/webgl/shots/%s.png" % base)
    return 0


if __name__ == "__main__":
    sys.exit(main())
