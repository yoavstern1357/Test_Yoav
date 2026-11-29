#!/usr/bin/env python3
"""Pick the best Qwen3 take per retaken line: low Whisper word error, no artefact words, short, stable. Copies it to out/animatic-v5/gpu-voices/<ep>__<clip>.wav."""
import os, sys, glob, json, shutil
import numpy as np, soundfile as sf, librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voices as V
from lines import LINES
EM = V.EM; GV = os.path.join(V.OUT, "gpu-voices")
RUN = os.environ.get("RETAKE_RUN", "animatic-voices-v5b-001"); V6 = RUN.startswith("voices-v6")        # v6: new cast, the old v5-001 takes are not candidates
RT = os.path.join(EM, "out", "gpu-results", RUN, "dumpling_out", "qwen3", "audio")
orig = os.path.join(V.OUT, "gpu-voices-001"); os.makedirs(orig, exist_ok=True)
rec = V.mkrec(); text = {f"{ep}__{c}": (t, o) for ep, ls in LINES.items() for c, w, k, t, o in ls}
report = {}
for lid in sorted({os.path.basename(f).split("__v")[0].replace(".wav", "") for f in glob.glob(RT + "/*.wav")}):
    cands = [(f"v5b:{os.path.basename(f)[:-4]}", f) for f in sorted(glob.glob(f"{RT}/{lid}.wav") + glob.glob(f"{RT}/{lid}__v*.wav"))]
    f001 = os.path.join(orig, lid + ".wav")
    if not V6 and not os.path.exists(f001):
        shutil.copy(os.path.join(GV, lid + ".wav"), f001)
    if not V6:
        cands.append(("v5-001", f001))
    t, o = text[lid]; best = None; rows = []
    for name, f in cands:
        w, sr = sf.read(f, dtype="float32"); w = w.mean(1) if w.ndim > 1 else w
        w = V.trim(librosa.resample(w, orig_sr=sr, target_sr=V.SR) if sr != V.SR else w)
        hyp = V.asr(rec, w); e = V.wer(t, hyp); d = len(w) / V.SR; _, _, jt = V.pitch_stats(w)
        bad = any(x in hyp.lower() for x in ("laugh", "(", "["))
        score = 3 * e + 0.25 * d + 0.1 * max(0, jt - 3) + (5 if bad else 0)
        rows.append((name, round(d, 2), round(e, 2), round(jt, 1), bad, round(score, 2)))
        if best is None or score < best[0]:
            best = (score, name, f)
    shutil.copy(best[2], os.path.join(GV, lid + ".wav"))
    report[lid] = dict(picked=best[1], rows=rows)
    print(lid, "->", best[1], [(r[0], r[1], r[2]) for r in rows], flush=True)
json.dump(report, open(os.path.join(V.OUT, "take_picks_v6.json" if V6 else "take_picks.json"), "w"), indent=1)
