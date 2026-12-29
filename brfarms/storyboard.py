"""Storyboard generator: turns a script into a shot-by-shot board with image prompts.

Input:  data/scripts/<episode_id>.json
Output: data/storyboards/<episode_id>.md and data/storyboards/<episode_id>.json

Rules:
  * about 25 shots, each 1.5-2.5 s, total at least 60 s (TikTok Creator Rewards needs >= 1 minute)
  * shot 1 is the 2-second hook shot
  * up to 5 shots are marked as optional video clips (hook, escalation, twist, ending); the rest are
    stills with slow zooms / pans (Ken Burns) and quick cuts
  * image prompts target Gemini Nano Banana ("nano banana" image models) at 9:16, ask for a
    photorealistic cinematic look with natural lighting for the set, and reference the character
    sheets assets/characters/<character>_sheet.png for consistency (fictional people only)
  * output image paths are assets/scenes/<episode_id>/shot_XX.png, 0-based like compose expects
    (the first shot is shot_00.png)
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

from .common import ROOT, log, now_et, read_json, slugify, write_json
from .scripts import get_series, series_people

MIN_CUT, MAX_CUT = 1.5, 2.5
TARGET_SHOTS = 25
MIN_TOTAL = 60.0
MAX_CLIPS = 5

FRAMINGS = [
    "medium shot, eye level",
    "close-up on the speaker's face",
    "wide shot of the set",
    "over-the-shoulder shot",
    "extreme close-up reaction",
    "low-angle medium shot",
    "insert shot of the key prop",
    "two-shot with both characters in frame",
]
MOTIONS = ["slow push-in", "slow pull-out", "gentle pan left to right", "slight tilt up", "slow push-in with a small shake on the beat"]
BEAT_NAMES = ["hook", "setup", "escalation", "twist", "ending"]


def character_slug(name: str) -> str:
    return slugify(name).replace("-", "_")


def sheet_path(name: str) -> str:
    return f"assets/characters/{character_slug(name)}_sheet.png"


def _aliases(c: dict[str, Any]) -> list[str]:
    """Full name, short first name and quoted nickname(s), e.g. Marco 'Mug' Rossi -> marco 'mug' rossi, marco, mug."""
    plain = c["name"].replace("\u2019", "'")
    out = [plain.lower()]
    short = (c.get("short_name") or plain.split()[0]).lower()
    first = plain.split()[0].lower()
    nicks = [n.lower() for n in re.findall(r"'([^']+)'", plain)]
    extra = [short, first, *nicks]
    if plain.lower().startswith("sir "):
        extra += [f"sir {n}" for n in nicks] + ["sir " + plain.split()[1].lower()]
    for a in extra:
        if len(a) > 2 and a not in out and a != "sir":
            out.append(a)
    return out


def _mentioned(text: str, cast: list[dict[str, Any]]) -> list[str]:
    low = text.replace("\u2019", "'").lower()
    out = []
    for c in cast:
        if any(re.search(rf"(?<![\w]){re.escape(a)}(?![\w])", low) for a in _aliases(c)):
            out.append(c["name"])
    return out


def _canon(speaker: str, people: list[dict[str, Any]]) -> str:
    sp = (speaker or "").replace("\u2019", "'").strip().lower()
    for c in people:
        if sp in _aliases(c):
            return c["name"]
    return speaker


def _beat_for(i: int, n: int) -> str:
    frac = i / max(1, n)
    if i == 0:
        return "hook"
    if frac < 0.22:
        return "setup"
    if frac < 0.62:
        return "escalation"
    if frac < 0.85:
        return "twist"
    return "ending"


def _expand(shots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Make sure there are about TARGET_SHOTS shots and >= MIN_TOTAL seconds.

    Short scripts get silent reaction / insert cutaways (no new dialogue) spread across the episode.
    """
    out = [dict(s, _cutaway=False) for s in shots]
    total = sum(float(s.get("duration", 2.0)) for s in out)
    need = max(TARGET_SHOTS - len(out), math.ceil((MIN_TOTAL - total) / 2.0) if total < MIN_TOTAL else 0)
    if need <= 0 or not out:
        return out
    # spread cutaways evenly, never before the hook shot
    positions = []
    span = len(out) - 1
    for k in range(need):
        pos = 1 + int(round((k + 1) * span / (need + 1))) if span > 0 else 1
        positions.append(min(len(out), max(1, pos)))
    inserts = []
    for k, pos in enumerate(positions):
        anchor = out[min(pos, len(out) - 1)]
        inserts.append((pos, {
            "speaker": "",
            "line": "",
            "visual": f"reaction cutaway: {anchor.get('visual') or 'characters react'}",
            "duration": 2.0,
            "caption_emphasis": [],
            "_cutaway": True,
            "_kind": "insert" if k % 2 else "reaction",
        }))
    for pos, ins in sorted(inserts, key=lambda x: -x[0]):
        out.insert(pos, ins)
    return out


def _durations(shots: list[dict[str, Any]]) -> list[float]:
    durs = [min(MAX_CUT, max(MIN_CUT, float(s.get("duration", 2.0) or 2.0))) for s in shots]
    if durs:
        durs[0] = 2.0  # hook shot covers the first 2 seconds
    total = sum(durs)
    i = len(durs) - 1
    while total < MIN_TOTAL and i >= 0:
        add = min(MAX_CUT - durs[i], MIN_TOTAL - total)
        durs[i] += add
        total += add
        i -= 1
    return [round(d, 2) for d in durs]


def _clip_indices(beats: list[str], n: int) -> set[int]:
    picks: list[int] = [0]
    for beat in ("twist", "ending", "escalation"):
        idxs = [i for i, b in enumerate(beats) if b == beat and i not in picks]
        if idxs:
            picks.append(idxs[len(idxs) // 2] if beat != "ending" else idxs[-1])
        if len(picks) >= MAX_CLIPS:
            break
    if len(picks) < MAX_CLIPS:
        esc = [i for i, b in enumerate(beats) if b == "escalation" and i not in picks]
        if esc:
            picks.append(esc[0])
    return set(picks[:MAX_CLIPS]) if n else set()


def build(script: dict[str, Any]) -> dict[str, Any]:
    series = get_series(script["series"])
    cast = series_people(series)  # regular cast plus guests
    names = [c["name"] for c in cast]
    looks = {c["name"]: c.get("look", "") for c in cast}
    ep_id = script["episode_id"]
    shots = _expand(script.get("shots", []))
    durs = _durations(shots)
    n = len(shots)
    beats = [_beat_for(i, n) for i in range(n)]
    clips = _clip_indices(beats, n)
    setting = series.get("setting", "")
    set_short = setting.split(":")[0].strip() or series["title"]
    look = series.get("look", "")

    board_shots = []
    t = 0.0
    prev_speaker = None
    for i, (s, d) in enumerate(zip(shots, durs)):
        speaker = _canon(s.get("speaker") or "", cast)
        chars = []
        if speaker in names:
            chars.append(speaker)
        for m in _mentioned(f"{s.get('line', '')} {s.get('visual', '')}", cast):
            if m not in chars:
                chars.append(m)
        if not chars:
            # narrator or cutaway: keep the previous speaker plus one other cast member on screen
            base = prev_speaker if prev_speaker in names else names[0]
            chars.append(base)
        if s.get("_cutaway") and len(chars) < 2:
            other = next((x for x in names if x not in chars), None)
            if other:
                chars.append(other)
        if speaker in names:
            prev_speaker = speaker
        if s.get("_cutaway"):
            framing = "insert shot of the key prop" if s.get("_kind") == "insert" else "extreme close-up reaction"
        elif i == 0:
            framing = "dynamic medium close-up, slight dutch angle, mid-conflict"
        else:
            framing = FRAMINGS[i % len(FRAMINGS)]
        motion = MOTIONS[i % len(MOTIONS)]
        action = s.get("visual") or "characters react"
        by_name = {c["name"]: c for c in cast}
        refs = "; ".join(
            f"{c}: {by_name[c].get('look', '')} (reference sheet: {by_name[c].get('reference_sheet') or sheet_path(c)})"
            for c in chars)
        lighting = series.get("lighting") or "natural, motivated lighting for the set"
        prompt = (
            f"Photorealistic cinematic vertical 9:16 still, shot on a cinema camera, natural skin texture, shallow depth of field. "
            f"{look} Setting: {setting} Lighting: {lighting}. "
            f"Characters (fictional people, no resemblance to any real person or celebrity), keep each face, hair and outfit "
            f"exactly consistent with their reference sheet: {refs}. "
            f"Framing: {framing}. Action: {action}. "
            f"Expressive, natural performances, clear silhouettes, leave empty space in the middle band for large captions, "
            f"no text, logos or watermarks in the image."
        )
        is_clip = i in clips
        board_shots.append({
            "shot": i + 1,
            "start_s": round(t, 2),
            "duration": d,
            "beat": beats[i],
            "hook_shot": i == 0,
            "characters": chars,
            "character_sheets": [sheet_path(c) for c in chars],
            "set": set_short,
            "framing": framing,
            "motion": "animated clip" if is_clip else motion,
            "action": action,
            "speaker": speaker or None,
            "caption": s.get("line", ""),
            "caption_emphasis": s.get("caption_emphasis", []),
            "cutaway": bool(s.get("_cutaway")),
            "video_clip_optional": is_clip,
            "image_prompt": prompt,
            "video_prompt": (f"Animate this photorealistic still: {action}. Natural human motion and expressions, {motion}, keep every face, outfit and the lighting identical, 9:16, about {d}s.") if is_clip else None,
            "output_path": f"assets/scenes/{ep_id}/shot_{i:02d}.png",
            "clip_output_path": f"assets/scenes/{ep_id}/shot_{i:02d}.mp4" if is_clip else None,
        })
        t += d

    total = round(t, 2)
    warnings = []
    if total < MIN_TOTAL:
        warnings.append(f"storyboard total {total}s < 60s")
    if not 20 <= n <= 32:
        warnings.append(f"{n} shots (target about 25)")
    return {
        "episode_id": ep_id,
        "series": series["id"],
        "series_title": series["title"],
        "title": script.get("title", ""),
        "hook_text": script.get("hook_text", ""),
        "premise": script.get("premise"),
        "inspiration_url": script.get("inspiration_url"),
        "ai_disclosure": True,
        "image_model": "Gemini Nano Banana (gemini image models), 9:16",
        "aspect_ratio": "9:16",
        "shots_count": n,
        "duration_s": total,
        "optional_video_clips": sorted(i + 1 for i in clips),
        "shots": board_shots,
        "warnings": warnings,
        "created_at": now_et().isoformat(timespec="seconds"),
    }


def _md(board: dict[str, Any]) -> str:
    def esc(x: Any) -> str:
        return str(x if x is not None else "").replace("|", "\\|").replace("\n", " ")

    lines = [
        f"# Storyboard: {board['title'] or board['episode_id']}",
        "",
        f"- Episode: `{board['episode_id']}` ({board['series_title']})",
        f"- Hook text (first 2s): **{board['hook_text']}**",
        f"- Shots: {board['shots_count']}, total {board['duration_s']}s",
        f"- Image model: {board['image_model']}",
        f"- Optional video-clip shots: {', '.join(str(x) for x in board['optional_video_clips']) or 'none'}",
    ]
    if board.get("premise"):
        lines.append(f"- Premise: {board['premise']}")
    if board.get("inspiration_url"):
        lines.append(f"- Inspiration note (Reddit, not a script source): {board['inspiration_url']}")
    if board.get("warnings"):
        lines.append(f"- Warnings: {'; '.join(board['warnings'])}")
    lines += [
        "",
        "| # | Start | Dur | Beat | Characters | Set | Framing / motion | Action | Caption / dialogue | Clip? | Output |",
        "|---|-------|-----|------|------------|-----|------------------|--------|--------------------|-------|--------|",
    ]
    for s in board["shots"]:
        num = f"{s['shot']} HOOK" if s["hook_shot"] else str(s["shot"])
        cap = f"{s['speaker']}: {s['caption']}" if s["speaker"] and s["caption"] else (s["caption"] or "(no dialogue)")
        lines.append(
            f"| {num} | {s['start_s']}s | {s['duration']}s | {s['beat']} | {esc(', '.join(s['characters']))} | {esc(s['set'])} | "
            f"{esc(s['framing'])}; {esc(s['motion'])} | {esc(s['action'])} | {esc(cap)} | "
            f"{'optional clip' if s['video_clip_optional'] else 'still'} | `{s['output_path']}` |")
    lines.append("- AI disclosure: required on every platform (photorealistic AI humans). TikTok AI-generated content label, YouTube 'AI use' = Yes, Instagram AI label.")
    sheets = []
    for s in board["shots"]:
        for c in s["character_sheets"]:
            if c not in sheets:
                sheets.append(c)
    lines.append(f"- Character reference sheets to attach: {', '.join(f'`{c}`' for c in sheets)}")
    lines += ["", "## Image prompts (Gemini Nano Banana, photorealistic, 9:16)", ""]
    for s in board["shots"]:
        tag = " (HOOK, first 2s)" if s["hook_shot"] else ""
        lines.append(f"### Shot {s['shot']}{tag} -> `{s['output_path']}`")
        lines.append("")
        lines.append(s["image_prompt"])
        if s["video_prompt"]:
            lines.append("")
            lines.append(f"Optional video clip -> `{s['clip_output_path']}`: {s['video_prompt']}")
        lines.append("")
    lines += [
        "## Notes",
        "- Attach the listed character sheets as reference images when generating each shot (generate the sheets first; see 'Character reference sheet prompts' in docs/SERIES_BIBLE.md).",
        "- File names are 0-based to match `compose` (`shot_00.png` is shot 1). A `.mp4` clip with the same name is used instead of the still when present.",
        "",
    ]
    return "\n".join(lines)


def generate(script_path: str | Path) -> dict[str, Any]:
    script = read_json(script_path)
    if not script:
        raise FileNotFoundError(f"script not found: {script_path}")
    board = build(script)
    out_dir = ROOT / "data" / "storyboards"
    jp = write_json(out_dir / f"{board['episode_id']}.json", board)
    mp = out_dir / f"{board['episode_id']}.md"
    mp.write_text(_md(board), encoding="utf-8")
    board["files"] = [str(mp.relative_to(ROOT)), str(jp.relative_to(ROOT))]
    log.info("storyboard %s: %d shots, %.1fs -> %s", board["episode_id"], board["shots_count"], board["duration_s"], mp)
    return board
