# BR-Farms 2026 Workflow: Original Character-Series Farm

This is the upgraded operating workflow for BR-Farms. The original repo (May 2025) harvested other creators' long-form YouTube videos with yt-dlp, sliced them, and re-uploaded the clips as Shorts. That model now runs straight into platform originality rules:

- **YouTube** reused-content policy: channels that repurpose content already on YouTube or elsewhere "without adding significant original commentary, substantive modifications, or educational or entertainment value" can lose monetization for the whole channel. Its inauthentic-content policy (renamed from "repetitious" on July 15, 2025) excludes mass-produced or templated content, including "AI-generated content made with generic or unoriginal templates". It explicitly allows "a series following a set of characters across episodes" as long as "each video has a distinct storyline". ([YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en))
- **Instagram** (April 30, 2026): accounts that mostly re-upload others' work are not eligible for recommendations. Adding only a border, watermark, subtitles or a credit does not count as original. ([Instagram for Creators](https://creators.instagram.com/blog/rewarding-original-creators-on-instagram))
- **TikTok**: content is "ineligible for the FYF if it includes unoriginal or reused material without anything new". ([TikTok Community Guidelines](https://www.tiktok.com/community-guidelines/en/integrity-authenticity))

So the 2026 pipeline makes **original recurring-character series**: photorealistic AI-generated human characters with human names in a fixed sitcom-style setting (see [SERIES_BIBLE.md](SERIES_BIBLE.md)). Until Dec 29, 2026 the casts were hybrid animal, object and food cartoon characters; Benson chose photorealistic humans, so every episode now needs AI disclosure (see [AI disclosure](#ai-disclosure-photorealistic-ai-humans) below). The old harvest/slice code stays in the repo for reference, but it is not part of the monetizable workflow.

## Launch decision (Dec 28, 2026)
- **All three series launch in rotation:** `breakroom` → `laundromat` → `bodega` → repeat. The order lives in `config/series.json` under `"rotation"`. `python -m brfarms script`, `produce` and `batch` use the next series in rotation when `--series` is omitted (or `--series rotate`). The pointer is saved in `data/rotation_state.json`. Each series also cycles through its own formulas, so consecutive episodes of one series use different formulas.
- **Voice:** free Microsoft Edge TTS (`edge-tts`) is the default provider. Each of the 12 characters plus NARRATOR has its own Edge neural voice with rate/pitch tweaks in `config/voices.example.json`. Captions use Edge's word-boundary timings.

## Pipeline at a glance

| # | Stage | Command | Owner | Automation |
|---|-------|---------|-------|------------|
| 1 | Research / trend scan | `python -m brfarms trends` | Bot (daily routine) | Automated: public feeds and pages plus manual notes |
| 1b | Reddit story-inspiration scan | `python -m brfarms reddit` (also run by `trends`) | Bot (daily routine) | Automated: top posts → conflict abstracts → original premises in `data/trends/reddit_<date>.json` |
| 2 | Ideation and scoring | `python -m brfarms ideas` | Bot proposes, Benson approves weekly | Semi: ranked by past performance |
| 3 | Script | `python -m brfarms script [--series <id>] [--from-reddit <file> [--pick N] \| --premise "..."]` (rotates if omitted) | Bot | Automated: LLM with series bible and prompt template, offline fallback |
| 4 | Script QA | review `data/scripts/*.json` | Benson (or bot checklist) | Manual gate: originality, distinct storyline, 60s+, hook, no copied Reddit wording |
| 5 | Storyboard | `python -m brfarms storyboard --script <file>` (`batch` does this too) | Bot | Automated: ~25 shots, hook shot, optional clip shots, image prompts → `data/storyboards/<id>.md/.json` |
| 6 | Voice (TTS) | `python -m brfarms tts --script <file>` | Bot | Automated: Edge TTS by default (ElevenLabs / OpenAI / silent placeholder optional) |
| 7 | Scene assets | image/video gen per storyboard shot into `assets/scenes/<episode_id>/shot_XX.png` | Bot plus human spot check | Semi: character sheets keep the look consistent |
| 8 | Compose | `python -m brfarms compose --script <file> --layout split` | Bot | Automated: 1.5–2.5s cuts, hook overlay, synced captions |
| 9 | Final QA | watch the render | Benson | Manual gate before anything is scheduled |
| 10 | Schedule | `python -m brfarms schedule --days 1` | Bot | Automated posting sheet. YouTube API upload only with `--publish` |
| 11 | Post | follow the sheet | Benson / approved scheduler | Manual by default for TikTok and IG |
| 12 | Analytics and feedback | `python -m brfarms analytics` | Bot (weekly routine) | Automated: CSV exports become idea weights |

## Step by step

### 1. Research (daily, ~08:00 ET)
- `python -m brfarms trends` reads the public sources in `config/trends.yaml` (falls back to `config/trends.example.yaml`): third-party AI-brainrot rankings, Google Trends daily RSS, and a subreddit RSS. It also reads `data/trends_manual.json`.
- Add manual notes from places that need a browser, such as TikTok Creative Center, the Instagram Explore page, or YouTube Shorts trending, to `data/trends_manual.json` as `[{"title": "...", "source": "...", "note": "..."}]`.
- Output: `data/trends/latest.json` with items and weighted keywords. The script generator uses the top keywords as light flavour only.
- Rule: borrow **formats and structures** (cliffhanger serials, accusation hooks), never another creator's characters, footage, audio or scripts.

### 1b. Reddit story-inspiration scan (daily, with the 08:00 ET digest)
- `python -m brfarms trends` also runs the Reddit scan; `python -m brfarms reddit` runs it alone. It reads the `reddit:` section of `config/trends.yaml` (falls back to `config/trends.example.yaml`): top posts (`t=day`) from AmItheAsshole, AITAH, MaliciousCompliance, pettyrevenge, ProRevenge, EntitledPeople, BestofRedditorUpdates, tifu and antiwork.
- Fetch order per subreddit: OAuth if `REDDIT_CLIENT_ID`/`REDDIT_CLIENT_SECRET` are set, then public `www.reddit.com/.../top.json`, then `old.reddit.com`, then the public RSS feed (which has no scores, so Reddit's own order is kept). Requests use a descriptive User-Agent and a polite delay. `--fixture <file>` replays saved listing JSON for testing.
- A safety filter drops NSFW, stickied and removed posts and anything matching keywords about abuse, minors, self-harm, sexual content, violence, drugs or tragedy. Remaining posts are ranked by score and comments, capped per subreddit.
- Each kept post becomes a one-sentence **conflict abstract** and an **original premise** for one of our series, with a hook. With an LLM key the remap is written by the LLM; otherwise an offline heuristic maps the conflict category to a premise template for the cast. Output is checked so no 6-word run from the post survives in an LLM remap.
- Output: `data/trends/reddit_<YYYY-MM-DD>.json` with `url`, `subreddit`, `score`, `num_comments`, `conflict_abstract`, `series`, `premise`, `hook` per pick. Post titles, bodies and usernames are not saved.
- Reddit is **inspiration only**. See "Reddit transformation rules" in [SERIES_BIBLE.md](SERIES_BIBLE.md).

### 2. Ideation
- `python -m brfarms ideas` lists every series × formula from `config/series.json`, ranked by `data/analytics/idea_weights.json`. Unseen combinations get a neutral 0.5.
- Pick a mix: about 70% proven formulas with new storylines, 20% variations, 10% experiments (new hook type, new guest character).
- Each idea needs a **distinct storyline**. YouTube names "characters put in the same situation over and over again with the same outcome" as non-monetizable ([policy](https://support.google.com/youtube/answer/1311392?hl=en)).

### 3. Scripting
- `python -m brfarms script --count 3` writes the next 3 episodes in rotation (breakroom, laundromat, bodega). `python -m brfarms batch --count 3` does script → TTS → render for a rotating batch. Pass `--series <id>` to force one series. With `LLM_API_KEY` set it calls an OpenAI-compatible chat endpoint. Without a key, or with `--offline`, it fills a template so the rest of the pipeline can be tested.
- The prompt (`brfarms/scripts.py::PROMPT_TEMPLATE`) enforces: 60–80s total, 1.5–2.5s shots, a hook in the first 2s, fixed cast and catchphrases, a distinct storyline versus recent titles, advertiser-friendly content, and a button, cliffhanger or loop ending.
- `normalize()` clamps shot lengths and writes `warnings` when the episode is under 60s.
- **Reddit-inspired scripts:** `python -m brfarms script --from-reddit data/trends/reddit_<date>.json --pick N` builds the episode around pick N's premise (1-based; default pick 1). If `--series` is omitted, the pick's suggested series is used; if you force another series, the premise is retargeted to that series' cast. `python -m brfarms script --premise "..."` does the same with your own premise. The script stores `premise`, `inspiration_url` and an `inspiration` note. In offline mode the premise shapes the title, hook, opening visuals and caption, but the template dialogue still follows the formula, so use an LLM key for premise-driven dialogue.
- `python -m brfarms batch --count 3` uses today's `data/trends/reddit_<date>.json` when it exists: at least 2 of every 3 episodes are built from Reddit picks (in rotation series order), and the rest stay formula-based. `--no-reddit` turns this off.

### 4. Script QA checklist (gate)
- [ ] Hook text is 8 words or fewer and opens mid-conflict.
- [ ] Total duration is at least 60s (TikTok Creator Rewards eligible videos are "at least 1 minute", [CRP terms](https://www.tiktok.com/legal/page/global/creator-rewards-program-us/en)).
- [ ] The storyline differs from recent episodes of the same series.
- [ ] No real people, copyrighted characters, or copyrighted music. Characters are fictional humans; nothing implies they are real people.
- [ ] The caption ends with a comment prompt.
- [ ] For Reddit-inspired episodes: no wording, usernames or identifying details from the source post; the story is remapped to our cast and setting.

### 5. Storyboard
- `python -m brfarms storyboard --script data/scripts/<id>.json` writes `data/storyboards/<episode_id>.md` and `.json`. `batch` writes storyboards for every episode it makes.
- About 25 shots of 1.5–2.5s, totalling at least 60s. Each shot lists shot number, start, duration, beat, characters, set, framing, camera motion, action, caption/dialogue and output path.
- Shot 1 is marked as the 2-second **hook shot**. Up to 5 shots (hook, escalation, twist, ending) are marked as **optional video clips**; the rest are stills with slow zooms or pans.
- Image prompts ask Gemini Nano Banana for a photorealistic cinematic vertical 9:16 still with the set's natural lighting, describe each character's fixed look, and name the character reference sheets `assets/characters/<slug>_sheet.png` to attach. Generate the sheets first from the prompts in [SERIES_BIBLE.md](SERIES_BIBLE.md#character-reference-sheet-prompts).
- Output paths are `assets/scenes/<episode_id>/shot_XX.png`. Numbering is 0-based to match `compose`, so shot 1 is `shot_00.png`. A `shot_XX.mp4` clip with the same name takes priority over the still.

### 6. Voice
- `python -m brfarms tts --script data/scripts/<id>.json [--provider edge|openai|elevenlabs|silent]`. With no provider and no `TTS_PROVIDER`, Edge is used when `edge-tts` is installed, otherwise the silent placeholder. Edge calls retry up to 3 times on transient timeouts.
- Each character has a fixed voice (`config/voices.example.json`). Lines are sped up just enough to fit their shot slot (cap 1.6x, measured to the end of the last spoken word) and padded with silence if short. A warning is logged if a line still can't fit.
- Word timings come from Edge word boundaries (or ElevenLabs alignment), otherwise they are spread evenly. `compose --whisper-align` refines them with Whisper.

### 7. Scene assets
- Follow the episode storyboard in `data/storyboards/<episode_id>.md`. Generate one photorealistic image (or short clip) per shot with Gemini Nano Banana (or your image/video tool), attaching the listed character sheets as reference so faces, hair and outfits stay consistent. Regenerate any shot where a face drifts or resembles a real person.
- Save as `assets/scenes/<episode_id>/shot_XX.png|mp4`. If those are missing, `assets/scenes/<series>/shot_XX.*` is used. If neither exists, a labelled placeholder card is rendered.
- Put satisfying or chaotic loops (owned or generated footage only) in `assets/backgrounds/*.mp4` for the split-screen bottom half.

### 8. Composition
- `python -m brfarms compose --script data/scripts/<id>.json --layout split` (or `full`).
- Output is 1080x1920, 30fps, H.264/AAC. Cuts are clamped to 1.5–2.5s. The hook text shows for the first 2.0s. Large karaoke captions sit on the split seam, or at about 70% height in full layout. The manifest goes to `data/final/<id>.manifest.json`.
- One command for script, voice and composition: `python -m brfarms produce --series bodega --layout split`.

### 9. Final QA (gate)
- [ ] Watch it once on a phone. Captions are readable and synced, and nothing important sits under platform UI.
- [ ] Audio is clear and the character voices are consistent.
- [ ] It is at least 60s if it is going to TikTok for Creator Rewards.
- [ ] Faces match the character reference sheets and none resembles a real person or celebrity.
- [ ] The manifest has `ai_disclosure: true`, and the posting checklist in [AI disclosure](#ai-disclosure-photorealistic-ai-humans) is planned for each platform.

### 10–11. Scheduling and posting
- `python -m brfarms schedule --days 1` writes `data/schedule/posting_sheet_<date>.csv/json` using the slots in `config/channels.yaml`. TikTok rows require 60s or more.
- By default nothing is published. `--publish-due <sheet> --publish` uploads due YouTube rows through the YouTube Data API (OAuth via `client_secrets.json`) and sets `containsSyntheticMedia` when `ai_label` is true. TikTok and Instagram rows are marked `due_manual`.
- Turn on the AI label on every platform for every episode (photorealistic AI humans). The posting sheet lists `ai_disclosure` and `ai_disclosure_action` per row; see [AI disclosure](#ai-disclosure-photorealistic-ai-humans).

### 12. Analytics and feedback (weekly)
- Export CSVs from TikTok Studio, YouTube Studio and Meta Business Suite into `data/analytics/inbox/`.
- `python -m brfarms analytics` normalizes the columns, scores each episode (completion, engagement, shares, follows, reach), and writes per-series `do_more` / `do_less` lists by formula, hook type and platform.
- Those weights feed `ideas` and the script prompt's "performance notes".

## AI disclosure (photorealistic AI humans)

Since Dec 29, 2026 the casts are photorealistic AI-generated humans, so every episode counts as realistic AI content and **must be disclosed on all three platforms**. Scripts, storyboards, render manifests and posting sheets carry `"ai_disclosure": true`; each posting-sheet row also has an `ai_disclosure_action` telling the poster what to switch on. Requirements checked Dec 29, 2026:

| Platform | What to do | Why | Source |
|----------|-----------|-----|--------|
| TikTok | Turn on the AI-generated content setting when posting. The post then shows "creator labeled as AI-generated". | TikTok says it will "require creators to label AI-generated or significantly edited content that shows realistic-looking scenes or people", and "Unlabeled content may be removed, restricted, or labeled by our team". Its support page says "We also require creators to label all AI-generated content that contains realistic images, audio, and video". TikTok notes the setting "won't affect the distribution of your video as long as it doesn't violate our Community Guidelines". | [TikTok Community Guidelines: Edited Media and AIGC](https://www.tiktok.com/community-guidelines/en/integrity-authenticity), [TikTok Support: AI-generated content](https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content) |
| YouTube Shorts | In YouTube Studio, under Attributes, set "AI use" to Yes. This is YouTube's altered or synthetic content disclosure. | "We require creators to disclose AI-generated or altered content that seems realistic", including content that "Generates a realistic scene that didn't actually occur". For photorealistic content "a label in the video player may also appear". "Disclosing AI content alone won't limit a video's audience or impact its eligibility to earn money." Creators who consistently don't disclose "may be subject to manual application of a label, or penalties from YouTube, including removal of content or suspension from the YouTube Partner Program." The API upload sets `containsSyntheticMedia` when the row's `ai_disclosure` is true. | [YouTube Help: Disclosing use of GenAI content](https://support.google.com/youtube/answer/14328491?hl=en) |
| Instagram Reels | Turn on the AI label (the "AI info" disclosure) on every Reel, and label the account as an "AI-generated profile". | Meta "require[s] people to disclose when they post organic content containing a photorealistic image or video, or realistic-sounding audio, that was digitally created or materially edited using AI", and "Disclosure is required for accounts that regularly feature an AI-generated person." Since Dec 2, 2026, undisclosed realistic AI content, and in some cases the profile, is ineligible for recommendations until labelled. "Instagram does not penalise content on the basis of an AI label." | [Meta Transparency Center: Transparency for AI-Generated Media](https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media), [Instagram for Creators, Dec 2, 2026](https://creators.instagram.com/blog/evolving-our-approach-to-labeling-ai-generated-content) |

Meta's Transparency Center page (updated Dec 2, 2026) calls the visible label "AI content"; Meta's newsroom still refers to the "AI info" label introduced in 2024. Either way, use the disclosure tool on the post.

Checklist before every post:
- [ ] TikTok: AI-generated content setting on.
- [ ] YouTube Shorts: "AI use" = Yes (automatic for API uploads with `ai_disclosure: true`; confirm in Studio).
- [ ] Instagram: AI label on the Reel, and the account's "AI-generated profile" label is on.
- [ ] No character resembles a real person or celebrity; regenerate any face that does.
- [ ] Captions and descriptions don't claim the people or events are real.

## Daily rhythm (America/New_York)
| Time | What |
|------|------|
| 08:00 | Trend digest plus Reddit story-inspiration scan |
| 09:00 | Idea and script batch (next day's episodes, mostly Reddit-inspired) plus storyboards |
| 10:00–14:00 | Assets, TTS, renders |
| 15:00 | QA and schedule tomorrow's posting sheet |
| Slots | Post per `config/channels.yaml` |
| Monday 10:00 | Weekly performance report and weight update |

Suggested bot routines are in [ROUTINES.md](ROUTINES.md).
