// j_rt_capture.js - deterministic J-pair capture for render-space hole/tone gates.
// THE CANVAS PATH IS DEMONSTRABLY BROKEN: renderer.render() straight to the canvas
// (the capture_fish.js path) leaves the composited frame untouched under
// preserveDrawingBuffer:false - every J pair re-shot 2026-11-13 21:34 has a
// byte-identical color/sil ("sil" = the color frame, the exact fault that made
// spotfin's 4.31% a garbage reading). This path renders to a HalfFloat
// WebGLRenderTarget and reads pixels back synchronously: pose-exact, race-free,
// and it reproduces the page's OutputPass (three ACESFilmic @ exposure 1.05 +
// sRGB encode) in JS, so the frame matches what the composer shows.
// usage: addScriptTag this file, then __jrt({ids:[...], pause:true})
(async () => {
  window.__jrt = async function (opts) {
    opts = opts || {};
    const IDS = opts.ids || [...new Set((window.__fleet || []).map(f => f.spec && f.spec.id))];
    const W = opts.width || 1600;
    const H = opts.height || 900;
    if (opts.pause !== false) window.pauseAll && window.pauseAll(true);
    const T = await import('three');
    const R = window.__renderer, S = window.__scene, CAM = window.__camera;
    const rt = new T.WebGLRenderTarget(W, H, { type: T.FloatType, format: T.RGBAFormat });
    const buf = new Float32Array(W * H * 4);
    const cnv = document.createElement('canvas');
    cnv.width = W; cnv.height = H;
    const ctx = cnv.getContext('2d');
    const E = 1.05 / 0.6;
    const aces = (x) => (x * (x + 0.0245786) - 0.000090537) / (x * (0.983729 * x + 0.4329510) + 0.238081);
    const encode = () => {
      const img = ctx.createImageData(W, H);
      const d = img.data;
      for (let i = 0; i < W * H; i++) {
        for (let c = 0; c < 3; c++) {
          let v = Math.max(0, Math.min(4, buf[i * 4 + c] * E));
          v = Math.max(0, Math.min(1, aces(v)));
          d[i * 4 + c] = Math.round((v <= 0.0031308 ? v * 12.92 : 1.055 * Math.pow(v, 1 / 2.4) - 0.055) * 255);
        }
        d[i * 4 + 3] = Math.round(Math.max(0, Math.min(1, buf[i * 4 + 3])) * 255);
      }
      ctx.putImageData(img, 0, 0);
      return cnv.toDataURL('image/png');
    };
    const oldSize = new T.Vector2();
    R.getSize(oldSize);
    const sent = [];
    for (const id of IDS) {
      const f = (window.__fleet || []).find(x => x.spec && x.spec.id === id);
      if (!f || !f.mesh.parent) { sent.push(id + ':DETACHED'); continue; }
      const vis = [];
      S.traverse(o => {
        if (!o.isLight && !o.isCamera && o !== S) { vis.push([o, o.visible]); o.visible = false; }
      });
      for (let o = f.mesh; o; o = o.parent) o.visible = true;
      f.mesh.traverse(o => { if (o.isMesh) o.visible = true; });
      f.mesh.rotation.set(0, Math.PI / 2, 0);
      f.mesh.quaternion.setFromEuler(f.mesh.rotation);
      if (f.phase !== undefined) f.phase = 0;
      // TRUE REST POSE for both frames: scene.overrideMaterial replaces the
      // custom shader (wave and all), so the color frame is pinned to the same
      // rest geometry the silhouette frame shows - pose-exactness by
      // construction, not by hoping the paused uPhase agrees. Amplitude is
      // restored after the pair.
      const amp0 = f.uniforms.uAmp.value, bob0 = f.uniforms.uBob ? f.uniforms.uBob.value : null;
      f.uniforms.uAmp.value = 0;
      if (f.uniforms.uBob) f.uniforms.uBob.value = 0;
      f.uniforms.uPhase.value = 0;
      f.mesh.updateMatrix(true);
      f.mesh.updateWorldMatrix(true, false);
      const box = new T.Box3().setFromObject(f.mesh);
      const c = box.getCenter(new T.Vector3());
      const size = box.getSize(new T.Vector3());
      const D = Math.max(size.x, size.y, size.z) * 1.9;
      CAM.position.set(c.x, c.y + 0.05 * D, c.z + D);
      CAM.lookAt(c);
      CAM.updateProjectionMatrix();
      R.setRenderTarget(rt);
      R.render(S, CAM);
      R.readRenderTargetPixels(rt, 0, 0, W, H, buf);
      const color = encode();
      const white = new T.MeshBasicMaterial({ color: 0xffffff });
      // opts.silSide = 'double' (2026-11-14): the live see-through A/B - the shipped SIL
      // law is FrontSide, so an enclosed-background hole mixes two causes: a genuine
      // geometry hole and a back-face culled where the shell's winding faces inward. The
      // same frame with DoubleSide SIL separates them: culling holes fill (fixable by
      // side/winding), geometry holes stay (fixable by geometry).
      if (opts.silSide === 'double') white.side = T.DoubleSide;
      // three r162 moved overrideMaterial from the renderer to the Scene - the
      // old renderer property is silently ignored on r187 (measured 2026-11-13:
      // the canvas-path override was a NO-OP, which is why every J sil shot
      // with this rig equals its color frame). scene.overrideMaterial is the
      // live API.
      S.overrideMaterial = white;
      R.render(S, CAM);
      R.readRenderTargetPixels(rt, 0, 0, W, H, buf);
      S.overrideMaterial = null;
      white.dispose();
      const sil = encode();
      R.setRenderTarget(null);
      if (color === sil) { sent.push(id + ':SIL-BROKEN'); }
      else {
        await fetch('http://127.0.0.1:8082/shot?name=' + (opts.prefix || 'J-fish-') + id,
          { method: 'POST', body: color });
        await fetch('http://127.0.0.1:8082/shot?name=' + (opts.prefix || 'J-fish-') + id + '-sil' +
          (opts.silSfx || ''), { method: 'POST', body: sil });
        sent.push(id + ':ok');
      }
      vis.forEach(([o, v]) => { o.visible = v; });
      f.uniforms.uAmp.value = amp0;
      if (f.uniforms.uBob && bob0 !== null) f.uniforms.uBob.value = bob0;
    }
    rt.dispose();
    document.documentElement.dataset.jrt = sent.join(' ');
    return sent;
  };
  document.documentElement.dataset.jrtReady = '1';
})();
