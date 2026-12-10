"""Steps 2-7 for one car: stock photos -> AI edit -> post.yaml -> carousel + caption.

`offline=True` replaces every network call (search, Gemini) with local stand-ins so the
whole flow can be tested without API keys: photos come from a local folder named like
`before_depan.jpg`, the "edit" is a recolored copy, and no part detection is done.
"""
from __future__ import annotations

import shutil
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

CHECK_BATCH = 8
ANGLE_ORDER = ["depan", "depan_samping", "samping", "belakang", "belakang_samping"]


# --------------------------------------------------------------------------- prompt
def build_prompt(tpl: dict, angle: str, car: str, badge: str) -> str:
    v = tpl["views"][angle]
    parts = [tpl["edit_instruction"], tpl["intro"]]
    parts += [f"{sec}: {tpl['sections'][sec]}" for sec in v["sections"]]
    parts.append(tpl["scene"].replace("[VIEW]", v["view"]))
    return "\n\n".join(parts).replace("[CAR MODEL]", car).replace("[BADGE]", badge)


# --------------------------------------------------------------------------- photos
def find_stock_photos(cfg: AutoConfig, car: str, work: Path, offline_dir: Path | None,
                      check: bool = True) -> dict:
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
    by_query: dict[str, list[str]] = {a: [] for a in ANGLE_ORDER}
    for angle in ANGLE_ORDER:
        print(f"    cari & unduh foto {angle}…", flush=True)
        for url in image_urls(cfg, car, angle):
            if url not in pool:
                p = download(url, work / "candidates", int(s.get("min_width", 640)))
                if p:
                    pool[url] = p
                    by_query[angle].append(url)
    if not check:
        return _unchecked(pool, by_query)
    total = len(pool)
    print(f"    {total} foto kandidat diunduh, dicek Gemini ({CHECK_BATCH} foto per permintaan)…", flush=True)
    best: dict[str, tuple[float, str, Path]] = {}
    items = list(pool.items())
    for start in range(0, total, CHECK_BATCH):
        chunk = items[start:start + CHECK_BATCH]
        try:
            results = gemini.classify_batch([p for _, p in chunk], car, g["vision_model"])
        except gemini.FatalGeminiError as e:
            if not best and start == 0:
                print(f"    ! Gemini tidak bisa dipakai ({str(e)[:120]}…)\n"
                      "      -> pilih foto teratas hasil pencarian tanpa dicek; cek sendiri di folder kandidat/",
                      flush=True)
                return _unchecked(pool, by_query)
            raise
        except Exception as e:  # noqa: BLE001
            print(f"    [{start + len(chunk)}/{total}] gagal: {str(e)[:150]}", flush=True)
            continue
        labels = []
        for (url, p), c in zip(chunk, results):
            a = c.get("angle")
            ok = a in ANGLE_ORDER and c.get("is_target_car") and c.get("is_stock") and c.get("clean")
            labels.append(a if ok else "x")
            if not ok:
                continue
            w = Image.open(p).width
            score = float(c.get("quality", 3)) * 10 + (6 if c.get("side") in (prefer, "center") else 0) + min(w / 400, 5)
            if a not in best or score > best[a][0]:
                best[a] = (score, url, p)
        print(f"    [{start + len(chunk)}/{total}] {' '.join(labels)}", flush=True)
    print(f"    sisi ketemu: {', '.join(a for a in ANGLE_ORDER if a in best) or '-'}", flush=True)
    return {a: {"path": p, "source": url} for a, (_, url, p) in best.items()}


def _unchecked(pool: dict[str, Path], by_query: dict[str, list[str]], keep: int = 4) -> dict:
    """No Gemini check: take the top search results per angle query; keep a few spares."""
    used, out = set(), {}
    for angle in ANGLE_ORDER:
        urls = [u for u in by_query[angle] if u not in used][:keep]
        if urls:
            used.update(urls)
            out[angle] = {"path": pool[urls[0]], "source": urls[0], "spares": [pool[u] for u in urls[1:]],
                          "unchecked": True}
    return out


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
MANUAL_HOWTO = """CARA EDIT DI GEMINI (gratis dengan Google AI Pro)
==================================================
Untuk setiap sisi di folder ini (1_depan, 2_depan_samping, ...):
  1. Buka gemini.google.com, mulai chat baru, pilih mode/model pembuat gambar.
  2. Upload foto  <nomor>_<sisi>.jpg
  3. Copy-paste isi  <nomor>_<sisi>_prompt.txt  lalu kirim.
  4. Download hasilnya, simpan ke folder  hasil\\  dengan nama sisinya, contoh:
        hasil\\depan.jpg   hasil\\depan_samping.jpg   hasil\\samping.jpg ...
  Kalau hasilnya aneh (mobil berubah bentuk), minta ulang / regenerate.
  Sisi yang dilewati tidak apa-apa; minimal {need} sisi.

Setelah selesai, jalankan:
  python -m modifmobil auto finish {post}
{extra}"""


def _new_post_dir(car: str) -> Path:
    post_dir = WORK_DIR / f"{datetime.now():%Y%m%d-%H%M}-{slugify(car)}"
    (post_dir / "images").mkdir(parents=True, exist_ok=True)
    return post_dir


def _write_meta(post_dir: Path, meta: dict):
    (post_dir / "meta.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _read_meta(post_dir: Path) -> dict:
    return yaml.safe_load((post_dir / "meta.yaml").read_text(encoding="utf-8"))


def _collect_photos(cfg, cand, post_dir, offline_dir, check) -> dict | None:
    car = cand["model"]
    print(f"[{car}] cari foto stok…", flush=True)
    work = post_dir / "work"
    photos = find_stock_photos(cfg, car, work, offline_dir, check=check)
    need = int(cfg["search"].get("min_angles", 3))
    if len(photos) < need:
        print(f"  ! hanya {len(photos)} sisi ketemu (minimal {need}); lewati {car}.")
        shutil.rmtree(post_dir, ignore_errors=True)
        return None
    for angle, ph in photos.items():
        ImageOps.exif_transpose(Image.open(ph["path"])).convert("RGB").save(
            post_dir / "images" / f"before_{angle}.jpg", quality=95)
    return photos


def prepare(cfg: AutoConfig, cand: dict, offline_dir: Path | None = None, trend_source: str = "",
            check: bool = True) -> Path | None:
    """Steps 1-4 without the AI edit: before photos + one prompt per angle for the Gemini app."""
    car, badge = cand["model"], cand.get("badge", "SPORT")
    post_dir = _new_post_dir(car)
    photos = _collect_photos(cfg, cand, post_dir, offline_dir, check)
    if not photos:
        return None
    kit = post_dir / "untuk_gemini"
    (post_dir / "hasil").mkdir(exist_ok=True)
    kit.mkdir(exist_ok=True)
    unchecked = False
    for n, angle in enumerate([a for a in ANGLE_ORDER if a in photos], 1):
        shutil.copy(post_dir / "images" / f"before_{angle}.jpg", kit / f"{n}_{angle}.jpg")
        prompt = build_prompt(cfg.template, angle, car, badge) + "\n\nOutput: one photorealistic image, portrait 4:5."
        (kit / f"{n}_{angle}_prompt.txt").write_text(prompt, encoding="utf-8")
        for k, spare in enumerate(photos[angle].get("spares", []), 2):
            (post_dir / "kandidat").mkdir(exist_ok=True)
            shutil.copy(spare, post_dir / "kandidat" / f"{angle}_{k}.jpg")
        unchecked |= bool(photos[angle].get("unchecked"))
    extra = ("\nCATATAN: foto belum dicek AI. Kalau foto di untuk_gemini\\ salah (mobil lain / sisi salah),\n"
             "ganti dengan foto dari folder kandidat\\ (salin & beri nama yang sama).\n") if unchecked else ""
    rel = post_dir.relative_to(post_dir.parents[2]) if len(post_dir.parents) > 2 else post_dir
    (kit / "CARA_EDIT.txt").write_text(MANUAL_HOWTO.format(
        need=cfg["search"].get("min_angles", 3), post=str(rel).replace("/", "\\"), extra=extra), encoding="utf-8")
    _write_meta(post_dir, {"model": car, "badge": badge, "trend_source": trend_source,
                           "sources": {a: photos[a]["source"] for a in photos}})
    shutil.rmtree(post_dir / "work", ignore_errors=True)
    add_history({"model": car, "slug": post_dir.name, "status": "prepared", "angles": sorted(photos)})
    print(f"  ✓ siap diedit: {kit}\n    baca {kit / 'CARA_EDIT.txt'}", flush=True)
    return post_dir


def _import_results(post_dir: Path) -> list[str]:
    """untuk_gemini/<n>_<angle>.jpg -> before (user may have swapped it);
    hasil/<angle>.* -> images/after_<angle>.jpg."""
    kit = post_dir / "untuk_gemini"
    for p in sorted(kit.glob("*")) if kit.exists() else []:
        angle = p.stem.split("_", 1)[-1]
        if p.suffix.lower() in IMAGE_EXTS and angle in ANGLE_ORDER:
            ImageOps.exif_transpose(Image.open(p)).convert("RGB").save(
                post_dir / "images" / f"before_{angle}.jpg", quality=95)
    got = []
    for p in sorted((post_dir / "hasil").glob("*")) if (post_dir / "hasil").exists() else []:
        if p.suffix.lower() not in IMAGE_EXTS:
            continue
        _, angle = classify_name(p.stem)
        if not angle:
            print(f"  ! {p.name}: nama tidak menyebut sisi (depan/depan_samping/samping/belakang/belakang_samping)")
            continue
        if not (post_dir / "images" / f"before_{angle}.jpg").exists():
            print(f"  ! {p.name}: tidak ada foto before untuk sisi {angle}")
            continue
        ImageOps.exif_transpose(Image.open(p)).convert("RGB").save(
            post_dir / "images" / f"after_{angle}.jpg", quality=95)
        got.append(angle)
    return got


def finish(cfg: AutoConfig, post_dir: Path, detect: bool = True, offline: bool = False) -> Path | None:
    """After the edits exist: find car/parts (optional), write post.yaml, render, caption."""
    tpl, g = cfg.template, cfg["gemini"]
    meta = _read_meta(post_dir)
    car, img_dir = meta["model"], post_dir / "images"
    make, _, model = car.partition(" ")
    imported = _import_results(post_dir)
    if imported:
        print(f"  hasil edit dipakai: {', '.join(imported)}")
    angles = [a for a in ANGLE_ORDER if (img_dir / f"after_{a}.jpg").exists() and (img_dir / f"before_{a}.jpg").exists()]
    need = int(cfg["search"].get("min_angles", 3))
    if len(angles) < need:
        print(f"  ! baru {len(angles)} sisi punya hasil edit (minimal {need}). Simpan hasil di {post_dir / 'hasil'}")
        return None

    max_slides = int(cfg["render"].get("max_slides", 10))
    budget = max(0, max_slides - 2 - len(angles))
    detail_cands = [d for d in tpl.get("details", []) if d["from"] in angles]
    boxes = {(s, a): {} for s in ("before", "after") for a in angles}
    if detect and not offline:
        print("  cari posisi mobil & part (Gemini)…", flush=True)
        try:
            for angle in angles:
                items = {"car": "the whole car including all wheels"}
                items.update({f"d{i}": d["find"] for i, d in enumerate(detail_cands) if d["from"] == angle})
                for state in ("before", "after"):
                    try:
                        boxes[(state, angle)] = gemini.locate(img_dir / f"{state}_{angle}.jpg", items, g["vision_model"])
                    except gemini.FatalGeminiError:
                        raise
                    except Exception as e:  # noqa: BLE001
                        print(f"  ! deteksi {state} {angle} gagal: {e}")
        except gemini.FatalGeminiError as e:
            print(f"  ! Gemini tidak bisa dipakai ({str(e)[:100]}…); crop otomatis & slide detail dilewati.")

    angle_cfg = {}
    for a in angles:
        c = {}
        if "car" in boxes[("after", a)]:
            c["box"] = _pad(boxes[("after", a)]["car"])
        if "car" in boxes[("before", a)]:
            c["before_box"] = _pad(boxes[("before", a)]["car"])
        if "box" not in c:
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
        "auto": {"model": car, "badge": meta.get("badge"), "template": tpl.get("name"),
                 "trend_source": meta.get("trend_source"), "sources": meta.get("sources", {})},
    }
    (post_dir / "post.yaml").write_text(yaml.safe_dump(post, allow_unicode=True, sort_keys=False), encoding="utf-8")
    p = load_post(post_dir, load_brand())
    slides = render_post(p)
    write_caption(p)
    print(f"  ✓ {len(slides)} slide + caption -> {post_dir / 'out'}", flush=True)
    add_history({"model": car, "slug": post_dir.name, "status": "generated", "angles": angles})
    return post_dir


def generate(cfg: AutoConfig, cand: dict, offline_dir: Path | None = None, trend_source: str = "") -> Path | None:
    """Fully automatic (needs Gemini API with image quota): prepare + API edit + finish."""
    tpl, g = cfg.template, cfg["gemini"]
    car, badge = cand["model"], cand.get("badge", "SPORT")
    post_dir = _new_post_dir(car)
    photos = _collect_photos(cfg, cand, post_dir, offline_dir, check=True)
    if not photos:
        return None
    _write_meta(post_dir, {"model": car, "badge": badge, "trend_source": trend_source,
                           "sources": {a: photos[a]["source"] for a in photos}})
    prompts = {}
    for angle in [a for a in ANGLE_ORDER if a in photos]:
        before, after = post_dir / "images" / f"before_{angle}.jpg", post_dir / "images" / f"after_{angle}.jpg"
        prompts[angle] = build_prompt(tpl, angle, car, badge)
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
    out = post_dir / "out"
    out.mkdir(exist_ok=True)
    (out / "prompts.txt").write_text("\n\n".join(f"=== {a} ===\n{p}" for a, p in prompts.items()), encoding="utf-8")
    shutil.rmtree(post_dir / "work", ignore_errors=True)
    return finish(cfg, post_dir, detect=True, offline=bool(offline_dir))
