# ED Hill Fridge v2: copy ME one-to-one, gated (chief plan, 2 Dec 2026 ~00:45 MYT)

**Irfan (2 Dec 00:40):** the v1 render "doesn't look anything like" the Mildly Elsewhere reference: no digging process, nothing like it. **Copy it shot for shot; the ONLY twist is the fridge/cold room.** Plan and check everything first. Stills correct → storyboard correct → only then render. Don't waste money or time.

## Why v1 failed (chief comparison, output/ed-hill-fridge/v2/ref + compare sheet)
1. **No build chain on screen.** ME opens on a bare hill with a bucket digging and the scene state changes at every beat (cave → mud collapse → formwork arch pour → membrane + backfill → front ripped open + glass → light tube → sweat → thermal → winter). v1 shows a **finished hill from frame 1** and repeats one wide cutaway angle.
2. **Look:** ME has a saturated blue sky with clouds, green grass and bright sun with contrast. v1 has a pale sky, straw-coloured "hairy" grass, flat light and dull colour.
3. **No character.** ME puts a man inside (bed, desk, armchair) for scale and life. v1 has an empty room.
4. **No action.** The ME bucket swings with motion blur, mud falls, a pump boom pours. v1's excavator is static.
5. **Weak shots:** a blurry bush blob against the lens (~68 s), a flat blue frame (~72 s), a rough thermal shot.

## Sources (read these, nothing else unless referenced)
- Beat-by-beat ME breakdown + our twist mapping: `research/me-top20/ED-TWIST-BRIEF.md` §1 (ME table) and §2 (our version).
- Final script and voice: `research/me-top20/SCRIPT-FINAL.md`; voice `output/ed-hill-fridge/voice_v2/audio/` (voice.wav, per-beat wavs, timings). **Voice stays** unless a shot cannot fit.
- ME reference video (local only, never commit, never publish): `/private/tmp/claude-501/-Users-irfan-Documents-Facebook---Youtube-Monetisation-irfan/a6f67d12-d7c4-47f3-879d-420b0afdb637/scratchpad/metop/fb_1118089130858252.mp4` (360x640, 24 fps, 69.76 s). Copy it into `output/ed-hill-fridge/v2/ref/` (output/ is untracked) so a reboot doesn't lose it.
- v1 builder: `page3/quality/ed_hill_fridge.py` (reuse assets/materials where they're good; the strata cutaway, shelves and produce are fine).
- Rules: AGENTS.md "ED" + "Build and quality gate" + "Camera and attribution"; `.claude/skills/reel-3d-quality/SKILL.md`; `.claude/skills/everyday-decoded-production/SKILL.md`; `research/mildly-elsewhere-13/ARAHAN-KAMERA.md`.

## Irfan go-ahead (2 Dec 00:38 MYT) — overrides the "Irfan's OK" steps in G2/G3
- Once the chief PASSes G1/G2/G3, **proceed without waiting for Irfan**: G3 animatic → G4 final render on RunPod → full assembly with audio (voice_v2 + SFX + captions + Page name), QC, covers, post.md. Irfan wants it **finished when he wakes up** (2 Dec morning). Do NOT book; Irfan reviews first (slot 3 Dec 20:30 remains the target).
- RunPod: **one pod with 3 GPUs, GPU priority list first**; only if no type has 3 GPUs in one pod, fall back to multiple 1-GPU pods (this is the script's default `--gpus-per-pod 3` behaviour; do not pass `--no-multi-fallback`).
- **Budget: up to $5 total RunPod for v2 (G2+G3+G4 combined).** Spend as little as possible; $5 is a ceiling, not a target.
- Chief gates are still mandatory; the chief still reviews every PAIRS row and the animatic sheet.

## Gates (no gate is skipped; each needs a chief PASS logged in CODEX-LOG.md)
**G0 · Reference pack.** Extract ME frames at the start, middle and end of every shot/beat (plus 4 fps strips across each transition) into `v2/ref/`. Contact sheet `v2/ref/ME_shots.jpg` labelled with ME timecodes.

**G1 · Shot list** `output/ed-hill-fridge/v2/SHOTLIST-V2.md`, one row per ME shot, with:
- the ME timecode, ME frame path, and **our timecode aligned to voice_v2 beat timings**
- what ME shows (scene state, objects, character pose, action) and what we show (**identical except the twist**: fridge/cold-room content, butter, produce, can, etc. per brief §2)
- the camera (lens mm, position relative to the hill, move, transition type: cut / mud wipe / blur whip / thermal wipe)
- motion/animation needed (bucket dig cycle, mud collapse, pump-boom pour, membrane wrap, backfill dirt, front rip, glass pop-in, light zig-zag, drip, sweat droplets, thermal overlay, snow)
- the character (same man, our fridge-owner variant) and pose
- the engine plan: EEVEE default; Cycles only cut-to-cut close-ups, ≤~10%
- assets to build vs reuse

Chief checks every row against the ME frames. **FAIL** = any shot whose state/composition/action differs from ME beyond the twist.

**G2 · Storyboard stills.** One EEVEE still per shot (mid-shot frame) plus the first and last frame of every shot with a state change. Deliver `v2/board/PAIRS.jpg`: per shot, ME frame | our frame side by side, labelled. Look must match ME: saturated sky + clouds, green grass, bright sun, contrast. Renders: Mac EEVEE at 540x960 for speed is fine, or RunPod (≤$0.30) if the Mac GPU is busy with WJH. Chief reviews every pair; loop until every pair PASSes. Then send the sheet to Irfan for his OK.

**G3 · Animatic.** Full-length motion preview at 540x960, EEVEE low spp, voice laid in, on RunPod (cap $0.50; Drive pull via `runpod-scenes/`). Chief checks motion against ME 4 fps strips: the dig, collapse, pour, wrap/backfill, rip, glass, tube light, drip/sweat, thermal and winter all read. Send to Irfan. Only after his OK →

**G4 · Final render.** RunPod hybrid (cut-to-cut Cycles ranges), the proven command in HANDOFF-CHIEF.md, cap ~$2. Chief spot-checks boundaries + a sheet. Then assembly (voice_v2 + real SFX + amber captions + Page name), QC suite, covers, post.md, booking on ED.

**Deadline:** slot 3 Dec 20:30 MYT. If G2 isn't passed by 3 Dec ~08:00, tell Irfan and move the slot. Don't rush a gate.

## Status log
- 2 Dec 00:45: plan written; v1 assembly stopped. v1 frames kept in `output/ed-hill-fridge/frames/` (do not delete).
- 2 Dec 10:40: G4 done ($1.32, total v2 $2.18), assembled + QC PASS → page3/output/hill fridge.mp4; sent to Irfan. Not booked.
- 2 Dec 10:53: booking HELD: 20:30 MYT already holds Water Tower (video 1642092157668023). Cover ed_c ready (hill fridge thumb.jpg). Needs a new slot from chief/Irfan; free windows today 11:30-18:00 MYT (>=2.5 h from Ice 09:00 and Water Tower 20:30).
