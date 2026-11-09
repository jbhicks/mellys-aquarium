// The same fish, the same swim wave - but live.
//
// The Roku channel bakes six frames per species because BrightScript has no
// way to deform a mesh. Here the wave that produced those frames is the thing
// itself: the maths from tools/fish-3d/render_fish.py runs in a vertex shader,
// so every fish swims continuously, and the tail lags the peduncle by a beat
// exactly as it does in the baked sheets.
//
//   amp = 0.26 * ((s - 0.16)/0.84)^2.2 * L
//   lag = 0.13 * ((s - 0.86)/0.14)^1.4
//   x  += amp * sin(2pi(phi - 0.80 s - lag))
//   y  += tail * sin(2pi(phi - 0.90 s - lag*0.6)) + 0.026 L sin(2pi phi)
//
// then the pitch lean (about the body axis) and the yaw breathing.
//
// The art is our own: the same projected skins the Roku build uses, the same
// sand and caustic sheets (tools/fish-render/scenery/), lit by the reef rig.
import * as THREE from 'three';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { mergeVertices, mergeGeometries } from './vendor/BufferGeometryUtils.js';
import { EffectComposer } from './vendor/addons/postprocessing/EffectComposer.js';
import { RenderPass } from './vendor/addons/postprocessing/RenderPass.js';
import { GTAOPass } from './vendor/addons/postprocessing/GTAOPass.js';
import { OutputPass } from './vendor/addons/postprocessing/OutputPass.js';

const hud = document.getElementById('hud');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
// the fog colour matches the backdrop's horizon exactly, so the far edge of
// the sand dissolves into the water instead of drawing a line across the tank
scene.background = new THREE.Color(0x0a4a6e);
scene.fog = new THREE.FogExp2(0x0a4a6e, 0.010);

const camera = new THREE.PerspectiveCamera(32, innerWidth / innerHeight, 0.1, 400);
// tilted down over the reef: the sand and the colonies carry the frame, and
// the open water above is the lane the fish cross
camera.position.set(0, 2.6, 48);
camera.lookAt(0, -1.4, -8);

// screen-space ambient occlusion: darkens every crevice and the junction where
// coral/shells meet the sand, which is what stops them reading as pasted on
const composer = new EffectComposer(renderer);
composer.setPixelRatio(Math.min(devicePixelRatio, 2));
composer.addPass(new RenderPass(scene, camera));
const gtao = new GTAOPass(scene, camera, innerWidth, innerHeight,
  undefined,
  { radius: 0.55, distanceExponent: 1.0, thickness: 1.8, scale: 1.0, samples: 16, distanceFallOff: 1.0 },
  { radius: 4, radiusExponent: 1.0, lumaPhi: 10, depthPhi: 2, normalPhi: 3, samples: 16, rings: 2 });
gtao.output = GTAOPass.OUTPUT.Default;
composer.addPass(gtao);
composer.addPass(new OutputPass());

// ---- the reef's light rig, the same one the baked sheets use ---------------
// sun overhead, soft cool fill from the camera side, warm bounce off the
// sand, blue-green ambient (the water itself).
const topSun = new THREE.DirectionalLight(0xfff2dc, 1.65);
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
// A measured fact, not a taste call: at 0.5 the fish shadows averaged 4.5%
// luminance depth - technically present, practically invisible. Underwater
// noon shadows are dark pools; soft (radius 4) but clearly seen.
if ('intensity' in topSun.shadow) topSun.shadow.intensity = 0.85;
scene.add(topSun);
const coolFill = new THREE.DirectionalLight(0xbfe4ff, 0.6);
coolFill.position.set(10, 2, 18);
scene.add(coolFill);
const sandBounce = new THREE.DirectionalLight(0xffd9a8, 0.45);
sandBounce.position.set(-2, -8, 6);
scene.add(sandBounce);
scene.add(new THREE.HemisphereLight(0x3f7f9e, 0x24444f, 0.72));

// ---- water backdrop --------------------------------------------------------
// a soft vertical gradient, not a photo: deep blue at the top, lighter
// green-blue near the sand, with the light coming from above.
const backdropMat = new THREE.ShaderMaterial({
    depthWrite: false,
    fog: false,
    uniforms: {
      uTop: { value: new THREE.Color(0x063d5e) },
      // uMid and uLow are the fog colour: the water has to meet the far sand
      // without a seam, so only the upper half carries the gradient
      uMid: { value: new THREE.Color(0x0a4a6e) },
      uLow: { value: new THREE.Color(0x0a4a6e) },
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
        c = mix(c, uTop, smoothstep(0.5, 1.0, y));
        // a broad soft shaft of light down the middle
        float glow = exp(-pow((vUv.x - 0.5) * 2.4, 2.0)) * 0.05 * smoothstep(0.15, 1.0, y);
        // Drifting god rays drawn into the water itself. The old shaft was a
        // translucent plane crossing the tank, and a plane can never not have
        // an edge: its additive glow ended in a crisp horizontal line where it
        // met the sand. Columns are soft gaussians that sway, tilt, breathe,
        // and fade out before the seabed - like the caustics fade with distance.
        float shafts = 0.0;
        for (int i = 0; i < 3; i++) {
          float fi = float(i);
          float cx = 0.22 + 0.27 * fi + 0.05 * sin(uTime * 0.05 + fi * 2.4);
          float xx = (vUv.x - cx + 0.09 * (0.5 - y)) / (0.030 + 0.016 * fi);
          float breath = 0.55 + 0.45 * sin(uTime * 0.037 + fi * 1.7);
          shafts += exp(-xx * xx) * (0.9 - 0.28 * fi) * breath;
        }
        float shaftMask = smoothstep(0.02, 0.42, y);
        // taper the painted light to zero at the seabed line: past the horizon
        // the sand carries the light (its own caustics), and if the water side
        // stays brighter than the sand side the junction draws a clean line
        float seam = smoothstep(0.43, 0.60, y);
        c += (vec3(0.55, 0.85, 0.95) * shafts * shaftMask * 0.045 + glow) * seam;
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
window.__backdrop = backdrop;
window.__scene = scene;
window.__camera = camera;

// ---- sand ------------------------------------------------------------------
const texLoader = new THREE.TextureLoader();
const sandTex = texLoader.load('/tools/webgl/assets/sand_tile.png');
sandTex.colorSpace = THREE.SRGBColorSpace;
sandTex.wrapS = sandTex.wrapT = THREE.RepeatWrapping;
sandTex.repeat.set(32, 32);
sandTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
// ---- shared shader state ---------------------------------------------------
// every fish gets its own phase and pivot; the water and the clock are shared
const shared = {
  uTime: { value: 0 },
  uCaustic: { value: null },
};
backdropMat.uniforms.uTime = shared.uTime;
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
const sandMat = new THREE.MeshStandardMaterial({
  map: sandTex,
  color: 0xb6ae97,
  roughness: 1.0,
});
sandMat.onBeforeCompile = (shader) => {
  shader.uniforms.uTime = shared.uTime;
  shader.uniforms.uCausticA = { value: causticA };
  shader.uniforms.uCausticB = { value: causticB };
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', '#include <common>\nvarying vec3 vWpos;')
    .replace('#include <begin_vertex>', `#include <begin_vertex>
      vWpos = (modelMatrix * vec4(position, 1.0)).xyz;`);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>
      varying vec3 vWpos;
      uniform float uTime;
      uniform sampler2D uCausticA;
      uniform sampler2D uCausticB;`)
    .replace('#include <map_fragment>', `#include <map_fragment>
      vec2 cuv = vWpos.xz;
      // fine, fast-moving filaments: a coarse web reads as a plastic net
      // tiled over the whole floor
      float ca = texture2D(uCausticA, cuv * 0.42 + vec2(uTime * 0.020, uTime * 0.009)).r;
      float cb = texture2D(uCausticB, cuv * 0.61 - vec2(uTime * 0.026, uTime * 0.011)).r;
      float caustics = clamp((ca - 0.46) * 1.5, 0.0, 1.0) + clamp((cb - 0.46) * 1.1, 0.0, 1.0);
      // fade the light out with distance so the horizon stays calm
      float cfade = exp(-length(vWpos - cameraPosition) * 0.016);
      diffuseColor.rgb += vec3(0.55, 0.85, 0.95) * caustics * 0.085 * cfade;`);
};
const sand = new THREE.Mesh(
  // far larger than the visible water so its edge is beyond the fog
  new THREE.PlaneGeometry(2400, 2400),
  sandMat
);
sand.rotation.x = -Math.PI / 2;
sand.position.set(0, -8, 0);
sand.receiveShadow = true;
scene.add(sand);

// ---- light shafts: part of the water, not a sheet ---------------------------
// Shafts used to be a translucent additive plane standing in the water. That
// geometry can never not have an edge: its glow always ended on a geometric
// boundary, and when the plane met the sand behind the fish it drew a crisp
// horizontal line at screen 67% (measured, not imagined - it survived every
// attempt to fade or move the sheet, because the line WAS the sheet's
// intersection with the world). The backdrop shader draws the shafts instead:
// drifting gaussian columns that fade into the water the same way the caustics
// fade into the sand - §18ad's lesson, applied to light itself.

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
bgLayer('/images/scenery/bg_reef.png', 120, 120 * (95 / 640), 0, -5.4, -36, 0.12);
bgLayer('/images/scenery/mid_reef.png', 80, 80 * (183 / 1003), 0, -5.2, -26, 0.16);

// ---- real 3D reef ----------------------------------------------------------
// displaced icosahedra with height-based coralline colour (brown turf on
// top, pink-mauve on the faces, dark in shade) plus two procedural corals:
// boulder domes and branching staghorn. All lit by the same sun, so
// fish swimming behind them occlude for real instead of clipping pasted
// billboards.
function boulderGeometry(seed) {
  let g = new THREE.IcosahedronGeometry(1, 3);
  g = mergeVertices(g);
  const pos = g.attributes.position;
  const v = new THREE.Vector3();
  const colors = [];
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    // a weathered rock: broad lumps plus a finer break-up
    const dome = 1 + 0.26 * Math.sin(v.x * 4.0 + seed) * Math.sin(v.z * 4.5 + seed)
                   + 0.12 * Math.sin(v.x * 9.3 - seed * 1.7) * Math.sin(v.y * 8.1 + seed)
                   + 0.06 * Math.sin(v.z * 15.0 + seed * 2.1);
    v.multiplyScalar(dome);
    pos.setXYZ(i, v.x * 1.3, v.y * 0.75, v.z * 1.3);
    const patch = 0.5 + 0.5 * Math.sin(v.x * 6.0 + seed + v.z * 3.0);
    colors.push(0.60 - patch * 0.16, 0.44 - patch * 0.11, 0.46 - patch * 0.10);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  g.computeVertexNormals();
  return g;
}
// ---- coral kit -------------------------------------------------------------
// Recognisable coral silhouettes instead of another pile of dark pillows:
// staghorn, table, brain, sea fan, finger, mushroom and pillar. Each bommie is
// merged into a single vertex-coloured mesh, so a whole cluster is one draw
// call. The palette is muted reef (cream, ochre, olive, dusty violet) so the
// corals sit in the water instead of glowing like plastic.
const swayers = [];
const coralMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0.0 });
// fine polyp-scale mottling and speckle, so the low-poly surfaces do not read
// as smooth painted clay when the camera gets close
coralMat.onBeforeCompile = (sh) => {
  sh.vertexShader = sh.vertexShader
    .replace('#include <common>', '#include <common>\nvarying vec3 vCW;')
    .replace('#include <begin_vertex>', '#include <begin_vertex>\nvCW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
  sh.fragmentShader = sh.fragmentShader
    .replace('#include <common>', `#include <common>
      varying vec3 vCW;
      float chash(vec3 p) {
        p = fract(p * 0.3183099 + 0.1);
        p *= 17.0;
        return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
      }
      float cnoise(vec3 x) {
        vec3 i = floor(x); vec3 f = fract(x);
        f = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(mix(chash(i), chash(i + vec3(1,0,0)), f.x),
              mix(chash(i + vec3(0,1,0)), chash(i + vec3(1,1,0)), f.x), f.y),
          mix(mix(chash(i + vec3(0,0,1)), chash(i + vec3(1,0,1)), f.x),
              mix(chash(i + vec3(0,1,1)), chash(i + vec3(1,1,1)), f.x), f.y), f.z);
      }`)
    .replace('#include <color_fragment>', `#include <color_fragment>
      float cm = cnoise(vCW * 3.1) * 0.55 + cnoise(vCW * 11.0) * 0.45;
      diffuseColor.rgb *= 0.80 + 0.34 * cm;
      float speck = step(0.88, cnoise(vCW * 34.0));
      diffuseColor.rgb *= 1.0 - 0.15 * speck;`)
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      // polyp-scale relief, done in the shader: the branches are low-poly on
      // purpose, and this is far cheaper than the geometry it replaces
      {
        float e = 0.09;
        vec3 q = vCW * 6.0;
        float n0 = cnoise(q);
        vec3 g = vec3(cnoise(q + vec3(e, 0.0, 0.0)) - n0,
                      cnoise(q + vec3(0.0, e, 0.0)) - n0,
                      cnoise(q + vec3(0.0, 0.0, e)) - n0) / e;
        g -= normal * dot(g, normal);
        normal = normalize(normal - g * 0.35);
      }`);
};
coralMat.customProgramCacheKey = () => 'coral-kit';

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const crand = (a, b) => a + Math.random() * (b - a);

// pale growing tips plus polyp-scale mottling. Painted in cluster space (the
// whole bommie shares one height range) so the colour runs continuously
// across branch junctions instead of showing a seam at every joint.
function paintCoral(g, base, tip, yLo, yHi) {
  const pos = g.attributes.position;
  let ymin = Infinity, ymax = -Infinity;
  for (let i = 0; i < pos.count; i++) {
    const y = pos.getY(i);
    if (y < ymin) ymin = y;
    if (y > ymax) ymax = y;
  }
  if (yLo == null) { yLo = ymin; yHi = ymax; }
  const span = Math.max(yHi - yLo, 1e-4);
  const a = new THREE.Color(base);
  const b = new THREE.Color(tip == null ? base : tip);
  const c = new THREE.Color();
  const col = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const t = THREE.MathUtils.smoothstep((y - yLo) / span, 0.45, 1.0);
    c.copy(a).lerp(b, t);
    const m = 0.93 + 0.07 * Math.sin(x * 8.1 + y * 5.3 + z * 9.7);
    col[i * 3] = c.r * m;
    col[i * 3 + 1] = c.g * m;
    col[i * 3 + 2] = c.b * m;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}

const _upY = new THREE.Vector3(0, 1, 0);
function coralBranch(parts, a, b, r0, r1, base, tip) {
  const dir = new THREE.Vector3().subVectors(b, a);
  const len = dir.length();
  if (len < 1e-4) return;
  // 7 sides and six rings, then knobbled: a smooth cylinder reads as a
  // plastic tube, a bumpy one reads as a coral branch
  const g = new THREE.CylinderGeometry(r1, r0, len, 7, 6, false);
  const p = g.attributes.position;
  const ph = (a.x + a.z) * 3.1 + len;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const k = 1 + 0.17 * Math.sin(y * 13.0 + ph) + 0.08 * Math.sin(y * 27.0 + ph * 2.3)
                  + 0.05 * Math.sin(x * 21.0 + z * 17.0 + ph);
    p.setXYZ(i, x * k, y, z * k);
  }
  g.computeVertexNormals();
  paintCoral(g, base, tip);
  const q = new THREE.Quaternion().setFromUnitVectors(_upY, dir.normalize());
  const m = new THREE.Matrix4().makeRotationFromQuaternion(q);
  m.setPosition(a.clone().add(b).multiplyScalar(0.5));
  g.applyMatrix4(m);
  parts.push(g);
}

function coralStaghorn(seed, scale) {
  const parts = [];
  const rnd = mulberry32(seed);
  const grow = (a, dir, len, r, depth) => {
    const b = a.clone().addScaledVector(dir, len);
    coralBranch(parts, a, b, r, r * 0.42, 0xbfae8e, 0xd8cbd6);
    if (depth <= 0) return;
    const n = 2 + ((rnd() * 2) | 0);
    for (let i = 0; i < n; i++) {
      const d = dir.clone();
      d.x += crand(-0.8, 0.8);
      d.z += crand(-0.8, 0.8);
      // the branch curls upward as it grows, the way a thicket reaches for
      // the light instead of running straight
      d.y = d.y * 0.85 + 0.42;
      d.normalize();
      grow(b, d, len * crand(0.58, 0.80), r * 0.62, depth - 1);
    }
  };
  const stems = 6 + ((rnd() * 4) | 0);
  for (let i = 0; i < stems; i++) {
    const a = (i / stems) * Math.PI * 2 + rnd() * 0.7;
    const dir = new THREE.Vector3(Math.cos(a) * crand(0.25, 0.6), 1, Math.sin(a) * crand(0.25, 0.6)).normalize();
    grow(new THREE.Vector3(Math.cos(a) * 0.16 * scale, 0, Math.sin(a) * 0.16 * scale),
      dir, crand(0.5, 0.78) * scale, 0.085 * scale, 2);
  }
  return parts;
}

function coralTable(seed, scale) {
  const parts = [];
  const rnd = mulberry32(seed);
  const stalk = new THREE.CylinderGeometry(0.14 * scale, 0.21 * scale, 0.85 * scale, 7);
  paintCoral(stalk, 0xa88a5c, 0xbfa170);
  stalk.translate(0, 0.425 * scale, 0);
  parts.push(stalk);
  const g = new THREE.CylinderGeometry(1, 0.7, 0.15, 30, 2);
  const p = g.attributes.position;
  const A = crand(0.38, 0.52) * scale;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const r = Math.hypot(x, z);
    const ang = Math.atan2(z, x);
    const wob = 1 + 0.12 * Math.sin(ang * 5 + seed) + 0.05 * Math.sin(ang * 11 + seed * 2.3);
    // radial ridges and a slight dish make the plate read as coral, not a disc
    const ridge = 0.025 * scale * Math.sin(ang * 14 + seed) * r;
    p.setXYZ(i, x * wob * A, y * scale + ridge - 0.06 * scale * (r * r), z * wob * A);
  }
  g.computeVertexNormals();
  paintCoral(g, 0xb59a63, 0xdcc89a);
  g.translate(0, 0.85 * scale, 0);
  parts.push(g);
  return parts;
}

function coralBrain(seed, scale) {
  const g = new THREE.SphereGeometry(1, 40, 22, 0, Math.PI * 2, 0, Math.PI / 2);
  const p = g.attributes.position;
  const rnd = mulberry32(seed);
  const phase = rnd() * Math.PI * 2;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const ang = Math.atan2(z, x);
    // concentric meander, the ridge pattern that makes a brain coral a brain
    const groove = 1 + 0.035 * Math.sin(ang * 15 + y * 10 + phase)
                     + 0.018 * Math.sin(ang * 31 - y * 17 + phase * 2);
    p.setXYZ(i, x * groove, y * 0.78, z * groove);
  }
  g.computeVertexNormals();
  paintCoral(g, 0x8f8448, 0xbfae74);
  g.scale(0.55 * scale, 0.55 * scale, 0.55 * scale);
  return [g];
}

function coralFan(seed, scale) {
  const parts = [];
  const rnd = mulberry32(seed);
  const grow = (a, dir, len, r, depth) => {
    // each frond is drawn as three slightly different segments so it curves
    // instead of standing up like a stick
    let p = a.clone();
    let d = dir.clone();
    const segs = 3;
    for (let s = 0; s < segs; s++) {
      const sl = len / segs;
      const nd = d.clone();
      nd.x += crand(-0.22, 0.22);
      nd.y += crand(-0.05, 0.12);
      nd.z += crand(-0.22, 0.22);
      nd.normalize();
      const q = p.clone().addScaledVector(nd, sl);
      coralBranch(parts, p, q, r * (1 - 0.10 * s), r * (1 - 0.10 * (s + 1)), 0x8f6f9a, 0xb79ec4);
      p = q;
      d = nd;
    }
    if (depth <= 0) return;
    for (let i = 0; i < 2; i++) {
      const nd = d.clone();
      nd.x += crand(-0.55, 0.55);
      nd.y += crand(0.02, 0.30);
      nd.z += crand(-0.55, 0.55);
      nd.normalize();
      grow(p, nd, len * crand(0.60, 0.78), r * 0.55, depth - 1);
    }
  };
  for (let k = 0; k < 4; k++) {
    const a = new THREE.Vector3((k - 1.5) * 0.24 * scale, 0, crand(-0.08, 0.08) * scale);
    grow(a, new THREE.Vector3(crand(-0.28, 0.28), 1, 0).normalize(), 0.5 * scale, 0.042 * scale, 3);
  }
  return parts;
}

function coralFinger(seed, scale) {
  const parts = [];
  const rnd = mulberry32(seed);
  const n = 6 + ((rnd() * 5) | 0);
  for (let i = 0; i < n; i++) {
    const a = rnd() * Math.PI * 2;
    const r = Math.sqrt(rnd()) * 0.34 * scale;
    const h = crand(0.32, 0.82) * scale;
    const rad = crand(0.075, 0.115) * scale;
    const g = new THREE.CylinderGeometry(rad, rad * 1.55, h, 6, 4);
    const p = g.attributes.position;
    const bendX = crand(-0.28, 0.28) * h;
    const bendZ = crand(-0.28, 0.28) * h;
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k);
      const lump = 1 + 0.10 * Math.sin(y * 14 + seed + i * 2.1);
      // the fingers lean, so the cluster looks grown rather than extruded
      const t = (y + h / 2) / Math.max(h, 1e-4);
      p.setXYZ(k, x * lump + bendX * t * t, y, z * lump + bendZ * t * t);
    }
    g.computeVertexNormals();
    paintCoral(g, 0xd4b96f, 0xefe0a8);
    g.translate(Math.cos(a) * r, h / 2, Math.sin(a) * r);
    parts.push(g);
    const cap = new THREE.SphereGeometry(rad, 7, 5);
    cap.translate(Math.cos(a) * r + bendX, h, Math.sin(a) * r + bendZ);
    paintCoral(cap, 0xe2c97e, 0xf4e8b4);
    parts.push(cap);
  }
  return parts;
}

function coralMushroom(seed, scale) {
  const parts = [];
  const rnd = mulberry32(seed);
  const n = 4 + ((rnd() * 4) | 0);
  for (let i = 0; i < n; i++) {
    const a = rnd() * Math.PI * 2;
    const r = Math.sqrt(rnd()) * 0.30 * scale;
    const rad = crand(0.16, 0.30) * scale;
    const g = new THREE.CylinderGeometry(rad, rad * 0.68, 0.10 * scale, 14, 1);
    const p = g.attributes.position;
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k);
      const ang = Math.atan2(z, x);
      const fold = 1 + 0.10 * Math.sin(ang * 6 + seed);
      p.setXYZ(k, x * fold, y + 0.025 * scale * Math.sin(ang * 6 + seed), z * fold);
    }
    g.computeVertexNormals();
    paintCoral(g, 0xc07a5a, 0xdca585);
    g.translate(Math.cos(a) * r, 0.07 * scale, Math.sin(a) * r);
    parts.push(g);
  }
  return parts;
}

function coralPillar(seed, scale) {
  const parts = [];
  const rnd = mulberry32(seed);
  const n = 3 + ((rnd() * 3) | 0);
  for (let i = 0; i < n; i++) {
    const a = rnd() * Math.PI * 2;
    const r = Math.sqrt(rnd()) * 0.26 * scale;
    const h = crand(0.55, 1.15) * scale;
    const rad = crand(0.10, 0.15) * scale;
    const g = new THREE.CylinderGeometry(rad * 0.85, rad * 1.35, h, 7, 5);
    const p = g.attributes.position;
    const bendX = crand(-0.16, 0.16) * h;
    const bendZ = crand(-0.16, 0.16) * h;
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k);
      const lump = 1 + 0.13 * Math.sin(y * 8.5 + seed + i * 1.7) + 0.07 * Math.cos(y * 3.1 + seed);
      const t = (y + h / 2) / Math.max(h, 1e-4);
      p.setXYZ(k, x * lump + bendX * t * t, y, z * lump + bendZ * t * t);
    }
    g.computeVertexNormals();
    paintCoral(g, 0xbfa06a, 0xdccb9d);
    g.translate(Math.cos(a) * r, h / 2, Math.sin(a) * r);
    parts.push(g);
  }
  return parts;
}

const CORAL_KIT = [coralStaghorn, coralTable, coralBrain, coralFan, coralFinger, coralMushroom, coralPillar];
// one palette per coral type: base colour low down, growing tip up top
const CORAL_PAL = [
  [0x8d7a5e, 0xa8929e],  // staghorn: cream thicket, mauve tips
  [0x7f6b42, 0xa08f66],  // table
  [0x5f5830, 0x8a7e50],  // brain
  [0x6d5178, 0x8f7599],  // sea fan
  [0x9c8450, 0xbfa878],  // finger
  [0x8a5238, 0xa87a5e],  // mushroom
  [0x8e7549, 0xab9a74],  // pillar
];

function coralBommie(x, z, seed, size, heads, y = -8.02) {
  const rnd = mulberry32(seed);
  const parts = [];
  // the rubble the colony grows on: a few overlapping boulders rather than
  // one smooth dome, so the base reads as broken reef rock
  const rockCount = 3 + ((rnd() * 3) | 0);
  for (let i = 0; i < rockCount; i++) {
    const r = boulderGeometry(seed + 7 + i * 3);
    const rp = r.attributes.position;
    const rs = size * crand(0.42, 0.72);
    const ox = crand(-0.5, 0.5) * size;
    const oz = crand(-0.5, 0.5) * size;
    for (let k = 0; k < rp.count; k++) {
      rp.setXYZ(k, rp.getX(k) * 0.62 * rs * 1.3, Math.max(rp.getY(k), 0) * 0.70 * rs, rp.getZ(k) * 0.58 * rs * 1.3);
    }
    r.computeVertexNormals();
    r.translate(ox, -0.05 * size, oz);
    paintCoral(r, 0x7f6e55, 0xa08c6c);
    parts.push(r);
  }

  // every bommie gets a tall structural coral first, then fillers, so no
  // cluster can collapse into a flat plate on the sand. Staghorn is weighted
  // heavily: branching thickets are the silhouette that reads as reef.
  const TALL = [0, 0, 0, 3, 4, 6];      // staghorn x3, fan, finger, pillar
  const ALL = [0, 1, 2, 3, 4, 5, 6];
  const hero = TALL[(rnd() * TALL.length) | 0];
  const rest = ALL.filter((t) => t !== hero);
  for (let i = rest.length - 1; i > 0; i--) {
    const j = (rnd() * (i + 1)) | 0;
    const t = rest[i]; rest[i] = rest[j]; rest[j] = t;
  }
  const picks = [hero].concat(rest.slice(0, 2 + ((rnd() * 3) | 0)));
  // a second thicket makes the bommie a colony, not one specimen on a rock
  if (rnd() < 0.45) picks.push(0);
  let fanParts = null;
  const typed = [];
  for (let k = 0; k < picks.length; k++) {
    const type = picks[k];
    const s = size * (k === 0 ? crand(1.30, 1.65) : crand(0.9, 1.25));
    const geos = CORAL_KIT[type](seed * 17 + k * 5 + 1, s);
    const ang = (k / picks.length) * Math.PI * 2 + rnd() * 0.9;
    const rad = (k === 0 ? 0.04 : 0.24 + rnd() * 0.42) * size;
    const rot = new THREE.Matrix4().makeRotationY(rnd() * Math.PI * 2);
    const at = new THREE.Vector3(Math.cos(ang) * rad, 0.16 * size, Math.sin(ang) * rad);
    for (const g of geos) {
      g.applyMatrix4(rot);
      g.translate(at.x, at.y, at.z);
      typed.push({ g, type });
      if (type === 3) (fanParts || (fanParts = [])).push(g);
      else parts.push(g);
    }
  }
  // the colony's own body: a lumpy dome under the branches. A thicket on a
  // bare rock reads as dead twigs; a thicket on a mound of coral reads as a
  // colony.
  {
    const body = new THREE.SphereGeometry(0.52 * size, 22, 12, 0, Math.PI * 2, 0, Math.PI / 2);
    const p = body.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const lump = 1 + 0.09 * Math.sin(x * 7 + seed) * Math.sin(z * 6.3 + seed * 1.3)
                     + 0.05 * Math.sin(y * 11 + seed);
      p.setXYZ(i, x * lump, y * 0.72 * lump, z * lump);
    }
    body.computeVertexNormals();
    paintCoral(body, CORAL_PAL[2][0], CORAL_PAL[2][1]);
    body.translate(0, 0.06 * size, 0);
    parts.push(body);
  }
  // one continuous height gradient across the whole colony, so the colour
  // runs from the shaded base to the pale growing tips without seams
  let clusterH = 1;
  for (const t of typed) {
    t.g.computeBoundingBox();
    clusterH = Math.max(clusterH, t.g.boundingBox.max.y);
  }
  for (const t of typed) {
    const pal = CORAL_PAL[t.type];
    paintCoral(t.g, pal[0], pal[1], 0, clusterH);
  }
  const merged = mergeGeometries(parts, false);
  if (!merged) return null;
  const mesh = new THREE.Mesh(merged, coralMat);
  mesh.position.set(x, y, z);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  scene.add(mesh);
  (window.__corals || (window.__corals = [])).push(mesh);
  // the sea fan is its own mesh so the gentle current can sway it
  if (fanParts) {
    const fm = mergeGeometries(fanParts, false);
    if (fm) {
      const fan = new THREE.Mesh(fm, coralMat);
      fan.position.copy(mesh.position);
      fan.castShadow = true;
      scene.add(fan);
      swayers.push(fan);
    }
  }
  // the fish read these as grazing stations, so keep a rough crown height
  heads.push({ x, z, r: 1.25 * size, h: 2.6 * size, baseY: y, top: y + 2.4 * size });
  return mesh;
}

const coralHeads = [];
{
  const spots = [
    [-3.5, -25.5, 1.55, 11], [2.5, -27.5, 1.10, 23],
    [-14.5, -21.0, 1.35, 37], [16.0, -22.0, 1.15, 51],
    [-23.0, -13.0, 1.00, 67], [24.0, -12.5, 1.10, 83],
    [-8.5, -11.0, 1.00, 97], [4.0, -9.0, 1.45, 113], [8.5, -8.6, 0.85, 121],
    [13.5, -5.0, 0.95, 131], [-17.0, -3.0, 0.90, 149],
    [-5.0, 6.5, 1.30, 167], [-9.5, 7.5, 0.80, 173],
    [10.0, 9.0, 1.15, 181], [14.0, 8.0, 0.75, 187],
    [23.0, 4.0, 0.95, 197], [-24.0, 9.0, 1.00, 211],
    // and a foreground row, so the near sand is not bare
    [-14.0, 14.0, 1.50, 223], [6.0, 16.0, 1.35, 229], [19.0, 13.0, 1.20, 233],
    [-21.0, 18.0, 1.40, 239], [0.0, 22.0, 1.25, 241], [-9.0, 26.0, 1.10, 251],
    [14.0, 24.0, 1.15, 257], [26.0, 20.0, 1.00, 263], [-26.0, 24.0, 1.00, 269],
  ];
  for (const [x, z, s, seed] of spots) coralBommie(x, z, seed, s, coralHeads);
}

// a scatter of small colonies, so the sand between the bommies is not bare:
// one merged mesh, so 110 extra corals cost a single draw call
function coralSpecks() {
  const parts = [];
  const rnd = mulberry32(4242);
  const kinds = [0, 4, 5, 2, 6];
  for (let i = 0; i < 110; i++) {
    const type = kinds[(rnd() * kinds.length) | 0];
    const s = crand(0.20, 0.48);
    const geos = CORAL_KIT[type](9000 + i * 7, s);
    const rot = new THREE.Matrix4().makeRotationY(rnd() * Math.PI * 2);
    const at = new THREE.Vector3(crand(-30, 30), -8.06, crand(-34, 16));
    for (const g of geos) {
      g.applyMatrix4(rot);
      g.translate(at.x, at.y, at.z);
      paintCoral(g, CORAL_PAL[type][0], CORAL_PAL[type][1]);
      parts.push(g);
    }
  }
  const merged = mergeGeometries(parts, false);
  if (!merged) return null;
  const m = new THREE.Mesh(merged, coralMat);
  m.castShadow = true;
  m.receiveShadow = true;
  scene.add(m);
  return m;
}
coralSpecks();
// the raw scan ships with a large captured seabed ring; drop the faces below
// the sand so the coral head is a head, not an island on a bright shelf. The
// cut also tears the shelf into loose flakes, which read as black shards
// sticking out of the silhouette, so the surviving triangles are grouped into
// connected components and only the substantial ones are kept.
function cropBelowSand(root, frac) {
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const cut = box.min.y + (box.max.y - box.min.y) * frac;
  const v = new THREE.Vector3();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const pos = g.attributes.position;
    const idx = g.index;
    const mw = o.matrixWorld;
    const tri = (idx ? idx.count : pos.count) / 3;
    // world height per vertex, computed once
    const wy = new Float32Array(pos.count);
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mw);
      wy[i] = v.y;
    }
    const vi = (t, j) => (idx ? idx.getX(t * 3 + j) : t * 3 + j);
    const keepTri = new Uint8Array(tri);
    for (let t = 0; t < tri; t++) {
      let above = 0;
      for (let j = 0; j < 3; j++) if (wy[vi(t, j)] > cut) above++;
      keepTri[t] = above >= 2 ? 1 : 0;
    }
    // group the survivors by shared vertices
    const parent = new Int32Array(tri);
    for (let i = 0; i < tri; i++) parent[i] = i;
    const find = (a) => {
      while (parent[a] !== a) { parent[a] = parent[parent[a]]; a = parent[a]; }
      return a;
    };
    const union = (a, b) => {
      const ra = find(a), rb = find(b);
      if (ra !== rb) parent[rb] = ra;
    };
    const vertTri = new Map();
    for (let t = 0; t < tri; t++) {
      if (!keepTri[t]) continue;
      for (let j = 0; j < 3; j++) {
        const k = vi(t, j);
        if (!vertTri.has(k)) vertTri.set(k, []);
        vertTri.get(k).push(t);
      }
    }
    for (const list of vertTri.values()) {
      for (let i = 1; i < list.length; i++) union(list[0], list[i]);
    }
    const compSize = new Map();
    for (let t = 0; t < tri; t++) {
      if (!keepTri[t]) continue;
      const r = find(t);
      compSize.set(r, (compSize.get(r) || 0) + 1);
    }
    let biggest = 0;
    for (const s of compSize.values()) if (s > biggest) biggest = s;
    const keep = [];
    for (let t = 0; t < tri; t++) {
      if (!keepTri[t]) continue;
      const r = find(t);
      // keep the head and any substantial part of it; drop the flakes
      if ((compSize.get(r) || 0) < biggest * 0.25) continue;
      for (let j = 0; j < 3; j++) keep.push(vi(t, j));
    }
    const IndexArray = pos.count > 65535 ? Uint32Array : Uint16Array;
    g.setIndex(new THREE.BufferAttribute(new IndexArray(keep), 1));
    g.computeBoundingBox();
    g.computeBoundingSphere();
  });
  return cut;
}
// A photogrammetry capture carries its own baked shadow and the turquoise of
// the water it was shot in. Every scanned surface gets the same treatment.
function tuneScanMaterial(m) {
  if (m.map) {
    m.map.colorSpace = THREE.SRGBColorSpace;
    m.bumpMap = m.map;
    m.bumpScale = 0.55;
  }
  m.color.setRGB(1.22, 1.20, 1.10);
  m.roughness = 0.95;
  m.metalness = 0.0;
  m.onBeforeCompile = (sh) => {
    sh.fragmentShader = sh.fragmentShader.replace(
      '#include <map_fragment>',
      `#include <map_fragment>
      // de-light the baked capture a little so the sun does the work
      diffuseColor.rgb = pow(diffuseColor.rgb, vec3(0.80)) * 0.94;
      // the capture is full of turquoise sand and sky: pull the saturation
      // out so the piece sits in the tank's water
      float slum = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
      diffuseColor.rgb = mix(vec3(slum), diffuseColor.rgb, 0.60) * vec3(1.08, 1.00, 0.88);`);
  };
  m.needsUpdate = true;
}

// ---- real coral scans ------------------------------------------------------
// Photogrammetry colonies (all CC BY): the hero pieces of the reef. Each one
// is normalised to a height, stood on the sand, and cloned a few times with
// varied yaw. The procedural kit fills the gaps between them.
//   file, height, stand (rotate up if it was captured lying down),
//   places: [x, z, yaw, scale]
const CORAL_SCANS = [
  { file: 'pavona/pavona_coral_small.glb', h: 2.0, stand: false, places: [
    [5.0, -6.0, 1.4, 1.0], [-11.0, -9.0, 0.2, 0.9], [22.0, 12.0, 2.8, 0.85],
    [-23.0, 16.0, 1.9, 0.8], [-4.0, 3.0, 0.6, 0.7], [17.0, -4.0, 2.3, 0.75],
    [-27.0, -3.0, 1.2, 0.8], [8.0, 18.0, 2.0, 0.7],
    [-10.0, -24.0, 1.4, 0.95], [8.0, -26.0, 1.1, 0.9], [-22.0, -18.0, 0.9, 0.8],
    [18.0, -16.0, 1.0, 0.85],
  ] },
  { file: 'soft_coral/soft_coral_set_small.glb', h: 1.7, stand: true, places: [
    [7.0, -18.0, 0.9, 1.0], [-17.0, -14.0, 2.4, 0.85], [21.0, -18.0, 1.3, 0.8],
    [-9.0, 1.0, 0.4, 0.9], [3.0, -12.0, 2.0, 0.75], [14.0, 6.0, 1.1, 0.7],
    [-19.0, 8.0, 2.7, 0.8], [1.0, 22.0, 0.8, 0.65],
    [-16.0, -26.0, 1.2, 0.9], [4.0, -22.0, 1.0, 0.85], [22.0, -24.0, 1.1, 0.8],
  ] },
  { file: 'coral_piece/coral_piece_small.glb', h: 1.9, stand: false, places: [
    [-14.0, -9.0, 1.0, 1.0], [12.0, 3.0, 2.3, 0.9], [-6.0, 18.0, 0.6, 0.8],
    [19.0, -8.0, 1.8, 0.85], [-24.0, 12.0, 2.7, 0.9], [8.0, -24.0, 1.2, 0.8],
    [-2.0, 8.0, 2.1, 0.75], [25.0, 4.0, 0.5, 0.7],
  ] },
  { file: 'coral/coral_small.glb', h: 2.2, stand: false, places: [
    [-16.0, -26.0, 0.8, 1.0], [15.0, -27.0, 2.5, 0.85], [22.0, 20.0, 1.4, 0.8],
    [-27.0, 20.0, 2.9, 0.9], [-1.0, -20.0, 1.7, 0.85], [10.0, -30.0, 0.3, 0.75],
  ] },
  { file: 'brain/brain_coral_small.glb', h: 2.2, stand: false, places: [
    [13.0, -19.0, 0.9, 1.0], [-13.0, -21.0, 2.6, 0.9], [25.0, -7.0, 0.3, 0.8],
    [-25.0, 5.0, 1.5, 0.85], [4.0, 15.0, 2.2, 0.7],
    [2.0, -32.0, 1.1, 0.9], [-24.0, -30.0, 1.0, 0.85],
  ] },
  { file: 'rose_brain/rose_brain_coral_small.glb', h: 2.4, stand: false, places: [
    [-2.0, -25.0, 0.6, 1.0], [18.0, -23.0, 2.4, 0.85], [-19.0, -5.0, 1.2, 0.75],
    [6.0, -16.0, 1.6, 0.7],
  ] },
  { file: 'fan_med/fan_coral_med_small.glb', h: 2.6, stand: true, places: [
    [11.0, -11.0, 0.7, 1.0], [-6.0, -16.0, 2.9, 0.9], [24.0, -2.0, 1.5, 0.8],
    [-20.0, 12.0, 0.3, 0.85], [3.0, 26.0, 1.9, 0.7],
    [-8.0, -30.0, 1.3, 0.9], [14.0, -28.0, 1.2, 0.85],
  ] },
  { file: 'fan_low/fan_coral_cluster_low_small.glb', h: 1.5, stand: true, places: [
    [-12.0, -13.0, 1.1, 1.0], [16.0, -16.0, 2.2, 0.9], [-4.0, 7.0, 0.5, 0.8],
    [27.0, 16.0, 1.8, 0.85], [-27.0, -8.0, 2.6, 0.9], [20.0, -14.0, 0.9, 0.8],
  ] },
];

// bake a downloaded GLB's node transforms into its geometry, then normalise
// it: stand it up if it was captured lying down, scale it to the wanted
// height, and centre it on its own footprint
function normalizeCoral(root, h, stand) {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    o.geometry.applyMatrix4(m);
    o.position.set(0, 0, 0);
    o.quaternion.identity();
    o.scale.set(1, 1, 1);
    o.updateMatrix();
  });
  root.position.set(0, 0, 0);
  root.quaternion.identity();
  root.scale.set(1, 1, 1);
  root.updateMatrixWorld(true);
  if (stand) {
    const rot = new THREE.Matrix4().makeRotationX(-Math.PI / 2);
    root.traverse((o) => { if (o.isMesh) o.geometry.applyMatrix4(rot); });
  }
  let box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const s = h / Math.max(size.y, 1e-6);
  const sc = new THREE.Matrix4().makeScale(s, s, s);
  root.traverse((o) => { if (o.isMesh) o.geometry.applyMatrix4(sc); });
  root.updateMatrixWorld(true);
  box = new THREE.Box3().setFromObject(root);
  const ctr = box.getCenter(new THREE.Vector3());
  const off = new THREE.Vector3(-ctr.x, -box.min.y, -ctr.z);
  root.traverse((o) => { if (o.isMesh) o.geometry.translate(off.x, off.y, off.z); });
  root.updateMatrixWorld(true);
}

async function loadCoralScans() {
  const loader = new GLTFLoader();
  for (const def of CORAL_SCANS) {
    let gltf;
    try {
      gltf = await new Promise((res, rej) => {
        try { loader.load('/tools/webgl/assets/reef/coral/' + def.file, res, undefined, rej); }
        catch (e) { rej(e); }
      });
    } catch (e) { console.warn('coral scan missing:', def.file); continue; }
    const root = gltf.scene;
    normalizeCoral(root, def.h, def.stand);
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = true;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) if (m) tuneScanMaterial(m);
    });
    for (const [x, z, yaw, sc] of def.places) {
      const g = root.clone(true);
      g.position.set(x, -8.02, z);
      g.rotation.y = yaw;
      g.scale.setScalar(sc);
      scene.add(g);
      (window.__corals || (window.__corals = [])).push(g);
      window.__reefHeads.push({
        x, z, r: def.h * 0.45 * sc, h: def.h * sc,
        baseY: -8.0, top: -8.0 + def.h * sc,
      });
    }
  }
}

async function loadReef() {
  window.__reefLoaded = 0;
  // the authored coral clusters are already in the scene; keep their heads in
  // the grazing list and add the photogrammetry heads as they load
  window.__reefHeads = coralHeads.slice();
  // The VIVID REALITY reef capture (reef_scan_clean/_small.glb, ~24 MB) is
  // out of the scene since 15b783c: a shattered cloud of disconnected
  // flakes that read as floating debris. Its old loader downloaded the
  // whole capture and then placed nothing (the spots list was emptied
  // with the retirement) - removed outright so boot stops fetching 24 MB
  // for zero pixels. The reef is the real coral scans + CC0 boulders +
  // the authored kit; if the capture ever earns a comeback it needs new
  // spots, not just the fetch.
  // Poly Haven CC0 boulders scattered at the foot of the heads: rubble
  // aprons that hide the cut bases instead of a second even shelf
  const rockLoader = new GLTFLoader();
  try {
    const rock = await new Promise((res, rej) => { try { rockLoader.load('/tools/webgl/assets/reef/rock_09/rock_09_2k.gltf', res, undefined, rej); } catch (e) { rej(e); } });
    const rocks = [
      [-8, -27, 1.5, 0.4], [-1, -33, 1.2, 1.1], [-13, -20, 1.3, 2.0],
      [10, -22, 1.4, 0.8], [16, -16, 1.1, 1.7], [-19, -14, 1.2, 2.4],
      [-12, -8, 0.9, 0.9], [8, -11, 0.8, 1.5], [-2, -16, 1.0, 2.8],
      [25, -40, 1.6, 0.3], [-30, -41, 1.4, 1.9],
      // small rubble apron in front of the low heads, covering the turquoise
      // cut edge of the photogrammetry shelf
      [-7, -23, 0.55, 1.2], [-4, -24, 0.62, 2.4], [0, -26, 0.58, 0.3],
      [3, -24, 0.60, 1.9], [-16, -16, 0.55, 2.8], [-12, -15, 0.60, 0.7],
      [-18, -12, 0.52, 1.5], [6, -16, 0.58, 2.1], [9, -15, 0.55, 0.6],
      [13, -14, 0.56, 2.6], [17, -12, 0.52, 1.1], [-6, -9, 0.50, 2.2],
      // the mid-ground ridge: the solid CC0 boulders carry the structure the
      // shattered capture cannot
      [-14, -30, 4.6, 0.5], [-6, -34, 2.4, 1.2], [4, -31, 4.2, 2.0],
      [16, -33, 2.2, 0.8], [24, -28, 3.4, 1.7], [-24, -26, 1.9, 2.4],
      [-18, -18, 3.6, 1.1], [12, -26, 2.0, 0.3], [20, -20, 2.8, 2.0],
      [-11, -22, 4.4, 1.4], [8, -17, 1.8, 0.9], [-2, -24, 3.2, 1.8],
      [28, -34, 2.6, 0.5], [-30, -20, 3.8, 1.2], [3, -28, 2.1, 2.3],
      [-25, -34, 4.8, 0.9], [26, -24, 1.6, 1.6], [-20, -27, 3.0, 2.2],
      [10, -23, 1.5, 1.2], [30, -28, 2.4, 0.6], [-33, -27, 3.2, 1.7],
      [-1, -10, 0.56, 1.4], [3, -9, 0.52, 0.2], [8, -8, 0.48, 2.9],
      [12, -8, 0.50, 1.0], [-14, -5, 0.48, 2.3], [-9, -5, 0.46, 0.5],
      [18, -20, 0.58, 1.7], [-24, -16, 0.52, 2.0],
    ];
    for (const [x, z, h, yaw] of rocks) {
      const obj = rock.scene.clone(true);
      obj.updateMatrixWorld(true);
      const b = new THREE.Box3().setFromObject(obj);
      const bh = Math.max(b.max.y - b.min.y, 0.001);
      obj.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = true;
        o.receiveShadow = true;
        // warm the grey CC0 rock toward the sand so the apron reads as rubble
        o.material = o.material.clone();
        o.material.color.setRGB(1.18, 1.05, 0.88);
      });
      obj.scale.setScalar(h / bh);
      obj.position.set(x, -9.0, z);
      obj.rotation.y = yaw;
      scene.add(obj);
    }
  } catch (e) { console.warn('rock09 load failed', e); }

  // CC0 scallop shells (Digital Atlas of Ancient Life): one decimated valve,
  // laid face-up and cloned across the sand at varied scale and yaw.
  try {
    const shellLoader = new GLTFLoader();
    const sg = await new Promise((res, rej) => {
      try { shellLoader.load('/tools/webgl/assets/reef/scallop/scallop_small.glb', res, undefined, rej); }
      catch (e) { rej(e); }
    });
    const shell = sg.scene;
    shell.updateMatrixWorld(true);
    const sbox = new THREE.Box3().setFromObject(shell);
    const ctr = sbox.getCenter(new THREE.Vector3());
    const ssz = sbox.getSize(new THREE.Vector3());
    // lay the flattest axis up so the ribbed valve faces the light
    if (ssz.z <= ssz.x && ssz.z <= ssz.y) shell.rotation.x = -Math.PI / 2;
    else if (ssz.x <= ssz.y) shell.rotation.z = Math.PI / 2;
    shell.position.set(-ctr.x, -ctr.y, -ctr.z);
    shell.updateMatrixWorld(true);
    const dropped = new THREE.Box3().setFromObject(shell);
    shell.position.y -= dropped.min.y;
    shell.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = true;
      const ms = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of ms) {
        if (!m) continue;
        if (m.map) m.map.colorSpace = THREE.SRGBColorSpace;
        m.roughness = 0.86;
        m.metalness = 0.0;
        m.color = new THREE.Color(0xf3e4c9);
      }
    });
    // x, z, target width, yaw
    const spots = [
      [-13.0, 14.0, 1.15, 0.5], [-6.0, 20.0, 0.95, 2.1], [2.0, 12.0, 1.05, 1.2],
      [9.0, 18.0, 0.90, 3.3], [16.0, 8.0, 1.00, 0.8], [-20.0, 5.0, 1.05, 2.6],
      [20.0, 22.0, 1.00, 1.7], [-2.0, 28.0, 0.95, 2.9], [27.0, 12.0, 0.95, 0.2],
      [-27.0, 15.0, 1.05, 1.4], [7.0, 4.5, 0.85, 2.2], [-12.0, -2.0, 0.90, 0.9],
      [14.0, -1.0, 0.85, 3.0], [-18.0, -8.0, 0.95, 1.8], [3.0, 2.0, 0.80, 2.4],
      [-6.0, 9.0, 0.85, 0.4], [24.0, -3.0, 0.90, 1.1], [-24.0, 20.0, 1.00, 2.0],
      [-11.0, 25.0, 1.05, 1.6], [4.0, 17.0, 0.90, 0.7], [17.0, 22.0, 0.95, 2.7],
      [-30.0, 14.0, 0.90, 1.9], [11.0, 28.0, 1.10, 0.5], [-17.0, 31.0, 1.00, 2.3],
      [30.0, 6.0, 0.85, 1.4], [-2.0, 15.0, 0.75, 0.9], [22.0, 30.0, 0.95, 2.0],
    ];
    const fit = new THREE.Box3().setFromObject(shell);
    const horiz = Math.max(fit.max.x - fit.min.x, fit.max.z - fit.min.z);
    for (const [x, z, w, yaw] of spots) {
      const grp = new THREE.Group();
      grp.add(shell.clone(true));
      grp.position.set(x, -8.05 - Math.random() * 0.08, z);
      grp.rotation.set(crand(-0.10, 0.10), yaw, crand(-0.10, 0.10));
      grp.scale.setScalar(w / horiz);
      scene.add(grp);
    }
  } catch (e) { console.warn('scallop load failed', e); }
  // the real coral scans: the hero colonies, on the sand and on the mounds
  await loadCoralScans();
}
window.__startReef = () => { loadReef().catch(() => {}); };
// ---- bubbles ---------------------------------------------------------------
// cheap points with a soft round sprite, rising from the sand
function bubbleSprite() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(32, 32, 2, 32, 32, 30);
  grad.addColorStop(0.0, 'rgba(255,255,255,0.95)');
  grad.addColorStop(0.45, 'rgba(220,245,255,0.35)');
  grad.addColorStop(0.75, 'rgba(200,235,255,0.12)');
  grad.addColorStop(1.0, 'rgba(200,235,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const BUBBLES = 110;
const bpos = new Float32Array(BUBBLES * 3);
const bvel = new Float32Array(BUBBLES);
for (let i = 0; i < BUBBLES; i++) {
  bpos[i * 3] = (Math.random() - 0.5) * 70;
  bpos[i * 3 + 1] = -8 + Math.random() * 18;
  bpos[i * 3 + 2] = (Math.random() - 0.5) * 40;
  bvel[i] = 0.45 + Math.random() * 0.9;
}
const bubbleGeo = new THREE.BufferGeometry();
bubbleGeo.setAttribute('position', new THREE.BufferAttribute(bpos, 3));
const bubbles = new THREE.Points(
  bubbleGeo,
  new THREE.PointsMaterial({
    size: 0.26,
    map: bubbleSprite(),
    transparent: true,
    opacity: 0.55,
    depthWrite: false,
    sizeAttenuation: true,
  })
);
scene.add(bubbles);

// ---- marine snow ------------------------------------------------------------
// suspended particulate: without it the water between the reef and the
// camera is empty glass, and the scene loses its sense of volume
const SNOW = 420;
const snowPos = new Float32Array(SNOW * 3);
const snowSeed = new Float32Array(SNOW);
for (let i = 0; i < SNOW; i++) {
  snowPos[i * 3] = (Math.random() - 0.5) * 80;
  snowPos[i * 3 + 1] = -8 + Math.random() * 22;
  snowPos[i * 3 + 2] = (Math.random() - 0.5) * 70 - 8;
  snowSeed[i] = Math.random() * 6.2832;
}
const snowGeo = new THREE.BufferGeometry();
snowGeo.setAttribute('position', new THREE.BufferAttribute(snowPos, 3));
const snow = new THREE.Points(
  snowGeo,
  new THREE.PointsMaterial({
    size: 0.075,
    color: 0xcfe8f2,
    transparent: true,
    opacity: 0.30,
    depthWrite: false,
    sizeAttenuation: true,
  })
);
scene.add(snow);

// ---- the fleet -------------------------------------------------------------
// A living population rather than six fixed fish. Schools of varying size
// spawn just off-screen, cross the tank and leave; the Roku behaviour set
// (schooling, burst-and-glide, curiosity, grazing, fear, dashes) runs on top.
const SPECIES = [
  { id: 'yellow',   glb: 'yellow_tang',  len: [3.6, 4.2], speed: [1.8, 2.6], group: [3, 6], school: 1.0,  band: [-1.5, 3.5], z: [-4, 10],  graze: 0.45, herb: true },
  { id: 'convict',  glb: 'yellow_tang',  len: [3.2, 3.9], speed: [1.7, 2.5], group: [2, 5], school: 0.9,  band: [-2.5, 2.5], z: [-7, 8],   graze: 0.40, herb: true,
    skin: '/tools/fish-3d/build/skins/convict_tang_skin.png' },
  { id: 'achilles', glb: 'yellow_tang',  len: [3.8, 4.6], speed: [1.8, 2.7], group: [1, 3], school: 0.55, band: [0.5, 4.5],  z: [-9, 6],   graze: 0.35, herb: true,
    skin: '/tools/fish-3d/build/skins/achilles_tang_skin.png' },
  { id: 'humuhumu', glb: 'humuhumu',     len: [3.2, 3.9], speed: [1.5, 2.2], group: [1, 2], school: 0.2,  band: [-2.5, 1.5], z: [-9, 4],   graze: 0.0,  predator: true, aggr: 0.6, flip: true },
  { id: 'parrot',   glb: 'parrotfish',   len: [4.4, 5.2], speed: [1.5, 2.2], group: [1, 2], school: 0.15, band: [-3.2, 0.5], z: [-2, 11],  graze: 0.75, herb: true, flipU: true },
  { id: 'butterfly', glb: 'copperband',  len: [3.6, 4.4], speed: [1.8, 2.6], group: [1, 2], school: 0.3,  band: [0.5, 4.2],  z: [-9, 5],   graze: 0.3,  herb: true, flip: true },
];

const GLB = {
  yellow_tang: '/tools/fish-3d/build/gltf/yellow_tang.glb',
  humuhumu: '/tools/fish-3d/build/gltf/humuhumu.glb',
  parrotfish: '/tools/fish-3d/build/gltf/parrotfish.glb',
  // a real sculpt with its own texture, not a lofted photo card
  copperband: '/tools/fish-3d/models/copperband_butterflyfish.glb',
};

const loader = new GLTFLoader();
const gltfCache = new Map();
const fleet = [];
const schools = new Map();
let schoolSeq = 1;
const MAX_FISH = 18;
const MIN_FISH = 10;
let spawnTimer = 1.0;
const clamp = THREE.MathUtils.clamp;
const rand = (a, b) => a + Math.random() * (b - a);

function loadGLB(url) {
  return new Promise((resolve, reject) => loader.load(url, resolve, undefined, reject));
}

// one preparation per sculpt: centre it, measure it, attach fin_s. The
// pipeline GLBs (baked by render_fish.py) already carry fin_s in COLOR_0 and
// are conventioned nose=+Z. A raw downloaded sculpt carries no such data, so
// it is re-axed here: longest extent -> Z, tallest -> Y, thinnest -> X.
function prepare(gltf) {
  let src = null;
  gltf.scene.traverse((o) => { if (!src && o.isMesh) src = o; });
  if (!src) throw new Error('no mesh in GLB');
  const geo = src.geometry;
  geo.computeBoundingBox();
  const bb0 = geo.boundingBox;
  const col = geo.attributes.color;
  if (!col) {
    // raw sculpt: bake its world transform, then find the body axes
    src.updateWorldMatrix(true, false);
    const raw = geo.clone();
    raw.applyMatrix4(src.matrixWorld);
    raw.computeBoundingBox();
    const size = raw.boundingBox.getSize(new THREE.Vector3());
    const order = [0, 1, 2].sort((a, b) => size.getComponent(a) - size.getComponent(b));
    // new X = thinnest, new Y = tallest, new Z = longest
    const rows = [order[0], order[1], order[2]];
    const perm = new THREE.Matrix4();
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 3; c++) perm.elements[c * 4 + r] = c === rows[r] ? 1 : 0;
    }
    if (perm.determinant() < 0) {
      for (let c = 0; c < 3; c++) perm.elements[c * 4] *= -1;
    }
    raw.applyMatrix4(perm);
    // nose is the end with the smaller vertical cross-section
    raw.computeBoundingBox();
    const bb = raw.boundingBox;
    const p = raw.attributes.position;
    const len0 = bb.max.z - bb.min.z;
    let sMax = 0, sMin = 0, nMax = 0, nMin = 0;
    for (let i = 0; i < p.count; i++) {
      const z = p.getZ(i), y = p.getY(i);
      if (z > bb.max.z - len0 * 0.10) { sMax += y; nMax++; }
      if (z < bb.min.z + len0 * 0.10) { sMin += y; nMin++; }
    }
    const spanMax = nMax ? Math.abs(sMax / nMax - (bb.min.y + bb.max.y) / 2) : 0;
    const spanMin = nMin ? Math.abs(sMin / nMin - (bb.min.y + bb.max.y) / 2) : 0;
    if (spanMax > spanMin) {
      raw.applyMatrix4(new THREE.Matrix4().makeRotationY(Math.PI));
      raw.computeBoundingBox();
    }
    // centre on the body
    const cRaw = raw.boundingBox.getCenter(new THREE.Vector3());
    raw.translate(-cRaw.x, -cRaw.y, -cRaw.z);
    raw.computeBoundingBox();
    const bb1 = raw.boundingBox;
    const len = bb1.max.z - bb1.min.z;
    const pos = raw.attributes.position;
    const aFish = new Float32Array(pos.count * 2);
    for (let i = 0; i < pos.count; i++) {
      aFish[i * 2] = 0;
      // nose is +Z, so s grows toward the tail at -Z
      aFish[i * 2 + 1] = (bb1.max.z - pos.getZ(i)) / len;
    }
    raw.setAttribute('aFish', new THREE.BufferAttribute(aFish, 2));
    return {
      geo: raw,
      map: src.material && src.material.map ? src.material.map : null,
      base: src.material || null,
      raw: true,
      len,
    };
  }
  // the exporter packs two values per vertex into COLOR_0:
  //   r = "this vertex is fin geometry", g = "how far along the body it is"
  const aFish = new Float32Array(col.count * 2);
  for (let i = 0; i < col.count; i++) {
    aFish[i * 2] = col.getX(i);
    aFish[i * 2 + 1] = col.getY(i);
  }
  geo.setAttribute('aFish', new THREE.BufferAttribute(aFish, 2));
  // centre on the body so rotation and the shader pivot are about the fish,
  // not about whatever corner the sculptor left it at
  const c = bb0.getCenter(new THREE.Vector3());
  geo.translate(-c.x, -c.y, -c.z);
  geo.computeBoundingBox();
  return {
    geo,
    map: src.material && src.material.map ? src.material.map : null,
    len: geo.boundingBox.max.z - geo.boundingBox.min.z,
  };
}

function injectFishShader(mat, uniforms, flip) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uPhase = uniforms.uPhase;
    shader.uniforms.uPivot = uniforms.uPivot;
    shader.uniforms.uLen = uniforms.uLen;
    shader.uniforms.uAmp = uniforms.uAmp;
    shader.uniforms.uFlip = { value: flip ? 1.0 : 0.0 };
    shader.uniforms.uTime = shared.uTime;
    shader.uniforms.uCaustic = shared.uCaustic;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 aFish;
        uniform float uPhase;
        uniform vec3 uPivot;
        uniform float uLen;
        uniform float uAmp;
        uniform float uFlip;
        uniform float uSpd;
        varying float vFin;
        varying vec3 vWorld;`)
      .replace('#include <begin_vertex>', `
        // the triggerfish export carries s tail-first; flip it back so s=0
        // is the nose and the wave grows toward the tail on every species
        float s = mix(aFish.y, 1.0 - aFish.y, uFlip);
        float fin = aFish.x;
        float amp = 0.26 * uAmp * pow(clamp((s - 0.16) / 0.84, 0.0, 1.0), 2.2) * uLen;
        float lag = 0.13 * pow(clamp((s - 0.86) / 0.14, 0.0, 1.0), 1.4);
        float ph = uPhase;
        float tail = clamp((s - 0.88) / 0.12, 0.0, 1.0) * 0.02 * uLen;
        vec3 transformed = vec3(position);
        transformed.x += amp * sin(6.2831853 * (ph - 0.80 * s - lag));
        transformed.y += tail * sin(6.2831853 * (ph - 0.90 * s - lag * 0.6))
                       + 0.026 * uLen * sin(6.2831853 * ph);
        // pitch lean about the body axis, then the yaw breathing
        vec3 q = transformed - uPivot;
        float thp = radians(2.1) * sin(6.2831853 * (ph + 0.12));
        float thy = radians(4.0) * sin(6.2831853 * ph);
        float cp = cos(thp), sp = sin(thp);
        q = vec3(q.x, q.y * cp - q.z * sp, q.y * sp + q.z * cp);
        float cy = cos(thy), sy = sin(thy);
        q = vec3(q.x * cy + q.z * sy, q.y, -q.x * sy + q.z * cy);
        transformed = q + uPivot;
        // fins are not stiff paddles: the membrane ripples across its own
        // span, faster and finer than the body wave, quickening with speed.
        // Only the filmed look needs this - the live branch explores; the
        // bake pipeline picks what reads well as frames.
        if (fin > 0.5) {
          float fsz = clamp(abs(position.y) / (0.5 * uLen), 0.0, 1.0);
          float fspan = clamp(abs(position.x) / (0.5 * uLen), 0.0, 1.0);
          float rip = sin(18.0 * s + 9.0 * fsz + 6.0 * fspan + 6.2831853 * ph * 3.4);
          float effort = 0.55 + 0.45 * clamp(uSpd * 0.45, 0.0, 1.6);
          transformed.y += fin * (0.010 + 0.008 * uAmp) * uLen * rip * fsz * effort;
          transformed.z += fin * 0.006 * uLen *
                           sin(14.0 * s - 5.0 * fspan + 6.2831853 * ph * 2.6) * effort;
        }
        vFin = fin;
        vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying float vFin;
        varying vec3 vWorld;
        uniform float uTime;
        uniform sampler2D uCaustic;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        // a fin is a thin membrane: lighter, warmer, with ray striations
        if (vFin > 0.5) {
          float rays = 0.88 + 0.12 * sin(vMapUv.x * 220.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.97, 0.91, 0.74), 0.35) * rays;
        }
        // dappled light from the surface, sliding across the body
        vec2 cuv = vec2(vWorld.x * 0.075 + uTime * 0.010,
                        vWorld.z * 0.075 - uTime * 0.007);
        vec3 caustic = texture2D(uCaustic, cuv).rgb;
        diffuseColor.rgb *= 0.93 + 0.14 * caustic;`);
  };
  mat.customProgramCacheKey = () => 'aquarium-fish';
  return mat;
}

function fishMaterial(skin, uniforms, flip) {
  const mat = new THREE.MeshPhysicalMaterial({
    map: skin,
    roughness: 0.55,
    metalness: 0.0,
    clearcoat: 0.3,
    clearcoatRoughness: 0.5,
    color: 0xfff6d8,
    transparent: false,
  });
  return injectFishShader(mat, uniforms, flip);
}

function makeFish(spec, prep, o) {
  const uniforms = {
    uPhase: { value: Math.random() },
    uPivot: { value: new THREE.Vector3(0, 0, 0) },
    uLen: { value: prep.len },
    // tailbeat amplitude follows the fish's speed: a hovering fish barely
    // moves its tail, a cruising or fleeing one beats hard
    uAmp: { value: 1.0 },
    // live speed, so the shader can flutter the fins harder in a dash
    uSpd: { value: 1.0 },
  };
  let skin = prep.map;
  if (spec.skin) {
    skin = texLoader.load(spec.skin);
    skin.colorSpace = THREE.SRGBColorSpace;
    skin.anisotropy = renderer.capabilities.getMaxAnisotropy();
  }
  if (spec.flipU && skin) {
    // parrot skin is labelled nose=left but the photo is nose-right, so the
    // export mapped u back-to-front and the eye landed on the tail
    skin.wrapS = THREE.RepeatWrapping;
    skin.repeat.x = -1;
    skin.offset.x = 1;
  }
  let mat;
  if (prep.raw && prep.base) {
    // keep the sculpt's own texture/normal/roughness maps; only the swim
    // deformation and caustics are injected
    mat = prep.base.clone();
    mat.side = THREE.DoubleSide;
    mat.color = new THREE.Color(0xffffff);
    injectFishShader(mat, uniforms, !!spec.flip);
  } else {
    mat = fishMaterial(skin, uniforms, !!spec.flip);
  }
  const mesh = new THREE.Mesh(prep.geo, mat);
  mesh.castShadow = true;
  mesh.scale.setScalar(o.len / prep.len);
  // local nose is +Z; yaw turns +Z onto the heading (flipped species differ)
  mesh.rotation.order = 'YXZ';
  mesh.rotation.y = Math.atan2(o.dir, 0) + (spec.flip ? Math.PI : 0);
  mesh.position.set(o.x, o.y, o.z);
  scene.add(mesh);
  return {
    mesh, uniforms, spec, school: o.school, flip: !!spec.flip,
    len: o.len,
    phase: uniforms.uPhase.value,
    pos: new THREE.Vector3(o.x, o.y, o.z),
    vel: new THREE.Vector3(o.dir * o.cruise, 0, 0),
    dir: o.dir,
    cruise: o.cruise,
    speed: o.cruise,
    yT: o.y, zT: o.z,
    targetT: rand(1, 6),
    spdPh: Math.random() * 6.2832,
    wobPh: Math.random() * 6.2832,
    bank: 0, pitch: 0, turnRate: 0,
    gliding: false, burstT: rand(1, 4),
    // behaviour: cruise -> graze a coral head -> hover/peck -> cruise
    mode: 'cruise', decideT: rand(2, 9), modeT: 0,
    pauseT: 0, graze: null,
    fear: 0, fearX: 0, fearZ: 0,
    dashT: 0, dashCD: rand(10, 26), dashTarget: null,
    tmp: new THREE.Vector3(), tmp2: new THREE.Vector3(),
  };
}

function spawnSchool(spec, atEdge) {
  const prep = gltfCache.get(spec.glb);
  if (!prep) return 0;
  const room = MAX_FISH - fleet.length;
  if (room <= 0) return 0;
  let n = Math.floor(rand(spec.group[0], spec.group[1] + 0.999));
  n = Math.min(n, room);
  if (n < 1) return 0;
  const dir = Math.random() < 0.5 ? 1 : -1;
  const cruise = rand(spec.speed[0], spec.speed[1]);
  const y0 = rand(spec.band[0], spec.band[1]);
  const z0 = rand(spec.z[0], spec.z[1]);
  const lenBase = rand(spec.len[0], spec.len[1]);
  const school = {
    id: 's' + (schoolSeq++), spec, dir, cruise,
    cx: 0, cy: 0, cz: 0, vx: 0, vy: 0, vz: 0, n: 0,
  };
  schools.set(school.id, school);
  // enter from just outside the camera, or seeded inside for the first look
  const x0 = atEdge
    ? -dir * rand(27, 33)
    : (((schoolSeq - 1) % 5) - 2) * 7.5 + rand(-2, 2);
  for (let i = 0; i < n; i++) {
    const len = lenBase * rand(0.88, 1.12);
    const y = clamp(y0 + rand(-2.0, 2.0), -4.7, 5.0);
    const z = clamp(z0 + rand(-2.6, 2.6), spec.z[0] - 3, spec.z[1] + 3);
    const x = atEdge
      ? x0 - dir * i * (lenBase * 0.95 + 0.5)
      : x0 + rand(-3.5, 3.5);
    fleet.push(makeFish(spec, prep, {
      len, x, y, z, dir, cruise: cruise * rand(0.90, 1.10), school,
    }));
  }
  return n;
}

async function boot() {
  const need = [...new Set(SPECIES.map(s => s.glb))];
  await Promise.all(need.map(async (id) => {
    try {
      gltfCache.set(id, prepare(await loadGLB(GLB[id])));
    } catch (err) {
      console.warn('missing model', id, err);
      hud.textContent = 'missing ' + id + '.glb - see tools/webgl/README.md';
    }
  }));
  // seed one school of each species already inside the tank, spread across
  // the width, so the opening view is a full reef and not a random subset
  const live = SPECIES.filter(s => gltfCache.has(s.glb));
  for (const sp of live) spawnSchool(sp, false);
  if (!fleet.length) {
    hud.textContent = 'no fish models found - see tools/webgl/README.md';
    return;
  }
  const dbg = gltfCache.get('yellow_tang') || [...gltfCache.values()][0];
  window.__dbg = {
    fish: fleet.length,
    species: live.map(s => s.id),
    verts: dbg.geo.attributes.position.count,
    len: +dbg.len.toFixed(2),
    hasMap: !!dbg.map,
    mapSize: dbg.map ? [dbg.map.image.width, dbg.map.image.height] : null,
  };
  window.__fleet = fleet;
  window.__spawnSchool = (id, atEdge = true) => {
    const spec = SPECIES.find(s => s.id === id) || SPECIES[0];
    return spawnSchool(spec, atEdge);
  };
  hud.textContent = fleet.length + ' fish, swimming live (the same wave the baked sheets use)';
}

const fishReady = boot().catch((err) => {
  hud.textContent = 'load failed: ' + err;
});
fishReady.then(() => {
  // reef downloads start only once the fish are in, so 19 GLBs don't
  // contend on the first paint
  if (typeof window.__startReef === 'function') window.__startReef();
});

// ---- motion ----------------------------------------------------------------
// THREE.Clock is deprecated in this three build; a few lines of performance
// timing do the same job with no warning
let lastT = performance.now();
let elapsedTime = 0;
let paused = false;
let fpsAcc = 0, fpsN = 0;

function frame() {
  requestAnimationFrame(frame);
  const now = performance.now();
  const dt = Math.min((now - lastT) / 1000, 0.05);
  lastT = now;
  elapsedTime += dt;
  if (!paused) {
    shared.uTime.value = elapsedTime;
    // school averages for cohesion + alignment
    for (const s of schools.values()) { s.n = 0; s.cx = 0; s.cy = 0; s.cz = 0; s.vx = 0; s.vy = 0; s.vz = 0; }
    for (const f of fleet) {
      const s = f.school;
      if (!s) continue;
      s.n++; s.cx += f.pos.x; s.cy += f.pos.y; s.cz += f.pos.z;
      s.vx += f.vel.x; s.vy += f.vel.y; s.vz += f.vel.z;
    }
    for (const s of schools.values()) {
      if (!s.n) continue;
      s.cx /= s.n; s.cy /= s.n; s.cz /= s.n;
      s.vx /= s.n; s.vy /= s.n; s.vz /= s.n;
    }

    const heads = window.__reefHeads || [];

    for (let i = fleet.length - 1; i >= 0; i--) {
      const f = fleet[i];
      // burst-and-glide: the cruise speed breathes on a slow sine, and the
      // tailbeat follows the speed it produces (Roku v0.24.1)
      f.spdPh += dt * 0.62;
      if (f.spdPh > 6.2832) f.spdPh -= 6.2832;
      const cruise = f.cruise * (0.84 + 0.26 * Math.sin(f.spdPh));
      const spd = Math.hypot(f.vel.x, f.vel.z) + Math.abs(f.vel.y);
      // a reef fish beats its tail about once a second at cruise; the beat
      // quickens in a chase and all but stops while hovering
      f.phase = (f.phase + dt * (0.52 + 0.20 * Math.min(spd, 4))) % 1.0;
      f.uniforms.uPhase.value = f.phase;
      f.uniforms.uAmp.value = clamp(0.45 + spd * 0.30, 0.45, 1.45);
      f.uniforms.uSpd.value = spd;

      if (f.fear > 0) f.fear = Math.max(0, f.fear - dt * 0.55);
      if (f.dashT > 0) {
        f.dashT -= dt;
        if (f.dashT <= 0) { f.dashTarget = null; f.dashCD = rand(16, 34); }
      }

      // curiosity: short hover pauses while cruising
      if (f.pauseT > 0) f.pauseT -= dt;
      else if (f.fear < 0.05 && f.mode === 'cruise' && Math.random() < dt * 0.035) f.pauseT = rand(1.0, 2.6);

      // predators make the occasional short chase at a smaller fish
      if (f.spec.predator && f.dashT <= 0 && f.dashCD > 0) {
        f.dashCD -= dt;
        if (f.dashCD <= 0) {
          let best = null, bd = 18;
          for (const o of fleet) {
            if (o === f || o.len > f.len * 0.95) continue;
            const dx = o.pos.x - f.pos.x, dz = o.pos.z - f.pos.z;
            const d = Math.hypot(dx, dz);
            if (d < bd && dx * f.dir > -4) { bd = d; best = o; }
          }
          if (best) {
            f.dashT = rand(1.0, 1.6);
            f.dashTarget = best;
            best.fear = 1.0;
            best.fearX = Math.sign(best.pos.x - f.pos.x) || 1;
            best.fearZ = Math.sign(best.pos.z - f.pos.z) || 0;
            // the prey's school scatters with it
            for (const o of fleet) {
              if (o !== f && o !== best && o.school === best.school) {
                o.fear = Math.max(o.fear, 0.7);
                o.fearX = Math.sign(o.pos.x - f.pos.x) || 1;
                o.fearZ = Math.sign(o.pos.z - f.pos.z) || 0;
              }
            }
          } else {
            f.dashCD = rand(6, 14);
          }
        }
      }

      // grazing: herbivores drop onto a coral head now and then
      f.decideT -= dt;
      if (f.mode === 'cruise' && f.decideT <= 0) {
        if (f.spec.herb && heads.length && f.fear < 0.1 && Math.random() < f.spec.graze) {
          const h = heads[(Math.random() * heads.length) | 0];
          const a = Math.random() * Math.PI * 2;
          const rr = h.r * 1.05;
          f.graze = {
            h,
            x: h.x + Math.cos(a) * rr,
            y: clamp(h.baseY + h.h * rand(0.35, 0.7), -6.3, -1.4),
            z: h.z + Math.sin(a) * rr,
          };
          f.mode = 'graze';
          f.modeT = 16;
        } else {
          f.decideT = rand(5, 12);
        }
      }
      if (f.mode !== 'cruise') f.modeT -= dt;

      // wander targets inside the species depth band
      if (f.mode === 'cruise') {
        f.targetT -= dt;
        if (f.targetT <= 0) {
          f.yT = clamp(rand(f.spec.band[0], f.spec.band[1]), -4.6, 5);
          f.zT = clamp(rand(f.spec.z[0], f.spec.z[1]), -36, 12);
          f.targetT = rand(4, 9);
        }
      }

      const desired = f.tmp2.set(0, 0, 0);
      let dist = 0;
      if (f.mode === 'cruise') {
        // carry on across the tank, easing toward the depth/distance target,
        // with a slow S-weave so the path is never a straight rail
        desired.set(f.dir * cruise, (f.yT - f.pos.y) * 0.4, (f.zT - f.pos.z) * 0.35);
        const wv = elapsedTime * 0.36 + f.wobPh;
        desired.z += Math.sin(wv) * f.speed * 0.20;
        desired.y += Math.sin(wv * 0.83 + 1.7) * f.speed * 0.09;
        if (f.pauseT > 0) desired.multiplyScalar(0.3);
      } else {
        const toT = f.tmp.set(f.graze.x - f.pos.x, f.graze.y - f.pos.y, f.graze.z - f.pos.z);
        dist = toT.length();
        toT.normalize();
        desired.copy(toT).multiplyScalar(f.mode === 'graze' ? f.speed * cruise * 0.55 : 0);
      }

      if (f.mode === 'graze' && dist < 2.2) { f.mode = 'hover'; f.modeT = rand(2.5, 6); }
      if (f.mode === 'graze' && f.modeT <= 0) { f.mode = 'cruise'; f.decideT = rand(5, 10); f.targetT = 0; }
      if (f.mode === 'hover' && f.modeT <= 0) { f.mode = 'cruise'; f.decideT = rand(6, 12); f.targetT = 0; }
      if (f.mode === 'hover') {
        desired.x = Math.cos(elapsedTime * 0.6 + f.phase * 6.28) * 0.14;
        desired.z = Math.sin(elapsedTime * 0.6 + f.phase * 6.28) * 0.14;
        desired.y = Math.sin(elapsedTime * 1.5 + f.phase * 6.28) * 0.08;
      }

      // schooling: a gentle pull toward the school's centre and heading,
      // plus hard separation. The pull has to stay weak or a school
      // collapses into one clump instead of travelling as a loose group.
      const s = f.school;
      if (s && s.n > 1 && f.mode === 'cruise' && f.pauseT <= 0) {
        const c = f.spec.school;
        desired.x += ((s.cx - f.pos.x) * 0.10 + (s.vx - f.vel.x) * 0.22) * c;
        desired.y += ((s.cy - f.pos.y) * 0.10 + (s.vy - f.vel.y) * 0.22) * c;
        desired.z += ((s.cz - f.pos.z) * 0.10 + (s.vz - f.vel.z) * 0.22) * c;
      }
      // separation from every neighbour, school or not
      for (const o of fleet) {
        if (o === f) continue;
        const dx = f.pos.x - o.pos.x;
        const dy = f.pos.y - o.pos.y;
        const dz = f.pos.z - o.pos.z;
        const d2 = dx * dx + dy * dy + dz * dz;
        const minD = (o.school === f.school) ? f.len * 0.75 : (f.len + o.len) * 0.38;
        if (d2 > 1e-4 && d2 < minD * minD) {
          const d = Math.sqrt(d2);
          const push = (1 - d / minD) * f.speed * 1.4;
          desired.x += dx / d * push;
          desired.y += dy / d * push * 0.4;
          desired.z += dz / d * push;
        }
      }

      // fear: burst away from the predator, then settle
      if (f.fear > 0.02) {
        desired.x += f.fearX * f.speed * 1.6 * f.fear;
        desired.z += f.fearZ * f.speed * 1.6 * f.fear;
        desired.y += (Math.random() - 0.5) * f.speed * 0.3 * f.fear;
      }

      // dashers steer hard at the target
      if (f.dashT > 0 && f.dashTarget) {
        const t = f.dashTarget;
        const dx = t.pos.x - f.pos.x, dy = t.pos.y - f.pos.y, dz = t.pos.z - f.pos.z;
        const d = Math.hypot(dx, dy, dz) + 1;
        desired.set(dx / d * f.speed * 2.4, dy / d * f.speed * 2.4, dz / d * f.speed * 2.4);
      }

      // reef avoidance (skip the head being grazed)
      for (const h of heads) {
        if (f.graze && h === f.graze.h && f.mode !== 'cruise') continue;
        if (f.pos.y > h.top + 1.2) continue;
        const dx = f.pos.x - h.x;
        const dz = f.pos.z - h.z;
        const d = Math.hypot(dx, dz);
        const rr = h.r * 0.85 + 1.8;
        if (d < rr) {
          const push = 1 - d / rr;
          desired.x += (dx / Math.max(d, 0.4)) * f.speed * 1.1 * push;
          desired.z += (dz / Math.max(d, 0.4)) * f.speed * 1.1 * push;
          if (f.pos.y < h.top - 0.5) desired.y += f.speed * 0.4 * push;
        }
      }

      // steer: a slower lerp for wide arcs, a hard one for a chase
      const steer = f.dashT > 0 ? 3.5 : (f.mode === 'hover' ? 3.0 : 1.1);
      f.vel.lerp(desired, Math.min(1, dt * steer));

      // speed cap: scared and dashing fish move much faster
      let maxV = f.speed * (1.5 + 1.3 * f.fear);
      if (f.dashT > 0) maxV = f.speed * 2.4;
      const vm = f.vel.length();
      if (vm > maxV) f.vel.multiplyScalar(maxV / vm);

      f.pos.addScaledVector(f.vel, dt);
      f.pos.y = clamp(f.pos.y, -4.8, 5.0);
      f.pos.z = clamp(f.pos.z, -38, 12.5);

      // face the coral while hovering, otherwise face travel. The nose leads
      // the arc a little, the way a fish's head swings into a turn first.
      const speed = Math.max(f.vel.length(), 0.001);
      const lead = clamp(f.turnRate * 0.075, -0.30, 0.30);
      let yaw;
      if (f.mode === 'hover' && f.graze) {
        yaw = Math.atan2(f.graze.h.x - f.pos.x, f.graze.h.z - f.pos.z) + (f.flip ? Math.PI : 0);
      } else {
        yaw = Math.atan2(f.vel.x, f.vel.z) + (f.flip ? Math.PI : 0) + lead;
      }
      // a shallow S-sway on top of the path, stronger at speed
      yaw += Math.sin(f.phase * Math.PI * 2) * (0.025 + 0.012 * Math.min(speed, 3));
      let d = yaw - f.mesh.rotation.y;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      const prevYaw = f.mesh.rotation.y;
      f.mesh.rotation.y += d * Math.min(1, dt * (f.dashT > 0 ? 6 : 2.6));
      f.turnRate = (f.mesh.rotation.y - prevYaw) / Math.max(dt, 0.001);
      // banked turn: a fish carves into a turn like a motorcycle, and leans
      // more the faster it goes - the bank angle tracks v * omega (turn rate
      // times speed), not the turn rate alone. Slow drifts barely tilt; a
      // hard turn in a dash rolls the whole body into the arc.
      const bankT = clamp(-f.turnRate * (0.18 + 0.10 * speed), -0.55, 0.55);
      f.bank += (bankT - f.bank) * Math.min(1, dt * 6.0);
      f.mesh.rotation.z = f.bank;
      const pitchT = (f.mode === 'hover' || f.mode === 'graze')
        ? 0.05 + 0.05 * Math.sin(elapsedTime * 2.1 + f.phase * 6.28)
        : clamp(-Math.asin(clamp(f.vel.y / speed, -1, 1)) * 0.55, -0.38, 0.38);
      f.pitch += (pitchT - f.pitch) * Math.min(1, dt * 5.0);
      f.mesh.rotation.x = f.pitch;
      f.mesh.position.copy(f.pos);
      // pecking: short forward lunges at the coral while hovering
      if (f.mode === 'hover' && f.graze) {
        const ph = (elapsedTime * 1.35 + f.wobPh) % 1;
        const lunge = Math.pow(Math.max(0, Math.sin(ph * Math.PI * 2)), 8) * 0.30;
        const dx = f.graze.h.x - f.pos.x, dz = f.graze.h.z - f.pos.z;
        const dl = Math.hypot(dx, dz) || 1;
        f.mesh.position.x += dx / dl * lunge;
        f.mesh.position.z += dz / dl * lunge;
        f.mesh.position.y += Math.sin(ph * Math.PI * 2) * 0.04;
      }

      // a fish that has crossed the frame leaves the tank for good
      if (Math.abs(f.pos.x) > 40 && Math.sign(f.pos.x) === Math.sign(f.dir)) {
        scene.remove(f.mesh);
        fleet.splice(i, 1);
      }
    }

    // keep the tank populated: new schools enter from off-screen
    spawnTimer -= dt;
    if (fleet.length < MIN_FISH && spawnTimer <= 0) {
      const live = SPECIES.filter(sp => gltfCache.has(sp.glb));
      if (live.length) spawnSchool(live[(Math.random() * live.length) | 0], true);
      spawnTimer = rand(0.8, 2.4);
    }
    for (const [id, sc] of schools) {
      if (!fleet.some(f => f.school === sc)) schools.delete(id);
    }

    for (let i = 0; i < BUBBLES; i++) {
      const k = i * 3;
      bpos[k + 1] += bvel[i] * dt;
      bpos[k] += Math.sin(elapsedTime * 0.8 + i) * 0.08 * dt;
      if (bpos[k + 1] > 12) {
        bpos[k + 1] = -8;
        bpos[k] = (Math.random() - 0.5) * 70;
        bpos[k + 2] = (Math.random() - 0.5) * 40;
      }
    }
    bubbleGeo.attributes.position.needsUpdate = true;
    for (let i = 0; i < SNOW; i++) {
      const k = i * 3;
      snowPos[k + 1] -= dt * (0.05 + (i % 7) * 0.012);
      snowPos[k] += Math.sin(elapsedTime * 0.25 + snowSeed[i]) * dt * 0.12;
      if (snowPos[k + 1] < -8) {
        snowPos[k + 1] = 13;
        snowPos[k] = (Math.random() - 0.5) * 80;
        snowPos[k + 2] = (Math.random() - 0.5) * 70 - 8;
      }
    }
    snowGeo.attributes.position.needsUpdate = true;
    for (let i = 0; i < swayers.length; i++) {
      swayers[i].rotation.z = Math.sin(elapsedTime * 0.35 + i * 1.7) * 0.012;
    }
  }
  if (!paused && fleet.length) {
    fpsAcc += dt;
    fpsN += 1;
    if (fpsAcc > 0.5) {
      hud.textContent = fleet.length + ' fish live · ' + Math.round(fpsN / fpsAcc) + ' fps';
      fpsAcc = 0;
      fpsN = 0;
    }
  }
  composer.render();
}

// fixed vertical framing, so a portrait window crops the swim lane rather than
// zooming out; a 16:9 screen fills the width
function fit() {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  composer.setSize(innerWidth, innerHeight);
}
addEventListener('resize', fit);

// tools for grabbing a frame without a visible window, and pinning a fish to
// a known phase/position to compare two beats
window.grab = () => {
  composer.render();
  return renderer.domElement.toDataURL('image/png');
};
window.setPhase = (p, i = 0) => {
  paused = true;
  if (fleet[i]) {
    fleet[i].phase = p % 1.0;
    fleet[i].uniforms.uPhase.value = fleet[i].phase;
  }
  composer.render();
  return p;
};
window.setFishX = (v, i = 0) => {
  if (fleet[i]) {
    fleet[i].pos.x = v;
    fleet[i].mesh.position.x = v;
    fleet[i].target.x = v + 10;
  }
  composer.render();
  return v;
};
window.pauseAll = (v = true) => { paused = v; };
// handles for tooling: frame the scene, resize for a shot, inspect the scene
window.__renderer = renderer;
window.__composer = composer;
window.__fleet = fleet;
window.setShotSize = (w, h) => {
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  composer.setSize(w, h);
};

fit();
frame();
