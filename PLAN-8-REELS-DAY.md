# Plan: 8 reels/day on 3 machines, no RunPod (Irfan, 3 Dec 2026)

Replaces the daily targets in PLAN-9-REELS-DAY.md. **KBD and SME are paused** (no work at all). Dell and Asus are OFF until the chief asks Irfan to switch them on.

## Execution strategy (chief, 3 Dec 2026, for Irfan's approval before lifting the pause)
**Who does what.** Codex does all heavy work on every machine: topic research, facts, script, voice, shot list, scene build, gates, render launch, assembly, fixes. Claude (Mac chief) only plans, decides and checks quality at two points per reel. A cheap Claude API pre-screen (`tools/vision_qc.py`, ~$0.10/reel from the $100 credits) runs first; the chief looks only at the sheet plus that report, so chief turns stay thin.

**Phase A on all three machines at once (no RunPod unless a machine fails).** Each machine builds one Page template to the ME standard, so all three Pages can enter Phase B together:
| Machine | Phase A job (Codex builds) | Then Phase B |
|---|---|---|
| Asus | ED v2 template: Pool Pop pipeline + ME look pass (Poly Haven detail assets, textured ground, AO/contact shadows, Mixamo character motion, blue groundwater, dramatic cover) | ED 3/day |
| Dell | DBT pilot on the new strategy: #1 "Kabel Jambatan Pulau Pinang" (BM v2 voice) | DBT 2 + ED 1/day |
| Mac | WJH template on a visual-event story (chief renders detached; Codex cannot run Blender in the Mac sandbox) | WJH 2/day |

**Two chief checkpoints per reel:** (1) G2 storyboard sheet vs ME refs, (2) final 1-frame/2-s sheet. Both after `vision_qc.py` (laptops send sheets; the Mac runs the API). Codex fixes and resubmits; the chief never edits scenes.
**Ramp:** day 1 = 3 pilots (one per Page). Irfan approves each → that Page goes to Phase B the next day. Target 8/day from about day 3–4.
**Irfan actions:** switch on Dell + Asus and grant Full Access; approve the DBT calendar; create the DBT YouTube channel.

## Two phases
| Phase | When | Rendering | Goal |
|---|---|---|---|
| **A: Reach the ME standard** | now | **RunPod** (+ Mac), laptops off | One reel per Page (ED, WJH, DBT) passes Irfan's review. That reel becomes the Page **template**: approved builder, anim_lib modules, look/grade, camera grammar, SFX bed, cover layout. |
| **B: Mass production** | after Irfan approves each Page template | **Mac + Dell + Asus only**, no RunPod | 8 reels/day on Facebook, all cross-posted as YouTube Shorts. |

A Page enters Phase B on its own once its template passes; the others stay in Phase A.

## Phase B daily output
| Page | FB reels/day | Slots (MYT) | Machine (render + assemble + book) |
|---|---|---|---|
| ED | 4 | 01:00, 06:00, 09:00, 20:30 | **Asus 3 + Dell 1** |
| WJH | 2 | 21:00, 08:00 (next date) | **Mac 2** (needs same-day news research, chief on Mac) |
| DBT | 2 | one in 09:00–13:00, one in 18:30–21:00 | **Dell 2** |

## Render capacity (bench, 100 frames, EEVEE 48 spp, 1080×1920)
| Machine | s/frame | Hours per ~2,400-frame reel (+20 % for ≤10 % Cycles) | Reels/day planned | GPU hours/day |
|---|---|---|---|---|
| Mac M2 Pro | 7.94 (pool-pop actual ~3.5) | ~6.4 | 2 (WJH) | ~13 |
| Dell RTX 3050 Ti | 4.66 | ~3.7 | 3 (DBT 2 + ED 1) | ~11 |
| Asus RTX 3050 | 5.28 | ~4.2 | 3 (ED) | ~13 |

About 55 % of the 24 h is used, leaving headroom for one re-render per machine per day. Rendering is not the bottleneck. The bottlenecks are scene building and chief review, so Phase B depends on the Phase A templates (anim_lib reuse, one builder per Page).

## One reel's pipeline (each machine, overlapping: CPU prep of reel N+1 while the GPU renders reel N)
1. **Topic + facts** (CPU, Codex): from `codex/TOPIC-BACKLOG.md`. WJH topics come from the Mac's morning news research. Two sources per claim.
2. **Script** (SCRIPT-RULES 10-point ≥8) → **voice** (Gemini TTS + Whisper align) → **G1 shot list** timed to the voice.
3. **Build** from the Page template builder + anim_lib → gates 3a/3b (automatic).
4. **G2 stills sheet** → chief review (one contact sheet per reel, thin turn).
5. **G4 render** overnight/daytime on the local GPU (one GPU job per machine, resumable), Cycles ranges cut-to-cut.
6. **Assemble** (SFX, captions, Page watermark, FB HEVC <10 MB, 2 covers, post.md, no AI label) → `qc_duration`, `qc_v2`, `qc_full` → chief views the 1-frame-per-2-s sheet.
7. **Book** on the Page's next slot (reconcile Graph queue first). Comment via Mac `auto_comment.py`.

Work runs **one day ahead** (D-1): today's renders fill tomorrow's slots, so a failed render never empties a slot. WJH is the exception (same-day news): research 05:00, render daytime, post 21:00/08:00.

## Heavy files off the Drive backup
Frames, `.blend` files and render segments go to `~/Renders/<page>/<episode>/` (outside `~/Documents`). Only final mp4, covers and post.md stay in the repo. See memory `runpod-upload-path`.

## YouTube (Mac, daily task, 09:15 MYT)
- Each live FB reel → one Short on the matching channel: ED, WJH, **DBT (new channel needed)**.
- **Irfan action:** create the DBT YouTube channel (Brand Account) in Studio, then the chief binds it with `tools/youtube/youtube_api.py --page dbt --channel-id …`. The uploader needs a `dbt` page entry (Codex, small).
- **Quota:** the default YouTube Data API allowance is 10,000 units/day and an upload costs ~1,600, so about 6 uploads/day per Google Cloud project. We need 8. Fix: keep the pending quota-increase form, and meanwhile give DBT its own Cloud project (its own 10,000 units). Then ED 4 + WJH 2 = 6 on project 1 and DBT 2 on project 2.
- Delete a reel's Drive blend only after FB is live AND the Short is uploaded (Irfan rule).

## Chief load (tokens)
Per day: 8 G2 sheets + 8 final sheets + bookings. Each review views one contact sheet. Laptops batch their messages into one per reel. Codex does builds and fixes; the chief only reviews and decides.

## Open items for Irfan
1. Create the DBT YouTube channel.
2. Approve each Page template (Phase A → B).
3. Finish the rclone OAuth app (tick the policy box, then Create) so the RunPod blend path is stable for Phase A.
