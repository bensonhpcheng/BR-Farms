"""BR-Farms 2026 CLI.

  python -m brfarms trends [--offline]
  python -m brfarms script [--series breakroom|rotate] [--formula missing_lunch] [--offline] [--count 3]
      (no --series, or --series rotate: take the next series from config/series.json "rotation")
  python -m brfarms tts --script data/scripts/<id>.json [--provider silent|edge|openai|elevenlabs]
  python -m brfarms compose --script data/scripts/<id>.json [--layout split|full] [--whisper-align] [--music path]
  python -m brfarms produce [--series breakroom|rotate] [--offline] [--layout split]  # script -> tts -> compose
  python -m brfarms batch --count 3 [--offline] [--layout split]   # produce a rotating batch across all series
  python -m brfarms schedule [--days 1] [--publish-due SHEET --publish]
  python -m brfarms analytics
  python -m brfarms ideas   # list series/formulas ranked by learned weights
"""
from __future__ import annotations

import argparse
import json
import sys

from . import analytics, compose, schedule, scripts, trends, tts


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="brfarms")
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("trends")
    t.add_argument("--offline", action="store_true")

    s = sub.add_parser("script")
    s.add_argument("--series", default="rotate", help="series id, or 'rotate' (default) for the next in rotation")
    s.add_argument("--formula")
    s.add_argument("--offline", action="store_true")
    s.add_argument("--count", type=int, default=1)
    s.add_argument("--target", type=float, default=64.0)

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

    sc = sub.add_parser("schedule")
    sc.add_argument("--days", type=int, default=1)
    sc.add_argument("--publish-due")
    sc.add_argument("--publish", action="store_true")

    sub.add_parser("analytics")
    sub.add_parser("ideas")

    a = p.parse_args(argv)
    if a.cmd == "trends":
        r = trends.collect(offline=a.offline)
        print(json.dumps({"sources": r["sources"], "keywords": r["keywords"][:10]}, indent=2))
    elif a.cmd == "script":
        for _ in range(a.count):
            sid = scripts.next_series() if a.series in (None, "rotate", "next") else a.series
            r = scripts.generate(sid, a.formula, offline=a.offline, target_s=a.target)
            print(json.dumps({k: r[k] for k in ("episode_id", "title", "duration_s", "generation_mode", "warnings")}, indent=2))
    elif a.cmd == "tts":
        print(json.dumps(tts.synthesize_episode(a.script, a.provider), indent=2, default=str)[:2000])
    elif a.cmd == "compose":
        print(json.dumps(compose.compose(a.script, a.layout, a.whisper_align, a.music), indent=2))
    elif a.cmd == "batch":
        out = []
        for sid in scripts.rotation_batch(a.count):
            r = scripts.generate(sid, None, offline=a.offline)
            path = f"data/scripts/{r['episode_id']}.json"
            item = {"series": sid, "episode_id": r["episode_id"], "duration_s": r["duration_s"], "warnings": r["warnings"]}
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
