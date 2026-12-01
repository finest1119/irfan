# Side mirror "objects are closer" preflight v1 (ED 18), backlog #3, CLAIMED Asus 1 Dec

Episode `page3/episodes/2026-12-04-ed-18-side-mirror`, builder `page3/quality/ed_mirror.py` (local), Cycles. Slot: next free after the window.
The stills are CPU Cycles previews at 25 %.

## Fact gate
49 CFR 571.111 S5.4 + NHTSA interpretation (Kesler, Std. 111).
- A US convex passenger mirror has an 889–1,651 mm average radius and must carry the warning in 4.8–6.4 mm letters (said as "about a quarter inch").
- Convex = wider view but smaller images, which are judged as farther away.
- The driver's side is flat (unit magnification).

## Script (self-score 9/10)
- Hook "This mirror shrinks the car behind you on purpose." ends at 3.07 s.
- Pivots: But / So / So. The "You see," hinge is at 42 % with the analogy "like the back of a spoon". No questions, no CTA.
- Voice 47.3 s.

## Beats and cutaway decisions
| Beat | Picture | Cutaway |
|---|---|---|
| hook | From the passenger seat: the convex right mirror with the following SUV small; the warning etched along the lower edge | outside (real Cycles reflection) |
| flat | The driver's flat mirror: the same SUV at true size | outside |
| blind | Top-down: the flat mirror's narrow view cone (orange); a car beside us sits outside it | diagram (no hidden part) |
| hinge | Top-down: the convex mirror's wide cone (teal) grows on "wider" and takes in the hidden car | diagram |
| label | Macro on the 6 mm etched warning letters | outside |
| outro | Back out to the mirror and the A-pillar | outside |

The mirror reflections are rendered (convex cap R = 1.2 m, inside the legal range), not painted.

## Gates
probe PASS and check_pops PASS on all 6 beats.

## Known weak points
- The other cars are the Kenney kit (stylised), seen in the mirrors and the top-down diagram.
- Our own car is an interior hint only (door, sill, A-pillar, dash).

## v2 (after the chief's v1 review)
`preflight_v2.jpg`.
- Kenney cars replaced by a hero car built from the ED ABS sedan shell: bevelled body, wheel arches, panel gaps, glass house with a dark interior, LED headlamps behind clear lenses, grille and number plate, 4 real tyres and rims, metallic PBR paint with clearcoat. Used for our car (red), the follower in both mirrors (silver) and the hidden car (blue).
- Hinge: one clean n-gon cone each (narrow orange FLAT vs wide teal CONVEX, labelled). The teal cone grows on "wider" and takes in the blue car that the orange cone misses.
- Outro: stays in the cabin and ends on the mirror and A-pillar (no floating pole). The hook frames the mirror tighter.
- Gates: probe and check_pops PASS on all 6 beats.

## v2.1 (chief conditional pass)
The grey veil was our own car's side-window glass between the lens and the mirror. The windows are now rolled down in the cabin shots, and the passenger mirror is aimed from the passenger-side lens, so the silver follower sits centred and crisp from f0002. Mini-sheet: `mini_v2_1.jpg` (hook f0002, f0060, label f0060). Queued after the window render.

## Engine: hybrid EXCEPTION (chief OK, option A, 1 Dec)
Cycles + OIDN (64 spp) for hook, flat, label and outro (713/1,419 frames, about 50 %); EEVEE for the blind and hinge top-down diagrams.
Reason: the rendered convex-mirror reflection is the mechanism. EEVEE's screen-space tracing cannot see the car behind the camera (a sphere probe did not capture it), and a planar probe would remove the convex shrink. See `ab_eevee_cycles.jpg`.
