# ED-01 · Hujan berhenti. Kolam masih bekerja.

[Watch the six-second hook](hook_6s.mp4). The last drop clears the gutter while the downpipe still runs. The pond sequence follows a single water-green leaf from the inlet to the outlet in a generic Malaysian taman perumahan.

| Frame | What to look for |
| --- | --- |
| [1 · Hook](beat1_hook.png) | A bead below the zinc gutter, a running downpipe and ripples in the open longkang. |
| [2 · Inflow](beat2_inflow.png) | The terrace row and parked kapcai establish scale. Across the diagonal cut, the 1.50 m inlet and 0.33 m outlet share an invert. |
| [3 · High level](beat3_level.png) | The water reaches about 7 cm below the damp line. Gauge marks on the back wall give the viewer a fixed reference. |
| [4 · Outflow](beat4_outflow.png) | The surface is about 43 cm lower. The leaf reaches the upstream lip while a thin jet runs into the receiving channel on the other side. |

The walls use textured cast concrete with exposed aggregate on the cut ends. The roadway, grass verge and wet soil continue across the section. The Page’s tropical daylight preset supplies a warm key over the tiles, with a local cool fill under the eaves. Modeled currents, animated jet fluting and impact rings carry the water movement. Frames are uncaptioned, with asphalt or soil beneath the action for bottom-centre BM subtitles.

## Rebuild and timing

From this folder, run the following command with Blender and FFmpeg available on PATH. The builder uses the repository’s cutaway library and local texture assets.

```sh
blender -b --factory-startup --python-exit-code 1 -P build_ed01.py
```

Blender 5.3.0 on the Mac used Cycles CPU and OpenImageDenoise. The four 1080 × 1920 stills used 10 samples. The 540 × 960 hook used 4 samples per frame.

| Final render | Elapsed |
| --- | ---: |
| Hook still | 21.16 s |
| Inflow still | 17.28 s |
| High-level still | 15.13 s |
| Outflow still | 16.99 s |
| Hook, 144 source frames | 5 min 54.47 s |
| **Total Cycles render, denoise and image writes** | **7 min 05.03 s** |
| Additional H.264 encoding | 0.95 s |

All four PNG dimensions were checked. The finished MP4 decoded to 144 distinct frames at 24 fps, 6.000 seconds, H.264 yuv420p. The four stills and decoded hook frames 1, 45, 91 and 144 were visually checked.

## Three gaps before the 46-second reel

1. **Complete the camera journey.** Connect the hook to the flashback, follow the leaf along the open drain and through the inlet, then return to the same mouth for the closing shot.
2. **Animate the storage cycle.** The pond uses three authored water states. Join them into one rise and drawdown, keeping the floating leaf, inlet turbulence and residual outlet jet in sync with the gauge.
3. **Finish the BM edit and sound.** Record the narration, time the drop and runoff sounds, and set Montserrat Bold captions against the voice. Add the dated issue line and “Ilustrasi 3D” opening label, then check readability with the Reel interface visible on a phone.

## v2 changes

The shared concrete shader’s high-water mark caused the dark diagonal across beat 4. The mark now sits on the inlet wall beside the gauge. Water-green `#32B8A5` follows the active route from the downpipe through the pond to the outlet jet.

The [CPU previews](preview_v2/) contain four 270 × 480 stills at two samples and the six-second 135 × 240 hook at one sample. Append `-- --preview` to reproduce them. On the chief’s Mac, check the `Cycles devices` line for both METAL and CPU. Run the full render with FFmpeg on PATH.

```sh
cd '/Users/irfan/Documents/Facebook & Youtube Monetisation/irfan'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P page4/di-belakang-tabir/pilot_ed01/build_ed01.py
```

## Quality pass v3

[Six-second hook](out_v3/preview/hook_6s.mp4) · [Gutter seam](out_v3/preview/beat1_hook.png) · [Inflow](out_v3/preview/beat2_inflow.png) · [High water](out_v3/preview/beat3_level.png) · [Outflow](out_v3/preview/beat4_outflow.png)

The hook opens on a bead pinned to a soldered zinc lap. A 47 mm camera follows its release down the pipe to the open drain. The bead accelerates under gravity while runoff continues from the shoe. Two disturbances travel across the drain surface and the floating leaf drifts through the wake.

The 1.50 m inlet and 330 mm outlet share the −1.08 m invert. The inlet water and reservoir share one closed mesh across the sill. The cut exposes bed sediment, sawn aggregate, reinforcing steel and compacted roadbase. A bolted flange, open bore, weld, enamel depth gauge and stamped outlet plate give the mechanism scale.

The zinc combines spangle, uneven roughness and a partial handling print. Water uses IOR 1.333 and depth absorption. Glazing uses IOR 1.51. The leaves have subsurface shading. A cloudy HDRI, soft key, fill and rim light the scene with AgX Base Contrast. The cameras use 42–48 mm lenses, subject-focused depth of field and an eased hook path with a 0.45-frame shutter.

**Preview verification.** Blender 5.3.0 used CPU for the four 360 × 640 stills at 18 samples and the 216 × 384 hook at six samples. The H.264 decoded to 144 distinct frames at 24 fps, exactly 6.000 seconds. The camera had an unobstructed view of the bead on frames 1–68. All four stills and seven decoded hook frames were visually checked. The original builder, stills, MP4 and v2 previews matched their starting SHA-256 hashes.

**Full render on the chief’s Mac.** With FFmpeg on PATH, this writes four 1080 × 1920 PNGs and the 1080 × 1920 hook to `out_v3/`. Cycles uses adaptive sampling, 192 samples for stills, 64 for motion and OpenImageDenoise. The device helper enables Metal and CPU together when available and falls back to CPU.

```sh
cd '/Users/irfan/Documents/Facebook & Youtube Monetisation/irfan'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P page4/di-belakang-tabir/pilot_ed01/build_ed01_v3.py
```

**Remaining gap to Mildly Elsewhere quality.** The jet, foam and ripples are authored effects. A fluid simulation would resolve finer breakup and air entrainment. The pond rise and drawdown still use three staged levels, and the distant planting uses simplified leaves. Fine specular detail and denoising stability at delivery resolution still need review on the chief’s render.

## Quality v5 · build_ed01_v5.py (30 Nov 2026, 20:45–22:20 MYT, Opus 5.5)

The v5 master builder keeps v4's story, 84 s timing, 2,016 frames, audio cues, captions and CLI. It writes `out_v5/{preview,full}/frames/f_NNNN.png`. [Contact sheet](out_v5/stills/DBT_v5_contact.jpg) · [Camera match](out_v5/stills/camera_match.jpg)

The contact sheet and the camera-match sheet predate the final engine budget. In them, 0.72 s and 2.2 s are Cycles and every other still is EEVEE at 64 spp. The builder now ships EEVEE at 16 spp everywhere except the 0–1.45 s macro (Cycles, 48 spp).

```sh
python3 -B page4/di-belakang-tabir/pilot_ed01/build_ed01_v5.py            # master, resumable; --preview, --cpu, --head-check, --until N
.venv/bin/python -B page4/assemble_v4.py DBT --v5                        # assemble from out_v5 (new opt-in flag; v4 default unchanged)
```

Before the first Dell run, fetch the library assets, which are gitignored:

```sh
python pipeline/quality/fetch_library.py --only <id>
```

Run it once for each of these ids:
- Textures: `painted_plaster_wall`, `metal_plate`, `weathered_pvc_tank`, `asphalt_02`, `sparse_grass`, `red_laterite_soil_stones`, `brown_mud_02`, `rocks_ground_02`, `dirt_floor`, `dirty_concrete`
- HDRI: `overcast_soil`
- Models: `plastic_monobloc_chair_01`, `exterior_aircon_unit`, `potted_plant_02`, `wooden_bucket_01`, `boulder_01`

`assetlib` and `arrive` have not been tested on Windows.

### What changed from v4

**One source of truth for the water.** `hydro()` integrates the pond once per frame. The storage equation is A·dh/dt = s·(q_in − q_out − q_over), with A = 12.05 m².
- **Laws:**
  - Low outlet: an orifice above its invert (0.05 m), with q = 0.10·√(h − 0.05).
  - Raised intake in the hypothesis: invert at 0.79 m.
  - Overflow: a weir above the notch at 1.62 m.
  - The leaf blockage and the hypothesis shutter set the outlet gate to 0. The screen with caught leaves sets it to 0.7.
- **Inflow:** q_in is the single source. It is solved from the narration's level targets, clamped ≥ 0 and smoothed. The level is then forward-integrated from it.
- **Scenarios:** the level resets only on the hard cuts that change scenario (hook, flashback, model test, return). In the hook and the reveal, inflow is zero and the pond simply recedes.
- **Time-lapse s per scenario:** 1.0, 1.0, 8.0, 43.7, 72.2, 22.8, 1.0, 8.4 and 4.3. s is just large enough that the outlet can deliver every drawdown and the inlet never exceeds 0.45 m³/s.
- **Derived series:** rain intensity (inflow 0.8 s ahead), roof/downpipe runoff (a linear reservoir of rain; the hook starts with the gutter draining), wet-witness height (storm peak), tailwater depth (outflow^0.6), overflow-front progress and the shutter/rack progress.
- **One controller:** all of these are baked on `Hydro • single source`. Pool level, witness line, damp wall, outlet jet (scale ∝ √q_out about its mouth), catchlights, inlet spout, downpipe runoff, tailwater, overflow sheet (Q_Clip), raised intake, shutter, screen and rain are drivers on that controller. None of them has separate keys.
- **Consequences:** the jet runs only while the level is above the invert and the gate is open. In the hook, rain is 0 and the downpipe tapers to a trickle. The spill front leaves the weir at 53.04 s. The witness line remembers the 1.18 m storm peak in both the hook and the reveal.
- **Twin-replay bench:** this separate model at 14–27 s keeps v4's keyed water. Its gauge water now uses the clear channel material, so the staff reads through it.

**Nothing pops in.**
- Visibility changes only on the 23 hard cuts. Boundaries within 0.26 s of a cut are snapped onto it, for example the riprap at 57.95, the overflow at 66.9 and the leaves at 49.
- Arrivals:
  - The raised intake pushes out of the wall while the shutter drops (Q_Clip).
  - The screen bars lower along their own axis.
  - The model's peak marks are drawn across the staff.
  - The flow in the screen slots runs in by bevel.
  - Air flecks grow and shrink over 9 frames.
  - The bench rain pulse falls at 7.5 m/s from above the frame and sinks into the race.
  - The house-row rain stops on the roof or ground under each streak.
- check_pops over frames 1–2016 **PASS** (1,305 meshes). For comparison, v4 gave 329 flags on 14 object groups.
- Tags:
  - `q_fx` on 18 catchlights and 11 shoe-impact spray droplets. Both loop-wrap at zero scale inside the pipe or at the water surface.
  - `q_pop_ok` on `Air caught on the impact crown`. This flat foam rides the impact ripples, and the flag came from bbox height, not from a pop.

**Camera.**
- Every shot is baked per frame (LINEAR) with an eased arc, rise and push that never comes to rest (end speed 0.6× the mean).
- Matched before/after pairs get identical moves: the two gauge shots and the scour/riprap match cut.
- The three pipe-mouth shots share the opening framing but not the start azimuth (34°, 32° and 30°). The arc is centred on the shot and its length differs (6°, 10°, 14°). To be fixed after the hold, with the clearance check rerun.
- Lens and pitch follow the Mildly Elsewhere frames in the table below. The cut-away wides keep v4's pitch: at the reference's ~8° the diagonal cut hides the section.
- Camera clearance across all frames (every 6th, plus both sides of every cut) is clean, except the intended bead macro at 0–1.45 s. That shot sits 0.13–0.18 m from the gutter, the same as v4, with no inside-mesh hits.

**Look.**
- apply_pbr on 270 slots / 15 materials.
- A/B gaps fixed:
  - Pantile grime: wear 0.2 and 4× finer noise.
  - Parent rock: scale 0.35.
  - Wet band: a darker, glossier, taller witness line plus a translucent damp wall from the surface up to the witness. It reads clearly at 72.5 s.
- Overcast HDRI at 0.35, keeping v4's partly-cloudy sky for camera rays. AgX High Contrast, cool fill ×0.25, five 1k props. The aircon moves to x = 0.55, clear of Window sill.002 (x ≤ −0.55) by bbox.

**Hybrid engine.**
- EEVEE is the default. Cycles renders only the bead macro, `Titis terakhir`: 35 frames, 1.7%, 48 spp adaptive with OIDN.
- The worker splits each batch by engine. Proven on the Mac: frames 70–76 rendered as Cycles 70, then EEVEE 73 and 76.
- The device order is OptiX, then CUDA, then Metal + CPU, then CPU. The v4 helper knew only Metal.
- The engine split was proven under the earlier map, frames 70–76.
- Grade match:
  - Measured on 4 frames in both engines, EEVEE read ≤ 3.4% darker on the wides.
  - EEVEE exposure is +0.44 EV and Cycles +0.40 EV.
  - Stills p5: 0.11–0.21.
- Texture cap: Cycles 2048 and EEVEE GL 2048.

**v4 bug found.** The launcher runs Blender with `--disable-autoexec`, which disables every Python-expression driver. In v4 the falling hook bead (`**`), the rain and the catchlights (`%`) were therefore frozen. v5 bakes the bead driver, and all of its own drivers are simple expressions (`fmod`, `pow`): 0 non-simple left.

### Camera match (beat → reference → our camera)

| Beat (s) | Shot | ME reference (reel · s) | Ref estimate: height · distance · lens · pitch | Ours: lens · pitch · distance · height above subject |
|---|---|---|---|---|
| 0–1.45 | Titis terakhir | #09 racing wheel · 15.2 (macro) | ~0.3 m · ~0.3 m · ~85 mm · −20° | 60 mm · −11° (up at the bead) · 0.18 m · −0.04 m |
| 1.45–3, 67–69.6, 74.3–78 | Mulut paip | #13 basement · 22.5 (wall base, low 3/4) | ~0.5 m · ~2 m · ~35 mm · −10° | 35 mm · 10° · 1.67 m · 0.29 m |
| 3–6.8 | Undur ke bumbung | #02 roof · 17.5 (over the gutter) | ~5 m · ~6 m · ~24–28 mm · −35° | 28 mm · 30° · 4.4 m · 2.2 m |
| 6.8–10.6 | Ikut daun | #02 roof · 17.5 | as above | 30 mm · 48° · 1.05 m · 0.78 m |
| 10.6–14 | Deret rumah | #02 street · 20.0 | ~4 m · ~10 m · ~28 mm · −25° | 28 mm · 24° · 9.1 m · 3.7 m |
| 14–17.5, 20.3–21.6 | Lebar longkang / Hujan yang sama | #02 sand dam · 50.0 (3/4 high on a water model) | ~2 m · ~3 m · ~35 mm · −40° | 35 mm · 40° · 5.3 m · 3.4 m |
| 17.5–20.3, 24.6–27 | Tolok hilir | #13 wall · 45.0 (eye-level detail) | ~1 m · ~1.5 m · ~35–40 mm · −10° | 40 mm · 20° · 2.9 m · 1.0 m |
| 21.6–24.6 | Masuk deras | #01 grain pit · 10.0 (front section) | ~2 m · ~5 m · ~40 mm · −15° | 38 mm · 16° · 3.2 m · 0.87 m |
| 27–29.7, 48–53.2, 78–84 | Ruang simpanan / Tinggi air / Dari longkang | #13 cutaway · 12.5 (straight-on section) | ~3 m · ~15 m · ~45–50 mm · −10° | 46 mm · 15–20° (v4 pitch kept) · 9.5–19 m · 2.6–6.6 m |
| 29.7–34.4 | Mulut tinggi | #13 wall · 45.0 | ~1 m · ~1.5 m · ~35–40 mm · −10° | 38 mm · 14° · 2.9 m · 0.70 m |
| 34.4–48 | Kembali / Bukaan / Celah | #13 sump · 37.5 (section close) | ~1 m · ~2.5 m · ~40 mm · −15° | 40 mm · 16° · 1.5–2.5 m · 0.4–0.7 m |
| 53.2–58 | Limpah atas | #13 trench · 20.0 (high 3/4 into a trench) | ~2 m · ~2.5 m · ~28–35 mm · −35° | 40 mm · 32° · 3.0 m · 1.6 m |
| 58–67 | Kaki saluran | #02 sand dam · 50.0 | ~2 m · ~3 m · ~35 mm · −40° | 35 mm · 42° · 2.1 m · 1.4 m |
| 69.6–74.3 | Jalur basah | #13 basement · 22.5 | ~0.5 m · ~2 m · ~35 mm · −10° | 35 mm · 10° · 2.5 m · 0.43 m |

Reference parameters are eye estimates from scale cues (doors, people, pipe diameters). The creator's camera files are unknown.

### Verification on the Mac, and what is still open

**Done:**
- 16 stills at 1080×1920: the 12 Dell preflight timestamps plus 4 moving-shot mids.
- Contact sheet and camera-match sheet, both viewed.
- check_pops PASS and camera clearance clean (both described above).
- Launcher `--prepare` and `--until`, and the assemble digest path: v5 `sources.sha256` matches `reel_v4_render.source_digest(build_ed01_v5.py)`.

**Interrupted by the chief's 22:20 Mac hold:**
- The 540×960 full preview and its lookgate compare.
- The probe float/interpenetration pass on the v5-touched parts. The aircon fix is checked by bbox only.
- A timed master batch and a Cycles peak-memory reading.

Rerun them after the hold:

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b out_v5/preview/timeline.blend --disable-autoexec -P verify_ed01_v5.py -- preview   # then ffmpeg + pipeline/quality/lookgate.py compare
$B -b out_v5/preview/timeline.blend --disable-autoexec -P verify_ed01_v5.py -- probe
```

**Render budget: estimate only.**
- Mac stills at 1080×1920 ran while 2–4 other Blender jobs held the GPU:
  - EEVEE at 64 spp with motion blur: 11–19 s each.
  - Cycles at 64 spp: 46–61 s each.
- The only animation-mode EEVEE data point is ~2.2 s/frame at 360×640, 8 spp (frames 73→76). The first EEVEE frame of each Blender start costs ~37 s for shader compile, and the launcher restarts Blender every ≤144 frames: about 15 starts, ~10 min in all.
- At EEVEE 16 spp (the v5 default), extrapolation gives roughly 3–5 s/frame on the Mac. At 1.5–2× slower, the Dell would take ~4.5–10 s/frame, so 1,981 EEVEE frames come to ~2.5–5.5 h.
- The 35 Cycles macro frames add ~25–35 min.
- **The ≤3 h target is therefore not proven.** If the timed batch misses it:
  - Drop EEVEE to 12 spp.
  - Set the EEVEE ray-tracing resolution to ½.
  - Turn motion blur off for the wides.
- VRAM estimate (Cycles, 2k cap): about 1.0 GB textures (15 scan materials × 4 maps) + 0.1 GB v4 maps + 0.06 GB HDRIs + ~0.2 GB BVH (711k tris) + ~0.3 GB film/denoise ≈ **1.7 GB**, under the 3 GB rule. Not yet measured.
- There is no EEVEE GPU-memory figure, and EEVEE now renders 98% of frames. Check it on the Dell with `nvidia-smi` during the first batch.

**After the hold, in this order:**
1. **Preview, then lookgate.** This decides whether the camera needs retuning. The arc/push rates are about half of the A/B's, which passed at 10% held.
2. **One master-settings batch of ~24 consecutive frames through 688–712, plus frame 1609.** It checks:
   - Arrival windows and reset cuts with motion blur on.
   - The live-modifier crash class that hit v4.
   - Whether the reset on the first frame after a cut smears.
   - The real s/frame.
3. **Probe on the v5-touched parts.** The aircon is checked by bbox only.
4. **Cover.** `assemble_v4` uses `f_0055` (now 35 mm at 10°, EEVEE). Check the composition under the heading.
5. **Rain and bead.** Zoom 4.9 s and 12.3 s to confirm the driver-moved rain and the falling bead actually render.

**Known gaps (inherited from v4 geometry):**
- The glassy inlet tongue at 23 s.
- A busy chute composition at 55.6 s.
- The diagonal cut means the wides never show the clean straight-on section of the #13 reference.
- The scour at 62.5 s reads as a dark disc in EEVEE.

### Chief review fixes (1 Dec 2026, 00:00–, Opus 5.5)

1. **Floating bench at 20.5 s.** The twin-replay plinth stood on nothing: no geometry lies under y < 0, in front of the diorama cut. It now sits on a cast pedestal (`Twin replay • pedestal`, from z −0.94 down to −1.60) on a paved test-floor pad (`q_ground`). Both are hidden with the rest of the bench outside 14–27 s, on the cuts. probe floating_objects: plinth, bed, pedestal and pad all PASS.
2. **Inflow at 23.1 s.** v4's spout started at z −0.23, near the culvert crown, so it fell out of the air as a glassy tongue. The inflow now follows the box culvert v3 built, with its invert top at −1.08 m:
   - **Channel:** running white water along the invert, 0.02–0.24 m deep with the hydro inflow.
   - **Nappe:** a gravity-true sheet pours off the culvert lip to the pond floor and is drowned once the pond rises above the lip.
   - **Water material:** a new white-water material whose foam streaks slide with the flow. The material's mapping is driven by simple-expression drivers on frame.
   - **Landing:** a foam boil follows the pond surface (`level`) and the inflow width.
   - **Wet stain:** a wet film on the lip face.
   - **Light:** a 55 W cool area light reads the stream on a phone.
   - The nappe, channel and foam scale with the hydro inflow `s_in`, so the controller is still the single source.
3. **Drivers.** The `drivers` mode runs under `--disable-autoexec`, like the launcher. It counts 220 drivers, of which 0 are non-simple. Sampled values move as they should:
   - The bead falls from 2.44 to −0.30.
   - The rain is parked while rain = 0, then falls.
   - The catchlights travel.
   - The jet, pond and inflow scales follow the hydro curve.
   - The one Python driver (the bead) is baked to keys at build time.
4. **Props and mounted parts.** The A/B aircon clipped a sill. Its first v5 spot clipped a door. It is now a 1 m unit under the window sill. The staff marks and the raised intake are tagged as carried by their staff or wall.

**Checks on the final timeline (1 Dec, 00:40–01:50, running niced while three WJH renders held the GPU):**
- **check_pops 1–2016: PASS.**
- **Camera clearance: clean**, except the intended bead macro.
- **probe on v5-touched parts** (23 shot-mid frames plus the preflight frames):
  - Floating: **none**. The bench, pedestal, pad, props, culvert flow and marks are all grounded.
  - Interpenetration: 391 pairs. Of these, 115 are water meshes meeting their banks. The 276 solid pairs are v4 by-design contacts: interlocking riprap, the welded rack, the bench parts seated in the bed, and the intake through the wall.
- **probe.run_all**, whole scene, the 23 shot-mid frames (1,635 s):

  | | Camera issue frames | Floating | Pairs |
  |---|---|---|---|
  | v5 | 18 (the macro) | 380 | 1,435 |
  | v4 baseline, its own cameras | 18 | 339 | 1,157 |

  The delta (+64 floating, +288 pairs) is all v4 house-façade detail: curtain folds, grilles, louvres, sills. These parts now fall in frame under the wider 28 mm lenses. None of them involves a v5 object, and 23 v4 floats and 10 pairs left the frame.
