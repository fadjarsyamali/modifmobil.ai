"""CLI: python -m modifmobil <command> ...

  new <slug> [--make --model --year --color --style --title]   buat folder post baru
  prompts <post_dir>     prompt AI before/after untuk 5 sisi  -> out/prompts.md
  render  <post_dir>     render slide carousel               -> out/slide_XX.jpg + preview.jpg
  caption <post_dir>     caption + hashtag + alt text        -> out/caption.txt, out/hashtags.txt
  build   <post_dir>     prompts + render + caption sekaligus
  brandkit               foto profil, cover highlight, brand sheet -> brand/kit/
  demo                   buat post contoh dengan gambar placeholder lalu build
"""
from __future__ import annotations

import argparse
import sys

from .brand import load_brand, load_post


def main(argv=None):
    p = argparse.ArgumentParser(prog="modifmobil", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("new")
    n.add_argument("slug")
    n.add_argument("--make", default="Honda")
    n.add_argument("--model", default="Civic")
    n.add_argument("--year", default=2010)
    n.add_argument("--color", default="white")
    n.add_argument("--style", default="jdm")
    n.add_argument("--title")

    for name in ("prompts", "render", "caption", "build"):
        s = sub.add_parser(name)
        s.add_argument("post_dir")
        if name in ("caption", "build"):
            s.add_argument("--variant", type=int, default=0, help="ganti angka untuk variasi caption lain")

    sub.add_parser("brandkit")
    sub.add_parser("demo")
    a = p.parse_args(argv)
    brand = load_brand()

    if a.cmd == "new":
        from .scaffold import new_post
        d = new_post(a.slug, a.make, a.model, a.year, a.color, a.style, a.title)
        print(f"Post baru: {d}/post.yaml  (isi lalu jalankan: python -m modifmobil prompts {d})")
        return
    if a.cmd == "brandkit":
        from .brandkit import write_brandkit
        print(f"Brand kit: {write_brandkit(brand)}")
        return
    if a.cmd == "demo":
        from .scaffold import demo_post
        a.post_dir, a.variant, a.cmd = str(demo_post(brand)), 0, "build"

    post = load_post(a.post_dir, brand)
    if a.cmd in ("prompts", "build"):
        from .prompts import write_prompts
        print(f"Prompt AI : {write_prompts(post)}")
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
