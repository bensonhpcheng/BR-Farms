"""BR-Farms 2026 CLI.

  python -m brfarms trends [--offline] [--no-reddit]   # trend scan + Reddit story-inspiration scan
  python -m brfarms reddit [--offline] [--fixture FILE] [--time day] [--limit 15] [--no-llm]
  python -m brfarms script [--series breakroom|rotate] [--formula missing_lunch] [--offline] [--count 3]
      [--from-reddit data/trends/reddit_<YYYY-MM-DD>.json [--pick N] | --premise "..."]
      (no --series, or --series rotate: take the next series from config/series.json "rotation")
  python -m brfarms storyboard --script data/scripts/<id>.json   # data/storyboards/<id>.md + .json
  python -m brfarms tts --script data/scripts/<id>.json [--provider silent|edge|openai|elevenlabs]
  python -m brfarms compose --script data/scripts/<id>.json [--layout split|full] [--whisper-align] [--music path]
  python -m brfarms produce [--series breakroom|rotate] [--offline] [--layout split]  # script -> tts -> compose
  python -m brfarms batch --count 3 [--offline] [--layout split] [--no-reddit]   # rotating batch; prefers today's Reddit picks
  python -m brfarms schedule [--days 1] [--publish-due SHEET --publish]
  python -m brfarms analytics
  python -m brfarms ideas   # list series/formulas ranked by learned weights
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import analytics, compose, reddit, schedule, scripts, storyboard, trends, tts


def _next_pick_index(picks: list, offset: int) -> int:
    """1-based index of the pick to use: walk picks in rank order starting at `offset`."""
    return (offset % len(picks)) + 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="brfarms")
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("trends")
    t.add_argument("--offline", action="store_true")
    t.add_argument("--no-reddit", action="store_true", help="skip the Reddit story-inspiration scan")

    rd = sub.add_parser("reddit", help="Reddit story-inspiration scan -> data/trends/reddit_<date>.json")
    rd.add_argument("--offline", action="store_true", help="no network; writes an empty scan unless --fixture is given")
    rd.add_argument("--fixture", help="Reddit listing JSON fixture ({sub: listing} or {listings: {sub: listing}})")
    rd.add_argument("--time", dest="time_filter", choices=["hour", "day", "week", "month", "year", "all"])
    rd.add_argument("--limit", type=int)
    rd.add_argument("--no-llm", action="store_true", help="use the offline heuristic remap even if an LLM key is set")

    s = sub.add_parser("script")
    s.add_argument("--series", default="rotate", help="series id, or 'rotate' (default) for the next in rotation")
    s.add_argument("--formula")
    s.add_argument("--offline", action="store_true")
    s.add_argument("--count", type=int, default=1)
    s.add_argument("--target", type=float, default=64.0)
    s.add_argument("--from-reddit", help="reddit_<date>.json inspiration file")
    s.add_argument("--pick", type=int, help="1-based rank in the --from-reddit file (default: best unused pick)")
    s.add_argument("--premise", help="episode premise to build the script around")
    s.add_argument("--storyboard", action="store_true", help="also write the storyboard")

    v = sub.add_parser("tts")
    v.add_argument("--script", required=True)
    v.add_argument("--provider")

    c = sub.add_parser("compose")
    c.add_argument("--script", required=True)
    c.add_argument("--layout", choices=["split", "full"], default="split")
    c.add_argument("--whisper-align", action="store_true")
    c.add_argument("--music")

    pr = sub.add_parser("produce")
    pr.add_argument("--series", default="rotate", help="series id, or 'rotate' (default)")
    pr.add_argument("--formula")
    pr.add_argument("--offline", action="store_true")
    pr.add_argument("--layout", choices=["split", "full"], default="split")
    pr.add_argument("--provider")

    b = sub.add_parser("batch")
    b.add_argument("--count", type=int, default=3)
    b.add_argument("--offline", action="store_true")
    b.add_argument("--layout", choices=["split", "full"], default="split")
    b.add_argument("--provider")
    b.add_argument("--scripts-only", action="store_true")
    b.add_argument("--no-reddit", action="store_true", help="ignore today's Reddit inspiration file")
    b.add_argument("--reddit-file", help="Reddit inspiration file (default: today's data/trends/reddit_<date>.json)")

    sc = sub.add_parser("schedule")
    sc.add_argument("--days", type=int, default=1)
    sc.add_argument("--publish-due")
    sc.add_argument("--publish", action="store_true")

    sb = sub.add_parser("storyboard", help="shot-by-shot storyboard with image prompts")
    sb.add_argument("--script", required=True)

    sub.add_parser("analytics")
    sub.add_parser("ideas")

    a = p.parse_args(argv)
    if a.cmd == "trends":
        r = trends.collect(offline=a.offline)
        out = {"sources": r["sources"], "keywords": r["keywords"][:10]}
        if not a.no_reddit:
            try:
                rr = reddit.scan(offline=a.offline)
                out["reddit"] = {"file": rr.get("file"), "sources": rr["sources"], "picks": len(rr["picks"]),
                                 "remap_mode": rr["remap_mode"]}
            except Exception as e:  # noqa: BLE001
                out["reddit"] = {"error": f"{type(e).__name__}: {e}"}
        print(json.dumps(out, indent=2))
    elif a.cmd == "reddit":
        rr = reddit.scan(offline=a.offline, fixture=a.fixture, time_filter=a.time_filter, limit=a.limit,
                         use_llm=not a.no_llm)
        print(json.dumps({"file": rr.get("file"), "sources": rr["sources"], "skipped": rr["skipped"],
                          "remap_mode": rr["remap_mode"],
                          "picks": [{k: p[k] for k in ("rank", "subreddit", "series", "hook", "premise", "url")}
                                    for p in rr["picks"]]}, indent=2, ensure_ascii=False))
    elif a.cmd == "script":
        picks = reddit.load_picks(a.from_reddit) if a.from_reddit else []
        if a.from_reddit and not picks:
            print(f"no picks in {a.from_reddit}", file=sys.stderr)
            return 1
        for i in range(a.count):
            explicit = a.series not in (None, "rotate", "next")
            pick = None
            if picks:
                n = a.pick if a.pick else _next_pick_index(picks, i)
                if not 1 <= n <= len(picks):
                    print(f"--pick {n} out of range (1-{len(picks)})", file=sys.stderr)
                    return 1
                pick = picks[n - 1]
            if explicit:
                sid = a.series
            elif pick and pick.get("series") in scripts.rotation():
                sid = pick["series"]
            else:
                sid = scripts.next_series()
            premise, hook, url, meta = a.premise, None, None, None
            if pick:
                premise, hook = reddit.premise_for_series(pick, scripts.get_series(sid))
                if a.premise:
                    premise = a.premise
                url = pick.get("url")
                meta = {"source": "reddit", "subreddit": pick.get("subreddit"), "rank": pick.get("rank"),
                        "conflict_abstract": pick.get("conflict_abstract"), "file": a.from_reddit}
            r = scripts.generate(sid, a.formula, offline=a.offline, target_s=a.target, premise=premise,
                                 inspiration_url=url, hook=hook, inspiration_meta=meta,
                                 conflict_category=pick.get("conflict_category") if pick else None)
            item = {k: r[k] for k in ("episode_id", "series", "title", "duration_s", "generation_mode", "warnings")}
            item["inspiration_url"] = r.get("inspiration_url")
            if a.storyboard:
                item["storyboard"] = storyboard.generate(f"data/scripts/{r['episode_id']}.json")["files"]
            print(json.dumps(item, indent=2, ensure_ascii=False))
    elif a.cmd == "tts":
        print(json.dumps(tts.synthesize_episode(a.script, a.provider), indent=2, default=str)[:2000])
    elif a.cmd == "compose":
        print(json.dumps(compose.compose(a.script, a.layout, a.whisper_align, a.music), indent=2))
    elif a.cmd == "storyboard":
        b_ = storyboard.generate(a.script)
        print(json.dumps({"episode_id": b_["episode_id"], "shots": b_["shots_count"], "duration_s": b_["duration_s"],
                          "optional_video_clips": b_["optional_video_clips"], "warnings": b_["warnings"],
                          "files": b_["files"]}, indent=2))
    elif a.cmd == "batch":
        out = []
        rfile = Path(a.reddit_file) if a.reddit_file else reddit.todays_file()
        picks = []
        if rfile and not a.no_reddit and Path(rfile).exists():
            picks = reddit.load_picks(rfile)
        # At least 2 of every 3 episodes are Reddit-inspired when picks exist; the rest stay formula-based.
        n_reddit = min(len(picks), a.count if a.count < 3 else a.count - a.count // 3)
        reddit_slots = set(range(n_reddit))
        for idx, sid in enumerate(scripts.rotation_batch(a.count)):
            kw: dict = {}
            if idx in reddit_slots:
                pick = picks[idx]
                premise, hook = reddit.premise_for_series(pick, scripts.get_series(sid))
                kw = {"premise": premise, "hook": hook, "inspiration_url": pick.get("url"),
                      "inspiration_meta": {"source": "reddit", "subreddit": pick.get("subreddit"),
                                           "rank": pick.get("rank"), "conflict_abstract": pick.get("conflict_abstract"),
                                           "file": str(rfile)}}
                kw["conflict_category"] = pick.get("conflict_category")
            r = scripts.generate(sid, None, offline=a.offline, **kw)
            path = f"data/scripts/{r['episode_id']}.json"
            sb_ = storyboard.generate(path)
            item = {"series": sid, "episode_id": r["episode_id"], "duration_s": r["duration_s"],
                    "inspiration_url": r.get("inspiration_url"), "storyboard": sb_["files"][0],
                    "warnings": r["warnings"] + sb_["warnings"]}
            if not a.scripts_only:
                tts.synthesize_episode(path, a.provider)
                m = compose.compose(path, a.layout)
                item["file"] = m["file"]
            out.append(item)
        print(json.dumps(out, indent=2))
    elif a.cmd == "produce":
        sid = scripts.next_series() if a.series in (None, "rotate", "next") else a.series
        r = scripts.generate(sid, a.formula, offline=a.offline)
        path = f"data/scripts/{r['episode_id']}.json"
        tts.synthesize_episode(path, a.provider)
        print(json.dumps(compose.compose(path, a.layout), indent=2))
    elif a.cmd == "schedule":
        if a.publish_due:
            print(json.dumps(schedule.publish_due(a.publish_due, a.publish), indent=2))
        else:
            print(json.dumps(schedule.plan(days=a.days), indent=2))
    elif a.cmd == "analytics":
        r = analytics.ingest()
        print(json.dumps(r["weights"], indent=2))
    elif a.cmd == "ideas":
        print(json.dumps({"rotation": scripts.rotation(), "next_series": scripts.next_series(advance=False),
                          "next_batch_of_3": [scripts.rotation()[(scripts.rotation().index(scripts.next_series(advance=False)) + i) % len(scripts.rotation())] for i in range(3)]}, indent=2))
        cands = [{"series": s["id"], "formula": f["id"]} for s in scripts.load_series() for f in s["formulas"]]
        print(json.dumps(analytics.rank_ideas(cands), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
