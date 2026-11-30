# Quality v5: adopt the 5 methods from the Claude+Blender tutorial study

Irfan approved all 5 on 30 Nov 2026. Source study: [research/STUDY-YT-uSpchZ4w5RI.md](research/STUDY-YT-uSpchZ4w5RI.md). Chief: Claude (Mac). Builders: Opus 5.5 sub-agents.

## Goal

Lift every Page's reels (WJH, ED, DBT, KBD; SME paused) toward Mildly Elsewhere-level quality, using five shared, reusable tools that any builder script can import. Prove the gain on one A/B scene before it becomes the house rule.

## The five methods → deliverables (all under `pipeline/quality/`)

| # | Method | Deliverable | Owner |
|---|---|---|---|
| 1 | Scanned materials + real HDRI skies + real props | `library.json` (curated Poly Haven CC0 set: textures, HDRIs, models at 1k/2k) + `fetch_library.py` (stdlib, Win+Mac, resumable, sha256) + `assetlib.py` (Blender: `apply_pbr(obj, name, scale)`, `set_hdri(name, strength, rot)`, `append_model(name)`) | Builder A |
| 2 | Nothing pops in: every part arrives by a visible process | `arrive.py` (Blender helpers: grow_along, sweep_build, spray_on, fill_from_lowest, drop_ballistic, unfold) + `check_pops()` frame scan that fails on any visibility/scale/material pop | Builder B |
| 3 | Measure against the reference | `lookgate.py` (video stats: luma mean/contrast/saturation, cut/still %, camera-move count, words/s from SRT, hook length) + `reference_stats.json` built from the 13 Mildly Elsewhere reels in research/mildly-elsewhere-13/KAJIAN.md | Builder C |
| 4 | Geometry probe before render | `probe.py` (Blender: camera clearance rays across the animation, floating-object scan, interpenetration via BVH overlap, report JSON) | Builder B |
| 5 | Rented GPU render | `REMOTE-RENDER.md` + `remote_render.sh` (pack .blend + assets, render headless on a rented RTX 4090/5090, pull frames). Irfan opens the account and pays; we never handle his card or keys | Chief |

## Rules for builders

- Python 3 stdlib only outside Blender; inside Blender, bpy only. Must run on macOS (M2 Pro, Metal) and Windows (RTX 3050 Ti, 4 GB VRAM: keep the textures at 1k–2k).
- Large binaries stay out of git (`assets/` is already ignored); `library.json` + code are committed by the chief only.
- Each module has a `--selftest` that runs headless in Blender 4.x on a tiny scene and prints PASS/FAIL.
- No changes to existing episode builders in this phase.
- Write a short self-log at the end of `pipeline/quality/BUILD-LOG.md`.

## Then (chief)

1. Audit the code and run every selftest.
2. A/B on one scene: an existing approved still (DBT pond or ED) rebuilt with methods 1+2+4, scored by method 3 vs the reference. Show Irfan the A/B.
3. On a pass, add the tools to `.claude/skills/reel-3d-quality/SKILL.md` as mandatory, brief the WJH/ED/Dell agents, and update memory.
