"""Create a new post folder, or a demo post with placeholder car drawings."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from .brand import ROOT, Brand

TEMPLATE = """\
# ============ POST: {slug} ============
# 1) Isi data mobil & daftar modif di bawah
# 2) Taruh gambar di images/: before_<sisi>.jpg & after_<sisi>.jpg
#    sisi: depan, depan_samping, samping, belakang, belakang_samping
#    (atau: python -m modifmobil import <folder-gambar> {slug})
# 3) python -m modifmobil build posts/{slug}     -> slide, caption, hashtag

car:
  make: {make}
  model: {model}
  year: {year}
  color: {color}

style: {style}            # stance | jdm | offroad | widebody | luxury | rally | racing | retro
title: "{title}"          # judul besar slide 1
subtitle: ""              # kosong = otomatis "Konsep <gaya> • <mobil>"
# hook: ""                # kalimat pertama caption (kosong = otomatis)

layout: inset             # inset = foto AFTER full + thumbnail BEFORE | split = atas BEFORE, bawah AFTER

# Modif & di sisi mana terlihat (muncul sebagai poin bernomor di slide sisi tsb, maks 4 per slide)
mods:
  - part: Velg
    detail: 18" bronze six-spoke
    angles: [depan_samping, samping, belakang_samping]
  - part: Suspensi
    detail: Coilover, turun 6 cm
    angles: [depan_samping, samping, belakang_samping]
  - part: Bumper depan
    detail: Lip carbon + canard
    angles: [depan, depan_samping]
  - part: Lampu
    detail: Projector LED, DRL tipis
    angles: [depan]
  - part: Spoiler
    detail: Ducktail carbon
    angles: [belakang, belakang_samping]
  - part: Knalpot
    detail: Dual tip titanium
    angles: [belakang]

enhance: punchy           # percantik foto: off | natural | punchy | cinematic

# Atur crop per sisi (opsional):
#   focus [x, y] 0..1 + zoom >= 1   -> zoom ke titik tertentu
#   box [x0, y0, x1, y1] 0..1       -> crop area persis (lihat out/grid/ untuk koordinat)
#   fit: contain                    -> seluruh foto tampil (latar blur), mobil tidak terpotong
angles:
  depan:            {{ focus: [0.5, 0.5], zoom: 1.0 }}
  depan_samping:    {{ focus: [0.5, 0.5], zoom: 1.0 }}
  samping:          {{ fit: contain }}
  belakang:         {{ focus: [0.5, 0.5], zoom: 1.0 }}
  belakang_samping: {{ focus: [0.5, 0.5], zoom: 1.0 }}

# Slide DETAIL: crop zoom dari foto yang sama (BEFORE atas, AFTER bawah, area sama).
# Cocok kalau fotomu sedikit (mis. cuma depan & belakang).
# Cari koordinat box: python -m modifmobil grid posts/{slug}  -> buka out/grid/*.jpg
# Kalau framing before & after beda, isi before_box terpisah.
details:
  - from: depan
    label: Lampu depan
    box: [0.05, 0.35, 0.50, 0.65]
    mods: [Lampu]                 # nama part dari daftar mods (boleh lebih dari satu)
  - from: depan
    label: Bumper & grille
    box: [0.15, 0.50, 0.85, 0.85]
    mods: [Bumper depan]
  - from: belakang
    label: Spoiler
    box: [0.15, 0.20, 0.85, 0.50]
    mods: [Spoiler]
  - from: belakang
    label: Knalpot
    box: [0.45, 0.60, 0.95, 0.90]
    mods: [Knalpot]
    # note: "Suaranya ngebass halus"  # teks bebas tambahan

cover:
  angle: depan_samping    # sisi untuk collage slide 1 (kalau fotonya tidak ada, otomatis pilih sisi lain)
outro:
  enabled: true
  cta: "Mau mobilmu dimodif AI?"
"""


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def new_post(slug: str, make="Honda", model="Civic", year=2010, color="white", style="jdm", title=None) -> Path:
    slug = slugify(slug)
    d = ROOT / "posts" / slug
    if (d / "post.yaml").exists():
        raise SystemExit(f"{d/'post.yaml'} sudah ada.")
    (d / "images").mkdir(parents=True, exist_ok=True)
    title = title or f"{model} → {style.upper()} BUILD"
    (d / "post.yaml").write_text(TEMPLATE.format(slug=slug, make=make, model=model, year=year,
                                                 color=color, style=style, title=title), encoding="utf-8")
    return d


# ----------------------------------------------------------------- demo placeholders
def _car(state: str, angle: str, b: Brand, w=1600, h=1200) -> Image.Image:
    """Very rough car silhouette so the layout can be previewed without real photos."""
    after = state == "after"
    sky_top, sky_bot = ((24, 26, 40), (120, 70, 60)) if after else ((70, 74, 80), (140, 142, 146))
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=tuple(round(a + (c - a) * t) for a, c in zip(sky_top, sky_bot)))
    ground = 860
    d.rectangle((0, ground, w, h), fill=(38, 38, 42) if after else (95, 95, 98))
    body = b.color("accent") if after else (205, 205, 210)
    drop = 40 if after else 0
    wr = 115 if after else 95
    by = ground - 150 + drop
    side = angle in ("samping", "depan_samping", "belakang_samping")
    if side:
        x0, x1 = 230, 1370
        d.rounded_rectangle((x0, by - 150, x1, by + 40), radius=60, fill=body)
        d.polygon([(480, by - 150), (620, by - 300), (1020, by - 300), (1180, by - 150)], fill=body)
        d.polygon([(520, by - 160), (640, by - 280), (810, by - 280), (810, by - 160)], fill=(30, 34, 44))
        d.polygon([(830, by - 160), (830, by - 280), (1000, by - 280), (1130, by - 160)], fill=(30, 34, 44))
        for cx in (450, 1150):
            d.ellipse((cx - wr, ground - wr * 2 + 10, cx + wr, ground + 10), fill=(15, 15, 15))
            rim = (190, 130, 60) if after else (150, 150, 155)
            d.ellipse((cx - wr * .62, ground - wr - wr * .62 + 10, cx + wr * .62, ground - wr + wr * .62 + 10), fill=rim)
        if after:
            d.polygon([(1300, by - 160), (1420, by - 210), (1430, by - 180), (1330, by - 140)], fill=(20, 20, 20))
            d.rectangle((260, by + 30, 1340, by + 48), fill=(20, 20, 20))
    else:
        x0, x1 = 420, 1180
        d.rounded_rectangle((x0, by - 170, x1, by + 50), radius=50, fill=body)
        d.polygon([(520, by - 170), (600, by - 330), (1000, by - 330), (1080, by - 170)], fill=body)
        d.polygon([(560, by - 180), (620, by - 310), (980, by - 310), (1040, by - 180)], fill=(30, 34, 44))
        lamp = (255, 240, 200) if angle == "depan" else (220, 30, 30)
        d.rounded_rectangle((450, by - 120, 600, by - 70), radius=12, fill=lamp)
        d.rounded_rectangle((1000, by - 120, 1150, by - 70), radius=12, fill=lamp)
        for cx in (470, 1130):
            d.rounded_rectangle((cx - 55, ground - 150 + drop // 2, cx + 55, ground + 10), radius=20, fill=(15, 15, 15))
        if after:
            d.rectangle((430, by + 40, 1170, by + 62), fill=(20, 20, 20))
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(img)
    d.text((40, 30), f"PLACEHOLDER  {state.upper()} • {angle.upper()}", font=b.font("label", 40, "SemiBold"),
           fill=(255, 255, 255))
    return img


def demo_post(b: Brand) -> Path:
    d = ROOT / "posts" / "contoh-civic-fd"
    if not (d / "post.yaml").exists():
        new_post("contoh-civic-fd", make="Honda", model="Civic FD", year=2008, color="Taffeta White",
                 style="jdm", title="CIVIC FD → JDM TUNER")
    for a in b.angles:
        for state in ("before", "after"):
            p = d / "images" / f"{state}_{a['key']}.jpg"
            if not p.exists():
                _car(state, a["key"], b).save(p, quality=90)
    return d
