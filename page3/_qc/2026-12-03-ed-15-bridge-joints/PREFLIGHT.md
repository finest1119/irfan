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

## v2 (after the chief's v1 review)
`preflight_v2.jpg` (the hinge f120/f330 frames are carried over from v1, unchanged).
1. Hook: low shot from the east approach looking back along the deck, with the finger joint in the foreground. Winter at the start: snow on the parapets, banks and fields, and a low, cold blue sun. From 1.0 to 2.1 s the snow melts, the sun warms and climbs, and the teeth go from a wide-open gap (~0.30 m) to nearly closed (~0.07 m) in one move (real 0.23 m travel).
2. Bearing in context: weathered abutment seat, rust-streaked girder flange and web above, 4 anchor bolts with nuts, an orange filled-PTFE pad, polished stainless and the sole plate. A ghost of the start position plus an orange tick mark on the masonry plate. Slide 0.23 m.
3. Ground: leafy_grass PBR plus large dry/dirt patches and lush clumps; worn dirt at the abutments and land piers; gravelly-sand banks with 46 boulders and mossy rocks; rippled water. 420 varied trees (broadleaf, 4 tones, and conifers, 6–24 m) kept at least 36 m from the river and 45 m from the bridge.
4. Cars: they never come near the joint (westbound start mid-bridge and drive away; eastbound stay on the west approach). No close-ups.
5. Weathering: concrete_wall_007 with wear plus vertical water streaks on the abutments, piers and parapets; rust-streaked paint on the girders; grime and rust on the finger plates.
Gates: probe PASS and check_pops PASS on all 6 beats.

## Engine (hybrid rule, 1 Dec)
EEVEE (ray tracing + fast GI, AgX, motion blur, 48 spp) for every beat except the hook. The hook beat is Cycles + OIDN (64 spp), about 8 % of frames. A/B: `ab_eevee_cycles.jpg`.
