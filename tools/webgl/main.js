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
import { EffectComposer } from './vendor/addons/postprocessing/EffectComposer.js';
import { RenderPass } from './vendor/addons/postprocessing/RenderPass.js';
import { GTAOPass } from './vendor/addons/postprocessing/GTAOPass.js';
import { OutputPass } from './vendor/addons/postprocessing/OutputPass.js';
import { createWater } from './water.js';
import { buildCorals, scanDelit } from './coral.js';
import { fishNrmFix } from './fish-shader.js';
import { createFish } from './fish.js';
import { createParticles } from './particles.js';
import { createReefLoader } from './reef.js';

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

// ---- photogrammetry coral scans, boulders & scallops ----------------------
// CORAL_SCANS, normalizeCoral, fan-card cutout routing (REEF-09 / V-72),
// rock_09 rubble/ridge (REEF-01 / REEF-04), and scallops live in
// tools/webgl/reef.js (particles.js / fish.js precedent: moved verbatim;
// scene/shared/coralHeads enter createReefLoader as factory params).
const { loadReef } = createReefLoader(scene, shared, coralHeads);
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
  window.__pauseSpawn = true; // hold refills until boot seed completes (no random edge schools mid-GLB load)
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
  const live = SPECIES.filter(s => !s.filmOnly && gltfCache.has(s.glb));
  // shuffle a copy (Fisher-Yates) so each visit draws a different reef cast
  const shuffled = [...live];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = (Math.random() * (i + 1)) | 0;
    const tmp = shuffled[i]; shuffled[i] = shuffled[j]; shuffled[j] = tmp;
  }
  // two school anchors of school-loving species (each capped at 4 fish), then
  // one fish of every other species not yet present until MAX_FISH room is full
  const schoolers = shuffled.filter(sp => sp.school >= 0.7);
  let anchors = 0;
  for (const sp of schoolers) {
    if (anchors >= 2) break;
    if (spawnSchool(sp, false, 4) > 0) anchors++;
  }
  for (const sp of shuffled) {
    if (fleet.some(f => f.spec.id === sp.id)) continue;
    spawnSchool(sp, false, 1);
  }
  window.__pauseSpawn = false;
  window.__bootSeeded = true;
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
