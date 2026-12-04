# Use the Claude API credits ($98.92, separate from the Claude Code quota) · Mac Codex

Irfan wants the ~$99 of Claude API credits (the `ant auth login` profile on the Mac) to take over routine chief work, so the Claude Code chief spends fewer tokens. Keep **$20 as a reserve**: stop all API tools when the ledger shows spend ≥ $79.
Read tools/vision_qc.py (the pattern to copy: zero-arg anthropic.Anthropic(), cached system rubric, --max-usd, no secrets printed) and codex/ME-GATE.md. Read nothing else.

1. **tools/api_ledger.py** (shared): appends every API call to `~/Renders/api-ledger.jsonl` (time MYT, tool, model, input/cache/output tokens, USD). `python3 tools/api_ledger.py` prints today's and total spend. All API tools refuse to run when the total is ≥ $79.
   Take the prices for claude-opus-5-5, claude-sonnet-5-5 and claude-haiku-5-5 from Anthropic's official pricing page. Fetch it; do not guess. Keep them in one table.
2. **tools/chief_review.py**: the chief's first-pass G2/G3/final review.
   - Input: the gate (g2|g3|final), the sheet image(s), the brief .md and the Page.
   - System prompt (cached): the ME-GATE rules, the Page rules from AGENTS.md and, for WJH/ED/SME/DBT, the visual standards in codex/ME-GATE.md; AJK-STYLE.md for AJK.
   - Output: `<brief>.CHIEF-DRAFT.md` with PASS / CONDITIONAL / REVISE, numbered fixes tied to shot IDs, and a 1-line verdict.
   - Model claude-opus-5-5, adaptive thinking, high effort, --max-usd 0.60 default.
3. **tools/api_text.py**: cheap text jobs on claude-sonnet-5-5 (default) or claude-haiku-5-5:
   - `post` drafts post.md captions in each Page's format (AJK Agro Buff + Shopee list; WJH 8 hashtags);
   - `comments` writes engagement comments;
   - `factcheck` checks a script against FACTS.md, using the web search tool where allowed;
   - `bm-polish` does natural-BM rewrites for DBT/AJK.
   Use the Batch API (50 % cheaper) for any non-urgent multi-item run with the `--batch` flag.
4. **Wire it into the flow.** Edit codex/ME-GATE.md: before a G2/G3/final goes to the chief, Codex (Mac) runs vision_qc and then chief_review, and sends the chief only the CHIEF-DRAFT verdict + the sheet path. Laptops send sheets to the Mac, and the Mac Codex runs these tools for them. The chief reads the draft and decides; the chief opens the image only on CONDITIONAL/REVISE or a pilot.
5. Test each tool once on existing material: the WJH encryption G2 r2 sheet (~/Renders/wjh/encryption/g2-r2/G2-PAIRS.jpg) for chief_review; the AJK pilot for `post`. Report the spend.
No commit. Log to CODEX-LOG.md. REPORT at codex/briefs/2026-12-04-api-credits.REPORT.md (short).
