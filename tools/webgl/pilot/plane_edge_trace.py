#!/usr/bin/env python3
"""plane_edge_trace.py - ask the RENDER which decorative planes exist, and where their edges land in each frame.

WHY THIS EXISTS INSTEAD OF A BETTER PIXEL DETECTOR. `frame_line_audit.py` measures edges in pixels and cannot say
what produced them: measured 2026-12-05, every witness frame yields 252-742 straight runs of at least 90 px and
569-768 sharp row steps, and the two strongest candidates were a fish shadow and a fish's own body contour (the
labels are in pilot/fixtures/line_audit_anchors_v1.json). A first attempt at the obvious tie-breaker - comparing
the texture on the two sides of a candidate - was measured and FAILED to separate: the fish-contour anchor gave a
-6.3 luma side-to-side difference where a plain reef row with no edge at all gave -4.3. So pixels cannot answer
this one, and the law does not need them to: the law is about DECORATIVE PLANES, and the studio knows exactly which
objects those are. This script reads them out of the live scene and projects their edges with the scene's own
camera, per recorded witness view.

WHAT IT ANSWERS. For each candidate sheet (a PlaneGeometry mesh, or anything drawn translucent), and for each of its
four edges, in each view:
  ENDS IN FRAME  both corners inside the picture - THE FORBIDDEN CASE, a plane edge you can see the end of;
  LEAVES         the segment crosses a border - the picture is cropped by the tank, which is allowed;
  OFF-FRAME      it is outside, or behind the camera.
A plane whose edges all LEAVE or are OFF-FRAME satisfies the law by construction, and that is what the code comment
at water.js:205 claims when it sizes a layer ("140 wide: the plane's side edges must leave the frame"). Claiming it
in a comment and measuring it are different things; this measures it, per view, and prints the --expect spec to hand
to frame_line_audit.py for any edge that ends in frame, so the pixel probe and the scene truth can be compared rather
than assumed to agree.

It also reports each corner's uv.y and the material opacity, because alpha matters as much as geometry: bg_reef's
shader multiplies alpha by smoothstep(0.0, 0.22, vReefUv.y), so its BOTTOM edge is painted to nothing and cannot read
as an edge even when it is in frame. That is stated, not used to acquit anything - an edge with geometry but no
measured pixel step still needs the eye.

Report-only. It convicts nothing: the output is a list of places to look, and the verdict stays with the human eye
on a frame (FISH-ART-10 E1 ruling, plus this round's measurement that side-of-line texture does not separate).

usage:
    python3 tools/webgl/pilot/plane_edge_trace.py                       # views from shots/WIT-B-manifest.json
    python3 tools/webgl/pilot/plane_edge_trace.py --manifest shots/WIT-A-manifest.json --json
"""
import argparse
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.normpath(os.path.join(HERE, "..", "shots"))
DEFAULT_URL = "http://127.0.0.1:8091/tools/webgl/"
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader"]

# The law is about things WE placed. Fish, coral and rock meshes are content, so they are matched by object type
# (flat quads) or by being drawn translucent, which is how a decorative sheet is built.
TRACE = r"""
([border, FW, FH]) => {
  const scene = window.__scene, cam = window.__camera;
  if (!scene || !cam) return {error: 'window.__scene / __camera missing'};
  scene.updateMatrixWorld(true);
  const view = cam.matrixWorld.clone().invert();
  const V = view.elements, P = cam.projectionMatrix.elements;
  const mul = (m, x, y, z) => [
    m[0]*x + m[4]*y + m[8]*z + m[12], m[1]*x + m[5]*y + m[9]*z + m[13],
    m[2]*x + m[6]*y + m[10]*z + m[14], m[3]*x + m[7]*y + m[11]*z + m[15]];
  const W = FW, H = FH;                                      // the frame the shot was taken at, not the live canvas
  const sheets = [];
  scene.traverse(o => {
    if (!o.isMesh || !o.geometry) return;
    const m = Array.isArray(o.material) ? o.material[0] : o.material;
    if (!m) return;
    const quad = o.geometry.type === 'PlaneGeometry';
    const translucent = m.transparent === true && m.opacity !== undefined && m.opacity < 1;
    if (!quad && !translucent) return;
    const g = o.geometry;
    if (!g.boundingBox) g.computeBoundingBox();
    const bb = g.boundingBox, uvAttr = g.attributes && g.attributes.uv;
    const lx = [bb.min.x, bb.max.x], ly = [bb.min.y, bb.max.y], z = (bb.min.z + bb.max.z) / 2;
    const cornerIdx = [[0,0],[1,0],[1,1],[0,1]];       // (x,y) corners in the plane's own frame
    const E = o.matrixWorld.elements;
    const worldOf = (x, y) => { const c = mul(E, x, y, z); return [c[0], c[1], c[2]]; };
    const s3 = new bb.max.constructor(); bb.getSize(s3);
    sheets.push({
      name: o.name || '(unnamed)', type: o.geometry.type, visible: o.visible,
      parent: (o.parent && o.parent.name) || '',
      verts: g.attributes.position.count,
      params: g.parameters ? JSON.stringify(g.parameters) : '',
      mat: m.type, opacity: m.opacity === undefined ? null : Math.round(m.opacity * 1000) / 1000,
      transparent: !!m.transparent, depthWrite: m.depthWrite === undefined ? null : m.depthWrite,
      color: m.color ? m.color.getHexString() : null, hasMap: !!m.map, fog: !!m.fog,
      worldPos: [o.position.x, o.position.y, o.position.z].map(v => Math.round(v * 100) / 100),
      worldSize: (function () {
        const s = new (bb.max.constructor)(); bb.getSize(s);
        const w = new o.matrixWorld.constructor().copy(o.matrixWorld);
        return [Math.round(s.x * Math.abs(o.scale.x) * 100) / 100, Math.round(s.y * Math.abs(o.scale.y) * 100) / 100];
      })(),
      // uv is read by LOOKING UP the vertex nearest each corner, not by assuming PlaneGeometry's vertex order:
      // the first version paired corner k with vertex k and so reported uv.y values that were simply wrong, which
      // matters because the alpha fade is a function of uv.y (an edge believed faded may be full alpha).
      uvAtCorner: cornerIdx.map(([ix, iy]) => {
        if (!uvAttr) return null;
        const posA = g.attributes.position;
        let best = 0, bd = 1e18;
        for (let j = 0; j < posA.count; j++) {
          const d = Math.pow(posA.getX(j) - lx[ix], 2) + Math.pow(posA.getY(j) - ly[iy], 2);
          if (d < bd) { bd = d; best = j; }
        }
        return [Math.round(uvAttr.getX(best) * 100) / 100, Math.round(uvAttr.getY(best) * 100) / 100];
      }),
      cornerWorld: cornerIdx.map(([ix, iy]) => worldOf(lx[ix], ly[iy]).map(v => Math.round(v * 100) / 100)),
    });
  });
  // project with the camera's CURRENT transform, in the page's own pixel space
  // cam.viewport is {0,0,0,0} unless the app set one, and the first version of this script read it as the frame
  // size: every projected corner then collapsed onto 0 and all twelve edges classified as "LEAVES 0 px". The frame
  // size is the shot size, which the caller passes from the manifest.
  const vp = {z: W, w: H};
  const px = (world) => {
    const v = mul(V, world[0], world[1], world[2]);
    const clip = mul(P, v[0], v[1], v[2]);
    const w = clip[3];
    if (!(w > 1e-6)) return null;                       // behind the camera
    return [((clip[0] / w) * 0.5 + 0.5) * vp.z, (1 - ((clip[1] / w) * 0.5 + 0.5)) * vp.w];
  };
  sheets.forEach(s => {
    s.cornerScreen = s.cornerWorld.map(px);
    const inFrame = p => p && p[0] >= border && p[1] >= border && p[0] <= vp.z - border && p[1] <= vp.w - border;
    s.corners_in_frame = s.cornerScreen.map(p => !!inFrame(p));
    s.edges = [];
    for (let k = 0; k < 4; k++) {
      const a = s.cornerScreen[k], b = s.cornerScreen[(k + 1) % 4];
      const ai = inFrame(a), bi = inFrame(b);
      let cls;
      if (!a || !b) cls = 'BEHIND CAMERA';
      else if (ai && bi) cls = 'ENDS IN FRAME';
      else {
        // does the segment actually cross the picture, or sit outside it?
        const x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]);
        const y0 = Math.min(a[1], b[1]), y1 = Math.max(a[1], b[1]);
        cls = (x1 < -border || x0 > vp.z + border || y1 < -border || y0 > vp.w + border)
              ? 'OFF-FRAME' : 'LEAVES';
      }
      const len = a && b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0;
      s.edges.push({k, cls, len_px: Math.round(len), a: a && a.map(v => Math.round(v)),
                    b: b && b.map(v => Math.round(v)),
                    uv_a: s.uvAtCorner[k], uv_b: s.uvAtCorner[(k + 1) % 4],
                    // which end of the source image this edge is: a faded end cannot read as an edge
                    at_uv_y: [s.uvAtCorner[k] && s.uvAtCorner[k][1], s.uvAtCorner[(k + 1) % 4] && s.uvAtCorner[(k + 1) % 4][1]],
                    in_frame: [ai, bi]});
    }
  });
  return {sheets, viewport: [vp.z, vp.w], cam: [cam.position.x, cam.position.y, cam.position.z]};
}
"""


def label(edge):
    ys = [v for v in edge["at_uv_y"] if v is not None]
    src = ""
    if ys and max(ys) <= 0.25:
        src = "  (alpha-faded end, uv.y<=0.22: painted to nothing)"
    elif ys and min(ys) >= 0.75:
        src = "  (top of the source image, full alpha)"
    return src


def expect_spec(shot, e):
    return "%s:%d,%d,%d,%d" % (os.path.basename(shot).replace(".png", ""), e["a"][0], e["a"][1], e["b"][0],
                              e["b"][1])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--manifest", default=os.path.join(SHOTS, "WIT-B-manifest.json"),
                    help="a witness_pass manifest: the views to re-create, with their recorded cameras")
    ap.add_argument("--border", type=float, default=2.0, help="px inside the picture still counts as in frame")
    ap.add_argument("--set-width", nargs=2, type=float, default=None, metavar=("WIDTH", "HEIGHT"),
                    help="WHAT-IF ONLY: scale the translucent bg layer to this world size in the live page and "
                         "trace that, without touching any file (it prints an EXPERIMENT banner so a what-if can "
                         "never be quoted as a measurement of what ships)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not os.path.exists(a.manifest):
        print("no manifest at %s - run pilot/witness_pass.py first" % a.manifest, file=sys.stderr)
        return 2
    rows = json.load(open(a.manifest, encoding="utf8"))
    out = []
    flagged = 0
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.goto(a.url, wait_until="load", timeout=120000)
        pg.wait_for_timeout(5000)
        if a.set_width:
            got = pg.evaluate("""([w, h] ) => {
              let n = 0;
              window.__scene.traverse(o => {
                if (!o.isMesh || !o.geometry || o.geometry.type !== 'PlaneGeometry') return;
                const m = o.material, p = o.geometry.parameters || {};
                if (!m || !m.transparent || !(m.opacity < 1) || !p.width) return;
                o.scale.x = w / p.width; o.scale.y = h / p.height; o.updateMatrixWorld(true); n++;
              });
              window.__composer.render();
              return n;
            }""", [a.set_width[0], a.set_width[1]])
            print("!!! EXPERIMENT, NOT A MEASUREMENT OF SHIPPED CODE: the translucent bg layer was rescaled to "
                  "%.1f x %.2f in the live page (%d mesh). No file was edited; the shot is not a production frame."
                  % (a.set_width[0], a.set_width[1], got))
        for row in rows:
            cam_pos = row.get("camera_pos")
            look = row.get("camera_look_at") or [0, 0, -4]
            if not cam_pos:
                print("%-14s no camera recorded in the manifest, skipped" % row.get("view"))
                continue
            size = row.get("size") or [1280, 800]
            pg.evaluate("([w,h]) => window.setShotSize(w, h)", [size[0], size[1]])
            pg.evaluate("""([pos, look]) => {
              window.pauseAll(true);
              const cam = window.__camera;
              cam.position.set(pos[0], pos[1], pos[2]);
              cam.lookAt(look[0], look[1], look[2]);
              cam.updateProjectionMatrix();
              window.__composer.render();
            }""", [cam_pos, look])
            pg.wait_for_timeout(400)
            r = pg.evaluate(TRACE, [a.border, size[0], size[1]])
            if r.get("error"):
                print("ERROR: %s" % r["error"], file=sys.stderr)
                b.close()
                return 1
            view = row.get("view")
            print("=== view %-12s camera %s  viewport %dx%d  ->  %d sheet-like objects"
                  % (view, cam_pos, r["viewport"][0], r["viewport"][1], len(r["sheets"])))
            for s in r["sheets"]:
                n_bad = len([e for e in s["edges"] if e["cls"] == "ENDS IN FRAME"])
                if n_bad:
                    flagged += 1
                print("  %-14s %-14s %-22s opacity %-5s map=%-5s fog=%-5s world size %s at %s%s"
                      % (s["name"], s["mat"], s["params"][:22], s["opacity"], s["hasMap"], s["fog"], s["worldSize"],
                         s["worldPos"], "  <== %d EDGE(S) END IN FRAME" % n_bad if n_bad else ""))
                for e in s["edges"]:
                    print("      edge %d (%s..%s uv y %s)  %-14s %5s px%s"
                          % (e["k"], e["a"], e["b"], e["at_uv_y"], e["cls"], e["len_px"], label(e)))
                    if e["cls"] == "ENDS IN FRAME" and e["a"] and e["b"]:
                        print("        check the pixels: frame_line_audit.py --frames %s --expect %s"
                              % (os.path.basename(row["shot"]).replace(".png", ""), expect_spec(row["shot"], e)))
            out.append({"view": view, "shot": row["shot"], "camera_pos": cam_pos, "trace": r})
        b.close()
    print("\nSCENE-TRUTH ROLL-UP: %d sheet(s) have an edge that ends inside the frame (%d view(s) traced). "
          "Report only: an edge ending in frame is a fault only if the eye says it reads as a plane edge."
          % (flagged, len(out)))
    if a.json:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
