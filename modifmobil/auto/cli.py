"""python -m modifmobil auto <command>

  models                      daftar model Gemini yang tersedia untuk API key kamu
  trends                      ranking mobil (Google Trends Indonesia, atau rotasi)
  generate [--car "Toyota Avanza"]   cari foto -> edit Gemini -> carousel + caption (tanpa posting)
  publish <post_dir> [--dry-run]     posting carousel yang sudah jadi ke Instagram
  run [--dry-run]             satu slot jadwal: pilih mobil tren -> generate -> publish

Uji tanpa API key: tambahkan --offline --images <folder berisi before_<sisi>.jpg>
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config


def add_parser(sub):
    a = sub.add_parser("auto", help="otomasi: tren -> gambar AI -> carousel -> Instagram",
                       description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="auto_cmd", required=True)
    s.add_parser("models")
    t = s.add_parser("trends")
    t.add_argument("--offline", action="store_true")
    for name in ("generate", "run"):
        p = s.add_parser(name)
        p.add_argument("--car", help="paksa mobil tertentu (nama sama seperti di auto.yaml)")
        p.add_argument("--offline", action="store_true", help="tanpa API: pakai foto lokal & edit palsu")
        p.add_argument("--images", help="folder foto lokal untuk --offline")
        if name == "run":
            p.add_argument("--dry-run", action="store_true", help="jangan posting, tampilkan saja")
            p.add_argument("--tries", type=int, default=3, help="coba berapa mobil kalau gagal")
    pb = s.add_parser("publish")
    pb.add_argument("post_dir")
    pb.add_argument("--dry-run", action="store_true")


def main(a):
    from .gemini import FatalGeminiError
    try:
        _main(a)
    except FatalGeminiError as e:
        raise SystemExit(f"\nGemini menolak permintaan (tidak akan beres dengan dicoba ulang):\n{e}\n"
                         "Cek GEMINI_API_KEY, billing, dan nama model (python -m modifmobil auto models).")


def _main(a):
    cfg = load_config()
    if a.auto_cmd == "models":
        from .gemini import list_models, model
        names = list_models()
        print("\n".join(sorted(names)))
        g = cfg["gemini"]
        print(f"\nDipakai -> vision: {model('vision', g['vision_model'])} | edit gambar: {model('image', g['edit_model'])}")
        return
    if a.auto_cmd == "trends":
        from .trends import rank_cars
        cars, src = rank_cars(cfg, offline=a.offline)
        print(f"Sumber: {src}")
        for i, c in enumerate(cars, 1):
            print(f"{i:2}. {c['model']:26} {c.get('score', '')}")
        return
    if a.auto_cmd == "publish":
        from .publish import publish
        publish(Path(a.post_dir), cfg, dry_run=a.dry_run)
        return

    from .pipeline import generate
    from .trends import rank_cars
    offline_dir = None
    if a.offline:
        if not a.images:
            raise SystemExit("--offline butuh --images <folder> berisi before_<sisi>.jpg")
        offline_dir = Path(a.images)
    if a.car:
        match = [c for c in cfg["trends"]["candidates"] if c["model"].lower() == a.car.lower()]
        cars, src = (match or [{"model": a.car, "badge": "SPORT"}]), "manual"
    else:
        cars, src = rank_cars(cfg, offline=a.offline)
    tries = getattr(a, "tries", 1) if not a.car else 1
    for cand in cars[:tries]:
        post_dir = generate(cfg, cand, offline_dir, trend_source=src)
        if not post_dir:
            continue
        if a.auto_cmd == "run":
            from .publish import publish
            publish(post_dir, cfg, dry_run=a.dry_run or a.offline)
        return
    raise SystemExit("Gagal membuat post dari mobil-mobil teratas.")
