# GPU ledger (Kaggle)

| run_id | task | GPU minutes (approx) | date |
|---|---|---|---|
| ep01v43-stills-001 | images (klein, 129 images, both orientations) | 30 | 2026-11-25 |
| ep01v43-voices-001 | tts (qwen3 VoiceDesign, 50 lines x 2 takes) | 18 | 2026-11-25 |
| ep01v43-voices-002 | tts (qwen3, brisk pace, 3 takes) | 25 | 2026-11-25 |
| ep01v43-stills-fix-001 | images (klein, 40 images) | 10 | 2026-11-25 |
| ep01v43-clips-A-001 | clips (LTX 2B, 30 steps, 16 clips x 2 orientations, 1 variant) | running (est. 160) | 2026-11-25 |
| ep01v43-clips-B-001 | clips (LTX 2B, 30 steps, 13 clips x 2 orientations, 1 variant) | running (est. 140) | 2026-11-25 |
| motion-compare-001 | clips (R&D: LTX 0.9.5 vs LTX 0.9.8 13B-distilled nf4 vs Wan2.2 5B vs FastWan, 16 clips portrait) | planned about 90 per GPU x 2 (measured value to be filled in) | 2026-11-25 |
| opening-song-001 | music (ACE-Step, bf16 decoder failed, no audio) | 33 | 2026-11-25 |
| opening-song-002 | music (ACE-Step v1 3.5B, 8 tracks x 2 seeds, 60 s + 16 s) | running (est. 35) | 2026-11-25 |
| motion-compare-001 | measured: 2 GPUs x about 35 min (16 clips, 4 failed: Wan base worker killed by CPU RAM) | about 70 | 2026-11-25 |
| motion-compare-002 | clips (LTX 0.9.8d tuning, 8 clips, measured) | about 35 (2 GPUs x 17 min) | 2026-11-25 |
| ep01v44-voices-001 | tts (qwen3, 50 lines x 2 takes) | planned about 25 | 2026-11-25 |
| ep01v44-stills-001 | images (klein, 64 keyframes x 2 orientations, 1 variant) | planned about 40 | 2026-11-25 |
| ep01v44-voices-fix-001 | tts (qwen3, 8 lines x 4 takes) | planned about 12 | 2026-11-25 |
| ep01v44-stills-001 | measured: 128 keyframes about 50 min wall | about 50 | 2026-11-25 |
| ep01v44-voices-001 / -fix-001 | measured about 25 + 8 | about 33 | 2026-11-25 |
| ep01v44-stills-fix-001 | images (klein, 22 items x 2 variants, re-rolls) | planned about 20 | 2026-11-25 |
| ep01v44-stills-fix-001 | measured about 25 | about 25 | 2026-11-26 |
| ep01v44-clips-001 | clips (ltx98d, 8 steps, gen 12 fps + RIFE + ESRGAN, 39 clips x 2 orientations, 1 variant) | planned about 45 (two T4) | 2026-11-26 |
| charsheets-v45-001 | images (klein, 42 single-character sheets at 1536x864: turnaround/expressions/hands/mouths, old designs; superseded by the redesign decision) | about 28 (2 GPUs x 14 min session) | 2026-11-26 |
| charsheets-v5-s1-001 | images (klein, 19 single-character concept candidates 768x1344/768x960: Boy A-polished, Uncle bold bald/curled mustache, Grandma master) | planned about 9 T4-min (about 5 min wall on T4 x2 + start-up) | 2026-11-28 |
| voice-samples-001 | tts (qwen3 VoiceDesign 25 designs x 4 lines [capped 9.5 min], chatterbox 10 refs x 4 lines [3 min], orpheus 4 voices x 4 lines [3.5 min]; free voice samples for the creator) | planned about 20 (1 session, caps per engine) | 2026-11-28 |
| voice-samples-001 | status 2026-11-28 13:50 UTC: job pushed 12:29, still running or queued on Kaggle after 80 min (character-sheet job ran in parallel); no result yet. Expected about 20 GPU minutes once it runs (qwen3 capped 9.5 min, chatterbox 3, orpheus 3.5) | pending | 2026-11-28 |
| charsheets-v5-s1-001 | RESULT: the Kaggle kernel stayed `kernelworkerstatus.queued` for the whole 330-min runner timeout (2026-11-28 12:26-17:58 UTC); it never started, no images. The other agent's `voice-samples-001` (pushed 12:29) was queued the same way. | 0 used | 2026-11-28 |

Prepared, not yet run: `music-cues-v5-001` (music, ACE-Step, 12 instrumental cues, est. 14 min, cap 15). See `production/v4/music-cues-v5.md`.
| charsheets-v5-s1-002 | RESULT: 19 images, complete (kernel finished); measured about 9 min wall (retry after the queue cleared) | about 9 | 2026-11-28 |
| voice-samples-002 | RESULT: complete; measured about 21 min wall. Qwen3 12 usable sets (designs 2-4 for boy/uncle/grandma, 2-3 for narrator/host: the 9.5 min cap stopped it), Chatterbox 9, Orpheus 2 (grandma incomplete) | about 21 | 2026-11-28 |
| animatic-voices-v5-001 | RESULT: complete, 43 ok / 0 failed (Qwen3, 4 designs); script about 7.5 min, kernel about 15 min wall incl. install | about 15 | 2026-11-28 |
| music-cues-v5-001 | RESULT: complete, 12 flac (6 cues x 2 seeds); kernel about 15 min wall | about 15 | 2026-11-28 |
| charsheets-v5-s2-001 | images (klein, stage 2: 74 images, turnarounds/12 expressions/poses/lineups, picks stage 1) | planned about 20 (cap 40) | 2026-11-29 |
| animatic-voices-v5b-001 | tts (qwen3 retake: 20 lines x 3 variants, brisker style, after script trims) | planned about 10 (cap 15) | 2026-11-29 |
| animatic-voices-v5b-001 | RESULT: complete, 60 wavs (20 lines x 3 variants); script 9.5 min, kernel about 13 min wall | about 13 | 2026-11-29 |
| voice-redesign-v6-001 | tts (qwen3: 4 designs each Uncle/Grandma/Narrator x 7 lines, narrator "stall" respellings, boy name respellings; 98 lines) | planned about 18 (cap 25) | 2026-11-29 |
| charsheets-v5-s2-001 | RESULT: complete, 74/74 images; kernel about 15 min wall (916 s) | about 15 | 2026-11-29 |
| ep0102-stills-001 | images (klein, Ep1+Ep2: START+END for 45 AI clips, portrait only, 90 images, refs = approved sheets) | planned about 35 (cap 70) | 2026-11-29 |
| voice-redesign-v6-001 | RESULT: complete, 98 wavs; kernel about 14 min | about 14 | 2026-11-29 |
| voices-v6-final-001 | tts (qwen3 v6 cast: 27 lines x 3 variants for Uncle/Grandma/Narrator + 2 Boy name lines) | planned about 14 (cap 25) | 2026-11-29 |
| ep0102-stills-001 | RESULT: complete, 90 images | about 20 (wall; fill in) | 2026-11-29 |
| ep0102-stills-fix1-001 | images (klein, 16 clips START+END re-roll: khaki Uncle jacket, Grandma drawn bald in C04, background extras, Dad silhouette; 32 images) | planned about 12 (cap 40) | 2026-11-29 |
| voices-v6-final-001 | RESULT: complete, 81 wavs; about 14 min | about 14 | 2026-11-29 |
| ep0102-stills-fix1-001 | RESULT: complete, 32 images | about 12 | 2026-11-29 |
| ep0102-stills-fix2-001 | images (klein, 7 clips START+END re-roll: olive jacket C01/C12, Grandma mustache C04, girl on stool C20, extras C21, Ep2 C05, C13; 14 images) | planned about 6 (cap 30) | 2026-11-29 |
| ep0102-stills-fix2-001 | RESULT: complete, 14 images | about 6 | 2026-11-29 |
| ep0102-clips-001 | clips (ltx98d, 8 steps, 12 fps + Real-ESRGAN, no RIFE; 45 clips Ep1+Ep2, portrait, 1 variant, 146 s total) | planned about 28 (cap 75) | 2026-11-29 |
| ep0102-clips-001 | RESULT: complete, 45/45 clips; 51 GPU-min summed over both T4 workers (about 40 min wall) | about 51 | 2026-11-29 |
| ep0102-clips-fix1-001 | clips (ltx98d re-roll round 1: e1_C19 e2_C10 e2_C11 with seed+400, blob on the eye / full-body drift) | planned about 4 (cap 30) | 2026-11-29 |
| ep0102-clips-fix1-001 | RESULT: complete, 3 clips | about 5 | 2026-11-29 |
