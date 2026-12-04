---
name: reel-3d-quality
description: Irfan's 3D quality standard for all Facebook/YouTube reels (WJH, SME, ED, Di Belakang Tabir, Kita Buat Dia). Use when planning, briefing (incl. Codex), building, rendering or QC-ing any Blender scene, still or animation for these Pages.
---

# Reel 3D quality standard: "Mildly Elsewhere" level

Irfan's rule (28 Nov 2026): "Mildly Elsewhere style" means that channel's **3D render and animation QUALITY**. It does not mean "always do a cross-section".

- **Cutaway / cross-section:** Irfan likes it ("cantik"). Use it **whenever a scene suits it**, i.e. when cutting something open genuinely explains how it works. It is **not mandatory** in every video or shot.
- **Priority:** production quality in every shot.

For Self-Made Engineer, apply the [SME production skill](../self-made-engineer-production/SKILL.md) across scripting, voice, animation, camera, editing and QC.

For Everyday Decoded from Water Tower onward, also apply the [ED production skill](../everyday-decoded-production/SKILL.md) to the 0–3 s visual hook, story structure, voice, animation and edit.

**Scene staging.** Stage each narrated action where it happens. In one readable composition show the actual object, the contact and the visible reaction. Let the viewer register the consequence before the camera follows the physical connection to its cause. Test the opening at phone size with narration and captions off.

**New briefs on all five Pages (Irfan, 29 Nov 2026).** Design the next original reels to the visual and animation standard of the 13 Mildly Elsewhere references from the script onward. Match a specific reference movement to each important reveal. Give the scene builder the subject, contact, reaction, camera path, landing frame, material and lighting cue. Use the [Blender brief and preview checks](../../../research/mildly-elsewhere-13/ARAHAN-KAMERA.md#brief-blender-untuk-reel-baharu). Existing episodes follow their recorded review decisions.

## House rules from the 1 Dec 2026 reference study (Irfan approved, all five Pages)

- **Script:** follow [research/SCRIPT-RULES.md](../../../research/SCRIPT-RULES.md) and score it with its 10-point QC (release at 8/10 or more). The voice has no ending question, share line or CTA; the engagement question goes only in the Page comment.
- **Sound:** every new reel gets a continuous ambience bed plus scene-matched SFX (wind, water, machinery, impacts, whooshes on whips), mixed with `pipeline/quality/sfx.py` and ducked under the voice. See [SFX-PLAN.md](../../../pipeline/quality/SFX-PLAN.md). Real recorded library sounds are preferred; synthesis is the fallback.
- **Underground water (Irfan, 3 Dec 2026):** groundwater, water tables, aquifers and seepage must still read as WATER: give the material a clear blue/teal tint (muddy is fine, but never flat grey like the Pool Pop soil water). Check it on the storyboard pair.
- **Ending (Irfan, 3 Dec 2026):** matching the last frame to the opening angle is NOT required and is not a goal; do not spend shots or render time on it. End on the payoff image that answers the hook.
- **Cover text (Irfan, 3 Dec 2026):** the thumbnail hook must be dramatic and click-worthy, e.g. "ONE POOL RUINED", not "ONE POOL ROSE"; truthful to what the reel shows. Rules: [branding/THUMBNAIL-STYLE.md](../../../branding/THUMBNAIL-STYLE.md) "Dramatic payoff".
- **Camera cadence:** a new mark every 3–3.5 s, no still run over 1.5 s, the camera follows moving subjects, and every held frame has two textured depth layers. Evidence and targets: [research/CAMERA-GAP-STARSHIP.md](../../../research/CAMERA-GAP-STARSHIP.md). The lookgate motion gates enforce it.

## Asset stock (Irfan, 2 Dec 2026, all Pages)
- Check the stock before modelling: `pipeline/quality/ASSET-PLAN.md` (topic → asset map), Poly Haven via `pipeline/quality/library.json` (`fetch_library.py`, 2k), CC0 packs in `assets/cc0/<source>/`, Mixamo animations (FBX without skin) in `assets/mixamo/anims/`.
- Missing asset → download it without re-asking from the approved sources only: Poly Haven, Kenney, Quaternius, ambientCG, Poly Pizza (CC0 only), Mixamo (Chrome, auto-saves). Log it in CREDITS.md, ASSET-PLAN.md and CODEX-LOG. Model in Blender only when no CC0 source has it.
- Use real assets/rigs instead of primitives; retarget Mixamo motions onto our characters. Keep ≥30–35 GB free disk.

## Animation SOP (Irfan approved 2 Dec 2026, all Pages)
Why: Hill Fridge v2 animation popped (stepped states, no tool contact). Plan and status: [HANDOFF-ANIMATION-SOP.md](../../../HANDOFF-ANIMATION-SOP.md).
- **Fast motion (Irfan, 4 Dec 2026, all Pages):** machines and processes move FAST like Mildly Elsewhere, never slow. One mechanical cycle (a pump stroke, a rotation, a valve open/close, a lift) completes in about 0.5–1.5 s on screen; speed real machines up 2–4× when needed (it's an illustration). Each process stage lasts ≤1.5 s, with no slow drifts or long holds unless the VO is making that point. Keep it eased and smooth (no pops), and keep every stage readable in a 4 fps strip. Fast motion saves screen time and holds attention, matching our fast camera moves.
- **Continuous progress:** every on-screen process is driven by a 0→1 progress value with eased F-curves and changes every frame. No stepped states.
- **No pops:** hide/show, visibility toggles or CONSTANT keys only on a declared cut, whip or behind an occluder.
- **Contact:** when a tool touches material, the material changes at the contact point on the same frame.
- **Debris and secondary motion:** debris/particles with gravity; machine sway, recoil, overshoot/settle, follow-through, staggered timing.
- **Readable progress:** ≥3 progress stages readable in a 4 fps strip; process duration ≈ the ME equivalent (fast, never slower) (`pipeline/blender/anim_lib/TIMING.md` once written). Rough, irregular surfaces so progress shows.
- **Library first:** use `pipeline/blender/anim_lib/` modules (see its `REGISTRY.md`). A process with no module → build the module first, test it alone (low-res clip + 4 fps strip vs ME), pass the gates, register it. No custom pops in episode builders. Prefer physics sims (rigid body, cloth, fluid, Geometry Nodes simulation zones), baked before render.
- **Shot list:** each process shot states stages (0/25/50/75/100 %), contact point, debris type and duration in frames.
- **Gates before the final render (token-free Python):** (a) lint fails on hide/CONSTANT keys outside declared cut/whip frames; (b) animatic smoothness QC flags single-frame pops and dead zones; (c) chief signs off a 4 fps strip vs ME per process shot.
- **Cut-to-cut Cycles:** every Cycles range starts and ends on a camera cut or whip.

## Storyboard review before audio and rendering

**Cutaway decision (every beat, Irfan 1 Dec 2026).** In the scene plan, mark each beat whose mechanism is hidden (inside a machine, pipe, wall, ground, body or device) as CUTAWAY: section cut, x-ray/glass, or peel-away, built with `pipeline/cutaway/cutlib.py`. Otherwise write why the outside view already explains it. The storyboard reviewer checks these marks, and a hidden-mechanism beat with no cutaway and no reason fails review.

For every new reel on all five Pages, finish the script and full scene plan first. Pair each line with its setting, visible action, camera start and destination, and the consequence that leads into the next scene. Storyboard the whole story with inexpensive sketches or layout panels. Show the opening state, change and consequence as separate panels, and show how the last scene answers the first. Test at phone size without narration or captions. A reviewer must be able to describe what happened, why a viewer would recognise or care about it, and what question remains. Check facts, physical direction and continuity. Record the version, reviewer, verdict and fixes in the episode brief. Revise failed panels and review them again. After a pass, generate the voiceover, time the animatic to it and render the approved scope. A material change to the hook or mechanism reopens the affected storyboard review. Follow any episode-specific sample approval before the full render.

## Facebook reel duration

Measure both final picture streams. **House rule (Irfan, 30 Nov 2026): every reel on every Page (WJH, SME, ED, DBT, KBD) is 40–150 s.** Within that range duration follows the story and the Page targets.

## Quality checklist (brief Codex/agents with this; QC against it)
1. **Geometry:** bevels on hard edges, real thickness, no floating or interpenetrating parts, and secondary detail where the camera looks (screws, seams, welds, cables, labels, grime).
2. **Materials:** PBR with variation (dirt, wear, roughness breakup, damp), correct glass/water IOR, and subsurface on skin, fruit and leaves. Never a flat single-colour "toy plastic" look.
3. **Lighting:** a sky/HDRI with soft GI, plus key/fill/rim with soft shadows and grounded contact shadows. AgX/Filmic with a gentle contrast grade.
4. **Camera:** a real lens (35–50 mm), DOF on the subject, eased moves, and motion blur on in animation.
5. **Animation:** eased timing, overlapping action, no robotic constant speeds, and real contact (hands and feet on what they hold or touch).
6. **Render (Irfan, 30 Nov, confirmed 1 Dec 2026):** EEVEE by default for animation (ray tracing/GI on, AgX, motion blur, ~32–64 spp). Use Cycles (adaptive sampling, ~64 spp for animation, ~128–256 spp for stills/thumbnails, OpenImageDenoise) only on close-up/hero frames where materials, glass or water matter, at most 10% of frames. List those ranges in the preflight and A/B one EEVEE vs Cycles still before a full render.

## Mac rendering
- The M2 Pro GPU works with Cycles **Metal**. Scripts must enable Metal GPU + CPU, with a CPU fallback.
- The Codex CLI sandbox hides the GPU. Codex writes scripts and runs `--preview` only; the chief runs the full render outside the sandbox.
- Codex CLI: `codex exec -m gpt-6.2-astra -c model_reasoning_effort=max -s workspace-write "<brief>"`.

## RunPod rendering (Irfan, 2 Dec 2026)
- **Cloud schedule by round (Irfan, 2 Dec ~20:05):** rounds 1–3 COMMUNITY, round 4 SECURE, then repeat 2 COMMUNITY + 1 SECURE (C,C,C,S,C,C,S,…). Same GPU priority and 3-GPU→singles workflow every round. `--max-usd` uses the real billed rate (Secure ≈2.6× Community). Never A100/H100/H200/B200/B300.
- **Capacity round (no waiting inside a round):** first try ONE pod with 3 GPUs on each of the top-5 priority GPUs in order; if none, take separate 1-GPU pods (up to 3) walking the same top 5; a partial allocation starts rendering with a speed-weighted frame split. Default top 5, cheapest per frame first (Irfan, 2 Dec): RTX 4090 → 4080 → 3090 → A5000 → 5090 (override with `--gpus`). Don't stop to ask when the first GPU is full.
- **Only an empty round waits 5 min, then the next round** (`--retry-every 300`, `--max-wait-min 180`), without waiting for the chief. Empty rounds cost $0. Every job keeps its `--max-usd` cap. Benchmarks use a 1-GPU pod. Tools: `tools/runpod_render.py`, `tools/runpod_bench.py`; details in `pipeline/quality/REMOTE-RENDER.md`.

Toolkit: `pipeline/cutaway/` (cutlib.py). Its helpers work for non-cutaway shots too.

Apply the [five-Page camera direction and motion QC](../../../research/mildly-elsewhere-13/ARAHAN-KAMERA.md) to beat timing, camera blocking, animation and export review.

**Narration across camera moves.** Carry a causal phrase across the move and time the next phrase to the first readable evidence at the destination. Leave room for a reaction or observation when the picture earns it. Review the travel and landing with audio and captions on; separately check that the hook also reads muted. See the 13-window audio comparison in the shared camera guide.
