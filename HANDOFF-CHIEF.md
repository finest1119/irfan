# Chief handoff (Mac): read this first

Last updated 1 Dec 2026, ~17:00 MYT, by the previous chief session. That session was retired to save tokens.

Read [AGENTS.md](AGENTS.md) for the rules and [codex/TOPIC-BACKLOG.md](codex/TOPIC-BACKLOG.md) for topics. Then read only the files that the open item you are working on needs. Do not re-read the whole repo.

## Roles and sessions
You are the chief for 5 Facebook Pages. Irfan writes in Malay and wants short answers.

| Page | Machine / session |
|---|---|
| WJH | Mac WJH session |
| ED | Asus (bridge session "Asus ROG render machine setup") |
| DBT, KBD | Dell (bridge session "Dell G15 render machine setup") |
| SME | paused |

Find sessions with ListAgents. Bridge delivery is never confirmed.

Dashboard: https://claude.ai/artifact/WmZyrmitcETcMDhMMhaAww. Its ArtifactData collections are `data/status/posts` and `data/status/agents`. Pin every write with if_version.

## Open items (in priority order)
1. **WJH El Niño.** Booking 2 Dec 08:00 MYT. Mac Blender was resumed at ~16:00 on 1 Dec (Irfan: "hang boleh start rendering balik dekat MacBook ni"). The WJH session owns it. Next is lava fountain (2 Dec 21:00), then Storm Charles (3 Dec 01:30). Review each stills sheet before its full render.
2. **ED cloudy ice.** Asus render is due ~23:00 on 1 Dec. QC, then book 2 Dec 09:00. Asus reports the IDs.
3. **ED ME-duplicate "Hole in a Hill Becomes a Fridge."** This is Irfan's experiment: copy the structure of a top Mildly Elsewhere reel 1:1 with a twist; fiction is OK. Post it as the ED reel right after cloudy ice; the target is 3 Dec 20:30 or the earliest feasible slot.
   - Done: brief `research/me-top20/ED-TWIST-BRIEF.md`; script `research/me-top20/SCRIPT-FINAL.md` (9/10); voice `output/ed-hill-fridge/voice_v2/audio/voice.wav` (77.24 s) with timings.json; draft `output/ed-hill-fridge/render_manifest.json` (2318 frames).
   - Builder `page3/quality/ed_hill_fridge.py` has NEVER run. The previous agent hit the 5 h limit.
   - Chief decisions already made: accept 2.98 w/s, 77 s and the TTS 3.1-preview fallback.
   - Next steps:
     - Run the builder with `--pack` and fix errors until `output/ed-hill-fridge/scene_packed.blend` exists.
     - Make preview stills with a CPU-only render (`-t 4`, 25%, low samples) so the El Niño GPU work is not touched. Review `preflight_v1.jpg`.
     - Full render on RunPod (item 4).
     - Assemble with real SFX, QC, book.
4. **RunPod.**
   - `tools/runpod_render.py` (b1550cb) was tested on an RTX 4090: 10 frames, $0.06, pod terminated.
   - Usage is in `pipeline/quality/REMOTE-RENDER.md`. The key is in `.env.runpod` (git-ignored); never print it. SSH key: `~/.ssh/runpod_ed25519`.
   - Balance $15, auto-reload OFF (Irfan). Budget $3/reel, one pod at a time.
   - Try `--cloud COMMUNITY,SECURE` first (~$0.34/h, untested).
5. **ED bridge expansion joints.** Target 3 Dec 06:00. Asus v1 stills were sent back for REVISE. Fixes: winter→summer hook with the gap visibly closing by 3 s; bearing beat in context with visible slide; PBR grass, banks and water; no toy-car close-up; weathering. Wait for the v2 sheet.
6. **Dell.**
   - KBD teh tarik v3 master is rendering. Book it in a BM window (09:00–13:00 or 18:30–21:00 MYT).
   - Then DBT aircon, DBT QR (needs a fresh news peg; the 1 Dec 2025 peg is too old) and KBD kompang.
   - KBD profile picture: Irfan will supply his own image. The Dell token can't set it (error 283), so Irfan uploads it himself.
7. **Commit.** The AGENTS.md "events and disasters" WJH line is now committed with this handoff.
8. **YouTube.** Quota form submitted; wait for Google's email. Phone verification retry is Irfan's job.

## Token budget rules (Irfan, 1 Dec 2026: weekly quota was 54% used after ~2 days)
- **Retire long sessions.** When a session's context passes ~120k tokens, write or refresh a HANDOFF file and ask Irfan to start a fresh session. The biggest cost is re-reading a long context on every turn.
- **Background agents.** Brief them to report ONCE at the end. Do not let them leave background children that keep firing "waiting" notifications, because each notification costs a full chief turn.
- **Briefs.** Name the exact files to read, the exact output and a "do not explore" line. Builders must not grep the whole repo.
- **Chief turns stay thin.** No inline file dumps; view one contact sheet, not every still.
- **Watchdog** runs every 2 h. Routine tasks run on Sonnet where Irfan allowed it.
