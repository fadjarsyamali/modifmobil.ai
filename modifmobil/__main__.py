"""CLI: python -m modifmobil <command> ...

  new <slug> [--make --model --year --color --title]   buat folder post baru
  import <folder> <slug> [--make ...]   salin gambar kamu ke posts/<slug>/images (dinamai otomatis)
  render  <post_dir>     render slide carousel               -> out/slide_XX.jpg + preview.jpg
  caption <post_dir>     caption + hashtag + alt text        -> out/caption.txt, out/hashtags.txt
  build   <post_dir>     render + caption sekaligus
  grid    <post_dir>     foto + garis koordinat 0..1         -> out/grid/ (untuk isi `box` crop detail)
  brandkit               foto profil, cover highlight, brand sheet -> brand/kit/
  demo                   buat post contoh dengan gambar placeholder lalu build
  auto ...               otomasi penuh: tren -> gambar AI -> carousel -> Instagram (lihat AUTOPOST.md)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .brand import ROOT, load_brand, load_post


def _car_args(p):
    p.add_argument("--make", default="Honda")
    p.add_argument("--model", default="Civic")
    p.add_argument("--year", default=2010)
    p.add_argument("--color", default="white")
    p.add_argument("--title")


def main(argv=None):
    p = argparse.ArgumentParser(prog="modifmobil", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("new")
    n.add_argument("slug")
    _car_args(n)

    im = sub.add_parser("import")
    im.add_argument("folder")
    im.add_argument("slug")
    _car_args(im)

    for name in ("render", "caption", "build", "grid"):
        s = sub.add_parser(name)
        s.add_argument("post_dir")
        if name in ("caption", "build"):
            s.add_argument("--variant", type=int, default=0, help="ganti angka untuk variasi caption lain")

    sub.add_parser("brandkit")
    sub.add_parser("demo")
    from .auto.cli import add_parser as add_auto
    add_auto(sub)
    a = p.parse_args(argv)
    if a.cmd == "auto":
        from .auto.cli import main as auto_main
        return auto_main(a)
    brand = load_brand()

    if a.cmd in ("new", "import"):
        from .scaffold import new_post, slugify
        d = ROOT / "posts" / slugify(a.slug)
        if not (d / "post.yaml").exists():
            new_post(a.slug, a.make, a.model, a.year, a.color, a.title)
            print(f"Post baru : {d/'post.yaml'}")
        if a.cmd == "import":
            from .importer import import_images
            done, skipped = import_images(Path(a.folder), d, brand)
            for (state, angle), src in sorted(done.items()):
                print(f"  {state:6} {angle:17} <- {src.name}")
            if skipped:
                print("  ! tidak dikenali / dobel (ganti nama file, mis. 'after_depan.jpg'):")
                for s in skipped:
                    print(f"      {s.name}")
            missing = [f"{s}_{k['key']}" for k in brand.angles for s in ("before", "after")
                       if (s, k["key"]) not in done and not any((d / "images").glob(f"{s}_{k['key']}.*"))]
            if missing:
                print(f"  ! belum ada: {', '.join(missing)}")
        print(f"Lanjut    : isi {d/'post.yaml'} (mobil & daftar modif), lalu: python -m modifmobil build posts/{d.name}")
        return
    if a.cmd == "brandkit":
        from .brandkit import write_brandkit
        print(f"Brand kit: {write_brandkit(brand)}")
        return
    if a.cmd == "demo":
        from .scaffold import demo_post
        a.post_dir, a.variant, a.cmd = str(demo_post(brand)), 0, "build"

    post = load_post(a.post_dir, brand)
    if a.cmd == "grid":
        from .grid import write_grids
        print(f"Grid      : {write_grids(post)}  (baca x di atas, y di kiri -> box: [x0, y0, x1, y1])")
        return
    if a.cmd in ("render", "build"):
        from .carousel import render_post
        paths = render_post(post)
        print(f"Slide     : {len(paths)} file di {paths[0].parent} (+ preview.jpg)")
        missing = [k["key"] for k in brand.angles if ("after", k["key"]) not in post.images]
        if missing:
            print(f"  ! sisi tanpa foto AFTER (dilewati): {', '.join(missing)}")
    if a.cmd in ("caption", "build"):
        from .caption import write_caption
        c = write_caption(post, a.variant)
        print(f"Caption   : {post.dir/'out'/'caption.txt'}  ({len(c['caption'])} karakter)")
        print(f"Hashtag   : {' '.join(c['hashtags'])}")


if __name__ == "__main__":
    sys.exit(main())
