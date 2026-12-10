"""Gemini calls: classify stock photos, edit them with the prompt, locate parts for crops.

Uses the official `google-genai` SDK (pip install google-genai) with GEMINI_API_KEY.
"""
from __future__ import annotations

import json
import time
from io import BytesIO
from pathlib import Path

from PIL import Image

from .config import secret

ANGLES = ["depan", "depan_samping", "samping", "belakang", "belakang_samping"]
_client = None


def _sdk():
    global _client
    from google import genai
    from google.genai import types
    if _client is None:
        _client = genai.Client(api_key=secret("GEMINI_API_KEY"))
    return _client, types


def _img(path: Path, max_side: int = 1536) -> Image.Image:
    im = Image.open(path).convert("RGB")
    im.thumbnail((max_side, max_side))
    return im


def _retry(fn, tries: int = 3):
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 — rate limits / transient 5xx
            if i == tries - 1:
                raise
            wait = 8 * (i + 1)
            print(f"    ! Gemini error ({type(e).__name__}); ulang dalam {wait}s")
            time.sleep(wait)


def _json(resp) -> dict | list:
    t = (resp.text or "").strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    return json.loads(t)


# --------------------------------------------------------------------------- classify
CLASSIFY = """You check candidate photos for an Instagram post about the car "{car}".
Answer in JSON only:
{{"is_target_car": bool,   // really a {car} (correct model & generation look-alike is OK), one car, whole car visible
  "is_stock": bool,        // factory look: no body kit, no aftermarket wheels, no wrap
  "angle": one of {angles} or "other",
  "side": "left" | "right" | "center",   // which side of the car faces the camera
  "clean": bool,           // no big watermark/text overlay, not a collage, not a drawing/render of another car
  "quality": 1-5}}         // sharpness, lighting, whole car in frame
Angle meanings: depan=straight front, depan_samping=front three-quarter, samping=side profile,
belakang=straight rear, belakang_samping=rear three-quarter."""


def classify(path: Path, car: str, model: str) -> dict:
    client, types = _sdk()
    resp = _retry(lambda: client.models.generate_content(
        model=model, contents=[_img(path, 768), CLASSIFY.format(car=car, angles=ANGLES)],
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0)))
    out = _json(resp)
    return out[0] if isinstance(out, list) else out


# --------------------------------------------------------------------------- edit
def edit(src: Path, prompt: str, dest: Path, model: str, aspect: str = "4:5") -> Path:
    client, types = _sdk()
    try:
        cfg = types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"],
                                          image_config=types.ImageConfig(aspect_ratio=aspect))
    except (AttributeError, TypeError):  # older SDK without ImageConfig
        cfg = types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"])
    resp = _retry(lambda: client.models.generate_content(model=model, contents=[_img(src), prompt], config=cfg))
    for cand in resp.candidates or []:
        for part in (cand.content.parts if cand.content else []) or []:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                dest.parent.mkdir(parents=True, exist_ok=True)
                Image.open(BytesIO(part.inline_data.data)).convert("RGB").save(dest, quality=95)
                return dest
    raise RuntimeError(f"Gemini tidak mengembalikan gambar ({(resp.text or '')[:200]})")


# --------------------------------------------------------------------------- locate
LOCATE = """Find these regions in the photo and return JSON only: a list of
{{"label": <the key>, "box_2d": [ymin, xmin, ymax, xmax]}} with coordinates normalized to 0-1000.
Omit a key if it is not visible.
{items}"""


def locate(path: Path, items: dict[str, str], model: str) -> dict[str, list[float]]:
    """items = {key: description}. Returns {key: [x0, y0, x1, y1]} in 0..1."""
    client, types = _sdk()
    listing = "\n".join(f'- "{k}": {v}' for k, v in items.items())
    resp = _retry(lambda: client.models.generate_content(
        model=model, contents=[_img(path), LOCATE.format(items=listing)],
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0)))
    out = {}
    for it in _json(resp) or []:
        try:
            y0, x0, y1, x1 = (float(v) / 1000 for v in it["box_2d"])
        except (KeyError, TypeError, ValueError):
            continue
        if it.get("label") in items and x1 > x0 and y1 > y0:
            out[it["label"]] = [max(x0, 0), max(y0, 0), min(x1, 1), min(y1, 1)]
    return out
