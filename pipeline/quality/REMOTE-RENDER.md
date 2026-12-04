# Method 5: render on a rented GPU

**Why:** the tutorial rendered ~2,000 frames in ~8 min on a rented card for $1.47 in total. Our local renders take 2–12 h per reel (M2 Pro, RTX 3050 Ti 4 GB).

**Provider:** RunPod Community and Secure Cloud. Example Community rates:
- RTX 4090: roughly $0.35–0.70 per hour.
- RTX 5090: slightly more.

Check the live prices in the console before renting. Vast.ai is a cheaper but less reliable alternative.

## Irfan does once (human-only)
1. Create a RunPod account at runpod.io and add credit. Start small, e.g. $10. Don't turn on auto-reload.
2. In Settings → API Keys, create a key, then save it **yourself** into the repo-root file `.env.runpod` as `RUNPOD_API_KEY=...`. The file is gitignored by `.env.*`. Never paste the key in chat.
3. Tell the chief "RunPod siap".

## The chief does per reel (after the account exists)
1. `bpy.ops.file.pack_all()` → save the episode .blend with packed textures (the Poly Haven 2k maps keep it to a few hundred MB).
2. Use the capacity search below. Upload the .blend and render the frame range headless with the episode's settings:
   - EEVEE for wides
   - Cycles + OptiX + denoise for close-ups
3. Pull the PNG frames back. **Stop and terminate the pod immediately** to cap the cost. Log the pod minutes and $ in CODEX-LOG.md.
4. Assemble, QC and book locally as usual.

## Guardrails
- Hard per-reel budget via `--max-usd` (total across all pods). Every pod is terminated when its share of the cap is reached, on finish, error, Ctrl-C, SIGTERM or SIGHUP. There is no fixed 60-min limit any more (Irfan, 1 Dec 2026: the cost cap covers the job).
- The default requests one group of three GPUs. An explicit `--pods N` (max 8) runs N independent groups in parallel. The script still refuses to start if the account already has pods it did not launch.
- No customer data, tokens or `.env` files are ever uploaded. Only the .blend, its textures and the audio-free frame range.
- `remote_render.sh` will be written and tested only after the account exists (needs the API key).

## Usage: `tools/runpod_render.py` (built and tested 1 Dec 2026)

```bash
# 1. In Blender: File > External Data > Pack Resources, save the episode .blend.
# 2. From the repo root (needs network, so run outside the sandbox):
python3 tools/runpod_render.py path/to/episode_packed.blend --frames 1-2400 --out renders/<episode>/frames \
    [--samples 256] [--max-usd 3] [--cloud-schedule auto] [--keep-format]
```

- **Key:** read from repo-root `.env.runpod` (`RUNPOD_API_KEY=`) inside Python; never printed. API: GraphQL at `api.runpod.io` (the REST host does not resolve from the Mac).
- **Pod setup.** Image `runpod/base:2.1.1-cuda1281-ubuntu2404`, 30 GB container disk, SSH on 22/tcp with the dedicated key `~/.ssh/runpod_ed25519` and the private known_hosts `~/.ssh/runpod_known_hosts`.
- **Blender:** installs the Linux build of the Mac's exact version (auto-detected; `--blender-version` overrides). Cycles uses OptiX, falling back to CUDA, with every GPU enabled. It refuses to render on CPU. Output is PNG `frame_####.png` unless you pass `--keep-format`.
- **Frames:** `--pull-streams` parallel rsyncs (default 4) pull them every `--pull-every` s on a background thread while rendering, then a final pull under the cost cap. The pod is terminated as soon as every one of its frames is on the Mac; it never waits for sibling pods. SUMMARY `pod_time` is the pod's actual lifetime (2 Dec 2026 fix).
- **`--min-cap-minutes`** (default 15): skip a GPU/cloud whose listed price leaves fewer minutes than this under the pod's share of `--max-usd`.
- **`--pod-encode`** (opt-in, for a slow Mac link): each pod encodes its range to `seg_<first>-<last>.mp4` (libx264 crf 14, preset slow, yuv420p, g 30, no audio, exact .blend fps or `--fps`), checks the frame count with ffprobe, and the Mac pulls only the mp4 + sha256. Every 60th frame comes back as a 270×480 JPEG in `--out/monitor/` for spot-checks. The run writes `segments.txt` + `concat.sh` in `--out`; the chief concatenates (`ffmpeg -f concat -safe 0 -i segments.txt -c copy`).
- **`--boot-retries`** (default 2): a pod that fails SSH boot or the Blender/ffmpeg install is terminated at once and replaced for the same frame range, next GPU in priority first, within the same cost-cap share.
- **Cost cap:** `--max-usd` (default 3) becomes a hard deadline from pod creation, `max_usd / costPerHr`. The pod is terminated in `finally` on success, error, cap, Ctrl-C, SIGTERM and SIGHUP, and the script confirms `myself { pods }` no longer lists it. If it prints `COULD NOT CONFIRM TERMINATION`, kill the pod in the console immediately.
- **Logs:** status lines show the GPU, $/hr, elapsed time and cost so far. Each frame logs `RUNNER FRAME n done in Xs`. Log the summary line (pod time, $) in CODEX-LOG.md.

**Test (1 Dec 2026, 15:58–16:02 MYT):** 10-frame Cycles cube scene at 1080×1920, 64 samples with denoise. It ran on an RTX 4090 (secure cloud, $0.89/hr) with the OptiX backend. Boot to SSH took 104 s and the Blender install about 45 s. Frame 1 took 7.5 s; the rest averaged 6.0 s/frame (fixed per-frame overhead dominates a scene this trivial). Pod time was 250 s, about $0.06 in total. All 10 PNGs came back and the pod was terminated; the account showed no pods afterwards.

## Multi-pod hybrid renders (added 1 Dec 2026)

Irfan, 1 Dec 2026: the whole reel renders on RunPod, EEVEE for most frames and Cycles only on the close-up ranges, split across parallel pods.

```bash
# plan only (no API calls), with a time/cost projection:
python3 tools/runpod_render.py output/ed-hill-fridge/scene_packed.blend --frames 1-2318 --out output/ed-hill-fridge/frames_pod \
    --engine eevee --cycles-ranges output/ed-hill-fridge/cycles_ranges.json --cloud-schedule auto \
    --dry-run --est-eevee-spf 3 --est-cycles-spf 18 --est-rate 0.89
# real run: drop --dry-run/--est-*, add --max-usd <total cap>
```

- **Plan:** `--frames` is split into engine segments. Frames inside `--cycles-ranges` (`{"ranges":[{"start":a,"end":b}]}`) use Cycles; the rest use `--engine` (default `cycles`, the old behaviour). The ordered segments are cut into `--pods` contiguous chunks of equal weighted cost (`--cycles-weight`, default 3 EEVEE frames per Cycles frame; 4090 Cycles is ~9.3 s/frame at 128 spp). Every pod writes `frame_####.png` into the same `--out`, so the folder ends up holding the final hybrid sequence.
- **Cost cap:** `--max-usd` is the total. Each pod gets `max_usd / pods` as its own hard deadline from creation. The summary prints per-pod and total cost, per-engine s/frame, and confirms every pod is terminated.
- **Pod names** are `blender-render-<run id>-p<i>`. Cleanup matches the exact name, so sibling pods are never confused with foreign ones.
- **EEVEE headless:** pods with EEVEE segments are deployed with `NVIDIA_DRIVER_CAPABILITIES=all` so the NVIDIA EGL/GL libraries are mounted. The install adds `libegl1 libopengl0 libglvnd0`. The pod script prints the GPU backend, vendor and renderer, and refuses to render if it gets a software rasteriser (llvmpipe/softpipe) or no GPU context.
- **The .blend** must carry the EEVEE settings. For ED hill-fridge, rebuild with `page3/quality/ed_hill_fridge.py -- --engine eevee --pack`. Cycles settings are always stored as well; the pod switches engine per segment.
- **Not yet verified on a pod:** EEVEE headless on RunPod has not been tested yet. Before any full run, do a ~10-frame EEVEE test on one single-GPU Community pod (`--frames 1000-1009 --gpus-per-pod 1 --engine eevee --max-usd 0.40 --cloud COMMUNITY`). Check the frames are not black and match the Mac EEVEE A/B, then record the s/frame here.

## Slow-uplink, install and multi-GPU fixes (added 1 Dec 2026)

Why: the Mac uplink sometimes runs at only 140–230 KB/s. The old rate guard (`--min-upload-kbps`) killed pods whose uploads would have finished, and the next pod restarted from zero. Installs over one long ssh session took 100–400+ s and sometimes failed with exit 255, which killed the pod. Together these wasted about $1.

- **Detached install.** `install.sh` runs on the pod under `nohup` and writes `/root/install.done`, which holds the version line, or `/root/install.fail`. The Mac polls it every 15 s over short ssh calls and tolerates 5 consecutive ssh failures. `--install-timeout` defaults to 900 s. The Blender tarball comes from download.blender.org, then the Clarkson mirror, then the RWTH Aachen mirror. A mirror running under 500 KB/s for 30 s is dropped for the next one. The installed version must still match the Mac's.
- **Upload in parallel with the install.** The upload uses `rsync --partial --inplace --append` and resumes on the same pod, up to 6 tries. Stock macOS openrsync has no `--append-verify`; the script uses it automatically when a real rsync 3.x is on the PATH. Every upload is checked by size and sha256 on the pod. A mismatch is deleted and re-sent clean once. If rsync is not on the pod within 60 s, the upload falls back to scp. A pod is replaced only when the remote file stops growing for `--stall-seconds` (default 180). Progress is logged every 60 s. `--min-upload-kbps` is still accepted but ignored.
- **`--blend-url URL`.** The pod downloads the scene itself (`curl --retry 5`). The URL can be a Google Drive file id or a `drive.google.com/file/d/<id>` link, which is converted to a direct `drive.usercontent` download. The file must be shared as "anyone with the link". The download is checked against the local `.blend`, which is still required, by size and sha256. On any failure or mismatch, the Mac upload runs instead. Logs show only the host and path, or the Drive file id.
## Capacity search (2 Dec 2026)

`--cloud-schedule auto` uses Secure in rounds 4, 7, 10 and every third round thereafter. All other rounds use Community. Pin every round with `--cloud COMMUNITY` or `--cloud SECURE`. Secure candidates need a listed per-GPU price that covers `--min-cap-minutes` for the requested pod size within its budget share. After deployment the deadline uses the returned whole-pod `costPerHr`.

Each round tries one 3-GPU pod on **RTX 4090 → RTX 4080 → RTX 3090 → RTX A5000 → RTX 5090** (cheapest per frame first, Irfan 2 Dec). If all five miss, it requests singles immediately, repeating each type until it misses or three pods are allocated. A partial round renders the full range on the pods acquired. Mixed GPUs receive contiguous frame ranges in proportion to their throughput, with Cycles frame cost included. Each single retains its reserved share of the group cap.

Only an empty round waits (`--retry-every 300` seconds, `--max-wait-min 180` minutes total). The MYT round line lists the cloud, attempts and allocations. Override priority with `--gpus 'L40S,RTX 4090,L40'`. At most five eligible types are tried. A100, H100, H200, B200 and B300 are blocked. `--gpus-per-pod K` changes the group size and `--no-multi-fallback` limits attempts to whole groups.

- EEVEE preflight and frame renders retry a Vulkan failure once with OpenGL. The job logs the backend and saves `*.vulkan-fail.log` under `--out`.
- API outages count as empty rounds on the normal cloud schedule. Both tools reconcile and terminate affected pods before renting again.
- Bench boot timeouts move to the next GPU in the same round. `--boot-retries` defaults to 2 and failed rentals count toward `--max-usd`.

On a multi-GPU pod, each Blender process uses its own `CUDA_VISIBLE_DEVICES` index and shares one scene upload. On the first multi-GPU EEVEE render, check the five-minute utilisation log for activity on each GPU.

- **Speed factors** are relative to a 4090 at 1.0: 5090 0.7, PRO 6000 0.75, L40S 1.1, L40 1.2, 6000 Ada 1.1, 5080 1.2, 4080 1.3, A6000 1.8, A5000 2.2, 3090 1.6, A4500 2.5, 4000 Ada 2.8, L4 3.5. Dry runs use `--est-gpu` (default RTX 4090) with `--est-*-spf`, measured on a 4090. A real run logs the factor and the expected ETA once the GPU is known.

```bash
python3 tools/runpod_render.py SCENE.blend --frames 1-2318 --out renders/ep/frames --engine eevee \
    --cycles-ranges output/ep/cycles_ranges.json --pods 2 --gpus-per-pod 2 \
    --blend-url <drive-file-id> --est-eevee-spf 1.5 --est-cycles-spf 6 --est-gpu "RTX 5090" --dry-run
```
