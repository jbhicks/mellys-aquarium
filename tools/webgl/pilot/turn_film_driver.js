// Studio turn-pose film driver (per fishcore turn convention, spec §5 rig).
// Run via browser.evaluate after navigating to ?bake=<id>. Re-isolates scene
// children before EVERY render (the leak lesson: objects reappear between
// frames otherwise). POSTs 3200x1800 negatives B-turn-<id>-f0..2 to :8082.
// AMP = 25% of the species swim uAmp: body stiff through the turn, but the
// membrane keeps breathing (witness law). UBREATH set below if needed.
async function filmTurn(id, amp) {
  const T = await import('three');
  const S = window.__scene, C = window.__camera, R = window.__renderer;
  const fish = window.__fleet[0];
  window.pauseAll(true);
  const oldBg = S.background; S.background = null;
  const oldFog = S.fog; S.fog = null;
  R.setClearColor(0x000000, 0);
  S.children.filter(o => o.isLight).forEach(l => { S.remove(l); });
  const key = new T.DirectionalLight(0xffede0, 2.6); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.uniforms.uAmp.value = amp; fish.uniforms.uPivot.value.set(0, 0, 0);
  fish.uniforms.uBob.value = 0; fish.uniforms.uPhase.value = 0.25;
  fish.mesh.traverse(ch => { if (ch.material) { ch.material.metalness = 0; ch.material.needsUpdate = true; } });
  R.setPixelRatio(1);
  const RT = new T.WebGLRenderTarget(3200, 1800, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  C.fov = 32; C.aspect = 3200 / 1800; C.position.set(0, 0.3, 5); C.up.set(0, 1, 0);
  C.lookAt(0, 0.3, -5); C.updateProjectionMatrix();
  const oc = new OffscreenCanvas(3200, 1800), cx = oc.getContext('2d', { willReadFrequently: true });
  const out = [], widths = [];
  for (const th of [28, 58, 85]) {
    fish.mesh.rotation.set(0, Math.PI / 2 - th * Math.PI / 180, 0);
    fish.mesh.updateMatrixWorld(true);
    for (const ch of S.children) {            // isolate before EVERY render
      if (ch === fish.mesh || rig.has(ch)) continue;
      if (ch.__wv === undefined) ch.__wv = ch.visible;
      ch.visible = false;
    }
    R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, C);
    const buf = new Uint8Array(3200 * 1800 * 4);
    R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf);
    R.setRenderTarget(null);
    const img = cx.createImageData(3200, 1800);
    for (let y = 0; y < 1800; y++) { const src = (1799 - y) * 3200 * 4;
      img.data.set(buf.subarray(src, src + 3200 * 4), y * 3200 * 4); }
    let minX = 1e9, maxX = -1;
    for (let i = 3; i < buf.length; i += 4 * 7) {
      if (buf[i] > 8) { const px = (i / 4) % 3200; if (px < minX) minX = px; if (px > maxX) maxX = px; }
    }
    widths.push(maxX - minX + 1);
    cx.putImageData(img, 0, 0);
    const blob = await oc.convertToBlob({ type: 'image/png' });
    const ab = await blob.arrayBuffer();
    const u8 = new Uint8Array(ab); let bin = '';
    for (let i = 0; i < u8.length; i += 8192) bin += String.fromCharCode.apply(null, u8.subarray(i, i + 8192));
    const st = await (await fetch('http://127.0.0.1:8082/shot?name=B-turn-' + id + '-f' + out.length,
      { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
    out.push(st);
  }
  S.children.filter(o => rig.has(o)).forEach(l => S.remove(l));
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  return { statuses: out.join(','), widths };
}
window.__filmTurn = filmTurn;
