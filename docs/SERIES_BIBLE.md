# Series Bible: Original Recurring Character Series

Three original casts of **photorealistic AI-generated human characters** with human names, each in a fixed sitcom-style setting. Machine-readable versions live in [`config/series.json`](../config/series.json), which the script generator reads.

**Cast decision (Dec 29, 2026):** Benson chose photorealistic AI humans over stylized 3D-animated people. The three sets, the rotation, and every character's role, personality, comedic function, relationships, voice and catchphrase stay the same; only the species/object identity became a human. Because the cast is photorealistic, **every episode needs AI disclosure on TikTok, YouTube and Instagram** (see [WORKFLOW.md](WORKFLOW.md#ai-disclosure-photorealistic-ai-humans)).

## Shared rules for every series
- **Consistent look:** one character reference sheet per cast member (front, three-quarter, profile), saved as `assets/characters/<slug>_sheet.png` and reused as the reference image for every generation. Same face, hair, wardrobe, props and signature colour every episode. Sheet prompts are below.
- **Consistent voice:** one fixed TTS voice per character (`config/voices.example.json`).
- **Fictional people only:** every character is invented. Prompts say "no resemblance to any real person or celebrity"; if a generated face looks like a known person, regenerate it. Never depict real people.
- **Thumbnail readability:** each character has a distinct silhouette, hair shape and signature colour so the cast is readable at thumbnail size.
- **Distinct storylines:** recurring cast and setting, but each episode has a new situation and outcome. YouTube allows "a series following a set of characters across episodes" when "each video has a distinct storyline", and disallows characters "put in the same situation over and over again with the same outcome" ([policy](https://support.google.com/youtube/answer/1311392?hl=en)).
- **Original IP:** no copyrighted characters, no real people, no copied scripts.
- **Structure:** hook in the first 2s, 1.5–2.5s shots, 60–80s total, ending on a button, a cliffhanger ("Part 2?") or a loop.
- **Tone:** advertiser-friendly comedy. Skip the betrayal and cheating melodrama common in fruit-drama clones.
- **AI disclosure:** scripts, storyboards, manifests and posting sheets carry `ai_disclosure: true`.

## Why serial character formats
Slice analysed 568 AI fruit dramas made on its platform (updated Nov 28, 2026). It found that 28% were numbered episodes of a series and 19% ended on a cliffhanger, and that creators "write a cast list, a betrayal and a twist, and they number the episodes" ([Slice research](https://slice.video/research/ai-fruit-drama-trend)). Italian brainrot peaked and then declined, but still works as "a shared vocabulary" of named characters ([Brainrot Sounds analysis](https://brainrotsounds.theapptor.com/blog/is-italian-brainrot-over/)). Our series use the recurring-cast and serial mechanics with original characters and workplace or mystery comedy instead of the crowded cheating-fruit template. A photorealistic human cast also sets the shows apart from the cartoon and fruit-drama look, while the fixed faces, sets and catchphrases keep them recognisable as a series.

---

## Renamed from (Dec 29, 2026)

| Series | Renamed from | New name | Role (unchanged) |
|--------|--------------|----------|------------------|
| The Breakroom | Broccolini Buffray | Brooke Linwood | Office manager who enforces breakroom rules nobody agreed to |
| The Breakroom | Mugshot | Marco 'Mug' Rossi | Chaos agent who 'borrows' everyone's lunch |
| The Breakroom | Sir Toasterton | Sir Reginald 'Toast' Harrington | Dramatic senior employee, narrates everything like a soap opera |
| The Breakroom | Nanabyte | Nina 'Nano' Bautista | Intern who knows everything and says nothing until the twist |
| Spin Cycle City | Sudsy | Sadie 'Suds' Kapoor | Owner, relentlessly cheerful, hides the laundromat's secrets |
| Spin Cycle City | Lint Larry | Larry 'Lint' Novak | Conspiracy theorist who lives in the dryer vent |
| Spin Cycle City | Socktopus | Omar 'Socks' Haddad | Lost-and-found detective |
| Spin Cycle City | Quarterzilla | Quincy 'Quarter' Biggs | Demands payment for everything, secretly lonely |
| Bodega After Dark | Deli Donut | Donnie 'Deli' Marone | Owner, protective of the store, terrible at math |
| Bodega After Dark | Chill-E | Eli 'Chill' Park | Keeps drinks cold and gossip colder |
| Bodega After Dark | Pretzel Pretzella | Priscilla 'Pretzel' Perez | Drama queen stock clerk |
| Bodega After Dark | Scanner Sam | Sam 'Scanner' Reyes | Knows the price of everything, including secrets |
| Spin Cycle City (guest) | Pom-Pom Percy | Percy 'Pom-Pom' Bell | One-off guest customer (recurring-guest candidate): entitled regular who demands free washes until his sweater 'un-shrinks' |

---

## 1. The Breakroom (`breakroom`)
**Logline:** Four coworkers share one office breakroom, one microwave, and zero chill. Every episode is a workplace dispute that spirals.
**Setting:** Fluorescent office breakroom: humming fridge, passive-aggressive sticky notes, a microwave with a "DO NOT" sign, a window onto a cubicle farm.
**Look:** Photorealistic cinematic live-action, cool fluorescent overhead light with soft daylight from the cubicle-farm window, muted office palette with each character's signature colour.

| Character | Photorealistic look | Role | Voice | Catchphrase |
|-----------|---------------------|------|-------|-------------|
| Brooke Linwood | East Asian woman, late 30s, slim, sleek black chin-length bob, thin tortoiseshell reading glasses, sage-green cardigan over a white blouse, grey lanyard, clipboard with colour-coded sticky notes; signature colour sage green | Office manager who enforces breakroom rules nobody agreed to | brisk, nasal, mid pitch | "Per breakroom policy..." |
| Marco 'Mug' Rossi | Mediterranean man, late 20s, stocky, messy dark-brown curls, olive skin, stubble, mischievous half-smile, coffee-brown oversized hoodie, always holding a chipped brown ceramic coffee mug; signature colour coffee brown | Chaos agent who 'borrows' everyone's lunch | gravelly, fast, mischievous | "Finders keepers, sippers weepers." |
| Sir Reginald 'Toast' Harrington | white British man, mid 50s, tall and lean, silver hair swept back, trimmed silver moustache, theatrical eyebrows, charcoal three-piece suit with a gold pocket square, gold fountain pen; signature colours gold and charcoal | Dramatic senior employee, narrates everything like a soap opera | deep, theatrical British | "This is... unprecedented." |
| Nina 'Nano' Bautista | Filipina woman, early 20s, petite, long straight black hair in a low ponytail, warm tan skin, calm deadpan expression, butter-yellow hoodie, white over-ear headset around her neck, sticker-covered laptop; signature colour butter yellow | Intern who knows everything and says nothing until the twist | soft, deadpan, young | "I have the receipts." |

**Look specs (fixed)**

| Character | Age | Build | Face | Hair | Wardrobe | Signature prop | Signature colour | Reference sheet |
|-----------|-----|-------|------|------|----------|----------------|------------------|-----------------|
| Brooke Linwood | late 30s | slim, upright posture | light East Asian skin, oval face, neat arched brows, thin tortoiseshell reading glasses | sleek black chin-length bob with a side part | sage-green knit cardigan over a white collared blouse, grey lanyard with an office ID badge | clipboard with colour-coded sticky notes | sage green | `assets/characters/brooke_linwood_sheet.png` |
| Marco 'Mug' Rossi | late 20s | stocky, relaxed slouch | olive Mediterranean skin, round face, dark stubble, mischievous half-smile, heavy brows | messy dark-brown curls | coffee-brown oversized hoodie with the sleeves pushed up, dark jeans | chipped brown ceramic coffee mug he carries everywhere | coffee brown | `assets/characters/marco_mug_rossi_sheet.png` |
| Sir Reginald 'Toast' Harrington | mid 50s | tall and lean | fair British skin, long face, neatly trimmed silver moustache, theatrical raised eyebrows | silver hair swept back, immaculate | charcoal three-piece suit, crisp white shirt, gold silk pocket square, gold tie pin | gold fountain pen he gestures with | gold and charcoal | `assets/characters/sir_reginald_toast_harrington_sheet.png` |
| Nina 'Nano' Bautista | early 20s | petite | warm tan Filipino skin, round face, calm deadpan expression, small stud earrings | long straight black hair in a low ponytail | butter-yellow hoodie, white over-ear headset around her neck | sticker-covered laptop | butter yellow | `assets/characters/nina_nano_bautista_sheet.png` |

**Episode formulas**
- `missing_lunch`: labelled lunch vanishes → accusations → fake evidence → Nina reveals footage → culprit twist and catchphrase button.
- `microwave_war`: fish reheated → new rule posted → Marco breaks it → breakroom tribunal → rule backfires on Brooke.
- `performance_review`: reviews announced → bragging → Reginald dramatizes → scores swapped → intern wins, cliffhanger.

---

## 2. Spin Cycle City (`laundromat`)
**Logline:** A 24-hour laundromat and its night crew, where every lost sock has a story and the night shift gets weird.
**Setting:** Neon-lit laundromat at night: spinning machines, a lost-and-found bin that is basically a portal, a claw machine, rain on the window.
**Look:** Photorealistic cinematic live-action with night-time neon rim light in pink and cyan. Spinning drums give constant background motion, which suits the split-screen bottom half too.

| Character | Photorealistic look | Role | Voice | Catchphrase |
|-----------|---------------------|------|-------|-------------|
| Sadie 'Suds' Kapoor | South Asian woman, early 30s, curvy, long wavy black hair in a high ponytail with a mint scrunchie, medium-brown skin, bright wide smile, mint-green polo, sky-blue apron with a small bubble print, clear spray bottle of detergent; signature colour mint green | Owner, relentlessly cheerful, hides the laundromat's secrets | bubbly, high, sing-song | "Fresh start, fresh spin!" |
| Larry 'Lint' Novak | white man, early 40s, lanky and slightly hunched, messy ash-brown hair sticking up, pale skin, wary wide eyes, patchy stubble, lint-grey zip hoodie covered in fuzz, clutching a crumpled dryer sheet; signature colour lint grey | Conspiracy theorist who lives in the dryer vent | whispery, paranoid | "The vent knows." |
| Omar 'Socks' Haddad | Middle Eastern man, mid 30s, medium build, short black hair slicked back, olive skin, short dark beard, calm half-lidded stare, deep-plum trench coat over a black turtleneck, mismatched striped socks, manila case-file folder; signature colour deep plum | Lost-and-found detective | cool, slow, noir | "Every sock has a pair. Eventually." |
| Quincy 'Quarter' Biggs | Black man, late 50s, broad and imposing, shaved head, deep-brown skin, square jaw, thick grey eyebrows, mustard-gold bomber jacket over a black shirt, thick gold chain, roll of quarters; signature colour mustard gold | Demands payment for everything, secretly lonely | booming, dramatic | "Insert. Coin. NOW." |
| Percy 'Pom-Pom' Bell (guest) | white man, early 40s, short and round, fair freckled skin, sandy-blond hair under a cream knit beanie with a big fluffy pom-pom, pouty entitled frown, beige puffer jacket, tiny shrunken sweater; signature colour cream | One-off guest customer, entitled regular | whiny, entitled | — |

**Look specs (fixed)**

| Character | Age | Build | Face | Hair | Wardrobe | Signature prop | Signature colour | Reference sheet |
|-----------|-----|-------|------|------|----------|----------------|------------------|-----------------|
| Sadie 'Suds' Kapoor | early 30s | curvy, bouncy energy | medium-brown South Asian skin, heart-shaped face, bright wide smile, winged eyeliner | long wavy black hair in a high ponytail with a mint scrunchie | mint-green polo shirt, sky-blue apron with a small bubble print | clear spray bottle of detergent | mint green | `assets/characters/sadie_suds_kapoor_sheet.png` |
| Larry 'Lint' Novak | early 40s | lanky, slightly hunched | pale white skin, narrow face, wary wide eyes, patchy stubble | messy ash-brown hair sticking up | lint-grey zip hoodie covered in fuzz, dryer-sheet-pale scarf | crumpled dryer sheet he clutches | lint grey | `assets/characters/larry_lint_novak_sheet.png` |
| Omar 'Socks' Haddad | mid 30s | medium, relaxed | olive Middle Eastern skin, angular face, short dark beard, calm half-lidded noir stare | short black hair slicked back | deep-plum trench coat over a black turtleneck, deliberately mismatched striped socks | manila case-file folder | deep plum | `assets/characters/omar_socks_haddad_sheet.png` |
| Quincy 'Quarter' Biggs | late 50s | broad and imposing | deep-brown Black skin, square jaw, thick grey eyebrows, booming open-mouthed expressions | shaved head | mustard-gold bomber jacket over a black shirt, thick gold chain | roll of quarters he taps on the counter | mustard gold | `assets/characters/quincy_quarter_biggs_sheet.png` |
| Percy 'Pom-Pom' Bell | early 40s | short and round | fair freckled skin, round face, pouty entitled frown | sandy-blond hair under his hat | cream knit beanie with a big fluffy pom-pom, beige puffer jacket | tiny shrunken sweater | cream | `assets/characters/percy_pom_pom_bell_sheet.png` |

**Episode formulas**
- `lost_sock_case`: missing sock → Omar investigates → vent theory → claw-machine red herring → pair reunited.
- `night_shift`: Sadie leaves → machines act strange → Quincy demands coins → chaos → reveal and cliffhanger.
- `mystery_item`: strange item in a washer → claims → bidding war in quarters → absurd reveal → punchline.

---

## 3. Bodega After Dark (`bodega`)
**Logline:** A corner-store night crew handles bizarre late-night customers, rival shops, and the eternal question of who ate the inventory.
**Setting:** Cramped city bodega at night: buzzing deli case, lottery tickets, cat-shaped security camera, rain and streetlights outside.
**Look:** Photorealistic cinematic live-action, warm tungsten interior against cool blue street light and rain, quick whip pans.

| Character | Photorealistic look | Role | Voice | Catchphrase |
|-----------|---------------------|------|-------|-------------|
| Donnie 'Deli' Marone | Italian-American man, early 50s, heavyset, balding with short grey hair at the sides, tan skin, thick dark moustache, tired warm eyes, maroon T-shirt under a white deli apron, deli slicer knife; signature colour maroon | Owner, protective of the store, terrible at math | warm, tired, Brooklyn-ish | "That's gonna cost extra." |
| Eli 'Chill' Park | Korean man, late 20s, slim, platinum-blond undercut, light skin, sharp jawline, cool deadpan stare, ice-blue puffer vest over a black T-shirt, frosted can of soda; signature colour ice blue | Keeps drinks cold and gossip colder | cool, slow, deadpan | "Stay frosty." |
| Priscilla 'Pretzel' Perez | Afro-Latina woman, late 20s, athletic, big voluminous natural curls, deep-brown skin, high cheekbones, bold red lipstick, large gold hoop earrings, hot-pink bomber jacket over a black top, salted pretzel; signature colour hot pink | Drama queen stock clerk | sassy, fast | "I'm twisted, not stupid." |
| Sam 'Scanner' Reyes | Filipino man, early 30s, average build, short black hair with a neat side part, light-brown skin, black-rimmed glasses, flat unimpressed expression, red polo shirt with a name tag, handheld barcode scanner; signature colour red | Knows the price of everything, including secrets | robotic beep-accented | "Beep. Price check on that lie." |

**Look specs (fixed)**

| Character | Age | Build | Face | Hair | Wardrobe | Signature prop | Signature colour | Reference sheet |
|-----------|-----|-------|------|------|----------|----------------|------------------|-----------------|
| Donnie 'Deli' Marone | early 50s | heavyset | tan Italian-American skin, round face, thick dark moustache, tired warm eyes | balding, short grey hair at the sides | maroon T-shirt under a white deli apron with a pencil behind one ear | deli slicer knife | maroon | `assets/characters/donnie_deli_marone_sheet.png` |
| Eli 'Chill' Park | late 20s | slim | light Korean skin, sharp jawline, cool deadpan stare | platinum-blond undercut | ice-blue puffer vest over a black T-shirt | frosted can of soda | ice blue | `assets/characters/eli_chill_park_sheet.png` |
| Priscilla 'Pretzel' Perez | late 20s | athletic | deep-brown Afro-Latina skin, high cheekbones, bold red lipstick, dramatic eye rolls | big voluminous natural curls | hot-pink bomber jacket over a black top, large gold hoop earrings | salted pretzel she waves for emphasis | hot pink | `assets/characters/priscilla_pretzel_perez_sheet.png` |
| Sam 'Scanner' Reyes | early 30s | average | light-brown Filipino skin, rectangular face, black-rimmed glasses, flat unimpressed expression | short black hair with a neat side part | red polo shirt with a small name tag | handheld barcode scanner | red | `assets/characters/sam_scanner_reyes_sheet.png` |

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

## Character reference sheet prompts

Generate one sheet per character with Gemini Nano Banana before the first episode, check it against the look spec, and save it as `assets/characters/<slug>_sheet.png`. Attach the sheet as a reference image for every shot that shows that character. Keep the approved sheet; do not regenerate it between episodes unless the look spec changes. Every prompt describes a fictional person.

### The Breakroom

**Brooke Linwood** → `assets/characters/brooke_linwood_sheet.png`

> Photorealistic character reference sheet of Brooke Linwood, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged late 30s, slim, upright posture. Face: light East Asian skin, oval face, neat arched brows, thin tortoiseshell reading glasses. Hair: sleek black chin-length bob with a side part. Wardrobe: sage-green knit cardigan over a white collared blouse, grey lanyard with an office ID badge. Signature prop: clipboard with colour-coded sticky notes. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Marco 'Mug' Rossi** → `assets/characters/marco_mug_rossi_sheet.png`

> Photorealistic character reference sheet of Marco 'Mug' Rossi, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged late 20s, stocky, relaxed slouch. Face: olive Mediterranean skin, round face, dark stubble, mischievous half-smile, heavy brows. Hair: messy dark-brown curls. Wardrobe: coffee-brown oversized hoodie with the sleeves pushed up, dark jeans. Signature prop: chipped brown ceramic coffee mug he carries everywhere. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Sir Reginald 'Toast' Harrington** → `assets/characters/sir_reginald_toast_harrington_sheet.png`

> Photorealistic character reference sheet of Sir Reginald 'Toast' Harrington, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged mid 50s, tall and lean. Face: fair British skin, long face, neatly trimmed silver moustache, theatrical raised eyebrows. Hair: silver hair swept back, immaculate. Wardrobe: charcoal three-piece suit, crisp white shirt, gold silk pocket square, gold tie pin. Signature prop: gold fountain pen he gestures with. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Nina 'Nano' Bautista** → `assets/characters/nina_nano_bautista_sheet.png`

> Photorealistic character reference sheet of Nina 'Nano' Bautista, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged early 20s, petite. Face: warm tan Filipino skin, round face, calm deadpan expression, small stud earrings. Hair: long straight black hair in a low ponytail. Wardrobe: butter-yellow hoodie, white over-ear headset around her neck. Signature prop: sticker-covered laptop. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

### Spin Cycle City

**Sadie 'Suds' Kapoor** → `assets/characters/sadie_suds_kapoor_sheet.png`

> Photorealistic character reference sheet of Sadie 'Suds' Kapoor, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged early 30s, curvy, bouncy energy. Face: medium-brown South Asian skin, heart-shaped face, bright wide smile, winged eyeliner. Hair: long wavy black hair in a high ponytail with a mint scrunchie. Wardrobe: mint-green polo shirt, sky-blue apron with a small bubble print. Signature prop: clear spray bottle of detergent. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Larry 'Lint' Novak** → `assets/characters/larry_lint_novak_sheet.png`

> Photorealistic character reference sheet of Larry 'Lint' Novak, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged early 40s, lanky, slightly hunched. Face: pale white skin, narrow face, wary wide eyes, patchy stubble. Hair: messy ash-brown hair sticking up. Wardrobe: lint-grey zip hoodie covered in fuzz, dryer-sheet-pale scarf. Signature prop: crumpled dryer sheet he clutches. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Omar 'Socks' Haddad** → `assets/characters/omar_socks_haddad_sheet.png`

> Photorealistic character reference sheet of Omar 'Socks' Haddad, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged mid 30s, medium, relaxed. Face: olive Middle Eastern skin, angular face, short dark beard, calm half-lidded noir stare. Hair: short black hair slicked back. Wardrobe: deep-plum trench coat over a black turtleneck, deliberately mismatched striped socks. Signature prop: manila case-file folder. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Quincy 'Quarter' Biggs** → `assets/characters/quincy_quarter_biggs_sheet.png`

> Photorealistic character reference sheet of Quincy 'Quarter' Biggs, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged late 50s, broad and imposing. Face: deep-brown Black skin, square jaw, thick grey eyebrows, booming open-mouthed expressions. Hair: shaved head. Wardrobe: mustard-gold bomber jacket over a black shirt, thick gold chain. Signature prop: roll of quarters he taps on the counter. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Percy 'Pom-Pom' Bell** → `assets/characters/percy_pom_pom_bell_sheet.png`

> Photorealistic character reference sheet of Percy 'Pom-Pom' Bell, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged early 40s, short and round. Face: fair freckled skin, round face, pouty entitled frown. Hair: sandy-blond hair under his hat. Wardrobe: cream knit beanie with a big fluffy pom-pom, beige puffer jacket. Signature prop: tiny shrunken sweater. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

### Bodega After Dark

**Donnie 'Deli' Marone** → `assets/characters/donnie_deli_marone_sheet.png`

> Photorealistic character reference sheet of Donnie 'Deli' Marone, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged early 50s, heavyset. Face: tan Italian-American skin, round face, thick dark moustache, tired warm eyes. Hair: balding, short grey hair at the sides. Wardrobe: maroon T-shirt under a white deli apron with a pencil behind one ear. Signature prop: deli slicer knife. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Eli 'Chill' Park** → `assets/characters/eli_chill_park_sheet.png`

> Photorealistic character reference sheet of Eli 'Chill' Park, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged late 20s, slim. Face: light Korean skin, sharp jawline, cool deadpan stare. Hair: platinum-blond undercut. Wardrobe: ice-blue puffer vest over a black T-shirt. Signature prop: frosted can of soda. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Priscilla 'Pretzel' Perez** → `assets/characters/priscilla_pretzel_perez_sheet.png`

> Photorealistic character reference sheet of Priscilla 'Pretzel' Perez, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged late 20s, athletic. Face: deep-brown Afro-Latina skin, high cheekbones, bold red lipstick, dramatic eye rolls. Hair: big voluminous natural curls. Wardrobe: hot-pink bomber jacket over a black top, large gold hoop earrings. Signature prop: salted pretzel she waves for emphasis. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

**Sam 'Scanner' Reyes** → `assets/characters/sam_scanner_reyes_sheet.png`

> Photorealistic character reference sheet of Sam 'Scanner' Reyes, a fictional person who does not resemble any real person or celebrity. Three views of the same person side by side: front view, three-quarter view, and profile view, full body, identical face, hair and outfit in every view. Aged early 30s, average. Face: light-brown Filipino skin, rectangular face, black-rimmed glasses, flat unimpressed expression. Hair: short black hair with a neat side part. Wardrobe: red polo shirt with a small name tag. Signature prop: handheld barcode scanner. Plain neutral light-grey studio background, soft even studio lighting, natural skin texture, sharp focus, 50mm lens look. No text, labels, logos or watermarks.

---

## Reddit transformation rules (inspiration only)

Top posts on story subreddits (AmItheAsshole, AITAH, MaliciousCompliance, pettyrevenge, ProRevenge, EntitledPeople, BestofRedditorUpdates, tifu, antiwork) show which conflicts real audiences care about. We use them as **story inspiration**, never as scripts. Reading a post aloud over gameplay is the crowded template format, copying the writer's text is a copyright problem, and it is the reused content YouTube demonetizes.

1. **Abstract the conflict.** Reduce each post to one generic sentence, for example "Someone passes off another person's work as their own and gets praised for it."
2. **Remap it to our cast.** Move the conflict into one of our three settings with our characters, for example: Marco 'Mug' Rossi presents Brooke Linwood's snack-rotation chart as his own idea, until Nina 'Nano' Bautista produces the original sticky note.
3. **Change everything specific.** New names, setting, objects, details and a new twist or ending. Never reuse the post's wording, usernames, names, places, jobs or other identifying details.
4. **Skip unsafe posts.** No abuse, minors, self-harm, sexual content, violence, tragedy or anything else that is not advertiser-friendly. The scan's safety keyword filter drops these automatically; still check by eye.
5. **Keep the source URL only as an inspiration note** (`inspiration_url` in the script metadata). Never show it on screen or quote the post in captions.
6. **Make it ours.** Use the series' catchphrases, running gags and props, and keep each episode's storyline distinct from recent episodes.
7. **Mix it up.** At least 2 of every 3 daily episodes can be Reddit-inspired; keep some formula-based originals so the series does not depend on one source.

The scan writes picks to `data/trends/reddit_<YYYY-MM-DD>.json`; `python -m brfarms script --from-reddit <file> --pick N` turns a pick into a script.
