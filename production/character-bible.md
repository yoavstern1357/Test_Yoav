# Character Bible: The Dumpling Boy

> **v6 UPDATE (2026-11-28): the current canon is the block below. The sections after it ("LEGACY v1") are the first look (age 10, white kimonos, "For science!", picture-book style) and are kept for history only. Do not paste the legacy prompts into new generations.**
> Full design package (lock lists, prompt cores, 12 expressions each, size chart, model-sheet plan): `production/v4/character-redesign-plan.md`. Creator decisions: `production/v4/PRODUCTION-BIBLE.md` ("v5 DECISIONS"). Structure and cast: `production/v4/series-structure-plan.md` (v6).

## CURRENT CANON (v6)
**Look:** refined soft-watercolor anime, our own look (not Ghibli, no studio imitation): gentle clean line art, soft painterly shading, warm muted palette, the orange sash as the family accent. No kimonos, nothing karate-like. Palette: leaf yellow `#ECC66A` · cream `#FFFAF0` · orange `#D9480F` · peach `#FFE3B8` · brown `#3B2A1A`.

**The Boy ("Bo"), age 7. Direction A = POLISH the existing design** (same look, drift removed, locked features): small, round soft face, big dark eyes, short black hair, Vietnamese conical leaf hat with an orange chin ribbon (the ribbon is never missing), faded indigo tunic with side buttons, light hemp trousers rolled to the shin, orange cloth sash, straw sandals (never closed shoes). Dad's journal travels with him. Warm, curious, deadpan humor; eyes-closed smile only for Dad moments.
```
a small 7-year-old boy, 4.75 heads tall, round face, big dark eyes, short black hair, conical leaf hat with an orange chin ribbon, faded indigo tunic with side buttons, light hemp trousers rolled to the shin, orange cloth sash, straw sandals
```

**The Uncle ("Uncle Fong"): variant B (creator, 2026-11-28).** Big, fat, comically ridiculous but sometimes wise; the jokes are on his behavior, never his weight. **Fully bald** round head, thin long black mustache with **curled tips**, thick brows, **earth-brown linen mandarin-collar jacket** (3 knot buttons), **wide orange sash**, **white towel on his left shoulder**, charcoal trousers, straw sandals, never a hat. Catchphrase before every bite: **"For dumpling research!"**
```
the Uncle: a very large, fat, round man, 5.25 heads tall, egg-shaped body with a big round belly, completely bald shiny round head with one small highlight, thick expressive black eyebrows, a thin long black mustache with tips curling upward past his cheeks, small kind dark eyes, round rosy cheeks and a double chin, a loose earth-brown linen work jacket with a mandarin collar and three cloth knot buttons, sleeves pushed to the elbows, a wide orange cloth sash tied in front with two long tails, wide charcoal trousers, straw sandals, a white towel over his left shoulder, long wooden chopsticks tucked in the sash
```

**Grandma, the old dumpling master** (exactly as in `character-redesign-plan.md` 3.3 B): tiny, sturdy, square block; white-grey hair in a tall round bun with two crossed wooden pins; calm half-closed crescent eyes; deep jade-green high-collar jacket, sleeves tied with an orange cord; long cream apron with an orange sash; dark trousers; black cloth shoes; short thin rolling pin in the sash. Her eyes opening is an event.
```
Grandma, the old dumpling master: a tiny, sturdy elderly woman, 4.25 heads tall, square solid body with a low wide stance, white-grey hair pulled back into a tall round bun pierced by two crossed plain wooden pins, calm half-closed crescent eyes with smile lines, small straight brows, a deep jade-green cotton jacket with a high collar, sleeves tied back with an orange cord, a long plain cream apron to mid-shin with an orange apron sash, dark trousers, black cloth shoes, flour on her hands and forearms, a short thin wooden rolling pin tucked in her apron sash
```

**Dad (memory only, unchanged):** a soft sepia silhouette of a tall slim man from behind, wearing the same conical leaf hat, warm golden light, no visible face, ever. Story status: Dad **vanished** and left his dumpling book (never said blunt; one gentle beat at Huế). Ending line of every episode: **"Dad was right..."**

**Recurring cast (see the v6 plan, 3.4-3.5):** the Narrator (epic voice), the Camel (silent), the rival host **"Pepper"** and her producer **"Auntie Clip"** (working names, arrive in Ep 6, design pending), local masters per country ("Dad's Leaf Hat friends"). Reference images for stills: see `production/v4/ep01-stills-ids.txt` and the model-sheet package (the Canva IDs below belong to the legacy look).

## FROZEN REFERENCE SHEETS AND STILL-PROMPT BLOCKS (v5 sheets, approved by delegation 2026-11-29)
Approved references: `tools/episode_maker/specs/refs/{boy,uncle,grandma}_{front,q34,side,back,full,bust}.png` (1024 px, from run `charsheets-v5-s2-001`, Stage-1 picks boy_full__v2, uncle_full__v2, grandma_full__v1) and `lineup_boy_uncle_land.png` (scale: the Uncle is about 1.5x the Boy's height, Grandma about 1.3x). Review boards: `tools/episode_maker/out/charsheets-v5/final_{boy,uncle,grandma,lineups}.png`, stage-2 sheets in `out/charsheets-v5/stage2-sheets/`. Known limits: the 12 "expression" images came out full-body (use the bust refs and the prompt for faces); the Uncle jacket keeps coming out khaki from the model, so the Uncle refs are recolored to earth-brown `#7A5230` by `tools/episode_maker/recolor_uncle.py` (apply it to any generated Uncle image before using it as a reference); Grandma's jacket renders as a mid jade green (the checker still says SAGE?, accepted by eye). Every still prompt states the head count and uses ONLY the refs of the characters that are visible.
Frozen prompt blocks (paste after the head count, in this order):
- BOY: `the Boy: a small 7-year-old boy, about 4.5 heads tall, round soft face with full cheeks, big dark-brown oval eyes, short black hair, a pale-straw conical leaf hat tied with a wide orange cloth chin ribbon always visible under the chin with two ribbon tails hanging to the chest, faded indigo cotton tunic with a diagonal side opening and two knot buttons, orange cloth sash knotted at the left hip, light hemp trousers rolled to mid-shin, flat brown straw sandals on bare feet`
- UNCLE: `the Uncle: a very large, fat, round man with a big belly and chubby rosy cheeks, completely bald shiny round head (no hat, no cap, no hair), thick black eyebrows, small kind dark eyes, a thin long black mustache with curled-up tips, a rich earth-brown (#7A5230) linen work jacket with a mandarin collar and three knot buttons, sleeves to the elbows, wide orange cloth sash tied in front with two long tails, white towel over his left shoulder, wide charcoal trousers, brown straw sandals`
- GRANDMA: `Grandma, the old dumpling master: a sturdy short elderly woman, white-grey hair in a tall round bun with two crossed plain wooden pins, calm half-closed crescent eyes with smile lines, a deep jade-green cotton jacket with a high collar, sleeves tied back with an orange cord, long cream apron with an orange sash, dark trousers, black cloth shoes, a little flour on her hands, a short rolling pin in the apron sash`
- Negative per character: Boy "second person, adult, shoes, missing chin ribbon, white clothes, kimono"; Uncle "khaki jacket, olive jacket, hat, cap, headband, hair, beard, thick bushy mustache, kimono, karate uniform"; Grandma "glasses, earrings, headscarf, pale green or sage jacket, kimono".

---

# LEGACY v1 (superseded by v6; kept for history)

Use the same descriptions **word for word** every time you generate an image, so the
characters look the same in every episode. Save the best result for each character
and reuse it as a reference image ("image-to-image" / "character reference") in later generations.

## Global style (LEGACY, do not use; paste at the start of every prompt)
The look is made for young kids (soft, round, colorful); the content is for everyone. See `series-format.md`.
```
Soft, gentle children's picture-book animation style, 2D cartoon, very round friendly shapes,
big expressive eyes, soft dark-brown outlines, bright cheerful pastel colors, soft warm lighting,
cozy and safe mood, simple clean backgrounds, vertical 9:16 frame
```
Palette: hat-leaf yellow `#ECC66A` · dumpling cream `#FFFAF0` · warm orange `#D9480F` · peach `#FFE3B8` · outline brown `#3B2A1A`

## The Boy ("Bo")
```
A cheerful 10-year-old East Asian boy, round face, big curious dark eyes, short messy black hair,
wearing a traditional Vietnamese conical leaf hat (non la, pointed cone shape like a rice farmer's hat)
tied with a thin orange chin ribbon, a simple white kimono-style wrap robe with an orange cloth belt,
loose white pants, brown sandals, a small canvas shoulder bag with a pair of wooden chopsticks sticking out
```
Personality: calm, curious, poetic. Smiles with his eyes closed when he remembers Dad.

**Signature look:** the pointed conical hat with the orange chin ribbon, plus the white kimono with the orange belt. Keep exactly these in every image.

## The Uncle ("Uncle Fong")
```
A big, round, jolly middle-aged East Asian man, bald head with a thin black mustache,
rosy cheeks, wearing a large simple white kimono-style wrap robe with a wide orange cloth belt around
his big belly, a few small sauce stains, loose white pants and wooden sandals, always holding chopsticks, no hat
```
Personality: loud, warm, impatient, always hungry. Catchphrase before every bite: **"For science!"**

## Dad (memory only)
```
Soft sepia-toned silhouette of a tall slim man from behind, wearing the same Vietnamese conical leaf hat,
standing in warm golden light, gentle dreamy blur, no visible face
```
Never show his face. His voice-over is calm and warm.

## Example full prompt (Episode 1, opening shot)
```
2D cartoon, soft rounded shapes, thick dark-brown outlines, warm pastel colors, cozy food-illustration
style, vertical 9:16 frame. Inside a tiny steamy dumpling shop in Shanghai, a bamboo steamer basket
opening with clouds of steam. Through the steam: a big, round, jolly middle-aged East Asian man,
bald head with a thin black mustache, rosy cheeks, white kimono-style robe with an orange belt,
eyes huge with excitement.
```

## Canva reference images (reuse these for every episode)
Canva folder: https://www.canva.com/folder/FAHbz3qqLyU
| Character | Canva media ID | Link |
|---|---|---|
| The Boy (Bo) | `MAHbzwNGxJo` | https://www.canva.com/M/MAHbzwNGxJo |
| The Uncle (Uncle Fong) | `MAHbzx4PTVI` | https://www.canva.com/M/MAHbzx4PTVI |

Pass these as reference images when generating new scenes, and start the prompt with
"Use the boy and the man from the reference images exactly…" to keep them consistent.
