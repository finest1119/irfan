"""Time spread-out EEVEE frames with the same Blender worker on each host."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import socket
import statistics
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
WORKER = Path(__file__).with_name("bench_render_inblender.py")


def blender_path(specified):
    if specified:
        found = shutil.which(specified)
        if found:
            return found
        raise ValueError(f"Cannot execute --blender {specified!r}")
    found = shutil.which("blender")
    if found:
        return found
    candidates = [
        Path("/opt/homebrew/bin/blender"),
        Path("/Applications/Blender.app/Contents/MacOS/Blender"),
        Path("/snap/bin/blender"),
        Path("/opt/blender/blender"),
    ]
    if os.name == "nt":
        for variable in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
            if os.environ.get(variable):
                base = Path(os.environ[variable]) / "Blender Foundation"
                candidates.extend(sorted(base.glob("Blender */blender.exe"), reverse=True))
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    raise ValueError("Blender executable missing. Pass its path with --blender")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def monitor_vram(executable, stop, readings, errors):
    query = [executable, "--query-gpu=index,uuid,name,memory.used", "--format=csv,noheader,nounits"]
    while not stop.is_set():
        start = time.monotonic()
        try:
            output = subprocess.run(query, capture_output=True, text=True, timeout=4, check=True)
            for index, uuid, name, used in csv.reader(output.stdout.splitlines(), skipinitialspace=True):
                if not used.strip().isdigit():
                    continue
                record = readings.setdefault(uuid, {"index": index, "name": name, "samples": 0, "peak_mib": 0})
                record["samples"] += 1
                record["peak_mib"] = max(record["peak_mib"], int(used))
        except (OSError, ValueError, csv.Error, subprocess.SubprocessError) as exc:
            errors.add(type(exc).__name__)
        stop.wait(max(0, 1 - (time.monotonic() - start)))


def run_worker(args, result, out):
    executable = blender_path(args.blender)
    result["blender_executable"] = executable
    blend = Path(result["blend"])
    result["blend_sha256"] = sha256(blend)
    options = dict(frames=args.frames, scale_pct=args.scale_pct, device=args.device,
                   expect_gpu=args.expect_gpu, dry_run=args.dry_run, preflight=args.preflight, out=str(out))
    env = os.environ.copy()
    if args.runpod:
        # Match runpod_render's EGL worker. The container supplies the NVIDIA graphics libraries.
        env["CUDA_VISIBLE_DEVICES"] = "0"
        command = [executable, "-b", str(blend)]
    else:
        command = [executable, "--background", "--disable-autoexec", "-noaudio"]
        if args.device == "METAL" and platform.system() == "Darwin" and not args.dry_run:
            command += ["--gpu-backend", "metal"]
        command += [str(blend), "--python-exit-code", "2"]
    command += ["--python", str(WORKER), "--", json.dumps(options)]
    if args.device == "CPU" and platform.system() == "Linux":
        env["LIBGL_ALWAYS_SOFTWARE"] = "1"

    readings, errors, stop = {}, set(), threading.Event()
    smi = shutil.which("nvidia-smi")
    monitor = None
    if smi and not args.dry_run:
        monitor = threading.Thread(target=monitor_vram, args=(smi, stop, readings, errors), daemon=True)
    log = out / "blender.log"
    started = time.perf_counter()
    try:
        with log.open("xb") as stream:
            if monitor:
                monitor.start()
            process = subprocess.run(command, cwd=out, env=env, stdout=stream, stderr=subprocess.STDOUT)
        # 2 Dec 2026: on some Community hosts Blender 5.3 picks Vulkan and vkCreateDevice fails (exit -11).
        # Retry once with the OpenGL/EGL backend, the proven headless path.
        if args.runpod and process.returncode != 0 and "--gpu-backend" not in command:
            text = log.read_text(encoding="utf-8", errors="replace")
            if "Vulkan" in text:
                log.rename(out / "blender.vulkan-fail.log")
                command = command[:1] + ["--gpu-backend", "opengl"] + command[1:]
                result["gpu_backend_fallback"] = "opengl"
                with log.open("xb") as stream:
                    process = subprocess.run(command, cwd=out, env=env, stdout=stream, stderr=subprocess.STDOUT)
    finally:
        result["total_seconds"] = time.perf_counter() - started
        stop.set()
        if monitor:
            monitor.join()
    result.update(blender_exit_code=process.returncode, vram_by_gpu=readings, vram_poll_errors=sorted(errors))
    failure = None
    with log.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if "Could not initialize Metal:" in line:
                failure = line[line.index("Could not initialize Metal:"):].strip()
            if not line.startswith("BENCH_EVENT "):
                continue
            event = json.loads(line[len("BENCH_EVENT "):])
            kind = event.pop("event")
            if kind == "plan":
                result.update(event)
            elif kind == "device":
                result["active_device"] = event
            elif kind == "warmup":
                result["warmup_seconds"] = event["seconds"]
            elif kind == "frame":
                result["measurements"].append(event)
            elif kind == "error":
                failure = event["message"]
    device = result.get("active_device", {})
    matches = [row["peak_mib"] for row in readings.values()
               if row["name"].casefold() in device.get("renderer", "").casefold()]
    result["peak_vram_mib"] = matches[0] if len(matches) == 1 else None
    if failure or process.returncode != 0:
        raise ValueError(failure or f"Blender exited {process.returncode}. See blender.log")
    if "frames" not in result:
        raise ValueError("Missing frame plan in blender.log")
    if args.dry_run:
        return
    if not device or (not args.preflight and result.get("warmup_seconds") is None):
        raise ValueError("Missing active device or warm-up measurement")
    measurements = result["measurements"]
    if [row["frame"] for row in measurements] != result["frames"]:
        raise ValueError("Incomplete measured frame sequence")
    if args.preflight:
        return
    times = sorted(row["seconds"] for row in measurements)
    position = 0.9 * (len(times) - 1)
    low = math.floor(position)
    mean = statistics.mean(times)
    result.update(mean_s_per_frame=mean, median_s_per_frame=statistics.median(times),
                  p90_s_per_frame=times[low] + (times[math.ceil(position)] - times[low]) * (position - low),
                  projected_hours_2300=2300 * mean / 3600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, default=ROOT / "bench/hill-fridge-bench.blend")
    parser.add_argument("--blender", help="Blender executable (default: auto-detect)")
    parser.add_argument("--device", choices=["auto", "METAL", "OPTIX", "CUDA", "CPU"], default="auto")
    parser.add_argument("--expect-gpu", help="Require this substring in Blender's active renderer name")
    parser.add_argument("--frames", type=int, default=100)
    parser.add_argument("--out", type=Path, help="Exact new run directory")
    parser.add_argument("--engine", choices=["eevee"], default="eevee")
    parser.add_argument("--scale-pct", type=int, help="Smoke only: override scene resolution percentage (1-100)")
    parser.add_argument("--dry-run", action="store_true", help="Read the scene and print the frame plan")
    parser.add_argument("--runpod", action="store_true", help="Use the single-GPU production pod launch flags")
    parser.add_argument("--preflight", action="store_true", help="Render just the first frame at 10%% without warm-up")
    args = parser.parse_args()
    if args.preflight:
        args.frames, args.scale_pct = 1, 10
    if args.frames < 1 or (args.scale_pct is not None and not 1 <= args.scale_pct <= 100):
        parser.error("--frames must be positive and --scale-pct must be in 1..100")
    host = socket.gethostname()
    now = datetime.now(timezone.utc)
    out = (args.out or ROOT / "bench/out" / (host + "-" + now.strftime("%Y%m%dT%H%M%S%fZ"))).resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        parser.exit(2, f"Cannot create fresh output directory {out}: {exc}\n")
    result = dict(hostname=host, os=platform.platform(), started_utc=now.isoformat(),
                  blend=str(args.blend.resolve()), requested_device=args.device, expect_gpu=args.expect_gpu,
                  dry_run=args.dry_run, scale_override=args.scale_pct, measurements=[])
    try:
        run_worker(args, result, out)
        result["status"] = "dry-run" if args.dry_run else "ok"
        frames = result["frames"]
        summary = f"{len(frames)} frames [{frames[0]}..{frames[-1]}]"
        if not args.preflight:
            summary += f", warm-up frame {result['warmup_frame']}"
        if not args.dry_run and not args.preflight:
            device = result["active_device"]
            summary += (f", {device['renderer']} ({device['backend']}), warm-up {result['warmup_seconds']:.2f}s,"
                        f" median/mean/p90 {result['median_s_per_frame']:.2f}/{result['mean_s_per_frame']:.2f}/"
                        f"{result['p90_s_per_frame']:.2f}s, 2300 frames {result['projected_hours_2300']:.2f}h")
    except (OSError, ValueError) as exc:
        summary = " ".join(str(exc).splitlines())
        result.update(status="failed", error=summary)
    path = out / "result.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['status']} | {summary} | {path}")
    return int(result["status"] == "failed")


if __name__ == "__main__":
    sys.exit(main())
