# REPORT: RunPod EEVEE "Graphics setup failed" (4 Dec 2026)

Done by Grok (executor) on the Mac, 4 Dec 2026, 09:05–09:55 MYT. No commit or push. No `.env*`, key or token was opened.

## Test scene
`~/Renders/test/eevee-pod.blend`: a cube (rotates 90° over the range), a sun light, a camera and a world. EEVEE (`BLENDER_EEVEE`), 1080x1920 at 100%, 16 TAA samples, frames 1–10. It was built by `~/Renders/test/make_eevee_pod.py` with Blender 5.3.0 on the Mac.

## Cause
The pod container had no working NVIDIA EGL/GL userspace, so glvnd fell back to Mesa. Blender then got llvmpipe, and the runner correctly refused it.
- Stock runner, 03:11 MYT, RTX 3090 pod (`~/Renders/ed/pumpjack/run.log` and `pod-out/20261204-031105-p0.0-logs/gpu-0-preflight.vulkan-fail.log`):
  `gpu.vulkan | WARNING Unable to initialize a Vulkan 1.1 instance`, `libEGL warning: failed to open /dev/dri/renderD135: Permission denied` (Mesa), 3x `EGL_BAD_MATCH`, then
  `RUNNER eevee gpu backend=OPENGL vendor=Mesa renderer=llvmpipe (LLVM 20.1.2, 256 bits)` → `RUNNER FATAL EEVEE got a software renderer; refusing`. The OpenGL retry failed the same way.
  So `NVIDIA_DRIVER_CAPABILITIES=all` plus `gpu.init()` were not enough: on that host the NVIDIA EGL vendor library and vendor file were missing or not used.
- The "Graphics setup failed" message at 03:18–03:20 MYT (`run2.log`) did not come from `tools/runpod_render.py`. It came from an ad-hoc wrapper (`~/Renders/ed/pumpjack/retry.py` + `graphics.sh`) that monkey-patched `wait_install`. Its script returned rc 1 with no output, because stdout only was captured under `set -e`. Likely reasons: it fetched only the GeForce `XFree86` URL for the driver `.run` (datacenter builds live under `/tesla/`), and it wrote a wrong Vulkan ICD. That wrapper also left pod **z7m5c8l3eeac0q** (RTX 4090, $0.34/hr, name `blender-render-20261204-031316-p0-1`) running. At 09:50 MYT it was still RUNNING, about 6.5 h ≈ $2.2 so far, and still billing. It was NOT terminated by this task. **Update 10:02 MYT:** on Irfan's instruction, Grok terminated it via `RunPod.terminate`. After that the pod was gone and the account pod list was empty. Usage until terminate still bills.
- RunPod hosts vary. The host used for the proof already mounted `libEGL_nvidia.so.0` (`mounted=1`) and had a working NVIDIA Vulkan. The 03:11 host did not.

## Fix: `tools/runpod_render.py` only (diff against the pre-task working copy)
- L339–344 `install_script(version, ffmpeg=False, gl=False)`: new `gl` flag and updated docstring.
- L392–426 (new block before the done marker, runs only when `gl=1`, i.e. the pod has EEVEE segments):
  - logs `STEP gl driver=… caps=… libEGL_nvidia=… vendors=…`;
  - if `libEGL_nvidia.so.0` is not in the ld cache, downloads the host driver's exact `.run` (version from `nvidia-smi`, trying the `XFree86` then the `tesla` URL), extracts it (`-x`, no kernel module) and copies `libEGL_nvidia`, `libGLX_nvidia`, `libnvidia-{eglcore,glcore,glsi,glvkspirv,gpucomp,tls}` for that version into `/opt/nvidia-gl` + `ldconfig`;
  - writes `/usr/share/glvnd/egl_vendor.d/10_nvidia.json` if it is missing;
  - appends `| gl driver=… libEGL_nvidia=… mounted=…` to `install.done`, so the Mac log shows it on the "Blender ready" line (the version check still passes).
  - L426–428 `.format(..., gl=1 if gl else 0)`.
- L708–710 `prepare_remote`: passes `gl=any(engine == "eevee" …)` to `install_script`.
- L1449 `EEVEE_STAGES`: `export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json`. glvnd now only tries NVIDIA EGL and never silently picks Mesa.
- Not changed: the llvmpipe/softpipe/swrast refusal (exit 5) and no-context refusal (exit 4), the Vulkan→OpenGL retry, `NVIDIA_DRIVER_CAPABILITIES=all`, every CLI option, the GPU order and the cloud schedule. `tools/test_runpod_robustness.py`: 14 tests OK. Both generated install scripts pass `bash -n`. Both NVIDIA URLs return HTTP 200 for driver 580.65.06.
- Backup of the pre-task file (outside the repo): `/tmp/runpod_render.py.pre-eevee-fix`.

## Proof render
Command (repo root): `RUNPOD_ALLOW_EXISTING=1 python3 tools/runpod_render.py ~/Renders/test/eevee-pod.blend --frames 1-10 --out ~/Renders/test/eevee-pod-frames --engine eevee --gpus-per-pod 1 --gpus 'RTX 4090,RTX 4080,RTX 3090,RTX A5000' --max-usd 1.00 --cloud COMMUNITY --max-wait-min 60`. `RUNPOD_ALLOW_EXISTING=1` was needed because of the orphan pod above; the run terminates only its own pods. Log: `~/Renders/test/eevee-pod-run.log`.
- Rounds 1–2: no Community capacity. Round 3 (09:40 MYT) got an RTX 4090 (`69kzd753g4c4gn`). It never booted SSH within 420 s and was terminated (~$0.040). The boot retry got an **RTX 3090** (`gsd2431m8tt2sl`, Community, $0.22/hr).
- `Blender ready on the pod: Blender 5.3.0 | gl driver=580.65.06 libEGL_nvidia=1 mounted=1`
- `RUNNER eevee gpu backend=VULKAN vendor=NVIDIA Corporation renderer=NVIDIA GeForce RTX 3090` (preflight and frames)
- 10/10 frames returned (1080x1920 PNG, not black, cube visible). First frame 1.01 s, then a mean of 0.44 s/frame. The pod was terminated after 134 s (~$0.048). `all_ok=True all_terminated=True`.
- **USD spent by this task: ≈ $0.09** ($0.040 for the 4090 that never booted + $0.048 for the 3090). The balance went from $7.11 to $6.91; the difference includes the orphan pod's billing.
- Frame: `~/Renders/test/eevee-pod-frames/frame_0005.png` (frames 0001–0010 in the same folder).

## Caveat
This host already had NVIDIA EGL/Vulkan mounted, so the new download branch did not have to run on the proof pod. It is syntax-checked and its URLs resolve, but it has not been exercised on a host without the libraries. The next EEVEE run that lands on such a host will show `mounted=0 libEGL_nvidia=1` on the "Blender ready" line if the fix worked there. On such a host Vulkan may still fail (no ICD). Blender then falls back to OpenGL on its own, and the existing Vulkan→OpenGL retry also covers it.

## Update 10:02 MYT
Irfan approved terminating orphan pod `z7m5c8l3eeac0q`. It was RUNNING (RTX 4090, $0.34/hr) immediately before terminate. `podTerminate` succeeded. A follow-up pod list was empty, and `pod(z7m5c8l3eeac0q)` returned nothing. No `.env*` was printed. Still no commit or push.
