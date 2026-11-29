#!/usr/bin/env python3
"""Per-episode stills contact sheets (each < 5 MB): START sheet and END sheet, labels drawn here, QC flags in red.
    python3 make_stills_contact.py <stills_dir> <qc.json> <out_prefix> [cols]"""
import sys, json, os
from PIL import Image, ImageDraw
import make_charsheets_v5_contact as C
d, qcj, pre = sys.argv[1:4]; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 6
q = json.load(open(qcj)); rows = q if isinstance(q, list) else q.get("rows", [])
flags = {}
for r in rows:
    flags[r.get("id") or r.get("name")] = ",".join(r.get("flags", [])) if isinstance(r.get("flags"), list) else (r.get("flags") or "")
ids = sorted({f[:-4] for f in os.listdir(d) if f.endswith(".png") and not f.endswith("_end.png")})
for kind, suf in (("start", ""), ("end", "_end")):
    items = [(f"{i}{suf} {flags.get(i + suf, '')}".strip(), os.path.join(d, i + suf + ".png")) for i in ids if os.path.exists(os.path.join(d, i + suf + ".png"))]
    im = C.grid(items, cols, 330, 586, title=os.path.basename(pre) + " " + kind)
    C.save_under(im, f"{pre}_{kind}.png"); print(f"{pre}_{kind}.png", os.path.getsize(f"{pre}_{kind}.png") // 1000, "KB")
