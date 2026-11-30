# Study: "How I Made a 3.7 Million View 3D Short Using Claude Code (Full Workflow)"

YouTube `uSpchZ4w5RI` · channel "Morrow Labs" · uploaded 19 Nov 2026 · 7:01 · 1920×1080, 30 fps. At download on 30 Nov 2026 it had 977 views and the channel had 98 subscribers. Studied 30 Nov 2026 for discussion only. Nothing was implemented, rendered or changed in the pipeline.

**Method.** We downloaded the video, the English auto-captions and the description with yt-dlp 2026.11.23, run through `uvx`. The project venv's yt-dlp 2025.10.14 failed with "The page needs to be reloaded". We deduplicated the captions into a timestamped transcript and read all of it. We extracted 210 frames at one every 2 s and 29 scene-change frames (`gt(scene,0.3)`), built 16 contact sheets and viewed every one. We pulled about 40 full-resolution frames wherever text was readable and transcribed them below. A few short code fragments, such as the `lrkit.py` filename and `ramp=1.5`, were read from 400 px tiles and may be slightly off. The scratch files are in a session scratch folder that may be cleared, so every fact we need is recorded here.

---

## 1. The finding that changes the brief

**The video does not show a Blender MCP, the Blender UI, add-ons, the asset browser, node trees, render panels, HDRI pickers, compositor nodes or a Claude Code terminal.** Every "file" appears as a stylised card in the edited video, such as a code snippet or a checklist, beside a phone mockup of the result.

The method it describes is **one hand-off Python file (`lr_film.py`, 1,603 lines) that Claude writes and that builds and animates the whole film in Blender.** That is the same architecture as ours: an LLM writes a Python scene builder and Blender renders it headless. The difference is not in the tooling. It lies in a reference-matching discipline, a set of automated checks and how they dress the world. Those are covered below.

The video is also a sales funnel. From 5:44 it promotes a paid "How It's Built kit" inside a paid community ("Morrow Studio", on Skool), plus a free "starter skill" (`SKILL.md` with the build chain and 3 prompts, a Blender template, and `make_short.py`). The downloaded description says the skill is "in the description", but it contains **no link** to it. We did not sign up for anything.

---

## 2. What the creator shows, step by step

| Time | Step | What is on screen (transcribed) | What is said (paraphrased) |
|---|---|---|---|
| 0:00–0:31 | Hook | Side-by-side phones: "13M views · TikTok" (the viral original, labelled "THE VIRAL ORIGINAL") against "3.7M views · YouTube" ("MINE · CLAUDE CODE"). Cards read "BLENDER — never opened once" and "CLAUDE CODE — built every frame". A `script.json · the real file` card shows the first lines. Topic cards are labelled "THE WATER", "THE PEOPLE" and "THE RENDER", with a "$0.60" receipt. An "In this video" list reads: real files, the checks, why the first version looked cheap, the easier way. | The creator says he never opened Blender and that Claude Code built the script, yard, flowing water, people and render. |
| 0:31–1:04 | **Step 1: copy what's already winning** | A table "the original creator · 43 posts" (channel name blurred), with view bars. #1 "How a Hole in Your Yard Becomes a Swimming Pool" 13.0M. #2 "…Becomes a Toilet" 6.0M. #3 "How a Strip of Dirt Becomes a Road" 3.2M. #4 "…Becomes a Septic Tank" 2.8M. A footnote says the TikTok counts were rounded, as shown on 28 Oct. A title card strikes through "Becomes a Swimming Pool" and replaces it with "Becomes a Lazy River". Caption: "CHANGE ONE THING: THE OBJECT · 0 lazy rivers in his 43 posts · none in this format anywhere". | Claude scraped the creator's profile sorted by views. They kept his title template and changed only the object. |
| 1:04–1:37 | **Step 2: watch the winner frame by frame** | A contact-sheet card: "2 frames a second + the word under each". A stats block, "HIS POOL VIDEO, MEASURED": 66.6 s · 262 words · 4.09 words/s · 58% of the time the camera holds still · "camera moves (one every 2.9 s)". The figure counts up on screen, so a mid-animation frame shows 17; it settles at 23 on the summary card, and 66.6 s ÷ 23 = 2.9 s. Paired phones "HIS" and "MINE" are labelled "high up · looking down into the hole · the house right behind". "his camera, solved from 11 points in one frame": **15 m back from the cut, 4.24 m** up. Summary card "the bar: his numbers": length 66.6 s · 262 words at 4.09/s · camera still 58% · 23 moves · brightness 0.459 · saturation 0.41 · labels on screen: none. | That sheet of numbers became "the bar" for everything after it. |
| 1:37–2:08 | **Step 3: the script formula** | Chips: "a simple start → a problem → a fix", then BUT / SO / BUT / SO. Footnote: "his pattern, counted on his videos: 4–6 'But', 5–8 'So', the twist at 85–91%, 'Congratulations' at 97%". Card `script.json · 16 lines · the real file`, lines L01…L16, highlighted as they are spoken. "the twist: you are slowing the river down". Word counts animate up and settle at "263 words in mine" against "262 words in his". Intermediate values such as 189 and 234 are mid-count frames. | Second person, "If you dig a hole in a ring around your yard…", with a But/So chain and a late counter-intuitive twist. The scripted ending is "Congratulations, you have built a…". |
| 2:08–2:58 | **Step 4: the build** | "You don't need years of Blender." Card `lr_film.py · the camera`: `def cam_at(t): i = max(k for k, s in enumerate(SHOTS) if t …; t0, name, mv, eng, ln = SHOTS[i]; prev = P[SHOTS[i-1][1]] if i else P[name]; u = ease((t - t0) / mv) if mv > 0 else 1.0`. "1,603 lines of Python, written by Claude · it builds the whole film inside Blender". Labels on a full-frame shot: "scanned dirt on the cut", "a real sky", "the house right behind". Card `lrkit.py · the ring`: `def ring(s): s = s % LRING; for (L, fn), s0 in zip(SEGS, SEG_START): if s <= s0 + L + 1e-9: return fn(s - s…`. "one function → water, jets, tubes, leaves all follow the same curve". "water spreads from the lowest point". Card "real falling arcs": `G = 9.81; return V((p0[0] + v0[0]*dt, p0[1] + v0[1]*dt …`. Card "the current": `FLOW = R.Flow(FLOW_ON, v0=0.75, ramp=1.5, …` and "0.75 m/s = 1.7 mph, real lazy-river speed". Label: "NO WALKING · THEY SIT IN THEIR TUBES". | The river centreline is one parametric function that everything follows. Water fills from the lowest point, dirt flies on ballistic arcs and the current ramps to a real speed. People only sit, because walking is where 3D people look fake. |
| 2:58–3:37 | **Step 5: Claude checks its own work** | "77 rays around the lens: the camera never ends up inside a tree". Card `probe.log · the real result of the probe on this short`: ✔ camera clear on all **21 shots** · ✔ 0 floating parts · ✔ 0 surfaces fighting each other · ✘ legs 5 cm into soft tubes → accepted. "First output: a sheet of stills" (a grid of about 40 stills): "his frame \| mine, at the same word, checked before any motion". "FAST LOW-QUALITY PREVIEW" badge. "the gate: measured against his video": brightness 0.465 vs 0.459 · contrast 0.172 vs 0.184 · saturation 0.409 vs 0.41. | The checks run in order: probe → stills sheet → low-quality preview of the whole film → numeric gate against the reference. |
| 3:37–4:21 | **Why v1 looked cheap** | "Honestly? It looked cheap." A frame labelled "MY FIRST ENGINE" (a cartoony cube-water render) and a "Baffle" frame with flat textures. ✘ flat light · ✘ gravel like dice · ✘ water like a blue box. Fix cards: "1. Blender + real scanned materials", "2. his camera, exactly: same spot, same height", "3. nothing pops in" ("the cage sweeps around", "the concrete sprays on", "the water spreads"). "Every part arrives by a process." | The three fixes: move to Blender with scanned materials, copy his camera exactly, and let nothing pop in. "That one rule is the gap between slop and a video people actually finish." |
| 4:21–5:27 | The finished short | About 66 s, played inside a phone frame with a blurred backdrop. Badge "3,727,312 views · YouTube". | The full narration (not reproduced here). Its structure is dig ring → water soaks away → steel cage + sprayed concrete → standing water → pump, drain and jets → spill at bends → banked outer walls → algae and leaves → sand filter + skimmer → twist: riders are a brake → bridge, palms and tubes → "Congratulations". |
| 5:27–5:44 | Render + costs | Receipt "the render": 1,994 frames ~8 min · 232 close-ups ~24 min · "THAT RENTAL $0.60 · one rented graphics card". Badge "CLOSE-UP · SLOWER ENGINE". Receipt "the whole short": 4 GPU rentals $1.47 · the voice ~$0.05 · the music $0.16 · ≈ $1.68 paid APIs · "Claude Code plan not included". A view counter animates up to 3,727,312. | — |
| 5:44–6:37 | The paid kit | "The easier way: the How It's Built kit". ✔ the build chain ✔ parts arrive by a process ✔ the probe ✔ the pace check. "THE CLAUDE DESKTOP APP · CODE TAB", with "Set up this kit" typed. "the kit checks the script before a cent goes to the voice": ✔ pace 4.00 words/s (target 3.8–4.2) ✔ turns: 12 But/So, none more than 9 s apart ✔ hook: 15 words, said by 2.9 s (18 or fewer) ✔ arrivals: 19 parts arrive by a process. Card `probe.txt · the kit's real output`: "PROBE: no camera inside anything, nothing floating, every arri[val]… 1 note(s): 11.30s: only 40% of 'gutter' is in the picture when it ar[rives]". "RENDERS IN BLENDER, ON YOUR OWN COMPUTER". Kit example (a rain barrel with a first-flush diverter) carries the banner "EXAMPLE · learn from it, never post it". ✘ example: learn from it, never post it · ✘ style: build your own look first · ✔ twin check: 0% of seconds look like other videos. | The kit is opened in the Claude desktop app with no terminal. |
| 6:37–7:01 | Free skill + community | "Free: the starter skill": SKILL.md (the build chain + 3 prompts) · a Blender template · `make_short.py` → your first draft. "Morrow Studio · every kit we make": thumbnails for HOW IT'S BUILT, 3D CUTAWAY, 2D SURVIVAL and WHAT IF 3D. "skool.com/morrow · first link in the description". End card: "What should Claude build in a backyard next?" | — |

---

## 3. Tools, versions, add-ons, assets and prompts: what is verified

| Item | Status |
|---|---|
| Claude Code | **Claimed.** The kit is shown in the Claude desktop app "Code tab". No terminal session, model name or CLAUDE.md is shown. |
| Blender | **Claimed** ("Blender + real scanned materials"). No version, UI or add-ons are shown. |
| Blender MCP / live viewport loop | **Not shown and not mentioned.** The workflow is batch: one Python file. |
| Asset sources | **Not named.** "Scanned dirt on the cut" and "a real sky" are on-screen labels only. The look fits CC0 photoscanned textures and an HDRI, such as Poly Haven or ambientCG, but that is our inference. The seated humans, palms, olive tree, sun-loungers, bridge, house and garden gnome look like ready-made models. No source, licence or AI 3D generator is named. |
| Prompts / CLAUDE.md / skills | Only the outline of the free "starter skill" (SKILL.md + 3 prompts + template + `make_short.py`). Its contents were not accessible, because the description has no link. |
| Voice / music | Unnamed paid APIs: voice about $0.05, music $0.16. |
| GPU rental | Unnamed provider. Four rentals, $1.47 in total. |
| "First engine" | Unnamed. The v1 frames look like a real-time or toy renderer (box water, cartoon materials). |

## 4. Render, lighting, materials, camera, animation and post

- **Engine.** Not shown. *Our inference from the receipt:* 1,994 frames in about 8 min is about 0.24 s per frame, which fits EEVEE or a very low-sample path tracer. 232 close-ups in about 24 min is about 6 s per frame, in "a slower, more realistic engine", which fits Cycles. That suggests a **hybrid: a raster engine for most frames and Cycles only for close-ups.** 1,994 frames at 30 fps ≈ 66.5 s.
- **Lighting.** Not shown. "A real sky" means an HDRI or sky texture. The frames show soft sun with long, soft shadows and no visible rim or fill rig. Their main tuning knob was matching **mean brightness, contrast and saturation** to the reference (0.465/0.172/0.409 against 0.459/0.184/0.41).
- **Materials.** "Real scanned materials" replaced the hand-drawn ones. On screen: photoscanned soil on the section faces, a striped-mown grass texture, shotcrete with a noisy bump and stylised turquoise water. Water is simple: a flat, tinted transparent surface with arrow decals marking the flow direction. There is no fluid simulation.
- **Camera.** The camera is solved from the reference: "15 m back, 4.24 m up", from 11 points in one frame. The establishing view is high, looking down into the cut with the house behind. `cam_at(t)` eases between named shot positions over `mv` seconds. There are 21 shots. The reference holds still 58% of the time. No DOF or motion-blur settings are shown, and the close-ups have mild DOF.
- **Animation.** The rule is that **every part arrives by a process**: the steel cage sweeps around, the concrete sprays on, the water spreads from the lowest point and the dirt flies on g = 9.81 arcs. Everything shares one parametric centreline. People sit in tubes and never walk.
- **Post.** Not shown. There is no evidence of compositing, upscaling or frame interpolation. Captions are one word at a time, white with a dark outline, centred mid-frame. The reference has "labels on screen: none".

## 5. How they reach the quality: key levers ranked by impact (our judgement)

1. **Reference-locked framing.** The establishing camera is solved from a frame of the winning video, so composition, scale and "read" are inherited. This is the biggest single reason the Blender version looks like the original. It is also the most copy-prone lever (see section 6).
2. **"Nothing pops in."** Every element arrives through a visible physical process. This is the difference between motion that reads as "slop" and motion people watch to the end.
3. **Dressed world.** A finished house, trees, fence, garden furniture, people and props fill the frame, and the section faces use scanned PBR textures. Their individual shaders are not better than ours. The scene is simply fuller.
4. **Numeric gates before spending.** A script gate (pace, turns, hook length, twist position), a geometry probe (camera clearance, floating parts, z-fighting), a stills sheet against the reference, a cheap full preview and then a look gate against the reference.
5. **Avoiding hard animation.** No walking and no hands; riders only sit. Physical rules (fill from the lowest point, ballistic arcs, real current speed) make the motion feel plausible for little effort.
6. **Cheap render economics.** A fast engine for the bulk and the slow engine only for close-ups, on a rented big GPU (about $0.60 per pass).

## 6. Hype, gaps and honesty check

- **The view claims are unverifiable.** The short's channel is hidden, the 3.7M badge is an edited graphic and the counter animates up. The tutorial channel has 98 subscribers. The description itself says "Our results, not typical."
- **The "original creator" is not named.** It is a soil-cutaway "How a Hole in Your Yard Becomes a…" account on TikTok. It is the same genre as Mildly Elsewhere (second person, But/So chain, cross-section diorama). However, **we cannot confirm it is Mildly Elsewhere.** Our 13-reel study (`research/mildly-elsewhere-13/KAJIAN.md`) contains none of these titles.
- **The quality is good but not clearly at Mildly Elsewhere level.** The final short has a game-like look: saturated flat grass, simple tinted water, generic stock humans with stiff poses, a clean CG house and modest DOF. **Our best Cycles cutaway stills** (`pipeline/cutaway/examples/out/still_v2.jpg`, the DBT `out_v3/beat1_hook.png` close-up) match or beat their surface and lighting quality *shot for shot*. That comparison sets two showpiece stills against one wide animated frame. It is not a verdict on our shipped reels, several of which use the EEVEE scene libraries and which Irfan is not yet satisfied with. Their real advantage is consistency across a whole film: the fuller world, a framing and pacing clone, and the arrival animation.
- **The "MINE · BLENDER" frame at 3:56 is a near-copy of "HIS" frame.** It has the same house, gnome, hose, mound and pool shape. That is a clone, not an original world. It conflicts with our "original Blender worlds" rule and with reused-content risk on Facebook and YouTube. The method (measuring the reference) is useful. The cloning is not.
- **Not shown at all:** the 1,603-line file itself (only 4–5 lines per card), any prompt text, the CLAUDE.md, the Blender scene, render settings, how many iterations it took, how many hours of Claude time it used, and how the human figures and props were sourced or licensed. "I never opened Blender once" cannot be verified.
- **The kit's own example looks clearly weaker than the lazy river.** The rain-barrel example has a plain EEVEE-like look and sparse dressing. The kit alone evidently does not deliver the headline quality.

---

## 7. Gap analysis against our pipeline

What we read: `.claude/skills/reel-3d-quality/SKILL.md`, `pipeline/cutaway/README.md` (+ `cutlib.py` grep), `page3/blender/ed_kit.py` (skim), `research/mildly-elsewhere-13/ARAHAN-KAMERA.md`, `page4/di-belakang-tabir/pilot_ed01/build_ed01_v4.py` (skim), the QC tools (`pipeline/qc_v2.py`, `pipeline/qc_full.py`, `page2/tools/qc_oneshot.py`) and the `assets/` inventory.

**What we already have, which the video presents as secret sauce:**
- An LLM-written Python Blender builder per episode: the same architecture.
- Scanned CC0 materials. `cutlib.polyhaven()` box-projects Poly Haven maps, and `assets/cc0/polyhaven/textures` includes `excavated_soil_wall`, gravel, concrete and roofs. There are Poly Haven models (trees, shrubs, rocks, grass), Kenney furniture, car and survival kits, Quaternius UAL/UBC characters and animations, and `mercer_cc0_lib.blend`. At least 20 Python files, including tests, already reference them.
- A ray-cast framing check (`cutlib.check_framing`, which also exists in several builders), full-video contact sheets every 2 s (`qc_full.py`), and cut, static and "swap on a hold" pop detection (`qc_oneshot.py`, the SME one-shot only).
- A frame-by-frame study of 13 Mildly Elsewhere reels with timings (KAJIAN / ARAHAN-KAMERA).

**What they do that we don't, or don't do consistently:**

| # | Gap | Evidence in our repo |
|---|---|---|
| G1 | **No numeric reference gate.** We do not compute brightness, contrast or saturation, pace (words/s), camera-still %, move count or hook length against a chosen ME reference before rendering. Our checks are by eye at phone size. | `qc_full.py`/`qc_v2.py` cover duration, LUFS, WER, flicker and safe areas, but not look metrics against a reference. The KAJIAN measured duration, fps and LUFS, but not look metrics or camera-still %. |
| G2 | **No "arrives by a process" rule or check across all Pages.** Pop-in is only flagged for SME one-shot plans (`qc_oneshot` "SWAP ON A HOLD"). There is no rule that every new element enters through a physical process, and no list of arrivals to verify. | `ed_kit._key_visibility` keys `hide_render` with CONSTANT interpolation: a hard pop on/off. |
| G3 | **Thin world dressing.** Several builders are deliberately all-procedural ("No textures, no downloads", per the `ed_kit.py` docstring). We have **one** HDRI (`kloofendal_48d_partly_cloudy_2k`). There are few ready-made background props per frame. Their frames are fuller: house, fence, trees, furniture, people. | `assets/polyhaven/hdri` holds 1 file. Asset use varies by builder. |
| G4 | **No pre-render geometry probe across all shots.** There is no camera-clearance sphere of rays, no floating-part scan (objects with no support contact) and no z-fighting or interpenetration scan. Our `check_framing` checks framing and ground hits only. | `cutlib.check_framing` (ray-casts for framing/ground only; no BVH/overlap code in `cutlib.py`). |
| G5 | **No camera solve from a reference frame.** We describe moves in prose (ARAHAN-KAMERA) but never solve the reference camera's height, distance and FOV for the establishing shot. | — |
| G6 | **Render economics.** Our engine choice is per Page or per library, not per shot. The quality skill's standard is Cycles (SKILL.md item 6), and `cutlib.render_settings` forces `CYCLES`. The WJH scene libraries (`pipeline/blender/scene_lib.py`, `scene_lib_v2.py`) use `BLENDER_EEVEE`, and some ED QC passes used EEVEE. Everything runs on an M2 Pro and 4 GB RTX 3050 Ti laptops. They mix engines **inside one film** (fast engine for the bulk, Cycles for close-ups) on a rented large GPU. | `cutlib.py`, `scene_lib*.py`, commit `6b9f165`. |
| G7 | **A script gate expressed as numbers.** Their target is pace 3.8–4.2 words/s, turns no more than 9 s apart, a hook of 18 words or fewer said by about 3 s, the twist at 85–91% and the payoff at 97%. Our SME/ED skills specify structure (5 problems, 6 attempts…) but not these timings as a gate. | SME/ED skills. |

**Not a gap:** a Blender MCP. They don't use one either.

---

## 8. Options for us, ranked by expected quality gain ÷ effort

*For discussion with Irfan. Nothing is implemented.*

### Option 1: a reference look and pacing gate (G1, G5, G7). Highest gain ÷ effort.
- **What changes.** Add a small script, e.g. `pipeline/ref_gate.py`, that takes our preview MP4 and one chosen ME reference reel. It reports mean luma (brightness), luma standard deviation (contrast), mean HSV saturation, camera-still % (from frame-difference, as `qc_oneshot` already does), number of moves, words/s and hook length from the transcript, and the timestamps of But/So turns. Add a one-off **camera solve** for the establishing shot: match the reference's camera height, distance and FOV, as **style parameters only**, inside our own original world.
- **Time.** About 0.5–1 day. It uses ffmpeg, numpy and PIL, which `qc_full` already relies on.
- **Risks.** Over-fitting to one reference. Treat the numbers as bands, not targets. Never copy the reference layout (reused-content risk).
- **Test.** Compute the metrics for 3 ME references and our last 3 renders (for example ED Water Tower, DBT pilot v3 and SME Solar v3). If our brightness or saturation sits outside the ME band, one grade change should close it without touching geometry.

### Option 2: "every part arrives by a process" as a rule plus an arrivals check (G2).
- **What changes.** Add a line to `reel-3d-quality/SKILL.md` and the briefs. Add a few `cutlib` helpers: sweep-in along a curve, spray or grow by a mask or Build modifier, fill from the lowest point (a water plane rising with a boolean or mask), and ballistic debris. Extend the probe so every visibility or scale keyframe from 0 to 1 must be tagged with a process, or else fail. This generalises `qc_oneshot`'s "swap on a hold" to all five Pages.
- **Time.** About 2–3 days.
- **Risks.** More animation work per episode, and fill effects can flicker in Cycles at low samples.
- **Test.** Rebuild one 8–10 s build-up segment, for example the DBT pond lining or an SME build step, with arrivals by process instead of pops. Compare retention-relevant readability at phone size with Irfan.

### Option 3: a fuller world from libraries we own or can get for free (G3).
- **What changes.** Make "dress the establishing frame" a brief item, with a minimum set per world: building, boundary, 2–3 vegetation types, 3–5 props, and optionally static seated or standing figures (Quaternius UBC posed, no walking). Add 4–6 more Poly Haven HDRIs (CC0) covering Malaysian humid daylight, overcast, golden hour and a workshop interior. Keep heavy models out of the RTX 4 GB budget by using decimated background versions.
- **Time.** About 1–2 days to curate and wrap in `cutlib` loaders. Downloading needs Irfan's OK under the project rules, with sources and licences recorded in `assets/CREDITS.md`.
- **Risks.** VRAM on 4 GB cards, licence bookkeeping, and a generic "stock" look if the same props repeat.
- **Test.** Re-dress one existing establishing still (for example the DBT v3 hook or the ED cutaway) with about 10 library models and 2 HDRIs. Render it at preview settings on the Mac and compare before and after at phone size.

### Option 4: a pre-render geometry probe (G4).
- **What changes.** Extend `cutlib.check_framing` into a `probe()` that samples every shot's frames. It casts a sphere of rays (for example 77) of about 0.3 m around the camera to catch a camera inside geometry, runs a BVH overlap test between mesh pairs to catch interpenetration, flags meshes with no contact below them (floating) and flags coplanar overlapping faces (z-fighting). It writes `probe.log` and fails the preview gate.
- **Time.** About 1–2 days.
- **Risks.** False positives on intentional contact, such as legs in tubes or pipes in soil. It needs an allow-list per episode, as their "legs 5 cm into soft tubes → accepted" shows.
- **Test.** Run it on the last two built `.blend` scenes (for example the DBT `keratan-kolam.blend` and the KBD `friction_drive.blend`) and compare its flags with known issues from past QC notes.

### Option 5: a hybrid render (G6). Highest cost and risk.
- **What changes.** Within one reel, render wide and medium shots in EEVEE (Blender 5.3) and keep Cycles for close-ups, where materials and water matter. We already use both engines, but per Page or library rather than per shot. Optionally, rent a cloud GPU for the Cycles passes.
- **Time.** About 1 day to build an EEVEE look-match preset per Page grade. Cloud rental needs an account, which only Irfan can create, plus upload of project files.
- **Risks.** An EEVEE and Cycles look mismatch between cuts (shadows, GI, water). The cloud route raises account, credential, cost and privacy questions. It also conflicts with the current rule "One render queue per machine" and the Cycles-first quality standard, so Irfan would need to approve a change.
- **Test.** Render the same 2 s wide shot in EEVEE and in Cycles at 1080×1920 on the M2 Pro. Time both and A/B them at phone size. Only if EEVEE passes, consider it for wides.

### Not recommended from this video
- **Cloning the reference camera and layout.** Their "his camera, exactly" produced a near-duplicate scene. Use the measurements, not the layout.
- **A Blender MCP live-editing loop.** This is **not from this video.** It may help interactive look-dev, but it adds a third-party add-on that executes code over a socket. Our batch builders are reproducible across Mac, Dell and Asus. It would be a separate study.

### Suggested order for discussion
Option 1 (cheap, measurable), then Option 2 (biggest perceived-quality jump), then Options 3 and 4 together, and Option 5 only if render time becomes the bottleneck.

---

*Study note: no project code, logs or assets were changed. No `CODEX-LOG.md` row was written for this analysis.*
