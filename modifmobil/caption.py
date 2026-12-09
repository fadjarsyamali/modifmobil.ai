"""Caption + hashtag generator (Bahasa Indonesia, gaya santai otomotif).

Deterministic per post (seed = slug), so re-running gives the same caption
unless you pass a different --variant.
"""
from __future__ import annotations

import random
import re

from .brand import Post

HOOKS = [
    "Dari mobil harian jadi {style} yang bikin noleh 2x. Setuju? 🔥",
    "{model} stok vs versi {style}… kamu pilih yang mana? 👀",
    "Kalau {model} kamu dimodif begini, berani dibawa ke kantor? 😏",
    "Before: biasa aja. After: ini sih udah beda kasta. ⚡",
    "Konsep {style} buat {model} — geser sampai akhir, detailnya gila. 👉",
    "Budget belum ada, tapi bayangin dulu boleh dong. {model} versi {style} 💭",
]

QUESTIONS = [
    "Bagian mana yang paling kamu suka? Tulis nomor slide-nya di komentar 👇",
    "Kasih nilai 1–10 buat build ini di komentar 👇",
    "Kurang apa lagi biar makin sempurna? Komentar di bawah 👇",
    "Tag temen yang punya {model} biar dia iri 😂👇",
]

CTAS = [
    "📩 Mau mobilmu dimodif AI juga? DM foto mobilmu (5 sisi kalau bisa) — siapa tahu jadi konten berikutnya!",
    "🔖 Save buat referensi modif kamu & follow {handle} buat konsep modif tiap minggu.",
    "📩 Request mobil berikutnya lewat DM. Yang paling banyak diminta, kita garap duluan!",
]


def _tag(s: str) -> str:
    return "#" + re.sub(r"[^0-9a-z]", "", str(s).lower())


def build_hashtags(post: Post, rng: random.Random) -> tuple[list[str], list[str]]:
    """Return (hashtags to post, cadangan/bank for rotation)."""
    h = post.brand.data["hashtags"]
    limit = int(h.get("max_hashtags", 5))
    car = post.car
    car_tags = [_tag(f"{car.get('make', '')}{car.get('model', '')}"), _tag(car.get("make", ""))]
    car_tags += [_tag(t) for t in (post.data.get("extra_hashtags") or [])]
    style = list(h["style"].get(post.style_key, []))
    niche = list(h["niche"])
    rng.shuffle(style)
    rng.shuffle(niche)

    # priority: brand → mobil → gaya → niche umum
    ordered = list(h["brand"]) + car_tags[:1] + style[:1] + niche[:2] + car_tags[1:] + style[1:] + niche[2:]
    seen, uniq = set(), []
    for t in ordered:
        if t not in seen and len(t) > 1:
            seen.add(t)
            uniq.append(t)
    return uniq[:limit], uniq[limit:]


def build_caption(post: Post, variant: int = 0) -> dict:
    b = post.brand
    rng = random.Random(f"{post.dir.name}:{variant}")
    style_label = b.style(post.style_key)["label"]
    fmt = {"style": style_label, "model": post.car.get("model", "mobil"), "handle": b.data["handle"]}

    hook = post.data.get("hook") or rng.choice(HOOKS).format(**fmt)
    lines = [hook, ""]
    lines.append(f"🚗 {post.car_name}" + (f" • {post.car['color']}" if post.car.get("color") else ""))
    lines.append(f"🎨 Konsep: {style_label}")
    if post.mods:
        lines += ["", "🔧 Spek modif:"]
        lines += [f"• {m['part']}: {m.get('detail', '')}".rstrip(": ") for m in post.mods]
    angles = [b.angle(k)["label"].title() for k in post.angle_keys]
    details = [str(d.get("label", "")).title() for d in (post.data.get("details") or [])
               if d.get("from") in post.angle_keys and d.get("box")]
    if angles:
        lines += ["", f"👉 Geser buat lihat {', '.join(angles + details)}."]
    lines += ["", rng.choice(QUESTIONS).format(**fmt), rng.choice(CTAS).format(**fmt)]
    lines += ["", f"⚠️ Ini konsep visual hasil AI, bukan foto modifikasi asli."]

    tags, bank = build_hashtags(post, rng)
    lines += ["", " ".join(tags)]
    alt_text = (f"Perbandingan before-after {post.car_name}: versi standar dan konsep modifikasi "
                f"{style_label} buatan AI, dilihat dari {', '.join(a.lower() for a in angles)}.")
    return {"caption": "\n".join(lines), "hashtags": tags, "bank": bank, "alt_text": alt_text}


def write_caption(post: Post, variant: int = 0):
    c = build_caption(post, variant)
    out = post.dir / "out"
    out.mkdir(exist_ok=True)
    (out / "caption.txt").write_text(c["caption"] + "\n", encoding="utf-8")
    extra = [
        "# Hashtag terpakai", " ".join(c["hashtags"]), "",
        "# Bank hashtag cadangan (rotasi di post lain / ganti kalau reach turun)", " ".join(c["bank"]), "",
        "# Alt text (Advanced settings → Accessibility)", c["alt_text"], "",
    ]
    (out / "hashtags.txt").write_text("\n".join(extra), encoding="utf-8")
    return c
