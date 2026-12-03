# Codex brief · Dell · DBT pilot on the new strategy (3 Dec 2026)
Goal: first DBT reel in the new style (big Malaysian why/how topics), to become the DBT template for Phase B (2 DBT/day on Dell).
- Topic: #1 in `codex/calendar-30/DBT-STRATEGY.md`: "Kabel Jambatan Pulau Pinang ditukar ketika kereta masih lalu" (calendar 5 Dec 20:45). Verify the cable-replacement facts with two sources (operator/agency/engineering) and date them; label "Ilustrasi 3D"; simulation labels where shown scale/time is exaggerated.
- Natural BM, BM v2 voice, white lower-middle captions, Tapi/Jadi pivots, one "Rupanya," line, close on a statement. About 60–90 s.
- Render on the Dell RTX GPU. Watermark "Di Belakang Tabir".

## Common rules (all three pilots)
- Read AGENTS.md first, then only: the Page skill, `.claude/skills/reel-3d-quality/SKILL.md`, `research/SCRIPT-RULES.md`, `branding/THUMBNAIL-STYLE.md`, and the Pool Pop reference: `HANDOFF-ED-POOL-POP.md`, `page3/quality/ed_pool_pop.py`, `output/ed-pool-pop/{REF-PACK,SHOTLIST,SCRIPT,FACTS}.md`. Do not explore the rest of the repo.
- Gated process: G0 ref pack → G1 shot list timed to the voice → **G2 storyboard pairs vs ME (STOP: send the sheet to the chief)** → G3 animatic → G4 render → assemble + QC → **final sheet (STOP: send to the chief)**. Never skip a STOP.
- New rules from Irfan (3 Dec): groundwater/underground water tinted blue-teal, not grey; do not spend shots matching the opening angle; cover payoff must be dramatic and true (3 candidates, pick the strongest); Page watermark = exact Page name.
- ME look targets (Pool Pop gaps): detailed props/assets from `pipeline/quality/library.json` (Poly Haven, already downloaded) instead of boxes; textured ground with variation, no big flat grass areas; AO/contact shadows; Mixamo motion for people (`assets/mixamo/anims/`); framing with no large empty areas.
- Heavy files go to `~/Renders/<page>/<episode>/`. No commit/push. Never open .env. Log every step in CODEX-LOG.md (MYT).
- Phase A pilot: **no booking** until the chief and Irfan approve the final reel. After booking, the Mac sends the FB copy + cover to Irfan on WhatsApp (`tools/wa_send_reel.py`).
