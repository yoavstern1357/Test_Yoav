#!/usr/bin/env python3
"""Review pack + IMPROVEMENT BRIEF builder (CPU only, nothing is uploaded or sent anywhere).

Takes a finished cut of Episode 1 or 2 (the rendered mobile or master mp4) and builds a folder (and a zip) that the creator can
take to an external AI video site (video-to-video / editing / upscaling engines) together with a machine- and human-readable brief:

    python3 tools/episode_maker/review_pack.py 01                  # -> out/review-pack-ep01/ + out/review-pack-ep01.zip
    python3 tools/episode_maker/review_pack.py 02 --master         # stills from the 1080x1920 master instead of the mobile file
    python3 tools/episode_maker/review_pack.py 01 --use-suggestions   # treat the pre-filled "suggested_change" as the requested change
    python3 tools/episode_maker/review_pack.py 01 --validate       # only check improvements.json (enums, empty fields)

Output folder (out/review-pack-epNN/):
    stills/            C01_1start.jpg, C01_2mid.jpg, C01_3end.jpg ... 720 px wide, shot id + timestamp burned into a corner label
    sheets/            contact_01.jpg ... one per ~12 shots (start | mid | end per shot), each < 5 MB
    source_clips/      one mp4 per AI shot (the installed clip WITHOUT captions, mouth sprites or audio, crf 20): upload these to V2V sites
    refs/              the character reference images (specs/refs) used by the shots, jpg
    improvements.json  the IMPROVEMENT BRIEF (schema in production/v4/improvement-brief-format.md); fill in "change" / "priority" per shot
    improvements.md    the same brief as a table (phone friendly, or paste into a site's prompt box)
    prompts/           <shot>.txt, prompts.md, prompts.json: a ready-to-paste video-to-video prompt for every shot with a requested change
    README.txt         what is in the pack and how to use it
    ../review-pack-epNN.zip   everything above (stills at 640 px, jpg q80); source_clips go in the same zip when it stays < 25 MB,
                              otherwise into ../review-pack-epNN-clips.zip

Re-running keeps the creator's edits: keep / change / priority / engine_hint / reference_images / status / notes of improvements.json are merged back
(use --reset-brief to start from scratch). Prompts, the table and the zip are always rebuilt from the current improvements.json.

Sources of the pre-filled data: scripts/episode-NN-v5.md (shot list), production/v4/render-timeline-v5.json (final-cut timing; the live
out/animatic-v5/epNN.timeline.json wins when present), animatic/lines.py (final spoken lines), production/v4/known-defects-v5.json (weak spots
from HANDOFF / production log), out/clips-v5/qc.json (qc_clips verdicts). No personal data is read or written; nothing leaves this machine."""
import argparse, io, json, os, re, shutil, subprocess, sys, zipfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
SCHEMA = "dumpling-improvement-brief/1"
BUSINESS_EMAIL = "thedumplingboy.studio@gmail.com"

PRIORITIES = ["none", "P2", "P1", "P0"]          # none = leave as is; P2 nice to have; P1 should fix; P0 must fix
STATUSES = ["open", "requested", "sent", "returned", "imported", "accepted", "rejected"]
ENGINES = {
    "": "no preference (any video-to-video editor)",
    "runway_aleph": "Runway Aleph (video-to-video edit with a text prompt)",
    "luma_modify": "Luma Modify Video (restyle / edit an input video)",
    "kling_edit": "Kling video edit (edit an input video with a prompt and reference images)",
    "higgsfield": "Higgsfield (video edit / restyle tools)",
    "topaz": "Topaz Video (upscale / enhance only; no prompt)",
    "other": "another site (name it in notes)",
}
ENGINE_NOTES = {
    "runway_aleph": "Upload ONE shot clip (not the whole episode; edit models take short inputs). Short imperative prompt works best; attach 1-2 reference images if the site offers a reference slot. Check the clip length limit and the current terms on the site.",
    "luma_modify": "Upload ONE shot clip. If the site offers a strength / mode choice, pick the one that follows the source most closely (the least 'reimagine'). Free-plan output is usually non-commercial and may carry a watermark.",
    "kling_edit": "Upload ONE shot clip; add the reference images as 'elements' / reference slots if offered. Free-plan output is usually non-commercial and may carry a watermark.",
    "higgsfield": "Upload ONE shot clip; use the video edit / restyle tool with the lowest change strength that fixes the issue. Check the terms and the watermark before using the result.",
    "topaz": "No text prompt. Settings: enhance / upscale only; use an animation or clean-line model if offered, no frame interpolation (keep 24 fps), no stabilisation, no added grain, no sharpening halos; export H.264 mp4 without audio. Model and setting names change often: check the app.",
    "other": "Use the lowest 'change strength' the site offers and compare against the original before accepting.",
}
KEEP_DEFAULT = "composition, camera move, motion, timing, character identity, colors outside the change"
KEEP_CODE = "everything: this is a code-made card/scene; the lettering, layout and timing must not change"
NEGATIVE = ("text, letters, captions, subtitles, logos, watermark, extra people, extra faces, duplicate characters, hat on the Uncle, "
            "identity change, morphing, flicker, blur, 3D render look, photographic look, changed color palette")

GLOBAL_RULES = [
    "No text, letters, captions, logos or watermarks in the AI output (captions and titles are added by our own render).",
    "At most 2 faces on screen in any shot; never add or remove a character.",
    "No identity drift: every character stays exactly as in the reference images (see characters_locked).",
    "24 fps, same length as the input clip, same framing and camera move.",
    "Keep the audio untouched: the engine output is picture only; we strip any audio it returns and keep our own mix.",
    "Dad is only ever a sepia silhouette from behind, never a face.",
    "Kid-safe: no scary, violent or mocking changes; jokes stay on the Uncle only.",
]
CHARACTERS_LOCKED = {
    "uncle": "the Uncle: big, fully bald round head, thin long curled-tip black mustache, thick brows, earth-brown linen jacket with mandarin collar, wide orange sash, white towel on one shoulder, charcoal trousers, straw sandals, NEVER a hat",
    "boy": "the Boy (about 7): conical leaf hat with an orange chin ribbon, faded indigo village tunic, rolled hemp trousers, orange cloth sash, straw sandals",
    "grandma": "Grandma: white-grey bun with two crossed wooden pins, jade-green jacket, cream apron, orange sash, clearly an old woman (no mustache)",
    "dad": "Dad: only a sepia silhouette from behind, never a face",
}
PALETTE = {"leaf_yellow": "#ECC66A", "cream": "#FFFAF0", "orange": "#D9480F", "peach": "#FFE3B8", "brown": "#3B2A1A"}
TARGET_LOOK = "refined TV anime: natural proportions, cinematic light, rich painted backgrounds"
REF_NAMES = {"boy": "boy", "uncle": "uncle", "grandma": "grandma"}


# ----------------------------------------------------------------------------------------------------------- helpers
def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw)


def probe(path):
    r = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,duration:format=duration",
            "-of", "json", path], text=True)
    j = json.loads(r.stdout or "{}")
    s = (j.get("streams") or [{}])[0]
    n, d = (s.get("r_frame_rate") or "0/1").split("/")
    dur = float(s.get("duration") or j.get("format", {}).get("duration") or 0)
    return dict(w=int(s.get("width", 0)), h=int(s.get("height", 0)), fps=round(float(n) / float(d or 1), 3), duration=round(dur, 3))


def tfmt(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def short(s, n):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def md_cell(s):
    return re.sub(r"\s+", " ", str(s or "")).replace("|", "/").strip()


def norm_ep(e):
    d = re.sub(r"\D", "", e)
    if not d:
        sys.exit(f"bad episode id {e!r} (use 01 or 02)")
    return f"{int(d):02d}"


# ------------------------------------------------------------------------------------------------------ data sources
def parse_shotlist(ep):
    """Rows of the shot list tables of scripts/episode-NN-v5.md -> list of dicts keyed by the column names."""
    path = os.path.join(REPO, "scripts", f"episode-{ep}-v5.md")
    if not os.path.exists(path):
        sys.exit(f"shot list not found: {path}")
    rows, cols = [], None
    for line in open(path, encoding="utf-8").read().split("\n"):
        if line.startswith("| Clip |"):
            cols = [c.strip() for c in line.strip().strip("|").split(" | ")]
            continue
        m = re.match(r"^\| ([CK]\d\d) ", line)
        if m and cols:
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            if len(cells) == len(cols):
                rows.append(dict(zip(cols, cells)))
    if not rows:
        sys.exit(f"no shot rows parsed from {path}")
    return rows


def load_timeline(ep):
    live = os.path.join(OUT, "animatic-v5", f"ep{ep}.timeline.json")
    if os.path.exists(live):
        return {o["id"]: o for o in json.load(open(live))}, f"out/animatic-v5/ep{ep}.timeline.json"
    p = os.path.join(REPO, "production", "v4", "render-timeline-v5.json")
    return {o["id"]: o for o in json.load(open(p))["episodes"][f"ep{ep}"]["shots"]}, "production/v4/render-timeline-v5.json"


def load_lines(ep):
    """Final spoken lines (animatic/lines.py) -> {shot id: (speaker, kind, text)}."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("dumpling_lines", os.path.join(HERE, "animatic", "lines.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return {cid: (who, kind, text) for cid, who, kind, text, _ in mod.LINES[f"ep{ep}"]}
    except Exception as e:
        print("note: animatic/lines.py not usable, falling back to the shot-list VOICE column:", e, file=sys.stderr)
        return {}


def parse_voice(cell):
    m = re.match(r"^(\w+)\s*\((on|off|V\.O\.)\)\s*(?:\[(.*?)\])?\s*:\s*[“\"](.*)[”\"]\s*$", cell or "")
    if not m:
        return None
    return m.group(1).lower(), {"V.O.": "vo"}.get(m.group(2), m.group(2)), m.group(4)


def load_defects(ep):
    p = os.path.join(REPO, "production", "v4", "known-defects-v5.json")
    d = json.load(open(p, encoding="utf-8"))
    return d.get("global", []), d.get("shots", {}).get(f"ep{ep}", {}), set(d.get("qc_stale", []))


def load_qc(path):
    if not path or not os.path.exists(path):
        return {}
    try:
        return {r["id"]: r for r in json.load(open(path))["rows"]}
    except Exception as e:
        print("note: qc json unreadable:", e, file=sys.stderr)
        return {}


def faces_cell(cell):
    """'2: Boy, Uncle (+blurred: ...)' -> (2, ['boy','uncle'], ['grandma' hands...])."""
    m = re.match(r"^(\d+)\s*:?\s*(.*)$", cell or "")
    n = int(m.group(1)) if m else 0
    rest = m.group(2) if m else ""
    main = rest.split("(")[0]
    names = [x.strip().lower() for x in main.split(",") if x.strip().lower() in CHARACTERS_LOCKED]
    extra = [x.lower() for x in re.findall(r"\+(?:hands|back):\s*(\w+)", rest) if x.lower() in CHARACTERS_LOCKED]
    return n, names, extra


def refs_for(names, extra, shot_text):
    out = []
    for c in names + [x for x in extra if x not in names]:
        if c in REF_NAMES:
            out.append(f"refs/{c}_front.jpg")
            if re.search(r"\b(CU|MCU)\b", shot_text or "") and c in names:
                out.append(f"refs/{c}_bust.jpg")
    if "boy" in names and "uncle" in names:
        out.append("refs/lineup_boy_uncle_land.jpg")
    return out


# --------------------------------------------------------------------------------------------------------- the stills
def extract_frame(video, t, width):
    r = sh(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={width}:-2:flags=lanczos",
            "-f", "image2pipe", "-vcodec", "png", "-"])
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(f"ffmpeg failed at {t:.2f}s: {r.stderr[-200:]!r}")
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


def burn_label(img, text):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(max(13, img.width // 40))
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
    w, h = x1 - x0, y1 - y0
    d.rectangle((6, 6, 6 + w + 12, 6 + h + 10), fill=(20, 12, 6, 175))
    d.text((12, 10 - y0), text, font=f, fill=(255, 250, 240, 255))
    return img


def make_stills(video, ep, shots, outdir, width):
    os.makedirs(outdir, exist_ok=True)
    for s in shots:
        t0, t1 = s["t_start"], s["t_end"]
        pts = [("1start", "start", min(t1, t0 + 0.05)), ("2mid", "mid", (t0 + t1) / 2), ("3end", "end", max(t0, t1 - 0.09))]
        for key, name, t in pts:
            fn = f"{s['id']}_{key}.jpg"
            img = extract_frame(video, t, width)
            burn_label(img, f"EP{ep} {s['id']} {name} {t:.2f}s")
            img.save(os.path.join(outdir, fn), quality=88, optimize=True)
            s["stills"][name] = f"stills/{fn}"
    return shots


def make_sheets(shots, ep, stills_dir, sheets_dir, per=12, tw=200):
    os.makedirs(sheets_dir, exist_ok=True)
    for f in os.listdir(sheets_dir):
        if f.startswith("contact_") and f.endswith(".jpg"):
            os.remove(os.path.join(sheets_dir, f))
    nsheets = -(-len(shots) // per)
    per = -(-len(shots) // nsheets)          # balanced: 26 shots -> 3 sheets of 9, 24 -> 2 of 12
    th = int(tw * 16 / 9)
    cell_w, head, gap = 3 * tw + 4 * 4, 44, 14
    cols = 2
    out = []
    for k in range(0, len(shots), per):
        chunk = shots[k: k + per]
        rows = (len(chunk) + cols - 1) // cols
        W = cols * cell_w + (cols + 1) * gap
        H = rows * (th + head + gap) + gap
        sheet = Image.new("RGB", (W, H), (255, 250, 240))
        d = ImageDraw.Draw(sheet)
        f1, f2 = font(19), font(14)
        for i, s in enumerate(chunk):
            cx = gap + (i % cols) * (cell_w + gap)
            cy = gap + (i // cols) * (th + head + gap)
            flag = any(x["status"] == "defect" for x in s["known_defects"])
            d.rectangle((cx, cy, cx + cell_w, cy + head - 4), fill=(217, 72, 15) if flag else (59, 42, 26))
            d.text((cx + 8, cy + 3), f"{s['id']}  {tfmt(s['t_start'])}-{tfmt(s['t_end'])}" + ("   ! known defect" if flag else ""), font=f1, fill=(255, 250, 240))
            sub = (s["speaker"] + ": " + s["line"]) if s["line"] else short(s["action"], 70)
            d.text((cx + 8, cy + 26), short(sub, 62), font=f2, fill=(255, 227, 184))
            for j, name in enumerate(("start", "mid", "end")):
                im = Image.open(os.path.join(stills_dir, os.path.basename(s["stills"][name]))).resize((tw, th), Image.LANCZOS)
                sheet.paste(im, (cx + 4 + j * (tw + 4), cy + head))
        fn = f"contact_{k // per + 1:02d}.jpg"
        path = os.path.join(sheets_dir, fn)
        q = 88
        while True:
            sheet.save(path, quality=q, optimize=True)
            if os.path.getsize(path) < 5 * 1024 * 1024 or q <= 50:
                break
            q -= 8
        out.append(fn)
    return out


def make_refs(shots, outdir):
    os.makedirs(outdir, exist_ok=True)
    need = sorted({r for s in shots for r in s["reference_images"]})
    for r in need:
        name = os.path.basename(r)[:-4]
        src = os.path.join(HERE, "specs", "refs", name + ".png")
        if not os.path.exists(src):
            print("note: missing reference", src, file=sys.stderr)
            continue
        im = Image.open(src).convert("RGB")
        im.thumbnail((768, 768), Image.LANCZOS)
        im.save(os.path.join(outdir, name + ".jpg"), quality=88, optimize=True)
    return need


def make_source_clips(ep, shots, outdir):
    """Installed clip -> source_clips/eN_Cxx.mp4 (no audio, no metadata, crf 20). The version without mouth sprites is used on purpose."""
    os.makedirs(outdir, exist_ok=True)
    n = 0
    for s in shots:
        if s["kind"] != "AI":
            continue
        src = os.path.join(OUT, "clips-v5", "inst", f"e{int(ep)}_{s['id']}.mp4")
        if not os.path.exists(src):
            continue
        dst = os.path.join(outdir, os.path.basename(src))
        r = sh(["ffmpeg", "-v", "error", "-y", "-i", src, "-an", "-map_metadata", "-1", "-fflags", "+bitexact", "-c:v", "libx264", "-crf", "20",
                "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst])
        if r.returncode == 0:
            s["source_clip"] = f"source_clips/{os.path.basename(src)}"
            s["clip_duration"] = probe(dst)["duration"]
            n += 1
    return n


# ----------------------------------------------------------------------------------------------------------- the brief
def build_shots(ep, rows, timeline, lines, g_def, s_def, qc, stale, vid_dur):
    shots = []
    for r in rows:
        sid = r["Clip"]
        tl = timeline.get(sid)
        if not tl:
            print(f"note: no timing for {sid}, skipped", file=sys.stderr)
            continue
        t0, t1 = round(tl["t0"], 3), round(tl["t0"] + tl["dur"], 3)
        nfaces, names, extra = faces_cell(r.get("Faces", ""))
        who, kind_v, text = (lines.get(sid) or parse_voice(r.get("VOICE", "")) or ("", "", ""))
        kind = "AI" if r.get("Method", "").startswith(("AI", "HERO")) else "CODE"
        tm = re.search(r"TRIM (\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)", r.get("EDIT", ""))
        pace = re.search(r"PACE (fast|medium|calm)", r.get("EDIT", ""))
        defects = [dict(status=x["status"], text=x["text"], source=x.get("source", "")) for x in s_def.get(sid, [])]
        sug = next((x for x in s_def.get(sid, []) if x.get("suggest")), None)
        cid = f"e{int(ep)}_{sid}"
        q = qc.get(cid)
        qcd = None
        if q:
            qcd = dict(verdict=q.get("verdict"), flags=q.get("flags", []))
            if q.get("verdict") in ("FAIL", "WARN") and cid not in stale and q.get("flags"):
                dismissed = any(x["status"] in ("false_alarm", "resolved") for x in s_def.get(sid, []))
                if not dismissed:
                    defects.append(dict(status="qc_flag", text=f"qc_clips {q['verdict']}: {' '.join(q['flags'])} (automatic, needs a look)", source="qc_clips"))
        shots.append(dict(
            id=sid, kind=kind, t_start=t0, t_end=t1, duration=round(t1 - t0, 3),
            clip_duration=None, trim_window=[float(tm.group(1)), float(tm.group(2))] if tm else None, pace=pace.group(1) if pace else "",
            on_screen=r.get("START keyframe", ""), action=r.get("ACTION + facial beats", ""),
            characters=names, hands_or_back=extra, faces=nfaces, shot=r.get("Shot", ""),
            speaker=who, line_kind=kind_v, line=text, mouth=r.get("Mouth", ""),
            known_defects=defects, qc=qcd,
            keep=KEEP_DEFAULT if kind == "AI" else KEEP_CODE, change="", priority="none", engine_hint="",
            reference_images=refs_for(names, extra, r.get("Shot", "")) if kind == "AI" else [],
            status="open", notes="",
            suggested_change=sug["suggest"] if sug else "", suggested_priority=sug.get("priority", "P2") if sug else "",
            source_clip=None, stills={}))
    return shots


EDITABLE = ("keep", "change", "priority", "engine_hint", "reference_images", "status", "notes")


def merge_previous(shots, glob, prev):
    if not prev:
        return
    old = {s["id"]: s for s in prev.get("shots", [])}
    for s in shots:
        o = old.get(s["id"])
        if o:
            for k in EDITABLE:
                if k in o:
                    s[k] = o[k]
    for k in ("whole_episode_change", "whole_episode_engine_hint", "notes"):
        if k in prev.get("global", {}):
            glob[k] = prev["global"][k]


def build_global(ep, video, info, tl_src, g_def):
    return dict(
        episode=ep, series="The Dumpling Boy", source_video=os.path.basename(video), source_info=dict(width=info["w"], height=info["h"], fps=info["fps"], duration_s=info["duration"]),
        timing_source=tl_src, generated_by="tools/episode_maker/review_pack.py",
        target_look=TARGET_LOOK, palette=PALETTE, characters_locked=CHARACTERS_LOCKED, rules=GLOBAL_RULES,
        output_spec=dict(fps=24, resolution_clips="720x1280 (portrait 9:16)", audio="stripped; our own mix is kept untouched", text_in_output="none"),
        known_global_defects=[dict(status=x["status"], text=x["text"], source=x.get("source", "")) for x in g_def],
        whole_episode_change="", whole_episode_engine_hint="", notes="",
        priorities={"none": "leave as is", "P2": "nice to have", "P1": "should fix", "P0": "must fix"}, statuses=STATUSES,
        engines=ENGINES, reference_images_dir="tools/episode_maker/specs/refs")


def validate(brief):
    w = []
    for s in brief["shots"]:
        if s["priority"] not in PRIORITIES:
            w.append(f"{s['id']}: priority {s['priority']!r} not in {PRIORITIES}")
        if s["status"] not in STATUSES:
            w.append(f"{s['id']}: status {s['status']!r} not in {STATUSES}")
        if s["engine_hint"] not in ENGINES:
            w.append(f"{s['id']}: engine_hint {s['engine_hint']!r} not in {sorted(ENGINES)}")
        if s["change"].strip() and s["priority"] == "none":
            w.append(f"{s['id']}: has a requested change but priority is 'none' (treated as P2)")
        if s["priority"] != "none" and not s["change"].strip():
            w.append(f"{s['id']}: priority {s['priority']} but the change is empty")
        if s["status"] in ("sent", "returned", "imported", "accepted") and not s["change"].strip():
            w.append(f"{s['id']}: status {s['status']} with no requested change")
        if s["change"].strip() and s["kind"] == "CODE":
            w.append(f"{s['id']}: CODE shot - an engine will redraw code-made lettering; prefer fixing it in code")
    return w


def requested(brief, use_suggestions):
    """Shots that get a prompt: (shot, change text, priority)."""
    out = []
    for s in brief["shots"]:
        ch, pr = s["change"].strip(), s["priority"]
        if not ch and use_suggestions and s["suggested_change"]:
            ch, pr = s["suggested_change"], s["suggested_priority"] or "P2"
        if ch:
            out.append((s, ch, "P2" if pr == "none" else pr))
    return out


# --------------------------------------------------------------------------------------------------------- the writers
def defect_text(s, only_open=True):
    return [f"[{x['status']}] {x['text']}" for x in s["known_defects"] if x["status"] in ("defect", "accepted", "qc_flag")]


def write_md(brief, path, sheets):
    g = brief["global"]
    L = [f"# IMPROVEMENT BRIEF: The Dumpling Boy, Episode {g['episode']}", "",
         f"Source: `{g['source_video']}` ({g['source_info']['width']}x{g['source_info']['height']}, {g['source_info']['fps']} fps, {g['source_info']['duration_s']} s). Schema `{brief['schema']}`.",
         "Nothing here has been uploaded. Check the site's terms first, never upload personal information, and the creator approves every upload.", "",
         "## Global", f"- **Target look:** {g['target_look']}; palette " + ", ".join(f"{k} {v}" for k, v in g["palette"].items()) + ".",
         "- **Characters (locked):**"]
    L += [f"  - {v}" for v in g["characters_locked"].values()]
    L += ["- **Rules:**"] + [f"  - {r}" for r in g["rules"]]
    L += [f"- **Whole-episode request:** {g['whole_episode_change'] or '_(none; write e.g. \"upscale and clean, change nothing else\")_'}",
          f"- **Notes:** {g['notes'] or '-'}", ""]
    if g["known_global_defects"]:
        L += ["**Known global weak spots:**"] + [f"- {x['text']}" for x in g["known_global_defects"]] + [""]
    L += ["## How to fill it in",
          "Per shot: write the **Requested change** (plain words, one change per shot), set **Priority** (`P0` must, `P1` should, `P2` nice, `none` leave), "
          "optionally an **Engine** (" + ", ".join(k for k in ENGINES if k) + "). Leave the rest. Then send the file back; "
          "or paste the prompt from `prompts/` into the site. Statuses: " + " > ".join(STATUSES[:-1]) + " (or `rejected`).", ""]
    L += ["## Shots", "", "| Shot | Time (s) | On screen / line | Known issues | Keep | Requested change | Pri | Engine | Status |", "|---|---|---|---|---|---|---|---|---|"]
    for s in brief["shots"]:
        scr = short(s["action"], 90)
        if s["line"]:
            scr += f" **{s['speaker'].upper()}**: \"{s['line']}\""
        iss = "; ".join(short(x, 110) for x in defect_text(s)) or "-"
        L.append(f"| {s['id']} {s['kind']} | {s['t_start']:.1f}-{s['t_end']:.1f} | {md_cell(scr)} | {md_cell(iss)} | {md_cell(short(s['keep'], 60))} | "
                 f"{md_cell(s['change']) or '_____'} | {s['priority']} | {s['engine_hint'] or '-'} | {s['status']} |")
    sug = [s for s in brief["shots"] if s["suggested_change"]]
    if sug:
        L += ["", "## Suggested changes (pre-filled from the known defects; copy into Requested change to accept)", ""]
        L += [f"- **{s['id']}** ({s['suggested_priority']}): {s['suggested_change']}" for s in sug]
    L += ["", "## Contact sheets", ""] + [f"- `sheets/{x}`" for x in sheets] + [""]
    open(path, "w", encoding="utf-8").write("\n".join(L))


def prompt_for(brief, s, change):
    g = brief["global"]
    lock = [g["characters_locked"][c] for c in s["characters"] if c in g["characters_locked"]]
    lock += [g["characters_locked"][c] + " (partly visible)" for c in s.get("hands_or_back", []) if c in g["characters_locked"]]
    nf = s["faces"] if s["faces"] else 0
    dur = s["clip_duration"] or s["duration"]
    P = [f"Edit this {dur:.1f}-second vertical 9:16 anime clip. Keep the composition, camera move, motion, timing, lighting and character identity exactly as in the input video.",
         f"Change only: {change.rstrip('.')}."]
    if s["keep"].strip():
        P.append(f"Keep unchanged: {s['keep'].rstrip('.')}.")
    if s["kind"] == "CODE":
        P.append("This is a graphic card: do not redraw, move or restyle any lettering.")
    if lock:
        P.append("Keep the characters exactly as in the attached reference images: " + "; ".join(lock) + ".")
    P.append(f"Style: {g['target_look']}; palette " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in g["palette"].items()) + ".")
    P.append("Do not add any text, letters, captions, subtitles, logos or watermarks. Do not add or remove characters" +
             (f" (at most {max(nf, 1)} face{'s' if nf > 1 else ''} visible)" if nf else "") +
             ". No identity drift, no morphing, no flicker. Keep 24 fps and the original length. Do not generate or change audio.")
    return " ".join(P)


def write_prompts(brief, outdir, use_suggestions):
    pdir = os.path.join(outdir, "prompts")
    shutil.rmtree(pdir, ignore_errors=True)
    os.makedirs(pdir)
    req = requested(brief, use_suggestions)
    items, md = [], [f"# Prompts: Episode {brief['global']['episode']} ({len(req)} shot(s) with a requested change)", "",
                     "Paste the PROMPT into the site's prompt box, upload the INPUT clip, attach the REFERENCES. Nothing is sent automatically.", ""]
    ge = brief["global"]
    if ge["whole_episode_change"].strip():
        md += ["## Whole episode", "", f"Engine: {ge['whole_episode_engine_hint'] or 'any'}", "",
               f"PROMPT: Edit this full vertical 9:16 anime episode. Keep every shot, composition, camera move, motion, timing, character identity and the audio exactly as is. "
               f"Change only: {ge['whole_episode_change'].rstrip('.')}. Do not add any text, letters, captions, logos or watermarks. Keep 24 fps and the original length. "
               "Do not generate or change audio.", ""]
    for s, ch, pr in sorted(req, key=lambda x: (-PRIORITIES.index(x[2]) if x[2] in PRIORITIES else 0, x[0]["t_start"])):
        p = prompt_for(brief, s, ch)
        eng = s["engine_hint"] or ""
        refs = s["reference_images"]
        inp = s["source_clip"] or f"(cut {s['t_start']:.2f}-{s['t_end']:.2f} s from {ge['source_video']})"
        txt = [f"SHOT {s['id']} | Episode {ge['episode']} | {s['t_start']:.2f}-{s['t_end']:.2f} s | priority {pr} | engine: {ENGINES.get(eng, eng)}", "",
               f"INPUT: {inp}", "REFERENCES TO ATTACH: " + (", ".join(refs) if refs else "(none)"), "", "PROMPT:", p, "", "NEGATIVE PROMPT (if the site has one):", NEGATIVE, ""]
        if eng in ENGINE_NOTES:
            txt += ["ENGINE NOTE: " + ENGINE_NOTES[eng], ""]
        if s["kind"] == "CODE":
            txt += ["WARNING: this is a code-made card/scene; an engine will redraw lettering. Prefer fixing it in code (animatic/render.py, art.py).", ""]
        txt += ["AFTER: save the returned mp4 and run", f"  python3 tools/episode_maker/import_improved.py clip {ge['episode']} {s['id']} <returned.mp4>", ""]
        open(os.path.join(pdir, f"{s['id']}.txt"), "w", encoding="utf-8").write("\n".join(txt))
        md += [f"## {s['id']} ({pr}, {s['t_start']:.1f}-{s['t_end']:.1f} s)", "", f"- Input: `{inp}`", "- References: " + (", ".join(f"`{r}`" for r in refs) or "none"),
               f"- Engine: {ENGINES.get(eng, eng)}", "", "```", p, "```", ""]
        items.append(dict(id=s["id"], priority=pr, engine_hint=eng, input=s["source_clip"], reference_images=refs, change=ch, prompt=p, negative_prompt=NEGATIVE))
    open(os.path.join(pdir, "prompts.md"), "w", encoding="utf-8").write("\n".join(md))
    json.dump(dict(schema=SCHEMA + "/prompts", episode=ge["episode"], prompts=items), open(os.path.join(pdir, "prompts.json"), "w"), indent=2, ensure_ascii=False)
    return len(items)


README = """Review pack: The Dumpling Boy, Episode {ep}
=============================================
Nothing in this pack has been uploaded anywhere. Upload only what the creator approves, after reading the site's terms.
Free tiers are usually non-commercial and watermarked; check before using a result in a published episode. Never upload personal information.

stills/            start / mid / end frame of every shot, shot id + time burned into the corner (720 px; 640 px in the zip)
sheets/            contact sheets, about 12 shots each (start | mid | end)
source_clips/      one short mp4 per AI shot, no captions, no audio (input for video-to-video editors; they take short clips)
refs/              character reference images to attach (Uncle bald with curled mustache, never a hat; Boy with conical hat; Grandma with bun)
improvements.json  the IMPROVEMENT BRIEF (machine readable); improvements.md = same as a table you can fill in on a phone
prompts/           ready-to-paste prompt for every shot that has a requested change (+ prompts.json)

Steps: 1) look at sheets/, 2) write the Requested change per shot in improvements.md (or improvements.json), 3) send it back,
4) paste prompts/<shot>.txt into the site with the source clip and references, 5) bring the returned mp4 back and run
   python3 tools/episode_maker/import_improved.py clip {ep} <shot> <returned.mp4>
Full guide: production/v4/improvement-brief-format.md
"""


def privacy_scan(root):
    bad = []
    pat = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|/home/|/root/|/Users/|claude-0")
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.endswith((".json", ".md", ".txt")):
                for m in pat.findall(open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read()):
                    if m != BUSINESS_EMAIL:
                        bad.append(f"{os.path.relpath(os.path.join(dp, f), root)}: {m}")
    return bad


def build_zip(outdir, zpath, clips_zpath, limit=25 * 1000 * 1000):
    def add_tree(z, sub, small=False):
        for dp, _, fs in os.walk(os.path.join(outdir, sub)):
            for f in sorted(fs):
                full = os.path.join(dp, f)
                arc = os.path.relpath(full, outdir)
                if small and f.endswith(".jpg"):
                    im = Image.open(full)
                    if im.width > 640:
                        im = im.resize((640, int(im.height * 640 / im.width)), Image.LANCZOS)
                    b = io.BytesIO()
                    im.save(b, "JPEG", quality=80, optimize=True)
                    z.writestr(zipfile.ZipInfo(arc, (2026, 11, 29, 0, 0, 0)), b.getvalue(), zipfile.ZIP_STORED)
                else:
                    z.write(full, arc, compress_type=zipfile.ZIP_DEFLATED)
    for p in (zpath, clips_zpath):
        if os.path.exists(p):
            os.remove(p)
    with zipfile.ZipFile(zpath, "w") as z:
        for f in ("improvements.json", "improvements.md", "README.txt"):
            z.write(os.path.join(outdir, f), f, compress_type=zipfile.ZIP_DEFLATED)
        add_tree(z, "stills", small=True)
        add_tree(z, "sheets")
        add_tree(z, "refs")
        add_tree(z, "prompts")
    clips_dir = os.path.join(outdir, "source_clips")
    clips = sorted(os.listdir(clips_dir)) if os.path.isdir(clips_dir) else []
    sep = None
    if clips:
        csize = sum(os.path.getsize(os.path.join(clips_dir, c)) for c in clips)
        if os.path.getsize(zpath) + csize < limit:
            with zipfile.ZipFile(zpath, "a") as z:
                for c in clips:
                    z.write(os.path.join(clips_dir, c), f"source_clips/{c}", compress_type=zipfile.ZIP_STORED)
        else:
            with zipfile.ZipFile(clips_zpath, "w") as z:
                for c in clips:
                    z.write(os.path.join(clips_dir, c), f"source_clips/{c}", compress_type=zipfile.ZIP_STORED)
            sep = clips_zpath
    return sep


# ------------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode", help="01 or 02")
    ap.add_argument("--video", help="rendered mp4 to take the stills from (default out/episode-NN-v5-mobile.mp4)")
    ap.add_argument("--master", action="store_true", help="use out/episode-NN-v5.mp4 (1080x1920) instead of the mobile file")
    ap.add_argument("--out", help="output folder (default out/review-pack-epNN)")
    ap.add_argument("--width", type=int, default=720, help="still width in px (default 720)")
    ap.add_argument("--qc", help="qc_clips json (default out/clips-v5/qc.json)")
    ap.add_argument("--reset-brief", action="store_true", help="ignore an existing improvements.json (drops the creator's edits)")
    ap.add_argument("--use-suggestions", action="store_true", help="write prompts for the pre-filled suggested changes too")
    ap.add_argument("--no-clips", action="store_true", help="do not export source_clips/")
    ap.add_argument("--no-zip", action="store_true")
    ap.add_argument("--validate", action="store_true", help="only validate the existing improvements.json")
    a = ap.parse_args()
    ep = norm_ep(a.episode)
    outdir = os.path.abspath(a.out or os.path.join(OUT, f"review-pack-ep{ep}"))
    bpath = os.path.join(outdir, "improvements.json")
    if a.validate:
        w = validate(json.load(open(bpath)))
        print("\n".join(w) or "improvements.json: OK")
        return 1 if w else 0
    video = a.video or os.path.join(OUT, f"episode-{ep}-v5{'' if a.master else '-mobile'}.mp4")
    if not os.path.exists(video):
        sys.exit(f"video not found: {video}")
    info = probe(video)
    rows = parse_shotlist(ep)
    timeline, tl_src = load_timeline(ep)
    last = max(o["t0"] + o["dur"] for o in timeline.values())
    if abs(last - info["duration"]) > 0.6:
        print(f"WARNING: timeline ends at {last:.2f}s but the video is {info['duration']:.2f}s: the stills may be off. Timing source: {tl_src}", file=sys.stderr)
    g_def, s_def, stale = load_defects(ep)
    shots = build_shots(ep, rows, timeline, load_lines(ep), g_def, s_def, load_qc(a.qc or os.path.join(OUT, "clips-v5", "qc.json")), stale, info["duration"])
    glob = build_global(ep, video, info, tl_src, g_def)
    prev = None
    if os.path.exists(bpath) and not a.reset_brief:
        prev = json.load(open(bpath))
        merge_previous(shots, glob, prev)
        print(f"kept the edits of the existing {os.path.relpath(bpath, HERE)}")
    os.makedirs(outdir, exist_ok=True)
    sd = os.path.join(outdir, "stills")
    shutil.rmtree(sd, ignore_errors=True)
    print(f"stills: {len(shots)} shots x 3 from {os.path.basename(video)} ...", flush=True)
    make_stills(video, ep, shots, sd, a.width)
    sheets = make_sheets(shots, ep, sd, os.path.join(outdir, "sheets"))
    make_refs(shots, os.path.join(outdir, "refs"))
    shutil.rmtree(os.path.join(outdir, "source_clips"), ignore_errors=True)
    nclips = 0 if a.no_clips else make_source_clips(ep, shots, os.path.join(outdir, "source_clips"))
    brief = {"schema": SCHEMA, "global": glob, "shots": shots}
    warns = validate(brief)
    json.dump(brief, open(bpath, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    write_md(brief, os.path.join(outdir, "improvements.md"), sheets)
    np_ = write_prompts(brief, outdir, a.use_suggestions)
    open(os.path.join(outdir, "README.txt"), "w").write(README.format(ep=ep))
    bad = privacy_scan(outdir)
    if bad:
        print("PRIVACY WARNING (fix before sharing):", *bad, sep="\n  ")
    zpath = os.path.join(OUT, f"review-pack-ep{ep}.zip")
    czip = os.path.join(OUT, f"review-pack-ep{ep}-clips.zip")
    sep = None if a.no_zip else build_zip(outdir, zpath, czip)

    def mb(p):
        return f"{os.path.getsize(p) / 1048576:.1f} MB"
    print(f"\nreview pack ep{ep}: {outdir}")
    print(f"  shots {len(shots)} ({sum(s['kind'] == 'AI' for s in shots)} AI, {sum(s['kind'] == 'CODE' for s in shots)} CODE), stills {len(shots) * 3}, sheets {len(sheets)} "
          f"(" + ", ".join(f"{x} {mb(os.path.join(outdir, 'sheets', x))}" for x in sheets) + f"), source clips {nclips}, prompts {np_}")
    print(f"  improvements.json {mb(bpath)}, improvements.md {mb(os.path.join(outdir, 'improvements.md'))}")
    if not a.no_zip:
        print(f"  zip: {zpath} {mb(zpath)}" + (f" (+ clips zip {sep} {mb(sep)})" if sep else " (includes the source clips)" if nclips else ""))
    for w in warns:
        print("  note:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
