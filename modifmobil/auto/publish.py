"""Step 8 — publish a rendered carousel through the Instagram Graph API.

Instagram fetches media from public URLs, so slides are uploaded to Cloudinary first.
Flow: item containers (is_carousel_item) -> CAROUSEL container -> wait FINISHED -> media_publish.
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import requests

from .config import AutoConfig, add_history, secret

IG_CAROUSEL_MAX = 10


def upload_cloudinary(path: Path, folder: str) -> str:
    cloud, key, sec = secret("CLOUDINARY_CLOUD_NAME"), secret("CLOUDINARY_API_KEY"), secret("CLOUDINARY_API_SECRET")
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"folder={folder}&timestamp={ts}{sec}".encode()).hexdigest()
    with open(path, "rb") as f:
        r = requests.post(f"https://api.cloudinary.com/v1_1/{cloud}/image/upload", timeout=120,
                          data={"api_key": key, "timestamp": ts, "folder": folder, "signature": sig},
                          files={"file": f})
    r.raise_for_status()
    return r.json()["secure_url"]


def _ig(method: str, base: str, path: str, **params) -> dict:
    params["access_token"] = secret("IG_ACCESS_TOKEN")
    if method == "POST":  # long captions go in the body, not the URL
        r = requests.request(method, f"{base}/{path}", data=params, timeout=60)
    else:
        r = requests.request(method, f"{base}/{path}", params=params, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram API {r.status_code}: {r.text[:400]}")
    return r.json()


def _wait(base: str, container: str, timeout: int = 300):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = _ig("GET", base, container, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"container {container} status {st}")
        time.sleep(5)
    raise TimeoutError(f"container {container} belum siap setelah {timeout}s")


def publish(post_dir: Path, cfg: AutoConfig, dry_run: bool = False) -> str | None:
    out = post_dir / "out"
    slides = sorted(out.glob("slide_*.jpg"))
    caption = (out / "caption.txt").read_text(encoding="utf-8").strip()
    if not slides:
        raise SystemExit(f"Tidak ada slide di {out}; jalankan build dulu.")
    if len(slides) > IG_CAROUSEL_MAX:
        raise SystemExit(f"{len(slides)} slide; API Instagram maksimal {IG_CAROUSEL_MAX}. Kurangi detail.")
    if dry_run:
        print(f"[dry-run] akan posting {len(slides)} slide dari {out}")
        print("[dry-run] caption:\n" + caption)
        return None

    base, user = cfg["instagram"]["api_base"].rstrip("/"), secret("IG_USER_ID")
    folder = f"{cfg['upload'].get('folder', 'modifmobil')}/{post_dir.name}"
    print(f"  upload {len(slides)} slide ke Cloudinary…")
    urls = [upload_cloudinary(s, folder) for s in slides]
    children = []
    for u in urls:
        cid = _ig("POST", base, f"{user}/media", image_url=u, is_carousel_item="true")["id"]
        children.append(cid)
    for cid in children:
        _wait(base, cid)
    carousel = _ig("POST", base, f"{user}/media", media_type="CAROUSEL",
                   children=",".join(children), caption=caption)["id"]
    _wait(base, carousel)
    media_id = _ig("POST", base, f"{user}/media_publish", creation_id=carousel)["id"]
    print(f"  ✓ terposting di Instagram (media id {media_id})")
    model = None
    meta = post_dir / "post.yaml"
    if meta.exists():
        import yaml
        model = (yaml.safe_load(meta.read_text(encoding="utf-8")).get("auto") or {}).get("model")
    add_history({"model": model, "slug": post_dir.name, "status": "published", "media_id": media_id})
    return media_id
