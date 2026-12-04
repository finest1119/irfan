# Animation SOP: reach Mildly Elsewhere (ME) animation quality on every video

Chief plan, 2 Dec 2026 ~11:25 MYT. Approved by Irfan (points 1–5 below, all "setuju"). This is the next major work item while Page activity is paused.

## Why (Irfan's verdict on ED Hill Fridge v2, 2 Dec)
Script, camera and voiceover are OK. **Animation is not smooth like ME.** In ME the dig visibly progresses every frame and the roof membrane rolls on continuously; ours has few states and pops.

**Root cause (chief, from 6 fps strips + code of `page3/quality/ed_hill_fridge_v2.py`):**
- State changes are hide/show pops and stepped states: the cave in 4 slices, the membrane in 12 pop-in segments, the backfill as 12 lumps.
- No tool–material contact: the bucket swings in air and the soil doesn't change where it digs.
- Little debris and secondary motion.
- Clean CAD geometry, so small progress is invisible.

**Irfan's direction:** NOT ad hoc. Fix the system so it holds for thousands of future scenes and topics on all Pages.

## Approved SOP (1–5)
1. **Animation rules for every video** (add to `.claude/skills/reel-3d-quality/SKILL.md` + AGENTS.md "Build and quality gate"):
   - Every on-screen process is driven by a continuous 0→1 progress value with eased F-curves and changes every frame.
   - hide/show or CONSTANT jumps are allowed only on a cut, a whip or behind an occluder.
   - Tool–material contact: material changes at the contact point on the same frame.
   - Debris/particles with gravity, plus secondary motion (machine sway, recoil, overshoot/settle, follow-through, staggered timing).
   - ≥3 readable progress stages in a 4 fps strip, and duration ≥ the ME equivalent.
   - Rough, irregular surfaces so progress reads.
2. **Shared, open-ended Blender process library** `pipeline/blender/anim_lib/` (one module per process type: remove/dig/carve, add/pour/backfill, wrap/unroll/peel, assemble/bricks/panels/glass, deform/melt/sag, break/rip/crack, flow/liquid/air, machine rigs).
   - **Open-ended:** when a video needs a process with no module, the FIRST build step is to create that module, test it alone (short low-res clip + 4 fps strip vs reference), pass the smoothness QC, then add it to the library and a `anim_lib/REGISTRY.md` row.
   - Builders must use library modules; no custom pops.
3. **Automatic pre-render gates** (plain Python, no LLM tokens):
   - (a) Code lint: fail on hide_render/CONSTANT keys outside the declared cut/whip frames.
   - (b) Animatic smoothness QC: per-shot frame-difference analysis flags pops (single-frame jumps) and dead zones (process running, no visible change).
   - (c) 4 fps strip vs ME per process shot, chief sign-off per process.
4. **Shot list must specify animation** for each process shot: stages (0/25/50/75/100%), contact point, debris type, duration in frames (from the ME timing table).
5. **Prove before rollout:** test the library + gates on 4 different scene types (dig, membrane wrap, liquid pour, brick laying) vs ME. Then make it mandatory for all Pages and machines (Mac, Dell, Asus).

## Extra levers proposed (ranked; Irfan asked "apa lagi"; decision pending on assets)
1. **Physics simulations instead of hand keyframes:** rigid body (soil, rocks, bricks), cloth (membrane, fabric), fluid (concrete, water, mud), Geometry Nodes simulation zones (erosion/accumulation). Bake, then render. Blender 5.3, free. **Biggest lever.**
2. **Professional assets/rigs instead of primitives:** rigged excavator, a human with mocap (sit, flinch, raise hand).
   - Sources: Poly Haven (CC0), Mixamo (needs Irfan's Adobe login), Rigify (built in).
   - **DONE 2 Dec:** Poly Haven stock + 27 anim:* test assets, CC0 gap stock, 14 Mixamo anims (see HANDOFF-CHIEF.md 'Assets DONE').
3. **ME timing table:** measure from ME videos the frames per bucket scoop, growth per scoop, unroll speed, pour rate etc., then store as `anim_lib/TIMING.md`. Builders use these numbers.
4. **Animation principles built into modules:** easing, anticipation, overshoot/settle, follow-through, staggered overlap.
5. **Living background layer:** grass wind, cloud drift, dust motes, engine vibration, so no frame is dead.
6. **Fast visual iteration loop:** viewport playblast / low-res clip per module, then view the strip, fix and repeat before integration.
7. **Process-driven materials:** wet→dry concrete, freshly dug soil darker, new rubber glossy.
8. **ME scorecard per process shot:** smoothness, contact, debris, timing, background life. All must pass before the final render.

## Token plan (Irfan asked)
- **One-off cost** ~1–2 M sub-agent tokens (≈ 1–2 videos), spread over days to fit the weekly quota.
- **Per video afterwards:** expected 30–50% fewer tokens (module reuse, fewer storyboard loops; gates are token-free Python).
- **Model use:** Opus only for building modules. Sonnet or plain Python for lint/QC/sync. Chief views one sheet per gate. Retire sessions past ~120k.

## Suggested execution order (next session)
1. Write the SOP text into the skill + AGENTS.md (small).
2. Build gates 3a + 3b (Python), and validate them on Hill Fridge v2 frames: they should flag the dig/membrane pops.
3. ME timing study for the 4 test processes (local ME reels in `output/ed-hill-fridge/v2/ref/` and old scratchpads `/private/tmp/claude-501/*/scratchpad/metop|me13/`; check local files first).
4. Build library v0: the 4 modules (simulation-based where possible), each with a test clip, a strip vs ME and gate PASS.
5. Re-render the Hill Fridge dig + wrap shots with the library as the before/after proof, and send it to Irfan.
6. Roll out: AGENTS.md mandatory, brief Dell/Asus/WJH builders (only after Irfan lifts the pause).

## Status
- 2 Dec 11:25: plan written.
- 2 Dec 14:10: assets downloaded (lever 2 unblocked). Next: execution order steps 1–2 in a fresh session. Pause still in force.
- 2 Dec ~17:50: step 1 DONE (skill 'Animation SOP' + AGENTS.md line, incl. cut-to-cut Cycles). Step 2 DONE: pipeline/quality/anim_lint.py (3a) + smoothness_qc.py (3b), ANIM-GATES.md; Hill Fridge v2 negative control caught 9/9 pops, 4 false positives after tuning, 15 tests PASS. Step 3: ME basement timing in output/ed-pool-pop/REF-PACK.md (dig/membrane/brick timing still to measure). Step 4: Codex job D building anim_lib v0 (core + dig, liquid_level, uplift, crack) with per-module gate tests.
- 2 Dec ~20:10: anim_lib v0 (core + dig, liquid_level, uplift, crack) passed gates 3a/3b and chief 3c (sheet pipeline/blender/anim_lib/_tests/v0_sheet.jpg). Next: remaining SOP test processes (membrane wrap, pour, brick) + pool-pop's other 14 modules; then Hill Fridge dig/wrap before/after for Irfan.
