#!/usr/bin/env python3
"""GPU tts input: FINAL animatic lines with the v6 cast (voice_casts.json "v6"): Uncle design 1, Grandma design 3, Narrator design 1 of make_voice_redesign_input.DES,
Boy unchanged (v5 design 3, only the two Nanxiang lines re-rolled with the respelling). 3 variants per line; pick with animatic/pick_takes.py.
    python3 make_voices_v6_final_input.py -> inputs/voices-v6-final"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EM = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(EM, "animatic"))
import voice_samples_lib as L, make_voice_redesign_input as R, make_animatic_voices_input as A
from lines import LINES
CAST = json.load(open(os.path.join(EM, "voice_casts.json")))["v6"]
voices = {"boy": {"qwen_voice": L.QWEN_DESIGNS["boy"][2], "exaggeration_scale": 1.0}}
for who in ("uncle", "grandma", "narrator"):
    voices[who] = {"qwen_voice": R.DES[who][CAST[who]["qwen3_design"] - 1], "exaggeration_scale": 1.0}
lines = []
for ep, ls in LINES.items():
    for c, who, kind, text, o in ls:
        if who == "boy" and c != "C02":
            continue
        if who == "narrator":
            q = (L.QWEN_STYLE["excited"] if o.get("gain", 0) >= 3 else "Confident, pleasant movie-trailer announcer, clear and dramatic but moving along, with a hint of mock-solemn humor.")
        else:
            q = A.style(who, kind, text, o)
        q += R.EXTRA.get(who, "") + R.BR
        lines.append({"id": f"{ep}__{c}", "who": who, "text": o.get("tts", text), "clip": c, "style": "neutral", "qwen": q})
out = os.path.join(HERE, "inputs", "voices-v6-final"); os.makedirs(out, exist_ok=True)
json.dump({"defaults": {"backend": "qwen3", "seed": 41, "variants": 3}, "voices": voices, "lines": lines}, open(os.path.join(out, "tts.json"), "w"), indent=1, ensure_ascii=False)
print(len(lines), "lines x 3 ->", out)
