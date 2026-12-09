"""Generate AI image prompts so BEFORE & AFTER stay consistent across all 5 angles.

Alur yang disarankan:
  1. BEFORE  — pakai foto asli mobil, ATAU generate dari prompt BEFORE (text-to-image).
  2. AFTER   — pakai model *image editing* (upload foto BEFORE sisi itu + prompt EDIT).
               Ini jauh lebih konsisten daripada generate AFTER dari nol.
  3. Simpan ke images/before_<sisi>.jpg dan images/after_<sisi>.jpg.
"""
from __future__ import annotations

from .brand import Post

NEGATIVE = ("no people, no text, no watermark, no logos, no license plate text, no extra wheels, "
            "no distorted body panels, no cropped car")


def _scene(post: Post) -> str:
    s = post.data.get("scene") or {}
    return ", ".join(x for x in (
        s.get("location", "empty concrete parking garage rooftop"),
        s.get("lighting", "golden hour soft light"),
        s.get("camera", "shot on full-frame camera, 35mm lens, f/4, photorealistic, high detail"),
    ) if x)


def _mod(m: dict) -> str:
    """English description for the image model (field `prompt`), else the Indonesian label."""
    return m.get("prompt") or f"{m['part']}: {m.get('detail', '')}"


def build_prompts(post: Post) -> str:
    b = post.brand
    c = post.car
    car = f"{c.get('year', '')} {c.get('make', '')} {c.get('model', '')}".strip()
    color = c.get("color", "")
    style = b.style(post.style_key)
    scene = _scene(post)
    all_mods = "; ".join(_mod(m) for m in post.mods)

    out = [f"# Prompt AI — {post.car_name} ({style['label']})", "",
           "Pakai **scene, lighting & kamera yang sama** di semua sisi supaya carousel terlihat satu sesi foto.",
           "Untuk AFTER, paling konsisten: upload foto BEFORE sisi tersebut ke model image-editing, lalu tempel prompt EDIT.",
           "", f"**Negative / hindari:** {NEGATIVE}", "",
           f"**Simpan sebagai:** `images/before_<sisi>.jpg` dan `images/after_<sisi>.jpg`", ""]

    for a in b.angles:
        k = a["key"]
        mods = post.mods_for(k) or post.mods
        mods_txt = "; ".join(_mod(m) for m in mods)
        out += [f"## {a['label']} ({a['en']}) — `{k}`", "",
                "**BEFORE (text-to-image):**", "```",
                f"Photorealistic photo of a completely stock, unmodified {car} in {color} paint, "
                f"factory wheels and factory ride height, {a['prompt']}, whole car in frame, {scene}. "
                f"Aspect ratio 4:5.", "```", "",
                "**AFTER (image edit — upload foto BEFORE sisi ini):**", "```",
                f"Edit this photo. Keep the exact same car, camera angle, framing, background and lighting. "
                f"Transform it into a {style['prompt']}. Visible modifications: {mods_txt}. "
                f"Keep the {color} paint unless a modification says otherwise. Photorealistic, "
                f"realistic panel gaps and reflections, 4:5.", "```", "",
                "**AFTER (text-to-image, kalau tidak pakai edit):**", "```",
                f"Photorealistic photo of a modified {car}, {style['prompt']}, {a['prompt']}, whole car in frame. "
                f"Modifications: {all_mods}. {scene}. Aspect ratio 4:5.", "```", ""]
    return "\n".join(out)


def write_prompts(post: Post):
    out = post.dir / "out"
    out.mkdir(exist_ok=True)
    p = out / "prompts.md"
    p.write_text(build_prompts(post), encoding="utf-8")
    return p
