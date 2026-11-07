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
scene.background = new THREE.Color(0x07557a);
scene.fog = new THREE.FogExp2(0x0b6284, 0.010);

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
topSun.shadow.radius = 8;
topSun.shadow.blurSamples = 8;
if ('intensity' in topSun.shadow) topSun.shadow.intensity = 0.7;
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
      uMid: { value: new THREE.Color(0x0a6890) },
      uLow: { value: new THREE.Color(0x1a7f96) },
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
        float glow = exp(-pow((vUv.x - 0.5) * 2.4, 2.0)) * 0.10 * smoothstep(0.15, 1.0, y);
        gl_FragColor = vec4(c + glow, 1.0);
      }`,
  })
);
backdrop.position.set(0, 10, -48);
scene.add(backdrop);

// ---- sand ------------------------------------------------------------------
const texLoader = new THREE.TextureLoader();
const sandTex = texLoader.load('/tools/webgl/assets/sand_tile.png');
sandTex.colorSpace = THREE.SRGBColorSpace;
sandTex.wrapS = sandTex.wrapT = THREE.RepeatWrapping;
sandTex.repeat.set(7, 7);
sandTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
const sand = new THREE.Mesh(
  new THREE.PlaneGeometry(400, 400),
  new THREE.MeshStandardMaterial({ map: sandTex, color: 0xcfc6ad, roughness: 1.0 })
);
sand.rotation.x = -Math.PI / 2;
sand.position.set(0, -8, 0);
sand.receiveShadow = true;
scene.add(sand);

// ---- caustics: two scrolling light nets just above the sand ----------------
function causticLayer(url, opacity, scale, speed) {
  const tex = texLoader.load(url);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(scale, scale);
  const mat = new THREE.MeshBasicMaterial({
    map: tex,
    transparent: true,
    opacity: opacity,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    fog: false,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), mat);
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.set(0, -7.92, 0);
  scene.add(mesh);
  return { tex, speed };
}
const caustics = [
  causticLayer('/images/scenery/caustic_a.png', 0.42, 10.0, 0.012),
  causticLayer('/images/scenery/caustic_b.png', 0.34, 7.0, -0.017),
];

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

// ---- distant reef ----------------------------------------------------------
// the Roku build's mid-ground reef strip, laid across the horizon. It is
// pre-lit art, so it stays unlit and just takes the fog; the 3D fish read
// against it instead of against an empty wall.
const reefTex = texLoader.load('/images/scenery/mid_reef.png');
reefTex.colorSpace = THREE.SRGBColorSpace;
const reef = new THREE.Mesh(
  new THREE.PlaneGeometry(80, 80 * (183 / 1003)),
  new THREE.MeshBasicMaterial({
    map: reefTex,
    transparent: true,
    alphaTest: 0.35,
    depthWrite: false,
  })
);
reef.position.set(0, -4.5, -26);
scene.add(reef);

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
  { id: 'yellow',   glb: 'yellow_tang', len: 9.0,  scale: 1.00, y: 1.8, z: 4.0,  x: -7,  speed: 1.8, phase: 0.05 },
  { id: 'convict',  glb: 'yellow_tang', len: 8.2,  scale: 1.00, y: -1.4, z: -4.0, x: 4,  speed: 1.6, phase: 0.38,
    skin: '/tools/fish-3d/build/skins/convict_tang_skin.png' },
  { id: 'achilles', glb: 'yellow_tang', len: 9.5,  scale: 1.00, y: 2.8, z: 7.0,  x: 11,  speed: 2.0, phase: 0.63,
    skin: '/tools/fish-3d/build/skins/achilles_tang_skin.png' },
  { id: 'humuhumu', glb: 'humuhumu',    len: 8.0,  scale: 1.00, y: -0.2, z: 0.0,  x: -13, speed: 1.5, phase: 0.21 },
  { id: 'parrot',   glb: 'parrotfish',  len: 11.0, scale: 1.00, y: -2.8, z: 9.0,  x: -1,  speed: 1.7, phase: 0.80 },
  { id: 'idol',     glb: 'moorish_idol', len: 9.0, scale: 1.00, y: 3.4, z: -7.0, x: -12, speed: 1.9, phase: 0.47 },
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

function fishMaterial(skin, uniforms) {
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
    shader.uniforms.uTime = shared.uTime;
    shader.uniforms.uCaustic = shared.uCaustic;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec2 aFish;
        uniform float uPhase;
        uniform vec3 uPivot;
        uniform float uLen;
        varying float vFin;
        varying vec3 vWorld;`)
      .replace('#include <begin_vertex>', `
        float s = aFish.y;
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
  const mesh = new THREE.Mesh(prep.geo, fishMaterial(skin, uniforms));
  mesh.castShadow = true;
  // each sculpt arrives in its own unit scale, so normalise body length to the
  // tank: a humuhumu and a parrotfish must not end up as a speck and a whale
  mesh.scale.setScalar((entry.len / prep.len) * entry.scale);
  // local nose is -Z; turn it to +X so a flank view looks down +Z
  mesh.rotation.y = entry.speed > 0 ? -Math.PI / 2 : Math.PI / 2;
  mesh.position.set(entry.x, entry.y, entry.z);
  scene.add(mesh);
  return {
    mesh, uniforms,
    phase: entry.phase,
    x: entry.x,
    baseY: entry.y,
    baseZ: entry.z,
    dir: 1,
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
  };
  hud.textContent = fleet.length + ' fish, swimming live (the same wave the baked sheets use)';
}

boot().catch((err) => {
  hud.textContent = 'load failed: ' + err;
});

// ---- motion ----------------------------------------------------------------
const clock = new THREE.Clock();
let paused = false;
let fpsAcc = 0, fpsN = 0;

function frame() {
  requestAnimationFrame(frame);
  const dt = Math.min(clock.getDelta(), 0.05);
  if (!paused) {
    shared.uTime.value = clock.elapsedTime;
    for (const f of fleet) {
      f.phase = (f.phase + dt * (0.20 + 0.10 * f.speed * 0.5)) % 1.0;
      f.uniforms.uPhase.value = f.phase;

      f.x += f.dir * dt * f.speed;
      if (f.x > 20) f.dir = -1;
      if (f.x < -20) f.dir = 1;

      const target = f.dir > 0 ? -Math.PI / 2 : Math.PI / 2;
      let d = target - f.mesh.rotation.y;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      f.mesh.rotation.y += d * Math.min(1, dt * 3.0);
      f.mesh.rotation.z = -d * 0.10;

      f.mesh.position.x = f.x;
      f.mesh.position.y = f.baseY + Math.sin(f.phase * 6.2831853 + f.baseZ) * 0.30;
      f.mesh.position.z = f.baseZ + Math.sin(f.phase * 3.1415927 + f.baseY) * 1.4;
    }

    for (const c of caustics) {
      c.tex.offset.x += dt * c.speed;
      c.tex.offset.y += dt * c.speed * 0.35;
    }
    for (let i = 0; i < BUBBLES; i++) {
      const k = i * 3;
      bpos[k + 1] += bvel[i] * dt;
      bpos[k] += Math.sin(clock.elapsedTime * 0.8 + i) * 0.08 * dt;
      if (bpos[k + 1] > 12) {
        bpos[k + 1] = -8;
        bpos[k] = (Math.random() - 0.5) * 70;
        bpos[k + 2] = (Math.random() - 0.5) * 40;
      }
    }
    bubbleGeo.attributes.position.needsUpdate = true;
    shafts.material.opacity = 0.13 + 0.035 * Math.sin(clock.elapsedTime * 0.4);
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
  if (fleet[i]) { fleet[i].x = v; fleet[i].mesh.position.x = v; }
  renderer.render(scene, camera);
  return v;
};
window.pauseAll = (v = true) => { paused = v; };

fit();
frame();
