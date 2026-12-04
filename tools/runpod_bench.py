"""Plan or run the Hill Fridge benchmark on one RunPod GPU."""
import argparse
from datetime import datetime, timezone
import json
import re
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
import bench_render as bench
import runpod_render as rp


ROOT = bench.ROOT
BLEND = ROOT / "bench/hill-fridge-bench.blend"
LAUNCHER = ROOT / "tools/bench_render.py"
SHA = "4653442ddfb51a743d38eae38ce7e563367ea0c7c4ce1b085115c3b36bf483d5"
DRIVE_ID = "1Vx6Lw0IUysJKHKRgmohXg2uxdMsBjrbz"
VERSION = "5.3.0"
REMOTE = rp.REMOTE_JOB
RESERVE = 120  # start termination this many seconds before the estimated billing limit
REMOTE_CHECK = f"cd {REMOTE} && echo '{SHA}  {BLEND.name}' | sha256sum -c -"
GPU_QUERY = "nvidia-smi --query-gpu=name --format=csv,noheader"


def gpu_model(name):
    # RunPod, nvidia-smi and Blender may omit the vendor or the Ada "Generation" suffix.
    model = re.sub(r"^(?:NVIDIA\s+)?(?:GeForce\s+)?", "", name.strip(), flags=re.I)
    return re.sub(r"\s+Generation$", "", model, flags=re.I)


def benchmark_command(model, stage):
    mode = "--preflight" if stage == "preflight" else "--frames 100"
    return (f"cd {REMOTE} && python3 -u bench_render.py --runpod --blender /opt/blender/blender "
            f"--blend {BLEND.name} --engine eevee --device auto --expect-gpu {shlex.quote(model)} "
            f"{mode} --out {stage} > {stage}.launcher.log 2>&1")


def local_plan():
    # Ask the same worker to inspect the actual scene. Temporary launcher output is discarded.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "plan"
        subprocess.run([sys.executable, "-B", str(LAUNCHER), "--blend", str(BLEND),
                        "--frames", "100", "--dry-run", "--out", str(out)],
                       check=True, stdout=subprocess.DEVNULL)
        plan = json.loads((out / "result.json").read_text())
    if (plan["blend_sha256"] != SHA or plan["blender_version"] != VERSION
            or len(set(plan["frames"])) != 100 or plan["warmup_frame"] in plan["frames"]):
        raise ValueError("Local benchmark scene, Blender version or sample plan differs from reference")
    return plan


def upload(ip, port, *paths):
    options = rp.ssh_opts(port)
    options[options.index("-p")] = "-P"  # scp spells the SSH port option differently
    return ["scp", *options, *(str(p) for p in paths), f"root@{ip}:{REMOTE}/"]


def transfer_inputs(job, url):
    job.run(upload(job.ip, job.port, LAUNCHER, bench.WORKER), "upload benchmark scripts")
    # resolve_blend_url supplies the production Drive large-file confirmation URL.
    # curl runs in the foreground so a stalled transfer has a bounded fallback.
    partial = f"{BLEND.name}.download"
    cmd = (f"cd {REMOTE} && curl -fsSL --connect-timeout 15 --max-time 120 "
           f"-o {partial} -- {shlex.quote(url)} && echo '{SHA}  {partial}' | sha256sum -c - "
           f"&& mv -f {partial} {BLEND.name}")
    rc, _ = job.ssh(cmd, "download and verify scene", check=False)
    if rc:
        job.check_cap()
        job.log("Pod download or SHA-256 check failed. Uploading the packed scene by scp.")
        job.run(upload(job.ip, job.port, BLEND), "upload fallback scene")
        job.ssh(REMOTE_CHECK, "verify uploaded scene")


def collect_logs(job, out, stage):
    # Bypass the work deadline/stop flag, but bound each retrieval within the termination reserve.
    if not job.ip or not job.port:
        if job.pod_id:
            print("Pod has no reachable SSH endpoint for log retrieval.", file=sys.stderr)
        return
    if stage:
        logs = {"blender.log": f"tail -n 400 {REMOTE}/{stage}/blender.log",
                "bench_render.log": f"cat {REMOTE}/{stage}.launcher.log"}
    else:
        logs = {"install.log": f"tail -n 400 {rp.INSTALL_LOG}"}
    for name, command in logs.items():
        try:
            rc, output = job.ssh_quick(command, timeout=30)
            for _ in range(3):  # 2 Dec: rc 255 (flaky ssh) lost the preflight log
                if rc != 255:
                    break
                time.sleep(5)
                rc, output = job.ssh_quick(command, timeout=30)
            if rc:
                raise OSError(f"remote read exited {rc}")
            (out / name).write_text(output, encoding="utf-8")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"Could not retrieve {name} ({stage or 'setup'}): {exc}", file=sys.stderr)


def run_stage(job, model, stage, out, gpu_name):
    rc, _ = job.ssh(benchmark_command(model, stage), stage, check=False)
    read_rc, raw = job.ssh_quick(f"cat {REMOTE}/{stage}/result.json", timeout=30)
    for _ in range(4):  # 2 Dec: one rc 255 read wasted a working Secure pod
        if read_rc != 255:
            break
        time.sleep(5)
        read_rc, raw = job.ssh_quick(f"cat {REMOTE}/{stage}/result.json", timeout=30)
    if read_rc:
        raise RuntimeError(f"Cannot retrieve {stage} result.json. See {out}")
    result = json.loads(raw)
    result["runpod"] = {"gpu": gpu_name, "gpuTypeId": job.gpu_id,
                        "cloud": job.cloud, "costPerHr": job.cost_per_hr}
    path = out / ("preflight.json" if stage == "preflight" else "result.json")
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if rc or result.get("status") != "ok":
        raise RuntimeError(f"{stage} failed. See {path}")
    return result


def print_plan(plan, args, wanted, out):
    rp.describe_search(args, wanted, 1, False)
    print(f"1 GPU | cap USD {args.max_usd:.2f}")
    print(f"Blender {VERSION} | EEVEE | 1080×1920, 100%, 48 samples | SHA-256 {SHA}")
    print(f"Warm-up (excluded): {plan['warmup_frame']}\nMeasured: {','.join(map(str, plan['frames']))}")
    print(f"Deploy: podFindAndDeployOnDemand(cloudType={args.cloud or '<round cloud>'}, gpuCount=1, gpuTypeId=<current candidate>, "
          f"imageName={rp.DEFAULT_IMAGE!r}, containerDiskInGb=30, volumeInGb=0, NVIDIA_DRIVER_CAPABILITIES=all)")
    print(f"Install: runpod_render.Job.prepare_remote() -> nohup bash {rp.INSTALL_SH} (Blender {VERSION})")
    print("Upload:", shlex.join(upload("<pod-ip>", "<ssh-port>", LAUNCHER, bench.WORKER)))
    print("Pod downloads:", args.blend_source[1], "| scp fallback on download or SHA-256 failure")
    print("Verify either transfer:", REMOTE_CHECK)
    print("Verify one deployed GPU:", GPU_QUERY)
    print("Blender: CUDA_VISIBLE_DEVICES=0 /opt/blender/blender -b <blend> --python <worker> -- <options>")
    print("One frame at 10%:", benchmark_command("<verified deployed model>", "preflight"))
    print("After preflight passes:", benchmark_command("<verified deployed model>", "measured"))
    print(f"Retrieve stage results and logs before termination in {out.relative_to(ROOT)}")
    print(f"Finally: podTerminate(owned ID), verify absent from account; reserve {RESERVE}s for cleanup.")


def stop_at_deadline(*_):
    raise rp.CostCapReached("Reached the cost deadline including termination reserve")


def wait_for_boot(job):
    # Bound status queries as well as SSH probes by this rental's remaining work budget.
    job.check_cap()
    remaining = job.deadline - time.time()
    if remaining <= 0:
        stop_at_deadline()
    signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        job.wait_ssh()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def paid_run(plan, args, wanted, out):
    api = rp.RunPod(rp.load_api_key())
    args.wanted = wanted
    args.allow_existing = False
    args.termination_reserve = RESERVE
    args.image, args.disk_gb = rp.DEFAULT_IMAGE, 30
    args.pods, args.blender_version = 1, VERSION
    args.install_timeout = 900
    job = rp.Job(api, args, segments=[(1, 1, "eevee")], gpus_per_pod=1)
    job.pod_name = out.name
    out.mkdir(parents=True, exist_ok=False)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, lambda *_: rp.STOP.set())
    signal.signal(signal.SIGALRM, stop_at_deadline)
    stage = None
    try:
        rp.acquire_capacity(job, boot=wait_for_boot)
        job.check_cap()
        remaining = job.deadline - time.time()
        if remaining <= 0:
            stop_at_deadline()
        signal.setitimer(signal.ITIMER_REAL, remaining)
        job.prepare_remote()
        transfer_inputs(job, args.blend_source[0])
        job.wait_install()
        _, names = job.ssh(GPU_QUERY, "identify the physical GPU")
        devices = [line.strip() for line in names.splitlines() if line.strip()]
        model = gpu_model(devices[0]) if len(devices) == 1 else ""
        if not model or model.casefold() != gpu_model(job.gpu).casefold():
            raise ValueError(f"Expected one deployed {job.gpu}, nvidia-smi returned {devices!r}")
        stage = "preflight"
        smoke = run_stage(job, model, stage, out, devices[0])
        if (smoke.get("frames") != [plan["frame_range"][0]] or smoke.get("scale_pct") != 10
                or smoke.get("warmup_frame") is not None or smoke.get("blend_sha256") != SHA):
            raise ValueError(f"Unexpected preflight settings. See {out / 'preflight.json'}")
        job.check_cap()
        stage = "measured"
        result = run_stage(job, model, stage, out, devices[0])
        for key in ("blend_sha256", "blender_version", "engine", "eevee_samples", "resolution",
                    "scale_pct", "file_format", "frames", "warmup_frame"):
            if result.get(key) != plan[key]:
                raise ValueError(f"Result differs from the local plan on {key}: {out / 'result.json'}")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        # cleanup also searches by unique name when a deploy reply was lost.
        try:
            collect_logs(job, out, stage)
        finally:
            if not job.cleanup():
                raise RuntimeError(f"Termination unconfirmed. Check RunPod for {job.pod_name}.")
        if job.deploy_attempted and not job.pod_id:
            print(f"No pod ID confirmed. Verify {job.pod_name} is absent in RunPod.", file=sys.stderr)
    print(f"Median {result['median_s_per_frame']:.2f} s/frame (Mac 7.94 s/frame) | {out / 'result.json'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="local scene and plan only")
    mode.add_argument("--run", action="store_true", help="rent one GPU")
    parser.add_argument("--max-usd", type=float, default=0.60)
    parser.add_argument("--blend-url", default=DRIVE_ID, help="Scene URL or Google Drive file ID (default: benchmark Drive copy)")
    parser.add_argument("--min-cap-minutes", type=int, default=(RESERVE + 60) // 60,
                        help="minimum affordable minutes at the listed rate (default 3)")
    parser.add_argument("--boot-timeout", type=int, default=360, help="seconds allowed for RUNNING and SSH readiness")
    parser.add_argument("--boot-retries", type=int, default=2, help="replacement pods after SSH boot timeouts")
    rp.search_flags(parser)
    args = parser.parse_args()
    wanted = rp.search_preferences(args, parser)
    args.blend_source = rp.resolve_blend_url(args.blend_url)
    if not 0 < args.max_usd <= 0.60:
        parser.error("--max-usd must be positive and at most 0.60")
    if args.boot_retries < 0 or args.boot_timeout <= 0:
        parser.error("boot retries must be non-negative and boot timeout positive")
    if args.min_cap_minutes < 0:
        parser.error("--min-cap-minutes must be non-negative")
    plan = local_plan()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = ROOT / "bench/out" / f"runpod-{stamp}"
    print_plan(plan, args, wanted, out)
    if args.run:
        paid_run(plan, args, wanted, out)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError, rp.Stopped, rp.CostCapReached) as exc:
        sys.exit(str(exc))
