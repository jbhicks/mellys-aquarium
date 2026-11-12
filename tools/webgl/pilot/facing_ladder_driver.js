// Facing-ladder film driver - the capture half of pilot/sheet_facing_ladder.py.
// Sibling of swim_film_driver.js and filmed by its EXACT law (yaw line, camera,
// lights, per-frame isolation, transparent RT) so the output's facing is fixed by
// construction: mesh-local nose +Z (COLOR_0 s-channel, loft_nose_gate) through
// yaw PI/2 + flip*PI - 24deg -> screen RIGHT for every unflipped species.
// Instead of color frames it POSTs 24 ALPHA-MASK frames L-fish-<id>-p0..23 to the
// shot server: the silhouette the gait-averaged facing metric grades. A
// construction-right render that reads "backward" to sheet_facing_probe's metric
// convicts the metric, not the art - that is the facing A/B.
// Run on ?bake=<id>; requires the shot server on :8082.
async function filmFacingLadder(id, frames) {
  frames = frames || 24;
  const S = window.__scene, C = window.__camera, R = window.__renderer;
  const fish = window.__fleet[0];
  window.pauseAll(true);
  const oldBg = S.background; S.background = null;
  const oldFog = S.fog; S.fog = null;
  R.setClearColor(0x000000, 0);
  S.children.filter(o => o.isLight).forEach(l => S.remove(l));
  const T = await (window.__threeP || import('three'));
  const key = new T.DirectionalLight(0xffede0, 2.6); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  // THE SHIPPED DRIVER'S OWN YAW LINE, unchanged - this file proves the facing law,
  // so it must never deviate from swim_film_driver.js here.
  fish.mesh.rotation.set(0, Math.PI / 2 + (fish.flip ? Math.PI : 0) - 24 * Math.PI / 180, 0);
  R.setPixelRatio(1);
  const W = 1600, H = 900;
  const RT = new T.WebGLRenderTarget(W, H, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  C.fov = 32; C.aspect = W / H; C.position.set(0, 0.3, 5); C.up.set(0, 1, 0);
  C.lookAt(0, 0.3, -5); C.updateProjectionMatrix();
  // mask resolution ~ shipped cell size: the metric is pixel-quantised, so the ladder
  // must be sampled at the resolution the art ships at, or super-resolution detail fakes
  // a different rise profile than the sheet the same fish produced.
  const DW = 400, DH = 225;
  const oc = new OffscreenCanvas(DW, DH), cx = oc.getContext('2d');
  const ocFull = new OffscreenCanvas(W, H), cxF = ocFull.getContext('2d', { willReadFrequently: true });
  const out = [];
  for (let i = 0; i < frames; i++) {
    fish.uniforms.uPhase.value = i / frames;
    fish.mesh.updateMatrixWorld(true);
    for (const ch of S.children) {            // isolate before EVERY render
      if (ch === fish.mesh || rig.has(ch)) continue;
      if (ch.__wv === undefined) ch.__wv = ch.visible;
      ch.visible = false;
    }
    R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, C);
    const buf = new Uint8Array(W * H * 4);
    R.readRenderTargetPixels(RT, 0, 0, W, H, buf);
    R.setRenderTarget(null);
    const img = cxF.createImageData(W, H);
    for (let y = 0; y < H; y++) { const src = (H - 1 - y) * W * 4;
      img.data.set(buf.subarray(src, src + W * 4), y * W * 4); }
    cxF.putImageData(img, 0, 0);
    cx.clearRect(0, 0, DW, DH); cx.drawImage(ocFull, 0, 0, W, H, 0, 0, DW, DH);
    const blob = await oc.convertToBlob({ type: 'image/png' });
    const ab = await blob.arrayBuffer();
    const u8 = new Uint8Array(ab); let bin = '';
    for (let k = 0; k < u8.length; k += 8192) bin += String.fromCharCode.apply(null, u8.subarray(k, k + 8192));
    const st = await (await fetch('http://127.0.0.1:8082/shot?name=L-fish-' + id + '-p' + i,
      { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
    out.push(st);
  }
  S.children.filter(o => rig.has(o)).forEach(l => S.remove(l));
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  return { statuses: out.join(','), frames: frames };
}
window.__filmFacingLadder = filmFacingLadder;
