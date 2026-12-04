# WJH Thu 3 Dec set: script rewrite to the 1 Dec script rules (brief for rewrite agents)

Written by the WJH session on 1 Dec 2026, about 13:30 MYT. There are four episodes, one Opus agent each. Each agent edits ONLY its own episode folder and its own `output/<slug>/` audio, captions and post.md.

| Slot (MYT) | Episode dir | Workdir |
|---|---|---|
| 2 Dec 21:00 | episodes/2026-12-03-1-estonia-border | output/estonia-border |
| 3 Dec 01:30 | episodes/2026-12-03-2-bank-failure | output/bank-failure |
| 3 Dec 05:00 | episodes/2026-12-03-3-kim-train | output/kim-train |
| 3 Dec 08:00 | episodes/2026-12-03-4-quad-jump | output/quad-jump |

## Why
Phase 1 scripts were written before `research/SCRIPT-RULES.md` (Irfan-approved 1 Dec; chief house rule for every new WJH reel). All four currently fail it:
- opening or ending questions;
- spoken labels such as "Myth / Reality / Rewind";
- "Imagine / Picture";
- "Tell us in the comments / share this".

## Do
1. Read `research/SCRIPT-RULES.md` (checklist and 10-point QC), `AGENTS.md` (WJH section: neutral politics, usually/could hedges, closing statement returns to the opening image), and your episode's `script.md`, `SCENE-PLAN.md`, `episode.json`, `BUILD-NOTES.md` and builder `.py`.
2. Rewrite the VO in `episode.json` beats `text` (and `script.md`). Requirements:
   - **Hook:** one declarative sentence about the first image, finished by about 3.5 s. Date and actor go in sentence 2.
   - **Pivots:** But/So, at least 3, with a pivot every 4–10 s.
   - **Mechanism:** exactly one "You see," line at 40–80 % of runtime, with one everyday analogy.
   - **Numbers:** every big number gets a human-scale comparison.
   - **Banned:** narrator questions, structure labels, watch/look/imagine/picture, and any ending question, share line or CTA.
   - **Closing:** a statement that echoes the opening image.

   Also:
   - Keep the facts already verified in `script.md`, with no new claims unless sourced (two reputable sources).
   - Keep the beat ids and beat count unless a beat must merge. Keep each beat's visual subject, so the builder's world still matches.
   - Total VO must stay within 40–150 s (aim 70–100 s).
   - Put the engagement question in the Page comment only (`output/<keyword>.post.md`, `## Engagement comment`). Keep the caption and hashtags truthful.
3. Score the new script on the 10-point QC in `script.md`. It must reach 8/10 or more, with hard rules at 100 %.
4. Regenerate audio and captions (CPU/API only):
   ```
   .venv/bin/python pipeline/make_episode.py episodes/<dir>/episode.json --steps tts,captions
   ```
   Check the Whisper alignment and the per-beat durations in `output/<slug>/audio/timings.json`. Voice and style stay as set.
5. **Builder sync.** Every `tl.cue('<beat>', '<word>', ...)` / `beat`+`word` reference in the builder `.py` (and any `sfx.json`) must point at a word that still exists in that beat's new text. Fix any that don't, choosing the word where that action should land. Also re-check:
   - fractions in VIEWS (beat durations changed);
   - that every animation still lands inside its beat.

   Run `py_compile` and any `offline_check.py` in the folder.
6. Write `episodes/<dir>/sfx.json` (manual sheet, same schema as `episodes/2026-12-02-3-el-nino/sfx.json`). sfx.py now prefers real CC0 samples:
   - beds: room plus 1–2 scene beds;
   - 6–10 cues on visible actions, anchored by beat+word;
   - speech margin at least 8 dB.

   Test the mix:
   ```
   .venv/bin/python pipeline/quality/sfx.py mix episodes/<dir>/episode.json output/<slug> --voice output/<slug>/audio/voice.wav --out-dir <scratch>
   ```
   Use a scratch dir under `/private/tmp/claude-501/-Users-irfan-Documents-Facebook---Youtube-Monetisation/1c0da2f7-4740-46f8-9cd4-1cf3655236cf/scratchpad/`.
7. Append a "Script rewrite 1 Dec" section to `BUILD-NOTES.md`. Cover:
   - old → new duration;
   - the QC score table;
   - cue changes;
   - the SFX mix stats;
   - any risks.

## Rules
- **NO Blender.** The Mac GPU is busy, and the WJH session runs Blender one job at a time.
- Don't touch `pipeline/`, other episodes, `irfan/page2/` or `irfan/page3/`.
- Never read `.env` or secrets. No git commit or push. No Facebook calls.
- Finish with a short report: the new hook line, duration, QC score, cue fixes and any blocker.
