# BR-Farms 2026 Workflow: Original Character-Series Farm

This is the upgraded operating workflow for BR-Farms. The original repo (May 2025) harvested other creators' long-form YouTube videos with yt-dlp, sliced them, and re-uploaded the clips as Shorts. That model now runs straight into platform originality rules:

- **YouTube** reused-content policy: channels that repurpose content already on YouTube or elsewhere "without adding significant original commentary, substantive modifications, or educational or entertainment value" can lose monetization for the whole channel. Its inauthentic-content policy (renamed from "repetitious" on July 15, 2025) excludes mass-produced or templated content, including "AI-generated content made with generic or unoriginal templates". It explicitly allows "a series following a set of characters across episodes" as long as "each video has a distinct storyline". ([YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en))
- **Instagram** (April 30, 2026): accounts that mostly re-upload others' work are not eligible for recommendations. Adding only a border, watermark, subtitles or a credit does not count as original. ([Instagram for Creators](https://creators.instagram.com/blog/rewarding-original-creators-on-instagram))
- **TikTok**: content is "ineligible for the FYF if it includes unoriginal or reused material without anything new". ([TikTok Community Guidelines](https://www.tiktok.com/community-guidelines/en/integrity-authenticity))

So the 2026 pipeline makes **original recurring-character series**: hybrid animal, object and food characters in a fixed sitcom-style setting (see [SERIES_BIBLE.md](SERIES_BIBLE.md)). The old harvest/slice code stays in the repo for reference, but it is not part of the monetizable workflow.

## Launch decision (Dec 28, 2026)
- **All three series launch in rotation:** `breakroom` → `laundromat` → `bodega` → repeat. The order lives in `config/series.json` under `"rotation"`. `python -m brfarms script`, `produce` and `batch` use the next series in rotation when `--series` is omitted (or `--series rotate`). The pointer is saved in `data/rotation_state.json`. Each series also cycles through its own formulas, so consecutive episodes of one series use different formulas.
- **Voice:** free Microsoft Edge TTS (`edge-tts`) is the default provider. Each of the 12 characters plus NARRATOR has its own Edge neural voice with rate/pitch tweaks in `config/voices.example.json`. Captions use Edge's word-boundary timings.

## Pipeline at a glance

| # | Stage | Command | Owner | Automation |
|---|-------|---------|-------|------------|
| 1 | Research / trend scan | `python -m brfarms trends` | Bot (daily routine) | Automated: public feeds and pages plus manual notes |
| 2 | Ideation and scoring | `python -m brfarms ideas` | Bot proposes, Benson approves weekly | Semi: ranked by past performance |
| 3 | Script | `python -m brfarms script [--series <id>]` (rotates if omitted) | Bot | Automated: LLM with series bible and prompt template, offline fallback |
| 4 | Script QA | review `data/scripts/*.json` | Benson (or bot checklist) | Manual gate: originality, distinct storyline, 60s+, hook |
| 5 | Voice (TTS) | `python -m brfarms tts --script <file>` | Bot | Automated: Edge TTS by default (ElevenLabs / OpenAI / silent placeholder optional) |
| 6 | Scene assets | image/video gen per shot into `assets/scenes/<episode_id>/shot_XX.png` | Bot plus human spot check | Semi: character sheets keep the look consistent |
| 7 | Compose | `python -m brfarms compose --script <file> --layout split` | Bot | Automated: 1.5–2.5s cuts, hook overlay, synced captions |
| 8 | Final QA | watch the render | Benson | Manual gate before anything is scheduled |
| 9 | Schedule | `python -m brfarms schedule --days 1` | Bot | Automated posting sheet. YouTube API upload only with `--publish` |
| 10 | Post | follow the sheet | Benson / approved scheduler | Manual by default for TikTok and IG |
| 11 | Analytics and feedback | `python -m brfarms analytics` | Bot (weekly routine) | Automated: CSV exports become idea weights |

## Step by step

### 1. Research (daily, ~08:00 ET)
- `python -m brfarms trends` reads the public sources in `config/trends.yaml` (falls back to `config/trends.example.yaml`): third-party AI-brainrot rankings, Google Trends daily RSS, and a subreddit RSS. It also reads `data/trends_manual.json`.
- Add manual notes from places that need a browser, such as TikTok Creative Center, the Instagram Explore page, or YouTube Shorts trending, to `data/trends_manual.json` as `[{"title": "...", "source": "...", "note": "..."}]`.
- Output: `data/trends/latest.json` with items and weighted keywords. The script generator uses the top keywords as light flavour only.
- Rule: borrow **formats and structures** (cliffhanger serials, accusation hooks), never another creator's characters, footage, audio or scripts.

### 2. Ideation
- `python -m brfarms ideas` lists every series × formula from `config/series.json`, ranked by `data/analytics/idea_weights.json`. Unseen combinations get a neutral 0.5.
- Pick a mix: about 70% proven formulas with new storylines, 20% variations, 10% experiments (new hook type, new guest character).
- Each idea needs a **distinct storyline**. YouTube names "characters put in the same situation over and over again with the same outcome" as non-monetizable ([policy](https://support.google.com/youtube/answer/1311392?hl=en)).

### 3. Scripting
- `python -m brfarms script --count 3` writes the next 3 episodes in rotation (breakroom, laundromat, bodega). `python -m brfarms batch --count 3` does script → TTS → render for a rotating batch. Pass `--series <id>` to force one series. With `LLM_API_KEY` set it calls an OpenAI-compatible chat endpoint. Without a key, or with `--offline`, it fills a template so the rest of the pipeline can be tested.
- The prompt (`brfarms/scripts.py::PROMPT_TEMPLATE`) enforces: 60–80s total, 1.5–2.5s shots, a hook in the first 2s, fixed cast and catchphrases, a distinct storyline versus recent titles, advertiser-friendly content, and a button, cliffhanger or loop ending.
- `normalize()` clamps shot lengths and writes `warnings` when the episode is under 60s.

### 4. Script QA checklist (gate)
- [ ] Hook text is 8 words or fewer and opens mid-conflict.
- [ ] Total duration is at least 60s (TikTok Creator Rewards eligible videos are "at least 1 minute", [CRP terms](https://www.tiktok.com/legal/page/global/creator-rewards-program-us/en)).
- [ ] The storyline differs from recent episodes of the same series.
- [ ] No real people, copyrighted characters, or copyrighted music.
- [ ] The caption ends with a comment prompt.

### 5. Voice
- `python -m brfarms tts --script data/scripts/<id>.json [--provider edge|openai|elevenlabs|silent]`. With no provider and no `TTS_PROVIDER`, Edge is used when `edge-tts` is installed, otherwise the silent placeholder. Edge calls retry up to 3 times on transient timeouts.
- Each character has a fixed voice (`config/voices.example.json`). Lines are sped up just enough to fit their shot slot (cap 1.6x, measured to the end of the last spoken word) and padded with silence if short. A warning is logged if a line still can't fit.
- Word timings come from Edge word boundaries (or ElevenLabs alignment), otherwise they are spread evenly. `compose --whisper-align` refines them with Whisper.

### 6. Scene assets
- Generate one image (or short clip) per shot with your image/video tool, using the character sheets in the series bible as reference so the characters stay consistent.
- Save as `assets/scenes/<episode_id>/shot_XX.png|mp4`. If those are missing, `assets/scenes/<series>/shot_XX.*` is used. If neither exists, a labelled placeholder card is rendered.
- Put satisfying or chaotic loops (owned or generated footage only) in `assets/backgrounds/*.mp4` for the split-screen bottom half.

### 7. Composition
- `python -m brfarms compose --script data/scripts/<id>.json --layout split` (or `full`).
- Output is 1080x1920, 30fps, H.264/AAC. Cuts are clamped to 1.5–2.5s. The hook text shows for the first 2.0s. Large karaoke captions sit on the split seam, or at about 70% height in full layout. The manifest goes to `data/final/<id>.manifest.json`.
- One command for steps 3, 5 and 7: `python -m brfarms produce --series bodega --layout split`.

### 8. Final QA (gate)
- [ ] Watch it once on a phone. Captions are readable and synced, and nothing important sits under platform UI.
- [ ] Audio is clear and the character voices are consistent.
- [ ] It is at least 60s if it is going to TikTok for Creator Rewards.

### 9–10. Scheduling and posting
- `python -m brfarms schedule --days 1` writes `data/schedule/posting_sheet_<date>.csv/json` using the slots in `config/channels.yaml`. TikTok rows require 60s or more.
- By default nothing is published. `--publish-due <sheet> --publish` uploads due YouTube rows through the YouTube Data API (OAuth via `client_secrets.json`) and sets `containsSyntheticMedia` when `ai_label` is true. TikTok and Instagram rows are marked `due_manual`.
- Turn on the AI label on each platform as required (see [MONETIZATION.md](MONETIZATION.md) and [GROWTH_TACTICS_DEC2026.md](GROWTH_TACTICS_DEC2026.md)).

### 11. Analytics and feedback (weekly)
- Export CSVs from TikTok Studio, YouTube Studio and Meta Business Suite into `data/analytics/inbox/`.
- `python -m brfarms analytics` normalizes the columns, scores each episode (completion, engagement, shares, follows, reach), and writes per-series `do_more` / `do_less` lists by formula, hook type and platform.
- Those weights feed `ideas` and the script prompt's "performance notes".

## Daily rhythm (America/New_York)
| Time | What |
|------|------|
| 08:00 | Trend digest |
| 09:00 | Idea and script batch (next day's episodes) |
| 10:00–14:00 | Assets, TTS, renders |
| 15:00 | QA and schedule tomorrow's posting sheet |
| Slots | Post per `config/channels.yaml` |
| Monday 10:00 | Weekly performance report and weight update |

Suggested bot routines are in [ROUTINES.md](ROUTINES.md).
