// Page-side runner for the rock_09 relief candidate probe (main world; long job - survives the tool call).
//
// WHAT IT DECIDES. displace_rock.py bakes the height-field relief as horizontal flank excursion (the height axis
// is the placement axis and is left bit-exactly alone - see the tool's docstring and pilot/measure_parked_relief.
// py, which measured f015 at p99 0.069 u / max 0.111 u at hero). The quantity that can regress is what the
// INTEGRATION probe measures on real vertices: mid-height "all gaps" against the 0.05 sliver law and the
// intersection count (base gaps cannot move - the sand-line band is frozen). So this runs the shipped probes
// BEFORE and AFTER swapping the candidate geometry into every rock mesh, in one page, one camera, one
// daylight phase, and posts both JSONs plus an eye shot. No file is written, no main.js touched - it is a
// pure in-memory what-if against the committed tree.
//
// usage: <script src="/tools/webgl/pilot/reef_relief_swap_probe.js"> on the studio page; poll
//        document.documentElement.dataset.reliefstate. Restore handle: __scene.userData._reliefSwap.
(async () => {
  const set = t => { document.documentElement.dataset.reliefstate = t; };
  // the fully-loaded reef census measured on the committed tree (clause-2 re-witness 19:5x); a pass over
  // fewer bodies is a half-loaded artefact, never evidence - refuse rather than compare wrong numbers
  const FULL_BODIES = 150;
  try {
    set('waiting');
    for (let t = 0; t < 240; t++) {
      if (window.__scene && window.__corals && window.grab && window.setShotSize) break;
      await new Promise(r => setTimeout(r, 500));
    }
    if (!(window.__scene && window.__corals)) { set('error: no scene/__corals'); return; }
    // __corals exists early; the rocks and scan bodies stream in AFTER it. An integration pass over a
    // half-loaded reef is not a baseline - it is an artefact (measured: 37 bodies, 0 fused, seam null).
    // The load-settled fact is the integration counter itself: run the pass until the body count repeats.
    const stableIntegration = async () => {
      let prev = -1;
      for (let k = 0; k < 30; k++) {
        const itg = await window.__reefIntegration({ skipWait: true });
        if (itg.bodies === prev) return itg;
        prev = itg.bodies;
        await new Promise(r => setTimeout(r, 2000));
      }
      throw new Error('reef never settled (last bodies=' + prev + ')');
    };
    for (const f of ['reef_integration_probe.js', 'reef_silhouette_probe.js']) {
      const r = await fetch('/tools/webgl/pilot/' + f);
      if (!r.ok) { set('error: ' + f + ' ' + r.status); return; }
      (0, eval)(await r.text());
    }
    set('running-before');
    const integrationBefore = await stableIntegration();
    const before = {
      silhouette: await window.__reefSilhouette({ orbits: 1, maxJoins: 500 }),
      integration: integrationBefore,
    };
    if (!(integrationBefore.bodies >= FULL_BODIES)) throw new Error('before-pass invalid: bodies='
      + integrationBefore.bodies);
    set('loading-candidate');
    const { GLTFLoader } = await import('/tools/webgl/vendor/GLTFLoader.js');
    const gltf = await new Promise((res, rej) => new GLTFLoader().load(
      '/tools/webgl/assets/reef/rock_09/rock_09_disp_2k_f015.glb', res, undefined, rej));
    let newGeo = null;
    gltf.scene.traverse(o => { if (o.isMesh && o.geometry && !newGeo) newGeo = o.geometry; });
    if (!newGeo) { set('error: candidate has no mesh'); return; }
    // identity by SHARED GEOMETRY, not by name: main.js clones one loaded node, so every rock instance draws
    // the same BufferGeometry object. Name guesses already failed once each (material /rock_09/, node name) -
    // the shared-geometry uuid is the fact. The dumped names are the audit trail that the predicate is honest.
    const rockGeo = new Set();
    window.__scene.traverse(o => {
      if (o.isMesh && o.geometry && o.geometry.attributes.position
          && o.geometry.attributes.position.count === 6628) rockGeo.add(o.geometry.uuid);
    });
    const byMat = [], byName = [];
    window.__scene.traverse(o => {
      if (!o.isMesh) return;
      if (o.material && /rock_09/.test(o.material.name || '')) byMat.push(o.name);
      if (/rock_09/.test(o.name || '')) byName.push(o.material && o.material.name);
    });
    document.documentElement.dataset.reliefnames = JSON.stringify({
      geoUuids: [...rockGeo], matNameHits: byMat.length, nodeNameHits: byName.length,
      firstMat: byMat[0] || null, firstNodeMat: byName[0] || null });
    if (!rockGeo.size) { set('error: no shared 6628-vert geometry'); return; }
    const swapped = [];
    window.__scene.traverse(o => {
      if (o.isMesh && rockGeo.has(o.geometry && o.geometry.uuid)) {
        swapped.push({ o: o, geo: o.geometry });
        o.geometry = newGeo;
      }
    });
    if (swapped.length < 20) { set('error: swapped only ' + swapped.length); return; }
    window.__scene.userData._reliefSwap = swapped;   // restore handle if anything needs to undo
    set('swapped-' + swapped.length + '-running-after');
    const integrationAfter = await stableIntegration();
    const after = {
      silhouette: await window.__reefSilhouette({ orbits: 1, maxJoins: 500 }),
      integration: integrationAfter,
    };
    if (!(integrationAfter.bodies >= FULL_BODIES)) throw new Error('after-pass invalid: bodies='
      + integrationAfter.bodies);
    set('grabbing');
    window.setShotSize(1920, 1080);
    await new Promise(r => setTimeout(r, 1500));     // let the day cycle settle on the new size
    const wide = window.grab();
    window.setShotSize(window.innerWidth, window.innerHeight);
    set('posting');
    const post = async (name, body) =>
      (await fetch('http://127.0.0.1:8082/shot?name=' + name, { method: 'POST', body })).status;
    const s1 = await post('B-reef-relief-f015-wide', wide);
    const json = JSON.stringify({ before: before, after: after, swapped: swapped.length,
      newVerts: newGeo.attributes.position.count });
    const s2 = await post('_reefwitness-relief-f015', 'data:application/json;base64,' +
      btoa(unescape(encodeURIComponent(json))));
    const n = r => (r.silhouette.seam && r.silhouette.seam.n) + '/' + r.integration.intersectingCount;
    set('posted:' + s1 + ':' + s2 + ':seamXinterp before ' + n(before) + ' after ' + n(after));
  } catch (e) { set('error: ' + String((e && e.message) || e).slice(0, 180)); }
})();
