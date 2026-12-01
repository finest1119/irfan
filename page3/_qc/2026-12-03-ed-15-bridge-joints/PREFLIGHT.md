# Bridge expansion joints preflight v1 (ED 15)

Episode `page3/episodes/2026-12-03-ed-15-bridge-joints`, builder `page3/quality/ed_bridge.py` (local), Cycles, Quality v5. Target slot: 3 Dec 06:00 MYT.
The stills are CPU Cycles previews at 25 % (24 samples) because the GPU is busy with the cloudy-ice render. The full render is GPU Cycles at 64 samples.

## Fact gate
CT DOT Section 10, WisDOT Ch 28, NH DOT deck joints (3 agency manuals). Steel expands about 6.5e-6 per °F.
- 1,000 ft x 120 °F swing ≈ 9.4 in, said as "about nine inches".
- Per foot ≈ 0.24 mm, said as "about three sheets of paper".
- 1,000 ft ≈ three 100-yd football fields.
- The dinner plate (10.5 in) stands in for the total.

## Script (SCRIPT-RULES self-score 9/10)
- Hook "This steel bridge grows about nine inches every summer." is one declarative sentence that ends at 2.93 s.
- Pivots: But / So / But / (You see). The "You see," hinge is at 60 % with a human-scale chain (paper sheets, football fields, plate).
- No questions and no watch/look. The ending is a statement.
- Miss: pace 2.8 words/s.
- Voice 43.6 s.

## Beats and cutaway decisions
| Beat | Picture | Cutaway decision |
|---|---|---|
| hook | Winter-to-summer drone along the 4-span plate-girder bridge, landing on the east-end finger joint | outside view: the growth shows as the joint closing |
| setup | East abutment from the river side; amber push arrows on "push" | outside view; the gap at the backwall is visible |
| joint | Finger joint close-up. The rig X-scale (fixed west end) opens the teeth on "winter" and closes them on "summer" (real 0.23 m travel); the sun shifts winter → summer | outside view is the mechanism |
| bearing | Under the deck at the expansion end: girder sole plate + stainless sliding on PTFE / elastomer, with a light under the deck | outside view (the bearing sits in the open under the deck); fixed-end bolts are modelled at the west end |
| hinge | 1 ft steel bar with three fanned sheets of paper → whip to aerial with three football fields beside the bridge → dinner plate at the joint | scale comparison, no hidden part |
| outro | The joint closes again with traffic, pulling back to a wide | – |

## Gates
probe PASS on all 6 beats (min-dist 0.3 m; bearing 0.2 m; macro paper shot 0.15 m). check_pops PASS on all 6 beats. Fixed from v0: road and car heights, combs marked as bolted cantilevers, banks and river on the ground.

## Known weak points
- The trees are procedural blobs and the grass is flat at distance.
- The cars are the Kenney kit (stylised).
- The bearing beat is plain grey blocks; it needs a label to read.
