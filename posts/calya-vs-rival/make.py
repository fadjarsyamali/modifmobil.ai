"""Carousel komparasi teknis: Toyota Calya vs rival.

    python posts/calya-vs-rival/make.py

Angka di data.yaml; warna & font dari brand/brand.yaml. Hasil: out/slide_XX.jpg + preview.jpg.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from modifmobil.brand import load_brand  # noqa: E402
from modifmobil.draw import cover_crop, draw_text, text_w, wrap  # noqa: E402

B = load_brand()
W, H = B.W, B.H
D = yaml.safe_load((HERE / "data.yaml").read_text(encoding="utf-8"))
CARS = D["mobil"]
M = 64
# Palet kalem khusus post komparasi (lolos cek kontras & buta warna untuk 3 mobil).
BG, SURF, TXT, MUTED = (21, 23, 27), (31, 34, 40), (236, 237, 239), (140, 145, 154)
SOFT = (176, 181, 189)          # kicker / label sekunder
RULE = (58, 62, 70)             # garis & batang netral
ACC = B.color("accent")         # oranye brand, dipakai sangat hemat (garis kecil di header)
BAR = RULE
CAR_COL = {"calya": (74, 143, 214), "sigra": (224, 112, 63), "brio": (195, 146, 47)}
SOURCE = "SUMBER: AUTO2000, DAIHATSU.CO.ID, OTO.COM, ZIGWHEELS, GRIDOTO · DES 2026"


def disp(s):
    return B.font("display", s)


def lab(s, w="Bold"):
    return B.font("label", s, w)


def body(s, w="Regular"):
    return B.font("body", s, w)


def rp(x: float) -> str:
    return f"Rp{x:.1f} jt".replace(".", ",")


def canvas(i: int, n: int):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    draw_text(d, (M, 54), B.data["handle"].upper(), lab(26, "SemiBold"), MUTED)
    draw_text(d, (W - M, 54), f"{i:02d}/{n:02d}", lab(26, "SemiBold"), MUTED, anchor="ra")
    d.rectangle((M, 98, M + 40, 101), fill=ACC)
    return img, d


def footer(d, text=SOURCE):
    draw_text(d, (M, H - 62), text, lab(21, "Regular"), MUTED)


def title(d, y, kicker, big, size=100):
    draw_text(d, (M, y), kicker, lab(28, "SemiBold"), SOFT)
    yy = y + 46
    for line in big.split("\n"):
        draw_text(d, (M, yy), line, disp(size), TXT)
        yy += int(size * 0.9)
    return yy


def first_num(s: str):
    m = re.search(r"\d[\d.]*(?:,\d+)?", s)
    return float(m.group().replace(".", "").replace(",", ".")) if m else None


IMG_DIR = HERE / "images"
EXTS = (".jpg", ".jpeg", ".png", ".webp")


def photo_path(key: str, view: str | None = None):
    names = ([f"{key}_{view}"] if view else []) + [key, f"{key}_depan"]
    for nm in names:
        for e in EXTS:
            p = IMG_DIR / f"{nm}{e}"
            if p.exists():
                return p
    return None


def photo(key: str, w: int, h: int, view: str | None = None):
    """Foto mobil dari images/<key>_<view>.jpg (atau images/<key>.jpg), di-crop pas.
    Belum ada fotonya: kotak placeholder bertuliskan FOTO <MOBIL>."""
    p = photo_path(key, view)
    if p:
        cfg = (D.get("foto") or {}).get(p.stem, {})
        src = Image.open(p)
        focus, zoom = tuple(cfg.get("focus", (0.5, 0.55))), cfg.get("zoom", 1.0)
        if w / h <= 2.0:
            return cover_crop(src, w, h, focus=focus, zoom=zoom)
        # bidang sangat lebar: mobil utuh di kanan, latar = foto yang sama diburamkan & digelapkan
        bg = cover_crop(src, w, h, sharpen=False).resize((max(w // 10, 1), max(h // 10, 1)))
        bg = bg.filter(ImageFilter.GaussianBlur(3)).resize((w, h), Image.LANCZOS)
        bg = Image.blend(bg, Image.new("RGB", (w, h), BG), 0.78)
        cw = int(h * 1.55)
        bg.paste(cover_crop(src, cw, h, focus=focus, zoom=zoom), (w - cw, 0))
        return bg
    ph = Image.new("RGB", (w, h), (24, 24, 29))
    d = ImageDraw.Draw(ph)
    col = CAR_COL[key]
    for x in range(-h, w, 28):
        d.line((x, h, x + h, 0), fill=tuple(int(c * 0.18 + 24 * 0.82) for c in col), width=6)
    name = next(c["nama"] for c in CARS if c["key"] == key).split(" ", 1)[1].upper()
    f = disp(max(22, min(56, h // 4)))
    draw_text(d, (w / 2, h / 2), "FOTO " + name, f, MUTED, anchor="mm")
    return ph


def paste_round(img: Image.Image, ph: Image.Image, xy, r: int = 16):
    mask = Image.new("L", ph.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, ph.width - 1, ph.height - 1), radius=r, fill=255)
    img.paste(ph, (int(xy[0]), int(xy[1])), mask)


def fade(img: Image.Image, box, direction: str = "left", strength: int = 235):
    """Gelapkan sebagian foto (gradasi) supaya teks di atasnya terbaca."""
    x0, y0, x1, y1 = map(int, box)
    w, h = x1 - x0, y1 - y0
    n = w if direction == "left" else h
    ramp = []
    for i in range(n):
        t = i / max(n - 1, 1)
        ramp.append(int(strength * max(0.0, 1 - t / 0.75) ** 1.4) if direction == "left" else int(strength * t ** 1.6))
    if direction == "left":
        g = Image.new("L", (n, 1))
        g.putdata(ramp)
    else:
        g = Image.new("L", (1, n))
        g.putdata(ramp)
    g = g.resize((w, h))
    img.paste(Image.new("RGB", (w, h), BG), (x0, y0), g)



def car_header(img, d, y, x0, colw, thumb_h=150):
    for k, c in enumerate(CARS):
        x = int(x0 + k * colw)
        tw = int(colw - 12)
        paste_round(img, photo(c["key"], tw, thumb_h, "depan"), (x + 6, y), 12)
        yy = y + thumb_h + 12
        d.rectangle((x + 6, yy, x + colw - 6, yy + 6), fill=CAR_COL[c["key"]])
        name = c["nama"].split(" ", 1)[1].upper()
        draw_text(d, (x + 6, yy + 16), name, disp(50), TXT)
        draw_text(d, (x + 6, yy + 66), c["varian"], lab(24, "Regular"), MUTED)
    return y + thumb_h + 12 + 112


def spec_table(img, d, y, rows, label_w=250, thumb_h=150):
    x0 = M + label_w
    colw = (W - M - x0) / len(CARS)
    y = car_header(img, d, y, x0, colw, thumb_h)
    for r, (label, vals, best) in enumerate(rows):
        f = body(30, "Medium")
        lines = [wrap(d, v, f, colw - 22) for v in vals]
        lab_lines = wrap(d, label.upper(), lab(25, "SemiBold"), label_w - 20)
        h = max(max(len(l) for l in lines), len(lab_lines)) * 40 + 40
        if r % 2 == 0:
            d.rectangle((M, y, W - M, y + h), fill=SURF)
        nums = [first_num(v) for v in vals]
        win = None
        if best in ("high", "low") and all(n is not None for n in nums) and len(set(nums)) > 1:
            target = max(nums) if best == "high" else min(nums)
            win = {k for k, n in enumerate(nums) if n == target}
        for j, ln in enumerate(lab_lines):
            draw_text(d, (M + 16, y + 22 + j * 40), ln, lab(25, "SemiBold"), MUTED)
        for k, ls in enumerate(lines):
            x = x0 + k * colw + 6
            hi = win and k in win
            for j, ln in enumerate(ls):
                draw_text(d, (x, y + 18 + j * 40), ln, body(30, "Bold" if hi else "Medium"),
                          CAR_COL[CARS[k]["key"]] if hi else TXT)
        y += h
    draw_text(d, (M, y + 22), "Warna = unggul di baris itu (angka lebih besar).  n/a = data tidak ditemukan.",
              body(24), MUTED)
    return y


# ---------------------------------------------------------------- slides
def short(c):
    return c["nama"].split(" ", 1)[1].upper()


def s_cover(i, n):
    img, d = canvas(i, n)
    draw_text(d, (M, 140), "KOMPARASI TEKNIS LCGC 2026", lab(30, "SemiBold"), SOFT)
    draw_text(d, (M, 182), "CALYA", disp(170), TXT)
    draw_text(d, (M, 334), "VS RIVALNYA", disp(170), TXT)
    top, bottom, gap = 545, H - 110, 10
    bh = (bottom - top - gap * 2) // 3
    for k, c in enumerate(CARS):
        y = top + k * (bh + gap)
        img.paste(photo(c["key"], W, bh, "depan"), (0, y))
        fade(img, (0, y, W, y + bh), "left", 245)
        d.rectangle((0, y, 14, y + bh), fill=CAR_COL[c["key"]])
        draw_text(d, (M, y + 34), c["nama"].upper(), disp(62), TXT)
        draw_text(d, (M + 2, y + 102), c["varian"], lab(26, "Regular"), MUTED)
        draw_text(d, (M + 2, y + bh - 66), rp(c["harga"]), lab(40, "Bold"), CAR_COL[c["key"]])
    draw_text(d, (W - M, H - 92), "GESER  →", disp(48), TXT, anchor="ra")
    footer(d, "HARGA OTR JAKARTA, VARIAN MATIK TERTINGGI · FOTO: WIKIMEDIA COMMONS, CC BY-SA 4.0")
    return img


def s_twin(i, n):
    img, d = canvas(i, n)
    y = title(d, 140, "CALYA & SIGRA", "SAUDARA KEMBAR,\nBEDA MEREK", 96)
    y += 24
    pw, ph = (W - 2 * M - 20) // 2, 330
    for k, c in enumerate(CARS[:2]):
        x = M + k * (pw + 20)
        paste_round(img, photo(c["key"], pw, ph, "depan"), (x, y))
        fade(img, (x, y + ph - 120, x + pw, y + ph), "bottom", 230)
        d.rectangle((x, y + ph - 8, x + pw, y + ph), fill=CAR_COL[c["key"]])
        draw_text(d, (x + 24, y + ph - 80), short(c), disp(60), TXT)
    d.ellipse((W / 2 - 44, y + ph / 2 - 44, W / 2 + 44, y + ph / 2 + 44), fill=BG, outline=TXT, width=3)
    draw_text(d, (W / 2, y + ph / 2 + 2), "=", disp(70), TXT, anchor="mm")
    y += ph + 44
    blocks = [
        ("SAMA PERSIS", TXT, ["Dibuat Daihatsu di platform yang sama",
                             "Mesin 1.2L 88 PS / 108 Nm, transmisi & kaki-kaki",
                             "Bodi 4.110 x 1.655 x 1.600 mm, 7 kursi"]),
        ("YANG BEDA", TXT, ["Wajah, warna & fitur kabin",
                            "Sigra 1.2 R facelift: head unit 7\" Android Auto & CarPlay",
                            "Sigra 1.2 R AT Rp7,2 jt lebih murah dari Calya G AT"]),
    ]
    for head, col, items in blocks:
        draw_text(d, (M, y), head, lab(30, "Bold"), col)
        y += 48
        for it in items:
            ls = wrap(d, it, body(29), W - 2 * M - 40)
            d.ellipse((M + 4, y + 15, M + 13, y + 24), fill=SOFT)
            for ln in ls:
                draw_text(d, (M + 32, y), ln, body(29), TXT)
                y += 40
            y += 6
        y += 22
    footer(d)
    return img


TH = {"mesin": 110}


def s_table(key, kicker, big):
    def fn(i, n):
        img, d = canvas(i, n)
        y = title(d, 140, kicker, big, 96)
        yy = spec_table(img, d, y + 24, D[key], thumb_h=TH.get(key, 150)) + 80
        note = D.get(key + "_sama")
        if note:
            ls = wrap(d, note, body(28, "Medium"), W - 2 * M - 70)
            d.rounded_rectangle((M, yy, W - M, yy + 44 + len(ls) * 40), radius=16, fill=SURF)
            for j, ln in enumerate(ls):
                draw_text(d, (M + 36, yy + 22 + j * 40), ln, body(28, "Medium"), TXT)
        footer(d)
        return img
    return fn


def s_size(i, n):
    img, d = canvas(i, n)
    y = title(d, 140, "UKURAN BODI", "CALYA LEBIH\nPANJANG 31,5 CM", 96)
    dims = {"calya": (4110, 2525), "sigra": (4110, 2525), "brio": (3795, 2405)}
    tw, th = 300, 200
    x0 = M + tw + 30
    full = W - M - x0
    y += 40
    for c in CARS:
        L, wb = dims[c["key"]]
        col = CAR_COL[c["key"]]
        paste_round(img, photo(c["key"], tw, th, "depan"), (M, y), 12)
        draw_text(d, (x0, y), short(c), disp(52), TXT)
        for j, (lbl, v) in enumerate((("PANJANG", L), ("SUMBU RODA", wb))):
            by = y + 70 + j * 66
            bw = full * v / 4110
            d.rounded_rectangle((x0, by, x0 + bw, by + 40), radius=4, fill=col if j == 0 else BAR)
            draw_text(d, (x0 + 14, by + 20), lbl, lab(22, "SemiBold"), BG if j == 0 else TXT, anchor="lm")
            draw_text(d, (x0 + bw - 14, by + 20), f"{v:,} mm".replace(",", "."), lab(26, "Bold"),
                      BG if j == 0 else TXT, anchor="rm")
        y += th + 46
    ls = wrap(d, "Bodi & sumbu roda lebih panjang = muat 3 baris kursi. Brio 31,5 cm lebih pendek, "
                 "tapi 2,5 cm lebih lebar (1.680 vs 1.655 mm).", body(28), W - 2 * M)
    for ln in ls:
        draw_text(d, (M, y), ln, body(28), TXT)
        y += 40
    footer(d)
    return img


def s_variants(i, n):
    img, d = canvas(i, n)
    y = title(d, 140, "HARGA OTR JAKARTA", "HARGA SEMUA\nVARIAN", 96)
    y += 34
    gap = 20
    cw = (W - 2 * M - 2 * gap) // 3
    ph = 190
    pick = {c["key"]: c["varian"] for c in CARS}
    for k, c in enumerate(CARS):
        x = M + k * (cw + gap)
        col = CAR_COL[c["key"]]
        rows = D["varian_harga"][c["key"]]
        card_h = ph + 120 + len(max(D["varian_harga"].values(), key=len)) * 58 + 20
        d.rounded_rectangle((x, y, x + cw, y + card_h), radius=14, fill=SURF)
        paste_round(img, photo(c["key"], cw, ph, "depan"), (x, y), 14)
        d.rectangle((x, y + ph, x + cw, y + ph + 4), fill=col)
        draw_text(d, (x + 20, y + ph + 22), short(c), disp(46), TXT)
        lo, hi = rows[0][1], max(v for _, v in rows)
        draw_text(d, (x + 20, y + ph + 74), f"{rp(min(v for _, v in rows))} – {rp(hi)}", lab(21, "Regular"), MUTED)
        ry = y + ph + 120
        for name, v in rows:
            sel = str(name) == pick[c["key"]]
            if sel:
                d.rounded_rectangle((x + 10, ry - 8, x + cw - 10, ry + 44), radius=8, outline=col, width=2)
            f = body(24, "Bold" if sel else "Regular")
            draw_text(d, (x + 22, ry + 18), str(name), f, TXT if sel else SOFT, anchor="lm")
            draw_text(d, (x + cw - 22, ry + 18), rp(v).replace(" jt", ""), f, TXT, anchor="rm")
            ry += 58
    y += card_h + 30
    draw_text(d, (M, y), "Kotak = varian yang dibandingkan di carousel ini. Harga dalam juta rupiah.",
              body(24), MUTED)
    footer(d, "HARGA: AUTO2000, ZIGWHEELS (CALYA) · DAIHATSU.CO.ID (SIGRA) · ZIGWHEELS, GRIDOTO (BRIO) · DES 2026")
    return img


def s_verdict(i, n):
    img, d = canvas(i, n)
    y = title(d, 140, "KESIMPULAN", "PILIH YANG MANA?", 96)
    y += 24
    picks = [
        ("calya", "PILIH CALYA", "Mau 7 kursi berlogo Toyota & jaringan bengkel Toyota. "
                                 "Teknisnya sama dengan Sigra."),
        ("sigra", "PILIH SIGRA", "Mau 7 kursi paling hemat, plus head unit Android Auto & CarPlay "
                                 "di 1.2 R facelift."),
        ("brio", "PILIH BRIO SATYA", "Jarang bawa lebih dari 5 orang. Torsi sedikit lebih besar, CVT, "
                                     "gampang parkir."),
    ]
    ch = (H - 120 - y - 2 * 20) // 3
    pw = 380
    for key, head, txt in picks:
        d.rounded_rectangle((M, y, W - M, y + ch), radius=16, fill=SURF)
        paste_round(img, photo(key, pw, ch, "depan"), (W - M - pw, y), 16)
        fade(img, (W - M - pw, y, W - M - pw + 140, y + ch), "left", 255)
        d.rounded_rectangle((M, y, M + 12, y + ch), radius=6, fill=CAR_COL[key])
        draw_text(d, (M + 40, y + 28), head, disp(56), CAR_COL[key])
        yy = y + 100
        for ln in wrap(d, txt, body(27), W - 2 * M - pw - 60):
            draw_text(d, (M + 40, yy), ln, body(27), TXT)
            yy += 38
        y += ch + 20
    footer(d)
    return img


def s_cta(i, n):
    img, d = canvas(i, n)
    draw_text(d, (M, 150), "GILIRAN KAMU", lab(30, "SemiBold"), SOFT)
    y = 196
    for line in ("BUDGET RP190 JUTA,", "PILIH MANA?"):
        draw_text(d, (M, y), line, disp(126), TXT)
        y += 116
    y += 40
    pw, ph = (W - 2 * M - 40) // 3, 330
    for k, c in enumerate(CARS):
        x = M + k * (pw + 20)
        paste_round(img, photo(c["key"], pw, ph, "depan"), (x, y), 14)
        fade(img, (x, y + ph - 110, x + pw, y + ph), "bottom", 235)
        draw_text(d, (x + pw / 2, y + ph - 44), short(c), disp(46), TXT, anchor="mm")
        d.rounded_rectangle((x, y + ph - 8, x + pw, y + ph), radius=3, fill=CAR_COL[c["key"]])
    y += ph + 60
    for line in ("Jawab di komentar.", "Save & share ke yang lagi cari mobil keluarga."):
        draw_text(d, (M, y), line, body(32, "Medium"), TXT)
        y += 48
    d.rounded_rectangle((M, H - 290, W - M, H - 160), radius=12, outline=TXT, width=3)
    draw_text(d, (W / 2, H - 225), "FOLLOW " + B.data["handle"].upper(), disp(72), TXT, anchor="mm")
    footer(d, "FOTO: ALEX NEMAN, ANDRA FEBRIAN / WIKIMEDIA COMMONS, CC BY-SA 4.0")
    return img


SLIDES = [s_cover, s_twin,
          s_table("mesin", "DAPUR PACU", "MESIN & TRANSMISI"),
          s_size,
          s_table("kaki", "DIMENSI, SASIS & KABIN", "DATA LENGKAP"),
          s_variants, s_verdict, s_cta]


def main():
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    imgs = []
    for k, fn in enumerate(SLIDES, 1):
        im = fn(k, len(SLIDES))
        im.save(out / f"slide_{k:02d}.jpg", quality=94)
        imgs.append(im)
    tw, th, cols = 360, 450, 5
    rows = -(-len(imgs) // cols)
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 12, rows * th + (rows + 1) * 12), (30, 30, 34))
    for k, im in enumerate(imgs):
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (12 + (k % cols) * (tw + 12), 12 + (k // cols) * (th + 12)))
    sheet.save(out / "preview.jpg", quality=90)
    print(f"{len(imgs)} slide -> {out}")


if __name__ == "__main__":
    main()
