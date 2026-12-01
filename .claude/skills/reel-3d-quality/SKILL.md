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
- **Camera cadence:** a new mark every 3–3.5 s, no still run over 1.5 s, the camera follows moving subjects, and every held frame has two textured depth layers. Evidence and targets: [research/CAMERA-GAP-STARSHIP.md](../../../research/CAMERA-GAP-STARSHIP.md). The lookgate motion gates enforce it.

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
6. **Render:** Cycles, adaptive sampling (~128–256 spp stills, ~64+ animation), OpenImageDenoise.

## Mac rendering
- The M2 Pro GPU works with Cycles **Metal**. Scripts must enable Metal GPU + CPU, with a CPU fallback.
- The Codex CLI sandbox hides the GPU. Codex writes scripts and runs `--preview` only; the chief runs the full render outside the sandbox.
- Codex CLI: `codex exec -m gpt-6.2-astra -c model_reasoning_effort=max -s workspace-write "<brief>"`.

Toolkit: `pipeline/cutaway/` (cutlib.py). Its helpers work for non-cutaway shots too.

Apply the [five-Page camera direction and motion QC](../../../research/mildly-elsewhere-13/ARAHAN-KAMERA.md) to beat timing, camera blocking, animation and export review.

**Narration across camera moves.** Carry a causal phrase across the move and time the next phrase to the first readable evidence at the destination. Leave room for a reaction or observation when the picture earns it. Review the travel and landing with audio and captions on; separately check that the hook also reads muted. See the 13-window audio comparison in the shared camera guide.
