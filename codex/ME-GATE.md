# Build a reel to the Mildly Elsewhere standard

Follow **G0 → G1 → G2 → G3 → G4 → QC** on every Page. Codex builds the reel and fixes its findings. The chief decides at G2, G3 and final QC. Get Irfan's sign-off on a finished pilot before booking it.

| Gate | Do the work | Keep the evidence |
|---|---|---|
| G0 · Choose references | Pick an original story and match each beat to a Mildly Elsewhere (ME) frame and motion window. Verify the core claim. | Reference pack with timestamps, source notes and the evidence the opening and closing pictures must show. |
| G1 · Plan the shots | Finish the script, settings, whole-story panels and shot list. Check the facts, physical direction, hook and payoff before production voice or renders. Time the list to the recorded words. Mark any estimates until the take is ready. | Script score, beat clocks, camera marks, process stages, asset IDs and engine ranges. |
| **G2 · STOP** | Render real 540 × 960 EEVEE stills from the episode scene, at least one per beat. Pair each with its G0 reference at equal phone size. Include 4 fps process proofs so the chief can judge contact and timing. | Run `tools/vision_qc.py` on the sheet. Save the findings and ticked checklist with the sheet. Use the Mac review sequence below. Wait for the verdict. Carry any named fixes into the next build. |
| G3 · Test motion | Conform every shot to the recorded voice. Make a full, voiced 540 × 960 EEVEE animatic at about 16 samples. Run gates 3a and 3b. Compare each 4 fps process strip with its chief-reviewed proof for 3c. | Saved scene, voice timings, gate plan, gate results and strips. Clear motion faults and obtain the Mac review and chief decision before G4. |
| G4 · Render | Render the approved world and timing at 1080 × 1920. Bake simulations, pack assets, use one queue per machine and resume from valid frames. | Frame counts, device, settings, EEVEE/Cycles ranges and any approved fixes. |
| **QC · Final STOP** | Assemble voice, ambience, SFX, captions, plates and covers. Inspect the encoded master and Facebook copy. | Run vision QC on the final sheet. Save exports, winning cover, measurements and ticked checklist locally. Use the Mac review sequence below. Record the verdict and pilot approval. |

## Mac review at G2, G3 and final

Laptop owners transfer their sheets and matching brief privately to the Mac. Mac Codex runs these commands in order with the repo virtual environment. Set `vision_report` to the Markdown report written by the first command. Repeat `--sheet` for additional sheets. Use a gate-specific brief path to retain each draft.

```sh
.venv/bin/python tools/vision_qc.py --sheet "$sheet" --script "$brief" --page "$page"
.venv/bin/python tools/chief_review.py --gate "$gate" --sheet "$sheet" --brief "$brief" --page "$page" --vision-report "$vision_report"
```

Resolve vision blockers and rerun the affected checks before handoff. Send the chief only the CHIEF-DRAFT verdict line and sheet path. The chief reads the adjacent brief's CHIEF-DRAFT, opens the sheet for a pilot or a CONDITIONAL/REVISE verdict, and records the decision. Keep motion, audio and export measurements in the gate evidence. If either API check fails, log the block and preserve the gate for chief review.

## G0 · Pick a quality benchmark for each beat

- Choose any topic that fits the Page. Pick reference frames for the lighting, detail, materials, contact or movement the beat needs. A drain can borrow the camera move from a wheel or the surface detail from a building.
- Write one row per beat in `REF-PACK.md`. Give the ME reel and timestamp, the quality to match, the visible action in our shot and how to tell it worked at phone size. Use local reference frames for private comparison. Build original scenes and dialogue.
- For example, use #4 Stepwell at 28–40 s to stage a crowded obstruction and pull back to show its solution. Use #9 Race Wheel at 12–19 s to track into a small physical connection. Keep a landmark through the move.
- Measure the visible part of a process in seconds. Multiply by the project fps and round up. The Pool Pop reference showed water rising for 1.8 s, giving 54 visible intervals at 30 fps. Label estimated timings when a comparable action is unavailable.
- For WJH, write three candidate hooks and a sentence on why a US/UK viewer would care about each. Prefer the last 24–36 hours. Extend to 72 hours for a strong event or to a still-live, dated explainer under the Page rules. Select a consequential physical event with five distinct places or actions. Drop a routine delivery if most beats repeat the same arm and capsule.

## Set the factual boundary and write the story

1. Verify WJH's event, place, date and first-three-second claim against two independent reputable sources. Put the date and actor in sentence two. Use “usually” or “could” for an illustrative mechanism. Keep the account neutral and omit blame, casualty counts and graphic detail.
2. Verify the explanatory mechanism with at least one reputable source. For ED, check the mechanism and units against two sources. For DBT, verify and date the Malaysian news peg separately from the mechanism. Record what each source supports and recheck time-sensitive facts on posting day.
3. Dramatize the street, household, character and incidental dialogue as needed. Keep real-person quotes and claims about actual events strictly sourced. Mark reconstructed scenes “3D illustration” or “Ilustrasi 3D” from the first illustrated frame.
4. Put the contradiction on screen in the first three seconds. Start the voice on frame one with one declarative sentence describing that picture. Read it aloud in about 3.5 s. Test it muted with captions off. A flood hook needs water across the booth lanes and cars stopped in it.
5. Follow one object, load or flow through five or more distinct places or physical actions. For the border flood, follow rain on the hills → runoff along a paved street → river channel → flooded I-5 approach → closure → reopening. Give each move a physical connection. For DBT, fit those actions into 3–5 stops. Keep SME/KBD builds at one site.
6. Change a visible condition every 4–10 s with “But…” and “So…” or “Tapi…” and “Jadi…”. A pivot earns a new shot when it changes what happens next. For a flood like the WJH pilot, plan 8–10 beats across 60–80 s. Choose a comparison, failed fix, scale reveal or incident-and-replay when it best shows the cause.
7. Explain the mechanism once, after its symptom, with “You see,” or “Rupanya,” at 40–80% of runtime. Give each large number a familiar scale. Name the part when the viewer first needs it. Leave narrator questions, structure labels, “watch/look/tengok”, share lines and CTAs out of the voice.
8. End on a statement over the picture that resolves the hook. Choose the clearest payoff angle. A framing match matters for a measured retest, where the load, scale, marker and viewpoint must match. Returning to the opening angle is optional.
9. Score the script against `research/SCRIPT-RULES.md`. Reach 8/10 or higher and meet the hard rules. Keep the finished picture stream within 40–150 s. Let the story determine its length.

## G1 · Build the look from Pool Pop

Start from `pipeline/quality/me_kit.py` in Blender 5.3. Keep one camera and one episode clock. Run this example from a builder with the repository root as its working directory.

```python
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path.cwd() / "pipeline/quality"))
import me_kit as kit

scene = bpy.context.scene
stock = kit.Library()
kit.set_format(scene)
kit.use_eevee(scene)
kit.world_sky(scene, stock)
sun, fill = kit.sun_and_fill(scene)
camera = kit.camera_rig(scene)
kit.camera_mark(scene, camera, target=(0, 0, 1), width=4, lens=40, frame=1)
kit.page_plates(scene, "ED")  # Use the publishing Page's code.
```

### Sky, light and render

- Start an exterior with the 2K `kloofendal_48d_partly_cloudy_puresky` HDRI. Use saturation 1.65 and background strength 0.89 for light and reflections. For camera rays use the image brightness to mix deep blue, mid-blue and cloud white at 0.17, 0.40 and 0.69. Carry textured ground to a broken tree line or real skyline.
- For a storm, use `kit.world_sky(scene, stock, "approaching_storm")` or blend that HDRI with daylight through `weather/storm_sky`. Keep cloud layers visible. Show near and far rain, wind in vegetation, reflections and a changing waterline.
- Aim the sun along (0.55, 0.62, −0.62). Set strength 5, linear RGB (1, 0.93, 0.82), angle 2.8°. Start the near-subject bounce with a 320 W, 4 m disk, RGB (1, 0.92, 0.80). Place it at (−2.38, 1.72, 2.50) m relative to the set and aim it into the working face. Ground tyres, foundations, feet and debris with contact shadows.
- Set AgX, Medium High Contrast and daylight exposure 0 EV. Ease exposure during a dark insert. Pool Pop used −0.40 EV at the valve, then −0.78 and −0.68 EV across the pressure reveal. Its cool 2.15 m section fill used RGB (0.84, 0.92, 1) and 138, 95, 78 and 60 W across four shots. Check legibility on the actual ground and arrows.
- Use EEVEE for ordinary frames, ray tracing and fast GI on, 48 samples (working range 32–64), motion blur on, shutter 0.35, 30 fps. Use lighter settings for the animatic. Check reflections, soft shadows and flicker in motion.
- Reserve denoised, adaptive Cycles for hero water, glass or close material detail. Pool Pop's builder set 48 samples. Start a new hero animation near 64 and a hero still at 128–256 with OpenImageDenoise. A/B the same hero frame in EEVEE and Cycles before committing a range.
- List each Cycles interval as start-inclusive, stop-exclusive. Start and end on a declared cut or whip. Keep their combined length ≤10% of all frames. Pool Pop used picture offsets [1716, 1754) and [1930, 2043), or 151 of 2,237 frames (6.75%). Add one to both bounds for a Blender timeline starting at frame 1.
- Apply `kit.use_cycles(scene)` only while rendering a declared range and restore `kit.use_eevee(scene)` for the next EEVEE range. Record the returned backend. Use Metal with CPU fallback on Mac, OptiX then CUDA on the laptops. Keep each laptop GPU job within 3 GB working VRAM.

### Stock, surfaces and people

Use the topic tags in `pipeline/quality/ASSET-PLAN.md` to choose stock IDs from `pipeline/quality/library.json`. Choose `cal:urban-street` for asphalt and barriers, `cal:nature-water` for banks and trees, and `cal:sky-weather` for skies. Resolve the recorded file paths against the repository root on each machine.

```python
asphalt = stock.material("asphalt_pit_lane", metres=2.0)
grass = stock.material("leafy_grass", metres=1.15, tint=(0.095, 0.41, 0.023))
barrier_parts = stock.model("concrete_road_barrier")  # glTF hierarchy and materials
```

- Assign the material to applied-scale geometry. Use stock diffuse colour, roughness and relief. Pool Pop box-projects in metres with blend 0.18, optional overlay tint 0.82, bump strength 0.29 and bump distance 0.023 × map width. Read roughness, height and metallic maps as non-colour data. Pack external images for the render machine.
- Use downloaded Poly Haven stock first. Stage missing manifest assets with the project fetcher. Use approved CC0 stock for gaps and record the file and licence. Keep low-poly stock in the background or add the geometry a close-up needs.

| Surface | Build it so the difference survives the phone-size preview |
|---|---|
| Asphalt | Start `asphalt_pit_lane` at about 2 m per repeat. Break up the road with worn lines, curbs and aggregate. Extend the wet-darkened band to the actual waterline and show reflections in puddles. |
| Soil | Use `coast_sand_01` at 1.55 m. Grade dry grain from (0.16, 0.087, 0.038) to (0.65, 0.46, 0.265). Darken the wet horizon and multiply its roughness by 0.69. Give cut faces thickness, an irregular capillary edge and a visible base. |
| Grass and planting | Use the grass example above. Start shaded hedges at (0.065, 0.18, 0.041), 1.08 m, and `brown_mud_leaves_01` at 0.60 m under shrubs. Break the silhouette with blades, roots, banks and planted edges. |
| Concrete | Use `concrete_floor_01` at 1.15 m with (0.53, 0.54, 0.48). Use `grooved_concrete_driveway` at 1.22 m for pavers. Add thickness, bevels, joints and soil streaks on exposed edges. |
| Clear water | Start with Pool Pop's turquoise (0.026, 0.42, 0.50), roughness 0.13, transmission 0.55, metallic 0.21 and IOR 1.333. Give it a moving surface, highlights, visible depth and rings where drops hit. The skimmer close-up used alpha 0.43 to keep the grille readable. |
| Muddy flood water | Start silt at brown (0.115, 0.081, 0.040), roughness 0.15. Let shallow brown-teal edges pick up the sky. Move ripples, foam and floating debris with the flow. Show wet tyres or walls, splash at contact and a dark tide mark as water recedes. |
| Groundwater | Give the water itself a clear blue/teal tint. Try (0.025, 0.30, 0.36), roughness 0.11 and IOR 1.333. Keep the saturated soil earthy. Show seep beads, connected rivulets or a rising band beside a fixed marker. Check the colour under the final grade. |

- Dress an exterior wide at three distances. Start with one readable action, three to five distinct scale props and two textured depth layers behind or beside it. For a planted street, try three trees, two clusters of five to seven shrubs and a staggered tree line. Adapt the objects to the setting.
- Use Pool Pop's yard as a density reference. It has two houses, four slatted chairs, three palms, fourteen border shrubs and sixteen distant canopy forms, plus fencing and a ladder. On a flooded road use stranded cars, signs, cones, officers and puddles. Give hills textured slopes, dense varied shrubs and a few grounded houses. Frame out unused lawn, sky and asphalt.
- Retarget a skinless FBX from `assets/mixamo/anims/` to the dressed character. Pool Pop used Quaternius UBC Standard, Mixamo Idle for spine/shoulders/head and two-bone wrist IK on the hose. Choose a purposeful traffic-directing or working motion. Plant feet, pin hands to their prop and inspect first/contact/last poses for a T-pose or A-pose.

### Frame the action and time the camera

- Start at 35 mm for a wide, about 40 mm for travel and 45–50 mm for contact. Use a 36 mm vertical sensor, f/7.1, a moving focus target and 0.024–95 m clips for a Pool Pop-sized set. Extend the far clip when a larger set needs its horizon.
- Put the foreground evidence, the reacting object and a scale cue in the same phone frame. Follow the subject through space. Ease into a new camera mark roughly every 3–3.5 s, accelerate over uninformative distance and settle before impact. Keep still runs under 1.5 s and two textured depth layers in a held composition.
- For every G1 row record the VO cue, location, starting subject, travel path, destination, new evidence and transition. Carry the causal phrase across the move and land on its stressed word. For a hidden mechanism name the 3D section, x-ray or peel-away. Otherwise state what the exterior shows.
- Keep captions in screen space and clear of gauges, arrows, hands, faces and UI. Reserve separate bands for labels, Page name and illustration tag. Apply the exact Page name once in the compositor across every frame of both encodes. Use `watermark=False` when the shared assembly stamp supplies that name. Check the first and last decoded pictures.

## Animate a process and run the gates

**Fast motion (Irfan, 4 Dec 2026, all Pages):** machines and processes move FAST like Mildly Elsewhere, never slow. One mechanical cycle (a pump stroke, a rotation, a valve open/close, a lift) completes in about 0.5–1.5 s on screen; speed real machines up 2–4× when needed (it's an illustration). Each process stage lasts ≤1.5 s, with no slow drifts or long holds unless the VO is making that point. Keep it eased and smooth (no pops), and keep every stage readable in a 4 fps strip. Fast motion saves screen time and holds attention, matching our fast camera moves.

1. Pick the module in `pipeline/blender/anim_lib/REGISTRY.md`. Examples include `remove/dig`, `fill/gravel_pour`, `flow/liquid_level`, `flow/groundwater_seep`, `machine/pump`, `rigid/uplift`, `break/crack`, `fx/xray_fade`, `weather/storm_sky` and `weather/rain`.
2. Write what changes at 0/25/50/75/100%, its reference duration in frames, its contact point and debris type. Call the module's `build(scene, target, first, last, registry=timeline, ...)` in target-local coordinates, +Z up. Use one `CutRegistry` for the reel. Register the working material's normalized screen region for the motion check.
3. Drive the process from zero to one on eased Bézier curves. Change the material where the tool touches it on that frame. Stagger secondary motion, let debris fall and settle, and show recoil or follow-through. Show at least three readable stages at 4 fps. Bake physics before rendering.
4. Declare genuine cuts, whip intervals and fully occluded intervals in the registry. Confine visibility jumps and CONSTANT keys to those transitions. Write `gate-plan.json` in Blender frame numbers. Use inclusive process endpoints for the gates. A 54-interval change needs endpoints 54 frames apart.
5. When a process lacks a module, test the new module alone against the G0 motion window, run 3a/3b, obtain the 3c strip review and enter it in the registry before using it in the episode.

Run these commands from the repo root. Set `builder` to the builder script and `episode` to the directory containing the scene, plan and voiced animatic. Use the local venv Python on Windows. The example assumes picture zero is Blender frame 1.

```sh
.venv/bin/python pipeline/quality/anim_lint.py "$builder" --cuts "$episode/gate-plan.json"
.venv/bin/python pipeline/quality/anim_lint.py --blend "$episode/scene.blend" \
  --cuts "$episode/gate-plan.json" --report "$episode/gate-3a.json"
.venv/bin/python pipeline/quality/smoothness_qc.py "$episode/animatic.mp4" \
  --first-frame 1 --fps 30 --cuts "$episode/gate-plan.json" --report "$episode/gate-3b.json"
ffmpeg -v error -ss "$shot_start" -t "$shot_seconds" -i "$episode/animatic.mp4" \
  -vf "fps=4,scale=135:240,tile=8x1" "$episode/S04-strip-%02d.jpg"
```

Use each process shot's start and duration in seconds for the strip and name it for that shot. For 3a, resolve every flagged or unresolved key on the saved scene. For 3b, run at default thresholds on the decoded motion and fix every POP or DEAD finding. For 3c, pair each process proof with its ME window for the chief at G2. Compare the G3 strip for timing, contact, debris and readable progress. Reopen the affected proof if the action or timing changed before G4.

## Apply the Page settings

Use MYT for the slots below. Count US posts by Eastern date and confirm the scheduler's time zone against the dated assignment.

| Page and exact watermark | Language and voice | Burned captions | Machine | Slots and status |
|---|---|---|---|---|
| WJH · What Just Happened | English for US/UK. Rotate Orus for politics, Fenrir for disasters and Sadaltager for science/weather/economy. Avoid consecutive voice repeats. | 2–4 words, top-centre at 22–31%, current word red | Mac | Phase A pilot cadence 21:00 and 08:00 next day. Use the dated pilot brief. |
| ED · Everyday Decoded | US English and units. Use Sadaltager, the Spark and full technical names on first use. | Short phrases top-centre (~25%, as Pool Pop), current word amber | Asus ROG | Next free assigned slot ≥2.5 h apart. Standing slots 01:00, 06:00, 09:00. Ramp slots 20:30 and 11:30 when assigned. |
| DBT · Di Belakang Tabir | Natural Malaysian BM. Use the approved BM v2 pilot narration, Dell REST TTS. Begin with an everyday object and reveal the surprise late. | Verbatim white, lower-middle | Dell | 09:00–13:00 and 18:30–21:00. One per window after approval. Use the next window if outside both. |
| KBD · Kita Buat Dia | BM, second-person “kau”. Use the approved BM pilot voice and a stock human presenter (no Bar, Irfan 4 Dec 2026). | Verbatim white, lower-middle | Dell | Paused. Standing windows 09:00–13:00 and 18:30–21:00. |
| SME · Self-Made Engineer | US English and units, second-person “you”. Use Fenrir, Bolts and Torque. | Verbatim white, lower-middle | Dell G15 | Paused. Standing ramp slots 20:30, 01:00 and 08:00. |

Take the exact BM voice ID from the Page's approved pilot recording settings. For a resumed SME/KBD build, keep one site, five problems, six attempts, one visible failed fix and the same-load retest in 80–85 s. For DBT's rain comparison, show both outcomes under the same rain. Keep the pilot's approved flow.

## Make the cover

Write **three** short candidate hooks. Point to the frame or spoken line that proves each payoff. Pick the strongest visible consequence. Make it instantly clear what the reel is about: name a thing people already know when there is one (Irfan picked "Jambatan Pulau Pinang / 117 KABEL DITUKAR" over the vaguer "KABEL DIPOTONG, KERETA LALU"). For a shell shown cracked and unusable, “ONE POOL RUINED” tells the viewer what was lost. “ROSE” only describes the motion.

Use `tools/render_hero_frame.py` and `tools/make_thumbnail.py` to make two image variants from the reel's own dramatic frame. Keep the hook to 4–8 words, usually a 2–5 word setup and a 1–3 word payoff. Aim for a hero 40–60% of frame width. Keep important content in the central 1080 × 1350 of the 1080 × 1920 cover. Choose at phone size.

Rotate **A → B → C** separately for each Page in actual posting order. Use the Page preset for A, suffix `_b` for the poster and `_c` for the Page's third layout. Reserve the circle and arrow for WJH C. Use the approved BM branding. Save `<keyword> thumb.jpg` and log all three wordings, the chosen frame, layout and reason.

## Tick these checks before each STOP

Copy this common list into **both** reports. Tick each item against a named sheet row, frame or timestamp. Mark a genuinely inapplicable item with the reason. Fix failures before sending the sheet.

- [ ] The hook shows a consequential event or contradiction on mute. The flood reaches the booths and stops traffic when that is the claim. The source note supports what, where and when or the stated mechanism.
- [ ] One physical path connects distinct beats. Each beat adds evidence. Remove list-like city hops, repeated arm-and-capsule views and spoken questions. Time the single explanation and show the closing answer.
- [ ] Every comparison uses real 3D episode frames. The ground extends to a horizon. Replace grey voids and flat grey skies with textured terrain and a sky with cloud depth.
- [ ] Wide shots have scale, life and grounded geometry. Replace bare sets, brown-blob hills, stick trees and floating buildings with layered planting, textured slopes, supported houses, people and appropriate props.
- [ ] Water moves, reflects and changes what it touches. Flood water carries silt, foam or debris. Groundwater is visibly blue/teal beside the soil. Replace grey plastic water and grey groundwater.
- [ ] People perform the action in clothing and a retargeted pose. Check feet, grip, gauge and contact on the first/action/result frames. Fix hovering parts and bind-pose T/A silhouettes.
- [ ] The on-screen number and marker agree. Keep labels, captions, hands and UI clear of one another. Confirm the exact Page watermark and the language of the illustration tag.
- [ ] Three candidate cover hooks name a true payoff. Replace a weak neutral word with the consequence the reel actually shows. Record the Page's layout turn.

**At G2**, also tick these items.

- [ ] Each beat has a labelled 540 × 960 EEVEE still beside a timestamped ME reference. The pairs show scale, materials, weather, shadows, contact and the framing the builder will render.
- [ ] The hook reads at phone size without captions. The ending resolves it. The shot plan identifies the matched load, measuring mark and camera scale wherever a retest provides proof.
- [ ] The report names the sheet, scene/builder, voice timing status, outstanding fixes and vision-QC result. Include the exact Blender stills and TTS commands if the chief must run them. Record the chief's G2 decision.

**At final QC**, repeat the common list against the encodes, then tick these items.

- [ ] Clear the G2 conditions and gates 3a/3b/3c. Run `pipeline/qc_duration.py`, `pipeline/qc_v2.py`, `pipeline/qc_full.py` and `page2/tools/qc_oneshot.py` for a one-shot plan. Save the reports.
- [ ] Use ffprobe on each **video stream**. Record resolution, fps, frame count, duration and FB byte size. Confirm portrait 1080 × 1920, 40–150 s, complete hook and payoff, and an HEVC Facebook copy under 10 MB.
- [ ] View every full-video sheet at one frame per two seconds and listen through the entire encoded reel. Check fast transitions, water, thin details, last line, first/last watermark and illustration plates. Fix black, frozen, broken or flickering frames.
- [ ] Align verbatim captions and contact SFX to the recorded action. Duck continuous ambience under the voice. Check spelling and numbers, aim for 0.3–0.4 s speech joins and fix pauses over 1.2 s. Log minor artifacts, harmless transcription findings and 0.75–1.2 s pauses.
- [ ] Check the winning cover at phone size, the post text, sources and label setting. Keep the final sheet, QC results, master, FB copy and winning cover with the episode. Record the chief's decision and Irfan's pilot sign-off before booking.
- [ ] **No WhatsApp (Irfan, 4 Dec 2026, all Pages):** send nothing to WhatsApp — no review copies, no booked copies, no messages. `tools/wa_send_reel.py` is retired. The chief asks Irfan for approval in the Claude chat (cover + key frames); after approval, book and record IDs in the logs. Laptops still send the FB copy + cover + receipt privately (Drive) to the Mac for chief review.

Log each gate timestamp (MYT) to codex/PRODUCTION-TIME.md as it happens; laptops include them in their G-reports and the Mac copies them in.

## Book, confirm, comment and log

Pick the time with the **posting windows** in AGENTS.md (Release section): the earliest time ≥ now + 15 min inside an open window for that Page, one reel per window, ≥2.5 h apart.

1. Prepare `<keyword>.post.md` with `## Facebook caption`, hashtags, `## Engagement comment` and sources. Use eight WJH hashtags. For BM use the Page hashtag plus one or two topic tags. Keep the engagement question in the Page comment.
2. Before each booking or retry, use the publishing machine's Page-scoped client. Check `tools.fb_schedule_reel.call("GET", "me", fields="id,name")` and configured `PAGE`. Match the identity to AGENTS.md. Paginate both `/<page-id>/scheduled_posts` and `/<page-id>/video_reels`. Reconcile caption, slot and IDs with the posting/build logs, CODEX-LOG and local receipts. Hold an occupied or uncertain slot. Retain the original ID for an existing match.
3. Book the clear slot as Public with the winning cover. Run `python3 tools/fb_schedule_reel.py "$fb_copy" "$post" "$when" --thumb "$cover"` on the proper Page identity. Use the dedicated BM client on Dell. Use the illustration label in the picture. Opt in to the platform AI flag only for photorealistic real people or real-event footage.
4. Read back the scheduled time and zone, cover, Page identity and video/post IDs from Facebook. Repair a cover warning on the same ID with `tools/fb_set_thumbnail.py`. Verify the Public permalink after release. Log booking and publication separately.
5. After approval **and** verified booking, record the IDs, time and cover in CODEX-LOG and the Page log. No WhatsApp (Irfan, 4 Dec 2026).
6. On Mac, run `tools/auto_comment.py` at 21:30, 02:30 and 09:30 MYT for eligible WJH/SME/ED reels aged 10–240 min. Check for the existing Page comment first. For an approved live BM pilot, post the prepared BM question once as its Page. Verify and log the comment ID.
7. Record owner, machine, Page, episode, dated slot, verdicts, IDs, sends, skips and blocks in `CODEX-LOG.md` in MYT and the relevant Page log. Update accessible dashboard rows in English from the verified status.
