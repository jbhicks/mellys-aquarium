// The particles: vent bubble plumes and marine snow. Everything that is not a
// fish nor the water itself, but sells the volume. REEF-04 law (measured
// 2026-11-20, DECISION-LOG): bubbles are transparent-centre thin-rim spheres
// concentrated into ONE OR TWO VENT PLUMES ("glowing bubble dots" scattered
// tank-wide is the named failure); marine snow is per-vertex variably sized
// (gl_PointSize * aSize) - the measured size gap is 11-20 px.
import * as THREE from 'three';

export function createParticles(scene) {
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

  const particles = { bubbles, snow };
  particles.update = (dt, elapsedTime) => {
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
  };
  return particles;
}
