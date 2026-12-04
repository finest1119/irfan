# Brief: WJH reel on the joint AI-lab statement about strengthening encryption (RSA-2048 risk) (Codex, Mac)

**Irfan's request (3 Dec 2026, chat):** "WJH can start straight away on the latest news: the joint statement by OpenAI, Anthropic, Microsoft, Google and others saying we must strengthen encryption standards because of a risk to RSA-2048 (or similar). Research it and make the video."

Read codex/ME-GATE.md first, then AGENTS.md (WJH bullet, Script style, Facts, Build and quality gate).

## Step 1 · Verify the news (STOP if it fails)
- Find the actual statement: date, who signed (exact organisations), what it says (which algorithm, e.g. RSA-2048 / ECC; which risk: quantum computers, AI-accelerated cryptanalysis, "harvest now, decrypt later"; which standards, e.g. NIST post-quantum FIPS 203/204/205 / ML-KEM, and any deadline).
- Confirm it with **two independent reputable sources** (wire services, major outlets, the signatories' own posts, NIST). Save the sources with dates in `episodes/<date>-wjh-encryption/FACTS.md`.
- If you can't find it, or it differs materially from Irfan's description (e.g. not those companies, no RSA claim), STOP and report what you found. Do not build.
- Be neutral and accurate: say "could"/"usually" for mechanisms, make no claim that RSA is broken today unless a source says so, invent no quotes, and attach no blame.

## Step 2 · Make it physical (WJH visual-event rule)
A statement alone is not visual. The reel must travel through **5+ physical places/actions** that make the risk concrete, for example: a padlock icon becomes a physical padlock on a parcel of data moving through an undersea cable → a data-centre hall → a bank card tapped at a till → a recorded data vault ("harvest now") → a quantum computer cryostat (gold "chandelier") in a lab → the lock being swapped for a new post-quantum lock across the chain. Use your own better ideas if the facts suggest them. No hacking instructions, no real people's likenesses, no company logos.

## Step 3 · Script, G1 and G2
- WJH script rules: voice from frame 1; the hook is one declarative contradiction (two-source-verified); But/So pivots; one "You see," line at 40–80 %; human-scale comparisons for numbers; end on a closing statement with no question or CTA. Pick a style from the WJH rotation that differs from the last WJH reels (check CODEX-LOG.md/posting-log). Voice: **Sadaltager** (science/tech; the last WJH was Fenrir). Length 60–90 s.
- G1: script, settings, shot list timed to the voice, storyboard, and the creative/factual QC pass. Record the TTS voice.
- G2: 3D stills per ME-GATE (Pool Pop look via pipeline/quality/me_kit.py, EEVEE, Metal outside the sandbox), plus process proofs at 4 fps for the key mechanism shots. Build the G2 pairs sheet with empty ME slots like the San Ysidro brief.
- STOP at G2 for the chief. Write `codex/briefs/2026-12-03-mac-wjh-encryption.REPORT.md` (≤40 lines: the verified facts with sources, hook line, style, voice length, sheet path). Add CODEX-LOG.md rows (MYT). No booking, no commit.

## Chief decision after Step 1 (3 Dec 2026)
The statement is real: OpenAI and 7 others on 2 Dec urged faster adoption of NIST post-quantum standards. Proceed, but do not hook on "RSA-2048" as if the statement named it. The hook is the joint statement itself (e.g. eight rival tech giants signed one warning about tomorrow's quantum computers). The mechanism goes in its own beat, sourced from NIST: a large quantum computer could break today's public-key encryption such as RSA, which is why NIST published the new standards; "harvest now, decrypt later" is the reason for urgency. Use "could". Continue Steps 2–3 through G2 and STOP for the chief. Update FACTS.md with NIST sources.

## Chief G2 review 1 (3 Dec 2026): REVISE, keep the script and VO
The look and materials are good, and S05 (cryostat) and S07 (ML-KEM box) work. But all eight shots are tabletop props in one office. WJH needs scale and drama, and the brief asked for 5+ distinct physical places. Change only the picture:
1. **S01 hook (0–3 s, must read on mute):** replace the paper on the clipboard. Start wide in a vast data-centre aisle, rack after rack each with a brass padlock. Push in fast to one lock as a hairline crack of light runs across it. Burn-in "8 tech giants · 1 warning" (the eight names may appear small on a passing rack label). No logos.
2. **S03 "Two copies":** the copy leaves the clinic as a glowing locked envelope. Follow it along a seabed internet cable (cutaway) to a data hall. That is a real location change.
3. **S04 "On the shelf":** reveal the scale. The stored copy lands on a shelf in an enormous archive warehouse holding millions of identical locked envelopes, so the camera pulls back to show harvest-now at scale.
4. **S06 "The old lock":** play it in the same warehouse. The cryostat's light falls on the brass lock and it springs open ("could"; keep the POSSIBLE FUTURE tag).
5. **S08:** end on the new teal lock replacing brass locks down the data-centre aisle from S01 (an echo, optional).
Keep the 64.54 s VO, captions and timing. Re-run 3a and vision_qc, rebuild the G2 sheet **with the ME reference cells filled** (private frames from research/mildly-elsewhere-13), and STOP for the chief.

## Chief G2 review 2 (4 Dec 2026): PASS → G3
The data-centre lock hook, the seabed cable, the archive-warehouse scale and the echo in the closing aisle all work. Fix these in G3:
- S01: make "8 tech giants · 1 warning" larger and higher, readable at phone size. The crack must visibly spread across frames 0–2 s.
- Fix all five vision_qc minors: caption contrast in two shots, the closing watermark and the archive tray.
- S04: add slow motion to the warehouse pull-back so the scale reads.
Then do G3 per ME-GATE and STOP for the chief with the G3 sheet + animatic. Log gate times to codex/PRODUCTION-TIME.md.

## Chief G3 review (4 Dec 2026): PASS with fixes → G4
I accept the Opus draft (CHIEF-DRAFT.md) items 4, 5, 6 and 8 as fixes. Fix them in G4 without another G3 stop:
- S01 burn-in at ~35–40 % height, heavier weight, dark backing.
- Dark backing on the S02 and S04 captions.
- S08: reframe to drop the clipped RECEIVE box and add the cryostat glow at the end of the aisle (or move the "A QUANTUM COMPUTER" caption onto the cryostat shot).
- Keep the 3a/3b/3c JSONs and strips in the G4 report.
Render G4 (EEVEE; Cycles ≤10 % on hero frames only) on the Mac GPU. Run the full final QC, vision_qc and chief_review --gate final, 2 covers (WJH preset; rotation after San Ysidro A → B), and post.md (8 hashtags, sources, engagement comment). Then `wa_send_reel.py --review` to Irfan with the proposed WJH slot (the earliest open US window per AGENTS.md, after reading the WJH queue). STOP for the chief final. Log gate times.
