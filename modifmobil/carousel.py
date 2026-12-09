"""Render the Instagram carousel for one post.

Slide 1  : teaser collage — BEFORE (atas) vs AFTER (bawah), sambungan miring
Slide 2-6: zoom fokus tiap sisi (depan, depan samping, samping, belakang, belakang samping)
Slide 7  : spek lengkap + call to action
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .brand import Post
from .draw import (chip, draw_text, cover_crop, fit_font, grade, shadowed_paste, text_w,
                   vertical_gradient, wrap)

M = 64  # outer margin


def _canvas(post: Post) -> Image.Image:
    return Image.new("RGBA", (post.brand.W, post.brand.H), post.brand.color("bg", 255))


def _header(post: Post, img: Image.Image, idx: int, total: int):
    b, d = post.brand, ImageDraw.Draw(img)
    # wordmark: MODIFMOBIL + .AI in accent
    f = b.font("display", 44)
    name = b.data["name"]
    main, dot, tail = name.partition(".")
    draw_text(d, (M, M - 8), main, f, fill=b.color("text"))
    if dot:
        draw_text(d, (M + text_w(d, main, f), M - 8), dot + tail, f, fill=b.color("accent"))
    chip(d, (b.W - M, M - 6), f"{idx:02d} / {total:02d}", b.font("label", 26, "SemiBold"),
         fill=b.color("surface", 230), text_fill=b.color("text"), anchor="ra", pad=(16, 8))


def _footer(post: Post, img: Image.Image, swipe: bool = True):
    b, d = post.brand, ImageDraw.Draw(img)
    f = b.font("label", 24, "Medium")
    y = b.H - M + 4
    draw_text(d, (M, y), b.data["disclaimer"], f, fill=b.color("muted"), anchor="ls")
    if swipe:
        draw_text(d, (b.W - M, y), "GESER  →", b.font("label", 28, "SemiBold"),
               fill=b.color("accent2"), anchor="rs")


def _open(post: Post, state: str, angle: str) -> Image.Image | None:
    p = post.image(state, angle)
    return Image.open(p) if p else None


# --------------------------------------------------------------------------- cover
def render_cover(post: Post, total: int) -> Image.Image:
    b = post.brand
    W, H = b.W, b.H
    cover_cfg = post.data.get("cover") or {}
    angle = cover_cfg.get("angle") or ("depan_samping" if "depan_samping" in post.angle_keys else post.angle_keys[0])
    before = _open(post, "before", angle) or _open(post, "after", angle)
    after = _open(post, "after", angle)

    img = _canvas(post)
    seam_l, seam_r = 690, 600     # seam y at left/right edge (miring)
    half_h = 760

    bf = cover_crop(before, W, half_h, focus=cover_cfg.get("before_focus", (0.5, 0.5)),
                    zoom=cover_cfg.get("before_zoom", 1.0))
    bf = grade(bf, saturation=0.35, brightness=0.8, contrast=0.95)   # stok = kusam
    img.paste(bf, (0, 0))

    af = cover_crop(after, W, H - seam_r + 40, focus=cover_cfg.get("after_focus", (0.5, 0.5)),
                    zoom=cover_cfg.get("after_zoom", 1.0))
    af = grade(af, saturation=1.12, contrast=1.06)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon([(0, seam_l), (W, seam_r), (W, H), (0, H)], fill=255)
    layer = Image.new("RGBA", (W, H))
    layer.paste(af, (0, seam_r - 40))
    img.paste(layer, (0, 0), mask)

    d = ImageDraw.Draw(img)
    # accent seam stripe
    d.polygon([(0, seam_l - 7), (W, seam_r - 7), (W, seam_r + 7), (0, seam_l + 7)], fill=b.color("accent"))

    # top + bottom shading for legibility
    img.alpha_composite(vertical_gradient(W, 260, b.color("bg"), 210, 0), (0, 0))
    img.alpha_composite(vertical_gradient(W, 560, b.color("bg"), 0, 245), (0, H - 560))
    d = ImageDraw.Draw(img)

    tag_f = b.font("display", 54)
    chip(d, (M, seam_l - 98), "BEFORE", tag_f, fill=b.color("before"), text_fill=b.color("text"), pad=(22, 10))
    chip(d, (W - M, seam_r + 34), "AFTER", tag_f, fill=b.color("accent"), text_fill=b.color("bg"),
         anchor="ra", pad=(22, 10))

    # title block
    title = (post.data.get("title") or post.car_name).upper()
    subtitle = post.data.get("subtitle") or f"Konsep {b.style(post.style_key)['label']} • {post.car_name}"
    max_w = W - 2 * M
    tf = fit_font(d, title, lambda s: b.font("display", s), max_w, 132, 60)
    lines = wrap(d, title, tf, max_w)[:2]
    line_h = tf.size * 0.95
    y = H - M - 70 - line_h * len(lines) - 56
    sf = b.font("body", 34, "Medium")
    draw_text(d, (M, y), subtitle, sf, fill=b.color("accent2"))
    y += 56
    for ln in lines:
        draw_text(d, (M, y), ln, tf, fill=b.color("text"))
        y += line_h

    _header(post, img, 1, total)
    _footer(post, img)
    return img


# --------------------------------------------------------------------------- angle slides
def render_angle(post: Post, angle_key: str, idx: int, total: int) -> Image.Image:
    b = post.brand
    W, H = b.W, b.H
    a = b.angle(angle_key)
    cfg = post.angle_cfg(angle_key)
    layout = cfg.get("layout") or post.data.get("layout", "inset")
    focus = tuple(cfg.get("focus", (0.5, 0.55)))
    zoom = float(cfg.get("zoom", 1.25))
    after = _open(post, "after", angle_key)
    before = _open(post, "before", angle_key)

    img = _canvas(post)
    if layout == "split" and before is not None:
        top_h = 520
        bf = grade(cover_crop(before, W, top_h, focus, zoom), saturation=0.35, brightness=0.8)
        img.paste(bf, (0, 0))
        af = grade(cover_crop(after, W, H - top_h, focus, zoom), saturation=1.1, contrast=1.05)
        img.paste(af, (0, top_h))
        d = ImageDraw.Draw(img)
        d.rectangle((0, top_h - 5, W, top_h + 5), fill=b.color("accent"))
        chip(d, (M, top_h - 80), "BEFORE", b.font("display", 44), b.color("before"), b.color("text"))
        chip(d, (W - M, top_h + 26), "AFTER", b.font("display", 44), b.color("accent"), b.color("bg"), anchor="ra")
    else:
        af = grade(cover_crop(after, W, H, focus, zoom), saturation=1.1, contrast=1.05)
        img.paste(af, (0, 0))
        if before is not None:
            iw, ih = 330, 230
            thumb = grade(cover_crop(before, iw, ih, (0.5, 0.5), 1.0), saturation=0.4, brightness=0.85)
            img.alpha_composite(vertical_gradient(W, 420, b.color("bg"), 200, 0), (0, 0))
            shadowed_paste(img, thumb, (W - M - iw - 12, 150), border=6, border_color=b.color("text"))
            d = ImageDraw.Draw(img)
            chip(d, (W - M - iw - 12 - 14, 150 + ih - 20), "BEFORE", b.font("display", 34),
                 b.color("before"), b.color("text"), pad=(14, 6))

    # bottom panel: angle label + mod callouts
    mods = post.mods_for(angle_key)
    panel_h = 560 + 64 * min(len(mods), 4)
    img.alpha_composite(vertical_gradient(W, panel_h, b.color("bg"), 0, 250), (0, H - panel_h))
    if layout != "split" and before is None:
        img.alpha_composite(vertical_gradient(W, 260, b.color("bg"), 200, 0), (0, 0))
    d = ImageDraw.Draw(img)

    y = H - M - 70 - 64 * min(len(mods), 4) - 150
    draw_text(d, (M, y), a["en"], b.font("label", 30, "SemiBold"), fill=b.color("accent"))
    lf = fit_font(d, a["label"], lambda s: b.font("display", s), W - 2 * M, 118, 60)
    draw_text(d, (M, y + 36), a["label"], lf, fill=b.color("text"))
    y += 36 + lf.size + 6

    nf, pf, df = b.font("label", 26, "Bold"), b.font("body", 30, "Bold"), b.font("body", 30, "Regular")
    for n, m in enumerate(mods[:4], 1):
        bx = chip(d, (M, y + 2), f"{n}", nf, b.color("accent2"), b.color("bg"), pad=(12, 4), radius=4)
        x = bx[2] + 18
        part = f"{m['part']}  "
        draw_text(d, (x, y), part, pf, fill=b.color("text"))
        x += text_w(d, part, pf)
        detail = m.get("detail", "")
        if text_w(d, detail, df) > W - M - x:
            while detail and text_w(d, detail + "…", df) > W - M - x:
                detail = detail[:-1]
            detail = detail.rstrip() + "…"
        draw_text(d, (x, y), detail, df, fill=b.color("muted"))
        y += 64

    _header(post, img, idx, total)
    _footer(post, img)
    return img


# --------------------------------------------------------------------------- outro
def render_outro(post: Post, idx: int, total: int) -> Image.Image:
    b = post.brand
    W, H = b.W, b.H
    img = _canvas(post)
    keys = post.angle_keys
    hero_key = (post.data.get("outro") or {}).get("angle") or (keys[-1] if keys else None)
    if hero_key:
        hero = grade(cover_crop(_open(post, "after", hero_key), W, 520), saturation=1.05)
        img.paste(hero, (0, 0))
        img.alpha_composite(vertical_gradient(W, 520, b.color("bg"), 140, 255), (0, 0))
    d = ImageDraw.Draw(img)

    y = 300
    draw_text(d, (M, y), "SPEK MODIF", b.font("label", 32, "SemiBold"), fill=b.color("accent"))
    tf = fit_font(d, post.car_name.upper(), lambda s: b.font("display", s), W - 2 * M, 104, 50)
    draw_text(d, (M, y + 40), post.car_name.upper(), tf, fill=b.color("text"))
    y += 40 + tf.size + 24

    pf, df = b.font("body", 30, "Bold"), b.font("body", 30, "Regular")
    mods = post.mods[:9]
    for m in mods:
        d.line((M, y, W - M, y), fill=b.color("surface"), width=2)
        y += 18
        draw_text(d, (M, y), m["part"], pf, fill=b.color("text"))
        detail = m.get("detail", "")
        draw_text(d, (W - M, y), detail, df, fill=b.color("muted"), anchor="ra")
        y += 52

    # CTA card
    cy = H - M - 60 - 250
    d.rounded_rectangle((M, cy, W - M, cy + 250), radius=18, fill=b.color("surface"))
    d.rectangle((M, cy, M + 10, cy + 250), fill=b.color("accent"))
    cta = (post.data.get("outro") or {}).get("cta") or "MAU MOBILMU DIMODIF AI?"
    draw_text(d, (M + 44, cy + 34), cta.upper(), fit_font(d, cta.upper(), lambda s: b.font("display", s), W - 2 * M - 88, 70, 40),
           fill=b.color("text"))
    draw_text(d, (M + 44, cy + 118), "DM foto mobilmu  •  Save  •  Share", b.font("body", 32, "Medium"),
           fill=b.color("muted"))
    draw_text(d, (M + 44, cy + 170), f"Follow {b.data['handle']}", b.font("body", 34, "Bold"), fill=b.color("accent2"))

    _header(post, img, idx, total)
    _footer(post, img, swipe=False)
    return img


# --------------------------------------------------------------------------- driver
def render_post(post: Post, out_dir: Path | None = None) -> list[Path]:
    keys = post.angle_keys
    if not keys:
        raise SystemExit(f"Tidak ada foto AFTER di {post.dir/'images'} (contoh nama: after_depan.jpg)")
    out_dir = out_dir or post.dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("slide_*.jpg"):
        old.unlink()
    with_outro = (post.data.get("outro") or {}).get("enabled", True)
    total = 1 + len(keys) + (1 if with_outro else 0)

    slides = [render_cover(post, total)]
    slides += [render_angle(post, k, i, total) for i, k in enumerate(keys, 2)]
    if with_outro:
        slides.append(render_outro(post, total, total))

    paths = []
    for i, s in enumerate(slides, 1):
        p = out_dir / f"slide_{i:02d}.jpg"
        s.convert("RGB").save(p, quality=95, subsampling=0)
        paths.append(p)
    _contact_sheet(slides, out_dir / "preview.jpg")
    return paths


def _contact_sheet(slides: list[Image.Image], path: Path, cols: int = 4, tw: int = 360):
    th = round(tw * slides[0].height / slides[0].width)
    rows = -(-len(slides) // cols)
    gap = 16
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * gap, rows * th + (rows + 1) * gap), (40, 40, 44))
    for i, s in enumerate(slides):
        r, c = divmod(i, cols)
        sheet.paste(s.convert("RGB").resize((tw, th), Image.LANCZOS), (gap + c * (tw + gap), gap + r * (th + gap)))
    sheet.save(path, quality=88)
