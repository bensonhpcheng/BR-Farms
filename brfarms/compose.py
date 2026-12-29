"""Composer: builds the vertical 1080x1920 episode with enforced cut timing and synced captions.

Layout:
  full   - one AI scene per shot, full frame
  split  - top half = character scene, bottom half = satisfying/chaotic background loop
           (assets/backgrounds/*.mp4; falls back to a generated animated pattern)

Shot visuals come from assets/scenes/<series>/<shot>.png|mp4 when present (AI image/video gen output);
otherwise a labelled placeholder card is rendered so the pipeline is testable end to end.

Rules enforced:
  * every shot is 1.5-2.5 s (out-of-range values are clamped and reported)
  * hook text overlay during the first 2.0 s
  * large word-synced captions (ASS karaoke) in the safe zone
  * warns if total duration < 60 s (TikTok Creator Rewards requires >= 1 minute)
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .common import ROOT, log, read_json, write_json

W, H, FPS = 1080, 1920, 30
MIN_CUT, MAX_CUT = 1.5, 2.5
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
PALETTE = ["0x3a1c71", "0xd76d77", "0xffaf7b", "0x11998e", "0xfc466b", "0x1f4037", "0x8e2de2", "0xf7971e"]


def font_path() -> str | None:
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return f
    return None


def _run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(cmd)[:300]}\n{r.stderr[-1500:]}")


def _esc(text: str) -> str:
    # drawtext: drop characters that break filter parsing; placeholders only
    return re.sub(r"[^A-Za-z0-9 .,!?&-]", "", text)


def enforce_cuts(shots: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    notes = []
    for i, s in enumerate(shots):
        d = float(s.get("duration", 2.0))
        c = min(MAX_CUT, max(MIN_CUT, d))
        if abs(c - d) > 1e-6:
            notes.append(f"shot {i}: duration {d}s clamped to {c}s")
        s["duration"] = round(c, 3)
    return shots, notes


def find_scene_asset(series: str, episode_id: str, idx: int) -> Path | None:
    for base in (ROOT / "assets" / "scenes" / episode_id, ROOT / "assets" / "scenes" / series):
        for ext in (".mp4", ".mov", ".png", ".jpg", ".jpeg", ".webp"):
            p = base / f"shot_{idx:02d}{ext}"
            if p.exists():
                return p
    return None


def render_shot(idx: int, shot: dict[str, Any], series: str, episode_id: str, layout: str, out: Path,
                bg_loop: Path | None) -> None:
    dur = float(shot["duration"])
    asset = find_scene_asset(series, episode_id, idx)
    fp = font_path()
    font_opt = f":fontfile='{fp}'" if fp else ""
    top_h = H // 2 if layout == "split" else H

    if asset and asset.suffix.lower() in (".mp4", ".mov"):
        scene_in = ["-stream_loop", "-1", "-i", str(asset)]
        scene = f"[0:v]scale={W}:{top_h}:force_original_aspect_ratio=increase,crop={W}:{top_h},setsar=1,fps={FPS}"
    elif asset:
        scene_in = ["-loop", "1", "-i", str(asset)]
        # slow Ken Burns zoom for stills so every shot has motion
        scene = (f"[0:v]scale={W * 2}:-2,zoompan=z='min(zoom+0.0015,1.15)':d={int(dur * FPS) + 2}:"
                 f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{top_h}:fps={FPS},setsar=1")
    else:
        color = PALETTE[idx % len(PALETTE)]
        scene_in = ["-f", "lavfi", "-i", f"color=c={color}:s={W}x{top_h}:r={FPS}"]
        label = _esc(f"{shot.get('speaker', '')}")
        visual = _esc((shot.get("visual", "") or "")[:60])
        scene = (f"[0:v]drawtext=text='{label}'{font_opt}:fontsize=64:fontcolor=white:borderw=4:bordercolor=black:"
                 f"x=(w-text_w)/2:y=h*0.30,"
                 f"drawtext=text='shot {idx + 1}'{font_opt}:fontsize=40:fontcolor=white@0.8:x=(w-text_w)/2:y=h*0.30+90,"
                 f"drawtext=text='{visual}'{font_opt}:fontsize=30:fontcolor=white@0.7:x=(w-text_w)/2:y=h*0.30+160,setsar=1")

    inputs = list(scene_in)
    if layout == "split":
        if bg_loop and bg_loop.exists():
            inputs += ["-stream_loop", "-1", "-i", str(bg_loop)]
            bg = f"[1:v]scale={W}:{H - top_h}:force_original_aspect_ratio=increase,crop={W}:{H - top_h},setsar=1,fps={FPS}[bg]"
        else:
            inputs += ["-f", "lavfi", "-i", f"testsrc2=s={W}x{H - top_h}:r={FPS}"]
            bg = "[1:v]hue=h=t*40,setsar=1[bg]"
        fc = f"{scene}[top];{bg};[top][bg]vstack=inputs=2,format=yuv420p[v]"
    else:
        fc = f"{scene},format=yuv420p[v]"
    _run(["ffmpeg", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}",
          "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)])


def _ass_time(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass(script: dict[str, Any], timings: list[dict[str, Any]], layout: str, path: Path,
              words_per_chunk: int = 3) -> Path:
    """Large captions, 2-3 words at a time, current word highlighted (karaoke)."""
    cap_y = int(H * 0.50) if layout == "split" else int(H * 0.70)  # split: sit on the seam, clear of UI
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,96,&H0000FFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,3,5,60,60,0,1
Style: Hook,DejaVu Sans,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,3,14,0,8,80,80,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    hook = (script.get("hook_text") or "").strip()
    if hook:
        events.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(2.0)},Hook,,0,0,0,,{_ass_escape(hook.upper())}")
    emphasis = set()
    for s in script["shots"]:
        for w in s.get("caption_emphasis", []) or []:
            emphasis.add(str(w).upper())
    for t in timings:
        words = t.get("words") or []
        for i in range(0, len(words), words_per_chunk):
            chunk = words[i:i + words_per_chunk]
            start = chunk[0]["start"]
            end = chunk[-1]["end"]
            parts = []
            for w in chunk:
                cs = max(1, int(round((w["end"] - w["start"]) * 100)))
                txt = _ass_escape(w["w"].upper())
                parts.append(f"{{\\k{cs}}}{txt}")
            events.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Cap,,0,0,0,,{{\\pos({W // 2},{cap_y})}}{' '.join(parts)}")
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return path


def _ass_escape(s: str) -> str:
    return s.replace("{", "(").replace("}", ")").replace("\n", " ")


def whisper_align(voice: Path, timings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Optional: replace estimated word timings with Whisper word timestamps."""
    try:
        import whisper  # type: ignore
    except ImportError:
        log.warning("openai-whisper not installed; keeping estimated word timings")
        return timings
    model = whisper.load_model("base")
    res = model.transcribe(str(voice), word_timestamps=True)
    words = [w for seg in res.get("segments", []) for w in seg.get("words", [])]
    if not words:
        return timings
    out, k = [], 0
    for t in timings:
        n = len(t.get("words") or [])
        chunk = words[k:k + n]
        k += n
        if len(chunk) == n and n:
            t = dict(t)
            t["words"] = [{"w": orig["w"], "start": round(float(cw["start"]), 3), "end": round(float(cw["end"]), 3)}
                          for orig, cw in zip(t["words"], chunk)]
        out.append(t)
    return out


def compose(script_path: str | Path, layout: str = "split", whisper_align_flag: bool = False,
            music: str | None = None) -> dict[str, Any]:
    script = read_json(script_path)
    ep = script["episode_id"]
    shots, notes = enforce_cuts(script["shots"])
    audio_dir = ROOT / "data" / "audio" / ep
    voice = audio_dir / "voice.wav"
    timings = read_json(audio_dir / "timings.json", default=None)
    if not voice.exists() or timings is None:
        from .tts import synthesize_episode
        synthesize_episode(script_path)
        timings = read_json(audio_dir / "timings.json")
    if whisper_align_flag:
        timings = whisper_align(voice, timings)

    # Re-time shots if TTS fitting changed nothing: shot durations are authoritative.
    work = ROOT / "data" / "renders" / ep
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    bgs = sorted((ROOT / "assets" / "backgrounds").glob("*.mp4")) if (ROOT / "assets" / "backgrounds").exists() else []
    bg = bgs[hash(ep) % len(bgs)] if bgs else None

    parts = []
    for i, shot in enumerate(shots):
        p = work / f"shot_{i:02d}.mp4"
        render_shot(i, shot, script["series"], ep, layout, p, bg)
        parts.append(p)
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    silent_video = work / "video.mp4"
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent_video)])

    ass = build_ass(script, timings, layout, work / "captions.ass")
    total = round(sum(float(s["duration"]) for s in shots), 2)
    final_dir = ROOT / "data" / "final"
    final_dir.mkdir(parents=True, exist_ok=True)
    final = final_dir / f"{ep}.mp4"

    inputs = ["-i", str(silent_video), "-i", str(voice)]
    filters = [f"[0:v]ass='{ass.as_posix()}'[v]"]
    amap = "1:a"
    if music and Path(music).exists():
        inputs += ["-stream_loop", "-1", "-i", music]
        filters.append("[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]")
        amap = "[a]"
    _run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[v]", "-map", amap,
          "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", str(final)])

    if total < 60:
        notes.append(f"total {total}s < 60s: not eligible for TikTok Creator Rewards")
    manifest = {
        "episode_id": ep, "series": script["series"], "file": str(final), "layout": layout,
        "duration_s": total, "shots": len(shots), "cut_range_s": [MIN_CUT, MAX_CUT],
        "title": script.get("title"), "caption": script.get("caption"), "hashtags": script.get("hashtags"),
        "ai_generated": True,
        # Photorealistic AI humans: AI disclosure is required on TikTok, YouTube and Instagram (docs/WORKFLOW.md).
        "ai_disclosure": bool(script.get("ai_disclosure", True)),
        "notes": notes, "status": "rendered",
    }
    write_json(final_dir / f"{ep}.manifest.json", manifest)
    log.info("rendered %s (%.1fs, %d shots, %s) -> %s", ep, total, len(shots), layout, final)
    return manifest
