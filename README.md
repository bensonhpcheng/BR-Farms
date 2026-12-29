# 🧠 BrainRot Media Automation Suite

> Fully automated pipeline for harvesting, slicing, and uploading viral content across platforms like YouTube Shorts, TikTok, and Instagram Reels.

Built for dopamine addicts, content farms, and operators of algorithmic influence.

---

## 📦 Modules Overview

| Module            | Purpose                                        |
| ----------------- | ---------------------------------------------- |
| `harvester.py`    | Harvest longform trending YouTube videos       |
| `smart_slicer.py` | Transcribe + smart-cut high-attention segments |
| `uploader.py`     | Auto-upload to YouTube Shorts w/ metadata      |

---

## 🛠️ Setup

### 🔧 Prerequisites

- Python 3.9+
- [ffmpeg](https://ffmpeg.org/download.html) (in your system PATH)
- `yt-dlp`
- Google Cloud API credentials (`client_secrets.json`)
- GPU (recommended for Whisper speed)

### 📥 Install dependencies

```bash
pip install -r requirements.txt
```

⚙️ Folder Structure
bash
Copy
Edit
BrainRot Farm/
├── harvested_raw/ # Raw longform videos from YouTube
├── shorts_ready/ # Smart-sliced vertical clips ready to post
├── source_vid/ # Mid-stage, preview-able edits
├── metadata/ # JSON metadata per clip
├── thumbnails/ # Auto-generated thumbnails (optional)
├── harvester.py
├── smart_slicer.py
├── uploader.py
├── .gitignore
└── requirements.txt
🤖 Usage

1. Harvest Content
   bash
   Copy
   Edit
   python harvester.py
   Downloads multiple longform videos based on randomized viral keywords.

2. Smart Slice
   bash
   Copy
   Edit
   python smart_slicer.py
   Transcribes each clip via Whisper

Detects "hot" phrases (e.g. “truth”, “wtf”, “you won’t believe”)

Cuts segments (8–30s) into vertical-ready .mp4s

Saves transcription + metadata .json

3. Upload to YouTube Shorts
   bash
   Copy
   Edit
   python uploader.py
   Filters non-vertical clips

Auto-generates:

Title from audio

Hashtags

Engagement comment

Uploads via YouTube API

🔮 Coming Soon
✅ Auto thumbnail with overlaid captions

✅ Smart classifier: meme / podcast / reaction

🔄 Cross-platform poster: TikTok, IG Reels, Twitter

📊 Stats tracker + performance analytics

🧠 LLM-curated keyword pool

📜 License
Unlicensed. Meme responsibly.

🤘 Credits
Built with rage, coffee, and machine learning. Whisper by OpenAI. yt-dlp is a gift to mankind.


---

# 2026 Upgrade: Original Character-Series Pipeline

The original pipeline harvested and re-sliced other creators' YouTube videos. Platform originality rules now penalize that approach (see [docs/WORKFLOW.md](docs/WORKFLOW.md)). The 2026 upgrade adds an original recurring-character pipeline in `brfarms/`:

```
trends + Reddit inspiration scan -> ideas -> scripts -> storyboards -> TTS -> compose (1.5-2.5s cuts, hook, synced captions) -> schedule -> analytics -> idea weights
```

## Quick start (no API keys needed)
```bash
python -m brfarms trends
python -m brfarms batch --count 3 --offline --layout split   # one episode per series, in rotation
python -m brfarms produce --series breakroom --offline --layout split
python -m brfarms schedule --days 1
python -m brfarms analytics
python -m brfarms reddit                                   # Reddit story-inspiration scan (also run by `trends`)
python -m brfarms script --from-reddit data/trends/reddit_<YYYY-MM-DD>.json --pick 1 --offline
python -m brfarms storyboard --script data/scripts/<id>.json
```

**Reddit inspiration (Dec 28, 2026):** top posts from story subreddits are used for inspiration only. Each post is reduced to a conflict and remapped into an original episode for our cast; wording, usernames and details are never copied, and unsafe posts are skipped. Picks go to `data/trends/reddit_<YYYY-MM-DD>.json`. `batch` uses today's picks for at least 2 of every 3 episodes and writes a storyboard (`data/storyboards/<id>.md/.json`) for each episode. See "Reddit transformation rules" in [docs/SERIES_BIBLE.md](docs/SERIES_BIBLE.md).

Series: `breakroom` (The Breakroom), `laundromat` (Spin Cycle City), `bodega` (Bodega After Dark).

**Cast decision (Dec 29, 2026):** all three casts are now **photorealistic AI humans with human names** (for example Brooke Linwood, Marco 'Mug' Rossi, Omar 'Socks' Haddad, Donnie 'Deli' Marone). Sets, rotation, roles, personalities and catchphrases are unchanged. Storyboard image prompts ask for photorealistic cinematic 9:16 stills and reference `assets/characters/<slug>_sheet.png`; sheet prompts are in [docs/SERIES_BIBLE.md](docs/SERIES_BIBLE.md#character-reference-sheet-prompts). Every episode must be labelled as AI on TikTok, YouTube and Instagram; scripts, storyboards, manifests and posting sheets carry `ai_disclosure: true`. See [AI disclosure in docs/WORKFLOW.md](docs/WORKFLOW.md#ai-disclosure-photorealistic-ai-humans).

**Decision (Dec 28, 2026):** launch all three series in rotation (`"rotation"` in `config/series.json`). `python -m brfarms script --count 3` or `python -m brfarms batch --count 3` produces the next episodes in rotation order. **Voice:** free Microsoft Edge TTS is the default (`pip install -r requirements-2026.txt`). Per-character Edge voices are in `config/voices.example.json`.

## Docs
- [docs/WORKFLOW.md](docs/WORKFLOW.md): research → ideation → production → posting → analytics
- [docs/TOOL_STACK.md](docs/TOOL_STACK.md): tools per stage and cost tiers
- [docs/SERIES_BIBLE.md](docs/SERIES_BIBLE.md): casts, settings, catchphrases, episode formulas
- [docs/GROWTH_TACTICS_DEC2026.md](docs/GROWTH_TACTICS_DEC2026.md): hooks, cadence, platform notes, sources
- [docs/MONETIZATION.md](docs/MONETIZATION.md): thresholds and revenue layers, cited
- [docs/ROUTINES.md](docs/ROUTINES.md): proposed recurring bot routines

## Config
- `config/series.json`: series bible data
- `config/channels.example.yaml`: copy to `config/channels.yaml`
- `config/trends.example.yaml`: copy to `config/trends.yaml`
- `config/voices.example.json`: copy to `config/voices.json`
- `.env.example`: key names only

Nothing posts automatically unless you run `schedule --publish-due <sheet> --publish`, and even then only YouTube rows are uploaded.
