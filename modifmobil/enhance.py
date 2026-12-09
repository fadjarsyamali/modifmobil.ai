"""Auto-enhance ("percantik") for the user's photos.

Presets (pilih di post.yaml `enhance:` atau default di brand.yaml):
  off        tanpa perubahan
  natural    rapikan kontras & warna tipis-tipis
  punchy     kontras + warna lebih "nendang", cocok untuk feed (default)
  cinematic  bayangan dingin, highlight hangat, vignette lebih kuat
Ketajaman (sharpen) selalu ditambahkan setelah crop/resize, sesuai seberapa besar gambar diperbesar.
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

PRESETS = {
    "off":       None,
    "natural":   dict(cutoff=0.4, contrast=1.03, color=1.05, bright=1.0, split=0.0, vignette=0.12),
    "punchy":    dict(cutoff=0.8, contrast=1.10, color=1.18, bright=1.02, split=0.0, vignette=0.22),
    "cinematic": dict(cutoff=0.6, contrast=1.12, color=1.02, bright=0.98, split=0.10, vignette=0.38),
}


def get(preset: str | None) -> dict | None:
    if preset not in PRESETS:
        raise SystemExit(f"enhance '{preset}' tidak dikenal. Pilihan: {', '.join(PRESETS)}")
    return PRESETS[preset]


def enhance(img: Image.Image, preset: str | None) -> Image.Image:
    """Tonal/color fixes at source resolution (before cropping)."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    p = get(preset)
    if not p:
        return img
    img = ImageOps.autocontrast(img, cutoff=p["cutoff"], preserve_tone=True)
    img = ImageEnhance.Contrast(img).enhance(p["contrast"])
    img = ImageEnhance.Color(img).enhance(p["color"])
    if p["bright"] != 1.0:
        img = ImageEnhance.Brightness(img).enhance(p["bright"])
    if p["split"]:
        img = _split_tone(img, p["split"])
    return img


def _split_tone(img: Image.Image, k: float) -> Image.Image:
    """Teal shadows / warm highlights."""
    def curve(shadow_shift, high_shift):
        return [max(0, min(255, round(v + (shadow_shift * (1 - v / 255) + high_shift * (v / 255)) * 255 * k)))
                for v in range(256)]
    r, g, b = img.split()
    return Image.merge("RGB", (r.point(curve(-0.3, 0.35)), g.point(curve(0.05, 0.1)), b.point(curve(0.35, -0.3))))


def vignette(img: Image.Image, preset: str | None) -> Image.Image:
    """Darken edges of a finished slot (after crop, so detail crops get their own vignette)."""
    p = get(preset)
    if not p or not p["vignette"]:
        return img
    w, h = img.size
    small = Image.new("L", (64, 80), 0)
    ImageDraw.Draw(small).ellipse((-10, -8, 74, 88), fill=255)
    mask = small.filter(ImageFilter.GaussianBlur(10)).resize((w, h), Image.BICUBIC)
    dark = ImageEnhance.Brightness(img).enhance(1 - p["vignette"])
    return Image.composite(img, dark, mask)
