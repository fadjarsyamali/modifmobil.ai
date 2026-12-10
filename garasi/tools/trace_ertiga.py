"""Jiplak siluet Suzuki Ertiga dari foto referensi -> garasi/ertiga_trace.js

Pakai: python garasi/tools/trace_ertiga.py   (butuh numpy, pillow, scipy)

- ref/ertiga_samping.png  : tampak samping lurus (depan menghadap kiri)
- ref/ertiga_belakang.png : tampak belakang lurus
Latar foto berupa gradasi abu-abu per baris, jadi mobil dipisahkan dari latar dengan
membandingkan tiap piksel dengan warna latar di baris yang sama.
Titik penanda (garis jendela, pilar, lampu) diukur manual dari foto, dalam piksel.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'ref'

def segment(path, thr=26):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    bg = np.median(np.concatenate([a[:, :6], a[:, -6:]], 1), axis=1)
    m = np.sqrt(((a - bg[:, None, :]) ** 2).sum(-1)) > thr
    m = nd.binary_opening(m, np.ones((5, 5)))          # buang antena tipis
    lab, n = nd.label(m)
    m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))
    return nd.binary_fill_holes(m)

# ---------------- tampak samping ----------------
S = 0.0058                 # meter per piksel (cocok dengan ban 15" & tinggi 1,67 m)
CX = 369.0                 # titik tengah antara dua as roda (piksel)
GROUND = 417.5             # garis tanah (bawah ban)
WHEEL_PX = (126.0, 612.0)  # pusat velg depan & belakang
ARCH_PX = 71               # jari-jari lengkung spatbor
SILL_PX = 374              # bawah bodi di antara roda
FRONT_BOTTOM, REAR_BOTTOM = 372, 352   # bawah bumper depan / belakang

def to_m(x, y):
    return [round((CX - x) * S, 4), round((GROUND - y) * S, 4)]

side = segment(REF / 'ertiga_samping.png')
cols = np.nonzero(side.any(0))[0]
x0, x1 = int(cols.min()), int(cols.max())
top = np.array([np.argmax(side[:, x]) for x in range(x0, x1 + 1)], float)
top = nd.gaussian_filter1d(nd.median_filter(top, 25), 4)   # buang sisa antena, haluskan tangga piksel
top_at = lambda x: float(top[int(round(x)) - x0])

def edge_rows(y_from, y_to, which):
    ys = np.arange(int(y_from), int(y_to) + 1)
    xs = np.array([(np.nonzero(side[y])[0].min() if which == 'front' else np.nonzero(side[y])[0].max()) for y in ys], float)
    xs = nd.gaussian_filter1d(xs, 7, mode='nearest')    # haluskan tepi bergerigi
    return [(xs[i], ys[i]) for i in range(0, len(ys), 6)] + [(xs[-1], ys[-1])]

# garis atas dari ujung depan ke ujung belakang (tiap 6 px)
top_line = [to_m(x, top_at(x)) for x in range(x0 + 3, x1 - 2, 8)]
front_face = [to_m(x, y) for x, y in edge_rows(top_at(x0 + 3), FRONT_BOTTOM, 'front')]
rear_face = [to_m(x, y) for x, y in edge_rows(top_at(x1 - 3), REAR_BOTTOM, 'rear')]

# penanda kaca & bodi (piksel, diukur dari foto)
COWL_X = 150                                           # pangkal kaca depan
BELT = [(150, 224), (235, 229), (400, 216), (560, 210), (645, 206)]   # garis bawah jendela
DPILLAR = [(645, 206), (668, 186), (684, 165), (692, 150)]           # tepi belakang kaca samping
ROOF_X = (330, 700)                                    # atap dari ujung atas kaca depan sampai pilar D
ROOF_BAND = 18                                         # tebal list atap di atas kaca samping (px)

def glass_top(x):
    # kaca depan sampai ke siluet; di bawah atap, kaca berhenti di bawah list atap
    return top_at(x) + (1 if x < ROOF_X[0] else ROOF_BAND)

trace = {
    'source': 'garasi/ref/ertiga_samping.png, garasi/ref/ertiga_belakang.png',
    'scale_m_per_px': S,
    'wheelX': [to_m(WHEEL_PX[0], 0)[0], to_m(WHEEL_PX[1], 0)[0]],
    'arch': {'r': round(ARCH_PX * S, 4), 'y': round((GROUND - 360) * S, 4)},
    'sillY': to_m(0, SILL_PX)[1],
    'top': top_line,
    'frontFace': front_face,
    'rearFace': rear_face,
    'cowlX': to_m(COWL_X, 0)[0],
    'belt': [to_m(x, y) for x, y in BELT],
    'dPillar': [to_m(x, y) for x, y in DPILLAR],
    'glassTop': [to_m(x, glass_top(x)) for x in range(COWL_X, DPILLAR[-1][0] + 1, 6)],
    'roofBottom': [to_m(x, top_at(x) + ROOF_BAND) for x in range(ROOF_X[0], ROOF_X[1] + 1, 6)],
    # pilar A mengikuti tepi kaca depan (dari pangkal kap ke depan atap)
    'aPillar': [to_m(x, top_at(x) + 3) for x in range(COWL_X, ROOF_X[0] + 1, 30)],
}

# ---------------- tampak belakang: lebar per ketinggian ----------------
rear = segment(REF / 'ertiga_belakang.png')
R_GROUND, R_TOP = 472, 40                              # bawah ban & atap (tanpa antena)
H = (GROUND - top.min()) * S                           # tinggi total dari tampak samping
widths = []
for y in range(R_TOP, R_GROUND - 60, 4):
    xs = np.nonzero(rear[y])[0]
    if not len(xs): continue
    widths.append((y, xs.max() - xs.min()))
w = dict(widths)
# baris spion (y 125..175) diganti interpolasi
ys = sorted(w)
good = [y for y in ys if not 125 <= y <= 175]
wmax = max(w[y] for y in good)
profile = []
for y in ys:
    val = w[y] if y in good else float(np.interp(y, good, [w[g] for g in good]))
    profile.append([round((R_GROUND - y) / (R_GROUND - R_TOP) * H, 4), round(val / wmax, 4)])
profile = sorted(profile)
smooth_w = nd.gaussian_filter1d(np.array([p[1] for p in profile]), 2.0, mode='nearest')
trace['widthByHeight'] = [[p[0], round(float(w), 4)] for p, w in zip(profile, smooth_w)][::2]  # [tinggi m, lebar relatif]

out = ROOT / 'ertiga_trace.js'
out.write_text('// Hasil garasi/tools/trace_ertiga.py — jangan diedit manual.\n'
               'export const ERTIGA_TRACE = ' + json.dumps(trace, separators=(',', ':')) + ';\n')
print('tulis', out, '| panjang %.2f m, tinggi %.2f m, wheelbase %.2f m' % (
    trace['top'][0][0] - trace['top'][-1][0], H, trace['wheelX'][0] - trace['wheelX'][1]))
