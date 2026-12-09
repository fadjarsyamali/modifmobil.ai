"""Copy the user's own images into a post folder, renaming them by state + angle.

Recognised in file names (case-insensitive, any separator):
  state : before / sebelum / stock / ori / standar      |  after / sesudah / modif / mod
  angle : depan samping / front 3/4 / front34 / fq       |  belakang samping / rear 3/4 / rear34 / rq
          depan / front                                  |  samping / side
          belakang / rear / back
e.g.  "Before - Front.jpg", "after_depan-samping.png", "SESUDAH belakang samping.webp"
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from .brand import IMAGE_EXTS, Brand

STATE_WORDS = {
    "before": ("before", "sebelum", "stock", "stok", "ori", "original", "standar", "standard"),
    "after": ("after", "sesudah", "setelah", "modif", "modified", "mod"),
}
# order matters: 3/4 angles are checked before the plain ones
ANGLE_PATTERNS = [
    ("depan_samping", r"depan_?samping|front_?(3_?4|34|quarter|three_?quarter)|\bfq\b"),
    ("belakang_samping", r"belakang_?samping|(rear|back)_?(3_?4|34|quarter|three_?quarter)|\brq\b"),
    ("depan", r"depan|front"),
    ("samping", r"samping|side|profile"),
    ("belakang", r"belakang|rear|back"),
]


def classify(name: str) -> tuple[str | None, str | None]:
    n = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    words = set(n.split("_"))
    state = next((s for s, ws in STATE_WORDS.items() if words & set(ws)), None)
    angle = next((k for k, pat in ANGLE_PATTERNS if re.search(pat, n)), None)
    return state, angle


def import_images(src: Path, post_dir: Path, brand: Brand) -> tuple[dict, list[Path]]:
    files = sorted(p for p in Path(src).iterdir() if p.suffix.lower() in IMAGE_EXTS)
    img_dir = post_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    done, skipped = {}, []
    for f in files:
        state, angle = classify(f.stem)
        if not state or not angle or (state, angle) in done:
            skipped.append(f)
            continue
        for ext in IMAGE_EXTS:  # remove an older copy with another extension
            (img_dir / f"{state}_{angle}{ext}").unlink(missing_ok=True)
        dst = img_dir / f"{state}_{angle}{f.suffix.lower()}"
        shutil.copy2(f, dst)
        done[(state, angle)] = f
    return done, skipped
