#!/usr/bin/env python3
"""GPU tts input: creator voice feedback 2026-11-29 (Uncle higher + clownish, Grandma fragile + elderly, Narrator American).
Candidates: 4 Qwen3 VoiceDesign prompts each for Uncle, Grandma, Narrator; each says the 4 sample lines + 3 real script lines.
Also re-rolls the problem lines with TTS-only respellings (captions and scripts keep the real spelling).
    python3 make_voice_redesign_input.py  -> inputs/voice-redesign-v6
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EM = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import voice_samples_lib as L
AM = " American English accent."
DES = {
 "uncle": [
  "A big, warm, jolly man in his forties with a light, bright, playful baritone-tenor, a lovable buffoon, very expressive and clownish, lots of comic range, a chuckle never far away, not deep, no growl, never a squeak." + AM,
  "A large, cheerful, goofy man, mid-pitched and bouncy, like a friendly cartoon dad, boisterous and silly, breathless with delight, easily flustered, warm and charming, not deep." + AM,
  "A big-hearted, hungry man with a lively, slightly nasal comic voice, dramatic and theatrical in a funny way, swoons over food, melts into pleading, a bit higher than a typical baritone." + AM,
  "A plump, merry middle-aged man, light and rounded tenor voice, bursts into hearty laughter, clowns around, expressive and playful, very warm, kind and a little vain." + AM,
 ],
 "grandma": [
  "A very old, frail grandmother in her eighties, a thin, soft, slightly trembling voice, warm and gentle, clear diction, quietly teasing with a smile in her voice, never comic." + AM,
  "An elderly woman, fragile and delicate, a light airy voice with a gentle quiver, kind and wise, dry little humour, speaks slowly and clearly." + AM,
  "A genuinely old village grandmother, a bit breathy and thin, a soft tremble on long words, tender but sharp-witted, unhurried, precise pronunciation." + AM,
  "An aged woman, light, reedy and slightly cracked voice, warm and patient, teasing kindly, a small wobble in the tone, very clear." + AM,
 ],
 "narrator": [
  "A pleasant, warm male storyteller in his thirties or forties, a smooth friendly mid-range voice, clear and charming, like a favourite audiobook narrator, can swell into a grand announcement." + AM,
  "A warm, friendly American voice-over man, natural and engaging, clear enunciation, light humour, a gentle smile in the voice, rising to a bold trailer voice when told." + AM,
  "A smooth, rich, kind-sounding male narrator, relaxed and charming, storytelling warmth, American radio host quality, can go epic and playful on cue." + AM,
  "A bright, pleasant, mid-low American male narrator with a twinkle, charming and trustworthy, a family-film storyteller, big when the legend begins." + AM,
 ],
}
STY = L.QWEN_STYLE
BR = " Brisk natural pace, tight comic timing, no long pauses, no laughing sounds, no breathing noises."
REAL = {
 "uncle": [("r1", "...There was soup inside. Hot!", "tiny"), ("r2", "I've been patient for nine seconds.", "neutral"), ("r3", "Eighteen folds? I'll... perish.", "laugh")],
 "grandma": [("r1", "Everyone asks. We make it solid.", "neutral"), ("r2", "A man sat there once. Same hat.", "tender"), ("r3", "Then perish quietly.", "neutral")],
 "narrator": [("r1", "Defeated... by one dumpling.", "solemn"), ("r2", "The stall... of destiny!", "excited"), ("r3", "In eighteen seventy-one, a shop made its bun tiny. Jelly inside!", "solemn")],
}
EXTRA = {"uncle": " Funny and light, a clown with a big heart.", "grandma": " Fragile and elderly, thin and tender.", "narrator": " Warm, pleasant and clear."}
voices, lines = {}, []
for who in ("uncle", "grandma", "narrator"):
    for k, d in enumerate(DES[who]):
        key = f"{who}{k + 1}"; voices[key] = {"qwen_voice": d, "exaggeration_scale": 1.0}
        for lid, text, sk in [(a, b, c) for a, b, c, _ in L.LINES[who]] + REAL[who]:
            lines.append({"id": f"{key}__{lid}", "who": key, "text": text, "clip": lid, "style": "neutral", "qwen": STY[sk] + EXTRA[who] + BR})
# narrator problem line: three spellings of "stall" for each narrator design (TTS only)
for k in range(4):
    key = f"narrator{k + 1}"
    for tag, t in (("s1", "The stawl... of destiny!"), ("s2", "The market stall... of destiny!")):
        lines.append({"id": f"{key}__{tag}", "who": key, "text": t, "clip": tag, "style": "neutral", "qwen": STY["excited"] + EXTRA["narrator"] + BR})
# Boy stays: re-roll the name lines with TTS-only respellings
boy = L.QWEN_DESIGNS["boy"][2]; voices["boy"] = {"qwen_voice": boy, "exaggeration_scale": 1.0}
for tag, sp in (("a", "Nahn-shee-ahng"), ("b", "Nan-shyahng"), ("c", "Nahn-she-yang")):
    lines.append({"id": f"boy__ep01C02{tag}", "who": "boy", "text": f"Welcome to {sp}, soup dumpling town!", "clip": "C02" + tag, "style": "neutral", "qwen": STY["host"] + BR})
    lines.append({"id": f"boy__ep02C02{tag}", "who": "boy", "text": f"Welcome to {sp}. He's... stuck.", "clip": "C02" + tag, "style": "neutral", "qwen": STY["neutral"] + BR})
out = os.path.join(HERE, "inputs", "voice-redesign-v6"); os.makedirs(out, exist_ok=True)
json.dump({"defaults": {"backend": "qwen3", "seed": 31, "variants": 1}, "voices": voices, "lines": lines}, open(os.path.join(out, "tts.json"), "w"), indent=1, ensure_ascii=False)
print(len(lines), "lines ->", out)
