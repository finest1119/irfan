"""Animation gate 3b. Temporal outliers use independent local tile baselines."""
import argparse
from collections import Counter
import io
import math
from pathlib import Path
import re
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageOps
try:
    from .anim_lint import allowed_window, load_plan, write_report
except ImportError:
    from anim_lint import allowed_window, load_plan, write_report


SIZE = (144, 256)
GRID = (16, 9)  # 16x16 analysis pixels per cell
HANN = np.outer(np.hanning(SIZE[1]), np.hanning(SIZE[0])).astype(np.float32)
CONTEXT_RADIUS = 3
CONTEXT_FACTOR = 1.4
CONTEXT_TILE_RADIUS = 2
PROCESS_TILE_RADIUS = 1
FLANK_FACTOR = 1.7
STEP_RETENTION = 0.50
FLASH_RETURN = 0.12
PROCESS_FACTOR_SCALE = 0.75


def numbered_pngs(path):
    pairs = []
    for p in path.iterdir():
        if p.suffix.lower() == ".png":
            match = re.search(r"(\d+)$", p.stem)
            if not match:
                raise ValueError(f"PNG has no frame suffix: {p.name}")
            pairs.append((int(match[1]), p))
    pairs.sort()
    for (a, _), (b, _) in zip(pairs, pairs[1:]):
        if b != a + 1:
            raise ValueError(f"duplicate or missing PNG frame between {a} and {b}")
    return pairs


def frames(source, first):
    if source.is_dir():
        for n, path in numbered_pngs(source):
            with Image.open(path) as im:
                yield n, im.convert("RGB").resize(SIZE, Image.Resampling.BOX)
        return
    # -fps_mode passthrough (was -vsync 0, rejected by newer ffmpeg) preserves decoded frame count, including variable-rate sources.
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(source), "-map", "0:v:0",
           "-fps_mode", "passthrough", "-vf", "scale=144:256:flags=area", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "pipe:1"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        size = math.prod(SIZE) * 3
        try:
            while True:
                raw = proc.stdout.read(size)
                if not raw:
                    break
                if len(raw) != size:
                    raise ValueError("truncated decoded video frame")
                yield first, Image.frombytes("RGB", SIZE, raw)
                first += 1
        finally:
            proc.stdout.close()
        if proc.wait():
            raise ValueError("ffmpeg could not decode the input")


def spectrum(gray):
    return np.fft.rfft2((gray - gray.mean()) * HANN)


def differences(prev, cur, prev_spectrum=None, cur_spectrum=None):
    # Windowing limits the influence of content entering at the image borders.
    if prev_spectrum is None:
        prev_spectrum = spectrum(prev)
    if cur_spectrum is None:
        cur_spectrum = spectrum(cur)
    cross = prev_spectrum * cur_spectrum.conj()
    correlation = np.fft.irfft2(cross / np.maximum(np.abs(cross), 1e-6),
                                s=cur.shape, axes=(0, 1))
    h, w = cur.shape
    y, x = np.unravel_index(correlation.argmax(), cur.shape)
    y, x = (y + h//2) % h - h//2, (x + w//2) % w - w//2
    diff = np.abs(cur - prev)
    if (x or y) and abs(x) <= w//4 and abs(y) <= h//4:
        dst = np.s_[max(0,-y):min(h,h-y), max(0,-x):min(w,w-x)]
        src = np.s_[max(0,y):min(h,h+y), max(0,x):min(w,w+x)]
        aligned = np.abs(cur[dst] - prev[src])
        # Score identical overlap. Clip large residuals so an appearing object
        # cannot pull registration off a better matching background.
        gain = np.minimum(diff[dst][::3,::3], 32) - np.minimum(aligned[::3,::3], 32)
        rows, cols = gain.shape
        quadrants = gain[:rows//2*2, :cols//2*2].reshape(2, rows//2, 2, cols//2)
        if gain.mean() > 0 and np.count_nonzero(quadrants.mean(axis=(1,3)) > 0.1) >= 3:
            diff.fill(0)
            diff[dst] = aligned
    tiles = diff.reshape(GRID[0], 16, GRID[1], 16).mean(axis=(1, 3))
    return diff, tiles


def process_boxes(plan):
    boxes = plan.get("process_regions", {})
    if not isinstance(boxes, dict):
        raise ValueError("process_regions must map shot names to normalized boxes")
    valid_names = {s[2] for s in plan.get("process_shots", [])}
    for name, box in boxes.items():
        if (name not in valid_names or not isinstance(box, list) or len(box) != 4
                or not all(type(x) in (int, float) and 0 <= x <= 1 for x in box)
                or not (box[0] < box[2] and box[1] < box[3])):
            raise ValueError(f"invalid process_regions entry: {name}")
    return {name: (slice(math.floor(y0*256), math.ceil(y1*256)),
                   slice(math.floor(x0*144), math.ceil(x1*144)))
            for name, (x0, y0, x1, y1) in boxes.items()}


def measure(source, first, plan):
    numbers, metrics, thumbs = [], [], []
    processes = plan.get("process_shots", [])
    regions = process_boxes(plan)
    activity = {name: {} for _, _, name in processes}
    prev = older = prev_spectrum = older_spectrum = None
    returns = []
    for frame, im in frames(source, first):
        gray = np.asarray(im.convert("L"), dtype=np.int16)
        cur_spectrum = spectrum(gray)
        if prev is not None:
            diff, tiles = differences(prev, gray, prev_spectrum, cur_spectrum)
            metrics.append(np.r_[tiles.mean(), tiles.ravel()])
            # An A-B-A flash has two large adjacent differences and a small
            # two-frame residual. Preserve it under the isolated-spike test.
            if older is None:
                returns.append(np.full(tiles.size+1, 255.0))
            else:
                _, residual = differences(older, gray, older_spectrum, cur_spectrum)
                returns.append(np.r_[residual.mean(), residual.ravel()])
            for start, end, name in processes:
                if start < frame <= end:
                    crop = diff[regions[name]] if name in regions else diff
                    activity[name][frame] = float(crop.mean())
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=82)
        thumbs.append(buf.getvalue())
        numbers.append(frame)
        older, prev = prev, gray
        older_spectrum, prev_spectrum = prev_spectrum, cur_spectrum
    if len(numbers) < 2:
        raise ValueError("at least two consecutive frames are required")
    for start, end, name in processes:
        if not (numbers[0] <= start <= end <= numbers[-1]):
            raise ValueError(f"process shot {name!r} is outside input frame range")
    return numbers, np.asarray(metrics), np.asarray(returns), thumbs, activity


def neighborhood(values, channel, radius):
    if channel == 0:
        return values[..., 0]
    y, x = divmod(channel-1, GRID[1])
    tiles = values[..., 1:].reshape(*values.shape[:-1], *GRID)
    return tiles[..., max(0,y-radius):y+radius+1, max(0,x-radius):x+radius+1].mean(axis=(-2,-1))


def change_pattern(i, channel, metrics, returns, windows, cuts, in_process):
    # A moving front can spike in one tile while adjacent tiles are changing
    # at the same rate. Compare the whole neighborhood across the short run.
    radius = PROCESS_TILE_RADIUS if in_process else CONTEXT_TILE_RADIUS
    # A hard cut ends comparable motion. A continuous whip/occlusion can
    # supply motion evidence on either side of the exemption boundary.
    start = stop = i
    while start > max(0, i-CONTEXT_RADIUS) and not cuts[start-1]:
        start -= 1
    while stop < min(len(metrics)-1, i+CONTEXT_RADIUS) and not cuts[stop+1]:
        stop += 1
    energy = neighborhood(metrics[start:stop+1], channel, radius)
    center = i-start
    neighbors = np.delete(energy, center)
    if neighbors.size and energy[center] > CONTEXT_FACTOR * neighbors.max():
        # returns[i] compares f-2 to f; returns[i+1] compares f-1 to f+1.
        minimum = STEP_RETENTION * metrics[i, channel]
        held_before = start == i or returns[i, channel] >= minimum
        held_after = stop == i or returns[i+1, channel] >= minimum
        if held_before and held_after:
            return "step"

    # Test the return in the surrounding picture too. An arm moving through
    # one tile can momentarily restore its background while its neighbors move.
    pairs = [i+1] if stop > i else []
    if start < i and windows[i-1] and not windows[i]:
        pairs.append(i)  # First eligible frame can be the return from a flash.
    for end in pairs:
        weakest = min(metrics[end-1,channel], metrics[end,channel])
        local_weakest = min(energy[end-1-start], energy[end-start])
        if (weakest > 0 and returns[end,channel] <= FLASH_RETURN * weakest
                and neighborhood(returns[end], channel, radius) <= FLASH_RETURN * local_weakest):
            return "flash"
    return None


def detect(numbers, metrics, returns, activity, plan, args):
    flags, suppressed = [], []
    windows = [allowed_window(n, plan, args.tolerance) for n in numbers[1:]]
    hard_cuts = set(plan.get("cuts", []))
    cuts = [n in hard_cuts for n in numbers[1:]]
    # A moving edge can cross a tile boundary. Include adjacent-cell energy
    # and the scene's general motion level in the reference distribution.
    cells = metrics[:, 1:].reshape(-1, *GRID)
    pad = np.pad(cells, ((0,0),(1,1),(1,1)), mode="edge")
    surrounding = np.maximum.reduce([pad[:,y:y+16,x:x+9] for y in range(3) for x in range(3)])
    guard = metrics.copy()
    guard[:,1:] = np.maximum(guard[:,1:], 0.35*surrounding.reshape(len(cells),-1))
    scene_motion = np.percentile(cells, 90, axis=(1,2))
    regions = process_boxes(plan)
    process_tiles = {}
    for start, end, name in plan.get("process_shots", []):
        if name in regions:
            ys, xs = regions[name]
            mask = np.zeros(GRID, dtype=bool)
            mask[ys.start//16:(ys.stop+15)//16, xs.start//16:(xs.stop+15)//16] = True
            for f in range(max(start,numbers[0]), min(end,numbers[-1])+1):
                process_tiles[f] = mask.ravel() | process_tiles.get(f, False)
    for i, row in enumerate(metrics):
        # Never learn the baseline from declared transitions or the spike itself.
        near = [j for j in range(max(0, i-6), min(len(metrics), i+7))
                if j != i and not windows[j] and
                (windows[i] or not any(windows[min(i,j):max(i,j)+1]))]
        if len(near) < 2:
            continue
        baseline = np.median(guard[near], axis=0)
        limits = np.maximum(args.floor, args.factor * baseline)
        limits = np.maximum(limits, args.factor*np.median(scene_motion[near]))
        flank = [j for j in near if abs(i-j) == 1]
        limits[0] = max(args.floor, args.factor*baseline[0])
        peaks = limits.copy()
        if flank:
            peaks = np.maximum(peaks, FLANK_FACTOR*guard[flank].max(axis=0))
        rank = row / peaks
        # A spatially isolated hard step can occur during a crane or pan.
        # Accept that channel only when both immediate samples are quiet.
        process_mask = process_tiles.get(numbers[i+1])
        if len(flank) == 2 and process_mask is not None:
            process_factor = PROCESS_FACTOR_SCALE * args.factor
            local_background = np.maximum(np.median(metrics[near], axis=0), metrics[flank].max(axis=0))
            local_limits = np.maximum(args.floor, process_factor * local_background)
            rank[1:] = np.maximum(rank[1:], np.where(process_mask, (row / local_limits)[1:], 0))
        if i+1 in near:
            weakest = np.minimum(row, metrics[i+1])
            flash = (weakest > limits) & (returns[i+1] <= FLASH_RETURN*weakest)
            rank = np.maximum(rank, np.where(flash, weakest/limits, 0))
        if np.mean(row[1:] > args.floor) > 1/3:
            # Motion across most of the view must spike in the global MAD too.
            rank[1:] = 0
        candidates = np.flatnonzero(rank > 1)
        for index in candidates[np.argsort(-rank[candidates])]:
            in_process = index > 0 and process_mask is not None and process_mask[index-1]
            pattern = change_pattern(i, int(index), metrics, returns, windows, cuts, in_process)
            if pattern:
                break
        else:
            continue
        index = int(index)
        f = numbers[i+1]
        hit = dict(kind="POP", pattern=pattern, start=f, end=f,
                   tile=list(divmod(index-1, GRID[1])) if index else None,
                   delta=round(float(row[index]), 3), median=round(float(baseline[index]), 3),
                   global_mad=round(float(row[0]), 3), grid_max=round(float(row[1:].max()), 3))
        if windows[i]:
            suppressed.append(dict(hit, allowed=windows[i]))
        else:
            flags.append(hit)
    for start, end, name in plan.get("process_shots", []):
        run = None
        for f in range(start+1, end+2):
            quiet = (f <= end and not allowed_window(f, plan, args.tolerance)
                     and not allowed_window(f-1, plan, args.tolerance)
                     and activity[name][f] <= args.dead_floor)
            if quiet and run is None:
                run = f-1
            if not quiet and run is not None:
                if f-run >= args.dead_frames:
                    flags.append(dict(kind="DEAD", start=run, end=f-1, shot=name))
                run = None
    for hit in flags:
        if "shot" not in hit:
            hit["shot"] = next((n for s,e,n in plan.get("process_shots", [])
                                if s <= hit["start"] <= e), None)
    return sorted(flags, key=lambda h:h["start"]), suppressed


def make_strip(flags, numbers, thumbs, fps, path):
    # Merge nearby review intervals. Keep a true 4 Hz time grid and add
    # exact before/after tiles: a one-frame glitch can lie between 4 Hz samples.
    intervals = []
    pad = max(1, round(fps/4))
    for hit in flags:
        a, b = max(numbers[0], hit["start"]-pad), min(numbers[-1], hit["end"]+pad)
        if intervals and a <= intervals[-1][1]+1:
            intervals[-1][1] = max(intervals[-1][1], b)
            intervals[-1][2].append(hit)
        else:
            intervals.append([a, b, [hit]])
    rows = []
    for a,b,hits in intervals:
        exact = {h["start"] for h in hits} | {h["end"] for h in hits}
        before = {f-1 for f in exact if f > a}
        samples = {round(a+k*fps/4) for k in range(math.floor((b-a)*4/fps)+1)}
        times = sorted(samples | before | exact | {b})
        title = f"f{a}-{b}   " + ", ".join(sorted({h["shot"] or "outside process shots" for h in hits}))
        for i in range(0, len(times), 10):
            rows.append((title, times[i:i+10], exact, hits))
    width, height = 100, 166
    sheet = Image.new("RGB", (10*width, max(1,len(rows))*height), "#181818")
    draw = ImageDraw.Draw(sheet)
    if not rows:
        draw.text((6,5), "PASS - no flagged windows", fill="white")
    for r, (title, samples, exact, hits) in enumerate(rows):
        y = r*height
        draw.text((4,y+2), title, fill="white")
        for i,f in enumerate(samples):
            x = i*width
            im = Image.open(io.BytesIO(thumbs[f-numbers[0]]))
            tile = ImageOps.contain(im, (width-2, 128))
            sheet.paste(tile, (x,y+18))
            for hit in hits:
                if hit["start"] == f and hit.get("tile") is not None:
                    gy,gx = hit["tile"]
                    w,h = tile.size
                    draw.rectangle((x+gx*w/9, y+18+gy*h/16,
                                    x+(gx+1)*w/9, y+18+(gy+1)*h/16), outline="#ffbd48")
            label = str(f)
            if f in exact:
                label += " " + "/".join(sorted({h["kind"] for h in hits if f in (h["start"],h["end"])}))
            draw.text((x,y+148), label, fill="#ffbd48" if f in exact else "white")
    sheet.save(path)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--first-frame", type=int, default=1, help="MP4 first frame number")
    p.add_argument("--cuts", "--shots", dest="cuts")
    p.add_argument("--tolerance", type=int, default=2)
    p.add_argument("--factor", type=float, default=3.5)
    p.add_argument("--floor", type=float, default=8)
    p.add_argument("--dead-floor", type=float, default=0.35)
    p.add_argument("--dead-frames", type=int)
    p.add_argument("--report", type=Path)
    p.add_argument("--strip", type=Path, default=Path("smoothness-strip.png"))
    args = p.parse_args(argv)
    if not (all(math.isfinite(n) for n in (args.fps, args.factor, args.floor, args.dead_floor))
            and args.fps > 0 and args.tolerance >= 0
            and args.factor > 1 and args.floor > 0 and args.dead_floor >= 0):
        p.error("invalid fps, tolerance or thresholds")
    if args.dead_frames is None:
        args.dead_frames = max(2, round(0.4*args.fps))
    if args.dead_frames < 2:
        p.error("--dead-frames must be at least 2")
    t = time.monotonic()
    try:
        plan = load_plan(args.cuts)
        ns, metrics, returns, thumbs, activity = measure(args.source, args.first_frame, plan)
        flags, suppressed = detect(ns, metrics, returns, activity, plan, args)
        make_strip(flags, ns, thumbs, args.fps, args.strip)
        report = dict(status="FAIL" if flags else "PASS", source=str(args.source),
                      frames=len(ns), first=ns[0], last=ns[-1], fps=args.fps,
                      thresholds=dict(factor=args.factor, floor=args.floor, radius=6,
                                      flank_factor=FLANK_FACTOR, process_factor=PROCESS_FACTOR_SCALE*args.factor,
                                      context_radius=CONTEXT_RADIUS, context_factor=CONTEXT_FACTOR,
                                      context_tile_radius=CONTEXT_TILE_RADIUS, process_tile_radius=PROCESS_TILE_RADIUS,
                                      step_retention=STEP_RETENTION, flash_return=FLASH_RETURN,
                                      dead_floor=args.dead_floor, dead_frames=args.dead_frames),
                      plan=plan, tolerance=args.tolerance, flags=flags,
                      excluded_frames=sum(bool(allowed_window(n,plan,args.tolerance)) for n in ns),
                      suppressed=suppressed, strip=str(args.strip), seconds=round(time.monotonic()-t,2))
        write_report(report, args.report, f"{report['status']} | {len(ns)} frames | "
                     f"{dict(Counter(h['kind'] for h in flags))} | {report['seconds']} s")
        return int(bool(flags))
    except (OSError, ValueError) as exc:
        p.exit(2, f"input/output error: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
