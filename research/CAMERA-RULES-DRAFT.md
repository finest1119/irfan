# Camera rules draft for all Pages (camera v6, 1 Dec 2026)

**Status:** draft for the chief. Irfan approved these as house rules. Basis: `research/CAMERA-GAP-STARSHIP.md` rev 2.

## Rules (every Page, every reel)
1. **Mark rate.** A new camera mark every 3–3.5 s, one per VO idea (about 25 in 86 s). No hold over 4 s.
2. **Coverage.** Each beat uses at least two scales (macro, medium, wide) and one low, top-down or behind angle.
3. **Depth.** Every held or following frame shows two textured depth layers besides the subject, one in front and one behind. Never plain sky or a flat wall alone.
4. **Follow.** A subject that travels more than one body length in a beat is followed, with a slight lag. No orbiting a frozen aim.
5. **Direction.** Each hold drifts one way only (push, rise, track or one-way orbit) at 6–8 % frame width/s. No swinging back and forth.
6. **In and out.** Push in toward the problem; pull out for the answer or scale. Tag moves `in`/`out` in SCENE-PLAN, at most one `out` per beat.
7. **Timing.** Land each move 4–8 frames before the event it reveals. Use event times, not beat fractions.
8. **Whips.** About 1–1.3 s and symmetric. One continuous camera; return to the opening.

## Gates
- `lookgate.py compare` gates (WARN by default; `--motion-fail` makes them FAIL): marks ≥ 2.5 per 10 s, longest still ≤ 1.5 s, p90 1-frame speed ≥ 50 %W/s, mean hold ≤ 1.2 s. `campath.py` checks a WJH route offline.

## Where each builder applies it
- **WJH** `pipeline/blender/wjh_oneshot.py`: set `quality_v5.camera = "v6"`; VIEWS entries are `(fraction, View | W.Follow(...), move)`.
- **ED (page3)** `page3/tools/make_episode.camera_keys()`: lower `HOLD_MAX_S` from 9.0 to 4.0. `page3/blender/scene_lib_v2_ed._cam_static()`: always pass a one-way `c1`.
- **SME (page2)** `page2/blender/camera_plan.py` (baked by `render_oneshot.make_camera()`): a move every 3–3.5 s, one hold kind per stop.
- **DBT (page4)** `page4/di-belakang-tabir/pilot_ed01/build_ed01_v5.shots()`: keep `MOTION` one-way per shot; add a shot for any hold over 4 s.
- **KBD (page4)** `page4/kita-buat-dia/pilot_sme01/build_sme01_v5.camera_views()`: events 3–3.5 s apart, each hold drifting one way, aimed at Bar's hands or the moving part.
