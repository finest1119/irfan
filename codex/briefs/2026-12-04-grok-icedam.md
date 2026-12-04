# Grok Bot · ED 20 ice dam: G3 fixes, then G4 on RunPod (Mac) · 4 Dec 2026

You are a builder on Irfan's Mac in this repo (`/Users/irfan/Documents/Facebook & Youtube Monetisation/irfan`). Read in this order:
1. `.claude/skills/everyday-decoded-production/SKILL.md`. It is being rewritten today. If the new version is there, follow it; otherwise use `AGENTS.md`.
2. `codex/ME-GATE.md`, the sections "Animate a process and run the gates" and "Fast motion".
3. `pipeline/quality/REMOTE-RENDER.md`.

Do not explore the rest of the repo.

**Rules.**
- Never open, print or copy `.env*`, keys or tokens.
- No commit or push. No Facebook, YouTube or WhatsApp.
- RunPod spend for this whole task: **max USD 3.00** (`--max-usd`). The balance is about USD 6.9; stop on a 402.
- After every RunPod run, confirm that `all_terminated=True` and that the account pod list is empty. This morning an orphan pod billed for 6.5 h.

## Step 1 · Get the scene

Download the 10 parts of the packed G3 blend into `~/Renders/ed/ice-dam/parts/`.
- Use Irfan's Chrome or `curl -L` with `https://drive.google.com/uc?export=download&id=<ID>`. Big files may need the confirm link.
- `cat` the parts aa…aj in order into `~/Renders/ed/ice-dam/ed20-scene-g3-packed.blend`.
- It must be **33,326,932 B** with SHA-256 `1bc294cc7668e5b921368c3039406e90a81bd2f53469c6e20e923df7c1556272`. If a part is wrong, download it again. If it is still wrong, STOP.

| part | Drive ID | bytes |
|---|---|---|
| aa | 1xmTepCPAjaWt5nNdxhIMSSRn4ytSqenm | 3,500,000 |
| ab | 1148HCNAVTTfXqZoNG5dXDghA9T6Jh7FX | 3,500,000 |
| ac | 1tNrlon3Xc5HGh13n0_YH2FxHwl7QX1UA | 3,500,000 |
| ad | 1VJN0V-_ECCBVQ4c2KLmx1bqNYUB6HP4y | 3,500,000 |
| ae | 1s5W5v0CGRNypHpPGj-jBehEoX0kmENwa | 3,500,000 |
| af | 1qccJKfJIpE1nQuGEJRvb_m9YKJjVwKYI | 3,500,000 |
| ag | 1wKVPdGcPFLkezFY65lAgEjfszVs27bXr | 3,500,000 |
| ah | 1QIAV7U349W5VFoyKV0arNaQktcOKSGk0 | 3,500,000 |
| ai | 1bCtGwWFzYHW61-EDeRMWxmNaXI4ukQx0 | 3,500,000 |
| aj | 1o5Ogki_Jw_Na4BTlffxq1yUKEOWg7Mcx | 1,826,932 |

Also download these for reference: the builder `ed_ice_dam.py` (1EycFuuGWn8k4s-QHViFE34SvEq0Pvl_g), `ed_template.py` (18f6ALv4D_rUj4BSfM_vfkYvGMSwB66J4) and `gate-plan.json` (1hLkm2fyj3z7BbPGsHSxlEQsp47W491vU).

The blend is at G3 settings: 540x960, 16 spp, frames 1–1339, 30 fps.

## Step 2 · Apply the chief's three G3 fixes and fast motion

Make the changes with a patch script `~/Renders/ed/ice-dam/ed20_g3_fixes.py`, run in Blender 5.3 on the blend, saved as `ed20-scene-g4.blend`. Change the scene only where needed, and keep every cut frame, the camera, the VO timing and the captions exactly as they are.

1. **Snow rake and heat cable on the real eave.** The rake pulls snow off the actual roof eave and the heat cable sits on that same eave. Neither may float or sit on a separate prop roof. Show contact: snow moves where the rake touches it on the same frame.
2. **Ice-and-water shield peel-back on the real eave.** The membrane peels back from the real roof edge in a continuous eased motion, with no pop.
3. **Attic props.** Dress the attic with rafters and insulation batts, plus a few stored items (boxes, an old lamp), so it reads as a real attic and not an empty box.
4. **Fast motion (new rule, all Pages).** Every machine or process cycle (raking strokes, melt and drip, refreeze, peel) completes in about 0.5–1.5 s on screen, and each stage lasts ≤1.5 s, with no slow drifts. Speed processes up but keep them in the same VO window: loop or repeat a cycle if needed instead of stretching it. Stay eased with no pops.

Then run the gates on `ed20-scene-g4.blend` as `codex/ME-GATE.md` describes: 3a (`anim_lint`) and 3b (`smoothness_qc` on a low-res preview).

## Step 3 · Stop for the chief

Make a G2-style check sheet of 6–8 stills, 540x960 EEVEE, before and after for each fix, plus one 8 s fast-motion preview clip. Save them in `~/Renders/ed/ice-dam/check/`. Write `codex/briefs/2026-12-04-grok-icedam.REPORT.md` with the paths, the gate results and what changed. Add one row to `CODEX-LOG.md` (MYT). Then **STOP**. Irfan passes the report to the chief, and the chief checks it before any RunPod spend.

## Step 4 · After the chief's OK only: G4 on RunPod

Set the render to 1080x1920 and EEVEE 48 spp, keeping frames 1–1339.
- Upload with `rclone copy` to `gdrive:runpod/ed20-ice-dam/` and get the `--blend-url` with `rclone link`.
- Run `tools/runpod_render.py`:
  - `--engine eevee --retry-every 300 --max-wait-min 180 --pod-encode --max-usd 3.00`;
  - try a 3-GPU pod first, in the order 4090 → 4080 → 3090 → A5000 → 5090;
  - clouds by round: C, C, C, S, then 2C+1S;
  - never A100/H100/H200/B200/B300/L40/6000 Ada.
- Check that the "Blender ready" line shows `libEGL_nvidia=1`.
- Upload the returned mp4 to `gdrive:runpod/ed20-ice-dam/out/` with an anyone-with-link URL.
- Append the links, SHA-256, USD spent and the termination check to the REPORT.
- Log it, then stop. Asus composites the captions and does final QC.
