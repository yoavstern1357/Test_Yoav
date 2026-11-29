#!/usr/bin/env python3
"""Mouth flaps on every `overlay` talk clip of Episodes 1 and 2 (Rhubarb cues + procedural sprites tracked on the face) -> out/clips-v5/mouth/e<N>_<id>.mp4.
    python3 make_mouths.py [e1_C02 ...]   (installed clips from out/clips-v5/inst; lines and offsets from the animatic)"""
import json, os, subprocess, sys
EM = os.path.dirname(os.path.abspath(__file__)); only = sys.argv[1:]
os.makedirs(f"{EM}/out/clips-v5/mouth", exist_ok=True)
for ep, e in (("e1", "01"), ("e2", "02")):
    cl = json.load(open(f"/tmp/clips_ep{e}.json"))["clips"]
    tl = {o["id"]: o for o in json.load(open(f"{EM}/out/animatic-v5/ep{e}.timeline.json"))}
    for c in cl:
        cid = f"{ep}_{c['id']}"
        if c["mouth"] != "overlay" or (only and cid not in only):
            continue
        v = json.load(open(f"{EM}/out/animatic-v5/voices/ep{e}/{c['id']}.json"))
        char = c["lines"][0]["who"]
        cmd = [sys.executable, f"{EM}/mouth_overlay.py", f"{EM}/out/clips-v5/inst/{cid}.mp4", "--wav", f"{EM}/out/animatic-v5/voices/ep{e}/{c['id']}.wav",
               "--text", v["text"], "--char", char, "--offset", str(tl[c["id"]]["line_at"]), "--on-twos", "--energy", "0.6", "--out", f"{EM}/out/clips-v5/mouth/{cid}.mp4"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(cid, char, "ok" if r.returncode == 0 else "FAIL " + r.stderr[-200:], (r.stdout.strip().splitlines() or [""])[-1][:110], flush=True)
