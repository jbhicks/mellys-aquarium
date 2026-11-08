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
import { mergeVertices } from './vendor/BufferGeometryUtils.js';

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
camera.position.set(0, 0.6, 46);
camera.lookAt(0, 0.2, 0);

// ---- the reef's light rig, the same one the baked sheets use ---------------
// sun overhead, soft cool fill from the camera side, warm bounce off the
// sand, blue-green ambient (the water itself).
const topSun = new THREE.DirectionalLight(0xfff2dc, 1.9);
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
if ('intensity' in topSun.shadow) topSun.shadow.intensity = 0.5;
scene.add(topSun);
const coolFill = new THREE.DirectionalLight(0xbfe4ff, 0.6);
coolFill.position.set(10, 2, 18);
scene.add(coolFill);
const sandBounce = new THREE.DirectionalLight(0xffd9a8, 0.45);
sandBounce.position.set(-2, -8, 6);
scene.add(sandBounce);
scene.add(new THREE.HemisphereLight(0x3f7f9e, 0x24444f, 0.64));

// ---- water backdrop --------------------------------------------------------
// a soft vertical gradient, not a photo: deep blue at the top, lighter
// green-blue near the sand, with the light coming from above.
const backdrop = new THREE.Mesh(
  new THREE.PlaneGeometry(240, 140),
  new THREE.ShaderMaterial({
    depthWrite: false,
    fog: false,
    uniforms: {
      uTop: { value: new THREE.Color(0x063d5e) },
      // uMid and uLow are the fog colour: the water has to meet the far sand
      // without a seam, so only the upper half carries the gradient
      uMid: { value: new THREE.Color(0x0a4a6e) },
      uLow: { value: new THREE.Color(0x0a4a6e) },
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
      void main() {
        float y = vUv.y;
        vec3 c = mix(uLow, uMid, smoothstep(0.0, 0.55, y));
        c = mix(c, uTop, smoothstep(0.5, 1.0, y));
        // a broad soft shaft of light down the middle
        float glow = exp(-pow((vUv.x - 0.5) * 2.4, 2.0)) * 0.05 * smoothstep(0.15, 1.0, y);
        gl_FragColor = vec4(c + glow, 1.0);
        // go through the same tone map and output transform as the lit
        // geometry, otherwise the backdrop cannot match the fogged sand
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  })
);
backdrop.position.set(0, 10, -48);
scene.add(backdrop);
window.__backdrop = backdrop;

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
  color: 0xcfc6ad,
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
      float ca = texture2D(uCausticA, cuv * 0.160 + vec2(uTime * 0.012, uTime * 0.005)).r;
      float cb = texture2D(uCausticB, cuv * 0.230 - vec2(uTime * 0.016, uTime * 0.006)).r;
      // keep only the bright filaments: the sheets carry a lot of mid-grey
      // that would otherwise pave the sand in one size of net
      float caustics = clamp((ca - 0.34) * 1.6, 0.0, 1.0) + clamp((cb - 0.34) * 1.2, 0.0, 1.0);
      // fade the light out with distance so the horizon stays calm
      float cfade = exp(-length(vWpos - cameraPosition) * 0.012);
      diffuseColor.rgb += vec3(0.55, 0.85, 0.95) * caustics * 0.16 * cfade;`);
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

// ---- light shafts drifting down from above --------------------------------
const shaftTex = texLoader.load('/images/scenery/shafts.png');
shaftTex.colorSpace = THREE.SRGBColorSpace;
const shafts = new THREE.Mesh(
  new THREE.PlaneGeometry(90, 60),
  new THREE.MeshBasicMaterial({
    map: shaftTex,
    transparent: true,
    opacity: 0.16,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    fog: false,
  })
);
shafts.position.set(-4, 9, -14);
scene.add(shafts);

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
bgLayer('/images/scenery/bg_reef.png', 120, 120 * (95 / 640), 0, -5.4, -36, 0.55);
bgLayer('/images/scenery/mid_reef.png', 80, 80 * (183 / 1003), 0, -5.2, -26, 1.0);

// ---- real 3D reef ----------------------------------------------------------
// displaced icosahedra with height-based coralline colour (brown turf on
// top, pink-mauve on the faces, dark in shade) plus two procedural corals:
// boulder domes and branching staghorn. All lit by the same sun, so
// fish swimming behind them occlude for real instead of clipping pasted
// billboards.
function rockGeometry(seed) {
  let g = new THREE.IcosahedronGeometry(1, 2);
  g = mergeVertices(g);
  const pos = g.attributes.position;
  const v = new THREE.Vector3();
  const colors = [];
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const n = 1 + 0.30 * Math.sin(v.x * 5.1 + seed) * Math.sin(v.y * 4.3 + seed * 1.3) * Math.sin(v.z * 3.9 + seed * 0.7)
              + 0.12 * Math.sin(v.x * 11.0 + seed * 2.1);
    v.multiplyScalar(n);
    pos.setXYZ(i, v.x * 1.7, v.y * 0.85, v.z * 1.25);
    // coralline algae zones by height, with noise breakup (kept dark so
    // the reef sun does not blow them out to white)
    const h = v.y;
    const patch = 0.5 + 0.5 * Math.sin(v.x * 7.0 + seed * 1.7 + v.z * 5.0);
    let r, gg, b;
    if (h > 0.25) { r = 0.34; gg = 0.30; b = 0.20; }        // turf brown top
    else if (h > -0.15) { r = 0.46 + patch * 0.08; gg = 0.30 + patch * 0.05; b = 0.34 + patch * 0.06; } // pink-mauve face
    else { r = 0.20; gg = 0.19; b = 0.18; }                  // shaded base
    colors.push(r, gg, b);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  g.computeVertexNormals();
  return g;
}
function boulderGeometry(seed) {
  let g = new THREE.IcosahedronGeometry(1, 2);
  g = mergeVertices(g);
  const pos = g.attributes.position;
  const v = new THREE.Vector3();
  const colors = [];
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const dome = 1 + 0.20 * Math.sin(v.x * 4.0 + seed) * Math.sin(v.z * 4.5 + seed);
    v.multiplyScalar(dome);
    pos.setXYZ(i, v.x * 1.3, v.y * 0.75, v.z * 1.3);
    const patch = 0.5 + 0.5 * Math.sin(v.x * 6.0 + seed + v.z * 3.0);
    colors.push(0.60 - patch * 0.16, 0.44 - patch * 0.11, 0.46 - patch * 0.10);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  g.computeVertexNormals();
  return g;
}
function staghorn(seed) {
  const grp = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ color: 0xb0a284, roughness: 0.90 });
  const tips = [];
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2 + seed;
    const h = 1.1 + 0.7 * Math.sin(seed + i * 2.3);
    const branch = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.22, h, 6), mat);
    branch.position.set(Math.cos(a) * 0.45, h / 2, Math.sin(a) * 0.45);
    branch.rotation.set(Math.sin(a) * 0.35, 0, Math.cos(a) * 0.35);
    branch.castShadow = true;
    grp.add(branch);
    tips.push([Math.cos(a) * 0.9, h + 0.35, Math.sin(a) * 0.9]);
  }
  const crown = new THREE.Mesh(new THREE.IcosahedronGeometry(0.5, 1), mat);
  crown.position.set(0, 0.35, 0);
  crown.scale.y = 0.5;
  grp.add(crown);
  const rock = new THREE.Mesh(rockGeometry(seed + 99), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1.0 }));
  rock.scale.setScalar(0.6);
  rock.position.y = 0.15;
  rock.castShadow = true;
  rock.receiveShadow = true;
  grp.add(rock);
  return grp;
}
const rockMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1.0 });
// even grid across the tank, jittered so it reads natural not planted
const swayers = [];
// ---- real reef models (Polyfork coral-reef kit, hotlinked free CDN) --------
// authored low-poly corals/rocks in one palette and scale, instead of
// procedural pillows. Hotlinking is the licensed route (no vendored copies);
// if the CDN is unreachable the procedural boulders below fill in.
const REEF_CDN = [
  'https://polyfork.dev/cdn/encrusted-reef-boulder-972d95.glb',
  'https://polyfork.dev/cdn/small-reef-rock-99062d.glb',
  'https://polyfork.dev/cdn/coral-pinnacle-0d9756.glb',
  'https://polyfork.dev/cdn/brain-coral-head-7db21a.glb',
  'https://polyfork.dev/cdn/staghorn-coral-422d23.glb',
  'https://polyfork.dev/cdn/table-coral-193fa6.glb',
  'https://polyfork.dev/cdn/pillar-coral-b6deba.glb',
  'https://polyfork.dev/cdn/mushroom-coral-a2906e.glb',
  'https://polyfork.dev/cdn/coral-bommie-772b22.glb',
  'https://polyfork.dev/cdn/lettuce-coral-e16e43.glb',
  'https://polyfork.dev/cdn/reef-swim-through-arch-648930.glb',
  'https://polyfork.dev/cdn/sea-fan-bafd49.glb',
  'https://polyfork.dev/cdn/seagrass-tuft-862cc5.glb',
  'https://polyfork.dev/cdn/coral-rubble-seabed-tile-772a1f.glb',
  'https://polyfork.dev/cdn/reef-rock-pavement-tile-879f47.glb',
];
const reefSpots = [];
{
  let sn = 3;
  for (const gx of [-16, -8, 0, 8, 16]) {
    for (const gz of [-8, -2, 4, 10]) {
      const jx = ((Math.sin(sn * 12.9898) * 43758.5453) % 1) * 2.2 - 1.1;
      const jz = ((Math.sin(sn * 78.233) * 12578.146) % 1) * 1.6 - 0.8;
      reefSpots.push({ x: gx + jx, z: gz + jz, s: 2.0 + ((sn * 37) % 10) / 10 * 1.2, seed: sn * 3 + 1 });
      sn++;
    }
  }
}
async function loadReef() {
  const reefLoader = new GLTFLoader();
  const loaded = await Promise.allSettled(
    REEF_CDN.map((u) => new Promise((res, rej) => { try { reefLoader.load(u, res, undefined, rej); } catch (e) { rej(e); } }))
  );
  const scenes = loaded.filter((r) => r.status === 'fulfilled' && r.value && r.value.scene).map((r) => r.value.scene);
  if (!scenes.length) {
    return;
  }
  reefSpots.forEach((spot, i) => {
    const src = scenes[i % scenes.length];
    const obj = src.clone(true);
    obj.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    // models are real-world metres; the tank is stylised, so scale up
    const fg = (spot.z >= 10) ? 0.8 : 1.0;
    obj.scale.setScalar(spot.s * 0.9 * fg);
    obj.position.set(spot.x, -8, spot.z);
    obj.rotation.y = spot.seed * 0.37;
    scene.add(obj);
  });
  window.__reefLoaded = scenes.length;
  // photogrammetry hero: the VIVID REALITY CC-BY scan (decimated to
  // 120k faces in decimate_reef.py), spanning the tank as one real
  // reef face instead of scattered billboards
  const scanLoader = new GLTFLoader();
  try {
    const scan = await new Promise((res, rej) => {
      try { scanLoader.load('/tools/webgl/assets/reef/reef_scan_small.glb', res, undefined, rej); }
      catch (e) { rej(e); }
    });
    const obj = scan.scene;
    obj.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj);
    const size = box.getSize(new THREE.Vector3());
    obj.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    // span most of the tank width so it reads as one continuous reef
    obj.scale.setScalar((38 / Math.max(size.x, 0.001)));
    // ground it: scan origin is arbitrary, drop the lowest point to sand
    obj.position.set(-box.getCenter(new THREE.Vector3()).x * obj.scale.x, -8 - box.min.y * obj.scale.y + 0.4, -14 - box.getCenter(new THREE.Vector3()).z * obj.scale.z * 0.0);
    scene.add(obj);
    window.__scanLoaded = true;
  } catch (e) { console.warn('scan load failed', e); }
  // realistic scanned boulders (Poly Haven CC0, textured) at the mid grid
  const rockLoader = new GLTFLoader();
  try {
    const rock = await new Promise((res, rej) => { try { rockLoader.load('/tools/webgl/assets/reef/rock_09/rock_09_2k.gltf', res, undefined, rej); } catch (e) { rej(e); } });
    const spots = [[-12, -2, 3.2], [12, -2, 2.6], [0, 4, 3.6], [6, 10, 2.8], [-6, -8, 3.0]];
    for (const [x, z, h] of spots) {
      const obj = rock.scene.clone(true);
      obj.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(obj);
      const bh = Math.max(box.max.y - box.min.y, 0.001);
      obj.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      obj.scale.setScalar(h / bh);
      obj.position.set(x, -8 + h * 0.05, z);
      obj.rotation.y = (x + z) * 0.5;
      scene.add(obj);
    }
  } catch (e) { console.warn('rock09 load failed', e); }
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

// ---- the fleet -------------------------------------------------------------
// five species, matching what the Roku build keeps live at once. The three
// tangs share one sculpt (and therefore one GLB); only the skin differs.
const FLEET = [
  { id: 'yellow',   glb: 'yellow_tang', len: 5.0,  scale: 1.00, y: 1.8, z: 4.0,  x: -7,  speed: 1.8, phase: 0.05 },
  { id: 'convict',  glb: 'yellow_tang', len: 4.6,  scale: 1.00, y: -1.4, z: -4.0, x: 4,  speed: 1.6, phase: 0.38,
    skin: '/tools/fish-3d/build/skins/convict_tang_skin.png' },
  { id: 'achilles', glb: 'yellow_tang', len: 5.4,  scale: 1.00, y: 2.8, z: 7.0,  x: 11,  speed: 2.0, phase: 0.63,
    skin: '/tools/fish-3d/build/skins/achilles_tang_skin.png' },
  { id: 'humuhumu', glb: 'humuhumu',    len: 4.5,  scale: 1.00, y: -0.2, z: 0.0,  x: -13, speed: 1.5, phase: 0.21, flip: true },
  { id: 'parrot',   glb: 'parrotfish',  len: 6.2,  scale: 1.00, y: -2.8, z: 9.0,  x: -1,  speed: 1.7, phase: 0.80, flipU: true },
  { id: 'idol',     glb: 'moorish_idol', len: 5.2, scale: 1.00, y: 3.4, z: -7.0, x: -12, speed: 1.9, phase: 0.47 },
];

const GLB = {
  yellow_tang: '/tools/fish-3d/build/gltf/yellow_tang.glb',
  humuhumu: '/tools/fish-3d/build/gltf/humuhumu.glb',
  parrotfish: '/tools/fish-3d/build/gltf/parrotfish.glb',
  moorish_idol: '/tools/fish-3d/build/gltf/moorish_idol.glb',
};

const loader = new GLTFLoader();
const gltfCache = new Map();
const fleet = [];

function loadGLB(url) {
  return new Promise((resolve, reject) => loader.load(url, resolve, undefined, reject));
}

// one preparation per sculpt: centre it, measure it, attach fin_s
function prepare(gltf) {
  const src = gltf.scene.children[0];
  const geo = src.geometry;
  geo.computeBoundingBox();
  const bb0 = geo.boundingBox;
  // the exporter packs two values per vertex into COLOR_0:
  //   r = "this vertex is fin geometry", g = "how far along the body it is"
  const col = geo.attributes.color;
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
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uPhase = uniforms.uPhase;
    shader.uniforms.uPivot = uniforms.uPivot;
    shader.uniforms.uLen = uniforms.uLen;
    shader.uniforms.uFlip = { value: flip ? 1.0 : 0.0 };
    shader.uniforms.uTime = shared.uTime;
    shader.uniforms.uCaustic = shared.uCaustic;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 aFish;
        uniform float uPhase;
        uniform vec3 uPivot;
        uniform float uLen;
        uniform float uFlip;
        varying float vFin;
        varying vec3 vWorld;`)
      .replace('#include <begin_vertex>', `
        // the triggerfish export carries s tail-first; flip it back so s=0
        // is the nose and the wave grows toward the tail on every species
        float s = mix(aFish.y, 1.0 - aFish.y, uFlip);
        float fin = aFish.x;
        float amp = 0.26 * pow(clamp((s - 0.16) / 0.84, 0.0, 1.0), 2.2) * uLen;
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

function makeFish(entry, prep) {
  const uniforms = {
    uPhase: { value: entry.phase },
    uPivot: { value: new THREE.Vector3(0, 0, 0) },
    uLen: { value: prep.len },
  };
  let skin = prep.map;
  if (entry.skin) {
    skin = texLoader.load(entry.skin);
    skin.colorSpace = THREE.SRGBColorSpace;
    skin.anisotropy = renderer.capabilities.getMaxAnisotropy();
  }
  if (entry.flipU && skin) {
    // parrot skin is labelled nose=left but the photo is nose-right, so the
    // export mapped u back-to-front and the eye landed on the tail
    skin.wrapS = THREE.RepeatWrapping;
    skin.repeat.x = -1;
    skin.offset.x = 1;
  }
  const mesh = new THREE.Mesh(prep.geo, fishMaterial(skin, uniforms, !!entry.flip));
  mesh.castShadow = true;
  // each sculpt arrives in its own unit scale, so normalise body length to the
  // tank: a humuhumu and a parrotfish must not end up as a speck and a whale
  mesh.scale.setScalar((entry.len / prep.len) * entry.scale);
  // local nose is +Z (verified from COLOR_0 g=s: s~0 sits at max Z);
  // the mesh yaw turns +Z onto the velocity heading (see below).
  // The flipped species has its nose at -Z, so it needs the opposite.
  const base = entry.flip ? -Math.PI / 2 : Math.PI / 2;
  mesh.rotation.y = entry.speed > 0 ? base : -base;
  mesh.rotation.order = 'YXZ';
  mesh.position.set(entry.x, entry.y, entry.z);
  scene.add(mesh);
  return {
    mesh, uniforms, flip: !!entry.flip,
    phase: entry.phase,
    pos: new THREE.Vector3(entry.x, entry.y, entry.z),
    vel: new THREE.Vector3(entry.speed * 0.8, 0, 0),
    target: new THREE.Vector3(entry.x + 10, entry.y, entry.z),
    targetT: 8,
    burstT: 2 + Math.random() * 2,
    gliding: false,
    baseY: entry.y,
    baseZ: entry.z,
    speed: entry.speed,
  };
}

async function boot() {
  const need = [...new Set(FLEET.map(f => f.glb))];
  await Promise.all(need.map(async (id) => {
    try {
      gltfCache.set(id, prepare(await loadGLB(GLB[id])));
    } catch (err) {
      console.warn('missing model', id, err);
      hud.textContent = 'missing ' + id + '.glb - see tools/webgl/README.md';
    }
  }));
  for (const entry of FLEET) {
    const prep = gltfCache.get(entry.glb);
    if (prep) fleet.push(makeFish(entry, prep));
  }
  if (!fleet.length) {
    hud.textContent = 'no fish models found - see tools/webgl/README.md';
    return;
  }
  const dbg = gltfCache.get('yellow_tang') || [...gltfCache.values()][0];
  window.__dbg = {
    fish: fleet.length,
    species: FLEET.filter(f => gltfCache.has(f.glb)).map(f => f.id),
    verts: dbg.geo.attributes.position.count,
    len: +dbg.len.toFixed(2),
    hasMap: !!dbg.map,
    mapSize: dbg.map ? [dbg.map.image.width, dbg.map.image.height] : null,
    headings: fleet.map(f => ({ rotY: +f.mesh.rotation.y.toFixed(3), x: +f.pos.x.toFixed(2) })),
  };
  window.__fleet = fleet;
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
    for (const f of fleet) {
      // burst-and-glide: alternate power phases and coasts like real fish,
      // and tie the tailbeat rate to the ground speed it produces
      f.burstT -= dt;
      if (f.burstT <= 0) {
        f.gliding = !f.gliding;
        f.burstT = f.gliding ? 1.0 + Math.random() * 1.4 : 1.6 + Math.random() * 2.0;
      }
      const cruise = f.gliding ? 0.55 : 1.30;
      const spd = Math.hypot(f.vel.x, f.vel.z) + Math.abs(f.vel.y);
      f.phase = (f.phase + dt * (0.16 + 0.05 * Math.min(spd, 3))) % 1.0;
      f.uniforms.uPhase.value = f.phase;

      // pick a new waypoint when reached or stale: a slow, personal
      // wander around its home range instead of lane ping-pong
      f.targetT -= dt;
      const toTarget = new THREE.Vector3().subVectors(f.target, f.pos);
      if (toTarget.length() < 1.6 || f.targetT <= 0) {
        f.target.set(
          (Math.random() - 0.5) * 32,
          Math.max(-4.2, Math.min(4.5, f.baseY + (Math.random() - 0.5) * 5)),
          Math.max(-8, Math.min(11, f.baseZ + (Math.random() - 0.5) * 9)));
        f.targetT = 6 + Math.random() * 7;
      }

      // desired velocity toward the waypoint, pushed off rocks and idlers
      const desired = toTarget.clone().normalize().multiplyScalar(f.speed * cruise);
      const rocks = [[-16, -8], [-8, -8], [0, -8], [8, -8], [16, -8], [-16, -2], [-8, -2], [0, -2], [8, -2], [16, -2], [-16, 4], [-8, 4], [0, 4], [8, 4], [16, 4], [-16, 10], [-8, 10], [0, 10], [8, 10], [16, 10]];
      for (const [rx, rz] of rocks) {
        const dx = f.pos.x - rx;
        const dz = f.pos.z - rz;
        const dist = Math.hypot(dx, dz);
        if (dist < 6) {
          desired.x += (dx / Math.max(dist, 0.5)) * f.speed * 0.9 * (1 - dist / 6);
          desired.z += (dz / Math.max(dist, 0.5)) * f.speed * 0.9 * (1 - dist / 6);
        }
      }
      for (const o of fleet) {
        if (o === f) continue;
        const dx = f.pos.x - o.pos.x;
        const dz = f.pos.z - o.pos.z;
        const dist = Math.hypot(dx, dz);
        if (dist < 4) {
          desired.x += (dx / Math.max(dist, 0.5)) * f.speed * 0.6 * (1 - dist / 4);
          desired.z += (dz / Math.max(dist, 0.5)) * f.speed * 0.6 * (1 - dist / 4);
        }
      }
      // steer velocity toward desired (gentle turn, not an instant heading)
      f.vel.lerp(desired, Math.min(1, dt * 1.4));
      f.pos.addScaledVector(f.vel, dt);
      // stay inside the tank: reflect off the walls and re-aim
      if (f.pos.x > 20 || f.pos.x < -20) { f.vel.x *= -1; f.pos.x = Math.max(-20, Math.min(20, f.pos.x)); f.targetT = 0; }
      if (f.pos.z > 12 || f.pos.z < -9) { f.vel.z *= -1; f.pos.z = Math.max(-9, Math.min(12, f.pos.z)); f.targetT = 0; }
      f.pos.y = Math.max(-5, Math.min(5, f.pos.y));

      // face the velocity: nose is +Z locally, so yaw = atan2(dx, dz);
      // the flipped species needs the opposite heading
      const speed = Math.max(f.vel.length(), 0.001);
      const yaw = Math.atan2(f.vel.x, f.vel.z) + (f.flip ? Math.PI : 0);
      let d = yaw - f.mesh.rotation.y;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      const prevYaw = f.mesh.rotation.y;
      f.mesh.rotation.y += d * Math.min(1, dt * 4.0);
      // bank into the turn, pitch into the climb/dive
      const turnRate = (f.mesh.rotation.y - prevYaw) / Math.max(dt, 0.001);
      f.mesh.rotation.z = THREE.MathUtils.clamp(-turnRate * 0.06, -0.35, 0.35);
      f.mesh.rotation.x = THREE.MathUtils.clamp(-Math.asin(THREE.MathUtils.clamp(f.vel.y / speed, -1, 1)) * 0.7, -0.45, 0.45);

      f.mesh.position.copy(f.pos);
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
    for (let i = 0; i < swayers.length; i++) {
      swayers[i].rotation.z = Math.sin(elapsedTime * 0.35 + i * 1.7) * 0.012;
    }
    shafts.material.opacity = 0.13 + 0.035 * Math.sin(elapsedTime * 0.4);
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
  renderer.render(scene, camera);
}

// fixed vertical framing, so a portrait window crops the swim lane rather than
// zooming out; a 16:9 screen fills the width
function fit() {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
}
addEventListener('resize', fit);

// tools for grabbing a frame without a visible window, and pinning a fish to
// a known phase/position to compare two beats
window.grab = () => {
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/png');
};
window.setPhase = (p, i = 0) => {
  paused = true;
  if (fleet[i]) {
    fleet[i].phase = p % 1.0;
    fleet[i].uniforms.uPhase.value = fleet[i].phase;
  }
  renderer.render(scene, camera);
  return p;
};
window.setFishX = (v, i = 0) => {
  if (fleet[i]) {
    fleet[i].pos.x = v;
    fleet[i].mesh.position.x = v;
    fleet[i].target.x = v + 10;
  }
  renderer.render(scene, camera);
  return v;
};
window.pauseAll = (v = true) => { paused = v; };

fit();
frame();
