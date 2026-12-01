# QC final: "Why Freezer Ice Comes Out Cloudy" (ED 14)

BOOKED via Graph on 2 Dec 2026, ~01:40 MYT, for 2 Dec 09:00 MYT ("2026-12-01 20:00" ET; read back 2026-12-02T01:00:00Z).
- video_id 1980122386729872, post_id 122110454793556485, Page 1379706781903422.
- Uploaded with --chunk-mb 1. The AI label is sent on finish (the post-level #100 is the known harmless error). Cover A is set as preferred.
- No separate comment task (Mac auto_comment owns it).

## Files
- Master `output/cloudy ice.mp4`: 49.20 s, 1080x1920, 30 fps, H.264, 83,992,953 B, sha256 ded795e439f7f422…
- FB copy: HEVC, 49.20 s, 9,086,800 B, sha256 52e8a601e299b1fb…
- Thumb = cover_A (layout B, ed_b): "Same water, same freezer. / ONE CLEAR". Rotation: ABS C, then this reel B, then water tower C (already booked), then milk A.

## Render
Full Cycles (approved before the hybrid rule), 64 spp, OIDN. 13 jobs, 39,949 s wall.
3D frames graded before the overlays (eq brightness −0.24, contrast 1.3, gamma 0.8, saturation 1.9); the ungraded frames are kept.

## SFX (house rule)
Reviewed `sfx.json`: kitchen room bed, freezer hum under cooler+hinge, ice clink (hook), kettle pour (boil), ice-growth crackles (cooler and both sections), slab crack (outro). 8 real CC0/PD samples, 0 synth; −14.1 LUFS, TP −2.0, min speech margin 14.9 dB.

## Gates
- qc_duration 40–150 s: PASS.
- qc_full: auto PASS (WER 0, no pauses over 1.2 s; one mouth-noise note at 4.14 s is log-only). Both 2 s sheets viewed.
- qc_v2: card/caption/low 0 spikes. Mid band: 3 3D-only spikes at f1064–1069 (hinge cut-face whip) and 7 overlay-caused, on label appear/leader frames (logged, no visible flicker in the sheets).
- lookgate: look 6/6 PASS after the grade; pacing PASS; motion still_pct WARN (slow macro holds), the same category accepted on ABS/milk.
