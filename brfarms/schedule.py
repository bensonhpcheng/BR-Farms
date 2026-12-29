"""Posting scheduler: turns rendered episodes into a cross-platform posting calendar.

Default behaviour is SAFE: it writes a posting sheet (data/schedule/posting_sheet_<date>.csv/json)
for a human to post or to hand to an approved scheduling tool. Nothing is published automatically
unless you pass --publish AND the channel's publisher is "youtube_api".

YouTube upload reuses the repo's existing OAuth approach (client_secrets.json + oauth2.json) and
sets the synthetic-media disclosure flag when the API supports it.
"""
from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .common import ET, ROOT, load_yaml, log, now_et, read_json, write_json


# What the poster must do on each platform for photorealistic AI content (checked Dec 29, 2026; see docs/WORKFLOW.md).
AI_DISCLOSURE_ACTIONS = {
    "tiktok": "Turn on the AI-generated content setting (label: 'creator labeled as AI-generated')",
    "youtube_shorts": "In YouTube Studio Attributes, set 'AI use' to Yes (altered or synthetic content disclosure)",
    "instagram_reels": "Turn on the AI label (AI info) on the Reel; keep the account's 'AI-generated profile' label on",
}


def load_channels(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else ROOT / "config" / "channels.yaml"
    if not p.exists():
        p = ROOT / "config" / "channels.example.yaml"
    return load_yaml(p)


def rendered_episodes() -> list[dict[str, Any]]:
    d = ROOT / "data" / "final"
    out = []
    if d.exists():
        for m in sorted(d.glob("*.manifest.json")):
            j = read_json(m)
            if j and Path(j["file"]).exists():
                out.append(j)
    return out


def already_scheduled() -> set[tuple[str, str]]:
    done = set()
    d = ROOT / "data" / "schedule"
    if d.exists():
        for f in d.glob("posting_sheet_*.json"):
            for row in read_json(f, []) or []:
                done.add((row["episode_id"], row["channel"]))
    return done


def plan(days: int = 1, start: datetime | None = None, channels_path: str | None = None) -> list[dict[str, Any]]:
    cfg = load_channels(channels_path)
    start = (start or now_et()).astimezone(ET)
    done = already_scheduled()
    pool = rendered_episodes()
    rows: list[dict[str, Any]] = []
    for ch in cfg.get("channels", []) or []:
        avail = [e for e in pool if e["series"] in (ch.get("series") or [e["series"]])
                 and (e["episode_id"], ch["id"]) not in done
                 and float(e.get("duration_s", 0)) >= float(ch.get("require_min_duration_s") or 0)]
        slots = ch.get("slots") or []
        idx = 0
        for day in range(days):
            date = (start + timedelta(days=day)).date()
            for slot in slots[: int(ch.get("posts_per_day") or len(slots))]:
                hh, mm = map(int, str(slot).split(":"))
                when = datetime(date.year, date.month, date.day, hh, mm, tzinfo=ET)
                if when < start:
                    continue
                if idx >= len(avail):
                    break
                ep = avail[idx]
                idx += 1
                caption = (ep.get("caption") or ep.get("title") or "").strip()
                tags = " ".join(ep.get("hashtags") or [])
                rows.append({
                    "publish_at_et": when.isoformat(timespec="minutes"),
                    "channel": ch["id"], "platform": ch["platform"], "handle": ch.get("handle", ""),
                    "episode_id": ep["episode_id"], "series": ep["series"], "file": ep["file"],
                    "duration_s": ep.get("duration_s"), "title": ep.get("title"),
                    "caption": f"{caption} {tags}".strip(),
                    "ai_label": bool((cfg.get("defaults") or {}).get("ai_label", True)),
                    "ai_disclosure": bool(ep.get("ai_disclosure", True)),
                    "ai_disclosure_action": AI_DISCLOSURE_ACTIONS.get(ch["platform"], "Turn on the platform's AI label"),
                    "publisher": ch.get("publisher", "manual"), "status": "planned",
                })
    rows.sort(key=lambda r: (r["publish_at_et"], r["channel"]))
    out_dir = ROOT / "data" / "schedule"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = f"{start:%Y%m%d}"
    write_json(out_dir / f"posting_sheet_{stamp}.json", rows)
    if rows:
        with open(out_dir / f"posting_sheet_{stamp}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    log.info("planned %d posts over %d day(s)", len(rows), days)
    return rows


def upload_youtube(row: dict[str, Any], privacy: str = "private") -> str:
    """Upload one Short via YouTube Data API. Requires google api libs + client_secrets.json."""
    from googleapiclient.discovery import build  # type: ignore
    from googleapiclient.http import MediaFileUpload  # type: ignore
    from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
    from google.auth.transport.requests import Request  # type: ignore
    from google.oauth2.credentials import Credentials  # type: ignore

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    token = ROOT / "youtube_token.json"
    creds = Credentials.from_authorized_user_file(str(token), scopes) if token.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            creds = InstalledAppFlow.from_client_secrets_file(str(ROOT / "client_secrets.json"), scopes).run_local_server(port=0)
        token.write_text(creds.to_json())
    yt = build("youtube", "v3", credentials=creds)
    status: dict[str, Any] = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    if row.get("ai_disclosure", row.get("ai_label")):
        status["containsSyntheticMedia"] = True  # YouTube altered/synthetic disclosure field
    body = {
        "snippet": {"title": (row.get("title") or row["episode_id"])[:95] + " #shorts",
                    "description": row.get("caption", ""), "categoryId": "23"},
        "status": status,
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(row["file"], chunksize=-1, resumable=True))
    resp = req.execute()
    return resp["id"]


def publish_due(sheet: str | Path, publish: bool = False) -> list[dict[str, Any]]:
    rows = read_json(sheet, []) or []
    now = now_et()
    for r in rows:
        due = datetime.fromisoformat(r["publish_at_et"]) <= now
        if not due or r.get("status") == "published":
            continue
        if publish and r.get("publisher") == "youtube_api":
            try:
                vid = upload_youtube(r, privacy="public")
                r["status"], r["platform_id"] = "published", vid
            except Exception as e:  # noqa: BLE001
                r["status"], r["error"] = "failed", str(e)[:300]
        else:
            r["status"] = "due_manual"
    write_json(sheet, rows)
    return rows
