# Grok Bot trial · fix EEVEE on RunPod pods (Mac) · 4 Dec 2026

You are a builder on Irfan's Mac, working in this repo (`/Users/irfan/Documents/Facebook & Youtube Monetisation/irfan`). Read `AGENTS.md`, then `pipeline/quality/REMOTE-RENDER.md` and `tools/runpod_render.py --help`. Do not explore the rest of the repo.

**Rules.**
- Never open, print or copy `.env*` files, keys or tokens. The tool loads them itself.
- Do not commit or push.
- Spend at most **USD 1.00** in total on RunPod, using `--max-usd`.
- Stop and report on any 402 or insufficient-balance error.

## Problem

EEVEE renders fail on RunPod pods with "Graphics setup failed" (4 Dec 03:11, ED pumpjack, two pods). Cycles works. The runner already calls `gpu.init()` and sets `NVIDIA_DRIVER_CAPABILITIES=all` (see `tools/runpod_render.py`, around lines 284 and 1239–1252). It still fails, so the pod has no working headless EGL/OpenGL for Blender.

## Task

1. Make a tiny test scene `~/Renders/test/eevee-pod.blend`: a cube, a light, a camera, EEVEE, 1080x1920, 16 samples, frames 1–10.
2. Find the cause. Likely suspects:
   - the container image lacks `libegl1`/`libgl1`/`libglvnd` and the NVIDIA EGL vendor file `/usr/share/glvnd/egl_vendor.d/10_nvidia.json`;
   - the pod template lacks `NVIDIA_DRIVER_CAPABILITIES=graphics,…`;
   - Blender needs `--gpu-backend opengl` with `PYOPENGL_PLATFORM=egl` / `EGL_PLATFORM=surfaceless`.
3. Fix it in `tools/runpod_render.py` with the smallest change: an install step in the pod setup script, env vars, or both.
   - The runner must still refuse a software renderer (llvmpipe).
   - Keep every existing option and the GPU/cloud order rules.
4. Prove it: render the test scene on one cheap pod (4090 → 4080 → 3090 → A5000). The log must show `RUNNER eevee gpu backend=… vendor=NVIDIA` and 10 frames returned.
5. Write `codex/briefs/2026-12-04-grok-runpod-eevee.REPORT.md` with:
   - the cause;
   - the diff summary (files and lines);
   - the pod GPU used, frames returned, and USD spent;
   - one rendered frame path.
6. Add one row to `CODEX-LOG.md` in MYT, then stop.
