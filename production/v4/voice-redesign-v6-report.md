# Voice redesign v6 (2026-11-29), candidates report (repo only, not for the creator)
Creator feedback: Uncle higher and clownish, Grandma fragile and elderly, Narrator pleasant with a clear American accent, Boy unchanged; local place names may use local-style pronunciation. Claude picks and locks the final voice per character (creator delegated the pick). Job `voice-redesign-v6-001` (98 lines, Qwen3 VoiceDesign, prompts in `tools/episode_maker/gpu/make_voice_redesign_input.py`), scores by Whisper word error and pitch statistics (`tools/episode_maker/out/voice-redesign-v6-scores.json`). Nobody has listened: the ear proxies are word error, F0, pitch range, jitter (a tremble proxy for Grandma) and pace.

| design | lines | word error | F0 Hz | pitch range st | jitter st | words/s |
|---|---|---|---|---|---|---|
| boy | 6 | 0.371 | 406 | 13.1 | 2.65 | 2.06 |
| grandma1 | 7 | 0.032 | 148 | 16.2 | 2.60 | 1.79 |
| grandma2 | 7 | 0.060 | 196 | 14.8 | 2.21 | 1.66 |
| grandma3 | 7 | 0.016 | 183 | 19.5 | 2.71 | 1.76 |
| grandma4 | 7 | 0.016 | 201 | 19.4 | 2.21 | 1.83 |
| narrator1 | 9 | 0.078 | 136 | 19.3 | 2.21 | 2.24 |
| narrator2 | 9 | 0.078 | 151 | 15.7 | 2.12 | 2.22 |
| narrator3 | 9 | 0.100 | 127 | 14.3 | 2.53 | 2.16 |
| narrator4 | 9 | 0.078 | 223 | 17.5 | 2.28 | 2.34 |
| uncle1 | 7 | 0.064 | 198 | 21.6 | 2.61 | 1.51 |
| uncle2 | 7 | 0.100 | 266 | 22.8 | 2.62 | 2.17 |
| uncle3 | 7 | 0.186 | 319 | 20.0 | 2.54 | 1.96 |
| uncle4 | 7 | 0.200 | 165 | 20.8 | 2.90 | 1.53 |

**Locked (voice_casts.json "v6"):** Uncle design 1 (higher, lowest word error of the comic designs, widest range; design 2 at 266 Hz is too close to a squeak), Grandma design 3 (breathy, thin, soft tremble, word error 0.016), Narrator design 1 (warm American storyteller, wide range for the grand legend beat; design 4 is too high).
**Problem lines:** "The stall... of destiny!" is now read correctly by Narrator 1 (word error 0.0); "Nahn-shee-ahng" (TTS input only) is the only respelling Whisper heard as "Nanxiang" (Ep1 C02). Captions and scripts keep the real spelling.
