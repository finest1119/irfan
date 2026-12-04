# Reel production time

Backfill for 2–3 December 2026, through the chief’s 3 Dec 23:36 entry. All times are MYT. A time without a date is on **3 December**. Start is the first recorded episode-specific brief or G0 checkpoint. Final QC is the chief’s final picture decision. Total hours measure elapsed wall time between those two entries, including overnight gaps.

| Page | Video | Machine | Start (brief/G0) | G1 | G2 sent | G2 approved | G3 sent | G3 approved | G4/master done | Final QC | Irfan OK | Booked | Posted | Total hours | Chief-review wait hours | Render hours | Revision rounds (G2/G3) | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ED | Pool Pop | Mac M2 Pro | 2 Dec 15:45 | 2 Dec 17:30 | ? | 06:46 | ? | 06:47 | ≤11:53 | 11:53 | ≤12:05 | 12:05 | ? | 20.13 | ? | 4.27 main pass | 3 / 0 | G2 fixes ordered at 05:09, 05:48 and 06:24. Two cloud transfer attempts preceded the local 07:20–11:36 render. A caption collision required 55 replacement frames, the last written ~11:47. Booking moved at 21:32 to 22:00. |
| ED | Side Mirror | Asus ROG | ? | ? | ? | 1 Dec 19:32¹ | ? | ? | ≤2 Dec 20:20 | 2 Dec 22:14 | ? | 2 Dec 22:45 | ? | ? | ? | ? | 1¹ / ? | Legacy preflight v1 returned at 19:22, v2 conditional pass, then reflection fix. Frames done 2 Dec 11:39. Sheets went to Irfan at 20:20, with review later delegated to the chief. Asus booking time is quoted inside a log row headed 22:21. Slot moved to 4 Dec 01:00. |
| ED | Grain bin (#19) | Asus ROG | 14:16 | 14:24 | ? | 16:25 | ? | 18:31 | ? | 4 Dec by 00:42 (chat approval per brief) | 4 Dec 00:43 (scheduled for 06:30) | ? | 10.10 | ? | ? | 1 / 0 | First G2 failed 15:20. Conditional v2 pass required a clearer crust and air cavity. Chief released G4 at 18:31. Final QC 4 Dec 00:13. WhatsApp review sent 4 Dec 00:25 MYT with the alternate cover. |
| WJH | Cygnus XL lab delivery | Mac | 13:22 | 13:24 | 13:24 | ? | ? | ? | ? | ? | ? | ? | ? | ? | 0.02 to rejection | ? | 0 / ? | Chief rejected the pilot at 13:25. The replacement flood story has its own row. |
| WJH | San Ysidro border flood | Mac M2 Pro | 13:31 | 13:31 | 13:31, 13:39² | 13:48 | 14:51, 16:20 | 16:21 | ~19:59 | 20:31 | 21:02 | 21:04 | ? | 7.00 | 0.35² | ~3.36 frame span | 1 / 1 | First topic-specific G0/G1 handoff at 13:31. G2 passed with fixes. G3 returned at 14:55, then passed with two fixes. Final submitted 20:27. Booking moved at 21:32 to 21:50. |
| WJH | Encryption statement | Mac M2 Pro | 22:47 | 23:28 | 23:35, 23:56 | review 2 PASS³ | 4 Dec 00:24 | ? | ? | ? | ? | ? | ? | ? | 0.02 so far | ? | 1 / 0 so far | Stopped for fact check at 22:53, resumed on corrected brief at 22:56. G1 draft 23:04, voice conform 23:28. Chief requested a larger-scale setting at 23:36. Revised G2 returned at 23:56. Chief passed review 2. G3 delivered for chief review. |
| DBT | Kabel Jambatan Pulau Pinang (KBL) | Dell G15 | 13:55 | ? | ? | 15:23 | ? | 17:18 | ≤21:49 | 21:49 | 22:01 | ? | 22:02:33 | 7.90 | ? | ? | 0 / 0 | Start is the Mac brief dispatch. G2 passed conditionally. Master job reported running at 17:48. Dell confirmed publication on the existing video ID 2334505517090587. The 21:53 Mac review download gives no Dell render finish time. |
| DBT | Kertas SPM masuk bilik kebal | Dell G15 | 14:16 | 15:10 | ? | 21:07 | ? | 23:08 | 4 Dec 02:36 | 4 Dec 02:40 | ? | ? | ? | ? | ? | ? | 1 / 0 | CPU prep assigned 14:16. G1 first conditional at 14:43, v1.1 accepted 15:10. G2 failed 17:47, v2 cleared conditionally. Master and QC times per brief. Mac final review 2026-12-04 02:43 MYT: REVISE. WhatsApp review withheld. |
| AJK | Hujan lebat, jerami kering | Mac | 22:30 | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? / ? | First rebrand brief. Twelve-shot coop script recorded at 22:44. The three rendered stills were branding tests. |
| AJK | Reban ayam laman rumah | Mac | 4 Dec 00:07:59 | 4 Dec 00:15 | 4 Dec 01:58 | 4 Dec 02:00 REVISE → G3 | 4 Dec 02:50 | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? / ? | G2 revise → G3. Corrected 132.100 s animatic. G3a/b pass, 22 G3c comparisons, vision PASS. Chief draft CONDITIONAL; operating decision pending. |

**Reading the entries.** A question mark means the event or duration lacks a supported time. “≤” gives a documented upper bound. “~” marks a filesystem mtime or a duration derived from mtimes. Booked records when the booking was made. Posted requires a publication record. Revision counts track chief-requested resubmission rounds. Conditional fixes carried into the next gate do not add a round. A zero applies only through the recorded decision.

¹ Side Mirror’s dated preflight is the predecessor to the formal G2 process. It is included at the brief’s request. The other two reels in its legacy release batch have no documented ME-Gate entry.

² The flood pilot’s G2 submissions were builder handoffs for the chief to render locally. The 21 minutes from handoff to decision comprise 3 + 9 minutes at G2, 4 + 1 minutes at G3 and 4 minutes at final. The G2 portion includes chief-side rendering. The master mtime is from `~/Renders/wjh/border-flood/g4/border flood.mp4`. The 3.36 h frame span runs from ~16:36:30 to ~19:58:17 in its sibling `frames/` directory and includes retakes and intervening checks. Pool Pop’s 4.27 h covers the main local render only.

## Elapsed time by Page

| Page | Videos with both endpoints / tracked | Mean hours | Range, hours |
|---|---:|---:|---:|
| ED | 1 / 3 | 20.13 | 20.13–20.13 |
| WJH | 1 / 3 | 7.00 | 7.00–7.00 |
| DBT | 1 / 2 | 7.90 | 7.90–7.90 |
| AJK | 0 / 2 | ? | ? |
| SME | 0 / 0 | ? | ? |

Pool Pop had the longest recorded gate interval. **G1 to G2 approval took 13 h 16 min**, spanning overnight animation-library work, integration, three storyboard revisions and gaps without activity timestamps. The first failed G2 review to approval accounted for 1 h 37 min of that interval. Its main local render took another 4 h 16 min. For San Ysidro, full-resolution frames and retakes spanned about 3 h 22 min of the 7 h total. The G3 revision alone took 1 h 25 min from rejection to resubmission. For Penang, 4 h 31 min elapsed between G3 approval and final QC, including queueing, rendering and checks. Laptop handoff times are incomplete, so a cross-Page split of render, revision and chief wait hours is unknown.

The event times come from the dated [production log](../CODEX-LOG.md), including Asus and Dell reports relayed by the chief. Episode-specific evidence includes the [Side Mirror preflight](../page3/_qc/2026-12-04-ed-18-side-mirror/PREFLIGHT.md), [flood final report](briefs/2026-12-03-mac-wjh.REPORT.md), [encryption report](briefs/2026-12-03-mac-wjh-encryption.REPORT.md), [Penang brief](briefs/2026-12-03-dell-dbt-penang.md), [AJK rebrand report](briefs/2026-12-03-ajk-rebrand.REPORT.md) and [replacement pilot brief](briefs/2026-12-03-ajk-pilot-reban.md).

- 2026-12-04 00:00 MYT · WJH encryption G3 started on Mac after receipt of chief G2 review 2.
- 2026-12-04 00:07 MYT · WJH encryption G3a verified. Full animatic rendering on the Mac.
- 4 Dec 00:18 MYT · WJH encryption G3 render and 11 cut-entry retakes finished. The main frame pass took 16 min 55 s.
- 4 Dec 00:22 MYT · WJH encryption final captioned encode passed G3b, 1,937 frames.
- 4 Dec 00:24 MYT · WJH encryption G3c production comparison complete, vision PASS, G3 sent for chief review.

³ The chief row labels G2 approval “4 Dec 23:57”, later than the observed G3 start at 4 Dec 00:00 MYT. Approval is explicit in the brief. Its exact timestamp and wait duration remain unverified.

- 2026-12-04 00:27 MYT · Mac WJH encryption G4 started after chief G3 PASS with fixes.

- 4 Dec 00:24:31 MYT · AJK Reban ayam laman rumah G2 GPU work began after WJH G3. The first still sheet passed vision QC at 00:30. At 00:32 the Mac queued the remaining proofs behind WJH G4. This is an interim checkpoint.

- 2026-12-04 01:48 MYT · Mac WJH encryption · G4 completed 1,937 native 1080 × 1920 EEVEE frames on Metal, 32 samples. Final assembly started.

- 2026-12-04 01:51 MYT · Mac WJH encryption · Both exports, cover variants, ffprobe measurements and full technical QC available for inspection.

- 2026-12-04 01:57 MYT · Mac Codex · WJH encryption FINAL STOP. Both exports pass full QC, v2 PASS, vision PASS (0 blockers, 3 minors), chief draft REVISE. Chief decision and human listen pending. WJH Graph 0 scheduled, 32 reels. WhatsApp review video + B cover confirmed, proposed 4 Dec 02:11 MYT. No booking. Sheet ~/Renders/wjh/encryption/g4/qc/FINAL-SHEET.jpg.

- 2026-12-04 02:01:36 MYT · Mac Codex · AJK reban G3 CPU preparation. Chief G2 REVISE received at 02:00 MYT. Reusing the recorded BM take and G2 set. Branch pulled up to date.

- 2026-12-04 02:09:08 +08 · Mac Codex · AJK reban G3a passed (builder and packed scene, zero unresolved). WJH process check empty. Full 3,963-frame, 30 fps EEVEE animatic started at 540 × 960, 16 samples.

- 2026-12-04 02:10:49 MYT · Mac Codex · Before the main pass, corrected the house stair supports and background rails and increased S14 hatch clearance over the egg. Rebuilt and rechecked G3a. First-pass frames retained privately. WJH absent at the second start, Metal confirmed in Blender.

- 2026-12-04 02:16:06 +08 · AJK reban · Mac Codex reviewed the first decoded shots. Retained f1–669. Resumed at S04 after moving Bar off the vegetable bed, pinning his grip to the perch itself and clearing the spill silhouette. Source and scene G3a still pass; WJH check empty.

- 2026-12-04 02:18:18 +08 · Mac Codex · AJK hand-surface audit: attached the S09 rear board to the carried box. Five posed samples now touch; S11 cord tension follows the raise. Preserved f1–1148 and resumed on Metal at f1149 after another empty WJH check. G3a passed again.

- 2026-12-04 02:21:52 +08 · Mac Codex · AJK G3: phone-size profile check confirmed visible fingers on the front batten and work step. Reframed S04–06 and tracked the actual egg for the S14 insert. Retained unchanged frames; Mac GPU guard passed, packed scene + builder lint PASS.

- 2026-12-04 02:29:04 +08 · Mac Codex · AJK G3b preflight. Projected the actual working material for all 12 process regions. Default thresholds identified 13 quiet S07 intervals. Restaged the long perch as a carried, rotating rail that descends into its brackets. Retaking S07, retaining unaffected frames.

- 2026-12-04 02:30:55 MYT · AJK reban · The revised S07 passed all 313 decoded, captioned frames at default G3b thresholds, zero POP/DEAD. The Mac resumed the outstanding later frames.

- 2026-12-04 02:44:27 MYT · Mac Codex · AJK G3: initial vision FIX (closing Page plate). After the initial unconfirmed API connection, vision returned one blocker and four minors. Added a native-resolution two-line overlay over all frames, strengthened the Tahniah entry caption and shaded the eggshell. Mac WJH guard passed before S14 retakes. Rechecking the complete encode.

- 2026-12-04 02:43:12 MYT · Mac Codex · AJK reban · G3a final scene and source pass, 0 failed and 0 unresolved.

- 2026-12-04 02:44:25 MYT · Mac Codex · AJK reban · G3b final corrected encode passes, 0 POP / 0 DEAD across 3,963 native frames, 132.100 s.

- 2026-12-04 02:44:30 MYT · Mac Codex · AJK reban · G3c 22 voiced-clock process comparisons produced; production review completed against G2 and private G0. Chief sign-off pending.

- 2026-12-04 02:45:09 MYT · Mac Codex · AJK reban · G3 vision PASS after native plate correction, 0 blockers, 2 minors. Submitted the G3 sheet and process evidence to chief_review --gate g3 --page ajk.

- 2026-12-04 02:50:53 MYT · Mac Codex · AJK reban G3 STOP for chief. Chief draft: CONDITIONAL — G3 CONDITIONAL: the timeline, S07 perch repair, egg reveal at Tahniah, Page plate and runtime (132.1 s) match the G2 request, and the reported 3a/3b PASS and 22 strips back the motion evidence. Before G4, fix the S14 hatch close-up and the caption fade, and settle where the voice approval comes from. Audio and continuous motion were not judged from these stills. G3a/b PASS, G3c comparisons ready, vision PASS (0 blockers, 2 minors). Private sheet ~/Renders/ajk/reban/g3/G3-SHEET.jpg. No G4 or booking.

- 2026-12-04 03:13:43 MYT · Mac Codex · DBT SPM v1.3 · Sent review proxy and cover A to Irfan via WhatsApp. Proposed 4 Dec 09:00 MYT. Awaiting approval.
2026-12-04 03:16:08 MYT · ED21 pumpjack G4 · Mac · Render search began 03:11:04 MYT. First pod 03:11:12–03:12:30 MYT, 78 s, USD 0.005 estimated. Recovery in progress.

- 2026-12-04 · WJH ventura-storm (Mac, Grok CPU) · start/G0 16:59 MYT · G1 (script + layout + voice) 17:08 MYT · G2 sent ? (waits for Mac GPU) · G3 ? · G4 ? · final QC ? · Irfan OK ? · booked ? · posted ?
