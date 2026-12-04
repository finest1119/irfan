# WJH Wed 2 Dec set: Quality v5 world builders (brief for builder agents)

Written by the WJH session on 30 Nov 2026. There are three episodes, one builder agent each. Every agent edits ONLY its own episode folder.

| Slot (MYT) | Episode dir | Builder module / registered name | Workdir |
|---|---|---|---|
| 1 Dec 21:00 | episodes/2026-12-02-1-starship-catch | starship_catch_world.py / `starship_catch_oneshot` | output/starship-catch |
| 2 Dec 01:30 | episodes/2026-12-02-2-spain-election | spain_election_world.py / `spain_election_oneshot` | output/spain-election |
| 2 Dec 08:00 | episodes/2026-12-02-3-el-nino | el_nino_world.py / `el_nino_oneshot` | output/el-nino |

## Read first
- Your `SCENE-PLAN.md` (storyboard and QC), `episode.json`, and `output/<slug>/audio/timings.json`, which gives the beat durations.
- `HANDOFF-QUALITY-V5.md` and `pipeline/quality/BUILD-LOG.md`. Read the "Fixed along the way", "Limitations" and "Chief audit" sections.
- The worked example: `page4/di-belakang-tabir/pilot_ed01/ab_quality_v5.py`.
- The house builder pattern, which you must follow: `episodes/2026-12-01-1-earthquake-early-warning/earthquake_early_warning_world.py`.
  - VIEWS dict: beat id → [(fraction, W.View(eye, aim, lens))].
  - `tracking.camera(ctx, tl, VIEWS, aperture)` or `W.camera`.
  - `S.V2_BUILDERS['<name>'] = build`.
  - Helpers in `pipeline/blender/wjh_oneshot.py` (W.box/lathe/stroke/light/material, TL, bake).
- Never call `cycles(ctx.scene)` unconditionally. The house switch `WJH_ENGINE=eevee` makes it a no-op, but leave engine choice to the renderer.

## Quality v5 requirements (all mandatory)
1. **Scanned materials.** Use `pipeline/quality/assetlib.py`:
   - `apply_pbr` scans on every large surface (floors, walls, tabletops, terrain, hulls);
   - `set_hdri(...)` for light;
   - 2–5 `append_model` props for real-world dressing.

   Choose from `pipeline/quality/library.json`. Only installed assets work, so check with `assetlib.list_assets(installed=True)`. Texture matters twice: it makes the world read as real, and lookgate only counts camera motion on TEXTURED tiles, so flat colour walls make a moving camera read as "still".
2. **Nothing pops in.** Every element that appears arrives by a visible process through `pipeline/quality/arrive.py` (grow_along, sweep_build, spray_on, fill_from_lowest, drop_ballistic, unfold, slide_in). Tag decorative FX with `q_fx=True` only when they are true effects.
3. **One shared motion function per mechanism.** For example, a single `plume(t)` drives all exhaust parts and a single `wind(t)` drives every wind element, so the mechanism moves as one system.
4. **Camera.** Set `"quality_v5": {"exposure": <tuned>}` inside `episode.json` → `render`. The renderer then turns every authored hold into a constant-speed orbit (~3.5°/s) plus an 18% push around the aim (`wjh_oneshot.V5`). Author the VIEWS so that orbit never enters geometry; probe checks camera clearance. Keep whips motivated and return to the opening view at the end. Optional keys under `quality_v5`: `deg_per_s`, `max_deg`, `push`, `look`.
5. **Grade.** Target a shadow floor of p5 ≈ 0.11 (reference 0.115 ± 0.06), luma_mean ≈ 0.43 and luma_std ≈ 0.17. The default look is AgX Medium High Contrast. Tune `quality_v5.exposure` and the light/fill energies; real shadows and darker materials beat crushing exposure.
6. **Engines.** Everything renders in EEVEE (32 spp) unless the chief approves Cycles. In SCENE-PLAN, name the ONE beat that would benefit most from Cycles; don't set `"engine"` yourself.
7. **Duration.** The audio is fixed; do not touch TTS or captions.

## How to test (proxy only: the Mac GPU is shared, never run full-res renders)

Scratch workdir:
```
P=/private/tmp/claude-501/-Users-irfan-Documents-Facebook---Youtube-Monetisation/1c0da2f7-4740-46f8-9cd4-1cf3655236cf/scratchpad/proxy-<slug>
mkdir -p $P && cp -R output/<slug>/audio output/<slug>/captions.json $P/
```

Then run these steps:
- **Per-beat checks (no render):**
  ```
  WJH_ENGINE=eevee /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P pipeline/blender/render_episode_v2.py -- episodes/<dir>/episode.json $P <beat_index> --v5check
  ```
  The output prints `[v5check] ... check_pops PASS|FAIL ... | probe PASS|FAIL`; JSON reports go to `$P/v5check/`. Both must PASS on every beat. Pre-existing intentional contacts can go in `allow_pairs` by tagging `q_contact_ok` (see probe docs).
- **Proxy frames for one beat:**
  ```
  ... render_episode_v2.py -- episodes/<dir>/episode.json $P <i> --range 1-<n> --scale 0.25 --samples 4
  ```
  These land in `$P/frames_v2/NN_<beat>/`.
- **Full proxy and lookgate:** render all beats, then concatenate the beat frame dirs in order into `$P/proxy.mp4` with ffmpeg at 30 fps, and run:
  ```
  .venv/bin/python pipeline/quality/lookgate.py compare $P/proxy.mp4
  ```
  Look rows must PASS, and `still_pct` must be ≤ 20.
- **Spot stills:** `--still <frame>` with `--scale 0.5` writes to `$P/stills_v2/`. View them and fix voids, bare planes, blown skies, toy looks and camera-in-wall.

## Rules
- Edit only your episode folder, plus `render.quality_v5` in your `episode.json`. Do NOT edit `pipeline/` or other episodes. If a shared tool needs a fix, describe it in your report.
- Never read `.env`. No git commit or push. Never two of YOUR Blender jobs at once.
- Finish with `episodes/<dir>/BUILD-NOTES.md` as a self-log covering:
  - assets used;
  - arrive calls;
  - the motion functions;
  - v5check results per beat;
  - the lookgate table;
  - proxy timing;
  - known issues.
