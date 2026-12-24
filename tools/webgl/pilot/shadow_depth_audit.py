#!/usr/bin/env python3
"""shadow_depth_audit.py - re-measure the fish shadows, and refuse to report if the toggle did not take.

WHY. The witness list claims "shadows ~9.5% depth" (AGENTS.md; the number and its method are in tools/webgl/README.md
"Fish shadows (2026-11-08)": the rig frozen, two identical frames with the shadow map toggled, mean luminance depth
9.5%, max 26%, covering 2.3% of the screen). That was measured once, by hand, in a one-off comparison of two saved
PNGs. Nothing in the repo could re-measure it, so the claim has been drifting unwatched while being quoted as evidence
- the same class of fault as the line-free-frame law, which was measured on 2026-12-05 and found one latent break.

WHAT IT MEASURES. The method is the original A/B, because it is the right one: shadows are a SCENE fact, so asking the
scene to render with and without them needs no pixel heuristic and no calibrated threshold. Both frames come from one
frozen page at one camera, so any difference is the shadow and nothing else (pauseAll verified 2026-12-05: two grabs
after it differ by 0.000 luma).

    depth(pixel) = (L_no_shadow - L_with_shadow) / L_no_shadow, in percent, where the difference is real

Reported per view: coverage (% of the picture the shadow actually darkens), mean depth, p50/p90/max depth, and the same
numbers restricted to the lower band, because the law says shadows belong in the sand bands.

THE CONTROLS, which are the point of this file. Measured on 2026-12-05, a trace of mine read `cam.viewport` for the
frame size, got {0,0,0,0}, classified every edge as compliant, and produced a clean acquit from a dead instrument. So:
  A. REPEAT - two reads with the same setting must agree to ~0 luma. If they do not, the scene is moving and no depth
     number means anything.
  B. TOGGLE ALIVE - shadow-off vs shadow-on must differ. A zero difference does NOT mean "no shadows": it means the
     toggle did not take (three.js needs material recompiles when shadowMap.enabled changes). This prints FAIL and
     exits 1 rather than a pass.
  C. LOCATION - shadows must sit under the fish, i.e. low in frame: if the darkening is concentrated in the TOP half
     the toggle is doing something else (fog, exposure, a material recompile changing tone) and the measurement is
     void. Reported as a share of the delta in the lower half.
Report-only: it convicts nothing about art. The verdict on whether 9.5% is the right depth stays with the eye and the
human; this stops the number from being folklore.

usage:
    python3 tools/webgl/pilot/shadow_depth_audit.py                  # the poster and low-sand witness cameras
    python3 tools/webgl/pilot/shadow_depth_audit.py --views wide,low-sand,corner-left --json
"""
import argparse
import json
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.normpath(os.path.join(HERE, "..", "shots"))
DEFAULT_URL = "http://127.0.0.1:8091/tools/webgl/"
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader"]

# Cameras come from the witness manifest so the angles are the project's own, not invented for a good result.
DEFAULT_VIEWS = ["wide", "low-sand"]

SET_SHADOWS = """
(on) => {
  const R = window.__renderer, S = window.__scene;
  R.shadowMap.enabled = on;
  // three bakes shadow lookups into the program: without recompiling the materials this returns to the last
  // shadow map, so the A/B would measure nothing and report a perfect score
  S.traverse(o => { const m = o.material; if (!m) return;
    (Array.isArray(m) ? m : [m]).forEach(x => { x.needsUpdate = true; }); });
  window.pauseAll(true);
  window.__composer.render();
  window.__composer.render();          // once to absorb the recompile, once for the frame
  let lights = 0, casters = 0, intensity = null, radius = null, size = null;
  S.traverse(o => { if (o.isLight) { lights++; if (o.castShadow) { casters++;
    if (intensity === null) { intensity = o.shadow.intensity; radius = o.shadow.radius;
      size = o.shadow.mapSize ? [o.shadow.mapSize.width, o.shadow.mapSize.height] : null; } } } });
  return {enabled: R.shadowMap.enabled, lights: lights, casters: casters,
          shadow_intensity: intensity, vsm_radius: radius, map_size: size};
}
"""

# Reads the composed frame straight off the renderer's canvas (the way pilot/caustics_audit.js does it): no PNG, no
# POST, so an audit run cannot litter the shots directory with half-frames.
READ = """
() => {
  // RENDER FIRST, in this same task. The studio runs with the default preserveDrawingBuffer: false, so the drawing
  // buffer is gone once the browser composites: a second read without a render comes back BLACK, and the first run of
  // this probe did exactly that - its "repeat" read differed from the frame by the frame's own mean luma (133.9),
  // which made the wide view look like it had NO SHADOWS AT ALL (-9.5 pp against the claim, a false alarm about the
  // shipped light rig). The same-setting control is what showed it; the fix is the pattern caustics_audit.js already
  // uses - render, then read, in one task.
  window.__composer.render();
  const cv = window.__renderer.domElement;
  const oc = new OffscreenCanvas(cv.width, cv.height);
  const cx = oc.getContext('2d', { willReadFrequently: true });
  cx.drawImage(cv, 0, 0);
  const d = cx.getImageData(0, 0, oc.width, oc.height).data;
  const L = new Float32Array(oc.width * oc.height);
  for (let i = 0, j = 0; i < d.length; i += 4, j++)
    L[j] = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
  return { w: oc.width, h: oc.height, L: Array.from(L) };
}
"""

SET_INTENSITY = """
(k) => {
  // README's own history: the depth was raised by shadow.intensity 0.5 -> 0.85, so that is the knob a softening
  // decision would turn. Setting it returns the value the scene actually holds, not the value the file asks for.
  let set = null;
  window.__scene.traverse(o => { if (o.isLight && o.castShadow && set === null) { o.shadow.intensity = k;
    set = o.shadow.intensity; } });
  window.pauseAll(true);
  window.__composer.render();
  window.__composer.render();
  return set;
}
"""



SET_CASTERS = """
(on) => {
  // Attribution the clean way. The first attempt HIDDEN the fleet to find the fish's own shadow, and measured 0
  // fish-cast pixels - a method fault, not a result: hiding a fish removes the BODY too, so the two frames have
  // different content at those pixels and the pixel sets cannot be subtracted. Toggling castShadow leaves every
  // rendered pixel exactly where it is and changes only who darkens the sand, which is the thing being asked.
  let n = 0;
  (window.__fleet || []).forEach(f => { if (f.mesh) { f.mesh.castShadow = on; n++; } });
  window.pauseAll(true);
  window.__composer.render();
  window.__composer.render();
  return n;
}
"""


GEOMETRY = """
([FW, FH, sandY]) => {
  // The other half of the 2026-11-08 claim: shadows are "geometrically right (all of it landing in the sand bands)".
  // Depth is measured above; that half has only ever been eye testimony. This asks the SCENE for its shadow-casting
  // light and each fish's world position, walks the ray down to the sand plane (y = -8: water.js:181 puts it there),
  // and projects the landing point with the same camera that drew the frames being diffed. Same session, same task
  // order as the reads, because the fleet is redrawn from Math.random every session (fish.js:204, :319) - a later
  // session cannot be compared with these pixels at all.
  const scene = window.__scene, cam = window.__camera;
  scene.updateMatrixWorld(true);
  const Vm = cam.matrixWorld.clone().invert().elements, P = cam.projectionMatrix.elements;
  const mul = (m, x, y, z) => [
    m[0]*x + m[4]*y + m[8]*z + m[12], m[1]*x + m[5]*y + m[9]*z + m[13],
    m[2]*x + m[6]*y + m[10]*z + m[14], m[3]*x + m[7]*y + m[11]*z + m[15]];
  const px = (w) => {
    const v = mul(Vm, w[0], w[1], w[2]);
    const c = mul(P, v[0], v[1], v[2]);
    if (!(c[3] > 1e-6)) return null;
    return [((c[0] / c[3]) * 0.5 + 0.5) * FW, (1 - ((c[1] / c[3]) * 0.5 + 0.5)) * FH];
  };
  let sun = null;
  scene.traverse(o => {
    if (o.isDirectionalLight && o.castShadow && !sun) {
      const t = o.target ? o.target.getWorldPosition(new o.position.constructor()) : {x: 0, y: 0, z: 0};
      sun = {pos: [o.position.x, o.position.y, o.position.z], target: [t.x, t.y, t.z], intensity: o.intensity};
    }
  });
  if (!sun) return {error: 'no shadow-casting directional light in the scene'};
  let dx = sun.pos[0] - sun.target[0], dy = sun.pos[1] - sun.target[1], dz = sun.pos[2] - sun.target[2];
  const n = Math.hypot(dx, dy, dz) || 1;
  const u = [dx / n, dy / n, dz / n];                     // unit vector from the tank TOWARDS the light
  const fish = (window.__fleet || []).map((f, i) => {
    const w = f.mesh.getWorldPosition(new f.mesh.position.constructor());
    const r3 = (v) => Math.round(v * 1e3) / 1e3;
    const out = {i: i, id: (f.spec && f.spec.id) || '?', world: [r3(w.x), r3(w.y), r3(w.z)],
                 screen: px([w.x, w.y, w.z])};
    if (u[1] > 1e-6) {
      const t = (w.y - sandY) / u[1];
      out.ground = [r3(w.x - u[0] * t), sandY, r3(w.z - u[2] * t)];
      out.ground_screen = px(out.ground);
      out.height_above_sand = Math.round(t * 100) / 100;
    }
    return out;
  });
  return {sun: sun, u: u.map(v => Math.round(v * 1e4) / 1e4), sand_y: sandY, fish: fish, viewport: [FW, FH]};
}
"""


GRAB = """
(n) => window.grab(n)   // re-renders, then POSTs the frame to serve.py /save_shot -> shots/NAME.png
"""


SET_VIEW = """
([pos, look, w, h]) => {
  window.pauseAll(true);
  window.setShotSize(w, h);
  const cam = window.__camera;
  cam.position.set(pos[0], pos[1], pos[2]);
  cam.lookAt(look[0], look[1], look[2]);
  cam.updateProjectionMatrix();
  window.__composer.render();
}
"""


def stats(on_L, off_L, H, W):
    """depth % per shadowed pixel, plus where in the frame the darkening sits."""
    n = H * W
    depths, lower = [], 0
    total = 0.0
    for j in range(n):
        d = off_L[j] - on_L[j]
        if d > 1.0 and off_L[j] > 1.0:
            depths.append(100.0 * d / off_L[j])
            total += d
            if j // W >= H * 0.5:
                lower += d
    if not depths:
        return {"coverage_pct": 0.0, "mean_depth_pct": 0.0, "p50": 0.0, "p90": 0.0, "max_depth_pct": 0.0,
                "lower_half_share_pct": 0.0, "n": 0}
    depths.sort()
    m = len(depths)
    return {"coverage_pct": round(100.0 * m / n, 2),
            "mean_depth_pct": round(sum(depths) / m, 1),
            "p50": round(depths[m // 2], 1),
            "p90": round(depths[min(m - 1, int(m * 0.9))], 1),
            "max_depth_pct": round(depths[-1], 1),
            "lower_half_share_pct": round(100.0 * lower / total, 1) if total else 0.0,
            "n": m}


def fish_shadow_geometry(geom, A_L, E_L, H, W, search=60):
    """How far each predicted ground shadow sits from the shadow the render actually drew.

    A (shadows on, fish casting) vs E (shadows on, fish not casting) is already in hand, so the measured set is exactly
    the pixels the fish themselves darken - no threshold on the reef's own umbra, no assumption about where sand is.
    Pure Python: the measured set is a few thousand points, so a linear scan per fish costs nothing and keeps this
    runnable under the plain `python3` that has playwright.
    """
    meas = [(j % W, j // W) for j in range(H * W) if E_L[j] - A_L[j] > 2.0]
    rows = []
    for f in geom["fish"]:
        p = f.get("ground_screen")
        if not p or not (0 <= p[0] < W and 0 <= p[1] < H):
            rows.append(dict(f, on_screen=False, dist_px=None, measured_px_within_25=None))
            continue
        x, y = p
        best, near = None, 0
        for mx, my in meas:
            d2 = (mx - x) ** 2 + (my - y) ** 2
            if d2 <= 625:
                near += 1
            if abs(mx - x) > search or abs(my - y) > search:
                continue
            d = d2 ** 0.5
            if best is None or d < best:
                best = d
        rows.append(dict(f, on_screen=True, dist_px=None if best is None else round(best, 1),
                         measured_px_within_25=near))
    ds = sorted(r["dist_px"] for r in rows if r["dist_px"] is not None)
    return rows, {"measured_fish_shadow_px": len(meas), "predicted_on_screen": len(ds),
                  "predicted_off_screen": sum(1 for r in rows if not r["on_screen"]),
                  "no_shadow_within_search": sum(1 for r in rows if r["on_screen"] and r["dist_px"] is None),
                  "median_px": round(ds[len(ds) // 2], 1) if ds else None,
                  "p90_px": round(ds[min(len(ds) - 1, int(len(ds) * 0.9))], 1) if ds else None,
                  "max_px": round(ds[-1], 1) if ds else None, "search_px": search}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--manifest", default=os.path.join(SHOTS, "WIT-B-manifest.json"))
    ap.add_argument("--views", default=",".join(DEFAULT_VIEWS))
    ap.add_argument("--keep-frames", action="store_true",
                    help="also save the three frames each view is measured from (shipped, shadow map off, fish "
                         "casters off) as shots/SHADOWAUDIT-<view>-*.png, so any number in this report can be "
                         "pointed at by a second pair of eyes")
    ap.add_argument("--geometry", action="store_true",
                    help="also test the OTHER half of the claim: is every fish's shadow where the light says it must "
                         "be? Prints a per-fish row and can write them out with --geometry-record")
    ap.add_argument("--sand-y", type=float, default=-8.0,
                    help="world Y of the sand plane (water.js:181 sets the sand at -8)")
    ap.add_argument("--geometry-record", default=None, metavar="PATH",
                    help="write the per-fish geometry table to PATH as a plain-text fixture (implies --geometry)")
    ap.add_argument("--intensity-curve", default=None, metavar="0.85,0.7,0.55",
                    help="WHAT-IF ONLY: also report mean shadow depth at each shadow.intensity, measured against the "
                         "same shadow-free reference, then restore the shipped value (no file is edited)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.manifest):
        print("no manifest at %s - run pilot/witness_pass.py first" % a.manifest, file=sys.stderr)
        return 2
    rows = json.load(open(a.manifest, encoding="utf8"))
    wanted = [v.strip() for v in a.views.split(",") if v.strip()]
    views = [r for r in rows if r.get("view") in wanted and r.get("camera_pos")]
    if not views:
        print("none of %s have a recorded camera in %s" % (wanted, os.path.basename(a.manifest)), file=sys.stderr)
        return 2
    out, dead = [], []
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        strip_live_reload(pg, a.url)  # strip bus-reload script
        pg.goto(a.url, wait_until="load", timeout=120000)
        pg.wait_for_function("window.__scene && window.__fleet && window.__fleet.length > 0", timeout=180000)
        pg.wait_for_timeout(9000)
        for row in views:
            size = row.get("size") or [1280, 800]
            pg.evaluate(SET_VIEW, [row["camera_pos"], row.get("camera_look_at") or [0, 0, -4],
                                   size[0], size[1]])
            pg.wait_for_timeout(400)
            on = pg.evaluate(SET_SHADOWS, True)
            A = pg.evaluate(READ)
            if a.keep_frames:
                pg.evaluate(GRAB, "SHADOWAUDIT-%s-on" % row["view"])
            B = pg.evaluate(READ)
            H, W = A["h"], A["w"]
            rep = sum(abs(x - y) for x, y in zip(A["L"], B["L"])) / (H * W)
            off = pg.evaluate(SET_SHADOWS, False)
            C = pg.evaluate(READ)
            if a.keep_frames:
                pg.evaluate(GRAB, "SHADOWAUDIT-%s-shadowoff" % row["view"])
            pg.evaluate(SET_SHADOWS, True)
            D = pg.evaluate(READ)
            s = stats(A["L"], C["L"], H, W)
            # fish-attributable shadow: same pixels, same bodies, fish no longer cast
            nf = pg.evaluate(SET_CASTERS, False)
            E = pg.evaluate(READ)
            if a.keep_frames:
                pg.evaluate(GRAB, "SHADOWAUDIT-%s-nofishcast" % row["view"])
            pg.evaluate(SET_CASTERS, True)
            F = pg.evaluate(READ)          # must land back on A
            s_fish = stats(A["L"], E["L"], H, W)
            caster_restore = sum(abs(x - y) for x, y in zip(A["L"], F["L"])) / (H * W)
            # scene-cast (coral, rock) is the whole shadow minus the fish contribution, per pixel
            s_scene = {"coverage_pct": round(100.0 * (s["n"] - s_fish["n"]) / (H * W), 2),
                       # None, not 0.0: the umbras overlap on the sand, so the remainder cannot be given a depth
                       # without a model of how the two shadow sets mix, and a printed 0.0 reads as a measurement
                       "mean_depth_pct": None, "n": s["n"] - s_fish["n"]}
            # shadows DARKEN, so the delta is off-minus-on: written the other way this counted 0 pixels deeper
            # than 40%% while the same run printed a max depth of 85.8%%, an internal contradiction that only the
            # eye on the printed line catches.
            deep = sum(1 for x, y in zip(A["L"], C["L"]) if y - x > 1.0 and 100.0 * (y - x) / y > 40.0)
            scene_px = s_scene["n"]
            back = sum(abs(x - y) for x, y in zip(A["L"], D["L"])) / (H * W)
            rec = {"view": row["view"], "camera_pos": row["camera_pos"], "frame": [W, H],
                   "lights": on["lights"], "shadow_casters": on["casters"],
                   "shadow_intensity": on["shadow_intensity"], "vsm_radius": on["vsm_radius"],
                   "map_size": on["map_size"], **s,
                   "control_repeat_mean_delta": round(rep, 4),
                   "control_restore_mean_delta": round(back, 4),
                   "control_toggle_mean_delta": round(sum(abs(x - y) for x, y in zip(A["L"], C["L"])) / (H * W), 3)}
            dead_flag = rec["control_toggle_mean_delta"] < 0.05
            rec["instrument_dead"] = dead_flag
            out.append(rec)
            print("=== %s  (%dx%d)  %d lights, %d shadow casters, intensity %s, VSM radius %s, map %s"
                  % (row["view"], W, H, on["lights"], on["casters"], on["shadow_intensity"], on["vsm_radius"],
                     on["map_size"]))
            print("  shadows cover %5.2f%% of the picture at mean depth %4.1f%% (p50 %.1f, p90 %.1f, max %.1f)"
                  % (s["coverage_pct"], s["mean_depth_pct"], s["p50"], s["p90"], s["max_depth_pct"]))
            print("  controls: same-setting repeat %.3f luma (want ~0), toggle moved %.3f luma%s, restore-back %.3f"
                  % (rep, rec["control_toggle_mean_delta"],
                     "  <== DEAD INSTRUMENT: the toggle did nothing, so these numbers mean nothing" if dead_flag else "",
                     back))
            print("  location: %.1f%% of the darkening is in the lower half of the frame (sand bands)"
                  % s["lower_half_share_pct"])
            print("  attribution (fish casters toggled, %d meshes, bodies untouched): fish-cast shadow %d px at mean "
                  "depth %.1f%% (p90 %.1f, max %.1f); the rest, %d px, is coral and rock"
                  % (nf, s_fish["n"], s_fish["mean_depth_pct"], s_fish["p90"], s_fish["max_depth_pct"],
                     s_scene["n"]))
            print("  control: casters restored, frame matches the first read to %.3f luma; %d shadow px are deeper "
                  "than 40%% (crevice cores, not sand dapple)" % (caster_restore, deep))
            curve = []
            if a.intensity_curve:
                # the reference frame is the shadow-free one, which does not depend on intensity, so every point on
                # this curve is measured against the same L_no_shadow the headline number uses
                for k in [float(v) for v in a.intensity_curve.split(",") if v.strip()]:
                    got = pg.evaluate(SET_INTENSITY, k)
                    G = pg.evaluate(READ)
                    cs = stats(G["L"], C["L"], H, W)
                    curve.append({"intensity": got, "mean_depth_pct": cs["mean_depth_pct"],
                                  "coverage_pct": cs["coverage_pct"], "max_depth_pct": cs["max_depth_pct"]})
                pg.evaluate(SET_INTENSITY, on["shadow_intensity"])
                H2 = pg.evaluate(READ)
                restore_intensity = sum(abs(x - y) for x, y in zip(A["L"], H2["L"])) / (H * W)
                rec["intensity_curve"] = curve
                rec["intensity_restore_delta"] = round(restore_intensity, 4)
                print("  intensity curve (same shadow-free reference): %s"
                      % ", ".join("%.2f -> mean %.1f%% / cover %.2f%%" % (c["intensity"], c["mean_depth_pct"],
                                                                          c["coverage_pct"]) for c in curve))
                print("  control: intensity restored, frame matches the first read to %.3f luma" % restore_intensity)
            if a.geometry or a.geometry_record:
                geom = pg.evaluate(GEOMETRY, [W, H, a.sand_y])
                if geom.get("error"):
                    print("  geometry: NOT MEASURED - %s" % geom["error"])
                    rec["geometry_error"] = geom["error"]
                else:
                    grows, gsum = fish_shadow_geometry(geom, A["L"], E["L"], H, W)
                    rec["geometry"] = {"sun": geom["sun"], "u": geom["u"], "sand_y": geom["sand_y"],
                                       "summary": gsum, "fish": grows}
                    elev = math.degrees(math.atan2(geom["u"][1], math.hypot(geom["u"][0], geom["u"][2])))
                    print("  geometry: sun %s -> %s; light-from unit (%.3f, %.3f, %.3f), %.1f deg above the horizon, "
                          "so a shadow runs %.2f m sideways per m of height"
                          % ([round(v, 1) for v in geom["sun"]["pos"]], [round(v, 1) for v in geom["sun"]["target"]],
                             geom["u"][0], geom["u"][1], geom["u"][2], elev,
                             math.hypot(geom["u"][0], geom["u"][2]) / geom["u"][1]))
                    print("  geometry: %d fish, %d predicted on screen, %d off screen, %d with NO measured shadow "
                          "within %d px" % (len(grows), gsum["predicted_on_screen"], gsum["predicted_off_screen"],
                                             gsum["no_shadow_within_search"], gsum["search_px"]))
                    if gsum["median_px"] is not None:
                        print("           distance from prediction to the nearest measured fish-shadow px: median "
                              "%.1f, p90 %.1f, max %.1f (shadows are elongated by the low sun, so the median is the "
                              "number that answers 'geometrically right')"
                              % (gsum["median_px"], gsum["p90_px"], gsum["max_px"]))
                        # one row per fish, printed as well as recorded: "18 of 18 land inside" is only checkable if a
                        # human can point at the fish that did not. Outside the median guard on purpose - when every
                        # prediction is off frame there is no median, and printing nothing would hide that.
                    for r in grows:
                        pred = ("(%4d,%4d)" % (r["ground_screen"][0], r["ground_screen"][1])
                                if r.get("ground_screen") else "(off frame)")
                        print("           fish %2d %-22s height %5.1f m  predicted %s  nearest measured px %s  "
                              "%s px within 25"
                              % (r["i"], r["id"], r.get("height_above_sand") or 0.0, pred,
                                 ("%5.1f" % r["dist_px"]) if r["dist_px"] is not None else "   none",
                                 r["measured_px_within_25"] if r["measured_px_within_25"] is not None else "-"))
            rec["fish"] = s_fish
            rec["scene_only"] = s_scene
            rec["deep_gt40_px"] = deep
            rec["caster_restore_delta"] = round(caster_restore, 4)
        pg.wait_for_timeout(2500 if a.keep_frames else 0)   # postShot is fire-and-forget
        b.close()
    print("\nSHADOW-AUDIT ROLL-UP (the 2026-11-08 claim was: ~9.5% mean depth, 26% max, 2.3% of the screen)")
    for r in out:
        drift = ""
        if r["instrument_dead"]:
            drift = "  !! INSTRUMENT DEAD"
        else:
            d = r["mean_depth_pct"] - 9.5
            drift = "  (%+.1f pp against the claim)" % d if abs(d) >= 2.0 else "  (matches the claim)"
        print("  %-12s mean %4.1f%%  max %4.1f%%  cover %5.2f%%%s"
              % (r["view"], r["mean_depth_pct"], r["max_depth_pct"], r["coverage_pct"], drift))
    if a.geometry_record:
        # A tracked text fixture, not a JSON blob: this file is evidence a human reads, so it has to name the command
        # that made it (AGENTS.md, measured-numbers law - a number nobody can re-derive is folklore).
        import datetime
        lines = [
            "shadow geometry record - does each fish shadow land where the scene's own light says it must?",
            "",
            "command: %s" % " ".join(sys.argv),
            "date:    %s" % datetime.date.today().isoformat(),
            "method:  for every fish, walk a ray from its world position along the shadow-casting light down to the",
            "         sand plane, project that point with the camera that rendered the frame, then look for the",
            "         nearest pixel the fish themselves darken (the frame with fish casting, against the frame with",
            "         fish casting turned off: same session, same bodies, only the casters differ).",
            "         Made by pilot/shadow_depth_audit.py, which is report-only: it convicts nothing about art.",
            "",
        ]
        for r in out:
            lines.append("=== view %s  frame %dx%d  camera %s"
                         % (r["view"], r["frame"][0], r["frame"][1], [round(float(v), 2) for v in r["camera_pos"]]))
            g = r.get("geometry")
            if not g:
                lines.append("  NOT MEASURED: %s\n" % r.get("geometry_error", "geometry not requested"))
                continue
            lines.append("  all shadows: cover %.2f%% of the frame, mean depth %.1f%%, max %.1f%%"
                         % (r["coverage_pct"], r["mean_depth_pct"], r["max_depth_pct"]))
            if r.get("fish"):
                lines.append("  fish-cast only: %d px at mean depth %.1f%%, max %.1f%%"
                             % (r["fish"]["n"], r["fish"]["mean_depth_pct"], r["fish"]["max_depth_pct"]))
            lines.append("  controls: repeat %.3f luma, toggle moved %.3f luma, casters restored %.4f luma%s"
                         % (r["control_repeat_mean_delta"], r["control_toggle_mean_delta"], r["caster_restore_delta"],
                            "  <-- INSTRUMENT DEAD" if r["instrument_dead"] else ""))
            lines.append("  sun: %s -> %s; unit light-from vector (%.4f, %.4f, %.4f); sand at y = %s"
                         % ([round(v, 1) for v in g["sun"]["pos"]], [round(v, 1) for v in g["sun"]["target"]],
                            g["u"][0], g["u"][1], g["u"][2], g["sand_y"]))
            s = g["summary"]
            lines.append("  measured fish-shadow pixels: %d" % s["measured_fish_shadow_px"])
            lines.append("  predictions: %d on screen, %d off frame, %d with no measured shadow within %d px"
                         % (s["predicted_on_screen"], s["predicted_off_screen"], s["no_shadow_within_search"],
                            s["search_px"]))
            if s["median_px"] is not None:
                lines.append("  prediction to nearest measured shadow px: median %.1f, p90 %.1f, max %.1f"
                             % (s["median_px"], s["p90_px"], s["max_px"]))
            lines.append("  %-4s %-22s %9s %13s %8s %s"
                         % ("i", "species", "height_m", "predicted_px", "dist_px", "px_within_25px"))
            for f in g["fish"]:
                lines.append("  %-4d %-22s %9.1f %13s %8s %s"
                             % (f["i"], f["id"], f.get("height_above_sand") or 0.0,
                                "(%d,%d)" % (int(round(f["ground_screen"][0])), int(round(f["ground_screen"][1])))
                                if f.get("ground_screen") else "(off frame)",
                                f["dist_px"] if f["dist_px"] is not None else "none",
                                f["measured_px_within_25"] if f["measured_px_within_25"] is not None else "-"))
            lines.append("")
        with open(a.geometry_record, "w", encoding="utf8") as fh:
            fh.write("\n".join(lines) + "\n")
        print("geometry record written to %s" % os.path.relpath(a.geometry_record, os.path.join(HERE, "..")))
    if a.json:
        print(json.dumps(out))
    return 1 if any(r["instrument_dead"] for r in out) else 0


if __name__ == "__main__":
    sys.exit(main())
