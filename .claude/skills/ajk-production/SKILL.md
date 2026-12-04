---
name: ajk-production
description: Complete A-to-Z production skill for the Anak Jati Kedah (AJK, formerly KBD) Facebook Page — casual Kedah BM ("korang") toon-style DIY build reels in the laman rumah (coop, fish pond, water pump, garden bed…) in Agro Buff structure: each problem comes from the previous step, the fix is shown complete and realistic, then the fix is NAMED ("Itulah [nama]" + yellow title card). Gemini 3.8 Flash TTS. Shopee affiliate captions. Until Sun 6 Dec 2026 21:30 MYT the Mac chief builds and books AJK. Load this skill first (and only this Page skill) whenever you pick an AJK project, verify the mechanism, write or score a BM script, storyboard, build the toon scene, animate, render, run ME-Gate G0–G4 and final QC, make the cover, write the caption, ask for approval, reconcile the queue, book, comment or log an AJK reel. It holds every Page rule and every shared house rule as of 4 Dec 2026; reel-3d-quality stays the deep reference.
---

# Anak Jati Kedah · production skill (A to Z)

**Release status:** AJK is paused for releases (AGENTS.md, 3 Dec 2026) until Irfan signs off the pilot in chat **and** has set up Shopee Affiliate himself. Production and pilot work continue. Authority: AGENTS.md first; newest dated Irfan rule wins (4 Dec 2026 newest). Full BM production bible: `codex/AJK-STYLE.md`.

> **Irfan, 4 Dec 2026 20:29–20:34:** cerita mesti develop dan related dari satu scene ke scene seterusnya. Tiru cara Agro Buff: jumpa masalah, bagitau solution, kemudian NAMAKAN solution tu. Binaan mesti realistik. Fail, reban ayam v2: jaring dawai dikepit pada satu panel depan-kiri sahaja, sisi lain masih tiang kosong, ayam masih boleh keluar, kemudian cerita terus ke hujan. Jaring reban kena mengelilingi seluruh reban, bukan sekerat. “Jaring keliling tempat ayam mengais” ialah pagar laman, bukan dinding reban.
>
> **Irfan, 4 Dec 2026 20:32:** suara guna Gemini 3.8 Flash TTS (`gemini-3.8-flash-tts`), bahasa ms-MY. Jangan guna Flash-Lite. Pilih suara yang lebih sesuai cakap Melayu. Jangan kunci nama suara sebelum dengar sampel pendek. Jika rate limit harian, teruskan dalam Gemini project baharu; jangan tunggu, jangan beli, jangan paparkan project ID atau key.
>
> **Irfan, 4 Dec 2026 16:07 and 16:46:** jangan berhenti production menunggu Irfan tengok QC, stills atau sheet. Chief putuskan G2/G3. Yes Irfan hanya pada video siap yang boleh ditonton, dalam chat Claude-Grok Agent, bersama cover + 4–6 key frames + caption. Baru arrange window dan book. Mac chief builds and books AJK until Sun 6 Dec 2026 21:30 MYT (`tools/fb_page.py ajk`).

## 1. Page identity

| Field | Value |
|---|---|
| Page | Anak Jati Kedah (AJK; formerly KBD / Kita Buat Dia) · Page ID `1501607803030816` |
| Audience | Malaysians, Kedah homes. |
| Language | Fast casual Malaysian BM to **"korang"** (never "kau" or "anda"); ~2.4 words/s (AJK pace overrides the 3.0–3.4 house pace). |
| Voice | Gemini 3.8 Flash TTS (`gemini-3.8-flash-tts`), ms-MY. Pick a voice more suitable for spoken Malay; do not lock the name until a short sample has been heard. Do not default to the old Fenrir pilot take. Agro Buff is the private look/camera/story benchmark. |
| Presenter | Optional stock human presenter (Malaysian look and dress) who stands aside or reacts; the build assembles itself. Bar is retired. |
| Machine | **Mac chief** builds and books AJK until Sun 6 Dec 2026 21:30 MYT. Identity file `.env.page5` (filename only; never open it). |
| Watermark | exactly `Anak Jati Kedah` + `Ilustrasi 3D`, first to last frame. |
| Cadence (after go-live) | 2/day, one per MYT window 09:00–13:00 / 18:30–21:00. |

## 2. Topic source

- **Any DIY project in the laman rumah (Irfan, 4 Dec 2026)**, not only animals or plants: a home water pump, fish pond, coop, shade, garden bed, rain barrel.
- Start from the remaining projects in `codex/AJK-STYLE.md` and the dates in `codex/calendar-30/AJK-KALENDAR.md`. Item names in brackets in AJK-STYLE are Shopee search terms.
- **Irfan, 4 Dec 2026 23:24–23:25:** AJK focuses more on penternakan and DIY laman projects; tanaman only once in a while; cendawan (projek 06) still OK. Projects 03, 05, 07 and 11 are dropped. Do not invent replacement topics or fill vacated calendar slots.
- Each project needs a known goal the family will use, one site, and 7–9 build steps that each can fail visibly.
- Never idle: CPU prep for the next project while the GPU renders.

## 3. Facts and sources

- **Core claim true (3 Dec 2026):** the mechanism (drainage, drip uniformity, wicking, roof runoff…) verified with at least one reputable source (extension services listed per project in AJK-STYLE).
- Failure order and specific hardware are design proposals: test them on the actual set. Use Kedah site and season for illustration; never import foreign frost dates or crop calendars.
- Characters, house, neighbours and dialogue may be fictional. Keep `Ilustrasi 3D` on screen.

## 4. Story structure (Agro Buff)

Satu benda sahaja yang dibina dan ditambah sepanjang video. Tiada benda baru muncul tanpa sebab. Setiap scene mesti related dengan scene sebelum.

1. **Hook, lebih kurang 5–8 s.** Setup murah atau mudah, nampak berjaya cepat. "Kalau korang [nak X]…" kemudian hasil nampak senang. Jangan buang ~13 saat setup sebelum masalah pertama. **No finished build at the start (4 Dec 2026)**. Frame 1 shows the original site and the uninstalled materials. Presenter optional.
2. **Gagal awal.** "Tapi…" with a time marker ("esok pagi", "tengah hari", "satu malam", "seminggu lepas tu") and a cause that is visible on screen.
3. **Living subject from frame 1 only when the project has one** (chickens, ducks, fish, plants). Then it drives the problems. Otherwise problems come from site, water, weather or materials.
4. **Setiap beat lebih kurang 10–14 s, dan mesti related.** The problem comes FROM the previous solution, or from time passing on the same object. Example: wet sponge slips in the pipe, then net pot. Overfeeding makes ammonia, then water change, then that water becomes free fertilizer. Each "Tapi…" is an event already drawable. "Sebab…" if needed, show the cause. "Jadi…" builds the fix on the SAME object, and the picture must show the fix actually complete and realistic, closing that problem. Do not move to the next problem while the fix is unfinished.
5. **Namakan solution.** After the fix works, the voice says **"Itulah [nama 2–3 patah]"** and a big yellow title card appears for about 1.5 s on a wide of the whole build with the new part added. Every solution in the episode gets a name. The Facebook caption lists those same names, in order.
6. **Satu keraguan penonton, sekali sahaja di tengah, pilihan** ("Eh, tapi bukan ke…?"), answered, then the next problem. "Rupanya…" still allowed if it explains the cause, not as an unrelated beat.
7. **Hujung.** Show the result. Recap what you do not need. Label what the build became ("Tu [A], tu [B], tu [C] korang"). Do not end only with "Tahniah, korang dah berjaya…". Keep installed parts installed. Distinguish build day from harvest/collection day.
8. Duration **100–140 s** (hard limit 40–150 s).

**Semak related.** For every panel, write one sentence: this problem comes from where, and this fix closes which problem. If you cannot answer, cut or rewrite the panel. Do not insert a passing shadow, roof, feeder, fence or latch that has no cause from the previous step.

**Binaan realistik.** What the VO says, the picture must show complete. Mesh, fence, wall, roof or floor that should surround or close a space must go around or close that space, not one panel. A close-up may show how it is fitted, then a wide must show it finished on every side that had to be closed. Animals, fish or plants must not still escape through a gap the fix was supposed to close.

## 5. Script rules

1. Voice on frame 1 with the "Kalau korang…" hook. First fail by about 0:07, not after a long setup.
2. Promise stated as a conditional fact; viewer wants to see it built.
3. Each beat: "Tapi [masalah yang kelihatan, related to the previous step]." / "Sebab…" if needed / "Jadi [tindakan on the same object]." / **"Itulah [nama]."** Each loop closes in a few short sentences.
4. Do not use structure labels ("langkah 1", "tips"). The solution name after "Itulah" and the yellow title card are required, not optional. 5. No "tengok / nampak / bayangkan".
6. No narrator questions, except at most one viewer doubt in the middle ("Eh, tapi bukan ke…?"), which must be answered. 7. "Rupanya," only if it explains the cause of the current problem.
8. Numbers get a familiar comparison.
9. Short sentences, one action each, ~2.4 words/s.
10. End on the result, a short recap of what you do not need, and labels of what it became. Do not end only with "Tahniah". No CTA, share line or engagement question in the voice.

**Script QC (release ≥8/10):**
- [ ] "Kalau korang…" hook from 0.0 s; cheap early win; first "Tapi" by about 0:07
- [ ] No finished build at the start
- [ ] Living subject present from frame 1 if the project has one
- [ ] Every problem comes from the previous step or from time on the same object
- [ ] Every fix is shown complete and realistic, closing that problem, before the next "Tapi"
- [ ] Every fix named "Itulah [nama]" + yellow title card on a wide
- [ ] 0 tengok/nampak; no structure labels
- [ ] At most one viewer doubt, answered; "Rupanya" only if it explains the cause
- [ ] "korang" register; ~2.4 words/s
- [ ] Ends with result + recap of what you do not need + labels of what it became; 100–140 s
- [ ] Caption lists the same solution names, in order

## 6. Storyboard and scene plan

- **12–16 panels**: seconds, VO, the problem and where it came from, the fix, the solution name, camera move, visible change, sound. One fixed direction marker across angle changes (e.g. the coop's leg).
- Every failure is a drawn event caused by the previous step. Every fix shows the change on the same subject, complete on every side that had to be closed, then the name card. Plan the matched test (same tray, volume, pour point, camera) when the proof is a retest.
- **Cutaway decision per beat** (section, x-ray or peel-away) for hidden parts (pipe interiors, soil, wick, under-floor space).
- Process shots: stages 0/25/50/75/100 %, contact, debris, frames. Treat frame counts as estimates until the VO is locked, then retime them to that take.
- **Production order (Irfan, 4 Dec 2026):** Confirm the written script, settings and written storyboard first. Do **not** render stills yet. Record the production voiceover from that confirmed script. Then make the G2 stills timed to the locked VO. Then animate G3 from those stills and that VO, then G4. If the script changes after the VO exists, re-record the VO before new stills or animation. Written panels are not stills. Written script, settings and written panels still have to be confirmed before that audio. Phone-size muted review of the written panels; record version, reviewer, verdict, fixes.

## 7. 3D look (AJK toon recipe)

Use `pipeline/quality/ajk_kit.py` from an empty scene (`blender -b --factory-startup …`), then `setup(scene)`: **EEVEE, Standard view transform, 32 samples, 1080×1920, 30 fps** (AJK-specific; overrides AgX). Example scene: `branding/ajk/build.py`.
- Palette (sRGB): sky `#A5DFFA`–`#BFEEFD`, grass `#A0C96C`, dark leaf `#638849`, board `#B78452`, roof `#8D5237`, line `#293A2D`, highlight `#F2F9D4`. Water a blue-green accent distinct from soil.
- `toon(name, hex)`: Diffuse → Shader to RGB → ColorRamp CONSTANT → Emission, three light steps. Sun 2.8 strength, 5° angle, gradient sky, simple cloud cards, contact shadows on feet and tools.
- `outline(scene)`: dark-green Freestyle outlines; thicker on hero objects, thinner on feathers, small leaves and faces.
- Depth: overlapping roofs, stepped boards, round hills, layered coconut palms.

**Quality checklist:**
- [ ] Clean toon steps; outlines on hero objects; colours from the palette
- [ ] Geometry with thickness and bevels; nothing floating or interpenetrating
- [ ] Contact shadows on feet, tools, posts
- [ ] Build self-assembles; presenter (if any) idle/reacting to one side, feet planted; no bind pose
- [ ] Water visibly moves and reaches where the VO says
- [ ] Installed parts persist across shots
- [ ] Watermark, Ilustrasi 3D and captions readable at phone size

## 8. Characters and assets

- **Bar is retired (Irfan, 4 Dec 2026).** Do not call `ajk_kit.bar_v4()`. Use an ordinary stock human presenter from Mixamo/Quaternius/CC0 with a Malaysian look and dress (garden hat, faded shirt, work trousers, rubber boots fit the old brief), toon-shaded with `toon()` and outlined. Family and neighbours: varied stock humans.
- Retarget skinless Mixamo FBX (`assets/mixamo/anims/`); test grip and contact for every new action; keep body scale when the camera goes close.
- Animals/plants: CC0 models (Quaternius, Poly Pizza CC0), toon-shaded.
- Missing asset: download without asking (Poly Haven, Kenney, Quaternius, ambientCG, Poly Pizza CC0, Mixamo); log in `assets/CREDITS.md`, ASSET-PLAN, CODEX-LOG. Never put private Agro Buff frames in the repo or artwork.

## 9. Animation SOP

**Fast motion (4 Dec 2026):** one mechanical cycle (pump stroke, valve, part fastening, lift) 0.5–1.5 s; speed up 2–4× if needed; each build stage ≤1.5 s; no slow drifts; eased, no pops; readable at 4 fps.

**Self-assembly builds (Irfan, 4 Dec 2026):** anything built or any process running assembles itself, Agro Buff style: parts fly or slide in, get fastened, the result works; each part lands in 0.5–1.5 s, eased, no pops. No human model does the building; a human may stand idle or react to one side, or be left out. No hand/IK contact rigs for build steps.

1. Module from `pipeline/blender/anim_lib/REGISTRY.md` (`remove/dig`, `fill/gravel_pour`, `flow/liquid_level`, `machine/pump`, `weather/rain`…); stages, frames, contact, debris; `build(scene, target, first, last, registry=timeline, ...)`, one `CutRegistry`.
2. Continuous eased 0→1 progress; no stepped states.
3. Visibility/CONSTANT keys only on declared cuts/whips/occlusions in `gate-plan.json` (parts appearing on install need a cut, an occluder or an animated placement).
4. Material/soil changes at the contact point on the same frame; debris with gravity; follow-through.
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
3a: resolve every flagged key. 3b: fix every POP/DEAD. 3c: strip per process shot vs its Agro Buff/ME window, chief review.

## 10. Camera

- `camera(scene, location, target, lens=43)` for 35–50 mm perspective moves; `width` for orthographic cutaways.
- Track one fixed marker; cut on continuing action; pull out briefly when naming a component.
- New mark every 3–3.5 s; no still run >1.5 s; follow the water/subject; return to the original scale for the matched test.
- Call `page_plates(scene, cam)` after choosing size and lens; recheck after lens changes.

## 11. Voice and TTS

- Model **must** be `gemini-3.8-flash-tts` (Gemini 3.8 Flash TTS), language **ms-MY**. Do not use Flash-Lite. Do not use eSpeak as the release voice.
- Pick a voice that sounds more natural speaking Malay than the old Fenrir pilot take. Record a short sample of 1–2 new lines only, listen, then lock the name. Do not invent a voice name. Do not revoice a failed script until the story is rewritten.
- If the daily rate limit hits, continue in a new Gemini project. Do not wait for reset. Do not buy. Never print project IDs or keys.
- Voice enters frame 1. Generate after the written script and written storyboard pass the related + realistic + named-solution checks, and **before** any G2 stills. Time the stills and the animatic to the recorded take. If the script changes after this VO, re-record it. Do not revoice a failed script until the story is rewritten.
- Local sounds follow contact (rain on zinc → drips in the gutter → boots on straw); lower ambience under speech; joins 0.3–0.4 s; fix pauses >1.2 s.

## 12. Captions and watermark

- Verbatim BM captions **2–5 words, lower-middle (~62–70 % from top), bold white with dark edge, one key word yellow**. Move if they cover a pipe mouth or hands.
- `Anak Jati Kedah` and `Ilustrasi 3D` via `page_plates` from first to last frame of both encodes.

## 13. Render

- Toon EEVEE per `ajk_kit.setup` (Standard, 32 spp). No Cycles needed for AJK.
- Dell: several jobs allowed (4 Dec 2026), **combined VRAM ≤3.7 GB (fill to it, ~0.3 GB headroom; extra jobs run on CPU in parallel) of 4 GB** — check `nvidia-smi`; else CPU or queue. Resume valid frames; one approved world per episode.
- RunPod only if the chief assigns it (`--max-usd` always).

## 14. ME-Gate G0–G4 + QC

| Gate | Builder does | Chief checks |
|---|---|---|
| G0 | Agro Buff moments by visual function (private refs, e.g. barrel 0–3 s entry, 25–34 s part naming); mechanism source; opening promise and closing proof. | — |
| G1 | Script, settings, 12–16 written panels, assets, matched-test marks. Each panel states the problem source, the fix, and the solution name. No stills. Mark timings as estimates until the VO is locked. | Subject at frame 1 (if any), hook then early fail, every problem related, every fix named, every fix complete/realistic, ending recap + labels |
| G2 | Only after the production VO is locked. 540×960 stills per beat, timed to that VO, beside the private benchmark at equal size; 4 fps strip for main processes. Do not wait on Irfan. | Look, contact, hook, stills match the VO. Chief decides. Also fail if mesh/fence/wall/roof that should surround a space is only one section. |
| G3 | From the locked stills and VO: 540×960 animatic; 3a/3b/3c; water reaches the named place. Do not wait on Irfan. | Motion, timing, and whether each scene follows from the previous one. Fail if the picture does not match the VO. |
| G4 | 1080×1920/30 fps render; watermark, pipe direction and flow persist. | Counts |
| **QC STOP** | Sheets every 2 s, both exports, caption, gaps, cover, FB HEVC <10 MB. | Final verdict |

Dell sends sheet + brief privately to the Mac; Mac Codex runs:
```sh
.venv/bin/python tools/vision_qc.py --sheet "$sheet" --script "$brief" --page ajk
.venv/bin/python tools/chief_review.py --gate "$gate" --sheet "$sheet" --brief "$brief" --page ajk --vision-report "$vision_report"
```
`$gate` = `g2`|`g3`|`final`. Send the chief only the CHIEF-DRAFT line and sheet path.

**Common STOP checklist:**
- [ ] Hook promise readable muted; no finished build shown at the start; first fail early
- [ ] One site; each Tapi a visible event caused by the previous step; each Jadi a visible, complete, realistic fix; then "Itulah [nama]" + yellow card
- [ ] Toon look per palette; outlines; contact shadows
- [ ] No human does the building; no Bar
- [ ] Captions clear of hands/pipes; exact watermark; Ilustrasi 3D
- [ ] Three true cover hooks; layout turn recorded

## 15. Final QC

- [ ] `pipeline/qc_duration.py`, `qc_v2.py`, `qc_full.py` (+ `page2/tools/qc_oneshot.py` for a one-shot plan)
- [ ] ffprobe each video stream: 1080×1920, **40–150 s** (target 100–140 s), full hook, named solutions, and ending recap + labels
- [ ] FB copy **HEVC <10 MB**
- [ ] Every sheet (1 frame / 2 s) viewed; full listen; captions synced
- [ ] Vision QC on final sheet

Fix: facts, typos/numbers, broken/black/frozen frames, flicker, audio glitches, pauses >1.2 s, illegibility, policy, caption/label faults. Log only: <1 s artifacts, Whisper errors, 0.75–1.2 s pauses, cosmetics.

## 16. Thumbnail

- Pick the bright cartoon frame where the fix first works; keep the relevant moving part in the centre 1080×1350. Hero via `tools/render_hero_frame.py`, cover via `tools/make_thumbnail.py`. There is no `ajk` preset in `tools/thumb_styles/` yet — follow the AJK rules below and flag the missing preset to the chief; do not invent one.
- Original 2–5 word BM hook, bold white, one yellow payoff word, dark-green keyline; dramatic but true (e.g. "Hujan lebat, jerami kering" only once the matched pour proves it). Three candidates, compare two at phone size.
- Rotate **A (hook above the action) → B (headline over a close-up) → C (part label beside a cutaway)** in AJK posting order; never repeat consecutively. No Agro Buff frames on artwork.

## 17. Post.md (caption with Shopee)

`<keyword>.post.md`, `## Facebook caption` in this order (Irfan, 4 Dec 2026):
1. Title.
2. Constraint (the site/goal limit).
3. First failure.
4. Fixes, named with the same words as the yellow "Itulah" cards, in the same order.
5. Numbered Shopee affiliate link per item used ("1. Jaring dawai kimpal: <link>").
6. "Cuba komen, korang nak kami buat projek apa pula untuk video seterusnya?"
7. **Three hashtags** (Page tag + two topic tags).

Then `## Engagement comment` (optional prepared BM question for the Page comment, no links) and sources.
- **Shopee Affiliate is set up by Irfan himself before the first booking.** Never use placeholder, guessed or non-affiliate links; if links are not ready, the reel is blocked from booking.

## 18. Approval in chat

No WhatsApp (4 Dec 2026); `wa_send_reel.py` retired (overrides the QC row in AJK-STYLE). Do not pause production for an intermediate stills/QC look. When the watchable video is ready, the Mac chief shares the video itself, the cover, 4–6 key frames and the caption in the Claude-Grok Agent chat. Book only after Irfan's yes there. Booking also needs Shopee links ready and the release pause lifted.

## 19. Queue reconcile and booking

**Windows (MYT):** 09:00–13:00 and 18:30–21:00. Earliest time **≥ now + 15 min inside an open window**; outside both, the next opening minute. One per window, **≥2.5 h** apart. Kalendar dates are proposals; shift the whole order if approval is late.

Until Sun 6 Dec 2026 21:30 MYT, Mac books with `.venv/bin/python -W ignore tools/fb_page.py ajk check` then `book`, then `status`. Reconcile with the **dedicated AJK Page-scoped client** (`.env.page5`). The stock `tools/fb_schedule_reel.py` reads only the repo-root `.env` (SME on Dell), so first confirm `call("GET", "me", fields="id,name")` returns `1501607803030816` through the AJK client; any other ID = stop and report a block. Page through `/1501607803030816/scheduled_posts` and `/video_reels`; match against the AJK build log, CODEX-LOG, receipts; hold uncertain slots.

Book Public with the winning cover through the AJK client (same arguments as `tools/fb_schedule_reel.py "<fb copy>" "<post.md>" "YYYY-MM-DD HH:MM" --thumb "<cover>"`). **No AI label** by default. Report only status, times, public IDs. Read back; repair a cover with `tools/fb_set_thumbnail.py` on the same ID.

## 20. After release

- Verify the Public permalink. The chief checks comments as AJK and posts the prepared question once if one exists; log its ID.
- No YouTube uploader for AJK yet; prepare locally only if the chief asks.
- Delete intermediates only after FB publication is verified and the chief agrees; keep master, FB copy, cover, sheets, QC.

## 21. Logging

`CODEX-LOG.md` (MYT): owner, machine, project number, slot, verdicts, IDs, Shopee status, skips, blocks. `codex/PRODUCTION-TIME.md`: each gate time (Dell reports, Mac copies in). Message the chief only with a sheet, booking report or block. No commit/push without authorisation.

## 22. Do-not list

- No Bar, no `ajk_kit.bar_v4()`; no "kau/anda".
- No finished build at the start; no living subject forced into a project that has none.
- No unrelated scene. No fix that is only one section when the VO says it surrounds or closes a space.
- No solution left unnamed. Do not end only with "Tahniah".
- No Flash-Lite TTS. Do not lock a Malay voice name without hearing a sample. Do not invent a voice name.
- No CTA or question in the voice; no placeholder Shopee links; no booking before Irfan's Shopee setup and pilot sign-off.
- No pops, slow drifts or stepped states; no VRAM >3.7 GB combined.
- No Agro Buff footage, frames or lines in our reels; no WhatsApp; never open, print or commit `.env*` files.

## 3D quality references (Irfan, 4 Dec 2026)

AJK's G0 quality bar, next to Agro Buff. Use these for the look only, never for topic, frames or text.
- **Peekr3D "Recurve wall"** (FB reel 1214247817939669): hand-drawn toon with clean black outlines, flat cel colours, outlined cartoon clouds and a colourful house row. Self-assembly build (slabs drop into place) with no human. Simple material textures. Big yellow outlined hook title.
- **Bru3D "How a Vending Machine Filters Fake Coins"** (FB reel 1498628815513156): outlined cel shading, one accent colour per part, bevelled parts with real thickness, visible screws and pivots, close tilted 3/4 camera with quick eased push-ins, 1–3 word captions with the keyword highlighted.
