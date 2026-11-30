# ABS preflight: "Why anti-lock brakes give back wheel speed"

Episode `page3/episodes/2026-12-01-ed-12-abs`, builder `page3/quality/ed_abs.py` (per-beat views, EEVEE, Quality v5).
Slot target: 1 Dec 17:00 ET = 2 Dec 06:00 MYT. Built on Asus by Claude (Opus 5.5, medium), 30 Nov 2026.

## Sheets
- `preflight_v1.jpg`: first pass. It had a strut through the hood, a hidden cone, a camera behind the tyre in release and a camera clipping the body in the outro.
- `preflight_v3.jpg`: final pass at 0.5 scale. Five beats, 19 stills.

## Voice and duration
- Gemini TTS (Sadaltager), transcript-only prompts (director_notes ""). Beat text is verbatim from codex/calendar-30/48-jam/ED.md.
- pause_between_beats 0.6 s, so voice.wav = **41.24 s** (house floor is 40 s; target is at least 41 s after export).
- Caption alignment 92-100 %. Whisper puts a zero-length "And" at 0.00 s of the hook; the audio is clean (harmless Whisper artefact).

## Beat plan
| Beat | Picture |
|---|---|
| hook | Rear-3/4, low. The front wheel is steered right; it rolls 0.4 s, then locks (yellow mark freezes) while the car slides straight past the cone. |
| locked | The tyre alone on wet asphalt (Poly Haven asphalt_02, wetness 0.55), steered 25°, sliding straight. A skid streak grows behind it, an amber dashed "steering" path appears on "turning", and a teal straight "actual" path appears on "car". |
| sensor | Dives past the rim spokes, over the tyre, to the inboard side: tone ring, wheel-speed sensor, and teal pulses on the wire to the controller. The pulse rate drops as the wheel slows, and the controller LED turns amber on "lockup". |
| release | Cutaway: a translucent caliper shows the piston, pads and fluid. On "eases" the fluid goes from amber to teal and the pads and piston back off, the wheel spins up on "turning", and the yellow mark rolls. |
| outro | Through the spokes, the caliper glows amber in 4 pressure pulses. A high chase follows the car through the same cone turn, the teal rolling path draws on "point", and it lands on the hook framing with the wheel rolling. |

## Quality v5 gates
- assetlib: HDRI wide_street_01, asphalt_02 PBR. arrive.grow_along for the skid and path reveals.
- probe.py (every 6 frames): **PASS on all 5 beats**. min-dist 0.3 m for hook and locked; 0.2 m for the macro beats (sensor, release, outro), where the close camera is deliberate and never inside geometry.
- check_pops: **PASS on all 5 beats**.
- lookgate: runs on the final export, before booking.

## Facts
Sources: Bosch Mobility ABS page and the Bendix ABS overview (NHTSA ODI). No stopping-distance claim, no cycle-rate number. The release is shown as a per-wheel pressure drop while the foot stays on the pedal. The steering-marker paths are illustrative.
