# Cloudy ice preflight v1 (ED 14)

Episode `page3/episodes/2026-12-02-ed-14-cloudy-ice`, builder `page3/quality/ed_ice.py` (local), EEVEE, Quality v5. Target slot: 2 Dec 09:00 MYT.

## Fact gate
Purdue MSE, Illinois Physics Van and America's Test Kitchen (3 sources): dissolved air is rejected by the freezing front. A tray freezes from all sides, so the air is trapped in the centre. An open insulated cooler freezes top-down, so the cloud ends up in the bottom layer, which is cut off. Boiling alone does not make the ice clear. Minerals are left out (minor).

## Script (SCRIPT-RULES self-score 9/10)
- Hook "This cube froze crystal clear right next to a cloudy one." is one declarative sentence that ends at 3.65 s.
- 4 But/So pivots. "You see," hinge at 54 % with a sweeping analogy. No narrator questions and no "watch/look". The ending is a statement that echoes the hook.
- Miss: pace 2.74 words/s (rule 9).
- Voice 49.19 s, 135 words, alignment 95–100 %.

## Beats
| Beat | Picture | Camera marks |
|---|---|---|
| hook | Cloudy tray cube and clear cube on a marble counter | slide L to R, 3 marks |
| cloud | Macro around the white core and clear edges | 3 marks |
| boil | Kettle pours into a slate tray; the tray cubes are still cloudy | 3 marks |
| cooler | X-ray cooler (lid off): ice grows down from the top, bubbles herded to a bottom cloudy layer | 4 marks |
| hinge (cutaway) | Side-by-side sections. Tray: 4 ice bands grow inward and bubbles end in the centre. Cooler: insulated walls, ice from the top, bubbles end in the bottom layer. Teal heat-loss arrows. | 6 marks |
| outro | Clear block on a board; the cloudy bottom slab slides off | 3 marks |

## Gates
- probe (every 6, min-dist 0.03 m for tabletop macro): PASS on all 6 beats.
- check_pops: PASS on all 6 beats.

## Known weak points
- In EEVEE the ice reads frosted, not glassy (alpha/fresnel material; refraction gave chrome mirrors).
- The kettle is large in the boil end frame.
- Low water/ice contrast in the cooler.
