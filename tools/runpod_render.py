#!/usr/bin/env python3
"""Render a packed .blend on one rented RunPod GPU, pull the frames back, terminate the pod.

Usage:
    python3 tools/runpod_render.py SCENE.blend --frames 1-240 --out renders/ep01 [--samples 256] [--max-usd 3]

Flow: one-pod check -> podFindAndDeployOnDemand (RTX 4090, then A5000, then 3090) ->
SSH -> install the same Blender version as the Mac -> scp the .blend -> headless Cycles
(OptiX, CUDA fallback, every GPU on) -> rsync frames back while rendering -> podTerminate
in `finally` (Ctrl-C, SIGTERM, SIGHUP, errors and the cost cap all land there).

The API key is read from repo-root .env.runpod and is never printed. Stdlib only, Python 3.9+.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GQL_URL = "https://api.runpod.io/graphql"
USER_AGENT = "blender-render-runner/1.0"
GPU_ORDER = ["NVIDIA GeForce RTX 4090", "NVIDIA RTX A5000", "NVIDIA GeForce RTX 3090"]
DEFAULT_IMAGE = "runpod/base:2.1.1-cuda1281-ubuntu2404"
SSH_KEY = os.path.expanduser("~/.ssh/runpod_ed25519")
KNOWN_HOSTS = os.path.expanduser("~/.ssh/runpod_known_hosts")
MAC_BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
REMOTE_JOB = "/root/job"
POD_NAME_PREFIX = "blender-render-"


class CostCapReached(Exception):
    pass


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


# ---------------------------------------------------------------- API key / GraphQL
def load_api_key():
    path = os.path.join(REPO, ".env.runpod")
    if not os.path.exists(path):
        sys.exit("Missing %s (expected RUNPOD_API_KEY=...)" % path)
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("RUNPOD_API_KEY="):
                val = line.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val
    sys.exit("RUNPOD_API_KEY not found in .env.runpod")


class RunPod(object):
    def __init__(self, key):
        self._key = key

    def gql(self, query, variables=None, retries=3):
        body = json.dumps({"query": query, "variables": variables or {}}).encode()
        last = None
        for attempt in range(retries):
            req = urllib.request.Request(GQL_URL, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", "Bearer " + self._key)
            req.add_header("User-Agent", USER_AGENT)
            try:
                with urllib.request.urlopen(req, timeout=40) as resp:
                    data = json.loads(resp.read().decode())
                return data
            except urllib.error.HTTPError as e:
                # Never echo the request; the body of a GraphQL error is safe to summarise.
                try:
                    data = json.loads(e.read().decode())
                    return data
                except Exception:
                    last = "HTTP %s" % e.code
            except Exception as e:  # network hiccup
                last = type(e).__name__
            time.sleep(2 + 3 * attempt)
        raise RuntimeError("RunPod API unreachable (%s)" % last)

    @staticmethod
    def errors(data):
        errs = data.get("errors") or []
        return "; ".join(str(e.get("message", e))[:300] for e in errs)

    def pods(self):
        d = self.gql("query { myself { pods { id name desiredStatus } } }")
        if d.get("errors"):
            raise RuntimeError("pods query failed: " + self.errors(d))
        return d["data"]["myself"]["pods"] or []

    def balance(self):
        d = self.gql("query { myself { clientBalance } }")
        try:
            return d["data"]["myself"]["clientBalance"]
        except Exception:
            return None

    def deploy(self, gpu_type, image, disk_gb, pubkey, name, cloud):
        q = ("mutation($input: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $input) "
             "{ id costPerHr machine { gpuDisplayName } } }")
        inp = {
            "cloudType": cloud,
            "gpuCount": 1,
            "gpuTypeId": gpu_type,
            "name": name,
            "imageName": image,
            "containerDiskInGb": disk_gb,
            "volumeInGb": 0,
            "ports": "22/tcp",
            "startSsh": True,
            "supportPublicIp": True,
            "env": [{"key": "PUBLIC_KEY", "value": pubkey}],
        }
        return self.gql(q, {"input": inp}, retries=1)

    def pod(self, pod_id):
        q = ("query($input: PodFilter) { pod(input: $input) { id desiredStatus costPerHr "
             "machine { gpuDisplayName } runtime { uptimeInSeconds "
             "ports { ip isIpPublic privatePort publicPort type } } } }")
        d = self.gql(q, {"input": {"podId": pod_id}})
        if d.get("errors"):
            return None
        return (d.get("data") or {}).get("pod")

    def terminate(self, pod_id):
        q = "mutation($input: PodTerminateInput!) { podTerminate(input: $input) }"
        return self.gql(q, {"input": {"podId": pod_id}})


# ---------------------------------------------------------------- SSH helpers
def ensure_ssh_key():
    if not os.path.exists(SSH_KEY):
        log("Generating dedicated SSH key %s" % SSH_KEY)
        subprocess.check_call(["ssh-keygen", "-t", "ed25519", "-N", "", "-q", "-C", "runpod-render", "-f", SSH_KEY])
    with open(SSH_KEY + ".pub") as fh:
        return fh.read().strip()


def ssh_opts(port):
    return ["-i", SSH_KEY, "-p", str(port), "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=accept-new",
            "-o", "UserKnownHostsFile=" + KNOWN_HOSTS, "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=20",
            "-o", "LogLevel=ERROR", "-F", "/dev/null"]


class Job(object):
    def __init__(self, api, args):
        self.api = api
        self.args = args
        self.pod_id = None
        self.pod_name = None
        self.cost_per_hr = None
        self.gpu = None
        self.t_create = None
        self.deadline = None
        self.ip = None
        self.port = None
        self.frame_times = []
        self.deploy_attempted = False

    # cost ----------------------------------------------------------------
    def elapsed(self):
        return 0.0 if self.t_create is None else time.time() - self.t_create

    def cost_so_far(self):
        if self.cost_per_hr is None:
            return 0.0
        return self.elapsed() * self.cost_per_hr / 3600.0

    def check_cap(self):
        if self.deadline is not None and time.time() >= self.deadline:
            raise CostCapReached("cost cap $%.2f reached after %.0fs" % (self.args.max_usd, self.elapsed()))

    def status(self, what):
        log("%s | gpu=%s $/hr=%s elapsed=%.0fs cost=$%.3f" % (
            what, self.gpu, "%.3f" % self.cost_per_hr if self.cost_per_hr else "?", self.elapsed(), self.cost_so_far()))

    # remote exec with cap polling -----------------------------------------
    def run(self, argv, what, on_line=None, poll=None, poll_every=20, check=True):
        p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=1,
                             universal_newlines=True)
        import threading
        lines = []

        def reader():
            for line in p.stdout:
                lines.append(line)
                if on_line:
                    on_line(line)
        t = threading.Thread(target=reader)
        t.daemon = True
        t.start()
        last_poll = time.time()
        last_status = time.time()
        try:
            while p.poll() is None:
                time.sleep(1)
                self.check_cap()
                if poll and time.time() - last_poll >= poll_every:
                    poll()
                    last_poll = time.time()
                if time.time() - last_status >= 60:
                    self.status(what + " running")
                    last_status = time.time()
        except BaseException:
            p.kill()
            raise
        t.join(5)
        if check and p.returncode != 0:
            tail = "".join(lines[-25:])
            raise RuntimeError("%s failed (exit %s):\n%s" % (what, p.returncode, tail))
        return p.returncode, "".join(lines)

    def ssh(self, cmd, what, **kw):
        return self.run(["ssh"] + ssh_opts(self.port) + ["root@" + self.ip, cmd], what, **kw)

    # phases ----------------------------------------------------------------
    def create(self):
        existing = self.api.pods()
        if existing:
            raise SystemExit("Refusing to start: %d pod(s) already exist on the account (%s). Terminate them first."
                             % (len(existing), ", ".join(p["id"] for p in existing)))
        pubkey = ensure_ssh_key()
        self.pod_name = POD_NAME_PREFIX + time.strftime("%Y%m%d-%H%M%S")
        gpus = [self.args.gpu] if self.args.gpu else GPU_ORDER
        last_err = None
        for gpu in gpus:
            for cloud in [c.strip().upper() for c in self.args.cloud.split(",") if c.strip()]:
                log("Requesting 1x %s (%s cloud)" % (gpu, cloud))
                self.deploy_attempted = True
                self.t_create = time.time()  # billing may start the moment this returns
                d = self.api.deploy(gpu, self.args.image, self.args.disk_gb, pubkey, self.pod_name, cloud)
                pod = (d.get("data") or {}).get("podFindAndDeployOnDemand")
                if pod and pod.get("id"):
                    self.pod_id = pod["id"]
                    self.cost_per_hr = float(pod.get("costPerHr") or 0) or None
                    self.gpu = (pod.get("machine") or {}).get("gpuDisplayName") or gpu
                    if not self.cost_per_hr:
                        info = self.api.pod(self.pod_id) or {}
                        self.cost_per_hr = float(info.get("costPerHr") or 0) or 1.0  # pessimistic fallback
                    cap_s = self.args.max_usd / self.cost_per_hr * 3600.0
                    self.deadline = self.t_create + cap_s
                    log("Pod %s created: %s at $%.3f/hr; cap $%.2f => hard stop after %.0f min"
                        % (self.pod_id, self.gpu, self.cost_per_hr, self.args.max_usd, cap_s / 60))
                    return
                last_err = RunPod.errors(d) or "no pod returned"
                self.t_create = None
                log("  not available: %s" % last_err[:200])
        raise RuntimeError("No GPU capacity for %s: %s" % (gpus, last_err))

    def wait_ssh(self):
        t0 = time.time()
        while True:
            self.check_cap()
            if time.time() - t0 > self.args.boot_timeout:
                raise RuntimeError("Pod did not expose a public SSH port within %ds" % self.args.boot_timeout)
            info = self.api.pod(self.pod_id) or {}
            rt = info.get("runtime") or {}
            for prt in rt.get("ports") or []:
                if prt.get("privatePort") == 22 and prt.get("isIpPublic") and prt.get("ip"):
                    self.ip, self.port = prt["ip"], prt["publicPort"]
            if self.ip:
                rc, _ = self.run(["ssh"] + ssh_opts(self.port) + ["root@" + self.ip, "echo ok"], "ssh probe",
                                 check=False)
                if rc == 0:
                    log("SSH ready at %s:%s after %.0fs" % (self.ip, self.port, time.time() - t0))
                    return
            self.status("waiting for pod boot (%s)" % info.get("desiredStatus"))
            time.sleep(8)

    def install_blender(self):
        v = self.args.blender_version
        mm = ".".join(v.split(".")[:2])
        url = "https://download.blender.org/release/Blender%s/blender-%s-linux-x64.tar.xz" % (mm, v)
        cmd = (
            "set -e; export DEBIAN_FRONTEND=noninteractive; "
            "nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader; "
            "(apt-get update -qq && apt-get install -y -qq --no-install-recommends xz-utils rsync curl ca-certificates "
            "libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 libegl1 libx11-6 "
            "libxext6 libglu1-mesa >/dev/null) ; "
            "mkdir -p /opt/blender %s/out; cd /opt/blender; "
            "curl -fsSL %s | tar -xJ --strip-components=1; "
            "/opt/blender/blender --version | head -1" % (REMOTE_JOB, url))
        log("Installing Blender %s on the pod" % v)
        _, out = self.ssh(cmd, "install", on_line=lambda l: print("  pod> " + l.rstrip(), flush=True))
        if v not in out:
            raise RuntimeError("Installed Blender version does not match %s" % v)

    def upload(self):
        size = os.path.getsize(self.args.blend) / 1e6
        log("Uploading %s (%.1f MB)" % (os.path.basename(self.args.blend), size))
        script = os.path.join(self.args.out, ".runpod_render_job.py")
        with open(script, "w") as fh:
            fh.write(BPY_SCRIPT)
        for src, dst in ((self.args.blend, REMOTE_JOB + "/scene.blend"), (script, REMOTE_JOB + "/job.py")):
            self.run(["scp"] + ssh_opts(self.port)[:2] + ["-P", str(self.port)] + ssh_opts(self.port)[4:]
                     + [src, "root@%s:%s" % (self.ip, dst)], "upload")
        os.remove(script)

    def pull(self, final=False):
        argv = ["rsync", "-a", "--include=*/", "--include=*.png", "--include=*.exr", "--include=*.jpg",
                "--exclude=*", "-e", "ssh " + " ".join("'%s'" % o for o in ssh_opts(self.port)),
                "root@%s:%s/out/" % (self.ip, REMOTE_JOB), self.args.out.rstrip("/") + "/"]
        rc = subprocess.call(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL if not final else None)
        if final and rc != 0:
            raise RuntimeError("final rsync failed (exit %s)" % rc)

    def render(self):
        a = self.args
        cmd = ("cd %s && /opt/blender/blender -b scene.blend --python job.py -- --start %d --end %d --out %s/out "
               "--samples %d --keep-format %d" % (REMOTE_JOB, a.start, a.end, REMOTE_JOB, a.samples or 0,
                                                   1 if a.keep_format else 0))
        log("Rendering frames %d-%d" % (a.start, a.end))

        def on_line(line):
            s = line.rstrip()
            if s.startswith("RUNNER"):
                print("  pod> " + s, flush=True)
                m = re.search(r"FRAME (\d+) .* ([\d.]+)s", s)
                if m:
                    self.frame_times.append((int(m.group(1)), float(m.group(2))))
            elif "Error" in s or "error:" in s.lower():
                print("  pod> " + s, flush=True)
        self.ssh(cmd, "render", on_line=on_line, poll=self.pull, poll_every=a.pull_every)
        self.pull(final=True)

    def cleanup(self):
        """Terminate our pod and verify the account has no pods left."""
        if self.pod_id is None and not self.deploy_attempted:
            return True
        if self.pod_id is None:
            # Creation may have succeeded without us seeing the id; the one-pod precheck makes this safe.
            try:
                for p in self.api.pods():
                    if (p.get("name") or "").startswith(POD_NAME_PREFIX):
                        self.pod_id = p["id"]
            except Exception as e:
                log("WARNING: could not list pods during cleanup (%s)" % e)
            if self.pod_id is None:
                return True
        for attempt in range(10):
            try:
                d = self.api.terminate(self.pod_id)
                if d.get("errors"):
                    log("terminate attempt %d: %s" % (attempt + 1, RunPod.errors(d)[:200]))
                left = [p for p in self.api.pods() if p["id"] == self.pod_id]
                if not left:
                    log("Pod %s terminated." % self.pod_id)
                    return True
            except Exception as e:
                log("terminate attempt %d failed: %s" % (attempt + 1, type(e).__name__))
            time.sleep(5)
        log("!!! COULD NOT CONFIRM TERMINATION of pod %s. Terminate it in the RunPod console NOW." % self.pod_id)
        return False


# ---------------------------------------------------------------- bpy script run on the pod
BPY_SCRIPT = r'''
import bpy, sys, time, os
argv = sys.argv[sys.argv.index("--") + 1:]
opt = dict(zip(argv[0::2], argv[1::2]))
start, end, out = int(opt["--start"]), int(opt["--end"]), opt["--out"]
samples, keep = int(opt["--samples"]), opt["--keep-format"] == "1"
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
backend = None
for kind in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == kind]
    except Exception as e:
        print("RUNNER backend %s unavailable: %s" % (kind, e), flush=True)
        continue
    if devs:
        backend = kind
        for d in prefs.devices:
            d.use = (d.type == kind)
        break
if backend is None:
    print("RUNNER FATAL no OptiX/CUDA device found; refusing to render on CPU", flush=True)
    sys.exit(3)
print("RUNNER backend=%s devices=%s" % (backend, [d.name for d in prefs.devices if d.use]), flush=True)
sc.cycles.device = "GPU"
if samples > 0:
    sc.cycles.samples = samples
if not keep:
    sc.render.image_settings.file_format = "PNG"
sc.frame_start, sc.frame_end = start, end
sc.render.filepath = os.path.join(out, "frame_####")
sc.render.use_overwrite = True
print("RUNNER res=%dx%d@%d%% samples=%d denoise=%s" % (sc.render.resolution_x, sc.render.resolution_y,
      sc.render.resolution_percentage, sc.cycles.samples, getattr(sc.cycles, "use_denoising", None)), flush=True)
state = {"t": None, "t0": time.time()}
def pre(scene, *a):
    state["t"] = time.time()
def post(scene, *a):
    dt = time.time() - (state["t"] or state["t0"])
    print("RUNNER FRAME %d done in %.2fs" % (scene.frame_current, dt), flush=True)
bpy.app.handlers.render_pre.append(pre)
bpy.app.handlers.render_write.append(post)
bpy.ops.render.render(animation=True)
print("RUNNER DONE %d frames in %.1fs" % (end - start + 1, time.time() - state["t0"]), flush=True)
'''


def mac_blender_version():
    try:
        out = subprocess.check_output([MAC_BLENDER, "--version"], stderr=subprocess.DEVNULL, timeout=60).decode()
        m = re.search(r"Blender (\d+\.\d+\.\d+)", out)
        if m:
            return m.group(1)
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("blend", help="packed .blend (File > External Data > Pack Resources first)")
    ap.add_argument("--frames", required=True, help="frame range, e.g. 1-240 or 17")
    ap.add_argument("--out", required=True, help="local folder for the pulled frames")
    ap.add_argument("--samples", type=int, default=0, help="override Cycles samples (0 = keep the .blend's)")
    ap.add_argument("--max-usd", type=float, default=3.0, help="hard cost cap; the pod is terminated at this spend")
    ap.add_argument("--gpu", default=None, help="force one GPU type id (default: 4090 -> A5000 -> 3090)")
    ap.add_argument("--cloud", default="SECURE,COMMUNITY",
                    help="cloud order to try per GPU, e.g. COMMUNITY,SECURE (community 4090 is ~$0.34/hr vs ~$0.89 secure)")
    ap.add_argument("--image", default=DEFAULT_IMAGE)
    ap.add_argument("--disk-gb", type=int, default=30)
    ap.add_argument("--blender-version", default=None, help="default: the Mac's /Applications/Blender.app version")
    ap.add_argument("--keep-format", action="store_true", help="keep the .blend's output format instead of PNG")
    ap.add_argument("--pull-every", type=int, default=30, help="seconds between progressive frame pulls")
    ap.add_argument("--boot-timeout", type=int, default=420)
    args = ap.parse_args()

    if not os.path.isfile(args.blend):
        sys.exit("No such .blend: %s" % args.blend)
    m = re.match(r"^(\d+)(?:-(\d+))?$", args.frames)
    if not m:
        sys.exit("--frames must look like 1-240")
    args.start = int(m.group(1))
    args.end = int(m.group(2) or m.group(1))
    os.makedirs(args.out, exist_ok=True)
    args.blender_version = args.blender_version or mac_blender_version()
    if not args.blender_version:
        sys.exit("Could not detect the Mac Blender version; pass --blender-version")

    def on_signal(signum, frame):
        raise KeyboardInterrupt("signal %d" % signum)
    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGHUP, on_signal)

    api = RunPod(load_api_key())
    job = Job(api, args)
    ok = False
    try:
        job.create()
        job.wait_ssh()
        job.check_cap()
        job.install_blender()
        job.status("Blender installed")
        job.upload()
        job.status("scene uploaded")
        job.render()
        ok = True
    except CostCapReached as e:
        log("STOP: %s" % e)
        try:
            job.pull()
        except Exception:
            pass
    except KeyboardInterrupt:
        log("Interrupted; terminating pod.")
    except SystemExit:
        raise
    except Exception as e:
        log("ERROR: %s" % e)
    finally:
        # Ignore further Ctrl-C while terminating.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        terminated = job.cleanup()
        n = len([f for f in os.listdir(args.out) if f.lower().endswith((".png", ".exr", ".jpg"))])
        ft = job.frame_times
        log("SUMMARY gpu=%s $/hr=%s pod_time=%.0fs cost~$%.3f frames_local=%d terminated=%s" % (
            job.gpu, "%.3f" % job.cost_per_hr if job.cost_per_hr else "?", job.elapsed(), job.cost_so_far(), n,
            terminated))
        if ft:
            rest = [t for _, t in ft[1:]] or [ft[0][1]]
            log("SUMMARY first frame %.2fs (includes kernel load); mean of the rest %.2fs/frame" % (
                ft[0][1], sum(rest) / len(rest)))
        bal = api.balance()
        if bal is not None:
            log("Account balance now $%.2f" % float(bal))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
