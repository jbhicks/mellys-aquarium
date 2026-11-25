// Studio turn-pose film driver (per fishcore turn convention, spec §5 rig).
// Run via browser.evaluate after navigating to ?bake=<id>. Re-isolates scene
// children before EVERY render (the leak lesson: objects reappear between
// frames otherwise). POSTs 3200x1800 negatives B-turn-<id>-f0..2 to :8082.
// AMP = 25% of the species swim uAmp: body stiff through the turn, but the
// membrane keeps breathing (witness law). UBREATH set below if needed.
async function filmTurn(id, amp, balance) {
  // balance = { d, s } exactly as in swim_film_driver.js filmSwim: DEFAULT {1,1}
  // keeps every existing call byte-identical; non-default ONLY from a level-held
  // rig_tone_sweep row. A species filmed at a rig balance on its swim sheet must
  // get the same balance on its turn sheet, or the two families disagree in tone.
  balance = balance || {};
  const d = balance.d || 1.0, s = balance.s || 1.0;
  const T = await import('three');
  const S = window.__scene, C = window.__camera, R = window.__renderer;
  const fish = window.__fleet[0];
  window.pauseAll(true);
  const oldBg = S.background; S.background = null;
  const oldFog = S.fog; S.fog = null;
  R.setClearColor(0x000000, 0);
  S.children.filter(o => o.isLight).forEach(l => { S.remove(l); });
  const key = new T.DirectionalLight(0xffede0, 2.6 * s); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0 * d * s); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9 * d * s); S.add(hemi);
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
    // THE HALF-TURN LAW, same as swim_film_driver.js L38: rotation here is
    // relative to the AUTHORED mesh, so for a flip species (face painted at
    // the s=1 end, e.g. stripebelly_puffer since 2026-11-12) the turn must
    // start from yaw PI/2+PI or the camera watches the tail come around.
    fish.mesh.rotation.set(0, Math.PI / 2 + (fish.flip ? Math.PI : 0) - th * Math.PI / 180, 0);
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

// ---- turn2: parameterized full-turn source poses (2026-11-13, step-2 evidence) ----
// filmTurn above stays the untouched legacy/control path, byte-identical.
// filmTurn2 uses the SAME rig (lights, 3200x1800 RT, camera, per-render isolation,
// uBob 0, uPhase 0.25, metalness 0) but films an ARBITRARY yaw list — the turn2
// sheet is 5 cells over yaw 0..90 (broadside -> head-on), and the runtime's second
// half is their mirrored reverse: that mirror is a HYPOTHESIS UNDER TEST here, so
// every pose also reports its measurements for the check, nothing is assumed.
// Fixed anatomical pivot/scale law: the anchor is the MESH-LOCAL ORIGIN (the wave
// pivot, uPivot=(0,0,0)) projected through the camera — NEVER per-pose bbox
// recentering, and never a per-pose camera move. Per pose returns:
//   pivot px, alpha(>8) bbox (image coords, y down), w/h, area, fill,
//   centroid px, edge-touching px (clipping probe), POST status.
// prefix names the negatives <prefix>-f<k>, default B2-turn-<id> (:8082 adds .png).
// FISH-MOVE-06 opt-in. balance.bend = 0 (default) is the shipped rigid yaw:
// the material compiler is not touched, so an ordinary filmTurn2 call is the
// same program as before. A positive bend is the fraction of the commanded
// yaw the tail trails (0.6 = the witnessed prototype). Head (s near 0) keeps
// the mesh yaw; the tail rotates back about the film pivot. Not a channel byte.
function installTurnBend(fish) {
  if (fish.__bendInstalled) return fish.__uBend;
  const uBend = { value: 0 };
  fish.__uBend = uBend;
  const hook = 'vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;';
  const glsl = `
        {
          float alpha = 0.60 * uBend * smoothstep(0.12, 1.0, s);
          alpha += 0.10 * uBend * smoothstep(0.88, 1.0, s);
          float cba = cos(alpha), sba = sin(alpha);
          vec3 bq = transformed - uPivot;
          bq = vec3(bq.x * cba + bq.z * sba, bq.y, -bq.x * sba + bq.z * cba);
          transformed = bq + uPivot;
        }
        `;
  fish.mesh.traverse(ch => {
    if (!ch.material || !ch.material.isMaterial) return;
    const mats = Array.isArray(ch.material) ? ch.material : [ch.material];
    for (const mat of mats) {
      const prev = mat.onBeforeCompile;
      mat.onBeforeCompile = (shader) => {
        if (prev) prev(shader);
        shader.uniforms.uBend = uBend;
        if (shader.vertexShader.indexOf('uniform float uBend') < 0)
          shader.vertexShader = shader.vertexShader.replace(
            'uniform float uNrmFix;', 'uniform float uNrmFix;\n        uniform float uBend;');
        if (shader.vertexShader.indexOf('float alpha = 0.60 * uBend') < 0
            && shader.vertexShader.indexOf(hook) >= 0)
          shader.vertexShader = shader.vertexShader.replace(hook, glsl + '\n        ' + hook);
      };
      mat.customProgramCacheKey = () => 'turn2-cbend';
      mat.needsUpdate = true;
    }
  });
  fish.__bendInstalled = true;
  return uBend;
}

async function filmTurn2(id, amp, ys, prefix, balance) {
  // balance = { d, s } exactly as in filmTurn/filmSwim: DEFAULT {1,1} keeps the
  // shipped rig; non-default ONLY from a level-held rig_tone_sweep row.
  // balance.bend (FISH-MOVE-06) is opt-in and defaults off.
  balance = balance || {};
  const d = balance.d || 1.0, s = balance.s || 1.0;
  const bend = +balance.bend || 0;
  const T = await import('three');
  const S = window.__scene, C = window.__camera, R = window.__renderer;
  const fish = window.__fleet[0];
  window.pauseAll(true);
  const oldBg = S.background; S.background = null;
  const oldFog = S.fog; S.fog = null;
  R.setClearColor(0x000000, 0);
  S.children.filter(o => o.isLight).forEach(l => { S.remove(l); });
  const key = new T.DirectionalLight(0xffede0, 2.6 * s); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0 * d * s); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9 * d * s); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.uniforms.uAmp.value = amp; fish.uniforms.uPivot.value.set(0, 0, 0);
  fish.uniforms.uBob.value = 0; fish.uniforms.uPhase.value = 0.25;
  fish.mesh.traverse(ch => { if (ch.material) { ch.material.metalness = 0; ch.material.needsUpdate = true; } });
  // Opt-in only. bend=0 never installs the shader, so the rigid program is unchanged.
  const uBend = bend ? installTurnBend(fish) : null;
  R.setPixelRatio(1);
  const RT = new T.WebGLRenderTarget(3200, 1800, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  C.fov = 32; C.aspect = 3200 / 1800; C.position.set(0, 0.3, 5); C.up.set(0, 1, 0);
  C.lookAt(0, 0.3, -5); C.updateProjectionMatrix(); C.updateMatrixWorld(true);
  const oc = new OffscreenCanvas(3200, 1800), cx = oc.getContext('2d', { willReadFrequently: true });
  const out = [], poses = [];
  for (let k = 0; k < ys.length; k++) {
    const th = ys[k];
    if (uBend) uBend.value = bend * th * Math.PI / 180;
    // THE HALF-TURN LAW, identical to filmTurn above: rotation is relative to the
    // AUTHORED mesh, so a flip species (face at the s=1 end, e.g. puffer) starts
    // at yaw PI/2+PI or the camera watches the tail come around.
    fish.mesh.rotation.set(0, Math.PI / 2 + (fish.flip ? Math.PI : 0) - th * Math.PI / 180, 0);
    fish.mesh.updateMatrixWorld(true);
    for (const ch of S.children) {            // isolate before EVERY render
      if (ch === fish.mesh || rig.has(ch)) continue;
      if (ch.__wv === undefined) ch.__wv = ch.visible;
      ch.visible = false;
    }
    // anatomical pivot: mesh-local origin -> world -> NDC -> image px (y down)
    const pv = fish.mesh.localToWorld(new T.Vector3(0, 0, 0)).project(C);
    const pivotX = (pv.x + 1) / 2 * 3200, pivotY = (1 - pv.y) / 2 * 1800;
    R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, C);
    const buf = new Uint8Array(3200 * 1800 * 4);
    R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf);
    R.setRenderTarget(null);
    const img = cx.createImageData(3200, 1800);
    for (let y = 0; y < 1800; y++) { const src = (1799 - y) * 3200 * 4;
      img.data.set(buf.subarray(src, src + 3200 * 4), y * 3200 * 4); }
    // FULL alpha scan (buffer is bottom-up; bbox reported in image coords):
    // bbox, area, centroid and edge-touching in one pass, threshold >8 = filmTurn's.
    let minX = 1e9, maxX = -1, minY = 1e9, maxY = -1, area = 0, sx = 0, sy = 0, edge = 0;
    for (let y = 0; y < 1800; y++) {
      const row = y * 3200 * 4;
      for (let x = 0; x < 3200; x++) {
        if (buf[row + x * 4 + 3] <= 8) continue;
        area++; sx += x; sy += y;
        if (x < minX) minX = x; if (x > maxX) maxX = x;
        if (y < minY) minY = y; if (y > maxY) maxY = y;
        if (x <= 1 || x >= 3198 || y <= 1 || y >= 1798) edge++;
      }
    }
    cx.putImageData(img, 0, 0);
    const blob = await oc.convertToBlob({ type: 'image/png' });
    const ab = await blob.arrayBuffer();
    const u8 = new Uint8Array(ab); let bin = '';
    for (let i = 0; i < u8.length; i += 8192) bin += String.fromCharCode.apply(null, u8.subarray(i, i + 8192));
    const st = await (await fetch('http://127.0.0.1:8082/shot?name=' + (prefix || 'B2-turn-' + id) + '-f' + k,
      { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
    out.push(st);
    const w = maxX - minX + 1, h = maxY - minY + 1;
    poses.push({
      yaw: th,
      pivot: [Math.round(pivotX * 10) / 10, Math.round(pivotY * 10) / 10],
      bbox: [minX, 1799 - maxY, maxX, 1799 - minY],
      w, h, area,
      fill: Math.round(area / (w * h) * 1000) / 1000,
      centroid: [Math.round(sx / area), Math.round(sy / area)],
      edge, status: st
    });
  }
  S.children.filter(o => rig.has(o)).forEach(l => S.remove(l));
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  return { statuses: out.join(','), poses };
}
window.__filmTurn2 = filmTurn2;

// ---- posture: pitch/bank partial poses for the FISH-MOVE-02 art lane (2026-11-20) ----
// Same rig as filmTurn2 (byte-equal lights/camera/isolation/thresholds), but the
// rotation is the RUNTIME'S OWN Euler: rotation.x = pitch, .y = yaw (half-turn law),
// .z = bank (main.js L1545-1550). poses = [{yaw, pitch, bank}] in DEGREES.
// Adds a PCA principal-axis angle (degrees, alpha>8 mask, step 8) per pose so the
// tilt of the silhouette is MEASURED, not assumed. Negatives <prefix>-f<k>.
async function filmPosture(id, amp, posesIn, prefix, balance) {
  balance = balance || {};
  const d = balance.d || 1.0, s = balance.s || 1.0;
  const T = await import('three');
  const S = window.__scene, C = window.__camera, R = window.__renderer;
  const fish = window.__fleet[0];
  window.pauseAll(true);
  const oldBg = S.background; S.background = null;
  const oldFog = S.fog; S.fog = null;
  R.setClearColor(0x000000, 0);
  S.children.filter(o => o.isLight).forEach(l => { S.remove(l); });
  const key = new T.DirectionalLight(0xffede0, 2.6 * s); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0 * d * s); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9 * d * s); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.uniforms.uAmp.value = amp; fish.uniforms.uPivot.value.set(0, 0, 0);
  fish.uniforms.uBob.value = 0; fish.uniforms.uPhase.value = 0.25;
  fish.mesh.traverse(ch => { if (ch.material) { ch.material.metalness = 0; ch.material.needsUpdate = true; } });
  R.setPixelRatio(1);
  const RT = new T.WebGLRenderTarget(3200, 1800, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  C.fov = 32; C.aspect = 3200 / 1800; C.position.set(0, 0.3, 5); C.up.set(0, 1, 0);
  C.lookAt(0, 0.3, -5); C.updateProjectionMatrix(); C.updateMatrixWorld(true);
  const oc = new OffscreenCanvas(3200, 1800), cx = oc.getContext('2d', { willReadFrequently: true });
  const out = [], poses = [];
  for (let k = 0; k < posesIn.length; k++) {
    const P = posesIn[k];
    const th = P.yaw || 0;
    fish.mesh.rotation.set((P.pitch || 0) * Math.PI / 180,
      Math.PI / 2 + (fish.flip ? Math.PI : 0) - th * Math.PI / 180,
      (P.bank || 0) * Math.PI / 180);
    fish.mesh.updateMatrixWorld(true);
    for (const ch of S.children) {            // isolate before EVERY render
      if (ch === fish.mesh || rig.has(ch)) continue;
      if (ch.__wv === undefined) ch.__wv = ch.visible;
      ch.visible = false;
    }
    const pv = fish.mesh.localToWorld(new T.Vector3(0, 0, 0)).project(C);
    const pivotX = (pv.x + 1) / 2 * 3200, pivotY = (1 - pv.y) / 2 * 1800;
    R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, C);
    const buf = new Uint8Array(3200 * 1800 * 4);
    R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf);
    R.setRenderTarget(null);
    const img = cx.createImageData(3200, 1800);
    for (let y = 0; y < 1800; y++) { const src = (1799 - y) * 3200 * 4;
      img.data.set(buf.subarray(src, src + 3200 * 4), y * 3200 * 4); }
    let minX = 1e9, maxX = -1, minY = 1e9, maxY = -1, area = 0, sx = 0, sy = 0, edge = 0;
    for (let y = 0; y < 1800; y++) {
      const row = y * 3200 * 4;
      for (let x = 0; x < 3200; x++) {
        if (buf[row + x * 4 + 3] <= 8) continue;
        area++; sx += x; sy += y;
        if (x < minX) minX = x; if (x > maxX) maxX = x;
        if (y < minY) minY = y; if (y > maxY) maxY = y;
        if (x <= 1 || x >= 3198 || y <= 1 || y >= 1798) edge++;
      }
    }
    let mxx = 0, myy = 0, mxy = 0;            // second moments for PCA (step 8)
    const cxx = sx / Math.max(area, 1), cyy = sy / Math.max(area, 1);
    for (let y = 0; y < 1800; y += 8) {
      const row = y * 3200 * 4;
      for (let x = 0; x < 3200; x += 8) {
        if (buf[row + x * 4 + 3] <= 8) continue;
        const dx = x - cxx, dy = y - cyy;
        mxx += dx * dx; myy += dy * dy; mxy += dx * dy;
      }
    }
    const tilt = Math.atan2(2 * mxy, mxx - myy) * 90 / Math.PI;
    cx.putImageData(img, 0, 0);
    const blob = await oc.convertToBlob({ type: 'image/png' });
    const ab = await blob.arrayBuffer();
    const u8 = new Uint8Array(ab); let bin = '';
    for (let i = 0; i < u8.length; i += 8192) bin += String.fromCharCode.apply(null, u8.subarray(i, i + 8192));
    const st = await (await fetch('http://127.0.0.1:8082/shot?name=' + (prefix || 'B-posture-' + id) + '-f' + k,
      { method: 'POST', body: 'data:image/png;base64,' + btoa(bin) })).status;
    out.push(st);
    const w = maxX - minX + 1, h = maxY - minY + 1;
    poses.push({ name: P.name, yaw: th, pitch: P.pitch || 0, bank: P.bank || 0,
      pivot: [Math.round(pivotX * 10) / 10, Math.round(pivotY * 10) / 10],
      bbox: [minX, 1799 - maxY, maxX, 1799 - minY], w, h, area,
      fill: Math.round(area / (w * h) * 1000) / 1000, tiltDeg: Math.round(tilt * 10) / 10, edge, status: st });
  }
  S.children.filter(o => rig.has(o)).forEach(l => { S.remove(l); });
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  return { statuses: out.join(','), poses };
}
window.__filmPosture = filmPosture;
