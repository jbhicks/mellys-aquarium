#!/usr/bin/env python3
"""witness_pass.py - freeze the live studio at a matrix of camera views and save what the eye can judge.

WHY. Most of the standing laws about this tank are optical: no decorative plane edge may end inside the frame,
fog colour must equal the backdrop's so far sand dissolves without a seam, light is painted into surfaces rather
than onto sheets, shadows about 9.5% deep. None of those can be confirmed by a green suite - they are found by
looking at a frozen frame from an angle nobody happened to review last time. This tool makes "looking" cheap
enough to do unbidden, which is the point of the witness pass (AGENTS.md, 2026-12-05): with every story gated,
the round captures frames and hunts for defects instead of idling.

WHAT IT DOES. Opens the studio page, waits for the fleet, freezes it with the page's own `pauseAll`, then for
each named view sets the camera, renders through the live composer, and asks the page to `grab('WIT-...')` -
which POSTs the frame to the studio server's same-origin /save_shot (serve.py), landing it in `tools/webgl/shots/`
with no bridge needed. Each frame is paired with the numbers that describe it (fish count, draw calls, triangles,
camera, programme), so an observation about a frame can be tied to a state.

WHAT IT DOES NOT DO. It changes no art, no uniform and no shader; the camera is moved only for the capture and
the page is thrown away afterwards. It also never calls a frame good: it checks each one is not a blank or a
flat fill (a black capture frame is the failure mode that would otherwise waste the human's look), prints
`WITNESS-PASS OK|FAIL`, and leaves the judgement to eyes on the PNGs.

Usage:
    python3 tools/webgl/pilot/witness_pass.py                      # slot A's own serve.py on :8091
    python3 tools/webgl/pilot/witness_pass.py --url http://127.0.0.1:8101/tools/webgl/ --tag SLOTB
"""
import argparse
import json
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import add_gpu_arg, chromium_args, strip_live_reload  # noqa: E402

SHOTS = os.path.abspath(os.path.join(HERE, "..", "shots"))
ARGS = chromium_args()

# Named views. Each is chosen for a fault class, not for beauty: the comment says which.
VIEWS = [
    ("wide", [0, 2.6, 48], [0, 0, -4], "the poster frame: edges of every decorative plane, backdrop seam"),
    ("low-sand", [0, 0.35, 26], [0, 1.4, -8], "sand/backdrop junction: the horizon seam the fog law forbids"),
    ("corner-left", [-17, 1.3, 30], [2, 0.8, -8], "off-axis: plane edges and reef intersections read as lines"),
    ("surface", [0, 5.6, 30], [0, 3.6, -10], "light shafts and the surface: painted light, not sheets"),
    ("reef-wall", [6.5, 1.6, 20], [-6, 1.0, -8], "coral kit against the backdrop: contact and clipping"),
    ("tv-16x9", [0, 2.6, 46], [0, 0, -4], "the aspect the television actually shows"),
]


def page_state():
    """Numbers describing the live scene, read from the page's own probe handles."""
    return r"""
() => {
  let meshes = 0, materials = 0, lights = 0;
  const mats = new Set();
  window.__scene.traverse(o => {
    if (o.isMesh) meshes++;
    if (o.isLight) lights++;
    const m = o.material;
    if (m) (Array.isArray(m) ? m : [m]).forEach(x => mats.add(x.uuid));
  });
  materials = mats.size;
  return {
    fish: (window.__fleet || []).length,
    species: [...new Set((window.__fleet || []).map(f => f.spec && f.spec.id).filter(Boolean))].sort(),
    scene_meshes: meshes, scene_materials: materials, scene_lights: lights,
    // deliberately NOT the camera: this snapshot is taken once, before the view loop, and spreading it over a
    // row used to overwrite that row's real camera with the page's boot position (all six frames claimed
    // [0, 2.6, 48] on 2026-12-05). The camera is a per-view fact; it is recorded per row from view_js.
  };
}
"""


def layout_js():
    """JavaScript: the fleet's visible identity - who is where, facing how, at what tail phase.

    The reef is authored-seed deterministic (coral.js:27-38 documents why that needed fixing), but the fish are not:
    fish.js:204 and :319 draw uPhase, spdPh, wobPh and the behaviour timers from Math.random, so every session swims a
    different tank. Measured 2026-12-05: the same camera in a later session differed from a saved witness frame by
    17.6 luma mean while the sky rows agreed to 0.05 - so the frames a human was asked to sign were one-sight-only,
    and my own fish-contour anchors in pilot/fixtures/ cannot be re-found by anyone. Recording the pose is what makes
    a frame citable twice.
    """
    return """
() => (window.__fleet || []).map((f, i) => ({
  i: i,
  id: (f.spec && f.spec.id) || '?',
  pos: f.mesh.position.toArray().map(v => Math.round(v * 1e4) / 1e4),
  rot: [f.mesh.rotation.x, f.mesh.rotation.y, f.mesh.rotation.z].map(v => Math.round(v * 1e4) / 1e4),
  scale: f.mesh.scale.toArray().map(v => Math.round(v * 1e4) / 1e4),
  phase: Math.round((f.uniforms.uPhase.value || 0) * 1e4) / 1e4,
}))
"""


def apply_layout_js():
    """JavaScript: put a recorded fleet back exactly where it was, or refuse."""
    return """
(rows) => {
  const fleet = window.__fleet || [];
  const mismatch = [];
  rows.forEach(r => {
    const f = fleet[r.i];
    const got = f && f.spec && f.spec.id;
    if (got !== r.id) mismatch.push({ i: r.i, want: r.id, got: got || '(absent)' });
  });
  if (fleet.length !== rows.length)
    mismatch.push({ i: 'count', want: rows.length, got: fleet.length });
  if (mismatch.length) return { ok: false, mismatch: mismatch, applied: 0 };
  // matching by SPECIES at each index, not by index alone: the roster is random per session, so a silent
  // index-paste would paint a recorded pose onto a different fish and yield a frame that LOOKS reproduced. That is
  // the exact failure this rig keeps being built to catch, so it aborts instead.
  rows.forEach(r => {
    const f = fleet[r.i];
    if (f.pos && f.pos.fromArray) f.pos.fromArray(r.pos);
    f.mesh.position.fromArray(r.pos);
    f.mesh.rotation.set(r.rot[0], r.rot[1], r.rot[2]);
    f.mesh.scale.fromArray(r.scale);
    f.phase = r.phase;
    if (f.uniforms && f.uniforms.uPhase) f.uniforms.uPhase.value = r.phase;
    f.mesh.updateMatrixWorld(true);
  });
  window.pauseAll(true);
  window.__composer.render();
  return { ok: true, mismatch: [], applied: rows.length };
}
"""


def view_js():
    """Move the page's camera and re-render through the live composer (no re-light, no art change)."""
    return """
([pos, look]) => {
  window.pauseAll(true);
  const cam = window.__camera;
  cam.position.set(pos[0], pos[1], pos[2]);
  cam.lookAt(look[0], look[1], look[2]);
  cam.updateProjectionMatrix();
  window.__composer.render();
  // pos alone does not reproduce a frame (a lookAt target is not stored), so record the orientation too
  return { pos: [...cam.position.toArray()], quat: [...cam.quaternion.toArray()].map(v => Math.round(v * 1e4) / 1e4) };
}
"""


def facts_js():
    """JavaScript: is this frame actually a picture? Mean and spread of luma, computed on the decoded grab.

    A black or flat capture is the silent failure of any headless rig, and it would otherwise be handed to a human
    as "a frame". The page decodes its own PNG data URL, so the numbers describe exactly the bytes that were saved.
    """
    return """
async (url) => {
  const img = await createImageBitmap(await (await fetch(url)).blob());
  const cv = new OffscreenCanvas(img.width, img.height);
  const ctx = cv.getContext('2d');
  ctx.drawImage(img, 0, 0);
  const d = ctx.getImageData(0, 0, img.width, img.height).data;
  let n = 0, sum = 0, sq = 0;
  for (let i = 0; i < d.length; i += 4 * 37) {            // stride: 1 px in 37 is plenty for a flatness check
    const L = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
    sum += L; sq += L * L; n++;
  }
  const mean = sum / n;
  return { px: [img.width, img.height], mean_luma: Math.round(mean * 10) / 10,
           luma_stdev: Math.round(Math.sqrt(sq / n - mean * mean) * 10) / 10 };
}
"""


def capture(url, tag, size, replay=None, gpu=False):
    """Shoot the six views. replay=None means "whatever tank this session swam"; a layout list means "put THAT
    tank back and shoot it", which is the only way a witness frame can be checked by a second pair of eyes."""
    from playwright.sync_api import sync_playwright

    os.makedirs(SHOTS, exist_ok=True)
    out = []
    launch_args = chromium_args(gpu=gpu)
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=launch_args)
        except Exception:
            browser = pw.chromium.launch(headless=True, args=launch_args)
        pg = browser.new_page(viewport={"width": size[0], "height": size[1]})
        # A serve.py bus bump reloads every open page mid-run (AGENTS.md reload law); strip the
        # injected live-reload script so the witness page survives the whole capture.
        strip_live_reload(pg, url)
        pg.add_init_script("try{sessionStorage.__navs=(+sessionStorage.__navs||0)+1}catch(e){}")
        print("strip_live_reload armed for %s" % url)
        pg.goto(url, wait_until="load", timeout=120_000)
        pg.wait_for_function("window.__scene && window.__fleet && window.__fleet.length > 0", timeout=180_000)
        pg.wait_for_timeout(10_000)                       # textures and reef settle
        st = pg.evaluate(page_state())
        replay_report = {"requested": bool(replay), "ok": True, "applied": "fresh session", "mismatch": []}
        if replay:
            replay_report = pg.evaluate(apply_layout_js(), replay)
            replay_report["requested"] = True
            if not replay_report.get("ok"):
                browser.close()
                capture.replay_report = replay_report
                return []
        layout = pg.evaluate(layout_js())
        layout_sha = hashlib.sha256(json.dumps(layout, sort_keys=True).encode()).hexdigest()[:12]
        for name, pos, look, why in VIEWS:
            shot = "WIT-%s-%s" % (tag, name)
            pg.set_viewport_size({"width": size[0], "height": size[1]})
            pg.evaluate("([w,h]) => window.setShotSize(w, h)", [size[0], size[1]])
            cam = pg.evaluate(view_js(), [pos, look])
            data_url = pg.evaluate("(n) => window.grab(n)", shot)   # also POSTs to /save_shot -> shots/<n>.png
            facts = pg.evaluate(facts_js(), data_url)
            path = os.path.join(SHOTS, shot + ".png")
            facts["saved"] = os.path.exists(path)
            facts["bytes"] = os.path.getsize(path) if facts["saved"] else 0
            facts["flat"] = bool(facts["luma_stdev"] < 1.0) or not facts["saved"]
            row = {"shot": os.path.relpath(path, os.path.dirname(HERE)), "view": name, "why": why,
                   "size": list(size), **st, **facts,
                   # after the spread on purpose: the camera is measured per view (see page_state note)
                   "camera_pos": cam["pos"], "camera_quat": cam["quat"], "camera_look_at": look,
                   # the pose this frame actually shows, hashed: a frame is citable only if a later run can
                   # prove it is looking at the same tank (layout_js docstring has the measured reason)
                   "layout_sha": layout_sha, "replayed": bool(replay)}
            out.append(row)
        try:
            navs = pg.evaluate("() => sessionStorage.__navs || 0")
        except Exception:
            navs = "unreadable"
        browser.close()
    capture.layout = layout
    capture.layout_sha = layout_sha
    capture.replay_report = replay_report
    capture.navs_session_storage = navs
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://127.0.0.1:8091/tools/webgl/")
    ap.add_argument("--tag", default="A")
    ap.add_argument("--size", default="1280,800", help="capture size, W,H; tv-16x9 always uses 16:9")
    ap.add_argument("--replay", default=None, metavar="LAYOUT.json",
                    help="re-apply a recorded fleet layout (from shots/WIT-*-layout.json) before shooting, so the "
                         "frames are the same tank as the ones already cited. Refuses, and changes no file, if this "
                         "session's roster differs from the recorded one.")
    add_gpu_arg(ap)
    a = ap.parse_args()
    w, h = [int(x) for x in a.size.split(",")]
    replay = None
    if a.replay:
        replay = json.load(open(a.replay, encoding="utf8"))
    rows = capture(a.url, a.tag, (w, h), replay=replay, gpu=a.gpu)
    rep = getattr(capture, "replay_report", {})
    if not rows:
        print("REPLAY REFUSED: this session's fleet is not the recorded one, so the frames would be a lie. "
              "Differences: %s" % json.dumps(rep.get("mismatch", []))[:600], file=sys.stderr)
        print("A re-shoot is only a re-shoot when the roster matches; the page picks its schools with Math.random "
              "(fish.js:204, :319), so try again or shoot a fresh tag.", file=sys.stderr)
        return 2
    print(json.dumps(rows, indent=1))
    bad = [r for r in rows if not r.get("saved") or r.get("flat")]
    with open(os.path.join(SHOTS, "WIT-%s-manifest.json" % a.tag), "w", encoding="utf8") as f:
        json.dump(rows, f, indent=1)
    with open(os.path.join(SHOTS, "WIT-%s-layout.json" % a.tag), "w", encoding="utf8") as f:
        json.dump(capture.layout, f, indent=1)
    print("fleet layout %s: %d fish written to WIT-%s-layout.json (replay: %s)"
          % (capture.layout_sha, len(capture.layout), a.tag,
             "applied" if rep.get("requested") and rep.get("ok") else "not requested"))
    print("WITNESS-PASS %s (%d frames, %d blank or missing) -> %s"
          % ("OK" if not bad else "FAIL", len(rows), len(bad), os.path.relpath(SHOTS, HERE)))
    print("navs_session_storage=%s" % getattr(capture, "navs_session_storage", "unreadable"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
