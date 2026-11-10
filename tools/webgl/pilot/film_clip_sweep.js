// Does the film rig's SHADE side push dark species under the tone curve's black point? Run on ?bake=<id>.
//
// WHY A SEPARATE DRIVER. pilot/fish_photo_fidelity.py now reports a third tone axis, and it is not a level or
// a slope: convict_tang prints 2.96% of its body pixels at ABSOLUTE ZERO where its own photograph has 0.04%,
// achilles_tang 1.83% vs 0.02%. ACES outputs exactly 0 for anything below ~0.0019 linear (the root of its
// numerator), so everything under that arrives as one flat ink value - detail destroyed before it is ever
// stored. g cannot see it (a slope across the whole range) and neither can the plateau test (fish_banding.py
// looks for steps; a clip is missing information, not a step). Only the raw byte value and the graded
// occupancy together say what happened, which is what this file counts.
//
// WHY THE GROUND COLOUR IS THE KNOB. The lift must land on the SHADE side only, because the overall level and
// the top end are already right, and a level-held sweep of hemi-vs-key is measured NON-MONOTONE in R_low
// (1.150 -> 1.102 -> 1.137, bake_light_probe.py) - every directional or ambient light raises dark albedo
// together with bright albedo. HemisphereLight's SECOND colour is different: it illuminates only faces whose
// normals point down, i.e. belly and underside, and leaves the lit flank alone. That is the one control on
// this rig that moves the bottom of the range without moving the rest of it.
//
// THE CONTROL IS NOT OPTIONAL. The variant at the shipped constants (ground 0x5a6a50 at 1.9) must reproduce
// the shipped sheet's own clip occupancy and mean, else this page is not the bake and nothing below means
// anything - the discipline that caught the wrong-rig sweep earlier tonight (mean 85.8 against 155.4).
//
// Both passes render into an UNSIGNED BYTE RT with no tone mapping, exactly as pilot/swim_film_driver.js does
// for the shipped art, then the baker's own ACES@1.05+sRGB is applied per pixel here, because the shipped
// numbers being reproduced were produced that way.
window.__filmClipSweep = async function (stem, variants, phases) {
  const S = window.__scene, R = window.__renderer, CAM = window.__camera;
  const T = await import('three');
  const fish = window.__fleet && window.__fleet[0];
  if (!fish) return { err: 'no bake fish (load the page with ?bake=<id> and wait for boot)' };
  phases = phases || 2;
  // [sky, ground, hemi, key, fill] - ground hex is the lift under test
  variants = variants || [[0x9fd8ff, 0x5a6a50, 1.9, 2.6, 1.0]];
  window.pauseAll(true);
  const oldBg = S.background, oldFog = S.fog; S.background = null; S.fog = null;
  const savedLights = S.children.filter(o => o.isLight); savedLights.forEach(l => S.remove(l));
  const key = new T.DirectionalLight(0xffede0, 2.6); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, 1.0); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, 1.9); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.mesh.rotation.set(0, Math.PI / 2 - 24 * Math.PI / 180, 0);
  if (fish.uniforms.uPivot) fish.uniforms.uPivot.value.set(0, 0, 0);
  if (fish.uniforms.uAmp) fish.uniforms.uAmp.value = 0.615;
  if (fish.uniforms.uBob) fish.uniforms.uBob.value = 0.012;
  fish.mesh.traverse(ch => { if (ch.material) { ch.material.metalness = 0; ch.material.needsUpdate = true; } });
  R.setPixelRatio(1);
  const RT = new T.WebGLRenderTarget(3200, 1800, { samples: 0 });
  RT.texture.format = T.RGBAFormat; RT.texture.type = T.UnsignedByteType;
  CAM.fov = 32; CAM.aspect = 3200 / 1800; CAM.position.set(0, 0.3, 5); CAM.up.set(0, 1, 0);
  CAM.lookAt(0, 0.3, -5); CAM.updateProjectionMatrix();
  const ACES_IN = [[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]];
  const ACES_OUT = [[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]];
  const mul3 = (m, v) => [0, 1, 2].map(r => m[r][0] * v[0] + m[r][1] * v[1] + m[r][2] * v[2]);
  const gradeLum = (r, g, b) => {
    const c = mul3(ACES_IN, [r * (1.05 / 0.6), g * (1.05 / 0.6), b * (1.05 / 0.6)]);
    const num = c.map(v => v * (v + 0.0245786) - 0.000090537);
    const o = c.map((v, i) => Math.max(num[i] / ((0.983729 * v + 0.4329510) * v + 0.238081), 0));
    const out = mul3(ACES_OUT, o).map(v => Math.min(Math.max(v, 0), 1));
    const e = out.map(v => v <= 0.0031308 ? v * 12.92 : 1.055 * Math.pow(v, 1 / 2.4) - 0.055);
    return 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2];
  };
  const NB = 1024, buf = new Uint8Array(3200 * 1800 * 4);
  const END = [8, 15, 22, 78, 85, 92];
  const out = [];
  for (const v of variants) {
    hemi.color.setHex(v[0]); hemi.groundColor.setHex(v[1]);
    hemi.intensity = v[2]; key.intensity = v[3]; fill.intensity = v[4];
    const hist = new Float64Array(NB); let n = 0, sum = 0, bytes = 0;
    for (let k = 0; k < phases; k++) {
      fish.uniforms.uPhase.value = k / phases; fish.mesh.updateMatrixWorld(true);
      for (const ch of S.children) { if (ch === fish.mesh || rig.has(ch)) continue; ch.visible = false; }
      R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, CAM);
      R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf); R.setRenderTarget(null);
      for (let i = 0; i < buf.length; i += 4) {
        if (buf[i + 3] < 250) continue;
        // pre-grade byte census: a stored zero can be authored black, black lighting, or a negative with no
        // room left; only the byte value separates them, and only the graded number says if it shipped.
        if (buf[i] === 0 && buf[i + 1] === 0 && buf[i + 2] === 0) bytes++;
        const L = gradeLum(buf[i] / 255, buf[i + 1] / 255, buf[i + 2] / 255) * 255;
        let bi = (L * (NB / 256)) | 0; if (bi > NB - 1) bi = NB - 1; else if (bi < 0) bi = 0;
        hist[bi]++; n++; sum += L;
      }
    }
    // graded clip occupancy: the first bin holds everything ACES pushed to (near) zero, i.e. the shipped
    // ink. Thresholds match fish_photo_fidelity.clip_split so the two instruments count the same thing.
    const occ = t => { let s = 0; for (let i = 0; i * (256 / NB) < t; i++) s += hist[i]; return s / n; };
    const cum = new Float64Array(NB); let c = 0;
    for (let i = 0; i < NB; i++) { c += hist[i]; cum[i] = c; }
    const q = {};
    END.forEach(qq => { let k = 0; while (k < NB - 1 && cum[k] < qq / 100 * n) k++
      ; q[qq] = +((k + 0.5) * (256 / NB)).toFixed(3); });
    out.push({ sky: v[0], ground: v[1], hemi: v[2], key: v[3], fill: v[4], frames: phases,
      nPix: n, mean: +(sum / n).toFixed(2), zeroBytes: bytes,
      clip1: +occ(1.0).toFixed(5), clip4: +occ(4.0).toFixed(5), clip10: +occ(10.0).toFixed(5),
      q: q });
  }
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  rig.forEach(x => S.remove(x)); savedLights.forEach(x => S.add(x));
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  window.pauseAll(false);
  return { stem: stem, variants: out };
};
// installed by (0,eval) on a ?bake=<id> page:
//   window.__filmClipSweep('convict_tang', [[0x9fd8ff,0x5a6a50,1.9,2.6,1.0], ...], 2)
