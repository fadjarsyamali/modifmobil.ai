"""Brand kit assets: profile picture, story-highlight covers, brand guideline sheet."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .brand import ROOT, Brand
from .draw import draw_text, fit_font, text_w

HIGHLIGHTS = ["BEFORE AFTER", "JDM", "STANCE", "OFFROAD", "REQUEST", "TIPS"]


def _wordmark(d: ImageDraw.ImageDraw, b: Brand, xy, size: int, anchor_center=False):
    f = b.font("display", size)
    main, dot, tail = b.data["name"].partition(".")
    w = text_w(d, main + dot + tail, f)
    x, y = xy
    if anchor_center:
        x -= w // 2
    draw_text(d, (x, y), main, f, fill=b.color("text"))
    draw_text(d, (x + text_w(d, main, f), y), dot + tail, f, fill=b.color("accent"))


def profile_picture(b: Brand, size: int = 1080) -> Image.Image:
    img = Image.new("RGB", (size, size), b.color("bg"))
    d = ImageDraw.Draw(img)
    # monogram "MM" with a slanted nitro stripe (= before/after seam)
    c = size // 2
    d.ellipse((size * .06, size * .06, size * .94, size * .94), outline=b.color("accent"), width=size // 40)
    f = b.font("display", int(size * .46))
    draw_text(d, (c, c - size * .04), "MM", f, fill=b.color("text"), anchor="mm")
    d.polygon([(size * .2, size * .70), (size * .8, size * .62), (size * .8, size * .655), (size * .2, size * .735)],
              fill=b.color("accent"))
    draw_text(d, (c, size * .79), ".AI", b.font("display", int(size * .12)), fill=b.color("accent2"), anchor="mm")
    return img


def highlight_cover(b: Brand, label: str, size: int = 1080) -> Image.Image:
    img = Image.new("RGB", (size, size), b.color("bg"))
    d = ImageDraw.Draw(img)
    d.ellipse((size * .1, size * .1, size * .9, size * .9), fill=b.color("surface"))
    f = fit_font(d, label, lambda s: b.font("display", s), int(size * .62), int(size * .22), 40)
    draw_text(d, (size / 2, size / 2), label, f, fill=b.color("text"), anchor="mm")
    d.rectangle((size * .38, size * .66, size * .62, size * .675), fill=b.color("accent"))
    return img


def brand_sheet(b: Brand) -> Image.Image:
    W, H = 1600, 1000
    img = Image.new("RGB", (W, H), b.color("bg"))
    d = ImageDraw.Draw(img)
    _wordmark(d, b, (80, 60), 120)
    draw_text(d, (80, 200), b.data["tagline"], b.font("body", 36, "Medium"), fill=b.color("muted"))
    draw_text(d, (80, 250), b.data["handle"], b.font("body", 36, "Bold"), fill=b.color("accent2"))

    draw_text(d, (80, 340), "WARNA", b.font("label", 30, "SemiBold"), fill=b.color("accent"))
    x = 80
    for name, hexv in b.data["colors"].items():
        d.rounded_rectangle((x, 390, x + 170, 540), radius=14, fill=hexv, outline=b.color("surface"), width=3)
        draw_text(d, (x, 555), name, b.font("body", 24, "Bold"), fill=b.color("text"))
        draw_text(d, (x, 588), hexv.upper(), b.font("body", 22), fill=b.color("muted"))
        x += 200

    draw_text(d, (80, 660), "TIPOGRAFI", b.font("label", 30, "SemiBold"), fill=b.color("accent"))
    draw_text(d, (80, 705), "BEBAS NEUE — JUDUL & LABEL SISI", b.font("display", 64), fill=b.color("text"))
    draw_text(d, (80, 790), "OSWALD — TAG, CHIP, NOMOR SLIDE", b.font("label", 40, "SemiBold"), fill=b.color("text"))
    draw_text(d, (80, 850), "Inter — teks spek, keterangan, CTA", b.font("body", 36, "Regular"), fill=b.color("text"))

    pp = profile_picture(b, 240)
    img.paste(pp, (W - 320, 50))
    draw_text(d, (W - 200, 300), "Foto profil", b.font("body", 24), fill=b.color("muted"), anchor="ma")
    return img


def write_brandkit(b: Brand, out: Path | None = None) -> Path:
    out = out or ROOT / "brand" / "kit"
    out.mkdir(parents=True, exist_ok=True)
    profile_picture(b).save(out / "profile_picture.png")
    for label in HIGHLIGHTS:
        highlight_cover(b, label).save(out / f"highlight_{label.lower().replace(' ', '_')}.png")
    brand_sheet(b).save(out / "brand_sheet.png")
    return out
