# Brief: reverse-engineer Agro Buff, then propose a rebranded KBD Page (Codex, Mac)

**Why:** Irfan found a Malaysian Page, **Agro Buff** (facebook.com/profile.php?id=61597336552351, ~15K followers). It posts BM home-garden/DIY reels with Shopee affiliate links. Example: "Kebun Sayur Atas Lantai Simen", 6.7K reactions, 809 shares. Irfan wants us to learn its formula. Then we either rebrand **Kita Buat Dia (KBD, page ID 1501607803030816, Dell, `.env.page5`)** or set up a new Page in that genre under a new name. You do all the heavy work; the chief only reviews your final report.

**Rules:** Study only, never copy. Their reels, frames and transcripts stay private in `~/Renders/research/agro-buff/`, never in the repo. Quote at most one short line per reel in the report. Do not log in to Facebook. Do not post, comment, follow or message. Never print secrets or URLs with tokens.

## Step 1 · Collect (no login)
1. Public reel URLs look like `https://web.facebook.com/reel/<id>`. Known IDs: 1524149026442813, 1169974369231759. Find 6–8 more of their top reels by views/reactions through public pages or search that need no login. If the reels list is login-only, use what is reachable and say so.
2. For each reel record: title, the full caption text, reactions, comments, shares, post date, length, and whether it carries a Shopee/affiliate link and which product.
3. Download each reel with `yt-dlp` into `~/Renders/research/agro-buff/<id>/` only after the chief confirms Irfan's yes (the chief adds "DOWNLOAD OK" under this brief). Until then, do the caption/metrics table from the public page text only.

## Step 2 · Break each reel down (after download)
For each reel:
- a contact sheet at 1 frame/s, plus a 4 fps strip of the first 3 s;
- a Whisper transcript with timestamps;
- shot list: shot number, start–end, what's on screen, camera move (static/dolly/orbit/push/whip/crane), cut type;
- **script structure**: hook line and its type (contradiction, problem, result-first, question), the beat pattern (problem → attempt → fix → result?), Tapi/Jadi-style pivots, words per second, ending type, CTA wording;
- **visual style**: 3D or real footage or AI images? Render look (stylised/realistic, lighting, palette), characters (who, how dressed, faces), environment (Malaysian terrace house, kampung?), text overlays (font, colour, position), captions;
- **audio**: voice (gender, tone, TTS or human, BM dialect), music, SFX;
- **monetisation**: how the product is woven in (shown in the reel? only in the link?), where the link sits, the caption pattern.

## Step 3 · Synthesise
Write `research/agro-buff/KAJIAN.md` (in English with BM terms; no copied frames), covering:
1. **The formula** in 10 bullets: what every winning reel does in the first 3 s, the middle and the end.
2. A **script template** in BM with placeholders, our own words, Tapi/Jadi pivots and one "Rupanya," line, consistent with research/SCRIPT-RULES.md.
3. A **storyboard template**: 8–14 shots with camera moves and timings.
4. **How we do it better:** our ME-Gate 3D quality (codex/ME-GATE.md) plus their topic formula. Note where we can match or beat them, e.g. the Pool Pop look, physical process proofs.
5. **Affiliate plan:** how a Page like this earns via the Shopee affiliate program alongside FB monetisation. Say what Irfan would need to sign up for himself (the account and terms are his, so we don't create anything).
6. **Page proposal:** 5 name ideas (BM, short, memorable; check that FB doesn't obviously have the same name), a one-line positioning, the visual identity (watermark, colours, cover style), cadence and DBT/KBD posting windows (AGENTS.md Release section), and the **rebrand path for KBD**: what changes (name, picture, bio), the FB limits on renaming a Page (rules and timing, from Meta's help pages), and what happens to existing followers/posts. Recommend: rebrand KBD or a new Page, with reasons.
7. **20-topic backlog** for the first month, each with a hook line, the core claim to verify, and a product category for the affiliate link.

## Step 4 · Report
Overwrite `codex/briefs/2026-12-03-agro-buff-reverse.REPORT.md` with ≤40 lines: links to KAJIAN.md and a sheet of the 3 best reels (private path), the formula in 5 bullets, the top 3 names, the KBD-rebrand recommendation, and what Irfan must do himself. Add CODEX-LOG.md rows (MYT). No commit. Stop.

## Chief update (3 Dec ~21:50 MYT): DOWNLOAD OK
Irfan said yes ("download sendiri if necessary"). The chief checked the reels tab while logged in: the Page has **only 2 reels**, 1524149026442813 ("Kebun Sayur Atas Lantai Simen", ~189K views, 6.7K reactions, 809 shares) and 1169974369231759 (~973K views). Study both in depth with `yt-dlp` on the public reel URLs. Use no browser cookies and no login. Because there are only two, also look at 3–5 similar viral BM home-garden/DIY 3D reels from other public Pages, if any are reachable without login, to confirm which parts of the formula hold beyond Agro Buff. Mark those as "other Pages" in KAJIAN.md.
