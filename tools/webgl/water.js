// The water: light rig, backdrop, sand, distant background layers.
//
// Everything here is what a fish swims *in*, not what swims. Two rules earned
// the hard way live in this file:
//   1. light is painted into surfaces (sand caustics, backdrop shafts), never
//      onto a translucent plane crossing the tank - a plane can never not have
//      an edge, and the eye always finds the line (README "Light shafts").
//   2. the fog colour and the backdrop's uMid/uLow are the same value, so the
//      far sand dissolves into the water instead of drawing a horizon line.
//
// createWater(scene, renderer) adds everything and returns the shared shader
// state every other module runs on: uTime (the clock) and uCaustic (the dapple
// projected onto fish), plus the texture loader.
import * as THREE from 'three';

export function createWater(scene, renderer) {
  // ---- the reef's light rig, the same one the baked sheets use --------------
  // sun overhead, soft cool fill from the camera side, warm bounce off the
  // sand, blue-green ambient (the water itself).
  const topSun = new THREE.DirectionalLight(0xeafcff, 1.65);
  topSun.position.set(2, 14, 5);
  topSun.castShadow = true;
  topSun.shadow.mapSize.set(2048, 2048);
  topSun.shadow.camera.left = -26;
  topSun.shadow.camera.right = 26;
  topSun.shadow.camera.top = 20;
  topSun.shadow.camera.bottom = -20;
  topSun.shadow.camera.near = 1;
  topSun.shadow.camera.far = 60;
  topSun.shadow.bias = -0.0008;
  topSun.shadow.radius = 4;
  topSun.shadow.blurSamples = 6;
  // A measured dial, re-measured 2026-12-07 (pilot/shadow_depth_audit.py): at
  // 0.85 the tank had drifted dark - 23.3% mean shadow depth over 2.62% of the
  // frame, where the 2026 witness claim said ~9.5-10.8%. V-69 B signed 0.40;
  // shipped-and-re-shot it reads 10.6% mean over 2.33% (fish casters 6,250 px
  // at 11.5%), reproducing the 2026 figure. Soft (radius 4) but clearly seen.
  if ('intensity' in topSun.shadow) topSun.shadow.intensity = 0.40;
  scene.add(topSun);
  // PSYCHE fix after J-gate bisect: 0x7fe9ff (hue 192°) slid lit pale-fin
  // highlights from the gate's blue band into cyan; keep it electric but hold
  // the hue in the blue window (215°) so species blues survive measurement.
  const coolFill = new THREE.DirectionalLight(0x7fbfff, 0.6);
  coolFill.position.set(10, 2, 18);
  scene.add(coolFill);
  const sandBounce = new THREE.DirectionalLight(0x8fffe0, 0.45);
  sandBounce.position.set(-2, -8, 6);
  scene.add(sandBounce);
  scene.add(new THREE.HemisphereLight(0x6a4bd9, 0x0f6e6e, 0.72));

  // ---- water backdrop --------------------------------------------------------
  // a soft vertical gradient, not a photo: deep blue at the top, lighter
  // green-blue near the sand, with the light coming from above.
  const backdropMat = new THREE.ShaderMaterial({
    depthWrite: false,
    fog: false,
    uniforms: {
      // PSYCHE pass: violet ceiling over a saturated teal horizon. uMid/uLow stay
      // EQUAL to the fog colour in main.js (law #2) — recolouring never breaks
      // the seam. Camera maths (pos z48, fov32, backdrop z-48): frame-top lands
      // at backdrop uv.y ~0.59, so the ceiling colour must ramp in BELOW that
      // (see the gradient window in the shader) or it never reads violet.
      uTop: { value: new THREE.Color(0x8630f0) },
      // uMid and uLow are the fog colour: the water has to meet the far sand
      // without a seam, so only the upper half carries the gradient.
      // VERIFY-09 delta 5 (2026-11-24): desaturated toward the A1/A2/A4 anchors;
      // moved TOGETHER with scene.fog/background in main.js (seamless-horizon law).
      uMid: { value: new THREE.Color(0x6e98ad) },
      uLow: { value: new THREE.Color(0x6e98ad) },
      uTime: { value: 0 },
    },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: `
      varying vec2 vUv;
      uniform vec3 uTop, uMid, uLow;
      uniform float uTime;
      void main() {
        float y = vUv.y;
        vec3 c = mix(uLow, uMid, smoothstep(0.0, 0.55, y));
        // PSYCHE pass: the violet ceiling lives ABOVE the far-ridge silhouette
        // (the fogged ridge line sits at uv ~0.43; law #2 requires the backdrop
        // to still BE the fog colour there or the ridge draws a hard tone line).
        // Measured: (0.5,1.0) invisible in-frame; (0.32,0.92) drew the ridge
        // cliff; (0.52,0.70) read blue because frame top is only uv ~0.59.
        c = mix(c, uTop, smoothstep(0.455, 0.585, y));
        // a broad soft shaft of light down the middle
        float glow = exp(-pow((vUv.x - 0.5) * 2.4, 2.0)) * 0.05 * smoothstep(0.15, 1.0, y);
        // Drifting god rays drawn into the water itself. The old shaft was a
        // translucent plane crossing the tank, and a plane can never not have
        // an edge: its additive glow ended in a crisp horizontal line where it
        // met the sand. Columns are soft gaussians that sway, tilt, breathe,
        // and fade out before the seabed - like the caustics fade with distance.
        float shafts = 0.0;
        // VERIFY-09 delta 4 (2026-11-24): lattice v2 — five columns across the
        // anchor-measured span, flatter falloff (the old one went negative at i=4).
        for (int i = 0; i < 5; i++) {
          float fi = float(i);
          float cx = 0.31 + 0.098 * fi + 0.05 * sin(uTime * 0.05 + fi * 2.4);
          float xx = (vUv.x - cx + 0.09 * (0.5 - y)) / (0.030 + 0.016 * fi);
          float breath = 0.55 + 0.45 * sin(uTime * 0.037 + fi * 1.7);
          shafts += exp(-xx * xx) * (0.9 - 0.13 * fi) * breath;
        }
        float shaftMask = smoothstep(0.02, 0.42, y);
        // taper the painted light to zero at the seabed line: past the horizon
        // the sand carries the light (its own caustics), and if the water side
        // stays brighter than the sand side the junction draws a clean line
        float seam = smoothstep(0.43, 0.60, y);
        // VERIFY-09 delta 3 (2026-11-24, supersedes the 11-20 "0.045 stands"):
        // amplitude at the picked anchors' level (x2.4).
        c += (vec3(0.70, 1.0, 0.92) * shafts * shaftMask * 0.108 + glow) * seam;
        gl_FragColor = vec4(c, 1.0);
        // go through the same tone map and output transform as the lit
        // geometry, otherwise the backdrop cannot match the fogged sand
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const backdrop = new THREE.Mesh(new THREE.PlaneGeometry(240, 140), backdropMat);
  backdrop.position.set(0, 10, -48);
  scene.add(backdrop);

  // ---- shared shader state ---------------------------------------------------
  // every fish gets its own phase and pivot; the water and the clock are shared
  const shared = {
    uTime: { value: 0 },
    uCaustic: { value: null },
  };
  backdropMat.uniforms.uTime = shared.uTime;

  const texLoader = new THREE.TextureLoader();

  // ---- sand ------------------------------------------------------------------
  const sandTex = texLoader.load('/tools/webgl/assets/sand_tile.png');
  sandTex.colorSpace = THREE.SRGBColorSpace;
  sandTex.wrapS = sandTex.wrapT = THREE.RepeatWrapping;
  sandTex.repeat.set(32, 32);
  sandTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
  const fishCaustic = texLoader.load('/images/scenery/caustic_a.png');
  fishCaustic.colorSpace = THREE.SRGBColorSpace;
  fishCaustic.wrapS = fishCaustic.wrapT = THREE.RepeatWrapping;
  shared.uCaustic.value = fishCaustic;

  // the sand carries the caustics in its own shader, projected by world XZ the
  // way the original projects its light-play texture. Doing it here (rather
  // than on floating planes) means the light is part of the surface, takes the
  // fog, and fades with distance instead of ending on a visible plane edge.
  const causticA = texLoader.load('/images/scenery/caustic_a.png');
  const causticB = texLoader.load('/images/scenery/caustic_b.png');
  for (const t of [causticA, causticB]) {
    t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
  }
  // REEF-04: one shared light field for sand, rocks, coral (fish carry it via
  // uCaustic). uField scales the field for the witness rig's A/B (law 4).
  shared.uCausticA = { value: causticA };
  shared.uCausticB = { value: causticB };
  shared.uField = { value: 1.0 };
  // witness-only knob: caustics_audit renders with exponent 0 to measure the
  // orientation modulation's suppression per window (production stays at 2)
  shared.uCFExp = { value: 2.0 };
  const sandMat = new THREE.MeshStandardMaterial({
    map: sandTex,
    // VERIFY-09 delta 2 (2026-11-24): warm pale sand toward the anchor photos.
    color: 0xf7ddbe,
    roughness: 1.0,
  });
  // fine, fast-moving filaments: a coarse web reads as a plastic net tiled
  // over the whole floor. Doing it in the surface (rather than on floating
  // planes) means the light takes the fog and fades with distance instead of
  // ending on a visible plane edge.
  patchCausticField(sandMat, shared);
  const sand = new THREE.Mesh(
    // far larger than the visible water so its edge is beyond the fog
    new THREE.PlaneGeometry(2400, 2400),
    sandMat
  );
  sand.rotation.x = -Math.PI / 2;
  sand.position.set(0, -8, 0);
  sand.receiveShadow = true;
  scene.add(sand);

  // ---- distant backgrounds ---------------------------------------------------
  function bgLayer(url, w, h, x, y, z, opacity) {
    const t = texLoader.load(url);
    t.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.05, depthWrite: false, opacity });
    m.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec2 vReefUv;')
        .replace('#include <uv_vertex>', '#include <uv_vertex>\nvReefUv = uv;');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec2 vReefUv;')
        .replace('#include <map_fragment>', `#include <map_fragment>
          diffuseColor.a *= smoothstep(0.0, 0.22, vReefUv.y);`);
    };
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m);
    mesh.position.set(x, y, z);
    scene.add(mesh);
    return mesh;
  }
  bgLayer('/images/scenery/bg_reef.png', 140, 140 * (95 / 640), 0, -5.4, -36, 0.12);
  // 140 wide: the plane's side edges must leave the frame (no plane edge inside it)
  // A/B: the ghost-tube art reads worse than no layer; kept off pending new source art.
  // bgLayer('/images/scenery/mid_reef.png', 140, 140 * (183 / 1003), 0, -5.2, -26, 0.16);

  return { shared, texLoader, backdrop, topSun, bgLayer, sand };
}

// REEF-04 shared caustic light field. Adds the same world-XZ-projected,
// distance-faded dapple that the sand already carries onto any standard
// material (rocks, coral, scan corals), so the whole solid substrate reads as
// lit by ONE light field rather than a painted plane. Two additions the flat
// sand did not need:
//   * orientation modulation `pow(max(N.y,0), 2)` so crown tops catch the
//     dapple and vertical flanks stay calm (the surface-orientation law);
//   * `uField`, a multiplier so the witness probe can A/B the field against
//     identical geometry/time and isolate the caustic term from sway/fish
//     motion (raw temporal deltas on solids are motion-contaminated).
// Non-destructive: it chains any pre-existing onBeforeCompile. Idempotent.
export function patchCausticField(material, shared) {
  // NB: a non-userData instance flag — clone() JSON-copies userData, which
  // would make cloned materials (sea fans) look already-patched and skip it.
  if (!material || material.__cfPatched) return material;
  if (!shared || !shared.uCausticA || !shared.uField) return material; // bake rigs
  material.__cfPatched = true;
  const prev = material.onBeforeCompile;
  material.onBeforeCompile = (shader) => {
    if (prev) prev(shader);
    shader.uniforms.uTime = shared.uTime;
    shader.uniforms.uCausticA = shared.uCausticA;
    shader.uniforms.uCausticB = shared.uCausticB;
    shader.uniforms.uField = shared.uField;
    shader.uniforms.uCFExp = shared.uCFExp;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWpos;\nvarying vec3 vWn;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vWpos = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vWn = normalize(mat3(modelMatrix) * objectNormal);`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vWpos;
        varying vec3 vWn;
        uniform float uTime;
        uniform float uField;
        uniform float uCFExp;
        uniform sampler2D uCausticA;
        uniform sampler2D uCausticB;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        // slow shape evolution: a tiny low-frequency warp of the sampling
        // lattice so the two translating textures never resolve into a static
        // net. Kept small (<=~0.6 of a cell) so it reads as shimmer, not swirl.
        vec2 cuv = vWpos.xz
          + vec2(sin(uTime * 0.05 + vWpos.z * 0.06),
                 cos(uTime * 0.043 + vWpos.x * 0.055)) * 0.6;
        float ca = texture2D(uCausticA, cuv * 0.42 + vec2(uTime * 0.020, uTime * 0.009)).r;
        float cb = texture2D(uCausticB, cuv * 0.61 - vec2(uTime * 0.026, uTime * 0.011)).r;
        float caustics = clamp((ca - 0.46) * 1.5, 0.0, 1.0) + clamp((cb - 0.46) * 1.1, 0.0, 1.0);
        // crown tops catch the light; flanks stay calm (surface-orientation law)
        caustics *= pow(max(vWn.y, 0.0), uCFExp);
        float cfade = exp(-length(vWpos - cameraPosition) * 0.016);
        diffuseColor.rgb += vec3(0.62, 1.0, 0.90) * caustics * 0.085 * cfade * uField;`);
  };
  const prevSrc = typeof prev === 'function' ? String(prev) : '';
  material.customProgramCacheKey = () => 'cf:' + prevSrc;
  material.needsUpdate = true;
  return material;
}
