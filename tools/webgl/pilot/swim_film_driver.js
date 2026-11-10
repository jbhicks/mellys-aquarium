// Studio swim-pose film driver (spec §5 recipe, rig v2) - the sibling of
// turn_film_driver.js. Run on ?bake=<id>; POSTs 12 phase negatives
// B-pilot-<id>-f0..11 to :8082 at 3200x1800 linear RT (samples=0).
// Recipe (docs/BAKED-ART-LIBRARY.md §5): fish at z=-5 y=0.3, yaw pi/2-24deg
// (broadside hides the lateral wave), uPivot body-center (0,0,0), species
// uAmp/uBob, per-frame scene isolation, film key rig v2 (2.6/1.0/1.9).
// This file exists because the loft-batch driver was improvised inline and
// never committed (pancake round lesson, 2026-11-09).
async function filmSwim(id, amp, bob, frames, balance) {
  frames = frames || 12;
  // balance = { d: diffuse multiplier, s: level-restore scale } - DEFAULT {1,1} IS THE SHIPPED RIG, so every
  // existing film call is byte-identical. Non-default values come ONLY from a level-held pilot/rig_tone_sweep.js
  // run whose d=1.0 control reproduced that species' own film negatives (pilot/rig_tone_sweep.py refuses
  // recommendations otherwise): the sweep measured which species' shipped contrast exceeds its own photograph
  // because of how the key rig lights THAT body, and what diffuse ratio + level restore bring it back.
  // Never hand-tune this: an unlevelled "softer rig" is an exposure change and fakes a contrast win under ACES.
  balance = balance || {};
  const d = balance.d || 1.0, s = balance.s || 1.0;
  const S = window.__scene, C = window.__camera, R = window.__renderer;
  const fish = window.__fleet[0];
  window.pauseAll(true);
  const oldBg = S.background; S.background = null;
  const oldFog = S.fog; S.fog = null;
  R.setClearColor(0x000000, 0);
  S.children.filter(o => o.isLight).forEach(l => { S.remove(l); });
  const T = await import('three');
  const key = new T.DirectionalLight(0xffede0, 2.6 * s); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0 * d * s); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9 * d * s); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  // THE HALF-TURN IS NOT OPTIONAL HERE. This line overrides main.js L740, which is where spec.flip lives, so a
  // driver that omits flip films the fish the OPPOSITE way from the live renderer - and pilot_bake.py labels
  // whatever it gets `_r` with no facing check (L168-175), so the mirrored silhouette ships as art and a runtime
  // flag fix can no longer reach it. Repeating the renderer's own expression keeps film mode and the tank in
  // lockstep: for every COLOR_0 species the measured nose is local +Z and flip is absent, so this stays the
  // historic PI/2 - 24deg; for a species that ever needs flip, the film turns with it.
  fish.mesh.rotation.set(0, Math.PI / 2 + (fish.flip ? Math.PI : 0) - 24 * Math.PI / 180, 0);
  fish.uniforms.uAmp.value = amp; fish.uniforms.uPivot.value.set(0, 0, 0);
  fish.uniforms.uBob.value = bob;
  fish.mesh.traverse(ch => { if (ch.material) { ch.material.metalness = 0; ch.material.needsUpdate = true; } });
  R.setPixelRatio(1);
  const RT = new T.WebGLRenderTarget(3200, 1800, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  C.fov = 32; C.aspect = 3200 / 1800; C.position.set(0, 0.3, 5); C.up.set(0, 1, 0);
  C.lookAt(0, 0.3, -5); C.updateProjectionMatrix();
  const oc = new OffscreenCanvas(3200, 1800), cx = oc.getContext('2d', { willReadFrequently: true });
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
    const buf = new Uint8Array(3200 * 1800 * 4);
    R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf);
    R.setRenderTarget(null);
    const img = cx.createImageData(3200, 1800);
    for (let y = 0; y < 1800; y++) { const src = (1799 - y) * 3200 * 4;
      img.data.set(buf.subarray(src, src + 3200 * 4), y * 3200 * 4); }
    cx.putImageData(img, 0, 0);
    const blob = await oc.convertToBlob({ type: 'image/png' });
    const ab = await blob.arrayBuffer();
    const u8 = new Uint8Array(ab); let bin = '';
    for (let k = 0; k < u8.length; k += 8192) bin += String.fromCharCode.apply(null, u8.subarray(k, k + 8192));
    const st = await (await fetch('http://127.0.0.1:8082/shot?name=B-pilot-' + id + '-f' + i,
      { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
    out.push(st);
  }
  S.children.filter(o => rig.has(o)).forEach(l => S.remove(l));
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  return { statuses: out.join(','), frames: frames };
}
window.__filmSwim = filmSwim;
window.__threeP = window.__threeP || import('three');
