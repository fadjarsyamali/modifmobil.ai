"""Draw a 10x10 coordinate grid over each photo, to pick `box` values for crops."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .brand import Post


def write_grids(post: Post) -> Path:
    out = post.dir / "out" / "grid"
    out.mkdir(parents=True, exist_ok=True)
    f = post.brand.font("label", 30, "Bold")
    for (state, angle), p in sorted(post.images.items()):
        img = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        scale = 1400 / max(img.size)
        img = img.resize((round(img.width * scale), round(img.height * scale)))
        w, h = img.size
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(1, 10):
            x, y = w * i / 10, h * i / 10
            strong = i == 5
            col = (255, 77, 0, 230) if strong else (255, 255, 255, 150)
            d.line((x, 0, x, h), fill=col, width=3 if strong else 1)
            d.line((0, y, w, y), fill=col, width=3 if strong else 1)
            lab = f"{i / 10:.1f}"
            for xy, anchor in (((x, 6), "ma"), ((6, y), "lm")):
                bb = d.textbbox(xy, lab, font=f, anchor=anchor)
                d.rectangle((bb[0] - 4, bb[1] - 2, bb[2] + 4, bb[3] + 2), fill=(0, 0, 0, 170))
                d.text(xy, lab, font=f, fill=(232, 255, 58), anchor=anchor)
        d.text((w - 10, h - 10), f"{state} {angle}", font=f, fill=(255, 255, 255), anchor="rd",
               stroke_width=3, stroke_fill=(0, 0, 0))
        img.save(out / f"{state}_{angle}.jpg", quality=85)
    return out
