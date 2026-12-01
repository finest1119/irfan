# Jar lid preflight v1 (ED 16), backlog #1, CLAIMED Asus 1 Dec

Episode `page3/episodes/2026-12-03-ed-16-jar-lid`, builder `page3/quality/ed_jar.py` (local; reuses the ed_ice kitchen), Cycles. Target slot: 3 Dec 09:00 MYT.
The stills are CPU Cycles previews at 25 % (the GPU is busy with the cloudy-ice render).

## Fact gate
HyperPhysics (GSU) jar-lid page + UIUC PHYS 101 L23. A steel lid expands more than the glass jar, and the thin lid also warms first.
- 70 mm lid x 12e-6 per °C x 50 °C ≈ 0.04 mm, said as "about half the width of a hair".
- No vacuum-seal or plastic-lid claims.

## Script (SCRIPT-RULES self-score 9/10)
- Hook "This lid wouldn't budge until it met hot water." ends at 2.9 s.
- Pivots: So / But / So / So. The "You see," hinge is at 42 % with the analogy "like a belt loosening one notch".
- No questions and no watch/look. The ending is a statement.
- Miss: pace about 2.8 words/s.
- Voice 42.96 s.

## Beats and cutaway decisions
| Beat | Picture | Cutaway |
|---|---|---|
| hook | Glass jam jar with a gold steel lid; a hot stream hits the lid and the lid spins up off the threads | outside |
| grip | A towel round the lid; the lid strains without turning | outside (the threads are labelled) |
| water | In a countertop basin under a gooseneck faucet: steam, the lid warms (colour), then unscrews and lifts | outside |
| hinge | CUTAWAY: half-section (lathe 0..pi) of the neck and lid. The glass section is drawn opaque teal, the lid gold. The lid warms, its ring grows radially and the thread gap opens. The chip says GAP EXAGGERATED. | section cut |
| outro | A real-size hair (70 µm) across the cream label for scale, then the lid lifts away | outside |

## Gates
check_pops PASS on all 5 beats. Probe: the hinge PASSes. The label/band and the lid were flagged as "floating" because they are wrapped on the glass or ride on the threads; they are now marked as intended contact, and the re-check follows.

## Known weak points
- The jam reads dark with strong window glints.
- The hair is honest real size, so it is very thin on screen.

## v2 (after the chief's v1 review)
`preflight_v2.jpg`.
- Hinge: the camera pulls back so the lid skirt, neck threads and jar shoulder share one frame. A fixed black reference line marks the cold lid's outer edge; as the lid warms (colour) its ring grows past the line and the thread gap opens. The GAP EXAGGERATED chip now shows from "steel" (start of the hinge).
- Outro: the hair macro is dropped (blank at phone size). A medium shot of the lid rim, then the lid lifts away; the chip "≈ 0.04 mm ≈ HALF A HAIR" shows on "widens".

## v2 gates (re-check)
probe PASS and check_pops PASS on all 5 beats. Chief PASS 1 Dec; the full render is queued after the bridge.

## Engine: hybrid EXCEPTION (chief OK, option A, 1 Dec)
Cycles + OIDN (64 spp) for hook, grip, water and outro (768/1,289 frames, about 60 %); EEVEE for the hinge (opaque section cut, 521 frames).
Reason: the glass jar and jam are the subject. EEVEE cannot refract the double-walled jar + jam: physical glass renders milky white, and an alpha fake loses the neck so the lid floats. See `ab_eevee_cycles.jpg`.
