#!/usr/bin/env python3
"""Bring an improved video that an external AI video site returned back into the pipeline (CPU only; nothing is uploaded).

  python3 tools/episode_maker/import_improved.py clip 01 C04 ~/Downloads/returned.mp4          # one shot clip
  python3 tools/episode_maker/import_improved.py clip 01 C04 returned.mp4 --dry-run            # conform + QC only, install nothing
  python3 tools/episode_maker/import_improved.py episode 01 improved_episode.mp4               # a whole improved episode (replaces the master)
  python3 tools/episode_maker/import_improved.py revert clip 01 C04                            # put the original clip back
  python3 tools/episode_maker/import_improved.py revert episode 01                             # put the original master back
  python3 tools/episode_maker/import_improved.py accept 01 C04                                 # mark the shot "accepted" in the brief

clip mode
  1. conform: 720x1280 (cover-crop if the aspect differs), 24 fps, EXACT length of the clip it replaces (trim the end, or hold the last frame
     when short; --ss skips the start, --fit retime stretches the whole result to the length instead), audio stripped, metadata stripped
  2. QC: qc_clips.py (old and new side by side), qc_flash.py (photosensitivity) and an SSIM score against the original
  3. install into out/clips-v5/inst/eN_Cxx.mp4 unless the new clip FAILs the gate worse than the old one (--force overrides, --dry-run skips);
     the first original is kept in inst/_orig/, every later one in inst/_prev/. A stale mouth overlay (out/clips-v5/mouth/) is moved to
     mouth/_stale/ and rebuilt with make_mouths.py when its inputs exist; otherwise the render shows the clip without mouth flaps.
  4. the shot's status in out/review-pack-epNN/improvements.json becomes "imported" (use `accept` once you have looked at the render)
  Then re-render:  tools/episode_maker/final_one.sh ep01      (see production/v4/improvement-brief-format.md)

episode mode (whole-episode improvement, do this LAST: a re-render from clips overwrites the master)
  conform to the master's size, 24 fps, exact duration; the audio of the ORIGINAL master is copied back unchanged (--audio keep uses the returned
  audio instead); qc_flash, loudness (ebur128) and SSIM vs the original are reported; with install the old master goes to out/backup-improve/ and
  the mobile file is re-made (720x1280, about 900 kbps). The 16:9 files are not touched.

Free tiers of most sites are non-commercial and/or watermarked: check the terms and look for watermarks before installing a result that will be published.
Exit code 0 = done / installed, 1 = blocked by the gate (nothing installed), 2 = usage or file error."""
import argparse, glob, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
INST = os.path.join(OUT, "clips-v5", "inst")
MOUTH = os.path.join(OUT, "clips-v5", "mouth")
FRAMES = os.path.join(OUT, "clips-v5", "frames")
CW, CH, FPS = 720, 1280, 24
RANK = {"PASS": 0, "WARN": 1, "FAIL": 2}


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def die(msg, code=2):
    print("error:", msg, file=sys.stderr)
    sys.exit(code)


def ep2(e):
    d = re.sub(r"\D", "", e)
    return f"{int(d):02d}" if d else die(f"bad episode {e!r}")


def probe(path):
    r = run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,duration",
             "-of", "json", path])
    try:
        s = json.loads(r.stdout)["streams"][0]
    except Exception:
        die(f"not a readable video: {path}")
    n, d = s["r_frame_rate"].split("/")
    a = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", path]).stdout.strip()
    return dict(w=int(s["width"]), h=int(s["height"]), fps=float(n) / float(d or 1), frames=int(s.get("nb_read_frames") or 0), dur=float(s.get("duration") or 0), audio=bool(a))


def vf_chain(src, W, H, fps, retime, pad_s):
    f = []
    if retime:
        f.append(f"setpts={retime:.6f}*PTS")
    f += [f"fps={fps}", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos", f"crop={W}:{H}"]
    if pad_s > 0:
        f.append(f"tpad=stop_mode=clone:stop_duration={pad_s:.3f}")
    return ",".join(f)


def conform(src, dst, W, H, frames, fps=FPS, ss=0.0, fit="trim", extra_in=(), crf=14, preset="fast", audio_from=None):
    """Write dst with exactly `frames` frames at `fps`, WxH. Returns (info dict, notes list)."""
    p = probe(src)
    notes = []
    avail = max(0.01, p["dur"] - ss)
    target = frames / fps
    retime = 0.0
    if fit == "retime":
        retime = target / avail
        if abs(retime - 1) > 0.25:
            notes.append(f"retime factor {retime:.2f}: motion speed changes a lot")
    pad = max(0.0, target - avail) if fit == "trim" else 0.0
    if fit == "trim" and avail > target + 0.05:
        notes.append(f"trimmed {avail - target:.2f}s from the end of the returned clip")
    if pad > 0.05:
        notes.append(f"returned clip is {pad:.2f}s short: last frame held" + (" (more than 0.3 s: look at it)" if pad > 0.3 else ""))
    asp, want = p["w"] / p["h"], W / H
    if abs(asp - want) / want > 0.02:
        notes.append(f"aspect {p['w']}x{p['h']} differs from {W}x{H}: cover-cropped")
    if (p["w"], p["h"]) != (W, H):
        notes.append(f"resized {p['w']}x{p['h']} -> {W}x{H}")
    if abs(p["fps"] - fps) > 0.01:
        notes.append(f"fps {p['fps']:.2f} -> {fps}")
    cmd = ["ffmpeg", "-v", "error", "-y"] + (["-ss", f"{ss:.3f}"] if ss else []) + ["-i", src]
    if audio_from:
        cmd += ["-i", audio_from]
    cmd += ["-vf", vf_chain(src, W, H, fps, retime, pad + 2.0 if pad else 0), "-frames:v", str(frames), "-map", "0:v:0"]
    if audio_from:
        cmd += ["-map", "1:a:0", "-c:a", "copy", "-t", f"{target:.3f}"]
    else:
        cmd += ["-an"]
    cmd += ["-map_metadata", "-1", "-fflags", "+bitexact", "-c:v", "libx264", "-crf", str(crf), "-preset", preset, "-pix_fmt", "yuv420p", "-r", str(fps), dst]
    if audio_from:
        cmd.insert(-1, "-movflags"); cmd.insert(-1, "+faststart")
    r = run(cmd)
    if r.returncode != 0:
        die("ffmpeg conform failed: " + r.stderr[-400:])
    q = probe(dst)
    if q["frames"] != frames:
        notes.append(f"WARNING: wrote {q['frames']} frames, expected {frames}")
    return q, notes


def ssim(a, b):
    r = run(["ffmpeg", "-v", "info", "-i", a, "-i", b, "-lavfi", "[0:v]scale=360:-2[x];[1:v]scale=360:-2[y];[x][y]ssim", "-f", "null", "-"])
    m = re.search(r"All:([\d.]+)", r.stderr)
    return float(m.group(1)) if m else None


def qc_clip(path, tag):
    """qc_clips.py on one clip (named eN_Cxx.mp4 inside its own folder) -> row dict."""
    jf = path + f".{tag}.qc.json"
    run([sys.executable, os.path.join(HERE, "qc_clips.py"), os.path.dirname(path), "--only", os.path.basename(path)[:-4], "--frames", FRAMES, "--json", jf])
    try:
        return json.load(open(jf))["rows"][0]
    except Exception:
        return None


def qc_flash(path):
    jf = path + ".flash.json"
    r = run([sys.executable, os.path.join(HERE, "qc_flash.py"), path, "--json", jf])
    last = (r.stdout.strip().splitlines() or [""])[-1]
    return r.returncode == 0, last


def loudness(path):
    r = run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"])
    t = r.stderr.split("Summary:")[-1]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", t)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", t)
    return (float(i.group(1)) if i else None, float(tp.group(1)) if tp else None)


def load_brief(ep):
    p = os.path.join(OUT, f"review-pack-ep{ep}", "improvements.json")
    return p, (json.load(open(p)) if os.path.exists(p) else None)


def set_status(ep, sid, status, note=""):
    p, b = load_brief(ep)
    if not b:
        print(f"(no brief at {os.path.relpath(p, HERE)}: status not recorded)")
        return
    for s in b["shots"]:
        if s["id"] == sid:
            s["status"] = status
            if note:
                s["notes"] = (s["notes"] + " | " if s["notes"] else "") + note
            json.dump(b, open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
            print(f"brief: {sid} -> {status}")
            return
    print(f"(shot {sid} not in the brief)")


# ------------------------------------------------------------------------------------------------------------- clip mode
def cmd_clip(a):
    ep, sid = ep2(a.episode), a.shot.upper()
    n = int(ep)
    cid = f"e{n}_{sid}"
    orig = os.path.join(INST, cid + ".mp4")
    if not os.path.exists(orig):
        die(f"no installed clip {orig} (only AI shots have clips)")
    if not os.path.exists(a.file):
        die(f"file not found: {a.file}")
    po = probe(orig)
    work = os.path.join(OUT, "improved", f"ep{ep}", sid)
    shutil.rmtree(work, ignore_errors=True)
    for d in ("old", "new"):
        os.makedirs(os.path.join(work, d))
    shutil.copy(orig, os.path.join(work, "old", cid + ".mp4"))
    new = os.path.join(work, "new", cid + ".mp4")
    pin = probe(a.file)
    print(f"{cid}: replacing {po['dur']:.2f}s {po['w']}x{po['h']} ({po['frames']} frames) with {os.path.basename(a.file)} "
          f"({pin['dur']:.2f}s {pin['w']}x{pin['h']} {pin['fps']:.2f} fps{', audio dropped' if pin['audio'] else ''})")
    q, notes = conform(a.file, new, CW, CH, po["frames"], FPS, a.ss, a.fit)
    for x in notes:
        print("  conform:", x)
    shutil.copy(a.file, os.path.join(work, "returned" + os.path.splitext(a.file)[1]))
    ro, rn = qc_clip(os.path.join(work, "old", cid + ".mp4"), "old"), qc_clip(new, "new")
    fok, fline = qc_flash(new)
    sm = ssim(new, orig)
    print(f"  qc_clips old: {ro and ro['verdict']} {ro and ' '.join(ro['flags'])}")
    print(f"  qc_clips new: {rn and rn['verdict']} {rn and ' '.join(rn['flags'])}")
    print(f"  qc_flash new: {fline}")
    print(f"  SSIM new vs old: {sm}  (about 0.9+ = same picture, below 0.6 = the engine changed a lot: look at it)")
    worse = rn is not None and ro is not None and RANK[rn["verdict"]] > RANK[ro["verdict"]] and rn["verdict"] == "FAIL"
    blocked = (worse or not fok) and not a.force
    if blocked:
        print("BLOCKED: the new clip fails the gate (worse than the old one or a flash FAIL). Not installed. Look at", new, "or use --force.")
        return 1
    if a.dry_run:
        print("dry run: conformed clip is", new, "(nothing installed)")
        return 0
    stamp = time.strftime("%Y%m%d-%H%M%S")
    od = os.path.join(INST, "_orig")
    os.makedirs(od, exist_ok=True)
    if not os.path.exists(os.path.join(od, cid + ".mp4")):
        shutil.copy2(orig, os.path.join(od, cid + ".mp4"))
    else:
        os.makedirs(os.path.join(INST, "_prev"), exist_ok=True)
        shutil.copy2(orig, os.path.join(INST, "_prev", f"{cid}.{stamp}.mp4"))
    shutil.copy2(new, orig)
    print("installed:", orig, "(original kept in inst/_orig/)")
    mf = os.path.join(MOUTH, cid + ".mp4")
    if os.path.exists(mf):
        os.makedirs(os.path.join(MOUTH, "_stale"), exist_ok=True)
        shutil.move(mf, os.path.join(MOUTH, "_stale", f"{cid}.{stamp}.mp4"))
        ok = not a.no_mouth and all(os.path.exists(f"/tmp/clips_ep{e}.json") for e in ("01", "02"))
        if ok:
            r = run([sys.executable, os.path.join(HERE, "make_mouths.py"), cid])
            tail = (r.stdout.strip().splitlines() or [""])[-1]
            print("  mouth overlay:", tail if r.returncode == 0 else "FAILED " + r.stderr[-200:])
            ok = r.returncode == 0 and os.path.exists(mf)
        if not ok:
            print(f"  NOTE: the old mouth overlay was removed; the render will show {cid} WITHOUT mouth flaps until you run: python3 tools/episode_maker/make_mouths.py {cid}")
    set_status(ep, sid, "imported", f"imported {stamp}; SSIM {sm}")
    print(f"next: tools/episode_maker/final_one.sh ep{ep}   (then look at the shot, then: import_improved.py accept {ep} {sid})")
    return 0


# ----------------------------------------------------------------------------------------------------------- episode mode
def cmd_episode(a):
    ep = ep2(a.episode)
    master = os.path.join(OUT, f"episode-{ep}-v5.mp4")
    if not os.path.exists(master):
        die(f"no master {master}")
    if not os.path.exists(a.file):
        die(f"file not found: {a.file}")
    pm, pin = probe(master), probe(a.file)
    work = os.path.join(OUT, "improved", f"ep{ep}", "episode")
    os.makedirs(work, exist_ok=True)
    new = os.path.join(work, f"episode-{ep}-v5.improved.mp4")
    print(f"master {pm['w']}x{pm['h']} {pm['dur']:.2f}s; returned {pin['w']}x{pin['h']} {pin['dur']:.2f}s {pin['fps']:.2f} fps")
    if abs(pin["dur"] - pm["dur"]) > 0.5:
        print(f"  WARNING: durations differ by {abs(pin['dur'] - pm['dur']):.2f}s: the picture will drift against the audio unless this is a pure re-render of the same cut (try --fit retime)")
    audio_from = None if a.audio == "keep" else master
    if a.audio == "keep" and not pin["audio"]:
        die("--audio keep but the returned file has no audio")
    q, notes = conform(a.file, new, pm["w"], pm["h"], pm["frames"], FPS, a.ss, a.fit, crf=19, preset="slow", audio_from=audio_from)
    for x in notes:
        print("  conform:", x)
    fok, fline = qc_flash(new)
    li, lp = loudness(new)
    lo, lop = loudness(master)
    sm = ssim(new, master)
    print(f"  qc_flash: {fline}")
    print(f"  loudness new {li} LUFS / {lp} dBFS peak; master {lo} LUFS / {lop} (target -14 LUFS, true peak <= -1 dBTP)")
    print(f"  SSIM new vs master: {sm}")
    if (li is not None and lo is not None and abs(li - lo) > 0.5) and a.audio == "keep":
        print("  WARNING: returned audio changed the loudness; prefer the default (original audio)")
    if not fok and not a.force:
        print("BLOCKED: qc_flash FAIL. Not installed (--force overrides).")
        return 1
    if a.dry_run:
        print("dry run: conformed episode is", new, "(nothing installed)")
        return 0
    bd = os.path.join(OUT, "backup-improve")
    os.makedirs(bd, exist_ok=True)
    first = os.path.join(bd, f"episode-{ep}-v5.orig.mp4")
    shutil.copy2(master, first if not os.path.exists(first) else os.path.join(bd, f"episode-{ep}-v5.{time.strftime('%Y%m%d-%H%M%S')}.mp4"))
    shutil.copy2(new, master)
    print("installed master:", master, "(old master in out/backup-improve/)")
    if not a.no_mobile:
        mob = master[:-4] + "-mobile.mp4"
        r = run(["ffmpeg", "-v", "error", "-y", "-i", master, "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-b:v", "900k", "-maxrate", "1200k",
                 "-bufsize", "2400k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-movflags", "+faststart", mob])
        print("  mobile file:", mob, f"{os.path.getsize(mob) / 1048576:.1f} MB" if r.returncode == 0 else "FAILED " + r.stderr[-200:])
    print("note: 16:9 masters are not touched; a re-render from clips (final_all.sh / final_one.sh) overwrites this master.")
    return 0


# ------------------------------------------------------------------------------------------------------- revert / accept
def cmd_revert(a):
    ep = ep2(a.episode)
    if a.what == "clip":
        if not a.shot:
            die("revert clip needs a shot id")
        cid = f"e{int(ep)}_{a.shot.upper()}"
        src = os.path.join(INST, "_orig", cid + ".mp4")
        if not os.path.exists(src):
            die(f"no saved original {src}")
        shutil.copy2(src, os.path.join(INST, cid + ".mp4"))
        st = sorted(glob.glob(os.path.join(MOUTH, "_stale", cid + ".*.mp4")))
        if st:
            shutil.copy2(st[0], os.path.join(MOUTH, cid + ".mp4"))
        set_status(ep, a.shot.upper(), "rejected", "reverted to the original clip")
        print("reverted", cid, "(mouth overlay of the original restored)" if st else "")
    else:
        src = os.path.join(OUT, "backup-improve", f"episode-{ep}-v5.orig.mp4")
        if not os.path.exists(src):
            die(f"no saved master {src}")
        shutil.copy2(src, os.path.join(OUT, f"episode-{ep}-v5.mp4"))
        print("reverted the master; re-make the mobile file with final_one.sh or the ffmpeg line in final_all.sh")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("clip", help="replace one shot clip")
    c.add_argument("episode"); c.add_argument("shot"); c.add_argument("file")
    c.add_argument("--ss", type=float, default=0.0, help="skip this many seconds at the start of the returned file")
    c.add_argument("--fit", choices=["trim", "retime"], default="trim")
    c.add_argument("--dry-run", action="store_true"); c.add_argument("--force", action="store_true"); c.add_argument("--no-mouth", action="store_true")
    e = sub.add_parser("episode", help="replace the master with a whole improved episode")
    e.add_argument("episode"); e.add_argument("file")
    e.add_argument("--ss", type=float, default=0.0)
    e.add_argument("--fit", choices=["trim", "retime"], default="trim")
    e.add_argument("--audio", choices=["original", "keep"], default="original", help="original = copy the master's audio back (default)")
    e.add_argument("--dry-run", action="store_true"); e.add_argument("--force", action="store_true"); e.add_argument("--no-mobile", action="store_true")
    r = sub.add_parser("revert"); r.add_argument("what", choices=["clip", "episode"]); r.add_argument("episode"); r.add_argument("shot", nargs="?")
    k = sub.add_parser("accept", help="mark a shot accepted in the brief"); k.add_argument("episode"); k.add_argument("shot")
    a = ap.parse_args()
    if a.cmd == "clip":
        return cmd_clip(a)
    if a.cmd == "episode":
        return cmd_episode(a)
    if a.cmd == "revert":
        return cmd_revert(a)
    set_status(ep2(a.episode), a.shot.upper(), "accepted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
