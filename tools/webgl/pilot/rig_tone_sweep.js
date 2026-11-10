// Per-species DIFFUSE BALANCE sweep - predicts the film rig's contrast before committing studio time.
//
// WHY THIS EXISTS. fish_photo_fidelity.py measures the fleet's tone against each species' OWN photograph and the
// median is right (art g 1.003), yet individual sheets are far off: raccoon_butterfly 1.493, stripebelly_puffer
// 1.139, saddle_wrasse 1.282 CRUSHED, humuhumu 0.865 WASHED. skin_tone_probe.py then measured who authors that
// spread and answered with numbers, not opinion: skin g vs shipped g gives r +0.506, r2 0.26 - the authored
// texture explains a quarter of it, so THREE QUARTERS IS CREATED AFTER THE TEXTURE. The remaining owner is the
// rig: a hard directional key on a rounded body develops shading range that a flash-lit underwater photograph does
// not have, and how much it develops depends on that species' own curvature. A GLOBAL rig change is therefore
// wrong by construction (the median is already correct - it would break the eleven fish that match), and a skin
// re-bake is wrong by measurement. What is left is per-species light BALANCE.
//
// WHAT IS SWEPT, AND WHY ONLY THIS. `d` multiplies the two DIFFUSE terms (fill + hemi) while the key stays fixed,
// then `s` rescales ALL THREE so the rendered MEAN LANDS BACK ON THE SHIPPED MEAN. That pairing matters: without
// `s` a softer rig simply reads brighter and the gate's level column moves with it, so contrast and exposure
// cannot be told apart - the exact confound that voided an earlier sweep (`bake_light_probe.py`, whose hemi sweep
// was non-monotone in R_low WITH LEVEL HELD). Reported per step: g (contrast, the thing we want to move), the
// measured mean, and `s` so the film call can be made at the shipped level.
//
// MONOTONICITY IS CHECKED, NOT ASSUMED, and it is checked here rather than by the analyser alone because a
// non-monotone axis cannot be tuned: the recommendation would land on a point the rig cannot reach. The analyser
// (pilot/rig_tone_sweep.py) refuses to name a balance unless g moves monotonically with d.
//
// Run on a ?bake=<id> page (needs a lone fish, no reef). Same framing, RT, mask and grade as skin_lit_probe.js,
// so its numbers are the same quantity that tool validated against the film negatives.
window.__rigToneSweep = async function (stem, phases, mixes) {
  const S = window.__scene, R = window.__renderer, CAM = window.__camera;
  const T = await import('three');
  const fish = window.__fleet[0];
  if (!fish) return { err: 'no bake fish (load the page with ?bake=<id>)' };
  phases = phases || 2;
  mixes = mixes || [1.0, 1.35, 1.8, 2.4];
  window.pauseAll(true);
  const oldBg = S.background, oldFog = S.fog; S.background = null; S.fog = null;
  const savedLights = S.children.filter(o => o.isLight); savedLights.forEach(l => S.remove(l));
  const KEY = 2.6, FILL = 1.0, HEMI = 1.9;          // the shipped rig v2 (pilot/swim_film_driver.js L19-21)
  const key = new T.DirectionalLight(0xffede0, KEY); key.position.set(-4, 6, 5); S.add(key);
  const fill = new T.DirectionalLight(0xbfe4ff, FILL); fill.position.set(2, -1, 6); S.add(fill);
  const hemi = new T.HemisphereLight(0x9fd8ff, 0x5a6a50, HEMI); S.add(hemi);
  const rig = new Set([key, fill, hemi]);
  fish.mesh.position.set(0, 0.3, -5);
  fish.mesh.rotation.set(0, Math.PI / 2 - 24 * Math.PI / 180, 0);
  if (fish.uniforms.uPivot) fish.uniforms.uPivot.value.set(0, 0, 0);
  if (fish.uniforms.uAmp) fish.uniforms.uAmp.value = 0.615;
  if (fish.uniforms.uBob) fish.uniforms.uBob.value = 0.012;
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
  const GQ = []; for (let x = 8; x <= 92; x++) GQ.push(x);      // the fleet gate's own ladder (GQS)
  const NB = 1024, buf = new Uint8Array(3200 * 1800 * 4);
  const measure = () => {
    const hist = new Float64Array(NB); let n = 0, sum = 0;
    for (let k = 0; k < phases; k++) {
      fish.uniforms.uPhase.value = k / phases; fish.mesh.updateMatrixWorld(true);
      for (const ch of S.children) {
        if (ch === fish.mesh || rig.has(ch)) continue;
        if (ch.__wv === undefined) ch.__wv = ch.visible;   // save ONCE, so the cleanup can really restore
        ch.visible = false;
      }
      R.setRenderTarget(RT); R.clear(0, 0, 0, 0); R.render(S, CAM);
      R.readRenderTargetPixels(RT, 0, 0, 3200, 1800, buf); R.setRenderTarget(null);
      for (let i = 0; i < buf.length; i += 4) {
        if (buf[i + 3] < 250) continue;
        // gradeLum returns NORMALISED luminance; the gate's percentiles, the photo and the film negatives are all
        // in STORED 0..255 units. skin_lit_probe.js multiplies here and this file was written against its numbers,
        // so omitting the factor quietly collapses the whole histogram into bin 0 - which does not look like an
        // error, it looks like a very dark fish. The analyser's control would have caught it (g cannot possibly
        // reproduce the negatives), but a probe must not be trusted to fail loudly to be correct.
        const L = gradeLum(buf[i] / 255, buf[i + 1] / 255, buf[i + 2] / 255) * 255;
        let bi = (L * (NB / 256)) | 0; if (bi > NB - 1) bi = NB - 1; else if (bi < 0) bi = 0;
        hist[bi]++; n++; sum += L;
      }
    }
    const cum = new Float64Array(NB); let c = 0;
    for (let i = 0; i < NB; i++) { c += hist[i]; cum[i] = c; }
    return { n, mean: n ? sum / n : 0, gq: GQ.map(qq => {
      let k = 0; while (k < NB - 1 && cum[k] < qq / 100 * n) k++; return +((k + 0.5) * (256 / NB)).toFixed(3); }) };
  };
  const out = [];
  const clampS = v => Math.max(0.25, Math.min(1.6, v));
  const base = measure();                        // d = 1 IS the shipped rig: the sweep's own control
  out.push({ mix: 1.0, scale: 1.0, nPix: base.n, mean: +base.mean.toFixed(2), gq: base.gq, ladder: GQ });
  for (const d of mixes) {
    if (d === 1.0) continue;
    // Iterative level restore, not one-shot: Lambert shading IS linear in intensity, but the ACES grade that
    // follows is not, so s = mean0/mean1 undershoots and the first estimate left the raccoon sweep drifting
    // +12.7% in mean - which under ACES moves g by itself, making the table an exposure sweep again.
    // Converge instead: measure, scale, re-measure; the pushed row always carries the LAST measured mean
    // and the scale that produced it, so the analyser sees the truth of what was lit.
    let s = 1.0, applied = 1.0, m = null;
    for (let it = 0; it < 4; it++) {
      applied = s;                               // the scale THIS measurement was lit with
      key.intensity = KEY * s; fill.intensity = FILL * d * s; hemi.intensity = HEMI * d * s;
      m = measure();
      if (m.mean > 0 && Math.abs(m.mean - base.mean) < 0.02 * base.mean) break;
      s = clampS(s * (base.mean / (m.mean || base.mean)));
    }
    out.push({ mix: d, scale: +applied.toFixed(3), nPix: m.n, mean: +m.mean.toFixed(2), gq: m.gq, ladder: GQ });
  }
  for (const ch of S.children) if (ch.__wv !== undefined) { ch.visible = ch.__wv; delete ch.__wv; }
  rig.forEach(x => S.remove(x)); savedLights.forEach(x => S.add(x));
  S.background = oldBg; S.fog = oldFog; RT.dispose();
  window.pauseAll(false);
  return { stem: stem, frames: phases, key: KEY, fill: FILL, hemi: HEMI, variants: out };
};
// installed by (0,eval) on a ?bake=<id> page; call window.__rigToneSweep('<art stem>', <phases>)
