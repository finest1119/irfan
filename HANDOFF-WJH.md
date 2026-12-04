# WJH handoff — 1 Dec 2026, 16:45 MYT (from WJH session 1c0da2f7)

## UPDATE 1 Dec ~18:30 MYT (session a38966ef) — read this first
- El Nino: full render DONE 17:26. Assembled; qc_v2/qc_full/lookgate PASS, 72.33 s, FB 9.11 MB, cover "output/El Nino thumb.jpg" (wjh_b, 03_clouds/0250). BOOKING ON HOLD: odds beat FAIL (storm column off-screen 52.5–55.8 s). A fix agent retimed 04_odds camera; backups in scratchpad a38966ef…/elnino_fix/; re-render log output/el-nino/odds_fix_render.log ("ODDS FIX EXIT"). After it: re-run steps 1–8 below (assemble,fb,qc → qc_full → odds check → lookgate → facts → dup check → book 2026-12-02 08:00 → log).
- El Nino BOOKED 2 Dec 08:00: video 1183824937643906, post 122099071437568035 (report sent to the new chief session; old chief id archived).
- Lava fountain: chief GO; polished; FULL RENDER started 19:44 MYT (log output/lava-fountain/full_render.log). Then: assemble,fb,qc → qc_full → lookgate (luma_std FAIL accepted by chief) → cover wjh_c → facts (next fountain 5–11 Dec) → dup check → book 2026-12-02 21:00.
- Phase 1 READY: Storm Charles take 2 (10/10, 87.7 s, all 3.8), ocean liner reef (10/10, 84.9 s), West Pier take 2 (10/10, 76.3 s, hook now "over twenty years"), Storm Argos (new, episodes/2026-12-04-4-storm-argos, 10/10, 85.4 s; hook changed; recheck missing-sailor on 4 Dec).
- Gemini 3.8 TTS used ~60 of 100 today.
- Strict cover rotation from El Nino (B): lava C, Storm Charles A, Kim B, quad C, then Fri in slot order continues A/B/C/A — ignore builder-chosen presets.

Read first: AGENTS.md (WJH), research/SCRIPT-RULES.md, memory (chief-instructions-preapproved, wjh-physical-events-focus, wjh-quality-v5). Model: Opus 5.5 only. No commit/push. Never read .env. One Blender job at a time on the Mac. Message the chief (local_522f6876-9548-4757-bb46-f4d881569a39) only for stills sheets, booking reports or blocks.
Scratch S = /private/tmp/claude-501/-Users-irfan-Documents-Facebook---Youtube-Monetisation/1c0da2f7-4740-46f8-9cd4-1cf3655236cf/scratchpad

## Booked
- Wed 2 #1 Starship catch, 1 Dec 21:00: video 2244795829769972. Verify the Public permalink after 21:00; auto_comment runs at 21:30.
- Wed 2 #2 Spain election, 2 Dec 01:30: video 1728461198802202. Leave as is.

## 1. El Nino, 2 Dec 08:00 (RUNNING; do not kill)
- `bash $S/en_final.sh` (pid 77173) → `make_episode.py ... --steps render --parallel 2` (pid 77413), with Blender workers (earlier 91495 / 95442).
- Progress: 1960/2170 frames at 16:45. Log: output/el-nino/full_render.log. The script prints "render EXIT" when done.
- Contact sheet already approved by the chief.
- Next steps:
  1. `WJH_ENGINE=eevee .venv/bin/python pipeline/make_episode.py episodes/2026-12-02-3-el-nino/episode.json --steps assemble,fb,qc`. sfx.json is ready; the test mix used real samples, 15 dB margin.
  2. `pipeline/qc_full.py episodes/2026-12-02-3-el-nino/episode.json "output/El Nino.mp4" output/el-nino/qc`. View every sheet.
  3. Check the odds beat: the bent storm column (with rain) must read while "storms nudge the jet stream" plays (~52.8 s).
  4. `lookgate.py compare "output/El Nino fb.mp4"`. Look rows must PASS.
  5. Make the cover, variant wjh_b, as "output/El Nino thumb.jpg".
  6. Re-check the facts (NOAA, 12 Nov).
  7. Check for duplicates (scheduled_posts, video_reels), then book with tools/fb_schedule_reel.py for "2026-12-02 08:00".
  8. Log the booking: posting-log row "Wed 2 #3", CODEX-LOG, dashboard `wjh-2026-12-02-3`. Report the IDs to the chief.
- Known script issue (pre-rules): the outro has a question and a share line. The rules apply to new reels, so this is accepted unless the chief says otherwise.

## 2. Thu 3 Dec set (all Phase 1 done unless noted; no Blender run yet)
| Slot | Episode dir | Voice / cover | State |
|---|---|---|---|
| 2 Dec 21:00 | episodes/2026-12-03-1-lava-fountain | Fenrir / wjh | Phase 1 READY. QC 9/10. Camera set back to v5 by me (v6 backup in $S/lava_ep_v6.bak.json). Night eruption lit as blue hour; lighting values are guesses. |
| 3 Dec 01:30 | episodes/2026-12-03-2-storm-charles | Sadaltager / wjh_b | Builder agent cut off by Claude quota (16:4x). Files exist (script, episode.json, builder, sfx.json, audio). Finish and verify Phase 1: QC score, py_compile, offline_check, sfx test mix. |
| 3 Dec 05:00 | episodes/2026-12-03-3-kim-train | Orus / wjh_b? (see post.md) | Rewritten to the rules, QC 9/10. On posting day re-check that "just left" is still true (France 24 expects him back 3 Dec); re-voice the hook if not. |
| 3 Dec 08:00 | episodes/2026-12-03-4-quad-jump | Sadaltager / wjh_c | Rewritten, QC 8/10, 105.7 s. Listen to "Malinin" and the room bed. |
- Dropped: Estonia border and bank failure (physical-events rule); their folders are marked DROPPED. Voyager light-day is parked as a reserve (partial folder).
- COVER ROTATION FIX: the strict A→B→C order after El Nino (wjh_b) gives lava wjh_c, Storm Charles wjh, Kim train wjh_b, quad jump wjh_c. The table above shows the builders' choices; use the strict order (circle/arrow only on C). Fri covers shift the same way.
- GPU order after El Nino: lava fountain → Storm Charles → Kim train → quad jump.
- Per episode: `bash $S/phase2_check.sh <ep_dir_name> <slug> <nbeats>`. It runs v5check on every beat, then a proxy and lookgate, in $S/proxy-<slug>.
- After that: stills preflight (`render_episode_v2.py ... <i> --still F,F --scale 0.5 --samples 32`) and a contact sheet, sent to the chief. On GO, the full render (`WJH_ENGINE=eevee make_episode.py ... --steps render --parallel 2`), then the same gates as El Nino.
- Post-render grade lift if p5 or saturation WARN: `ffmpeg -vf "curves=all='0/0.05 0.25/0.27 1/1',eq=saturation=1.2"` on the master before step_fb.

## 3. Fri 4 Dec set (draft: research/2026-12-02-fri-set.md, decisions at the bottom)
- 3 Dec 21:00, LA burn scar (Fenrir, wjh_c): forecast-only. The 07:00 daily research refreshes it; do not build before then.
- 4 Dec 01:30, ocean liner reef (Sadaltager, wjh): episodes/2026-12-04-2-ocean-liner-reef. Builder cut off by quota; most files exist (docs were being written). Finish Phase 1.
- 4 Dec 05:00, West Pier (Fenrir, wjh_b): episodes/2026-12-04-3-west-pier. Builder cut off by quota; no script.md or sfx.json yet; audio exists. Finish Phase 1.
- 4 Dec 08:00, Storm Argos (Sadaltager, wjh_c): not started. Reserves: Route du Rhum, MMX Phobos, Voyager.
- Builder briefs: research/2026-12-01-build-brief.md plus overrides (SCRIPT-RULES, sfx.json, camera v5, no Blender). Copy the prompt pattern from the lava/ocean briefs: exact files, "do not explore", report once.

## Background monitors
- Only the en_final.sh task above. No other monitors or agents are running; every sub-agent has ended (3 cut off by quota).

## Rules learned today
- Real-sample SFX are mandatory. qc_full fails a reel with no SFX stem or under 8 dB margin. Use REEL_SFX=0 only for re-assembling a booked reel.
- Camera v6 is not the default until the chief's A/B.
- Gemini TTS: gemini-3.8-flash-tts has a 100/day limit (resets ~16:00 MYT). The fallback is gemini-3.1-flash-tts-preview with the same voice.
- Keep three days of sets ahead. Machines are never idle: do CPU prep while the GPU renders.

## UPDATE 1 Dec ~22:45 MYT (session a38966ef)
- Starship PUBLISHED 21:00 (read-back OK). Lava fountain BOOKED 2 Dec 21:00: video 1061366680323408, post 122099205807568035, cover wjh_c. Re-check USGS HVO before 2 Dec 21:00 (next-fountain window 5–11 Dec is USGS-only).
- Lava frame incident: 6 raw frames were overwritten at 22:24 (03_spatter/0180, 04_peak/0060, 0140, 0200, 05_why/0250, 09_outro/0100) AFTER the master (22:20) and FB copy (22:23) were written, so the booked reel is fine. Re-render those 6 in Blender before any re-assemble (e.g. a YouTube/compilation rebuild).
- Storm Charles Phase 2 + stills agent has the GPU; sheet → chief before the full render.
- Sat 5 Dec set researched: research/2026-12-03-sat-set.md (decisions at the bottom).

- HYBRID RULE (chief, 1 Dec 23:00): EEVEE default (RT/GI, AgX, motion blur, 32–64 spp); Cycles+denoise only on hero close-ups, max 10% of frames; list ranges/% plus an EEVEE-vs-Cycles A/B still on every stills sheet.
- Cycles ranges must start and end on a camera cut, or at a whip/motivated transition in one-take reels (a mid-shot switch pops the look); may run slightly over 10%. List each range and its cut on the sheet.

## UPDATE 2 Dec 02:20 MYT (session a38966ef) — CURRENT STATE, read this first
Booked: Spain 2 Dec 01:30 (grandfathered), El Nino 2 Dec 08:00 (video 1183824937643906), lava fountain 2 Dec 21:00 (video 1061366680323408). Starship published 1 Dec 21:00.
To do on 2 Dec: verify El Nino published after 08:00; re-check the USGS HVO window (5–11 Dec) before lava airs at 21:00.
Storm Charles (3 Dec 01:30): Phase 2 done; v5check 10/10 PASS; hybrid cycles_frames (brace f341–357, lisbon f1–216, 8.9%, switches at whips). Stills FAIL quality (hook/form/jet/airport). A rework agent started 02:15; sheet v2 → scratch a38966ef…/sc_p3/sc_sheet_v2.jpg, ~06:30. Send it to the chief (session "HANDOFF-CHIEF.md dan RunPod render", local_37376682…). Need GO by ~10:00 MYT, else hold the slot. Full render: `WJH_ENGINE=eevee .venv/bin/python pipeline/make_episode.py episodes/2026-12-03-2-storm-charles/episode.json --steps render --parallel 2` (make_episode passes --range so the Cycles ranges work; do NOT use eevee_all). Cover wjh (A).
Code changes awaiting audit/commit permission: pipeline/blender/render_episode_v2.py (cycles_frames) and pipeline/make_episode.py (chunk split at range edges). Backups in scratch a38966ef…/sc_p2/*.orig.*.
Known shared bug: assetlib places 2nd+ copies of a library model wrongly (Storm Charles works around it by importing each prop fresh).
Next GPU queue: Storm Charles → Kim train (3 Dec 05:00, cover B) → quad jump (3 Dec 08:00, cover C) → Fri set (all need Phase 2 + hybrid ranges at cuts/whips + A/B still). Kim train: re-check "just left" on posting day.
Sat set: research/2026-12-03-sat-set.md (Wales rain forecast-only; Route du Rhum replaces Voyager).
Lava: 6 raw frames overwritten after export (list above); re-render them before any rebuild.

## STOP ORDER 2 Dec ~10:00 MYT (Irfan via chief)
All Facebook Page activity paused. WJH is stopped: nothing running. Storm Charles is NOT rendered or booked (stills v2 at scratch sc_p3/sc_sheet_v2.jpg, ready if the chief gives GO). Do not start ocean liner, West Pier, Storm Argos or new topics until the chief/Irfan lifts the stop. Booked lava fountain 2 Dec 21:00 stays.
