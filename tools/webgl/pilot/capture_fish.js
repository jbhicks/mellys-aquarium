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
    window.__scene.traverse(o => {
      if (!o.isLight && !o.isCamera && o !== window.__scene) { o.__vis = o.visible; o.visible = false; }
    });
    for (let o = f.mesh; o; o = o.parent) o.visible = true;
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
    window.__scene.traverse(o => { if (o.__vis !== undefined) o.visible = o.__vis; });
  }
  return { sent };
})()
