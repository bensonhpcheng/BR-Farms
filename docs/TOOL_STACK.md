# Tool Stack (2026)

The code in `brfarms/` is provider-agnostic. It runs end to end with **no paid keys**: offline template scripts, Edge TTS voices (free, needs internet), and placeholder scene cards. Swap in real providers through `.env`. Prices change often, so check each vendor's pricing page before committing. This doc does not quote prices.

## By stage

| Stage | Default in repo | Recommended options | Notes |
|-------|-----------------|---------------------|-------|
| Trend scan | `brfarms/trends.py` (stdlib HTTP, RSS + public pages) | TikTok Creative Center (browser), Google Trends, YouTube/IG trending, third-party rankings such as [Veedio AI brainrot](https://www.veedio.co/trending/tiktok/ai-brainrot) | Public sources only. Log manual observations in `data/trends_manual.json`. |
| Script | `brfarms/scripts.py` with an OpenAI-compatible chat API | Any strong chat LLM (OpenAI, xAI, local via Ollama) | Set `LLM_BASE_URL` / `LLM_MODEL`. The prompt template is in code. |
| TTS | `brfarms/tts.py` | **Edge TTS (default, free, unofficial package `edge-tts`)**, ElevenLabs (character voices, word timestamps via with-timestamps), OpenAI TTS | Keep one fixed voice per character. Edge supports rate/pitch tweaks, used to separate characters. |
| Character / scene images | external, dropped into `assets/scenes/` | Gemini Nano Banana (reference images, 9:16), or other image models with reference-image consistency | Photorealistic human cast (Dec 29, 2026). Build a character reference sheet per cast member first (`assets/characters/<slug>_sheet.png`, prompts in SERIES_BIBLE.md). Reuse it as the reference every episode. Needs `GEMINI_API_KEY` for API use. |
| Scene animation | external | Image-to-video models for 2–3s motion clips | Short clips suit 1.5–2.5s cuts. |
| Backgrounds | generated test pattern fallback | Owned or generated satisfying/kinetic loops (no copyrighted gameplay) | `assets/backgrounds/*.mp4` |
| Composition | `brfarms/compose.py` (ffmpeg) | ffmpeg (default), MoviePy (already in `requirements.txt`, v2 API), Remotion (React, good for templated motion graphics) | ffmpeg is installed on most servers and is fast for batch renders. |
| Captions | ASS karaoke generated from word timings | Whisper (`openai-whisper`, already a dependency) for alignment via `--whisper-align` | 2–3 words per chunk, current word highlighted. |
| Scheduling | `brfarms/schedule.py` posting sheet | Native schedulers in TikTok Studio / Meta Business Suite / YouTube Studio; YouTube Data API for uploads | Auto-posting to TikTok/IG needs approved developer apps, so the default is a manual sheet. |
| Analytics | `brfarms/analytics.py` CSV ingest | Platform studio exports; YouTube Analytics API | Weekly loop into idea weights. |

## Cost tiers

| Tier | What's included | When |
|------|-----------------|------|
| **$0 / test** | Offline scripts, silent placeholder voice, placeholder cards, ffmpeg | Pipeline testing, format iteration |
| **Lean** | A low-cost LLM for scripts, Edge TTS or a small TTS plan, an image model for stills with Ken Burns motion | Launch and first weeks |
| **Growth** | ElevenLabs character voices, image-to-video clips per shot, a scheduler tool | Once a series shows retention |
| **Scale** | Multiple series in parallel, batch rendering, API posting where approved | After monetization thresholds are in reach |

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # existing deps (Whisper, MoviePy, Google API client)
pip install -r requirements-2026.txt     # optional extras for the 2026 pipeline
cp .env.example .env                     # fill in key values locally; never commit .env
```

System requirement: `ffmpeg` and `ffprobe` on PATH.

## Legacy code notes (May 2025 pipeline)
- `pipelines/jre_pods/smart_slicer.py` calls `burn_subtitles()`, which was deleted in commit ff018a6, so it raises `NameError`.
- `pipelines/jre_pods/strategy_generator.py` imports `run_mistral_prompt`, which is not defined.
- `moviepy.editor` imports fail on MoviePy 2.x (pinned `moviepy==2.1.2`).
- `opencv-python` (`cv2`), `yt-dlp` and `openai` are used but missing from `requirements.txt`.
- `uploader.py` reads from `source_vid/`, while the slicers write to `shorts_ready/`.
- The top-level `smart_slicer.py` cuts landscape segments and does not crop to vertical, so `uploader.py` skips them as "not vertical".
- `slicer.py` writes video with OpenCV and no audio track.
- The LLM voting panel only counts OpenAI and Mistral (Gemini is commented out), and the commit message mentions Llama 3.
