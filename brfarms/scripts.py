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

PROMPT_TEMPLATE = """You are the head writer of an original photorealistic short-form sitcom with a recurring cast of fictional AI-generated human characters for TikTok, YouTube Shorts and Instagram Reels.

SERIES: {series_title}
LOGLINE: {logline}
SETTING: {setting}
LOOK: {look}
CAST (photorealistic fictional humans; keep names, looks, voices and catchphrases EXACTLY consistent; never make a character resemble a real person or celebrity):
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


ROTATION_STATE = ROOT / "data" / "rotation_state.json"


def rotation() -> list[str]:
    """Series rotation order from config/series.json ("rotation"), defaulting to all series in file order."""
    cfg = read_json(ROOT / "config" / "series.json", default={}) or {}
    known = [s["id"] for s in cfg.get("series", [])]
    rot = [x for x in (cfg.get("rotation") or known) if x in known]
    return rot or known


def next_series(advance: bool = True) -> str:
    """Return the next series in the rotation and (by default) advance the persisted pointer."""
    rot = rotation()
    state = read_json(ROTATION_STATE, default={}) or {}
    idx = int(state.get("next_index", 0)) % len(rot)
    sid = rot[idx]
    if advance:
        state.update({"next_index": (idx + 1) % len(rot), "last_series": sid,
                      "updated_at": now_et().isoformat(timespec="seconds")})
        write_json(ROTATION_STATE, state)
    return sid


def rotation_batch(count: int) -> list[str]:
    """Series ids for a batch of `count` episodes, rotating evenly and advancing the pointer."""
    return [next_series() for _ in range(max(0, count))]


def get_series(series_id: str) -> dict[str, Any]:
    for s in load_series():
        if s["id"] == series_id:
            return s
    raise KeyError(f"unknown series '{series_id}'. Known: {[s['id'] for s in load_series()]}")


def series_people(s: dict[str, Any]) -> list[dict[str, Any]]:
    """Regular cast plus any recurring/one-off guests defined for the series."""
    return list(s.get("cast", [])) + list(s.get("guests", []) or [])


def _cast_block(s: dict[str, Any]) -> str:
    lines = [
        f"- {c['name']}: {c['look']}. Role: {c['role']}. Voice: {c['voice']}. Catchphrase: \"{c['catchphrase']}\""
        for c in s["cast"]
    ]
    for g in s.get("guests", []) or []:
        lines.append(f"- GUEST {g['name']}: {g['look']}. Role: {g.get('role', 'guest')}. Use only when the premise needs a guest.")
    return "\n".join(lines)


def canonical_speaker(spk: str, s: dict[str, Any]) -> str | None:
    """Map a speaker label (full name, short first name, nickname, straight or curly quotes) to the canonical cast name."""
    def norm(x: str) -> str:
        return re.sub(r"\s+", " ", x.replace("\u2019", "'").replace('"', "'")).strip().lower()

    want = norm(str(spk or ""))
    if not want:
        return None
    if want == "narrator":
        return "NARRATOR"
    people = series_people(s)
    for c in people:
        if norm(c["name"]) == want:
            return c["name"]
    for c in people:
        plain = c["name"].replace("\u2019", "'")
        aliases = {norm(c.get("short_name") or plain.split()[0]), norm(plain.split()[0])}
        nicks = {norm(n) for n in re.findall(r"'([^']+)'", plain)}
        aliases |= nicks
        if plain.lower().startswith("sir "):
            aliases |= {f"sir {n}" for n in nicks} | {"sir " + norm(plain.split()[1])}
        if want in aliases:
            return c["name"]
    return None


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
        "messages": [{"role": "system", "content": "You write viral original photorealistic short-form sitcom episodes. Output strict JSON."},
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
# Short, complete lines (<= ~6 words) so each fits a 1.5-2.5s shot at natural speaking pace.
# Lines are written for the formula beats; {a}-{d} are the four cast members in bible order.
_FORMULA_LINES: dict[str, list[list[str]]] = {
    "missing_lunch": [
        ["{a}: Who took my lunch?", "{b}: Don't look at me.", "{c}: This is... unprecedented.", "{d}: Check the fridge cam.", "{a}: Everyone is a suspect."],
        ["{a}: {catch_a} lunch is sacred.", "{b}: Maybe it ran away.", "{d}: Interesting. Very interesting.", "{c}: Motive, opportunity...", "{b}: I plead snack-nocent."],
        ["{c}: I found a crumb trail.", "{b}: Crumbs prove nothing.", "{a}: Nobody leaves this breakroom.", "{d}: Zoom in. Enhance.", "{c}: The suspense!"],
        ["{d}: {catch_d}", "{c}: The footage! Rewind it!", "{b}: Oh no. Oh no.", "{a}: Explain this wrapper.", "{b}: That's not mine."],
        ["{a}: So it was YOU.", "{b}: {catch_b}", "{d}: Part two? Comment below.", "{c}: Justice is served.", "{a}: Tomorrow, new locks."],
    ],
    "microwave_war": [
        ["{c}: Who reheated fish?", "{b}: Smells like victory.", "{a}: Absolutely not.", "{d}: Smell level: criminal.", "{a}: Windows. Open them."],
        ["{a}: {catch_a} no fish.", "{b}: Rules are suggestions.", "{d}: This will escalate.", "{c}: The smell spreads!", "{d}: Noted for the record."],
        ["{c}: I call a tribunal!", "{a}: Order! Order!", "{b}: I demand a lawyer.", "{b}: I call a witness.", "{c}: The microwave testifies."],
        ["{d}: {catch_d}", "{c}: The verdict is in.", "{b}: Wait... WHAT?", "{a}: Order in the breakroom!", "{b}: Objection!"],
        ["{a}: The rule backfired.", "{b}: {catch_b}", "{d}: Part two? Comment below.", "{c}: A tragic ending.", "{d}: Policy updated again."],
    ],
    "performance_review": [
        ["{a}: Reviews are today.", "{b}: I'm employee of forever.", "{c}: Brace yourselves.", "{d}: I brought spreadsheets.", "{c}: Drama incoming."],
        ["{c}: My saga begins.", "{b}: Watch and weep.", "{d}: I said nothing. Yet.", "{a}: Stay professional.", "{b}: Define professional."],
        ["{a}: The scores are swapped!", "{b}: That's my score!", "{c}: This is... unprecedented.", "{d}: These numbers are wrong.", "{c}: Betrayal!"],
        ["{d}: {catch_d}", "{a}: Recalculating everything.", "{b}: Oh no. Oh no.", "{b}: Who swapped them?", "{a}: {catch_a}"],
        ["{d}: Top score. Me.", "{b}: {catch_b}", "{c}: Next quarter... continues.", "{c}: A star is born.", "{b}: Rematch next quarter."],
    ],
    "lost_sock_case": [
        ["{a}: A sock is missing!", "{d}: Every sock has a pair.", "{b}: {catch_b}", "{a}: It vanished mid-cycle.", "{c}: Clues cost quarters."],
        ["{b}: The vent took it.", "{d}: Suspects everywhere.", "{c}: Insert. Coin. NOW.", "{d}: Follow the lint.", "{a}: Keep looking."],
        ["{d}: Check the claw machine.", "{a}: {catch_a}", "{b}: Told you. The vent.", "{b}: Listen to the vent.", "{c}: Pay for hints."],
        ["{c}: Pay up for clues.", "{d}: Wait... WHAT?", "{b}: Oh no. Oh no.", "{a}: What's that glow?", "{b}: I knew it."],
        ["{d}: Found it. In the vent.", "{a}: Reunited at last!", "{d}: Part two? Comment below.", "{b}: Case closed-ish.", "{a}: {catch_a}"],
    ],
    "night_shift": [
        ["{a}: Night shift is yours.", "{b}: Something's spinning wrong.", "{d}: Alone. Finally.", "{d}: Lock the door.", "{c}: Coins first."],
        ["{c}: Insert. Coin. NOW.", "{b}: {catch_b}", "{d}: Stay calm. Stay cool.", "{d}: Who's there?", "{b}: It's the vent."],
        ["{d}: The machines are talking.", "{b}: I heard it too.", "{c}: Pay the night fee.", "{c}: The meter is running.", "{b}: Don't open it."],
        ["{b}: Behind the dryer!", "{d}: Wait... WHAT?", "{c}: Nobody leaves unpaid.", "{d}: {catch_d}", "{b}: Run!"],
        ["{a}: What happened here?", "{b}: {catch_b}", "{d}: Part two? Comment below.", "{c}: That'll be extra.", "{b}: To be continued."],
    ],
    "mystery_item": [
        ["{d}: Something's in washer three.", "{a}: Ooh, treasure?", "{b}: It's cursed. Obviously.", "{c}: What's it worth?", "{b}: Don't touch it."],
        ["{c}: It's mine. I claim it.", "{b}: The vent disagrees.", "{a}: {catch_a}", "{d}: Let me inspect it.", "{a}: So shiny!"],
        ["{c}: Highest bid wins.", "{d}: Two quarters.", "{b}: My lint collection.", "{a}: Three quarters!", "{c}: Four!"],
        ["{a}: It moved!", "{d}: Wait... WHAT?", "{c}: Refund! Refund!", "{b}: I warned you.", "{a}: It's alive?"],
        ["{b}: {catch_b}", "{d}: Case closed. Weirdly.", "{a}: Part two? Comment below.", "{c}: No refunds.", "{d}: Part two? Comment below."],
    ],
    "weird_customer": [
        ["{a}: Who shops at 2 AM?", "{c}: Trouble. I can smell it.", "{b}: {catch_b}", "{d}: Beep. Unknown customer.", "{a}: Welcome in."],
        ["{d}: Beep. Unusual request.", "{a}: {catch_a}", "{c}: Absolutely not.", "{b}: Did they just float?", "{c}: I want a raise."],
        ["{c}: Let me handle this.", "{b}: This is getting weird.", "{d}: Price check requested.", "{a}: Stay behind me.", "{d}: Scanning..."],
        ["{a}: Take off the disguise.", "{c}: Wait... WHAT?", "{b}: Oh no. Oh no.", "{b}: I knew it!", "{d}: Identity confirmed."],
        ["{d}: {catch_d}", "{a}: Regular customer. Again.", "{c}: Part two? Comment below.", "{c}: Same time tomorrow?", "{b}: Part two? Comment below."],
    ],
    "rival_shop": [
        ["{a}: New shop across the street.", "{c}: They're stealing our vibe.", "{b}: {catch_b}", "{d}: Beep. Competitor detected.", "{c}: Rude."],
        ["{d}: Beep. Sales dropping.", "{a}: We need a promo.", "{c}: Leave it to me.", "{b}: We fight back.", "{d}: Plan pending."],
        ["{c}: Mega sale! Everything free!", "{a}: Not EVERYTHING!", "{b}: This is chaos.", "{b}: Customers everywhere!", "{d}: Beep. Too many."],
        ["{d}: {catch_d}", "{c}: Wait... WHAT?", "{a}: Oh no. Oh no.", "{b}: Abort the promo!", "{c}: Told you."],
        ["{b}: Maybe we team up?", "{a}: Truce. For now.", "{c}: Part two? Comment below.", "{d}: Beep. Truce logged.", "{a}: Part two? Comment below."],
    ],
    "inventory_mystery": [
        ["{a}: Snacks are missing!", "{d}: Beep. Running audit.", "{c}: Don't look at me.", "{b}: My pretzels!", "{c}: The chips too!"],
        ["{b}: I was in the freezer.", "{c}: I was reorganizing.", "{a}: Everyone's a suspect.", "{d}: Beep. Counting again.", "{a}: Nobody leaves."],
        ["{d}: Alibis checked. Inconclusive.", "{c}: Check the camera.", "{b}: {catch_b}", "{b}: I have an alibi.", "{c}: So do I."],
        ["{a}: Roll the footage.", "{d}: Wait... WHAT?", "{c}: Oh no. Oh no.", "{b}: Zoom in!", "{c}: No way."],
        ["{d}: {catch_d}", "{a}: {catch_a}", "{b}: Part two? Comment below.", "{b}: Busted.", "{c}: Part two? Comment below."],
    ],
}
_GENERIC_LINES = [
    ["{a}: Okay. Who did this?", "{b}: Don't look at me.", "{c}: This is... unprecedented."],
    ["{b}: Everybody calm down.", "{a}: {catch_a}", "{d}: Interesting. Very interesting."],
    ["{c}: I found something.", "{b}: That proves nothing.", "{a}: Nobody move."],
    ["{d}: {catch_d}", "{c}: Wait... WHAT?", "{b}: Oh no. Oh no."],
    ["{a}: So it was YOU.", "{b}: {catch_b}", "{d}: Part two? Comment below."],
]


def _shot_duration_for(line: str) -> float:
    """Pick a 1.5-2.5s slot long enough for the line at ~2.3 words/s plus a small pause."""
    # Short lines get a beat of reaction time; keep slots within the 1.5-2.5s cut rule.
    # Use the full 2.5s slot: short lines get reaction time, and ~25 shots reach 60s+ without repeating lines.
    return 2.5


def offline_episode(s: dict[str, Any], formula: dict[str, Any], target_s: float, rng: random.Random) -> dict[str, Any]:
    cast = s["cast"]
    a, b, c, d = (cast + cast)[:4]
    fmt = dict(a=a["name"], b=b["name"], c=c["name"], d=d["name"],
               catch_a=a["catchphrase"], catch_b=b["catchphrase"], catch_d=d["catchphrase"])
    bank = _FORMULA_LINES.get(formula["id"], _GENERIC_LINES)
    beats = formula["beats"]
    shots: list[dict[str, Any]] = []
    target = max(62.0, target_s)
    n_beats = len(bank)
    groups: list[list[dict[str, Any]]] = [[] for _ in range(n_beats)]

    def make(beat_i: int, k: int) -> dict[str, Any]:
        pool = bank[beat_i]
        speaker, _, line = pool[k % len(pool)].format(**fmt).partition(": ")
        beat_idx = min(len(beats) - 1, beat_i)
        return {
            "speaker": speaker, "line": line,
            "visual": f"{beats[beat_idx]} — {speaker} reacts, quick cut, {s['setting'].split(':')[0]}",
            "duration": _shot_duration_for(line),
            "caption_emphasis": [w.strip(".,?!").upper() for w in line.split() if len(w) > 5][:1],
        }

    for b_i in range(n_beats):
        groups[b_i] = [make(b_i, k) for k in range(min(3, len(bank[b_i])))]

    def total() -> float:
        return sum(x["duration"] for g in groups for x in g)

    # If short, add unused reaction lines from each beat in turn, before that beat's last line.
    k_extra = 3
    guard = 0
    while total() < target and guard < 20:
        progressed = False
        for b_i in range(n_beats):
            if total() >= target:
                break
            if k_extra < len(bank[b_i]):
                groups[b_i].insert(max(0, len(groups[b_i]) - 1), make(b_i, k_extra))
                progressed = True
        if not progressed:
            break
        k_extra += 1
        guard += 1
    shots = [x for g in groups for x in g]
    return {
        "title": f"{s['title']}: {formula['id'].replace('_', ' ').title()}",
        "hook_text": f"{beats[0]}?!",
        "part": 1,
        "shots": shots,
        "ending": "cliffhanger",
        "caption": f"{beats[0]}. What happens next? Comment your theory 👇",
        "hashtags": s.get("hashtags", []),
    }


# ---------------------------------------------------------------- normalization / validation
def normalize(ep: dict[str, Any], s: dict[str, Any], formula_id: str, min_s: float = 60.0,
              max_s: float = 90.0) -> dict[str, Any]:
    shots = []
    for sh in ep.get("shots", []):
        dur = float(sh.get("duration", 2.0) or 2.0)
        dur = min(2.5, max(1.5, dur))
        spk = canonical_speaker(sh.get("speaker", "NARRATOR"), s) or "NARRATOR"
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
    n = 2
    while (ROOT / "data" / "scripts" / f"{ep_id}.json").exists():
        ep_id = f"{s['id']}_{now_et():%Y%m%d_%H%M%S}_{slugify(ep.get('title', formula_id), 40)}_{n}"
        n += 1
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
        # Photorealistic AI humans: every episode must carry the platform AI labels (see docs/WORKFLOW.md, AI disclosure).
        "ai_disclosure": True,
        "ai_disclosure_note": AI_DISCLOSURE_NOTE,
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


AI_DISCLOSURE_NOTE = (
    "Photorealistic AI-generated humans. Before posting: TikTok - turn on the AI-generated content setting "
    "('creator labeled as AI-generated'); YouTube - set 'AI use' to Yes (altered or synthetic content disclosure); "
    "Instagram - turn on the AI label (AI info) and keep the account's 'AI-generated profile' label on."
)


# Conflict category (from the Reddit scan) -> the series formula whose beats fit it best.
CATEGORY_FORMULA: dict[str, dict[str, str]] = {
    "breakroom": {"credit_theft": "performance_review", "competition": "performance_review",
                  "taken_belonging": "missing_lunch", "blame_shift": "missing_lunch", "secret_reveal": "missing_lunch",
                  "rule_backfire": "microwave_war", "entitled_demand": "microwave_war",
                  "favor_exploitation": "microwave_war", "shared_space": "microwave_war"},
    "laundromat": {"taken_belonging": "lost_sock_case", "blame_shift": "lost_sock_case",
                   "secret_reveal": "mystery_item", "competition": "mystery_item", "entitled_demand": "mystery_item",
                   "shared_space": "night_shift", "rule_backfire": "night_shift", "petty_revenge": "night_shift"},
    "bodega": {"entitled_demand": "weird_customer", "shared_space": "weird_customer", "secret_reveal": "weird_customer",
               "competition": "rival_shop", "rule_backfire": "rival_shop", "petty_revenge": "rival_shop",
               "taken_belonging": "inventory_mystery", "blame_shift": "inventory_mystery",
               "credit_theft": "inventory_mystery", "favor_exploitation": "inventory_mystery"},
}


PREMISE_RULES = """
STORY PREMISE FOR THIS EPISODE (build the whole episode around it): {premise}
{inspiration}
Reddit transformation rules (inspiration only):
- Use only the underlying conflict. Never reuse any Reddit post's wording, usernames, names, places or identifying details.
- Remap it into this series: our cast, our setting, new objects and details, and our own twist or ending.
- Keep it advertiser-friendly comedy: no abuse, minors, self-harm, sexual content or real people. The cast are fictional photorealistic humans; never write a real person or celebrity into the story.
- The episode must stand on its own as an original story about these characters."""


def apply_premise_offline(ep: dict[str, Any], s: dict[str, Any], premise: str, hook: str | None = None) -> dict[str, Any]:
    """Offline mode: anchor the template episode to the premise (title, hook, opening visual, caption)."""
    short = premise.strip().rstrip(".")
    ep["title"] = f"{s['title']}: {short[:60]}"
    if hook:
        ep["hook_text"] = hook
    shots = ep.get("shots", [])
    if shots:
        shots[0]["visual"] = f"HOOK, mid-conflict: {short}. " + shots[0].get("visual", "")
        if len(shots) > 1:
            shots[1]["visual"] = f"setup of the premise: {short}"
    ep["caption"] = f"{short}. Who was in the wrong? Comment below 👇"
    ep["premise"] = premise
    return ep


def generate(series_id: str, formula_id: str | None = None, offline: bool = False, target_s: float = 64.0,
             seed: int | None = None, premise: str | None = None, inspiration_url: str | None = None,
             hook: str | None = None, inspiration_meta: dict[str, Any] | None = None,
             conflict_category: str | None = None) -> dict[str, Any]:
    s = get_series(series_id)
    formulas = s["formulas"]
    if not formula_id and conflict_category:
        # Premise given: use the formula whose beats fit the conflict best, without advancing the formula cycle.
        want = CATEGORY_FORMULA.get(s["id"], {}).get(conflict_category)
        if want and any(f["id"] == want for f in formulas):
            formula_id = want
    if formula_id:
        formula = next((f for f in formulas if f["id"] == formula_id), None)
    else:
        state = read_json(ROTATION_STATE, default={}) or {}
        fidx = int((state.get("formula_index") or {}).get(series_id, 0)) % len(formulas)
        formula = formulas[fidx]
        state.setdefault("formula_index", {})[series_id] = (fidx + 1) % len(formulas)
        write_json(ROTATION_STATE, state)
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
            if premise:
                insp = f"Inspiration note (reference only, do not quote): {inspiration_url}" if inspiration_url else ""
                prompt += "\n" + PREMISE_RULES.format(premise=premise, inspiration=insp)
                if hook:
                    prompt += f"\nSuggested hook text: {hook}"
            ep = extract_json(call_llm(prompt))
            mode = "llm"
        except Exception as e:  # noqa: BLE001
            log.warning("LLM generation unavailable (%s); using offline template", e)
    if ep is None:
        ep = offline_episode(s, formula, target_s, random.Random(seed))
        if premise:
            ep = apply_premise_offline(ep, s, premise, hook)
    result = normalize(ep, s, formula["id"])
    result["generation_mode"] = mode
    result["premise"] = premise
    result["inspiration_url"] = inspiration_url
    if inspiration_meta:
        result["inspiration"] = inspiration_meta
    path = write_json(ROOT / "data" / "scripts" / f"{result['episode_id']}.json", result)
    log.info("script %s (%ss, %s) -> %s", result["episode_id"], result["duration_s"], mode, path)
    return result
