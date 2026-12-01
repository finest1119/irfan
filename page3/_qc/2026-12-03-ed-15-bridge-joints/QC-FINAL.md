# QC final: "Why Bridges Have Steel Teeth" (ED 15)

BOOKED via Graph on 2 Dec 2026, ~02:42 MYT, for 3 Dec 06:00 MYT ("2026-12-02 17:00" ET; read back 2026-12-02T22:00:00Z).
- video_id 1161469686243355, post_id 122110490457556485.
- --chunk-mb 1. AI label sent on finish (the post-level #100 is harmless). Cover A preferred.
- No comment task (Mac auto_comment owns it).

## Files
- Master: 43.60 s, 80,627,106 B, sha256 805f63078f736427…
- FB HEVC: 9,706,320 B, sha256 a52e6fc98ad97d03…
- Thumb = cover_A (layout B, ed_b): "This steel bridge grows / 9 INCHES".

## Render
Hybrid: EEVEE (ray tracing, GI, AgX, motion blur, 48 spp) for every beat; Cycles + OIDN only for the hook (106/1,308 frames). The hook→setup cut is the engine boundary. 4,356 s wall.
3D frames graded saturation 1.35 / contrast 1.05 before the overlays (lookgate saturation).

## SFX
Reviewed sfx.json:
- Beds: highway traffic; wind on the aerial; birds in the outro.
- Cues: metal creaks on the joint closing, opening and closing, and on the bearing slide; whoosh on the whip; rumble on the push arrows.
- 9 real samples, 0 synth; min speech margin 18.3 dB.

## Gates
- qc_duration PASS. qc_full auto PASS. Sheets viewed.
- The paper/bar labels now end before the aerial.
- lookgate PASS.
- qc_v2: 0 card/caption spikes. Mid band: 16 overlay-caused frames around the setup label appearing (no visible flicker). The high px-flicker values come from the deliberate macro→aerial whip.
