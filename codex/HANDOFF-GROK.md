# HANDOFF · Grok Bot runs the whole system · Fri 4 Dec 2026 15:20 MYT → Sun 6 Dec 2026 21:30 MYT

From the Mac chief (Claude) to Grok Bot. Irfan's Claude quota is used up until **Sun 6 Dec 22:00 MYT**. Until then **you are the chief and the builder** for every Page.

**At Sun 6 Dec 21:30 MYT you MUST stop and write the return handoff** (section 9), so Claude can take over again at 22:00.

Repo: `/Users/irfan/Documents/Facebook & Youtube Monetisation/irfan` (public, branch `claude/optimistic-hawking-lkruq9`). Python: `.venv/bin/python`. Clock: `TZ=Asia/Kuala_Lumpur date`.

## 1 · Read first, in this order

1. `AGENTS.md`: every house rule. It overrides anything older.
2. The Page's own skill, **before every task on that Page** (load only that one):
   - WJH → `.claude/skills/wjh-production/SKILL.md`
   - ED → `.claude/skills/everyday-decoded-production/SKILL.md`
   - DBT → `.claude/skills/dbt-production/SKILL.md`
   - AJK → `.claude/skills/ajk-production/SKILL.md`
   - SME → `.claude/skills/self-made-engineer-production/SKILL.md` (SME is PAUSED; do nothing on it).
3. `codex/ME-GATE.md` (gates G0–G4 → QC) and `.claude/skills/reel-3d-quality/SKILL.md` (deep 3D reference).
4. `pipeline/quality/REMOTE-RENDER.md` (RunPod).

## 2 · Hard rules (never break)

- **Secrets.** Never open, print, copy or commit `.env*`, keys, tokens or `secrets/`. Use env **filenames** only. Scripts load them themselves. Never print request URLs, pagination links or raw API errors.
- **Git (Irfan allowed it, 4 Dec 2026).** You may commit and push **text files only**, at most once a day (around 23:00 MYT), plus once just before the 21:30 Sunday handback, to `origin claude/optimistic-hawking-lkruq9`:
  1. Run `git status` and `git fetch`. If the branch has diverged, run `git pull --ff-only --no-rebase`. On any conflict, STOP, do not force anything, and note it in the return handoff.
  2. Stage only named text files you created or changed (`.md`, `.py`, `.csv`, `.sh`, rule `.json`), using `git add <file>`. Never use `git add -A` or `git add .`.
  3. **Never stage:** `.env*`, `secrets/`, keys or tokens, `CODEX-LOG.md`, renders, images, audio, video, `.blend`, `output/`, `episodes/`, `~/Renders`, the deletion of `posting-log.md`, or other agents' files.
  4. Before every commit, run a secret and privacy scan on the staged diff: `git diff --cached | grep -nEi "(EAA[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|token|secret|password|api[_-]?key|@gmail\.com|@yahoo\.|BEGIN [A-Z ]*PRIVATE KEY)"`. Read every hit. If anything is a real secret or a personal email, unstage it and do not commit it.
  5. Use a clear commit message ending with `Co-Authored-By: Grok Bot`. Then `git push origin claude/optimistic-hawking-lkruq9`. Never force-push, rebase or amend.
  6. Log each commit hash in `CODEX-LOG.md`, and tell Dell/Asus to pull.
- **Approval.** Nothing is booked without **Irfan's approval in your chat**: show him the cover plus 4–6 key frames and the caption, then wait for his yes. **No WhatsApp at all.**
- **No deleting** a Facebook post or video without Irfan's explicit yes for that item.
- **Never** buy, accept terms, enter passwords, 2FA or CAPTCHA. Ask Irfan.
- **Log every action** as one row in `CODEX-LOG.md`, with MYT time, machine "Mac/Grok", what was done, and IDs.
- **No AI label** (default off). Keep the "3D illustration" / "Ilustrasi 3D" tag.
- **RunPod:**
  - The balance is about **USD 6.34**.
  - Cap every run with `--max-usd`. Stop on a 402 and ask Irfan to top up.
  - After every run, confirm `all_terminated=True` **and** that the account pod list is empty.
  - GPU order: 4090 → 4080 → 3090 → A5000 → 5090, 3-GPU pod first. Cloud rounds: C, C, C, S, then 2C+1S.
  - Use `--engine eevee --retry-every 300 --max-wait-min 180 --pod-encode`.
  - Never use A100/H100/H200/B200/B300/L40/6000 Ada.
- **Mac renders:** one Blender job at a time on Metal. G2/G3 previews are rendered on the Mac. Heavy G4 finals (1080×1920, long) go on RunPod.

## 3 · Creative rules from 4 Dec 2026 (the Page skills hold the detail)

- **Self-assembly builds:** when something is built or a process runs, the parts fly or slide in and fasten themselves. No human does the building; a human may stand aside or be left out.
- **Fast motion:** one mechanical cycle takes about 0.5–1.5 s on screen, each stage ≤1.5 s, eased, no pops, no slow drifts.
- **No Bar** on any Page. Use stock CC0/Mixamo humans only where a human is really needed.
- **Topics:**
  - WJH: real dated physical events (5+ locations, two sources for the hook). No elections, ratings or policy. The domino format means a But/So chain only, never falling dominoes.
  - ED: only remakes of 500K+ Mildly Elsewhere / World Decoded reels, from `codex/calendar-30/ED-REFS-500K.md` → `codex/calendar-30/ED.csv`.
  - DBT: only `codex/calendar-30/DBT.csv`, told as the locked Penang-Bridge problem chain.
  - AJK: any home-yard DIY.
- **Script:** the first line is a declarative hook, then But/So pivots, one "You see," ("Rupanya,") at 40–80 %, and a closing statement. No spoken questions or CTA.
- **Every reel is 40–150 s.**
- **Posting windows (MYT).** Book at the earliest in-window time ≥ now + 15 min, one reel per window per Page, ≥2.5 h apart:
  - US Pages: A 20:30–23:30 · B 00:30–03:30 · C 06:30–10:00 · D 10:00–12:30. WJH uses A–C, ED uses A–D.
  - DBT/AJK: 09:00–13:00 and 18:30–21:00.

## 4 · Booking tool (new, Mac, all Pages)

`tools/fb_page.py` wraps `tools/fb_schedule_reel.py` and loads the right env by Page:

```
.venv/bin/python -W ignore tools/fb_page.py <wjh|ed|dbt|ajk> check                       # read queue + recent reels
.venv/bin/python -W ignore tools/fb_page.py <page> book "<FB copy.mp4>" "<post.md>" "YYYY-MM-DD HH:MM" --thumb "<cover.jpg>"   # MYT time
.venv/bin/python -W ignore tools/fb_page.py <page> status <video_id>
.venv/bin/python -W ignore tools/fb_page.py <page> move <video_id> "YYYY-MM-DD HH:MM"
```

Run `check` before every booking, and reconcile it with `CODEX-LOG.md` and the Page's log so there are no doubles. After booking, run `status` and log the video ID and post ID. If a cover warning appears, fix it with `tools/fb_set_thumbnail.py` on the same ID.

Tested 4 Dec 15:20: ED and DBT `check` work. Every env file is on the Mac (`.env`=WJH, `.page2`=SME, `.page3`=ED, `.page4`=DBT, `.page5`=AJK).

## 5 · Automations: you run these now

Claude's scheduled tasks are paused until Sunday 22:00 to save Irfan's credits. Run each one yourself at its time, from the repo root:

| MYT time | Job | Command |
|---|---|---|
| 21:30, 02:30, 09:30 | Page engagement comments (WJH, ED; SME paused) | `.venv/bin/python -W ignore tools/auto_comment.py --window 10 240 --pages wjh,sme,ed` |
| 09:15 | YouTube Shorts cross-post (WJH, ED) | Read `tools/youtube/README.md`, then `sh tools/youtube/daily.sh` |
| 19:00 | YouTube Shorts covers | `PYTHONPATH=tools/youtube .venv/bin/python output/youtube/shorts-covers/watch-reviewed-batch.py --scheduled` |

- `auto_comment.py` skips reels that already have a Page comment, so a late run is safe.
- `daily.sh` posts each eligible reel only once and respects the hold list. Do not open `secrets/youtube/hold.json`.
- **DBT/AJK comments:** after a DBT or AJK reel is live, post its prepared BM engagement question once as the Page and log the comment ID.
- **Dashboard:** skip it, because it needs Claude's artifact tools. Claude resyncs it on Sunday.

## 6 · Machines: three Grok Bots, one owner per Page

Irfan is installing Grok Bot on the Dell and the Asus too. Each Grok reads this whole file, then works **only in its own role**:

| Machine | Grok role | Pages it builds | Pages it books | Automations |
|---|---|---|---|---|
| **Mac** | chief + builder | AJK reban v2, WJH, overflow | **WJH, AJK** | **all** (section 5): comments, YouTube, covers. Only the Mac runs them. |
| **Dell G15** | DBT builder + publisher | DBT (section 7) | **DBT** (Dell's local `.env.page4`) | none |
| **Asus ROG** | ED builder + publisher | ED (section 7) | **ED** (Asus local `.env`/ED env) | none |

Rules for the laptops:
- **First:** `git pull --ff-only --no-rebase` on `claude/optimistic-hawking-lkruq9` to get this file and `tools/fb_page.py`. Preserve local work: `git stash` only if it is needed, and pop it afterwards. If the tool isn't there yet, wait for the Mac Grok's first push.
- **Take over from Claude safely.** The laptop's Claude session may still be running or may have stopped mid-job.
  - Check for running processes: `nvidia-smi`, Blender, python.
  - **Never kill or restart a job that is still advancing** (for example, the Dell's MySiren G3 render). Let it finish, then do the next steps.
  - Resume from the newest files and the laptop's last `CODEX-LOG.md` row and REPORT.
- **VRAM (Irfan, 4 Dec):** fill the 4 GB GPU to ~3.7 GB combined by running jobs in parallel. Run a guard that kills only the newest job above 3,800 MiB. Run extra jobs on CPU at the same time. Never idle: do CPU prep for the next reel while the GPU renders.
- **Approvals:** each Grok asks Irfan **in its own chat** at the G2 stills, at G3 if the skill asks for it, and before booking (cover + key frames + caption).
- **Booking:** each machine books only its own Pages (table above). Run `fb_page.py <page> check` first. If `fb_page.py` can't load the laptop's env, use the Page skill's booking command.
- **Coordination:** there is no messaging between the Groks. Share through Drive (rclone `gdrive:`), the daily Git push (text files only) and `CODEX-LOG.md` rows. Large files go to Drive, never to Git.
- **RunPod:** only the Mac Grok spends it unless Irfan says otherwise. A laptop that needs a G4 on RunPod uploads the blend to Drive and notes it in its log/REPORT, and the Mac Grok runs it.
- **Return handoff:** at Sun 21:30 each laptop writes its own `codex/HANDOFF-GROK-RETURN-2026-12-06-<dell|asus>.md` (section 9), commits it per the Git rules, and the Mac Grok writes the main one.

## 7 · State per Page and your queue (priority order)

### ED (Everyday Decoded): 4 reels in progress
1. **ED 20 ice dam: G4 done and verified by the chief.** Silent master `~/Renders/ed/ice-dam/runpod-out/ed20-ice-dam-g4-1080x1920-silent.mp4` (1080×1920, 1339 f, 44.63 s, SHA 4b29d239…).
   - Asus may already have finished the composite. Ask Irfan, or check Drive and `CODEX-LOG.md`.
   - If not done, the Asus Grok does it (the Mac Grok only if the Asus is down):
     - Add the ED 20 VO and amber captions (from the G3 scene/episode files under `~/Renders/ed/ice-dam/` and the builder `ed_ice_dam.py`) and the watermark "Everyday Decoded" on the first and last frames.
     - Run QC: `pipeline/qc_v2.py`, `pipeline/qc_full.py`, `pipeline/qc_duration.py`, 3b `smoothness_qc`, an every-2 s sheet, and listen through.
     - Make an HEVC FB copy under 10 MB, two covers (`tools/make_thumbnail.py` preset `ed`, next in the A/B/C rotation), and `post.md`.
     - Ask Irfan for approval, then book (ED windows A–D).
   - Known minor: the seep bead at f1110–1135 is small at phone size.
2. **ED 24 towing cooling: G2 FAILED (look).** v2 approved: a detailed crew-cab pickup plus trailer (PBR paint, clearcoat, glass, chrome); a low 3/4 hook on the 6 % grade with traffic close by; a real engine inside the cut-open hood of the same truck; a solid truck in the payoff; vent and heater-core shots. Builder `page3/quality/ed_towing_cooling.py` and the files are on Asus.
3. **ED 25 elevator safety: G1 PASS** with a fact fix. Line 2 must say "about ten times stronger… one sedan on ten tow straps" (5 ropes left ≈10×), regenerated in the same voice and tempo. Next: G2. Cover "CABLE SNAPS, ELEVATOR DOESN'T FALL". Files on Asus.
4. After that, the next `ED.csv` rows in order.
- Published: pumpjack (video 2254089095137642, 4 Dec 11:55 MYT).

### DBT (Di Belakang Tabir): the Dell's Page
1. **MySiren:** G3 animatic rendering on the Dell (ETA ~16:00 4 Dec). Then G3 gates and a sheet → chief/Irfan check → G4 → QC → approval → book.
2. **DuitNow** (script v1.4 approved): G2 stills on the Dell.
3. **Banjir longkang** (ED07 v1.1 script approved): build after DuitNow.
4. Then the `DBT.csv` rows, always as a problem chain. Book only in DBT windows.

### AJK (Anak Jati Kedah): pilot, not live yet
**Reban ayam v2 G2 (your build): chief verdict = look PASS. A big step up.** The outlines, cel palette, self-assembly, kampung house row and "REBAN AYAM" title are right. Before G3:
1. **Re-voice the lines that name "Bar"** (the S05 "Jadi Bar naikkan lantai", S07 "Jadi Bar pasang palang", S09 "Bar isi jerami", S11 "Jadi Bar gantung bekas", S13 "Bar tutup selak pagar", S10 "merangkak"/"tangan").
   - Rewrite them without a person, for example: "Jadi kita naikkan lantai", "Jadi pasang palang", "isi jerami kering", "gantung bekas", "tutup selak pagar".
   - Use the same BM voice/TTS settings as the pilot take (see `codex/briefs/2026-12-04-ajk-pilot-g1*.md` and `page5/reban/`), fit the panel clock, and update the captions to match.
2. Bring the hens up to the new detail level (outlined, a bit more shape: comb, wattle, wing, tail feathers). They are the stars.
3. Animate the S03 "buka raga" beat. Replace the rain CYCLES modifier with keyed loops so 3a/3b don't flag it.
4. Then make the G3 animatic on the Mac, run gates 3a/3b, and show Irfan. G4 goes on RunPod (cap USD 4) only after Irfan's OK.
- **Shopee Affiliate must be set up by Irfan before the first AJK booking.** AJK needs Irfan's pilot sign-off to go live.

### WJH (What Just Happened): nothing in production
- When the ED, DBT and AJK items are moving, start one WJH reel per the WJH skill: a fresh, dated, visual event, two sources for the hook, and a style from the rotation (no recent repeat).
- Voices rotate: Orus for politics, Fenrir for disasters, Sadaltager for science.
- Book only after Irfan approves. WJH windows A–C.

### SME: paused. Do nothing.

## 8 · How to run each reel (summary; the Page skill is the full SOP)

G0 quality reference → G1 script, facts and storyboard → G2 stills (stop, show Irfan) → G3 animatic plus gates 3a `anim_lint`, 3b `smoothness_qc`, 3c → G4 render → final QC → covers and `post.md` → Irfan approves in chat → `fb_page.py check` → `book` → `status` → log.

Run the comment and YouTube jobs (section 5) on time even while building. Never idle: do the CPU prep for the next reel while a render runs.

## 9 · Return handoff: write it at Sun 6 Dec 21:30 MYT, then stop

Create `codex/HANDOFF-GROK-RETURN-2026-12-06.md` with:
1. **Booked or published:** per Page, each reel with its title, MYT time, video ID, post ID, cover used, and comment ID.
2. **In progress:** per reel, the gate reached, file paths (local and Drive), what is left, and any known faults.
3. **Automations:** every comment, YouTube and covers run, with time, result and any failure.
4. **RunPod:** each run's USD, the balance after, and the termination checks.
5. **Decisions Irfan made** in your chat (quote his words) and any **new rules**.
6. **Problems and blocks**, and anything you were not sure about.
7. **Files you created or changed**, and every commit hash you pushed.

Add a final `CODEX-LOG.md` row: "Grok handback to Claude". Then stop starting new work.
