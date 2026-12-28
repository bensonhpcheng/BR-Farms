"""Script generator for original recurring-character episodes.

Two modes:
  * LLM mode (default when a key is set): calls an OpenAI-compatible chat endpoint
    (LLM_BASE_URL / LLM_API_KEY / LLM_MODEL) with the series bible + prompt template.
  * Offline mode (--offline or no key): fills a formula from config/series.json with
    template dialogue. Good for testing the rest of the pipeline without spend.

Output: data/scripts/<episode_id>.json with shots, dialogue, hook, caption, hashtags.
"""
from __future__ import annotations

import json
import os
import random
import re
import urllib.request
from pathlib import Path
from typing import Any

from .common import ROOT, load_env, log, now_et, read_json, slugify, write_json

WORDS_PER_SEC = 2.7  # ~160 wpm conversational TTS; used to size lines to shot length

PROMPT_TEMPLATE = """You are the head writer of an original animated short-form sitcom for TikTok, YouTube Shorts and Instagram Reels.

SERIES: {series_title}
LOGLINE: {logline}
SETTING: {setting}
LOOK: {look}
CAST (keep names, looks, voices and catchphrases EXACTLY consistent):
{cast}

EPISODE FORMULA "{formula_id}": {beats}
TREND SIGNALS TO WEAVE IN LIGHTLY (optional flavour, never copy another creator's characters or footage): {trends}
PERFORMANCE NOTES FROM PAST EPISODES: {feedback}

Write ONE episode as strict JSON with this shape:
{{
  "title": "...",
  "hook_text": "on-screen text for the first 2 seconds, max 8 words, creates a question or stakes",
  "part": 1,
  "shots": [
    {{"speaker": "<cast name or NARRATOR>", "line": "...", "visual": "what we see, camera, action", "duration": 2.0, "caption_emphasis": ["WORD"]}}
  ],
  "ending": "button" | "cliffhanger" | "loop",
  "caption": "post caption ending with a comment question",
  "hashtags": ["#..."]
}}

Rules:
- Total duration between {min_s} and {max_s} seconds (TikTok Creator Rewards needs videos of at least 1 minute).
- Each shot lasts 1.5-2.5 seconds; a line must be speakable within its shot (~2.7 words/second).
- The hook lands in the first 2 seconds: open mid-conflict, never with an intro or logo.
- Every shot changes something visually (cut, angle, reaction, prop).
- The storyline must be DISTINCT from previous episodes: {recent_titles}. No repeated situation with the same outcome.
- Keep it advertiser-friendly: no sexual content, no real people, no copyrighted characters or music.
- End with a button, cliffhanger ("Part 2?"), or a loop back to the first line.
Return JSON only."""


def load_series() -> list[dict[str, Any]]:
    return (read_json(ROOT / "config" / "series.json", default={}) or {}).get("series", [])


def get_series(series_id: str) -> dict[str, Any]:
    for s in load_series():
        if s["id"] == series_id:
            return s
    raise KeyError(f"unknown series '{series_id}'. Known: {[s['id'] for s in load_series()]}")


def _cast_block(s: dict[str, Any]) -> str:
    return "\n".join(
        f"- {c['name']}: {c['look']}. Role: {c['role']}. Voice: {c['voice']}. Catchphrase: \"{c['catchphrase']}\""
        for c in s["cast"]
    )


def build_prompt(s: dict[str, Any], formula: dict[str, Any], trends: list[str], feedback: str,
                 recent_titles: list[str], min_s: int = 60, max_s: int = 80) -> str:
    return PROMPT_TEMPLATE.format(
        series_title=s["title"], logline=s["logline"], setting=s["setting"], look=s["look"],
        cast=_cast_block(s), formula_id=formula["id"], beats=" -> ".join(formula["beats"]),
        trends=", ".join(trends) or "none", feedback=feedback or "none yet",
        recent_titles="; ".join(recent_titles[-10:]) or "none", min_s=min_s, max_s=max_s,
    )


def call_llm(prompt: str) -> str:
    load_env()
    key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or os.getenv("XAI_API_KEY")
    if not key:
        raise RuntimeError("no LLM key set (LLM_API_KEY / OPENAI_API_KEY / XAI_API_KEY)")
    base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": "You write viral original animated shorts. Output strict JSON."},
                     {"role": "user", "content": prompt}],
        "temperature": 0.9,
    }).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=body, method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read().decode())
    return data["choices"][0]["message"]["content"]


def extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("no JSON object in LLM output")
    return json.loads(m.group(0))


# ---------------------------------------------------------------- offline fallback
_LINES = {
    0: ["{a}: Okay. Who touched it?", "{b}: Not me. I was... busy.", "{c}: This is... unprecedented."],
    1: ["{b}: Everybody calm down. Or don't.", "{a}: {catch_a}", "{d}: Interesting. Very interesting."],
    2: ["{c}: I found something. Look.", "{b}: That's not evidence. That's lunch.", "{a}: Nobody move."],
    3: ["{d}: {catch_d}", "{c}: Wait... WHAT?", "{b}: Oh no. Oh no no no."],
    4: ["{a}: So it was YOU.", "{b}: {catch_b}", "{d}: Part two? Comment below."],
}


def offline_episode(s: dict[str, Any], formula: dict[str, Any], target_s: float, rng: random.Random) -> dict[str, Any]:
    cast = s["cast"]
    a, b, c, d = (cast + cast)[:4]
    fmt = dict(a=a["name"], b=b["name"], c=c["name"], d=d["name"],
               catch_a=a["catchphrase"], catch_b=b["catchphrase"], catch_d=d["catchphrase"])
    shots = []
    beats = formula["beats"]
    n_shots = max(1, int(round(target_s / 2.0)))
    for i in range(n_shots):
        beat_idx = min(len(beats) - 1, int(i * len(beats) / n_shots))
        pool = _LINES[min(4, int(beat_idx * 5 / max(1, len(beats))))]
        raw = pool[i % len(pool)].format(**fmt)
        speaker, _, line = raw.partition(": ")
        dur = round(rng.choice([1.5, 2.0, 2.0, 2.5]), 2)
        max_words = max(2, int(dur * WORDS_PER_SEC))
        words = line.split()
        if len(words) > max_words:
            line = " ".join(words[:max_words])
        shots.append({
            "speaker": speaker, "line": line,
            "visual": f"{beats[beat_idx]} — {speaker} reacts, quick cut, {s['setting'].split(':')[0]}",
            "duration": dur,
            "caption_emphasis": [w.strip(".,?!").upper() for w in line.split() if len(w) > 5][:1],
        })
    return {
        "title": f"{s['title']}: {formula['id'].replace('_', ' ').title()}",
        "hook_text": f"{beats[0]}?!",
        "part": 1,
        "shots": shots,
        "ending": "cliffhanger",
        "caption": f"{beats[0]}. Who's guilty? Comment your theory 👇",
        "hashtags": s.get("hashtags", []),
    }


# ---------------------------------------------------------------- normalization / validation
def normalize(ep: dict[str, Any], s: dict[str, Any], formula_id: str, min_s: float = 60.0,
              max_s: float = 90.0) -> dict[str, Any]:
    names = {c["name"] for c in s["cast"]} | {"NARRATOR"}
    shots = []
    for sh in ep.get("shots", []):
        dur = float(sh.get("duration", 2.0) or 2.0)
        dur = min(2.5, max(1.5, dur))
        spk = sh.get("speaker", "NARRATOR")
        if spk not in names:
            spk = "NARRATOR"
        shots.append({
            "speaker": spk,
            "line": str(sh.get("line", "")).strip(),
            "visual": str(sh.get("visual", "")).strip(),
            "duration": round(dur, 2),
            "caption_emphasis": sh.get("caption_emphasis", []) or [],
        })
    # Pad to the minimum length by repeating the escalation rhythm is NOT allowed (repetitive);
    # instead flag it so the writer/LLM adds new beats.
    total = round(sum(x["duration"] for x in shots), 2)
    warnings = []
    if total < min_s:
        warnings.append(f"duration {total}s < {min_s}s minimum (TikTok Creator Rewards needs >= 60s)")
    if total > max_s:
        warnings.append(f"duration {total}s > {max_s}s target max")
    if shots and not ep.get("hook_text"):
        warnings.append("missing hook_text for first 2 seconds")
    ep_id = f"{s['id']}_{now_et():%Y%m%d_%H%M%S}_{slugify(ep.get('title', formula_id), 40)}"
    return {
        "episode_id": ep_id,
        "series": s["id"],
        "series_title": s["title"],
        "formula": formula_id,
        "title": ep.get("title", ""),
        "hook_text": ep.get("hook_text", ""),
        "part": ep.get("part", 1),
        "ending": ep.get("ending", "button"),
        "caption": ep.get("caption", ""),
        "hashtags": ep.get("hashtags", s.get("hashtags", [])),
        "shots": shots,
        "duration_s": total,
        "warnings": warnings,
        "created_at": now_et().isoformat(timespec="seconds"),
    }


def recent_titles(series_id: str) -> list[str]:
    out = []
    d = ROOT / "data" / "scripts"
    if d.exists():
        for p in sorted(d.glob(f"{series_id}_*.json")):
            j = read_json(p, {})
            if j.get("title"):
                out.append(j["title"])
    return out


def generate(series_id: str, formula_id: str | None = None, offline: bool = False, target_s: float = 64.0,
             seed: int | None = None) -> dict[str, Any]:
    s = get_series(series_id)
    formulas = s["formulas"]
    formula = next((f for f in formulas if f["id"] == formula_id), None) if formula_id else random.choice(formulas)
    if formula is None:
        raise KeyError(f"unknown formula '{formula_id}' for {series_id}")
    trends_latest = read_json(ROOT / "data" / "trends" / "latest.json", default={}) or {}
    trend_words = [w for w, _ in trends_latest.get("keywords", [])][:8]
    weights = read_json(ROOT / "data" / "analytics" / "idea_weights.json", default={}) or {}
    feedback = json.dumps(weights.get(series_id, {})) if weights.get(series_id) else ""

    ep = None
    mode = "offline"
    if not offline:
        try:
            prompt = build_prompt(s, formula, trend_words, feedback, recent_titles(series_id))
            ep = extract_json(call_llm(prompt))
            mode = "llm"
        except Exception as e:  # noqa: BLE001
            log.warning("LLM generation unavailable (%s); using offline template", e)
    if ep is None:
        ep = offline_episode(s, formula, target_s, random.Random(seed))
    result = normalize(ep, s, formula["id"])
    result["generation_mode"] = mode
    path = write_json(ROOT / "data" / "scripts" / f"{result['episode_id']}.json", result)
    log.info("script %s (%ss, %s) -> %s", result["episode_id"], result["duration_s"], mode, path)
    return result
