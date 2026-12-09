"""Small drawing helpers shared by the carousel and brand-kit renderers."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps


def cover_crop(img: Image.Image, w: int, h: int, focus=(0.5, 0.5), zoom: float = 1.0) -> Image.Image:
    """Resize+crop `img` to fill w x h. `zoom` > 1 punches in around `focus` (x, y in 0..1)."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    scale = max(w / img.width, h / img.height) * max(zoom, 1.0)
    rw, rh = round(img.width * scale), round(img.height * scale)
    img = img.resize((rw, rh), Image.LANCZOS)
    cx, cy = focus[0] * rw, focus[1] * rh
    left = min(max(cx - w / 2, 0), rw - w)
    top = min(max(cy - h / 2, 0), rh - h)
    return img.crop((round(left), round(top), round(left) + w, round(top) + h))


def grade(img: Image.Image, saturation=1.0, brightness=1.0, contrast=1.0) -> Image.Image:
    if saturation != 1.0:
        img = ImageEnhance.Color(img).enhance(saturation)
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    return img


def vertical_gradient(w: int, h: int, color, top_alpha: int, bottom_alpha: int) -> Image.Image:
    """RGBA layer fading from top_alpha to bottom_alpha (ease-in)."""
    grad = Image.new("L", (1, h))
    for y in range(h):
        t = (y / max(h - 1, 1)) ** 1.6
        grad.putpixel((0, y), round(top_alpha + (bottom_alpha - top_alpha) * t))
    layer = Image.new("RGBA", (w, h), (*color[:3], 0))
    layer.putalpha(grad.resize((w, h)))
    return layer


# ---------------------------------------------------------------- font fallback
# Display fonts (Bebas/Oswald) lack glyphs like the arrow. Brand.font() attaches a
# `.fallback` font; these helpers draw missing characters with it instead of tofu boxes.
_missing_cache: dict = {}


def _missing(font, ch: str) -> bool:
    key = (font.path, font.size, ch)
    if key not in _missing_cache:
        notdef = font.getmask("\uffff")
        m = font.getmask(ch)
        _missing_cache[key] = ch.strip() != "" and m.size == notdef.size and bytes(m) == bytes(notdef)
    return _missing_cache[key]


def _runs(text: str, font):
    fb = getattr(font, "fallback", None)
    if fb is None:
        return [(text, font)]
    runs: list = []
    for ch in text:
        f = fb if _missing(font, ch) else font
        if runs and runs[-1][1] is f:
            runs[-1][0] += ch
        else:
            runs.append([ch, f])
    return [(t, f) for t, f in runs]


def text_w(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    return round(sum(draw.textlength(t, font=f) for t, f in _runs(text, font)))


def draw_text(draw: ImageDraw.ImageDraw, xy, text: str, font, fill, anchor: str = "la"):
    """Like draw.text but with per-character font fallback."""
    runs = _runs(text, font)
    if len(runs) == 1 and runs[0][1] is font:
        draw.text(xy, text, font=font, fill=fill, anchor=anchor)
        return
    x, y = xy
    asc, desc = font.getmetrics()
    w = text_w(draw, text, font)
    x -= {"l": 0, "m": w / 2, "r": w}[anchor[0]]
    base = {"a": y + asc, "t": y + asc, "m": y + (asc - desc) / 2, "s": y, "b": y - desc, "d": y - desc}[anchor[1]]
    for t, f in runs:
        draw.text((x, base), t, font=f, fill=fill, anchor="ls")
        x += draw.textlength(t, font=f)


def fit_font(draw, text: str, make_font, max_w: int, start: int, min_size: int = 20):
    size = start
    while size > min_size and text_w(draw, text, make_font(size)) > max_w:
        size -= 2
    return make_font(size)


def wrap(draw, text: str, font, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if text_w(draw, trial, font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def chip(draw, xy, text: str, font, fill, text_fill, pad=(18, 10), radius=6, anchor="la"):
    """Pill/tag with text. Returns its bbox. anchor 'la' = left-top, 'ra' = right-top."""
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    w, h = r - l + pad[0] * 2, b - t + pad[1] * 2
    x, y = xy
    if anchor == "ra":
        x -= w
    draw.rounded_rectangle((x, y, x + w, y + h), radius=radius, fill=fill)
    draw_text(draw, (x + pad[0] - l, y + pad[1] - t), text, font, text_fill)
    return (x, y, x + w, y + h)


def shadowed_paste(base: Image.Image, img: Image.Image, xy, border=6, border_color=(242, 242, 242), shadow=28):
    """Paste `img` with a solid border and soft drop shadow."""
    x, y = xy
    w, h = img.width + border * 2, img.height + border * 2
    sh = Image.new("RGBA", (w + shadow * 4, h + shadow * 4), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((shadow * 2, shadow * 2, shadow * 2 + w, shadow * 2 + h), fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(shadow))
    base.alpha_composite(sh, (x - shadow * 2 + 8, y - shadow * 2 + 12))
    frame = Image.new("RGBA", (w, h), (*border_color[:3], 255))
    frame.paste(img.convert("RGB"), (border, border))
    base.alpha_composite(frame, (x, y))
