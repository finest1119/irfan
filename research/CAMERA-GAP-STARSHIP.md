# Camera gap: WJH "Starship catch" vs the 13 Mildly Elsewhere references

Analysis by an Opus 5.5 sub-agent on 1 Dec 2026, read-only. No renders were run and no pipeline code was changed.

**Revision 2.** All 13 reference reels were measured directly. They are Facebook AV1 copies at 1080×1920 and 24 fps, held in a session scratchpad and not in the repo. Several estimates in revision 1 were wrong and have been corrected below.

**Subject:** `output/Starship catch fb.mp4` (86 s), rendered from `episodes/2026-12-02-1-starship-catch` with `quality_v5 = {deg_per_s 9, max_deg 60, push 0.28}`.

**Method:** the same optical-flow script was run on every reel (see the appendix). Starship was analysed as its FB copy at 24 fps, so burned captions and the frame rate match the references. The lookgate reference numbers in `pipeline/quality/reference_stats.json` were built from the same 13 files, so they were not re-run.

## 1. Measured numbers

### 1a. Optical-flow camera profile

Speeds are on-screen edge speed in % of frame width per second (%W/s). The ME columns give the median of the 13 per-reel values and the per-reel range.

| Metric | Starship | ME median | ME range | Gap? |
|---|---|---|---|---|
| Median speed, whole reel (0.25 s baseline) | 4.6 | **6.0** | 2.3–7.4 | Small |
| p90 speed (0.25 s baseline; slow and medium motion) | 10.9 | **17.1** | 13.8–20.1 | Yes |
| p90 speed (1-frame baseline; catches whips) | **26** | **68** | 32–182 | **Big** |
| Time below 5 %W/s ("held") | 54 % | 46 % | 31–60 % | Small |
| Time below 10 %W/s | **87 %** | 73 % | 63–80 % | Yes |
| Longest still run (below 5 %W/s) | **3.4 s** | **1.4 s** | 0.9–5.0 (ME01) | Yes |
| Still runs of 1 s or more, per minute | **4.2** | 2.2 | 0–9 | Yes |
| Fast moves per minute (peak above 40 %W/s, plus whips read as cuts) | **≈10** (15 events in 86 s) | **≈18** | 12–31 | **Big** |
| Marks per 10 s (fast moves plus cuts) | **1.7** | **3.0** | 2.0–5.2 | **Big** |
| Whip length (from above 15 back down to 15 %W/s) | 0.7–1.1 s | **1.3 s** | 1.0–3.2 | Not a gap |
| Whip ease shape (peak position, 0 = start, 1 = end) | 0.49 | **0.46** | 0.33–0.65 | **Not a gap**: both are symmetric |
| Whip peak speed | 61 typical, 137 max | 81 | 50–126 | Small |
| Direction of fast moves (scale change, push-in : pull-out) | **2 : 6** | 7 : 5 (pooled 89 : 73) | — | Yes: Starship mostly pulls out |
| Hard cuts | 0 real (4 fast whips read as cuts) | 1 (ME01, 03, 04, 05, 07, 09 have none) | 0–4 | Not a gap |

### 1b. lookgate (from `reference_stats.json`)

| Metric | Starship | ME mean ± sd |
|---|---|---|
| still_pct | 20.1 | 7.8 ± 8.8 |
| mean_hold_s | **3.4** (WARN, z +4.5) | 0.89 ± 0.56 |
| moves_per_min | 4.2 | 7.3 ± 3.8 |
| Seconds that are more than 80 % moving | 28 % | 67 % (pooled) |
| Look rows | All PASS | — |

### 1c. What changed from revision 1

- **Hold speed is not the gap.** The references also spend about 46 % of their time below 5 %W/s, and their median speed (6.0) is close to Starship's (4.6). The 10–15 %W/s hold target in revision 1 was wrong and has been dropped. A target of about 6–8 %W/s is enough.
- **Whips are not too slow or too long, and the symmetric ease is fine.** ME whips last about 1.3 s with the peak in the middle. The revision 1 fix of 0.35–0.8 s asymmetric whips is withdrawn. The current quintic ease and duration formula are acceptable; only the peak could rise about 30 %.
- **The real speed gap is frequency.** ME makes a fast move about every 3.3 s (≈18 per minute); Starship makes one about every 6 s (≈10 per minute). As a result, ME's 1-frame p90 is 2.6× Starship's, and its longest still run is 1.4 s against Starship's 3.4 s.
- **Texture and parallax.** ME's frames read as moving under lookgate (7.8 % still) even though the camera is held about 46 % of the time. The motion in those frames comes from textured parallax layers and animated content filling the frame. Starship at the same speeds reads 20 % still, with the stillness concentrated where the ship sits against plain sky. This confirms Gap 2 and moves it up.
- **Follow-camera evidence.** In #9 (0–6 s, sampled at 3 fps), the camera **chases the loose wheel**: the wheel stays near frame centre while the fence and crowd smear with heavy motion blur, then the camera whips back to the car. In #2 (0–24 s, 1 fps), the composition changes every 1–2 s through street level, over the shoulder, top-down onto the bucket, and aerial over the street. It follows the man and the icicles rather than orbiting a fixed point. Neither reel shows a turntable orbit of a fixed aim. This is a visual read of sampled frames: optical flow cannot separate following from orbiting.

## 2. Gaps ranked by visible impact, with fixes

### Gap 1: too few marks; the camera changes idea every 6 s instead of every 3 s

**Evidence.** Marks per 10 s: Starship 1.7, ME 3.0 (lowest reference 2.0). Fast moves: about 10 against about 18 per minute. Only 15 authored VIEWS are spread across 86 s.

**Fixes.**
- **Builder rule** (`.claude/skills/reel-3d-quality/SKILL.md`, `HANDOFF-WJH-V5-BUILD.md`): one authored mark per VO idea, **about every 3–3.5 s**, so about 25 marks in 86 s. Each beat uses at least two of three scales (macro, medium, wide) and at least one non-eye-level angle (low or under, top-down, or behind the subject).
- **Code** (`wjh_oneshot.Route`): lower the auto-split from 9 s to 4 s. When it fires, **warn** that a mark is missing instead of inserting the alternating `closer(view, 0.105)` re-push.
- Keep the whip timing (`min(span*0.42, 2.0, 0.70 + dist/23)`, quintic). The references support a duration of about 1–1.3 s and a symmetric ease. Optionally raise the peak about 30 % for long travels, and animate `motion_blur_shutter` up to about 0.6 during whips so the background smears the way it does in #9.

### Gap 2: aerial frames have no textured depth layers

**Evidence.** At the same 5–7 %W/s, lookgate reads 0.1–0.3 moving with the ship against sky (21–33 s, 46–51 s) and 0.7–0.8 against the tower (55–67 s). ME holds just as often, but every frame carries texture and parallax, so it reads as moving.

**Fixes.**
- **Builder rule:** every held or following frame shows at least **two textured depth layers besides the subject**, one in front of it and one behind. Examples: cloud cards and haze close to the lens, plasma streaks, the coast or sea below at a readable scale, tower lattice in the foreground.
- **Starship:** fall **through** a cloud layer with the ship, keep the coastline in frame so the horizon climbs, and add `arrive`-driven plasma ribbons along the belly.
- **Gate** (chief, `pipeline/quality/lookgate.py`): flag any run of 2 s or more below 0.5 moving fraction. ME's longest still run is 1.4 s (median).

### Gap 3: the camera orbits a frozen aim instead of following the moving subject

**Evidence.** In `starship_catch_world.views()`, `sh` and `fl` are sampled once, so every `View.aim` is a constant point. The references chase the moving object (#9 wheel, #2 icicles and man; ARAHAN-KAMERA: "Ikut objek untuk destinasi", follow the object to its destination).

**Fix** (`pipeline/blender/wjh_oneshot.py`):
- Add `Follow(subject_fn, offset, lens, lead=0.15)`, or allow a callable `aim`. `Route.at(t)` then uses `aim = subject(t) + lead·velocity`, and the eye keeps an easing offset from the subject.
- Put a critically damped spring on the aim (about ω 6 rad/s) so the camera lags slightly, then catches up.
- **Rule:** any subject that moves more than one body length during a beat is followed. In Starship that covers reentry, flaps, flip and the arms approach.

### Gap 4: holds swing back and forth and park at every mark

**Evidence.**
- The V5 hold is a Z-only orbit whose direction alternates every leg.
- `cruise()` ramps to zero velocity at both ends of each hold, and the quintic whip also starts and ends at zero. The camera therefore parks twice per mark.
- ARAHAN-KAMERA warns: "elakkan ayunan dan zoom berulang pada benda yang sama" (avoid swinging and repeated zooms on the same thing).

The hold speed itself is close to the references and is fine.

**Fixes** (`wjh_oneshot.Route`):
- Replace the alternating orbit with a per-mark `View.move`: `push` (default, toward the contact), `rise`, `track` (along the subject's motion), `orbit` (one direction per beat), or `hold` (locked, only for before/after measurements).
- Keep hold speed around 6–8 %W/s. For Starship that means lowering `deg_per_s`, or replacing it with a screen-speed target, because 9°/s is unnecessary once Gaps 1–3 are fixed.
- Make the handoff velocity-continuous (a Hermite or Catmull-Rom curve through the marks for eye and aim) so the hold momentum carries into the whip.

### Gap 5: moves mostly pull out

**Evidence.** Starship's fast moves are 2 push-ins to 6 pull-outs; the references are balanced to slightly push-in (pooled 89 : 73). The study's grammar is to dive in toward the problem and pull out for the answer or scale.

**Builder rule.** Tag every move `in` or `out` in `SCENE-PLAN.md`. A beat transition into a new problem is `in`, and each beat gets at most one `out`, on the answer line. For Starship, dive along the ship into the tiles and flaps, and save the pull-outs for "two giant arms" and the outro loop.

### Gap 6: marks follow beat fractions, not actions

**Evidence.** Marks sit at fixed fractions of each beat (0, .5, .36/.68, .86). ARAHAN-KAMERA: "Masuk pada aksi … nyahpecut sebelum tangan menyentuh" (move in on the action; decelerate before the hand touches).

**Fix.** Let `VIEWS` take absolute event times from the mechanism function (`d.t_relight`, the flap tilt, the arm close), and land each whip 4–8 frames before the event it reveals.

### Withdrawn or optional

- **Withdrawn from revision 1:**
  - short asymmetric whips;
  - raising hold speed to 10–15 %W/s;
  - "follow-cam needs a faster hold".
- **Optional chief decisions:**
  - Handheld shake: no evidence for it.
  - Hard cuts: the references cut a median of once per reel and six have none, so the one-continuous-camera rule is consistent with them.
  - Lens range outside 35–50 mm: the lens cannot be measured from the footage.

## 3. Suggested test plan (chief runs it; the GPU is shared)

1. **Offline route check (no render).** Sample `Route.at(t)` headless and check:
   - marks per 10 s ≥ 2.5;
   - no velocity zero at a mark (except `hold` marks);
   - no still run over 1.5 s.
2. **A/B on Starship reentry and flaps (14.5–40.3 s).** A is the current build. B adds the follow on the ship, a cloud layer and plasma foreground, about 8 marks instead of 4, and in-direction transitions. Use the EEVEE proxy (`--range … --scale 0.25 --samples 4`, after `--v5check`).
3. **Score both.**
   - lookgate: mean_hold ≤ 1.2 s, still_pct ≤ 10 %.
   - The appendix flow script at 24 fps against the ME band: 1-frame p90 ≥ 50 %W/s, longest still run ≤ 1.5 s, marks per 10 s ≥ 2.5.
   - A phone-size watch, muted and then with sound.
4. **On a pass,** make the `Route` changes defaults behind `quality_v5` and add the rules from Gaps 1, 2, 5 and 6 to the skill and the WJH handoff.

## Appendix: flow method

- **Decode:** greyscale at the reel's native rate. All references are 24 fps, so Starship was resampled to 24.
- **Two passes:**
  - 180×320 with a 1-frame baseline, for whips;
  - 360×640 with a 6-frame (0.25 s) baseline, for slow motion.
- **Per-frame motion:** a 3×6 grid of Hann-windowed tiles, phase correlation with sub-pixel refinement, then a robust similarity fit (translation, scale, rotation). Edge speed = |t| + |s|·W/2, in %W/s, smoothed over 5 frames.
- **Cuts:** frames where the mean absolute difference exceeds 3× the median + 25 are masked. Very fast whips also trip this, so fast-move counts add these flags back in.
- **Whips:** peaks above 40 %W/s, bounded by 15 %W/s.
- **Validation:**
  - Synthetic pan at 50 %W/s: reads 58.
  - Synthetic push: sign correct, magnitude about 35 % low.
  - Moving subjects and burned captions affect both Starship and the references, because both were measured on their FB copies.
