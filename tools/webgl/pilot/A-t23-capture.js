// A-t23-capture.js - early-evidence poses for a staged per-species tang morph.
// Same rig as A-ytmorph-ab.js (lights/camera/isolation), but the candidate GLB
// arrives via the caller's Playwright route intercept - no in-place geometry
// swap. Names: A-t23-<id>-<pose>.png via the shot sink.
(async () => {
  try {
    const q = new URLSearchParams((document.currentScript && document.currentScript.src.split('?')[1]) || '');
    const id = q.get('id') || 'cand';
    const S = window.__scene, C = window.__camera, R = window.__renderer;
    const fish = window.__fleet[0];
    if (window.pauseAll) window.pauseAll(true);
    const oldBg = S.background; S.background = null;
    const oldFog = S.fog; S.fog = null;
    R.setClearColor(0x000000, 0);
    S.children.filter(o => o.isLight).forEach(l => S.remove(l));
    const T = await import('three');
    const key = new T.DirectionalLight(0xffede0, 2.6); key.position.set(-4, 6, 5);
    const fill = new T.DirectionalLight(0xbfe4ff, 1.0); fill.position.set(2, -1, 6);
    const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9);
    [key, fill, hemi].forEach(l => S.add(l));
    fish.mesh.position.set(0, 0.3, -5);
    fish.uniforms.uPivot.value.set(0, 0, 0);
    fish.uniforms.uBob.value = 0;
    fish.mesh.traverse(ch => { if (ch.material) { ch.material.metalness = 0; ch.material.needsUpdate = true; } });
    R.setPixelRatio(1);
    const W = 1600, H = 1000;
    const RT = new T.WebGLRenderTarget(W, H, { samples: 0 });
    RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
    C.fov = 32; C.aspect = W / H; C.position.set(0, 0.3, 5); C.up.set(0, 1, 0);
    C.lookAt(0, 0.3, -5); C.updateProjectionMatrix();
    const out = [];
    async function shot(name) {
      fish.mesh.updateMatrixWorld(true);
      for (const ch of S.children) {
        if (ch === fish.mesh || ch === key || ch === fill || ch === hemi) continue;
        if (ch.__wv === undefined) ch.__wv = ch.visible;
        ch.visible = false;
      }
      R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, C);
      const buf = new Uint8Array(W * H * 4);
      R.readRenderTargetPixels(RT, 0, 0, W, H, buf);
      R.setRenderTarget(null);
      const oc = new OffscreenCanvas(W, H), cx = oc.getContext('2d', { willReadFrequently: true });
      const img = cx.createImageData(W, H);
      for (let y = 0; y < H; y++) { const src = (H - 1 - y) * W * 4; img.data.set(buf.subarray(src, src + W * 4), y * W * 4); }
      cx.putImageData(img, 0, 0);
      const blob = await oc.convertToBlob({ type: 'image/png' });
      const ab = await blob.arrayBuffer();
      const u8 = new Uint8Array(ab); let bin = '';
      for (let k = 0; k < u8.length; k += 8192) bin += String.fromCharCode.apply(null, u8.subarray(k, k + 8192));
      const st = await (await fetch('http://127.0.0.1:8082/shot?name=' + name,
        { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
      out.push(name + ':' + st);
    }
    const poses = [['broad', 90, 0], ['oblique', 45, 0], ['headon', 0, 0], ['gait', 90, 0.6]];
    for (const [tag, yaw, amp] of poses) {
      fish.uniforms.uAmp.value = amp; fish.uniforms.uPhase.value = 0;
      fish.mesh.rotation.set(0, yaw * Math.PI / 180, 0);
      await shot('A-t23-' + id + '-' + tag);
    }
    [key, fill, hemi].forEach(l => S.remove(l));
    for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
    S.background = oldBg; S.fog = oldFog; RT.dispose();
    document.documentElement.dataset.t23state = 'done:' + out.join(' ');
  } catch (e) {
    document.documentElement.dataset.t23state = 'error:' + String(e && e.message || e);
  }
})();
