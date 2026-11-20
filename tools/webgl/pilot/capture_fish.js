// capture_fish.js - run in the STUDIO page console (or via browser evaluate):
// isolates every fleet species, frames it close against the flat water colour,
// and POSTs J-fish-<id>.png to the shot server so pilot/fish_tank_fidelity.py
// can grade the tank RENDER against each species' photo.
//
// Requires: shot server on :8082 (tools/webgl/shot_server.py 8082), page paused.
(async () => {
  const sleep = ms => new Promise(res => setTimeout(res, ms));
  for (let i = 0; i < 120; i++) {
    if (window.__fleet && window.__fleet.length > 3) break;
    await sleep(500);
  }
  if (!window.__fleet || window.__fleet.length < 4) return 'fleet not up';
  window.pauseAll && window.pauseAll();
  const three = await import('three');
  const cam = window.__camera;
  // FISH-ART-06 A/B: when __stage7Live is set, capture the TRUE LIVE LAW
  // (no sheet-grade emissive override) and name shots J-fish-<id>-<tag>
  // so fish_tank_fidelity.py --sfx=<tag> can grade rung vs rung.
  const LIVE = window.__stage7Live || '';
  const SFX = LIVE ? '-' + LIVE : '';
  const sent = [];
  const ids = [...new Set(window.__fleet.map(f => f.spec && f.spec.id))];
  for (const id of ids) {
    const f = window.__fleet.find(x => x.spec && x.spec.id === id);
    if (!f || !f.mesh.parent) { sent.push(id + ':DETACHED'); continue; }
    window.__scene.traverse(o => {
      if (!o.isLight && !o.isCamera && o !== window.__scene) { o.__vis = o.visible; o.visible = false; }
    });
    for (let o = f.mesh; o; o = o.parent) o.visible = true;
    f.mesh.traverse(o => { if (o.isMesh) o.visible = true; });
    // Pin the pose: broadside to the capture camera and mid-straight gait, so the
    // tone/ink verdicts measure the skin, not a pose lottery (a nose-on moorish
    // samples one atlas band and reads flat; measured 2026-11-11). pauseAll froze
    // the loop, so writing rotation/phase directly is stable.
    // THE AXIS (settled 2026-11-11 by live box receipts): the capture camera
    // sits on world +Z looking down -Z, and the lofted GLBs carry body length
    // on local z (u = (z-zmin)/zlen exactly, corr 1.00). rotation.y = pi/2
    // therefore lays the length ALONG world x = across the frame = broadside
    // (box receipt: 2.95 x 2.33 x 0.46 at yaw pi/2; the 0.46 slab views at
    // yaw 0 are the head-on frames that produced the moorish "flat veil" -
    // an edge-on slice of a stripe-free mid-body atlas band, NOT an asset
    // fault: the file flank verts sample 13.8% ink, the sheet 13.3%).
    // 2026-11-20 (FISH-ART-05 pilot): the fixed yaw only holds for files whose
    // body length really is local z. The achilles capture posed nose-on at
    // pi/2, so the axis law is now PROBED not assumed: try all four cardinals,
    // keep the yaw with the widest world-x box (pattern proven in
    // /tmp/opencode/achilles_pin_ab.py). Loft-axis files pick pi/2 unchanged.
    let best = null;
    for (const yaw of [0, Math.PI / 2, Math.PI, -Math.PI / 2]) {
      f.mesh.rotation.set(0, yaw, 0);
      f.mesh.quaternion.setFromEuler(f.mesh.rotation);
      f.mesh.updateMatrix(true);
      f.mesh.updateWorldMatrix(true, true);
      const b = new three.Box3().setFromObject(f.mesh);
      const sx = b.max.x - b.min.x;
      if (!best || sx > best.sx) best = { yaw, sx, box: b };
    }
    f.mesh.userData.__capYaw = best.yaw;
    if (f.phase !== undefined) f.phase = 0;
    f.mesh.updateMatrix(true);
    f.mesh.updateWorldMatrix(true, false);
    const box = best.box;
    const c = box.getCenter(new three.Vector3());
    const size = box.getSize(new three.Vector3());
    const D = Math.max(size.x, size.y, size.z) * 1.9;
    cam.position.set(c.x, c.y + 0.05 * D, c.z + D);
    cam.lookAt(c);
    cam.updateProjectionMatrix();
    // Tank shot grade match: the shipped sheets carry a brighter self-lit skin
    // grade than the live water rig produces. Push emissive to full for the
    // capture so the tank fish is graded against the same tone the sheet has.
    const emisBoost = [];
    if (!LIVE) f.mesh.traverse(o => {
      if (o.isMesh && o.material) {
        emisBoost.push({ m: o.material, e: o.material.emissiveIntensity, c: o.material.color.getHex() });
        o.material.emissiveIntensity = 1.0;
        o.material.color.setHex(0x111111);
      }
    });
    (window.__composer ? window.__composer.render() : window.__renderer.render(window.__scene, cam));
    for (const { m, e, c } of emisBoost) { m.emissiveIntensity = e; m.color.setHex(c); }
    await fetch('http://127.0.0.1:8082/shot?name=J-fish-' + id + SFX, {
      method: 'POST', body: window.__renderer.domElement.toDataURL('image/png'),
    });
    sent.push('J-fish-' + id);
    // Companion SILHOUETTE frame, same frozen pose and camera. THE TRUE SIL LAW
    // (BOARD 2026-11-12 06:0x): swap each mesh's OWN material for a white
    // MeshBasicMaterial - renderer.overrideMaterial SILENTLY NO-OPS on the custom-
    // shader fish and produced fake, fish-coloured masks for a month (measured).
    // Verify before POST: read back the centre pixel; it must be tone-mapped
    // white (~227) or the frame is rejected (silcheck law).
    const white = new three.MeshBasicMaterial({ color: 0xffffff });
    const mats = new Map();
    f.mesh.traverse(o => { if (o.isMesh) { mats.set(o, o.material); o.material = white; } });
    (window.__composer ? window.__composer.render() : window.__renderer.render(window.__scene, cam));
    const gl = window.__renderer.getContext();
    const px = new Uint8Array(4);
    gl.readPixels(window.__renderer.domElement.width >> 1,
                  window.__renderer.domElement.height >> 1, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
    if (Math.min(px[0], px[1], px[2]) < 200) throw new Error('silcheck FAIL ' + px.join('/'));
    await fetch('http://127.0.0.1:8082/shot?name=J-fish-' + id + SFX + '-sil', {
      method: 'POST', body: window.__renderer.domElement.toDataURL('image/png'),
    });
    for (const [o, mm] of mats) o.material = mm;
    white.dispose();
    window.__scene.traverse(o => { if (o.__vis !== undefined) o.visible = o.__vis; });
  }
  return { sent };
})()
