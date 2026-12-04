#!/usr/bin/env python3
"""Render a packed .blend on 1..N rented RunPod GPUs, pull the frames back, terminate every pod.

Usage:
    python3 tools/runpod_render.py SCENE.blend --frames 1-240 --out renders/ep01 [--samples 256] [--max-usd 3]
    # hybrid, 3 GPUs: EEVEE everywhere, Cycles on the ranges in the JSON ({"ranges":[{"start":..,"end":..}]})
    python3 tools/runpod_render.py SCENE.blend --frames 1-2318 --out renders/ep/frames \
        --engine eevee --cycles-ranges output/ep/cycles_ranges.json --cloud COMMUNITY --max-usd 6 [--dry-run]

Flow: foreign-pod check (refuses if the account already has pods this run did not launch) ->
plan (split the frame range into engine segments, balance them across --pods by weighted cost) ->
per group: search the round's cloud for one 3-GPU pod, then up to three singles across the same five GPU types
-> SSH -> Blender install started DETACHED on the pod (nohup; mirror fallback; polled over short ssh calls) while
the scene arrives IN PARALLEL (pod-side download from --blend-url verified by sha256, else a resumable
rsync --partial --inplace --append from the Mac, retried on the same pod; a pod is replaced only when the remote
size stops growing for --stall-seconds) -> one headless Blender per GPU (CUDA_VISIBLE_DEVICES=i; Cycles on
OptiX/CUDA; EEVEE on the GPU via EGL, refusing a software GL renderer) -> rsync frames back while rendering ->
podTerminate in `finally` (Ctrl-C, SIGTERM, SIGHUP, errors and the cost cap all land there).
--max-usd is the TOTAL cap; each pod gets max_usd / pods as its own hard deadline. There is no fixed
wall-clock limit beyond that cap.

The API key is read from repo-root .env.runpod and is never printed. Stdlib only, Python 3.9+.
"""
import argparse
import base64
import hashlib
import http.client
import json
import math
from datetime import datetime, timedelta, timezone
import threading
import os
import re
import shlex
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GQL_URL = "https://api.runpod.io/graphql"
USER_AGENT = "blender-render-runner/1.0"
# Known GPU models: (label, regex on lowercased "displayName id", fallback id, speed factor vs a 4090 = 1.0).
# Ids are resolved from the gpuTypes API at runtime; the fallback ids are best guesses used if that query fails.
GPU_PREFS = [
    ("RTX 5090", r"\brtx 5090\b", "NVIDIA GeForce RTX 5090", 0.7),
    ("RTX 4090", r"\brtx 4090\b", "NVIDIA GeForce RTX 4090", 1.0),
    ("RTX PRO 6000", r"\bpro 6000\b", "NVIDIA RTX PRO 6000 Blackwell Server Edition", 0.75),
    ("L40S", r"\bl40s\b", "NVIDIA L40S", 1.1),
    ("L40", r"\bl40\b", "NVIDIA L40", 1.2),
    ("RTX 6000 Ada", r"\brtx 6000 ada\b", "NVIDIA RTX 6000 Ada Generation", 1.1),
    ("RTX 5080", r"\brtx 5080\b", "NVIDIA GeForce RTX 5080", 1.2),
    ("RTX 4080", r"\brtx 4080\b", "NVIDIA GeForce RTX 4080", 1.3),
    ("RTX A6000", r"\brtx a6000\b", "NVIDIA RTX A6000", 1.8),
    ("RTX A5000", r"\brtx a5000\b", "NVIDIA RTX A5000", 2.2),
    ("RTX 3090", r"\brtx 3090\b", "NVIDIA GeForce RTX 3090", 1.6),
    ("RTX A4500", r"\brtx a4500\b", "NVIDIA RTX A4500", 2.5),
    ("RTX 4000 Ada", r"\brtx 4000 ada\b", "NVIDIA RTX 4000 Ada Generation", 2.8),
    ("L4", r"\bl4\b", "NVIDIA L4", 3.5),
]
DEFAULT_GPUS = ("RTX 4090", "RTX 4080", "RTX 3090", "RTX A5000", "RTX 5090")  # cost per frame order (Irfan, 2 Dec 2026)
MYT = timezone(timedelta(hours=8))
BLOCKED_GPU_RE = re.compile(r"(?<![a-z0-9])g?(a100|h100|h200|b200|b300)(?!\d)", re.I)   # never rent these, even via --gpu
DEFAULT_IMAGE = "runpod/base:2.1.1-cuda1281-ubuntu2404"
SSH_KEY = os.path.expanduser("~/.ssh/runpod_ed25519")
KNOWN_HOSTS = os.path.expanduser("~/.ssh/runpod_known_hosts")
MAC_BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
REMOTE_JOB = "/root/job"
POD_NAME_PREFIX = "blender-render-"


class CostCapReached(Exception):
    pass


STOP = threading.Event()   # set on Ctrl-C / SIGTERM / any pod's fatal error -> every pod winds down


class Stopped(Exception):
    pass


class UploadStalled(Exception):
    pass


class InstallFailed(RuntimeError):
    pass


class BootFailed(RuntimeError):
    pass


class NoCapacity(RuntimeError):
    pass


class ApiUnavailable(RuntimeError):
    """Safe to log: only a fixed operation, exception class or HTTP status."""


NETWORK_ERRORS = (urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead)
CAPACITY_ERRORS = (ApiUnavailable,) + NETWORK_ERRORS


def api_failure(exc):
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code < 500:
            raise RuntimeError("RunPod HTTP %d" % exc.code) from None
        return "HTTP %d" % exc.code
    return str(exc) if isinstance(exc, ApiUnavailable) else type(exc).__name__


def gpu_blocked(name):
    return bool(name) and bool(BLOCKED_GPU_RE.search(name))


def speed_factor(name):
    """Rough render time relative to a 4090 (None if unknown)."""
    n = (name or "").lower()
    for _, rx, _, f in GPU_PREFS:
        if re.search(rx, n):
            return f
    return None


def resolve_gpu_order(types, wanted=None):
    """Resolve one whole GPU per preference, preserving caller order and the five-type limit."""
    eligible = [t for t in types if not gpu_blocked(t["id"] + " " + (t.get("displayName") or ""))
                and not re.search(r"\bmig\b", t["id"], re.I)]
    ids = []
    for name in wanted or DEFAULT_GPUS:
        if gpu_blocked(name) or re.search(r"\bmig\b", name, re.I):
            continue
        pattern = r"(?<!\w)" + re.escape(name) + r"(?!\w)"
        matches = [t["id"] for t in eligible if re.search(pattern, t["id"] + " " +
                                                         (t.get("displayName") or ""), re.I)]
        fallback = next((gid for label, _, gid, _ in GPU_PREFS if label.lower() == name.lower()), name)
        gid = next((i for i in matches if i.lower() in (name.lower(), fallback.lower())), None)
        if not gid:
            gid = matches[0] if matches else (None if types else fallback)
        if gid and gid not in ids:
            ids.append(gid)
        if len(ids) == 5:
            break
    return ids


def search_flags(parser):
    parser.add_argument("--cloud-schedule", choices=["auto"], default="auto",
                        help="three Community rounds, then Secure every third round starting at round 4")
    parser.add_argument("--cloud", type=str.upper, choices=("COMMUNITY", "SECURE"),
                        help="override the schedule and use this cloud every round")
    parser.add_argument("--gpus", "--gpu", help="comma-separated GPU priority (first five eligible types)")
    parser.add_argument("--retry-every", type=int, default=300, help="seconds between empty rounds")
    parser.add_argument("--max-wait-min", type=float, default=180, help="capacity search limit in minutes (0 = one round)")


def search_preferences(args, parser):
    if args.retry_every <= 0 or not math.isfinite(args.max_wait_min) or args.max_wait_min < 0:
        parser.error("capacity search needs positive --retry-every and non-negative finite --max-wait-min")
    wanted = DEFAULT_GPUS if args.gpus is None else [g.strip() for g in args.gpus.split(",") if g.strip()]
    if not wanted or not resolve_gpu_order([], wanted):
        parser.error("--gpus requires at least one allowed whole GPU")
    return wanted


def round_cloud(number, override=None):
    if override:
        return override
    return "SECURE" if number >= 4 and (number - 4) % 3 == 0 else "COMMUNITY"


def catalog_prices(types):
    return {t["id"]: {"COMMUNITY": t.get("communityPrice"), "SECURE": t.get("securePrice")} for t in types}


def describe_search(args, wanted, count, fallback):
    stages = "%d-GPU pod" % count
    if fallback and count > 1:
        stages += ", then up to %d single-GPU pods" % count
    clouds = args.cloud or "auto: COMMUNITY except SECURE rounds 4, 7, 10, ..."
    log("%s | %s | %s | empty round retry %ds, limit %g min" %
        (clouds, stages, " > ".join(resolve_gpu_order([], wanted)), args.retry_every, args.max_wait_min))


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
                if e.code >= 500:
                    raise ApiUnavailable("HTTP %d" % e.code) from None
                try:
                    data = json.loads(e.read().decode())
                    return data
                except Exception:
                    last = "HTTP %s" % e.code
            except NETWORK_ERRORS as e:
                raise ApiUnavailable(api_failure(e)) from None
            except (ValueError, UnicodeError) as e:
                last = type(e).__name__
            if attempt + 1 < retries:
                time.sleep(2 + 3 * attempt)
        raise ApiUnavailable("RunPod API unreachable (%s)" % last)

    @staticmethod
    def errors(data):
        errs = data.get("errors") or []
        return "; ".join(str(e.get("message", e))[:300] for e in errs)

    def pods(self):
        d = self.gql("query { myself { pods { id name desiredStatus costPerHr } } }")
        pods = ((d.get("data") or {}).get("myself") or {}).get("pods")
        if d.get("errors") or not isinstance(pods, list):
            raise ApiUnavailable("pod list query failed")
        return pods

    def balance(self):
        d = self.gql("query { myself { clientBalance } }")
        try:
            return d["data"]["myself"]["clientBalance"]
        except Exception:
            return None

    def gpu_types(self):
        d = self.gql("query { gpuTypes { id displayName communityPrice securePrice } }")
        types = (d.get("data") or {}).get("gpuTypes")
        if d.get("errors") or not isinstance(types, list):
            raise ApiUnavailable("GPU catalog query failed")
        return [t for t in types if t.get("id")]

    def deploy(self, gpu_type, image, disk_gb, pubkey, name, cloud, gl=False, gpu_count=1):
        if cloud not in ("COMMUNITY", "SECURE") or gpu_blocked(gpu_type):
            raise ValueError("Refusing prohibited cloud or GPU")
        q = ("mutation($input: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $input) "
             "{ id costPerHr machine { gpuDisplayName } } }")
        inp = {
            "cloudType": cloud,
            "gpuCount": gpu_count,
            "gpuTypeId": gpu_type,
            "name": name,
            "imageName": image,
            "containerDiskInGb": disk_gb,
            "volumeInGb": 0,
            "ports": "22/tcp",
            "startSsh": True,
            "supportPublicIp": True,
            "env": [{"key": "PUBLIC_KEY", "value": pubkey}]
                   + ([{"key": "NVIDIA_DRIVER_CAPABILITIES", "value": "all"}] if gl else []),   # EEVEE needs EGL
        }
        return self.gql(q, {"input": inp}, retries=1)

    def pod(self, pod_id):
        q = ("query($input: PodFilter) { pod(input: $input) { id desiredStatus costPerHr "
             "machine { gpuDisplayName } runtime { uptimeInSeconds "
             "ports { ip isIpPublic privatePort publicPort type } } } }")
        d = self.gql(q, {"input": {"podId": pod_id}})
        if d.get("errors"):
            raise ApiUnavailable("pod status query failed")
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


def ssh_e(port):
    """The -e argument for rsync."""
    return "ssh " + " ".join("'%s'" % o for o in ssh_opts(port))


BLENDER_MIRRORS = ["https://download.blender.org/release/",
                   "https://mirror.clarkson.edu/blender/release/",
                   "https://ftp.halifax.rwth-aachen.de/blender/release/"]
INSTALL_SH = "/root/install.sh"
INSTALL_LOG = "/root/install.log"
INSTALL_DONE = "/root/install.done"
INSTALL_FAIL = "/root/install.fail"
INSTALL_PID = "/root/install.pid"
APT_LIBS = ("xz-utils libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 libegl1 "
            "libx11-6 libxext6 libglu1-mesa libopengl0 libglvnd0 libegl-mesa0")


def blender_urls(version):
    mm = ".".join(version.split(".")[:2])
    return ["%sBlender%s/blender-%s-linux-x64.tar.xz" % (m, mm, version) for m in BLENDER_MIRRORS]


def install_script(version, ffmpeg=False, gl=False):
    """Bash run detached on the pod: rsync first (the parallel upload waits for it), then libs, then Blender
    from the first mirror that downloads at a sane speed, then (ffmpeg=True, --pod-encode) ffmpeg + ffprobe with
    libx264 from apt or a static build. gl=True (EEVEE): make sure the NVIDIA EGL userspace + glvnd vendor file
    exist (RunPod hosts do not mount them, so Mesa llvmpipe was picked; 4 Dec 2026). Writes INSTALL_DONE
    (version line + gl summary) or INSTALL_FAIL."""
    urls = " ".join(shlex.quote(u) for u in blender_urls(version))
    return r"""#!/bin/bash
set -u
export DEBIAN_FRONTEND=noninteractive
rm -f {done} {fail}
fail() {{ echo "INSTALL FAIL: $*"; echo "$*" > {fail}; exit 1; }}
APT="apt-get -o DPkg::Lock::Timeout=180 -o Acquire::Retries=3"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader || echo "WARN: nvidia-smi failed"
mkdir -p /opt/blender {job}/out
$APT update -qq || echo "WARN: apt-get update failed"
if ! command -v rsync >/dev/null 2>&1 || ! command -v curl >/dev/null 2>&1; then
  $APT install -y -qq --no-install-recommends rsync curl ca-certificates >/dev/null || echo "WARN: rsync/curl install failed"
fi
echo "STEP rsync $(command -v rsync || echo missing)"
$APT install -y -qq --no-install-recommends {libs} >/dev/null || echo "WARN: library install failed"
echo "STEP libs done"
ok=0
for u in {urls}; do
  echo "STEP fetch $u"
  rm -f /root/blender.tar.xz
  if curl -fL -sS --retry 3 --connect-timeout 20 --speed-limit 500000 --speed-time 30 -o /root/blender.tar.xz "$u"; then
    rm -rf /opt/blender && mkdir -p /opt/blender
    if tar -xJf /root/blender.tar.xz -C /opt/blender --strip-components=1; then ok=1; break; fi
    echo "WARN: extract failed for $u"
  else
    echo "WARN: download failed or too slow: $u"
  fi
done
rm -f /root/blender.tar.xz
[ "$ok" = 1 ] || fail "no Blender mirror worked"
V=$(/opt/blender/blender --version 2>/dev/null | head -1)
[ -n "$V" ] || fail "blender does not run"
echo "STEP installed $V"
if [ "{ffmpeg}" = 1 ]; then
  $APT install -y -qq --no-install-recommends ffmpeg >/dev/null 2>&1 || echo "WARN: apt ffmpeg install failed"
  if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
    echo "STEP ffmpeg static build"
    rm -rf /opt/ffmpeg && mkdir -p /opt/ffmpeg
    curl -fL -sS --retry 3 --connect-timeout 20 -o /root/ff.tar.xz {ffurl} \
      && tar -xJf /root/ff.tar.xz -C /opt/ffmpeg --strip-components=1 \
      && ln -sf /opt/ffmpeg/ffmpeg /opt/ffmpeg/ffprobe /usr/local/bin/
    rm -f /root/ff.tar.xz
  fi
  command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || fail "ffmpeg/ffprobe not available (--pod-encode)"
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 || fail "ffmpeg has no libx264 (--pod-encode)"
  echo "STEP ffmpeg $(ffmpeg -version | head -1)"
fi
GLS=""
if [ "{gl}" = 1 ]; then
  # EEVEE: the container gets CUDA but not the NVIDIA EGL/GL userspace (no libEGL_nvidia, no 10_nvidia.json),
  # so glvnd falls back to Mesa llvmpipe. Fetch the host driver's exact userspace libs from NVIDIA if missing.
  DRV=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader 2>/dev/null | head -1 | tr -d ' ')
  EGLN=$(ldconfig -p | grep -c 'libEGL_nvidia.so.0')
  echo "STEP gl driver=$DRV caps=${{NVIDIA_DRIVER_CAPABILITIES:-unset}} libEGL_nvidia=$EGLN vendors=$(ls /usr/share/glvnd/egl_vendor.d 2>/dev/null | tr '\n' ' ')"
  if [ "$EGLN" = 0 ] && [[ "$DRV" =~ ^[0-9]+(\.[0-9]+)+$ ]]; then
    for u in https://download.nvidia.com/XFree86/Linux-x86_64/$DRV/NVIDIA-Linux-x86_64-$DRV.run \
             https://us.download.nvidia.com/tesla/$DRV/NVIDIA-Linux-x86_64-$DRV.run; do
      curl -fL -sS --retry 2 --connect-timeout 20 --max-time 300 -o /root/nv.run "$u" && break
      rm -f /root/nv.run
    done
    if [ -f /root/nv.run ] && sh /root/nv.run -x --target /root/nv >/dev/null 2>&1; then
      mkdir -p /opt/nvidia-gl
      for n in libEGL_nvidia libGLX_nvidia libnvidia-eglcore libnvidia-glcore libnvidia-glsi libnvidia-glvkspirv \
               libnvidia-gpucomp libnvidia-tls; do
        [ -f /root/nv/$n.so.$DRV ] && cp /root/nv/$n.so.$DRV /opt/nvidia-gl/
      done
      echo /opt/nvidia-gl > /etc/ld.so.conf.d/nvidia-gl.conf
      ldconfig
    else
      echo "WARN: NVIDIA $DRV userspace GL download/extract failed"
    fi
    rm -rf /root/nv.run /root/nv
  fi
  mkdir -p /usr/share/glvnd/egl_vendor.d
  [ -f /usr/share/glvnd/egl_vendor.d/10_nvidia.json ] || \
    echo '{{"file_format_version":"1.0.0","ICD":{{"library_path":"libEGL_nvidia.so.0"}}}}' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
  GLS=" | gl driver=$DRV libEGL_nvidia=$(ldconfig -p | grep -c 'libEGL_nvidia.so.0') mounted=$EGLN"
  echo "STEP gl$GLS"
fi
echo "$V$GLS" > {done}
""".format(done=INSTALL_DONE, fail=INSTALL_FAIL, job=REMOTE_JOB, libs=APT_LIBS, urls=urls,
           ffmpeg=1 if ffmpeg else 0, ffurl=shlex.quote(FFMPEG_STATIC_URL), gl=1 if gl else 0)


FFMPEG_STATIC_URL = "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
DRIVE_ID_RE = r"[A-Za-z0-9_-]{10,}"


def resolve_blend_url(url):
    """Return (download_url, log_label). Plain Drive file ids and Drive share links become a direct
    drive.usercontent download; the label never contains a query string beyond the file id."""
    u = url.strip()
    fid = None
    if re.match(r"^[A-Za-z0-9_-]{20,}$", u):
        fid = u
    else:
        m = (re.search(r"drive\.google\.com/file/d/(%s)" % DRIVE_ID_RE, u)
             or re.search(r"(?:drive|docs)\.google\.com/(?:open|uc)\?(?:[^#]*&)?id=(%s)" % DRIVE_ID_RE, u)
             or re.search(r"drive\.usercontent\.google\.com/download\?(?:[^#]*&)?id=(%s)" % DRIVE_ID_RE, u))
        if m:
            fid = m.group(1)
    if fid:
        return ("https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t" % fid,
                "Google Drive file %s" % fid)
    m = re.match(r"^(https?)://([^/?#]+)([^?#]*)", u)
    if not m:
        raise ValueError("--blend-url must be http(s) or a Google Drive file id/link")
    host = m.group(2).split("@")[-1]          # drop any user:pass@
    return u, "%s://%s%s" % (m.group(1), host, m.group(3))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_RSYNC_APPEND = None


def rsync_append_flag():
    """--append-verify where the local rsync has it (rsync 3.x); macOS openrsync only has --append.
    The sha256 check after upload covers the difference."""
    global _RSYNC_APPEND
    if _RSYNC_APPEND is None:
        try:
            rc = subprocess.call(["rsync", "--append-verify", "--version"], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, timeout=20)
        except Exception:
            rc = 1
        _RSYNC_APPEND = "--append-verify" if rc == 0 else "--append"
    return _RSYNC_APPEND


class Job(object):
    def __init__(self, api, args, idx=0, segments=None, run_id=None, max_usd=None, gpus_per_pod=None, tag=None):
        self.api = api
        self.args = args
        self.idx = idx
        self.tag = tag if tag is not None else str(idx)
        self.gpus_per_pod = gpus_per_pod or getattr(args, "gpus_per_pod", 1) or 1
        self.delegated = False     # K-GPU pod unavailable -> work handed to K single-GPU sub-jobs
        self.t_install = None
        self.segments = segments or [(args.start, args.end, args.engine)]
        self.run_id = run_id or time.strftime("%Y%m%d-%H%M%S")
        self.max_usd = args.max_usd if max_usd is None else max_usd
        self.pod_id = None
        self.pod_name = None
        self.cost_per_hr = None
        self.gpu = None
        self.cloud = round_cloud(1, getattr(args, "cloud", None))
        self.t_create = None
        self.t_end = None          # set when termination of the current pod is confirmed (freezes elapsed/cost)
        self.deadline = None
        self._pull_t = None        # background progressive-pull thread (never blocks the render loop)
        self._pull_procs = []      # live rsync processes, killed at cleanup
        self.gpu_id = None         # GPU type id this pod was requested as
        self.skip_gpus = []        # GPU types whose pod failed SSH boot/install: tried last on a replacement
        self.fps = None            # exact frame rate from the .blend ("num/den"), reported by job.py
        self.seg_file = None       # --pod-encode: verified local seg_<first>-<last>.mp4
        self.ip = None
        self.port = None
        self.frame_times = []
        self.deploy_attempted = False
        self.ok = False
        self.spent_prev = 0.0      # cost of earlier pods of this job that were dropped (stalled upload)
        self.bad_pods = []

    def log(self, msg):
        multi = self.args.pods > 1 or "." in self.tag
        log(("[pod%s] " % self.tag if multi else "") + msg)

    # cost ----------------------------------------------------------------
    def elapsed(self):
        if self.t_create is None:
            return 0.0
        return (self.t_end if self.t_end is not None else time.time()) - self.t_create

    def cost_so_far(self):
        cur = 0.0 if self.cost_per_hr is None else self.elapsed() * self.cost_per_hr / 3600.0
        return self.spent_prev + cur

    def check_cap(self):
        if STOP.is_set():
            raise Stopped("stop requested")
        if self.deadline is not None and time.time() >= self.deadline:
            raise CostCapReached("cost cap $%.2f reached after %.0fs" % (self.max_usd, self.elapsed()))

    def status(self, what):
        self.log("%s | gpu=%s $/hr=%s elapsed=%.0fs cost=$%.3f" % (
            what, self.gpu, "%.3f" % self.cost_per_hr if self.cost_per_hr else "?", self.elapsed(), self.cost_so_far()))

    # remote exec with cap polling -----------------------------------------
    def run(self, argv, what, on_line=None, poll=None, poll_every=20, check=True, done=None, done_grace=30):
        """done(): optional callable; once it is true the remote work is finished, so the session gets
        done_grace seconds to close by itself and is then killed (treated as success)."""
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
        t_done = None
        ended_by_done = False
        try:
            while p.poll() is None:
                time.sleep(1)
                self.check_cap()
                if done is not None and done():
                    if t_done is None:
                        t_done = time.time()
                    elif time.time() - t_done >= done_grace:
                        self.log("%s: every process reported exit but the ssh session is still open after %ds; "
                                 "closing it" % (what, done_grace))
                        p.kill()
                        p.wait()
                        ended_by_done = True
                        break
                    continue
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
        if ended_by_done:
            return 0, "".join(lines)
        if check and p.returncode != 0:
            tail = "".join(lines[-25:])
            raise RuntimeError("%s failed (exit %s):\n%s" % (what, p.returncode, tail))
        return p.returncode, "".join(lines)

    def ssh(self, cmd, what, **kw):
        return self.run(["ssh"] + ssh_opts(self.port) + ["root@" + self.ip, cmd], what, **kw)

    # phases ----------------------------------------------------------------
    def try_gpu(self, gpu, pubkey, tried):
        """One deployment. Keep ownership from the mutation through verified cleanup."""
        self.check_cap()
        k = self.gpus_per_pod
        quote = float(self.args.gpu_prices.get(gpu, {}).get(self.cloud) or 0)
        budget = self.max_usd - self.spent_prev
        if budget <= 0:
            raise CostCapReached("cost cap exhausted by previous pods")
        reserve = getattr(self.args, "termination_reserve", 0)
        if (self.cloud == "SECURE" or reserve) and (not math.isfinite(quote) or quote <= 0):
            tried.append(f"{k}x {gpu} (no quote)")
            return False
        if quote > 0 and budget * 3600 / (quote * k) < max(reserve, self.args.min_cap_minutes * 60):
            tried.append(f"{k}x {gpu} (cap)")
            return False
        tried.append(f"{k}x {gpu}")
        self.pod_name = self.pod_name or f"{POD_NAME_PREFIX}{self.run_id}-p{self.tag.replace('.', '-')}"
        self.deploy_attempted = True
        self.t_create = time.time()
        self.cost_per_hr = quote * k or None  # estimate until the actual whole-pod rate arrives
        gl = any(engine == "eevee" for _, _, engine in self.segments)
        response = self.api.deploy(gpu, self.args.image, self.args.disk_gb, pubkey, self.pod_name,
                                   self.cloud, gl=gl, gpu_count=k)
        data = response.get("data") or {}
        pod = data.get("podFindAndDeployOnDemand") or {}
        if not pod.get("id"):
            error = RunPod.errors(response)
            if re.search(r"internal server|service unavailable|gateway|timed? ?out", error, re.I):
                raise ApiUnavailable("deployment service unavailable")
            # A lost/malformed reply is ambiguous. Stop and reconcile by name in cleanup.
            if error and not re.search(r"capacity|availability|unavailable|not available|no available|"
                                       r"not enough|insufficient (?:gpu|resource)|no (?:gpu|stock|instances)|could not find any instances|"
                                       r"does not have the resources|no longer .*?(?:instances available|resources)", error, re.I):
                raise ApiUnavailable("deployment rejected")
            if pod or (not error and "podFindAndDeployOnDemand" not in data):
                raise ApiUnavailable("unconfirmed deployment reply")
            self.deploy_attempted = False
            self.t_create = None
            self.cost_per_hr = None
            return False
        self.pod_id = pod["id"]
        self.gpu_id = gpu
        self.gpu = (pod.get("machine") or {}).get("gpuDisplayName") or gpu
        if gpu_blocked(self.gpu):
            raise RuntimeError("RunPod reported a prohibited GPU")
        rate = pod.get("costPerHr") or (self.api.pod(self.pod_id) or {}).get("costPerHr")
        self.cost_per_hr = float(rate or 0)
        if not math.isfinite(self.cost_per_hr) or self.cost_per_hr <= 0:
            raise ValueError("Missing valid whole-pod billing rate")
        # costPerHr already covers the whole pod, including all k GPUs.
        self.deadline = self.t_create + budget * 3600 / self.cost_per_hr - reserve
        self.check_cap()
        self.status("deployed " + self.pod_id)
        return True

    def wait_ssh(self):
        t0 = time.monotonic()
        end = t0 + self.args.boot_timeout
        while True:
            self.check_cap()
            if time.monotonic() >= end:
                raise BootFailed("Pod did not reach RUNNING with working SSH within %ds" % self.args.boot_timeout)
            info = self.api.pod(self.pod_id) or {}
            rt = info.get("runtime") or {}
            for prt in rt.get("ports") or []:
                if prt.get("privatePort") == 22 and prt.get("isIpPublic") and prt.get("ip"):
                    self.ip, self.port = prt["ip"], prt["publicPort"]
            if self.ip and info.get("desiredStatus") == "RUNNING":
                self.check_cap()
                timeout = min(15, end - time.monotonic(), self.deadline - time.time())
                if timeout <= 0:
                    continue
                rc, _ = self.ssh_quick("echo ok", timeout=timeout)
                self.check_cap()
                if rc == 0 and time.monotonic() < end:
                    self.log("SSH ready after %.0fs" % (time.monotonic() - t0))
                    return
            self.status("waiting for pod boot (%s)" % info.get("desiredStatus"))
            self.nap(max(0, min(8, end - time.monotonic())))

    # short ssh calls (no cap polling; each call bounded by a timeout) -------
    def ssh_quick(self, cmd, timeout=45):
        """Return (rc, stdout). rc 255 = ssh/connection failure or timeout."""
        try:
            p = subprocess.run(["ssh"] + ssh_opts(self.port) + ["root@" + self.ip, cmd], stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=timeout,
                               universal_newlines=True)
            return p.returncode, p.stdout
        except subprocess.TimeoutExpired:
            return 255, ""

    def ssh_retry(self, cmd, what, tries=5, timeout=45):
        rc = None
        for i in range(tries):
            self.check_cap()
            rc, out = self.ssh_quick(cmd, timeout)
            if rc == 0:
                return out
            self.log("%s: ssh attempt %d/%d failed (exit %s)" % (what, i + 1, tries, rc))
            self.nap(5)
        raise RuntimeError("%s failed after %d ssh attempts (exit %s)" % (what, tries, rc))

    def nap(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            self.check_cap()
            time.sleep(min(1.0, max(0.0, end - time.time())))

    # install (detached on the pod) ------------------------------------------
    def prepare_remote(self):
        """mkdir the job dir, push job.py, write install.sh and start it detached (idempotent)."""
        v = self.args.blender_version
        gl = any(engine == "eevee" for _, _, engine in self.segments)
        sh_b64 = base64.b64encode(install_script(v, ffmpeg=getattr(self.args, "pod_encode", False),
                                                 gl=gl).encode()).decode()
        job_b64 = base64.b64encode(BPY_SCRIPT.encode()).decode()
        cmd = ("mkdir -p {job}/out && echo {jb} | base64 -d > {job}/job.py && "
               "if [ -f {done} ] || ( [ -f {pid} ] && kill -0 $(cat {pid}) 2>/dev/null ); then echo ALREADY; "
               "else rm -f {fail}; echo {sb} | base64 -d > {sh}; "
               "setsid nohup bash {sh} > {log} 2>&1 < /dev/null & echo $! > {pid}; "
               "echo STARTED; fi").format(job=REMOTE_JOB, jb=job_b64, sb=sh_b64, sh=INSTALL_SH, done=INSTALL_DONE,
                                          pid=INSTALL_PID, fail=INSTALL_FAIL, log=INSTALL_LOG)
        out = self.ssh_retry(cmd, "start install")
        self.t_install = time.time()
        self.log("Blender %s install running detached on the pod (%s); job dir ready"
                 % (v, "already running" if "ALREADY" in out else "started"))

    def check_install(self, flags):
        """Called from transfer polls: fail fast if the detached install failed or overran."""
        if INSTALL_FAIL in flags:
            raise InstallFailed("Blender install failed on the pod (see %s)" % INSTALL_LOG)
        if (INSTALL_DONE not in flags and self.t_install
                and time.time() - self.t_install > self.args.install_timeout):
            raise InstallFailed("Blender install exceeded --install-timeout %ds" % self.args.install_timeout)

    def wait_install(self):
        v = self.args.blender_version
        cmd = ("if [ -f {d} ]; then echo STATE=done; cat {d}; elif [ -f {f} ]; then echo STATE=fail; cat {f}; "
               "else echo STATE=running; fi; echo ---; tail -n 3 {log} 2>/dev/null; true").format(
                   d=INSTALL_DONE, f=INSTALL_FAIL, log=INSTALL_LOG)
        fails, last_log = 0, 0.0
        while True:
            self.check_cap()
            rc, out = self.ssh_quick(cmd, timeout=40)
            if rc != 0:
                fails += 1
                if fails >= 5:
                    raise InstallFailed("install poll: %d consecutive ssh failures" % fails)
                self.log("install poll: ssh failed (%d/5), retrying" % fails)
            else:
                fails = 0
                head, _, tail = out.partition("---\n")
                lines = head.strip().splitlines()
                state = lines[0].split("=", 1)[1] if lines and lines[0].startswith("STATE=") else "running"
                detail = " ".join(lines[1:]).strip()
                if state == "done":
                    if v not in detail:
                        raise InstallFailed("Installed Blender version (%s) does not match %s" % (detail, v))
                    self.log("Blender ready on the pod: %s (install %.0fs)" % (detail, time.time() - self.t_install))
                    return
                if state == "fail":
                    raise InstallFailed("install failed on the pod: %s | %s" % (detail, " / ".join(
                        l.strip() for l in tail.strip().splitlines())))
                if time.time() - last_log >= 60:
                    last = (tail.strip().splitlines() or ["(no output yet)"])[-1]
                    self.log("  install> %s" % last.strip()[:200])
                    last_log = time.time()
            if time.time() - self.t_install > self.args.install_timeout:
                raise InstallFailed("Blender install exceeded --install-timeout %ds" % self.args.install_timeout)
            self.nap(15)

    # scene transfer -----------------------------------------------------------
    def remote_poll(self):
        """(size of remote scene.blend or None if ssh failed, set of marker paths that exist)."""
        marks = (INSTALL_DONE, INSTALL_FAIL, REMOTE_JOB + "/dl.done", REMOTE_JOB + "/dl.fail")
        cmd = ("stat -c %%s %s/scene.blend 2>/dev/null || echo 0; for f in %s; do [ -f $f ] && echo $f; done; true"
               % (REMOTE_JOB, " ".join(marks)))
        rc, out = self.ssh_quick(cmd, timeout=30)
        if rc != 0:
            return None, set()
        lines = out.split()
        try:
            size = int(lines[0])
        except (IndexError, ValueError):
            return None, set()
        return size, set(lines[1:])

    def progress(self, st, got, total, what):
        """Progress guard: abort only when the remote size has not grown for --stall-seconds."""
        now = time.time()
        if got is None:          # poll failed: neither growth nor stall
            return
        if got != st["size"]:     # any change counts (a retry may truncate and restart the file)
            st["size"], st["grew"] = got, now
        elif now - st["grew"] >= self.args.stall_seconds:
            raise UploadStalled("%s made no progress for %.0fs (at %.1f of %.1f MB)"
                                % (what, now - st["grew"], got / 1e6, total / 1e6))
        if now - st["logged"] >= 60:
            rate = (got - st["log_size"]) / max(1.0, now - st["logged"]) / 1024
            self.log("%s %.1f / %.1f MB (%.0f KB/s)" % (what, got / 1e6, total / 1e6, rate))
            st["logged"], st["log_size"] = now, got

    @staticmethod
    def new_progress():
        now = time.time()
        return {"size": -1, "grew": now, "logged": now, "log_size": 0}

    def verify_remote(self):
        out = self.ssh_retry("cd %s && stat -c %%s scene.blend && sha256sum scene.blend | cut -d' ' -f1" % REMOTE_JOB,
                             "verify scene", tries=3, timeout=180)
        parts = out.split()
        size, sha = (int(parts[0]), parts[1]) if len(parts) >= 2 else (-1, "")
        if size != self.args.blend_size or sha != self.args.blend_sha256:
            return "size %s vs %s, sha256 %s vs %s" % (size, self.args.blend_size, sha[:12] or "?",
                                                       self.args.blend_sha256[:12])
        return None

    def fetch_scene(self):
        if self.args.blend_url_resolved:
            try:
                self.download_on_pod()
                return
            except (CostCapReached, Stopped, InstallFailed):
                raise
            except Exception as e:
                self.log("Pod-side download failed (%s); falling back to the Mac upload" % e)
                self.ssh_retry("cd %s; [ -f dl.pid ] && kill -- -$(cat dl.pid) 2>/dev/null; "
                               "rm -f scene.blend dl.done dl.fail dl.pid dl.sh dl.log; true" % REMOTE_JOB,
                               "clean failed download")
        self.upload()

    def download_on_pod(self):
        url, label = self.args.blend_url_resolved
        total = self.args.blend_size
        self.log("Pod downloads the scene from %s (%.1f MB expected)" % (label, total / 1e6))
        script = ("cd %s && rm -f scene.blend && curl -fL -sS --retry 5 --connect-timeout 20 -o scene.blend %s "
                  "&& touch dl.done || touch dl.fail\n" % (REMOTE_JOB, shlex.quote(url)))
        b64 = base64.b64encode(script.encode()).decode()
        cmd = ("mkdir -p {j} && cd {j} && if [ -f dl.pid ] && kill -0 $(cat dl.pid) 2>/dev/null; then echo RUNNING; "
               "else rm -f dl.done dl.fail; echo {b} | base64 -d > dl.sh; "
               "setsid nohup bash dl.sh > dl.log 2>&1 < /dev/null & echo $! > dl.pid; echo STARTED; fi"
               ).format(j=REMOTE_JOB, b=b64)
        self.ssh_retry(cmd, "start pod download")          # command contains the URL: never logged
        t0, st = time.time(), self.new_progress()
        while True:
            self.nap(15)
            size, flags = self.remote_poll()
            if size is not None:
                self.check_install(flags)
                if REMOTE_JOB + "/dl.fail" in flags:
                    raise RuntimeError("curl failed on the pod")
                if REMOTE_JOB + "/dl.done" in flags:
                    break
            self.progress(st, size, total, "pod download")
        bad = self.verify_remote()
        if bad:
            raise RuntimeError("downloaded scene does not match the local .blend (%s)" % bad)
        self.log("Pod download verified (size + sha256) in %.0fs" % (time.time() - t0))

    def wait_remote_rsync(self, limit=60):
        t0 = time.time()
        while True:
            rc, _ = self.ssh_quick("command -v rsync >/dev/null", timeout=30)
            if rc == 0:
                return True
            if time.time() - t0 >= limit:
                return False
            self.nap(5)

    def upload(self):
        total = self.args.blend_size
        self.log("Uploading %s (%.1f MB) from the Mac" % (os.path.basename(self.args.blend), total / 1e6))
        use_rsync = self.wait_remote_rsync(60)
        if not use_rsync:
            self.log("rsync not available on the pod within 60s; falling back to scp (not resumable)")
        t0 = time.time()
        st = self.new_progress()

        def watch():
            got, flags = self.remote_poll()
            if got is not None:
                self.check_install(flags)
            self.progress(st, got, total, "upload")

        for clean_pass in range(2):
            attempts = 6 if use_rsync else 2
            attempt = 0
            while attempt < attempts:
                attempt += 1
                if not use_rsync and attempt > 1 and self.wait_remote_rsync(5):
                    use_rsync, attempts = True, 6
                    self.log("rsync now available on the pod; switching to resumable rsync")
                if use_rsync:   # resumable: --inplace keeps the size visible to the progress guard
                    append = [rsync_append_flag()] if clean_pass == 0 else []   # clean re-send: plain delta
                    argv = ["rsync", "--partial", "--inplace"] + append + ["--timeout=60",
                            "-e", ssh_e(self.port), self.args.blend, "root@%s:%s/scene.blend" % (self.ip, REMOTE_JOB)]
                else:
                    argv = (["scp"] + ssh_opts(self.port)[:2] + ["-P", str(self.port)] + ssh_opts(self.port)[4:]
                            + [self.args.blend, "root@%s:%s/scene.blend" % (self.ip, REMOTE_JOB)])
                rc, _ = self.run(argv, "upload", poll=watch, poll_every=30, check=False)
                if rc == 0:
                    break
                if attempt == attempts:
                    raise RuntimeError("upload failed after %d attempts (exit %s)" % (attempts, rc))
                self.log("upload attempt %d/%d failed (exit %s); %s" % (
                    attempt, attempts, rc, "resuming on the same pod" if use_rsync else "retrying"))
                self.nap(10)
            bad = self.verify_remote()
            if not bad:
                break
            if clean_pass == 1:
                raise RuntimeError("uploaded scene failed verification twice (%s)" % bad)
            self.log("uploaded scene failed verification (%s); deleting and re-sending clean" % bad)
            self.ssh_retry("rm -f %s/scene.blend" % REMOTE_JOB, "remove bad scene")
            st = self.new_progress()
        el = max(1.0, time.time() - t0)
        self.log("Upload verified (size + sha256): %.0fs (%.0f KB/s average)" % (el, total / 1024 / el))

    # frame pull -----------------------------------------------------------------
    def expected_frames(self):
        return [f for a, b, _ in self.segments for f in range(a, b + 1)]

    def local_frames(self):
        """(set of this pod's frame numbers present locally and non-empty, their total bytes)."""
        want = set(self.expected_frames())
        have, size = set(), 0
        try:
            names = os.listdir(self.args.out)
        except OSError:
            return have, 0
        for nm in names:
            m = re.match(r"^frame_(\d+)\.(png|exr|jpg)$", nm, re.I)
            if not m or int(m.group(1)) not in want:
                continue
            try:
                s = os.path.getsize(os.path.join(self.args.out, nm))
            except OSError:
                continue
            if s > 0:
                have.add(int(m.group(1)))
                size += s
        return have, size

    def _rsync_argv(self, digits):
        inc = ["--include=*%d.%s" % (d, ext) for d in digits for ext in ("png", "exr", "jpg")]
        return (["rsync", "-a", "--timeout=60"] + inc + ["--exclude=*", "-e", ssh_e(self.port),
                "root@%s:%s/out/" % (self.ip, REMOTE_JOB), self.args.out.rstrip("/") + "/"])

    def pull(self, final=False, cap=False, limit=None, progress=False):
        """Pull frames with --pull-streams parallel rsyncs (frames split by last digit; one stream was ~0.4 MB/s
        on the 2 Dec ED hill-fridge pod, which kept a finished pod billed ~18 min). cap=True checks the cost
        cap every second; limit kills the streams after that many seconds. True if every stream exited 0."""
        if self.ip is None or self.port is None:
            return False
        n = max(1, min(10, getattr(self.args, "pull_streams", 4) or 1))
        groups = [[d for d in range(10) if d % n == i] for i in range(n)]
        procs = [subprocess.Popen(self._rsync_argv(g), stdout=subprocess.DEVNULL,
                                  stderr=None if final else subprocess.DEVNULL) for g in groups]
        self._pull_procs = procs
        t0 = last = time.time()
        _, b0 = self.local_frames() if progress else (None, 0)
        try:
            while any(p.poll() is None for p in procs):
                time.sleep(1)
                if cap:
                    self.check_cap()
                if limit is not None and time.time() - t0 > limit:
                    self.log("pull exceeded %ds; stopping it" % limit)
                    for p in procs:
                        p.kill()
                    for p in procs:
                        p.wait()
                    return False
                if progress and time.time() - last >= 60:
                    have, b = self.local_frames()
                    self.status("pulling: %d of %d frames local, %.1f MB at %.2f MB/s"
                                % (len(have), len(self.expected_frames()), b / 1e6,
                                   (b - b0) / 1e6 / max(1.0, time.time() - t0)))
                    last = time.time()
        except BaseException:
            for p in procs:
                if p.poll() is None:
                    p.kill()
            raise
        return all(p.returncode == 0 for p in procs)

    def _bg_pull(self):
        try:
            self.pull(limit=900)
        except Exception:
            pass

    def _join_bg_pull(self, cap=True, limit=None):
        t0 = time.time()
        while self._pull_t is not None and self._pull_t.is_alive():
            self._pull_t.join(1)
            if cap:
                self.check_cap()
            if limit is not None and time.time() - t0 > limit:
                self._kill_pulls()
                self._pull_t.join(5)
                break

    def _kill_pulls(self):
        for p in list(self._pull_procs):
            if p.poll() is None:
                p.kill()

    def final_pull(self):
        """Pull until every frame of this pod is on the Mac (all streams rc 0 and every expected frame present
        and non-empty), under the cost cap. The caller terminates this pod right after; siblings never wait."""
        self._join_bg_pull()
        want = len(self.expected_frames())
        have = set()
        for attempt in range(3):
            t0 = time.time()
            _, b0 = self.local_frames()
            ok = self.pull(final=True, cap=True, progress=True)
            have, b1 = self.local_frames()
            el = max(1.0, time.time() - t0)
            self.log("final pull %d: rsync %s, %d of %d frames local, +%.1f MB in %.0fs (%.2f MB/s, %d streams)"
                     % (attempt + 1, "ok" if ok else "FAILED", len(have), want, (b1 - b0) / 1e6, el,
                        (b1 - b0) / 1e6 / el, max(1, min(10, getattr(self.args, "pull_streams", 4) or 1))))
            if ok and len(have) == want:
                self.log("All %d frames verified locally; terminating this pod now." % want)
                return
            self.check_cap()
        raise RuntimeError("final pull incomplete: %d of %d frames local" % (len(have), want))

    def render(self):
        """One Blender process per GPU on this pod, each pinned with CUDA_VISIBLE_DEVICES=i, sharing the
        uploaded scene; the pod's segments are split across them with the weighted split_plan."""
        a = self.args
        cmd, subs = render_command(self.segments, self.gpus_per_pod, a)
        for i, sp in enumerate(subs):
            self.log("Rendering on GPU %d: %s" % (i, ",".join("%d-%d:%s" % seg for seg in sp)))
        exits = {}
        archived_logs = set()

        def on_line(line):
            s = line.rstrip()
            m0 = re.match(r"^\[g(\d+)\] (.*)$", s)
            g, body = (m0.group(1), m0.group(2)) if m0 else ("?", s)
            if body.startswith("RUNNER"):
                archive = re.fullmatch(r"RUNNER archived (gpu-\d+-(?:preflight|frames)\.vulkan-fail\.log)", body)
                if archive:
                    archived_logs.add(archive.group(1))
                me = re.match(r"RUNNER EXIT (\d+)", body)
                if me:
                    exits[g] = int(me.group(1))
                mf = re.match(r"RUNNER FPS (\d+) ([\d.]+)", body)
                if mf and self.fps is None:
                    self.fps = fps_rational(int(mf.group(1)), float(mf.group(2)))
                self.log("  pod> " + s)
                m = re.search(r"FRAME (\d+) (\w+) .* ([\d.]+)s", body)
                if m:
                    self.frame_times.append((int(m.group(1)), m.group(2), float(m.group(3))))
            elif "Error" in body or "error:" in body.lower():
                self.log("  pod> " + s)
        state = {"t": 0.0}

        def poll():
            # Progressive pull on a background thread: a slow rsync must never block cap checks, status lines
            # or noticing that the render finished (it blocked ~3 min + the final pull on 2 Dec).
            if self._pull_t is None or not self._pull_t.is_alive():
                self._pull_t = threading.Thread(target=self._bg_monitor if a.pod_encode else self._bg_pull)
                self._pull_t.daemon = True
                self._pull_t.start()
            if len(subs) > 1 and time.time() - state["t"] >= 300:     # are all K GPUs actually busy?
                rc, out = self.ssh_quick("nvidia-smi --query-gpu=index,utilization.gpu,memory.used "
                                         "--format=csv,noheader", timeout=20)
                if rc == 0:
                    self.log("  gpu util: " + " | ".join(l.strip() for l in out.strip().splitlines()))
                state["t"] = time.time()
        try:
            self.ssh(cmd, "render", on_line=on_line, poll=poll, poll_every=60 if a.pod_encode else a.pull_every,
                     done=lambda: len(exits) >= len(subs))
        finally:
            if archived_logs:
                self.check_cap()
                dest = os.path.join(a.out, "%s-p%s-logs" % (self.run_id, self.tag))
                os.makedirs(dest, exist_ok=True)
                self.run(["rsync", "-a", "--timeout=30", "-e", ssh_e(self.port),
                          "--include=*.vulkan-fail.log", "--exclude=*", "root@%s:%s/" % (self.ip, REMOTE_JOB),
                          dest + "/"], "save Vulkan failure logs")
        self.status("render finished (%d of %d GPU processes exited)" % (len(exits), len(subs)))
        bad = {g: rc for g, rc in exits.items() if rc != 0}
        if bad or len(exits) != len(subs):
            self._join_bg_pull(limit=60)
            if not a.pod_encode:
                self.pull(cap=True, limit=120)      # salvage what rendered, bounded
            raise RuntimeError("render process(es) failed: %s (exits seen %d of %d)" % (bad, len(exits), len(subs)))
        if a.pod_encode:
            self.encode_and_pull()
        else:
            self.final_pull()

    # --pod-encode ------------------------------------------------------------------
    def frame_span(self):
        first = min(a for a, _, _ in self.segments)
        last = max(b for _, b, _ in self.segments)
        if sum(b - a + 1 for a, b, _ in self.segments) != last - first + 1:
            raise RuntimeError("--pod-encode needs a contiguous frame range per pod, got %s" % self.segments)
        return first, last

    def _bg_monitor(self):
        """Every 60th frame (frame % 60 == 0) -> 270x480 JPEG on the pod, then pull only those to out/monitor/."""
        try:
            sh = ("cd %s && mkdir -p monitor && now=$(date +%%s); for f in out/frame_*.png; do "
                  "[ -e \"$f\" ] || continue; b=$(basename \"$f\" .png); n=$((10#${b#frame_})); "
                  "[ $((n %% 60)) -eq 0 ] || continue; [ -s monitor/$b.jpg ] && continue; "
                  "[ $((now - $(stat -c %%Y \"$f\"))) -gt 5 ] || continue; "
                  "ffmpeg -nostdin -loglevel error -y -i \"$f\" -vf scale=270:480 -q:v 4 monitor/$b.jpg; done; true"
                  % REMOTE_JOB)
            rc, _ = self.ssh_quick(sh, timeout=180)
            if rc != 0:
                return
            mon = os.path.join(self.args.out, "monitor")
            os.makedirs(mon, exist_ok=True)
            p = subprocess.Popen(["rsync", "-a", "--timeout=60", "--include=*.jpg", "--exclude=*", "-e",
                                  ssh_e(self.port), "root@%s:%s/monitor/" % (self.ip, REMOTE_JOB), mon + "/"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self._pull_procs = [p]
            p.wait(timeout=300)
        except Exception:
            self._kill_pulls()

    def encode_and_pull(self):
        """Encode this pod's range on the pod (detached), verify the frame count with ffprobe, then pull only the
        mp4 and check its sha256. The Mac link (~4.8 Mbps, 540 ms RTT on 2 Dec) cannot take full-res PNGs."""
        self._join_bg_pull(limit=60)
        first, last = self.frame_span()
        n = last - first + 1
        fps = self.args.fps or self.fps
        if not fps:
            raise RuntimeError("frame rate unknown (job.py did not report RUNNER FPS); pass --fps")
        name = "seg_%d-%d.mp4" % (first, last)
        script = encode_script(first, last, fps, name)
        b64 = base64.b64encode(script.encode()).decode()
        self.ssh_retry("cd {j} && rm -f enc.done enc.fail && echo {b} | base64 -d > enc.sh && "
                       "(setsid nohup bash enc.sh > enc.log 2>&1 < /dev/null &) && echo STARTED"
                       .format(j=REMOTE_JOB, b=b64), "start encode")
        self.status("encoding %s on the pod (%d frames, %s fps, x264 crf 14 slow)" % (name, n, fps))
        t0, last_log = time.time(), time.time()
        while True:
            self.nap(15)
            rc, out = self.ssh_quick("cd %s && cat enc.done 2>/dev/null; cat enc.fail 2>/dev/null | sed 's/^/FAIL /';"
                                     " tail -1 enc.log 2>/dev/null | sed 's/^/LOG /'; true" % REMOTE_JOB, timeout=45)
            if rc != 0:
                continue
            lines = out.strip().splitlines()
            ok = [l for l in lines if l.startswith("ENCODE OK")]
            bad = [l for l in lines if l.startswith("FAIL ")]
            if bad:
                raise RuntimeError("pod encode failed: %s" % bad[0][5:][:300])
            if ok:
                parts = ok[0].split()              # ENCODE OK <count> <sha256> <bytes>
                cnt, sha, size = int(parts[2]), parts[3], int(parts[4])
                break
            if time.time() - last_log >= 60:
                self.status("encoding %s (%.0fs)" % (name, time.time() - t0))
                last_log = time.time()
        if cnt != n:
            raise RuntimeError("pod encode frame count %d != %d" % (cnt, n))
        self.log("Encoded %s on the pod: %d frames verified by ffprobe, %.1f MB, %.0fs" % (name, cnt, size / 1e6,
                                                                                        time.time() - t0))
        local = os.path.join(self.args.out, name)
        for attempt in range(6):
            t1 = time.time()
            p = subprocess.Popen(["rsync", "--partial", "--inplace", "--timeout=60", "-e", ssh_e(self.port),
                                  "root@%s:%s/%s" % (self.ip, REMOTE_JOB, name),
                                  "root@%s:%s/%s.sha256" % (self.ip, REMOTE_JOB, name),
                                  self.args.out.rstrip("/") + "/"], stdout=subprocess.DEVNULL)
            self._pull_procs = [p]
            last_log = time.time()
            try:
                while p.poll() is None:
                    time.sleep(1)
                    self.check_cap()
                    if time.time() - last_log >= 60:
                        got = os.path.getsize(local) if os.path.exists(local) else 0
                        self.status("pulling %s: %.1f of %.1f MB (%.2f MB/s)" % (
                            name, got / 1e6, size / 1e6, got / 1e6 / max(1.0, time.time() - t1)))
                        last_log = time.time()
            except BaseException:
                p.kill()
                raise
            if p.returncode == 0 and os.path.exists(local) and os.path.getsize(local) == size \
                    and sha256_file(local) == sha:
                self.seg_file = name
                self.log("Pulled %s (%.1f MB, sha256 %s... verified) in %.0fs; terminating this pod now."
                         % (name, size / 1e6, sha[:12], time.time() - t1))
                return
            self.log("mp4 pull attempt %d: rsync exit %s, local %s bytes of %d" % (
                attempt + 1, p.returncode, os.path.getsize(local) if os.path.exists(local) else 0, size))
            if os.path.exists(local) and os.path.getsize(local) >= size:
                os.remove(local)                    # complete but wrong hash: fetch clean
            self.nap(5)
        raise RuntimeError("could not pull %s with a matching sha256" % name)

    def cleanup(self):
        """Terminate our pod and verify the account has no pods left."""
        self._kill_pulls()
        if self.pod_id is None and not self.deploy_attempted:
            return True
        if self.pod_id is None:
            # Creation may have succeeded without us seeing the id; match this pod's unique run/index name.
            try:
                for p in self.api.pods():
                    if self.pod_name and (p.get("name") or "") == self.pod_name:
                        self.pod_id = p["id"]
                        try:
                            rate = float(p.get("costPerHr") or 0)
                            if math.isfinite(rate) and rate > 0:
                                self.cost_per_hr = rate
                        except (TypeError, ValueError):
                            pass  # Keep the quoted estimate and terminate even with a malformed rate.
            except Exception as e:
                log("WARNING: could not list pods during cleanup (%s)" % type(e).__name__)
                return False
            if self.pod_id is None:
                self.t_create = self.cost_per_hr = None
                return True
        for attempt in range(10):
            try:
                d = self.api.terminate(self.pod_id)
                if d.get("errors"):
                    self.log("terminate attempt %d rejected" % (attempt + 1))
                left = [p for p in self.api.pods() if p["id"] == self.pod_id]
                if not left:
                    self.t_end = time.time()     # SUMMARY pod_time/cost = actual pod lifetime, not run wall time
                    self.log("Pod %s terminated after %.0fs (cost~$%.3f)." % (self.pod_id, self.elapsed(),
                                                                            self.cost_so_far()))
                    return True
            except Exception as e:
                self.log("terminate attempt %d failed: %s" % (attempt + 1, type(e).__name__))
            time.sleep(5)
        self.log("!!! COULD NOT CONFIRM TERMINATION of pod %s. Terminate it in the RunPod console NOW." % self.pod_id)
        return False


# ---------------------------------------------------------------- bpy script run on the pod
BPY_SCRIPT = r"""
import bpy, sys, time, os
argv = sys.argv[sys.argv.index("--") + 1:]
opt = dict(zip(argv[0::2], argv[1::2]))
out = opt["--out"]
samples, ev_samples, keep = int(opt["--samples"]), int(opt["--eevee-samples"]), opt["--keep-format"] == "1"
plan = []
for part in opt["--plan"].split(","):
    rng, eng = part.split(":")
    a, b = rng.split("-")
    plan.append((int(a), int(b), eng))
sc = bpy.context.scene
preflight = opt.get("--stage") == "preflight"
if preflight:
    sc.render.resolution_percentage = 10
print("RUNNER FPS %d %r" % (sc.render.fps, sc.render.fps_base), flush=True)
engines = set(e for _, _, e in plan)
if "cycles" in engines:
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
    print("RUNNER cycles backend=%s devices=%s" % (backend, [d.name for d in prefs.devices if d.use]), flush=True)
if "eevee" in engines:
    try:
        import gpu
        # Blender 5.x does not create a GPU context in -b mode until asked; gpu.init() makes one
        # (EGL on a headless Linux pod). Without it gpu.platform.* raises SystemError (1 Dec 2026 failure).
        if hasattr(gpu, "init"):
            gpu.init()
        ren, ven, be = gpu.platform.renderer_get(), gpu.platform.vendor_get(), gpu.platform.backend_type_get()
    except Exception as e:
        print("RUNNER FATAL no GPU context for EEVEE (%s: %s)" % (type(e).__name__, str(e)[:200]), flush=True)
        sys.exit(4)
    print("RUNNER eevee gpu backend=%s vendor=%s renderer=%s" % (be, ven, ren), flush=True)
    if any(k in (ren or "").lower() for k in ("llvmpipe", "softpipe", "swrast", "software")):
        print("RUNNER FATAL EEVEE got a software renderer; refusing", flush=True)
        sys.exit(5)
if not keep:
    sc.render.image_settings.file_format = "PNG"
sc.render.use_overwrite = True
sc.render.filepath = os.path.join(out, "frame_####")
state = {"t": None, "t0": time.time(), "eng": None}
def pre(scene, *a):
    state["t"] = time.time()
def post(scene, *a):
    dt = time.time() - (state["t"] or state["t0"])
    if not preflight:
        print("RUNNER FRAME %d %s done in %.2fs" % (scene.frame_current, state["eng"], dt), flush=True)
bpy.app.handlers.render_pre.append(pre)
bpy.app.handlers.render_write.append(post)
n = 0
for start, end, eng in plan:
    state["eng"] = eng
    if eng == "cycles":
        sc.render.engine = "CYCLES"
        sc.cycles.device = "GPU"
        if samples > 0:
            sc.cycles.samples = samples
        info = "samples=%d denoise=%s" % (sc.cycles.samples, getattr(sc.cycles, "use_denoising", None))
    else:
        ids = [i.identifier for i in sc.render.bl_rna.properties["engine"].enum_items]
        sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in ids else "BLENDER_EEVEE_NEXT"
        if ev_samples > 0:
            sc.eevee.taa_render_samples = ev_samples
        info = "taa=%d raytracing=%s" % (sc.eevee.taa_render_samples, sc.eevee.use_raytracing)
    sc.frame_start, sc.frame_end = start, end
    print("RUNNER segment %d-%d %s res=%dx%d@%d%% %s" % (start, end, eng, sc.render.resolution_x,
          sc.render.resolution_y, sc.render.resolution_percentage, info), flush=True)
    bpy.ops.render.render(animation=True)
    n += end - start + 1
print("RUNNER DONE %d frames in %.1fs" % (n, time.time() - state["t0"]), flush=True)
"""


def fps_rational(fps, base):
    """Exact frame rate as ffmpeg's num/den: 24/1, 30000/1001 (fps 30, base 1.001), 25/1."""
    from fractions import Fraction
    fr = (Fraction(fps) / Fraction(base).limit_denominator(10000)).limit_denominator(1001)
    return "%d/%d" % (fr.numerator, fr.denominator)


def encode_script(first, last, fps, name):
    """Bash for the pod: all frames present, x264 encode, ffprobe frame count, sha256 -> enc.done / enc.fail."""
    n = last - first + 1
    return r"""#!/bin/bash
set -u
cd {job}/out || {{ echo "no out dir" > ../enc.fail; exit 1; }}
fail() {{ echo "$*"; echo "$*" > {job}/enc.fail; exit 1; }}
miss=0
for i in $(seq {first} {last}); do [ -s "$(printf 'frame_%04d.png' $i)" ] || miss=$((miss+1)); done
[ "$miss" -eq 0 ] || fail "missing $miss of {n} frames on the pod"
nice -n 5 ffmpeg -nostdin -hide_banner -loglevel error -y -framerate {fps} -start_number {first}   -i frame_%04d.png -frames:v {n} -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -g 30 -an   -movflags +faststart {job}/{name} || fail "ffmpeg exit $?"
c=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 {job}/{name})
[ "$c" = "{n}" ] || fail "ffprobe counted $c frames, expected {n}"
sha=$(sha256sum {job}/{name} | cut -d' ' -f1)
echo "$sha" > {job}/{name}.sha256
echo "ENCODE OK $c $sha $(stat -c %s {job}/{name})" > {job}/enc.done
""".format(job=REMOTE_JOB, first=first, last=last, n=n, fps=fps, name=name)


def write_segments(out):
    """segments.txt (ffmpeg concat list, by first frame) + concat.sh in --out; returns (list, command)."""
    segs = []
    for nm in os.listdir(out):
        m = re.match(r"^seg_(\d+)-(\d+)\.mp4$", nm)
        if m:
            segs.append((int(m.group(1)), int(m.group(2)), nm))
    segs.sort()
    with open(os.path.join(out, "segments.txt"), "w") as f:
        for _, _, nm in segs:
            f.write("file '%s'\n" % nm)
    cmd = "cd %s && ffmpeg -f concat -safe 0 -i segments.txt -c copy -movflags +faststart final_silent.mp4" \
        % shlex.quote(os.path.abspath(out))
    with open(os.path.join(out, "concat.sh"), "w") as f:
        f.write("#!/bin/bash\nset -e\n" + cmd + "\n")
    return segs, cmd


def load_ranges(path):
    with open(path) as fh:
        d = json.load(fh)
    rs = d["ranges"] if isinstance(d, dict) else d
    out = sorted((int(r["start"]), int(r["end"])) for r in rs)
    for (a0, b0), (a1, b1) in zip(out, out[1:]):
        if a1 <= b0:
            sys.exit("overlapping cycles ranges %d-%d / %d-%d" % (a0, b0, a1, b1))
    return out


def segments_for(start, end, default, cycles_ranges):
    """Split start..end into (s, e, engine) runs; frames inside cycles_ranges use Cycles."""
    segs, f = [], start
    for a, b in cycles_ranges:
        a, b = max(a, start), min(b, end)
        if a > b:
            continue
        if f < a:
            segs.append((f, a - 1, default))
        segs.append((a, b, "cycles"))
        f = b + 1
    if f <= end:
        segs.append((f, end, default))
    return segs


def split_plan(segs, pods, weight, speeds=None):
    """Contiguous non-empty chunks, proportional to throughput and weighted by engine cost."""
    frames_left = sum(b - a + 1 for a, b, _ in segs)
    speeds = list(speeds or [1.0] * pods)[:frames_left]
    if not speeds:
        return []
    total = sum((b - a + 1) * (weight if e == "cycles" else 1.0) for a, b, e in segs)
    unit = total / sum(speeds)
    plans = [[]]
    target = speeds[0] * unit
    done = 0.0
    for a, b, engine in segs:
        cost = weight if engine == "cycles" else 1.0
        first = a
        for frame in range(a, b + 1):
            done += cost
            frames_left -= 1
            groups_left = len(speeds) - len(plans)
            cut = groups_left > 0 and (done >= target - cost / 2 or frames_left == groups_left)
            if cut or frame == b:
                plans[-1].append((first, frame, engine))
                first = frame + 1
            if cut:
                target += speeds[len(plans)] * unit
                plans.append([])
    return plans


def mac_blender_version():
    try:
        out = subprocess.check_output([MAC_BLENDER, "--version"], stderr=subprocess.DEVNULL, timeout=60).decode()
        m = re.search(r"Blender (\d+\.\d+\.\d+)", out)
        if m:
            return m.group(1)
    except Exception:
        pass
    return None


def plan_weight(args):
    return args.cycles_weight if args.engine == "eevee" else 1.0


def gpu_subplans(segments, k, args):
    """Split one pod's segments across its k GPUs (weighted like the pod split)."""
    if k <= 1:
        return [list(segments)]
    return split_plan(list(segments), k, plan_weight(args))


EEVEE_STAGES = r"""
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json   # NVIDIA EGL only, never Mesa
backend=()
run_stage() {
    local stage=$1 plan=$2 out=$3
    shift 3
    local stem="gpu-$CUDA_VISIBLE_DEVICES-$stage"
    while true; do
        echo "RUNNER $stage backend=${backend[1]:-auto}"
        /opt/blender/blender "${backend[@]}" -b scene.blend --python-exit-code 2 --python job.py -- \
            --stage "$stage" --plan "$plan" --out "$out" "$@" 2>&1 | tee "$stem.log"
        local rc=${PIPESTATUS[0]}
        if (( rc == 0 || ${#backend[@]} )) || ! grep -q Vulkan "$stem.log"; then return "$rc"; fi
        mv "$stem.log" "$stem.vulkan-fail.log" || return 1
        echo "RUNNER archived $stem.vulkan-fail.log"
        backend=(--gpu-backend opengl)
    done
}
"""


def render_command(segments, k, args):
    """Remote shell command running one Blender per GPU, each pinned via CUDA_VISIBLE_DEVICES and prefixed
    [gI]; each prints 'RUNNER EXIT <rc>'. Returns (cmd, subplans)."""
    subs = gpu_subplans(segments, k, args)
    procs = []
    for i, sp in enumerate(subs):
        plan = ",".join("%d-%d:%s" % seg for seg in sp)
        options = "--samples %d --eevee-samples %d --keep-format %d" % (
            args.samples or 0, args.eevee_samples or 0, int(args.keep_format))
        first = next((a for a, _, engine in sp if engine == "eevee"), None)
        if first is None:
            worker = f"/opt/blender/blender -b scene.blend --python job.py -- --plan {plan} --out {REMOTE_JOB}/out {options}"
        else:
            smoke = f"preflight-gpu-{i}"
            worker = "bash -c " + shlex.quote(EEVEE_STAGES + f"""
mkdir -p {smoke} &&
run_stage preflight {first}-{first}:eevee {smoke} {options} &&
run_stage frames {plan} {REMOTE_JOB}/out {options}
""")
        procs.append(f'( CUDA_VISIBLE_DEVICES={i} {worker} 2>&1; echo "RUNNER EXIT $?" ) | sed -u \'s/^/[g{i}] /\' &')
    return "cd %s || exit 1; %s wait" % (REMOTE_JOB, " ".join(procs)), subs


def estimate_minutes(segments, k, factor, args):
    """Render minutes for one pod (slowest of its k GPUs), from --est-*-spf (4090 s/frame) x speed factor."""
    if args.est_eevee_spf is None and args.est_cycles_spf is None:
        return None
    worst = 0.0
    for sp in gpu_subplans(segments, k, args):
        t = sum((b - a + 1) * ((args.est_cycles_spf or 0) if e == "cycles" else (args.est_eevee_spf or 0))
                for a, b, e in sp)
        worst = max(worst, t)
    return worst * factor / 60.0


ALL_JOBS = []
ALL_JOBS_LOCK = threading.Lock()


def retire_pod(job):
    """Confirm termination and carry its spend into the next attempt."""
    if not job.cleanup():
        return False
    job.spent_prev = job.cost_so_far()       # earlier pods of this range count against this range's cap share
    job.pod_id, job.cost_per_hr, job.t_create, job.t_end = None, None, None, None
    job.deadline, job.ip, job.port, job.deploy_attempted = None, None, None, False
    job.t_install, job.gpu_id = None, None
    return True


def replace_pod(job, why):
    job.log("%s; terminating pod %s and requesting a replacement for the same frames" % (why, job.pod_id))
    if not retire_pod(job):
        raise RuntimeError("could not terminate pod %s" % job.pod_name)


def prepare_capacity(api, args):
    # Initialise once, before any parallel group can deploy. A failed query leaves it pending.
    with ALL_JOBS_LOCK:
        if hasattr(args, "gpu_ids"):
            return
        existing = api.pods()
        if existing:
            if not args.allow_existing:
                raise RuntimeError("Refusing to start: account already has pods")
            log("WARNING: %d existing pod(s); this run terminates only its own pods." % len(existing))
        types = api.gpu_types()
        ids = resolve_gpu_order(types, args.wanted)
        if not ids:
            raise ValueError("No matching GPU types")
        args.gpu_prices = catalog_prices(types)
        args.gpu_ids = ids
        log("GPU order: %s" % ", ".join(ids))


def acquire_capacity(parent, fallback=False, boot=None):
    """Search one group. Transfer ownership of any acquired singles to the caller."""
    args = parent.args
    k = parent.gpus_per_pod
    count = min(k, sum(b - a + 1 for a, b, _ in parent.segments))
    singles = [Job(parent.api, args, parent.idx, parent.segments, parent.run_id, parent.max_usd / count,
                   gpus_per_pod=1, tag=f"{parent.tag}.{i}") for i in range(count)] if fallback and k > 1 else []
    pubkey = ensure_ssh_key()
    until = time.monotonic() + args.max_wait_min * 60
    number = 0
    got = []
    recovering = False
    boot_failures = 0

    def time_left():
        # A zero-minute search still performs its complete first round.
        return not args.max_wait_min or time.monotonic() < until

    def release_round():
        # A lost reply may own a pod too. Keep ownership until termination is verified.
        released = True
        for candidate in [parent, *singles]:
            if candidate.deploy_attempted and not retire_pod(candidate):
                released = False
        parent.spent_prev += sum(child.spent_prev for child in singles)
        for child in singles:
            child.spent_prev = 0.0
            child.max_usd = (parent.max_usd - parent.spent_prev) / count
        return released

    try:
        while True:
            number += 1
            cloud = round_cloud(number, getattr(args, "cloud", None))
            for candidate in [parent, *singles]:
                candidate.cloud = cloud
            tried = []

            try:
                if recovering:
                    recovering = not release_round()
                    if recovering:
                        raise ApiUnavailable("deployment cleanup pending")
                prepare_capacity(parent.api, args)
                gpus = sorted(args.gpu_ids, key=lambda g: g in parent.skip_gpus)
                for gpu in gpus:
                    if not time_left():
                        break
                    if parent.try_gpu(gpu, pubkey, tried):
                        if boot is not None:
                            try:
                                boot(parent)
                            except BootFailed as exc:
                                if boot_failures >= args.boot_retries:
                                    if not retire_pod(parent):
                                        raise RuntimeError(f"Termination unconfirmed for {parent.pod_name}") from exc
                                    raise
                                boot_failures += 1
                                parent.skip_gpus.append(gpu)
                                replace_pod(parent, f"BOOT RETRY {boot_failures}/{args.boot_retries}: {exc}")
                                continue
                        got.append(parent)
                        break
                if not got and singles:
                    for gpu in gpus:
                        # Exhaust this type before moving down the list (e.g. 4090, 4090, Ada).
                        while len(got) < len(singles) and time_left():
                            for held in got:
                                held.check_cap()
                            candidate = singles[len(got)]
                            if not candidate.try_gpu(gpu, pubkey, tried):
                                break
                            got.append(candidate)
                        if len(got) == len(singles) or not time_left():
                            break
            except CAPACITY_ERRORS as exc:
                tried.append(api_failure(exc))
                got.clear()
                if not recovering:
                    recovering = not release_round()
            finally:
                stamp = datetime.now(MYT).strftime("%Y-%m-%d %H:%M:%S MYT")
                held = ", ".join(f"{j.gpus_per_pod}x {j.gpu} ({j.pod_id})" for j in [parent, *singles] if j.pod_id)
                parent.log(f"{stamp} round {number} ({cloud}) | tried {', '.join(tried) or 'none'} | got {held or 'none'}")
            if got:
                if got[0] is not parent and parent.spent_prev:
                    # Successful singles own the group summary, including discarded rentals.
                    for child in got:
                        child.spent_prev += parent.spent_prev / len(got)
                        child.max_usd += parent.spent_prev / len(got)
                return got
            remaining = until - time.monotonic()
            if remaining <= 0:
                break
            if STOP.wait(min(args.retry_every, remaining)):
                raise Stopped("capacity search interrupted")
            if time.monotonic() >= until:
                break
        raise NoCapacity(f"No capacity within {args.max_wait_min:g} minutes")
    except BaseException:
        # Parent cleanup belongs to the caller. A single may own a pod even after a lost reply.
        for child in singles:
            if child.deploy_attempted and not child.cleanup():
                child.log(f"Termination unconfirmed for {child.pod_name}")
                with ALL_JOBS_LOCK:
                    ALL_JOBS.append(child)
        raise


def run_job(job):
    try:
        stalls = boot_fails = 0
        while True:
            if not job.pod_id:
                acquired = acquire_capacity(job, fallback=not (stalls or boot_fails or job.args.no_multi_fallback))
                if acquired[0] is not job:
                    run_fallback(job, acquired)
                    return
            try:
                job.wait_ssh()
                job.check_cap()
                job.prepare_remote()        # job dir + job.py + detached Blender install
                job.status("install started; fetching scene in parallel")
                job.fetch_scene()
                job.status("scene on the pod")
                job.wait_install()
                break
            except UploadStalled as e:
                # Hopeless route to this pod (no progress for --stall-seconds): take a fresh one.
                stalls += 1
                if stalls >= 3:
                    raise RuntimeError("upload stalled on 3 pods (last: %s)" % e)
                replace_pod(job, "Upload stalled (%s)" % e)
            except (BootFailed, InstallFailed) as e:
                # SSH never came up or Blender/ffmpeg install failed: same frames on the next GPU in priority.
                boot_fails += 1
                if boot_fails > job.args.boot_retries:
                    raise RuntimeError("%s (boot/install failed on %d pods; --boot-retries %d used up)"
                                       % (e, boot_fails, job.args.boot_retries))
                if job.gpu_id and job.gpu_id not in job.skip_gpus:
                    job.skip_gpus.append(job.gpu_id)
                replace_pod(job, "BOOT RETRY %d/%d: %s" % (boot_fails, job.args.boot_retries, e))
        factor = speed_factor(job.gpu) or 1.0
        eta = estimate_minutes(job.segments, job.gpus_per_pod, factor, job.args)
        job.status(f"Blender installed; GPU factor {factor:.2f}" + (f", ETA {eta:.0f} min" if eta is not None else ""))
        job.render()
        job.ok = True
    except CostCapReached as e:
        job.log("STOP: %s" % e)
    except Stopped:
        job.log("stopping (run interrupted)")
    except Exception as e:
        job.log("ERROR: %s" % e)
    finally:
        job.cleanup_result = job.cleanup()


def run_fallback(parent, subs):
    # Register first so main can clean up every acquired pod even if a worker fails to start.
    with ALL_JOBS_LOCK:
        ALL_JOBS.extend(subs)
    parent.delegated = True
    speeds = [1 / (speed_factor(job.gpu) or 1.0) for job in subs]
    plans = split_plan(parent.segments, len(subs), plan_weight(parent.args), speeds)
    for job, plan in zip(subs, plans):
        job.segments = plan
        job.log(f"Assigned frames {plan[0][0]}-{plan[-1][1]} to {job.gpu}")
    threads = []
    for sj in subs:
        t = threading.Thread(target=run_job, args=(sj,))
        t.daemon = True
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    parent.ok = all(sj.ok for sj in subs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("blend", help="packed .blend (File > External Data > Pack Resources first); always required, "
                                  "also used to verify --blend-url downloads")
    ap.add_argument("--frames", required=True, help="frame range, e.g. 1-240 or 17")
    ap.add_argument("--out", required=True, help="local folder for the pulled frames")
    ap.add_argument("--samples", type=int, default=0, help="override Cycles samples (0 = keep the .blend's)")
    ap.add_argument("--eevee-samples", type=int, default=0, help="override EEVEE render samples (0 = keep)")
    ap.add_argument("--engine", choices=("cycles", "eevee"), default="cycles",
                    help="engine for frames outside --cycles-ranges (default cycles = old behaviour)")
    ap.add_argument("--cycles-ranges", default=None,
                    help='JSON {"ranges":[{"start":a,"end":b},..]}: these frames render in Cycles')
    ap.add_argument("--pods", type=int, default=1, help="number of independent capacity groups in parallel (default 1)")
    ap.add_argument("--gpus-per-pod", type=int, default=3,
                    help="GPUs per pod (gpuCount); one Blender per GPU pinned with CUDA_VISIBLE_DEVICES, "
                         "sharing one scene upload. If no GPU type has K free, falls back to K 1-GPU pods")
    ap.add_argument("--no-multi-fallback", action="store_true",
                    help="with --gpus-per-pod > 1: fail instead of falling back to separate 1-GPU pods")
    ap.add_argument("--cycles-weight", type=float, default=3.0,
                    help="cost of one Cycles frame relative to one EEVEE frame, for balancing pods/GPUs")
    ap.add_argument("--max-usd", type=float, default=3.0,
                    help="hard TOTAL cost cap; each pod (whole-pod price) is terminated at max_usd / pods")
    search_flags(ap)
    ap.add_argument("--image", default=DEFAULT_IMAGE)
    ap.add_argument("--disk-gb", type=int, default=30)
    ap.add_argument("--blender-version", default=None, help="default: the Mac's /Applications/Blender.app version")
    ap.add_argument("--keep-format", action="store_true", help="keep the .blend's output format instead of PNG")
    ap.add_argument("--pull-every", type=int, default=30, help="seconds between progressive frame pulls")
    ap.add_argument("--pull-streams", type=int, default=4,
                    help="parallel rsync streams per pull (frames split by last digit; 1..10, default 4)")
    ap.add_argument("--boot-timeout", type=int, default=420)
    ap.add_argument("--boot-retries", type=int, default=2,
                    help="replacement pods per frame range after an SSH-boot/install failure (next GPU in priority, "
                         "same cost cap share; default 2)")
    ap.add_argument("--pod-encode", action="store_true",
                    help="each pod encodes its range to seg_<first>-<last>.mp4 (x264 crf 14 slow, yuv420p, g 30, "
                         "no audio, .blend fps), verified by ffprobe + sha256; only the mp4 (+ every 60th frame as a "
                         "270x480 JPEG in --out/monitor/) is pulled; writes segments.txt + concat.sh in --out")
    ap.add_argument("--fps", default=None, help="--pod-encode frame rate override, e.g. 30 or 30000/1001 "
                                                "(default: exact rate read from the .blend on the pod)")
    ap.add_argument("--install-timeout", type=int, default=900,
                    help="seconds allowed for the detached Blender install on the pod (default 900)")
    ap.add_argument("--min-cap-minutes", type=int, default=15,
                    help="skip a GPU/cloud whose listed price leaves fewer minutes than this under --max-usd")
    ap.add_argument("--stall-seconds", type=int, default=180,
                    help="replace the pod only if the remote scene size has not grown for this long (default 180)")
    ap.add_argument("--min-upload-kbps", type=int, default=250,
                    help="DEPRECATED and ignored (kept for CLI compatibility); see --stall-seconds")
    ap.add_argument("--blend-url", default=None,
                    help="URL (or Google Drive file id/link) the pod downloads the scene from; verified by size + "
                         "sha256 against the local .blend, falling back to the Mac upload on any mismatch")
    ap.add_argument("--dry-run", action="store_true", help="print the per-pod plan and exit (no API calls)")
    ap.add_argument("--est-eevee-spf", type=float, default=None, help="dry-run projection: EEVEE s/frame on a 4090")
    ap.add_argument("--est-cycles-spf", type=float, default=None, help="dry-run projection: Cycles s/frame on a 4090")
    ap.add_argument("--est-rate", type=float, default=0.89, help="dry-run projection: $/hr per GPU")
    ap.add_argument("--est-gpu", default="RTX 4090", help="dry-run projection: GPU name for the speed factor")
    args = ap.parse_args()

    if not os.path.isfile(args.blend):
        sys.exit("No such .blend: %s" % args.blend)
    m = re.match(r"^(\d+)(?:-(\d+))?$", args.frames)
    if not m:
        sys.exit("--frames must look like 1-240")
    args.start = int(m.group(1))
    args.end = int(m.group(2) or m.group(1))
    if not 1 <= args.pods <= 8:
        sys.exit("--pods must be 1..8")
    if not 1 <= args.gpus_per_pod <= 8:
        sys.exit("--gpus-per-pod must be 1..8")
    wanted = search_preferences(args, ap)
    if args.end < args.start or not math.isfinite(args.max_usd) or args.max_usd <= 0 or args.min_cap_minutes < 0:
        ap.error("invalid frame range or cost limit")
    describe_search(args, wanted, args.gpus_per_pod, not args.no_multi_fallback)
    args.blend_url_resolved = None
    if args.blend_url:
        try:
            args.blend_url_resolved = resolve_blend_url(args.blend_url)
        except ValueError as e:
            sys.exit(str(e))
        log("Scene source: pod download from %s (Mac upload as fallback)" % args.blend_url_resolved[1])
    cr = load_ranges(args.cycles_ranges) if args.cycles_ranges else []
    segs = segments_for(args.start, args.end, args.engine, cr)
    plans = split_plan(segs, args.pods, plan_weight(args))
    k = args.gpus_per_pod
    est_f = speed_factor(args.est_gpu) or 1.0
    for i, pl in enumerate(plans):
        n_e = sum(b - a + 1 for a, b, e in pl if e == "eevee")
        n_c = sum(b - a + 1 for a, b, e in pl if e == "cycles")
        line = "plan pod%d: %d eevee + %d cycles frames | %s" % (i, n_e, n_c, ",".join("%d-%d:%s" % x for x in pl))
        mins = estimate_minutes(pl, k, est_f, args)
        if mins is not None:
            t = mins * 60 + 300   # + boot/install/upload
            line += " | ~%.0f min, ~$%.2f (%dx %s, factor %.2f)" % (t / 60, t / 3600 * args.est_rate * k, k,
                                                                     args.est_gpu, est_f)
        log(line)
        if k > 1:
            for g, sp in enumerate(gpu_subplans(pl, k, args)):
                log("  pod%d gpu%d: %s" % (i, g, ",".join("%d-%d:%s" % x for x in sp)))
    if args.pod_encode:
        if args.keep_format:
            sys.exit("--pod-encode needs PNG frames; drop --keep-format")
        for i, pl in enumerate(plans):
            lo, hi = min(a for a, _, _ in pl), max(b for _, b, _ in pl)
            log("pod-encode pod%d -> seg_%d-%d.mp4 (%d frames; monitor JPEG every 60th frame)" % (i, lo, hi, hi - lo + 1))
    log("boot retries per range: %d (next GPU in priority, same cap share)" % args.boot_retries)
    if args.dry_run:
        return
    os.makedirs(args.out, exist_ok=True)
    args.blender_version = args.blender_version or mac_blender_version()
    if not args.blender_version:
        sys.exit("Could not detect the Mac Blender version; pass --blender-version")
    args.blend_size = os.path.getsize(args.blend)
    args.blend_sha256 = sha256_file(args.blend)
    log("Local scene %.1f MB sha256 %s..." % (args.blend_size / 1e6, args.blend_sha256[:12]))

    def on_signal(signum, frame):
        raise KeyboardInterrupt("signal %d" % signum)
    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGHUP, on_signal)

    api = RunPod(load_api_key())
    args.wanted = wanted
    args.allow_existing = os.environ.get("RUNPOD_ALLOW_EXISTING") == "1"
    run_id = time.strftime("%Y%m%d-%H%M%S")
    jobs = [Job(api, args, i, pl, run_id, args.max_usd / len(plans)) for i, pl in enumerate(plans)]
    with ALL_JOBS_LOCK:
        ALL_JOBS.extend(jobs)

    threads = []
    try:
        for job in jobs:
            t = threading.Thread(target=run_job, args=(job,))
            t.daemon = True
            t.start()
            threads.append(t)
        while any(t.is_alive() for t in threads):
            time.sleep(1)
    except KeyboardInterrupt:
        log("Interrupted; terminating all pods.")
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        STOP.set()
        for t in threads:
            t.join(600)
        with ALL_JOBS_LOCK:
            every = list(ALL_JOBS)
        for job in every:   # belt and braces: a worker that never reached its own finally
            if not hasattr(job, "cleanup_result"):
                job.cleanup_result = job.cleanup()
        real = [j for j in every if not j.delegated]     # pods that actually ran (fallback sub-jobs included)
        try:
            n = len([f for f in os.listdir(args.out) if f.lower().endswith((".png", ".exr", ".jpg"))])
        except Exception:
            n = -1
        total = 0.0
        for job in real:
            total += job.cost_so_far()
            job.log("SUMMARY gpu=%s $/hr=%s pod_time=%.0fs cost~$%.3f ok=%s terminated=%s" % (
                job.gpu, "%.3f" % job.cost_per_hr if job.cost_per_hr else "?", job.elapsed(), job.cost_so_far(),
                job.ok, job.cleanup_result))
            for eng in ("eevee", "cycles"):
                ft = [t for _, e, t in job.frame_times if e == eng]
                if ft:
                    rest = ft[1:] or ft
                    job.log("SUMMARY %s first frame %.2fs (kernel/shader load); mean of the rest %.2fs/frame (%d)"
                            % (eng, ft[0], sum(rest) / len(rest), len(ft)))
        all_ok = bool(real) and all(j.ok for j in real) and all(j.ok for j in jobs) and all(j.cleanup_result for j in every)
        if args.pod_encode:
            try:
                segs, cmd = write_segments(args.out)
                want = set(range(args.start, args.end + 1))
                got = set(f for a, b, _ in segs for f in range(a, b + 1))
                log("SUMMARY segments: %d mp4 in %s/segments.txt covering %d of %d frames%s" % (
                    len(segs), args.out, len(got & want), len(want),
                    "" if want <= got else "; MISSING %d frames, do not concatenate yet" % len(want - got)))
                log("Concat (chief): %s   [also %s/concat.sh]" % (cmd, args.out))
                all_ok = all_ok and want <= got
            except Exception as e:
                log("WARNING: could not write segments.txt (%s)" % e)
        log("SUMMARY all pods: cost~$%.3f frames_local=%d all_ok=%s all_terminated=%s" % (
            total, n, all_ok, all(j.cleanup_result for j in every)))
        try:
            bal = api.balance()
        except CAPACITY_ERRORS:
            bal = None
        if bal is not None:
            log("Account balance now $%.2f" % float(bal))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
