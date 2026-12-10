"""Gemini calls: classify stock photos, edit them with the prompt, locate parts for crops.

Uses the official `google-genai` SDK (pip install google-genai) with GEMINI_API_KEY.
"""
from __future__ import annotations

import json
import re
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
        try:  # don't wait forever on a hung request (ms)
            _client = genai.Client(api_key=secret("GEMINI_API_KEY"), http_options=types.HttpOptions(timeout=120_000))
        except (AttributeError, TypeError):
            _client = genai.Client(api_key=secret("GEMINI_API_KEY"))
    return _client, types


def _img(path: Path, max_side: int = 1536) -> Image.Image:
    im = Image.open(path).convert("RGB")
    im.thumbnail((max_side, max_side))
    return im


class FatalGeminiError(RuntimeError):
    """Error that retrying or trying another photo won't fix (bad key, unknown model, ...)."""


def _status(e: Exception) -> int | None:
    code = getattr(e, "code", None) or getattr(e, "status_code", None)
    try:
        return int(code)
    except (TypeError, ValueError):
        m = re.match(r"\s*(\d{3})\b", str(e))
        return int(m.group(1)) if m else None


def _retry(fn, tries: int = 5):
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            code, msg = _status(e), str(e)
            if code in (400, 401, 403, 404):  # not transient: stop now
                raise FatalGeminiError(msg[:400]) from e
            if code == 429:
                if re.search(r"PerDay|per day|limit: 0\b", msg, re.I):
                    raise FatalGeminiError(
                        "Kuota Gemini habis (batas harian, atau model ini tidak punya kuota di tier gratis). "
                        "Aktifkan billing di aistudio.google.com atau tunggu besok.\n" + msg[:300]) from e
                m = re.search(r"retryDelay['\"]?\s*:\s*['\"]?(\d+(?:\.\d+)?)s", msg)
                wait = float(m.group(1)) + 2 if m else 30 * (i + 1)
            else:
                wait = 8 * (i + 1)
            if i == tries - 1:
                raise
            print(f"    ! Gemini {code or type(e).__name__}: tunggu {wait:.0f}s lalu ulang", flush=True)
            time.sleep(wait)


# --------------------------------------------------------------------------- model choice
_chosen: dict[str, str] = {}
_lock = __import__("threading").Lock()


def list_models() -> list[str]:
    client, _ = _sdk()
    names = []
    for m in client.models.list():
        actions = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None) or []
        if actions and "generateContent" not in actions:
            continue
        names.append(m.name.removeprefix("models/"))
    return names


def _version(name: str) -> float:
    m = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0.0


def model(kind: str, configured: str | None) -> str:
    """kind = 'vision' | 'image'. `configured` = name from auto.yaml or 'auto'.
    If the configured model isn't offered to this API key, pick the newest suitable one."""
    with _lock:
        if kind in _chosen:
            return _chosen[kind]
        return _choose(kind, configured)


def _choose(kind: str, configured: str | None) -> str:
    names = list_models()
    if configured and configured != "auto" and configured in names:
        _chosen[kind] = configured
        return configured
    if kind == "image":
        pool = [n for n in names if n.startswith("gemini") and "image" in n]
        rank = lambda n: (_version(n), "flash" in n, "preview" not in n)  # noqa: E731 — newest, cheaper, stable
    else:
        bad = ("image", "tts", "audio", "live", "embedding", "thinking", "computer", "robotics", "native")
        pool = [n for n in names if n.startswith("gemini") and "flash" in n and not any(b in n for b in bad)]
        rank = lambda n: (_version(n), "preview" not in n and "exp" not in n, "lite" not in n)  # noqa: E731
    if not pool:
        raise FatalGeminiError(f"Tidak ada model Gemini untuk '{kind}' di akun ini. Tersedia: {', '.join(names)}")
    best = max(pool, key=rank)
    if configured and configured != "auto":
        print(f"    ! model {configured} tidak tersedia, pakai {best}")
    else:
        print(f"    model {kind}: {best}")
    _chosen[kind] = best
    return best


def _json(resp) -> dict | list:
    t = (resp.text or "").strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    return json.loads(t)


# --------------------------------------------------------------------------- classify
CLASSIFY = """You check {n} candidate photos (Photo 1 .. Photo {n}, in order) for an Instagram post
about the car "{car}". Answer in JSON only: a list with exactly one object per photo, in the same order:
{{"photo": <number>,
  "is_target_car": bool,   // really a {car} (correct model & generation look-alike is OK), one car, whole car visible
  "is_stock": bool,        // factory look: no body kit, no aftermarket wheels, no wrap
  "angle": one of {angles} or "other",
  "side": "left" | "right" | "center",   // which side of the car faces the camera
  "clean": bool,           // no big watermark/text overlay, not a collage, not a drawing/render of another car
  "quality": 1-5}}         // sharpness, lighting, whole car in frame
Angle meanings: depan=straight front, depan_samping=front three-quarter, samping=side profile,
belakang=straight rear, belakang_samping=rear three-quarter."""


def classify_batch(paths: list[Path], car: str, model_name: str) -> list[dict]:
    """Check several photos in ONE request (saves quota). Returns one dict per path, same order."""
    client, types = _sdk()
    name = model("vision", model_name)
    contents: list = [CLASSIFY.format(car=car, angles=ANGLES, n=len(paths))]
    for i, p in enumerate(paths, 1):
        contents += [f"Photo {i}:", _img(p, 640)]
    resp = _retry(lambda: client.models.generate_content(
        model=name, contents=contents,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0)))
    out = _json(resp)
    out = out if isinstance(out, list) else [out]
    by_num = {int(o.get("photo", i + 1)): o for i, o in enumerate(out) if isinstance(o, dict)}
    return [by_num.get(i, {}) for i in range(1, len(paths) + 1)]


def classify(path: Path, car: str, model_name: str) -> dict:
    return classify_batch([path], car, model_name)[0]


# --------------------------------------------------------------------------- edit
def edit(src: Path, prompt: str, dest: Path, model_name: str, aspect: str = "4:5") -> Path:
    client, types = _sdk()
    name = model("image", model_name)
    try:
        cfg = types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"],
                                          image_config=types.ImageConfig(aspect_ratio=aspect))
    except (AttributeError, TypeError):  # older SDK without ImageConfig
        cfg = types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"])
    resp = _retry(lambda: client.models.generate_content(model=name, contents=[_img(src), prompt], config=cfg))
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


def locate(path: Path, items: dict[str, str], model_name: str) -> dict[str, list[float]]:
    """items = {key: description}. Returns {key: [x0, y0, x1, y1]} in 0..1."""
    client, types = _sdk()
    name = model("vision", model_name)
    listing = "\n".join(f'- "{k}": {v}' for k, v in items.items())
    resp = _retry(lambda: client.models.generate_content(
        model=name, contents=[_img(path), LOCATE.format(items=listing)],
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
