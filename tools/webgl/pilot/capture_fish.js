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
    f.mesh.rotation.set(0, Math.PI / 2, 0);
    f.mesh.quaternion.setFromEuler(f.mesh.rotation);
    if (f.phase !== undefined) f.phase = 0;
    f.mesh.updateMatrix(true);
    f.mesh.updateWorldMatrix(true, false);
    const box = new three.Box3().setFromObject(f.mesh);
    const c = box.getCenter(new three.Vector3());
    const size = box.getSize(new three.Vector3());
    const D = Math.max(size.x, size.y, size.z) * 1.9;
    cam.position.set(c.x, c.y + 0.05 * D, c.z + D);
    cam.lookAt(c);
    cam.updateProjectionMatrix();
    window.__renderer.render(window.__scene, cam);
    await fetch('http://127.0.0.1:8082/shot?name=J-fish-' + id, {
      method: 'POST', body: window.__renderer.domElement.toDataURL('image/png'),
    });
    sent.push('J-fish-' + id);
    // Companion SILHOUETTE frame, same frozen pose and camera: renderer.overrideMaterial
    // paints every visible mesh one color, so the mask is pose-exact and LUMINANCE-
    // INDEPENDENT. The color-difference mask alone oscillated on dark renders (moorish
    // read 44% ink then 158/0% on the SAME frozen fish, 2026-11-11); the gate uses
    // this frame as the pixel set when present.
    const three0 = three; // keep scope explicit for the override block
    const white = new three0.MeshBasicMaterial({ color: 0xffffff });
    window.__renderer.overrideMaterial = white;
    window.__renderer.render(window.__scene, cam);
    await fetch('http://127.0.0.1:8082/shot?name=J-fish-' + id + '-sil', {
      method: 'POST', body: window.__renderer.domElement.toDataURL('image/png'),
    });
    window.__renderer.overrideMaterial = null;
    white.dispose();
    window.__scene.traverse(o => { if (o.__vis !== undefined) o.visible = o.__vis; });
  }
  return { sent };
})()
