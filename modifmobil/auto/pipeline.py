"""Steps 2-7 for one car: stock photos -> AI edit -> post.yaml -> carousel + caption.

`offline=True` replaces every network call (search, Gemini) with local stand-ins so the
whole flow can be tested without API keys: photos come from a local folder named like
`before_depan.jpg`, the "edit" is a recolored copy, and no part detection is done.
"""
from __future__ import annotations

import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import yaml
from PIL import Image, ImageOps

from ..brand import IMAGE_EXTS, load_brand, load_post
from ..caption import write_caption
from ..carousel import render_post
from ..importer import classify as classify_name
from ..scaffold import slugify
from . import gemini
from .config import WORK_DIR, AutoConfig, add_history
from .search import download, image_urls

CHECK_WORKERS = 6
ANGLE_ORDER = ["depan", "depan_samping", "samping", "belakang", "belakang_samping"]


# --------------------------------------------------------------------------- prompt
def build_prompt(tpl: dict, angle: str, car: str, badge: str) -> str:
    v = tpl["views"][angle]
    parts = [tpl["edit_instruction"], tpl["intro"]]
    parts += [f"{sec}: {tpl['sections'][sec]}" for sec in v["sections"]]
    parts.append(tpl["scene"].replace("[VIEW]", v["view"]))
    return "\n\n".join(parts).replace("[CAR MODEL]", car).replace("[BADGE]", badge)


# --------------------------------------------------------------------------- photos
def find_stock_photos(cfg: AutoConfig, car: str, work: Path, offline_dir: Path | None) -> dict:
    """Return {angle: {"path": Path, "source": url}} — best stock photo per angle."""
    if offline_dir:
        found = {}
        for p in sorted(offline_dir.iterdir()):
            state, angle = classify_name(p.stem)
            if p.suffix.lower() in IMAGE_EXTS and state == "before" and angle and angle not in found:
                found[angle] = {"path": p, "source": f"lokal:{p.name}"}
        return found

    s, g = cfg["search"], cfg["gemini"]
    prefer = s.get("prefer_side", "left")
    pool: dict[str, Path] = {}
    for angle in ANGLE_ORDER:
        print(f"    cari & unduh foto {angle}…", flush=True)
        for url in image_urls(cfg, car, angle):
            if url not in pool:
                p = download(url, work / "candidates", int(s.get("min_width", 640)))
                if p:
                    pool[url] = p
    total = len(pool)
    print(f"    {total} foto kandidat diunduh, dicek Gemini ({CHECK_WORKERS} sekaligus)…", flush=True)
    best: dict[str, tuple[float, str, Path]] = {}

    def check(item):
        url, p = item
        return url, p, gemini.classify(p, car, g["vision_model"])

    gemini.model("vision", g["vision_model"])  # choose once, before the threads start
    done = 0
    with ThreadPoolExecutor(max_workers=CHECK_WORKERS) as ex:
        futures = [ex.submit(check, it) for it in pool.items()]
        for fut in as_completed(futures):
            done += 1
            try:
                url, p, c = fut.result()
            except gemini.FatalGeminiError:
                for f in futures:
                    f.cancel()
                raise
            except Exception as e:  # noqa: BLE001
                print(f"    [{done}/{total}] gagal: {str(e)[:120]}", flush=True)
                continue
            a = c.get("angle")
            ok = a in ANGLE_ORDER and c.get("is_target_car") and c.get("is_stock") and c.get("clean")
            print(f"    [{done}/{total}] {a if ok else 'ditolak'}", flush=True)
            if not ok:
                continue
            w = Image.open(p).width
            score = float(c.get("quality", 3)) * 10 + (6 if c.get("side") in (prefer, "center") else 0) + min(w / 400, 5)
            if a not in best or score > best[a][0]:
                best[a] = (score, url, p)
    print(f"    sisi ketemu: {', '.join(a for a in ANGLE_ORDER if a in best) or '-'}", flush=True)
    return {a: {"path": p, "source": url} for a, (_, url, p) in best.items()}


def _fake_edit(src: Path, dest: Path):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    gray = ImageOps.grayscale(im)
    ImageOps.colorize(gray, black=(10, 20, 30), white=(200, 230, 255), mid=(110, 170, 210)).save(dest, quality=92)


def _pad(box, k: float = 0.06):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    return [round(max(0, x0 - w * k), 3), round(max(0, y0 - h * k), 3),
            round(min(1, x1 + w * k), 3), round(min(1, y1 + h * k), 3)]


# --------------------------------------------------------------------------- main
def generate(cfg: AutoConfig, cand: dict, offline_dir: Path | None = None, trend_source: str = "") -> Path | None:
    tpl, g = cfg.template, cfg["gemini"]
    car, badge = cand["model"], cand.get("badge", "SPORT")
    make, _, model = car.partition(" ")
    slug = f"{datetime.now():%Y%m%d-%H%M}-{slugify(car)}"
    post_dir = WORK_DIR / slug
    img_dir, work = post_dir / "images", post_dir / "work"
    img_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{car}] cari foto stok…")

    photos = find_stock_photos(cfg, car, work, offline_dir)
    need = int(cfg["search"].get("min_angles", 3))
    if len(photos) < need:
        print(f"  ! hanya {len(photos)} sisi ketemu (minimal {need}); lewati {car}.")
        shutil.rmtree(post_dir, ignore_errors=True)
        return None

    prompts, sources, boxes = {}, {}, {}
    for angle in [a for a in ANGLE_ORDER if a in photos]:
        before = img_dir / f"before_{angle}.jpg"
        ImageOps.exif_transpose(Image.open(photos[angle]["path"])).convert("RGB").save(before, quality=95)
        after = img_dir / f"after_{angle}.jpg"
        prompts[angle] = build_prompt(tpl, angle, car, badge)
        sources[angle] = photos[angle]["source"]
        print(f"  edit {angle}… (bisa 10-60 detik)", flush=True)
        try:
            if offline_dir:
                _fake_edit(before, after)
            else:
                gemini.edit(before, prompts[angle], after, g["edit_model"], g.get("aspect_ratio", "4:5"))
        except gemini.FatalGeminiError:
            raise
        except Exception as e:  # noqa: BLE001 — one failed angle shouldn't kill the post
            print(f"  ! edit {angle} gagal: {e}")
            before.unlink(missing_ok=True)
            continue

    angles = [a for a in ANGLE_ORDER if (img_dir / f"after_{a}.jpg").exists()]
    if len(angles) < need:
        print(f"  ! hanya {len(angles)} sisi berhasil diedit; lewati {car}.")
        return None

    # where is the car / which parts — for framing and detail slides
    max_slides = int(cfg["render"].get("max_slides", 10))
    budget = max(0, max_slides - 2 - len(angles))
    detail_cands = [d for d in tpl.get("details", []) if d["from"] in angles]
    for angle in angles:
        items = {"car": "the whole car including all wheels"}
        items.update({f"d{i}": d["find"] for i, d in enumerate(detail_cands) if d["from"] == angle})
        for state in ("before", "after"):
            try:
                found = {} if offline_dir else gemini.locate(img_dir / f"{state}_{angle}.jpg", items, g["vision_model"])
            except gemini.FatalGeminiError:
                raise
            except Exception as e:  # noqa: BLE001
                print(f"  ! deteksi {state} {angle} gagal: {e}")
                found = {}
            boxes[(state, angle)] = found

    angle_cfg = {}
    for a in angles:
        c = {}
        if "car" in boxes[("after", a)]:
            c["box"] = _pad(boxes[("after", a)]["car"])
        if "car" in boxes[("before", a)]:
            c["before_box"] = _pad(boxes[("before", a)]["car"])
        if not c:
            c["fit"] = "contain"
        angle_cfg[a] = c

    details = []
    for i, d in enumerate(detail_cands):
        if len(details) >= budget:
            break
        ab, bb = boxes[("after", d["from"])].get(f"d{i}"), boxes[("before", d["from"])].get(f"d{i}")
        if ab and bb:
            details.append({"from": d["from"], "label": d["label"], "box": _pad(ab, 0.15),
                            "before_box": _pad(bb, 0.15), "mods": d.get("mods", [])})

    cover_angle = next(a for a in ("depan_samping", "belakang_samping", "depan", "samping", "belakang") if a in angles)
    cover = {"angle": cover_angle}
    if "box" in angle_cfg[cover_angle]:
        cover["after_box"] = angle_cfg[cover_angle]["box"]
    if "before_box" in angle_cfg[cover_angle]:
        cover["before_box"] = angle_cfg[cover_angle]["before_box"]

    mods = [{**m, "angles": [a for a in m.get("angles", []) if a in angles]} for m in tpl["mods"]]
    post = {
        "car": {"make": make, "model": model or car, "color": tpl.get("color", "")},
        "title": tpl["title"].replace("[MODEL]", (model or car).upper()),
        "subtitle": f"Konsep modif • {car}",
        "enhance": cfg["render"].get("enhance", "natural"),
        "layout": "inset",
        "mods": mods,
        "angles": angle_cfg,
        "details": details,
        "cover": cover,
        "outro": {"enabled": True, "cta": "Mau mobilmu dimodif AI?"},
        "auto": {"model": car, "badge": badge, "template": tpl.get("name"), "trend_source": trend_source,
                 "sources": sources},
    }
    (post_dir / "post.yaml").write_text(yaml.safe_dump(post, allow_unicode=True, sort_keys=False), encoding="utf-8")
    out = post_dir / "out"
    out.mkdir(exist_ok=True)
    (out / "prompts.txt").write_text("\n\n".join(f"=== {a} ===\n{p}" for a, p in prompts.items()), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)

    p = load_post(post_dir, load_brand())
    slides = render_post(p)
    write_caption(p)
    print(f"  ✓ {len(slides)} slide + caption -> {out}")
    add_history({"model": car, "slug": slug, "status": "generated", "angles": angles})
    return post_dir
