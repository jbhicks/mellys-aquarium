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
import { EffectComposer } from './vendor/addons/postprocessing/EffectComposer.js';
import { RenderPass } from './vendor/addons/postprocessing/RenderPass.js';
import { GTAOPass } from './vendor/addons/postprocessing/GTAOPass.js';
import { OutputPass } from './vendor/addons/postprocessing/OutputPass.js';
import { createWater, patchCausticField } from './water.js';
import { buildCorals, crand, tuneScanMaterial, scanDelit } from './coral.js';
import { fishNrmFix } from './fish-shader.js';
import { createFish } from './fish.js';
import { createParticles } from './particles.js';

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
  scene.background = new THREE.Color(0x6e98ad);
  scene.fog = new THREE.FogExp2(0x6e98ad, 0.010);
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
  // GTAO horizon-seam fix (V-73): the transparent backdrop sheets (depthWrite=false) must not
  // feed the AO depth prepass - their far edge used to paint a hard step at the sand line - and
  // the AO term fades with view distance so exposed far sand is not shelved dark. Mechanism and
  // numbers ported from the probe state that measured it: pilot/fixtures/gtao_horizon_seam_v2.txt
  // (six seam bands within 0.371 luma of the AO-off reference, four far-clip shelves erased,
  // foreground coral AO 3.422 vs the 1.5 living-AO floor).
  {
    const origOverride = gtao._overrideVisibility;
    gtao._overrideVisibility = function () {
      origOverride.call(this);
      const cache = this._visibilityCache;
      this.scene.traverse((o) => {
        if (o.isMesh && o.material && o.material.depthWrite === false && o.visible) {
          o.visible = false;
          cache.push(o);
        }
      });
    };
    const aoMat = gtao.gtaoMaterial;
    if (aoMat && aoMat.fragmentShader.indexOf('gl_FragColor = FRAGMENT_OUTPUT;') >= 0) {
      aoMat.fragmentShader = aoMat.fragmentShader.replace('gl_FragColor = FRAGMENT_OUTPUT;',
        'ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0))); gl_FragColor = FRAGMENT_OUTPUT;');
      aoMat.needsUpdate = true;
    }
  }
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
    // REEF-09 mid + V-72=E far: FanCoralSkin → tracked crossed cutout
    // (assets/cutouts/fan_far_card.glb). Mid: [24,-2]/[-20,12]/[11,-11]
    // measured PASS. Far: [-6,-16]/[-8,-30]/[14,-28] per V-72 option E.
    // Near keep: [3,26] stays the scan.
    { x: 11.0, z: -11.0, yaw: 0.7, sc: 1.0, cutout: true },
    { x: -6.0, z: -16.0, yaw: 2.9, sc: 0.9, cutout: true },
    { x: 24.0, z: -2.0, yaw: 1.5, sc: 0.8, cutout: true },
    { x: -20.0, z: 12.0, yaw: 0.3, sc: 0.85, cutout: true },
    [3.0, 26.0, 1.9, 0.7],
    { x: -8.0, z: -30.0, yaw: 1.3, sc: 0.9, cutout: true },
    { x: 14.0, z: -28.0, yaw: 1.2, sc: 0.85, cutout: true },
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

// REEF-09 / V-72 far-cutout route: crossed 8-face alpha card baked from the
// shipped fan_med scan (coverage 1.078/1.129/1.103). Tracked under
// assets/cutouts/ (outside gitignored assets/reef/); sha256 pinned by
// pilot/fan_card_asset_check.py + fixtures/fan_card_asset_v1.txt.
const FAN_FAR_CARD_URL = '/tools/webgl/assets/cutouts/fan_far_card.glb';
// Shadow law from V-66: alphaTest 0.5 cuts the depth material by silhouette
// (three r187 getDepthMaterial copies alphaMap/alphaTest/map).
const FAN_CARD_ALPHA_TEST = 0.5;

function parseCoralPlace(place) {
  if (Array.isArray(place)) {
    return { x: place[0], z: place[1], yaw: place[2], sc: place[3], cutout: !!place[4] };
  }
  return {
    x: place.x, z: place.z, yaw: place.yaw, sc: place.sc,
    cutout: !!place.cutout,
  };
}

function prepFanCardMaterials(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (let i = 0; i < mats.length; i++) {
      if (!mats[i]) continue;
      // Per-instance clone so a mid-fan A/B cannot leak alpha/opacity into
      // another card group (V-72 shadow witness: material_shared_anywhere).
      const m = mats[i].clone();
      m.transparent = true;
      m.alphaTest = FAN_CARD_ALPHA_TEST;
      m.depthWrite = true;
      mats[i] = m;
      patchCausticField(m, shared);
    }
    o.material = Array.isArray(o.material) ? mats : mats[0];
  });
}

async function loadCoralScans() {
  const loader = new GLTFLoader();
  let fanCardRoot = null;
  const needsFanCard = CORAL_SCANS.some((d) =>
    (d.places || []).some((p) => parseCoralPlace(p).cutout));
  if (needsFanCard) {
    try {
      const cardGltf = await new Promise((res, rej) => {
        try { loader.load(FAN_FAR_CARD_URL, res, undefined, rej); }
        catch (e) { rej(e); }
      });
      fanCardRoot = cardGltf.scene;
      // Card is already sized to the scan proxy; do NOT normalizeCoral.
      prepFanCardMaterials(fanCardRoot);
      window.__fanCardUrl = FAN_FAR_CARD_URL;
    } catch (e) {
      console.warn('REEF-09 fan cutout GLB missing:', FAN_FAR_CARD_URL, e);
      fanCardRoot = null;
      window.__fanCardUrl = null;
    }
  }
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
    for (const place of def.places) {
      const { x, z, yaw, sc, cutout } = parseCoralPlace(place);
      let g;
      if (cutout) {
        if (!fanCardRoot) {
          // Flag is on, but the GLB is not on disk yet — keep the scan so the
          // tank still boots; probe handle records the miss.
          console.warn('REEF-09 cutout place falls back to scan (card GLB absent)',
            [x, z, yaw, sc]);
          g = root.clone(true);
          g.userData.reef09Cutout = 'fallback-scan';
        } else {
          g = fanCardRoot.clone(true);
          // Fresh material clones per instance (shared-material A/B law).
          prepFanCardMaterials(g);
          g.userData.reef09Cutout = true;
          g.userData.fanCard = true;
          (window.__fanCards || (window.__fanCards = [])).push(g);
          // Attribution group reefFans owned the V-72 far cutouts; keep the
          // same probe handle for hide-one-group runs on this mid slice.
          (window.__reefFans || (window.__reefFans = [])).push(g);
        }
      } else {
        g = root.clone(true);
      }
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
// ---- particles: bubbles + marine snow (laws and the REEF-04 note live in
// tools/webgl/particles.js)
const particles = createParticles(scene);
window.__particles = { bubbles: particles.bubbles, snow: particles.snow }; // probe handle, pilot/reef04_particles_audit.js

// ---- the fleet -------------------------------------------------------------
// SPECIES/GLB/BAKE_GLB, sculpt prep, spawn and the per-frame behaviour update
// live in tools/webgl/fish.js (particles.js precedent: the moved block is
// byte-identical; page globals enter createFish as factory params). The boot()
// /bake-capture path and the window.__fleet-style handles stay below.
const { SPECIES, GLB, BAKE_GLB, gltfCache, loadGLB, prepare, makeFish, spawnSchool,
        fleet, schools, update: updateFish } = createFish(scene, renderer, texLoader, shared, BAKE_ID);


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
    updateFish(dt, elapsedTime); // fleet behaviour update (tools/webgl/fish.js)

    particles.update(dt, elapsedTime);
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
