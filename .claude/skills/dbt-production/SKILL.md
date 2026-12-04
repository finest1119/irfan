---
name: dbt-production
description: Complete A-to-Z production skill for the Di Belakang Tabir (DBT) Facebook Page — Malaysian BM ("anda") 3D reels about well-known Malaysian landmarks and systems (MRT, KLCC, Penang Bridge, SMART Tunnel, Genting haulage) told as a locked Penang-Bridge problem chain, built and booked on the Dell. Load this skill first (and only this Page skill) whenever you pick a DBT row, verify facts, write or score a BM script, storyboard, build, animate, render, run ME-Gate G0–G4 and final QC, make the cover, write the post.md, ask for approval, reconcile the queue, book, comment or log a DBT reel. It holds every Page rule and every shared house rule as of 4 Dec 2026; reel-3d-quality stays the deep reference.
---

# Di Belakang Tabir · production skill (A to Z)

Authority: AGENTS.md first; newest dated Irfan rule wins (4 Dec 2026 newest). Deep references are linked; every rule you must follow is here.

## 1. Page identity

| Field | Value |
|---|---|
| Page | Di Belakang Tabir (DBT) · Page ID `1455488984316806` · `@dibelakangtabirmy` |
| Audience | Malaysians of all ages. |
| Language | Natural, friendly Malaysian BM, **"anda"** (never "kau" or "korang"). One action per sentence. Read RM as "ringgit", kWj as "kilowatt-jam"; keep "dijangka" for forecasts. |
| Voice | Approved BM v2 pilot voice (take the exact voice ID from the approved pilot recording settings); Dell REST TTS. |
| Machine | **Dell builds and books** (Irfan, 1 Dec 2026). Identity file `.env.page4` (filename only; never open it). |
| Watermark | exactly `Di Belakang Tabir` + `Ilustrasi 3D`, first to last frame. Keep branding_v3. |
| Cadence | target **2/day**, one per MYT window 09:00–13:00 and 18:30–21:00. |

## 2. Topic source

- **Only `codex/calendar-30/DBT.csv` (Irfan, 4 Dec 2026).** No current-issue or trend scouting for DBT any more.
- Jom Kita Faham style: well-known Malaysian things people recognise from a car or train — MRT, KLCC skybridge, skyscrapers (Merdeka 118), Genting material haulage, Penang Bridge, SMART Tunnel, ECRL, LRT/MRT segments.
- Test each row: "Orang kenal ___, tetapi dari tempat mereka berdiri, mereka tak dapat lihat ___."
- Take rows in date/slot order; the CSV `slot` 12:45/20:45 times are planner placeholders — booking follows the windows in section 19. Use the `visual` column as the physical path and `source` for evidence.
- **Ignore the `format` column when it is not a chain**; every row is told as the chain in section 4.
- Never idle: CPU prep (facts, script, storyboard) for the next row while the GPU renders.

## 3. Facts and sources

- **Core claim true (3 Dec 2026):** the mechanism, verified with at least one reputable operator, agency or engineering source.
- If the row has a dated event (cable replacement, trial run), record its date and source separately; use past tense for past events and a simulation label for projects not yet operating. Recheck operating status when the script locks and on posting day.
- Everything around the mechanism may be dramatized: drivers, families, cars, incidental dialogue. Never invent casualties, blame or quotes from real people.
- Mark the model **"Ilustrasi 3D"** from the first illustrated frame; state when displacement or time is exaggerated.

## 4. Story structure (LOCKED)

**Penang Bridge problem chain (Irfan, 4 Dec 2026):** problem → **Jadi** (what they did) → **Tapi** new problem → **Jadi** … → payoff. No other structure.

Worked shape (Kabel Jambatan Pulau Pinang, published 3 Dec):
1. Hook: "Kabel jambatan ini ditukar ketika kereta masih lalu di atasnya."
2. Tapi kabel lama memikul dek → Jadi sokongan sementara ambil alih beban.
3. Tapi trafik tak boleh berhenti → Jadi kerja ikut lorong dan waktu.
4. Tapi kabel baharu perlu tegangan sama → Jadi tegangkan berperingkat.
5. Payoff: beban kembali ke kabel kekal ketika kereta seterusnya melintas.

- Follow **one** object or flow (a cable, a segment, a car, a drop of water) through **3–5 stops** with **≥5 distinct physical places or actions**. Angle changes on one component do not count.
- Open on the thing viewers know; reveal the surprise late. Pivot every 4–10 s. One "Rupanya," at 40–80 %.
- End on a statement over the answer image. Returning to the opening angle is optional (2 Dec 2026).
- Duration: hard range **40–150 s**. Jom Kita Faham references run ~55–78 s (median 65 s); BM pilot target 75–90 s. Let the chain decide.
- No Bar, no sceptic-neighbour form, no two-outcome rain comparison for new rows (old pilot formats).

## 5. Script rules

1. Voice on frame 1. Hook = ONE declarative BM sentence about the first image, ~3.5 s. No opening question, date or agency. Example: "Jambatan ini boleh bergerak walaupun kedua-dua menara masih bersambung."
2. Contradiction stated as fact so the viewer wonders.
3. Pivots only: "Tapi [simptom yang kelihatan]." / "Jadi [tindakan yang kelihatan]." every 4–10 s.
4. No spoken labels. 5. No "tengok / nampak / bayangkan".
6. No narrator questions (editorial titles may be questions; the voice may not).
7. One "Rupanya," (or "Sebenarnya,") mechanism sentence at 40–80 %, after the symptom, with an everyday analogy.
8. Every number above ~10 gets a familiar comparison ("kira-kira berat 10 buah kereta"). Units with numbers ("1.9%").
9. Sentences 8–15 words, one idea; pace ~3.0–3.4 words/s on the recorded take.
10. End: "Sebab tu…" closing statement. No spoken question, share line or CTA; the question goes in the Page comment.

**Script QC (release ≥8/10, hard rules non-negotiable):**
- [ ] Hook from 0.0 s, ≤3.5 s, describes the first image
- [ ] Viewer-made question writable; not spoken
- [ ] Mystery answered after 40 %
- [ ] Chain has ≥3 Tapi/Jadi links; no gap >~10 s
- [ ] 0 labels, 0 tengok/nampak/bayangkan
- [ ] 0 narrator questions
- [ ] One "Rupanya," hinge with analogy
- [ ] Numbers made human; units shown
- [ ] 8–15-word sentences; "anda" register
- [ ] "Sebab tu…" close; 40–150 s; Ilustrasi 3D tag planned

## 6. Storyboard and scene plan

**Production order (Irfan, 4 Dec 2026):** Confirm the written script, settings and written storyboard first. Do **not** render stills yet. Record the production voiceover from that confirmed script. Then make the G2 stills timed to the locked VO. Then animate G3 from those stills and that VO, then G4. If the script changes after the VO exists, re-record the VO before new stills or animation. Written panels are not stills. Written script, settings and written storyboard still have to be confirmed before that audio. Record version, reviewer and QC verdict for muted hook, cause-effect and close.
- Per line: VO, location, start subject, camera path, destination, new evidence, transition. Keep one location landmark while the camera enters a hidden mechanism.
- **Cutaway decision per beat** (`pipeline/cutaway/cutlib.py`), or why the exterior explains it. Cut faces slightly oblique so side openings read.
- Process shots: stages 0/25/50/75/100 %, contact, debris, frames. Treat frame counts as estimates until the VO is locked, then retime them to that take.
- Show date, state and "Ilustrasi 3D" at the opening. Phone-size muted review; hook or mechanism change reopens review.

## 7. 3D look

ME render/animation quality, Malaysian settings. Build from `pipeline/quality/me_kit.py` (`page_plates(scene, "DBT")`).
- Bright cloudy tropical sky (HDRI `kloofendal_48d_partly_cloudy_puresky`, saturation 1.65), sun (0.55, 0.62, −0.62) strength 5, 2.8°, bounce disk, AgX Medium High Contrast.
- Palette: concrete grey and ink blue; reserve water-green for the one tracked flow or reading.
- Materials: coarse aggregate on concrete, grainy tar edges, patchy damp soil, real thickness, contact shadows, human scale cues. Recognisable local settings (Klang Valley rail platform, terrace drains, covered market, the actual landmark).
- Water reads as water (blue/teal groundwater, silt for floods).

**Quality checklist:**
- [ ] Geometry: bevels, thickness, no floating parts, detail (bolts, cables, joints, signage)
- [ ] Materials: PBR variation, wear, damp; no toy plastic
- [ ] Lighting: HDRI + GI, key/fill/rim, contact shadows, AgX
- [ ] Camera: 35–50 mm, DOF, eased, motion blur
- [ ] Animation: eased, overlapping, real contact
- [ ] Landmark recognisable at phone size; ground to skyline
- [ ] Numbers and labels match VO; BM spelling checked

## 8. Characters and assets

- **No Bar on DBT (Irfan, 4 Dec 2026; Bar retired everywhere).** Use ordinary stock humans from Mixamo/Quaternius/CC0, varied faces and outfits, Malaysian dress where it fits (baju kurung, songkok, tudung, work vests, uniforms).
- Retarget skinless Mixamo FBX (`assets/mixamo/anims/`); plant feet, pin hands, no T/A-pose.
- Stock first: `ASSET-PLAN.md` → `library.json` → `assets/cc0/`. Missing asset: download without asking (Poly Haven, Kenney, Quaternius, ambientCG, Poly Pizza CC0, Mixamo); log in `assets/CREDITS.md`, ASSET-PLAN, CODEX-LOG. Keep ≥30–35 GB free.

## 9. Animation SOP

**Fast motion (4 Dec 2026):** a mechanical cycle (gantry advance, cable tensioning, cable-car haul, jack stroke) takes 0.5–1.5 s on screen; speed real machines 2–4×; stages ≤1.5 s; **no slow push-ins or drifts** (this replaces STYLE.md's "gerak masuk perlahan"); eased, no pops; readable at 4 fps.

**Self-assembly builds (Irfan, 4 Dec 2026):** anything built or any process running assembles itself, Agro Buff style: parts fly or slide in, get fastened, the result works; each part lands in 0.5–1.5 s, eased, no pops. No human model does the building; a human may stand idle or react to one side, or be left out. No hand/IK contact rigs for build steps.

1. Module from `pipeline/blender/anim_lib/REGISTRY.md`; stages, frames, contact, debris; `build(scene, target, first, last, registry=timeline, ...)`, one `CutRegistry`.
2. Continuous eased 0→1 progress every frame; no stepped states.
3. Visibility/CONSTANT keys only on declared cuts/whips/occlusions in `gate-plan.json`.
4. Material changes at contact on the same frame; debris with gravity; sway, recoil, follow-through; bake physics.
5. Missing module → build, test alone, pass gates, register.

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
3a: resolve every flagged key. 3b: fix every POP/DEAD. 3c: strip per process shot vs ME window, chief review.

## 10. Camera

- 35 mm wide, ~40 mm travel, 45–50 mm contact; new mark every 3–3.5 s; no still run >1.5 s; two depth layers in holds.
- **Camera follows the object** through the stops (e.g. into the pipe mouth, along the flow, back out). One question and one path per reel.
- Zoom in for the obstruction, pull out when the whole structure gives the answer (#4 Stepwell); follow edges/pipes for fast place changes (#6).
- Deep reference: `research/mildly-elsewhere-13/ARAHAN-KAMERA.md`.

## 11. Voice and TTS

- Approved BM v2 pilot voice via Dell REST TTS. Generate after the written script and written storyboard are confirmed, and **before** any G2 stills. Time the stills and the animatic to the recorded take. If the script changes after this VO, re-record it.
- Speech joins 0.3–0.4 s; fix pauses >1.2 s. Let the last drip, meter tick or click answer before music.
- Ambience + SFX via `pipeline/quality/sfx.py`, ducked under the voice.

## 12. Captions and watermark

- Burned verbatim BM captions, **Montserrat Bold chalk-white with dark-blue shadow, lower-middle**, split by breath (usually 2–5 words, max two lines), clear of the right-side buttons and FB caption. Move up to wall space if the subject sits there. Units with numbers.
- `Di Belakang Tabir` once in the compositor on every frame of both encodes; `Ilustrasi 3D` from the opening; check first/last frames on a phone with Reel UI visible.

## 13. Render

- EEVEE default (overrides STYLE.md's Cycles look): RT + fast GI, AgX, motion blur, 48 spp (32–64), 30 fps, 1080×1920; animatic ~16 spp.
- Cycles only on hero close-ups, ≤10 % of frames, cut-to-cut ranges in the preflight, A/B first.
- Dell: OptiX then CUDA. Several jobs allowed (4 Dec 2026) but **combined VRAM ≤3.7 GB (fill to it, ~0.3 GB headroom; extra jobs run on CPU in parallel) of 4 GB** — check `nvidia-smi`; else CPU or queue. Full Access granted by Irfan locally.
- RunPod only if the chief assigns it (`pipeline/quality/REMOTE-RENDER.md`, `--max-usd` always).

## 14. ME-Gate G0–G4 + QC

| Gate | Builder does | Chief checks |
|---|---|---|
| G0 | CSV row; ME quality refs per beat in `REF-PACK.md`; mechanism source; opening/closing evidence. | — |
| G1 | BM script ≥8/10, chain map, written panels, shot list, assets, engine ranges. No stills. Mark frame timings as estimates until the VO is locked. | Facts, chain, hook |
| **G2 STOP** | Only after the production VO is locked. 540×960 EEVEE stills per beat, timed to that VO, beside ME refs + 4 fps proofs. | Look, landmark, hook, stills match the VO |
| G3 | From the locked stills and VO: voiced animatic; 3a/3b/3c. | Motion, timing, picture matches VO |
| G4 | 1080×1920 render. | Counts, device |
| **QC STOP** | Assembly; master + FB copy. | Final verdict |

Dell sends sheet + brief privately (Drive) to the Mac; Mac Codex runs:
```sh
.venv/bin/python tools/vision_qc.py --sheet "$sheet" --script "$brief" --page dbt
.venv/bin/python tools/chief_review.py --gate "$gate" --sheet "$sheet" --brief "$brief" --page dbt --vision-report "$vision_report"
```
`$gate` = `g2`|`g3`|`final`. Send the chief only the CHIEF-DRAFT line and sheet path.

**Common STOP checklist:**
- [ ] Hook shows the landmark and contradiction on mute
- [ ] One object through 3–5 stops, ≥5 distinct actions; chain links visible
- [ ] Real episode frames; skyline; tropical cloud sky
- [ ] Stock humans in clothing, in contact; no Bar
- [ ] Numbers/labels agree; BM spelling; exact watermark; Ilustrasi 3D
- [ ] Three true cover hooks naming the known thing; layout turn recorded

## 15. Final QC

- [ ] `pipeline/qc_duration.py`, `qc_v2.py`, `qc_full.py` (+ `page2/tools/qc_oneshot.py` for a one-shot plan)
- [ ] ffprobe each video stream: 1080×1920, **40–150 s**, full hook and payoff
- [ ] FB copy **HEVC <10 MB**
- [ ] Every sheet (1 frame / 2 s) viewed; full listen; captions synced to the real BM take
- [ ] Vision QC on final sheet

Fix: facts, typos/numbers, broken/black/frozen frames, flicker, audio glitches, pauses >1.2 s, illegibility, policy, caption/label faults. Log only: <1 s artifacts, Whisper errors, 0.75–1.2 s pauses, cosmetics.

## 16. Thumbnail

- Hero from the reel: `tools/render_hero_frame.py <episode_dir> <beat> <frame>`; cover via `tools/make_thumbnail.py` with the **approved DBT BM branding**. There is no `dbt` preset in `tools/thumb_styles/` yet — use the recorded DBT cover recipe from the last approved reel and flag the missing preset to the chief; do not invent one.
- Three hooks; name the known thing plus a dramatic true payoff (Irfan chose "Jambatan Pulau Pinang / 117 KABEL DITUKAR" over "KABEL DIPOTONG, KERETA LALU"). 4–8 words; centre 1080×1350.
- Rotate A → B → C in DBT posting order; never repeat consecutively; no circles/arrows.

## 17. Post.md

`<keyword>.post.md`:
- `## Facebook caption` — date and place of the thing, then one line the picture answers; source link at the end if local info may change.
- Hashtags: **#DiBelakangTabir** + one or two topic tags (e.g. #JambatanPulauPinang).
- `## Engagement comment` — one BM question inviting an observation, no links.
- Sources (mechanism + dated event if any).

## 18. Approval in chat

No WhatsApp (4 Dec 2026); `wa_send_reel.py` retired. Dell sends FB copy + cover + receipt privately to the Mac; the chief asks Irfan in the Claude chat. Book only after Irfan's approval.

## 19. Queue reconcile and booking

**Windows (MYT):** 09:00–13:00 and 18:30–21:00. Book at the earliest time **≥ now + 15 min inside an open window**; outside both, the opening minute of the next window. One reel per window, **≥2.5 h** apart, target 2/day.

Reconcile on Dell with the **dedicated DBT Page-scoped client** (`.env.page4`). The stock `tools/fb_schedule_reel.py` reads only the repo-root `.env` (SME on Dell), so first confirm `call("GET", "me", fields="id,name")` returns `1455488984316806` through the DBT client; if it returns any other ID, stop and report a block. Page through `/1455488984316806/scheduled_posts` and `/video_reels`; match slot, caption, IDs against the DBT build log, CODEX-LOG, receipts. Hold uncertain slots.

Book Public with the winning cover through the DBT client (same arguments as `tools/fb_schedule_reel.py "<fb copy>" "<post.md>" "YYYY-MM-DD HH:MM" --thumb "<cover>"`). **No AI label** by default. Report only status, times, public IDs. Read back time, zone, cover, IDs; repair a cover with `tools/fb_set_thumbnail.py` on the same ID.

## 20. After release

- Verify the Public permalink. The chief checks comments as DBT and posts the prepared BM question once; log its ID. Story sharing paused.
- No YouTube uploader for DBT yet; prepare locally only if the chief asks.
- Delete intermediates only after FB publication is verified and the chief agrees; keep master, FB copy, cover, sheets, QC.

## 21. Logging

`CODEX-LOG.md` (MYT): owner, machine, CSV row, slot, verdicts, IDs, skips, blocks. `codex/PRODUCTION-TIME.md`: each gate time (Dell includes them in G-reports; the Mac copies them in). Message the chief only with a sheet, booking report or block. No commit/push without authorisation.

## 22. Do-not list

- No topics outside DBT.csv; no trend scouting; no non-chain structure.
- No Bar; no "kau/korang"; no narrator questions, tengok/nampak, CTA.
- No slow push-ins or drifts; no pops; no Cycles >10 %; no VRAM >3.7 GB combined.
- No booking through the SME identity; no booking without `me` = DBT; no AI label by default.
- No WhatsApp; never open, print or commit `.env*` files.
