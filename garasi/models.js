// Definisi model mobil. Tiap model dibangun dari bentuk dasar: profil samping di-extrude,
// lalu diberi detail (lampu, gril, pilar, spion) dari box/silinder.
// Sumbu: +x = depan, +y = atas, +z = sisi kanan. Satuan meter.
import * as THREE from 'three';
import { ERTIGA_TRACE } from './ertiga_trace.js';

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
  // sumbu tebal: tegak lurus batang & mendatar; untuk batang tegak pakai arah keluar (z dunia)
  const ref = Math.abs(z.y) > 0.9 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0);
  const x = ref.clone().cross(z).normalize();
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
// Bentuk dijiplak dari foto tampak samping & belakang (lihat tools/trace_ertiga.py).
const T = ERTIGA_TRACE;
const ERTIGA_W = 1.735;
// interpolasi linear tabel [[k, v], ...] yang terurut menurut k
const lerpTable = (tbl, k) => {
  if (k <= tbl[0][0]) return tbl[0][1];
  for (let i = 1; i < tbl.length; i++) {
    if (k <= tbl[i][0]) {
      const [k0, v0] = tbl[i - 1], [k1, v1] = tbl[i];
      return v0 + (v1 - v0) * (k - k0) / (k1 - k0);
    }
  }
  return tbl[tbl.length - 1][1];
};
const widthAt = (y) => lerpTable(T.widthByHeight, y);                       // dari foto belakang
const planTaper = (x) => (x > 0 ? 1 - 0.22 * Math.pow(smooth(1.3, 2.08, x), 1.6) : 1 - 0.07 * Math.pow(smooth(1.85, 2.21, -x), 1.4));
const ertigaDeform = (k) => (x, y) => widthAt(y) * planTaper(x) * k;
const sortedBy0 = (pts) => [...pts].sort((a, b) => a[0] - b[0]);
const frontFaceByH = sortedBy0(T.frontFace.map(([x, y]) => [y, x]));
const rearFaceByH = sortedBy0(T.rearFace.map(([x, y]) => [y, x]));
const frontX = (h) => lerpTable(frontFaceByH, h);
// muka belakang: dari foto untuk bagian bawah, lalu miring kaca bagasi sampai atap
const rearByH = sortedBy0([...T.rearFace, ...T.top.filter(([x, y]) => x < -1.95 && y > T.rearFace[0][1])].map(([x, y]) => [y, x]));
const rearX = (h) => lerpTable(rearByH, h);
// titik di permukaan samping bodi/kaca (z keluar sedikit agar tidak tenggelam)
const onSide = (x, y, side, k = 1, out = 0.006) => [x, y, side * (ERTIGA_W / 2 * widthAt(y) * planTaper(x) * k + out)];
const shapeFrom = (pts) => {
  const s = new THREE.Shape();
  s.moveTo(...pts[0]);
  for (const p of pts.slice(1)) s.lineTo(...p);
  return s;
};

const ERTIGA = {
  label: 'Suzuki Ertiga',
  note: 'MPV 7 penumpang · dijiplak dari foto',
  wheelX: T.wheelX,
  arch: T.arch,
  halfTrack: 0.755,
  frame: { targetY: 0.82, halfH: 1.0 },
  stripe: { y: 1.3, depth: 1.15 },
  plate: 'B 1709 ERT',
  stock: {
    paint: { color: '#6B5B4E', finish: 'metallic' },     // Magma Grey / coklat metalik seperti foto
    roof: 'body',
    tint: 0.6,
    wheel: { style: 'oem', size: 15, width: 6, color: '#C9CCD1', caliper: '#2A2A2A' },
    stance: { height: 0, camber: 0, track: 0 },
  },
  body: {
    width: ERTIGA_W,
    bevel: { thickness: 0.1, size: 0.04, segments: 8, crease: 30, curve: 20 },
    deform: ertigaDeform(1),
    shape(m) {
      const s = new THREE.Shape();
      const rb = T.rearFace[T.rearFace.length - 1];
      const fb = T.frontFace[T.frontFace.length - 1];
      s.moveTo(rb[0], rb[1]);
      s.quadraticCurveTo(rb[0] + 0.02, T.sillY, rb[0] + 0.25, T.sillY);
      sill(s, T.sillY, m.arch, [m.wheelX[1], m.wheelX[0]]);
      s.lineTo(fb[0] - 0.2, T.sillY);
      s.quadraticCurveTo(fb[0], T.sillY, fb[0], fb[1]);
      for (const p of [...T.frontFace].reverse()) s.lineTo(...p);        // muka depan, bawah -> atas
      for (const p of T.top) if (p[0] > T.cowlX) s.lineTo(...p);         // kap mesin
      for (const p of T.belt) s.lineTo(...p);                            // garis bawah jendela
      for (const p of T.dPillar.slice(1)) s.lineTo(...p);                // pilar D naik
      const dTop = T.dPillar[T.dPillar.length - 1][0];
      for (const p of T.top) if (p[0] < dTop) s.lineTo(...p);            // atap belakang + spoiler
      for (const p of T.rearFace) s.lineTo(...p);                        // muka belakang, atas -> bawah
      return s;
    },
  },
  cabin: {
    width: ERTIGA_W,
    deform: ertigaDeform(0.985),                       // kaca sedikit masuk dari permukaan bodi
    shape() {
      const lower = (p) => [p[0], p[1] - 0.05];         // tepi bawah tersembunyi di dalam bodi
      return shapeFrom([
        ...T.glassTop,
        ...[...T.dPillar].reverse(),
        ...[...T.belt].reverse().map(lower),
      ]);
    },
  },
  roof: {
    width: ERTIGA_W,
    deform: ertigaDeform(1),
    shape() {
      const xs = T.roofBottom.map((p) => p[0]);
      const xmax = Math.max(...xs), xmin = Math.min(...xs);
      const topPts = T.top.filter((p) => p[0] <= xmax && p[0] >= xmin);
      return shapeFrom([...T.roofBottom, ...[...topPts].reverse()]);
    },
  },
  details(add, m, plateMat) {
    const mirrors = [];
    const rearTilt = -Math.atan2(rearX(1.55) - rearX(1.2), 0.35);   // kemiringan kaca bagasi
    const px = (x, y) => [(369 - x) * T.scale_m_per_px, (417.5 - y) * T.scale_m_per_px];
    add(new THREE.BoxGeometry(2.6, 0.12, 1.2).translate(-0.45, 1.0, 0), m.interior, false);

    both((side) => {
      // pilar B (tegak) & C (miring) hitam di permukaan kaca
      const B0 = px(378, 214), B1 = px(378, 150), C0 = px(552, 211), C1 = px(574, 150);
      strut(add, m.trim, onSide(...B0, side, 0.985, 0.012), onSide(...B1, side, 0.985, 0.012), 0.02, 0.11);
      strut(add, m.trim, onSide(...C0, side, 0.985, 0.012), onSide(...C1, side, 0.985, 0.012), 0.02, 0.13);
      // pilar A (warna bodi) di tepi kaca depan
      for (let i = 0; i < T.aPillar.length - 1; i++) {
        strut(add, m.paint, onSide(...T.aPillar[i], side, 0.985, 0.004), onSide(...T.aPillar[i + 1], side, 0.985, 0.004), 0.03, 0.07);
      }
      // spion (warna bodi) + dudukan
      const [mx, my] = px(218, 212);
      const mz = ERTIGA_W / 2 * widthAt(my) * planTaper(mx);
      mirrors.push(add(new THREE.BoxGeometry(0.2, 0.12, 0.17).translate(mx, my, side * (mz + 0.07)), m.paint));
      add(new THREE.BoxGeometry(0.1, 0.05, 0.12).translate(mx + 0.04, my - 0.05, side * (mz + 0.03)), m.trim);
      // handle pintu
      for (const [hx, hy] of [px(350, 247), px(540, 236)]) {
        const p = onSide(hx, hy, side, 1, 0.012);
        add(new THREE.BoxGeometry(0.15, 0.028, 0.02).translate(...p), m.chrome, false);
      }
      // lampu depan: rumah lampu gelap menyapu dari gril ke sudut spatbor
      const inner = [frontX(0.74) + 0.005, 0.74, side * 0.38];
      const outer = [1.74, 0.8, side * (ERTIGA_W / 2 * widthAt(0.8) * planTaper(1.74) - 0.02)];
      const hl = strut(add, m.lampHousing, ...(side > 0 ? [inner, outer] : [outer, inner]), 0.12, 0.1);
      const len = Math.hypot(outer[0] - inner[0], outer[2] - inner[2]);
      const innerZ = side > 0 ? -len / 2 : len / 2, dir = side > 0 ? 1 : -1;
      const proj = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.03, 20), m.head);
      proj.rotation.z = Math.PI / 2; proj.position.set(0.06, 0.005, innerZ + dir * 0.13);
      const drl = new THREE.Mesh(new THREE.BoxGeometry(0.01, 0.014, len * 0.75), m.head);
      drl.position.set(0.062, -0.035, innerZ + dir * len * 0.45);
      hl.add(proj, drl);
      // foglamp dalam bezel hitam
      add(new THREE.BoxGeometry(0.06, 0.13, 0.24).translate(frontX(0.42) - 0.04, 0.42, side * 0.6), m.trim, false);
      const fog = add(new THREE.CylinderGeometry(0.035, 0.035, 0.02, 20), m.head, false);
      fog.rotation.z = Math.PI / 2; fog.position.set(frontX(0.42) - 0.005, 0.42, side * 0.6);
      // lampu belakang: batang tegak di pilar D + bagian mendatar ke tengah
      const tv = add(new THREE.BoxGeometry(0.05, 0.42, 0.1), m.tail, false);
      tv.position.set(rearX(1.17) - 0.005, 1.17, side * 0.565); tv.rotation.z = rearTilt;
      add(new THREE.BoxGeometry(0.05, 0.1, 0.3).translate(rearX(0.97) + 0.01, 0.97, side * 0.55), m.tail, false);
      // reflektor bumper belakang
      add(new THREE.BoxGeometry(0.03, 0.03, 0.16).translate(rearX(0.43) + 0.005, 0.43, side * 0.6), m.tail, false);
    });
    // gril krom (3 bilah) + bingkai
    const gx = frontX(0.68);
    add(new THREE.BoxGeometry(0.05, 0.19, 0.72).translate(gx - 0.02, 0.68, 0), m.trim, false);
    for (const y of [0.63, 0.68, 0.73]) add(new THREE.BoxGeometry(0.02, 0.016, 0.7).translate(gx + 0.006, y, 0), m.chrome, false);
    add(new THREE.BoxGeometry(0.02, 0.2, 0.02).translate(gx + 0.006, 0.68, 0.36), m.chrome, false);
    add(new THREE.BoxGeometry(0.02, 0.2, 0.02).translate(gx + 0.006, 0.68, -0.36), m.chrome, false);
    const badge = add(new THREE.CylinderGeometry(0.05, 0.05, 0.02, 24), m.chrome, false);
    badge.rotation.z = Math.PI / 2; badge.position.set(gx + 0.012, 0.68, 0);
    // intake bawah
    add(new THREE.BoxGeometry(0.06, 0.12, 0.8).translate(frontX(0.37) - 0.03, 0.37, 0), m.trim, false);
    // belakang: kaca bagasi, list krom, bumper bawah hitam, lampu rem atas, knalpot
    const tg = add(new THREE.BoxGeometry(0.02, 0.42, 1.12), m.glassSolid, false);
    tg.position.set(rearX(1.38) - 0.004, 1.38, 0); tg.rotation.z = rearTilt;
    add(new THREE.BoxGeometry(0.02, 0.025, 0.95).translate(rearX(1.15) + 0.006, 1.15, 0), m.chrome, false);
    add(new THREE.BoxGeometry(0.05, 0.07, 1.1).translate(rearX(0.33) + 0.02, 0.33, 0), m.trim, false);
    add(new THREE.BoxGeometry(0.03, 0.03, 0.18).translate(rearX(1.6) + 0.01, 1.6, 0), m.tail, false);
    const ex = add(new THREE.CylinderGeometry(0.03, 0.03, 0.1, 16), m.chrome, false);
    ex.rotation.z = Math.PI / 2; ex.position.set(-2.05, 0.28, -0.45);
    // plat nomor
    add(new THREE.BoxGeometry(0.015, 0.11, 0.44).translate(frontX(0.52) + 0.01, 0.52, 0), [plateMat, m.trim, m.trim, m.trim, m.trim, m.trim], false);
    add(new THREE.BoxGeometry(0.015, 0.11, 0.44).translate(rearX(0.86) - 0.005, 0.86, 0), [m.trim, plateMat, m.trim, m.trim, m.trim, m.trim], false);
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
