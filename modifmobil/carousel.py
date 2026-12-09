"""Render the Instagram carousel for one post.

Slide 1   : teaser collage — BEFORE (atas) vs AFTER (bawah), sambungan miring
Slide 2.. : tiap sisi yang ada fotonya (depan, depan samping, samping, belakang, belakang samping),
            masing-masing diikuti slide DETAIL (crop zoom dari foto yang sama, mis. lampu / knalpot)
Terakhir  : spek lengkap + call to action
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from . import enhance as fx
from .brand import Post
from .draw import (chip, contain_blur, cover_crop, draw_text, fit_font, grade, shadowed_paste,
                   text_w, vertical_gradient, wrap)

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


def _preset(post: Post) -> str:
    return str(post.data.get("enhance") or post.brand.data.get("enhance", "punchy"))


def _open(post: Post, state: str, angle: str) -> Image.Image | None:
    """Load + auto-enhance once per post."""
    p = post.image(state, angle)
    if not p:
        return None
    cache = post.__dict__.setdefault("_img_cache", {})
    if p not in cache:
        cache[p] = fx.enhance(Image.open(p), _preset(post))
    return cache[p]


def _shot(post: Post, img: Image.Image, w: int, h: int, focus=(0.5, 0.5), zoom=1.0, box=None,
          fit: str = "cover") -> Image.Image:
    """Crop/fit a photo into a w x h slot, sharpen, vignette."""
    if fit == "contain":
        out = contain_blur(img, w, h, box=box)
    else:
        out = cover_crop(img, w, h, focus=focus, zoom=zoom, box=box)
    return fx.vignette(out, _preset(post))


# --------------------------------------------------------------------------- cover
def render_cover(post: Post, total: int) -> Image.Image:
    b = post.brand
    W, H = b.W, b.H
    cover_cfg = post.data.get("cover") or {}
    keys = post.angle_keys
    angle = cover_cfg.get("angle")
    if angle not in keys:  # not set, or no photo for it -> best available
        angle = next(k for k in ("depan_samping", "depan", "samping", "belakang_samping", "belakang", *keys) if k in keys)
    before = _open(post, "before", angle) or _open(post, "after", angle)
    after = _open(post, "after", angle)

    img = _canvas(post)
    seam_l, seam_r = 690, 600     # seam y at left/right edge (miring)
    half_h = 760

    bf = _shot(post, before, W, half_h, focus=cover_cfg.get("before_focus", (0.5, 0.5)),
               zoom=cover_cfg.get("before_zoom", 1.0), box=cover_cfg.get("before_box"),
               fit=cover_cfg.get("fit", "cover"))
    bf = grade(bf, saturation=0.35, brightness=0.8, contrast=0.95)   # stok = kusam
    img.paste(bf, (0, 0))

    af = _shot(post, after, W, H - seam_r + 40, focus=cover_cfg.get("after_focus", (0.5, 0.5)),
               zoom=cover_cfg.get("after_zoom", 1.0), box=cover_cfg.get("after_box"),
               fit=cover_cfg.get("fit", "cover"))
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
    subtitle = post.data.get("subtitle") or f"Konsep modif • {post.car_name}"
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


# --------------------------------------------------------------------------- views
def _views(post: Post) -> list[dict]:
    """One view per angle photo, each followed by its detail crops."""
    views = []
    details = post.data.get("details") or []
    for key in post.angle_keys:
        a, cfg = post.brand.angle(key), post.angle_cfg(key)
        views.append(dict(src=key, label=a["label"], en=a["en"], mods=post.mods_for(key),
                          layout=cfg.get("layout") or post.data.get("layout", "inset"),
                          focus=tuple(cfg.get("focus", (0.5, 0.5))), zoom=float(cfg.get("zoom", 1.0)),
                          box=cfg.get("box"), before_box=cfg.get("before_box"), fit=cfg.get("fit", "cover")))
        for det in details:
            if det.get("from") != key or not det.get("box"):
                continue
            views.append(dict(src=key, label=str(det.get("label", "DETAIL")).upper(),
                              en=str(det.get("en") or f"DETAIL \u2022 {a['en']}").upper(),
                              mods=_detail_mods(post, det), layout=det.get("layout", "split"),
                              focus=(0.5, 0.5), zoom=1.0, box=det["box"],
                              before_box=det.get("before_box", det["box"]), fit=det.get("fit", "cover")))
    unknown = [d.get("from") for d in details if d.get("from") not in post.angle_keys]
    if unknown:
        print(f"  ! detail dilewati, tidak ada foto AFTER untuk sisi: {', '.join(map(str, unknown))}")
    return views


def _detail_mods(post: Post, det: dict) -> list[dict]:
    names = [str(n).lower() for n in (det.get("mods") or [])]
    mods = [m for m in post.mods if m["part"].lower() in names]
    if det.get("note"):
        mods.append({"part": "", "detail": det["note"]})
    return mods


def render_view(post: Post, v: dict, idx: int, total: int) -> Image.Image:
    b = post.brand
    W, H = b.W, b.H
    after = _open(post, "after", v["src"])
    before = _open(post, "before", v["src"])
    mods = v["mods"][:4]
    split = v["layout"] == "split" and before is not None

    img = _canvas(post)
    if split:
        top_h = 520
        bot_h = 560 - 64 * max(len(mods) - 1, 0)
        bf = grade(_shot(post, before, W, top_h, v["focus"], v["zoom"], v["before_box"], v["fit"]),
                   saturation=0.35, brightness=0.8)
        img.paste(bf, (0, 0))
        af = grade(_shot(post, after, W, bot_h, v["focus"], v["zoom"], v["box"], v["fit"]),
                   saturation=1.1, contrast=1.05)
        img.paste(af, (0, top_h))
        img.alpha_composite(vertical_gradient(W, 200, b.color("bg"), 190, 0), (0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle((0, top_h - 5, W, top_h + 5), fill=b.color("accent"))
        chip(d, (M, top_h - 80), "BEFORE", b.font("display", 44), b.color("before"), b.color("text"))
        chip(d, (W - M, top_h + 26), "AFTER", b.font("display", 44), b.color("accent"), b.color("bg"), anchor="ra")
        panel_top = top_h + bot_h - 120
        img.alpha_composite(vertical_gradient(W, 120, b.color("bg"), 0, 255), (0, panel_top))
        ImageDraw.Draw(img).rectangle((0, top_h + bot_h, W, H), fill=b.color("bg"))
    else:
        af = grade(_shot(post, after, W, H, v["focus"], v["zoom"], v["box"], v["fit"]),
                   saturation=1.1, contrast=1.05)
        img.paste(af, (0, 0))
        img.alpha_composite(vertical_gradient(W, 420 if before else 260, b.color("bg"), 200, 0), (0, 0))
        if before is not None:
            iw, ih = 330, 230
            thumb = grade(_shot(post, before, iw, ih, box=v["before_box"]), saturation=0.4, brightness=0.85)
            shadowed_paste(img, thumb, (W - M - iw - 12, 150), border=6, border_color=b.color("text"))
            d = ImageDraw.Draw(img)
            chip(d, (W - M - iw - 12 - 14, 150 + ih - 20), "BEFORE", b.font("display", 34),
                 b.color("before"), b.color("text"), pad=(14, 6))
        panel_h = 560 + 64 * len(mods)
        img.alpha_composite(vertical_gradient(W, panel_h, b.color("bg"), 0, 250), (0, H - panel_h))
    d = ImageDraw.Draw(img)

    # label + numbered mod callouts (bottom)
    label_size = 96 if split else 118
    y = H - M - 70 - 64 * len(mods) - (label_size + 32)
    if split:
        y = max(y, 520 + bot_h - 60)
    draw_text(d, (M, y), v["en"], b.font("label", 30, "SemiBold"), fill=b.color("accent"))
    lf = fit_font(d, v["label"], lambda s: b.font("display", s), W - 2 * M, label_size, 50)
    draw_text(d, (M, y + 36), v["label"], lf, fill=b.color("text"))
    y += 36 + lf.size + 6

    nf, pf, df = b.font("label", 26, "Bold"), b.font("body", 30, "Bold"), b.font("body", 30, "Regular")
    for n, m in enumerate(mods, 1):
        if y > H - M - 60:
            break
        bx = chip(d, (M, y + 2), f"{n}", nf, b.color("accent2"), b.color("bg"), pad=(12, 4), radius=4)
        x = bx[2] + 18
        part = f"{m['part']}  " if m.get("part") else ""
        draw_text(d, (x, y), part, pf, fill=b.color("text"))
        x += text_w(d, part, pf)
        detail = m.get("detail", "")
        if text_w(d, detail, df) > W - M - x:
            while detail and text_w(d, detail + "\u2026", df) > W - M - x:
                detail = detail[:-1]
            detail = detail.rstrip() + "\u2026"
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
    hero_key = (post.data.get("outro") or {}).get("angle")
    if hero_key not in keys:
        hero_key = keys[-1] if keys else None
    if hero_key:
        hero = grade(_shot(post, _open(post, "after", hero_key), W, 520), saturation=1.05)
        img.paste(hero, (0, 0))
        img.alpha_composite(vertical_gradient(W, 520, b.color("bg"), 140, 255), (0, 0))
    d = ImageDraw.Draw(img)

    y = 300
    draw_text(d, (M, y), "SPEK MODIF", b.font("label", 32, "SemiBold"), fill=b.color("accent"))
    tf = fit_font(d, post.car_name.upper(), lambda s: b.font("display", s), W - 2 * M, 104, 50)
    draw_text(d, (M, y + 40), post.car_name.upper(), tf, fill=b.color("text"))
    y += 40 + tf.size + 24

    mods = post.mods[:12]
    cta_top = H - M - 60 - 250
    row = min(70, (cta_top - 30 - y) / max(len(mods), 1))
    fs = 30 if row >= 62 else 26
    pf, df = b.font("body", fs, "Bold"), b.font("body", fs, "Regular")
    for m in mods:
        d.line((M, y, W - M, y), fill=b.color("surface"), width=2)
        ty = y + (row - fs) / 2 - 2
        draw_text(d, (M, ty), m["part"], pf, fill=b.color("text"))
        draw_text(d, (W - M, ty), m.get("detail", ""), df, fill=b.color("muted"), anchor="ra")
        y += row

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
    views = _views(post)
    total = 1 + len(views) + (1 if with_outro else 0)
    if total > 20:
        print(f"  ! {total} slide — Instagram maksimal 20 per carousel. Kurangi detail.")

    slides = [render_cover(post, total)]
    slides += [render_view(post, v, i, total) for i, v in enumerate(views, 2)]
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
