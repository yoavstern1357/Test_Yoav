# IMPROVEMENT BRIEF format and external-engine workflow

Created 2026-11-29 (creator request: "send the product to a site that can process the snapshot of the video and improve everything with its engine").
Everything here runs on CPU, locally. **Nothing is uploaded, sent or published by the tools.** The creator decides what goes to which site.

## 1. The loop

```
finished cut (episode mp4)
   | review_pack.py 01                      builds out/review-pack-ep01/ + out/review-pack-ep01.zip
   v
review pack: stills, contact sheets, source clips, refs, improvements.json/.md, prompts/
   | creator (or Claude) writes the "change" per shot, priority, engine; creator approves the upload
   v
external site (video-to-video / edit / upscale engine), run by the creator
   | returned mp4
   v
import_improved.py clip 01 C04 returned.mp4    conform + QC + install (or: episode 01 whole.mp4)
   | final_one.sh ep01                           re-render
   v
new cut -> review_pack.py 01 again -> look -> import_improved.py accept 01 C04
```

Why per shot: video-to-video editors take short inputs (seconds, not a minute), keep their effect local, and let us fix one defect without risking the rest. A whole-episode pass (upscale, clean-up) is supported too (section 6), but do it last.

## 2. Build the pack

```
cd /home/user/Test_Yoav
python3 tools/episode_maker/review_pack.py 01                 # or 02; stills from out/episode-01-v5-mobile.mp4
python3 tools/episode_maker/review_pack.py 01 --master        # sharper stills from the 1080x1920 master
python3 tools/episode_maker/review_pack.py 01 --use-suggestions   # also write prompts for the pre-filled suggested changes
python3 tools/episode_maker/review_pack.py 01 --validate      # check improvements.json (enums, empty fields)
```
About 50 s per episode. Re-running keeps the edits in `improvements.json` (`keep`, `change`, `priority`, `engine_hint`, `reference_images`, `status`, `notes`); `--reset-brief` drops them.

Output (`tools/episode_maker/out/review-pack-epNN/`, git-ignored, never contains personal data):

| Path | Content |
|---|---|
| `stills/C01_1start.jpg`, `_2mid`, `_3end` | per shot: start, mid-time and end frame, 720 px wide, `EPnn <shot> <start/mid/end> <t>s` burned into the top-left corner (captions of the render are visible: they are in the cut) |
| `sheets/contact_NN.jpg` | one sheet per ~12 shots (balanced: 26 shots = 3 sheets of 9), each shot = start / mid / end side by side with id, time, line; orange header = known defect; each < 5 MB |
| `source_clips/eN_Cxx.mp4` | one clip per AI shot: the installed clip **without** captions, mouth sprites or audio (crf 20, 720x1280, 24 fps). This is what you upload to an editor. |
| `refs/*.jpg` | the character reference images the shots need (from `tools/episode_maker/specs/refs`, 768 px) |
| `improvements.json` | the IMPROVEMENT BRIEF (section 3) |
| `improvements.md` | the same as a table (phone friendly, or paste into a site's prompt box) |
| `prompts/<shot>.txt`, `prompts.md`, `prompts.json` | a ready-to-paste video-to-video prompt per shot with a requested change, the input clip, the references to attach, a negative prompt, an engine note |
| `../review-pack-epNN.zip` | everything above; stills at 640 px / q80; source clips inside when the zip stays under 25 MB, else `review-pack-epNN-clips.zip` (about 18-21 MB for the two episodes) |

Pre-filled from: `scripts/episode-NN-v5.md` (shot list), `production/v4/render-timeline-v5.json` (final-cut timing; the live `out/animatic-v5/epNN.timeline.json` wins), `tools/episode_maker/animatic/lines.py` (final spoken lines), `production/v4/known-defects-v5.json` (weak spots from HANDOFF and the production log; edit it when you learn about a new defect), `out/clips-v5/qc.json` (qc_clips verdicts).

## 3. The IMPROVEMENT BRIEF schema (`improvements.json`, schema id `dumpling-improvement-brief/1`)

```
{ "schema": "...", "global": { ... }, "shots": [ { ... }, ... ] }
```

### 3.1 `global`
| Field | Meaning |
|---|---|
| `episode`, `series`, `source_video`, `source_info` (width, height, fps, duration_s), `timing_source` | what the pack was cut from |
| `target_look` | "refined TV anime: natural proportions, cinematic light, rich painted backgrounds" |
| `palette` | leaf_yellow `#ECC66A`, cream `#FFFAF0`, orange `#D9480F`, peach `#FFE3B8`, brown `#3B2A1A` |
| `characters_locked` | Uncle: bald, thin curled mustache, earth-brown jacket, **never a hat**; Boy: conical hat, orange ribbon; Grandma: bun with two crossed pins, jade jacket; Dad: sepia silhouette from behind only |
| `rules` | no text in AI output; max 2 faces; no identity drift; 24 fps, same length; keep audio untouched; kid-safe |
| `output_spec` | 24 fps, 720x1280 clips, audio stripped, no text |
| `known_global_defects` | 16:9 is a crop, zoom crops cut chins, procedural mouths on twos, olive END stills |
| `whole_episode_change`, `whole_episode_engine_hint` | optional whole-episode request, e.g. "upscale and clean, change nothing else" |
| `notes` | free text |
| `priorities`, `statuses`, `engines` | the allowed values |

### 3.2 `shots[]` (one per shot of the shot list: C01..C23, K01..K04)
Read-only context (rebuilt every run): `id`, `kind` (`AI` or `CODE`), `t_start`, `t_end`, `duration` (seconds in the cut), `clip_duration` (length of the installed clip), `trim_window` (part of the clip the edit uses, if any), `pace`, `on_screen` (START keyframe description), `action`, `characters`, `hands_or_back`, `faces`, `shot`, `speaker`, `line_kind` (on / off / vo), `line`, `mouth`, `known_defects` (list of `{status, text, source}`; status `defect`, `accepted`, `resolved`, `false_alarm` or `qc_flag`), `qc` (qc_clips verdict and flags), `suggested_change`, `suggested_priority` (pre-filled for real defects), `source_clip`, `stills` (start, mid, end).

**Fields you fill in** (kept when the pack is rebuilt):
| Field | Values |
|---|---|
| `keep` | what must not change; default "composition, camera move, motion, timing, character identity, colors outside the change" (CODE shots: "everything") |
| `change` | the requested change in plain words, one change per shot. Empty = leave the shot alone. |
| `priority` | `none` leave as is, `P2` nice to have, `P1` should fix, `P0` must fix |
| `engine_hint` | `""`, `runway_aleph`, `luma_modify`, `kling_edit`, `higgsfield`, `topaz` (upscale only), `other` |
| `reference_images` | files in `refs/` to attach (pre-filled from the characters in the shot) |
| `status` | `open` > `requested` > `sent` (the creator uploaded it) > `returned` > `imported` (installed) > `accepted` (looked at in the render); or `rejected` (reverted) |
| `notes` | free text (site used, settings, watermark seen, plan/terms checked) |

Example of a filled shot:
```
{"id": "C04", "change": "Make Grandma clearly an old woman: smooth upper lip, no mustache; keep her bun, jade jacket, cream apron.",
 "priority": "P1", "engine_hint": "runway_aleph", "status": "requested"}
```
Tip: the pre-filled `suggested_change` of a shot can be copied into `change` as it is.

## 4. Prompts
`prompts/<shot>.txt` follows the style of a video-to-video editor: *keep composition, motion and identity; change X; do not add text; keep the characters as in the reference images*, followed by the locked character lines of the characters in the shot, the style and palette, "no text / no added or removed characters / no flicker / 24 fps / same length / do not touch audio", a NEGATIVE PROMPT line for sites that have one, and an ENGINE NOTE for the chosen engine. The prompt names the input clip and lists the reference images to attach (from `refs/`, originals in `tools/episode_maker/specs/refs/`). Code-made shots (K01-K04) get a warning: an engine will redraw lettering; fix them in code instead (`animatic/render.py`, `animatic/art.py`).
Whole-episode requests go into the top of `prompts.md`.
Regenerate after editing the brief: run `review_pack.py NN` again (stills are re-cut, the brief is kept).

## 5. Sending to a site (creator's step)
1. Look at `sheets/` and the table. Decide what is worth improving (the biggest wins are listed as `suggested_change`).
2. Read the site's terms and plan limits first (section 8). Upload only `source_clips/` files and `refs/` images: they contain no personal data.
3. Paste the prompt, attach the references, use the lowest "change strength" the site offers, download the result as mp4.
4. Set the shot's `status` to `sent` / `returned` in the brief (or tell Claude).

## 6. Bring the result back (exact commands)
Run from `/home/user/Test_Yoav`. The returned file can be any mp4 (any size, fps, length, with or without audio).

**One shot clip**
```
python3 tools/episode_maker/import_improved.py clip 01 C04 ~/Downloads/returned.mp4 --dry-run   # conform + QC only
python3 tools/episode_maker/import_improved.py clip 01 C04 ~/Downloads/returned.mp4             # conform + QC + install
python3 tools/episode_maker/final_one.sh ep01                                                    # re-render 9:16 master + mobile (add --land for 16:9)
python3 tools/episode_maker/review_pack.py 01                                                    # new stills: look at the shot
python3 tools/episode_maker/import_improved.py accept 01 C04                                     # or: revert clip 01 C04
```
What `clip` does:
1. **Conform** to the clip it replaces: 720x1280 (cover-crop when the aspect differs), 24 fps, exactly the same number of frames (extra seconds trimmed from the end, a short result gets its last frame held; `--ss S` skips the first S seconds, `--fit retime` stretches the whole result to the length instead), audio and metadata stripped.
2. **QC**: `qc_clips.py` on the old and the new clip (with the keyframes in `out/clips-v5/frames`), `qc_flash.py` (photosensitivity), SSIM against the original (about 0.9+ = same picture; below 0.6 = the engine changed a lot, look at it).
3. **Install** into `out/clips-v5/inst/eN_Cxx.mp4`. Blocked (exit 1, nothing installed) when the new clip FAILs qc_clips while the old one did not, or qc_flash FAILs; `--force` overrides, `--dry-run` never installs. The first original is kept in `inst/_orig/`, later ones in `inst/_prev/`.
4. **Mouth overlay**: the render prefers `out/clips-v5/mouth/eN_Cxx.mp4`, so a stale overlay would silently hide the new clip. It is moved to `mouth/_stale/` and rebuilt with `make_mouths.py` when its inputs exist (`/tmp/clips_ep01.json`, `/tmp/clips_ep02.json`, the animatic voices); otherwise the shot renders without mouth flaps until you run `python3 tools/episode_maker/make_mouths.py e1_C04`. The overlay is procedural and made for 12-fps "on twos" clips; it still works on smoother clips.
5. The brief's status for the shot becomes `imported`.

**Whole episode** (do this last; a re-render from clips overwrites the master)
```
python3 tools/episode_maker/import_improved.py episode 01 ~/Downloads/improved_episode.mp4 --dry-run
python3 tools/episode_maker/import_improved.py episode 01 ~/Downloads/improved_episode.mp4
python3 tools/episode_maker/import_improved.py revert episode 01        # back to the original master
```
Conforms to the master's size (1080x1920), 24 fps and exact duration, copies the **original audio** back unchanged (`--audio keep` to use the returned audio), runs qc_flash, loudness (target -14 LUFS, true peak <= -1 dBTP) and SSIM; on install the old master goes to `out/backup-improve/episode-NN-v5.orig.mp4` and the mobile file is re-made (about 900 kbps). Warns when the returned duration differs from the master by more than 0.5 s (a whole-episode engine must not re-time the cut). 16:9 files are not touched.

Revert one clip: `python3 tools/episode_maker/import_improved.py revert clip 01 C04` (restores the clip and its old mouth overlay, status `rejected`).

## 7. Tools and files
| File | Role |
|---|---|
| `tools/episode_maker/review_pack.py` | builds the pack |
| `tools/episode_maker/import_improved.py` | conform, QC, install, revert, accept |
| `tools/episode_maker/final_one.sh` | re-render one episode (like `final_all.sh`, for one episode) |
| `production/v4/known-defects-v5.json` | known weak spots and suggested fixes per shot |
| `production/v4/render-timeline-v5.json` | final-cut shot timing of Episodes 1 and 2 |

## 8. Safety, licensing and approval
- **The creator approves every upload.** Claude and the tools never upload, send or post anything.
- **Never upload personal information.** The pack holds only pictures, clips, references and the brief; the tool scans the pack's text files for e-mail addresses (only the business address is allowed) and home paths, and clips are written without metadata. Do not add your own name, photos or accounts to prompts or file names. Use the channel identity only (The Dumpling Boy).
- **Free tiers are usually non-commercial and/or watermarked** (see `production/v4/free-tools-research.md`, section 1: Kling, Luma, Runway, Higgsfield and others limited free output to personal/evaluation use as of 2026-11; plans change). A result from a free tier must not go into a monetized episode. Before using a result commercially: read the site's current terms and the licence of the plan, confirm there is no visible watermark, keep a screenshot or note of the plan and date in the shot's `notes`, and prefer a paid plan that states commercial rights.
- **Content terms**: uploading our characters and episodes grants the site some licence to process them; read what the site may do with uploads (training, retention). Upload only what you accept that for. Our own frames and clips are original AI-generated work; check the site accepts AI-generated input.
- **Kid-safe and respectful**: reject any result that adds scary, violent, mocking or sexualised content, changes the Uncle's design (never a hat, always bald with the curled mustache), adds faces or text, or shows Dad's face.
- **Accuracy**: an engine must not change what the picture teaches (the soup jelly, the safe-eating steps, grown-up badges, the legend hedging "LEGEND SAYS").
- **Quality gate**: every returned clip goes through `import_improved.py` (QC + flash check) and the creator looks at the re-rendered episode before anything is approved for upload.
