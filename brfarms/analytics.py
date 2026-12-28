"""Analytics ingest + feedback loop into idea scoring.

Input: CSV exports from each platform (TikTok Studio, YouTube Studio, Meta Business Suite), normalized to:
  platform,episode_id,series,formula,hook_type,posted_at,views,avg_watch_s,duration_s,completion_rate,
  rewatches,likes,comments,shares,saves,follows
Missing columns are tolerated. Put exports in data/analytics/inbox/*.csv.

Outputs:
  data/analytics/performance.json   per-episode normalized metrics
  data/analytics/idea_weights.json  per-series weights for formula / hook_type used by scripts.py
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

from .common import ROOT, log, now_et, read_json, write_json

ALIASES = {
    "video_id": "episode_id", "id": "episode_id", "content": "episode_id",
    "video views": "views", "views_total": "views",
    "average watch time": "avg_watch_s", "average_watch_time": "avg_watch_s",
    "watched full video (%)": "completion_rate", "completion": "completion_rate",
    "video length": "duration_s", "duration": "duration_s",
    "new followers": "follows", "follows_gained": "follows",
}


def _num(v: Any) -> float | None:
    if v is None:
        return None
    s = str(v).strip().replace(",", "").replace("%", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def normalize_row(row: dict[str, str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in row.items():
        if k is None:
            continue
        key = k.strip().lower().replace(" ", "_")
        key = ALIASES.get(k.strip().lower(), ALIASES.get(key, key))
        out[key] = v.strip() if isinstance(v, str) else v
    for k in ("views", "avg_watch_s", "duration_s", "completion_rate", "rewatches", "likes", "comments", "shares", "saves", "follows"):
        if k in out:
            out[k] = _num(out[k])
    if out.get("completion_rate") and out["completion_rate"] > 1.5:
        out["completion_rate"] = out["completion_rate"] / 100.0
    if out.get("completion_rate") is None and out.get("avg_watch_s") and out.get("duration_s"):
        out["completion_rate"] = min(1.5, out["avg_watch_s"] / out["duration_s"])
    return out


def score(r: dict[str, Any]) -> float:
    """Composite 0..~1 score. Weights are tunable starting points, not platform facts."""
    views = r.get("views") or 0
    comp = r.get("completion_rate") or 0
    eng_actions = sum((r.get(k) or 0) for k in ("likes", "comments", "shares", "saves"))
    eng = eng_actions / views if views else 0
    follow = (r.get("follows") or 0) / views if views else 0
    share = (r.get("shares") or 0) / views if views else 0
    reach = math.log10(views + 1) / 7.0  # 10M views ~ 1.0
    return round(0.35 * min(comp, 1.5) + 0.25 * min(eng * 5, 1) + 0.15 * min(share * 20, 1)
                 + 0.10 * min(follow * 50, 1) + 0.15 * min(reach, 1), 4)


def ingest(inbox: str | Path | None = None) -> dict[str, Any]:
    d = Path(inbox) if inbox else ROOT / "data" / "analytics" / "inbox"
    rows: list[dict[str, Any]] = []
    for f in sorted(d.glob("*.csv")) if d.exists() else []:
        with open(f, newline="", encoding="utf-8-sig") as fh:
            for raw in csv.DictReader(fh):
                r = normalize_row(raw)
                r["source_file"] = f.name
                # enrich from manifest if series/formula missing
                if r.get("episode_id") and (not r.get("series") or not r.get("formula")):
                    m = read_json(ROOT / "data" / "final" / f"{r['episode_id']}.manifest.json", {}) or {}
                    s = read_json(ROOT / "data" / "scripts" / f"{r['episode_id']}.json", {}) or {}
                    r.setdefault("series", m.get("series") or s.get("series"))
                    if not r.get("series"):
                        r["series"] = m.get("series") or s.get("series")
                    if not r.get("formula"):
                        r["formula"] = s.get("formula")
                r["score"] = score(r)
                rows.append(r)
    perf = {"generated_at": now_et().isoformat(timespec="seconds"), "rows": rows}
    write_json(ROOT / "data" / "analytics" / "performance.json", perf)
    weights = compute_weights(rows)
    write_json(ROOT / "data" / "analytics" / "idea_weights.json", weights)
    log.info("analytics: %d rows ingested", len(rows))
    return {"performance": perf, "weights": weights}


def compute_weights(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_series: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        s = r.get("series") or "unknown"
        for dim in ("formula", "hook_type", "platform"):
            if r.get(dim):
                by_series[s][f"{dim}:{r[dim]}"].append(r["score"])
    out: dict[str, Any] = {}
    for s, dims in by_series.items():
        ranked = sorted(((k, round(sum(v) / len(v), 4), len(v)) for k, v in dims.items()), key=lambda x: -x[1])
        out[s] = {
            "ranked": [{"key": k, "avg_score": a, "n": n} for k, a, n in ranked],
            "do_more": [k for k, a, n in ranked[:3] if n >= 2],
            "do_less": [k for k, a, n in ranked[-2:] if n >= 2 and k not in [x for x, _, m in ranked[:3] if m >= 2]]
            if len(ranked) > 3 else [],
        }
    return out


def rank_ideas(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Score candidate ideas [{series, formula, hook_type}] using learned weights (neutral 0.5 if unseen)."""
    weights = read_json(ROOT / "data" / "analytics" / "idea_weights.json", {}) or {}
    out = []
    for c in candidates:
        table = {x["key"]: x["avg_score"] for x in (weights.get(c.get("series"), {}) or {}).get("ranked", [])}
        parts = [table.get(f"formula:{c.get('formula')}", 0.5), table.get(f"hook_type:{c.get('hook_type')}", 0.5)]
        c = dict(c)
        c["idea_score"] = round(sum(parts) / len(parts), 4)
        out.append(c)
    return sorted(out, key=lambda x: -x["idea_score"])
