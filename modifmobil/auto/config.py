"""Settings (auto/auto.yaml), prompt template, secrets and posting history."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from ..brand import ROOT

AUTO_FILE = ROOT / "auto" / "auto.yaml"
HISTORY_FILE = ROOT / "state" / "history.json"
WORK_DIR = ROOT / "posts" / "auto"


@dataclass
class AutoConfig:
    data: dict
    template: dict

    def __getitem__(self, k):
        return self.data[k]

    def get(self, k, default=None):
        return self.data.get(k, default)


def load_config(path: Path = AUTO_FILE) -> AutoConfig:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    tpl = yaml.safe_load((ROOT / data["prompt_template"]).read_text(encoding="utf-8"))
    return AutoConfig(data, tpl)


def secret(name: str, required: bool = True) -> str | None:
    v = os.environ.get(name, "").strip()
    if required and not v:
        raise SystemExit(f"Environment variable {name} belum di-set (lihat AUTOPOST.md).")
    return v or None


# --------------------------------------------------------------------------- history
def load_history() -> list[dict]:
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return []


def add_history(entry: dict):
    hist = load_history()
    hist.append({**entry, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(hist, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def last_posted(model: str) -> datetime | None:
    times = [datetime.fromisoformat(h["at"]) for h in load_history()
             if h.get("model") == model and h.get("status") == "published"]
    return max(times) if times else None


def on_cooldown(model: str, days: int) -> bool:
    t = last_posted(model)
    return t is not None and datetime.now(timezone.utc) - t < timedelta(days=days)
