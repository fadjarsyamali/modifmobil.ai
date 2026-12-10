"""Carousel komparasi teknis: Toyota Calya vs rival.

    python posts/calya-vs-rival/make.py

Angka di data.yaml; warna & font dari brand/brand.yaml. Hasil: out/slide_XX.jpg + preview.jpg.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from modifmobil.brand import load_brand  # noqa: E402
from modifmobil.draw import draw_text, text_w, wrap  # noqa: E402

B = load_brand()
W, H = B.W, B.H
D = yaml.safe_load((HERE / "data.yaml").read_text(encoding="utf-8"))
CARS = D["mobil"]
M = 64
BG, SURF, TXT, MUTED = B.color("bg"), B.color("surface"), B.color("text"), B.color("muted")
ACC, LIME = B.color("accent"), B.color("accent2")
CAR_COL = {"calya": ACC, "sigra": LIME, "brio": (120, 190, 255)}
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
    draw_text(d, (W - M, 54), f"{i:02d}/{n:02d}", lab(26, "SemiBold"), LIME, anchor="ra")
    d.rectangle((M, 98, M + 56, 104), fill=ACC)
    return img, d


def footer(d, text=SOURCE):
    draw_text(d, (M, H - 62), text, lab(21, "Regular"), MUTED)


def title(d, y, kicker, big, size=100):
    draw_text(d, (M, y), kicker, lab(30, "SemiBold"), ACC)
    yy = y + 46
    for line in big.split("\n"):
        draw_text(d, (M, yy), line, disp(size), TXT)
        yy += int(size * 0.9)
    return yy


def first_num(s: str):
    m = re.search(r"\d[\d.]*(?:,\d+)?", s)
    return float(m.group().replace(".", "").replace(",", ".")) if m else None


def car_header(d, y, x0, colw):
    for k, c in enumerate(CARS):
        x = x0 + k * colw
        d.rectangle((x + 6, y, x + colw - 6, y + 6), fill=CAR_COL[c["key"]])
        name = c["nama"].split(" ", 1)[1].upper()
        draw_text(d, (x + 6, y + 18), name, disp(54), TXT)
        draw_text(d, (x + 6, y + 72), c["varian"], lab(24, "Regular"), MUTED)
    return y + 122


def spec_table(d, y, rows, label_w=250):
    x0 = M + label_w
    colw = (W - M - x0) / len(CARS)
    y = car_header(d, y, x0, colw)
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
def s_cover(i, n):
    img, d = canvas(i, n)
    draw_text(d, (M, 190), "KOMPARASI TEKNIS LCGC 2026", lab(34, "SemiBold"), ACC)
    y = 240
    for line in ("CALYA", "VS RIVALNYA"):
        draw_text(d, (M, y), line, disp(200), TXT)
        y += 178
    y += 70
    for c in CARS:
        d.rounded_rectangle((M, y, W - M, y + 150), radius=16, fill=SURF)
        d.rounded_rectangle((M, y, M + 14, y + 150), radius=6, fill=CAR_COL[c["key"]])
        draw_text(d, (M + 44, y + 26), c["nama"].upper(), disp(64), TXT)
        draw_text(d, (M + 46, y + 98), c["varian"], lab(26, "Regular"), MUTED)
        draw_text(d, (W - M - 36, y + 75), rp(c["harga"]), lab(40, "Bold"), CAR_COL[c["key"]], anchor="rm")
        y += 170
    draw_text(d, (W - M, H - 120), "GESER  →", disp(60), ACC, anchor="ra")
    footer(d, "HARGA OTR JAKARTA, VARIAN MATIK TERTINGGI · BISA BEDA PER DEALER")
    return img


def s_twin(i, n):
    img, d = canvas(i, n)
    y = title(d, 150, "CALYA & SIGRA", "SAUDARA KEMBAR,\nBEDA MEREK", 104)
    y += 30
    blocks = [
        ("SAMA PERSIS", ACC, ["Dibuat Daihatsu di platform yang sama, Toyota menjualnya sebagai Calya",
                             "Mesin 1.2L 88 PS / 108 Nm, transmisi, kaki-kaki",
                             "Dimensi 4.110 x 1.655 x 1.600 mm, 7 kursi"]),
        ("YANG BEDA", LIME, ["Wajah, warna dan fitur kabin tiap varian",
                            "Sigra facelift 1.2 R: head unit 7\" Android Auto & Apple CarPlay",
                            "Harga: Sigra 1.2 R AT Rp7,2 jt lebih murah dari Calya G AT"]),
        ("RIVAL BEDA KUBU", CAR_COL["brio"], ["Honda Brio Satya: harga mirip, tapi hatchback 5 kursi",
                                              "Mesin SOHC i-VTEC + transmisi CVT"]),
    ]
    for head, col, items in blocks:
        draw_text(d, (M, y), head, lab(32, "Bold"), col)
        y += 54
        for it in items:
            ls = wrap(d, it, body(33), W - 2 * M - 40)
            d.ellipse((M + 2, y + 15, M + 16, y + 29), fill=col)
            for ln in ls:
                draw_text(d, (M + 34, y), ln, body(33), TXT)
                y += 46
            y += 10
        y += 26
    footer(d)
    return img


def s_table(key, kicker, big):
    def fn(i, n):
        img, d = canvas(i, n)
        y = title(d, 150, kicker, big, 100)
        yy = spec_table(d, y + 40, D[key]) + 90
        note = D.get(key + "_sama")
        if note:
            ls = wrap(d, note, body(30, "Medium"), W - 2 * M - 70)
            d.rounded_rectangle((M, yy, W - M, yy + 50 + len(ls) * 44), radius=16, fill=SURF)
            for j, ln in enumerate(ls):
                draw_text(d, (M + 36, yy + 26 + j * 44), ln, body(30, "Medium"), TXT)
        footer(d)
        return img
    return fn


def s_size(i, n):
    img, d = canvas(i, n)
    y = title(d, 150, "UKURAN BODI", "CALYA LEBIH\nPANJANG 31,5 CM", 100)
    vals = {"Panjang": [4110, 4110, 3795], "Jarak sumbu roda": [2525, 2525, 2405]}
    mx = 4110
    x0 = M + 210
    full = W - M - x0 - 150
    y += 60
    for label, vs in vals.items():
        draw_text(d, (M, y), label.upper(), lab(30, "SemiBold"), MUTED)
        y += 54
        for k, c in enumerate(CARS):
            draw_text(d, (M, y + 22), c["nama"].split(" ", 1)[1].upper(), lab(26, "SemiBold"), TXT, anchor="lm")
            w = full * vs[k] / mx
            d.rounded_rectangle((x0, y, x0 + w, y + 44), radius=4, fill=CAR_COL[c["key"]])
            draw_text(d, (x0 + w + 14, y + 22), f"{vs[k]:,} mm".replace(",", "."), lab(28, "Bold"), TXT, anchor="lm")
            y += 62
        y += 40
    y += 10
    ls = wrap(d, "Bodi lebih panjang + sumbu roda lebih jauh = muat 3 baris kursi. Brio lebih pendek "
                 "dan lebih lebar 2,5 cm: lebih lincah di kota, tapi cuma 5 kursi.", body(30), W - 2 * M)
    for ln in ls:
        draw_text(d, (M, y), ln, body(30), TXT)
        y += 44
    footer(d)
    return img


def s_price(i, n):
    img, d = canvas(i, n)
    y = title(d, 150, "HARGA OTR JAKARTA", "HARGA PER\nKURSI", 110)
    seats = {"calya": 7, "sigra": 7, "brio": 5}
    per = [c["harga"] / seats[c["key"]] for c in CARS]
    mx = max(per)
    x0 = M + 210
    full = W - M - x0 - 210
    y += 70
    for k, c in enumerate(CARS):
        draw_text(d, (M, y), c["nama"].split(" ", 1)[1].upper(), disp(56), TXT)
        draw_text(d, (M, y + 58), f"{rp(c['harga'])} / {seats[c['key']]} kursi", lab(24, "Regular"), MUTED)
        w = full * per[k] / mx
        d.rounded_rectangle((x0 + 80, y + 10, x0 + 80 + w, y + 70), radius=4, fill=CAR_COL[c["key"]])
        draw_text(d, (x0 + 80 + w + 16, y + 40), rp(per[k]), lab(36, "Bold"), TXT, anchor="lm")
        y += 150
    y += 30
    d.rounded_rectangle((M, y, W - M, y + 170), radius=16, fill=SURF)
    ls = wrap(d, f"Per kursi, Sigra paling murah ({rp(per[1])}). Brio Satya E CVT "
                 f"{rp(per[2] - per[0])} lebih mahal per kursi dari Calya.", body(30, "Medium"), W - 2 * M - 70)
    yy = y + 36
    for ln in ls:
        draw_text(d, (M + 36, yy), ln, body(30, "Medium"), TXT)
        yy += 44
    footer(d, "HARGA OTR JAKARTA DES 2026 (AUTO2000, DAIHATSU.CO.ID, MOLADIN) · BISA BEDA PER DEALER")
    return img


def s_verdict(i, n):
    img, d = canvas(i, n)
    y = title(d, 150, "KESIMPULAN", "PILIH YANG\nMANA?", 110)
    y += 30
    picks = [
        ("calya", "PILIH CALYA", "Mau 7 kursi dengan logo Toyota dan jaringan bengkel Toyota. "
                                 "Teknisnya sama dengan Sigra, bedanya di tampilan dan harga."),
        ("sigra", "PILIH SIGRA", "Mau 7 kursi paling hemat. Varian 1.2 R facelift sudah dapat head unit "
                                 "Android Auto & Apple CarPlay, harganya lebih murah dari Calya G AT."),
        ("brio", "PILIH BRIO SATYA", "Jarang bawa lebih dari 5 orang. Torsi sedikit lebih besar, CVT, "
                                     "bodi pendek yang gampang parkir."),
    ]
    for key, head, txt in picks:
        ls = wrap(d, txt, body(28), W - 2 * M - 70)
        h = 80 + len(ls) * 40 + 20
        d.rounded_rectangle((M, y, W - M, y + h), radius=16, fill=SURF)
        d.rounded_rectangle((M, y, M + 12, y + h), radius=6, fill=CAR_COL[key])
        draw_text(d, (M + 40, y + 24), head, disp(54), CAR_COL[key])
        yy = y + 86
        for ln in ls:
            draw_text(d, (M + 40, yy), ln, body(28), TXT)
            yy += 40
        y += h + 22
    footer(d)
    return img


def s_cta(i, n):
    img, d = canvas(i, n)
    draw_text(d, (M, 200), "GILIRAN KAMU", lab(34, "SemiBold"), ACC)
    y = 250
    for line in ("KALAU BUDGET", "RP190 JUTA,", "PILIH MANA?"):
        draw_text(d, (M, y), line, disp(150), TXT)
        y += 138
    y += 50
    x = M
    for c in CARS:
        o = c["nama"].split(" ", 1)[1].upper()
        f = lab(36, "SemiBold")
        w = text_w(d, o, f) + 56
        d.rounded_rectangle((x, y, x + w, y + 70), radius=35, outline=CAR_COL[c["key"]], width=3)
        draw_text(d, (x + w / 2, y + 35), o, f, TXT, anchor="mm")
        x += w + 20
    y += 140
    for line in ("Jawab di komentar.", "Save buat bahan pertimbangan, share ke yang lagi cari mobil."):
        draw_text(d, (M, y), line, body(32, "Medium"), TXT)
        y += 50
    d.rounded_rectangle((M, H - 300, W - M, H - 160), radius=18, fill=ACC)
    draw_text(d, (W / 2, H - 230), "FOLLOW " + B.data["handle"].upper(), disp(84), BG, anchor="mm")
    footer(d)
    return img


SLIDES = [s_cover, s_twin,
          s_table("mesin", "DAPUR PACU", "MESIN &\nTRANSMISI"),
          s_size,
          s_table("kaki", "DIMENSI, SASIS & KABIN", "DATA\nLENGKAP"),
          s_price, s_verdict, s_cta]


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
