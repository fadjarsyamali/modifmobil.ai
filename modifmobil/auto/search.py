"""Steps 2-3 — find stock photos of the car through an image-search API and download them."""
from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

from .config import AutoConfig, secret

UA = {"User-Agent": "Mozilla/5.0 (modifmobil-autopost)"}


def _serper(q: str, n: int, gl: str) -> list[str]:
    r = requests.post("https://google.serper.dev/images", timeout=30,
                      headers={"X-API-KEY": secret("SERPER_API_KEY"), "Content-Type": "application/json"},
                      json={"q": q, "gl": gl, "num": n})
    r.raise_for_status()
    return [i["imageUrl"] for i in r.json().get("images", []) if i.get("imageUrl")][:n]


def _google_cse(q: str, n: int, gl: str) -> list[str]:
    r = requests.get("https://www.googleapis.com/customsearch/v1", timeout=30, params={
        "key": secret("GOOGLE_CSE_KEY"), "cx": secret("GOOGLE_CSE_CX"), "q": q,
        "searchType": "image", "num": min(n, 10), "gl": gl, "imgSize": "large", "safe": "active"})
    r.raise_for_status()
    return [i["link"] for i in r.json().get("items", [])][:n]


PROVIDERS = {"serper": _serper, "google_cse": _google_cse}


def image_urls(cfg: AutoConfig, car: str, angle: str) -> list[str]:
    s = cfg["search"]
    fn = PROVIDERS[s.get("provider", "serper")]
    urls: list[str] = []
    for q in s["queries"][angle]:
        try:
            urls += fn(q.format(car=car), int(s.get("per_query", 8)), s.get("gl", "id"))
        except requests.RequestException as e:
            print(f"    ! pencarian '{q.format(car=car)}' gagal: {e}")
    return list(dict.fromkeys(urls))  # dedupe, keep order


def download(url: str, dest_dir: Path, min_width: int = 640) -> Path | None:
    try:
        r = requests.get(url, headers=UA, timeout=25)
        r.raise_for_status()
        img = Image.open(BytesIO(r.content))
        img.load()
    except Exception:  # noqa: BLE001 — broken links/non-images are common; just skip
        return None
    if img.width < min_width:
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    p = dest_dir / (hashlib.sha1(url.encode()).hexdigest()[:12] + ".jpg")
    if img.mode in ("P", "LA", "RGBA", "PA"):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.getchannel("A"))
        img = bg
    img.convert("RGB").save(p, quality=93)
    return p
