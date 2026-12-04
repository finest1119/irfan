#!/usr/bin/env python3
"""lookgate: measure a reel against the Mildly Elsewhere reference band (Quality v5, method 3).

Python 3.8+ stdlib + ffmpeg/ffprobe on PATH. Runs the same on macOS and Windows. faster-whisper is
optional, used only by --transcribe.

  python pipeline/quality/lookgate.py measure VIDEO [--srt FILE.srt] [--transcribe] [--out stats.json]
  python pipeline/quality/lookgate.py compare VIDEO [--srt FILE.srt] [--transcribe] [--ref reference_stats.json]
  python pipeline/quality/lookgate.py compare --stats stats.json            (reuse an earlier measurement)
  python pipeline/quality/lookgate.py build-ref VIDEO... [--transcribe] --out reference_stats.json
  python pipeline/quality/lookgate.py --selftest

What it measures (each input is normalised first: fixed analysis size and fixed sample rate, via ffmpeg)
  look    2 fps, 90x160 RGB. luma_mean (Rec.709 Y of the encoded values, 0..1), luma_std (mean per-frame
          std = contrast), luma_p5/p95 (pooled), sat_mean (HSV S), warm_cool (mean (R-B), 0..1 scale).
  motion  8 fps, 72x128 grey, 8x8 tiles. A sample is "camera moving" when >=50% of the textured tiles
          change (mean |diff| > 6/255) against the frame 0.25 s earlier. Localised change (captions, one moving
          object) does not count, and a slow drift below that rate also reads as still, so still_pct means
          "held or drifting slowly". Hard cuts are one-sample spikes in whole-frame difference + histogram
          change (a very fast whip can register as a cut). Reports still_pct, moves (runs of motion >=0.3 s,
          gaps <0.4 s merged, split at cuts), cuts, mean hold, per-second motion fraction.
  pacing  From an SRT (--srt) or faster-whisper word timestamps (--transcribe): words, words/s over the speech
          span and over the full length, hook words (first sentence), hook end time, words said in the first
          3 s, gaps >1.2 s between words. Silent gaps >1.2 s in the audio via ffmpeg silencedetect.

  flow    (needs numpy; skipped with a note if it is missing, or with --no-flow) Camera v6 motion gates from the
          optical-flow method of research/CAMERA-GAP-STARSHIP.md: 24 fps, phase correlation on a 3x6 tile grid and a
          similarity fit -> on-screen edge speed in % frame width per second. A 1-frame pass at 180x320 gives
          p90_1f and marks (fast moves peaking >40 %W/s, bounded at 15, plus cuts); a 0.25 s pass at 360x640
          gives still runs (<5 %W/s). Gates (ME medians in brackets): marks_per_10s >= 2.5 (3.0),
          longest_still_s <= 1.5 (1.4), p90_1f >= 50 (68), mean_hold_s <= 1.2 (0.89, from the motion block).
          compare prints them after the band table and writes them under "gates"; they WARN by default and
          FAIL only with --motion-fail (then exit code 1 on a miss).

compare: PASS within 1.5 std of the reference mean. Look metrics: WARN at 1.5-2 std, FAIL beyond 2 std.
Motion and pacing metrics never FAIL (WARN beyond 1.5 std): the motion proxy and the transcript are estimates.
Exit code 1 only on a look FAIL.
"""
import argparse
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_REF = HERE / "reference_stats.json"

LOOK_FPS, LOOK_W, LOOK_H = 2, 90, 160
MOT_FPS, MOT_W, MOT_H = 8, 72, 128
TILES_X, TILES_Y = 8, 8
MOT_LAG = 2               # compare against the sample 0.25 s earlier
TEX_STD = 4.0             # tile std (0..255) below which a tile is too flat to show motion
TILE_DIFF = 6.0           # tile mean |diff| (0..255) that counts as "changed" (calibrated on ME reel 01: holds with
                          # swaying wheat, clouds and moving characters stay below; camera moves exceed it)
MOVE_FRAC = 0.5           # fraction of textured tiles that must change for "camera moving"
CUT_DIFF = 22.0           # whole-frame mean |diff| for a cut candidate (adjacent samples)
CUT_REL = 3.0             # ... and this many times the median of the neighbouring samples
CUT_HIST = 0.35           # ... and this much L1 change of the 16-bin grey histogram (0..2)
MIN_MOVE_S = 0.3
MERGE_GAP_S = 0.4
GAP_S = 1.2
SILENCE_DB = -35

# metric -> (group, std floor). Group decides the verdict rule in compare.
METRICS = {
    "luma_mean": ("look", 0.02), "luma_std": ("look", 0.012), "luma_p5": ("look", 0.02),
    "luma_p95": ("look", 0.02), "sat_mean": ("look", 0.02), "warm_cool": ("look", 0.01),
    "still_pct": ("motion", 5.0), "moves_per_min": ("motion", 1.5), "cuts_per_min": ("motion", 1.0),
    "mean_hold_s": ("motion", 0.3),
    "words_per_s_speech": ("pacing", 0.15), "words_per_s_total": ("pacing", 0.15),
    "hook_words": ("pacing", 2.0), "hook_end_s": ("pacing", 0.4), "words_first_3s": ("pacing", 1.0),
    "word_gaps_over_1p2s": ("pacing", 0.5), "silence_gaps_over_1p2s": ("pacing", 0.5),
    "duration_s": ("info", 5.0),
}
PASS_Z, FAIL_Z = 1.5, 2.0
# Camera v6 motion gates (1 Dec 2026): key -> (op, target). Values from measure()["flow"] or the motion block.
MOTION_GATES = {"marks_per_10s": (">=", 2.5), "longest_still_s": ("<=", 1.5), "p90_1f": (">=", 50.0),
                "mean_hold_s": ("<=", 1.2)}
FLOW_FPS = 24


# ---------------------------------------------------------------------------------------------- ffmpeg

def _need(tool):
    if not shutil.which(tool):
        sys.exit("lookgate: %s not found on PATH" % tool)


def probe(path):
    _need("ffprobe")
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    info = {"duration_s": float(j.get("format", {}).get("duration", 0) or 0), "has_audio": False}
    for s in j.get("streams", []):
        if s.get("codec_type") == "video" and "width" not in info:
            info["width"], info["height"] = s.get("width"), s.get("height")
            num, _, den = (s.get("r_frame_rate") or "0/1").partition("/")
            info["fps"] = round(float(num) / float(den or 1), 3) if float(den or 1) else 0
        if s.get("codec_type") == "audio":
            info["has_audio"] = True
    return info


def frames(path, fps, w, h, pix):
    """Yield raw frames (bytes) at a fixed rate and size."""
    _need("ffmpeg")
    bpp = 3 if pix == "rgb24" else 1
    size = w * h * bpp
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-an", "-sn",
           "-vf", "fps=%s,scale=%d:%d:flags=area,format=%s" % (fps, w, h, pix), "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while True:
            buf = p.stdout.read(size)
            if len(buf) < size:
                break
            yield buf
    finally:
        p.stdout.close()
        p.wait()


# ------------------------------------------------------------------------------------------------ look

def measure_look(path, mask=None):
    """mask = (y0, y1) fractions of the frame height to leave out (e.g. a caption band)."""
    rows = range(LOOK_H)
    if mask:
        y0, y1 = int(mask[0] * LOOK_H), int(math.ceil(mask[1] * LOOK_H))
        rows = [r for r in range(LOOK_H) if not (y0 <= r < y1)]
    hist = [0] * 256
    n_px = 0
    lum_means, lum_stds, sats, warms = [], [], [], []
    stride = LOOK_W * 3
    for buf in frames(path, LOOK_FPS, LOOK_W, LOOK_H, "rgb24"):
        s = s2 = sat = warm = 0.0
        cnt = 0
        for r in rows:
            row = buf[r * stride:(r + 1) * stride]
            rr, gg, bb = row[0::3], row[1::3], row[2::3]
            for R, G, B in zip(rr, gg, bb):
                y = 0.2126 * R + 0.7152 * G + 0.0722 * B
                s += y
                s2 += y * y
                hist[int(y + 0.5)] += 1
                mx = R if R > G else G
                if B > mx:
                    mx = B
                if mx:
                    mn = R if R < G else G
                    if B < mn:
                        mn = B
                    sat += (mx - mn) / mx
                warm += R - B
                cnt += 1
        m = s / cnt
        lum_means.append(m / 255.0)
        lum_stds.append(math.sqrt(max(0.0, s2 / cnt - m * m)) / 255.0)
        sats.append(sat / cnt)
        warms.append(warm / cnt / 255.0)
        n_px += cnt
    if not lum_means:
        raise RuntimeError("no frames decoded from %s" % path)

    def pct(q):
        target, acc = q * n_px, 0
        for v, c in enumerate(hist):
            acc += c
            if acc >= target:
                return v / 255.0
        return 1.0

    return {"luma_mean": round(statistics.fmean(lum_means), 4), "luma_std": round(statistics.fmean(lum_stds), 4),
            "luma_p5": round(pct(0.05), 4), "luma_p95": round(pct(0.95), 4),
            "sat_mean": round(statistics.fmean(sats), 4), "warm_cool": round(statistics.fmean(warms), 4),
            "look_frames": len(lum_means)}


# ---------------------------------------------------------------------------------------------- motion

def _tile_stats(buf):
    """Per-tile (mean, std) plus a 16-bin histogram of one grey frame."""
    tw, th = MOT_W // TILES_X, MOT_H // TILES_Y
    out = []
    for ty in range(TILES_Y):
        for tx in range(TILES_X):
            s = s2 = 0
            for r in range(ty * th, (ty + 1) * th):
                seg = buf[r * MOT_W + tx * tw: r * MOT_W + (tx + 1) * tw]
                s += sum(seg)
                s2 += sum(v * v for v in seg)
            n = tw * th
            m = s / n
            out.append(math.sqrt(max(0.0, s2 / n - m * m)))
    h = [0] * 16
    for v in buf:
        h[v >> 4] += 1
    tot = float(len(buf))
    return out, [c / tot for c in h]


def _tile_diff(a, b):
    tw, th = MOT_W // TILES_X, MOT_H // TILES_Y
    tiles = []
    total = 0
    for ty in range(TILES_Y):
        for tx in range(TILES_X):
            d = 0
            for r in range(ty * th, (ty + 1) * th):
                o = r * MOT_W + tx * tw
                d += sum(abs(x - y) for x, y in zip(a[o:o + tw], b[o:o + tw]))
            tiles.append(d / (tw * th))
            total += d
    return tiles, total / (TILES_X * TILES_Y * tw * th)


def measure_motion(path):
    bufs = list(frames(path, MOT_FPS, MOT_W, MOT_H, "gray"))
    n = len(bufs)
    if n < 3:
        return {"still_pct": 100.0, "moves": 0, "cuts": 0, "motion_per_s": [], "move_spans_s": [], "cut_times_s": []}
    stats = [_tile_stats(b) for b in bufs]
    # adjacent-sample difference -> cut candidates
    adj = [0.0] + [_tile_diff(bufs[i - 1], bufs[i])[1] for i in range(1, n)]
    cuts = []
    for i in range(1, n):
        nb = [adj[j] for j in range(max(1, i - 4), min(n, i + 5)) if j != i]
        med = statistics.median(nb) if nb else 0.0
        hist_l1 = sum(abs(x - y) for x, y in zip(stats[i - 1][1], stats[i][1]))
        if adj[i] > CUT_DIFF and adj[i] > CUT_REL * max(med, 1.0) and hist_l1 > CUT_HIST:
            cuts.append(i)
    cutset = set(cuts)
    # lagged difference -> camera motion fraction per sample
    frac = [0.0] * n
    moving = [False] * n
    excluded = [False] * n
    for i in range(n):
        j = i - MOT_LAG
        if j < 0:
            j = 0
        if any(c in cutset for c in range(j + 1, i + 1)):
            excluded[i] = True          # the comparison straddles a cut
            continue
        if i == j:
            continue
        tiles, gdiff = _tile_diff(bufs[j], bufs[i])
        tex = [k for k in range(len(tiles)) if max(stats[i][0][k], stats[j][0][k]) >= TEX_STD]
        if len(tex) >= 8:
            f = sum(1 for k in tex if tiles[k] > TILE_DIFF) / len(tex)
        else:
            f = 1.0 if gdiff > TILE_DIFF else 0.0
        frac[i] = f
        moving[i] = f >= MOVE_FRAC
    # smooth: merge short still gaps, drop short moves, split at cuts
    dt = 1.0 / MOT_FPS
    runs, start = [], None
    for i in range(n + 1):
        on = i < n and moving[i] and not excluded[i]
        if on and start is None:
            start = i
        if (not on) and start is not None:
            runs.append([start, i])
            start = None
    merged = []
    for r in runs:
        if merged and (r[0] - merged[-1][1]) * dt < MERGE_GAP_S and not any(merged[-1][1] <= c <= r[0] for c in cuts):
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    moves = [r for r in merged if (r[1] - r[0]) * dt >= MIN_MOVE_S]
    move_mask = [False] * n
    for a, b in moves:
        for i in range(a, b):
            move_mask[i] = True
    valid = [i for i in range(n) if not excluded[i]]
    still = sum(1 for i in valid if not move_mask[i])
    # holds: still stretches between moves/cuts
    holds, cur = [], 0
    for i in range(n):
        if move_mask[i] or i in cutset:
            if cur:
                holds.append(cur * dt)
            cur = 0
        elif not excluded[i]:
            cur += 1
    if cur:
        holds.append(cur * dt)
    holds = [h for h in holds if h >= 0.5]
    per_s = []
    for s in range(int(math.ceil(n / MOT_FPS))):
        seg = [frac[i] for i in range(s * MOT_FPS, min(n, (s + 1) * MOT_FPS)) if not excluded[i]]
        per_s.append(round(statistics.fmean(seg), 2) if seg else None)
    dur = n * dt
    return {"still_pct": round(100.0 * still / max(1, len(valid)), 1), "moves": len(moves), "cuts": len(cuts),
            "moves_per_min": round(len(moves) * 60.0 / dur, 2), "cuts_per_min": round(len(cuts) * 60.0 / dur, 2),
            "mean_hold_s": round(statistics.fmean(holds), 2) if holds else 0.0,
            "move_spans_s": [[round(a * dt, 2), round(b * dt, 2)] for a, b in moves],
            "cut_times_s": [round(c * dt, 2) for c in cuts], "motion_per_s": per_s}


# ------------------------------------------------------------------------------------------------ flow

def _flow_pass(np, path, w, h, base):
    """Per-frame similarity motion against the frame `base` frames earlier (streamed; numpy)."""
    t = 48 if w == 180 else 96
    win = np.outer(np.hanning(t), np.hanning(t)).astype(np.float32)
    centers = [(y, x) for y in [t * 5 // 6 + i * t for i in range(6)] for x in [t * 3 // 8 + i * t for i in range(3)]
               if y + t <= h and x + t <= w]

    def pc(a, b):
        A = np.fft.fft2((a - a.mean()) * win)
        B = np.fft.fft2((b - b.mean()) * win)
        R = A * np.conj(B)
        R /= np.abs(R) + 1e-6
        r = np.fft.ifft2(R).real
        i = np.unravel_index(np.argmax(r), r.shape)
        y0, x0 = i
        dy, dx = [(v if v < t // 2 else v - t) for v in i]

        def sp(c, m, p):
            d = m - 2 * c + p
            return 0 if abs(d) < 1e-9 else 0.5 * (m - p) / d
        dy += sp(r[y0, x0], r[(y0 - 1) % t, x0], r[(y0 + 1) % t, x0])
        dx += sp(r[y0, x0], r[y0, (x0 - 1) % t], r[y0, (x0 + 1) % t])
        return dx, dy, r[y0, x0]

    ring, out = [], []
    for buf in frames(path, FLOW_FPS, w, h, "gray"):
        b = np.frombuffer(buf, np.uint8).reshape(h, w).astype(np.float32)
        ring.append(b)
        if len(ring) > base + 1:
            ring.pop(0)
        if len(ring) == 1:
            continue
        a = ring[0] if len(ring) == base + 1 else ring[0]
        P, D = [], []
        for (y, x) in centers:
            ta = a[y:y + t, x:x + t]
            if ta.std() < 4:
                continue
            dx, dy, pk = pc(b[y:y + t, x:x + t], ta)
            if pk < 0.08:
                continue
            P.append((x + t / 2 - w / 2, y + t / 2 - h / 2))
            D.append((dx, dy))
        mad = float(np.abs(ring[-2] - b).mean())
        if len(P) < 4:
            out.append((np.nan, np.nan, mad))
            continue
        P, D = np.array(P), np.array(D)
        for _ in range(2):
            A = np.zeros((2 * len(P), 4))
            A[0::2] = np.c_[np.ones(len(P)), np.zeros(len(P)), P[:, 0], -P[:, 1]]
            A[1::2] = np.c_[np.zeros(len(P)), np.ones(len(P)), P[:, 1], P[:, 0]]
            rhs = np.zeros(2 * len(P))
            rhs[0::2], rhs[1::2] = D[:, 0], D[:, 1]
            sol = np.linalg.lstsq(A, rhs, rcond=None)[0]
            e = np.abs(A @ sol - rhs).reshape(-1, 2).sum(1)
            keep = e < max(1.0, np.median(e) * 2.5)
            if keep.all() or keep.sum() < 4:
                break
            P, D = P[keep], D[keep]
        tx, ty, s, _r = sol
        edge = (math.hypot(tx, ty) + abs(s) * w / 2) / base * FLOW_FPS / w * 100
        out.append((edge, s, mad))
    return out


def measure_flow(path):
    """Camera v6 gate numbers (CAMERA-GAP-STARSHIP rev 2 appendix method). None if numpy is missing."""
    try:
        import numpy as np
    except ImportError:
        return None
    f1 = _flow_pass(np, path, 180, 320, 1)
    f6 = _flow_pass(np, path, 360, 640, 6)
    n = len(f1)
    if n < 10:
        return {"skipped": "too short"}
    e1 = np.array([x[0] for x in f1])
    mad = np.array([x[2] for x in f1])
    e6 = np.array([x[0] for x in f6])[:n]
    cut = np.where(mad > 3 * np.nanmedian(mad) + 25)[0]
    bad = np.zeros(n, bool)
    for c in cut:
        bad[max(0, c - 2):c + 8] = True
    e6 = np.where(bad[:len(e6)] | np.isnan(e6), np.nan, e6)
    sp = np.convolve(np.nan_to_num(np.where(bad, np.nan, e1)), np.ones(5) / 5, "same")
    sp[bad] = np.nan
    still = np.nan_to_num(e6, nan=99) < 5
    runs, i = [], 0
    while i < len(still):
        if still[i]:
            j = i
            while j < len(still) and still[j]:
                j += 1
            runs.append((j - i) / FLOW_FPS)
            i = j
        else:
            i += 1
    spz = np.nan_to_num(sp)
    peaks, i = [], 0
    while i < n:
        if spz[i] > 40:
            b = i
            while b < n and spz[b] > 15:
                b += 1
            peaks.append(float(spz[i:max(b, i + 1)].max()))
            i = max(b, i + 1)
        else:
            i += 1
    dur = n / FLOW_FPS
    v6 = e6[~np.isnan(e6)]
    return {"marks_per_10s": round((len(peaks) + len(cut)) / dur * 10, 2), "fast_moves": len(peaks),
            "flow_cuts": int(len(cut)), "longest_still_s": round(max(runs) if runs else 0.0, 2),
            "still_runs_1s_per_min": round(sum(1 for r in runs if r >= 1.0) / dur * 60, 2),
            "p90_1f": round(float(np.nanpercentile(sp, 90)), 1),
            "median_6f": round(float(np.median(v6)), 1) if len(v6) else None,
            "pct_below_5": round(float((v6 < 5).mean() * 100), 1) if len(v6) else None,
            "fps": FLOW_FPS}


def motion_gates(stats, strict=False):
    """Camera v6 gates -> (worst, rows). WARN on a miss, FAIL with strict; SKIP when there is no flow block."""
    flow = stats.get("flow") or {}
    rows, worst = [], "PASS"
    for k, (op, target) in MOTION_GATES.items():
        v = stats.get(k) if k == "mean_hold_s" else flow.get(k)
        if not isinstance(v, (int, float)):
            rows.append({"gate": k, "value": None, "op": op, "target": target, "verdict": "SKIP"})
            continue
        ok = v >= target if op == ">=" else v <= target
        verdict = "PASS" if ok else ("FAIL" if strict else "WARN")
        rows.append({"gate": k, "value": v, "op": op, "target": target, "verdict": verdict})
        if verdict == "FAIL" or (verdict == "WARN" and worst == "PASS"):
            worst = verdict
    return worst, rows


def print_gates(worst, rows):
    print("motion gates (camera v6): %s" % worst)
    for r in rows:
        print("  %-24s %10s %s %-6s %s" % (r["gate"], r["value"], r["op"], r["target"], r["verdict"]))


# ---------------------------------------------------------------------------------------------- pacing

_TS = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
_WORD = re.compile(r"[A-Za-z0-9À-ɏ]+(?:['’][A-Za-z]+)?")
_END = re.compile(r"[.?!]['\"”’)]*$")


def _sec(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / (10 ** len(ms))


def words_from_srt(path):
    """SRT -> [(t0, t1, token, ends_sentence)], words spread evenly across each cue."""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        lines = [l for l in block.strip().split("\n") if l.strip()]
        for k, l in enumerate(lines):
            m = _TS.search(l)
            if m:
                t0, t1 = _sec(*m.groups()[:4]), _sec(*m.groups()[4:])
                body = re.sub(r"<[^>]+>", "", " ".join(lines[k + 1:]))
                toks = body.split()
                words = [(t, bool(_END.search(t))) for t in toks if _WORD.search(t)]
                if words and not _END.search(words[-1][0]) and _END.search(body.strip()):
                    words[-1] = (words[-1][0], True)
                step = (t1 - t0) / max(1, len(words))
                for i, (w, e) in enumerate(words):
                    out.append((t0 + i * step, t0 + (i + 1) * step, w, e))
                break
    return out


def words_from_whisper(path, model_name="small.en"):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError("--transcribe needs faster-whisper (pip install faster-whisper)")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(path), word_timestamps=True, language="en", vad_filter=False)
    out = []
    for seg in segs:
        for w in (seg.words or []):
            tok = w.word.strip()
            if _WORD.search(tok):
                out.append((float(w.start), float(w.end), tok, bool(_END.search(tok))))
    return out


def pacing(words, duration):
    if not words:
        return {"words": 0}
    n = len(words)
    span = max(0.01, words[-1][1] - words[0][0])
    hook_n, hook_end = n, words[-1][1]
    for i, w in enumerate(words):
        if w[3]:
            hook_n, hook_end = i + 1, w[1]
            break
    gaps = [round(words[i][0] - words[i - 1][1], 2) for i in range(1, n) if words[i][0] - words[i - 1][1] > GAP_S]
    return {"words": n, "speech_start_s": round(words[0][0], 2), "speech_span_s": round(span, 2),
            "words_per_s_speech": round(n / span, 2), "words_per_s_total": round(n / max(0.01, duration), 2),
            "hook_words": hook_n, "hook_end_s": round(hook_end, 2),
            "words_first_3s": sum(1 for w in words if w[1] <= 3.0 + 1e-6),
            "word_gaps_over_1p2s": len(gaps), "word_gaps_s": gaps}


def silence_gaps(path, has_audio):
    if not has_audio:
        return {"silence_gaps_over_1p2s": None, "silence_gaps": []}
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostdin", "-i", str(path), "-vn",
                        "-af", "silencedetect=noise=%sdB:d=%s" % (SILENCE_DB, GAP_S), "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", r.stderr)]
    ends = re.findall(r"silence_end:\s*(-?[\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", r.stderr)
    gaps = []
    for k, s in enumerate(starts):
        d = float(ends[k][1]) if k < len(ends) else None
        gaps.append([round(max(0.0, s), 2), round(d, 2) if d is not None else None])
    return {"silence_gaps_over_1p2s": len(gaps), "silence_gaps": gaps}


# --------------------------------------------------------------------------------------------- measure

def measure(path, srt=None, transcribe=False, whisper_model="small.en", mask=None, flow=True):
    path = Path(path)
    info = probe(path)
    res = {"file": path.name, "duration_s": round(info["duration_s"], 2),
           "source_size": "%sx%s" % (info.get("width"), info.get("height")), "source_fps": info.get("fps")}
    res.update(measure_look(path, mask))
    res.update(measure_motion(path))
    if flow:
        fl = measure_flow(path)
        res["flow"] = fl if fl is not None else {"skipped": "numpy not installed"}
    words, src = None, None
    if srt:
        words, src = words_from_srt(srt), "srt"
    elif transcribe:
        words, src = words_from_whisper(path, whisper_model), "whisper:" + whisper_model
    if words is not None:
        res.update(pacing(words, info["duration_s"]))
        res["pacing_source"] = src
    res.update(silence_gaps(path, info["has_audio"]))
    res["settings"] = {"look": "%dfps %dx%d" % (LOOK_FPS, LOOK_W, LOOK_H),
                       "motion": "%dfps %dx%d lag%d move_frac%.2f" % (MOT_FPS, MOT_W, MOT_H, MOT_LAG, MOVE_FRAC),
                       "mask": list(mask) if mask else None}
    return res


def band(per_reel):
    agg = {}
    for k, (group, floor) in METRICS.items():
        vals = [r[k] for r in per_reel if isinstance(r.get(k), (int, float))]
        if len(vals) < 2:
            continue
        sd = statistics.stdev(vals)
        agg[k] = {"group": group, "n": len(vals), "mean": round(statistics.fmean(vals), 4), "std": round(sd, 4),
                  "std_used": round(max(sd, floor), 4), "min": round(min(vals), 4), "max": round(max(vals), 4)}
    return agg


def compare(stats, ref):
    rows, worst = [], "PASS"
    for k, b in ref["band"].items():
        if b["group"] == "info" or not isinstance(stats.get(k), (int, float)):
            continue
        v = stats[k]
        z = (v - b["mean"]) / b["std_used"]
        if abs(z) <= PASS_Z:
            verdict = "PASS"
        elif b["group"] == "look" and abs(z) > FAIL_Z:
            verdict = "FAIL"
        else:
            verdict = "WARN"
        rows.append({"metric": k, "group": b["group"], "value": v, "ref_mean": b["mean"], "ref_std": b["std_used"],
                     "delta": round(v - b["mean"], 4), "z": round(z, 2), "verdict": verdict})
        if verdict == "FAIL" or (verdict == "WARN" and worst == "PASS"):
            worst = verdict
    return worst, rows


def print_compare(name, worst, rows):
    print("lookgate compare: %s -> %s" % (name, worst))
    print("  %-24s %-6s %10s %10s %9s %9s %6s  %s" % ("metric", "group", "value", "ref_mean", "ref_std", "delta", "z", "verdict"))
    for r in rows:
        print("  %-24s %-6s %10s %10s %9s %+9.3f %+6.2f  %s" % (r["metric"], r["group"], r["value"], r["ref_mean"],
                                                               r["ref_std"], r["delta"], r["z"], r["verdict"]))


# -------------------------------------------------------------------------------------------- selftest

def selftest():
    _need("ffmpeg")
    ok = True
    tmp = Path(tempfile.mkdtemp(prefix="lookgate_selftest_"))

    def check(name, cond, detail):
        nonlocal ok
        ok = ok and cond
        print("  %s  %-34s %s" % ("PASS" if cond else "FAIL", name, detail))

    def ff(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin"] + list(args), check=True)

    try:
        grey = tmp / "grey.mp4"
        ff("-f", "lavfi", "-i", "color=c=0x808080:s=1080x1920:r=24:d=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(grey))
        red = tmp / "red.mp4"
        ff("-f", "lavfi", "-i", "color=c=0xC02020:s=1080x1920:r=24:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(red))
        pat = tmp / "pat.png"
        ff("-f", "lavfi", "-i", "testsrc2=s=1800x1920:r=1", "-frames:v", "1", str(pat))
        # 0-2 s still, 2-4 s pan right (200 px/s), 4-6 s still, then a hard cut to smptebars held still for 3 s
        clip = tmp / "pan_cut.mp4"
        ff("-loop", "1", "-framerate", "24", "-t", "6", "-i", str(pat),
           "-f", "lavfi", "-i", "smptebars=s=1080x1920:r=24:d=3",
           "-f", "lavfi", "-i", "sine=f=440:d=2", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2.5",
           "-f", "lavfi", "-i", "sine=f=660:d=4.5",
           "-filter_complex",
           "[0:v]crop=1080:1920:x='if(lt(t,2),0,if(lt(t,4),(t-2)*200,400))':y=0,setsar=1,format=yuv420p[a];"
           "[1:v]setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v];"
           "[2:a]aformat=sample_rates=48000:channel_layouts=mono[s1];[3:a]aformat=sample_rates=48000:channel_layouts=mono[s2];"
           "[4:a]aformat=sample_rates=48000:channel_layouts=mono[s3];[s1][s2][s3]concat=n=3:v=0:a=1[au]",
           "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clip))
        srt = tmp / "t.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:02,000\nYour pool is full of water.\n\n"
                       "2\n00:00:02,500 --> 00:00:04,500\nBut the drain is blocked, so\n\n"
                       "3\n00:00:06,000 --> 00:00:07,000\nit floods.\n", encoding="utf-8")

        g = measure(grey)
        check("grey luma ~0.5", abs(g["luma_mean"] - 0.5) < 0.02, g["luma_mean"])
        check("grey saturation ~0", g["sat_mean"] < 0.02, g["sat_mean"])
        check("grey contrast ~0", g["luma_std"] < 0.01, g["luma_std"])
        check("grey static -> ~100% still", g["still_pct"] >= 99 and g["moves"] == 0 and g["cuts"] == 0,
              "%s%% moves=%s cuts=%s" % (g["still_pct"], g["moves"], g["cuts"]))
        r = measure(red)
        check("red saturated + warm", r["sat_mean"] > 0.7 and r["warm_cool"] > 0.5, "sat=%s warm=%s" % (r["sat_mean"], r["warm_cool"]))
        c = measure(clip, srt=srt)
        check("pattern contrast > 0.1", c["luma_std"] > 0.1, c["luma_std"])
        check("one pan -> one move", c["moves"] == 1, "moves=%s spans=%s" % (c["moves"], c["move_spans_s"]))
        span = c["move_spans_s"][0] if c["move_spans_s"] else [0, 0]
        check("move timed ~2-4 s", abs(span[0] - 2.0) < 0.5 and abs(span[1] - 4.0) < 0.6, span)
        check("one hard cut ~6 s", c["cuts"] == 1 and abs(c["cut_times_s"][0] - 6.0) < 0.3, c["cut_times_s"])
        check("still ~78% (7 of 9 s)", 65 <= c["still_pct"] <= 85, c["still_pct"])
        check("SRT words = 14", c.get("words") == 14, c.get("words"))
        check("hook = first sentence (6 words)", c.get("hook_words") == 6 and abs(c.get("hook_end_s", 0) - 2.0) < 0.01,
              "%s words, ends %s s" % (c.get("hook_words"), c.get("hook_end_s")))
        check("words/s over speech span", abs(c.get("words_per_s_speech", 0) - 14 / 7.0) < 0.02, c.get("words_per_s_speech"))
        check("one word gap > 1.2 s", c.get("word_gaps_over_1p2s") == 1, c.get("word_gaps_s"))
        check("one silent gap > 1.2 s", c.get("silence_gaps_over_1p2s") == 1, c.get("silence_gaps"))
        ref = {"band": band([g, r, c])}
        worst, rows = compare(c, ref)
        check("compare runs", bool(rows) and worst in ("PASS", "WARN", "FAIL"), "%d rows, %s" % (len(rows), worst))
        fl = c.get("flow") or {}
        if "p90_1f" in fl:
            # the 200 px/s pan is 18.5 %W/s; the cut at 6 s counts as one mark
            check("flow: pan speed + cut", 12 <= fl["p90_1f"] <= 30 and fl["flow_cuts"] == 1,
                  "p90_1f=%s cuts=%s" % (fl["p90_1f"], fl["flow_cuts"]))
            gw, gr = motion_gates(c, strict=True)
            check("motion gates run", len(gr) == 4 and gw in ("PASS", "FAIL"), gw)
        else:
            print("  SKIP  flow (numpy missing)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("lookgate selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------- CLI

def _mask(s):
    if not s:
        return None
    a, b = s.split(":")
    return (float(a), float(b))


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--transcribe", action="store_true", help="words via faster-whisper (if no --srt)")
    common.add_argument("--whisper-model", default="small.en")
    common.add_argument("--mask", help="leave a band out of the look stats, as y0:y1 height fractions, e.g. 0.20:0.33")
    common.add_argument("--no-flow", action="store_true", help="skip the optical-flow camera gates (faster)")
    m = sub.add_parser("measure", parents=[common])
    m.add_argument("video")
    m.add_argument("--srt")
    m.add_argument("--out")
    c = sub.add_parser("compare", parents=[common])
    c.add_argument("video", nargs="?")
    c.add_argument("--srt")
    c.add_argument("--stats", help="an earlier measure JSON instead of a video")
    c.add_argument("--ref", default=str(DEFAULT_REF))
    c.add_argument("--out")
    c.add_argument("--motion-fail", action="store_true", help="camera v6 motion gate misses FAIL (exit 1)")
    b = sub.add_parser("build-ref", parents=[common])
    b.add_argument("videos", nargs="+")
    b.add_argument("--out", default=str(DEFAULT_REF))
    b.add_argument("--note", default="")
    a = ap.parse_args(argv)

    if a.cmd == "measure":
        st = measure(a.video, a.srt, a.transcribe, a.whisper_model, _mask(a.mask), not a.no_flow)
        js = json.dumps(st, indent=1)
        if a.out:
            Path(a.out).write_text(js + "\n", encoding="utf-8")
        print(js)
        return 0
    if a.cmd == "compare":
        if a.stats:
            st = json.loads(Path(a.stats).read_text(encoding="utf-8"))
        elif a.video:
            st = measure(a.video, a.srt, a.transcribe, a.whisper_model, _mask(a.mask), not a.no_flow)
        else:
            ap.error("compare needs a video or --stats")
        ref = json.loads(Path(a.ref).read_text(encoding="utf-8"))
        worst, rows = compare(st, ref)
        print_compare(st.get("file", "?"), worst, rows)
        gworst, grows = motion_gates(st, a.motion_fail)
        print_gates(gworst, grows)
        if a.out:
            Path(a.out).write_text(json.dumps({"verdict": worst, "rows": rows, "stats": st,
                                               "gates": {"verdict": gworst, "rows": grows}}, indent=1) + "\n",
                                   encoding="utf-8")
        return 1 if worst == "FAIL" or gworst == "FAIL" else 0
    if a.cmd == "build-ref":
        per = []
        for v in a.videos:
            print("measuring", Path(v).name, file=sys.stderr)
            st = measure(v, None, a.transcribe, a.whisper_model, _mask(a.mask), not a.no_flow)
            mm = re.match(r"fb_(\d+)", Path(v).stem)
            if mm:
                st["source"] = "https://www.facebook.com/reel/%s/" % mm.group(1)
            st.pop("file", None)        # no local paths in the committed file
            for k in ("word_gaps_s", "silence_gaps", "move_spans_s", "cut_times_s"):
                st.pop(k, None)
            per.append(st)
        out = {"what": "Mildly Elsewhere reference band for lookgate compare (Quality v5, method 3)",
               "note": a.note, "n": len(per), "rules": {"pass_z": PASS_Z, "fail_z_look": FAIL_Z},
               "band": band(per), "per_reel": per}
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        print("wrote", a.out, "(%d reels)" % len(per))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
