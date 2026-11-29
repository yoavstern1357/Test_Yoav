#!/usr/bin/env python3
"""Mix each generated music bed under the Qwen3 dialogue of both episodes (ducked 13 dB, -14 LUFS) -> out/music-cues-v5/<style>_<ep>.mp3 (each < 10 MB)."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import render as R
S = R.S
EM = os.path.dirname(HERE)
AUD = os.path.join(EM, "out", "gpu-results", "music-cues-v5-001", "dumpling_out", "audio")
OUTD = os.path.join(EM, "out", "music-cues-v5"); os.makedirs(OUTD, exist_ok=True)
STY = {"A_guzheng120": "bed_a_guzheng120__s502", "B_pipa120": "bed_b_pipa120__s502", "C_kalimba90": "bed_c_kalimba90__s502", "D_dizi90": "bed_d_dizi90__s502"}
for ep in ("ep01", "ep02"):
    sh = S.parse_script(S.SCRIPTS[ep]); lay, total = S.layout(ep, sh)
    sil = []
    for i, o in enumerate(lay):
        v = o["voicej"]
        if ep == "ep01" and o["id"] == "C11":
            e = o["t0"] + o["line_at"] + v["dur"]; sil.append((e + 0.02, e + 0.38))
        if ep == "ep02" and o["id"] == "C11":
            e = o["t0"] + o["line_at"] + v["dur"]; sil.append((e + 0.1, lay[i + 1]["t0"] + 0.3))
    for st, fn in STY.items():
        os.environ["MUSIC_FILE"] = os.path.join(AUD, fn + ".flac")
        if ep == "ep02":
            os.environ["MUSIC_CUE"] = os.path.join(AUD, "emotional_dad90__s501.flac")
        wav = os.path.join(OUTD, f"tmp_{st}_{ep}.wav"); w14 = wav.replace("tmp_", "")[:-4] + "_14.wav"
        R.audio(ep, lay, total, wav, sil); R.loudnorm(wav, w14)
        mp3 = os.path.join(OUTD, f"{st}_{ep}.mp3")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", w14, "-codec:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
        os.remove(wav); os.remove(w14); print(mp3, round(os.path.getsize(mp3) / 1e6, 2), "MB", flush=True)
