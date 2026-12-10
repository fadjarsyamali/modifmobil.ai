"""Step 1 — pick the car to post: highest Google Trends interest (Indonesia) not on cooldown.

Google Trends has no stable public API; this uses the unofficial `pytrends` library.
If it fails (rate limit, library broken), falls back to rotation: the candidate that
was posted longest ago (or never) goes first.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .config import AutoConfig, last_posted, on_cooldown


def _trend_scores(cfg: AutoConfig) -> dict[str, float]:
    from pytrends.request import TrendReq  # optional dependency

    t = cfg["trends"]
    names = [c["model"] for c in t["candidates"]]
    anchor, others = names[0], names[1:]
    py = TrendReq(hl="id-ID", tz=-420, timeout=(10, 25), retries=2, backoff_factor=1.5)
    scores: dict[str, float] = {}
    # Google Trends compares max 5 terms; repeat an anchor in each batch so batches are comparable.
    for i in range(0, len(others), 4):
        batch = [anchor] + others[i:i + 4]
        py.build_payload(batch, timeframe=t.get("timeframe", "now 7-d"), geo=t.get("geo", "ID"))
        df = py.interest_over_time()
        if df.empty:
            continue
        a = max(float(df[anchor].mean()), 1e-6)
        scores.setdefault(anchor, 100.0)
        for name in batch[1:]:
            scores[name] = 100.0 * float(df[name].mean()) / a
    return scores


def rank_cars(cfg: AutoConfig, offline: bool = False) -> tuple[list[dict], str]:
    """Return (candidates best-first, source) excluding cars on cooldown."""
    t = cfg["trends"]
    cands = [c for c in t["candidates"] if not on_cooldown(c["model"], int(t.get("cooldown_days", 21)))]
    if not cands:  # everything posted recently: allow all again
        cands = list(t["candidates"])
    source = "rotasi"
    if not offline:
        try:
            scores = _trend_scores(cfg)
            if scores:
                for c in cands:
                    c["score"] = round(scores.get(c["model"], 0.0), 1)
                cands.sort(key=lambda c: -c["score"])
                return cands, "google-trends"
        except Exception as e:  # noqa: BLE001 — any failure -> rotation
            print(f"  ! Google Trends gagal ({type(e).__name__}: {e}); pakai rotasi.")
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    cands.sort(key=lambda c: last_posted(c["model"]) or epoch)
    return cands, source
