// s_landmark_film.js - ANATOMY-LANDMARK film: renders the fish with its OWN s-axis
// (aFish / COLOR_0, s=0 nose .. s=1 tail) painted as a greyscale ramp, in exactly the
// swim film pose/phases (same rig as swim_film_driver.js: yaw pi/2-24deg, z=-5, amp/bob
// law, uPhase=i/frames). This is the facing/gait instrument that does not trust any
// silhouette heuristic: the model's nose authority is in the pixels, so
// s_landmark_probe.py can ask "is the s=0 content on the right?" and "where along s
// does the travelling wave peak?" directly.
// usage (script tag): /tools/webgl/pilot/s_landmark_film.js?id=<tag>&amp=..&bob=..&frames=24
// reports: documentElement.dataset.slmstate ; POSTs L-<id>-f<i> to :8082.
(async () => {
  const me = document.currentScript || { src: '' };
  const Q = new URLSearchParams((me.src.split('?')[1] || ''));
  const id = Q.get('id') || 'fish';
  const amp = +(Q.get('amp') || 0.615);
  const bob = +(Q.get('bob') || 0.012);
  const frames = +(Q.get('frames') || 24);
  const set = t => { document.documentElement.dataset.slmstate = t; };
  try {
    set('waiting');
    let ok = false;
    for (let t = 0; t < 240 && !ok; t++) {
      ok = window.__fleet && window.__fleet.length === 1;
      if (!ok) await new Promise(r => setTimeout(r, 500));
    }
    if (!ok) { set('error: no bake fish'); return; }
    const T = window.THREE || (await import('/tools/webgl/vendor/three.module.js'));
    const fish = window.__fleet[0];
    const S = window.__scene, C = window.__camera, R = window.__renderer;
    // per-mesh material swap to a vertex-coloured basic material (TRUE SIL law: swap
    // materials, never overrideMaterial - it no-ops on these custom shaders).
    let vertCount = 0;
    fish.mesh.traverse(ch => {
      const g = ch.geometry;
      if (!g || !g.attributes || !g.attributes.aFish) return;
      const af = g.attributes.aFish.array;
      const col = new Float32Array(g.attributes.position.count * 3);
      for (let i = 0; i < g.attributes.position.count; i++) {
        const s = af[i * 2 + 1], fin = af[i * 2];
        const v = Math.max(0, Math.min(1, s));           // black nose -> white tail
        col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = v * 0.7 + fin * 0.3;
      }
      g.setAttribute('color', new T.BufferAttribute(col, 3));
      ch.material = new T.MeshBasicMaterial({ vertexColors: true, side: T.DoubleSide });
      vertCount += g.attributes.position.count;
    });
    if (!vertCount) { set('error: no aFish vertices on ' + id); return; }
    // exact swim film rig (copy of swim_film_driver.js filmSwim)
    const key = new T.DirectionalLight(0xffffff, 1); // unused by basic mat, harmless
    fish.mesh.position.set(0, 0.3, -5);
    fish.mesh.rotation.set(0, Math.PI / 2 + (fish.flip ? Math.PI : 0) - 24 * Math.PI / 180, 0);
    fish.uniforms.uAmp.value = amp; fish.uniforms.uPivot.value.set(0, 0, 0);
    fish.uniforms.uBob.value = bob;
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
      for (const ch of S.children) {
        if (ch === fish.mesh || ch.type === 'DirectionalLight' || ch.type === 'HemisphereLight' || ch.type === 'AmbientLight') continue;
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
      for (let k = 0; k < u8.length; k += 8192) bin += String.fromCharCode.apply(null, u8.subarray(k, u8.length > k + 8192 ? k + 8192 : u8.length));
      const st = await (await fetch('http://127.0.0.1:8082/shot?name=L-' + id + '-f' + i,
        { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
      out.push(st);
      set('running:' + (i + 1) + '/' + frames);
    }
    for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
    const bad = out.filter(x => x !== 200).length;
    set('done:' + out.length + ' frames, ' + vertCount + ' verts, ' + bad + ' non-200');
  } catch (e) {
    set('error: ' + String((e && e.message) || e).slice(0, 160));
  }
})();
