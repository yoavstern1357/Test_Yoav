#!/usr/bin/env python3
"""Merge the approved stills into out/stills-v5/final/ep0N/: originals + picks from re-roll passes (START and END together).
    python3 merge_stills.py   (edit PICKS after each pass)"""
import os, shutil
R = "out/stills-v5"
REMOVE_END = {"ep01": ["C20"]}
PICKS = {"fix1": {"ep01": ["C05", "C10", "C14", "C17"], "ep02": ["C01", "C04", "C07", "C17", "C23"]},
         "fix2": {}}
if os.path.exists("out/stills-v5/fix2_picks.txt"):                       # lines "ep01 C01"
    for l in open("out/stills-v5/fix2_picks.txt"):
        if l.strip():
            e, c = l.split(); PICKS["fix2"].setdefault(e, []).append(c)
for ep in ("ep01", "ep02"):
    d = f"{R}/final/{ep}"; shutil.rmtree(d, ignore_errors=True); shutil.copytree(f"{R}/{ep}", d)
    for p, eps in PICKS.items():
        for c in eps.get(ep, []):
            for suf in ("", "_end"):
                src = f"{R}/{p}/{ep}/{c}{suf}.png" if p == "fix1" else f"{R}/{p}/{ep}/{c}{suf}.png"
                if os.path.exists(src):
                    shutil.copy(src, f"{d}/{c}{suf}.png")
    for c in REMOVE_END.get(ep, []):          # clips that run from the START keyframe only (the END keeps hallucinating a person)
        f = f"{d}/{c}_end.png"
        if os.path.exists(f):
            os.remove(f)
    print(ep, len(os.listdir(d)), "stills")
