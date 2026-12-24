#!/usr/bin/env python3
"""reef_screen_density.py - which reef objects are drawn far smaller than the geometry can carry.

WHY. The 2026-12-05 witness pass found the poster frame's sea fan reading as a bare stem with scattered
dots, while the brain coral beside it read as a solid mass. Attribution (pilot/pixel_attribution.py) named
the scan fan meshes as the owner of that patch; this measures why. A scan that ships 72k triangles into a
57x56 px silhouette puts 22 triangles in every pixel, so its thinnest features - and a gorgonian fan is all
thin features - fall below one pixel and rasterise as stipple. Pigment work cannot fix that (and none is
wanted: fan colour was signed off in VERIFY-09 / REEF-03 batch 3); only fewer triangles up close, or a
cheerier level of detail, or a nearer placement can.

WHAT IT REPORTS. For every named reef object visible from the view: distance, silhouette in px, triangles,
triangles per square pixel, and whether a cheaper LOD exists in the same file but is never shown. Prints a
ranked table plus the fleet-wide totals, so "one bad fan" and "the whole reef is over-dense at distance"
are distinguishable.

THRESHOLD. --flag N (default 8 tri/px^2) marks an object over-dense. The number is a report convention, not
a gate. check_all runs this as the report-only "reef-screen-density" stage (--suite: exit 0 no matter what,
including a down :8091); this tool changes no bytes.

Usage:
    python3 tools/webgl/pilot/reef_screen_density.py                      # poster view
    python3 tools/webgl/pilot/reef_screen_density.py --view 6.5,1.6,20,-6,1,-8 --flag 12
    python3 tools/webgl/pilot/reef_screen_density.py --suite              # check_all stage mode
"""
import argparse
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import add_gpu_arg, chromium_args  # noqa: E402

ARGS = chromium_args()

VIEW = r"""
([pos, look, w, h]) => {
  window.pauseAll(true);
  window.setShotSize(w, h);
  const cam = window.__camera;
  cam.position.set(pos[0], pos[1], pos[2]);
  cam.lookAt(look[0], look[1], look[2]);
  cam.updateProjectionMatrix();
  window.__composer.render();
  return { pos: [...cam.position.toArray()], buffer: [window.__renderer.domElement.width,
          window.__renderer.domElement.height] };
}
"""

CENSUS = r"""
async ([W, H]) => {
  const three = await import('three');
  const cam = window.__camera;
  // Group per INSTANCE (a subtree hanging off the scene), not per authored family name: every fan is named
  // FanCoralSkin, so a name-keyed census unions their boxes across the whole tank and reports a meaningless
  // density. One box per instance is what a pixel actually sees.
  const family = n => (n || '').replace(/^LOD\d+_/, '').replace(/_[A-Z][a-z]+_Mat_\d+$/, '')
                               .replace(/_LOD\d+$/, '').replace(/_Mat_\d+$/, '');
  const v = new three.Vector3();
  window.__scene.updateWorldMatrix(true, true);
  const eye = cam.getWorldPosition(new three.Vector3());
  const rows = [];
  const measure = (root, label, kind) => {
    const box = new three.Box3();
    let tris = 0, meshes = 0, verts = 0;
    const lods = new Set();
    root.traverse(o => {
      if (!o.isMesh || !o.geometry || !o.visible) return;
      const p = o.geometry.attributes.position;
      if (!p) return;
      meshes++; verts += p.count;
      tris += o.geometry.index ? o.geometry.index.count / 3 : p.count / 3;
      try {
        if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
        const b = o.geometry.boundingBox.clone();
        b.applyMatrix4(o.matrixWorld);
        box.union(b);
      } catch (e) {}
      const m = /^LOD(\d+)_/.exec(o.name || '');
      if (m) lods.add(+m[1]);
    });
    if (box.isEmpty() || !meshes) return;
    let minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9, n = 0, behind = false;
    for (const fx of [0, 1]) for (const fy of [0, 1]) for (const fz of [0, 1]) {
      v.set(fx ? box.max.x : box.min.x, fy ? box.max.y : box.min.y, fz ? box.max.z : box.min.z);
      if (cam.getWorldDirection(new three.Vector3()).dot(v.clone().sub(eye)) <= 0) { behind = true; continue; }
      const p = v.clone().project(cam);
      n++;
      minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
      minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
    }
    const centre = box.getCenter(new three.Vector3());
    const base = { label, kind, dist: Math.round(eye.distanceTo(centre) * 10) / 10, meshes,
                   tris: Math.round(tris), world: centre.toArray().map(x => Math.round(x * 10) / 10),
                   lod_levels: [...lods].sort() };
    if (behind || !n) return rows.push(Object.assign(base, { off_screen: true }));
    // NDC y grows upward, so the top of the box is maxY: height is (maxY - minY), not the reverse
    const wpx = Math.max(0, (maxX - minX) / 2 * W), hpx = Math.max(0, (maxY - minY) / 2 * H);
    const area = wpx * hpx;
    const visible = maxX > -1 && minX < 1 && maxY > -1 && minY < 1;
    rows.push(Object.assign(base, { screen_px: [Math.round(wpx), Math.round(hpx)], screen_area: Math.round(area),
      tri_per_px2: area > 4 ? Math.round(tris / area * 10) / 10 : null, on_screen: visible }));
  };
  const fleetIds = new Set();
  (window.__fleet || []).forEach(f => { const o = f.object || f.mesh || f.group || f; if (o && o.uuid) fleetIds.add(o.uuid); });
  let sceneTris = 0;
  window.__scene.children.forEach(root => {
    const names = [];
    root.traverse(o => { if (o.isMesh && o.name) names.push(family(o.name)); });
    const label = names.length ? [...new Set(names)].slice(0, 2).join('+') : (root.name || root.type);
    let kind = 'scene';
    if (window.__backdrop === root) kind = 'backdrop';
    else if (window.__particles && (window.__particles.snow === root || window.__particles.bubbles === root)) kind = 'particles';
    else if (fleetIds.has(root.uuid) || /fish|fleet/i.test(root.name || '')) kind = 'fish';
    root.traverse(o => { if (o.isMesh && o.geometry && o.geometry.index) sceneTris += o.geometry.index.count / 3;
                         else if (o.isMesh && o.geometry && o.geometry.attributes.position) sceneTris += o.geometry.attributes.position.count / 3; });
    measure(root, label, kind);
  });
  return { rows, total: { scene_tris: Math.round(sceneTris), instances: rows.length } };
}
"""



def _row_name(r):
    """Table printer key. JS census emits label; family-only is a hard error."""
    name = r.get("label")
    if not name:
        raise SystemExit(
            "label required (row has family=%r, no label)" % (r.get("family"),)
        )
    return name


def print_density_table(rows, flag):
    """Human table path that --suite/--json never exercise."""
    print("\nover-dense at this view (>%.0f triangles per square pixel):" % flag)
    print("%-34s %6s %11s %10s %9s %8s" % ("instance", "dist", "screen px", "triangles", "tri/px2", "LODs"))
    n_bad = 0
    for r in rows:
        t = r.get("tri_per_px2")
        if t is None or t <= flag:
            continue
        n_bad += 1
        name = _row_name(r)
        print("%-34s %6.1f %11s %10s %9.1f %8s" % (
            name[:34], r["dist"],
            "%dx%d" % (r["screen_px"][0], r["screen_px"][1]), "{:,}".format(r["tris"]), t,
            ",".join(str(x) for x in r["lod_levels"]) or "-"))
    if not n_bad:
        print("  none")
    print("\nlegible-but-thin (2..%.0f tri/px2):" % flag)
    for r in rows:
        t = r.get("tri_per_px2")
        if t is None or t > flag or t < 2:
            continue
        name = _row_name(r)
        print("  %-32s dist %5.1f  %6s  %9s tris  %5.1f tri/px2" % (
            name[:32], r["dist"],
            "%dx%d" % (r["screen_px"][0], r["screen_px"][1]), "{:,}".format(r["tris"]), t))
    print("\nREEF-DENSITY %s (%d of %d on-screen families over %.0f tri/px2)"
          % ("FLAGGED" if n_bad else "CLEAR", n_bad, len(rows), flag))
    return n_bad


def selftest():
    """No :8091. Exercises label-keyed printer; family-only must fail loud."""
    good = [{
        "label": "fan_med", "kind": "scene", "dist": 12.0,
        "screen_px": [40, 40], "tris": 20000, "tri_per_px2": 12.5,
        "lod_levels": [0], "on_screen": True,
    }]
    print_density_table(good, flag=8.0)
    planted = [{
        "family": "orphan", "kind": "scene", "dist": 9.0,
        "screen_px": [10, 10], "tris": 1000, "tri_per_px2": 10.0,
        "lod_levels": [0], "on_screen": True,
    }]
    try:
        print_density_table(planted, flag=8.0)
    except SystemExit as exc:
        if "label required" not in str(exc):
            raise SystemExit("selftest: wrong failure: %s" % exc)
    else:
        raise SystemExit("selftest: family-only row did not fail loud")
    print("reef_screen_density --selftest PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://127.0.0.1:8091/tools/webgl/")
    ap.add_argument("--view", default="0,2.6,48,0,0,-4", help="camX,camY,camZ,lookX,lookY,lookZ")
    ap.add_argument("--size", default="1280,800")
    ap.add_argument("--flag", type=float, default=8.0, help="tri/px^2 above which an object is over-dense")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true",
                    help="no browser: exercise label-keyed table printer")
    ap.add_argument("--suite", action="store_true",
                    help="check_all stage mode: report-only. Prints the same JSON as --json "
                         "on success; on ANY failure (server down, browser error) prints one "
                         "server_down_or_error line and exits 0, so the stage can never redden "
                         "the suite.")
    add_gpu_arg(ap)
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    w, h = [int(x) for x in a.size.split(",")]
    vp = [float(x) for x in a.view.split(",")]
    launch_args = chromium_args(gpu=a.gpu)
    try:
        # Fast-fail when the studio server is down instead of hanging inside
        # Playwright/Chromium launch for the whole 300 s check_all stage budget.
        import urllib.request
        with urllib.request.urlopen(a.url, timeout=3) as resp:
            if resp.status >= 400:
                raise RuntimeError("HTTP %d from %s" % (resp.status, a.url))
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            try:
                b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=launch_args)
            except Exception:
                b = pw.chromium.launch(headless=True, args=launch_args)
            pg = b.new_page(viewport={"width": w, "height": h})
            strip_live_reload(pg, a.url)
            pg.goto(a.url, wait_until="load", timeout=120000)
            pg.wait_for_function("window.__scene && window.__fleet && window.__fleet.length > 0", timeout=180000)
            pg.wait_for_timeout(10000)
            view = pg.evaluate(VIEW, [vp[:3], vp[3:6], w, h])
            if not a.json and not a.suite:
                print("view:", json.dumps(view))
            res = pg.evaluate(CENSUS, [w, h])
            b.close()
    except Exception as e:
        if not a.suite:
            raise
        print(json.dumps({"reef_screen_density": "server_down_or_error", "detail": str(e)[:200]}))
        return 0
    rows = [r for r in res["rows"] if not r.get("off_screen") and r.get("on_screen") and r["kind"] == "scene"]
    rows.sort(key=lambda r: -(r.get("tri_per_px2") or 0))
    if a.json or a.suite:
        print(json.dumps(res, indent=1))
        return 0
    print("\nscene: %s triangles in %d root instances; %d reef instances on screen from this view"
          % ("{:,}".format(res["total"]["scene_tris"]), res["total"]["instances"], len(rows)))
    print_density_table(rows, a.flag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
