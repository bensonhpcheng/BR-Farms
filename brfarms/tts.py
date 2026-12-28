"""Text-to-speech per shot, with word timings for caption sync.

Providers (TTS_PROVIDER env):
  elevenlabs  - ELEVENLABS_API_KEY, voice ids mapped per character in config/voices.json
  openai      - OPENAI_API_KEY, TTS_OPENAI_MODEL (default gpt-4o-mini-tts)
  edge        - free Microsoft Edge voices via the optional 'edge-tts' package (pip install edge-tts).
                DEFAULT (decision Dec 28, 2026) when TTS_PROVIDER is unset and edge-tts is installed.
  silent      - placeholder tone track sized to the shot (fallback when edge-tts is not installed)

Edge voice map entries (config/voices.json or config/voices.example.json) may be a voice name string
or an object {"voice": ..., "rate": "+10%", "pitch": "-5Hz", "volume": "+0%"}.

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


def edge_available() -> bool:
    try:
        import edge_tts  # type: ignore  # noqa: F401
        return True
    except ImportError:
        return False


def default_provider() -> str:
    """TTS_PROVIDER if set; otherwise edge when edge-tts is installed, else silent."""
    env = (os.getenv("TTS_PROVIDER") or "").strip().lower()
    if env:
        return env
    return "edge" if edge_available() else "silent"


def _edge_spec(entry: Any) -> dict[str, str]:
    if isinstance(entry, dict):
        return {"voice": entry.get("voice", "en-US-GuyNeural"), "rate": entry.get("rate", "+0%"),
                "pitch": entry.get("pitch", "+0Hz"), "volume": entry.get("volume", "+0%")}
    return {"voice": entry or "en-US-GuyNeural", "rate": "+0%", "pitch": "+0Hz", "volume": "+0%"}


def _edge(text: str, out: Path, spec: dict[str, str]) -> list[dict[str, Any]] | None:
    """Synthesize with Edge TTS and return word timings (seconds, relative to the audio start)."""
    import asyncio
    import edge_tts  # type: ignore

    words: list[dict[str, Any]] = []

    async def go():
        audio = bytearray()
        comm = edge_tts.Communicate(text, spec["voice"], rate=spec["rate"], pitch=spec["pitch"],
                                    volume=spec["volume"], boundary="WordBoundary")
        async for ch in comm.stream():
            if ch["type"] == "audio":
                audio.extend(ch["data"])
            elif ch["type"] == "WordBoundary":
                start = ch["offset"] / 1e7  # 100-ns ticks
                words.append({"w": ch["text"], "start": round(start, 3),
                              "end": round(start + ch["duration"] / 1e7, 3)})
        if not audio:
            raise RuntimeError("edge-tts returned no audio")
        out.write_bytes(bytes(audio))

    asyncio.run(go())
    return words or None


def _align_to_script(text: str, words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Use the script's own tokens (with punctuation) when they line up 1:1 with TTS word boundaries."""
    toks = text.split()
    if len(toks) == len(words):
        return [{**w, "w": t} for w, t in zip(words, toks)]
    return words


def _even_words(text: str, start: float, dur: float) -> list[dict[str, Any]]:
    ws = text.split()
    if not ws:
        return []
    step = dur / len(ws)
    return [{"w": w, "start": round(start + i * step, 3), "end": round(start + (i + 1) * step, 3)} for i, w in enumerate(ws)]


def synthesize_episode(script_path: str | Path, provider: str | None = None) -> dict[str, Any]:
    load_env()
    script = read_json(script_path)
    provider = (provider or default_provider()).lower()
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
                spec = _edge_spec(vmap.get(speaker) or vmap.get("NARRATOR"))
                words = None
                for attempt in range(3):  # transient websocket timeouts happen; retry before giving up
                    try:
                        words = _edge(text, raw, spec)
                        break
                    except Exception as ee:  # noqa: BLE001
                        if attempt == 2:
                            raise
                        log.warning("edge-tts shot %d attempt %d failed (%s); retrying", i, attempt + 1, type(ee).__name__)
                        import time
                        time.sleep(1.5 * (attempt + 1))
                if words:
                    words = _align_to_script(text, words)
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
            if words:
                # Edge adds ~0.5-1s of trailing silence; measure to the end of the last spoken word instead.
                adur = min(adur, float(words[-1]["end"]) + 0.15)
            # Speed up just enough to fit the whole line (cap 1.6x); beyond that the line gets cut, so warn.
            tempo = max(1.0, adur / max(0.3, dur - 0.05)) if adur > dur else 1.0
            if tempo > 1.6:
                log.warning("shot %d: line needs %.2fx speed to fit %.2fs slot; capping at 1.6x (tail may be cut). Shorten the line.", i, tempo, dur)
                tempo = 1.6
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
        entry = {"shot": i, "speaker": speaker, "start": round(t, 3), "end": round(t + dur, 3), "words": wlist, "provider": used}
        if used == "edge":
            entry["voice"] = _edge_spec(vmap.get(speaker) or vmap.get("NARRATOR"))
        timings.append(entry)
        pieces.append(fitted)
        t += dur

    concat_list = out_dir / "concat.txt"
    concat_list.write_text("".join(f"file '{p.name}'\n" for p in pieces), encoding="utf-8")
    voice = out_dir / "voice.wav"
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-ar", str(SR), "-ac", "1", str(voice)])
    write_json(out_dir / "timings.json", timings)
    log.info("tts (%s): %d shots, %.1fs -> %s", provider, len(pieces), t, voice)
    return {"dir": str(out_dir), "voice": str(voice), "timings": str(out_dir / "timings.json"), "duration": t}
