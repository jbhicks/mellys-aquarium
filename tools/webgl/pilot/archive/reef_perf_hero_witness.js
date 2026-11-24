// Page-side performance A/B + hero-detail witness for the promoted rock_09 relief geometry (main world).
//
// WHY THIS EXISTS. The relief round multiplied the shared boulder geometry x6 (12,416 -> 74,496 tris on ONE
// BufferGeometry, 52 clones sharing it). Clause 3's "smooth" is a measured claim, so the promoted bytes owe a
// frame-cost witness - and it must be an A/B: absolute submissions mean little, the DELTA against the
// geometry that shipped before is the answer to "what did relief cost". The pre-relief pair survives on disk
// as *.prelief.bak; rock_09_prelief_tmp.gltf is a temp loader view of it (uri repointed to the .bak bin -
// loading the .bak .gltf directly would read the NEW bin through OLD accessor windows, i.e. corruption).
// Plus the close-up the eye queue still lacks: "low-poly" was seen at rock distance, so the proof lives there.
//
// WHY THESE INSTRUMENTS AND NOT rAF FPS. The tab is the agent's, not the user's - a hidden Chromium tab
// clamps requestAnimationFrame to ~1 Hz, so an rAF count here measures the throttle, not the tank (an earlier
// run proved it: "fps 1, tris 1, calls 1" - the tris were the composer's blit, because renderer.info
// auto-resets on every render() call). Two counters survive a background tab and are honest about cost:
//   - one full composed frame's submissions, read with info.autoReset=false around a single composer.render();
//   - the CPU-side wall time of a composed frame, from 30 back-to-back synchronous composer.render() calls.
//
// HERO IDENTITY. Material name is 'rock_09' (node name is 'rock_09_LOD0'; a filter on the node name matched
// zero - the swap probe's audit dump is the witness). And the bbox must come from Box3.setFromObject: the
// first run scored instances by geometry.boundingBox x o.scale and parked the camera 0.07 u from a PEBBLE,
// because the placement scale (h/bh, ~146x at the hero) lives on the parent group, not on the mesh.
//
// usage: <script src="/tools/webgl/pilot/reef_perf_hero_witness.js"> on the studio page; poll
//        document.documentElement.dataset.perfstate. Posts B-reef-relief-hero + _reefperf JSON to :8082.
//        Window dry-run variant: set document.documentElement.dataset.perfdry = '1' BEFORE the script tag
//        (or use <script src="...?dry">) - grabs nothing, posts nothing, reports the aim instead.
(async () => {
  const set = t => { document.documentElement.dataset.perfstate = t; };
  const DRY = document.documentElement.dataset.perfdry === '1' ||
              /dry=1/.test(location.search);
  try {
    set('waiting');
    for (let i = 0; i < 240; i++) {
      if (window.__renderer && window.__camera && window.__scene && window.__composer &&
          window.grab && window.setShotSize) break;
      await new Promise(r => setTimeout(r, 500));
    }
    if (!(window.__renderer && window.__composer)) { set('error: no handles'); return; }
    await new Promise(r => setTimeout(r, 10000));      // reef streams bodies + day cycle settles
    const R = window.__renderer, CAM = window.__camera, S = window.__scene, C = window.__composer;

    // ---- the two honest frame counters (see header) ----------------------------------------
    const measure = () => {
      R.info.autoReset = false;
      R.info.reset();
      C.render();
      const frame = { tris: R.info.render.triangles, calls: R.info.render.calls,
                      geoms: R.info.memory.geometries, texs: R.info.memory.textures };
      R.info.autoReset = true;
      for (let i = 0; i < 5; i++) C.render();          // warm: shaders bound, RTs allocated
      const t0 = performance.now();
      for (let i = 0; i < 30; i++) C.render();
      return { frame: frame, cpuMs: +((performance.now() - t0) / 30).toFixed(2) };
    };
    // identity by SHARED GEOMETRY: all 52 rock instances draw the one promoted BufferGeometry
    const rockMeshes = () => {
      const geo = {};
      S.traverse(o => { if (o.isMesh && o.material && o.material.name === 'rock_09')
        geo[o.geometry.uuid] = (geo[o.geometry.uuid] || 0) + 1; });
      const uuid = Object.keys(geo).find(u => geo[u] >= 50);
      if (!uuid) return null;
      const hits = [];
      S.traverse(o => { if (o.isMesh && o.geometry && o.geometry.uuid === uuid) hits.push(o); });
      return { uuid: uuid, meshes: hits, verts: hits[0].geometry.attributes.position.count };
    };

    set('measuring-relief');
    const relief = measure();
    const rocks = rockMeshes();
    if (!rocks) { set('error: no shared rock_09 geometry'); return; }
    const reliefVerts = rocks.verts;
    set('measuring-prelief');
    const { GLTFLoader } = await import('/tools/webgl/vendor/GLTFLoader.js');
    const gltf = await new Promise((res, rej) => new GLTFLoader().load(
      '/tools/webgl/assets/reef/rock_09/rock_09_prelief_tmp.gltf', res, undefined, rej));
    let oldGeo = null;
    gltf.scene.traverse(o => { if (o.isMesh && o.geometry && !oldGeo) oldGeo = o.geometry; });
    if (!oldGeo) { set('error: pre-relief pair has no mesh'); return; }
    const swapped = rocks.meshes.map(o => { const g = o.geometry; o.geometry = oldGeo; return { o: o, g: g }; });
    if (swapped.length < 50) { set('error: swapped only ' + swapped.length); return; }
    const prelief = measure();
    swapped.forEach(s => { s.o.geometry = s.g; });   // restore the promoted bytes before anything else sees them
    set('closeup');

    // ---- hero close-up on the PROMOTED bytes, Box3.setFromObject (parent chain included) ----
    let best = null;
    const L = Object.getPrototypeOf(CAM.position).constructor;
    S.updateMatrixWorld(true);
    // World box computed from the 8 file-space bbox corners through matrixWorld - no module import needed
    // (browse execute blocks import(), and Box3.setFromObject would anyway be one more handle to trust).
    const corners = (o) => {
      const bb = o.geometry.boundingBox || (o.geometry.computeBoundingBox(), o.geometry.boundingBox);
      const xs = [bb.min.x, bb.max.x], ys = [bb.min.y, bb.max.y], zs = [bb.min.z, bb.max.z];
      const e = o.matrixWorld.elements, out = [];
      for (const x of xs) for (const y of ys) for (const z of zs)
        out.push([e[0]*x + e[4]*y + e[8]*z + e[12], e[1]*x + e[5]*y + e[9]*z + e[13],
                  e[2]*x + e[6]*y + e[10]*z + e[14]]);
      return out;
    };
    S.traverse(o => {
      if (!o.isMesh || !o.material || o.material.name !== 'rock_09') return;
      if (o.geometry.attributes.position.count !== reliefVerts) return;   // only the promoted geometry
      const cs = corners(o);
      const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
      for (const p of cs) for (let k = 0; k < 3; k++) {
        if (p[k] < mn[k]) mn[k] = p[k];
        if (p[k] > mx[k]) mx[k] = p[k];
      }
      const c = new L((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2);
      const hWorld = mx[1] - mn[1];
      const r = 0.5 * Math.max(mx[0] - mn[0], mx[2] - mn[2]);
      const d = CAM.position.distanceTo(c);
      if (!best || r / d > best.score) best = { score: r / d, c: c, r: r, d: d, hWorld: hWorld };
    });
    if (!best || best.hWorld < 1) { set('error: hero pick wrong (hWorld=' + (best && best.hWorld) + ')'); return; }
    // fill ~85% of frame height with the boulder; approach from the camera's own side so the sun does not flip
    const posSave = CAM.position.clone(), quatSave = CAM.quaternion.clone();
    const dist = best.hWorld / (2 * Math.tan(CAM.fov * Math.PI / 360)) * 1.15;
    const dir = new L(CAM.position.x - best.c.x, 0, CAM.position.z - best.c.z);
    if (dir.lengthSq() < 1e-6) dir.set(0, 0, 1);
    dir.normalize();
    if (DRY) {   // aim report only: no camera move, no grab, no post - for validating the pick cheaply
      set(JSON.stringify({ dry: true, relief: relief, prelief: prelief, swapped: swapped.length,
        hero: { dist: +best.d.toFixed(1), rWorld: +best.r.toFixed(2), hWorld: +best.hWorld.toFixed(2),
                shootDist: +dist.toFixed(2),
                camSide: [+dir.x.toFixed(2), +dir.z.toFixed(2)] } }));
      return;
    }
    CAM.position.set(best.c.x + dir.x * dist, CAM.position.y, best.c.z + dir.z * dist);
    CAM.lookAt(new L(best.c.x, best.c.y + best.hWorld * 0.15, best.c.z));
    window.setShotSize(1920, 1080);
    await new Promise(r => setTimeout(r, 1200));
    const closeup = window.grab();
    CAM.position.copy(posSave); CAM.quaternion.copy(quatSave);
    window.setShotSize(window.innerWidth, window.innerHeight);
    await new Promise(r => setTimeout(r, 600));
    const drift = CAM.position.distanceTo(posSave);
    set('posting');
    const post = async (name, body) =>
      (await fetch('http://127.0.0.1:8082/shot?name=' + name, { method: 'POST', body })).status;
    const s1 = await post('B-reef-relief-hero', closeup);
    const j = JSON.stringify({
      relief: relief, prelief: prelief,
      delta: { tris: relief.frame.tris - prelief.frame.tris, calls: relief.frame.calls - prelief.frame.calls,
               cpuMs: +(relief.cpuMs - prelief.cpuMs).toFixed(2) },
      swappedInstances: swapped.length, reliefVerts: reliefVerts, preliefVerts: oldGeo.attributes.position.count,
      hero: { dist: +best.d.toFixed(1), rWorld: +best.r.toFixed(2), hWorld: +best.hWorld.toFixed(2),
              shootDist: +dist.toFixed(2) },
      camDriftAfterRestore: +drift.toFixed(6),
      note: 'rAF fps deliberately NOT measured: a hidden tab clamps rAF to ~1 Hz; that would be the throttle, ' +
            'not the tank. tris/calls = one full composed frame (all passes); cpuMs = CPU-side compose wall time.' });
    const s2 = await post('_reefperf', 'data:application/json;base64,' +
      btoa(unescape(encodeURIComponent(j))));
    set('posted:' + s1 + ':' + s2 + ':relief ' + relief.frame.tris + 't ' + relief.cpuMs + 'ms | prelief ' +
        prelief.frame.tris + 't ' + prelief.cpuMs + 'ms | drift ' + drift.toFixed(5));
  } catch (e) { set('error: ' + String((e && e.message) || e).slice(0, 160)); }
})();
