#!/usr/bin/env python3
"""GPU images input for Episodes 1 and 2 (v5 scripts): a START and an END keyframe for every AI clip (portrait first).
References = only the clean single-character refs (specs/refs) of the VISIBLE faces; the prompt states the head count; END = @START + "Same image. Change only: ...".
    python3 make_ep0102_stills_input.py [name] [--land] [--only e1_C01,e2_C03]     -> inputs/<name> (default ep0102-stills)
--land makes the landscape (16:9) versions instead of portrait."""
import json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EM = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(EM))
sys.path.insert(0, HERE)
import make_charsheets_v5_input as M

STYLE = ("Soft watercolor anime, refined TV anime frame in the same painted style as the references: gentle clean thin warm-brown line art, soft painterly "
         "shading, warm muted palette (leaf yellow, cream, orange, peach, brown), natural cinematic light, rich painted background. "
         "No text, no letters, no signs with writing, no logos.")
LOOK = {k: v for k, v in M.LOOK.items()}
LOOK["uncle"] = LOOK["uncle"].replace("rich EARTH-BROWN (#7A5230, chestnut brown, clearly NOT khaki, NOT olive, NOT tan)", "rich EARTH-BROWN (#7A5230, chestnut brown, NOT khaki)")
NAME = {"boy": "the Boy", "uncle": "the Uncle", "grandma": "Grandma"}
NEG = {"boy": "missing chin ribbon, shoes, white clothes, kimono", "uncle": "khaki jacket, olive jacket, hat, cap, headband, hair on the head, thick bushy mustache, kimono",
       "grandma": "glasses, earrings, headscarf, pale green jacket, sage green, kimono"}
BASE_NEG = "duplicate characters, extra people, third person, twin, text, letters, watermark, cropped face, deformed hands"
CLOSE = {"CU", "MCU", "ECU"}


def ref_for(c, shot):
    f = "bust" if shot in CLOSE else "q34"
    return {"path": f"refs/{c}_{f}.png", "role": f"{NAME[c]} exactly (face, costume, colors, proportions); only this one character"}


def comp(zone):
    z = zone.upper()
    if z.startswith("BOTTOM"):
        return " Composition: faces and action in the upper two thirds, the lowest third calm (counter, floor, background)."
    if z.startswith("TOP"):
        return " Composition: key action in the lower two thirds, the top third calm (wall, sky, background)."
    return ""


def who_line(c):
    names = [n for n in c["names"] if n in NAME]
    n = len(names)
    if n == 0 and not c["partial"]:
        return "No people in the picture."
    if n == 0:
        return "No faces and no full people: only a hand or an object is visible (see the description)."
    words = {1: "ONE person", 2: "exactly TWO people"}[n]
    return f"Exactly {words} in the picture: " + " and ".join(NAME[x] for x in names) + ". No other person, no duplicate, no reflection of a person."


XTRA = {   # re-roll hints per clip (second pass, targeted fixes)
    "e1_C04": " Grandma is a short elderly WOMAN with smooth soft cheeks and NO mustache and NO beard at all, white-grey hair in a bun with two crossed wooden pins, a deep jade-green jacket and cream apron, NO mustache, NOT bald; the Uncle is the big bald man with the mustache; two clearly different people.",
    "e1_C05": " Nobody else is in the picture, no person in the background.", "e1_C21": " Nobody else is in the picture, no third person anywhere: the background behind them is an empty street with only blurred lanterns, steam and stall shelves, no people at all.",
    "e2_C05": " Nobody else is in the picture, no second person and no shoulder or head at any edge of the frame; the Boy looks off to the side toward empty space.",
    "e1_C20": " Only the stool and its small carved line doodle: no person, no figure, no child, no character, no hat anywhere in the picture.",
    "e1_C12": " The Uncle's jacket is dark chocolate-brown, clearly darker than a khaki shirt.",
    "e1_C01": " The Uncle's jacket is dark chocolate-brown, clearly darker than a khaki shirt.",
    "e2_C13": " Soft watercolor painting of the book page, flat illustration style, not a photograph.",
    "e2_C12": " A flat sepia monochrome silhouette of a man seen from behind, wearing a conical leaf hat, warm golden dusk light, no face visible at all.",
}
UNCLE_DARK = "a DARK chocolate-brown (#5A3A22, coffee-brown, never green, never khaki, never olive, never tan) linen"


def main():
    args = sys.argv[1:]
    land = "--land" in args
    only = []; seed_add = 0; nvar = 1
    if "--seedadd" in args:
        seed_add = int(args[args.index("--seedadd") + 1]); args = [a for a in args if a not in ("--seedadd", str(seed_add))]
    if "--variants" in args:
        nvar = int(args[args.index("--variants") + 1]); args = [a for a in args if a not in ("--variants", str(nvar))]
    if "--only" in args:
        only = args[args.index("--only") + 1].split(","); args = [a for a in args if a not in ("--only", ",".join(only))]
    pos = [a for a in args if not a.startswith("--")]
    name = pos[0] if pos else ("ep0102-stills-land" if land else "ep0102-stills")
    out = os.path.join(HERE, "inputs", name); os.makedirs(os.path.join(out, "refs"), exist_ok=True)
    items, seed = [], 7000
    for ep, e in (("e1", "01"), ("e2", "02")):
        js = os.path.join("/tmp", f"stills_ep{e}.json")
        subprocess.run([sys.executable, os.path.join(EM, "paper", "lint_shotlist.py"), os.path.join(REPO, "scripts", f"episode-{e}-v5.md"), "--json", js], capture_output=True)
        for c in json.load(open(js))["clips"]:
            if c["method"] != "AI" or (only and f"{ep}_{c['id']}" not in only):
                continue
            cid = f"{ep}_{c['id']}"; seed += 7
            names = [n for n in c["names"] if n in NAME]
            refs = []
            for n in names:
                r = ref_for(n, c["shot"]); refs.append(r)
                shutil.copy(os.path.join(EM, "specs", "refs", os.path.basename(r["path"])), os.path.join(out, "refs", os.path.basename(r["path"])))
            cast = " ".join(f"{LOOK[n]}." for n in names)
            if only and "uncle" in names:
                cast = cast.replace("a rich EARTH-BROWN (#7A5230, chestnut brown, NOT khaki) linen work jacket", UNCLE_DARK.replace("a DARK", "a DARK", 1) + " work jacket")
            neg = ", ".join([BASE_NEG] + [NEG[n] for n in names])
            if "dad" in c["partial"]:
                neg += ", face"
            start = (f"{who_line(c)} {cast} Scene: {c['start_kf']}" + comp(c["caption"]) + " " + STYLE + (XTRA.get(cid, "") if only else "")).replace("  ", " ")
            it = dict(id=cid, seed=seed + seed_add, variants=nvar, refs=refs, prompt=start, negative=neg, orientations=["landscape" if land else "portrait"])
            if not refs:
                it["keep_characters"] = False
            items.append(it)
            endp = (f"The same image as image 1 (the START frame): same place, same framing, same people with exactly the same faces, hats, costumes and colors. {c['end_kf']} " + STYLE)
            items.append(dict(id=cid + "_end", seed=seed + seed_add, variants=nvar, orientations=it["orientations"], negative=neg, keep_characters=bool(refs),
                              refs=[{"path": "@" + cid + ("__v1" if nvar > 1 else ""), "role": "the START frame of the same shot: keep place, framing, people, costumes and style identical"}] + refs[:1], prompt=endp))
    job = {"defaults": {"backend": "klein", "width": 768, "height": 1344, "variants": 1, "ref_max": 704, "orientations": ["landscape" if land else "portrait"]}, "images": items}
    json.dump(job, open(os.path.join(out, "images.json"), "w"), indent=1, ensure_ascii=False)
    print(len(items), "images ->", out)


if __name__ == "__main__":
    main()
