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
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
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
      name: o.name || '(unnamed)', type: o.geometry.type, visible: o.visible, uuid: o.uuid,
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


READ_LUMA = """
() => {
  // RENDER, READ, RENDER AGAIN, UNTIL TWO READS AGREE EXACTLY - and report how long that took.
  // Two separate reasons, both measured 2026-12-06. (1) preserveDrawingBuffer: false, so a read that is not preceded
  // by a render in the same task comes back BLACK; that fault once made a probe report that the tank had no shadows at
  // all. (2) A loop is kept as a CONTROL, not as a cure: `frozen_frame_staleness.py` measured that the shipped
  // composer does NOT hold the previous frame - at rest, and right after a pass toggle, and right after hiding or
  // restoring this sheet, consecutive reads agree exactly (0.0 luma over 0 px), and `renders: 2` below therefore
  // means "the first two reads already agreed", which is the good case. An earlier note here blamed a stale
  // GTAOPass on the strength of a run that had RenderPass disabled, i.e. drew no frame at all; see
  // pilot/fixtures/frozen_frame_staleness_v1.txt. What this loop does catch is a black or still-drifting read, so it
  // stays. The residual is returned rather than assumed: an instrument that cannot tell a settled frame from a
  // drifting one is not allowed to quote either. Up to 4 renders, and the caller decides what an unsettled read is
  // worth.
  const grab = () => {
    window.__composer.render();
    const cv = window.__renderer.domElement;
    const oc = new OffscreenCanvas(cv.width, cv.height);
    const cx = oc.getContext('2d', { willReadFrequently: true });
    cx.drawImage(cv, 0, 0);
    const d = cx.getImageData(0, 0, oc.width, oc.height).data;
    const L = new Float32Array(oc.width * oc.height);
    for (let i = 0, j = 0; i < d.length; i += 4, j++)
      L[j] = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
    return { w: oc.width, h: oc.height, L: L };
  };
  let prev = grab();
  let m = null;
  for (let k = 2; k <= 4; k++) {
    const cur = grab();
    m = 0;
    for (let i = 0; i < cur.L.length; i++) { const q = Math.abs(cur.L[i] - prev.L[i]); if (q > m) m = q; }
    if (m === 0) return { w: cur.w, h: cur.h, L: Array.from(cur.L), renders: k, settle_max_delta: 0, settled: true };
    prev = cur;
  }
  return { w: prev.w, h: prev.h, L: Array.from(prev.L), renders: 4, settle_max_delta: m, settled: false };
}
"""


SET_SHEET_VISIBLE = """
([uuid, vis]) => {
  let n = 0;
  window.__scene.traverse(o => { if (o.uuid === uuid) { o.visible = vis; n++; } });
  window.__composer.render();
  return n;
}
"""

RESCALE_BG = """
(w) => {
  let n = 0, before = null;
  window.__scene.traverse(o => {
    if (!o.isMesh || !o.geometry || o.geometry.type !== 'PlaneGeometry') return;
    const m = o.material, p = o.geometry.parameters || {};
    if (!m || !m.transparent || !(m.opacity < 1) || !p.width) return;
    before = o.scale.x;
    o.scale.setScalar(w / p.width); o.updateMatrixWorld(true); n++;
  });
  window.__composer.render();
  return {n: n, had_scale: before};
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


def save_frame(pg, tag, name, timeout_s=15.0):
    """Ask the page for a PNG of the current frame and wait for it to land in shots/.

    Uses the studio's own grab(name) handle (main.js:618): it renders once more and POSTs the frame to the same-origin
    /save_shot, which writes tools/webgl/shots/<name>.png. A SETTLED frame is safe to re-render - that is the whole
    point of settling - and going through the page's own handle means the probe does not invent a second capture path
    that could disagree with what a human sees in the studio.
    """
    pg.evaluate("(n) => window.grab(n)", "%s-%s" % (tag, name))
    path = os.path.join(SHOTS, "%s-%s.png" % (tag, name))
    waited = 0.0
    while not os.path.exists(path) and waited < timeout_s:
        time.sleep(0.25)
        waited += 0.25
    if not os.path.exists(path):
        print("  !! frame %s-%s.png never arrived (%.0fs): the panel cannot be built from this run"
              % (tag, name, timeout_s))
        return None
    return path


def settled_read(pg, label, log):
    """One --cost-ab read, plus the proof that it is the frame and not a half-settled one."""
    r = pg.evaluate(READ_LUMA)
    log.append({"read": label, "renders": r.get("renders"), "settle_max_delta": r.get("settle_max_delta"),
                "settled": bool(r.get("settled"))})
    if not r.get("settled"):
        print("  !! read '%s' did NOT settle in %s renders (residual %s luma): anything measured against it is "
              "unusable" % (label, r.get("renders"), r.get("settle_max_delta")))
    return r


def strip_stats(A, B, W, H, edge, strip):
    """Luma statistics in a band straddling one projected edge, split by side.

    D = A - B is the sheet's own contribution (the same frame with it drawn, against it hidden), so it is exactly 0
    beyond the edge by construction and needs no threshold. The side test uses the sheet's projected centroid: the
    half that contains the sheet is the half the picture is paying for.
    """
    ax, ay = edge["a"]
    bx, by = edge["b"]
    dx, dy = bx - ax, by - ay
    LL = dx * dx + dy * dy or 1.0
    # a normal to the edge, in screen px
    nx, ny = -dy, dx
    nl = (nx * nx + ny * ny) ** 0.5 or 1.0
    nx, ny = nx / nl, ny / nl
    cx = sum(p[0] for p in edge["centroid"]) / 4.0
    cy = sum(p[1] for p in edge["centroid"]) / 4.0
    inside_sign = 1.0 if ((cx - ax) * nx + (cy - ay) * ny) >= 0 else -1.0
    y0, y1 = min(ay, by), max(ay, by)
    n_in = n_out = 0
    s_in = s_out = 0.0
    worst = 0.0
    for j in range(H):
        if not (y0 - 2 <= j <= y1 + 2):
            continue
        y = j + 0.5
        for i in range(W):
            x = i + 0.5
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / LL))
            d = ((x - (ax + t * dx)) ** 2 + (y - (ay + t * dy)) ** 2) ** 0.5
            if d > strip:
                continue
            k = j * W + i
            delta = A[k] - B[k]
            side = 1.0 if ((x - ax) * nx + (y - ay) * ny) * inside_sign > 0 else -1.0
            if side > 0:
                n_in += 1
                s_in += delta
                worst = max(worst, abs(delta))
            else:
                n_out += 1
                s_out += delta
    return {"strip_px": strip, "px_under_sheet": n_in, "px_beyond_edge": n_out,
            "lift_under_sheet": round(s_in / n_in, 3) if n_in else None,
            "lift_beyond_edge": round(s_out / n_out, 3) if n_out else None,
            "step_across_edge": round(s_in / n_in - s_out / n_out, 3) if n_in and n_out else None,
            "max_abs_under_sheet": round(worst, 2)}


def column_steps(A, W, H, edge):
    """How much does an ordinary column of this picture step? The control for 'the sheet edge is invisible'.

    The claim to be tested is that 0.34 luma is below what the eye is already given for free. So measure the free
    sample: the mean luma of each column inside the same row band, and the largest step between neighbours. Any
    content edge (coral against sand) will beat the sheet's edge by a wide margin, which is the honest comparison.
    """
    y0, y1 = int(min(edge["a"][1], edge["b"][1])), int(max(edge["a"][1], edge["b"][1]))
    prof = []
    for i in range(W):
        s = 0.0
        for j in range(y0, y1 + 1):
            s += A[j * W + i]
        prof.append(s / max(1, y1 - y0 + 1))
    steps = sorted(abs(prof[i + 1] - prof[i]) for i in range(W - 1))
    n = len(steps)
    return {"band_rows": [y0, y1], "columns": W,
            "adjacent_column_step_p50": round(steps[n // 2], 2),
            "adjacent_column_step_p99": round(steps[min(n - 1, int(n * 0.99))], 2),
            "adjacent_column_step_max": round(steps[-1], 2)}


def full_frame_delta(A, C):
    d = sorted(abs(a - c) for a, c in zip(A, C))
    n = len(d)
    return {"mean": round(sum(d) / n, 3), "p50": round(d[n // 2], 2),
            "p99": round(d[min(n - 1, int(n * 0.99))], 2), "max": round(d[-1], 2),
            "px_changed": sum(1 for x in d if x > 0.5)}


def pick_edge(r):
    """The far sheet's worst side edge that ENDS IN FRAME, with the sheet's corners for the side test."""
    best = None
    for s in r["sheets"]:
        if not (s["transparent"] and s["opacity"] is not None and s["opacity"] < 1):
            continue
        for e in s["edges"]:
            if e["cls"] != "ENDS IN FRAME" or e["margin_px"] is None:
                continue
            if not (e["at_uv_y"][0] is not None and e["at_uv_y"][1] is not None
                    and abs(e["at_uv_y"][0] - e["at_uv_y"][1]) > 0.5):
                continue        # a top or bottom edge: always cropped, not the standing side edge
            if best and best["edge"]["margin_px"] >= e["margin_px"]:
                continue
            corners = [p for p in (s.get("cornerScreen") or []) if p]
            if len(corners) < 2:
                continue      # cannot tell which side of the edge the sheet is on
            best = {"sheet": s, "edge": dict(e, centroid=corners)}
    return best


def cost_ab(pg, v, a):
    """One session, one view: what the far sheet costs the picture, measured against the same frame without it."""
    r = trace_one(pg, v, a, detail=False)
    if "error" in r:
        print("cost-ab: NOT MEASURED - %s" % r["error"])
        return None
    pick = pick_edge(r["trace"])
    if not pick:
        print("cost-ab: NO ENDS-IN-FRAME side edge for view %s - nothing to price. That is a pass for this view, "
              "not a gap: re-run --only %s" % (v["name"], v["name"]))
        return None
    sheet, edge = pick["sheet"], pick["edge"]
    print("cost-ab: pricing view %s  sheet '%s' opacity %s at z %s  edge %d,%d -> %d,%d (%d px, %d px inside the "
          "frame)"
          % (v["name"], sheet["name"], sheet["opacity"], sheet["worldPos"][2], edge["a"][0], edge["a"][1],
             edge["b"][0], edge["b"][1], edge["len_px"], edge["margin_px"]))
    reads = []
    frames = []
    A = settled_read(pg, "shipped", reads)
    if a.cost_ab_frames:
        frames.append({"read": "shipped", "path": save_frame(pg, a.cost_ab_frames, "shipped")})
    H, W = A["h"], A["w"]
    if [W, H] != list(a_frame(v)):
        print("cost-ab: NOT MEASURED - frame read %dx%d, view asked for %dx%d" % (W, H, a_frame(v)[0], a_frame(v)[1]))
        return None
    n = pg.evaluate(SET_SHEET_VISIBLE, [sheet["uuid"], False])
    if n != 1:
        print("cost-ab: NOT MEASURED - hiding the sheet by uuid touched %d objects (want 1)" % n)
        return None
    B = settled_read(pg, "sheet hidden", reads)
    if a.cost_ab_frames:
        frames.append({"read": "sheet hidden",
                       "path": save_frame(pg, a.cost_ab_frames, "sheet-off")})
    pg.evaluate(SET_SHEET_VISIBLE, [sheet["uuid"], True])
    A2 = settled_read(pg, "sheet restored", reads)
    restore = sum(abs(x - y) for x, y in zip(A["L"], A2["L"])) / (H * W)
    rep = sum(abs(x - y) for x, y in zip(A["L"], B["L"])) / (H * W)
    strip = strip_stats(A["L"], B["L"], W, H, edge, a.strip)
    ctrl = column_steps(A["L"], W, H, edge)
    print("  settling: %s" % "; ".join("%s %s renders, residual %s"
                                       % (r["read"], r["renders"], r["settle_max_delta"]) for r in reads))
    if any(not r["settled"] for r in reads):
        print("  !! UNSETTLED READ: the frame was still moving after 4 renders, so the luma figures below are the "
              "instrument, not the tank")
    print("  control: sheet hidden moved the whole frame by %.3f luma mean (a dead toggle reads 0.000)" % rep)
    print("  control: sheet restored, frame back to %.4f luma of the first read" % restore)
    print("  under the sheet, %d px within %d px of the edge: the sheet moves the picture by %s luma mean "
          "(negative = it darkens it), worst %s luma"
          % (strip["px_under_sheet"], strip["strip_px"], strip["lift_under_sheet"],
             strip["max_abs_under_sheet"]))
    print("  beyond the edge, %d px: %s luma (this is the open sand the sheet does not reach, so it must read 0)"
          % (strip["px_beyond_edge"], strip["lift_beyond_edge"]))
    print("  => the step the eye would have to catch at that edge: %s luma" % strip["step_across_edge"])
    print("  control, same band, no sheet involved: ordinary columns step p50 %s, p99 %s, max %s luma"
          % (ctrl["adjacent_column_step_p50"], ctrl["adjacent_column_step_p99"], ctrl["adjacent_column_step_max"]))
    if a.cost_ab_frames:
        print("  frames: %s" % "; ".join("%s -> %s" % (f["read"], os.path.basename(f["path"] or "(missing)"))
                                         for f in frames))
    out = {"view": v["name"], "frame": [W, H], "reads": reads, "frames": frames,
           "sheet": {k: sheet[k] for k in
                                                          ("name", "uuid", "opacity", "worldPos", "params", "color")},
           "edge": {k: edge[k] for k in ("a", "b", "len_px", "margin_px", "cls", "uv_a", "uv_b")},
           "strip": strip, "column_control": ctrl, "control_hidden_frame_delta": round(rep, 4),
           "control_restore_delta": round(restore, 5), "toggle_objects_touched": n}
    if a.cost_ab_width:
        # the WHAT-IF half: what does the fix (this layer wider, per the comment in water.js) cost the picture?
        got = pg.evaluate(RESCALE_BG, a.cost_ab_width)
        if got["n"] != 1:
            print("  widen cost: NOT MEASURED - rescale touched %d translucent sheets (want 1)" % got["n"])
            return out
        C = settled_read(pg, "widened", reads)
        if a.cost_ab_frames:
            frames.append({"read": "widened",
                           "path": save_frame(pg, a.cost_ab_frames, "widened-%d" % a.cost_ab_width)})
        d = full_frame_delta(A["L"], C["L"])
        print("  what-if %.0f wide (no file edited): the whole frame changes by %s luma mean, p50 %s, p99 %s, max "
              "%s, over %s of %s px"
              % (a.cost_ab_width, d["mean"], d["p50"], d["p99"], d["max"],
               format(d["px_changed"], ","), format(W * H, ",")))
        pg.evaluate(RESCALE_BG, 120.0)
        D = settled_read(pg, "width restored", reads)
        back = sum(abs(x - y) for x, y in zip(A["L"], D["L"])) / (H * W)
        print("  control: rescaled back to 120, frame matches the shipped read to %.4f luma" % back)
        out["widen"] = {"to": a.cost_ab_width, "delta": d, "restore_delta": round(back, 5)}
    return out


def write_cost_record(a, v, out):
    """The fixture a hub card is allowed to quote (AGENTS.md measured-numbers law)."""
    import datetime
    s, c = out["strip"], out["column_control"]
    sh, e = out["sheet"], out["edge"]
    lines = [
        "far reef sheet - what its edge costs the picture, in luma",
        "",
        "command: %s" % " ".join(sys.argv),
        "date:    %s" % datetime.date.today().isoformat(),
        "method:  one frozen session, one camera. Render the frame with the sheet drawn, then with that one sheet",
        "         hidden by object uuid, and take the difference: it is the sheet's own contribution, exactly 0",
        "         where the sheet does not reach, so no threshold decides what counts. Pixels are grouped by side of",
        "         the projected edge, using the sheet's own four projected corners. Render-then-read in one task",
        "         (the studio canvas is preserveDrawingBuffer: false, so a second read comes back black).",
        "         Made by pilot/plane_edge_trace.py --cost-ab. It edits no file; visibility and scale are restored.",
        "",
        "view %s, frame %dx%d, camera %s" % (out["view"], out["frame"][0], out["frame"][1], v["cam"]),
        "sheet: '%s', %s, opacity %s, transparent %s, world position %s, plane %s"
        % (sh["name"], sh["params"], sh["opacity"], True, sh["worldPos"], sh["color"]),
        "edge:  %s, %d,%d -> %d,%d, %d px long, %d px inside the picture"
        % (e["cls"], e["a"][0], e["a"][1], e["b"][0], e["b"][1], e["len_px"], e["margin_px"]),
        "",
        "AT THE EDGE (band +/-%.0f px around it)" % s["strip_px"],
        "  under the sheet: %s px, the sheet moves the picture by %s luma mean (negative = it darkens it), worst %s luma"
        % (format(s["px_under_sheet"], ","), s["lift_under_sheet"], s["max_abs_under_sheet"]),
        "  beyond the edge: %s px, %s luma (open sand the sheet does not reach: this is the half that must read 0)"
        % (format(s["px_beyond_edge"], ","), s["lift_beyond_edge"]),
        "  step across the edge: %s luma - this is the line the law is about" % s["step_across_edge"],
        "",
        "CONTROL, SAME BAND, NO SHEET INVOLVED",
        "  rows %d..%d, %d columns: ordinary adjacent columns of this picture step p50 %s, p99 %s, max %s luma"
        % (c["band_rows"][0], c["band_rows"][1], c["columns"], c["adjacent_column_step_p50"],
           c["adjacent_column_step_p99"], c["adjacent_column_step_max"]),
        "  so the question is not whether an edge exists (the trace says it does) but whether the picture gives the",
        "  eye anything to catch it with at today's opacity. Compare the two numbers above.",
        "",
        "HOW EACH FRAME WAS SETTLED (control, not cure: with any pipeline that draws a frame, consecutive reads of a",
        "  paused scene agree exactly - see pilot/fixtures/frozen_frame_staleness_v1.txt. '2 renders' below is the good",
        "  case: it is the first pair of reads compared, so nothing was discarded.)",
        "  " + "; ".join("%s: %s renders, residual %s luma" % (r["read"], r["renders"], r["settle_max_delta"])
                         for r in out.get("reads", [])),
        "",
        "CONTROLS ON THE INSTRUMENT",
        "  hiding the sheet moved the whole frame by %s luma mean (a dead toggle reads 0.000)"
        % out["control_hidden_frame_delta"],
        "  restoring it returned the frame to %s luma of the first read" % out["control_restore_delta"],
        "  objects touched by the uuid lookup: %d (want 1)" % out["toggle_objects_touched"],
    ]
    if out.get("widen"):
        d = out["widen"]["delta"]
        lines += [
            "",
            "WHAT-IF: THE SAME LAYER %.0f WIDE (live page only, no file edited; the 120 scale is restored and checked)"
            % out["widen"]["to"],
            "  whole-frame difference against the shipped frame: mean %s luma, p50 %s, p99 %s, max %s"
            % (d["mean"], d["p50"], d["p99"], d["max"]),
            "  pixels that moved at all: %s of %s (%.1f%% of the frame)"
            % (format(d["px_changed"], ","), format(out["frame"][0] * out["frame"][1], ","),
               100.0 * d["px_changed"] / (out["frame"][0] * out["frame"][1])),
            "  control: rescaled back to 120, the frame matches the shipped read to %s luma"
            % out["widen"]["restore_delta"],
        ]
    lines += ["",
        "FRAMES SAVED FROM THIS RUN (the evidence panel is built from these bytes):",
        "  " + ("; ".join("%s: %s" % (f["read"], os.path.relpath(f["path"], os.path.join(HERE, "..", "..")))
                          for f in out.get("frames") or [] if f.get("path"))
                or "none (--cost-ab-frames was not given, so this record is numbers only)"),
        "frames: rerun the command above for the same numbers; this file is the numbers, the",
              "hub card is the argument, and both come from the same instrument.", ""]
    with open(a.cost_ab_record, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines))
    print("cost-ab record written to %s" % os.path.relpath(a.cost_ab_record, os.path.join(HERE, "..", "..")))


def a_frame(v):
    return v["size"]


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
    ap.add_argument("--cost-ab", nargs="?", const="corner-left", default=None, metavar="VIEW",
                    help="price the far sheet's edge in luma: same frame with the sheet drawn and without it, "
                         "measured across the edge, against a control of what an ordinary column of this picture "
                         "costs. Defaults to the view where the edge is inside the frame (corner-left).")
    ap.add_argument("--strip", type=float, default=6.0,
                    help="--cost-ab: half-width of the band measured around the edge, in picture px")
    ap.add_argument("--cost-ab-width", type=float, default=None, metavar="140",
                    help="with --cost-ab: also measure the whole-frame cost of rescaling the layer to this width "
                         "(a WHAT-IF in the live page; the scale is restored and checked)")
    ap.add_argument("--cost-ab-frames", default=None, metavar="TAG",
                    help="with --cost-ab: also save the frames the numbers were read from, as shots/TAG-shipped.png "
                         "and shots/TAG-sheet-off.png, through the studio's own grab() handle, so the evidence panel "
                         "is built from the same settled run as the fixture and not from an earlier session")
    ap.add_argument("--cost-ab-record", default=None, metavar="PATH",
                    help="write the --cost-ab measurement to PATH as a plain-text fixture (the numbers a hub card "
                         "is allowed to quote)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.cost_ab_width and not a.cost_ab:
        print("--cost-ab-width only means something with --cost-ab", file=sys.stderr)
        return 2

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
        strip_live_reload(pg, a.url)
        if a.cost_ab:
            v = [x for x in views if x["name"] == a.cost_ab]
            if not v:
                print("--cost-ab %r matched no view in %s (known: %s)"
                      % (a.cost_ab, os.path.basename(a.manifest), ", ".join(x["name"] for x in views)),
                      file=sys.stderr)
                return 2
            v = v[0]
            print("COST-A-B, no file edited: one session, view %s; the sheet is hidden by uuid and the scale is "
                  "restored before the run ends." % v["name"], flush=True)
            pg.goto(a.url, wait_until="load", timeout=120000)
            pg.wait_for_timeout(6000)
            out = cost_ab(pg, v, a)
            if out is None:
                b.close()
                return 1
            if a.cost_ab_record:
                write_cost_record(a, v, out)
            if a.json:
                print(json.dumps(out))
            ctrls = [out.get("control_restore_delta")] + [0 if r.get("settled") else 1
                                                          for r in out.get("reads", [])]
            if out.get("widen"):
                ctrls.append(out["widen"]["restore_delta"])
            good = all(x is not None and x < 0.01 for x in ctrls)
            if not good:
                print("cost-ab: CONTROLS FAILED - the frame either did not come back to its shipped state or never "
                      "settled, so treat every number above as suspect")
            b.close()
            return 0 if good else 1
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
