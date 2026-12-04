---
name: self-made-engineer-production
description: Complete A-to-Z production skill for the Self-Made Engineer (SME) Facebook Page — second-person US build-chain reels in Mercer Hollow with Bolts and Torque. SME is currently PAUSED for releases; load this skill first (and only this Page skill) whenever you plan, script, storyboard, build, animate, render, gate, QC, cover, caption or (once Irfan lifts the pause) approve, book, comment on or log an SME reel. It holds every Page rule and every shared house rule as of 4 Dec 2026; reel-3d-quality stays the deep reference.
---

# Self-Made Engineer · production skill (A to Z)

**Status (AGENTS.md, 3 Dec 2026): SME is paused for reel releases.** Keep the workflow ready; do not book or publish until Irfan lifts the pause in chat. Authority: AGENTS.md first; newest dated Irfan rule wins (4 Dec 2026 newest).

## 1. Page identity

| Field | Value |
|---|---|
| Page | Self-Made Engineer (SME) · Page ID `1485761621285655` |
| Audience | US. No Malaysian twists. |
| Language | US English and US units, **second person "you"**. |
| Voice | **Fenrir**, directed as someone watching the test with the viewer. |
| Cast and world | **Bolts and Torque** (approved CC0-upgraded look), work outfits, **Mercer Hollow** continuity. |
| Machine | Dell G15, local `.env`. Mac comments use `.env.page2`. Filenames only; never open them. |
| Watermark | exactly `Self-Made Engineer`, first to last frame. |
| Cadence (when resumed) | ramp 3/day in windows A–C; D and E only on a five-slot plan. |

## 2. Topic source

- One bizarre but **workable build in one location**, in Mercer Hollow, that solves an everyday problem with visible physics (cold shower → rooftop solar collector).
- Take briefs from `codex/TOPIC-BACKLOG.md` and the SME scripts in `page2/scripts/`; keep the story benchmark `page4/STORY-BENCHMARK-MILDLY-ELSEWHERE.md` in mind.
- Write down the question a viewer could ask with sound muted. Pick the ME reference moment that solves a similar storytelling problem (#4 a fix exposing the next constraint, #9 following a moving part, #13 revisiting a familiar cross-section).
- Never idle: CPU prep (facts, script, storyboard) for the next build while the GPU renders.

## 3. Facts and sources

- **Core claim true (3 Dec 2026):** the mechanism, verified with at least one reputable source, recorded in the brief.
- The build, setting, characters and dialogue are fiction and may be dramatized. Never invent quotes from real people.
- Numbers and units on HUDs and labels must match the VO and the source. Recheck time-sensitive claims on posting day.

## 4. Story structure

**Build chain (fixed for SME):**
- In **80–85 s**, show **five distinct problems, six corrective attempts, one visible failed fix**.
- Each fix creates the next "But… / So…". Every "But" or "So" changes something the viewer can see.
- Open on a visible consequence in the first 3 s (showerhead spraying Bolts' hand, his flinch), then track the physical connection to the cause (riser through the ceiling to the collector).
- **Retest with the same load, camera scale and visible marker** as the opening test.
- Finish with the payoff, the gag and a closing statement. **No spoken question, next-build tease or CTA** (1 Dec 2026 rule supersedes the old "tease + question" ending).
- House range 40–150 s; SME target 80–85 s.

## 5. Script rules

1. Voice on frame 1. Hook = one declarative sentence: "If you [act], you have [thing]." Done by ≤4.7 s for a build mission (≤3.5 s otherwise).
2. State a contradiction as fact so the viewer asks.
3. Pivots only: "But [visible symptom]." / "So you [visible action]." every 4–10 s; each loop closes in 1–2 sentences.
4. No structure labels (First snag / The hack / Step two). 5. No "watch / look / notice".
6. No narrator questions; one "Ever…?" analogy allowed after the reveal.
7. One "You see," hinge at 40–80 % after the symptom, with an analogy.
8. Numbers >~10 get a human-scale comparison; name a part when the viewer needs it.
9. 8–15-word sentences; 3.0–3.4 words/s; second person throughout.
10. End: "Congratulations, you just built…" or a sceptic-neighbour gag callback. No spoken question, share line or CTA.

**Script QC (release ≥8/10, hard rules non-negotiable):**
- [ ] Hook from 0.0 s, ≤4.7 s, describes the first image
- [ ] Viewer-made question writable; not asked aloud
- [ ] Payoff answered after 40 %
- [ ] ≥3 pivots; 5 problems, 6 attempts, 1 visible failed fix
- [ ] 0 labels, 0 watch/look
- [ ] 0 narrator questions
- [ ] One "You see," hinge with analogy
- [ ] Numbers human; US units
- [ ] Line craft and pace; "you" throughout
- [ ] Closing statement; same-load retest shown; 80–85 s

## 6. Storyboard and scene plan

Finish script, settings, scene plan and full storyboard before production voice or render.
- Establish location, apparatus and test load together in one readable composition.
- Per line: VO cue, location, subject, travel path, destination, new evidence, transition; animate cause before effect.
- Mark the matched retest: load, measuring mark, camera scale.
- **Cutaway decision per beat** (`pipeline/cutaway/cutlib.py`) or a written reason why the exterior explains it.
- Process shots: stages 0/25/50/75/100 %, contact, debris, frames.
- Phone-size muted review; record version, reviewer, verdict, fixes. Hook or mechanism change reopens review.

## 7. 3D look

ME render/animation quality in every shot; build from `pipeline/quality/me_kit.py` (`page_plates(scene, "SME")`).
- HDRI sky (`kloofendal_48d_partly_cloudy_puresky`, saturation 1.65, background 0.89), sun (0.55, 0.62, −0.62) strength 5, 2.8°, 320 W bounce disk, AgX Medium High Contrast.
- Material contrast and grounded light so the working part reads on a phone; real hand contact.
- Dress the yard/workshop at three distances; two textured depth layers; no grey voids.
- Water: clear turquoise (0.026, 0.42, 0.50), IOR 1.333, moving; groundwater blue/teal.

**Quality checklist:**
- [ ] Geometry: bevels, thickness, no floating parts, screws/seams/welds/cables/labels/grime
- [ ] Materials: PBR variation, correct IOR, subsurface on skin, no toy plastic
- [ ] Lighting: HDRI + GI, key/fill/rim, contact shadows, AgX
- [ ] Camera: 35–50 mm, DOF, eased, motion blur
- [ ] Animation: eased, overlapping, hands on tools
- [ ] Before/after tests share load, scale and marker
- [ ] HUD numbers and units correct

## 8. Characters and assets

- **Bolts and Torque stay** (they are SME's own approved characters, not Bar). **Bar is retired on every Page (4 Dec 2026)**; extra people are stock humans from Mixamo/Quaternius/CC0 with varied faces and outfits.
- Bolts uses Quaternius standing/walking motions; check grip on props and feet on the floor. Retarget skinless Mixamo FBX from `assets/mixamo/anims/`; no T/A-pose on first/contact/last frames.
- Stock first: `ASSET-PLAN.md` → `library.json` → `assets/cc0/`. Missing asset: download without asking (Poly Haven, Kenney, Quaternius, ambientCG, Poly Pizza CC0, Mixamo); log in `assets/CREDITS.md`, ASSET-PLAN, CODEX-LOG. Keep ≥30–35 GB free. Save passed reference frames per repeating set for cross-laptop matching.

## 9. Animation SOP

**Fast motion (4 Dec 2026):** a mechanical cycle takes 0.5–1.5 s; speed machines 2–4× if needed; stages ≤1.5 s; no slow drifts; eased, no pops; readable at 4 fps.

1. Module from `pipeline/blender/anim_lib/REGISTRY.md` (`machine/pump`, `flow/liquid_level`, `break/crack`, `fx/xray_fade`…).
2. Stages, frames, contact, debris; `build(scene, target, first, last, registry=timeline, ...)`, one `CutRegistry`.
3. Continuous eased 0→1 progress; no stepped states.
4. Visibility/CONSTANT keys only on declared cuts/whips/occlusions in `gate-plan.json`.
5. Material changes at contact on the same frame; debris with gravity; recoil, follow-through; bake physics.
6. Missing module → build, test alone, pass gates, register.

**Gates (repo root; Dell uses the local venv Python):**
```sh
.venv/bin/python pipeline/quality/anim_lint.py "$builder" --cuts "$episode/gate-plan.json"
.venv/bin/python pipeline/quality/anim_lint.py --blend "$episode/scene.blend" \
  --cuts "$episode/gate-plan.json" --report "$episode/gate-3a.json"
.venv/bin/python pipeline/quality/smoothness_qc.py "$episode/animatic.mp4" \
  --first-frame 1 --fps 30 --cuts "$episode/gate-plan.json" --report "$episode/gate-3b.json"
ffmpeg -v error -ss "$shot_start" -t "$shot_seconds" -i "$episode/animatic.mp4" \
  -vf "fps=4,scale=135:240,tile=8x1" "$episode/S04-strip-%02d.jpg"
```
3a: resolve every flagged key. 3b: fix every POP/DEAD. 3c: 4 fps strip per process shot vs ME window, chief review.

## 10. Camera

- 35 mm wide, ~40 mm travel, 45–50 mm contact; new mark every 3–3.5 s; no still run >1.5 s; two depth layers in holds.
- Follow the moving part to its destination; move close or cut away when an internal detail explains the result; return to the established angle for tests.
- Cut or move only when the viewer needs new information. Lock the angle when a before/after result is measured.
- SME pattern: shower hits hand → Bolts reacts → follow the riser through the ceiling → arrive at the collector.

## 11. Voice and TTS

- Fenrir; short spoken phrase per action, stress the word that points to the change, leave room to see the result. Time the edit to the recorded take.
- Speech joins 0.3–0.4 s; fix pauses >1.2 s. Voice clear in mono.
- Ambience bed + SFX via `pipeline/quality/sfx.py`, ducked; contact sound on the frame parts meet.

## 12. Captions and watermark

- Short verbatim **white phrases lower-middle**, clear of hands, gauges and Facebook UI, timed to the voice.
- `Self-Made Engineer` in the compositor on every frame of both encodes; check first/last frames.

## 13. Render

- EEVEE default: RT + fast GI, AgX, motion blur, 48 spp (32–64), 30 fps, 1080×1920; animatic ~16 spp.
- Cycles only on hero close-ups, ≤10 % of frames, cut-to-cut ranges listed in the preflight; A/B first. Inspect denoised motion on working parts.
- Dell: OptiX then CUDA, Dell render profile. Laptops may run several jobs (4 Dec 2026); **combined VRAM ≤3.6 GB of 4 GB** — check `nvidia-smi`; else CPU or queue. Full Access granted by Irfan in the local session.
- RunPod only if the chief assigns it (`pipeline/quality/REMOTE-RENDER.md`, always `--max-usd`).

## 14. ME-Gate G0–G4 + QC

| Gate | Builder does | Chief checks |
|---|---|---|
| G0 | ME quality reference per beat in `REF-PACK.md` (reel, timestamp, quality, our action, pass test); mechanism source. | — |
| G1 | Script ≥8/10, panels, shot list, retest marks, assets, engine ranges. | Facts, chain count |
| **G2 STOP** | 540×960 EEVEE stills per beat beside ME refs + 4 fps proofs. | Look, contact, hook |
| G3 | Voiced 540×960 animatic; 3a/3b/3c. | Motion, timing |
| G4 | 1080×1920 render. | Counts, device |
| **QC STOP** | Assembly; master + FB copy. | Final verdict |

Dell sends sheet + brief privately to the Mac; Mac Codex runs:
```sh
.venv/bin/python tools/vision_qc.py --sheet "$sheet" --script "$brief" --page sme
.venv/bin/python tools/chief_review.py --gate "$gate" --sheet "$sheet" --brief "$brief" --page sme --vision-report "$vision_report"
```
`$gate` = `g2`|`g3`|`final`. Send the chief only the CHIEF-DRAFT line and sheet path.

**Common STOP checklist:**
- [ ] Hook names what happened by 3 s on mute
- [ ] One site; each beat adds evidence; failed fix visible
- [ ] Real episode frames; textured depth; no grey voids
- [ ] Bolts/Torque in contact with tools; no bind pose
- [ ] Before/after retest matches load, scale, marker
- [ ] Numbers/units correct; captions clear; exact watermark
- [ ] Three true, dramatic cover hooks; layout turn recorded

## 15. Final QC

- [ ] `pipeline/qc_duration.py`, `qc_v2.py`, `qc_full.py`, `page2/tools/qc_oneshot.py` (no hard cut outside planned moves; no hold >10 s)
- [ ] ffprobe each video stream: 1080×1920, **40–150 s** (target 80–85 s), full hook and payoff
- [ ] FB copy **HEVC <10 MB**
- [ ] Every sheet (1 frame / 2 s) viewed; full listen; opening re-checked muted
- [ ] Vision QC on final sheet

Fix vs skip (Irfan, 24 Nov 2026): fix facts, typos/numbers incl. HUD units, broken/black/frozen frames, flicker, audio glitches, pauses >1.2 s, unreadable text, policy, caption/label faults, one-shot breaks. Log only: <1 s artifacts, Whisper errors, 0.75–1.2 s pauses, cosmetics.

## 16. Thumbnail

- `tools/render_hero_frame.py <episode_dir> <beat> <frame>` → `tools/make_thumbnail.py <hero> "<keyword> thumb.jpg" --setup "…" --payoff "…" --style sme|sme_b|sme_c`.
- Three hooks, 4–8 words, dramatic true payoff; hero 40–60 % width; centre 1080×1350.
- Rotate **A `sme` → B `sme_b` (graph paper poster) → C `sme_c` (caption + tag, `--sticker`)**; never repeat consecutively; no circles/arrows.

## 17. Post.md

`<keyword>.post.md`: `## Facebook caption`, relevant hashtags, `## Engagement comment` (question/poll, no links), sources.

## 18. Approval in chat

No WhatsApp (4 Dec 2026); `wa_send_reel.py` retired. Dell sends FB copy + cover + receipt privately to the Mac; the chief asks Irfan in the Claude chat. While paused, approval does not authorise booking unless Irfan also lifts the pause.

## 19. Queue reconcile and booking

**Windows (MYT):** A 20:30–23:30 · B 00:30–03:30 · C 06:30–10:00 · D 10:00–12:30 · E 03:30–06:30. SME ramp uses A–C (old 20:30 / 01:00 / 08:00); the five-slot plan adds E (old 05:00) and D (old 10:00). Earliest time **≥ now + 15 min** inside an open window; one per window; **≥2.5 h** apart; outside windows, the next opening minute. Honour individually booked slots and real Dell capacity.

Reconcile on Dell: `tools.fb_schedule_reel.call("GET", "me", fields="id,name")` must return `1485761621285655`; page through `scheduled_posts` and `video_reels`; match against the SME build log, CODEX-LOG, receipts; hold uncertain slots.

```sh
python3 tools/fb_schedule_reel.py "<keyword> fb.mp4" "<keyword>.post.md" "YYYY-MM-DD HH:MM" --thumb "<keyword> thumb.jpg"
```
Public; **no AI label** unless photoreal real people (`--ai-label`). Read back; repair covers with `tools/fb_set_thumbnail.py`.

## 20. After release

- Verify the Public permalink. Mac: `tools/auto_comment.py --pages sme --window 10 240` at 21:30/02:30/09:30 MYT; `page_comment.py` and one-offs must not overlap it.
- YouTube Short on the SME channel via the Mac uploader, once, no synthetic label.
- Delete intermediates only after FB and YT Short are verified; keep master, FB copy, cover, sheets, QC.

## 21. Logging

`CODEX-LOG.md` (MYT): owner, machine, episode, slot, verdicts, IDs, skips, blocks, pause status. `codex/PRODUCTION-TIME.md`: every gate time. Message the chief only with a sheet, booking report or block. No commit/push without authorisation.

## 22. Do-not list

- Do not book or publish while the pause stands.
- No WhatsApp; no Bar; no spoken ending question, next-build tease or CTA.
- No multi-site builds; no retest with a different load, scale or marker.
- No pops, slow drifts or stepped states; no Cycles >10 %; no VRAM >3.6 GB combined.
- No AI label by default; never open, print or commit `.env*` files.
