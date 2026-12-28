# Recommended Grok Bot Routines

All times are America/New_York. Cron is standard 5-field. These are proposals only; none have been created.

## 1. Daily trend digest
- **Schedule:** 08:00 daily, `0 8 * * *`
- **Prompt:**
> You are the BR-Farms trend scout. In the local clone of bensonhpcheng/BR-Farms (branch upgrade/2026-workflow or main after merge), run `python -m brfarms trends`. Also check public sources for current AI brainrot and animated character-series short-form trends on TikTok, YouTube Shorts and Instagram Reels (for example https://www.veedio.co/trending/tiktok/ai-brainrot and https://www.veedio.co/trending/youtube-shorts/ai-brainrot). Write a short digest: the top 5 format or hook patterns seen, which of our series (The Breakroom, Spin Cycle City, Bodega After Dark) each pattern fits, and 3 episode ideas that use the pattern with our own characters. Never suggest reusing other creators' characters, footage or audio. Cite a URL for every trend claim and do not invent numbers. Save the digest to data/trends/digest_<YYYY-MM-DD>.md and report the summary.

## 2. Daily idea and script batch
- **Schedule:** 09:00 daily, `0 9 * * *`
- **Prompt:**
> You are the BR-Farms head writer. Read docs/SERIES_BIBLE.md and data/analytics/idea_weights.json if it exists, plus today's trend digest in data/trends/. Run `python -m brfarms ideas` to see the rotation and the next series. Benson decided on Dec 28, 2026 to launch all three series in rotation, so plan 3 episodes for tomorrow in rotation order (breakroom, laundromat, bodega) unless the weights strongly favour a change, and say so if you deviate. For each, run `python -m brfarms script --series <id> --formula <formula>` (add --offline only if no LLM key is configured). Review each script in data/scripts/: the hook must land in the first 2 seconds, total duration must be at least 60 seconds, shots must be 1.5–2.5 seconds, the storyline must differ from recent episodes of that series, and the content must be advertiser-friendly with no real people or copyrighted characters. Fix or regenerate any script that fails. Report the 3 episode IDs, titles, durations, and any warnings.

## 3. Daily production and schedule sheet
- **Schedule:** 15:00 daily, `0 15 * * *`
- **Prompt:**
> You are the BR-Farms production assistant. For each approved script from today's batch in data/scripts/ that has no render in data/final/, run `python -m brfarms tts --script <file>` and `python -m brfarms compose --script <file> --layout split`. Check each manifest in data/final/*.manifest.json for duration of at least 60 seconds and no warnings. Then run `python -m brfarms schedule --days 1` to build tomorrow's posting sheet. Do NOT publish or upload anything. Report the rendered files, durations, any QA problems, and the posting sheet path with its slots in America/New_York.

## 4. Weekly performance report and feedback loop
- **Schedule:** Mondays 10:00, `0 10 * * 1`
- **Prompt:**
> You are the BR-Farms analyst. Check data/analytics/inbox/ for new CSV exports from TikTok Studio, YouTube Studio and Meta Business Suite. If exports are missing, list exactly which ones are needed and stop. Otherwise run `python -m brfarms analytics`. Write a weekly report: top and bottom 5 episodes by score, best formula and hook type per series, best platform per series, posting slots that performed best, and progress toward TikTok Creator Rewards (10,000 followers and 100,000 views in 30 days) and YouTube Partner Program (1,000 subscribers and 10 million Shorts views in 90 days). Recommend what to make more of and less of next week, based only on the data. Save to data/analytics/weekly_<YYYY-MM-DD>.md and report the summary.

## 5. Weekly originality and policy check
- **Schedule:** Fridays 11:00, `0 11 * * 5`
- **Prompt:**
> You are the BR-Farms compliance reviewer. Review this week's scripts and manifests for originality risk: repeated storylines with the same outcome, templated episodes that feel interchangeable, any third-party footage, music or characters, and missing AI labels. Check the current YouTube channel monetization policies (https://support.google.com/youtube/answer/1311392), YouTube Shorts monetization policies (https://support.google.com/youtube/answer/10923658), TikTok Creator Rewards terms (https://www.tiktok.com/legal/page/global/creator-rewards-program-us/en) and Instagram originality guidance (https://creators.instagram.com/blog/rewarding-original-creators-on-instagram) for changes since last week. Report any policy changes with URLs and list episodes that need fixes. Do not post, delete or publish anything.
