"""Trend scout: pull public trend signals and turn them into idea seeds.

Sources are public pages/feeds listed in config/trends.example.yaml (or config/trends.yaml).
Nothing here logs in anywhere. Failures of one source never stop the others.
Manual observations (e.g. from the TikTok Creative Center in a browser) can be dropped into
data/trends_manual.json as a list of {"title": ..., "source": ..., "note": ...}.
"""
from __future__ import annotations

import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any

from .common import ROOT, load_yaml, log, now_et, read_json, write_json

UA = "Mozilla/5.0 (compatible; BRFarmsTrendScout/2026; +https://github.com/bensonhpcheng/BR-Farms)"
STOP = set("the a an and or of to in on for with is it this that at by from as be are was you your i my me we".split())


def fetch(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def parse_rss(text: str, source: str) -> list[dict[str, Any]]:
    items = []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return items
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("item", "entry"):
            title, link = "", ""
            for c in el:
                ct = c.tag.split("}")[-1]
                if ct == "title" and c.text:
                    title = html.unescape(c.text.strip())
                elif ct == "link":
                    link = c.get("href") or (c.text or "").strip()
            if title:
                items.append({"title": title, "url": link, "source": source})
    return items


def parse_html_headings(text: str, source: str) -> list[dict[str, Any]]:
    items = []
    for m in re.finditer(r"<h[23][^>]*>(.*?)</h[23]>", text, flags=re.S | re.I):
        t = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        t = re.sub(r"\s+", " ", t)
        if 8 <= len(t) <= 200 and not t.lower().startswith(("questions", "how is", "why ")):
            items.append({"title": t, "url": "", "source": source})
    return items


def keywords(titles: list[str], boost: list[str], top: int = 25) -> list[tuple[str, float]]:
    c: Counter[str] = Counter()
    for t in titles:
        for w in re.findall(r"[a-zA-Z][a-zA-Z'\-]{2,}", t.lower()):
            w = w.strip("'-")
            if w and w not in STOP:
                c[w] += 1
    scored = []
    for w, n in c.items():
        s = float(n) * (2.0 if w in boost else 1.0)
        scored.append((w, s))
    return sorted(scored, key=lambda x: -x[1])[:top]


def collect(config_path: str | Path | None = None, offline: bool = False) -> dict[str, Any]:
    cfg_path = Path(config_path) if config_path else ROOT / "config" / "trends.yaml"
    if not cfg_path.exists():
        cfg_path = ROOT / "config" / "trends.example.yaml"
    cfg = load_yaml(cfg_path) or {}
    items: list[dict[str, Any]] = []
    status: dict[str, str] = {}
    if not offline:
        for src in cfg.get("sources", []) or []:
            try:
                body = fetch(src["url"])
                parsed = parse_rss(body, src["name"]) if src.get("kind") == "rss" else parse_html_headings(body, src["name"])
                items.extend(parsed)
                status[src["name"]] = f"ok ({len(parsed)})"
            except Exception as e:  # noqa: BLE001
                status[src["name"]] = f"error: {type(e).__name__}: {e}"[:200]
                log.warning("trend source %s failed: %s", src.get("name"), e)
    manual = read_json(ROOT / (cfg.get("manual_file") or "data/trends_manual.json"), default=[]) or []
    for m in manual:
        if isinstance(m, dict) and m.get("title"):
            items.append({"title": m["title"], "url": m.get("url", ""), "source": m.get("source", "manual"), "note": m.get("note", "")})
    if manual:
        status["manual"] = f"ok ({len(manual)})"
    boost = [b.lower() for b in (cfg.get("keywords_boost") or [])]
    report = {
        "generated_at": now_et().isoformat(timespec="seconds"),
        "sources": status,
        "items": items,
        "keywords": keywords([i["title"] for i in items], boost),
    }
    out = ROOT / "data" / "trends" / f"trends_{now_et():%Y%m%d_%H%M}.json"
    write_json(out, report)
    write_json(ROOT / "data" / "trends" / "latest.json", report)
    log.info("trend report: %d items -> %s", len(items), out)
    return report
