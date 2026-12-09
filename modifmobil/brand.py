"""Load the brand kit (brand/brand.yaml) and a post definition (post.yaml)."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml
from PIL import ImageColor, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BRAND_FILE = ROOT / "brand" / "brand.yaml"
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")


@dataclass
class Brand:
    data: dict

    @property
    def W(self) -> int:
        return self.data["canvas"]["width"]

    @property
    def H(self) -> int:
        return self.data["canvas"]["height"]

    def color(self, name: str, alpha: int | None = None):
        rgb = ImageColor.getrgb(self.data["colors"].get(name, name))
        return rgb if alpha is None else (*rgb[:3], alpha)

    def font(self, role: str, size: int, weight: str | None = None) -> ImageFont.FreeTypeFont:
        f = _font(str(ROOT / self.data["fonts"][role]), size, weight)
        if role != "body" and not hasattr(f, "fallback"):
            f.fallback = _font(str(ROOT / self.data["fonts"]["body"]), size, weight or "Bold")
        return f

    @property
    def angles(self) -> list[dict]:
        return self.data["angles"]

    def angle(self, key: str) -> dict:
        for a in self.angles:
            if a["key"] == key:
                return a
        raise KeyError(f"Sisi '{key}' tidak ada di brand.yaml (pilihan: {[a['key'] for a in self.angles]})")

    def style(self, key: str) -> dict:
        return self.data["styles"].get(key, {"label": key.title(), "prompt": key})


@lru_cache(maxsize=None)
def _font(path: str, size: int, weight: str | None) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(path, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except (OSError, ValueError):
            pass  # static font: weight ignored
    return f


def load_brand(path: Path = BRAND_FILE) -> Brand:
    return Brand(yaml.safe_load(Path(path).read_text(encoding="utf-8")))


@dataclass
class Post:
    dir: Path
    data: dict
    brand: Brand
    images: dict = field(default_factory=dict)  # (state, angle) -> Path

    @property
    def car(self) -> dict:
        return self.data["car"]

    @property
    def car_name(self) -> str:
        c = self.car
        return " ".join(str(x) for x in (c.get("year"), c.get("make"), c.get("model")) if x)

    @property
    def style_key(self) -> str:
        return self.data.get("style", "jdm")

    @property
    def mods(self) -> list[dict]:
        return self.data.get("mods", [])

    def mods_for(self, angle_key: str) -> list[dict]:
        return [m for m in self.mods if angle_key in (m.get("angles") or [])]

    def angle_cfg(self, key: str) -> dict:
        return (self.data.get("angles") or {}).get(key) or {}

    @property
    def angle_keys(self) -> list[str]:
        """Angles in brand order that have at least an AFTER image."""
        return [a["key"] for a in self.brand.angles if ("after", a["key"]) in self.images]

    def image(self, state: str, angle: str) -> Path | None:
        return self.images.get((state, angle))


def load_post(post_dir: str | Path, brand: Brand | None = None) -> Post:
    post_dir = Path(post_dir)
    f = post_dir / "post.yaml"
    if not f.exists():
        raise SystemExit(f"Tidak ada {f}. Buat dulu dengan: python -m modifmobil new <slug>")
    brand = brand or load_brand()
    post = Post(post_dir, yaml.safe_load(f.read_text(encoding="utf-8")) or {}, brand)
    img_dir = post_dir / "images"
    for state in ("before", "after"):
        for a in brand.angles:
            override = post.angle_cfg(a["key"]).get(state)
            if override:
                p = (post_dir / override)
                if p.exists():
                    post.images[(state, a["key"])] = p
                continue
            for ext in IMAGE_EXTS:
                p = img_dir / f"{state}_{a['key']}{ext}"
                if p.exists():
                    post.images[(state, a["key"])] = p
                    break
    return post
