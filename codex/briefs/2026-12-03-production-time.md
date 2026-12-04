# Production time log · Mac Codex · 3 Dec 2026 (Irfan)

Irfan wants to know how long each video takes to make: every AJK video, and every video on the other Pages that went through the ME-Gate system (G0 → G1 → G2 → G3 → G4 → QC).

1. Create `codex/PRODUCTION-TIME.md` with one row per video and these columns, all in MYT:
   Page · video · machine · start (brief/G0) · G1 · G2 sent · G2 approved · G3 sent · G3 approved · G4/master done · final QC · Irfan OK · booked · posted · total hours (start → final QC) · chief-review wait hours · render hours · rounds of revision (G2/G3) · notes.
   Unknown values stay `?`. Never invent a value.
2. **Backfill** every ME-Gate video since 2 Dec 2026 from CODEX-LOG.md, codex/briefs/*.md and *.REPORT.md, episode folders, page*/ logs, laptop G-reports and file mtimes under ~/Renders (mark mtime-derived values with `~`). At least: ED Pool Pop, ED Side Mirror, ED grain bin, WJH San Ysidro border flood, WJH encryption, DBT Penang Bridge (KBL), DBT SPM bilik kebal, AJK pilot (from the AJK rebrand brief). Add any others you find.
3. Below the table, write a short summary: the average and the range of total hours per Page, where the time goes (render vs waiting for review vs revisions), and the slowest gate.
4. Add one rule line to codex/ME-GATE.md under the final checklist: "Log each gate timestamp (MYT) to codex/PRODUCTION-TIME.md as it happens; laptops include them in their G-reports and the Mac copies them in."

Do not explore beyond these sources. No commit. Log one row to CODEX-LOG.md. Stop after the file.
