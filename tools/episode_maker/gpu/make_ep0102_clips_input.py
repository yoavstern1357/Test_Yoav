#!/usr/bin/env python3
"""GPU clips input for Episodes 1 and 2 (v5): first+last-frame image-to-video (ltx98d) for every AI clip, portrait first.
Clip length = animatic shot length (out/animatic-v5/<ep>.timeline.json) + 0.3 s handle, at least 2.0 s (TRIM rows: at least the TRIM end + 0.3).
Generated at 12 fps (on twos) with Real-ESRGAN and NO RIFE (RIFE bug, motion-tech.md): the clips come back at 12 fps; the edit duplicates frames to 24.
    python3 make_ep0102_clips_input.py <name> <frames_root> [--only e1_C01,...] [--steps N]
frames_root has ep01/ and ep02/ with <id>.png and <id>_end.png (the approved stills)."""
import argparse, json, os, re, shutil, subprocess, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); EM = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(EM))
sys.path.insert(0, os.path.join(EM, "paper"))
import lint_shotlist as LS
NAME = {"boy": "the Boy", "uncle": "the Uncle", "grandma": "Grandma"}
STYLE = "soft watercolor anime, delicate gentle line art, warm muted palette, consistent character design, smooth fluid animation"
NEG = ("realistic, photorealistic, 3D render, photo, style change, deformed hands, extra limbs, extra fingers, extra people, duplicate person, text, watermark, subtitles, logo, "
       "blurry, low quality, distorted face, changing clothes, morphing, flickering, scene cut, camera shake, camera movement, zoom, static image, frozen")
BAD = [re.compile(p, re.I) for p in LS.FORBIDDEN + LS.RISKY]


def who(c):
    names = [n for n in c["names"] if n in NAME]
    if not names:
        return "No people in the picture." if not c["partial"] else "No faces; only the hands or objects described are visible."
    return f"Exactly {'one person' if len(names) == 1 else 'two people'}: " + " and ".join(NAME[n] for n in names) + ". No other people."


def mouth(c):
    if c["mouth"] == "lipsync":
        return "His or her mouth moves, talking naturally."
    return "Mouth gently closed, not talking." if [n for n in c["names"] if n in NAME] else ""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("frames"); ap.add_argument("--only", default=""); ap.add_argument("--steps", type=int)
    ap.add_argument("--orient", default="portrait"); ap.add_argument("--seedadd", type=int, default=0)
    a = ap.parse_args(); only = [x for x in a.only.split(",") if x]
    out = os.path.join(HERE, "inputs", a.name); os.makedirs(os.path.join(out, "images"), exist_ok=True)
    clips, seed, problems = [], 9000, []
    for ep, e in (("e1", "01"), ("e2", "02")):
        js = f"/tmp/clips_ep{e}.json"
        subprocess.run([sys.executable, os.path.join(EM, "paper", "lint_shotlist.py"), os.path.join(REPO, "scripts", f"episode-{e}-v5.md"), "--json", js], capture_output=True)
        tl = {o["id"]: o for o in json.load(open(os.path.join(EM, "out", "animatic-v5", f"ep{e}.timeline.json")))}
        for c in json.load(open(js))["clips"]:
            cid = f"{ep}_{c['id']}"
            if c["method"] != "AI" or (only and cid not in only):
                continue
            seed += 5
            slot = tl[c["id"]]["dur"]
            need = slot + 0.3
            if c.get("trim"):
                need = max(need, float(c["trim"][1]) + 0.3)
            seconds = round(min(5.0, max(2.0, need)), 2)
            talk = c["mouth"] in ("overlay", "lipsync")
            action = c["action"].strip()
            prompt = f"Static camera, fixed framing. {who(c)} {action} {mouth(c)}".replace("  ", " ").strip()
            for rx in BAD:
                if rx.search(prompt):
                    problems.append((cid, rx.pattern, prompt[:80]))
            item = {"id": cid, "prompt": prompt, "seconds": seconds, "seed": seed + a.seedadd, "variants": 1, "motion": c["motion"], "negative": NEG, "start": {}, "end": {}}
            if talk:
                item["width"], item["height"] = 576, 1024; item["upscale"] = [720, 1280]
            for key, base in (("start", cid.split("_")[1]), ("end", cid.split("_")[1] + "_end")):
                p = os.path.join(a.frames, "ep" + e, base + ".png")
                if not os.path.exists(p):
                    if key == "end":
                        item.pop("end"); continue         # START-only clip (e.g. e1_C20)
                    sys.exit(f"missing still {p}")
                Image.open(p).convert("RGB").save(os.path.join(out, "images", f"{cid}{'' if key == 'start' else '_end'}.jpg"), quality=92)
                item[key]["portrait"] = f"images/{cid}{'' if key == 'start' else '_end'}.jpg"
            clips.append(item)
    if problems:
        print("PROMPT LINT PROBLEMS:"); [print(" ", p) for p in problems]; sys.exit(1)
    job = {"defaults": {"backend": "ltx98d", "width": 480, "height": 832, "fps": 12, "gen_fps": 12, "fit": "cover", "upscale": [720, 1280], "crf": 14,
                        "post": {"esrgan": True}, "orientations": a.orient.split(","), "style": STYLE}, "clips": clips}
    if a.steps:
        job["defaults"]["steps"] = a.steps
    json.dump(job, open(os.path.join(out, "clips.json"), "w"), indent=1)
    print(len(clips), "clips, total", round(sum(c["seconds"] for c in clips), 1), "s ->", out)


if __name__ == "__main__":
    main()
