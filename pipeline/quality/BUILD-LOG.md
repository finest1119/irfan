
## Builder C · method 3 · lookgate (30 Nov 2026, 17:15 MYT)

- **Files:** `lookgate.py` (stdlib + ffmpeg/ffprobe; faster-whisper only for `--transcribe`) and `reference_stats.json`. Modes: `measure`, `compare` (`--stats` reuses a measure JSON), `build-ref`, `--selftest`. Selftest PASS on the .venv Python 3.9 and the system python3: grey → luma 0.49, sat 0; red → sat/warm; still clip 100%; a 2 s pan → 1 move at 2.1–4.25 s; 1 hard cut at 6.0 s; a synthetic SRT gives the word count, hook and words/s; 1 silent gap.
- **References:** all 13 KAJIAN reels (Reel asal 01–13) from Facebook, at 1080×1920 AV1 with AAC audio, via `uvx yt-dlp` 2026.11.23. No YouTube fallback was needed. They were downloaded for analysis to the session scratchpad, not to the repo. The JSON stores only reel URLs and numbers: no paths and no transcripts. Pacing comes from faster-whisper small.en word timestamps, and the baselines use the same method.
- **Band (mean ± std):** luma 0.43±0.09, contrast 0.174±0.025, p5 0.115±0.06, p95 0.76±0.08, saturation 0.42±0.13, warm 0.07±0.11. Camera still 8±9%, moves 7.3±3.8/min, cuts 4.0±5.1/min, mean hold 0.9±0.6 s. Pace 3.17±0.24 words/s, hook 15±6 words, ending at 4.4±2.2 s, 10.5±2.1 words in the first 3 s. No silent gaps (ME runs an ambience/music bed). Self-check: none of the 13 FAIL its own band (4 PASS, 9 WARN).
- **Calibration:** the motion thresholds (tile |diff| > 6/255, ≥ 50% of textured tiles, 0.25 s lag) were tuned by eye on reel 01 at 4 fps: holds with swaying wheat and moving characters read as still, while crane moves read as moving. At 3/255, animated holds counted as camera motion.
- **Baseline:** WJH `earthquake early warning fb.mp4` FAILs on luma_p5 (0.31, z +3.3): its dark tail sits above every reference (max 0.23), from grading or from bright scenes without deep shadow (not diagnosed). Luma is 0.61 (z +1.9), and the camera is held or drifting slowly 83% of the time against ME's 8%. ED `moka pot fb.mp4` (page3/_qc asus-review copy) gets WARN: its look sits inside the band, but it is 77% still with a 5.5 s mean hold. ED `phone charging fb.mp4` FAILs on luma_p5 (0.24, z +2.2), and is 96% still with a 9 s mean hold. Our pace (3.1–3.3 words/s) and hooks are within the band.
- **Limits:**
  - The motion signal is still_pct and mean_hold_s. moves_per_min counts runs, so ME's near-continuous camera collapses into a few long moves and a PASS on it means little. ME's cuts_per_min includes whips and dives.
  - Motion is WARN-only (my choice; the spec made only pacing WARN-only). A still_pct z of +8 to +10 therefore exits 0. The chief may flip this to FAIL.
  - The look band is content-driven and wide. A PASS means "not grossly off", not "at ME level".
  - A slow drift below about 6/255 per 0.25 s counts as still. ED's slow dollies, for example, read as holds.
  - A fast whip can count as a cut.
  - silencedetect at −35 dB cannot see pauses under a music bed. `word_gaps_over_1p2s` from the transcript covers that case.
  - Burned-in captions are included in the look stats, as they are in ME's reels; `--mask y0:y1` excludes a band.
  - Hook = the first sentence by Whisper's punctuation.

## Builder A: method 1, scanned materials, HDRIs and props (30 Nov 2026, ~17:20 MYT, Opus 5.5)

- **`library.json`**: 87 curated Poly Haven CC0 assets. 50 textures at 2k JPG (diff/nor_gl/rough/disp, plus a metal map on 3), 10 HDRIs at 2k .hdr and 27 models as 1k glTF, with cut-out `*_alpha` maps added. Each asset records its id, kind, tags, page, authors, `real_size_m` (from the API's mm dimensions) and its files (url, size, md5, sha256). Separate from `assets/cc0/manifest.json`.
- **`fetch_library.py`**: stdlib only, Windows and Mac. Supports `--only ID` (exact), `--kind`, `--check`, `--resolve` (refreshes urls from api.polyhaven.com) and `--dest`. Resumes from `.part` with HTTP Range. Checks md5 on the first download, then records and enforces sha256. Writes `library.json` atomically.
- **Files** go to `assets/polyhaven/library/{textures,hdris,models}/<id>/`, which is gitignored. This is deliberately not `assets/polyhaven/hdri/` or `textures/`. `scene_lib_v2._find_hdri()` takes the first `hdri/*.hdr`, and `cutlib.polyhaven()` falls back to `textures/<id>/*_2k.jpg`, so new files in those folders could silently change existing builders.
- **Downloaded on this Mac**: 353 files, **639 MB**. `--check` reports 0 missing, and sha256 is recorded for every file.
- **`assetlib.py`** provides these functions:
  - `apply_pbr(obj, tex_id, scale, projection='box'|'uv', tint, wear, wetness, displacement='bump'|'true'|'none')`. Box mapping is metre-true and follows object scale. Relief in box mode comes from disp→Bump. With UVs, it uses nor_gl plus bump. Metal/ARM maps are wired to Metallic.
  - `set_hdri(id, strength, rotation_deg, background_strength)`.
  - `append_model(id, location, rotation_deg, scale)`. It returns one root empty. Repeat calls share mesh data. Foliage alpha is wired from `*_alpha` maps.
  - Also `model_parts`, `list_assets(kind, tag, installed)`, `use_eevee` (`BLENDER_EEVEE_NEXT` on 4.2–4.4, `BLENDER_EEVEE` on 5.x) and `AssetMissing`, which points to `fetch_library.py --only X`.
- **Selftest**: `Blender -b --factory-startup --python pipeline/quality/assetlib.py -- --selftest` gives **PASS** on Blender 5.3. It renders a 540×960 EEVEE still in ~10 s to `_selftest/assetlib.png`. Magenta 0.0000, luma mean 0.342, std 0.121. I viewed the still: mud ground, concrete box, tread-plate metal, two plants with cut-out leaves and the noon_grass sky. A smoke test of all 87 assets gave 0 errors.
- **Gaps**: Poly Haven has no palm, bicycle, traffic cone, plain plastic or brushed aluminium. I used these substitutes:
  - weathered_pvc_tank for plastic
  - metal_plate for metal
  - WetFloorSign_01 for a cone
  - palm_tree_bark as a texture only

  The selftest has not been run on Windows/Blender 4.x.

## Builder B: arrive.py + probe.py (methods 2 and 4), 30 Nov 2026 MYT

**Built.** `arrive.py` and `probe.py` (bpy only, Blender 5.3, no other files touched). Selftests run headless with `Blender -b --factory-startup --python pipeline/quality/<module>.py -- --selftest`. Both print PASS.

- **arrive.py helpers.** `grow_along`, `fill_from_lowest`, `sweep_build` (curve, axis or RING; modes grow/drop/slide), `spray_on`, `drop_ballistic`, `unfold`, `slide_in` and `place_by_hand` (bake or Child Of handoff).
  - Reveals use a geometry-nodes clamp (`Q_Clip`). It changes the evaluated geometry, so EEVEE, Cycles, shadows and the probe all agree, with no `hide_*` toggles.
  - `spray_on` mixes base→coat via the animated object property `q_coat` and an Attribute node. It adds a re-seeding droplet cone (tagged `q_fx`).
  - Every helper stamps `q_arrive` (its window) and `q_reveal`.
- **check_pops.** Scans every frame for in-view meshes and flags visibility, scale (scale, local bbox volume or diagonal; rotation-invariant), teleport (displacement discontinuity) and material problems. Material covers slot swaps and any animated material/node/`q_*` channel. CUT* markers, `whitelist_frames`, `whitelist_objects` and `q_pop_ok` are honoured.
- **probe.py.**
  - `camera_clearance`: 77 Fibonacci rays; too_close, or inside_mesh by backface fraction.
  - `floating_objects`: per-object BVH down-rays, so coincident resting faces are safe.
  - `interpenetration`: BVH overlap, then a straddle-depth test so resting contact reads 0.
  - `run_all`: writes JSON and prints PASS/FAIL per frame.
  - Floating and interpenetration only check in-view objects. They honour `q_airborne`, `q_ground`, `q_contact_ok` and `q_arrive` windows.

**Selftest results.** Outputs are in `_selftest/`.

| Check | Result |
|---|---|
| Arrivals scene: `check_pops` | flags only `POP_sphere` @60 |
| Arrivals scene: CUT marker | whitelists it |
| Arrivals scene: probe on the finished scene | PASS |
| Detector scene | scale, teleport and material pops each caught; slide, fast free fall and 24-frame scale-up controls clean |
| Probe: clean scene | PASS |
| Probe: bad scene | flags exactly the floater, boxA↔boxB, and the camera in the wall at f13; a too_close case is also caught |
| Renders (frame 40, viewed) | `arrive.png` (EEVEE, 540×960) and `arrive_cycles.png` |

**Fixed along the way.**
- Blender 5.3 GN modifier inputs live at `mod.properties.inputs.Socket_N.value` (`mod[...]` raises). This is handled by `_mod_set`.
- Stale `matrix_world` after Python placement: helpers call `_sync`.
- World-AABB volume was fooled by rotation (switched to the local bbox).
- The cube root of the volume over-reacted near zero thickness (switched to the raw volume).
- The default grow easing is now SINE (8-frame CUBIC parts read as pops).
- Sweep drop parts now start off-screen.

**Limitations.**
- Set the render resolution and camera before calling helpers (off-screen origins use the frame).
- The clip collapses geometry onto the cut plane: UV textures squash on growing faces (object-space textures don't), and concave/curved parts get a flat cap.
- `spray_on` copies materials per object.
- The probe samples every 6 frames, so pass every frame for final shots. Penetration depth is an estimate. GN/collection instances are not probed. Open meshes rely on consistent normals for inside_mesh.

**Builder B correction (audit pass, same day).**

Fixes:
- The clip group is now `Q_Clip_v2`. It deletes geometry while cut < Start, so free-air grows show no end cap before they begin (verified in `_selftest/horiz_pre.png` and `horiz_mid.png`).
- The `check_pops` "appears" rule now uses the bbox-volume fraction, so a thin starting sliver is fine.

New probe behaviour:
- `floating_objects` also samples a 5×5 grid of the part's underside. A wide slab on a narrow column failed with vertex samples only and now passes; an equal-footprint stack passes too.
- `interpenetration`/`run_all` gained `allow_pairs`. `q_contact_ok` tags are honoured in every mode.
- ORTHO cameras get a 5×5 forward near-plane ray grid.

New selftest assertions: slab on column, equal stack, `allow_pairs` and ortho near plane. Both selftests PASS.

Limitations:
- Only tested on macOS with Blender 5.3. Windows and 4.x are untested, and 4.x GN inputs are handled by the `mod[...]` fallback only.
- The probe skips out-of-frame objects by default (`only_in_view`).
- BVHs are rebuilt per sampled frame and per check, which is slow on dense scanned meshes.

## Chief audit + DBT pond A/B (30 Nov 2026, 17:18–20:35 MYT, Opus 5.5)

**Selftests (after the fixes):** lookgate PASS · probe PASS (new t8) · arrive PASS with renders (new test C) · assetlib PASS (new parent-scale check; render luma 0.342, magenta 0). GPU rule honoured: the WJH `render_episode_v2` jobs cleared at 17:32:48 before any render.

**Cross-module bugs found by repro and fixed (minimal):**
1. `assetlib.apply_pbr` box mapping used `obj.scale` only. Parented parts (210 objects in the pond scene, and glTF children) got the wrong texel size: under a 2× parent the mapping was 0.5 where 1.0 was needed. It now uses `_world_scale()`, built from the parent chain so a stale `matrix_world` cannot affect it.
2. `probe` read `q_arrive`, `q_airborne`, `q_ground`, `q_contact_ok`, `q_fx` and `q_probe_ignore` only on the mesh itself. Arrive helpers stamp an `append_model` root EMPTY, so a dropped plant pot was flagged as floating mid-drop. Tags and contact names are now inherited from ancestors.
3. `arrive.world_bbox` on an EMPTY root returned a point. As a result, `slide_in` on a table or shelf started in view. It now returns the union of the root's mesh descendants. `check_pops` also honours `q_fx`, `q_pop_ok` and whitelists set on ancestors.
4. `probe.floating_objects` flagged upper parts of one library model (`potted_plant_02_leaves` over its own pot) as floaters. Parts under an `assetlib` root are now judged by the model's lowest part (selftest t9). The B-scene probe delta predates this fix.
- **apply_pbr + grow_along on one object:** checked with a box-mapped concrete wall grown halfway (`_selftest/pbr_grow_f21.png`). Magenta 0. The texture stays metre-true and the cap is textured with no squash.
- Not changed, by design: `grow_along` raises a clear TypeError on an EMPTY. `apply_pbr(slot=None)` replaces every slot, so pass `slot=` for multi-slot cut-away objects.

**A/B:** `page4/di-belakang-tabir/pilot_ed01/ab_quality_v5.py` opens `out_v4/preview/timeline.blend` (source digest matched) in memory and never saves it. Beat: 'Dari longkang ke kolam', frame 2010. Both stills: EEVEE, 64 samples, 1080×1920, simplify off.
- **B changes:**
  - apply_pbr on 270 slots / 15 materials: plaster, pantiles, zinc, uPVC, asphalt, verge, 5 soil layers.
  - Pond concrete is kept: it is already a scan and carries the wet-witness band.
  - Lighting: overcast_soil HDRI at 0.35 for light. The builder's own sky stays visible.
  - Grade: AgX High Contrast, exposure +0.4, cool fill ×0.25.
  - EEVEE raytraced refraction on the water. Without it the pond renders clear in EEVEE, in A too.
  - 5 props: chair, aircon, plant, bucket, boulder.
- **Look stats:**

  | | A | B still | B clip |
  |---|---|---|---|
  | p5 | 0.220 (z +1.8) | 0.114 (z 0.0) | 0.114 |
  | contrast | 0.160 | 0.188 | — |
  | saturation | 0.191 (z −1.8) | 0.380 | — |

  The B clip's lookgate result is PASS on all rows: still 10.4% (band 7.8 ± 8.8), mean hold 0.62 s.
- **Clip:** 180 frames at 30 fps, 540×960, 32 samples. The camera never holds: a 24° arc plus a 40% push, eased with an end speed of 0.6× the mean. The inlet headwall arrives by grow_along at f1845–1887, then the pond fills by fill_from_lowest at f1891–1957. hide_render FX keys are frozen at f2010 (450 curves), and timeline markers are unbound in memory.
- **check_pops:**
  - Raw: FAIL, only the builder's 18 driver-looped 'Catchlight in outlet runoff' beads, flagged as teleports.
  - With driver FX whitelisted: PASS.
- **probe (6 frames):** the B delta against the untouched baseline (308 floating, 1110 pairs already in the builder scene) is +1 floating (`potted_plant_02_leaves`, a sibling part inside its own model) and +2 pairs (aircon ↔ Window sill.002, a real placement clash). The arrivals added nothing.
- **Times:**
  - Stills: A 28 s, B 30–36 s.
  - Clip: 32 s/frame (97 min) while probe ran on the CPU at the same time. 3 frames re-timed uncontended ran at 6.6 s/frame. I only checked for WJH renders before each launch, so I cannot confirm the GPU stayed free throughout. A proxy at 180×320 ran at 1 s/frame.
  - probe on the B scene: 6530 s, contended, against 272 s for the baseline. It is too slow for a 1,900-object scene.

**Verdict:** B is clearly better on the soil cut, the shadow floor and the dressing, and the clip passes the band. It is not yet at ME level.
- Roof grime blotches are large.
- The rocky parent-rock texture is over-scaled.
- The wet band reads weaker under the flatter light.
- The outlet jet runs while the pond is still empty.
- The headwall arrival sits behind the left wall top and does not read in this wide shot (not visually confirmed).
- The aircon clips Window sill.002 in the delivered still and clip.
- A is EEVEE of a Cycles-authored scene. In EEVEE the builder's water renders nearly clear, so part of B's pond gain is the EEVEE refraction fix, not the v5 tools.

Outputs: `page4/di-belakang-tabir/pilot_ed01/ab_v5/`.

## DBT pond pilot · v5 master builder (30 Nov 2026, 20:45–22:20 MYT, Opus 5.5)

**New files** (all in `page4/di-belakang-tabir/pilot_ed01/`):
- `build_ed01_v5.py`: the master builder. It has the same story, timing, frame count, audio cues and CLI as v4, and writes to `out_v5/`.
- `verify_ed01_v5.py`: Mac checks for stills, pops, camera, probe, preview and VRAM.
- `camera_match_v5.py`: builds the reference | ours sheet.

**Shared modules:**
- No changes to `pipeline/quality/*`.
- `reel_v4_render.py` is unchanged. v5 overrides its `working_dir`, `devices`, `configure` and `worker` in-process only.
- `page4/assemble_v4.py`: one opt-in flag, `--v5`, for DBT only. It points `branch` at `out_v5` and `script` at `build_ed01_v5.py`. The v4 and KBD paths are unchanged.

**Modules used:** `assetlib` (apply_pbr, set_hdri, append_model) and `arrive` (Q_Clip via `_clip_group`, `_mod_set` and `_socket_id`, check_pops). From `probe` I used `camera_clearance` and `_ray` (prop settling).

**Findings that matter for other builders:**
1. **Python drivers are disabled.** The launcher's `--disable-autoexec` disables every non-simple driver expression, and `%` and `**` are NOT simple. v4's falling bead, rain and catchlights were therefore frozen in all v4 renders. Use `fmod` and `pow`, or bake.
2. **Stale matrix_world.** `matrix_world` is stale right after `C.box()` or a location set. An origin shift computed from it put a v5 helper plane at the world origin. Use `obj.location`, or call `arrive._sync`.
3. **Q_Clip along world Z on an inclined part.** It collapses the part to a horizontal sheet that spans the part's whole run, and check_pops then flags a "disappears" event. Clip inclined parts along their own axis.
4. **Scenario resets.** These must be counted in frames (`frame(t0)`), or the state flips a frame after the cut.

**Results:**
- check_pops over 1–2016: PASS. Whitelisted: the 23 cut frames only. Tags: `q_fx` on 18 catchlights and 11 spray droplets (both wrap at zero scale where hidden), and `q_pop_ok` on one flat foam layer. v4 baseline: 329 flags.
- Camera clearance: clean, except the intended bead macro.
- Probe float/pairs, the full preview and lookgate, and a timed master batch were not run: the chief's Mac hold came at 22:20. Commands and estimates are in the pilot REPORT.md.

**DBT v5, chief-review round (1 Dec 2026, 00:00–02:15 MYT, Opus 5.5).**
- **Fixes:**
  - The bench was floating: it now has a pedestal and floor pad.
  - The inflow now runs along the real culvert invert, as white water, a gravity nappe, a foam boil and a wet lip stain, all driven by the hydro inflow.
  - The aircon sits under a window.
  - Mounted marks and the intake are tagged.
- **New `verify_ed01_v5.py` modes:**
  - `drivers`: run under `--disable-autoexec`. 220 drivers, 0 non-simple, and the sampled values move.
  - `probeall`: `probe.run_all`.
- **Results on the final timeline:**
  - check_pops PASS.
  - Touched-parts floating: none.
  - run_all delta vs v4: only v4 façade parts newly in frame under the wider lenses.
- **Lesson:** a probe that tags non-target objects `q_probe_ignore` also deletes their supports, so everything reads "nothing below". Run the full probe and filter the results instead.
- **Not done:**
  - Preview, lookgate and the timed batch: three WJH `render_episode_v2` jobs held the GPU from 00:00 to at least 02:15.
  - No commit or push: the repo is public and needs Irfan's own go-ahead.

## KBD SME-01 · v5 master builder (30 Nov 20:40 – 1 Dec 2026 MYT, Opus 5.5)

- **Files:** `page4/kita-buat-dia/pilot_sme01/build_sme01_v5.py` (builder) and `verify_v5.py` (Mac checks).
- **Approach:** v4's scene is built in memory, then upgraded. v3, v4 and the shared modules are not edited. Dell's DELL-LOCAL fixes (commit 1ad2a45) come in through v3/v4 as they are.
- **Recorder:** v4's `keys()` and `visible()` are swapped for a recorder. Every hide_render group (115) is remapped to an arrival, and a group with no mapping prints a warning. None were left unmapped.
- **Shared-file change:** `page4/assemble_v4.py`. DBT's opt-in `--v5` flag now also selects `build_sme01_v5.py` / `out_v5` for KBD. The default is still v4.
- **Results:**
  - check_pops, all 1,992 frames: PASS, 0 flagged (v4: 115).
  - Probe camera clearance, every 2nd frame at 0.12 m: 0 hits (13 before the lid-park and camera-detour fixes).
  - Probe run_all, every 48th frame: floating 88 and 141 interpenetrating pairs (v4: 90 / 147). The only new item is an awning brace touching the canvas, which the wider lenses bring into frame.
- **Lessons (for other builders):**
  1. Objects made with cutlib `sphere()` carry their size in object scale. A scale envelope must multiply that scale. Keying (1,1,1) turned the rain and juice drops into metre-wide spheres.
  2. check_pops measures **local** bounding boxes. A Q_Clip cut along an oblique axis leaves a thin slab with a large local box, so it reads as a pop. Snap the section axis to the part's nearest local axis.
  3. With collapse-only sections, small parts vanish within one frame. Give each part its own collapse window of ≥10 frames, timed by when the global sweep reaches it.
  4. v4 placed parts relative to their parent (e.g. the roller's local offsets). Once the drive is re-integrated, the stop angle changes and those offsets rotate. Solve the path in world space and convert to the parent frame.
  5. EEVEE raytraced refraction hides objects inside clear glass. For readable jugs, use a transparent BSDF with a Fresnel-mixed gloss.
  6. AgX desaturates highlights, so close skin under a nearby strip light reads pale. This was fixed with light linking that excludes the insert hand from that light.
  7. `bpy.context.window.scene` can be left on v3's Bullet settling scene. Reset it before calling any in-view or depsgraph helper.

## Camera v6 (1 Dec 2026 MYT, Opus 5.5 builder; not committed)

Basis: research/CAMERA-GAP-STARSHIP.md rev 2.

### `pipeline/blender/wjh_oneshot.py` (replaced in one atomic write)
- New opt-in keys under `render.quality_v5`:
  - `camera`: `"v6"` (default `"v5"`)
  - `split_s`: 0 means 9 s under v5 and 4 s under v6
  - `drift_pct`: 7
  - `whip_peak`: ≥1.15 switches to a nonic ease, +31 % peak at the same duration
  - `whip_shutter`: e.g. 0.6, keys `motion_blur_shutter` across whips
  - `follow_omega`: 6
- `W.Follow(subject_fn, offset, lead, lens, aim_offset)`: a critically damped spring evaluated as a convolution over the past, so it is a pure function of t.
- VIEWS entries may be `(fraction, view, move)`, with move one of push, rise, rise-, track, track-, orbit, orbit-, hold.
  - Push stops at 45 % of the eye–aim distance, then continues as a track.
- An auto-split warns that a mark is missing and inserts a one-way accent (22° orbit plus a 12 % push). It never re-pushes back and forth.
- `Route.whips()` is new. The `legs` 6-tuples are kept, because `quad_jump` reads them.
- **Verified:** without `camera`, `Route.at()` is byte-identical to the old module for every 24 fps sample of Starship, Spain and El Niño.

### `pipeline/quality/lookgate.py`
- New `flow` block: the report's phase-correlation method, numpy imported lazily, skipped with a note if numpy is missing.
- Four motion gates, printed after the band table and written under `"gates"`. They WARN by default; `--motion-fail` makes a miss FAIL. `--no-flow` skips the flow block.
- `--selftest` passes.
- Port check against the report's numbers:

  | Reel | Marks per 10 s | Longest still | p90 1-frame | Median |
  |---|---|---|---|---|
  | 13 ME reels, port (median) | 2.84 | 1.38 s | 66.4 | 5.6 |
  | 13 ME reels, report | 3.0 | 1.4 s | 68 | 6.0 |
  | Starship, port | 1.86 | 3.38 s | 27.2 | — |
  | Starship, report | 1.7 | 3.4 s | 26 | — |

### `pipeline/quality/campath.py` (new)
- Offline route check: stubs bpy, captures the builder's VIEWS and projects world points.
- Calibrated on Starship v5:
  - median 4.7 vs 4.6 in the flow, 15 fast moves vs 15;
  - p90 1-frame reads high because the flow saturates on whips;
  - an orbit or rise about the aim reads as still.
- Starship results:

  | Run | Marks per 10 s | Longest still | Hold proxy |
  |---|---|---|---|
  | v5, whole reel | 1.74 | 5.9 s | 3.1 s |
  | v6, flag only | 2.90 | 0.62 s | 0.54 s |
  | v6 + `research/camera-v6/starship_views_v6.py` (Follow) | 2.90 | 0.62 s | 0.56 s |
  | v5, 14.5–40.3 s | 1.16 | 5.67 s | — |
  | v6, 14.5–40.3 s | 3.10 | 0.54 s | — |

### Other files
- `research/CAMERA-RULES-DRAFT.md`
- `research/camera-v6/` (`starship_episode_v6.json`, `proxy_ab.sh`)

### Proxy and open items
- Proxy not run: Blender was busy.
- Not checked: clearance (`--v5check`) and the EEVEE handling of the animated shutter.

### Camera v6 follow-up after the audit
- **Fix: `rise` no longer snaps a low or top-down mark.** The clamp on the change in elevation is now relative to the mark's starting elevation, not an absolute range.
- **Continuity scan (30 fps poses):** no pops in either the flag-only v6 route or the Follow variant.
- **v5 identity re-checked:** still byte-identical.
- **Proxy B sets only `camera` = `v6`.** `whip_shutter` is not set there, because it is unverified.
- **Gate caveat:** only 4 of the 13 ME reels pass all three flow gates.
  - 3 miss on marks, 6 on the longest still, and 1 on p90.
  - Keep the gates at WARN; do not turn on `--motion-fail` yet.
- **Path-model numbers, not flow:** the flag-only v6 figure of 2.9 marks/10 s comes from the auto-split accents. Confirm it with the proxy and lookgate flow.

## 1 Dec 2026 · Real-sample SFX library and rollout to every Page (Opus builder)

### What changed
- **Library.** 289 files, 162 MB on disk (cap: 3 GB). The list is `pipeline/quality/sfx_library.json` and the audio is in `assets/sfx/`, which is git-ignored (`.gitignore` now has `assets/sfx/`).
  - Each entry records its kinds, role, duration, bytes, sha256, page and licence.
  - `pipeline/quality/fetch_sfx.py` fetches the library. It is stdlib-only, runs on Windows and Mac, is resumable, verifies sha256, and reads only the listed archive members. `--check` reports 289/289 verified. A clean-room fetch (all Kenney and OpenGameArt files plus 3 Commons files) into scratch gave 222/222 OK.

  | Source | Files | Licence |
  |---|---|---|
  | Kenney Impact Sounds, RPG Audio, Interface Sounds | 140 | CC0-1.0 |
  | OpenGameArt pages showing CC0 only | 79 | CC0 |
  | Wikimedia Commons | 70 | CC0; PD-self / PD-author (incl. pdsounds.org); 4 PD-USGov (3 NASA launch, 1 NIOSH) |

- **Not used or blocked:**
  - BigSoundBank: CC0, but it sits behind a Cloudflare bot challenge.
  - Sonniss: multi-GB archives.
  - Freesound: needs an account. Two Commons files are CC0 re-uploads from Freesound and are noted per entry.
- **Speech removed.** Whisper found narration in NASA STS-26 and STS-41D, so both were dropped. Electricity-ar (CC BY-SA) and Swale (licence unclear) were dropped too, as were the freight train (mixed content) and the Alexa mall recording (possible announcements). Secondary tags were trimmed so each kind only draws files whose main content matches.
- **`sfx.py`:**
  - `render_sound()` takes a library sample and falls back to synthesis.
  - The sample choice is seeded and sorted by id.
  - Each sample gets ±60 cents of pitch and ±1 dB of gain.
  - Beds use a crossfade loop. Sustained spots keep their attack and then loop. Contact spots start at their onset, and hammer plays 3 strikes.
  - Levels are normalised as before.
  - New kinds: machinery, traffic, birds, footsteps, door, metal_creak, liquid_pour, electrical_buzz.
  - `kind:"file"` plays a local file, `cue.source` pins a cue to synth or to one id, and `SFX_LIBRARY=0` switches to synth only.
  - `sfx_stats.json` reports `sources`.
- **Hooks:**
  - `pipeline/make_episode.py` gets `mix_sfx()` in `step_assemble_v2` and in the legacy assemble. It writes a draft `episodes/<ep>/sfx.json` when no sheet exists, falls back to voice-only on error, and is turned off by `REEL_SFX=0` or episode `"sfx": false`.
  - `page4/reel_v4_audio.py` `build_audio` gets `mix_sfx()`. It builds the Timeline from rows and cards, uses `<pilot>/sfx.json` (writing a draft if it is missing), and mixes to −14 LUFS. `REEL_SFX=0` keeps the old −16 path.
- **QC.** `pipeline/qc_full.py` `sfx_checks()` fails on:
  - a missing stem, unless SFX is opted out;
  - a silent stem;
  - any 400 ms speech window with the SFX within 8 dB of the voice.

  The pause and lead-silence checks now run on the voice track. For BM pilots, set `QC_SFX_DIR`.
- `page3/tools/make_episode.py` is unchanged; the assemble hook auto-suggests.

### Tests
- `sfx.py --selftest` passes with the library and with `SFX_LIBRARY=0`.
- `page3/tools/test_make_episode.py` 18 OK; `test_hometown_plan.py` 17 OK.
- `page2/tools/test_oneshot.py` has 1 failure that was already there ("no placed builds yet"). The files involved were not touched.
- `mix_sfx` was tested on a scratch copy of the Starship workdir (25 real cues and 1 synth) and on a synthetic BM voice (DBT, 7 real samples, exactly 20.000 s at 48 kHz). The gemini/TTS path was not run.

### Demo v2
- **File:** `output/starship-catch/sfx_demo/Starship catch SFX demo v2 (real).mp4`. Stems are in `sfx_demo/v2_real/`.
- **Sources:** 27 real samples and 1 synth (the `air` bed). Re-rendered after the tag trim.
- **Levels:** −14.1 LUFS, true peak −1.7 dBTP, LRA 2.8. Minimum speech margin 8.0 dB, with 0 windows under. `refcheck`: all four measures in range (gap −21.8, floor −31.6, sub −40.3, 0 dips).
- **QC:** `qc_full.py` end to end with `QC_SFX_DIR` gave Auto PASS: pause check on `voice_norm.wav`, WER 0.022.
- **Untouched (sha1 checked before and after):** the booked mp4 and fb copy, and the v1 demo with its stems.

### Open
- **Nobody has listened** to the library or to demo v2. Some picks are only approximate, such as the pencil sharpener and roof-window motor as `hydraulic`. Prune by id or pin `source`.
- `air`, `room` beyond one file, and `birds` beyond one file are thin, so they fall back to synth.
- **WARNING for concurrent sessions:** re-assembling an already-booked WJH/SME/ED episode now adds SFX by default. Use `REEL_SFX=0`. `qc_full` now flags reels without a stem unless SFX is opted out.
- A stale `audio/sfx` stem is deleted before every mix (also in the page4 `REEL_SFX=0` path), so QC never passes a voice-only reel on an old stem.
- A full Commons fetch takes about an hour per laptop because of Wikimedia's 429 rate limit (Retry-After 600 s). The originals are kept and decoded at mix time, not converted to 48 kHz.

| 2 Dec 2026 12:06 MYT · Poly Haven anim_lib assets (Opus sub-agent) | +27 CC0 assets in `library.json` (tags `anim:dig/membrane/pour/brick/site`), resolved via API and fetched with `fetch_library.py` (111 files, 216.5 MB, md5+sha256 verified, 0 failures; `--check` 114 assets OK, library 855.5 MB). No plastic-sheet texture exists on Poly Haven; `running_track` is the rubber stand-in. List: `assets/polyhaven/README.md`. |
| 2 Dec 2026 12:47 MYT · Poly Haven calendar asset pack (Opus sub-agent, Irfan approved, cap 30 GB) | +1,301 CC0 assets in `library.json` tagged `cal:sky-weather/studio/urban-street/dbt-home/industrial-transport/nature-water/workshop-farm` (460 HDRIs, 497 textures, 344 models; all 2k, models now 2k glTF). Resolved offline from cached api.polyhaven.com responses (no bare `--resolve`), fetched with `fetch_library.py --only` in 9 batches of about 1.5 GB with a disk check before each: 4,412 files, 13.0 GB, 0 failures, 0 retries. `--check`: 1,415 assets OK, 13.85 GB. Mapping + gaps: `pipeline/quality/ASSET-PLAN.md`. Backup: scratchpad `library.json.bak2`. |
