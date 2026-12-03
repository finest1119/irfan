# Codex brief · Mac · Write the ME-Gate playbook + starter kit (3 Dec 2026)
Goal (Irfan): every Codex build on every Page should land close to the Mildly Elsewhere (ME) standard on the FIRST try, so the chief's gates only confirm instead of check-and-repair loops.

Read only: AGENTS.md; .claude/skills/reel-3d-quality/SKILL.md; .claude/skills/everyday-decoded-production/SKILL.md; .claude/skills/self-made-engineer-production/SKILL.md (skim); research/SCRIPT-RULES.md; research/mildly-elsewhere-13/{KAJIAN,PANDUAN-PRODUKSI,ARAHAN-KAMERA}.md; branding/THUMBNAIL-STYLE.md; HANDOFF-ANIMATION-SOP.md; HANDOFF-ED-POOL-POP.md; page3/quality/ed_pool_pop.py; output/ed-pool-pop/{REF-PACK,SHOTLIST,SCRIPT}.md; pipeline/quality/ASSET-PLAN.md; pipeline/quality/anim_lib REGISTRY.md; codex/briefs/2026-12-03-mac-wjh.md (the chief's review notes = real failure modes). Do not explore beyond these.

Deliverables:
1. **codex/ME-GATE.md** (≤ 300 lines, plain English, imperative). Sections:
   - What the system is (G0→G1→G2→G3→G4→QC, chief STOPs at G2 and final, Irfan approves pilots).
   - G0 = quality benchmark: pick ME frames for look/animation per beat, NOT topic. Any topic allowed.
   - Facts boundary (AGENTS rule 4): core claim true; scenes/characters may be fictional.
   - **Look recipe with concrete defaults** taken from Pool Pop code: world/sky setup, sun/light values, AgX + exposure, EEVEE settings, Cycles hero ranges, lens/camera grammar, materials (asphalt, soil, grass, concrete, water, muddy flood water, groundwater = blue/teal), how to pull Poly Haven assets from library.json, Mixamo people, density targets (props/vegetation per wide shot), framing (no large empty areas).
   - Animation recipe: anim_lib modules, easing, contact, no pops outside cuts, the gates and how to run them.
   - Story/script recipe: one flow through 5+ places, Tapi/Jadi pivots, "You see," at 40–80 %, closing statement, no CTA, no need to return to the opening angle.
   - Cover recipe: dramatic but true payoff, 3 candidates, layout rotation.
   - Per-Page deltas table (WJH, ED, DBT; KBD/SME paused): language, voice, captions, watermark name, slots, machine.
   - **Self-check before each STOP** (checklist Codex must tick in its report): includes every failure the chief has flagged so far (grey void, flat grey sky, plastic water, empty sets, floating geometry, T-pose, list-like story, 2D diagrams instead of 3D, repetitive beats, overlapping labels with captions, watermark name, grey groundwater, weak cover word).
   - Release: booking, comment, WhatsApp copy (tools/wa_send_reel.py), logs.
2. **pipeline/quality/me_kit.py**: reusable Blender helpers extracted from ed_pool_pop.py (world/sky, sun + fill, AgX/exposure, EEVEE/Cycles presets incl. METAL-then-CPU, camera helper, overlay plates incl. Page watermark + "3D illustration" tag, Poly Haven asset/material loader from library.json). Keep Pool Pop's own file untouched. One tiny test still only (270x480, EEVEE) to prove it imports and renders; another Codex job is using the GPU.
3. Append a line to CODEX-LOG.md and stop. Report ≤ 15 lines to codex/briefs/2026-12-03-me-gate-playbook.REPORT.md.
Never open .env. No commit/push.
