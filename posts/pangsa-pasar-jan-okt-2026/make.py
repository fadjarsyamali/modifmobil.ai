"""Carousel data: pangsa pasar mobil Indonesia (wholesales GAIKINDO).

    python posts/pangsa-pasar-jan-okt-2026/make.py

Angka di data.yaml; warna & font dari brand/brand.yaml. Hasil: out/slide_XX.jpg + preview.jpg.
"""
from __future__ import annotations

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
TOTAL = D["total"]
M = 72  # margin
BG, SURF, TXT, MUTED = B.color("bg"), B.color("surface"), B.color("text"), B.color("muted")
ACC, LIME = B.color("accent"), B.color("accent2")
BAR = (78, 78, 88)  # bar netral (bukan sorotan)


def num(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def pct(x: float, d: int = 1) -> str:
    return f"{x:.{d}f}".replace(".", ",") + "%"


def share(n: int) -> float:
    return n / TOTAL * 100


def disp(s):
    return B.font("display", s)


def lab(s, w="Bold"):
    return B.font("label", s, w)


def body(s, w="Regular"):
    return B.font("body", s, w)


def canvas(i: int, n: int):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    draw_text(d, (M, 54), B.data["handle"].upper(), lab(26, "SemiBold"), MUTED)
    draw_text(d, (W - M, 54), f"{i:02d}/{n:02d}", lab(26, "SemiBold"), LIME, anchor="ra")
    d.rectangle((M, 98, M + 56, 104), fill=ACC)
    return img, d


def footer(d, text="SUMBER: GAIKINDO (WHOLESALES), " + D["periode"]):
    draw_text(d, (M, H - 66), text, lab(22, "Regular"), MUTED)


def title(d, y, kicker, big, size=104):
    draw_text(d, (M, y), kicker, lab(30, "SemiBold"), ACC)
    yy = y + 46
    for line in big.split("\n"):
        draw_text(d, (M, yy), line, disp(size), TXT)
        yy += int(size * 0.9)
    return yy


# ---------------------------------------------------------------- slides
def s_cover(i, n):
    img, d = canvas(i, n)
    draw_text(d, (M, 200), "PANGSA PASAR MOBIL INDONESIA", lab(34, "SemiBold"), ACC)
    y = 250
    for line in ("SIAPA RAJA", "JALANAN RI?"):
        draw_text(d, (M, y), line, disp(190), TXT)
        y += 170
    # hero number
    y += 90
    d.rounded_rectangle((M, y, W - M, y + 330), radius=18, fill=SURF)
    draw_text(d, (M + 44, y + 40), "MOBIL TERJUAL KE DILER", lab(28, "SemiBold"), MUTED)
    draw_text(d, (M + 40, y + 84), num(TOTAL), disp(170), LIME)
    draw_text(d, (M + 44, y + 250), D["periode"] + "  ·  WHOLESALES GAIKINDO", lab(28, "Regular"), TXT)
    draw_text(d, (W - M, H - 130), "GESER  →", disp(64), ACC, anchor="ra")
    footer(d)
    return img


def s_top10(i, n):
    img, d = canvas(i, n)
    y = title(d, 150, "10 MEREK TERLARIS · UNIT & PANGSA PASAR", "TOYOTA MASIH\nNOMOR SATU", 100)
    rows = D["merek"]
    top = y + 40
    rh = (H - 150 - top) / len(rows)
    bar_x0 = M + 370
    bar_max = W - M - 210 - bar_x0
    mx = rows[0]["unit"]
    for k, r in enumerate(rows):
        cy = top + rh * k + rh / 2
        hi = k == 0
        draw_text(d, (M, cy), f"{k + 1:>2}", lab(30, "Bold"), LIME if hi else MUTED, anchor="lm")
        draw_text(d, (M + 50, cy), r["nama"].upper(), lab(30, "SemiBold"), TXT, anchor="lm")
        bw = max(8, bar_max * r["unit"] / mx)
        bh = min(40, rh * 0.5)
        d.rounded_rectangle((bar_x0, cy - bh / 2, bar_x0 + bw, cy + bh / 2), radius=4, fill=ACC if hi else BAR)
        draw_text(d, (bar_x0 + bw + 16, cy - 2), pct(share(r["unit"])), lab(32, "Bold"), TXT, anchor="ls")
        draw_text(d, (bar_x0 + bw + 16, cy + 4), num(r["unit"]) + " unit", body(20), MUTED, anchor="la")
    footer(d, f"PANGSA DARI TOTAL {num(TOTAL)} UNIT · GAIKINDO WHOLESALES, {D['periode']}")
    return img


def s_duo(i, n):
    img, d = canvas(i, n)
    t, dh = D["merek"][0], D["merek"][1]
    other10 = sum(r["unit"] for r in D["merek"][2:])
    rest = TOTAL - t["unit"] - dh["unit"] - other10
    duo = share(t["unit"] + dh["unit"])
    y = title(d, 150, "TOYOTA + DAIHATSU", "HAMPIR SEPARUH\nPASAR", 110)
    draw_text(d, (M - 6, y + 30), pct(duo), disp(300), ACC)
    draw_text(d, (M, y + 330), "dari semua mobil baru yang dikirim ke diler dipegang dua merek ini.", body(30), TXT)
    # 100% bar
    segs = [("TOYOTA", t["unit"], ACC), ("DAIHATSU", dh["unit"], (255, 140, 90)),
            ("MEREK 3–10", other10, BAR), ("LAINNYA", rest, (50, 50, 58))]
    by, bh = y + 430, 96
    x = M
    full = W - 2 * M
    for k, (name, u, col) in enumerate(segs):
        w = full * u / TOTAL
        x1 = x + w - (2 if k < len(segs) - 1 else 0)
        d.rounded_rectangle((x, by, x1, by + bh), radius=4, fill=col)
        x += w
    # legend rows
    ly = by + bh + 50
    for name, u, col in segs:
        d.rounded_rectangle((M, ly + 4, M + 28, ly + 32), radius=4, fill=col)
        draw_text(d, (M + 48, ly), name, lab(30, "SemiBold"), TXT)
        draw_text(d, (W - M, ly), f"{pct(share(u))}   ·   {num(u)} unit", lab(30, "Regular"), TXT, anchor="ra")
        ly += 56
    footer(d)
    return img


def s_origin(i, n):
    img, d = canvas(i, n)
    jp = [r for r in D["merek"] if r["asal"] == "Jepang"]
    cn = [r for r in D["merek"] if r["asal"] == "China"]
    y = title(d, 150, "ASAL MEREK DI 10 BESAR", "JEPANG VS\nCHINA", 130)
    for k, (label, grp, col) in enumerate(((f"{len(jp)} MEREK JEPANG", jp, ACC), (f"{len(cn)} MEREK CHINA", cn, LIME))):
        top = y + 50 + k * 420
        d.rounded_rectangle((M, top, W - M, top + 380), radius=18, fill=SURF)
        u = sum(r["unit"] for r in grp)
        draw_text(d, (M + 40, top + 36), label, lab(32, "SemiBold"), MUTED)
        draw_text(d, (M + 36, top + 76), pct(share(u)), disp(180), col)
        draw_text(d, (W - M - 40, top + 150), num(u) + " unit", lab(34, "SemiBold"), TXT, anchor="ra")
        names = " · ".join(r["nama"] for r in grp)
        yy = top + 270
        for line in wrap(d, names, body(26), W - 2 * M - 80):
            draw_text(d, (M + 40, yy), line, body(26), TXT)
            yy += 36
    footer(d, f"PANGSA DARI TOTAL PASAR · GAIKINDO WHOLESALES, {D['periode']}")
    return img


def s_trend(i, n):
    img, d = canvas(i, n)
    y = title(d, 150, "PANGSA PASAR: DULU VS SEKARANG", "YANG NAIK,\nYANG TURUN", 104)
    rows = D["pembanding"]
    full = W - 2 * M
    scale = full / 60  # 60% = lebar penuh
    top = y + 20
    for k, r in enumerate(rows):
        ry = top + k * 285
        up = r["kini"] > r["dulu"]
        draw_text(d, (M, ry), r["nama"].upper(), disp(70), TXT)
        delta = r["kini"] - r["dulu"]
        sign = "▲ +" if up else "▼ "
        draw_text(d, (W - M, ry + 8), f"{sign}{pct(delta)} poin".replace("-", "−"), lab(36, "Bold"), LIME if up else ACC, anchor="ra")
        for j, (lbl, v, col) in enumerate((("DULU", r["dulu"], BAR), ("KINI", r["kini"], LIME if up else ACC))):
            by = ry + 92 + j * 62
            draw_text(d, (M, by + 22), lbl, lab(24, "SemiBold"), MUTED, anchor="lm")
            x0 = M + 90
            d.rounded_rectangle((x0, by, x0 + max(8, v * scale * 0.82), by + 44), radius=4, fill=col)
            draw_text(d, (x0 + v * scale * 0.82 + 14, by + 22), pct(v), lab(30, "Bold"), TXT, anchor="lm")
        draw_text(d, (M, ry + 222), r["ket"], body(22), MUTED)
    footer(d, "SUMBER: GAIKINDO VIA TEMPO, BISNIS.COM, OTO.COM · PERIODE BEDA DITULIS DI TIAP BARIS")
    return img


def s_split(i, n):
    img, d = canvas(i, n)
    y = title(d, 150, "JENIS KENDARAAN", "PENUMPANG\nVS NIAGA", 130)
    p, c = D["penumpang"], D["niaga"]
    for k, (name, u, col, note) in enumerate((("MOBIL PENUMPANG", p, ACC, "MPV, SUV, hatchback, sedan, EV"),
                                              ("KENDARAAN NIAGA", c, BAR, "pikap, truk, bus"))):
        top = y + 60 + k * 400
        draw_text(d, (M, top), name, lab(34, "SemiBold"), MUTED)
        draw_text(d, (M - 4, top + 40), pct(share(u)), disp(200), TXT if k else ACC)
        draw_text(d, (W - M, top + 120), num(u) + " unit", lab(36, "SemiBold"), TXT, anchor="ra")
        draw_text(d, (W - M, top + 170), note, body(26), MUTED, anchor="ra")
        d.rounded_rectangle((M, top + 250, W - M, top + 290), radius=4, fill=(40, 40, 46))
        d.rounded_rectangle((M, top + 250, M + (W - 2 * M) * u / TOTAL, top + 290), radius=4, fill=col)
    footer(d)
    return img


def s_cta(i, n):
    img, d = canvas(i, n)
    draw_text(d, (M, 200), "GILIRAN KAMU", lab(34, "SemiBold"), ACC)
    y = 250
    for line in ("GARASI KAMU", "TIM MANA?"):
        draw_text(d, (M, y), line, disp(170), TXT)
        y += 155
    opts = ["TOYOTA", "DAIHATSU", "SUZUKI", "MITSUBISHI", "BYD", "HONDA", "JAECOO", "LAINNYA"]
    y += 60
    x = M
    for o in opts:
        f = lab(34, "SemiBold")
        w = text_w(d, o, f) + 48
        if x + w > W - M:
            x, y = M, y + 84
        d.rounded_rectangle((x, y, x + w, y + 64), radius=32, outline=ACC, width=3)
        draw_text(d, (x + w / 2, y + 32), o, f, TXT, anchor="mm")
        x += w + 18
    y += 150
    for line in ("Tulis mereknya di komentar.", "Save buat referensi, share ke grup mobil kamu."):
        draw_text(d, (M, y), line, body(34, "Medium"), TXT)
        y += 52
    d.rounded_rectangle((M, H - 300, W - M, H - 160), radius=18, fill=ACC)
    draw_text(d, (W / 2, H - 230), "FOLLOW " + B.data["handle"].upper(), disp(84), BG, anchor="mm")
    footer(d, "DATA: GAIKINDO (WHOLESALES PABRIK → DILER), " + D["periode"])
    return img


SLIDES = [s_cover, s_top10, s_duo, s_origin, s_trend, s_split, s_cta]


def main():
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    imgs = []
    for k, fn in enumerate(SLIDES, 1):
        im = fn(k, len(SLIDES))
        im.save(out / f"slide_{k:02d}.jpg", quality=94)
        imgs.append(im)
    tw, th = 360, 450
    cols = 4
    rows = -(-len(imgs) // cols)
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 12, rows * th + (rows + 1) * 12), (30, 30, 34))
    for k, im in enumerate(imgs):
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (12 + (k % cols) * (tw + 12), 12 + (k // cols) * (th + 12)))
    sheet.save(out / "preview.jpg", quality=90)
    print(f"{len(imgs)} slide -> {out}")


if __name__ == "__main__":
    main()
