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
  // How far a whole edge sits from the picture, in px, signed: NEGATIVE when the edge is fully outside (the safe
  // side, and the number says by how much it is safe), POSITIVE when it is fully inside (a violation, and the number
  // says how deep), 0 when it crosses a border (cropped by the tank, which the law allows). Measuring the margin and
  // not just the class is what makes a width choice auditable: an edge that clears the frame by 3 px is not a pass,
  // it is a fault waiting for the next camera tweak.
  const outsideDist = (p) => {
    const dx = Math.max(border - p[0], p[0] - (vp.z - border), 0);
    const dy = Math.max(border - p[1], p[1] - (vp.w - border), 0);
    return Math.hypot(dx, dy);
  };
  const inset = (p) => Math.min(p[0] - border, vp.z - border - p[0], p[1] - border, vp.w - border - p[1]);
  const distPointSeg = (p, a, b) => {
    const vx = b[0] - a[0], vy = b[1] - a[1];
    const LL = vx * vx + vy * vy;
    const t = LL > 0 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / LL)) : 0;
    return Math.hypot(p[0] - (a[0] + t * vx), p[1] - (a[1] + t * vy));
  };
  const margin = (a, b) => {
    const inA = a[0] >= border && a[0] <= vp.z - border && a[1] >= border && a[1] <= vp.w - border;
    const inB = b[0] >= border && b[0] <= vp.z - border && b[1] >= border && b[1] <= vp.w - border;
    if (inA && inB) return Math.min(inset(a), inset(b));
    if (inA || inB) return 0;                       // it crosses a border: cropped, which is allowed
    // fully outside: segment vs rect. If it crosses no rect edge, the closest approach is a rect corner to the
    // segment or an endpoint to the rect.
    const corners = [[border, border], [vp.z - border, border], [vp.z - border, vp.w - border], [border, vp.w - border]];
    const cross = (p1, p2, p3, p4) => {
      const d = (p2[0] - p1[0]) * (p4[1] - p3[1]) - (p2[1] - p1[1]) * (p4[0] - p3[0]);
      if (Math.abs(d) < 1e-9) return false;
      const t = ((p3[0] - p1[0]) * (p4[1] - p3[1]) - (p3[1] - p1[1]) * (p4[0] - p3[0])) / d;
      const u = ((p3[0] - p1[0]) * (p2[1] - p1[1]) - (p3[1] - p1[1]) * (p2[0] - p1[0])) / d;
      return t >= 0 && t <= 1 && u >= 0 && u <= 1;
    };
    for (let i = 0; i < 4; i++)
      if (cross(a, b, corners[i], corners[(i + 1) % 4])) return 0;
    let best = Infinity;
    for (const c of corners) best = Math.min(best, distPointSeg(c, a, b));
    best = Math.min(best, outsideDist(a), outsideDist(b));
    return -best;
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
                    margin_px: a && b ? Math.round(margin(a, b)) : null,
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
    ap.add_argument("--widths", default=None,
                    help="WHAT-IF SWEEP: re-trace every view at each comma-separated world width (the shipped 120 "
                         "included for comparison) and print the margin table - how far each sheet's nearest edge "
                         "sits from the picture, per view. Reloads the page per width, because leaking a rescaled "
                         "sheet from one pass into the next is how the first A/B lied about a 'shipped' tile")
    ap.add_argument("--with-presets", action="store_true",
                    help="also trace the studio's own preset cameras (main.js:487 bake, main.js:490 studio preview), "
                         "not only the witness views")
    ap.add_argument("--only", default=None,
                    help="trace only these comma-separated view names (a full sweep is minutes per width on a "
                         "software rasteriser; this makes a one-view tolerance run affordable)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not os.path.exists(a.manifest):
        print("no manifest at %s - run pilot/witness_pass.py first" % a.manifest, file=sys.stderr)
        return 2
    rows = json.load(open(a.manifest, encoding="utf8"))
    views = []
    for row in rows:
        if not row.get("camera_pos"):
            # WIT-A's manifest predates the camera fields, so this trace only ever acquitted the cameras that were
            # recorded. Saying so out loud is the difference between a pass and a gap in coverage.
            print("note: view %s has no camera_pos in %s - not traced, coverage gap"
                  % (row.get("view"), os.path.basename(a.manifest)))
            continue
        views.append({"name": row.get("view"), "cam": row["camera_pos"],
                      "look": row.get("camera_look_at") or [0, 0, -4], "size": row.get("size") or [1280, 800],
                      "shot": row.get("shot", "")})
    if a.with_presets:
        # the studio's own cameras, read out of the source, not invented: main.js:487 is the single-fish bake camera
        # and main.js:490 the studio preview. Both sit far closer to the tank than any witness view, so they see the
        # far sheet at a much wider angle - which is exactly the case that can put an edge inside the picture.
        # the bake camera really renders at 1920x1080, but this is a software rasteriser and that frame is the whole
        # sweep's cost; the margin only needs the same ASPECT, so 16:9 at 1600x900
        views.append({"name": "preset-bake", "cam": [0, 0.3, 5], "look": [0, 0, -4], "size": [1600, 900],
                      "shot": "main.js:487", "src": True})
        views.append({"name": "preset-studio", "cam": [0, 2.2, 11], "look": [0, 0, -4], "size": [1280, 800],
                      "shot": "main.js:490", "src": True})

    if a.only:
        keep = [n.strip() for n in a.only.split(",") if n.strip()]
        views = [v for v in views if v["name"] in keep]
        if not views:
            print("--only %r matched no view in %s" % (a.only, os.path.basename(a.manifest)), file=sys.stderr)
            return 2

    if a.widths:
        # announced before the browser even starts: a WHAT-IF sweep runs for minutes, and a silent log is how a live
        # measurement gets mistaken for a hang and killed
        print("WHAT-IF SWEEP, no file edited: %d width(s) x %d view(s); only a 120 row measures what ships"
              % (len([w for w in a.widths.split(",") if w.strip()]), len(views)))

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        if a.widths:
            widths = [float(w) for w in a.widths.split(",") if w.strip()]
            table = []
            for w in widths:
                # a fresh page per width: the leaked-scale bug is measured, not hypothetical
                pg.goto(a.url, wait_until="load", timeout=120000)
                pg.wait_for_timeout(5000)
                got = pg.evaluate("""(w) => {
                  let n = 0;
                  window.__scene.traverse(o => {
                    if (!o.isMesh || !o.geometry || o.geometry.type !== 'PlaneGeometry') return;
                    const m = o.material, p = o.geometry.parameters || {};
                    if (!m || !m.transparent || !(m.opacity < 1) || !p.width) return;
                    o.scale.setScalar(w / p.width); o.updateMatrixWorld(true); n++;
                  });
                  window.__composer.render();
                  return n;
                }""", w)
                if got != 1:
                    print("ERROR: expected exactly 1 translucent sheet to rescale, rescaled %d" % got, file=sys.stderr)
                    b.close()
                    return 1
                for v in views:
                    rec = trace_one(pg, v, a, detail=False)
                    if "error" in rec:
                        print("ERROR: %s" % rec["error"], file=sys.stderr)
                        b.close()
                        return 1
                    sheet = nearest_bg_sheet(rec["trace"])
                    table.append({"width": w, "view": v["name"], "shipped": abs(w - 120) < 0.01, **sheet})
                # print the pass as it lands: a sweep that is silent for minutes is indistinguishable from a hang,
                # and a lane that looks hung gets killed mid-run, which is how measurements get lost
                bad = [t["view"] for t in table if t["width"] == w and t["n_in_frame"]]
                print("width %-6.0f %d view(s) traced, %d with a sheet edge inside the frame%s"
                      % (w, len([t for t in table if t["width"] == w]), len(bad),
                         (" (" + ", ".join(bad) + ")") if bad else ""), flush=True)
            print("\nMARGIN TABLE - the far sheet's standing per camera. depth = how deep an edge sits INSIDE the "
                  "picture (0 = compliant). side = the same physical side edge across every width, signed: + inside, "
                  "0 sitting on the border (cropped), - outside by that many px of margin.\n")
            print("%-8s %-14s %-9s %-8s %s" % ("width", "view", "in-frame", "depth", "side edge (px)"))
            for t in table:
                side = ("%+d" % t["side_signed_px"]) if t["side_signed_px"] is not None else "n/a"
                print("%-8.0f %-14s %-9s %-8s %-14s %s" % (t["width"], t["view"], t["n_in_frame"], t["depth_px"],
                                                           side, "<-- SHIPPED" if t["shipped"] else ""))
            worst = {}
            for t in table:
                key = t["width"]
                bad = t["n_in_frame"] > 0
                cur = worst.get(key, 0)
                worst[key] = cur + (1 if bad else 0)
            print("\nSWEEP ROLL-UP: %s" % "; ".join("%.0f wide -> %d view(s) with a sheet edge inside the picture"
                                                   % (k, worst[k]) for k in sorted(worst)))
            if a.json:
                print(json.dumps(table))
            b.close()
            return 0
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
        out = []
        flagged = 0
        for v in views:
            rec = trace_one(pg, v, a, detail=True)
            if "error" in rec:
                print("ERROR: %s" % rec["error"], file=sys.stderr)
                b.close()
                return 1
            r = rec["trace"]
            n_view = 0
            for s in r["sheets"]:
                n_bad = len([e for e in s["edges"] if e["cls"] == "ENDS IN FRAME"])
                if n_bad:
                    flagged += 1
                    n_view += 1
                print("  %-14s %-14s %-22s opacity %-5s map=%-5s fog=%-5s world size %s at %s%s"
                      % (s["name"], s["mat"], s["params"][:22], s["opacity"], s["hasMap"], s["fog"], s["worldSize"],
                         s["worldPos"], "  <== %d EDGE(S) END IN FRAME" % n_bad if n_bad else ""))
                for e in s["edges"]:
                    print("      edge %d (%s..%s uv y %s)  %-14s %5s px  margin %+6.0f px%s"
                          % (e["k"], e["a"], e["b"], e["at_uv_y"], e["cls"], e["len_px"], e["margin_px"]
                             if e["margin_px"] is not None else 0, label(e)))
                    if e["cls"] == "ENDS IN FRAME" and e["a"] and e["b"] and v["shot"].endswith(".png"):
                        print("        check the pixels: frame_line_audit.py --frames %s --expect %s"
                              % (v["name"], expect_spec(v["shot"], e)))
            out.append({"view": v["name"], "shot": v["shot"], "camera_pos": v["cam"], "trace": r})
        b.close()
    print("\nSCENE-TRUTH ROLL-UP: %d sheet(s) have an edge that ends inside the frame (%d view(s) traced). "
          "Report only: an edge ending in frame is a fault only if the eye says it reads as a plane edge."
          % (flagged, len(out)))
    if a.json:
        print(json.dumps(out))
    return 0


SET_CAM = """([pos, look, w, h]) => {
  window.pauseAll(true);
  window.setShotSize(w, h);
  const cam = window.__camera;
  cam.position.set(pos[0], pos[1], pos[2]);
  cam.lookAt(look[0], look[1], look[2]);
  cam.updateProjectionMatrix();
  window.__composer.render();
}"""


def trace_one(pg, v, a, detail=True):
    """Set the camera to one view and trace it. Returns {trace} or {error}."""
    pg.evaluate(SET_CAM, [v["cam"], v["look"], v["size"][0], v["size"][1]])
    pg.wait_for_timeout(400)
    r = pg.evaluate(TRACE, [a.border, v["size"][0], v["size"][1]])
    if r.get("error"):
        return r
    if detail:
        print("=== view %-14s camera %s  viewport %dx%d  ->  %d sheet-like objects"
              % (v["name"], v["cam"], r["viewport"][0], r["viewport"][1], len(r["sheets"])))
    return {"trace": r}


def nearest_bg_sheet(trace):
    """The translucent far sheet's standing per view.

    Two numbers, not one. `depth_px` is how deep an edge that ENDS IN FRAME sits inside the picture - that is the
    fault, and 0 means compliant. `clearance_px` is how far the nearest fully-outside edge sits OUTSIDE the border -
    that is the safety margin of a compliant sheet. They cannot be collapsed into one signed column: an edge that is
    CROPPED by the picture (LEAVES, the allowed case) touches the border by definition, so a single "nearest edge to
    the frame" figure reads 0 for almost every sheet in every view and says nothing. The first version of this did
    exactly that, and printed +0 down a whole table.
    """
    best = None
    for s in trace["sheets"]:
        if not (s["transparent"] and s["opacity"] is not None and s["opacity"] < 1):
            continue
        edges = s["edges"]
        inside = [e["margin_px"] for e in edges if e["cls"] == "ENDS IN FRAME" and e["margin_px"] is not None]
        # the SIDES, specifically: the top and bottom of this layer are always cropped by the picture, so a margin
        # taken over all four edges reports the distance to some unrelated far edge (the first version printed 2043
        # px of "clearance" for a sheet whose side edge was sitting on the border). A side edge is one whose two
        # corners are at opposite ends of the source image's height.
        sides = [e for e in edges if e["at_uv_y"][0] is not None and e["at_uv_y"][1] is not None
                 and abs(e["at_uv_y"][0] - e["at_uv_y"][1]) > 0.5 and e["margin_px"] is not None]
        rec = {"n_in_frame": len(inside),
               "depth_px": max(inside) if inside else 0,
               "side_signed_px": max([e["margin_px"] for e in sides]) if sides else None}
        if best is None or rec["depth_px"] > best["depth_px"]:
            best = rec
    return best or {"n_in_frame": 0, "depth_px": 0, "side_signed_px": None}


if __name__ == "__main__":
    sys.exit(main())
