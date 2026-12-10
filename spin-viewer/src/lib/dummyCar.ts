/**
 * Dummy 360° car frames: a small flat-shaded 3D car drawn as an SVG string.
 * Pure TypeScript (no DOM), shared by:
 *  - scripts/generate-dummy-frames.ts  → writes public/assets/car-360/<color>/frame_XX.webp
 *  - the viewer, as a fallback when frame files are missing (data: URLs)
 */

type V3 = [number, number, number]

export const DUMMY_W = 1600
export const DUMMY_H = 900

interface Face {
  pts: V3[]
  color: string
  shade?: boolean // apply lighting (default true)
  decals?: Decal[]
  /** push the face back in the painter's sort (big flat sides that wheels poke out of) */
  bias?: number
  piece: V3 // centroid of the piece the face belongs to (for normal orientation)
}

interface Decal {
  /** quad in parent-face (u,v) space [u0,v0,u1,v1]: u runs pts[0]→pts[1], v runs pts[0]→pts[3]; parent must be a quad */
  uv: [number, number, number, number]
  color: string
  shade?: boolean
}

// ---------- small vector helpers ----------
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const cross = (a: V3, b: V3): V3 => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
]
const norm = (a: V3): V3 => {
  const l = Math.hypot(a[0], a[1], a[2]) || 1
  return [a[0] / l, a[1] / l, a[2] / l]
}
const centroid = (pts: V3[]): V3 => {
  const c: V3 = [0, 0, 0]
  for (const p of pts) {
    c[0] += p[0]
    c[1] += p[1]
    c[2] += p[2]
  }
  return [c[0] / pts.length, c[1] / pts.length, c[2] / pts.length]
}
const lerp3 = (a: V3, b: V3, t: number): V3 => [
  a[0] + (b[0] - a[0]) * t,
  a[1] + (b[1] - a[1]) * t,
  a[2] + (b[2] - a[2]) * t,
]
/** bilinear point on quad a-b-c-d (u along a→b, v along a→d) */
const bilerp = (q: V3[], u: number, v: number): V3 =>
  lerp3(lerp3(q[0], q[1], u), lerp3(q[3], q[2], u), v)

// ---------- color helpers ----------
function hexToRgb(hex: string): V3 {
  const h = hex.replace('#', '')
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]
}
function rgb(c: V3) {
  const f = (x: number) => Math.max(0, Math.min(255, Math.round(x)))
  return `rgb(${f(c[0])},${f(c[1])},${f(c[2])})`
}
function lit(hex: string, intensity: number, spec: number) {
  const c = hexToRgb(hex)
  return rgb([
    c[0] * intensity + 255 * spec,
    c[1] * intensity + 255 * spec,
    c[2] * intensity + 255 * spec,
  ])
}

// ---------- geometry builders ----------
/**
 * Extrude a side profile (x,y points, convex, any winding) across z.
 * halfWidth(y) lets the shape taper (e.g. narrower roof).
 */
function loft(
  profile: [number, number][],
  halfWidth: (y: number) => number,
  sideColor: string,
  edgeColor: (i: number) => string | null, // null = skip face (hidden)
  edgeDecals: (i: number) => Decal[] | undefined = () => undefined,
  sideDecals?: Decal[],
): Face[] {
  const left: V3[] = profile.map(([x, y]) => [x, y, halfWidth(y)])
  const right: V3[] = profile.map(([x, y]) => [x, y, -halfWidth(y)])
  const piece = centroid([...left, ...right])
  const faces: Face[] = [
    { pts: left, color: sideColor, piece, decals: sideDecals, bias: 0.6 },
    { pts: [...right].reverse(), color: sideColor, piece, decals: sideDecals?.map(mirrorDecal(profile.length)), bias: 0.6 },
  ]
  for (let i = 0; i < profile.length; i++) {
    const j = (i + 1) % profile.length
    const color = edgeColor(i)
    if (!color) continue
    faces.push({ pts: [left[i], left[j], right[j], right[i]], color, piece, decals: edgeDecals(i) })
  }
  return faces
}
// side decals are defined on quad profiles in (u,v) of the left face; the right face is reversed
const mirrorDecal = (n: number) => (d: Decal): Decal => {
  if (n !== 4) return d
  const [u0, v0, u1, v1] = d.uv
  // reversed order [3,2,1,0]: u (bottom→top) is kept, v (front→rear) flips
  return { ...d, uv: [u0, 1 - v1, u1, 1 - v0] }
}

function wheel(cx: number, cz: number, outward: 1 | -1): Face[] {
  const r = 0.35
  const w = 0.25
  const cy = 0.35
  const n = 20
  const zOut = cz + (outward * w) / 2
  const zIn = cz - (outward * w) / 2
  const ring = (z: number, rad: number): V3[] =>
    Array.from({ length: n }, (_, i) => {
      const a = (i / n) * Math.PI * 2
      return [cx + Math.cos(a) * rad, cy + Math.sin(a) * rad, z] as V3
    })
  const outer = ring(zOut, r)
  const inner = ring(zIn, r)
  const piece: V3 = [cx, cy, cz]
  const faces: Face[] = []
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n
    // only the tread below the body is visible; the upper part sits inside the wheel arch
    if ((outer[i][1] + outer[j][1]) / 2 > 0.3) continue
    faces.push({ pts: [outer[i], outer[j], inner[j], inner[i]], color: '#17181B', piece })
  }
  // tyre sidewall + rim + spokes as a stacked outer face (drawn in order)
  const rim = ring(zOut + outward * 0.002, 0.25)
  const hub = ring(zOut + outward * 0.004, 0.06)
  faces.push({ pts: outer, color: '#1E1F23', piece })
  faces.push({ pts: rim, color: '#9AA0A8', piece })
  for (let s = 0; s < 5; s++) {
    const a = (s / 5) * Math.PI * 2
    const da = 0.22
    const z = zOut + outward * 0.003
    faces.push({
      pts: [
        [cx + Math.cos(a - da) * 0.07, cy + Math.sin(a - da) * 0.07, z],
        [cx + Math.cos(a - 0.12) * 0.235, cy + Math.sin(a - 0.12) * 0.235, z],
        [cx + Math.cos(a + 0.12) * 0.235, cy + Math.sin(a + 0.12) * 0.235, z],
        [cx + Math.cos(a + da) * 0.07, cy + Math.sin(a + da) * 0.07, z],
      ],
      color: '#C8CDD3',
      piece,
    })
  }
  faces.push({ pts: hub, color: '#6B7078', piece })
  return faces
}

function buildCar(body: string): Face[] {
  const glass = '#1B232C'
  const trim = body

  // Lower body profile (front = +x), clockwise-ish
  const bodyProfile: [number, number][] = [
    [2.3, 0.3], // 0 front bottom
    [2.36, 0.6], // 1 front bumper top
    [2.22, 0.84], // 2 hood leading edge
    [1.25, 0.99], // 3 cowl
    [-1.95, 1.03], // 4 rear deck
    [-2.3, 0.95], // 5 rear top
    [-2.34, 0.55], // 6 rear bumper top
    [-2.26, 0.3], // 7 rear bottom
  ]
  const bodyFaces = loft(
    bodyProfile,
    () => 0.9,
    body,
    (i) => (i === 7 ? null : i === 0 ? '#202226' : body),
    (i) => {
      if (i === 0) // front bumper face: grille
        return [{ uv: [0.25, 0.2, 0.75, 0.8], color: '#0F1012', shade: false }]
      if (i === 1) // nose: headlights
        return [
          { uv: [0.2, 0.06, 0.55, 0.3], color: '#EEF3F7', shade: false },
          { uv: [0.2, 0.7, 0.55, 0.94], color: '#EEF3F7', shade: false },
        ]
      if (i === 5) // rear upper: taillights
        return [
          { uv: [0.1, 0.05, 0.6, 0.28], color: '#C8202A', shade: false },
          { uv: [0.1, 0.72, 0.6, 0.95], color: '#C8202A', shade: false },
          { uv: [0.35, 0.28, 0.5, 0.72], color: '#C8202A', shade: false },
        ]
      if (i === 6) // rear bumper: plate
        return [{ uv: [0.25, 0.36, 0.7, 0.64], color: '#F4F4F2', shade: false }]
      return undefined
    },
  )

  // Cabin (greenhouse), tapered towards the roof
  const cabinProfile: [number, number][] = [
    [1.22, 0.99], // 0 windshield base
    [0.15, 1.43], // 1 roof front
    [-1.35, 1.45], // 2 roof rear
    [-1.98, 1.03], // 3 rear glass base
  ]
  const cabinFaces = loft(
    cabinProfile,
    (y) => 0.8 - (y - 0.99) * 0.28,
    glass,
    (i) => (i === 3 ? null : i === 1 ? body : glass),
    () => undefined,
    [
      // pillars on the side glass (quad profile → (u,v) on left face 0→1→2→3)
      { uv: [0.0, 0.0, 1.0, 0.06], color: trim },
      { uv: [0.0, 0.47, 1.0, 0.54], color: trim },
      { uv: [0.0, 0.94, 1.0, 1.0], color: trim },
    ],
  )

  const wheels = [
    ...wheel(1.45, 0.78, 1),
    ...wheel(-1.45, 0.78, 1),
    ...wheel(1.45, -0.78, -1),
    ...wheel(-1.45, -0.78, -1),
  ]
  return [...bodyFaces, ...cabinFaces, ...wheels]
}

// ---------- projection ----------
export interface DummyFrameOptions {
  /** displayed angle label 0..359 */
  angle: number
  bodyColor: string
  frameIndex?: number
  frameCount?: number
  label?: boolean
}

const YAW_OFFSET = -35 // frame 0 = front three-quarter view
const ELEVATION = 11 // degrees, camera looks slightly down
const DIST = 10.5
const FOCAL = 2350

export function renderDummyCarSvg(o: DummyFrameOptions): string {
  const W = DUMMY_W
  const H = DUMMY_H
  const yaw = ((o.angle + YAW_OFFSET) * Math.PI) / 180
  const el = (ELEVATION * Math.PI) / 180
  const cy0 = 0.72 // look-at height
  const sx0 = W / 2
  const sy0 = H * 0.5

  const toCam = (p: V3): V3 => {
    // yaw around Y
    const x1 = p[0] * Math.cos(yaw) + p[2] * Math.sin(yaw)
    const z1 = -p[0] * Math.sin(yaw) + p[2] * Math.cos(yaw)
    const y1 = p[1] - cy0
    // pitch around X (camera above)
    const y2 = y1 * Math.cos(el) - z1 * Math.sin(el)
    const z2 = z1 * Math.cos(el) + y1 * Math.sin(el)
    return [x1, y2, z2]
  }
  const cam: V3 = [0, 0, DIST]
  const project = (p: V3): [number, number] => {
    const d = DIST - p[2]
    return [sx0 + (FOCAL * p[0]) / d, sy0 - (FOCAL * p[1]) / d]
  }
  const light = norm([-0.45, 0.75, 0.55])

  const faces = buildCar(o.bodyColor)
  type Drawn = { depth: number; svg: string }
  const drawn: Drawn[] = []

  for (const f of faces) {
    const pts = f.pts.map(toCam)
    const piece = toCam(f.piece)
    const c = centroid(pts)
    let n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
    if (dot(n, sub(c, piece)) < 0) n = [-n[0], -n[1], -n[2]]
    if (dot(n, sub(cam, c)) <= 1e-6) continue // back face

    const diff = Math.max(0, dot(n, light))
    const spec = Math.pow(Math.max(0, n[1]), 6) * 0.12
    const fill = f.shade === false ? f.color : lit(f.color, 0.42 + 0.62 * diff, spec)
    const poly = (ps: V3[], color: string) =>
      `<polygon points="${ps
        .map(project)
        .map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`)
        .join(' ')}" fill="${color}" stroke="${color}" stroke-width="0.6" stroke-linejoin="round"/>`

    let svg = poly(pts, fill)
    if (f.decals && pts.length === 4) {
      for (const d of f.decals) {
        const [u0, v0, u1, v1] = d.uv
        const q = [bilerp(pts, u0, v0), bilerp(pts, u1, v0), bilerp(pts, u1, v1), bilerp(pts, u0, v1)]
        const dc = d.shade === false ? d.color : lit(d.color, 0.45 + 0.6 * diff, spec)
        svg += poly(q, dc)
      }
    }
    // painter's sort along the view axis (bigger z = closer)
    drawn.push({ depth: c[2] - (f.bias ?? 0), svg })
  }
  drawn.sort((a, b) => a.depth - b.depth)

  // soft ground shadow: car footprint projected to the ground
  const shadow = [
    [2.55, 0, 1.15],
    [-2.5, 0, 1.15],
    [-2.5, 0, -1.15],
    [2.55, 0, -1.15],
  ].map((p) => project(toCam(p as V3)))
  const shadowPts = shadow.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ')

  const label = o.label !== false
  const idx = o.frameIndex ?? 0
  const count = o.frameCount ?? 36
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<defs>
  <filter id="blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="22"/></filter>
  <radialGradient id="floor" cx="50%" cy="72%" r="60%">
    <stop offset="0" stop-color="#F3F4F6"/><stop offset="1" stop-color="#FFFFFF"/>
  </radialGradient>
</defs>
<rect width="${W}" height="${H}" fill="#FFFFFF"/>
<ellipse cx="${W / 2}" cy="${H * 0.72}" rx="${W * 0.42}" ry="${H * 0.12}" fill="url(#floor)"/>
<polygon points="${shadowPts}" fill="#000" opacity="0.28" filter="url(#blur)"/>
${drawn.map((d) => d.svg).join('\n')}
${
  label
    ? `<text x="${W / 2}" y="${H - 40}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="700" fill="#9CA3AF">${o.angle}°</text>
<text x="40" y="${H - 40}" font-family="Arial, Helvetica, sans-serif" font-size="20" letter-spacing="3" fill="#C4C7CC">DUMMY FRAME ${String(idx + 1).padStart(2, '0')}/${count}</text>`
    : ''
}
</svg>`
}
