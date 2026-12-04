# Chief handoff (Mac): read this first

## ▶ RESUME HERE (3 Dec 2026 ~10:30 MYT, previous chief session retired)
1. **Pool-pop BOOKED 4 Dec 01:00 MYT** (video 1996126098022657, post 122111254893556485, cover C). Verify it went live after 01:00; auto_comment 02:30 covers it. Frames/blends in ~/Renders/ed-pool-pop/ (keep blend until YouTube Short). Irfan's lessons are in the reel-3d-quality skill (blue groundwater, no opening-angle matching) and AGENTS (Page = Everyday Decoded). History: G4 render was LOCALLY on Mac (nohup, started 07:20; Cycles range 1930–2042 then EEVEE 2043–2237; ~2,000/2,237 frames at handoff). Log: `/private/tmp/claude-501/-Users-irfan--claude-spares-spare-5zYRzD/f1f92d25-03e5-459b-8835-887780240047/scratchpad/render_mac.log` (ends with ALL_DONE). If the Mac rebooted or it stopped, rerun `bash output/ed-pool-pop/render_mac.sh` (resumable, skips existing frames). Frames: `output/ed-pool-pop/frames/`.
2. When done: `.venv/bin/python page3/quality/ed_pool_pop_assemble.py` (Codex R; voice+SFX+amber captions+watermark+FB copy+covers+QC) → chief views `page3/output/pool pop sheet.jpg` + listens → report to Irfan with the reel. **Do NOT book** until Irfan reviews. Then move frames + .blend to `~/Renders/ed-pool-pop/` (Drive backup clog, memory `runpod-upload-path`).
3. **Codex job S DONE 10:39** (chief review PASS, shown to Irfan 3 Dec ~10:45; awaiting his OK): new DBT calendar per Irfan's new strategy (big Malaysian why/how topics like Penang Bridge, KLCC, highways; keep MySiren; drop trivial gadget topics). Output `codex/calendar-30/DBT.csv` + `DBT-STRATEGY.md` (old kept as DBT-v1-archive.csv); output log `/private/tmp/claude-501/-Users-irfan--claude-spares-spare-5zYRzD/f1f92d25-03e5-459b-8835-887780240047/scratchpad/codex_S_out.md`. Chief reviews, then shows Irfan.
4. **Daily target now** → [PLAN-8-REELS-DAY.md](PLAN-8-REELS-DAY.md): FB ED 4, WJH 2, DBT 2; YouTube Shorts from those (Irfan must create DBT channel). KBD + SME paused. **Dell + Asus OFF** (ask Irfan to switch on). Phase A (reach ME standard per Page) = RunPod; Phase B = 3 machines.
5. **RunPod upload**: Mac→pod scp is 15–20 KB/s while Google Drive backs up ~/Documents. Use rclone remote `gdrive:` (installed, shared client_id; own OAuth project rclone-render-516602 parked until the uploader site is hosted) to put blends on Drive → `--blend-url`, always `--pod-encode`. Irfan may have Drive sync paused; ask before resuming. Delete Drive blends only after FB live + YouTube Short uploaded.
6. **Claude API vision QC (new 3 Dec):** `ant` logged in on Mac (\$100 credits). Run `.venv/bin/python tools/vision_qc.py --sheet <sheet.jpg> --script <post.md> --page <wjh|sme|ed|dbt|kbd>` as a pre-screen before chief review (~\$0.07–0.15/reel, cap --max-usd 0.50). .venv pip is broken (files deleted ~2 Dec 22:10); repair later.
7. Other state 3 Dec: Asus ED reels booked (window hole 3 Dec 09:00, jar lid 3 Dec 20:30, side mirror 4 Dec 09:00; IDs in CODEX-LOG). anim_lib v1 = 18 modules 3c PASS. RunPod tool robustness fixes done (job I). macOS crash dialog off (Irfan OK); Codex briefs must NOT run Blender (sandbox abort), chief renders. Pool-pop voice tooling fixed (venv huggingface_hub restored; Whisper reads wav path).


Last updated 2 Dec 2026, ~14:10 MYT, by the chief session that took over at 11:28 (assets session). Retire it and continue from here in a fresh session.

Read [AGENTS.md](AGENTS.md) for the rules. Then read only the files that the open item needs. The last ~40 rows of `CODEX-LOG.md` have the details.

## PAUSE lifted (Irfan 3 Dec ~12:45 MYT)
Scheduled tasks re-enabled. Phase A pilots per PLAN-8-REELS-DAY.md "Execution strategy"; briefs in codex/briefs/2026-12-03-*.md. KBD + SME stay paused.

## #0 NEXT WORK: new ED reel "Pool popping" → [HANDOFF-ED-POOL-POP.md](HANDOFF-ED-POOL-POP.md)
Irfan approved 2 Dec ~16:00 (exception to the pause; first real test of the Animation SOP). **Codex builds, Claude directs/QC** (Codex CLI works: `codex exec -s workspace-write`). Audience rule: only KBD/DBT are Malaysian; WJH/SME/ED are US (memory `page-audiences`).

## Daily target (Irfan 3 Dec) → [PLAN-8-REELS-DAY.md](PLAN-8-REELS-DAY.md)
FB: ED 4, WJH 2, DBT 2; YouTube Shorts from those (new DBT channel). **KBD + SME paused. Dell + Asus OFF** until the chief asks Irfan to switch them on. Phase A (reach ME standard per Page) = RunPod; Phase B = Mac+Dell+Asus only.

## Older scale-up plan → [PLAN-9-REELS-DAY.md](PLAN-9-REELS-DAY.md)
Phase 0 now: Animation SOP + pool-pop reel + 100-frame benchmark on Mac/Dell/Asus/RunPod (Codex). **Status 2 Dec 22:20:** benchmark DONE (s/frame median): Mac 7.94, Asus 5.28, Dell 4.66, RunPod 1×4090 Secure 1.89 (~1.3 h/reel on 1 GPU, ~$0.11 test). Asus ED window hole/jar lid/side mirror: chief GO, slots 3 Dec 09:00 / 3 Dec 20:30 / 4 Dec 09:00 MYT booked by Asus 22:45 (IDs in CODEX-LOG). anim_lib v1 DONE 3 Dec: all 18 Pool Pop modules pass gates 3a/3b/3c (REGISTRY.md); S07 retimed. Pool-pop run-to-finish (Irfan 3 Dec): voice done, G2 PASS (v4), G3 PASS, G4 rendering LOCALLY on Mac since 07:20 (RunPod upload from Mac only 15 KB/s; Drive desktop upload failing) via `bash <scratchpad>/render_mac.sh` → output/ed-pool-pop/frames (resumable: rerun page3/quality/ed_pool_pop_render_mac.py per range). Then `.venv/bin/python page3/quality/ed_pool_pop_assemble.py`, QC, chief review, report to Irfan; NO booking until he reviews. RunPod robustness fixes DONE offline (Codex job I, 14 tests); first live use will prove them. Older status 17:50: SOP steps 1–2 done, anim_lib v0 building (Codex job D); pool-pop script v1.1 + G0/G1 done; benchmark Mac 7.94 s/frame median (~5.4 h/2,300-fr reel), RunPod no Community 4090 capacity (retry `python3 tools/runpod_bench.py --run --max-usd 0.60`), Dell after DBT aircon, Asus pending Irfan's OK in its session. Kit: Drive runpod-scenes/bench-phase0/. Phase 1 = 7/day (ED 4, others 1). Phase 2/3 = 9/day (ED 5, WJH 2, KBD 1, DBT 1). RunPod community = 2 ED/day. YouTube 7 Shorts/day needs the quota increase.

## #1 NEXT WORK: Animation SOP → [HANDOFF-ANIMATION-SOP.md](HANDOFF-ANIMATION-SOP.md)
Irfan's verdict on Hill Fridge v2: script, camera and VO are OK; animation is not smooth like ME. He approved a system-wide fix: rules + an open-ended Blender process library + automatic pop/smoothness gates + animation in the shot list + a 4-scene test before rollout. **Not ad hoc.**
- **Assets DONE (2 Dec):** Irfan approved; standing rule = keep a stock, download missing assets per video without re-asking (memory `asset-stock-policy`, skill reel-3d-quality "Asset stock").
  - Poly Haven: 1,415 assets / 13.9 GB at 2k (`pipeline/quality/library.json`, `fetch_library.py`; map in `pipeline/quality/ASSET-PLAN.md`), incl. 27 `anim:*` assets for the 4 test processes.
  - CC0 gap stock ~0.5 GB in `assets/cc0/{ambientcg,polypizza,kenney}` (low-poly: background only). NOT yet in `assets/cc0/manifest.json`/`tools/fetch_cc0.py`, so laptops can't re-fetch it yet. Kenney Commercial/Industrial/Train kits stalled; retry later.
  - Build in Blender: bus, aircraft, excavator, ATM, escalator, lift, mosque, kampung house, durian, rubber tree, lightning.
  - Mixamo: 14 animations (FBX, no skin) in `assets/mixamo/anims/` (gitignored, README). Irfan's free Adobe ID is logged in to Claude in Chrome; use Chrome for downloads (the built-in pane needs a manual Save click). No hammering anim exists.
- **Token plan:** one-off ~1–2 M, spread over days.

## Roles and sessions
You are the chief for 5 Facebook Pages. Irfan writes in Malay and wants short answers. Don't be a yes-man: check the rules and files before agreeing.

| Page | Machine / session |
|---|---|
| WJH | Mac session "WJH handoff" (local_aa6e20e6-f861-43f2-9015-36f26e15561b) |
| ED | Asus (Remote Control "Asus ROG render machine setup"); the Mac can also publish ED via `.env.page3` (see below) |
| DBT, KBD | Dell (Remote Control "Dell G15 render machine setup") |
| SME | paused |

Find sessions with ListAgents. Remote Control delivery is never confirmed.

Dashboard: https://claude.ai/artifact/WmZyrmitcETcMDhMMhaAww

## Rules decided 1–2 Dec
- **Engine:** EEVEE by default, Cycles ≤10% on close-up/hero shots, all Pages. Approved exceptions: ED jar lid ~60%, ED side mirror ~50%, DBT aircon 13.2%.
- **Cut-to-cut:** every Cycles range starts and ends on a camera cut or whip. TODO: write this into AGENTS.md + the reel-3d-quality skill (still not done).
- **Returning to the opening frame is OPTIONAL** (Irfan 2 Dec; AGENTS.md updated; memory).
- **Script rules (1 Dec):** close on a statement, no question or CTA.
- **Gated ME process** (Hill Fridge v2 model): G0 ref pack → G1 shot list → G2 storyboard PAIRS vs ME → G3 animatic → G4 final. This is the standard to extend to all Pages.

## Hill Fridge v2: DONE and booked
- **Booking:** ED 2 Dec 11:30 MYT, video 1819498005935172, post 122110677753556485, cover C. The 20:30 slot was taken by Water Tower.
- **Comment:** posted 11:47 (1819498005935172_976739475517420). auto_comment.py needs `.venv/bin/python` (system python3 lacks dotenv).
- **Files:** page3/output/hill fridge.mp4, `hill fridge fb.mp4`, thumbs and post.md. Builder `page3/quality/ed_hill_fridge_v2.py`. Plan and log in [HANDOFF-ED-HILL-FRIDGE-V2.md](HANDOFF-ED-HILL-FRIDGE-V2.md).
- **ED publishing from the Mac:** the scratchpad wrapper `ed_fb.py` (loads `.env.page3` into tools/fb_schedule_reel, state file page3/output/api-posts.json). It lives in the scratchpad, so recreate it if it's gone. Never print .env contents.
- **Spend:** RunPod for v2 was $2.18. Balance $9.71.

## RunPod (tools/runpod_render.py)
- **Proven 2 Dec (Hill Fridge v2 final, 1 pod 3×4090 SECURE, 30 min, $1.32):**
  `python3 -u tools/runpod_render.py <scene.blend> --frames 1-N --out <frames> --engine eevee --cycles-ranges <ranges.json> --gpus-per-pod 3 --max-usd 3.00 --min-cap-minutes 45 [--blend-url <drive id>]`
- **New features 2 Dec (built offline, not yet proven on a real pod):**
  - Each pod is terminated as soon as its own frames are verified.
  - Parallel pulls (`--pull-streams`).
  - `--boot-retries 2`: a failed SSH boot is replaced with the next GPU.
  - `--pod-encode`: the pod encodes an mp4 segment, for when the Mac internet is slow.
  - Docs in pipeline/quality/REMOTE-RENDER.md.
- **Google Drive:** the Drive for desktop sync of `hill-fridge-v2_bdd76947.blend` never got an item id; the app may be stuck. Check or restart Drive before relying on `--blend-url`. With good internet, the Mac upload (~30 s) is fine.
- **Mac internet** dropped ~04:30–09:59 on 2 Dec, which stalled the session. Use `networkQuality` to check before big pulls.

## Open items
1. Animation SOP (above).
2. Dell: DBT aircon QC sheet due ~17:45; book 18:30–21:00 only after chief QC PASS. KBD teh tarik late comment skipped (Irfan). Asus: window hole / jar lid / side mirror → assemble + QC only, NO booking until Irfan reviews.
3. **Old-system bookings still queued:** KBD pilot v5 2 Dec 12:45 → Irfan: let it air. Still undecided: ED Milk 3 Dec 01:00, ED bridge 3 Dec 06:00, DBT kolam v3 3 Dec 20:45.
4. **Watchdog redesign** (heartbeat, frame-based idle check, push alerts): proposal parked. The watchdog is disabled during the pause.
5. **YouTube:** quota form pending at Google.

## Token budget rules (Irfan, 1 Dec 2026)
- Retire a session past ~120k context: refresh this file and continue fresh.
- Brief sub-agents with exact files and "do not explore"; they report once.
- Chief turns stay thin: view one contact sheet, not every still.
- Paid jobs run as single bounded commands with a cap.

## Chief state · 4 Dec 2026 ~02:40 MYT (session 05eb333a retiring for context)
- **Booked:** ED grain bin 4 Dec 06:30 (video 1146499624885209). Earlier: WJH San Ysidro 3 Dec 21:50, ED Pool Pop 22:00, ED Side Mirror 4 Dec 01:00, DBT Penang live.
- **Awaiting Irfan OK:** WJH encryption final (chief PASS; FB copy ~/Renders/wjh/encryption/g4/encryption fb.mp4; WA review sent). If OK: book WJH window B before 03:30 or C from 06:30 (Codex, after the queue check), then WA booked copy.
- **AJK:** Page renamed Anak Jati Kedah, @anakjatikedah.my. Pilot "Reban ayam laman rumah" (hook "bela ayam sendiri kat laman rumah", ends "Tahniah… reban ayam sendiri kat laman rumah"; hens from panel 1). Codex doing the G2 fixes → G3 (brief codex/briefs/2026-12-04-ajk-pilot-g1.md). Pilot → show Irfan at G3. Caption = Agro Buff format + Shopee placeholders + "Cuba komen…". Irfan sets up Shopee Affiliate before the first AJK booking.
- **Dell:** DBT SPM master rendering (G3 PASS); DuitNow QR G1 OK (trim VO), G2 queued after the master.
- **Asus:** ED stock mode on RunPod until the credit is gone. Pumpjack G3 PASS → G4 on RunPod via Mac (Asus sends split blend parts + POD-SPEC; Mac Codex reassembles, rclone gdrive:, runs tools/runpod_render.py per the RunPod rules). Ice dam G2 CONDITIONAL → G3. Asus has no rclone/RunPod key; offered Irfan to set up rclone (his Google login).
- **API credits:** tools/chief_review.py, api_text.py, api_ledger.py live (stop at $79). Use chief_review for first-pass verdicts; the chief opens images only on REVISE/pilot.
- **Rules added 3–4 Dec:** posting windows; WA --review; laptops may run parallel renders (VRAM ≤3.6 GB); ED RunPod stock mode; PRODUCTION-TIME.md gate logging; AJK hook promise = final shot.
- **03:25 update:** ALL Codex (Mac + Asus, same ChatGPT account) hit the usage limit until 10 Dec 15:38; buying credits is Irfan's call. RunPod EEVEE fails on pods ("Graphics setup failed", needs a headless EGL fix) → pumpjack G4 renders locally on Asus (Claude light work). AJK pilot G3 done (~/Renders/ajk/reban/g3/), sent to Irfan for pilot OK. SPM v1.3 WA review sent 03:13 for 09:00 (Dell holds the booking until Irfan's OK; the 2018 source was dropped).
