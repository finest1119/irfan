# Animation gates 3a and 3b

Run 3a on the Blender builder before rendering. Run 3b on the PNG animatic or its MP4 at the production frame rate. Each command writes a short summary to stderr and a JSON report to stdout. Use `--report FILE` to save the JSON directly. Exit codes are 0 for pass, 1 for findings and 2 for an input or runtime error.

## Hill Fridge replay

From the repository root, use a writable report directory. The two gate commands below should each exit 1 on v2.

```sh
qc_dir=$(mktemp -d)
plan=pipeline/quality/_selftest/hill_fridge_v2_cuts.json
export PYTHONDONTWRITEBYTECODE=1

.venv/bin/python pipeline/quality/anim_lint.py page3/quality/ed_hill_fridge_v2.py \
  --cuts "$plan" --report "$qc_dir/lint.json"

.venv/bin/python pipeline/quality/smoothness_qc.py output/ed-hill-fridge/v2/frames \
  --fps 30 --shots "$plan" --report "$qc_dir/smoothness.json" --strip "$qc_dir/strip.png"
```

## Declaring transitions and regions

Use the same integer frame coordinates for Blender keys, image filenames and the shot sheet. PNG numbers come from the trailing digits in each filename and must form a consecutive sequence. MP4 frames start at 1 by default. Set `--first-frame 0` for a zero-based video. MP4 input needs FFmpeg on PATH. Supply the actual fps for strip spacing and the default dead-zone duration.

```json
{
  "cuts": [120],
  "whips": [[240, 248]],
  "occluded": [[310, 313]],
  "process_shots": [[20, 95, "wrap"]],
  "process_regions": {"wrap": [0.15, 0.35, 0.85, 0.72]}
}
```

Ranges include both endpoints. A cut identifies the first frame with the new picture. Declare the span of the fast camera move under `whips` and a transition hidden by an occluder under `occluded`. The default `--tolerance 2` expands each end by two frames. For the example above, f118–122, f238–250 and f308–315 are exempt. Both tools accept empty or omitted declarations. In 3b, `--shots` and `--cuts` are aliases for the same file.

A process region uses normalized `[left, top, right, bottom]` measured from the top left. Enclose the working material over the duration of the shot. Use separate shot names and boxes when the camera reframes. Without a box, dead-zone measurement uses the entire image, so background motion can mask a stalled process.

### Hill Fridge declaration

The fixture follows section D of `output/ed-hill-fridge/v2/SHOTLIST-V2.md`, using the printed frame boundaries. The PNG sequence begins at f1. The shot list describes a continuous camera, so the hard-cut list is empty. Shared shot endpoints are retained.

| Transition | Inclusive frames before tolerance |
|---|---|
| Opening whip, door whip, interior whip | 1–9, 63–71, 126–134 |
| S10 exit, S13 exit, S23 sky whip | 735–737, 894–908, 1482–1505 |
| Macro push, macro pullback, pan to soda, tilt to fan | 1551–1568, 1608–1626, 1779–1794, 1822–1842 |
| S35 exit whip | 2052–2058 |
| Mud wipe, arch threshold, ceiling wipe | 281–298, 441, 597–609 |
| Suburb dirt wipe, final dirt wipe | 1963–1988, 2171–2190 |

For the opening settle and S07 threshold, the builder supplies f9 and f441 where the shot list gives a description. The door whip uses the approximate 2.1 s cue through the S02 endpoint. These are plan-based windows. A render that moves a transition outside the plan can still draw a flag. Continuous orbits, thermal color sweeps and ordinary shot starts receive no blanket exemption.

The three process shots are the dig at f1–38, membrane at f609–674 and backfill at f674–737. Their boxes cover the excavation face, the arch crown and the overburden respectively.

## Gate 3a

The static pass parses the builder as Python AST. It recognizes visibility setters and keys, CONSTANT interpolation, zero or near-zero scale (absolute magnitude up to 0.001), pop helpers, scheduled show intervals and frame-dependent mesh/material swaps. It resolves simple arithmetic, literal schedules, bounded ranges, fixed-size lists, common helper calls and frame equality guards. Locations in the report identify the source line, enclosing loop or helper, object expression and timing expression when available.

A finding with a numeric frame gets its matching allowed window or FAIL. A recognized operation with unresolved timing also fails for review. A scale key rising from zero within two frames is checked at the arrival frame as well. Source counts include setup code, helper calls and endpoints beyond the last rendered frame. A report entry represents a source operation. Multiple source operations can describe the same visible change. Arbitrary imported helpers, runtime-generated Python, drivers and simulations require additional inspection.

For authored F-curves, use the optional Blender pass. The command can also take a builder positional argument to collect both sets of results.

```sh
.venv/bin/python pipeline/quality/anim_lint.py --blend /path/to/animatic.blend \
  --cuts /path/to/shot-plan.json --report /tmp/anim-runtime.json
```

The default executable is `/opt/homebrew/bin/blender`. Override it with `--blender PATH`. Blender opens the file in background mode with auto-execution disabled. The collector visits legacy actions and layered action channel bags, including unused actions. Each matching key records its action, layer/slot, data path, array index, authored key frame and interpolation. CONSTANT means the outgoing segment from that key. NLA strip-control curves are also inspected. For a strip with timing offsets, scaling or repeats, compare action keys in action coordinates or inspect a baked timeline. Driver mapping points store the driver input value and fail for unresolved scene timing.

## Gate 3b

The default analysis uses an 8-bit grayscale grid of 144 × 256 pixels. Hann-windowed phase correlation estimates integer global translation over both one-frame and two-frame intervals. A shift may span up to a quarter of the image in either axis (36 × 64 analysis pixels). The shift must improve the clipped luminance error on the common image area overall and by more than 0.1 level in at least three of its four quadrants. Only overlapping pixels contribute change. This keeps a moving foreground object from setting the camera motion on a mostly static background. The detector measures full-frame mean absolute difference (MAD) and MAD in each of 9 × 16 tiles. The reported frame is the destination of the change.

| Control | Default | Meaning |
|---|---|---|
| `--floor` | 8 luminance levels | Minimum POP magnitude on the 0–255 scale |
| `--factor` | 3.5 | Ratio above the local temporal median |
| Baseline | ±6 frames | Excludes the candidate and declared transitions. Needs at least two comparable differences |
| Immediate neighbor factor | 1.7× | Candidate magnitude relative to the larger adjacent difference |
| Process candidate factor | 0.75 × `--factor` (2.625× by default) | Within the declared process box, compare the tile with its own median and both immediate neighbors |
| Neighborhood peak | 1.4× within ±3 frames | Compare mean activity in a 5 × 5 tile neighborhood, or 3 × 3 for a tile in a declared process box |
| Step retention | 50% | Minimum two-frame residual on each available side, relative to the candidate difference |
| Flash return | 12% | Maximum two-frame residual relative to the weaker incoming/outgoing change, in both the tile and its neighborhood |
| `--dead-floor` | 0.35 luminance levels | Maximum mean change inside a quiet process region |
| `--dead-frames` | 12 at 30 fps | Inclusive frames in a quiet run, scaled as 0.4 s at other frame rates |
| `--tolerance` | 2 frames | Margin around each declared cut, whip or occlusion |

The regional baseline incorporates 35% of surrounding tile motion and the scene's 90th-percentile tile motion. Widespread movement covering more than one third of tiles must register as a global spike. The gate then checks each candidate channel in score order. A persistent step must rise above the surrounding motion and retain its contrast across the neighboring frame pairs. A one-frame flash must return close to the earlier picture across the local neighborhood. The report identifies which pattern triggered. Hard cuts bound these comparisons. Continuous motion in a whip or occlusion can provide context for the first eligible frame. Declared transitions and their tolerance stay out of the temporal median.

Rotation, zoom, parallax and rapid lighting changes can leave residuals after translation correction. Closely spaced steps in the same neighborhood can also fall below the peak threshold. Use the strip to review the surviving changes and gate 3a to check smaller authored steps.

The detector scans for POPs across the full sequence. DEAD runs are limited to declared process shots and split at exemptions. JSON includes the thresholds, plan, number of exempt frames, suppressed candidates and individual findings. The single strip groups overlapping review windows. Each window shows 4 fps context plus exact flagged and preceding frames. Amber marks the affected tile when a regional score triggered. Long windows wrap across rows. The strip and JSON form a pair for review.

## Synthetic regression tests

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q pipeline/quality/test_anim_gates.py
```

The suite also runs with `.venv/bin/python pipeline/quality/test_anim_gates.py -v` using the standard library runner. It covers eased progression, a small persistent step, a one-frame flash, a translating camera, a textured pan easing to 11 analysis pixels per frame with and without a persistent object change, a stationary process with moving surroundings, the 12-frame threshold, exemption boundaries, missing PNGs, MP4 numbering and static helper schedules.

## Hill Fridge v2 acceptance run, 2 December 2026

Gate 3a returned 1 with 188 failed source findings and 55 allowed. Of the 188, 19 had unresolved timing and 44 were end-exclusive keys at f2318. The four cave slices end at f12, 19, 26 and 33. The membrane side appears at f612 and its 12 arch segments appear at f616, 619, 622, 626, 629, 633, 636, 639, 643, 646, 650 and 653. Twelve backfill lumps appear every four frames from f690 through f734 and hide ten frames later. The three overburden layers return at f690, 705 and 720.

Before B2 tuning, gate 3b returned 1 after 83.8 seconds on 2,317 full-resolution PNGs at 30 fps. It flagged 45 POP frames in 16 review windows and zero DEAD runs. It caught all four cave-slice frames, the membrane segment at f646, the roll disappearing at f664 and the three backfill layers at f690, 705 and 720. Small membrane segments can remain below the image threshold. The plan covered 290 frames after tolerance. Both gates reported zero failures within those exemptions.

Visual review judged 25 of the 45 frame alarms to be ordinary motion or effects. Six of the 16 windows contained only those alarms. They centred on f137, f740, f838, f1231–1242, f1654–1667 and f2074–2075, including camera moves, a travelling light ray and thermal sweeps. The camera jump at f2107 falls outside the scheduled S35 exit and merits review as a plan/render mismatch. Thresholds and process boxes were calibrated on this example.

### B2 replay on the same PNGs and declaration

| Gate 3b result | Before B2 | After B2 |
|---|---:|---:|
| POP frames | 45 | 19 |
| Visually judged false positives | 25 | 4 |
| Required target frames caught | 9 | 9 |
| Flags inside the 290 exempt frames | 0 | 0 |
| DEAD runs | 0 | 0 |
| Seconds for 2,317 PNGs | 83.8 | 78.4 |

Both runs caught the cave slices at f12, f19, f26 and f33, the membrane segment at f646 and roll removal at f664, and the backfill layers at f690, f705 and f720. The revised f690 tile marks the arriving layer on the right side of the arch. Four more flags at f308, f320, f326 and f332 show sections appearing along the arch. The interior changes abruptly at f962, and the camera jumps outside the declared transition at f2107.

The four remaining false positives are the travelling light ray at f1231 and thermal sweeps at f1655, f1667 and f2075. The replay uses the original cuts, tolerance and process regions. These counts apply to this render. Both the zero-POP textured pan and the same pan with a single inserted step pass their regression assertions.

[Saved gate report](_selftest/hill_fridge_v2_smoothness.json) · [Flagged-frame strip](_selftest/hill_fridge_v2_strip.png)
