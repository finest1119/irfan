#!/usr/bin/env python3
"""Assemble the recorded Pool Pop cut from the chief's 1-based 30 fps PNG sequence.

From the repo root: .venv/bin/python page3/quality/ed_pool_pop_assemble.py
The run directory holds the stems, caption timings, HEVC checks and house QC
reports. Exports that need review remain there if any automatic gate fails.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PIPE = ROOT / "pipeline"
sys.path.insert(0, str(PIPE))
import overlay_v2 as overlay
from qc_duration import duration_issue
from quality import sfx

PROJECT = ROOT / "output/ed-pool-pop"
VOICE = PROJECT / "voice/audio"
OUTPUT = ROOT / "page3/output"
FPS, COUNT = 30, 2237
SIZE = (1080, 1920)
TITLE = "Everyday Decoded"
MASTER = "pool pop.mp4"
FB = "pool pop fb.mp4"
COVER = "pool pop thumb.jpg"
ALT = "pool pop thumb A.jpg"
SHEET = "pool pop sheet.jpg"

# Editorial breaks on the recorded read. Match each word against Whisper before
# assigning its time, including the two tokens in spoken "kitchen counter".
PHRASES = [
    "Before a hurricane,|the smartest pool owner|keeps his pool full.",
    "In much of Florida,|groundwater sits|a few feet|under the lawn.",
    "But dig a hole,|and it floods|from the bottom.",
    "So pumps pull|the water down|until the shell's poured.",
    "But empty,|the concrete shell|behaves like a boat.",
    "So builders add|a hydrostatic relief valve|that lets groundwater in.",
    "But set in|bare sand,|the valve jams,|and the shell|creeps up.",
    "So the proper build|sets it in|a box of gravel.",
    "Same load,|same test,|and the shell|stays level.",
    "But a hurricane|soaks the street,|and groundwater climbs.",
    "The neighbor drains his|to make room|for rain.",
    "But his old valve|is jammed,|so the empty shell|pops and cracks.",
    "You see,|groundwater five feet|up the walls|can push up|with about 80 tons.",
    "That's forty cars,|roughly what|the water inside weighs.",
    "Drain it,|and nothing pushes back,|like a beach ball|released underwater.",
    "So the full pool|next door|stays pinned|by its own water.",
    "But the rain|nearly tops it.",
    "So he lets out|about a foot,|never below the skimmer.",
    "That's why,|after the storm,|one pool sits|kitchen counter high,|and the full one|never moved.",
]


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def ff(*args):
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args])


def input_frames(folder, count):
    frames = {}
    for path in folder.glob("*.png"):
        match = re.fullmatch(r"(?:frame_)?(\d+)\.png", path.name)
        if match:
            i = int(match[1])
            if i in frames:
                raise ValueError(f"Two PNGs for frame {i}: {path} and {frames[i]}")
            frames[i] = path.resolve()
    expected = set(range(1, count + 1))
    if frames.keys() != expected:
        raise ValueError(f"{folder}: expected 1..{count}, found {len(frames)}. "
                         f"First missing {sorted(expected - frames.keys())[:6]}, "
                         f"extra {sorted(frames.keys() - expected)[:6]}")
    for path in frames.values():
        with Image.open(path) as im:
            if im.format != "PNG" or im.size != SIZE:
                raise ValueError(f"Expected a 1080x1920 PNG: {path}")
    return frames


def normalized(word):
    token = re.sub(r"[^a-z0-9]", "", word.lower())
    return {"5": "five", "40": "forty"}.get(token, token)


def stage(work, frames, beats, phrases):
    if len(phrases) != len(beats):
        raise ValueError("Caption lines and recorded beats disagree")
    ends = [round(b["start"] * FPS) for b in beats[1:]] + [len(frames)]
    ep = {"page": "everyday_decoded", "slug": "ed-pool-pop", "render": {"fps": FPS},
          "style": {"font_set": "montserrat", "highlight_color": "#FFB000"}, "beats": []}
    if overlay.episode_name(ep) != TITLE:
        raise ValueError("Shared Page watermark does not resolve to Everyday Decoded")
    timing, words, chunks = [], [], []
    start = 0
    for i, (beat, line, end) in enumerate(zip(beats, phrases, ends)):
        bid = beat["id"]
        ep["beats"].append({"id": bid, "text": beat["text"], "shot": {"overlays": []}})
        timing.append({"id": bid, "start": start / FPS, "duration": (end - start) / FPS})
        folder = work / "frames_v2" / overlay.beat_name(ep, i)
        folder.mkdir(parents=True)
        for f in range(start + 1, end + 1):
            # House overlay opens these paths with Pillow (content-based decoder).
            # Link the original PNGs losslessly into its required per-beat layout.
            (folder / f"{f-start:04d}.jpg").symlink_to(frames[f])
        start = end
        index = 0
        for phrase in line.split("|"):
            tokens = phrase.split()
            timed = beat["words"][index:index + len(tokens)]
            if list(map(normalized, tokens)) != [normalized(w["word"]) for w in timed]:
                raise ValueError(f"{bid}: caption no longer matches recorded words at {phrase!r}")
            for token, w in zip(tokens, timed):
                if not (0 <= w["start"] < w["end"] <= len(frames) / FPS):
                    raise ValueError(f"{bid}: out-of-range word {w}")
                words.append(dict(w, word=token, beat=bid, norm=normalized(token)))
            chunks.append({"start": timed[0]["start"], "end": timed[-1]["end"], "text": phrase})
            index += len(tokens)
        if index != len(beat["words"]):
            raise ValueError(f"{bid}: uncaptioned words at end")
    (work / "audio").mkdir()
    save(work / "episode.json", ep)
    save(work / "audio/timings.json", {"total": len(frames) / FPS, "beats": timing})
    save(work / "captions.json", {"words": words, "chunks": chunks})
    return ep


def cue(name, kind, start, end, gain, **options):
    """All cue coordinates are zero-based SHOTLIST picture offsets."""
    return dict(id=name, kind=kind, t=start/FPS, dur=(end-start)/FPS, gain_db=gain, **options)


def contact(name, start, sample, gain, repeats=1, interval=0.2):
    path = ROOT / "assets/sfx/kenney/impact-sounds/Audio" / (sample + ".ogg")
    span = round(FPS * (0.42 + (repeats - 1) * interval))
    if path.is_file():
        return cue(name, "file", start, start + span, gain,
                   params={"src": str(path), "count": repeats, "interval": interval})
    return cue(name, "impact", start, start + span, gain)


def cue_sheet():
    beds = [
        cue("outdoor air", "air", 0, COUNT, -25, fade=[0.05, 0.35]),
        cue("excavator", "engine", 179, 240, -27),
        cue("wellpoint pump", "hum", 310, 468, -24, source="commons/Noisy_aquarium"),
        cue("spray nozzle", "pressure_hiss", 387, 462, -22,
            source="commons/Can_of_compressed_air"),
        cue("rising wind", "wind", 1006, 2049, -26, fade=[2.6, 0.4]),
        cue("rain on the yards", "rain", 1010, 2049, -23, fade=[1.9, 0.4],
            source="commons/Rain_against_the_window"),
        cue("neighbor pump", "hum", 1108, 1200, -24),
        cue("skimmer pump", "hum", 1930, 2043, -24),
    ]
    spots = [
        contact("bucket teeth", 184, "impactMining_001", -17),
        contact("second dig", 211, "impactMining_003", -18),
        contact("spoil hits bank", 231, "impactSoft_heavy_001", -21),
        cue("hole seeps", "water_flow", 259, 305, -25),
        cue("valve seats", "click", 588, 598, -19),
        cue("first inflow", "water_flow", 616, 674, -25),
        cue("valve jams", "click", 707, 715, -20),
        contact("gravel pour", 804, "impactMining_002", -21, 9, 0.14),
        cue("valve clicks into gravel", "click", 877, 886, -19),
        cue("flap opens", "click", 949, 957, -19),
        cue("retest inflow", "water_flow", 951, 991, -24),
        cue("shell lifts", "rumble", 1248, 1339, -23),
        contact("shell cracks", 1270, "impactPlank_medium_002", -15),
        contact("shell pop", 1293, "impactSoft_heavy_003", -16),
        contact("pavers settle", 1324, "impactMining_003", -21),
        cue("pan drains", "water_flow", 1617, 1707, -24),
        cue("ball breaks surface", "splash", 1744, 1759, -17,
            source="oga/100-cc0-sfx/splash_02"),
    ]
    gates = json.loads(next(line for line in (PROJECT / "SHOTLIST.md").read_text().splitlines()
                            if line.startswith('{"cuts":')))
    for i, (start, end) in enumerate(gates["whips"], 1):
        spots.append(cue(f"camera whip {i}", "whoosh", start, end, -19,
                         source="oga/air-woosh-move/air_move"))
    return {"beds": beds, "cues": spots, "duck_db": -8, "min_margin_db": 8,
            "sub_cut_hz": 60, "target_lufs": -14, "limit_dbfs": -2}


def mix_audio(work, voice, count, sheet):
    folder = work / "audio/sfx"
    folder.mkdir(parents=True)
    samples = sfx.read_audio(voice)
    length = count * sfx.SR // FPS
    if len(samples) > length:
        raise ValueError("Narration exceeds picture length")
    shutil.copyfile(voice, folder / "voice.wav")
    mix, stem, stats = sfx.mix(np.pad(samples, (0, length-len(samples))), sheet,
                               sfx.Timeline(total=count / FPS), verbose=False)
    for filename, track in (("mix.wav", mix), ("sfx_stem.wav", stem)):
        sfx.write_wav(str(folder / filename), track)
    save(folder / "sfx_resolved.json", sheet)
    save(folder / "sfx_stats.json", stats)
    print(f"Audio: {stats['sources']['library']} library cues, minimum speech margin "
          f"{stats['speech_margin_db_min']} dB, {stats['mix_lufs']} LUFS", flush=True)
    return folder / "mix.wav"


def encode(work, mix, count):
    os.environ["EPISODE_WORKDIR"] = str(work)
    clips = overlay.assemble(str(work / "episode.json"), parallel=2)
    durations = json.loads((work / "audio/timings.json").read_text())["beats"]
    playlist = work / "picture.ffconcat"
    playlist.write_text("ffconcat version 1.0\n" + "".join(
        f"file '{Path(clip).relative_to(work)}'\nduration {b['duration']:.9f}\n"
        for clip, b in zip(clips, durations)))
    ff("-f", "concat", "-safe", "0", "-i", playlist, "-i", mix, "-map", "0:v:0",
       "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
       "-movflags", "+faststart", work / MASTER)
    # Reserve space for AAC and the container. Keep full resolution and all frames.
    rate = min(4000, int(9_450_000 * 8 * FPS / count / 1000) - 96)
    for attempt in range(3):
        ff("-i", work / MASTER, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx265",
           "-preset", "fast", "-pix_fmt", "yuv420p", "-b:v", f"{rate}k",
           "-x265-params", "log-level=error:pools=4", "-tag:v", "hvc1", "-c:a", "aac",
           "-b:a", "96k", "-movflags", "+faststart", work / FB)
        size = (work / FB).stat().st_size
        if size < 10_000_000:
            return
        rate = int(rate * 9_450_000 / size)
    raise ValueError(f"HEVC still exceeds 10 MB after {attempt + 1} encodes")


def artwork(work, hook, pop, count):
    for src, name, style, setup, payoff, top in [
        (hook, COVER, "ed_c", "Same storm", "ONE POOL ROSE", 320),
        (pop, ALT, "ed", "The empty pool", "POPS UP", 404),
    ]:
        run([sys.executable, ROOT / "tools/make_thumbnail.py", src, work / name,
             "--style", style, "--setup", setup, "--payoff", payoff, "--text-top", str(top)])
    tiles = work / "tiles"
    tiles.mkdir()
    ff("-i", work / MASTER, "-vf", r"select=not(mod(n\,60)),scale=216:384",
       "-fps_mode", "vfr", "-q:v", "2", tiles / "%04d.jpg")
    images = sorted(tiles.glob("*.jpg"))
    if len(images) != (count+59)//60:
        raise ValueError(f"Unexpected 2-second contact sheet frame count {len(images)}")
    cols = min(8, len(images))
    sheet = Image.new("RGB", (cols*222, ((len(images)+cols-1)//cols)*414), "#15171b")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(images):
        x, y = (i % cols)*222, (i // cols)*414
        with Image.open(path) as tile:
            sheet.paste(tile, (x, y))
        draw.text((x+6, y+386), f"{2*i} s", font=overlay.font(18), fill="white")
    sheet.save(work / SHEET, quality=88)


def qc(work, ep, count):
    issues = []
    report = {}
    for name, codec in ((MASTER, "h264"), (FB, "hevc")):
        data = json.loads(run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                               "-of", "json", work / name], capture_output=True).stdout)
        v, a = data["streams"]
        duration = float(v["duration"])
        report[name] = dict(frames=v["nb_read_frames"], duration=duration, fps=v["r_frame_rate"],
                            codec=v["codec_name"], bytes=(work/name).stat().st_size)
        issue = duration_issue(ep, duration)
        if issue:
            issues.append(f"{name}: {issue}")
        if not (v["codec_name"] == codec and (v["width"], v["height"]) == SIZE and
                v["r_frame_rate"] == "30/1" and int(v["nb_read_frames"]) == count and
                abs(duration-count/FPS) < 0.002 and a["codec_type"] == "audio" and
                abs(float(a["duration"])-duration) < 0.04):
            issues.append(f"{name}: stream format, picture count or audio duration mismatch")
    save(work / "streams.json", report)
    env = dict(os.environ, EPISODE_WORKDIR=str(work), QC_SFX_DIR=str(work/"audio/sfx"),
               HF_HUB_OFFLINE="1", QC_STEP="2")
    for tool in ("qc_v2", "qc_full"):
        args = [sys.executable, PIPE / (tool + ".py"), work/"episode.json", work/MASTER]
        if tool == "qc_full":
            args.append(work/"qc")
        result = subprocess.run(args, cwd=ROOT, env=env)
        if result.returncode:
            issues.append(f"{tool} exited {result.returncode}")
    full = work / "qc/qc_full.json"
    if full.exists():
        issues.extend(json.loads(full.read_text())["issues"])
    else:
        issues.append("Missing qc_full report")
    save(work / "checks.json", {"issues": issues})
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, default=PROJECT/"frames")
    args = parser.parse_args()
    try:
        frames = input_frames(args.frames, COUNT)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    parent = PROJECT / "assembly"
    parent.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=parent))
    print(f"Assembly and QC directory: {work}", flush=True)
    beats = json.loads((VOICE/"timings.json").read_text())["beats"]
    ep = stage(work, frames, beats, PHRASES)
    audio = mix_audio(work, VOICE/"voice.wav", COUNT, cue_sheet())
    encode(work, audio, COUNT)
    artwork(work, frames[31], frames[1330], COUNT)
    issues = qc(work, ep, COUNT)
    if issues:
        raise SystemExit("QC requires review in %s\n%s" % (work, "\n".join(issues)))
    for name in (MASTER, FB, COVER, ALT, SHEET):
        # Keep the exact exports at the paths referenced by the QC reports.
        # The run and delivery directories share a volume.
        delivery = work / ("deliver " + name)
        os.link(work / name, delivery)
        os.replace(delivery, OUTPUT / name)
    print(f"Ready for visual and audio review: {OUTPUT / MASTER}")


if __name__ == "__main__":
    main()
