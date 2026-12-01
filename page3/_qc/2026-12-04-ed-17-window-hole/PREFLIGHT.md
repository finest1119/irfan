# Airplane window hole preflight v1 (ED 17), backlog #2, CLAIMED Asus 1 Dec

Episode `page3/episodes/2026-12-04-ed-17-window-hole`, builder `page3/quality/ed_window.py` (local), Cycles. Slot: next free after the jar.
The stills are CPU Cycles previews at 25 %.

## Fact gate
Gizmodo interview with GKN Aerospace's Director of Technology (primary), Fortune 2015, GlobalAir.
- Panes: outer = structural, middle = fail-safe, inner = scratch pane.
- The breather hole is in the middle pane. It lets cabin pressure act on the outer pane only, keeping the middle pane rested as the backup, and it lets moisture out so the window doesn't fog.
- No psi number is stated.

## Script (self-score 9/10)
- Hook "This airplane window has a tiny hole drilled on purpose." ends at 3.1 s.
- "You see," hinge at 40.7 % with the analogy "like a spare tire you never drive on".
- Pivots: But / So / So. A consequence beat (the outer pane cracks, the middle pane takes over) was added.
- Voice 48.6 s.

## Beats and cutaway decisions
| Beat | Picture | Cutaway |
|---|---|---|
| hook | From the seat: clouds and wing through the window, pushing in to the hole ring | outside |
| panes | CUTAWAY: exploded 3/4 view; the three panes slide apart. Inner clear, middle green rim, outer blue rim. | exploded |
| pressure | Cabin air dots; amber arrows push outward | exploded |
| hinge | Air flows through the hole into the gap (teal arrow); the load arrows sit on the outer pane | exploded |
| backup | The outer pane cracks (white crack lines); the arrows move to the middle pane | exploded |
| fog | A fog sheet in the gap clears as moisture beads leave through the hole | exploded |
| outro | Hole close-up, pulling back to the clouds and wing | outside |

## Gates
probe PASS and check_pops PASS on all 7 beats.

## Known weak points
- The wing is a simple bevelled slab.
- The outside sky is pale, high-altitude haze.

## v2 (after the chief's v1 review)
`preflight_v2.jpg`. The hook and outro are unchanged (kept, per the chief).
- Mechanism beats are now a TRUE SECTION of the cabin wall, cut vertically through the breather hole (cutlib bisect, plane x = 0): trim panel, foil-faced insulation blanket (yellow core on the cut), fuselage frame and stringers, the three panes (pulled slightly apart toward the cabin on "three"), seal and skin. Daylight through the window; warm cove light and fill. Seat-back edge in the cabin.
- Particles are gone: a few teal flow streaks go from the cabin, through the hole, into the gap (hinge); white streaks run back out (fog).
- Fog: 900 condensation beads on the outer pane's inner face plus a light haze; they clear on "out". They read faintly at 25 % preview.
- Gates: probe and check_pops PASS on all 7 beats.

## v2.1 (chief conditional pass)
- Flow: three thin, tapered (NURBS radius taper), 60 % alpha teal streaks run parallel cabin → hole → gap, with no branching. The fog beat runs the same path in reverse in white.
- Fog: 2,600 rough-glass beads (0.6–2.2 mm) + an 82 % frosted haze on the outer pane's inner face, clearing on "out".
- Contrast: sky background 0.22; warm cove light (70 W, 2,700 K-ish) on the trim; darker trim and inner-pane cut faces; deeper green and blue pane edges.
- Gates: probe and check_pops PASS. The full render is queued after the jar.

## Engine (hybrid rule, 1 Dec)
EEVEE (ray tracing + fast GI, AgX, motion blur, 48 spp) for every beat except the hook. The hook beat is Cycles + OIDN (64 spp), about 8 % of frames. A/B: `ab_eevee_cycles.jpg`.
