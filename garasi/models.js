// Definisi model mobil. Tiap model dibangun dari bentuk dasar: profil samping di-extrude,
// lalu diberi detail (lampu, gril, pilar, spion) dari box/silinder.
// Sumbu: +x = depan, +y = atas, +z = sisi kanan. Satuan meter.
import * as THREE from 'three';

export const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };

// garis bawah bodi dengan dua lengkung spatbor
function sill(s, bottom, arch, xs) {
  const a = Math.asin((arch.y - bottom) / arch.r);
  for (const cx of xs) {
    s.lineTo(cx - arch.r * Math.cos(a), bottom);
    s.absarc(cx, arch.y, arch.r, Math.PI + a, -a, true);
  }
}

const both = (fn) => [1, -1].forEach(fn);

// batang (pilar) dari titik a ke b; sisi lebar menempel di bidang samping kaca
function strut(add, mat, a, b, thick, width) {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
  const z = B.clone().sub(A);
  const len = z.length();
  z.normalize();
  const x = new THREE.Vector3(0, 1, 0).cross(z).normalize();
  const y = z.clone().cross(x);
  const mesh = add(new THREE.BoxGeometry(thick, width, len), mat);
  mesh.position.copy(A).add(B).multiplyScalar(0.5);
  mesh.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
  return mesh;
}
// titik di permukaan samping kaca kabin (mengikuti tumblehome)
const onCabin = (cabin, x, y, side, out = 0.012) => [x, y, side * (cabin.width / 2 * cabin.deform(x, y) + out)];
const bezier = (p0, c, p1, t) => [0, 1].map((i) => (1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * c[i] + t * t * p1[i]);

// ===================== Suzuki Ertiga (standar) =====================
const ERTIGA = {
  label: 'Suzuki Ertiga',
  note: 'MPV 7 penumpang · bentuk pabrik',
  wheelX: [1.32, -1.42],
  arch: { r: 0.39, y: 0.34 },
  halfTrack: 0.755,
  frame: { targetY: 0.82, halfH: 1.0 },
  stripe: { y: 1.3, depth: 1.15 },
  plate: 'B 1709 ERT',
  stock: {
    paint: { color: '#EDEDEA', finish: 'gloss' },
    roof: 'body',
    tint: 0.6,
    wheel: { style: 'oem', size: 15, width: 6, color: '#C9CCD1', caliper: '#2A2A2A' },
    stance: { height: 0, camber: 0, track: 0 },
  },
  body: {
    width: 1.735,
    bevel: { thickness: 0.1, size: 0.05, segments: 8, crease: 30 },
    deform: (x, y) =>
      (1 - (x > 0 ? 0.14 * Math.pow(smooth(1.55, 2.25, x), 1.6) : 0.09 * Math.pow(smooth(1.9, 2.25, -x), 1.4)))
      * (1 - 0.06 * smooth(0.75, 1.04, y)) * (1 - 0.04 * smooth(0.34, 0.2, y)) * (1 - 0.12 * smooth(1.04, 1.62, y)),
    shape(m) {
      const s = new THREE.Shape();
      const bottom = 0.22;
      s.moveTo(-2.12, 0.34);
      s.quadraticCurveTo(-2.08, bottom, -1.95, bottom);
      sill(s, bottom, m.arch, [m.wheelX[1], m.wheelX[0]]);
      s.lineTo(1.9, bottom);
      s.quadraticCurveTo(2.14, bottom, 2.17, 0.32);     // bumper depan bawah
      s.quadraticCurveTo(2.24, 0.5, 2.2, 0.66);         // muka bumper
      s.quadraticCurveTo(2.17, 0.8, 2.02, 0.84);        // ujung kap
      s.quadraticCurveTo(1.55, 0.9, 1.08, 0.98);        // kap mesin pendek
      s.lineTo(-1.9, 1.04);                             // beltline naik ke belakang
      s.lineTo(-1.99, 1.6);                             // pilar D (warna bodi)
      s.quadraticCurveTo(-2.12, 1.63, -2.16, 1.56);     // ujung atap belakang
      s.lineTo(-2.21, 1.0);                             // pintu bagasi (kaca ditempel)
      s.lineTo(-2.2, 0.62);
      s.quadraticCurveTo(-2.23, 0.45, -2.12, 0.34);     // bumper belakang
      return s;
    },
  },
  cabin: {
    width: 1.6,
    deform: (x, y) => (1 - 0.13 * smooth(1.0, 1.66, y)) * (1 - 0.05 * smooth(0.3, 1.1, x)),
    shape() {
      const s = new THREE.Shape();
      s.moveTo(1.12, 0.93);
      s.lineTo(1.12, 0.95);
      s.quadraticCurveTo(0.45, 1.42, 0.02, 1.6);        // kaca depan
      s.quadraticCurveTo(-0.2, 1.665, -0.5, 1.67);
      s.lineTo(-1.98, 1.655);                            // atap panjang
      s.lineTo(-1.96, 0.93);                             // berakhir di dalam pilar D
      return s;
    },
  },
  roof: {
    width: 1.42,
    shape() {
      const s = new THREE.Shape();
      s.moveTo(0.0, 1.6);
      s.quadraticCurveTo(-0.2, 1.69, -0.5, 1.695);
      s.lineTo(-1.95, 1.68);
      s.quadraticCurveTo(-2.1, 1.675, -2.13, 1.6);
      s.lineTo(0.0, 1.6);
      return s;
    },
  },
  details(add, m, plateMat) {
    const mirrors = [];
    add(new THREE.BoxGeometry(2.6, 0.12, 1.3).translate(-0.6, 0.98, 0), m.interior, false);
    // spoiler atap + lampu rem ketiga
    mirrors.push(add(new THREE.BoxGeometry(0.16, 0.035, 1.24).translate(-2.09, 1.675, 0), m.paint));
    add(new THREE.BoxGeometry(0.02, 0.02, 0.3).translate(-2.168, 1.655, 0), m.tail, false);
    // kaca pintu bagasi (ditempel di muka belakang yang sedikit miring)
    const tg = add(new THREE.BoxGeometry(0.02, 0.5, 1.0), m.glassSolid, false);
    tg.position.set(-2.196, 1.3, 0); tg.rotation.z = Math.atan2(0.05, 0.56);

    both((side) => {
      const cab = ERTIGA.cabin;
      // pilar A (warna bodi) mengikuti lengkung kaca depan
      const P0 = [1.12, 0.95], C = [0.45, 1.42], P1 = [0.02, 1.6];
      for (let i = 0; i < 5; i++) {
        const a = bezier(P0, C, P1, i / 5), b = bezier(P0, C, P1, (i + 1) / 5);
        strut(add, m.paint, onCabin(cab, a[0], a[1], side, 0.005), onCabin(cab, b[0], b[1], side, 0.005), 0.03, 0.08);
      }
      // pilar B & C hitam
      for (const x of [-0.5, -1.5]) strut(add, m.trim, onCabin(cab, x, 0.98, side), onCabin(cab, x, 1.64, side), 0.02, 0.1);
      // list jendela hitam bawah
      strut(add, m.trim, onCabin(cab, 1.0, 1.0, side, 0.006), onCabin(cab, -1.92, 1.0, side, 0.006), 0.015, 0.035);
      // spion (warna bodi) + dudukan
      mirrors.push(add(new THREE.BoxGeometry(0.2, 0.12, 0.16).translate(0.9, 1.1, side * 0.92), m.paint));
      add(new THREE.BoxGeometry(0.1, 0.05, 0.14).translate(0.95, 1.05, side * 0.83), m.trim);
      // handle pintu
      for (const x of [0.15, -0.95]) add(new THREE.BoxGeometry(0.13, 0.025, 0.02).translate(x, 0.94, side * 0.845), m.chrome, false);
      // lampu depan menyapu ke spatbor
      const hl = add(new THREE.BoxGeometry(0.34, 0.09, 0.3), m.lampHousing, false);
      hl.position.set(2.03, 0.77, side * 0.56); hl.rotation.set(0, side * 0.45, -0.25);
      const proj = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.05, 0.1), m.head);
      proj.position.set(0.15, 0, -side * 0.06);
      const drl = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.012, 0.02), m.head);
      drl.position.set(0.02, -0.035, side * 0.14);
      hl.add(proj, drl);
      // foglamp
      add(new THREE.BoxGeometry(0.05, 0.12, 0.2).translate(2.17, 0.42, side * 0.6), m.trim, false);
      const fog = add(new THREE.CylinderGeometry(0.035, 0.035, 0.02, 20), m.head, false);
      fog.rotation.z = Math.PI / 2; fog.position.set(2.195, 0.42, side * 0.6);
      // lampu belakang model bumerang (horizontal + naik ke pilar D)
      add(new THREE.BoxGeometry(0.04, 0.09, 0.3).translate(-2.205, 0.99, side * 0.57), m.tail, false);
      const tv = add(new THREE.BoxGeometry(0.03, 0.3, 0.09), m.tail, false);
      tv.position.set(-2.2, 1.17, side * 0.64); tv.rotation.z = Math.atan2(0.05, 0.56);
      // reflektor bumper belakang
      add(new THREE.BoxGeometry(0.02, 0.03, 0.12).translate(-2.205, 0.45, side * 0.68), m.tail, false);
    });
    // gril krom + intake bawah
    add(new THREE.BoxGeometry(0.05, 0.16, 0.6).translate(2.2, 0.66, 0), m.trim, false);
    for (const y of [0.62, 0.68]) add(new THREE.BoxGeometry(0.02, 0.014, 0.6).translate(2.226, y, 0), m.chrome, false);
    const badge = add(new THREE.CylinderGeometry(0.05, 0.05, 0.02, 24), m.chrome, false);
    badge.rotation.z = Math.PI / 2; badge.scale.set(1, 1, 0.7); badge.position.set(2.23, 0.725, 0);
    add(new THREE.BoxGeometry(0.05, 0.1, 0.8).translate(2.19, 0.33, 0), m.trim, false);
    // belakang: garnish krom, bumper bawah hitam, knalpot tersembunyi
    add(new THREE.BoxGeometry(0.02, 0.025, 0.6).translate(-2.212, 0.87, 0), m.chrome, false);
    add(new THREE.BoxGeometry(0.05, 0.07, 1.1).translate(-2.15, 0.3, 0), m.trim, false);
    const ex = add(new THREE.CylinderGeometry(0.03, 0.03, 0.1, 16), m.chrome, false);
    ex.rotation.z = Math.PI / 2; ex.position.set(-2.08, 0.24, -0.45);
    // plat nomor
    add(new THREE.BoxGeometry(0.015, 0.11, 0.44).translate(2.235, 0.5, 0), [plateMat, m.trim, m.trim, m.trim, m.trim, m.trim], false);
    add(new THREE.BoxGeometry(0.015, 0.11, 0.44).translate(-2.215, 0.74, 0), [m.trim, plateMat, m.trim, m.trim, m.trim, m.trim], false);
    return { mirrors };
  },
};

// ===================== Sedan sport (bentuk bebas) =====================
const SEDAN = {
  label: 'Sedan sport',
  note: 'Bentuk bebas · bukan model tertentu',
  wheelX: [1.3, -1.3],
  arch: { r: 0.38, y: 0.33 },
  halfTrack: 0.76,
  frame: { targetY: 0.62, halfH: 0.85 },
  stripe: { y: 1.05, depth: 0.95 },
  plate: 'B 4 MOD',
  stock: {
    paint: { color: '#EDEDEA', finish: 'gloss' },
    roof: 'body',
    tint: 0.25,
    wheel: { style: 'stock', size: 15, width: 6.5, color: '#C9CCD1', caliper: '#2A2A2A' },
    stance: { height: 0, camber: 0, track: 0 },
  },
  body: {
    width: 1.78,
    bevel: { thickness: 0.09, size: 0.05, segments: 8, crease: 30 },
    deform: (x, y) => (1 - 0.13 * Math.pow(smooth(1.55, 2.3, Math.abs(x)), 1.6)) * (1 - 0.07 * smooth(0.6, 0.95, y)) * (1 - 0.04 * smooth(0.32, 0.18, y)),
    shape(m) {
      const s = new THREE.Shape();
      const bottom = 0.2;
      s.moveTo(-2.05, 0.3);
      s.quadraticCurveTo(-2.0, bottom, -1.85, bottom);
      sill(s, bottom, m.arch, [m.wheelX[1], m.wheelX[0]]);
      s.lineTo(1.95, bottom);
      s.quadraticCurveTo(2.18, bottom, 2.21, 0.3);
      s.quadraticCurveTo(2.27, 0.45, 2.2, 0.57);
      s.quadraticCurveTo(2.14, 0.68, 1.95, 0.7);
      s.quadraticCurveTo(1.35, 0.76, 0.7, 0.86);
      s.lineTo(-1.6, 0.92);
      s.quadraticCurveTo(-1.85, 0.93, -2.05, 0.9);
      s.quadraticCurveTo(-2.21, 0.88, -2.21, 0.7);
      s.quadraticCurveTo(-2.23, 0.45, -2.05, 0.3);
      return s;
    },
  },
  cabin: {
    width: 1.5,
    deform: (x, y) => (1 - 0.15 * smooth(0.82, 1.36, y)) * (1 - 0.06 * smooth(0.1, 0.8, x)),
    shape() {
      const s = new THREE.Shape();
      s.moveTo(0.78, 0.82);
      s.quadraticCurveTo(0.22, 1.2, -0.15, 1.29);
      s.lineTo(-1.0, 1.3);
      s.quadraticCurveTo(-1.45, 1.24, -1.78, 0.86);
      s.lineTo(-1.78, 0.8);
      s.lineTo(0.78, 0.8);
      return s;
    },
  },
  roof: {
    width: 1.33,
    shape() {
      const s = new THREE.Shape();
      s.moveTo(0.02, 1.27);
      s.quadraticCurveTo(-0.12, 1.335, -0.32, 1.34);
      s.lineTo(-0.95, 1.342);
      s.quadraticCurveTo(-1.12, 1.335, -1.24, 1.26);
      s.lineTo(0.02, 1.27);
      return s;
    },
  },
  details(add, m, plateMat) {
    const mirrors = [];
    add(new THREE.BoxGeometry(1.6, 0.2, 1.2).translate(-0.75, 0.94, 0), m.interior, false);
    both((side) => {
      add(new THREE.BoxGeometry(0.09, 0.42, 0.03).translate(-0.48, 1.05, side * 0.708), m.trim);
      mirrors.push(add(new THREE.BoxGeometry(0.16, 0.09, 0.14).translate(0.48, 0.99, side * 0.85), m.paint));
      add(new THREE.BoxGeometry(0.07, 0.035, 0.16).translate(0.5, 0.95, side * 0.76), m.trim);
      const hl = add(new THREE.BoxGeometry(0.1, 0.06, 0.38), m.head, false);
      hl.position.set(2.12, 0.6, side * 0.56); hl.rotation.z = -0.75;
      add(new THREE.BoxGeometry(0.04, 0.07, 0.34).translate(-2.205, 0.76, side * 0.5), m.tail, false);
    });
    add(new THREE.BoxGeometry(0.03, 0.025, 0.66).translate(-2.212, 0.775, 0), m.tail, false);
    add(new THREE.BoxGeometry(0.06, 0.13, 0.78).translate(2.225, 0.47, 0), m.trim, false);
    add(new THREE.BoxGeometry(0.05, 0.08, 1.2).translate(2.2, 0.29, 0), m.trim, false);
    add(new THREE.BoxGeometry(0.06, 0.08, 1.0).translate(-2.13, 0.25, 0), m.trim, false);
    for (const z of [-0.42, -0.28]) {
      const ex = add(new THREE.CylinderGeometry(0.04, 0.04, 0.12, 20), m.chrome, false);
      ex.rotation.z = Math.PI / 2; ex.position.set(-2.19, 0.24, z);
    }
    add(new THREE.BoxGeometry(0.015, 0.11, 0.44).translate(2.255, 0.37, 0), [plateMat, m.trim, m.trim, m.trim, m.trim, m.trim], false);
    add(new THREE.BoxGeometry(0.015, 0.11, 0.44).translate(-2.235, 0.5, 0), [m.trim, plateMat, m.trim, m.trim, m.trim, m.trim], false);
    return { mirrors };
  },
};

export const MODELS = { ertiga: ERTIGA, sedan: SEDAN };
export const DEFAULT_MODEL = 'ertiga';
