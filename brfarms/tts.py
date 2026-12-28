"""Text-to-speech per shot, with word timings for caption sync.

Providers (TTS_PROVIDER env):
  elevenlabs  - ELEVENLABS_API_KEY, voice ids mapped per character in config/voices.json
  openai      - OPENAI_API_KEY, TTS_OPENAI_MODEL (default gpt-4o-mini-tts)
  edge        - free Microsoft Edge voices via the optional 'edge-tts' package (pip install edge-tts)
  silent      - placeholder tone track sized to the shot (default when nothing is configured)

Output per episode: data/audio/<episode_id>/shot_XX.mp3|wav, voice.wav (full mix), timings.json
timings.json: [{"shot": i, "start": s, "end": e, "words": [{"w":..., "start":..., "end":...}]}]
Word timings come from the provider when available; otherwise they are spread evenly across the shot.
The composer can refine them with Whisper (see compose.py --whisper-align).
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

from .common import ROOT, load_env, log, read_json, write_json

SR = 44100


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def voice_map() -> dict[str, Any]:
    return read_json(ROOT / "config" / "voices.json", default={}) or read_json(ROOT / "config" / "voices.example.json", default={}) or {}


def _silent(text: str, out: Path, dur: float) -> None:
    # quiet placeholder tone so timing/caption logic can be tested without a TTS account
    _run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=220:duration={dur:.2f}", "-af", "volume=0.05",
          "-ar", str(SR), "-ac", "1", str(out)])


def _elevenlabs(text: str, out: Path, voice_id: str) -> list[dict[str, Any]] | None:
    key = os.environ["ELEVENLABS_API_KEY"]
    model = os.getenv("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps"
    body = json.dumps({"text": text, "model_id": model}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read().decode())
    out.write_bytes(base64.b64decode(data["audio_base64"]))
    al = data.get("alignment") or {}
    chars = al.get("characters") or []
    starts = al.get("character_start_times_seconds") or []
    ends = al.get("character_end_times_seconds") or []
    if not chars:
        return None
    words, cur, ws = [], "", None
    for ch, s, e in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append({"w": cur, "start": ws, "end": prev_end})
                cur, ws = "", None
            continue
        if not cur:
            ws = s
        cur += ch
        prev_end = e
    if cur:
        words.append({"w": cur, "start": ws, "end": prev_end})
    return words


def _openai(text: str, out: Path, voice: str) -> None:
    key = os.environ["OPENAI_API_KEY"]
    model = os.getenv("TTS_OPENAI_MODEL", "gpt-4o-mini-tts")
    body = json.dumps({"model": model, "voice": voice, "input": text, "response_format": "mp3"}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        out.write_bytes(r.read())


def _edge(text: str, out: Path, voice: str) -> None:
    import asyncio
    import edge_tts  # type: ignore

    async def go():
        await edge_tts.Communicate(text, voice).save(str(out))
    asyncio.run(go())


def _even_words(text: str, start: float, dur: float) -> list[dict[str, Any]]:
    ws = text.split()
    if not ws:
        return []
    step = dur / len(ws)
    return [{"w": w, "start": round(start + i * step, 3), "end": round(start + (i + 1) * step, 3)} for i, w in enumerate(ws)]


def synthesize_episode(script_path: str | Path, provider: str | None = None) -> dict[str, Any]:
    load_env()
    script = read_json(script_path)
    provider = (provider or os.getenv("TTS_PROVIDER") or "silent").lower()
    vmap = voice_map().get(provider, {})
    out_dir = ROOT / "data" / "audio" / script["episode_id"]
    out_dir.mkdir(parents=True, exist_ok=True)

    pieces: list[Path] = []
    timings: list[dict[str, Any]] = []
    t = 0.0
    for i, shot in enumerate(script["shots"]):
        dur = float(shot["duration"])
        text = shot.get("line", "")
        speaker = shot.get("speaker", "NARRATOR")
        raw = out_dir / f"shot_{i:02d}.mp3"
        words = None
        used = provider
        try:
            if not text:
                raise ValueError("empty line")
            if provider == "elevenlabs":
                words = _elevenlabs(text, raw, vmap.get(speaker) or vmap.get("NARRATOR") or os.environ["ELEVENLABS_VOICE_ID"])
            elif provider == "openai":
                _openai(text, raw, vmap.get(speaker) or vmap.get("NARRATOR") or "alloy")
            elif provider == "edge":
                _edge(text, raw, vmap.get(speaker) or vmap.get("NARRATOR") or "en-US-GuyNeural")
            else:
                raise ValueError("silent")
        except Exception as e:  # noqa: BLE001
            if provider != "silent":
                log.warning("TTS %s failed on shot %d (%s); using placeholder", provider, i, e)
            raw = out_dir / f"shot_{i:02d}.wav"
            _silent(text, raw, dur)
            used = "silent"

        # Fit audio into the shot slot: speed up slightly if too long (max 1.35x), pad with silence if short.
        fitted = out_dir / f"fit_{i:02d}.wav"
        if used != "silent":
            adur = probe_duration(raw)
            tempo = min(1.35, max(1.0, adur / max(0.3, dur - 0.1))) if adur > dur else 1.0
            _run(["ffmpeg", "-y", "-i", str(raw), "-af", f"atempo={tempo:.3f},apad", "-t", f"{dur:.2f}",
                  "-ar", str(SR), "-ac", "1", str(fitted)])
            scale = 1.0 / tempo
        else:
            fitted = raw
            scale = 1.0
        if words:
            wlist = [{"w": w["w"], "start": round(t + w["start"] * scale, 3), "end": round(t + min(dur, w["end"] * scale), 3)} for w in words]
        else:
            wlist = _even_words(text, t + 0.05, max(0.3, dur - 0.15))
        timings.append({"shot": i, "speaker": speaker, "start": round(t, 3), "end": round(t + dur, 3), "words": wlist, "provider": used})
        pieces.append(fitted)
        t += dur

    concat_list = out_dir / "concat.txt"
    concat_list.write_text("".join(f"file '{p.name}'\n" for p in pieces), encoding="utf-8")
    voice = out_dir / "voice.wav"
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-ar", str(SR), "-ac", "1", str(voice)])
    write_json(out_dir / "timings.json", timings)
    log.info("tts (%s): %d shots, %.1fs -> %s", provider, len(pieces), t, voice)
    return {"dir": str(out_dir), "voice": str(voice), "timings": str(out_dir / "timings.json"), "duration": t}
