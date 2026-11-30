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

## v4 (after the chief's v3 FAIL review)
`preflight_v4.jpg`, 20 stills at 0.5 scale. The v3 full render was stopped and its 25 frames kept.
1. **Car body.** Only tight crops on the front-right wheel, arch and door. The rear chase is cut. Added: arch lip, panel gaps (hood, door, sill), mirror, headlamp housing with LED and a clear lens (IOR 1.49), glass IOR 1.52, clearcoat paint, sidewall lettering, and a 3-groove tread with a block bump.
2. **Hook.** Low door-mount camera tracking alongside. The wheel is steered right (toward the cone) and locks at 0.3 s; skid streaks grow behind both right tyres; the cone comes up fast and the car goes straight past it at about 2.0 s.
3. **Locked.** The wedge was the old opaque skid plane. It is now a scale-keyed streak that grows behind the tyre.
4. **Sensor.** Toothed tone ring (48 teeth) on the axle stub. The sensor tip sits 3 mm from the tooth crowns, with a plug and a thin 2.4 mm cable. Vented disc (two plates, 36 vanes) and a U-section floating caliper with pads and a bleed nipple. Key light added.
5. **Release.** X-ray cutaway: the tyre and rim are ghosted and the spokes removed, so the disc, translucent caliper, chrome piston, pads and fluid read clearly. Key and rim point lights. On "eases" the pads and piston back off 6 mm and the fluid goes from amber to teal. The sun glint on the wet road was the white blob, so the sun's specular is down to 0.08 in the macro beats.
6. **Outro.** Caliper pressure pulses, then a pull-back along the right side; it lands on the hook door-mount framing with the wheel rolling and the cone ahead on the turn.
Gates: probe PASS on all 5 beats (sensor camera raised to clear the road), check_pops PASS on all 5.
