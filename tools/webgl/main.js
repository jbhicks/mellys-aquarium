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
import { mergeGeometries } from './vendor/BufferGeometryUtils.js';
import { EffectComposer } from './vendor/addons/postprocessing/EffectComposer.js';
import { RenderPass } from './vendor/addons/postprocessing/RenderPass.js';
import { GTAOPass } from './vendor/addons/postprocessing/GTAOPass.js';
import { OutputPass } from './vendor/addons/postprocessing/OutputPass.js';
import { createWater, patchCausticField } from './water.js';
import { buildCorals, crand, tuneScanMaterial, scanDelit } from './coral.js';

const hud = document.getElementById('hud');
const URL_PARAMS = new URLSearchParams(location.search);
const BAKE_ID = URL_PARAMS.get('bake');
const BAKE_FRAMES = parseInt(URL_PARAMS.get('frames') || '24', 10);
let bakeFish = null;

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = !BAKE_ID;
renderer.shadowMap.type = THREE.VSMShadowMap;
if (BAKE_ID) renderer.setClearColor(0x000000, 0);
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
// bake mode: transparent background + no fog so captured frames have no box
if (!BAKE_ID) {
  // PSYCHE pass: these two MUST equal the backdrop's uMid/uLow in water.js
  // (seamless-horizon law) — recolouring moves all three together.
  scene.background = new THREE.Color(0x0f8fa8);
  scene.fog = new THREE.FogExp2(0x0f8fa8, 0.010);
}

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
if (!BAKE_ID) {
  const gtao = new GTAOPass(scene, camera, innerWidth, innerHeight,
    undefined,
    { radius: 0.55, distanceExponent: 1.0, thickness: 1.8, scale: 1.0, samples: 16, distanceFallOff: 1.0 },
    { radius: 4, radiusExponent: 1.0, lumaPhi: 10, depthPhi: 2, normalPhi: 3, samples: 16, rings: 2 });
  gtao.output = GTAOPass.OUTPUT.Default;
  composer.addPass(gtao);
}
composer.addPass(new OutputPass());

// ---- water: light rig, backdrop, sand, caustics, distant backgrounds ------
// bake mode skips the scenery so only the fish renders on a transparent bg
let shared, texLoader, backdrop, topSun;
if (!BAKE_ID) {
  const water = createWater(scene, renderer);
  shared = water.shared;
  texLoader = water.texLoader;
  backdrop = water.backdrop;
  topSun = water.topSun;
} else {
  shared = { uTime: { value: 0 }, uCaustic: null };
  texLoader = new THREE.TextureLoader();
  // dummy 1x1 white texture for the caustic sampler (bake mode has no caustic pass)
  const dummy = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1, THREE.RGBA);
  dummy.needsUpdate = true;
  shared.uCaustic = { value: dummy };
}
window.__backdrop = backdrop;
window.__shared = shared;
window.__scanDelit = scanDelit; // REEF-03 de-light witness toggle (0 = old law)
window.__scene = scene;
window.__camera = camera;

// ---- reef: coral kit, bommies, specks -------------------------------------
let coralHeads = [], swayers = [];
if (!BAKE_ID) {
  ({ coralHeads, swayers } = buildCorals(scene, shared));
}






// ---- photogrammetry coral scans -------------------------------------------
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
  { file: 'coral_piece/Spongia_graminea_tampa_SI_CC0_150k.glb', h: 1.9, stand: false,
    // REEF-03 swap batch: CC0 demosponge scan for the LOW-PIECE roles; tint
    // measured 2026-11-20 (pilot/reef03_tint_ab.py, own-silhouette medians).
    // The (12,3) tube-bouquet showpiece keeps the CC-BY source mesh (below).
    tint: [1.268, 1.281, 3.943], places: [
    [-14.0, -9.0, 1.0, 1.0], [-6.0, -24.0, 0.6, 0.8], [19.0, -8.0, 1.8, 0.85],
    [-24.0, -28.0, 2.7, 0.9], [8.0, -24.0, 1.2, 0.8], [-2.0, 8.0, 2.1, 0.75],
    [25.0, 4.0, 0.5, 0.7],
  ] },
  { file: 'coral_piece/coral_piece_small.glb', h: 1.9, stand: false, places: [
    [12.0, 3.0, 2.3, 0.9],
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
    [-2.0, -25.9, 0.6, 1.0], [18.0, -23.0, 2.4, 0.85], [-19.0, -5.0, 1.2, 0.75],
    [6.0, -16.0, 1.6, 0.7],
  ] },
  { file: 'fan_med/fan_coral_med_small.glb', h: 2.6, stand: true, places: [
    [11.0, -11.0, 0.7, 1.0], [-6.0, -16.0, 2.9, 0.9], [24.0, -2.0, 1.5, 0.8],
    [-20.0, 12.0, 0.3, 0.85], [3.0, 26.0, 1.9, 0.7],
    [-8.0, -30.0, 1.3, 0.9], [14.0, -28.0, 1.2, 0.85],
  ] },
  { file: 'staghorn/staghorn_coral_small.glb', h: 1.5, stand: false, places: [
    [-12.0, -13.0, 1.1, 1.0], [16.0, -16.0, 2.2, 0.9], [-4.0, 7.0, 0.5, 0.8],
    [27.0, 16.0, 1.8, 0.85], [-27.0, -8.0, 2.6, 0.9], [20.0, -14.0, 0.9, 0.8],
  ] },
  // 2026-11-16: the v2 AI coral sculpts (provenance CREDITS.md). Sizes are
  // measured bounding boxes from the GLBs; placements sit mid-ground and
  // distance, clear of the existing scan spots.
  { file: 'montipora/Montipora_verrilli_auaensis_SI_CC0_150k.glb', h: 1.5, stand: false,
    // REEF-03 swap batch: CC0 scan geometry (name kept; see CREDITS reconciliation);
    // tint measured 2026-11-20 (pilot/reef03_tint_ab.py, own-silhouette medians).
    tint: [0.378, 0.5, 0.512], places: [
    [-15.0, -6.0, 0.8, 1.0], [14.0, 10.0, 2.1, 0.9], [-21.0, 22.0, 1.5, 0.8],
    [7.0, -29.0, 0.4, 0.9], [26.0, -22.0, 2.8, 0.85],
  ] },
  { file: 'pocillopora/pocillopora_coral_v2.glb', h: 0.9, stand: false, places: [
    [-8.0, -12.0, 1.2, 1.0], [18.0, 2.0, 0.5, 0.9], [-14.0, 16.0, 2.4, 0.8],
    [10.0, 26.0, 1.8, 0.75], [-26.0, -12.0, 0.9, 0.85],
  ] },
  { file: 'porites/Porites_compressa_divaricans_SI_CC0_150k.glb', h: 1.5, stand: false,
    // REEF-03 swap batch: CC0 ʻekuʻeku chunk scan (form condition: equidimensional
    // fragment vs the v2 dome — h raised 1.1->1.5, the family ceiling is montipora's
    // 1.5; cluster-per-slot coverage stays the named upgrade). Tint measured
    // 2026-11-20 (pilot/reef03_tint_ab.py, own-silhouette medians).
    tint: [1.478, 1.459, 1.633], places: [
    [-3.0, -16.0, 2.0, 1.0], [23.0, -10.0, 0.7, 0.9], [-18.0, -2.0, 1.1, 0.85],
    [16.0, 21.0, 2.6, 0.8], [-8.0, 29.0, 0.2, 0.7],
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
      // REEF-04: scanned corals share the sand's caustic light field
      for (const m of mats) if (m) patchCausticField(m, shared);
      // REEF-03 swap law: measured per-family pigment multiplier (see def.tint)
      if (def.tint) for (const m of mats) if (m) {
        m.color.r *= def.tint[0]; m.color.g *= def.tint[1]; m.color.b *= def.tint[2];
      }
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
      [-11, -22, 4.4, 1.4], [8, -17, 1.8, 0.9], [-2, -23.4, 3.2, 1.8],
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
      // REEF-01: this scan's local Y is its THIN axis, so scaling purely by
      // h/bh inflated the footprint ~4.4x and fused the ridge into one mass.
      // Keep the authored height; clamp the plan extent to a boulder-like
      // 1.6x height (pricing: 2210->293 u^2 ground, 62->3 overlapping pairs,
      // ridge silhouette unchanged).
      const plan = Math.max(b.max.x - b.min.x, b.max.z - b.min.z);
      const s = h / bh;
      const k = Math.min(1, (1.6 * h) / (plan * s));
      obj.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = true;
        o.receiveShadow = true;
        // PSYCHE pass: cool the grey CC0 rock toward teal/violet rubble
        o.material = o.material.clone();
        o.material.color.setRGB(0.95, 1.05, 1.18);
        // REEF-04: boulders catch the same light field as the sand
        patchCausticField(o.material, shared);
      });
      obj.scale.set(s * k, s, s * k);
      obj.position.set(x, -9.0, z);
      obj.rotation.y = yaw;
      scene.add(obj);
      (window.__rocks || (window.__rocks = [])).push(obj);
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
// REEF-04 particle clause (measured 2026-11-20, DECISION-LOG): the old sprite
// was a bright-core glow dot ("glowing bubble dots" is the named failure) and
// the column was a uniform scatter, not "one or two vent plumes". Law now:
// transparent centre, thin bright rim, asymmetric highlight, two vent plumes.
function bubbleSprite() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(32, 32, 2, 32, 32, 30);
  grad.addColorStop(0.0, 'rgba(210,240,255,0.05)');   // transparent centre
  grad.addColorStop(0.62, 'rgba(215,242,255,0.10)');
  grad.addColorStop(0.78, 'rgba(235,250,255,0.85)');  // thin bright rim
  grad.addColorStop(0.90, 'rgba(200,235,255,0.18)');
  grad.addColorStop(1.0, 'rgba(200,235,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 64, 64);
  const hl = g.createRadialGradient(23, 21, 1, 23, 21, 9); // upper-left highlight
  hl.addColorStop(0, 'rgba(255,255,255,0.55)');
  hl.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = hl;
  g.beginPath(); g.arc(23, 21, 9, 0, 6.2832); g.fill();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const BUBBLES = 110;
// Two vent plumes (law: continuous bubbles concentrated into one or two plumes).
const VENTS = [[-14, -2], [19, -13]];
const bpos = new Float32Array(BUBBLES * 3);
const bvel = new Float32Array(BUBBLES);
for (let i = 0; i < BUBBLES; i++) {
  const v = VENTS[i % 2];
  bpos[i * 3] = v[0] + (Math.random() - 0.5) * 2.2;
  bpos[i * 3 + 1] = -8 + Math.random() * 18;
  bpos[i * 3 + 2] = v[1] + (Math.random() - 0.5) * 2.2;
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
const snowSize = new Float32Array(SNOW);
for (let i = 0; i < SNOW; i++) {
  snowPos[i * 3] = (Math.random() - 0.5) * 80;
  snowPos[i * 3 + 1] = -8 + Math.random() * 22;
  snowPos[i * 3 + 2] = (Math.random() - 0.5) * 70 - 8;
  snowSeed[i] = Math.random() * 6.2832;
  snowSize[i] = 0.5 + Math.random() * 1.1;   // REEF-04: variably sized (was one scalar)
}
const snowGeo = new THREE.BufferGeometry();
snowGeo.setAttribute('position', new THREE.BufferAttribute(snowPos, 3));
snowGeo.setAttribute('aSize', new THREE.BufferAttribute(snowSize, 1));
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
// per-particle size multiplier: PointsMaterial has one uniform size; aSize scales
// gl_PointSize per vertex (law: "variably sized" marine snow, measured gap 11-20)
snow.material.onBeforeCompile = (sh) => {
  sh.vertexShader = 'attribute float aSize;\n' + sh.vertexShader
    .replace('gl_PointSize = size;', 'gl_PointSize = size * aSize;');
};
scene.add(snow);
// probe handle for the REEF-04 particle audit (pilot/reef04_particles_audit.js)
window.__particles = { bubbles, snow };

// ---- the fleet -------------------------------------------------------------
// A living population rather than six fixed fish. Schools of varying size
// spawn just off-screen, cross the tank and leave; the Roku behaviour set
// (schooling, burst-and-glide, curiosity, grazing, fear, dashes) runs on top.
const SPECIES = [
  // bob = whole-body vertical oscillation (shader); tangs read bouncy at 0.026, tuned down
  // 2026-11-16: v2 AI-sculpted fleet. These are per-species GLBs with embedded
  // planar skin + fin_s (COLOR_0 aFish), nose=+Z, so no shared-sculpt skin
  // overrides and no flip/flipU flags are needed.
  // yellow reverted: v2 sculpt had a pinched/holed snout; original yellow tang
  // GLB keeps the bulbous snout.
  { id: 'yellow',   glb: 'yellow_tang',  len: [3.6, 4.2], speed: [1.8, 2.6], group: [3, 6], school: 1.0,  band: [-1.5, 3.5], z: [-4, 10],  graze: 0.45, herb: true, bob: 0.012 },
  { id: 'convict',  glb: 'convict_tang_v2', len: [3.2, 3.9], speed: [1.7, 2.5], group: [2, 5], school: 0.9,  band: [-2.5, 2.5], z: [-7, 8],   graze: 0.40, herb: true, bob: 0.012 },
  // Reverted/held species: the v2 sculpts for these read poorly (achilles
  // top-down/cylindrical, parrot blobby, humu flattened). Using pre-v2 GLBs
  // as placeholders until better assets arrive.
  { id: 'achilles', glb: 'achilles_tang', len: [3.8, 4.6], speed: [1.8, 2.7], group: [1, 3], school: 0.55, band: [0.5, 4.5],  z: [-9, 6],   graze: 0.35, herb: true, bob: 0.012,
    skin: '/tools/fish-3d/build/skins/achilles_tang_skin.png' },
  { id: 'humuhumu', glb: 'humuhumu',     len: [3.2, 3.9], speed: [1.5, 2.2], group: [1, 2], school: 0.2,  band: [-2.5, 1.5], z: [-9, 4],   graze: 0.0,  predator: true, aggr: 0.6 },
  { id: 'parrot',   glb: 'parrotfish',   len: [4.4, 5.2], speed: [1.5, 2.2], group: [1, 2], school: 0.15, band: [-3.2, 0.5], z: [-2, 11],  graze: 0.75, herb: true, flipU: true },
  { id: 'moorish',  glb: 'moorish_idol_v3', len: [2.8, 3.4], speed: [1.9, 2.7], group: [1, 2], school: 0.3,  band: [-1.0, 3.2], z: [-5, 9],   graze: 0.5,  herb: true, bob: 0.012 },
  { id: 'raccoon',  glb: 'raccoon', len: [2.9, 3.5], speed: [1.8, 2.5], group: [1, 2], school: 0.35, band: [0.2, 3.4],  z: [-6, 7],   graze: 0.4,  herb: true, bob: 0.012 },
  { id: 'ornate',   glb: 'ornate_butterfly_v2',  len: [2.8, 3.4], speed: [1.8, 2.5], group: [1, 2], school: 0.35, band: [0.4, 3.6],  z: [-6, 6],   graze: 0.4,  herb: true, bob: 0.012 },
  // Reverted off the v2 GLB (fleet-wide skin audit, glb_skin_identity.py): the
  // v2 skin is a red cichlid, not the violet-tailed anthias the sheet/photo carry.
  { id: 'anthias',  glb: 'anthias',     len: [2.2, 2.7], speed: [2.4, 3.4], group: [4, 6], school: 0.85, band: [-0.5, 4.0], z: [-3, 12],  graze: 0.15, bob: 0.010, emis: 0.05, dif: 0xc8c8c8 },
  // LIFE-01 garden eel (creature, not fleet): filmOnly = ?bake= reaches it, live
  // pages never spawn it (filter below + creature spawn is a device-side lane).
  // len = the GLB's 12-unit canonical body; the sway rig stands it vertically.
  { id: 'garden_eel', glb: 'garden_eel', len: [11.9, 11.9], speed: [0, 0], group: [1, 1], school: 0, band: [-12, -10.5], z: [-5, -5], graze: 0, bob: 0, filmOnly: true },
  // LIFE-02 giant moray (creature, not fleet): horizontal crevice-emergence body,
  // rear enters shadow in the source. Same filmOnly law as the eel.
  { id: 'moray', glb: 'moray', len: [11.9, 11.9], speed: [0, 0], group: [1, 1], school: 0, band: [-12, -10.5], z: [-5, -5], graze: 0, bob: 0, filmOnly: true },
  // 2026-11-16 new v2 species (no pre-v2 GLB existed).
  { id: 'pacific_blue_tang', glb: 'pacific_blue_tang_v2', len: [3.4, 4.0], speed: [1.7, 2.5], group: [2, 5], school: 0.7,  band: [-1.0, 3.0], z: [-5, 9],   graze: 0.40, herb: true, bob: 0.012 },
  { id: 'green_chromis',     glb: 'green_chromis_v2',     len: [2.0, 2.5], speed: [2.0, 2.8], group: [4, 8], school: 1.0,  band: [0.0, 3.5], z: [-2, 10],  graze: 0.15, herb: true, bob: 0.010 },
  { id: 'garibaldi_damselfish', glb: 'garibaldi_damselfish_v2', len: [3.0, 3.6], speed: [1.4, 2.0], group: [1, 3], school: 0.2,  band: [-1.5, 2.5], z: [-4, 8],   graze: 0.30, herb: true, bob: 0.010 },
  { id: 'mandarin_fish',     glb: 'mandarin_fish_v2',     len: [1.8, 2.2], speed: [0.8, 1.3], group: [1, 1], school: 0.0,  band: [-3.0, -0.5], z: [-6, 5],  graze: 0.0,  bob: 0.006 },
  { id: 'queen_angelfish',   glb: 'queen_angelfish_v2',   len: [3.2, 3.8], speed: [1.3, 1.9], group: [1, 2], school: 0.15, band: [-1.0, 3.0], z: [-4, 9],   graze: 0.35, herb: true, bob: 0.010 },
  { id: 'hawaiian_sergeant', glb: 'hawaiian_sergeant_v2', len: [2.4, 2.9], speed: [1.6, 2.4], group: [3, 6], school: 0.9,  band: [-0.5, 3.0], z: [-3, 9],   graze: 0.20, herb: true, bob: 0.010 },
  // flip:true here is CORRECTED-BY-NECESSITY, not decoration: main.js's raw-path rule picks the nose by the
  // smaller VERTICAL section, and on this disc-shaped sculpt that margin is only 10% (0.489 vs 0.537) - it
  // chose the caudal fin. Thickness (t:h 0.245 vs 0.482, pilot/raw_nose_anatomy.py) says the head is the other
  // end. Because the raw path derives yaw AND the synthesised s from that same rule, one miss lands twice, and
  // this single flag cancels both. Do not "clean it up": removing it swims this fish tail-first.
  { id: 'butterfly', glb: 'copperband',  len: [3.6, 4.4], speed: [1.8, 2.6], group: [1, 2], school: 0.3,  band: [0.5, 4.2],  z: [-9, 5],   graze: 0.3,  herb: true, flip: true,
    // PLACEHOLDER skin, and load-bearing: the copperband sculpt's material is
    // KHR_materials_pbrSpecularGlossiness, which the vendored GLTFLoader logs
    // "Unknown extension" and drops - so prep.map is NULL and this row is the
    // fish's only texture. Remove it and the butterfly renders 80% near-black
    // (measured 2026-11-11). Real fix is a GLB-side spec-gloss conversion or
    // a dedicated skin round; until then, borrowed-but-plausible butterfly art.
    skin: '/tools/fish-3d/build/skins/ornate_butterfly_skin.png' },
  // 2026-11-12 LOFT REBUILD (the humu playbook): the photogrammetry sculpt is a
  // 22-mesh tile explosion whose baked skin is a failed bake (median lum 0) -
  // every sheet baked from it shattered into 10-17 alpha fragments (the 8.3%-fill
  // "ghost", held out of the tank by speciesHeldOut). The loft body is built
  // from our own reference photo's silhouette (nose=left verified by anatomy:
  // pointed snout + dark eye blob at cx 0.26; prep's thin-end law agrees), and
  // its embedded skin IS the photo - the raccoon-skin override is gone with it.
  // Loft convention: nose +Z, s authored 0-at-nose (COLOR_0) - like moorish,
  // NO flip flag; the old raw-path flip debate died with the raw path.
  { id: 'spotfin',  glb: 'spotfin',     len: [3.0, 3.8], speed: [1.6, 2.3], group: [1, 3], school: 0.25, band: [0.0, 3.0],  z: [-7, 4],   graze: 0.35, herb: true },
  { id: 'saddle',   glb: 'saddle',      len: [3.4, 4.2], speed: [2.2, 3.1], group: [1, 1], school: 0.1,  band: [-3.0, 0.2], z: [-6, 5],   graze: 0.6,  herb: true, bob: 0.012 },
  // flip:true is LOAD-BEARING, measured 2026-11-12: this GLB's skin UV ran
  // backwards along the body (corr(u,z) = -1.00; every other loft fish +1.00)
  // because the skin sidecar declared nose=left while fish_cfg authored the
  // geometry nose=right (the photo's face is at x~0.91, eye+beak blobs 20x
  // denser on the right - puffer_truth.py 2026-11-13). The sidecar is now
  // nose=right and the GLB re-exported from the exporter: corr(u,z)=+1.00,
  // mask registration DIRECT, eye probe s@eye 0.18 OK. Canonical asset -
  // runtime flip REMOVED (it would double-flip the fixed file back). Sheets
  // filmed before this were mirror art (stage-3 FILMED-BACKWARD was right).
  { id: 'puffer',   glb: 'puffer',      len: [2.6, 3.1], speed: [1.1, 1.7], group: [1, 1], school: 0.0,  band: [-3.2, -0.5], z: [-5, 6],  graze: 0.5,  bob: 0.006 },
  // the cleaning-station wrasse: not a grazer (it picks, never dips), solitary,
  // mid-water. Gait values are the family's (Labridae = saddle's documented gait).
  { id: 'cleaner',  glb: 'cleaner',     len: [2.2, 2.8], speed: [2.2, 3.0], group: [1, 1], school: 0.0,  band: [-2.5, 1.5], z: [-4, 6],   bob: 0.012 },
];

const GLB = {
  // decimated WebGL copies (preserve COLOR_0/aFish): 34.8MB/993k->2.13MB/16k.
  // humuhumu_webgl is NOT decimated since 2026-11-12: it is the loft export
  // straight from render_fish.py at grid (150,214) = 8.2MB/72k tris, because
  // decimate_fish.py was measured tearing 16-33% odd-thick-ray shells (the
  // "hollow humu"). Copy = humuhumu.glb, byte-identical.
  yellow_tang: '/tools/fish-3d/build/gltf/yellow_tang_webgl.glb',
  // v0.25.24 PART A: per-species tang shells (the m1 morphs fitted to EACH
  // SPECIES' OWN photo, v0.25.23 lineage). 2026-11-15 ruling: the COLLAPSE-
  // decimated LODs tore the thin dorsal/anal fins (353-397 pinholes vs fleet
  // 0-2, render_holes_probe law) - all three *_webgl files are now UNDECIMATED
  // full-loft exports (lod_fish.py mode none, provenance in lod_provenance.json
  // ids yellowlod26/convictlod26/achilleslod26), humuhumu-rebuild law: no
  // decimation step between mesh and file. Bake source: BAKE_GLB below.
  convict_tang: '/tools/fish-3d/build/gltf/convict_tang_webgl.glb',
  achilles_tang: '/tools/fish-3d/build/gltf/achilles_tang_webgl.glb',
  humuhumu: '/tools/fish-3d/build/gltf/humuhumu_webgl.glb',
  parrotfish: '/tools/fish-3d/build/gltf/parrotfish.glb',
  // a real sculpt with its own texture, not a lofted photo card
  copperband: '/tools/fish-3d/models/copperband_butterflyfish.glb',
  // 2026-11-12: lofted from our own photo (was the 22-mesh tile-explosion
  // photogrammetry sculpt in models/, a 1.42M-vert merge with a failed skin bake)
  spotfin: '/tools/fish-3d/build/gltf/spotfin.glb',
  // our own loft pipeline sculpt: COLOR_0 aFish + embedded skin (8.9MB full-res)
  moorish: '/tools/fish-3d/build/gltf/moorish_idol.glb',
  // loft-pipeline rest-pose exports (render_fish.py FISH_GLTF) for the rest of
  // the photo-real fleet — same conventions as moorish: nose +Z, embedded skin
  // e91f077 accidentally pointed these five at the fishcore models/ stand-ins
  // (raccoon/ornate = the copperband mesh!); restored - measured 2026-11-09:
  // the models/ puffer films a 6%-fill dark blob, the loft GLB 0.63-0.67.
  raccoon: '/tools/fish-3d/build/gltf/raccoon_butterfly.glb',
  ornate: '/tools/fish-3d/build/gltf/ornate_butterfly.glb',
  saddle: '/tools/fish-3d/build/gltf/saddle_wrasse.glb',
  anthias: '/tools/fish-3d/build/gltf/anthias.glb',
  puffer: '/tools/fish-3d/build/gltf/stripebelly_puffer.glb',
  // the station cleaner: first time this species is in the studio rig at all
  // (its shipped art predates the fleet; provenance in the BOARD claim row)
  cleaner: '/tools/fish-3d/build/gltf/cleaner_wrasse.glb',
  // v2 fleet (2026-11-16): render_fish.py FISH_GLTF exports of the AI v2
  // sculpts with planar skin + fin_s attributes (fish_cfg <species>_v2 rows).
  yellow_tang_v2: '/tools/fish-3d/build/gltf/yellow_tang_v2.glb',
  convict_tang_v2: '/tools/fish-3d/build/gltf/convict_tang_v2.glb',
  achilles_tang_v2: '/tools/fish-3d/build/gltf/achilles_tang_v2.glb',
  moorish_idol_v2: '/tools/fish-3d/build/gltf/moorish_idol_v2.glb',
  moorish_idol_v3: '/tools/fish-3d/build/gltf/moorish_idol_v3.glb',  // v3 skin, film prov 2a47568c
  garden_eel: '/tools/fish-3d/build/gltf/garden_eel.glb',  // LIFE-01 creature loft (filmOnly)
  moray: '/tools/fish-3d/build/gltf/moray.glb',  // LIFE-02 creature loft (filmOnly)
  raccoon_butterfly_v2: '/tools/fish-3d/build/gltf/raccoon_butterfly_v2.glb',
  ornate_butterfly_v2: '/tools/fish-3d/build/gltf/ornate_butterfly_v2.glb',
  humuhumu_v2: '/tools/fish-3d/build/gltf/humuhumu_v2.glb',
  parrotfish_v2: '/tools/fish-3d/build/gltf/parrotfish_v2.glb',
  anthias_v2: '/tools/fish-3d/build/gltf/anthias_v2.glb',
  pacific_blue_tang_v2: '/tools/fish-3d/build/gltf/pacific_blue_tang_v2.glb',
  green_chromis_v2: '/tools/fish-3d/build/gltf/green_chromis_v2.glb',
  garibaldi_damselfish_v2: '/tools/fish-3d/build/gltf/garibaldi_damselfish_v2.glb',
  mandarin_fish_v2: '/tools/fish-3d/build/gltf/mandarin_fish_v2.glb',
  queen_angelfish_v2: '/tools/fish-3d/build/gltf/queen_angelfish_v2.glb',
  hawaiian_sergeant_v2: '/tools/fish-3d/build/gltf/hawaiian_sergeant_v2.glb',
};

// 2026-11-13 bake-source provenance law: SHEETS must be filmed from the closed
// full-quality loft, not from the decimated live LOD. decimate_fish.py tears
// the tang shell (7% odd thick-rays vs 1% in yellow_tang.glb; the see-through
// the human eye named 2026-11-12), and the film/bake boot path otherwise loads
// exactly what the live scene loads (GLB[spec.glb]). The live LOD policy stays
// SEPARATE - since 2026-11-15 the live tang shells ARE the undecimated lofts
// (see GLB map above), so live and bake source differ only by container.
const BAKE_GLB = {
  // 2026-11-16: bake source follows the live fleet choice for each species.
  // yellow/achilles/parrot/humuhumu reverted to pre-v2 GLBs (snout/shape).
  // Non-v2 species fall back to GLB[spec.glb].
  yellow: '/tools/fish-3d/build/gltf/yellow_tang.glb',
  convict: GLB.convict_tang_v2,
  achilles: '/tools/fish-3d/build/gltf/achilles_tang.glb',
  humuhumu: '/tools/fish-3d/build/gltf/humuhumu.glb',
  parrot: '/tools/fish-3d/build/gltf/parrotfish.glb',
  // 2026-11-21: v3 face skin (human-approved 2026-11-16 "v3 skin" verdict),
  // rebuilt from moorish_idol_v2.glb + moorish_idol_v3_skin_tex.png, film-
  // provenance sha 2a47568c. Live fleet and bake source both moved: the v3
  // sheets shipped from exactly these bytes.
  moorish: '/tools/fish-3d/build/gltf/moorish_idol_v3.glb',
  ornate: GLB.ornate_butterfly_v2,
  // anthias reverted off v2 (wrong-fish skin, see SPECIES note + glb_skin_identity.py).
  anthias: GLB.anthias,
  pacific_blue_tang: GLB.pacific_blue_tang_v2,
  green_chromis: GLB.green_chromis_v2,
  garibaldi_damselfish: GLB.garibaldi_damselfish_v2,
  mandarin_fish: GLB.mandarin_fish_v2,
  queen_angelfish: GLB.queen_angelfish_v2,
  hawaiian_sergeant: GLB.hawaiian_sergeant_v2,
};

// v2 fleet bake sources (2026-11-16): ?bake=<species>_v2 loads the v2 GLB
// directly (the GLB map already carries the same paths; BAKE_GLB is checked
// before GLB[spec.glb], and there is no decimated LOD to diverge from yet).
for (const k of Object.keys(GLB)) {
  if (k.endsWith('_v2')) BAKE_GLB[k] = GLB[k];
}

// POST a PNG data URL to the shot server (:8082) so a headless bake can
// collect frames without needing to read them from the isolated JS world.
async function postShot(dataUrl, name) {
  try {
    const base64 = dataUrl.split(',')[1];
    await fetch('/save_shot?name=' + encodeURIComponent(name), {
      method: 'POST',
      body: base64,
      headers: { 'Content-Type': 'text/plain' },
    });
  } catch (e) {
    console.error('postShot failed:', e);
  }
}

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
  const meshes = [];
  gltf.scene.traverse((o) => { if (o.isMesh) meshes.push(o); });
  if (!meshes.length) throw new Error('no mesh in GLB');
  let src = meshes[0];
  const geo = src.geometry;
  geo.computeBoundingBox();
  const bb0 = geo.boundingBox;
  const col = geo.attributes.color;
  if (!col) {
    // raw sculpt: bake its world transform, then find the body axes.
    // Some downloaded sculpts arrive as a 65532-vertex TILE EXPLOSION (16-bit
    // index splitting): the spotfin butterflyfish is 22 meshes tiling one
    // fish. Taking the first mesh only put a single shard in the tank (the
    // "ghost spotfin": ~500 rendered pixels, 2026-11-10). Merge every mesh.
    let raw;
    if (meshes.length > 1) {
      const parts = meshes.map((o) => {
        o.updateWorldMatrix(true, false);
        const g = o.geometry.clone();
        g.applyMatrix4(o.matrixWorld);
        return g;
      });
      raw = mergeGeometries(parts);
      if (!raw) throw new Error('mergeGeometries failed for ' + meshes.length + ' tiles');
    } else {
      src.updateWorldMatrix(true, false);
      raw = geo.clone();
      raw.applyMatrix4(src.matrixWorld);
    }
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

// PSYCHE pass: fish vibrance multiplier (1.0 = off), applied to the film path
// too since the 11-18 re-bake arc. Interpolated into the fragment shader
// below; see docs/AUTONOMOUS-2026-11-18.md Decision 4.
const FISH_SAT = 1.65;
// PSYCHE contrast: hue-preserving luma expansion around 0.5 (1.0 = off). The
// 11-18 figure-ground probe measured fish sitting AT water luminance (Weber
// -0.009..-0.17 for the dark/blue rows) - vibrance cannot fix same-value blend.
// Kept OFF for baking: dark-bodied sheet art (luma50~27) clamps to black under
// this expansion and sheet saturation DROPS (measured 11-18, achilles 0.30 ->
// 0.21). Its value is the lit studio view, if ever re-enabled there.
const FISH_CONTRAST = 1.0;
// GLSL needs a float literal; String(1.0) === "1" is an int there (54ce862).
const fstr = (x) => (Number.isInteger(x) ? x.toFixed(1) : String(x));
// FISH-MOVE-03 (2026-11-19): the wave displaces vertices but the chunk order
// finalizes vNormal from REST normals (defaultnormal runs before begin_vertex),
// so the body swam lit as a flat cylinder while its surface tilted up to ~79
// deg (measured analytic). This re-derives the normal from the displacement's
// analytic slope. Witness toggle: 0 = the rest-normal law EXACTLY (mix is
// identity), 1 = corrected. Plan gate + A/B evidence: DECISION-LOG.
const fishNrmFix = { value: 1.0 };

function injectFishShader(mat, uniforms, flip) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uPhase = uniforms.uPhase;
    shader.uniforms.uPivot = uniforms.uPivot;
    shader.uniforms.uLen = uniforms.uLen;
    shader.uniforms.uAmp = uniforms.uAmp;
    shader.uniforms.uBob = uniforms.uBob || { value: 0.026 };
    shader.uniforms.uFlip = { value: flip ? 1.0 : 0.0 };
    // the fin ripple reads uSpd (effort term); declaring it without connecting
    // it pinned effort at the shader default - the update loop's per-frame
    // f.uniforms.uSpd.value never reached the GPU (fin gate law, 2026-11-12)
    shader.uniforms.uSpd = uniforms.uSpd;
    shader.uniforms.uTime = shared.uTime;
    shader.uniforms.uCaustic = shared.uCaustic;
    shader.uniforms.uNrmFix = fishNrmFix;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 aFish;
        uniform float uPhase;
        uniform vec3 uPivot;
        uniform float uLen;
        uniform float uAmp;
        uniform float uBob;
        uniform float uFlip;
        uniform float uSpd;
        uniform float uNrmFix;
        varying float vFin;
        varying float vFinU;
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
                       + uBob * uLen * sin(6.2831853 * ph);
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
        vFinU = s;
        // FISH-MOVE-03: the wave tilts this surface by up to ~79 deg (measured),
        // but vNormal was finalized from REST normals before this chunk. Re-derive
        // it from the analytic slope of the SAME terms above: shear x+=X(z),
        // y+=Y(z) maps N -> normalize(N.x, N.y, N.z - Xz*N.x - Yz*N.y); then the
        // rigid pitch/yaw rotation applied to positions must rotate it too.
        // shortcut: the fin membrane-ripple slope is omitted (<=~6 deg secondary);
        // upgrade if a future specular audit sees fin glare.
        {
          float dsdz = -1.0 / max(uLen, 0.001);   // s=0 nose (+z), tail at -z
          float th = 6.2831853 * (ph - 0.80 * s - lag);
          float dA = s > 0.16 ? 0.26 * uAmp * uLen * (2.2 / 0.84)
                              * pow((s - 0.16) / 0.84, 1.2) : 0.0;
          float dlag = s > 0.86 ? 0.13 * (1.4 / 0.14)
                               * pow(clamp((s - 0.86) / 0.14, 0.0, 1.0), 0.4) : 0.0;
          float dXds = dA * sin(th) - amp * cos(th) * 6.2831853 * (0.80 + dlag);
          float thr = 6.2831853 * (ph - 0.90 * s - lag * 0.6);
          float dtail = (s > 0.88 && s < 1.0) ? 0.02 * uLen / 0.12 : 0.0;
          float dYds = dtail * sin(thr)
                     - tail * cos(thr) * 6.2831853 * (0.90 + 0.6 * dlag);
          float Xz = dXds * dsdz, Yz = dYds * dsdz;
          vec3 n = normalize(normal);
          vec3 cn = normalize(vec3(n.x, n.y, n.z - Xz * n.x - Yz * n.y));
          cn = vec3(cn.x, cn.y * cp - cn.z * sp, cn.y * sp + cn.z * cp);
          cn = vec3(cn.x * cy + cn.z * sy, cn.y, -cn.x * sy + cn.z * cy);
          vNormal = normalize(mix(vNormal, normalMatrix * cn, uNrmFix));
        }
        vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying float vFin;
        varying float vFinU;
        varying vec3 vWorld;
        uniform float uTime;
        uniform sampler2D uCaustic;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        // a fin is a thin membrane: lighter, warmer, with ray striations.
        // untextured GLB materials (spotfin) have no vMapUv at all - the
        // compile would fail and the fish vanish, so fall back to the
        // object-space body parameter
        if (vFin > 0.5) {
          #ifdef USE_MAP
            float rays = 0.88 + 0.12 * sin(vMapUv.x * 220.0);
          #else
            float rays = 0.88 + 0.12 * sin(vFinU * 220.0);
          #endif
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.97, 0.91, 0.74), 0.35) * rays;
        }
        // dappled light from the surface, sliding across the body
        vec2 cuv = vec2(vWorld.x * 0.075 + uTime * 0.010,
                        vWorld.z * 0.075 - uTime * 0.007);
        vec3 caustic = texture2D(uCaustic, cuv).rgb;
        diffuseColor.rgb *= 0.93 + 0.14 * caustic;
        // PSYCHE pass (docs/AUTONOMOUS-2026-11-18.md): vibrance — push chroma
        // away from luma by FISH_SAT, clamped so nothing clips. Hue (and so each
        // species' identity + the photo-fidelity gate) is preserved; only the
        // intensity of the existing colours is boosted. Live proof ONLY: the
        // bake export passes 1.0 so device sheets never change without the
        // fish_gate + human sign-off re-bake arc.
        {
          float _l = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
          // fstr() and quoted "1.0" on purpose: JS String(1.0) === "1", and
          // GLSL ES 1.0 strict validators (swiftshader/ANGLE) reject int where
          // float is required - the bare 1 broke the bake page's whole fish
          // fragment program once already (54ce862; fish vanished from every
          // bake frame 11-18). The film/bake path stays RAW by law (provenance
          // ledger): the sheet's saturation boost is a pixel op at assembly
          // (bake_provenance.json saturation_boost), not this shader.
          diffuseColor.rgb = clamp(mix(vec3(_l), diffuseColor.rgb, ${BAKE_ID ? "1.0" : fstr(FISH_SAT)}), 0.0, 1.0);
          // PSYCHE contrast: pivot-0.5 luma expansion (FISH_CONTRAST, "1.0"=off).
          // 11-18 figure-ground probe: fish sat AT water luminance (Weber
          // -0.17..0.0 for blue/dark rows); chroma boost cannot separate same-
          // value silhouettes - value can. Kept 1.0 (off) pending that call.
          float _l2 = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
          float _k = ${BAKE_ID ? "1.0" : fstr(FISH_CONTRAST)};
          diffuseColor.rgb = clamp(vec3(clamp((_l2 - 0.5) * _k + 0.5, 0.0, 1.0))
                                   + (diffuseColor.rgb - vec3(_l2)) * _k, 0.0, 1.0);
        }`);
  };
  mat.customProgramCacheKey = () => 'aquarium-fish';
  return mat;
}

function fishMaterial(skin, uniforms, flip, emis = 0.7, dif = null) {
  const mat = new THREE.MeshPhysicalMaterial({
    map: skin,
    roughness: 0.55,
    metalness: 0.0,
    clearcoat: 0.3,
    clearcoatRoughness: 0.5,
    // Diffuse is attenuated (was 0xfff6d8) to stay under channel clip: the
    // three rig lights sum to ~2.7 units, and a bright teal albedo at full
    // multiply clipped its blue channel to white - desaturating the parrotfish
    // from 40% blue texels to 1.3% on screen (measured 2026-11-10; the old
    // tone-mapped fish hid the clip by also crushing blacks - one curve, two
    // faults). Emissive share covers the level. Sweep over (color,emissive):
    // (0.40,0.70) parrot blue 23.7% / humuhumu dark 11.9% / tang medlum 153
    // vs photo+sheet refs; (1.0,0.3) read 1.3% blue - the clip signature.
    color: 0x666666,
    transparent: false,
  });
  // Self-lit, film-curve-exempt skin: the baked 2D art is the tone the fleet
  // is graded against, and it is DISPLAYED RAW - no rig, no tone curve. The
  // tank's ACES pass pushed the humuhumu's mid-tone blue lattice under the
  // near-black floor (measured 2026-11-10: 26-33% near-black and 0.0% blue
  // lit vs 12.9% / 5% in its own reference photo; yellow-only survival read
  // as a hollow black shell). toneMapped=false keeps physical shading but
  // exempts the film curve; the emissive share of the real texture carries
  // most of the level so the attenuated diffuse cannot clip back into grey.
  mat.toneMapped = false;
  mat.emissiveMap = skin;
  mat.emissive = new THREE.Color(0xffffff);
  // Per-species (emis, dif=diffuse color), defaults = the fleet law (measured 2026-11-10).
  // Anthias regressed the pigment gate when re-filmed 2026-11-14: its dark head is SHADING,
  // not pigment (same GLB, skin bytes hash-identical - anthias_feature.py), and the law's
  // white self-lit skin at 0.7 lifts it from film-space lum 34 to 78. Emissive x diffuse
  // grid on the live material (emis_lut_sweep.js): head-dark frac falls 0.126@0.0 ->
  // 0.018@0.7 as emissive lifts it, and at equal BODY level a low-emissive/high-diffuse
  // cell keeps more head than the shipped 0.7/0x666 - level from shading survives, level
  // from self-light does not. This is the per-species material the note below makeFish
  // permits: re-derived from stage-7 numbers. Other species pass nothing => fleet defaults.
  mat.emissiveIntensity = emis;
  if (dif != null) mat.color.setHex(dif);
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
    // whole-body vertical bob (tangs felt bouncy at 0.026)
    uBob: { value: spec.bob != null ? spec.bob : 0.026 },
    // live speed, so the shader can flutter the fins harder in a dash
    uSpd: { value: 1.0 },
  };
  let skin = prep.map;
  if (spec.skin && texLoader) {
    // A declared species skin OVERRIDES the GLB's embedded map: the tang
    // family shares one sculpt (glb: 'yellow_tang') and each species wears
    // its own skin file. The old guard was `&& !prep.map`, but the shared
    // tang GLB carries its embedded yellow skin - so convict and achilles
    // silently swam as yellow tangs ever since their rows were added
    // (stage-7 render bands caught it: both rendered 98% yellow against
    // 21% / 0% in their own refs, 2026-11-10; species with no map at all -
    // spec-gloss sculpts - were the only ones the old guard served).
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
  if (skin && prep.raw && prep.base) {
    // raw sculpt: use fishMaterial with the GLB's texture so injectFishShader
    // works on a MeshPhysicalMaterial base. Lights are added in bake mode.
    // `skin`, not `prep.map`: a raw sculpt may still be given a declared
    // species skin (same override law as above; the fish material needs the
    // texture assigned through fishMaterial so the shader's vMapUv exists).
    mat = fishMaterial(skin, uniforms, !!spec.flip, spec.emis, spec.dif);
  } else if (skin) {
    mat = fishMaterial(skin, uniforms, !!spec.flip, spec.emis, spec.dif);
  } else {
    // no texture or material available: use a white default so the fish
    // isn't black. Swim deformation still applies via injectFishShader.
    const canvas = document.createElement('canvas');
    canvas.width = 4; canvas.height = 4;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, 4, 4);
    const t = new THREE.Texture(canvas);
    t.needsUpdate = true;
    mat = fishMaterial(t, uniforms, !!spec.flip, spec.emis, spec.dif);
  }
  // (2026-11-11: the cc/si/emis material overrides added earlier this session
  // were a misread of moorish's flipped-V atlas - removed once the real fault
  // was measured. If a future fish genuinely needs a per-species material,
  // re-derive it from stage-7 numbers, not from a flat-render symptom.)
  const mesh = new THREE.Mesh(prep.geo, mat);
  mesh.castShadow = !BAKE_ID;
  const baseScale = o.len / prep.len;
  if (spec.shapeScale) {
    mesh.scale.set(baseScale * spec.shapeScale[0], baseScale * spec.shapeScale[1], baseScale * spec.shapeScale[2]);
  } else {
    mesh.scale.setScalar(baseScale);
  }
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
    bank: 0, pitch: 0, turnRate: 0, turnDir: 0,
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
  if (BAKE_ID) {
    const spec = SPECIES.find(s => s.id === BAKE_ID) || SPECIES[0];
    // film source wins over the live LOD (provenance law, see BAKE_GLB)
    const glb = BAKE_GLB[BAKE_ID] || GLB[spec.glb];
    if (!glb) throw new Error('no GLB for ' + spec.glb);
    const prep = prepare(await loadGLB(glb));
    gltfCache.set(spec.glb, prep);
    // bake mode: pre-load custom skins so the fish isn't black when we capture
    if (spec.skin) {
      prep.map = await new Promise((resolve) => {
        const img = new Image();
        img.onload = () => {
          const t = new THREE.Texture(img);
          t.colorSpace = THREE.SRGBColorSpace;
          t.needsUpdate = true;
          resolve(t);
        };
        img.src = spec.skin;
      });
    }
    // ensure GLB-embedded texture image is loaded for raw species
    if (prep.raw && prep.map && prep.map.image) {
      const img = prep.map.image;
      if (typeof img.complete === 'boolean' && !img.complete) {
        await Promise.race([
          new Promise((resolve) => { img.onload = resolve; img.onerror = resolve; }),
          new Promise((_, rej) => setTimeout(() => rej(new Error('tex load timeout')), 10000)),
        ]).catch(() => {});
      }
    }
    bakeFish = makeFish(spec, prep, {
      len: (spec.len[0] + spec.len[1]) / 2, x: 0, y: 0, z: -5,
      dir: 1, cruise: spec.speed[0], school: spec.school,
    });
    // 2026-11-13 FILM-ONLY DoubleSide (see-through law): the lofted fin
    // membranes are double-walled; at the film yaw (pi/2-24deg) the near and
    // far wall projections peel apart and FrontSide culls BOTH walls in the
    // sliver - enclosed background pixels = see-through dust baked into the
    // sheet. Measured at true sheet scale (film pose, 24 phases, 1/11 box):
    // spotfin Front 266 enclosed holes vs DoubleSide 25 (the healthy raccoon
    // control class). Closed shells (odd-parity 0 on every loft fish) mean the
    // far wall is always behind the near one over the body, so only the
    // membrane slivers change. The LIVE path keeps FrontSide (cull cost).
    bakeFish.mesh.material.side = THREE.DoubleSide;
    fleet.push(bakeFish);
    // bake mode: mirror the TANK rig (water.js) rather than a bare sun+ambient.
    // A 0.6+0.8 rig measured 24% near-black interior pixels vs 19% under the
    // fleet values (2026-11-10 hollow-humu hunt): sheets filmed under it ran
    // visibly darker than the same fish swimming in the tank.
    const bakeSun = new THREE.DirectionalLight(0xfff2dc, 1.65);
    bakeSun.position.set(6, 14, 8);
    scene.add(bakeSun);
    const bakeFill = new THREE.DirectionalLight(0xbfe4ff, 0.6);
    bakeFill.position.set(-8, 4, 6);
    scene.add(bakeFill);
    const bakeBounce = new THREE.DirectionalLight(0xffd9a8, 0.45);
    bakeBounce.position.set(0, -6, 4);
    scene.add(bakeBounce);
    scene.add(new THREE.HemisphereLight(0x3f7f9e, 0x24444f, 0.72));
    paused = true;
    // frame the camera on the single fish; bake mode moves closer so the fish
    // fills the frame for maximum sprite-sheet resolution
    if (BAKE_ID) {
      camera.position.set(0, 0.3, 5);
      camera.lookAt(0, 0, -4);
    } else {
      camera.position.set(0, 2.2, 11);
      camera.lookAt(0, 0, -4);
    }
    camera.updateProjectionMatrix();
    // bake mode renders at a fixed high resolution so the fish fills the canvas
    if (BAKE_ID) {
      renderer.setSize(1920, 1080, false);
      composer.setSize(1920, 1080);
    } else {
      renderer.setSize(innerWidth, innerHeight);
      composer.setSize(innerWidth, innerHeight);
    }
    window.__dbg = {
      fish: 1, species: [spec.id],
      verts: prep.geo.attributes.position.count,
      len: +bakeFish.len.toFixed(2),
      hasMap: !!prep.map,
      mapSize: prep.map ? [prep.map.image.width, prep.map.image.height] : null,
    };
    window.__fleet = fleet;
    window.__bakeFrames = BAKE_FRAMES;
    hud.textContent = 'bake: ' + spec.id + ' - auto-capturing ' + BAKE_FRAMES + ' frames';
    // auto-cycle through swim phases, POSTing each frame to shot_server
    (async () => {
      for (let i = 0; i < BAKE_FRAMES; i++) {
        const phase = i / BAKE_FRAMES;
        bakeFish.phase = phase;
        bakeFish.uniforms.uPhase.value = phase;
        renderer.clear();
        composer.render();
        await postShot(renderer.domElement.toDataURL('image/png'), `bake_${spec.id}_${i}`);
        hud.textContent = 'bake: ' + spec.id + ' - frame ' + (i + 1) + '/' + BAKE_FRAMES;
      }
      hud.textContent = 'bake: ' + spec.id + ' - complete (' + BAKE_FRAMES + ' frames)';
    })();
    return;
  }
  const need = [...new Set(SPECIES.filter(s => !s.filmOnly).map(s => s.glb))];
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
  window.__schools = schools;
  window.__pauseSpawn = false;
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

      // face the coral while hovering, otherwise face travel
      const speed = Math.max(f.vel.length(), 0.001);
      let yaw;
      if (f.mode === 'hover' && f.graze) {
        yaw = Math.atan2(f.graze.h.x - f.pos.x, f.graze.h.z - f.pos.z) + (f.flip ? Math.PI : 0);
      } else {
        yaw = Math.atan2(f.vel.x, f.vel.z) + (f.flip ? Math.PI : 0);
      }
      // a shallow S-sway on top of the path, stronger at speed
      yaw += Math.sin(f.phase * Math.PI * 2) * (0.025 + 0.012 * Math.min(speed, 3));
      let d = yaw - f.mesh.rotation.y;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      // The nose leads the arc a little, the way a fish's head swings into a turn
      // first - but it must be FADED by the remaining error, not just clamped. lead
      // is driven by this filter's own turnRate, so near the antipode the filter
      // saturates, turnRate swings +-7 rad/s on alternate frames, and lead hits its
      // +-0.30 rad (17 deg) stop and flips sign every frame - a feedback loop that
      // drags the target straight back across the wrap. Measured on a moorish pinned
      // 2.7 s at ~170 deg while driving 1.46x cruise: 413 lead flips in 448 frames,
      // wider authority than the antipode latch band below, so the latch alone could
      // never win. Fading by (1 - |d|/pi) keeps the effect where it is meant to show
      // (finishing a turn) and removes it entirely where it is poison (dead astern).
      const lead = clamp(f.turnRate * 0.075, -0.30, 0.30) * (1 - Math.min(Math.abs(d) / Math.PI, 1));
      d += lead;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      // Dead astern, the two ways round are equidistant, so the SIGN of d is chosen
      // by float noise - and the swim sway added above re-crosses that boundary
      // twice per beat. The lerp below then steps left/right/left/right forever: the
      // fish keeps driving straight ahead at cruise speed with its body spun 180
      // degrees, which is exactly what "that fish swims backwards" looks like. Latch
      // a direction while near the antipode and release it once the turn is won.
      // Only the sign is pinned, so no frame's step size changes and the banked-turn
      // term downstream never sees a jerk. Band is 0.3 rad, just past lead's full
      // 0.30 authority, so the two cannot overlap.
      if (Math.abs(Math.abs(d) - Math.PI) < 0.3) {
        if (!f.turnDir) f.turnDir = d >= 0 ? 1 : -1;
        d = f.turnDir * Math.abs(d);
      } else if (Math.abs(d) < 1.0) {
        f.turnDir = 0;
      }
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
    if (!window.__pauseSpawn && fleet.length < MIN_FISH && spawnTimer <= 0) {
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
        const v = VENTS[i % 2];   // recycle back onto its vent plume, not the tank
        bpos[k] = v[0] + (Math.random() - 0.5) * 2.2;
        bpos[k + 2] = v[1] + (Math.random() - 0.5) * 2.2;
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
    // sea fans sway in their own vertex shader (coral.js) — anchored at the
    // stalk; no whole-mesh rotation (REEF-03)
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
window.grab = (name) => {
  composer.render();
  const url = renderer.domElement.toDataURL('image/png');
  // BOARD-85: grab('NAME') also POSTs the frame to the studio server's
  // same-origin /save_shot (PNA-safe; see serve.py do_POST), landing it in
  // tools/webgl/shots/NAME.png, so console-driven review needs no bridge.
  if (name) void postShot(url, name);
  return url;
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
    // fish behavior has no .target vector (dir/vel drive cruise); the old
    // `target.x` line threw TypeError on every spawned fish - fixed 2026-11-18.
    fleet[i].dir = 1;
    fleet[i].vel.x = 0;
  }
  composer.render();
  return v;
};
window.pauseAll = (v = true) => { paused = v; };
// handles for tooling: frame the scene, resize for a shot, inspect the scene
window.__renderer = renderer;
window.__composer = composer;
window.__fleet = fleet;
window.__fishNrmFix = fishNrmFix; // FISH-MOVE-03 witness toggle (0 = rest-normal law)
window.setShotSize = (w, h) => {
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  composer.setSize(w, h);
};

fit();
frame();
