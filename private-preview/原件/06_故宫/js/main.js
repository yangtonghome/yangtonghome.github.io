import * as THREE from 'three';
import { buildPalace } from './palace.js';

/* --------------------------------------------------------------------------
   紫禁城 · 三维背景宫阙
   Renderer, camera, dynamic sky, river, light, time-of-day and interface.
   -------------------------------------------------------------------------- */

const DEG = Math.PI / 180;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const clamp01 = (v) => clamp(v, 0, 1);
const smoothstep01 = (t) => {
  const k = clamp01(t);
  return k * k * (3 - 2 * k);
};

const canvas = document.getElementById('scene');
const loader = document.getElementById('loader');
const fallback = document.getElementById('fallback');
const errorNote = document.getElementById('errorNote');
const immerseBtn = document.getElementById('immerseBtn');
const resetBtn = document.getElementById('resetBtn');
const exitChip = document.getElementById('exitChip');
const themeButtons = [...document.querySelectorAll('.pill[data-theme]')];

const THEME_ORDER = ['dawn', 'dusk', 'night'];
const START_THEME = 'dusk';

/* ----------------------------- palettes ---------------------------------- */

const PALETTES = {
  dawn: {
    skyTop: '#365e7c',
    skyHorizon: '#f6c99f',
    skyHaze: '#f2d2b4',
    cloud: '#fae1c5',
    cloudShade: '#8e8d96',
    glow: '#ffd28e',
    glowDir: [0.33, 0.07, 0.94],
    glowStrength: 0.9,
    stars: 0.0,
    starColor: '#f6ead8',
    moonStrength: 0.0,
    moonColor: '#f6e9d2',
    moonDir: [0.3, 0.1, 0.95],
    mountain: '#7d8b92',
    fog: '#d2bca6',
    fogDensity: 0.0031,
    exposure: 1.06,
    keyColor: '#ffe5bb',
    keyIntensity: 2.7,
    keyOffset: [-45, 42, -34],
    fillColor: '#b4c8df',
    fillIntensity: 0.5,
    fillOffset: [42, 18, -35],
    hemiSky: '#dce8ef',
    hemiGround: '#75695c',
    hemiIntensity: 1.05,
    ambientColor: '#9aa9ba',
    ambientIntensity: 0.18,
    waterDeep: '#24475b',
    waterLight: '#7e9da3',
    waterGlint: '#ffe1b2',
    waterGlintStrength: 0.55,
    doorEmissive: 0.1,
    archEmissive: 0.1,
    plaqueEmissive: 0.14,
    lanternEmissive: 0.5,
    glowColor: '#ffd08f',
    glowOpacity: 0.15,
    dustColor: '#ffe4bf',
    dustOpacity: 0.18,
  },
  dusk: {
    skyTop: '#1d2a43',
    skyHorizon: '#e8945d',
    skyHaze: '#f2b88a',
    cloud: '#efc09b',
    cloudShade: '#6f5e68',
    glow: '#ffc283',
    glowDir: [-0.46, 0.07, 0.89],
    glowStrength: 1.02,
    stars: 0.24,
    starColor: '#f6e9d6',
    moonStrength: 0.0,
    moonColor: '#f4e7d0',
    moonDir: [0.3, 0.1, 0.95],
    mountain: '#6e555a',
    fog: '#c58e70',
    fogDensity: 0.0039,
    exposure: 1.12,
    keyColor: '#ffc786',
    keyIntensity: 2.6,
    keyOffset: [50, 36, -34],
    fillColor: '#9c8d9f',
    fillIntensity: 0.56,
    fillOffset: [-42, 18, -45],
    hemiSky: '#bca099',
    hemiGround: '#584a43',
    hemiIntensity: 1.18,
    ambientColor: '#9690a4',
    ambientIntensity: 0.22,
    waterDeep: '#162b3a',
    waterLight: '#6d5454',
    waterGlint: '#ffb47e',
    waterGlintStrength: 0.9,
    doorEmissive: 0.5,
    archEmissive: 0.5,
    plaqueEmissive: 0.6,
    lanternEmissive: 0.95,
    glowColor: '#ffaa61',
    glowOpacity: 0.58,
    dustColor: '#ffe0b8',
    dustOpacity: 0.28,
  },
  night: {
    skyTop: '#06101c',
    skyHorizon: '#1f3548',
    skyHaze: '#3a4652',
    cloud: '#2a3d52',
    cloudShade: '#07121c',
    glow: '#c08254',
    glowDir: [0.3, 0.05, 0.95],
    glowStrength: 0.42,
    stars: 1.0,
    starColor: '#f8efde',
    moonStrength: 1.0,
    moonColor: '#f3e8d2',
    moonDir: [0.31, 0.1, 0.95],
    mountain: '#0c1520',
    fog: '#132233',
    fogDensity: 0.0037,
    exposure: 1.25,
    keyColor: '#a8c2e7',
    keyIntensity: 1.8,
    keyOffset: [-40, 52, 16],
    fillColor: '#4f5d7b',
    fillIntensity: 0.75,
    fillOffset: [40, 22, -40],
    hemiSky: '#1d3148',
    hemiGround: '#0c1218',
    hemiIntensity: 1.25,
    ambientColor: '#24344a',
    ambientIntensity: 0.22,
    waterDeep: '#071522',
    waterLight: '#233d53',
    waterGlint: '#ffd193',
    waterGlintStrength: 0.65,
    doorEmissive: 1.1,
    archEmissive: 1.0,
    plaqueEmissive: 1.15,
    lanternEmissive: 1.55,
    glowColor: '#ffa35a',
    glowOpacity: 0.95,
    dustColor: '#ffe7c8',
    dustOpacity: 0.36,
  },
};

const COLOR_KEYS = [
  'skyTop', 'skyHorizon', 'skyHaze', 'cloud', 'cloudShade', 'glow',
  'starColor', 'moonColor', 'mountain', 'fog', 'keyColor', 'fillColor',
  'hemiSky', 'hemiGround', 'ambientColor', 'waterDeep', 'waterLight',
  'waterGlint', 'glowColor', 'dustColor',
];
const NUM_KEYS = [
  'glowStrength', 'stars', 'moonStrength', 'fogDensity', 'exposure',
  'keyIntensity', 'fillIntensity', 'hemiIntensity', 'ambientIntensity',
  'waterGlintStrength', 'doorEmissive', 'archEmissive', 'plaqueEmissive',
  'lanternEmissive', 'glowOpacity', 'dustOpacity',
];
const VECTOR_KEYS = ['glowDir', 'moonDir', 'keyOffset', 'fillOffset'];

function buildState(name) {
  const p = PALETTES[name];
  const state = {};
  for (const k of COLOR_KEYS) state[k] = new THREE.Color(p[k]);
  for (const k of NUM_KEYS) state[k] = p[k];
  for (const k of VECTOR_KEYS) state[k] = new THREE.Vector3(...p[k]).normalize();
  const d = themeDirections(name);
  state.glowDir.copy(d.glowDir);
  state.moonDir.copy(d.moonDir);
  state.name = name;
  return state;
}

function cloneState(s) {
  const out = { name: s.name };
  for (const k of COLOR_KEYS) out[k] = s[k].clone();
  for (const k of NUM_KEYS) out[k] = s[k];
  for (const k of VECTOR_KEYS) out[k] = s[k].clone();
  return out;
}

function lerpState(out, a, b, k) {
  for (const key of COLOR_KEYS) out[key].lerpColors(a[key], b[key], k);
  for (const key of NUM_KEYS) out[key] = a[key] + (b[key] - a[key]) * k;
  for (const key of VECTOR_KEYS) {
    out[key].copy(a[key]).lerp(b[key], k);
    if (key === 'glowDir' || key === 'moonDir') out[key].normalize();
  }
  return out;
}

/* ----------------------------- sky shader -------------------------------- */

const SKY_VERTEX = /* glsl */ `
varying vec3 vDir;
void main() {
  vDir = normalize(position);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const SKY_FRAGMENT = /* glsl */ `
precision highp float;
varying vec3 vDir;

uniform vec3 uTop;
uniform vec3 uHorizon;
uniform vec3 uHaze;
uniform vec3 uCloud;
uniform vec3 uCloudShade;
uniform vec3 uGlow;
uniform vec3 uGlowDir;
uniform vec3 uStarColor;
uniform vec3 uMoonColor;
uniform vec3 uMoonDir;
uniform float uGlowStrength;
uniform float uStars;
uniform float uMoonStrength;
uniform float uTime;

float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
  float sum = 0.0;
  float amp = 0.5;
  for (int i = 0; i < 5; i++) {
    sum += amp * noise(p);
    p = p * 2.03 + vec2(1.7, 9.2);
    amp *= 0.5;
  }
  return sum;
}

vec3 toSRGB(vec3 c) {
  return pow(clamp(c, 0.0, 1.0), vec3(0.4545));
}

void main() {
  vec3 dir = normalize(vDir);
  float h = clamp(dir.y, 0.0, 1.0);

  // Sky gradient: luminous horizon into a deeper zenith.
  vec3 sky = mix(uHorizon, uTop, pow(h, 0.55));

  // Soft band of horizon haze.
  float horizonBand = exp(-h * 9.0);
  sky = mix(sky, uHaze, horizonBand * 0.3);

  // Broad low glow (sun afterglow / evening horizon / city haze at night).
  float gdot = max(dot(dir, normalize(uGlowDir)), 0.0);
  float glowAmt = pow(gdot, 5.0) * 0.34 + pow(gdot, 22.0) * 0.38 + pow(gdot, 80.0) * 0.24;
  sky += uGlow * glowAmt * uGlowStrength;

  // Low, slow, horizontally stretched cloud wisps. Using azimuth/elevation
  // coordinates (rather than a fixed patch of the dome) keeps the cloud bank
  // moving through the visible sky as the camera settles on the palace.
  float az = atan(dir.x, dir.z);
  float el = asin(clamp(dir.y, -1.0, 1.0));
  vec2 cp = vec2(az * 6.5 + uTime * 0.02, el * 30.0 + uTime * 0.008);
  float d1 = fbm(cp * 0.72 + vec2(2.3, 1.7));
  float d2 = fbm(cp * 1.5 + vec2(uTime * 0.03, -0.8));
  float shape = smoothstep(0.38, 0.6, d1);
  float detail = smoothstep(0.28, 0.68, d2);
  float mask = shape * (0.5 + 0.5 * detail);
  mask *= smoothstep(0.0, 0.08, h);
  mask *= 1.0 - smoothstep(0.55, 0.95, h) * 0.3;
  mask = clamp(mask * (1.4 - horizonBand * 0.4), 0.0, 0.9);

  vec3 cCol = mix(uCloudShade, uCloud, smoothstep(0.25, 0.68, d2));
  cCol = mix(cCol, uGlow, glowAmt * 0.6 * uGlowStrength);
  sky = mix(sky, cCol, mask * 0.82);

  // Star field (visible above the horizon and dimmed behind cloud).
  vec2 q = vec2(atan(dir.z, dir.x), asin(clamp(dir.y, -1.0, 1.0))) * vec2(52.0, 34.0);
  vec2 cell = floor(q);
  vec2 f = fract(q) - 0.5;
  float seed = hash21(cell);
  float exists = step(0.975, seed);
  vec2 off = (vec2(hash21(cell + vec2(7.1, 3.3)), hash21(cell + vec2(2.4, 9.6))) - 0.5) * 0.5;
  float radius = length(f + off);
  float dotMask = smoothstep(0.24, 0.01, radius);
  float twinkle = 0.7 + 0.3 * sin(uTime * 1.7 + seed * 27.0);
  float starAmount = exists * dotMask * twinkle * smoothstep(0.03, 0.22, h) * (1.0 - mask * 0.7);
  sky += uStarColor * starAmount * uStars * 1.15;

  // Moon: softly tinted disc with a wide cool halo.
  float mdot = max(dot(dir, normalize(uMoonDir)), 0.0);
  float disc = smoothstep(0.99948, 0.99971, mdot);
  float halo = pow(mdot, 90.0) * 0.16 + pow(mdot, 420.0) * 0.12;
  sky += uMoonColor * halo * uMoonStrength;
  sky = mix(sky, uMoonColor, disc * uMoonStrength);

  gl_FragColor = vec4(toSRGB(sky), 1.0);
}
`;

/* ----------------------------- water shader ------------------------------ */

const WATER_VERTEX = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const WATER_FRAGMENT = /* glsl */ `
precision highp float;
varying vec2 vUv;

uniform vec3 uDeep;
uniform vec3 uLight;
uniform vec3 uGlint;
uniform float uGlintStrength;
uniform float uTime;

float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
  float sum = 0.0;
  float amp = 0.5;
  for (int i = 0; i < 4; i++) {
    sum += amp * noise(p);
    p = p * 2.07 + vec2(3.1, 7.4);
    amp *= 0.5;
  }
  return sum;
}

vec3 toSRGB(vec3 c) {
  return pow(clamp(c, 0.0, 1.0), vec3(0.4545));
}

void main() {
  vec2 uv = vUv;
  float t = uTime;
  vec2 p = vec2(uv.x * 11.0, uv.y * 4.2);

  float broad = fbm(vec2(p.x * 0.44 + t * 0.05, p.y * 0.9 - t * 0.02));
  float curl = fbm(vec2(p.x * 1.65 - t * 0.10, p.y * 2.2 + t * 0.07));
  float shade = smoothstep(0.20, 0.80, broad) * 0.55 + smoothstep(0.34, 0.78, curl) * 0.25;
  vec3 col = mix(uDeep, uLight, clamp(shade, 0.0, 1.0));

  // Long glints: high-frequency interference between two rippling fields.
  float gA = fbm(vec2(p.x * 2.4 + t * 0.13, p.y * 1.5 - t * 0.06));
  float gB = fbm(vec2(p.x * 5.5 - t * 0.09, p.y * 3.1 + t * 0.11));
  float glint = smoothstep(0.57, 0.80, gA) * smoothstep(0.49, 0.82, gB);
  glint *= 0.35 + 0.65 * uv.y;
  col += uGlint * glint * uGlintStrength * 0.7;

  // A little cool depth along the far bank.
  col = mix(col, uDeep, smoothstep(0.0, 0.35, 1.0 - uv.y) * 0.35);

  gl_FragColor = vec4(toSRGB(col), 1.0);
}
`;

/* ------------------------------ runtime ---------------------------------- */

let renderer;
let scene;
let camera;
let palace;
let sky;
let skyUniforms;
let waterUniforms;
let keys;
let fills;
let hemi;
let ambient;
let mountains = {};
let glowMaterial;
let dustMaterial;
let dustGeometry;
let dustBase;
let dustPositions;
let dustPhases;
let focus = new THREE.Vector3(0, 7, 8);

let currentState;
let fromState;
let toState;
let activeTheme = START_THEME;
let blendProgress = 1;
let blendStart = 0;
let blendDuration = 1600;

let motionAllowed = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const reduceQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
if (reduceQuery.addEventListener) {
  reduceQuery.addEventListener('change', (e) => {
    motionAllowed = !e.matches;
  });
}

let bootTime = performance.now();
let lastFrameTime = bootTime;
let readyFrames = 0;
let ready = false;

const view = {
  target: new THREE.Vector3(0, 6, 4),
  baseAz: 0.284,
  baseElev: 0.207,
  baseR: 117.1,
  zoom: 1,
  userAz: 0,
  userElev: 0,
  fov: 44,
  portrait: false,
};

const DESKTOP_VIEW = {
  target: [0, 6, 4],
  offset: [32, 24, -110],
  fov: 44,
  azMin: -0.62,
  azMax: 0.78,
  elevMin: 0.04,
  elevMax: 0.42,
};
const PORTRAIT_VIEW = {
  target: [0, 6, 3],
  offset: [0, 12, -96],
  fov: 42,
  azMin: -0.55,
  azMax: 0.6,
  elevMin: 0.05,
  elevMax: 0.36,
};

let viewConfigured = false;
let raysReady = false;

function configureView(portrait) {
  const cfg = portrait ? PORTRAIT_VIEW : DESKTOP_VIEW;
  view.portrait = portrait;
  view.target.set(...cfg.target);
  const dx = cfg.offset[0];
  const dy = cfg.offset[1];
  const dz = cfg.offset[2];
  const horizontal = Math.hypot(dx, dz);
  view.baseR = Math.hypot(dx, dy, dz);
  view.baseAz = Math.atan2(dx, -dz);
  view.baseElev = Math.atan2(dy, horizontal);
  view.fov = cfg.fov;
  view.userAz = 0;
  view.userElev = 0;
  view.zoom = 1;
  camera.fov = cfg.fov;
  camera.updateProjectionMatrix();

  // Work out where the low afterglow and the moon should sit on screen, then
  // convert those screen positions back into world-space directions for the
  // sky shader. This keeps the sky composition right for both landscape and
  // portrait camera rigs instead of relying on fixed compass coordinates.
  const basePos = new THREE.Vector3(
    view.target.x + dx,
    view.target.y + dy,
    view.target.z + dz
  );
  camera.position.copy(basePos);
  camera.lookAt(view.target);
  camera.updateMatrixWorld(true);

  const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0);
  const up = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
  const forward = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 2).multiplyScalar(-1);
  const halfV = (camera.fov * DEG) / 2;
  const halfH = Math.atan(Math.tan(halfV) * camera.aspect);
  const ray = (xNdc, yNdc) => {
    const r = forward
      .clone()
      .addScaledVector(right, xNdc * Math.tan(halfH))
      .addScaledVector(up, yNdc * Math.tan(halfV));
    return r.normalize();
  };
  const horizonNdc = clamp(view.baseElev / halfV, 0.1, 0.9);

  view.rays = {
    moon: ray(0.46, horizonNdc + 0.2),
    glowDawn: ray(0.6, horizonNdc + 0.04),
    glowDusk: ray(-0.6, horizonNdc + 0.04),
    glowNight: ray(-0.32, horizonNdc + 0.04),
  };
  raysReady = true;

  if (currentState) refreshStateRays();
  viewConfigured = true;
}

function glowKeyFor(name) {
  if (name === 'dawn') return 'glowDawn';
  if (name === 'night') return 'glowNight';
  return 'glowDusk';
}

function themeDirections(name) {
  if (!raysReady || !view.rays) {
    const p = PALETTES[name];
    return {
      glowDir: new THREE.Vector3(...p.glowDir).normalize(),
      moonDir: new THREE.Vector3(...p.moonDir).normalize(),
    };
  }
  return {
    glowDir: view.rays[glowKeyFor(name)].clone(),
    moonDir: view.rays.moon.clone(),
  };
}

function refreshStateRays() {
  const targets = [
    [currentState, activeTheme],
    [fromState, fromState ? fromState.name : null],
    [toState, toState ? toState.name : null],
  ];
  for (const [state, name] of targets) {
    if (!state || !name) continue;
    const d = themeDirections(name);
    state.glowDir.copy(d.glowDir);
    state.moonDir.copy(d.moonDir);
  }
  if (currentState && blendProgress >= 1) applyState(currentState);
}

function onResize() {
  const width = Math.max(1, window.innerWidth);
  const height = Math.max(1, window.innerHeight);
  const aspect = width / height;
  const portrait = aspect < 0.92;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);

  renderer.setPixelRatio(dpr);
  renderer.setSize(width, height, false);

  const portraitChanged = portrait !== view.portrait;
  camera.aspect = aspect;
  if (!viewConfigured || portraitChanged) {
    configureView(portrait);
  } else {
    camera.updateProjectionMatrix();
  }
}

function fail(message) {
  if (errorNote) {
    errorNote.textContent = message;
    errorNote.hidden = false;
  }
  document.body.classList.add('is-ready');
  window.__GUGONG_ERROR__ = message;
}

/* --------------------------- scene construction -------------------------- */

function buildMountains() {
  const makeRidge = (z, width, count, seed, base, amp) => {
    const rnd = (() => {
      let s = seed >>> 0;
      return () => {
        s = (s * 1664525 + 1013904223) >>> 0;
        return s / 4294967296;
      };
    })();
    const shape = new THREE.Shape();
    shape.moveTo(-width / 2, -0.15);
    for (let i = 0; i <= count; i++) {
      const t = i / count;
      const x = -width / 2 + width * t;
      // Taper the ridge to the baseline at both ends so the silhouette never
      // terminates in a hard rectangular edge.
      const envelope = Math.pow(Math.sin(Math.PI * t), 0.95);
      const h = base + amp * (0.22 + 0.78 * rnd()) * envelope;
      shape.lineTo(x, h);
    }
    shape.lineTo(width / 2, -0.15);
    shape.closePath();
    const geo = new THREE.ShapeGeometry(shape);
    const mat = new THREE.MeshBasicMaterial({
      color: 0x66747d,
      side: THREE.DoubleSide,
      fog: true,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(0, 0, z);
    return mesh;
  };

  // Wide enough that the tapered ends stay outside the frame at every view,
  // avoiding a visible "cut-off" ridge at the edge of the horizon.
  const far = makeRidge(142, 820, 44, 2291, 0, 34);
  const near = makeRidge(112, 700, 36, 1420, 0, 22);
  mountains.far = far;
  mountains.near = near;
  scene.add(far);
  scene.add(near);
}

function buildEnvironment(palaceInstance) {
  // Sky dome.
  skyUniforms = {
    uTop: { value: new THREE.Color(0x1d2a43) },
    uHorizon: { value: new THREE.Color(0xe8945d) },
    uHaze: { value: new THREE.Color(0xf2b88a) },
    uCloud: { value: new THREE.Color(0xefc09b) },
    uCloudShade: { value: new THREE.Color(0x6f5e68) },
    uGlow: { value: new THREE.Color(0xffc283) },
    uGlowDir: { value: new THREE.Vector3(-0.46, 0.07, 0.89) },
    uStarColor: { value: new THREE.Color(0xf6e9d6) },
    uMoonColor: { value: new THREE.Color(0xf4e7d0) },
    uMoonDir: { value: new THREE.Vector3(0.3, 0.1, 0.95) },
    uGlowStrength: { value: 1.0 },
    uStars: { value: 0 },
    uMoonStrength: { value: 0 },
    uTime: { value: 0 },
  };
  const skyMaterial = new THREE.ShaderMaterial({
    uniforms: skyUniforms,
    vertexShader: SKY_VERTEX,
    fragmentShader: SKY_FRAGMENT,
    side: THREE.BackSide,
    depthWrite: false,
    depthTest: true,
    fog: false,
    toneMapped: false,
  });
  sky = new THREE.Mesh(new THREE.SphereGeometry(850, 48, 32), skyMaterial);
  sky.renderOrder = -100;
  sky.frustumCulled = false;
  scene.add(sky);

  // Mountains behind the palace, softened by haze.
  buildMountains();

  // 金水河 plane.
  waterUniforms = {
    uDeep: { value: new THREE.Color(0x162b3a) },
    uLight: { value: new THREE.Color(0x6d5454) },
    uGlint: { value: new THREE.Color(0xffb47e) },
    uGlintStrength: { value: 0.9 },
    uTime: { value: 0 },
  };
  const waterMaterial = new THREE.ShaderMaterial({
    uniforms: waterUniforms,
    vertexShader: WATER_VERTEX,
    fragmentShader: WATER_FRAGMENT,
    side: THREE.DoubleSide,
    fog: false,
    toneMapped: false,
  });
  const water = new THREE.Mesh(new THREE.PlaneGeometry(93, 11), waterMaterial);
  water.rotation.x = -Math.PI / 2;
  water.position.set(0, 0.08, -58.4);
  scene.add(water);

  // Lantern halos.
  const glowTexture = palaceInstance.textures.glowTex;
  glowMaterial = new THREE.SpriteMaterial({
    map: glowTexture,
    color: new THREE.Color(0xffaa61),
    transparent: true,
    opacity: 0.58,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
  });
  for (const pos of palaceInstance.lanternPositions) {
    const sprite = new THREE.Sprite(glowMaterial);
    sprite.position.copy(pos).add(new THREE.Vector3(0, 0.06, 0.06));
    const size = 1.55;
    sprite.scale.set(size, size, 1);
    sprite.renderOrder = 4;
    scene.add(sprite);
  }

  // Drifting warm motes in the air.
  const dustCount = 150;
  const positions = new Float32Array(dustCount * 3);
  dustBase = new Float32Array(dustCount * 3);
  dustPhases = new Float32Array(dustCount);
  const rnd = (() => {
    let s = 613;
    return () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  })();
  for (let i = 0; i < dustCount; i++) {
    const x = -34 + rnd() * 68;
    const y = 1.6 + rnd() * 22;
    const z = -42 + rnd() * 92;
    dustBase[i * 3] = x;
    dustBase[i * 3 + 1] = y;
    dustBase[i * 3 + 2] = z;
    dustPhases[i] = rnd() * Math.PI * 2;
    positions[i * 3] = x;
    positions[i * 3 + 1] = y;
    positions[i * 3 + 2] = z;
  }
  dustPositions = positions;
  dustGeometry = new THREE.BufferGeometry();
  dustGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  dustMaterial = new THREE.PointsMaterial({
    map: glowTexture,
    color: new THREE.Color(0xffe0b8),
    size: 0.34,
    sizeAttenuation: true,
    transparent: true,
    opacity: 0.28,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
  });
  const dust = new THREE.Points(dustGeometry, dustMaterial);
  dust.frustumCulled = false;
  scene.add(dust);
}

function buildLights() {
  focus = new THREE.Vector3(0, 7, 8);

  hemi = new THREE.HemisphereLight(0xbca099, 0x584a43, 1.18);
  ambient = new THREE.AmbientLight(0x9690a4, 0.22);
  scene.add(hemi, ambient);

  const key = new THREE.DirectionalLight(0xffc786, 2.6);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = -72;
  key.shadow.camera.right = 72;
  key.shadow.camera.top = 72;
  key.shadow.camera.bottom = -72;
  key.shadow.camera.near = 1;
  key.shadow.camera.far = 230;
  key.shadow.bias = -0.00035;
  key.shadow.normalBias = 0.025;
  key.target.position.copy(focus);
  key.position.copy(focus).add(new THREE.Vector3(-48, 36, -38));
  scene.add(key.target);
  scene.add(key);

  const fill = new THREE.DirectionalLight(0x9c8d9f, 0.56);
  fill.castShadow = false;
  fill.target.position.copy(focus);
  fill.position.copy(focus).add(new THREE.Vector3(42, 18, -45));
  scene.add(fill.target);
  scene.add(fill);

  keys = key;
  fills = fill;
}

function applyState(s) {
  scene.fog.color.copy(s.fog);
  scene.fog.density = s.fogDensity;
  renderer.toneMappingExposure = s.exposure;

  skyUniforms.uTop.value.copy(s.skyTop);
  skyUniforms.uHorizon.value.copy(s.skyHorizon);
  skyUniforms.uHaze.value.copy(s.skyHaze);
  skyUniforms.uCloud.value.copy(s.cloud);
  skyUniforms.uCloudShade.value.copy(s.cloudShade);
  skyUniforms.uGlow.value.copy(s.glow);
  skyUniforms.uGlowDir.value.copy(s.glowDir);
  skyUniforms.uStarColor.value.copy(s.starColor);
  skyUniforms.uMoonColor.value.copy(s.moonColor);
  skyUniforms.uMoonDir.value.copy(s.moonDir);
  skyUniforms.uGlowStrength.value = s.glowStrength;
  skyUniforms.uStars.value = s.stars;
  skyUniforms.uMoonStrength.value = s.moonStrength;

  waterUniforms.uDeep.value.copy(s.waterDeep);
  waterUniforms.uLight.value.copy(s.waterLight);
  waterUniforms.uGlint.value.copy(s.waterGlint);
  waterUniforms.uGlintStrength.value = s.waterGlintStrength;

  if (mountains.far) {
    mountains.far.material.color.copy(s.mountain);
    mountains.near.material.color.copy(s.mountain).multiplyScalar(0.83);
  }

  keys.color.copy(s.keyColor);
  keys.intensity = s.keyIntensity;
  keys.position.copy(focus).add(s.keyOffset);
  keys.target.position.copy(focus);

  fills.color.copy(s.fillColor);
  fills.intensity = s.fillIntensity;
  fills.position.copy(focus).add(s.fillOffset);
  fills.target.position.copy(focus);

  hemi.color.copy(s.hemiSky);
  hemi.groundColor.copy(s.hemiGround);
  hemi.intensity = s.hemiIntensity;

  ambient.color.copy(s.ambientColor);
  ambient.intensity = s.ambientIntensity;

  palace.mats.door.emissiveIntensity = s.doorEmissive;
  palace.mats.arch.emissiveIntensity = s.archEmissive;
  palace.mats.lantern.emissiveIntensity = s.lanternEmissive;
  for (const mat of palace.plaqueMaterials) {
    mat.emissiveIntensity = s.plaqueEmissive;
  }

  glowMaterial.color.copy(s.glowColor);
  glowMaterial.opacity = s.glowOpacity;
  dustMaterial.color.copy(s.dustColor);
  dustMaterial.opacity = s.dustOpacity;
}

/* --------------------------- theme & camera ----------------------------- */

function updateThemeUI(name) {
  document.body.setAttribute('data-theme', name);
  for (const btn of themeButtons) {
    const active = btn.dataset.theme === name;
    btn.classList.toggle('is-active', active);
    btn.setAttribute('aria-checked', active ? 'true' : 'false');
  }
}

function setTheme(name, { immediate = false } = {}) {
  if (!PALETTES[name]) return;
  if (name === activeTheme && !immediate) return;

  activeTheme = name;
  updateThemeUI(name);

  if (immediate || !motionAllowed) {
    const next = buildState(name);
    for (const k of COLOR_KEYS) currentState[k].copy(next[k]);
    for (const k of NUM_KEYS) currentState[k] = next[k];
    for (const k of VECTOR_KEYS) currentState[k].copy(next[k]);
    currentState.name = name;
    blendProgress = 1;
    applyState(currentState);
    return;
  }

  fromState = cloneState(currentState);
  toState = buildState(name);
  currentState.name = name;
  blendProgress = 0;
  blendStart = performance.now();
  blendDuration = 1600;
}

function resetView() {
  view.userAz = 0;
  view.userElev = 0;
  view.zoom = 1;
}

function setImmerse(on) {
  document.body.classList.toggle('is-immersed', on);
  if (immerseBtn) immerseBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
}

/* --------------------------- pointer interaction ------------------------- */

const activePointers = new Map();
let drag = null;
let pinch = null;

function pointerDistance() {
  const pts = [...activePointers.values()];
  if (pts.length < 2) return 0;
  return Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
}

canvas.addEventListener('pointerdown', (e) => {
  if (e.pointerType === 'mouse' && e.button !== 0) return;
  activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  try {
    canvas.setPointerCapture(e.pointerId);
  } catch {
    /* pointer capture is optional */
  }
  if (activePointers.size === 1) {
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY };
    pinch = null;
  } else if (activePointers.size === 2) {
    drag = null;
    pinch = { dist: pointerDistance(), zoom: view.zoom };
  }
});

canvas.addEventListener('pointermove', (e) => {
  if (!activePointers.has(e.pointerId)) return;
  activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

  if (pinch && activePointers.size === 2) {
    const d = pointerDistance();
    if (pinch.dist > 0 && d > 0) {
      view.zoom = clamp(pinch.zoom * (d / pinch.dist), 0.7, 1.42);
    }
    return;
  }

  if (drag && drag.id === e.pointerId) {
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    drag.x = e.clientX;
    drag.y = e.clientY;
    const cfg = view.portrait ? PORTRAIT_VIEW : DESKTOP_VIEW;
    view.userAz -= dx * 0.00135;
    view.userElev -= dy * 0.00135;
    // Keep the stored user deltas within the reachable span.
    const azLo = cfg.azMin - view.baseAz;
    const azHi = cfg.azMax - view.baseAz;
    const elLo = cfg.elevMin - view.baseElev;
    const elHi = cfg.elevMax - view.baseElev;
    view.userAz = clamp(view.userAz, azLo, azHi);
    view.userElev = clamp(view.userElev, elLo, elHi);
  }
});

function releasePointer(e) {
  if (!activePointers.has(e.pointerId)) return;
  activePointers.delete(e.pointerId);
  pinch = null;
  if (activePointers.size === 1) {
    const [id, p] = [...activePointers.entries()][0];
    drag = { id, x: p.x, y: p.y };
  } else {
    drag = null;
  }
}

canvas.addEventListener('pointerup', releasePointer);
canvas.addEventListener('pointercancel', releasePointer);
canvas.addEventListener('lostpointercapture', releasePointer);

canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  view.zoom = clamp(view.zoom * Math.exp(-e.deltaY * 0.001), 0.7, 1.42);
}, { passive: false });

canvas.addEventListener('dblclick', (e) => {
  e.preventDefault();
  resetView();
});

canvas.addEventListener('contextmenu', (e) => e.preventDefault());

/* ------------------------------ UI events -------------------------------- */

for (const btn of themeButtons) {
  btn.addEventListener('click', () => setTheme(btn.dataset.theme));
}

if (immerseBtn) {
  immerseBtn.addEventListener('click', () => {
    const on = !document.body.classList.contains('is-immersed');
    setImmerse(on);
  });
}

if (exitChip) {
  exitChip.addEventListener('click', () => setImmerse(false));
}

if (resetBtn) {
  resetBtn.addEventListener('click', resetView);
}

window.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const key = e.key.toLowerCase();

  if (key === 'escape') {
    if (document.body.classList.contains('is-immersed')) {
      e.preventDefault();
      setImmerse(false);
    }
    return;
  }
  if (key === 't') {
    e.preventDefault();
    const idx = THEME_ORDER.indexOf(activeTheme);
    setTheme(THEME_ORDER[(idx + 1) % THEME_ORDER.length]);
    return;
  }
  if (key === 'r') {
    e.preventDefault();
    resetView();
    return;
  }
  if (key === 'b') {
    e.preventDefault();
    setImmerse(!document.body.classList.contains('is-immersed'));
    return;
  }
  if (key === '1' || key === '2' || key === '3') {
    e.preventDefault();
    setTheme(THEME_ORDER[Number(key) - 1]);
  }
});

window.addEventListener('resize', onResize);
window.addEventListener('orientationchange', () => setTimeout(onResize, 120));

/* --------------------------- dust animation ------------------------------ */

function animateDust(t) {
  if (!dustGeometry) return;
  const attr = dustGeometry.getAttribute('position');
  for (let i = 0; i < dustPhases.length; i++) {
    const phase = dustPhases[i];
    dustPositions[i * 3] = dustBase[i * 3] + 0.9 * Math.sin(t * 0.21 + phase);
    dustPositions[i * 3 + 1] = dustBase[i * 3 + 1] + 0.7 * Math.sin(t * 0.16 + phase * 1.4);
    dustPositions[i * 3 + 2] = dustBase[i * 3 + 2] + 0.8 * Math.cos(t * 0.18 + phase * 0.6);
  }
  attr.array.set(dustPositions);
  attr.needsUpdate = true;
}

/* ------------------------------- frame loop ------------------------------ */

function frame() {
  const now = performance.now();
  const dt = Math.min(0.05, (now - lastFrameTime) / 1000);
  lastFrameTime = now;
  const elapsed = (now - bootTime) / 1000;

  // Cross-fade the entire atmosphere between time-of-day palettes.
  if (blendProgress < 1) {
    const k = clamp01((now - blendStart) / blendDuration);
    const eased = smoothstep01(k);
    lerpState(currentState, fromState, toState, eased);
    blendProgress = k;
    applyState(currentState);
  }

  // Gentle idle drift; user interaction adds on top.
  const cfg = view.portrait ? PORTRAIT_VIEW : DESKTOP_VIEW;
  const driftAz = motionAllowed
    ? 0.022 * Math.sin(elapsed * 0.17) + 0.007 * Math.sin(elapsed * 0.06 + 1.2)
    : 0;
  const driftElev = motionAllowed
    ? 0.007 * Math.sin(elapsed * 0.23 + 1.7)
    : 0;

  const az = clamp(view.baseAz + view.userAz + driftAz, cfg.azMin, cfg.azMax);
  const elev = clamp(view.baseElev + view.userElev + driftElev, cfg.elevMin, cfg.elevMax);
  const radius = view.baseR * clamp(view.zoom, 0.7, 1.42);

  const cosE = Math.cos(elev);
  const sinE = Math.sin(elev);
  camera.position.set(
    view.target.x + radius * cosE * Math.sin(az),
    view.target.y + radius * sinE,
    view.target.z - radius * cosE * Math.cos(az)
  );
  camera.lookAt(view.target);

  // The dome is centred on the camera so the horizon follows the lens.
  if (sky) sky.position.copy(camera.position);

  const animTime = motionAllowed ? elapsed : 0;
  if (skyUniforms) skyUniforms.uTime.value = animTime;
  if (waterUniforms) waterUniforms.uTime.value = animTime;
  if (motionAllowed) animateDust(elapsed);

  renderer.render(scene, camera);

  if (!ready) {
    readyFrames += 1;
    if (readyFrames >= 2) {
      ready = true;
      document.body.classList.add('is-ready');
      window.__GUGONG_READY__ = true;
    }
  }
}

/* -------------------------------- bootstrap ------------------------------ */

function boot() {
  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: false,
      stencil: false,
      powerPreference: 'high-performance',
    });
  } catch (err) {
    if (fallback) fallback.hidden = false;
    fail('当前浏览器未能创建 WebGL 上下文，三维场景不可用。');
    return;
  }

  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  // Optional URL parameters let the scene be embedded directly as a backdrop:
  //   ?bg=1            start in pure-background ("静幕") mode
  //   ?bare=1          pure background with no exit chip at all
  //   ?theme=night     start in dawn / dusk / night
  const query = new URLSearchParams(window.location.search);
  const requestedTheme = query.get('theme');
  const initialTheme = THEME_ORDER.includes(requestedTheme) ? requestedTheme : START_THEME;
  const startImmersed = query.get('bg') === '1' || query.get('immerse') === '1';
  const startBare = query.get('bare') === '1';

  scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xc58e70, 0.0039);

  camera = new THREE.PerspectiveCamera(40, 1, 0.2, 1200);
  camera.position.set(14, 18, -98);
  camera.lookAt(0, 7, 8);

  palace = buildPalace();
  scene.add(palace.root);

  buildLights();
  buildEnvironment(palace);

  onResize();

  currentState = buildState(initialTheme);
  fromState = cloneState(currentState);
  toState = cloneState(currentState);
  applyState(currentState);

  bootTime = performance.now();
  lastFrameTime = bootTime;
  activeTheme = initialTheme;
  updateThemeUI(initialTheme);
  if (startImmersed || startBare) setImmerse(true);
  if (startBare) document.body.classList.add('is-bare');

  // Expose a tiny control surface for debugging, reuse and automated captures.
  window.__GUGONG__ = {
    setTheme: (name) => setTheme(name, { immediate: true }),
    resetView,
    immerse: setImmerse,
    camera,
    view,
    renderer,
    scene,
    get info() {
      return {
        theme: activeTheme,
        immersed: document.body.classList.contains('is-immersed'),
        ready,
        calls: renderer.info.render.calls,
        triangles: renderer.info.render.triangles,
        size: [renderer.domElement.width, renderer.domElement.height],
      };
    },
  };

  renderer.setAnimationLoop(frame);
}

try {
  boot();
} catch (err) {
  console.error('[GUGONG] boot failed', err);
  if (fallback && err && /webgl/i.test(String(err.message || err))) {
    fallback.hidden = false;
  }
  fail('三维宫阙初始化失败：' + (err && err.message ? err.message : String(err)));
}
