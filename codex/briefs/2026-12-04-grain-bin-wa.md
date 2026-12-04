# ED 19 grain bin · fetch + WhatsApp review · Mac Codex (chief final PASS 4 Dec)

1. In Irfan's Chrome, download these from Drive via `https://drive.google.com/uc?export=download&id=<ID>` into ~/Downloads, then move them to ~/Renders/ed/grain-bin/:
   - part-aa 1bROMcPuxTGgzE_0EqOIeoE6yjNKSU3jl
   - part-ab 1Yi-s2tjum_HsabJn5xA5I1SFAHgpJwyO
   - part-ac 1fV1hAjKLaVvGLPc3CUVudqCn7EDdC3nh
   Then `cat` the parts in order → "grain bin fb.mp4". Its SHA-256 must be 0fa2b2ec475225a3ccf519e51c4fec9f264a82dc06921925e1fdf4b1e653dec2 and its size 9,235,029 B. On a mismatch, STOP and report.
2. The cover (alternate) is already at ~/Renders/ed/grain-bin/"grain bin thumb alternate.jpg", and the post is at ~/Renders/ed/grain-bin/"grain bin.post.md". Copy the FB copy, the cover and the post into page3/output/ using the names "grain bin fb.mp4", "grain bin thumb.jpg" (= the alternate) and "grain bin.post.md". ffprobe the FB copy: 1080x1920, ~51.6 s.
3. Proposed ED slot: the earliest time ≥ now+15 min inside an open US window (A 20:30–23:30, B 00:30–03:30, C 06:30–10:00, D 10:00–12:30 MYT), one ED reel per window, ≥2.5 h after ED Side Mirror (01:00 4 Dec), and not in the window it uses. Read the ED scheduled_posts first (Mac uses .env.page3 via the ED wrapper; read only) to confirm the window is free.
4. Run `python3 tools/wa_send_reel.py "page3/output/grain bin fb.mp4" --page ED --title "Grain bin" --when "<slot>" --cover "page3/output/grain bin thumb.jpg" --review`.
5. Log to CODEX-LOG.md and the gate time to codex/PRODUCTION-TIME.md (grain bin row: final QC 00:13, chief PASS 00:22, WA review sent = now). No booking. Stop.
