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
