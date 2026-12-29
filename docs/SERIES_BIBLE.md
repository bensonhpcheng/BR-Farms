# Series Bible: Original Recurring Character Series

Three original casts of hybrid food, object and animal characters, each in a fixed sitcom-style setting. Machine-readable versions live in [`config/series.json`](../config/series.json), which the script generator reads.

## Shared rules for every series
- **Consistent look:** one character sheet per cast member (front, side, expressions), reused as the reference image for every generation. Same colours, props and outfits every episode.
- **Consistent voice:** one fixed TTS voice per character (`config/voices.example.json`).
- **Distinct storylines:** recurring cast and setting, but each episode has a new situation and outcome. YouTube allows "a series following a set of characters across episodes" when "each video has a distinct storyline", and disallows characters "put in the same situation over and over again with the same outcome" ([policy](https://support.google.com/youtube/answer/1311392?hl=en)).
- **Original IP:** no copyrighted characters, no real people, no copied scripts.
- **Structure:** hook in the first 2s, 1.5–2.5s shots, 60–80s total, ending on a button, a cliffhanger ("Part 2?") or a loop.
- **Tone:** advertiser-friendly comedy. Skip the betrayal and cheating melodrama common in fruit-drama clones.

## Why serial character formats
Slice analysed 568 AI fruit dramas made on its platform (updated Nov 28, 2026). It found that 28% were numbered episodes of a series and 19% ended on a cliffhanger, and that creators "write a cast list, a betrayal and a twist, and they number the episodes" ([Slice research](https://slice.video/research/ai-fruit-drama-trend)). Italian brainrot peaked and then declined, but still works as "a shared vocabulary" of named characters ([Brainrot Sounds analysis](https://brainrotsounds.theapptor.com/blog/is-italian-brainrot-over/)). Our series use the recurring-cast and serial mechanics with original characters and workplace or mystery comedy instead of the crowded cheating-fruit template.

---

## 1. The Breakroom (`breakroom`)
**Logline:** Four hybrid coworkers share one office breakroom, one microwave, and zero chill. Every episode is a workplace dispute that spirals.
**Setting:** Fluorescent office breakroom: humming fridge, passive-aggressive sticky notes, a microwave with a "DO NOT" sign, a window onto a cubicle farm.
**Look:** Glossy 3D cartoon, saturated colours, big expressive eyes.

| Character | Look | Role | Voice | Catchphrase |
|-----------|------|------|-------|-------------|
| Broccolini Buffray | Broccoli floret head, tiny reading glasses, cardigan, lanyard | Office manager enforcing breakroom rules nobody agreed to | Brisk, nasal, mid pitch | "Per breakroom policy..." |
| Mugshot | Ceramic coffee mug with a raccoon face, spoon tail | Chaos agent who "borrows" everyone's lunch | Gravelly, fast, mischievous | "Finders keepers, sippers weepers." |
| Sir Toasterton | Chrome toaster in a tiny suit; toast slices pop up as eyebrows | Dramatic senior employee who narrates like a soap opera | Deep, theatrical British | "This is... unprecedented." |
| Nanabyte | Banana with a laptop sticker and headset | Intern who knows everything and waits for the twist | Soft, deadpan, young | "I have the receipts." |

**Episode formulas**
- `missing_lunch`: labelled lunch vanishes → accusations → fake evidence → Nanabyte reveals footage → culprit twist and catchphrase button.
- `microwave_war`: fish reheated → new rule posted → Mugshot breaks it → breakroom tribunal → rule backfires on Broccolini.
- `performance_review`: reviews announced → bragging → Sir Toasterton dramatizes → scores swapped → intern wins, cliffhanger.

---

## 2. Spin Cycle City (`laundromat`)
**Logline:** A 24-hour laundromat run by sock, lint and detergent hybrids, where every lost sock has a story and the night shift gets weird.
**Setting:** Neon-lit laundromat at night: spinning machines, a lost-and-found bin that is basically a portal, a claw machine, rain on the window.
**Look:** Soft 3D cartoon with neon rim light. Spinning drums give constant background motion, which suits the split-screen bottom half too.

| Character | Look | Role | Voice | Catchphrase |
|-----------|------|------|-------|-------------|
| Sudsy | Soap-bubble creature with a detergent-bottle hat | Cheerful owner hiding the laundromat's secrets | Bubbly, high, sing-song | "Fresh start, fresh spin!" |
| Lint Larry | Lint ball with googly eyes and a dryer-sheet cape | Conspiracy theorist living in the dryer vent | Whispery, paranoid | "The vent knows." |
| Socktopus | Octopus made of mismatched socks | Lost-and-found detective | Cool, slow, noir | "Every sock has a pair. Eventually." |
| Quarterzilla | Giant coin with tiny legs and a crown | Demands payment for everything, secretly lonely | Booming, dramatic | "Insert. Coin. NOW." |

**Episode formulas**
- `lost_sock_case`: missing sock → Socktopus investigates → vent theory → claw-machine red herring → pair reunited.
- `night_shift`: Sudsy leaves → machines act strange → Quarterzilla demands coins → chaos → reveal and cliffhanger.
- `mystery_item`: strange item in a washer → claims → bidding war in quarters → absurd reveal → punchline.

---

## 3. Bodega After Dark (`bodega`)
**Logline:** A corner-store crew of snack and appliance hybrids handles bizarre late-night customers, rival shops, and the eternal question of who ate the inventory.
**Setting:** Cramped city bodega at night: buzzing deli case, lottery tickets, cat-shaped security camera, rain and streetlights outside.
**Look:** Bold 3D cartoon, warm interior against cool street light, quick whip pans.

| Character | Look | Role | Voice | Catchphrase |
|-----------|------|------|-------|-------------|
| Deli Donut | Glazed donut with a deli apron and tiny mustache | Protective owner, terrible at math | Warm, tired | "That's gonna cost extra." |
| Chill-E | Mini fridge with frosty eyebrows and wheels | Keeps drinks cold and gossip colder | Cool, slow, deadpan | "Stay frosty." |
| Pretzel Pretzella | Pretzel in a dramatic pose, hoop earrings | Drama-queen stock clerk | Sassy, fast | "I'm twisted, not stupid." |
| Scanner Sam | Barcode scanner with one glowing eye and little legs | Knows the price of everything, including secrets | Robotic, beep-accented | "Beep. Price check on that lie." |

**Episode formulas**
- `weird_customer`: strange 2 AM customer → bizarre request → crew argues → escalation → customer is a regular in disguise.
- `rival_shop`: new shop across the street → sales drop → revenge promo → plan goes wrong → rivals team up, cliffhanger.
- `inventory_mystery`: missing snacks → audit → alibis → security-footage twist → culprit reveal.

---

## Episode template (all series)
| Time | Beat |
|------|------|
| 0–2s | Hook: mid-conflict visual plus on-screen hook text (≤ 8 words) |
| 2–15s | Setup: who wants what, what's at stake |
| 15–40s | Escalation: 2–3 reversals, reaction shots, a catchphrase |
| 40–55s | Twist or reveal |
| 55–65s+ | Button, cliffhanger, or loop back to the opening line |

Rotate formulas and vary outcomes. Track which formula and hook type win per series through `data/analytics/idea_weights.json`.

---

## Reddit transformation rules (inspiration only)

Top posts on story subreddits (AmItheAsshole, AITAH, MaliciousCompliance, pettyrevenge, ProRevenge, EntitledPeople, BestofRedditorUpdates, tifu, antiwork) show which conflicts real audiences care about. We use them as **story inspiration**, never as scripts. Reading a post aloud over gameplay is the crowded template format, copying the writer's text is a copyright problem, and it is the reused content YouTube demonetizes.

1. **Abstract the conflict.** Reduce each post to one generic sentence, for example "Someone passes off another person's work as their own and gets praised for it."
2. **Remap it to our cast.** Move the conflict into one of our three settings with our characters, for example: Mugshot presents Broccolini Buffray's snack-rotation chart as their own idea, until Nanabyte produces the original sticky note.
3. **Change everything specific.** New names, setting, objects, details and a new twist or ending. Never reuse the post's wording, usernames, names, places, jobs or other identifying details.
4. **Skip unsafe posts.** No abuse, minors, self-harm, sexual content, violence, tragedy or anything else that is not advertiser-friendly. The scan's safety keyword filter drops these automatically; still check by eye.
5. **Keep the source URL only as an inspiration note** (`inspiration_url` in the script metadata). Never show it on screen or quote the post in captions.
6. **Make it ours.** Use the series' catchphrases, running gags and props, and keep each episode's storyline distinct from recent episodes.
7. **Mix it up.** At least 2 of every 3 daily episodes can be Reddit-inspired; keep some formula-based originals so the series does not depend on one source.

The scan writes picks to `data/trends/reddit_<YYYY-MM-DD>.json`; `python -m brfarms script --from-reddit <file> --pick N` turns a pick into a script.
