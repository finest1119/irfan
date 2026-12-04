---
name: everyday-decoded-production
description: Complete A-to-Z production skill for the Everyday Decoded (ED) Facebook Page — original 3D "how it really works" reels for a US audience, built on topics and structures from 500K+ Mildly Elsewhere and World Decoded reels. Load this skill first (and only this Page skill) whenever you pick an ED topic, verify the mechanism, write or score a script, storyboard, build or animate the Blender scene, render (local or RunPod), run ME-Gate G0–G4 and final QC, make the cover, write the post.md, ask for approval, reconcile the queue, book, comment, cross-post to YouTube or log an ED reel. It holds every Page rule and every shared house rule as of 4 Dec 2026; reel-3d-quality stays the deep reference.
---

# Everyday Decoded · production skill (A to Z)

Authority: AGENTS.md wins over this file; within the sources the newest dated Irfan rule wins (4 Dec 2026 rules are newest). Deep references are linked; every rule you must follow is written here.

## 1. Page identity

| Field | Value |
|---|---|
| Page | Everyday Decoded (ED; formerly Beyond Measure) · Page ID `1379706781903422` |
| Audience | US. No Malaysian references, places or units. |
| Language | US English and US units; full technical names on first use. |
| Voice | **Sadaltager**. Recurring character: **the Spark**. |
| Machine | Asus ROG (local `.env`). Mac posts comments with `.env.page3`. Filenames only; never open them. |
| Watermark | exactly `Everyday Decoded` (watermark text "Everyday Decoded"), first to last frame. |
| Cadence | one reel per window, windows A–D (section 19). |

## 2. Topic source

- **No current issues (Irfan, 4 Dec 2026).** Topics come only from Mildly Elsewhere and World Decoded reels with **500K+ views**: `codex/calendar-30/ED-REFS-500K.md` (47 reels) and the planned rows of `codex/calendar-30/ED.csv` (`title`, `format` = reference structure, `visual` = reference topic, `source` = reference reel URL).
- Take the reference's **topic and structure**, change the story a little (new setting, object, characters, numbers), and make everything ourselves: script, 3D, shots, words.
- **Never reuse their footage, frames or narration** (Facebook originality rules). Reference frames stay private for comparison.
- A good ED topic: a recognisable situation with a surprising consequence and a mechanism that needs at least two causal steps. Rejected level: kitchen timers, staplers, automatic umbrellas. Rewording a basic "how does X work" does not fix a weak premise.
- When idle, take the next planned ED.csv row (never-idle rule); do CPU prep for the next reel while the GPU renders.

## 3. Facts and sources

- **Core claim must be true:** the mechanism. Verify mechanism **and units with two reputable sources** (meets both the ED rule and the 3 Dec one-source floor). Record what each source supports.
- Everything around the mechanism may be dramatized or fictional: the house, street, car, people, dialogue. Never invent casualties, blame or quotes from real people.
- In comparisons, write which variables are held constant and which intervention changes. Make hypothetical outcomes clearly hypothetical when the real outcome is revealed.
- Mark reconstructed scenes `3D illustration` where the brief asks. Recheck time-sensitive facts on posting day.

## 4. Story structure

**The structure follows the reference reel (Irfan, 4 Dec 2026).** Use the ED.csv `format` key:

| Key | Shape |
|---|---|
| chain | problem chain: attempt → consequence → next obstacle (But/So), matched retest as proof. Water Tower uses this. |
| rewind | incident first → rewind to the cause → hidden mechanism → replay the outcome from an informative angle. |
| compare | contrasting outcomes under the same conditions; hold the variables constant. |
| puzzle | perspective puzzle: the impossible-looking view, then the angle that resolves it. |
| scale | familiar unit → extraordinary whole. |
| process | hidden process / step-by-step build: simple working model, its limit, add the next part, replay with it engaged, end wide on the whole system. |

- **Every reel opens on a strong visual hook in 0–3 s** that reads with sound off: a striking action, consequence, comparison or mystery (an engine hitting the ground; a loose wheel entering the stands).
- Pair the opening image with the question it raises and the ending image with the answer. Show the viewer what resolves the opening question.
- Change a visible condition every 4–10 s. End on a statement over the answer image; returning to the opening frame is optional.
- Duration 40–150 s; ED has no fixed target. A single-mechanism explainer still needs ≥40 s: add a setup beat and a consequence beat, never filler.
- Water Tower example: strong stream turns weak at the same open faucet → track upstream to the elevated tank; the matched pitcher test shares tap, pitcher, camera, timer, pump setting and demand.

## 5. Script rules

Mandatory (`research/SCRIPT-RULES.md`, 1 Dec 2026):
1. Voice on frame 1. Hook = ONE declarative sentence about what is on screen, done by ~3.5 s ("This [thing] just [did X]."). No opening question.
2. State a contradiction as fact so the viewer asks.
3. Move only by "But [visible symptom]." / "So [visible action]." every 4–10 s; close each loop in 1–2 sentences.
4. No spoken structure labels. 5. No "watch / look / notice / here's the trick".
6. No narrator questions; at most one "Ever…?" analogy after the reveal.
7. One "You see," mechanism sentence at 40–80 %, after the symptom, with an everyday analogy.
8. Every number above ~10 gets a human-scale comparison; name a part when it is needed, full technical name first time.
9. Sentences 8–15 words; 3.0–3.4 words/s measured.
10. Closing statement ("That's why…"); no spoken question, share line or CTA. Engagement question only in the Page comment.

**Script QC (1 point each; release ≥8/10, hard rules non-negotiable):**
- [ ] Hook sentence from 0.0 s, ≤3.5 s, describes the first image
- [ ] Viewer-made question writable; narrator never asked it
- [ ] Hook mystery answered on screen after 40 % and before the closing line
- [ ] ≥3 But/So pivots, no gap >~10 s
- [ ] 0 labels, 0 watch/look
- [ ] 0 narrator questions (one "Ever…?" allowed)
- [ ] One "You see," hinge at 40–80 % with analogy
- [ ] Numbers made human; US units; technical names
- [ ] 8–15-word sentences; 3.0–3.4 words/s
- [ ] Closing statement; 40–150 s
- [ ] Structure matches the reference row; no reused wording from the reference narration

## 6. Storyboard and scene plan

**Production order (Irfan, 4 Dec 2026):** Confirm the written script, settings and written storyboard first. Do **not** render stills yet. Record the production voiceover from that confirmed script. Then make the G2 stills timed to the locked VO. Then animate G3 from those stills and that VO, then G4. If the script changes after the VO exists, re-record the VO before new stills or animation. Written panels are not stills. Written script, settings, scene plan and written storyboard still have to be confirmed before that VO.
- Write each voice line beside its visible evidence. Per row: VO cue, location, start subject, travel path, destination, new evidence, transition.
- Opening state, change and consequence are separate panels; the last panel answers the first.
- **Cutaway decision per beat:** hidden mechanism → CUTAWAY (section, x-ray/glass, peel-away via `pipeline/cutaway/cutlib.py`), otherwise write why the exterior explains it.
- Each process shot: stages 0/25/50/75/100 %, contact point, debris, duration in frames. Treat frame counts as estimates until the VO is locked, then retime them to that take.
- Watch 0–3 s muted at phone size: record the hook timestamp, what is visible and the question it creates. Record version, reviewer, verdict, fixes. A change to hook or mechanism reopens the review.
- Deep reference: `research/mildly-elsewhere-13/PANDUAN-PRODUKSI.md`, `KAJIAN.md`, `bukti-kamera.jpg`.

## 7. 3D look

ME render and animation **quality** in every shot (Pool Pop is the house model). Cutaways whenever they explain ("cantik"), not mandatory.

Build from `pipeline/quality/me_kit.py` in Blender 5.3 (`Library()`, `set_format`, `use_eevee`, `world_sky`, `sun_and_fill`, `camera_rig`, `camera_mark`, `page_plates(scene, "ED")`).
- Sky: `kloofendal_48d_partly_cloudy_puresky`, saturation 1.65, background 0.89; carry textured ground to a tree line or skyline.
- Sun (0.55, 0.62, −0.62), strength 5, RGB (1, 0.93, 0.82), 2.8°; 320 W 4 m bounce disk. AgX Medium High Contrast; dark inserts eased to −0.40 … −0.78 EV.
- Materials (box-projected, blend 0.18, bump 0.29): asphalt `asphalt_pit_lane` 2 m; soil `coast_sand_01` 1.55 m; concrete `concrete_floor_01` 1.15 m; grass `leafy_grass` 1.15 m.
- Clear water: turquoise (0.026, 0.42, 0.50), roughness 0.13, transmission 0.55, IOR 1.333, moving surface and rings. **Groundwater must read as water: blue/teal (0.025, 0.30, 0.36)**, never grey.
- Density: Pool Pop yard = two houses, four chairs, three palms, fourteen shrubs, sixteen distant canopies, fence, ladder. Frame out empty lawn/sky.

**Quality checklist:**
- [ ] Geometry: bevels, thickness, nothing floating, secondary detail (screws, seams, welds, cables, labels, grime)
- [ ] Materials: PBR variation (dirt, wear, roughness, damp), correct IOR, subsurface on skin/leaves, no toy plastic
- [ ] Lighting: HDRI + GI, key/fill/rim, contact shadows, AgX
- [ ] Camera: 35–50 mm, DOF, eased moves, motion blur
- [ ] Animation: eased, overlapping, real contact
- [ ] Ground to horizon; cloud-depth sky; wides with life and scale
- [ ] Water moves and reflects; groundwater blue/teal
- [ ] Numbers/markers match the VO

## 8. Characters and assets

- **Bar retired on every Page (4 Dec 2026).** Use stock humans from Mixamo/Quaternius/CC0, varied faces and US-appropriate work or casual outfits, plus the Spark where the brief uses it.
- Retarget skinless Mixamo FBX (`assets/mixamo/anims/`) to the dressed rig (Pool Pop: Quaternius UBC Standard, Mixamo Idle for spine/head, two-bone wrist IK). Plant feet, pin hands, no T/A-pose on first/contact/last frames.
- Stock first: `pipeline/quality/ASSET-PLAN.md` → `library.json` (Poly Haven 2k) → `assets/cc0/`. Missing asset: download without asking from Poly Haven, Kenney, Quaternius, ambientCG, Poly Pizza (CC0), Mixamo; log in `assets/CREDITS.md`, ASSET-PLAN and CODEX-LOG. Model only when no CC0 source has it. Keep ≥30–35 GB free.

## 9. Animation SOP

**Fast motion (4 Dec 2026):** one mechanical cycle 0.5–1.5 s on screen; speed real machines 2–4× if needed; each stage ≤1.5 s; no slow drifts or long holds unless the VO makes that point; eased, no pops; readable in a 4 fps strip.

**Self-assembly builds (Irfan, 4 Dec 2026):** anything built or any process running assembles itself, Agro Buff style: parts fly or slide in, get fastened, the result works; each part lands in 0.5–1.5 s, eased, no pops. No human model does the building; a human may stand idle or react to one side, or be left out. No hand/IK contact rigs for build steps.

1. Module from `pipeline/blender/anim_lib/REGISTRY.md` (`flow/liquid_level`, `flow/groundwater_seep`, `machine/pump`, `rigid/uplift`, `break/crack`, `fx/xray_fade`, `remove/dig`, `fill/gravel_pour`, `weather/rain`…).
2. Stages 0/25/50/75/100 %, frames (visible s × 30, round up; Pool Pop's 1.8 s rise = 54 intervals), contact, debris. `build(scene, target, first, last, registry=timeline, ...)`, one `CutRegistry` per reel.
3. Continuous 0→1 eased progress changing every frame; no stepped states.
4. Visibility/CONSTANT keys only on declared cuts, whips or occlusions in `gate-plan.json`.
5. Material changes at the contact point on the same frame; debris with gravity; recoil, overshoot, follow-through; bake physics.
6. Missing module → build, test alone vs the ME window, pass 3a/3b, 3c review, register. No custom pops.

**Gates (repo root; Windows: use the local venv Python):**
```sh
.venv/bin/python pipeline/quality/anim_lint.py "$builder" --cuts "$episode/gate-plan.json"
.venv/bin/python pipeline/quality/anim_lint.py --blend "$episode/scene.blend" \
  --cuts "$episode/gate-plan.json" --report "$episode/gate-3a.json"
.venv/bin/python pipeline/quality/smoothness_qc.py "$episode/animatic.mp4" \
  --first-frame 1 --fps 30 --cuts "$episode/gate-plan.json" --report "$episode/gate-3b.json"
ffmpeg -v error -ss "$shot_start" -t "$shot_seconds" -i "$episode/animatic.mp4" \
  -vf "fps=4,scale=135:240,tile=8x1" "$episode/S04-strip-%02d.jpg"
```
3a: resolve every flagged key. 3b: fix every POP/DEAD at default thresholds. 3c: each process strip vs its ME window for the chief; reopen if timing changed before G4.

## 10. Camera

- 35 mm wide, ~40 mm travel, 45–50 mm contact; f/7.1; moving focus target.
- New mark every 3–3.5 s; no still run >1.5 s; two textured depth layers in a hold; follow the moving object; settle before impact.
- Keep a recognisable landmark through scale changes and cutaways; show the hidden part at the instant it matters. Let the audience inspect the result.
- Honour ED Track A angles. ED pattern: strong flow turns weak → down the pipe under the street → past the neighbour's branch → up to the tower; paired pitcher test as proof.
- For a matched retest, lock load, scale, marker and viewpoint. Deep reference: `research/mildly-elsewhere-13/ARAHAN-KAMERA.md`.

## 11. Voice and TTS

- Sadaltager, US English. Generate after the written script and written storyboard are confirmed, and **before** any G2 stills. Time stills, narration, sound and edit to the recorded take. If the script changes after this VO, re-record it.
- Speech joins 0.3–0.4 s; fix pauses >1.2 s. Carry a causal phrase across a move; time the next phrase to the first evidence on arrival.
- Ambience bed + scene SFX via `pipeline/quality/sfx.py`, ducked under the voice; contact SFX on the contact frame.

## 12. Captions and watermark

- Short verbatim phrases **top-centre (~25 %, as Pool Pop), current word amber**, timed to the recorded voice.
- Clear of gauges, arrows, hands, faces, Facebook UI; separate bands for labels, Page name and tag.
- `Everyday Decoded` once in the compositor across every frame of both encodes; check first and last decoded frames.

## 13. Render

- **EEVEE default:** ray tracing + fast GI, AgX, motion blur (shutter 0.35), 48 spp (32–64), 30 fps, 1080×1920; animatic ~16 spp at 540×960.
- **Cycles** (adaptive, OIDN; ~64 spp animation, 128–256 hero stills) only on hero water/glass/material close-ups, **≤10 % of frames**; ranges start-inclusive/stop-exclusive, each starting and ending on a cut or whip, listed in the preflight; A/B one still first. Pool Pop: [1716, 1754) + [1930, 2043) = 6.75 %.
- **Asus:** OptiX then CUDA. Laptops may run several jobs at once (4 Dec 2026) but keep **combined VRAM ≤3.7 GB (fill to it, ~0.3 GB headroom; extra jobs run on CPU in parallel) of 4 GB** (≤3 GB per job): check `nvidia-smi` before starting another; if it won't fit, run it on CPU or queue it. Irfan grants Full Access in the local session.
- **RunPod allowed for ED** (`tools/runpod_render.py`, `pipeline/quality/REMOTE-RENDER.md`):
  - Pack the blend (`bpy.ops.file.pack_all()`), upload via Drive (`--blend-url`) where possible; heavy outputs to `~/Renders`.
  - Hybrid: `--engine eevee --cycles-ranges <json>`; dry-run first with `--dry-run --est-*`.
  - Always set `--max-usd`; `--cloud-schedule auto` (rounds C,C,C,S then 2C+1S). GPUs 4090 → 4080 → 3090 → A5000 → 5090; 3-GPU pod first, then singles. Never A100/H100/H200/B200/B300.
  - An empty round waits 5 min (`--retry-every 300 --max-wait-min 180`); do not stop to ask.
  - Confirm pod termination; on `COULD NOT CONFIRM TERMINATION` kill it in the console. Log pod time and $ in CODEX-LOG.

## 14. ME-Gate G0–G4 + QC

| Gate | Builder does | Chief checks |
|---|---|---|
| G0 | Reference row + our changed story; `REF-PACK.md` row per beat (ME reel + timestamp, quality to match, our action, phone-size test); verify mechanism. | — |
| G1 | Script ≥8/10, settings, written panels, shot list, marks, stages, assets, engine ranges. No stills. Mark clocks as estimates until the VO is locked. | Facts, hook, payoff |
| **G2 STOP** | Only after the production VO is locked. 540×960 EEVEE stills from the episode scene, ≥1 per beat, timed to that VO, beside ME refs at equal size + 4 fps proofs. | Look, contact, hook muted, stills match the VO |
| G3 | From the locked stills and VO: voiced 540×960 animatic ~16 spp; 3a/3b; 3c strips. | Motion, timing, picture matches VO |
| G4 | 1080×1920 render; bake, pack, resume valid frames. | Counts, device, ranges |
| **QC STOP** | Full assembly; master + FB copy. | Final sheets, cover, verdict |

Laptop sheets + brief go privately (Drive) to the Mac; Mac Codex runs:
```sh
.venv/bin/python tools/vision_qc.py --sheet "$sheet" --script "$brief" --page ed
.venv/bin/python tools/chief_review.py --gate "$gate" --sheet "$sheet" --brief "$brief" --page ed --vision-report "$vision_report"
```
`$gate` = `g2` | `g3` | `final`. Resolve vision blockers first; send the chief only the CHIEF-DRAFT verdict line and sheet path; on API failure log the block and keep the gate.

**Common STOP checklist:**
- [ ] Hook reads on mute; source notes support the mechanism
- [ ] One physical path; each beat adds evidence; single explanation timed
- [ ] Real episode frames; ground to horizon; cloud sky
- [ ] Wides with scale, life, grounded geometry
- [ ] Water moves/reflects; groundwater blue/teal
- [ ] People in clothing, retargeted, in contact
- [ ] Numbers and markers agree; captions clear; exact watermark
- [ ] Three true, dramatic cover hooks; layout turn recorded

G2 also: labelled beat stills beside timestamped ME refs; matched-retest load/marker/scale identified; report names sheet, builder, voice status, fixes, vision result.

## 15. Final QC

- [ ] G2 conditions and 3a/3b/3c cleared
- [ ] `pipeline/qc_duration.py`, `pipeline/qc_v2.py`, `pipeline/qc_full.py` (+ `page2/tools/qc_oneshot.py` for a one-shot plan); save reports
- [ ] ffprobe each **video stream** of master and FB copy: 1080×1920, fps, frames, **40–150 s**, full hook and payoff
- [ ] FB copy **HEVC <10 MB**
- [ ] Every sheet at 1 frame / 2 s viewed; full listen-through; first/last watermark; 0–3 s re-checked muted on the finished cut
- [ ] Vision QC on the final sheet; log measured duration with the visual payoff

Fix: factual errors, typos/numbers, black/frozen/broken frames, flicker, audio glitches, pauses >1.2 s, illegibility, policy, caption/cover/label faults. Log only: <1 s artifacts, harmless Whisper errors, 0.75–1.2 s pauses, cosmetics.

## 16. Thumbnail

- `tools/render_hero_frame.py <episode_dir> <beat> <frame>` → `tools/make_thumbnail.py <hero> "<keyword> thumb.jpg" --setup "…" --payoff "…" --style ed|ed_b|ed_c`. Two variants, choose at phone size.
- Three hooks; 4–8 words; dramatic true payoff ("ONE POOL RUINED", not "ONE POOL ROSE"). Hero 40–60 % width; centre 1080×1350; text out of y<160, y>1600.
- Rotate **A `ed` → B `ed_b` (cream, torn edge) → C `ed_c` (labelled diagram, `--callout "x,y:LABEL"` naming real parts)** in ED posting order; never repeat consecutively. No circles/arrows.
- Log the three wordings, frame, layout, reason.

## 17. Post.md

`<keyword>.post.md`: `## Facebook caption`, relevant hashtags, `## Engagement comment` (one question/poll, no links), sources (two mechanism sources). No reference-reel credit lines that copy their wording.

## 18. Approval in chat

No WhatsApp (4 Dec 2026); `tools/wa_send_reel.py` is retired. Asus sends FB copy + cover + receipt privately (Drive) to the Mac. The chief asks Irfan in the Claude chat (cover + key frames). Book only after approval.

## 19. Queue reconcile and booking

**Windows (MYT):** A 20:30–23:30 · B 00:30–03:30 · C 06:30–10:00 · D 10:00–12:30 (E 03:30–06:30 only for a 5/day ramp). ED uses **A–D**. Book at the earliest time **≥ now + 15 min inside an open window**; never skip a window for a missed minute; outside all windows, the opening minute of the next. One reel per window, **≥2.5 h** apart. Count by Eastern date; check the scheduler zone.

Reconcile (Asus, ED identity): `tools.fb_schedule_reel.call("GET", "me", fields="id,name")` must return `1379706781903422`; check `PAGE`; page through `/<page-id>/scheduled_posts` and `/<page-id>/video_reels`; match slot, caption, IDs against the ED build/booking log, CODEX-LOG and receipts. Hold occupied/uncertain slots; log existing bookings under their original ID.

```sh
python3 tools/fb_schedule_reel.py "<keyword> fb.mp4" "<keyword>.post.md" "YYYY-MM-DD HH:MM" --thumb "<keyword> thumb.jpg"
```
ED books via Graph, Public, **no AI label** (`--ai-label` only for photoreal real people). Report only status, times, public IDs. Read back time, zone, cover, IDs; repair a cover with `tools/fb_set_thumbnail.py` on the same ID.

## 20. After release

- Verify the Public permalink; log scheduled/published/commented separately.
- Mac: `tools/auto_comment.py --pages ed --window 10 240` at 21:30 / 02:30 / 09:30 MYT; one Page question per reel aged 10–240 min, no links; check existing comment; log ID.
- YouTube Short on the ED channel via the Mac uploader, once, no synthetic label; weekly compilation 6–12 Shorts, 8–12 min, theme reviewed by Irfan.
- Delete packed blends/frame folders only after FB publication and the YT Short are verified; keep master, FB copy, cover, sheets, QC.

## 21. Logging

- `CODEX-LOG.md` (MYT): owner, machine, episode, reference row, dated slot, verdicts, IDs, RunPod cost, skips, blocks.
- `codex/PRODUCTION-TIME.md`: each gate timestamp as it happens (laptops put them in G-reports; the Mac copies them in).
- Message the chief only with a sheet, booking report or block. No commit/push without Irfan's authorisation.

## 22. Do-not list

- No current-issue topics; no topics outside ED-REFS-500K/ED.csv; never reuse reference footage, frames or narration.
- No Malaysian references; no WhatsApp; no Bar.
- No narrator questions, labels, "watch/look", ending CTA; no grey groundwater.
- No pops, stepped states or slow drifts; no Cycles >10 %; no VRAM over 3.7 GB (fill to it, ~0.3 GB headroom; extra jobs run on CPU in parallel) combined.
- No RunPod without `--max-usd`; no A100/H100-class GPUs; never upload `.env*` files.
- No booking unreconciled slots; no AI label by default; never open or print `.env*`.
