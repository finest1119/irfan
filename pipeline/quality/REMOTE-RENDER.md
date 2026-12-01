# Method 5: render on a rented GPU

**Why:** the tutorial rendered ~2,000 frames in ~8 min on a rented card for $1.47 in total. Our local renders take 2–12 h per reel (M2 Pro, RTX 3050 Ti 4 GB).

**Provider (recommended): RunPod** (Community Cloud, per-second billing).
- RTX 4090: roughly $0.35–0.70 per hour.
- RTX 5090: slightly more.

Check the live prices in the console before renting. Vast.ai is a cheaper but less reliable alternative.

## Irfan does once (human-only)
1. Create a RunPod account at runpod.io and add credit. Start small, e.g. $10. Don't turn on auto-reload.
2. In Settings → API Keys, create a key, then save it **yourself** into the repo-root file `.env.runpod` as `RUNPOD_API_KEY=...`. The file is gitignored by `.env.*`. Never paste the key in chat.
3. Tell the chief "RunPod siap".

## The chief does per reel (after the account exists)
1. `bpy.ops.file.pack_all()` → save the episode .blend with packed textures (the Poly Haven 2k maps keep it to a few hundred MB).
2. Start one pod (RTX 4090, the Blender 5.x image or the official `blender` CLI install script). Upload the .blend and render the frame range headless with the episode's settings:
   - EEVEE for wides
   - Cycles + OptiX + denoise for close-ups
3. Pull the PNG frames back. **Stop and terminate the pod immediately** to cap the cost. Log the pod minutes and $ in CODEX-LOG.md.
4. Assemble, QC and book locally as usual.

## Guardrails
- One pod at a time, with a hard per-reel budget of $3. The script auto-terminates after the render or 60 min, whichever comes first.
- No customer data, tokens or `.env` files are ever uploaded. Only the .blend, its textures and the audio-free frame range.
- `remote_render.sh` will be written and tested only after the account exists (needs the API key).

## Usage: `tools/runpod_render.py` (built and tested 1 Dec 2026)

```bash
# 1. In Blender: File > External Data > Pack Resources, save the episode .blend.
# 2. From the repo root (needs network, so run outside the sandbox):
python3 tools/runpod_render.py path/to/episode_packed.blend --frames 1-2400 --out renders/<episode>/frames \
    [--samples 256] [--max-usd 3] [--cloud COMMUNITY,SECURE] [--keep-format]
```

- **Key:** read from repo-root `.env.runpod` (`RUNPOD_API_KEY=`) inside Python; never printed. API: GraphQL at `api.runpod.io` (the REST host does not resolve from the Mac).
- **Pod:** one pod only (refuses if any pod exists). Tries RTX 4090, then A5000, then 3090, in the `--cloud` order (default secure then community). Image `runpod/base:2.1.1-cuda1281-ubuntu2404`, 30 GB container disk, SSH on 22/tcp with the dedicated key `~/.ssh/runpod_ed25519` and the private known_hosts `~/.ssh/runpod_known_hosts`.
- **Blender:** installs the Linux build of the Mac's exact version (auto-detected; `--blender-version` overrides). Cycles uses OptiX, falling back to CUDA, with every GPU enabled. It refuses to render on CPU. Output is PNG `frame_####.png` unless you pass `--keep-format`.
- **Frames:** rsync pulls them back every 30 s while rendering, plus a final pull.
- **Cost cap:** `--max-usd` (default 3) becomes a hard deadline from pod creation, `max_usd / costPerHr`. The pod is terminated in `finally` on success, error, cap, Ctrl-C, SIGTERM and SIGHUP, and the script confirms `myself { pods }` no longer lists it. If it prints `COULD NOT CONFIRM TERMINATION`, kill the pod in the console immediately.
- **Logs:** status lines show the GPU, $/hr, elapsed time and cost so far. Each frame logs `RUNNER FRAME n done in Xs`. Log the summary line (pod time, $) in CODEX-LOG.md.

**Test (1 Dec 2026, 15:58–16:02 MYT):** 10-frame Cycles cube scene at 1080×1920, 64 samples with denoise. It ran on an RTX 4090 (secure cloud, $0.89/hr) with the OptiX backend. Boot to SSH took 104 s and the Blender install about 45 s. Frame 1 took 7.5 s; the rest averaged 6.0 s/frame (fixed per-frame overhead dominates a scene this trivial). Pod time was 250 s, about $0.06 in total. All 10 PNGs came back and the pod was terminated; the account showed no pods afterwards. Community-cloud 4090s list at about $0.34/hr, so pass `--cloud COMMUNITY,SECURE` to save money once one community run has been checked.
