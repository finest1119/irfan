"""Scene-matched sound effects for every Page (WJH, ED, SME, DBT, KBD): cue sheet -> procedural SFX -> ducked mix.

Stdlib + numpy + ffmpeg only. Each kind prefers a REAL recorded sample from the CC0 / public-domain library
(pipeline/quality/sfx_library.json, audio in assets/sfx/, fetched by pipeline/quality/fetch_sfx.py) and falls back to
the seeded synthesis below when no sample is on disk. Choices are seeded, so a re-run is bit-identical.
env SFX_LIBRARY=0 = synthesis only; cue "source": "synth" | "<library id>" pins one cue; kind "file" + params.src
plays any local file.

Cue sheet (episode.json "sfx": {...} and/or a sidecar sfx.json next to episode.json; sidecar settings win,
"beds"/"cues" lists from both are concatenated):
  {
    "version": 1,
    "auto": true,                  # run the suggester and merge (manual cues with the same id replace auto ones)
    "disable": ["auto:hammer:2"],  # drop auto cues by id
    "duck_db": -8,                 # SFX gain while the voice speaks (sidechain style), -8 .. -12 typical
    "sub_cut_hz": 60,              # high-pass on the SFX stem (ME13 keeps little sub energy under speech)
    "min_margin_db": 8,            # guard: SFX stays this far under the voice in every 400 ms speech window
    "target_lufs": -14, "limit_dbfs": -2.0,
    "beds":  [cue, ...],           # long ambience per scene (default fades 0.6/0.8 s)
    "cues":  [cue, ...]            # spot effects
  }
  cue = {
    "id": "arms_close",            # optional, used for overrides
    "kind": "hydraulic",           # see KINDS
    "t": 4.95,                     # absolute seconds in the final video, OR anchor by beat/word:
    "beat": "flip", "word": "relight", "nth": 0, "offset": -0.05,
    "dur": 1.25,                   # seconds (default per kind)
    "gain_db": -12,                # level relative to the narration (0 dB = as loud as the voice, K-weighted RMS)
    "pan": 0.0,                    # -1..1, kept for stereo masters; WJH/SME/ED/DBT/KBD masters are mono today
    "fade": 0.02 | [in, out],      # raised-cosine fades in seconds
    "duck": 1.0,                   # 0..1 share of duck_db applied to this cue (beds 1.0, gap accents may use 0.5)
    "seed": 7, "params": {...}     # per-kind synthesis knobs (f0, count, interval, ...)
  }

CLI (run from the repo root):
  python pipeline/quality/sfx.py suggest EPISODE.json WORKDIR [--camera camera_speed.json] [-o sfx.json]
  python pipeline/quality/sfx.py mix EPISODE.json WORKDIR [--sheet sfx.json] [--voice WAV] --out-dir DIR
                                     [--video IN.mp4 --out-video OUT.mp4]
  python pipeline/quality/sfx.py audition KIND [--dur 2] -o kind.wav
  python pipeline/quality/sfx.py measure FILE
  python pipeline/quality/sfx.py refcheck FILE      # bed/gap/sub levels vs the 13 Mildly Elsewhere references
  python pipeline/quality/sfx.py --selftest

WORKDIR is the episode's output/<slug> folder (audio/timings.json, audio/voice_norm.wav, captions.json).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 48000
REF_RMS = 0.1                       # every synthesised sound is normalised to this K-weighted active RMS
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"


# ============================================================================ DSP helpers
def _n(dur):
    return max(1, int(round(dur * SR)))


def band(x, lo, hi, soft=0.35):
    """FFT band-pass with raised-cosine skirts of `soft` octaves (lo=0 -> low-pass, hi=None -> high-pass)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    with np.errstate(divide="ignore"):
        lf = np.log2(np.maximum(f, 1e-3))
    if lo and lo > 0:
        u = np.clip((lf - np.log2(lo)) / soft + 0.5, 0, 1)
        g *= 0.5 - 0.5 * np.cos(np.pi * u)
    if hi:
        u = np.clip((np.log2(hi) - lf) / soft + 0.5, 0, 1)
        g *= 0.5 - 0.5 * np.cos(np.pi * u)
    return np.fft.irfft(X * g, len(x))


def pink(n, rng):
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X /= np.sqrt(np.maximum(f, 20.0))
    y = np.fft.irfft(X, n)
    return y / (np.std(y) + 1e-12)


def brown(n, rng):
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X /= np.maximum(f, 20.0)
    y = np.fft.irfft(X, n)
    return y / (np.std(y) + 1e-12)


def white(n, rng):
    return rng.standard_normal(n)


def lfo(n, rate, rng, lo=0.0, hi=1.0):
    """Smooth random control signal (cosine-interpolated random points at `rate` Hz) in [lo, hi]."""
    k = max(2, int(n / SR * rate) + 3)
    pts = rng.uniform(0, 1, k)
    pos = np.arange(n) / SR * rate
    i = np.minimum(pos.astype(int), k - 2)
    u = pos - i
    w = 0.5 - 0.5 * np.cos(np.pi * u)
    return lo + (hi - lo) * (pts[i] * (1 - w) + pts[i + 1] * w)


def fades(n, fin, fout):
    e = np.ones(n)
    a, b = min(n, _n(fin)) if fin > 0 else 0, min(n, _n(fout)) if fout > 0 else 0
    if a:
        e[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    if b:
        e[n - b:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b)
    return e


def decay(n, tau, attack=0.002):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / tau)


def sweep_bank(noise, centre_hz, width_oct=0.9, lo=120, hi=9000, bands=14):
    """Time-varying band-pass: crossfade a log-spaced filter bank with Gaussian weights around centre_hz(t)."""
    cs = np.geomspace(lo, hi, bands)
    out = np.zeros_like(noise)
    lc = np.log2(np.maximum(centre_hz, 1.0))
    for c in cs:
        b = band(noise, c / 1.35, c * 1.35, soft=0.4)
        w = np.exp(-0.5 * ((lc - np.log2(c)) / (width_oct / 2.0)) ** 2)
        out += b * w
    return out


def modal(n, f0, ratios, taus, amps, rng, jitter=0.01):
    t = np.arange(n) / SR
    y = np.zeros(n)
    for r, tau, a in zip(ratios, taus, amps):
        f = f0 * r * (1 + rng.uniform(-jitter, jitter))
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    return y


def place(dst, src, at):
    a = int(round(at * SR))
    if a >= len(dst) or a + len(src) <= 0:
        return
    s0 = max(0, -a)
    a = max(0, a)
    m = min(len(dst) - a, len(src) - s0)
    dst[a:a + m] += src[s0:s0 + m]


def kweight(x):
    """Approximate ITU-R BS.1770 K-weighting (high-pass ~60 Hz + ~+4 dB shelf above 2 kHz)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    hp = (f / 60.0) ** 2 / (1 + (f / 60.0) ** 2)
    shelf = 1 + (10 ** (4 / 20) - 1) * (f / 1700.0) ** 2 / (1 + (f / 1700.0) ** 2)
    return np.fft.irfft(X * hp * shelf, len(x))


def frame_rms(x, win=0.4, hop=0.1):
    w, h = _n(win), _n(hop)
    if len(x) < w:
        x = np.pad(x, (0, w - len(x)))
    c = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    starts = np.arange(0, len(x) - w + 1, h)
    return np.sqrt(np.maximum((c[starts + w] - c[starts]) / w, 0)), starts


def active_rms(x, floor_db=-30.0):
    """K-weighted RMS over the 50 ms frames within `floor_db` of the loudest frame (gating like a loudness meter)."""
    r, _ = frame_rms(kweight(x), 0.05, 0.025)
    if not len(r) or r.max() <= 0:
        return 0.0
    keep = r[r >= r.max() * 10 ** (floor_db / 20)]
    return float(np.sqrt(np.mean(keep ** 2)))


def normalise(y):
    a = active_rms(y)
    return y * (REF_RMS / a) if a > 0 else y


# ============================================================================ the library of kinds
# Each synth: fn(dur, rng, p) -> float array (unnormalised). DEFAULTS: duration, gain_db vs voice, fades, role.
def k_whoosh(dur, rng, p):
    n = _n(dur)
    u = np.linspace(0, 1, n)
    peak = p.get("peak", 0.6)
    lo, top, end = p.get("lo", 250), p.get("hi", 2600), p.get("end", 500)
    centre = np.where(u < peak, lo * (top / lo) ** (u / peak), top * (end / top) ** ((u - peak) / (1 - peak)))
    env = np.where(u < peak, (u / peak) ** 2.2, np.exp(-4.0 * (u - peak) / (1 - peak)))
    y = sweep_bank(pink(n, rng) + 0.4 * white(n, rng), centre, width_oct=1.1)
    body = band(brown(n, rng), 60, 300) * 0.6           # a little air mass so it reads on a phone
    return (y + body) * env


def k_whip(dur, rng, p):
    q = dict(peak=0.45, lo=400, hi=4200, end=900)
    q.update(p)
    return k_whoosh(dur, rng, q)


def k_wind(dur, rng, p):
    n = _n(dur)
    centre = lfo(n, p.get("rate", 0.18), rng, p.get("lo", 280), p.get("hi", 900))
    gust = lfo(n, p.get("gust", 0.12), rng, 0.35, 1.0) ** 1.5
    y = sweep_bank(pink(n, rng), centre, width_oct=1.4, lo=100, hi=4000)
    whistle = band(white(n, rng), 1400, 2200, soft=0.15) * lfo(n, 0.3, rng, 0, 0.25)
    return (y + whistle) * gust


def k_air(dur, rng, p):
    n = _n(dur)
    return band(pink(n, rng), 80, 1500) * lfo(n, 0.08, rng, 0.6, 1.0)


def k_room(dur, rng, p):
    n = _n(dur)
    return band(brown(n, rng), 60, 500) + 0.25 * band(pink(n, rng), 300, 3000)


def k_waves(dur, rng, p):
    n = _n(dur)
    t = np.arange(n) / SR
    per = p.get("period", 7.0)
    ph = (t / per + rng.uniform()) % 1.0
    swell = np.where(ph < 0.55, (ph / 0.55) ** 2, np.exp(-5 * (ph - 0.55)))
    wash = band(pink(n, rng), 600, 8000) * swell ** 2
    body = band(brown(n, rng), 80, 900) * (0.3 + 0.7 * swell)
    return body + 0.8 * wash


def _bubbles(n, rng, rate, flo=350, fhi=1600, level=1.0):
    y = np.zeros(n)
    count = int(rate * n / SR)
    for _ in range(count):
        f = rng.uniform(flo, fhi)
        tau = 0.004 + 3.0 / f
        m = _n(tau * 5)
        t = np.arange(m) / SR
        s = np.sin(2 * np.pi * f * t * (1 + 0.8 * t / (tau * 5))) * np.exp(-t / tau) * rng.exponential(level)
        place(y, s, rng.uniform(0, n / SR))
    return y


def k_water_flow(dur, rng, p):
    n = _n(dur)
    flow = band(white(n, rng), 250, 5000) * lfo(n, p.get("chop", 14), rng, 0.3, 1.0)
    return 0.6 * flow + _bubbles(n, rng, p.get("bubbles", 60), level=0.5)


def k_rain(dur, rng, p):
    n = _n(dur)
    hiss = band(white(n, rng), 1500, 12000) * 0.35
    drops = np.zeros(n)
    dens = p.get("density", 250)
    idx = rng.integers(0, n, int(dens * n / SR))
    drops[idx] = rng.exponential(1.0, len(idx)) * rng.choice([-1, 1], len(idx))
    drops = band(drops, 1200, 9000) * 8
    return hiss + drops + 0.3 * band(pink(n, rng), 200, 1200)


def k_splash(dur, rng, p):
    n = _n(dur)
    burst = band(white(n, rng), 300, 7000) * decay(n, 0.12, 0.004)
    return burst + _bubbles(n, rng, 80, level=0.4) * np.linspace(1, 0, n) ** 2


def k_rumble(dur, rng, p):
    n = _n(dur)
    low = band(brown(n, rng), 25, 160)
    mid = band(brown(n, rng), 90, 450) * 0.7               # harmonic region phones can reproduce
    return (low + mid) * lfo(n, p.get("rate", 1.5), rng, 0.5, 1.0)


def _crackle(n, rng, dens):
    c = np.zeros(n)
    idx = rng.integers(0, n, int(dens * n / SR))
    c[idx] = rng.exponential(1.0, len(idx)) * rng.choice([-1, 1], len(idx))
    return band(c, 400, 6000)


def k_rocket_roar(dur, rng, p):
    n = _n(dur)
    core = band(brown(n, rng), 35, 500) * 1.2
    roar = band(pink(n, rng), 150, 3500) * (1 + 1.5 * np.abs(band(white(n, rng), 20, 90)))
    y = core + 0.7 * roar + 0.6 * _crackle(n, rng, p.get("crackle", 120)) * 6
    return y * fades(n, p.get("attack", 0.25), p.get("release", 0.6))   # ignition thump = separate "impact" cue


def k_crackle(dur, rng, p):
    n = _n(dur)
    return 4 * _crackle(n, rng, p.get("density", 40)) + 0.4 * band(pink(n, rng), 500, 3000)


def k_engine(dur, rng, p):
    n = _n(dur)
    rpm = p.get("rpm", 900)
    f = rpm / 60.0 * 2 * (1 + 0.02 * lfo(n, 2, rng, -1, 1))
    ph = np.cumsum(f) / SR
    pulses = np.maximum(0, np.sin(2 * np.pi * ph)) ** 6
    y = band(pulses + 0.15 * white(n, rng), 50, 1600)
    return y


def k_hydraulic(dur, rng, p):
    n = _n(dur)
    u = np.linspace(0, 1, n)
    f = p.get("f0", 170) * (1 + p.get("rise", 0.45) * np.sin(np.pi * np.minimum(u * 1.4, 1) / 2))
    ph = np.cumsum(f) / SR
    whine = sum(np.sin(2 * np.pi * k * ph) / k ** 1.2 for k in range(1, 8))
    y = band(whine, 120, 3000) * 0.5 + 0.25 * band(white(n, rng), 2500, 9000)
    y *= fades(n, 0.08, 0.15)
    if p.get("clunk", True):
        tail = k_metal_clank(0.5, rng, {"f0": 260, "decay": 0.5})
        place(y, 0.9 * tail / (np.abs(tail).max() + 1e-9) * np.abs(y).max(), max(0.0, dur - 0.06))
    return y


def k_metal_clank(dur, rng, p):
    n = _n(dur)
    d = p.get("decay", 1.0)
    y = modal(n, p.get("f0", 420), [1, 2.32, 4.25, 6.63, 9.38, 12.1],
              [0.45 * d, 0.3 * d, 0.2 * d, 0.13 * d, 0.08 * d, 0.05 * d], [1, .7, .55, .4, .3, .2], rng)
    click = band(white(n, rng), 1500, 9000) * decay(n, 0.004, 0.0005)
    return y + 1.5 * click


def _hit(n, rng, f_ring):
    click = band(white(n, rng), 1000, 7000) * decay(n, 0.003, 0.0003) * 2.5
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * 150 * t) * decay(n, 0.04)
    ring = modal(n, f_ring, [1, 2.7, 5.1], [0.12, 0.06, 0.03], [0.6, 0.4, 0.2], rng)
    return click + thud + ring


def k_hammer(dur, rng, p):
    n = _n(dur)
    y = np.zeros(n)
    count, gap = p.get("count", 3), p.get("interval", 0.42)
    for i in range(count):
        h = _hit(_n(0.35), rng, p.get("f0", 820)) * rng.uniform(0.8, 1.0)
        place(y, h, i * gap)
    return y


def k_click(dur, rng, p):
    n = _n(dur)
    y = np.zeros(n)
    for i in range(p.get("count", 1)):
        m = _n(0.03)
        s = band(white(m, rng), 2000, 9000) * decay(m, 0.002, 0.0002) + 0.3 * modal(m, 1800, [1], [0.006], [1], rng)
        place(y, s, i * p.get("interval", 0.12))
    return y


def k_hiss(dur, rng, p):
    n = _n(dur)
    return band(white(n, rng), p.get("lo", 2500), 13000) * fades(n, 0.03, min(0.3, dur / 3))


def k_crowd(dur, rng, p):
    n = _n(dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for v in range(p.get("voices", 14)):
        src = pink(n, rng)
        f1 = lfo(n, 2.5, rng, 350, 900)
        f2 = lfo(n, 2.0, rng, 1100, 2400)
        voice = sweep_bank(src, f1, 0.5, 150, 4000, 10) + 0.6 * sweep_bank(src, f2, 0.5, 150, 4000, 10)
        syl = np.maximum(0, np.sin(2 * np.pi * rng.uniform(3, 6) * t + rng.uniform(0, 6))) ** 2
        phrase = lfo(n, 0.4, rng, 0, 1) > 0.35
        y += voice * syl * phrase * rng.uniform(0.5, 1.0)
    return y


def k_beep(dur, rng, p):
    n = _n(dur)
    y = np.zeros(n)
    f = p.get("f0", 1000)
    for i in range(p.get("count", 2)):
        m = _n(p.get("len", 0.12))
        t = np.arange(m) / SR
        s = (np.sin(2 * np.pi * f * t) + 0.15 * np.sin(2 * np.pi * 3 * f * t)) * fades(m, 0.005, 0.01)
        place(y, s, i * p.get("interval", 0.25))
    return y


def k_impact(dur, rng, p):
    n = _n(dur)
    t = np.arange(n) / SR
    fhi, flo = p.get("f_hi", 120), p.get("f_lo", 42)
    f = flo + (fhi - flo) * np.exp(-t / 0.08)
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * decay(n, 0.3, 0.002)
    harm = band(thump, 0, 400) + 0.5 * np.sin(4 * np.pi * np.cumsum(f) / SR) * decay(n, 0.12)
    crack = band(white(n, rng), 200, 4000) * decay(n, 0.03, 0.001)
    return harm + 0.8 * crack


def k_riser(dur, rng, p):
    n = _n(dur)
    u = np.linspace(0, 1, n)
    centre = 300 * (6000 / 300) ** u
    y = sweep_bank(pink(n, rng), centre, 1.0)
    tone = np.sin(2 * np.pi * np.cumsum(200 * 4 ** u) / SR) * 0.3
    return (y + tone) * u ** 2


def k_hum(dur, rng, p):
    n = _n(dur)
    t = np.arange(n) / SR
    f0 = p.get("f0", 100)
    y = sum(np.sin(2 * np.pi * f0 * k * t + rng.uniform(0, 6)) / k for k in range(1, 7))
    return y + 0.5 * band(pink(n, rng), 100, 1200)



def k_machinery(dur, rng, p):
    return k_engine(dur, rng, dict({"rpm": 600}, **p)) + 0.6 * k_hum(dur, rng, dict({"f0": 60}, **p))


def k_traffic(dur, rng, p):
    n = _n(dur)
    y = 0.8 * band(brown(n, rng), 60, 900) * lfo(n, 0.15, rng, 0.5, 1.0)
    for _ in range(max(1, int(dur / 3))):                    # passing cars: band swells
        c = _n(min(dur, 2.5))
        s = band(pink(c, rng), 150, 3000) * np.hanning(c) * rng.uniform(0.6, 1.2)
        place(y, s, rng.uniform(0, max(0.0, dur - 2.5)))
    return y


def k_birds(dur, rng, p):
    n = _n(dur)
    y = 0.15 * band(pink(n, rng), 300, 4000)
    for _ in range(max(1, int(dur * 1.5))):
        m = _n(rng.uniform(0.05, 0.15))
        t = np.arange(m) / SR
        f = rng.uniform(2500, 5000) * (1 + 0.3 * np.sin(2 * np.pi * rng.uniform(15, 40) * t))
        place(y, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(m) * rng.uniform(0.3, 1.0), rng.uniform(0, dur))
    return y


def k_footsteps(dur, rng, p):
    return k_hammer(dur, rng, dict({"count": max(1, int(dur / 0.5)), "interval": 0.5, "f0": 260}, **p))


def k_door(dur, rng, p):
    return k_impact(dur, rng, p) + 0.5 * k_click(dur, rng, p)


def k_creak(dur, rng, p):
    n = _n(dur)
    t = np.arange(n) / SR
    f = p.get("f0", 180) * (1 + 0.25 * lfo(n, 1.5, rng, -1, 1))
    pulses = (np.sin(2 * np.pi * np.cumsum(f) / SR) > 0.97).astype(float)
    return band(pulses + 0.05 * white(n, rng), 200, 3000) * np.hanning(n) ** 0.3 + 0 * t


def k_buzz(dur, rng, p):
    n = _n(dur)
    t = np.arange(n) / SR
    f0 = p.get("f0", 120)
    return np.sign(np.sin(2 * np.pi * f0 * t)) * 0.3 + 0.2 * band(white(n, rng), 2000, 6000) * lfo(n, 8, rng, 0, 1)


KINDS = {
    # kind:          (synth, default dur, default gain_db vs voice, fade in/out, role)
    "whoosh":        (k_whoosh, 1.2, -14, (0.0, 0.05), "spot"),
    "whip":          (k_whip, 0.35, -15, (0.0, 0.03), "spot"),
    "wind":          (k_wind, 8.0, -24, (0.6, 0.8), "bed"),
    "air":           (k_air, 8.0, -26, (0.8, 0.8), "bed"),
    "room":          (k_room, 8.0, -28, (0.8, 0.8), "bed"),
    "waves":         (k_waves, 8.0, -24, (0.8, 0.8), "bed"),
    "water_flow":    (k_water_flow, 4.0, -22, (0.3, 0.5), "bed"),
    "rain":          (k_rain, 8.0, -23, (0.6, 0.8), "bed"),
    "crowd_murmur":  (k_crowd, 6.0, -26, (0.8, 0.8), "bed"),
    "hum":           (k_hum, 8.0, -28, (0.6, 0.6), "bed"),
    "rumble":        (k_rumble, 3.0, -16, (0.3, 0.6), "spot"),
    "rocket_roar":   (k_rocket_roar, 4.0, -13, (0.2, 0.6), "spot"),
    "crackle":       (k_crackle, 3.0, -22, (0.3, 0.5), "spot"),
    "engine":        (k_engine, 3.0, -20, (0.3, 0.4), "spot"),
    "hydraulic":     (k_hydraulic, 1.2, -16, (0.05, 0.1), "spot"),
    "metal_clank":   (k_metal_clank, 1.0, -12, (0.0, 0.1), "spot"),
    "hammer":        (k_hammer, 1.4, -11, (0.0, 0.05), "spot"),
    "click":         (k_click, 0.2, -16, (0.0, 0.01), "spot"),
    "pressure_hiss": (k_hiss, 1.0, -20, (0.03, 0.2), "spot"),
    "beep":          (k_beep, 0.6, -18, (0.0, 0.01), "spot"),
    "splash":        (k_splash, 1.2, -13, (0.0, 0.2), "spot"),
    "impact":        (k_impact, 0.8, -11, (0.0, 0.1), "spot"),
    "riser":         (k_riser, 2.0, -20, (0.2, 0.02), "spot"),
    # added 1 Dec 2026 with the real-sample library; these synth fallbacks are rough stand-ins (samples preferred)
    "machinery":     (k_machinery, 8.0, -26, (0.6, 0.8), "bed"),
    "traffic":       (k_traffic, 8.0, -26, (0.8, 0.8), "bed"),
    "birds":         (k_birds, 8.0, -28, (0.8, 0.8), "bed"),
    "footsteps":     (k_footsteps, 2.0, -18, (0.0, 0.05), "spot"),
    "door":          (k_door, 1.0, -14, (0.0, 0.1), "spot"),
    "metal_creak":   (k_creak, 1.5, -18, (0.1, 0.2), "spot"),
    "liquid_pour":   (k_water_flow, 2.5, -20, (0.2, 0.4), "spot"),
    "electrical_buzz": (k_buzz, 2.0, -24, (0.1, 0.2), "spot"),
}
BED_KINDS = [k for k, v in KINDS.items() if v[4] == "bed"]


def synth(kind, dur, seed=0, params=None):
    if kind not in KINDS:
        raise KeyError("unknown SFX kind %r (have: %s)" % (kind, ", ".join(sorted(KINDS))))
    rng = np.random.default_rng(seed)
    y = KINDS[kind][0](float(dur), rng, dict(params or {}))
    y = np.nan_to_num(np.asarray(y, dtype=np.float64))[:_n(dur)]
    if len(y) < _n(dur):
        y = np.pad(y, (0, _n(dur) - len(y)))
    return normalise(y)


# ============================================================================ real recorded samples (CC0 / public domain)
# Irfan, 1 Dec 2026: prefer REAL recordings from a free commercial-safe library; synthesis is the fallback when a
# kind has no sample on disk or a source is blocked. The library list is pipeline/quality/sfx_library.json (committed);
# the audio lives in assets/sfx/<source>/ (git-ignored) and is fetched by pipeline/quality/fetch_sfx.py.
#   env SFX_LIBRARY=0          -> synthesis only (old behaviour, bit-identical to the v1 demo)
#   env SFX_LIBRARY_DIR=DIR    -> library audio folder (default <repo>/assets/sfx)
#   cue "source": "synth"      -> force synthesis for one cue;  "source": "<library id>" -> that exact sample
#   cue {"kind": "file", "src": "assets/sfx/x.wav"} -> any local file (path relative to the repo root)
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIBRARY_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx_library.json")
_LIB = {}
_DECODED = {}


def library_dir():
    return os.environ.get("SFX_LIBRARY_DIR") or os.path.join(REPO_ROOT, "assets", "sfx")


def library_enabled():
    return os.environ.get("SFX_LIBRARY", "1").strip().lower() not in ("0", "off", "false", "no")


def load_library(path=None):
    """{kind: [entry, ...]} for library files that are present on disk (size-checked; sha256 is checked by fetch_sfx).
    Entries are sorted by id so a seeded choice never depends on directory order."""
    path = path or LIBRARY_JSON
    key = (path, library_dir())
    if key in _LIB:
        return _LIB[key]
    out = {}
    if os.path.exists(path):
        for e in json.load(open(path)).get("files", []):
            f = os.path.join(library_dir(), e["path"])
            if not (os.path.isfile(f) and (not e.get("bytes") or os.path.getsize(f) == e["bytes"])):
                continue
            e = dict(e, abspath=f)
            for k in e.get("kinds", []):
                out.setdefault(k, []).append(e)
    for k in out:
        out[k].sort(key=lambda e: e["id"])
    _LIB[key] = out
    return out


def _decoded(f):
    if f not in _DECODED:
        y = read_audio(f)
        y = y - np.mean(y) if len(y) else y
        _DECODED[f] = y
    return _DECODED[f]


def _xfade_loop(src, n, rng, xf):
    """Loop src to n samples from a random start, joining with equal-power crossfades of xf samples."""
    if len(src) >= n + 1:
        a = int(rng.integers(0, len(src) - n))
        return src[a:a + n].copy()
    xf = int(min(xf, len(src) // 3))
    out = np.zeros(n)
    pos = 0
    start = int(rng.integers(0, max(1, len(src) // 2)))
    seg = src[start:]
    while pos < n:
        k = min(xf, pos)                          # overlap with the tail already written
        m = min(len(seg), n - pos + k)
        piece = seg[:m]
        if k:
            wk = np.linspace(0, np.pi / 2, k)
            out[pos - k:pos] = out[pos - k:pos] * np.cos(wk) + piece[:k] * np.sin(wk)
        out[pos:pos + m - k] = piece[k:m]
        pos += m - k
        seg = src
    return out[:n]


def _repitch(y, cents):
    if abs(cents) < 1 or len(y) < 4:
        return y
    r = 2 ** (cents / 1200.0)                 # >1 = higher and shorter (tape-style)
    idx = np.arange(0, len(y) - 1, r)
    return np.interp(idx, np.arange(len(y)), y)


SUSTAINED = {"rocket_roar", "engine", "crackle", "rumble", "pressure_hiss", "water_flow", "liquid_pour",
             "electrical_buzz", "wind", "rain", "waves", "machinery", "traffic", "hum", "crowd_murmur", "riser"}


def _sample(entry, dur, rng, p, role, sustain=False):
    """Render one library sample to dur seconds: beds loop/trim with crossfades, spots play from the onset
    (repeated for params count/interval, e.g. hammer hits). Small seeded pitch (+/-60 cents) and gain variation."""
    src = _decoded(entry["abspath"])
    trim = entry.get("trim")                      # optional [start, end] seconds of the useful part
    if trim:
        src = src[_n(trim[0]):_n(trim[1]) if trim[1] else None]
    if not len(src):
        return None
    cents = float(p.get("cents", rng.uniform(-60, 60)))
    src = _repitch(src, cents)
    n = _n(dur)
    if role == "bed":
        y = _xfade_loop(src, n, rng, _n(0.5))
    elif sustain and int(p.get("count", 1)) <= 1:
        env = np.abs(src)
        on = int(np.argmax(env > (env.max() or 1.0) * 10 ** (-30 / 20)))
        body = src[on:]
        if len(body) >= n:
            y = body[:n].copy()
        else:                                     # keep the attack at the cue time, loop the rest with a crossfade
            xf = min(_n(0.3), len(body) // 3)
            rest = _xfade_loop(src, n - len(body) + xf, rng, _n(0.3))
            y = np.zeros(n)
            y[:len(body)] = body
            if xf:
                w = np.linspace(0, np.pi / 2, xf)
                y[len(body) - xf:len(body)] = body[-xf:] * np.cos(w) + rest[:xf] * np.sin(w)
            y[len(body):] = rest[xf:xf + n - len(body)]
    else:
        # start at the onset (first point within 30 dB of the peak), so the hit lands on the cue time
        env = np.abs(src)
        pk = env.max() or 1.0
        on = int(np.argmax(env > pk * 10 ** (-30 / 20)))
        hit = src[max(0, on - _n(0.004)):]
        y = np.zeros(n)
        count, gap = int(p.get("count", 1)), float(p.get("interval", 0.42))
        for i in range(max(1, count)):
            place(y, hit[:n] * (rng.uniform(0.8, 1.0) if count > 1 else 1.0), i * gap)
        y *= fades(n, 0.0, min(0.05, dur / 4))
    return y * 10 ** (rng.uniform(-1.0, 1.0) / 20)


def render_sound(kind, dur, seed=0, params=None, role=None, source=None):
    """Library sample when one exists for this kind (seeded choice), else synthesis. Returns (normalised y, label)."""
    p = dict(params or {})
    rng = np.random.default_rng(seed)
    role = role or (KINDS[kind][4] if kind in KINDS else "spot")
    if kind == "file":
        f = p.get("src") or source
        f = f if os.path.isabs(f) else os.path.join(REPO_ROOT, f)
        entry = {"abspath": f, "id": "file:" + os.path.basename(f)}
        y = _sample(entry, float(dur), rng, p, role)
        return normalise(_fit(y, dur)), entry["id"]
    if source != "synth" and library_enabled():
        pool = load_library().get(kind, [])
        if source and source != "synth":
            pool = [e for e in pool if e["id"] == source] or pool
        if role == "bed":
            pool = [e for e in pool if e.get("dur", 0) >= 4.0] or pool
        if pool:
            e = pool[int(rng.integers(0, len(pool)))]
            if kind == "hammer":                      # same rhythm as the synth: 3 strikes 0.42 s apart
                p.setdefault("count", 3), p.setdefault("interval", 0.42)
            elif kind in ("click", "beep"):           # synth repeat spacing for count > 1
                p.setdefault("interval", 0.12 if kind == "click" else 0.25)
            elif kind == "footsteps" and e.get("dur", 9) < 1.0:
                p.setdefault("count", max(1, int(float(dur) / 0.5))), p.setdefault("interval", 0.5)
            try:
                y = _sample(e, float(dur), rng, p, role, sustain=kind in SUSTAINED)
            except (subprocess.CalledProcessError, OSError, ValueError) as ex:
                print("[sfx] library sample %s unreadable (%s); using synthesis" % (e["id"], ex))
                y = None
            if y is not None and active_rms(_fit(y, dur)) > 0:
                return normalise(_fit(y, dur)), e["id"]
    if kind not in KINDS:
        raise KeyError("unknown SFX kind %r (have: %s)" % (kind, ", ".join(sorted(KINDS))))
    return synth(kind, dur, seed, params), "synth"


def _fit(y, dur):
    n = _n(dur)
    y = np.nan_to_num(np.asarray(y, dtype=np.float64))[:n]
    return np.pad(y, (0, n - len(y))) if len(y) < n else y


# ============================================================================ audio I/O + loudness
def read_audio(path):
    """Decode any audio/video file to mono float64 at SR via ffmpeg."""
    out = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).astype(np.float64)


def write_wav(path, x, bits=24):
    x = np.clip(x, -1.0, 1.0)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(bits // 8)
        w.setframerate(SR)
        if bits == 16:
            w.writeframes((x * 32767).astype("<i2").tobytes())
        else:
            v = (x * 8388607).astype("<i4")
            b = np.frombuffer(v.tobytes(), dtype=np.uint8).reshape(-1, 4)[:, :3]
            w.writeframes(b.tobytes())


def measure(path):
    """Integrated loudness, true peak and LRA from ffmpeg ebur128 (same filter qc_full.py uses)."""
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true:framelog=quiet",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr
    def last(pat):
        m = re.findall(pat, txt)
        return float(m[-1]) if m else None
    return {"lufs": last(r"I:\s+(-?[\d.]+) LUFS"), "true_peak_dbfs": last(r"Peak:\s+(-?[\d.]+) dBFS"),
            "lra": last(r"LRA:\s+(-?[\d.]+) LU")}


def measure_array(x):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "m.wav")
        write_wav(p, x)
        return measure(p)


# ============================================================================ timing (beats, words) + cue resolution
class Timeline:
    def __init__(self, workdir=None, episode=None, total=None):
        self.beats, self.words, self.total = [], [], total
        if workdir and os.path.exists(os.path.join(workdir, "audio", "timings.json")):
            tm = json.load(open(os.path.join(workdir, "audio", "timings.json")))
            self.beats, self.total = tm["beats"], tm.get("total", total)
        cp = os.path.join(workdir or "", "captions.json")
        if workdir and os.path.exists(cp):
            self.words = json.load(open(cp)).get("words", [])
        if not self.words and episode and self.beats:          # estimate word times from the beat text
            for b, eb in zip(self.beats, episode.get("beats", [])):
                toks = eb.get("text", "").split()
                a, z = b.get("speech_start", b["start"]), b.get("speech_end", b["end"])
                for i, w in enumerate(toks):
                    self.words.append({"word": w, "norm": re.sub(r"[^\w]", "", w.lower()),
                                       "start": a + (z - a) * i / max(1, len(toks)), "beat": b["id"]})

    def beat(self, bid):
        for b in self.beats:
            if b["id"] == bid:
                return b
        raise KeyError("beat %r not in timings" % bid)

    def word(self, bid, word, nth=0):
        w = word.lower()
        hits = [x for x in self.words if (bid is None or x.get("beat") == bid) and x["norm"].startswith(w)]
        return hits[nth]["start"] if len(hits) > nth else None

    def resolve(self, cue):
        """Absolute start time of a cue (t | beat+word | beat(+offset))."""
        off = float(cue.get("offset", 0.0))
        if "t" in cue:
            return float(cue["t"]) + off
        if "word" in cue:
            t = self.word(cue.get("beat"), cue["word"], int(cue.get("nth", 0)))
            if t is None:
                raise KeyError("word %r not found in beat %r" % (cue["word"], cue.get("beat")))
            return t + off
        if "beat" in cue:
            return self.beat(cue["beat"])["start"] + off
        raise KeyError("cue needs t, word or beat: %r" % cue)


# ============================================================================ suggester
# keyword (regex, matched on normalised words; English + Bahasa Malaysia) -> kind. Order = priority.
SPOT_RULES = [
    ("rocket_roar", r"^(engines?|relight\w*|thrust|rocket\w*|liftoff|launch\w*|enjin|roket|pelancaran|jet)$"),
    ("hammer",      r"^(hammer\w*|nail\w*|pound\w*|tukul|paku|ketuk\w*)$"),
    ("metal_clank", r"^(clamp\w*|latch\w*|bolt\w*|steel|metal|chopsticks|besi|logam|kunci|pins?)$"),
    ("hydraulic",   r"^(arms?|hinge\w*|crane\w*|motor\w*|robot\w*|piston\w*|lift\w*|flaps?|kren|engsel|lengan)$"),
    ("splash",      r"^(splash\w*|splashdown|plunge\w*|percik\w*|terjun)$"),
    ("rain",        r"^(rain\w*|drizzle|downpour|hujan)$"),
    ("water_flow",  r"^(water|flow\w*|pipes?|taps?|drain\w*|pour\w*|river\w*|stream\w*|longkang|paip|alir\w*|sungai)$"),
    ("rumble",      r"^(earthquake\w*|quake\w*|thunder\w*|rumbl\w*|tremor\w*|shak\w*|avalanche|gempa|guruh|gegar\w*)$"),
    ("impact",      r"^(crash\w*|impact\w*|slam\w*|collid\w*|hits?|smash\w*|settles?|caught|catch|hentak\w*|langgar|hempas\w*)$"),
    ("pressure_hiss", r"^(hiss\w*|steam|pressure|valves?|vents?|gas|wap|tekanan|injap)$"),
    ("beep",        r"^(alarms?|warning|beeps?|alerts?|scanner\w*|sirens?|amaran|penggera|bip)$"),
    ("click",       r"^(click\w*|switch\w*|buttons?|ticks?|snap\w*|klik|suis|butang)$"),
    ("crackle",     r"^(glow\w*|fire|flames?|burn\w*|plasma|heat|api|bara|panas)$"),
    ("whoosh",      r"^(falls?|falling|swings?|swoop\w*|rush\w*|zoom\w*|dives?|flies|fly|flying|whips?|jatuh|terbang|laju)$"),
    ("engine",      r"^(cars?|trucks?|bus|buses|trains?|traffic|kereta|lori|bas|keretapi|motosikal)$"),
]
BED_RULES = [
    ("rain",         r"^(rain\w*|storm\w*|monsoon|hujan|ribut|banjir)$"),
    ("waves",        r"^(ocean|sea|beach|coast\w*|tides?|waves?|surf|laut|pantai|ombak)$"),
    ("water_flow",   r"^(water|river\w*|drain\w*|pipes?|flood\w*|paip|longkang|sungai|air)$"),
    ("wind",         r"^(wind\w*|air|sky|skydiver\w*|orbit|altitude|gust\w*|breeze|angin|langit)$"),
    ("crowd_murmur", r"^(crowd\w*|people|fans|voters?|market\w*|protest\w*|audience|stadium|orang|pengundi|pasar|penonton)$"),
    ("hum",          r"^(factory|machines?|server\w*|warehouse|conveyor\w*|kilang|mesin|aircond|aircon)$"),
]
PAGE_DEFAULT_BED = {"WJH": "air", "SME": "room", "ED": "room", "DBT": "air", "KBD": "room"}
MIN_GAP = {"spot": 1.6}            # same kind not re-fired within this many seconds
MAX_SPOTS_PER_BEAT = 4


PAGE_HASHTAGS = {"#WHATJUSTHAPPENED": "WJH", "#SELFMADEENGINEER": "SME", "#EVERYDAYDECODED": "ED",
                 "#BEYONDMEASURE": "ED", "#DIBELAKANGTABIR": "DBT", "#KITABUATDIA": "KBD"}
PAGE_PATHS = [("di-belakang-tabir", "DBT"), ("kita-buat-dia", "KBD"), ("page2", "SME"), ("page3", "ED")]


def _page_of(ep, ep_path=None):
    """Page code: episode "page" key, else the Page hashtag, else the folder (page2 SME, page3 ED, page4 BM), else WJH."""
    if ep.get("page"):
        return str(ep["page"]).upper()
    for h in ep.get("hashtags", []):
        if str(h).upper() in PAGE_HASHTAGS:
            return PAGE_HASHTAGS[str(h).upper()]
    path = (ep_path or "").replace("\\", "/")
    for frag, code in PAGE_PATHS:
        if frag in path:
            return code
    return "WJH"


def suggest(ep, tl, camera_speed=None, whips=None, ep_path=None):
    """Propose beds (one per beat, merged when consecutive beats share a kind) + spot cues at keyword words,
    + whooshes at camera whips. Builders override by id in sfx.json."""
    beds, cues = [], []
    page = _page_of(ep, ep_path)
    default_bed = PAGE_DEFAULT_BED.get(page, "air")
    for b in tl.beats:
        words = [w for w in tl.words if w.get("beat") == b["id"]]
        eb = next((x for x in ep.get("beats", []) if x.get("id") == b["id"]), {})
        hint = eb.get("sfx_bed") or (eb.get("shot", {}).get("params", {}) or {}).get("sfx_bed")
        kind = hint
        if not kind:
            score = {}
            for w in words:
                for k, rx in BED_RULES:
                    if re.match(rx, w["norm"]):
                        score[k] = score.get(k, 0) + 1
                        break
            kind = max(score, key=score.get) if score else default_bed
        if beds and beds[-1]["kind"] == kind and abs(beds[-1]["t"] + beds[-1]["dur"] - b["start"]) < 0.05:
            beds[-1]["dur"] = round(b["end"] - beds[-1]["t"], 3)
        else:
            beds.append({"id": "auto:bed:%s" % b["id"], "kind": kind, "t": round(b["start"], 3),
                         "dur": round(b["end"] - b["start"], 3), "gain_db": KINDS[kind][2], "seed": len(beds) + 1})
        last, n = {}, 0
        for w in words:
            for k, rx in SPOT_RULES:
                if re.match(rx, w["norm"]):
                    if w["start"] - last.get(k, -99) < MIN_GAP["spot"] or n >= MAX_SPOTS_PER_BEAT:
                        break
                    last[k] = w["start"]
                    n += 1
                    cues.append({"id": "auto:%s:%s:%d" % (k, b["id"], n), "kind": k, "t": round(w["start"] - 0.05, 3),
                                 "dur": KINDS[k][1], "gain_db": KINDS[k][2], "seed": 100 + len(cues),
                                 "why": "word '%s' in %s" % (w["word"], b["id"])})
                    break
    # camera whips: explicit list, or SME/ED oneshot camera_speed.json whoosh cues (frame based)
    wl = list(whips or [])
    if camera_speed:
        cs = json.load(open(camera_speed)) if isinstance(camera_speed, str) else camera_speed
        fps = float(cs.get("fps", 30))
        for wh in cs.get("whoosh", []):
            wl.append({"t": (wh["f"] - 1) / fps, "dur": max(0.25, wh.get("frames", 8) / fps),
                       "gain_db": wh.get("gain_db", -20)})
    for i, wh in enumerate(wl):
        d = float(wh.get("dur", 0.4))
        kind = "whip" if d < 0.6 else "whoosh"
        cues.append({"id": "auto:whip:%d" % i, "kind": kind, "t": round(float(wh["t"]) - 0.6 * d, 3),
                     "dur": round(d * 1.4, 3), "gain_db": wh.get("gain_db", KINDS[kind][2]), "seed": 300 + i,
                     "why": "camera whip"})
    return {"version": 1, "auto": False, "page": page, "duck_db": -8, "min_margin_db": 8, "sub_cut_hz": 60,
            "target_lufs": -14, "limit_dbfs": -2.0, "beds": beds, "cues": cues}


def load_sheet(ep_path, workdir, sheet_path=None, camera_speed=None):
    """Merge episode.json "sfx" with the sidecar sheet; run the suggester when "auto": true."""
    ep = json.load(open(ep_path))
    sheet = dict(ep.get("sfx") or {})
    side = sheet_path or os.path.join(os.path.dirname(ep_path), "sfx.json")
    if os.path.exists(side):
        s2 = json.load(open(side))
        for k, v in s2.items():
            if k in ("beds", "cues"):
                sheet[k] = list(sheet.get(k, [])) + list(v)
            else:
                sheet[k] = v
    if sheet.get("auto"):
        tl = Timeline(workdir, ep)
        auto = suggest(ep, tl, camera_speed, ep_path=ep_path)
        dis = set(sheet.get("disable", []))
        for key in ("beds", "cues"):
            manual = sheet.get(key, [])
            ids = {c.get("id") for c in manual if c.get("id")}
            sheet[key] = [c for c in auto[key] if c["id"] not in dis and c["id"] not in ids] + manual
        for k, v in auto.items():
            sheet.setdefault(k, v)
    return ep, sheet


# ============================================================================ mixer
def voice_activity(voice, floor_db=-32.0, hold=0.15, attack=0.04, release=0.30):
    """0..1 envelope that is 1 while the narrator speaks (10 ms frames, hold + attack/release smoothing)."""
    hop = _n(0.01)
    nfr = int(np.ceil(len(voice) / hop))
    pad = np.pad(voice, (0, nfr * hop - len(voice)))
    r = np.sqrt(np.mean(pad.reshape(nfr, hop) ** 2, axis=1))
    ref = active_rms(voice) or 1e-9
    on = (r > ref * 10 ** (floor_db / 20)).astype(float)
    h = int(hold / 0.01)
    if h:
        on = np.convolve(on, np.ones(2 * h + 1), "same") > 0
    on = on.astype(float)
    a, rl = np.exp(-0.01 / attack), np.exp(-0.01 / release)
    env = np.zeros(nfr)
    s = 0.0
    for i, v in enumerate(on):
        c = a if v > s else rl
        s = c * s + (1 - c) * v
        env[i] = s
    return np.repeat(env, hop)[:len(voice)]


def render_stem(sheet, tl, n, ref_level):
    """Sum every bed/cue into per-duck-share stems. Returns {duck_share: array}."""
    stems = {}
    for role in ("beds", "cues"):
        for c in sheet.get(role, []):
            kind = c["kind"]
            spec = KINDS.get(kind) or (None, 1.0, -14, (0.0, 0.05), "bed" if role == "beds" else "spot")
            t0 = tl.resolve(c)
            dur = float(c.get("dur", spec[1]))
            fd = c.get("fade", spec[3])
            fin, fout = (fd, fd) if isinstance(fd, (int, float)) else fd
            seed = int(c.get("seed", int(hashlib.md5(json.dumps(c, sort_keys=True).encode()).hexdigest()[:6], 16)))
            y, src = render_sound(kind, dur, seed, c.get("params"), role="bed" if role == "beds" else "spot",
                                  source=c.get("source"))
            c["_src"] = src                                   # library id or "synth" (reported in sfx_resolved/stats)
            y = y * fades(_n(dur), float(fin), float(fout))
            y *= (ref_level / REF_RMS) * 10 ** (float(c.get("gain_db", spec[2])) / 20)
            share = float(c.get("duck", 1.0))
            stems.setdefault(share, np.zeros(n))
            place(stems[share], y, t0)
    return stems


def guard(sfx, voice, act, margin_db):
    """Keep the SFX stem >= margin_db under the voice in every 400 ms window while the voice is active,
    and never above the voice level in gaps. Returns (gain curve, frames corrected)."""
    kv, ks = kweight(voice), kweight(sfx)
    rv, st = frame_rms(kv, 0.4, 0.1)
    rs, _ = frame_rms(ks, 0.4, 0.1)
    ref = active_rms(voice)
    g = np.ones(len(rv))
    for i in range(len(rv)):
        speaking = rv[i] >= ref * 10 ** (SPEECH_FLOOR_DB / 20)
        lim = rv[i] * 10 ** (-margin_db / 20) if speaking else ref * 10 ** (-2 / 20)
        if rs[i] > lim > 0:
            g[i] = lim / rs[i]
    fixed = int((g < 0.999).sum())
    # min-filter then smooth so the correction covers the whole window and never clicks
    g = np.array([g[max(0, i - 2):i + 3].min() for i in range(len(g))])
    centres = st + _n(0.2)
    curve = np.interp(np.arange(len(sfx)), centres, g, left=g[0] if len(g) else 1, right=g[-1] if len(g) else 1)
    k = _n(0.05)
    curve = np.convolve(curve, np.ones(k) / k, "same")
    return curve, fixed


SPEECH_FLOOR_DB = -15.0          # a 400 ms window counts as speech when the voice is within 15 dB of its active level


def speech_margins(voice, sfx, act=None):
    """Voice-minus-SFX level (dB, K-weighted, 400 ms windows) in every window where the narrator is speaking."""
    kv, ks = kweight(voice), kweight(sfx)
    rv, st = frame_rms(kv, 0.4, 0.1)
    rs, _ = frame_rms(ks, 0.4, 0.1)
    m = []
    ref = active_rms(voice)
    for i in range(len(rv)):
        if rv[i] >= ref * 10 ** (SPEECH_FLOOR_DB / 20) and rs[i] > 1e-7:
            m.append(20 * np.log10(rv[i] / rs[i]))
    return np.array(m)


def limit(x, limit_dbfs):
    """Final level: ffmpeg alimiter (same family as the house voice path), 4x oversampled for true peak."""
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, "a.wav"), os.path.join(td, "b.wav")
        write_wav(a, np.clip(x, -4, 4) / 4, bits=24)                 # headroom carrier; gain restored below
        lim = 10 ** (limit_dbfs / 20)
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", a, "-af",
                        "volume=4,aresample=192000,alimiter=limit=%.4f:attack=2:release=80:level=false,"
                        "aresample=%d" % (lim, SR), "-c:a", "pcm_f32le", b], check=True)
        return read_audio(b)


def mix(voice, sheet, tl, verbose=True):
    n = len(voice)
    ref = active_rms(voice)
    act = voice_activity(voice)
    duck_db = float(sheet.get("duck_db", -8))
    stems = render_stem(sheet, tl, n, ref)
    sfx = np.zeros(n)
    for share, s in stems.items():
        sfx += s * 10 ** (duck_db * share * act / 20)
    cut = float(sheet.get("sub_cut_hz", 60))       # ME13: their sub band under speech is ~10 dB below our first demo
    if cut > 0:
        sfx = band(sfx, cut, None, soft=0.5)
    curve, fixed = guard(sfx, voice, act, float(sheet.get("min_margin_db", 8)))
    sfx *= curve
    target, lim = float(sheet.get("target_lufs", -14)), float(sheet.get("limit_dbfs", -2.0))
    out = voice + sfx
    gain = target - measure_array(out)["lufs"]
    for _ in range(4):                       # gain + limiter, re-measure, correct (house pattern)
        y = limit(out * 10 ** (gain / 20), lim)
        got = measure_array(y)["lufs"]
        if abs(got - target) <= 0.15:
            break
        gain += target - got
    margins = speech_margins(voice, sfx, act)
    stats = {
        "cues": len(sheet.get("cues", [])), "beds": len(sheet.get("beds", [])),
        "duck_db": duck_db, "guard_frames_corrected": fixed,
        "sfx_vs_voice_db": round(20 * np.log10(max(active_rms(sfx), 1e-9) / ref), 2),
        "speech_margin_db_min": round(float(margins.min()), 2) if len(margins) else None,
        "speech_margin_db_p10": round(float(np.percentile(margins, 10)), 2) if len(margins) else None,
        "speech_windows_under_margin": int((margins < float(sheet.get("min_margin_db", 8)) - 0.5).sum()),
        "mix_gain_db": round(gain, 2),
    }
    srcs = [(c.get("id") or c["kind"], c["kind"], c.get("_src", "synth"))
            for r in ("beds", "cues") for c in sheet.get(r, [])]
    stats["sources"] = {"library": sum(1 for s in srcs if s[2] != "synth"),
                        "synth": sum(1 for s in srcs if s[2] == "synth"),
                        "synth_kinds": sorted({s[1] for s in srcs if s[2] == "synth"}),
                        "by_cue": [{"id": a, "kind": k, "src": s} for a, k, s in srcs]}
    stats.update({"mix_" + k: v for k, v in measure_array(y).items()})
    if verbose:
        print("[sfx] %s" % json.dumps(stats))
    return y, sfx * 10 ** (gain / 20), stats


# Measured on the 13 Mildly Elsewhere reference reels (1 Dec 2026, mixed FB audio, effectively mono; see SFX-PLAN.md).
# Levels are K-weighted, 50 ms frames, relative to the narration's level in speech frames.
REFERENCE = {
    "gap_level_vs_voice_db": (-22.6, -27.6, -20.6),     # median, range: between phrases. A BOUND (strict gate excludes
                                                        # loud gaps); a looser -15 dB gate gives -16.4 (-19.2..-15.2)
    "floor_p2_vs_voice_db": (-30.6, -38.4, -22.3),      # quietest 2 % of the reel: the bed never drops out
    "sub_in_speech_vs_voice_db": (-40.0, -42.6, -23.5), # 25-65 Hz under speech (voice-only control: -44.8)
    "dips_0.3s_below_-35": (0, 0, 3),                   # near-silences >= 0.3 s (voice-only control: 17)
}


def refcheck(path):
    """Compare a finished reel's mix with the ME13 reference ranges (mixed audio, no stems needed). WARN-ONLY:
    a mixed-mono heuristic from one narrator style; hard QC fails come from the stems (sfx_stats.json)."""
    x = read_audio(path)
    hop = _n(0.05)
    def lev(y):
        n = len(y) // hop
        return np.sqrt(np.mean(y[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-14)
    db = lambda v: 20 * np.log10(np.maximum(v, 1e-12))
    sp, k, sub = lev(band(x, 250, 3500)), lev(kweight(x)), lev(band(x, 25, 65, soft=0.2))
    p90 = np.percentile(sp, 90)
    speech, gap = sp > p90 * 10 ** (-10 / 20), sp < p90 * 10 ** (-22 / 20)
    vref = np.sqrt(np.mean(k[speech] ** 2))
    low = db(k / vref) < -35
    dips, run = 0, 0
    for v in low:
        run = run + 1 if v else 0
        dips += run == 6
    got = {"gap_level_vs_voice_db": round(float(np.median(db(k[gap] / vref))), 1) if gap.any() else None,
           "floor_p2_vs_voice_db": round(float(np.percentile(db(k / vref), 2)), 1),
           "sub_in_speech_vs_voice_db": round(float(np.median(db(sub[speech] / vref))), 1),
           "dips_0.3s_below_-35": int(dips)}
    verdict = {}
    for key, (med, lo, hi) in REFERENCE.items():
        v = got[key]
        verdict[key] = "n/a" if v is None else ("in range" if lo - 2 <= v <= hi + 2 else "OUT (ref %s..%s)" % (lo, hi))
    return {"measured": got, "verdict": verdict}


def mux(video, audio_wav, out_video, total=None):
    os.makedirs(os.path.dirname(os.path.abspath(out_video)), exist_ok=True)
    cmd = [FFMPEG, "-y", "-v", "error", "-i", video, "-i", audio_wav, "-map", "0:v", "-map", "1:a",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "1"]
    if total:
        cmd += ["-t", "%.3f" % total]
    subprocess.run(cmd + ["-movflags", "+faststart", out_video], check=True)


def run_mix(ep_path, workdir, out_dir, sheet_path=None, voice_path=None, video=None, out_video=None,
            camera_speed=None):
    ep, sheet = load_sheet(ep_path, workdir, sheet_path, camera_speed)
    tl = Timeline(workdir, ep)
    voice = read_audio(voice_path or os.path.join(workdir, "audio", "voice_norm.wav"))
    y, sfx, stats = mix(voice, sheet, tl)
    os.makedirs(out_dir, exist_ok=True)
    write_wav(os.path.join(out_dir, "mix.wav"), y)
    write_wav(os.path.join(out_dir, "sfx_stem.wav"), sfx)
    json.dump(sheet, open(os.path.join(out_dir, "sfx_resolved.json"), "w"), indent=1)
    if video and out_video:
        mux(video, os.path.join(out_dir, "mix.wav"), out_video, tl.total)
        stats["final"] = measure(out_video)
        print("[sfx] final %s: %s" % (out_video, json.dumps(stats["final"])))
    json.dump(stats, open(os.path.join(out_dir, "sfx_stats.json"), "w"), indent=1)
    return stats


# ============================================================================ self-test
def selftest():
    ok = True
    def check(cond, msg):
        nonlocal ok
        print(("  ok   " if cond else "  FAIL ") + msg)
        ok &= bool(cond)
    print("[sfx selftest] kinds")
    for k in KINDS:
        y = synth(k, 1.5, 1)
        a = active_rms(y)
        check(np.isfinite(y).all() and abs(a - REF_RMS) / REF_RMS < 0.05 and np.abs(y).max() < 20,
              "%-14s active rms %.3f peak %.2f" % (k, a, np.abs(y).max()))
    check(np.array_equal(synth("wind", 1.0, 5), synth("wind", 1.0, 5)), "deterministic for a fixed seed")
    # fake narration: 3 phrases of a voiced buzz, gaps between
    print("[sfx selftest] mixer")
    dur = 12.0
    t = np.arange(_n(dur)) / SR
    gate = ((t > 0.5) & (t < 3.5)) | ((t > 4.5) & (t < 7.5)) | ((t > 8.5) & (t < 11.0))
    rng = np.random.default_rng(3)
    vo = sum(np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 12)) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t) ** 2)
    vo = band(vo + 0.05 * rng.standard_normal(len(t)), 90, 6000) * gate * 0.12
    tl = Timeline(total=dur)
    tl.beats = [{"id": "a", "start": 0.0, "end": 6.0, "speech_start": 0.5, "speech_end": 3.5},
                {"id": "b", "start": 6.0, "end": 12.0, "speech_start": 4.5, "speech_end": 11.0}]
    tl.words = [{"norm": "hammer", "word": "hammer", "start": 1.0, "beat": "a"},
                {"norm": "hujan", "word": "hujan", "start": 7.0, "beat": "b"}]
    sheet = {"duck_db": -10, "min_margin_db": 8, "target_lufs": -14, "limit_dbfs": -2.0,
             "beds": [{"kind": "wind", "t": 0, "dur": dur, "gain_db": -24}],
             "cues": [{"kind": "hammer", "beat": "a", "word": "hammer"},
                      {"kind": "impact", "t": 3.9, "gain_db": -6},          # in a gap: louder allowed (<= voice)
                      {"kind": "rocket_roar", "t": 5.0, "dur": 3.0, "gain_db": 0}]}  # too loud: guard must catch
    y, sfx, st = mix(vo, sheet, tl, verbose=False)
    check(abs(st["mix_lufs"] - (-14)) <= 0.5, "mix loudness %.2f LUFS (target -14 +/- 0.5)" % st["mix_lufs"])
    check(st["mix_true_peak_dbfs"] <= -1.0, "true peak %.2f dBTP <= -1" % st["mix_true_peak_dbfs"])
    check(st["speech_margin_db_min"] is not None and st["speech_margin_db_min"] >= 6.0,
          "SFX stays under voice while speaking (min margin %.1f dB)" % st["speech_margin_db_min"])
    check(st["guard_frames_corrected"] > 0, "guard pulled down the over-loud roar (%d frames)" % st["guard_frames_corrected"])
    act = voice_activity(vo)
    check(act[_n(2.0)] > 0.95 and act[_n(4.2)] < 0.2, "voice activity on in speech, off in gaps")
    # duck depth on a steady bed: compare bed level inside speech vs in a gap
    bed_only = {"duck_db": -10, "min_margin_db": 0, "beds": [{"kind": "air", "t": 0, "dur": dur, "gain_db": -30}],
                "cues": []}
    _, s2, _ = mix(vo, bed_only, tl, verbose=False)
    r_in = np.sqrt(np.mean(s2[_n(1.5):_n(3.0)] ** 2))
    r_gap = np.sqrt(np.mean(s2[_n(4.1):_n(4.3)] ** 2))
    d = 20 * np.log10(r_in / r_gap)
    check(-13 < d < -7, "bed ducked %.1f dB while voice active (duck_db -10)" % d)
    print("[sfx selftest] real-sample library")
    with tempfile.TemporaryDirectory() as td:            # a fake 'recording' exercises the sample path offline
        f = os.path.join(td, "rec.wav")
        rng = np.random.default_rng(9)
        rec = np.concatenate([np.zeros(_n(0.2)), band(pink(_n(1.3), rng), 200, 3000) * decay(_n(1.3), 0.4)])
        write_wav(f, rec * 0.3)
        y, src = render_sound("file", 0.8, 3, {"src": f}, role="spot")
        check(len(y) == _n(0.8) and abs(active_rms(y) - REF_RMS) / REF_RMS < 0.05 and src.startswith("file:"),
              "kind 'file' plays a local recording, normalised (rms %.3f)" % active_rms(y))
        env = np.abs(y)
        check(np.argmax(env > env.max() * 0.03) < _n(0.02), "spot sample starts at its onset (leading silence trimmed)")
        yb, _ = render_sound("file", 5.0, 3, {"src": f}, role="bed")
        r = frame_rms(yb, 0.4, 0.1)[0]
        check(len(yb) == _n(5.0) and r[2:-2].min() > 0.05 * r.max(), "bed sample loops with crossfades (no dropouts)")
    lib = load_library()
    if lib and library_enabled():
        kind = sorted(lib)[0]
        role = KINDS[kind][4] if kind in KINDS else "spot"
        y, src = render_sound(kind, 2.0, 1, role=role)
        check(src != "synth" and np.isfinite(y).all() and abs(active_rms(y) - REF_RMS) / REF_RMS < 0.05,
              "library present (%d kinds): %s -> %s" % (len(lib), kind, src))
        y2, src2 = render_sound(kind, 2.0, 1, role=role)
        check(src2 == src and np.array_equal(y, y2), "library choice is deterministic for a fixed seed")
        _, src3 = render_sound(kind, 2.0, 1, role=role, source="synth")
        check(src3 == "synth", "cue source 'synth' forces synthesis")
    else:
        print("  skip library checks (assets/sfx not fetched or SFX_LIBRARY=0): synthesis fallback in use")
        check(render_sound("hammer", 1.0, 1)[1] == "synth", "no library -> synthesis fallback")
    print("[sfx selftest] suggester")
    ep = {"id": "x-sme", "page": "SME", "beats": [{"id": "a", "text": "You swing the hammer on the bolt"},
                                                  {"id": "b", "text": "Then the hujan starts and water flows"}]}
    tl2 = Timeline(total=10)
    tl2.beats = [{"id": "a", "start": 0, "end": 5, "speech_start": 0.2, "speech_end": 4.8},
                 {"id": "b", "start": 5, "end": 10, "speech_start": 5.2, "speech_end": 9.8}]
    for b, eb in zip(tl2.beats, ep["beats"]):
        toks = eb["text"].split()
        for i, w in enumerate(toks):
            tl2.words.append({"word": w, "norm": w.lower(), "start": b["start"] + i * 0.5, "beat": b["id"]})
    s = suggest(ep, tl2, whips=[{"t": 5.0, "dur": 0.3}])
    kinds = [c["kind"] for c in s["cues"]]
    check("hammer" in kinds, "hammer cue from 'hammer'")
    check("whip" in kinds, "whip cue from camera whip list")
    check(any(b["kind"] == "rain" for b in s["beds"]), "BM 'hujan' -> rain bed")
    check(s["beds"][0]["kind"] == "room", "SME default bed = room")
    print("[sfx selftest] %s" % ("PASS" if ok else "FAIL"))
    return ok


# ============================================================================ CLI
def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("suggest")
    s.add_argument("episode"); s.add_argument("workdir")
    s.add_argument("--camera", help="oneshot camera_speed.json (whoosh cues)")
    s.add_argument("-o", "--out")
    m = sub.add_parser("mix")
    m.add_argument("episode"); m.add_argument("workdir")
    m.add_argument("--sheet"); m.add_argument("--voice"); m.add_argument("--camera")
    m.add_argument("--out-dir", required=True); m.add_argument("--video"); m.add_argument("--out-video")
    a_ = sub.add_parser("audition")
    a_.add_argument("kind"); a_.add_argument("--dur", type=float, default=2.0); a_.add_argument("--seed", type=int, default=1)
    a_.add_argument("-o", "--out", required=True)
    rc = sub.add_parser("refcheck")
    rc.add_argument("file")
    me = sub.add_parser("measure")
    me.add_argument("file")
    a = ap.parse_args(argv)
    if a.cmd == "suggest":
        ep = json.load(open(a.episode))
        sheet = suggest(ep, Timeline(a.workdir, ep), a.camera, ep_path=a.episode)
        txt = json.dumps(sheet, indent=1)
        if a.out:
            open(a.out, "w").write(txt + "\n")
            print("[sfx] %d beds, %d cues -> %s" % (len(sheet["beds"]), len(sheet["cues"]), a.out))
        else:
            print(txt)
    elif a.cmd == "mix":
        if bool(a.video) != bool(a.out_video):
            ap.error("--video and --out-video go together")
        if a.out_video and os.path.abspath(a.out_video) == os.path.abspath(a.video):
            ap.error("--out-video must differ from --video")
        run_mix(a.episode, a.workdir, a.out_dir, a.sheet, a.voice, a.video, a.out_video, a.camera)
    elif a.cmd == "audition":
        y = synth(a.kind, a.dur, a.seed) * 10 ** (-12 / 20)
        write_wav(a.out, y * fades(len(y), 0.01, 0.05))
        print("[sfx] %s -> %s" % (a.kind, a.out))
    elif a.cmd == "refcheck":
        print(json.dumps(refcheck(a.file), indent=1))
    elif a.cmd == "measure":
        print(json.dumps(measure(a.file)))


if __name__ == "__main__":
    main()
