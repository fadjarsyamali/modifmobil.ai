import * as THREE from 'three';
import { OrbitControls, RoomEnvironment } from 'three';
import { Car, FINISHES, WHEEL_STYLES } from './car.js';
import { MODELS, DEFAULT_MODEL } from './models.js';
import { makeZip } from './zip.js';

// ================= konfigurasi =================
// kondisi standar pabrik untuk model tertentu (dipakai untuk BEFORE & reset)
const stockOf = (car) => ({ car, ...structuredClone(MODELS[car].stock), decals: [] });

const PAINTS = [
  ['Putih Mutiara', '#EDEDEA'], ['Hitam', '#0B0B0D'], ['Abu Nardo', '#8E9295'], ['Silver', '#B8BCC2'],
  ['Merah', '#B3121B'], ['Nitro Orange', '#FF4D00'], ['Kuning', '#F2C200'], ['Hijau Lime', '#8BC34A'],
  ['Biru Laut', '#1B4FA8'], ['Biru Muda', '#7FB8D8'], ['Ungu', '#5B2C83'], ['Hijau Army', '#4B5A3A'],
];
const RIM_COLORS = [['Silver', '#C9CCD1'], ['Gunmetal', '#4A4D52'], ['Hitam', '#141416'], ['Bronze', '#B08A3E'], ['Putih', '#EDEDED'], ['Nitro', '#FF4D00']];
const CALIPERS = [['Hitam', '#2A2A2A'], ['Merah', '#C8102E'], ['Kuning', '#F2C200'], ['Oranye', '#FF4D00'], ['Biru', '#1E5BD6'], ['Lime', '#E8FF3A']];
const STANCE_PRESETS = {
  stock: { height: 0, camber: 0, track: 0 },
  lowered: { height: -5, camber: 1.5, track: 1.5 },
  stance: { height: -9, camber: 6, track: 4 },
  lifted: { height: 8, camber: 0, track: 3 },
};
const ANGLES = [
  ['depan', 'Depan', [1, 0, 0], 1.3, 2.6],
  ['depan_samping', 'Depan samping', [0.78, 0, 0.62], 2.2, 1.6],
  ['samping', 'Samping', [0, 0, 1], 2.45, 0.9],
  ['belakang', 'Belakang', [-1, 0, 0], 1.3, 2.6],
  ['belakang_samping', 'Belakang samping', [-0.78, 0, 0.62], 2.2, 1.6],
];
const STORE_KEY = 'garasi-modifmobil-v2';

let state = loadState();
let showBefore = false;
let selectedId = null;
let placing = null;       // decal yang menunggu ditempel (baru) atau { moveId }

// ================= three.js =================
const canvas = document.getElementById('c');
const stage = canvas.parentElement;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.9;
scene.fog = new THREE.Fog(0x0e0e10, 14, 34);

const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100);
const controls = new OrbitControls(camera, canvas);
controls.target.set(0, MODELS[state.car].frame.targetY, 0);
controls.enableDamping = true;
controls.enablePan = false;
controls.minDistance = 3.2;
controls.maxDistance = 14;
controls.maxPolarAngle = THREE.MathUtils.degToRad(86);
controls.autoRotateSpeed = 1.2;

const key = new THREE.DirectionalLight(0xffffff, 2.2);
key.position.set(4, 8, 3);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 1, far: 20 });
key.shadow.bias = -0.0004;
key.shadow.normalBias = 0.02;
scene.add(key, new THREE.HemisphereLight(0xffffff, 0x222226, 0.5));

const groundMat = new THREE.MeshStandardMaterial({ color: 0x151518, roughness: 0.85 });
const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), groundMat);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// bayangan lembut di bawah mobil
const blob = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(128, 128, 10, 128, 128, 128);
  grad.addColorStop(0, 'rgba(0,0,0,0.75)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = grad; g.fillRect(0, 0, 256, 256);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 2.8),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.position.y = 0.003;
  return m;
})();
scene.add(blob);

try { await document.fonts.load('100px Bebas'); } catch { /* lanjut dengan font cadangan */ }
const car = new Car(state.car);
scene.add(car.root);

function setBackground(mode) {
  const dark = mode !== 'light';
  const bg = new THREE.Color(dark ? 0x0e0e10 : 0xdcdde1);
  scene.background = bg;
  scene.fog.color.copy(bg);
  groundMat.color.set(dark ? 0x141417 : 0xcbccd0);
  scene.environmentIntensity = dark ? 0.9 : 1.1;
}

// ================= kamera =================
function anglePose(name, aspect, zoom = 1) {
  const a = ANGLES.find((x) => x[0] === name);
  const [, , dir, halfW, halfDepth] = a;
  const tanV = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
  const tanH = tanV * aspect;
  const { targetY, halfH } = MODELS[state.car].frame;
  const d = (Math.max(halfW / tanH, halfH / tanV) * 1.1 + halfDepth) * zoom;
  const v = new THREE.Vector3(...dir).normalize();
  v.y = 0.14; v.normalize();
  const target = new THREE.Vector3(0, targetY, 0);
  return { pos: v.multiplyScalar(d).add(target), target };
}

let tween = null;
function flyTo(name) {
  const { pos, target } = anglePose(name, camera.aspect);
  tween = { t0: performance.now(), from: camera.position.clone(), fromT: controls.target.clone(), pos, target };
}

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);
resize();
camera.position.copy(anglePose('depan_samping', camera.aspect).pos);

renderer.setAnimationLoop(() => {
  if (tween) {
    const k = Math.min(1, (performance.now() - tween.t0) / 700);
    const e = 1 - Math.pow(1 - k, 3);
    camera.position.lerpVectors(tween.from, tween.pos, e);
    controls.target.lerpVectors(tween.fromT, tween.target, e);
    if (k >= 1) tween = null;
  }
  controls.update();
  renderer.render(scene, camera);
});

// ================= state =================
function loadState() {
  const fromHash = location.hash.startsWith('#b=') && decodeBuild(location.hash.slice(3));
  if (fromHash) return normalize(fromHash);
  try {
    const saved = JSON.parse(localStorage.getItem(STORE_KEY));
    if (saved) return normalize(saved);
  } catch { /* abaikan */ }
  return { ...stockOf(DEFAULT_MODEL), bg: 'dark' };
}

function normalize(s) {
  const car = s.car in MODELS ? s.car : DEFAULT_MODEL;
  const base = stockOf(car);
  return {
    ...base, ...s, car,
    paint: { ...base.paint, ...s.paint },
    wheel: { ...base.wheel, ...s.wheel },
    stance: { ...base.stance, ...s.stance },
    decals: Array.isArray(s.decals) ? s.decals : [],
    bg: s.bg || 'dark',
  };
}

function save() {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); }
  catch { toast('Penyimpanan browser penuh — gambar decal terlalu besar'); }
}

function encodeBuild(s) {
  const bytes = new TextEncoder().encode(JSON.stringify(s));
  let bin = '';
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
function decodeBuild(str) {
  try {
    const bin = atob(str.replace(/-/g, '+').replace(/_/g, '/'));
    return JSON.parse(new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0))));
  } catch { return null; }
}

function update({ persist = true } = {}) {
  const p = car.apply(showBefore ? stockOf(state.car) : state);
  setBackground(state.bg);
  if (persist) save();
  syncUI();
  return p;
}

// ================= UI =================
const $ = (id) => document.getElementById(id);
const badge = $('state-badge');

function toast(msg, ms = 2600) {
  const t = $('toast');
  t.textContent = msg; t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { t.hidden = true; }, ms);
}

function swatches(el, list, onPick) {
  el.innerHTML = '';
  for (const [name, hex] of list) {
    const b = document.createElement('button');
    b.className = 'swatch'; b.title = name; b.style.background = hex; b.dataset.v = hex;
    b.onclick = () => onPick(hex);
    el.appendChild(b);
  }
}
function segButtons(el, entries, onPick) {
  if (entries) el.innerHTML = entries.map(([v, l]) => `<button data-v="${v}">${l}</button>`).join('');
  el.querySelectorAll('button').forEach((b) => { b.onclick = () => onPick(b.dataset.v); });
}
function markActive(el, v) {
  el.querySelectorAll('[data-v]').forEach((b) => b.classList.toggle('active', b.dataset.v.toLowerCase() === String(v).toLowerCase()));
}
function bindRange(id, get, set, fmt) {
  const input = $(id), out = $(id + '-out');
  input.oninput = () => { set(parseFloat(input.value)); update(); };
  return () => { input.value = get(); if (out) out.textContent = fmt(get()); };
}

function wheelIcon(style) {
  const c = 26, R = 22, r = 15;
  let inner = '';
  const spokes = (n, w, skew = 0, r0 = 4, r1 = r) => {
    let s = '';
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const x0 = c + Math.sin(a - skew) * r0, y0 = c - Math.cos(a - skew) * r0;
      const x1 = c + Math.sin(a + skew) * r1, y1 = c - Math.cos(a + skew) * r1;
      s += `<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" stroke="#d6d8dc" stroke-width="${w}" stroke-linecap="round"/>`;
    }
    return s;
  };
  if (style === 'stock') inner = `<circle cx="${c}" cy="${c}" r="${r}" fill="#a9acb1"/>` + spokes(8, 2, 0, 7, 12).replaceAll('#d6d8dc', '#333');
  if (style === 'oem') inner = `<circle cx="${c}" cy="${c}" r="${r}" fill="#1d1e21"/>` + spokes(5, 1.8, 0.13) + spokes(5, 1.8, -0.13);
  if (style === 'five') inner = spokes(5, 3.4);
  if (style === 'split') inner = spokes(6, 1.4, 0.1) + spokes(6, 1.4, -0.1);
  if (style === 'mesh') inner = spokes(10, 1, 0.35) + spokes(10, 1, -0.35);
  if (style === 'dish') inner = `<circle cx="${c}" cy="${c}" r="${r - 1}" fill="none" stroke="#d6d8dc" stroke-width="3"/>` + spokes(8, 1.5, 0, 3, 10);
  if (style === 'fan') inner = `<circle cx="${c}" cy="${c}" r="${r}" fill="#2a2b2e"/>` + spokes(14, 1.3, 0.5);
  return `<svg viewBox="0 0 52 52"><circle cx="${c}" cy="${c}" r="${R}" fill="#151517"/><circle cx="${c}" cy="${c}" r="${r + 1}" fill="#2a2b2e" stroke="#d6d8dc"/>${inner}<circle cx="${c}" cy="${c}" r="3.5" fill="#d6d8dc"/></svg>`;
}

// tab
document.querySelectorAll('.tab').forEach((t) => {
  t.onclick = () => {
    document.querySelectorAll('.tab').forEach((x) => x.classList.toggle('active', x === t));
    document.querySelectorAll('.tabpane').forEach((p) => p.classList.toggle('active', p.id === 'tab-' + t.dataset.tab));
  };
});

// --- mobil ---
$('car-model').innerHTML = Object.entries(MODELS).map(([k, m]) => `<button data-v="${k}"><b>${m.label}</b><span>${m.note}</span></button>`).join('');
$('car-model').querySelectorAll('button').forEach((b) => {
  b.onclick = () => {
    const key = b.dataset.v;
    if (key === state.car) return;
    const modified = JSON.stringify({ ...state, bg: 0 }) !== JSON.stringify({ ...stockOf(state.car), bg: 0 });
    if (modified && !confirm(`Ganti ke ${MODELS[key].label}? Modif & decal mobil sekarang akan diganti dengan kondisi standar.`)) return;
    state.decals.forEach((d) => car.forgetDecal(d.id));
    state = { ...stockOf(key), bg: state.bg };
    selectedId = null;
    cancelPlacing();
    update();
    flyTo('depan_samping');
  };
});

// --- cat ---
swatches($('paint-swatches'), PAINTS, (hex) => { state.paint.color = hex; update(); });
$('paint-color').oninput = (e) => { state.paint.color = e.target.value.toUpperCase(); update(); };
segButtons($('paint-finish'), Object.entries(FINISHES).map(([k, f]) => [k, f.label]), (v) => { state.paint.finish = v; update(); });
segButtons($('roof-mode'), null, (v) => { state.roof = v; update(); });
const syncTint = bindRange('tint', () => state.tint, (v) => { state.tint = v; }, (v) => `${Math.round(v * 100)}%`);

// --- velg ---
$('wheel-style').innerHTML = Object.entries(WHEEL_STYLES).map(([k, l]) => `<button data-v="${k}">${wheelIcon(k)}<span>${l}</span></button>`).join('');
$('wheel-style').querySelectorAll('button').forEach((b) => { b.onclick = () => { state.wheel.style = b.dataset.v; update(); }; });
const syncSize = bindRange('wheel-size', () => state.wheel.size, (v) => { state.wheel.size = v; }, (v) => `${v}"`);
const syncWidth = bindRange('wheel-width', () => state.wheel.width, (v) => { state.wheel.width = v; }, (v) => `${v}J`);
swatches($('wheel-swatches'), RIM_COLORS, (hex) => { state.wheel.color = hex; update(); });
$('wheel-color').oninput = (e) => { state.wheel.color = e.target.value.toUpperCase(); update(); };
swatches($('caliper-swatches'), CALIPERS, (hex) => { state.wheel.caliper = hex; update(); });

// --- suspensi ---
segButtons($('stance-preset'), null, (v) => { state.stance = { ...STANCE_PRESETS[v] }; update(); });
const syncHeight = bindRange('ride-height', () => state.stance.height, (v) => { state.stance.height = v; }, (v) => `${v > 0 ? '+' : ''}${v} cm`);
const syncCamber = bindRange('camber', () => state.stance.camber, (v) => { state.stance.camber = v; }, (v) => `-${v}°`);
const syncTrack = bindRange('track', () => state.stance.track, (v) => { state.stance.track = v; }, (v) => `+${v} cm`);

// --- foto ---
segButtons($('angles'), ANGLES.map((a) => [a[0], a[1]]), (v) => { controls.autoRotate = false; $('auto-rotate').checked = false; flyTo(v); });
$('auto-rotate').onchange = (e) => { controls.autoRotate = e.target.checked; };
segButtons($('scene-bg'), null, (v) => { state.bg = v; update(); });

// --- atas ---
const compareBtn = $('btn-compare');
function setBefore(on) {
  if (showBefore === on) return;
  showBefore = on;
  if (on) cancelPlacing();
  update({ persist: false });
}
compareBtn.onclick = () => setBefore(!showBefore);
addEventListener('keydown', (e) => { if (e.key.toLowerCase() === 'b' && !e.repeat && !isTyping(e)) setBefore(true); });
addEventListener('keyup', (e) => { if (e.key.toLowerCase() === 'b' && !isTyping(e)) setBefore(false); });
const isTyping = (e) => ['INPUT', 'TEXTAREA'].includes(e.target.tagName) && e.target.type === 'text';

$('btn-reset').onclick = () => {
  if (!confirm('Kembalikan mobil ke kondisi standar? Semua modif dan decal akan dihapus.')) return;
  state.decals.forEach((d) => car.forgetDecal(d.id));
  state = { ...stockOf(state.car), bg: state.bg };
  selectedId = null;
  update();
};
$('btn-share').onclick = async () => {
  const shareable = { ...state, decals: state.decals.filter((d) => d.kind !== 'image') };
  const url = `${location.origin}${location.pathname}#b=${encodeBuild(shareable)}`;
  history.replaceState(null, '', url);
  try { await navigator.clipboard.writeText(url); toast(state.decals.length !== shareable.decals.length ? 'Link disalin (decal gambar upload tidak ikut)' : 'Link build disalin'); }
  catch { toast('Link ada di address bar — salin dari sana'); }
};

function syncUI() {
  badge.textContent = showBefore ? 'BEFORE' : 'AFTER';
  badge.classList.toggle('before', showBefore);
  compareBtn.classList.toggle('on', showBefore);
  compareBtn.textContent = showBefore ? 'AFTER' : 'BEFORE';
  markActive($('car-model'), state.car);
  markActive($('paint-swatches'), state.paint.color);
  $('paint-color').value = state.paint.color.toLowerCase();
  markActive($('paint-finish'), state.paint.finish);
  markActive($('roof-mode'), state.roof);
  markActive($('wheel-style'), state.wheel.style);
  markActive($('wheel-swatches'), state.wheel.color);
  $('wheel-color').value = state.wheel.color.toLowerCase();
  markActive($('caliper-swatches'), state.wheel.caliper);
  const preset = Object.entries(STANCE_PRESETS).find(([, p]) => JSON.stringify(p) === JSON.stringify(state.stance));
  markActive($('stance-preset'), preset ? preset[0] : '');
  markActive($('scene-bg'), state.bg);
  [syncTint, syncSize, syncWidth, syncHeight, syncCamber, syncTrack].forEach((f) => f());
  syncDecalUI();
}

// ================= decal =================
const DEFAULT_SIZE = { number: 0.42, logo: 1.1, text: 1.0, image: 0.6, stripe: 0.5 };
const uid = () => Math.random().toString(36).slice(2, 9);
let textKind = 'text';

document.querySelectorAll('[data-add]').forEach((b) => {
  b.onclick = () => {
    const kind = b.dataset.add;
    if (showBefore) setBefore(false);
    if (kind === 'stripe') {
      const { y, depth } = MODELS[state.car].stripe;
      addDecal({ id: uid(), kind, color: '#FFFFFF', pos: [0, y, 0], normal: [0, 1, 0], depth, rot: 0, size: DEFAULT_SIZE.stripe, mirror: false });
      toast('Racing stripe dipasang di tengah kap–atap–bagasi');
    } else if (kind === 'text' || kind === 'number') {
      textKind = kind;
      $('decal-text').value = kind === 'number' ? '27' : 'STANCE NATION';
      $('decal-text').maxLength = kind === 'number' ? 3 : 24;
      $('decal-text-color').parentElement.hidden = kind === 'number';
      $('decal-text-form').hidden = false;
      $('decal-text').focus();
    } else if (kind === 'logo') {
      startPlacing({ id: uid(), kind, color: '#FFFFFF', rot: 0, size: DEFAULT_SIZE.logo });
    }
  };
});
$('decal-text-go').onclick = () => {
  const text = $('decal-text').value.trim();
  if (!text) return toast('Isi teksnya dulu');
  $('decal-text-form').hidden = true;
  startPlacing({ id: uid(), kind: textKind, text, color: $('decal-text-color').value, rot: 0, size: DEFAULT_SIZE[textKind] });
};
$('decal-upload').onchange = (e) => {
  const file = e.target.files[0];
  e.target.value = '';
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => startPlacing({ id: uid(), kind: 'image', src: reader.result, rot: 0, size: DEFAULT_SIZE.image });
  reader.readAsDataURL(file);
};

function startPlacing(p) {
  placing = p;
  canvas.classList.add('placing');
  $('place-hint').hidden = false;
  controls.autoRotate = false; $('auto-rotate').checked = false;
}
function cancelPlacing() {
  placing = null;
  canvas.classList.remove('placing');
  $('place-hint').hidden = true;
}
$('place-cancel').onclick = (e) => { e.preventDefault(); cancelPlacing(); };
addEventListener('keydown', (e) => { if (e.key === 'Escape') cancelPlacing(); });

function addDecal(d) {
  state.decals.push(d);
  selectedId = d.id;
  update();
}
const selected = () => state.decals.find((d) => d.id === selectedId);

// klik di kanvas (bedakan dari drag untuk memutar kamera)
const ray = new THREE.Raycaster();
let downAt = null;
canvas.addEventListener('pointerdown', (e) => { downAt = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', (e) => {
  if (!downAt || Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) > 6) return;
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  if (placing) {
    const hit = ray.intersectObjects(car.paintTargets, false)[0];
    if (!hit) return toast('Klik tepat di bodi mobil');
    const local = car.body.worldToLocal(hit.point.clone());
    const n = hit.face.normal.clone().normalize();
    const pos = [local.x, local.y, local.z].map((v) => +v.toFixed(4));
    const normal = [n.x, n.y, n.z].map((v) => +v.toFixed(4));
    if (placing.moveId) {
      Object.assign(state.decals.find((d) => d.id === placing.moveId), { pos, normal });
      cancelPlacing();
      update();
    } else {
      const d = { ...placing, pos, normal, mirror: placing.kind !== 'image' && Math.abs(n.z) > 0.7 };
      cancelPlacing();
      addDecal(d);
      if (d.mirror) toast('Decal juga dicerminkan ke sisi lain — matikan di "Cerminkan"');
    }
    return;
  }
  const hit = ray.intersectObjects(car.decalGroup.children, false)[0];
  if (hit) {
    selectedId = hit.object.userData.decalId;
    document.querySelector('.tab[data-tab="decal"]').click();
    syncDecalUI();
  }
});

const syncDecalSize = bindRange('decal-size', () => selected()?.size ?? 0.5, (v) => { selected().size = v; }, (v) => `${Math.round(v * 100)} cm`);
const syncDecalRot = bindRange('decal-rot', () => selected()?.rot ?? 0, (v) => { selected().rot = v; }, (v) => `${v}°`);
$('decal-mirror').onchange = (e) => { selected().mirror = e.target.checked; update(); };
$('decal-delete').onclick = () => {
  const d = selected();
  state.decals = state.decals.filter((x) => x !== d);
  car.forgetDecal(d.id);
  selectedId = null;
  update();
};
$('decal-move').onclick = () => startPlacing({ moveId: selectedId });

const LABELS = { stripe: 'Racing stripe', number: 'Nomor', logo: 'Logo modifmobil.ai', text: 'Teks', image: 'Gambar' };
async function syncDecalUI() {
  const list = $('decal-list');
  if (!selected()) selectedId = null;
  $('decal-edit').hidden = !selectedId;
  if (selectedId) {
    syncDecalSize(); syncDecalRot();
    $('decal-mirror').checked = !!selected().mirror;
    $('decal-mirror').parentElement.hidden = selected().kind === 'stripe';
    $('decal-move').hidden = selected().kind === 'stripe';
  }
  const sig = JSON.stringify([state.decals.map((d) => d.id), selectedId]);
  if (list.dataset.sig === sig) return;
  list.dataset.sig = sig;
  if (!state.decals.length) { list.innerHTML = '<li class="empty">Belum ada decal.</li>'; return; }
  list.innerHTML = '';
  for (const d of state.decals) {
    const li = document.createElement('li');
    li.classList.toggle('active', d.id === selectedId);
    const img = document.createElement('img');
    car.decalAsset(d).then((a) => { img.src = a.thumb.toDataURL(); });
    li.append(img, `${LABELS[d.kind]}${d.text ? ` "${d.text}"` : ''}`);
    li.onclick = () => { selectedId = d.id; syncDecalUI(); };
    list.appendChild(li);
  }
}

// ================= foto & ekspor =================
async function renderShot(w, h, angle) {
  const prev = { pr: renderer.getPixelRatio(), size: renderer.getSize(new THREE.Vector2()),
    pos: camera.position.clone(), target: controls.target.clone(), aspect: camera.aspect };
  renderer.setPixelRatio(1);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  if (angle) {
    const pose = anglePose(angle, w / h, 0.92);   // foto ekspor: mobil lebih memenuhi bingkai 4:5
    camera.position.copy(pose.pos);
    camera.lookAt(pose.target);
  }
  renderer.render(scene, camera);
  const type = angle ? 'image/jpeg' : 'image/png';
  const blob = await new Promise((res) => canvas.toBlob(res, type, 0.92));
  renderer.setPixelRatio(prev.pr);
  renderer.setSize(prev.size.x, prev.size.y, false);
  camera.aspect = prev.aspect;
  camera.updateProjectionMatrix();
  camera.position.copy(prev.pos);
  controls.target.copy(prev.target);
  camera.lookAt(prev.target);
  return blob;
}

function download(blob, name) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

$('shot-one').onclick = async () => {
  const blob = await renderShot(stage.clientWidth * 2, stage.clientHeight * 2);
  download(blob, `garasi-${showBefore ? 'before' : 'after'}.png`);
};

$('shot-pack').onclick = async (e) => {
  const btn = e.currentTarget;
  btn.disabled = true;
  cancelPlacing();
  const wasBefore = showBefore;
  const files = [];
  try {
    for (const phase of ['before', 'after']) {
      btn.textContent = `Merender ${phase.toUpperCase()}…`;
      await car.apply(phase === 'before' ? stockOf(state.car) : state);
      for (const [angle] of ANGLES) {
        const blob = await renderShot(1080, 1350, angle);
        files.push({ name: `${phase}_${angle}.jpg`, data: new Uint8Array(await blob.arrayBuffer()) });
      }
    }
    download(makeZip(files), 'garasi-build.zip');
    toast('Zip 10 foto siap — ekstrak lalu import ke toolkit carousel');
  } finally {
    showBefore = wasBefore;
    await update({ persist: false });
    btn.disabled = false;
    btn.textContent = 'Ekspor before/after 5 sisi (.zip)';
  }
};

// ================= mulai =================
update();
window.__garasi = { state: () => state, car, renderShot };  // untuk debug/tes otomatis
