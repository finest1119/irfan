---
name: wjh-production
description: Complete A-to-Z production skill for the What Just Happened (WJH) Facebook Page — world news events explained in simple 3D toon (not ME/PBR) for a US/UK audience. Load this skill first (and only this Page skill) whenever you pick a WJH story, verify facts, write or score a script, storyboard, build or animate the Blender scene, render, run ME-Gate G0–G4 and final QC, make the cover, write the post.md, ask for approval, reconcile the queue, book, comment, cross-post to YouTube or log a WJH reel. It holds every Page rule and every shared house rule as of 4 Dec 2026; reel-3d-quality stays the deep reference.
---

# What Just Happened · production skill (A to Z)

Authority: AGENTS.md wins over this file; within the sources the newest dated Irfan rule wins. Rules dated 4 Dec 2026 are newest. **Irfan, 4 Dec 2026 ~22:41 MYT: WJH uses the Everyday Decoded toon animation style — simple 3D toon illustration like World Decoded and Peekr3D, not ME/Pool Pop PBR.** That rule wins over the old ME look for WJH only. Topic rules, voices, duration, booking, watermark and VO-before-stills production order are unchanged. Deep references are linked, but every rule you must follow is written here.

## 1. Page identity

| Field | Value |
|---|---|
| Page | What Just Happened (WJH) · Page ID `1475508022311252` |
| Audience | US/UK. No Malaysian twists, places or references. |
| Language | US English, US units first (metric in brackets only when it helps). |
| Voice | Rotate **Orus** (politics), **Fenrir** (disasters), **Sadaltager** (science/weather/economy). Never the same voice on two consecutive WJH reels. |
| Machine | Mac (M2 Pro). Chief renders full Blender jobs outside the Codex sandbox. |
| Identity file | repo-root `.env` on the Mac (filename only; never open, print or copy it). |
| Watermark | exactly `What Just Happened`, first to last frame of master and FB copy. |
| Cadence | up to 3/day, posting windows A–C (section 19). |

## 2. Topic source

- World news **events** that hold world attention: US, UK, Europe, Russia, Japan, China.
- Search the last 24–36 h first. Extend to 72 h for a strong event, or up to two months for a still-hot, dated explainer.
- **Visual-event rule (Irfan, 1 Dec 2026):** skip stories with nothing physical to show (election results, seat counts, credit ratings, policy or diplomatic statements). Choose stories whose scene plan has **5+ distinct physical locations or actions** the camera can travel through: storms, floods, quakes, volcanoes, wildfires, crashes, rescues, launches, infrastructure failures. Drop a routine delivery if most beats repeat the same arm and capsule.
- At G0 write **three candidate hooks**, each with one sentence on why a US/UK viewer would care. Pick the strongest consequential physical event.
- Keep politics neutral. Omit blame, casualty counts, graphic imagery and attack instructions.
- When idle, take the next WJH topic from `codex/TOPIC-BACKLOG.md` (never-idle rule: CPU prep for the next reel while the GPU renders).

## 3. Facts and sources

- **Core claim must be true (Irfan, 3 Dec 2026):** the event itself — what, where, when. Verify the event, place, date and the first-3-second hook claim against **two independent reputable sources**.
- Put the date and actor in **sentence two** of the voice, never in the hook.
- Use "usually" or "could" for an illustrative mechanism; max one hedge per claim. Verify the mechanism with at least one reputable source.
- May be dramatized or fictional: the specific street, car, house, bystanders, small scene details, incidental dialogue. Never invent casualties, blame or quotes from real people.
- Mark reconstructed scenes `3D illustration` from the first illustrated frame.
- Record what each source supports in the brief. Recheck time-sensitive facts on posting day.

## 4. Story structure

- **Six-style rotation, not locked to problem→solve.** Styles: domino, question ladder, rewind, minute by minute, myth vs reality, if you were there. Use **three different styles per daily set**, and all six before any reuse. Log the style per reel.
- **Domino = a But/So cause chain only.** Never show literal falling dominoes.
- **Question ladder** is a scene-plan label only: the viewer's questions are answered in order; the narrator never asks them aloud.
- Style names live in the scene plan, never in the voice.
- Follow one object, load or flow through 5+ distinct places or physical actions. Example (border flood): rain on the hills → runoff along a paved street → river channel → flooded I-5 approach → closure → reopening. Give each move a physical connection.
- Plan 8–10 beats across 60–80 s for an event like the flood pilot; WJH formula = event explainer stretched to 70–100 s. Change a visible condition every 4–10 s.
- Open on the contradiction on screen in the first 3 s (a flood hook needs water across the booth lanes and cars stopped in it).
- End on a closing statement over the answer image. Returning to the opening frame is optional (Irfan, 2 Dec 2026) — do not spend shots on it.
- Duration: 40–150 s house range (Irfan, 30 Nov 2026); the story decides within it.

## 5. Script rules

Mandatory (`research/SCRIPT-RULES.md`, approved 1 Dec 2026):
1. Voice starts on frame 1. Hook = ONE declarative sentence about what is on screen, finished by ~3.5 s. Pattern: "This [thing] just [did X]." No opening question, date, agency or ruling.
2. State a contradiction as fact so the VIEWER asks the question.
3. Move only by pivots: "But [visible symptom]." / "So [visible action]." Pivot every 4–10 s; close each short loop within 1–2 sentences.
4. Never speak structure labels (First domino / Rewind / Step two / Honest note).
5. No "watch / look / notice / here's the trick". The camera points.
6. No narrator questions. At most one "Ever…?" analogy after the reveal.
7. Explain the mechanism ONCE, after its symptom, opened by "You see," at 40–80 % of runtime, with one everyday analogy.
8. Every number above ~10 gets a human-scale comparison ("about 10 school buses"). Name a part only when it is needed.
9. Sentences 8–15 words, one idea each; 3.0–3.4 words/s on the recorded voice.
10. End on a closing statement ("That's why…"). No spoken ending question, share line or CTA. The engagement question lives only in the Page comment.

**Script QC (score 1 point each; release at ≥8/10, hard rules non-negotiable):**
- [ ] Hook: one declarative sentence from 0.0 s, done by ≤3.5 s, describing the first image
- [ ] A reviewer can write the question the hook raises; narrator never asked it
- [ ] Hook mystery answered on screen after 40 % and before the closing line
- [ ] ≥3 But/So pivots, no gap >~10 s without a state change
- [ ] 0 structure labels, 0 watch/look/notice
- [ ] 0 narrator questions (one "Ever…?" analogy allowed after the reveal)
- [ ] One "You see," hinge at 40–80 % with an analogy
- [ ] Numbers made human; jargon only when needed
- [ ] Median sentence 8–15 words; 3.0–3.4 words/s measured; ≤1 hedge per claim
- [ ] Closing statement over the answer image; no question/share/CTA; total 40–150 s
- [ ] Date + actor in sentence 2; neutral; no blame, casualty count or graphic detail

## 6. Storyboard and scene plan

**Production order (Irfan, 4 Dec 2026):** Confirm the written script, settings and written storyboard first. Do **not** render stills yet. Record the production voiceover from that confirmed script. Then make the G2 stills timed to the locked VO. Then animate G3 from those stills and that VO, then G4. If the script changes after the VO exists, re-record the VO before new stills or animation. Written panels are not stills. Written script, settings, scene plan and written storyboard still have to be confirmed before that VO.
- One row per line: VO cue, location, starting subject, travel path, destination, new evidence visible on arrival, transition, and camera (stay, slow pull-back or slow orbit as the scene grows; few cuts). Carry the causal phrase across the move and land on its stressed word.
- Show opening state, change and consequence as separate panels; show how the last scene answers the first.
- **Cutaway decision on every beat:** a hidden mechanism (inside a machine, pipe, wall, ground, device) is marked CUTAWAY — section cut, x-ray/glass or peel-away with `pipeline/cutaway/cutlib.py`. Otherwise write why the exterior already explains it. A hidden beat with neither fails review.
- Each process shot lists stages at 0/25/50/75/100 %, contact point, debris type and duration in frames. Treat frame counts as estimates until the VO is locked, then retime them to that take.
- Test the panels at phone size, muted, captions off: a reviewer must say what happened, why a US/UK viewer cares and what question remains.
- Record version, reviewer, verdict and fixes in the brief. A material change to hook or mechanism reopens the storyboard review.

## 7. 3D look

**Simple 3D toon illustration, like World Decoded and Peekr3D. Not ME / Pool Pop PBR.** `pipeline/quality/me_kit.py` and the ME-Gate photoreal look (kloofendal HDRI, AgX photoreal materials, dirt/wear PBR, "no toy plastic," ground-to-horizon life) are **not** the WJH look.

- Flat, readable colors. Simple forms. Soft or even light. Soft shadows are fine. Black outlines are optional (the 3D reference reels mostly do not use them).
- One consistent scene or travel path for the event. Cutaway / section view whenever the inside of a mechanism is the point.
- **2.5D / flat side diagram only** when the inside of a mechanism is clearer that way. The outside of the object can stay 3D toon. Do not make the whole reel 2D by default.
- Keep the `3D illustration` tag from the first illustrated frame (section 3).
- After a part, event or process is added or shown, keep it moving. Do not hold still longer than 1.5 s unless that shot is meant to be still. Fast motion: one mechanical cycle about 0.5–1.5 s; speed real machines 2–4× if needed so it reads (see also section 9).
- Keep the named or important object large and unobstructed when it is the point of the shot.
- Dress the scene so the event reads at phone size (scale cues, people, props). If water is in the story, it should move and show what it does (ripples, debris, a changing waterline). Groundwater stays blue/teal, never grey.
- Readable at phone size, muted, in the first 3 s.

**Quality checklist (brief and QC against it):**
- [ ] Toon look, not PBR/ME: flat readable colors, simple forms, soft or even light
- [ ] Named or important object large and unobstructed
- [ ] 2.5D / flat diagram only when the inside of a mechanism is clearer
- [ ] After a part or event is added, it keeps moving; no hold >1.5 s unless the shot is meant to be still
- [ ] If water is in the story, it moves and shows what it does
- [ ] On-screen numbers match the VO and markers
- [ ] `3D illustration` tag as required

## 8. Characters and assets

- **Bar is retired on every Page (Irfan, 4 Dec 2026).** Use ordinary stock humans from Mixamo/Quaternius/CC0 with varied faces and outfits suited to the US/UK/European setting (officers, drivers, crews).
- Retarget skinless Mixamo FBX from `assets/mixamo/anims/` (Quaternius UBC Standard rig is proven). Plant feet, pin hands to props, check first/contact/last poses for T/A-pose.
- Stock first: `pipeline/quality/ASSET-PLAN.md` topic tags → `pipeline/quality/library.json` (Poly Haven 2k via `fetch_library.py`), `assets/cc0/<source>/`. Tags: `cal:urban-street`, `cal:nature-water`, `cal:sky-weather`.
- Missing asset: download without asking, only from Poly Haven, Kenney, Quaternius, ambientCG, Poly Pizza (CC0), Mixamo. Log in `assets/CREDITS.md`, `ASSET-PLAN.md` and CODEX-LOG. Model in Blender only when no CC0 source has it. Keep ≥30–35 GB free disk.
- Restyle stock or CC0 geometry to the toon look in section 7. Do not mix photoreal ME materials into the toon set. Simple toon forms we model are fine; low-poly stock may sit in the background.

## 9. Animation SOP

**Fast motion (Irfan, 4 Dec 2026):** one mechanical cycle (pump stroke, rotation, valve, lift) takes about 0.5–1.5 s on screen; speed real machines up 2–4× if needed; each process stage lasts ≤1.5 s; no slow drifts or long holds unless the VO is making that point; eased, no pops; every stage readable in a 4 fps strip.

**Self-assembly builds (Irfan, 4 Dec 2026):** anything built or any process running assembles itself, Agro Buff style: parts fly or slide in, get fastened, the result works; each part lands in 0.5–1.5 s, eased, no pops. No human model does the building; a human may stand idle or react to one side, or be left out. No hand/IK contact rigs for build steps.

Existing `pipeline/blender/anim_lib` modules may be used if the result still looks toon (section 7). Do not add a module just to look like ME. Do not continue old ME/PBR stills or proofs as the look for a new toon episode.

1. Pick the module in `pipeline/blender/anim_lib/REGISTRY.md` (`flow/liquid_level`, `flow/groundwater_seep`, `machine/pump`, `rigid/uplift`, `break/crack`, `fx/xray_fade`, `weather/storm_sky`, `weather/rain`, `remove/dig`, `fill/gravel_pour`…).
2. Write stages at 0/25/50/75/100 %, reference duration in frames (visible seconds × 30, round up), contact point, debris. Call `build(scene, target, first, last, registry=timeline, ...)` in target-local coords, +Z up, with ONE `CutRegistry` per reel.
3. Drive every process 0→1 on eased Bézier curves that change every frame. No stepped states.
4. **No pops:** hide/show, visibility or CONSTANT keys only on a declared cut, whip or fully occluded interval in `gate-plan.json` (Blender frame numbers, inclusive process endpoints).
5. **Contact:** the material changes at the tool contact point on the same frame. Debris falls with gravity and settles; add sway, recoil, overshoot, follow-through, staggered timing. Bake physics before render.
6. No module for a process → build it, test alone vs the G0 motion window, pass 3a/3b, get the 3c strip review, register it. No custom pops in episode builders.

**Gates (from repo root; `builder` = builder script, `episode` = folder with scene, plan, voiced animatic):**
```sh
.venv/bin/python pipeline/quality/anim_lint.py "$builder" --cuts "$episode/gate-plan.json"
.venv/bin/python pipeline/quality/anim_lint.py --blend "$episode/scene.blend" \
  --cuts "$episode/gate-plan.json" --report "$episode/gate-3a.json"
.venv/bin/python pipeline/quality/smoothness_qc.py "$episode/animatic.mp4" \
  --first-frame 1 --fps 30 --cuts "$episode/gate-plan.json" --report "$episode/gate-3b.json"
ffmpeg -v error -ss "$shot_start" -t "$shot_seconds" -i "$episode/animatic.mp4" \
  -vf "fps=4,scale=135:240,tile=8x1" "$episode/S04-strip-%02d.jpg"
```
- **3a** lint: resolve every flagged or unresolved key on the saved scene.
- **3b** smoothness: default thresholds on decoded motion; fix every POP and DEAD.
- **3c** strips: one 4 fps strip per process shot versus the locked stills and VO, and versus the toon look in section 7 (chief reviews at G2 proof and G3). Reopen the proof if action or timing changed before G4.

## 10. Camera

- **Few cuts.** Slow pull-back or slow orbit as the scene grows. Avoid many cuts, and avoid a new camera mark every few seconds just for motion.
- Keep the named or important object large and unobstructed at the moment it is the point of the shot.
- No still run over 1.5 s unless that shot is meant to be still; the camera follows moving subjects.
- Cutaway / section, or a 2.5D / flat diagram, only when the inside of a mechanism is clearer (section 7).
- WJH pattern: from event evidence → mechanism model → back to the evidence.
- Foreground evidence, reacting object and a scale cue in one phone frame. Keep a landmark through scale changes.

## 11. Voice and TTS

- Voice from section 1 rotation; log the voice and check the previous WJH reel's voice.
- Generate production audio after the written script and written storyboard are confirmed, and **before** any G2 stills. Time the stills and the animatic to the recorded take. If the script changes after this VO, re-record it.
- Speech joins ~0.3–0.4 s; fix pauses >1.2 s; log 0.75–1.2 s.
- Continuous ambience bed + scene-matched SFX (wind, water, machinery, impacts, whooshes on whips) mixed with `pipeline/quality/sfx.py`, ducked under the voice (`pipeline/quality/SFX-PLAN.md`). Real library sounds first. Contact SFX on the contact frame.

## 12. Captions and watermark

- Burned verbatim 2D captions, **2–4 words, top-centre at 22–31 % of frame height, current word red**, timed to the recorded voice.
- Screen space, clear of gauges, arrows, hands, faces and Facebook UI. Separate bands for labels, Page name and `3D illustration` tag.
- Apply `What Just Happened` once in the compositor across every frame of both encodes (`watermark=False` when the shared assembly stamp supplies it). Check first and last decoded frames at phone size.

## 13. Render

- **EEVEE** toon look, 30 fps, 1080×1920. Animatic ~16 samples at 540×960. Do not force AgX photoreal, HDRI-heavy PBR, or Cycles hero close-ups to "raise quality" to ME. A toon that matches section 7 is the quality bar.
- Mac: Metal with CPU fallback. **One render job on the Mac.** Codex writes scripts and runs `--preview` only; the chief runs the full render outside the sandbox and reuses valid frames/audio. Codex CLI: `codex exec -m gpt-6.2-astra -c model_reasoning_effort=max -s workspace-write "<brief>"`.
- WJH allows up to three workers on one episode. Bake sims, pack assets, resume from valid frames.
- RunPod only when the chief assigns it, under the ED/RunPod rules in `pipeline/quality/REMOTE-RENDER.md`.
- Heavy outputs go to `~/Renders/wjh/<episode>/`.

## 14. ME-Gate G0–G4 + QC

Read `codex/ME-GATE.md` once; the production gates still apply. The **look** bar is the toon style in section 7, not the photoreal ME look in that file or in `reel-3d-quality`. The gates are:

| Gate | Builder does | Chief checks |
|---|---|---|
| G0 references | Story + 3 hooks; one `REF-PACK.md` row per beat: our visible action, phone-size pass test, and the toon look in section 7. Do not invent ME comparison stills or use a photoreal ME reel as the look to match. Verify core claim. | — |
| G1 plan | Script ≥8/10, settings, written panels, shot list, camera marks, stages, asset IDs, engine ranges. No stills. Mark beat clocks as estimates until the VO is locked. | Facts, hook, payoff |
| **G2 STOP** | Only after the production VO is locked. Real 540×960 EEVEE toon stills from the episode scene, ≥1 per beat, timed to that VO, + 4 fps process proofs. Do not invent ME comparison stills. | Toon look (section 7), scale, contact, hook muted, stills match the VO. Verdict before G3. |
| G3 motion | From the locked stills and VO: voice-conformed 540×960 EEVEE animatic ~16 spp; gates 3a/3b; 3c strips. | Motion, timing, picture matches VO, 3c strips. Verdict before G4. |
| G4 render | 1080×1920 approved world and timing. | Frame counts, device, ranges |
| **QC final STOP** | Voice, ambience, SFX, captions, plates, cover; master + FB copy. | Final sheets, cover, verdict |

Review sequence on the Mac at G2, G3 and final (lowercase page; gate `g2`/`g3`/`final`):
```sh
.venv/bin/python tools/vision_qc.py --sheet "$sheet" --script "$brief" --page wjh
.venv/bin/python tools/chief_review.py --gate "$gate" --sheet "$sheet" --brief "$brief" --page wjh --vision-report "$vision_report"
```
Resolve vision blockers and rerun before handoff. Send the chief only the CHIEF-DRAFT verdict line and sheet path. If either API check fails, log the block and keep the gate for chief review.

**Common STOP checklist (tick against a named row/frame/timestamp in both reports):**
- [ ] Hook shows the consequential event on mute; sources support what/where/when
- [ ] One physical path links distinct beats; no list-like city hops or repeated arm-and-capsule views
- [ ] Toon look, not PBR/ME; readable at phone size; important object large and unobstructed
- [ ] Wides have scale, life, grounded geometry, people and props
- [ ] If water is in the story, it moves and shows what it does
- [ ] People act in clothing with retargeted poses; feet and grip in contact
- [ ] Numbers and markers agree; captions clear of labels/hands/UI; exact watermark; `3D illustration` tag
- [ ] Three cover hooks name a true payoff; layout turn recorded

At G2 also: hook reads at phone size without captions; report names sheet, builder, voice status, fixes, vision result.

## 15. Final QC

- [ ] G2 conditions and 3a/3b/3c cleared
- [ ] Run `pipeline/qc_duration.py`, `pipeline/qc_v2.py`, `pipeline/qc_full.py` and, for a one-shot plan, `page2/tools/qc_oneshot.py` (no hard cut outside planned moves, no hold >10 s); save reports
- [ ] ffprobe each **video stream** of master and FB copy: 1080×1920, fps, frame count, duration **40–150 s**, full hook and payoff survive export
- [ ] FB copy is **HEVC under 10 MB**; record byte size
- [ ] View every full-video sheet (one frame per 2 s) and listen through the whole encode; check whips, water, thin details, last line, first/last watermark, illustration plate
- [ ] Vision QC on the final sheet

**Fix before posting:** factual errors, typos/wrong numbers, black/frozen/broken frames, flicker, audio glitches, pauses >1.2 s, illegible text, policy risk, caption/cover/AI-label faults. **Log only:** artifacts <1 s, harmless Whisper mishearing, 0.75–1.2 s pauses, cosmetic flaws.

## 16. Thumbnail

- Two variants from the reel's own dramatic frame: `tools/render_hero_frame.py <episode_dir> <beat> <frame> [--zoom --dolly --shift]`, then `tools/make_thumbnail.py <hero> "<keyword> thumb.jpg" --setup "…" --payoff "…" --style wjh|wjh_b|wjh_c`.
- Write **three** hooks; 4–8 words: 2–5 word setup + 1–3 word ALL-CAPS payoff. **Dramatic, truthful payoff** (FLOODED, TRAPPED, SNAPPED, DESTROYED), never a neutral noun. Every word literally true to the reel.
- Hero 40–60 % of width, important content in the centre 1080×1350; text out of y<160 and y>1600.
- Rotate **A (`wjh`) → B (`wjh_b`) → C (`wjh_c`)** in WJH posting order; never the same layout twice in a row; check the previous WJH cover first. Circle/arrow allowed **only** on WJH C (`--circle`, `--arrow`, `--key`).
- Choose at phone size. Log all three wordings, frame, layout and reason.

## 17. Post.md

`<keyword>.post.md` contains:
- `## Facebook caption` — short, neutral, dated where relevant.
- **Eight** relevant hashtags.
- `## Engagement comment` — one question or poll for the Page comment (no links).
- Sources — the two event sources plus the mechanism source, with dates.

## 18. Approval in chat

- **No WhatsApp at all (Irfan, 4 Dec 2026).** `tools/wa_send_reel.py` is retired; send no review copies, booked copies or messages.
- The chief asks Irfan for approval **in the Claude chat** with the winning cover, key frames and FB copy path. Book only after Irfan's explicit approval (pilots need his sign-off).

## 19. Queue reconcile and booking

**Windows (MYT, Irfan 3 Dec 2026):** A 20:30–23:30 · B 00:30–03:30 · C 06:30–10:00. WJH uses A–C (E 03:30–06:30 only on a 5/day ramp). Book at the **earliest time ≥ now + 15 min inside an open window**; never skip a window because a slot minute passed; outside every window, book the opening minute of the next one. One reel per window, **≥2.5 h** between WJH posts. Count US days by Eastern date; check the scheduler's zone so you do not convert twice.

Reconcile before each booking and after any timeout:
1. On the Mac, `tools.fb_schedule_reel.call("GET", "me", fields="id,name")` must return `1475508022311252`; check the helper's configured `PAGE`.
2. Read `/<page-id>/scheduled_posts` and `/<page-id>/video_reels`, following pagination in memory.
3. Match slot, keyword/caption and known IDs against `posting-log.md` (if present), CODEX-LOG.md and local receipts. An occupied slot, matching reel or inconclusive read stays on hold. A confirmed existing booking is logged under its original ID.

Book:
```sh
python3 tools/fb_schedule_reel.py "<keyword> fb.mp4" "<keyword>.post.md" "YYYY-MM-DD HH:MM" --thumb "<keyword> thumb.jpg"
```
- Public audience. **No AI label** by default (`--ai-label` only for photorealistic real people or real-event footage). The in-picture `3D illustration` tag stays.
- Capture helper output privately; report only status, times and public IDs. Never print secrets, request URLs, pagination links or raw errors.
- Read back time and zone, cover, identity, video/post IDs. Fix a cover warning on the same ID with `tools/fb_set_thumbnail.py`. WJH has a Page-composer fallback only after a genuine API failure and a confirmed empty slot.

## 20. After release

- Verify the Public permalink; log scheduled, published and commented separately.
- Mac runs `tools/auto_comment.py --pages wjh --window 10 240` (scheduled 21:30 / 02:30 / 09:30 MYT): one Page-authored question/poll per published reel aged 10–240 min, no links. Check for an existing Page comment first; log the comment ID. Story sharing stays paused.
- YouTube: the Mac uploader (`tools/youtube/`) cross-posts each eligible WJH reel once as a Short on the WJH channel, no synthetic-media label. Check Studio and the 09:15 MYT job. Weekly compilation: 6–12 Shorts, 8–12 min, Irfan reviews the theme first.
- Delete intermediates (frame folders, packed blends on Drive) only after FB publication **and** the YT Short are verified. Keep master, FB copy, winning cover, sheets and QC reports.

## 21. Logging

- `CODEX-LOG.md` in MYT: owner, machine, Page, episode, dated slot, style, voice, verdicts, IDs, skips, blocks, cover layout.
- `codex/PRODUCTION-TIME.md`: log each gate timestamp (start/G0, G1, G2 sent/approved, G3 sent/approved, G4 done, final QC, Irfan OK, booked, posted) as it happens; `?` for unknown, `≤` for upper bounds.
- Message the chief only with a stills sheet, a booking report or a block. Update dashboard rows in English on status change (`DASHBOARD-UPDATE.md`).
- No commit or push unless Irfan authorises it.

## 22. Do-not list

- No WhatsApp, no `wa_send_reel.py`.
- No Bar; no literal dominoes; no spoken style labels, narrator questions, "watch/look", ending question, share line or CTA.
- No non-visual stories (elections, ratings, statements); no blame, casualty counts, graphic imagery, invented quotes.
- No consecutive voice repeat; no same cover layout twice in a row; no circle/arrow outside WJH C.
- No pops outside declared cuts; no slow drifts; no stepped states; no grey water.
- No photoreal ME/PBR look; `me_kit.py` and the ME-Gate look are not the WJH look. Do not continue old ME stills or proofs as the look for a new toon episode.
- No second render job on the Mac; no full render inside the Codex sandbox.
- No booking into an occupied or unreconciled slot; no AI label by default.
- Never open, print or commit `.env*` files or secrets; no personal emails in the repo.
