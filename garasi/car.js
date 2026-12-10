// Mobil prototipe yang dibangun dari bentuk dasar (tanpa file model).
// Sumbu: +x = depan mobil, +y = atas, +z = sisi kanan. Satuan meter.
import * as THREE from 'three';
import { DecalGeometry, toCreasedNormals } from 'three';
import { MODELS, DEFAULT_MODEL } from './models.js';

export const FINISHES = {
  gloss:    { label: 'Glossy',  metalness: 0.0,  roughness: 0.22, clearcoat: 1.0, clearcoatRoughness: 0.03 },
  metallic: { label: 'Metalik', metalness: 0.75, roughness: 0.32, clearcoat: 1.0, clearcoatRoughness: 0.04 },
  pearl:    { label: 'Pearl',   metalness: 0.35, roughness: 0.28, clearcoat: 1.0, clearcoatRoughness: 0.03, iridescence: 1.0 },
  satin:    { label: 'Satin',   metalness: 0.45, roughness: 0.48, clearcoat: 0.25, clearcoatRoughness: 0.45 },
  matte:    { label: 'Doff',    metalness: 0.15, roughness: 0.78, clearcoat: 0.0, clearcoatRoughness: 1.0 },
  chrome:   { label: 'Chrome',  metalness: 1.0,  roughness: 0.06, clearcoat: 1.0, clearcoatRoughness: 0.02 },
};

export const WHEEL_STYLES = {
  stock: 'Dop kaleng',
  oem: 'Alloy standar',
  five: 'Lima palang',
  split: 'Split 6',
  mesh: 'Mesh',
  dish: 'Deep dish',
  fan: 'Turbofan',
};

// ---------- util ----------
function extrude(shape, width, bevel = {}) {
  const t = bevel.thickness ?? 0.08;
  const size = bevel.size ?? 0.05;
  const g = new THREE.ExtrudeGeometry(shape, {
    depth: width - 2 * t, curveSegments: bevel.curve ?? 28,
    bevelEnabled: true, bevelThickness: t, bevelSize: size, bevelOffset: -size, bevelSegments: bevel.segments ?? 6,
  });
  g.translate(0, 0, -(width - 2 * t) / 2);
  const half = width / 2;
  const p = g.attributes.position;
  const D = bevel.deform || (() => 1);
  // tandai titik di permukaan samping (cap) sebelum dideformasi
  const cap = new Int8Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const z = p.getZ(i);
    cap[i] = Math.abs(z) > half - 1e-4 ? Math.sign(z) : 0;
    p.setZ(i, z * D(p.getX(i), p.getY(i)));
  }
  const out = toCreasedNormals(g, THREE.MathUtils.degToRad(bevel.crease ?? 35));
  // segitiga di permukaan samping sangat besar: normal dibuat datar agar pantulan cat
  // mulus (tanpa garis diagonal); lengkungan tetap terlihat di bevel & siluet
  const n = out.attributes.normal;
  for (let i = 0; i < p.count; i += 3) {
    const sgn = cap[i];
    if (!sgn || cap[i + 1] !== sgn || cap[i + 2] !== sgn) continue;
    for (let k = 0; k < 3; k++) n.setXYZ(i + k, 0, 0, sgn);
  }
  return out;
}

function canvasTexture(w, h, draw, repeat) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat, repeat); }
  return t;
}

function carbonTexture() {
  return canvasTexture(64, 64, (g, w, h) => {
    g.fillStyle = '#121214'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) {
      const horiz = (x + y) % 2 === 0;
      const grad = horiz ? g.createLinearGradient(0, y * 16, 0, y * 16 + 16) : g.createLinearGradient(x * 16, 0, x * 16 + 16, 0);
      grad.addColorStop(0, '#1b1b1f'); grad.addColorStop(0.5, '#3a3a42'); grad.addColorStop(1, '#1b1b1f');
      g.fillStyle = grad; g.fillRect(x * 16 + 1, y * 16 + 1, 14, 14);
    }
  }, 6);
}

function plateTexture(text) {
  return canvasTexture(512, 128, (g, w, h) => {
    g.fillStyle = '#0c0c0c'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#d8d8d8'; g.lineWidth = 8; g.strokeRect(8, 8, w - 16, h - 16);
    g.fillStyle = '#f1f1f1'; g.font = '84px Bebas, Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(text, w / 2, h / 2 + 4);
  });
}

// ---------- velg ----------
const rimDims = (inch, widthIn) => ({
  rimR: inch * 0.0254 / 2,
  R: 0.3 + (inch - 14) * 0.006,
  w: widthIn * 0.0254 + 0.03,
});

function radial(group, n, make, phase = 0) {
  for (let i = 0; i < n; i++) {
    const pivot = new THREE.Group();
    pivot.rotation.z = phase + (i / n) * Math.PI * 2;
    pivot.add(make(i));
    group.add(pivot);
  }
}

function spoke(mat, width, r0, r1, thick, z, skew = 0) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(width, r1 - r0, thick), mat);
  m.position.set(0, (r0 + r1) / 2, z);
  m.rotation.z = skew;
  m.castShadow = true;
  return m;
}

function buildWheel(cfg, mats) {
  const { rimR, R, w } = rimDims(cfg.size, cfg.width);
  const g = new THREE.Group();
  const lipZ = w * 0.46;

  // ban
  const tp = [
    [rimR * 1.02, -w * 0.46], [R - 0.045, -w * 0.5], [R - 0.012, -w * 0.47], [R, -w * 0.4],
    [R, w * 0.4], [R - 0.012, w * 0.47], [R - 0.045, w * 0.5], [rimR * 1.02, w * 0.46],
  ].map(([r, a]) => new THREE.Vector2(r, a));
  const tire = new THREE.Mesh(new THREE.LatheGeometry(tp, 64), mats.rubber);
  tire.rotation.x = Math.PI / 2;
  tire.castShadow = true;
  g.add(tire);

  // tong velg + bibir
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(rimR, rimR, w * 0.9, 48, 1, true), mats.rimInner);
  barrel.rotation.x = Math.PI / 2;
  g.add(barrel);
  const lip = new THREE.Mesh(new THREE.TorusGeometry(rimR, 0.009, 10, 64), mats.rim);
  lip.position.z = lipZ;
  g.add(lip);

  // cakram + kaliper (di belakang jari-jari)
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(rimR * 0.78, rimR * 0.78, 0.024, 40), mats.disc);
  disc.rotation.x = Math.PI / 2;
  disc.position.z = lipZ - 0.11;
  g.add(disc);
  const caliper = new THREE.Mesh(new THREE.BoxGeometry(rimR * 0.34, rimR * 0.5, 0.07), mats.caliper);
  caliper.position.set(-rimR * 0.62, rimR * 0.3, lipZ - 0.1);
  caliper.rotation.z = 0.5;
  g.add(caliper);

  const faceZ = lipZ - 0.03;
  const hubR = rimR * 0.24;
  const addHub = (z) => {
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(hubR, hubR * 1.15, 0.05, 32), mats.rim);
    hub.rotation.x = Math.PI / 2; hub.position.z = z;
    g.add(hub);
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(hubR * 0.45, hubR * 0.45, 0.056, 24), mats.cap);
    cap.rotation.x = Math.PI / 2; cap.position.z = z + 0.004;
    g.add(cap);
    radial(g, 5, () => {
      const nut = new THREE.Mesh(new THREE.CylinderGeometry(0.009, 0.009, 0.06, 8), mats.disc);
      nut.rotation.x = Math.PI / 2; nut.position.set(0, hubR * 0.72, z);
      return nut;
    });
  };
  const s = rimR - hubR;

  switch (cfg.style) {
    case 'stock': {
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(rimR * 0.97, rimR * 0.97, 0.02, 48), mats.hubcap);
      cap.rotation.x = Math.PI / 2; cap.position.z = lipZ - 0.005;
      g.add(cap);
      radial(g, 8, () => spoke(mats.slot, rimR * 0.16, rimR * 0.45, rimR * 0.85, 0.024, lipZ - 0.004));
      const logo = new THREE.Mesh(new THREE.CylinderGeometry(rimR * 0.2, rimR * 0.2, 0.03, 32), mats.disc);
      logo.rotation.x = Math.PI / 2; logo.position.z = lipZ;
      g.add(logo);
      break;
    }
    case 'oem': {
      const face = new THREE.Mesh(new THREE.CircleGeometry(rimR * 0.97, 48), mats.rimInner);
      face.position.z = faceZ - 0.018;
      g.add(face);
      radial(g, 5, () => {
        const p = new THREE.Group();
        p.add(spoke(mats.rim, rimR * 0.12, hubR * 0.9, rimR * 0.99, 0.034, faceZ, 0.12));
        p.add(spoke(mats.rim, rimR * 0.12, hubR * 0.9, rimR * 0.99, 0.034, faceZ, -0.12));
        return p;
      });
      addHub(faceZ);
      break;
    }
    case 'five':
      radial(g, 5, () => spoke(mats.rim, rimR * 0.24, hubR * 0.8, rimR * 0.99, 0.035, faceZ));
      addHub(faceZ);
      break;
    case 'split':
      radial(g, 6, () => {
        const p = new THREE.Group();
        p.add(spoke(mats.rim, rimR * 0.08, hubR, rimR * 0.99, 0.032, faceZ, 0.09));
        p.add(spoke(mats.rim, rimR * 0.08, hubR, rimR * 0.99, 0.032, faceZ, -0.09));
        return p;
      });
      addHub(faceZ);
      break;
    case 'mesh':
      radial(g, 10, () => {
        const p = new THREE.Group();
        p.add(spoke(mats.rim, rimR * 0.055, hubR * 0.9, rimR * 0.99, 0.026, faceZ, 0.32));
        p.add(spoke(mats.rim, rimR * 0.055, hubR * 0.9, rimR * 0.99, 0.026, faceZ - 0.006, -0.32));
        return p;
      });
      addHub(faceZ);
      break;
    case 'dish': {
      const inner = rimR * 0.66;
      const depth = 0.03 + (cfg.width - 6) * 0.012;
      const ring = new THREE.Mesh(new THREE.RingGeometry(inner, rimR, 64), mats.rim);
      ring.position.z = lipZ;
      g.add(ring);
      const wall = new THREE.Mesh(new THREE.CylinderGeometry(inner, inner, depth, 48, 1, true), mats.rimInner);
      wall.rotation.x = Math.PI / 2; wall.position.z = lipZ - depth / 2;
      g.add(wall);
      radial(g, 8, () => spoke(mats.rim, rimR * 0.1, hubR * 0.8, inner, 0.03, lipZ - depth));
      addHub(lipZ - depth);
      break;
    }
    case 'fan': {
      const face = new THREE.Mesh(new THREE.CircleGeometry(rimR * 0.98, 48), mats.rimInner);
      face.position.z = faceZ - 0.02;
      g.add(face);
      radial(g, 14, () => spoke(mats.rim, rimR * 0.035, hubR, rimR * 0.97, 0.045, faceZ, 0.55));
      addHub(faceZ);
      break;
    }
  }
  g.userData.R = R;
  g.userData.w = w;
  return g;
}

// ---------- mobil ----------
export class Car {
  constructor(modelKey = DEFAULT_MODEL) {
    this.root = new THREE.Group();
    this.body = new THREE.Group();          // ikut naik-turun (ketinggian)
    this.wheels = new THREE.Group();
    this.decalGroup = new THREE.Group();
    this.body.add(this.decalGroup);
    this.root.add(this.body, this.wheels);
    this.decalCache = new Map();            // id -> { texture, aspect }
    this._keys = {};

    const env = 1.0;
    this.mats = {
      paint: new THREE.MeshPhysicalMaterial({ color: 0xffffff, envMapIntensity: env, iridescenceIOR: 1.6, iridescenceThicknessMinimum: 250, iridescenceThicknessMaximum: 700 }),
      roofBlack: new THREE.MeshPhysicalMaterial({ color: 0x0a0a0b, metalness: 0.1, roughness: 0.2, clearcoat: 1, clearcoatRoughness: 0.03 }),
      roofCarbon: new THREE.MeshPhysicalMaterial({ map: carbonTexture(), metalness: 0.3, roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.02 }),
      glass: new THREE.MeshPhysicalMaterial({ color: 0x0b0f14, metalness: 0, roughness: 0.04, transparent: true, opacity: 0.6, envMapIntensity: 1.6, clearcoat: 1 }),
      trim: new THREE.MeshPhysicalMaterial({ color: 0x0c0c0e, metalness: 0.2, roughness: 0.45 }),
      glassSolid: new THREE.MeshPhysicalMaterial({ color: 0x080a0d, metalness: 0.3, roughness: 0.05, clearcoat: 1 }),
      lampHousing: new THREE.MeshPhysicalMaterial({ color: 0x8a9099, metalness: 0.9, roughness: 0.12, clearcoat: 1 }),
      interior: new THREE.MeshStandardMaterial({ color: 0x151518, roughness: 0.9 }),
      head: new THREE.MeshPhysicalMaterial({ color: 0xdfe8ff, emissive: 0xcfe0ff, emissiveIntensity: 1.6, roughness: 0.1, clearcoat: 1 }),
      tail: new THREE.MeshPhysicalMaterial({ color: 0x5a0000, emissive: 0xff1a1a, emissiveIntensity: 1.2, roughness: 0.15, clearcoat: 1 }),
      chrome: new THREE.MeshStandardMaterial({ color: 0xdadada, metalness: 1, roughness: 0.12 }),
      // velg
      rubber: new THREE.MeshStandardMaterial({ color: 0x161617, roughness: 0.92 }),
      rim: new THREE.MeshPhysicalMaterial({ color: 0xc9ccd1, metalness: 0.85, roughness: 0.28, clearcoat: 0.6 }),
      rimInner: new THREE.MeshStandardMaterial({ color: 0x2a2b2e, metalness: 0.7, roughness: 0.45, side: THREE.DoubleSide }),
      cap: new THREE.MeshStandardMaterial({ color: 0x111111, metalness: 0.5, roughness: 0.3 }),
      disc: new THREE.MeshStandardMaterial({ color: 0x8d8f93, metalness: 0.9, roughness: 0.35 }),
      caliper: new THREE.MeshPhysicalMaterial({ color: 0x2a2a2a, metalness: 0.2, roughness: 0.35, clearcoat: 1 }),
      hubcap: new THREE.MeshStandardMaterial({ color: 0xb5b8bd, metalness: 0.6, roughness: 0.35 }),
      slot: new THREE.MeshStandardMaterial({ color: 0x1b1c1e, roughness: 0.8 }),
    };
    this.plateMats = {};
    this.setModel(modelKey);
  }

  // ganti model mobil: bangun ulang bodi; roda & decal ikut dibangun ulang di apply() berikutnya
  setModel(key) {
    const model = MODELS[key] || MODELS[DEFAULT_MODEL];
    for (const c of [...this.body.children]) {
      if (c === this.decalGroup) continue;
      this.body.remove(c);
      c.geometry.dispose();
    }
    this.modelKey = key in MODELS ? key : DEFAULT_MODEL;
    this.model = model;
    this._keys = {};
    const m = this.mats;
    const add = (geo, mat, shadow = true) => {
      const mesh = new THREE.Mesh(geo, mat);
      mesh.castShadow = shadow; mesh.receiveShadow = true;
      this.body.add(mesh);
      return mesh;
    };
    this.bodyMesh = add(extrude(model.body.shape(model), model.body.width, { ...model.body.bevel, deform: model.body.deform }), m.paint);
    this.bodyMesh.receiveShadow = false;   // sisi bodi berupa segitiga besar: hindari garis bayangan
    this.glassMesh = add(extrude(model.cabin.shape(), model.cabin.width, { thickness: 0.07, size: 0.02, segments: 5, deform: model.cabin.deform }), m.glass);
    this.glassMesh.renderOrder = 1;
    this.roofMesh = add(extrude(model.roof.shape(), model.roof.width, { thickness: 0.05, size: 0.012, segments: 4, deform: model.roof.deform }), m.paint);
    if (!this.plateMats[model.plate]) this.plateMats[model.plate] = new THREE.MeshStandardMaterial({ map: plateTexture(model.plate), roughness: 0.5 });
    const { mirrors } = model.details(add, m, this.plateMats[model.plate]);
    this.roofParts = mirrors;              // ikut warna atap (spion, spoiler atap)
    this.paintTargets = [this.bodyMesh, this.roofMesh, this.glassMesh];
  }

  // ---- terapkan konfigurasi (hanya bagian yang berubah yang dibangun ulang) ----
  apply(cfg) {
    const m = this.mats;
    if (cfg.car && cfg.car !== this.modelKey) this.setModel(cfg.car);
    const model = this.model;
    // cat
    const f = FINISHES[cfg.paint.finish] || FINISHES.gloss;
    m.paint.color.set(cfg.paint.color);
    Object.assign(m.paint, { metalness: f.metalness, roughness: f.roughness, clearcoat: f.clearcoat,
      clearcoatRoughness: f.clearcoatRoughness, iridescence: f.iridescence || 0 });
    m.paint.needsUpdate = true;
    const roofMat = cfg.roof === 'black' ? m.roofBlack : cfg.roof === 'carbon' ? m.roofCarbon : m.paint;
    this.roofMesh.material = roofMat;
    for (const part of this.roofParts) part.material = roofMat;
    // kaca
    m.glass.opacity = 0.38 + cfg.tint * 0.58;
    // velg
    m.rim.color.set(cfg.wheel.color);
    m.caliper.color.set(cfg.wheel.caliper);
    const wkey = `${cfg.wheel.style}|${cfg.wheel.size}|${cfg.wheel.width}`;
    if (wkey !== this._keys.wheel) { this._keys.wheel = wkey; this._buildWheels(cfg.wheel); }
    // suspensi
    const { height, camber, track } = cfg.stance;
    this.body.position.y = height / 100;
    const cam = THREE.MathUtils.degToRad(camber);
    for (const wg of this.wheels.children) {
      const side = wg.userData.side;
      const R = wg.userData.R;
      wg.position.set(wg.userData.x, R, side * (model.halfTrack + track / 100));
      wg.rotation.set(-side * cam, side < 0 ? Math.PI : 0, 0);
    }
    // decal
    const dkey = JSON.stringify([cfg.decals, cfg.stance.height]);
    if (dkey !== this._keys.decals) { this._keys.decals = dkey; return this._buildDecals(cfg.decals); }
    return Promise.resolve();
  }

  _buildWheels(wcfg) {
    for (const c of [...this.wheels.children]) { this.wheels.remove(c); disposeTree(c); }
    for (const x of this.model.wheelX) for (const side of [1, -1]) {
      const holder = new THREE.Group();
      const wheel = buildWheel(wcfg, this.mats);
      holder.add(wheel);
      holder.userData = { x, side, R: wheel.userData.R };
      this.wheels.add(holder);
    }
  }

  // ---- decal ----
  async decalAsset(d) {
    if (this.decalCache.has(d.id)) return this.decalCache.get(d.id);
    const p = makeDecalCanvas(d).then((canvas) => {
      const t = new THREE.CanvasTexture(canvas);
      t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
      return { texture: t, aspect: canvas.width / canvas.height, thumb: canvas };
    });
    this.decalCache.set(d.id, p);
    return p;
  }

  forgetDecal(id) {
    const p = this.decalCache.get(id);
    if (p) p.then((a) => a.texture.dispose());
    this.decalCache.delete(id);
  }

  async _buildDecals(decals) {
    const token = (this._decalToken = (this._decalToken || 0) + 1);
    const assets = await Promise.all(decals.map((d) => this.decalAsset(d)));
    if (token !== this._decalToken) return;     // ada build lebih baru
    for (const c of [...this.decalGroup.children]) { this.decalGroup.remove(c); c.geometry.dispose(); c.material.dispose(); }
    this.body.updateMatrixWorld(true);
    const inv = this.body.matrixWorld.clone().invert();
    decals.forEach((d, i) => {
      const a = assets[i];
      const w = d.size, h = d.kind === 'stripe' ? 4.8 : d.size / a.aspect;
      const depth = d.depth ?? (d.kind === 'stripe' ? 0.95 : THREE.MathUtils.clamp(Math.min(w, h) * 0.7, 0.12, 0.35));
      const instances = [{ p: d.pos, n: d.normal }];
      if (d.mirror) instances.push({ p: [d.pos[0], d.pos[1], -d.pos[2]], n: [d.normal[0], d.normal[1], -d.normal[2]] });
      const targets = d.kind === 'stripe' ? [this.bodyMesh, this.roofMesh] : this.paintTargets;
      const mat = new THREE.MeshPhysicalMaterial({
        map: a.texture, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4,
        roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.05, metalness: 0,
      });
      for (const inst of instances) {
        const posW = new THREE.Vector3(...inst.p).applyMatrix4(this.body.matrixWorld);
        const euler = decalOrientation(new THREE.Vector3(...inst.n), d.rot);
        for (const target of targets) {
          const geo = new DecalGeometry(target, posW, euler, new THREE.Vector3(w, h, depth));
          if (!geo.attributes.position || geo.attributes.position.count === 0) { geo.dispose(); continue; }
          geo.applyMatrix4(inv);
          const mesh = new THREE.Mesh(geo, mat);
          mesh.renderOrder = 2;
          mesh.userData.decalId = d.id;
          this.decalGroup.add(mesh);
        }
      }
    });
  }
}

// Orientasi decal: sumbu z = normal permukaan, "atas" decal mengikuti atas dunia,
// atau (untuk kap/atap) mengarah ke belakang mobil sehingga terbaca dari depan.
export function decalOrientation(n, rotDeg = 0) {
  const z = n.clone().normalize();
  const up = Math.abs(z.y) > 0.85 ? new THREE.Vector3(-1, 0, 0) : new THREE.Vector3(0, 1, 0);
  const x = new THREE.Vector3().crossVectors(up, z).normalize();
  const y = new THREE.Vector3().crossVectors(z, x);
  const m = new THREE.Matrix4().makeBasis(x, y, z).multiply(new THREE.Matrix4().makeRotationZ(THREE.MathUtils.degToRad(rotDeg)));
  return new THREE.Euler().setFromRotationMatrix(m);
}

// ---------- gambar decal di kanvas ----------
const FONT = 'Bebas, Impact, sans-serif';
export async function makeDecalCanvas(d) {
  try { await document.fonts.load(`100px Bebas`); } catch { /* fallback font */ }
  const c = document.createElement('canvas');
  const g = c.getContext('2d');
  if (d.kind === 'stripe') {
    c.width = 256; c.height = 2048;
    g.fillStyle = d.color || '#ffffff';
    g.fillRect(20, 0, 92, c.height);
    g.fillRect(144, 0, 92, c.height);
  } else if (d.kind === 'number') {
    c.width = c.height = 512;
    g.fillStyle = '#ffffff'; g.beginPath(); g.arc(256, 256, 240, 0, Math.PI * 2); g.fill();
    g.lineWidth = 14; g.strokeStyle = '#111'; g.beginPath(); g.arc(256, 256, 214, 0, Math.PI * 2); g.stroke();
    g.fillStyle = '#111'; g.font = `340px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(d.text || '27', 256, 276);
  } else if (d.kind === 'logo') {
    c.width = 1024; c.height = 220;
    g.font = `200px ${FONT}`; g.textBaseline = 'middle';
    const a = 'MODIFMOBIL', b = '.AI';
    const wa = g.measureText(a).width, wb = g.measureText(b).width;
    const x0 = (c.width - wa - wb) / 2;
    g.fillStyle = d.color || '#ffffff'; g.fillText(a, x0, 120);
    g.fillStyle = '#FF4D00'; g.fillText(b, x0 + wa, 120);
  } else if (d.kind === 'text') {
    g.font = `200px ${FONT}`;
    const tw = Math.ceil(g.measureText(d.text || ' ').width) + 40;
    c.width = Math.min(4096, tw); c.height = 220;
    g.font = `200px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillStyle = d.color || '#ffffff'; g.fillText(d.text, c.width / 2, 120);
  } else if (d.kind === 'image') {
    const img = new Image();
    img.src = d.src;
    await img.decode();
    const scale = Math.min(1, 1024 / Math.max(img.width, img.height));
    c.width = Math.max(1, Math.round(img.width * scale)); c.height = Math.max(1, Math.round(img.height * scale));
    g.drawImage(img, 0, 0, c.width, c.height);
  }
  return c;
}

function disposeTree(o) {
  o.traverse((c) => { if (c.geometry) c.geometry.dispose(); });
}
