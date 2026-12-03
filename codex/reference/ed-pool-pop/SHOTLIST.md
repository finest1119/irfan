# ED "Pool Pop": G1 shot list

**2026-12-03 MYT · Job L.** S07 gains 41 frames of visible spray (f457–532). The nearest non-process holds donate 23 frames from S03 (102 → 79) and 18 from S18 (53 → 35). Total 2,340 frames.

**2026-12-03 MYT · Job M.** Blender build uses the approved 30 fps picture clock below. Sadaltager synthesis stopped on Gemini HTTP 403 (billing) before line 1. These ranges remain provisional pending recorded word timings. S07 retains 75 full spray intervals. The hook carries the illustration label.

**2026-12-03 MYT · Recorded VO conform.** 73.540 s, 2,237 pictures at 30 fps including 1.027 s of tail. Half-open shot and engine ranges; gate declarations use inclusive endpoints.

## A. World, look, continuity

- **Set:** two side-by-side Florida backyards on one diorama block. **Hero** yard left, **neighbour** yard right, low tan stucco garden wall between, stucco ranch houses with barrel-tile roofs behind, three palms, St. Augustine lawn. The **front face of the block is a permanent clean section cut** (`pipeline/cutaway/cutlib.py`): grass, dark topsoil, pale tan sand, a blue-tinted **groundwater band** with a wet sheen. Because the cut is always there, groundwater changes are animated, never swapped.
- **Water-table marker:** a thin white survey stake in the section with 1-ft ticks. Lines 5, 7 and 9 use the **same marker height ("load") and the same test camera**.
- **Popped-pool pose (locks across S01, S19 end, S25, S28–S29):** neighbour's shell rim **36 in (kitchen-counter) above the lawn** at the deep end, 4° tilt toward the house, shallow end 20 in up, cracked deck pavers tipped outward, sand skirt and puddles round the base. Hero pool beside it level and full.
- **Look:** day = saturated blue sky with crisp cumulus, warm sun, strong shadows; storm = grey-green overcast, wind-bent palms, rain sheets; post-storm morning = washed blue sky, wet sheen, palm fronds on the lawn. Pool water bright turquoise; groundwater in section blue-grey; seep water in the hole sandy brown.
- **"3D illustration" label:** packed compositing overlay on S01–S02 (f0–116) and continuously from the start of line 10 (f999) through the last picture (f2236).
- **Characters:** builders (S06–S07, S09; hands only at the valve), neighbour in a poncho (S17), hero in a rain jacket (S27). A rigged human with Mixamo anims from `assets/mixamo/anims/` (stock check), no faces close.
- **Camera:** one continuous camera, 35–50 mm, motivated blur whips, a new mark every 2.5–3.5 s, no still run over 1.5 s, two textured depth layers in every held frame. **Test cam (S08, S12, S15):** identical slow lateral dolly 40 mm, left→right 0.6 m over the shot, same height and target. A slow move, not a locked camera.
- **Engine:** EEVEE (AgX, RT/GI on, motion blur on for whips, 32–64 spp). **Cycles (denoised), cut-to-cut on whips:**
  - **C1 = f1716–1754** (beach ball release + splash, from W6 end to W7 start), **38 fr**
  - **C2 = f1930–2043** (coping/skimmer close-up, level lowering, from W8 end to W10 start), **113 fr**
  - **Total 151 / 2237 = 6.75 %** (≤10 %).

## B. Shot list

Columns: shot | script line | ours s (frames) | shows | camera + transition **in** | motion / animation (spec in §C for P-rows) | cutaway | assets (PH = Poly Haven, KC = Kenney CC0, R = reuse) | eng.
P = process shot. **Swap** = hide/show state change and what hides it.

| Shot | Line | Ours s (frames) | Shows | Camera + transition in | Motion / animation | Cutaway | Assets | Eng |
|---|---|---|---|---|---|---|---|---|
| **S01** | 1 | 0.00–2.03 (0–61) | Post-storm morning. Neighbour's shell 36 in out of the lawn, tilted, deck cracked; hero pool level and full beside it | Opens on a high 3/4 wide, eased crane down, 35 mm | Wet-sheen drips off the raised rim, palm sway, pool ripples | No: outside view is the point (the contrast) | PH sky `kloofendal_48d_partly_cloudy_puresky`; PH palms `palm_tree_a–c`; build pools, deck, wall, houses | EEVEE |
| **S02** | 1 | 2.03–3.90 (61–117) | Push between the pools at counter height; sand skirt and the shell's exposed underside, level pool at frame left | Continuous push, 35→45 mm. **Out: W1 whip f112–122** | Sand trickles off the shell lip, water drips | No (same) | as S01; ACG `Ground050` puddles | EEVEE |
| **S03** | 2 | 3.90–5.97 (117–179) | Hero yard months earlier: plain sunny lawn. Camera drops along the section face: sand, groundwater band ~3 ft under grass, stake ticks | Out of W1; eased crane down the cut face, 40 mm. **Swap at W1:** post-storm → pre-build (pools, deck gone; neighbour pool with cover; sky) | Groundwater sheen shimmer, grass sway | **CUTAWAY A** groundwater section (cutlib) | PH sky; PH sand (`cal:nature-water`, e.g. `coast_sand_rocks_02`); build section block | EEVEE |
| **S04 P** | 2→3 | 5.97–8.00 (179–240) | Excavator bites the lawn, hole deepens in section toward the water band | Continuous; tracks the bucket, 40 mm | **remove/dig**, bucket cycles, spoil pile grows | CUTAWAY A | R `build_excavator`/`ik` (Hill Fridge `page3/quality/ed_hill_fridge.py`); build spoil | EEVEE |
| **S05 P** | 3 | 8.00–10.17 (240–305) | Hole floor darkens, water beads up through sand and pools, rises ~1.5 ft from the bottom | Slow push down into the hole, 45 mm. **Out: W1b f300–310** | **flow/groundwater_seep → flow/liquid_level** | CUTAWAY A (seep seen in section) | build seep water (brown) | EEVEE |
| **S06 P** | 4 | 10.17–12.73 (305–382) | Wellpoint risers ring the hole, header pipe to a pump; pump runs, discharge jets to the street; water in hole drops, groundwater band in section draws down in a cone | Out of W1b; orbit right, 40 mm. **Swap at W1b:** excavator out, wellpoints/header/pump in. **Out: W2a f377–387** | **machine/pump** + **flow/groundwater_level** (drawdown) + **flow/liquid_level** (drain) | CUTAWAY A (cone of depression in section) | build pump, risers, header, hose | EEVEE |
| **S07 P** | 4 | 12.73–15.60 (382–468) | Dry hole with rebar cage; shotcrete nozzle sprays, wall coat thickens over the steel | Out of W2a; push on nozzle, 45 mm. **Swap at W2a:** rebar cage + crew in. **Out: W2 f462–474** | **build/shotcrete_coat**; drawdown finishes f400 | No: outside view shows the pour | build rebar, nozzle; PH concrete (`cal:industrial-transport`) | EEVEE |
| **S08 P** | 5 | 15.60–18.63 (468–559) | Finished empty shell in section; pumps off, groundwater band climbs back up the walls to the marker; shell lifts ~2 in and rocks like a boat, sand trickles into the gap | Out of W2; **test cam**. **Swap at W2:** crew, rebar, pumps out; shell finished/cured | **flow/groundwater_level** (recover) + **rigid/uplift** (lift + rock) | CUTAWAY A (gap under the floor) | build shell, coping | EEVEE |
| **S09 P** | 6 | 18.63–19.97 (559–599) | Deepest floor point: gloved hands seat a hydrostatic relief valve in the main-drain pot; section under the floor shows groundwater against the flap | Continuous push down from test cam to the valve, 50 mm | **flow/valve_flap** (seat + first lift) | **CUTAWAY B** valve section (cutlib) | build valve, drain pot; Mixamo hands | EEVEE |
| **S10 P** | 6 | 19.97–22.50 (599–675) | Flap lifts, groundwater trickles in, inside water rises a few inches; shell settles back onto the sand | Pull back up to a 3/4 section, 40 mm | **flow/valve_flap** + **flow/liquid_level** + **rigid/uplift** (settle) | CUTAWAY B → A | as S09 | EEVEE |
| **S11 P** | 7 | 22.50–23.83 (675–715) | Valve macro in section: sand grains pack round the grate, flap twitches, then sticks shut | Continuous push to macro, 50 mm | **flow/sand_clog** | CUTAWAY B | build sand grains (instanced) | EEVEE |
| **S12 P** | 7 | 23.83–26.60 (715–798) | **Visible failed fix.** Same marker height; shell creeps up 1 in, gap opens, stake tick shows +1 in | Pull back to **test cam** (same move as S08). **Out: W3 f792–803** | **rigid/uplift** (creep) + sand trickle | CUTAWAY A | as S08 | EEVEE |
| **S13 P** | 8 | 26.60–28.63 (798–859) | X-ray floor; under the valve a 2×2 ft box, gravel pours in, fabric holds the sand back | Out of W3; high 3/4 over the floor, 45 mm. **Swap at W3:** packed valve → open box dug under the valve, floor x-ray at 30 % alpha | **fill/gravel_pour** | CUTAWAY B (x-ray) | build gravel (procedural), filter fabric | EEVEE |
| **S14 P** | 8 | 28.63–29.80 (859–894) | Valve set into the gravel; floor x-ray fades back to solid concrete | Slow push, 45 mm | **flow/valve_flap** (seat) + **fx/xray_fade** | CUTAWAY B → closes | as S13 | EEVEE |
| **S15 P** | 9 | 29.80–33.30 (894–999) | **Retest, same load, same camera scale.** Groundwater climbs to the same marker, flap lifts, water seeps in through gravel, shell stays put; stake tick holds at 0 | Pull back to **test cam** (same move). **Out: W4 f993–1006** | **flow/groundwater_level** + **flow/valve_flap** + **rigid/uplift** (amplitude 0, micro-settle) | CUTAWAY A+B | as S08, S13 | EEVEE |
| **S16 P** | 10 | 33.30–36.93 (999–1108) | Both finished yards, both pools full. Sky turns to storm, rain begins, palms bend; groundwater band in section climbs toward the grass | Out of W4; wide crane, 35 mm. **Swap at W4:** build site → finished yards, deck, wall, neighbour pool. Label on (overlay) | **weather/storm_sky** + **weather/rain** + **flow/groundwater_level** | CUTAWAY A | PH `approaching_storm`; PH palms | EEVEE |
| **S17 P** | 11 | 36.93–40.20 (1108–1206) | Neighbour in poncho drops a submersible pump in his pool; hose to the street; his level falls to an empty shell | Track right past the wall onto his yard, 40 mm. **Out: O1 f1200–1212** (dive into the deck edge/soil) | **machine/pump** + **flow/liquid_level** (drain) | No: draining is visible from outside | build pump, hose; Mixamo kneel/idle | EEVEE |
| **S18** | 12 | 40.20–41.43 (1206–1243) | Under his floor: his old valve set in bare sand, packed solid; groundwater presses, flap won't lift | Out of O1 inside the section; slow push, 50 mm. **Out: O2 f1238–1248** (rise through soil) | Flap jitter (sand_clog end state), groundwater shimmer | **CUTAWAY D** neighbour valve (cutlib) | as S11 | EEVEE |
| **S19 P** | 12 | 41.43–44.67 (1243–1340) | His empty shell heaves up to 36 in with overshoot and settle; deck pavers crack and tip, sand and water spill into the gap | Out of O2; low wide 3/4, rising with the shell, 35 mm | **rigid/uplift** (heave) + **break/crack** | CUTAWAY A (gap and sand fill in section) | build pavers (fracture); ACG `Ground050` | EEVEE |
| **S20 P** | 13 | 44.67–47.60 (1340–1428) | Deck and soil fade to x-ray; groundwater band 5 ft up the walls; pressure arrows grow under the floor, longer with depth | Continuous slow orbit, 40 mm | **fx/xray_fade** + **fx/pressure_arrows** | **CUTAWAY C** x-ray (cutlib) | build arrows (emission) | EEVEE |
| **S21 P** | 13 | 47.60–49.87 (1428–1496) | Arrows merge into one big up-arrow; "≈ 80 tons" tag | Push to the floor, 45 mm. **Out: W5 f1491–1503** | **fx/pressure_arrows** (merge) | CUTAWAY C | as S20 | EEVEE |
| **S22 P** | 14 | 49.87–53.90 (1496–1617) | Insert: big balance scale on the lawn. Left pan: 40 small cars drop in, staggered. Right pan: a clear block of pool water. Beam levels | Out of W5; slow push, 45 mm. **Swap at W5:** yard → scale insert | **rigid/stack_drop** + **rigid/balance_beam** | No: abstract insert | KC car-kit cars; build scale, water block | EEVEE |
| **S23 P** | 15 | 53.90–57.03 (1617–1711) | Water block drains out its base; beam tips, cars side drops | Slow drift, 45 mm. **Out: W6 f1706–1716** | **flow/liquid_level** (drain) + **rigid/balance_beam** | No (abstract) | as S22 | EEVEE |
| **S24 P** | 15 | 57.03–58.63 (1711–1759) | Underwater in the hero pool, a beach ball held down is released, shoots up and leaps clear with a splash | Out of W6; underwater wide, tilt up with the ball, 35 mm. **Swap at W6:** scale → pool underwater. **Out: W7 f1754–1763** | **rigid/buoyancy_pop** + splash | No: buoyancy reads from the ball | build beach ball | **Cycles C1 1716–1754** |
| **S25** | 16 | 58.63–62.17 (1759–1865) | Storm, both yards: neighbour's shell up at 36 in, hero's full pool level; under hero floor up-arrows matched by down-arrows of water weight | Out of W7; dolly left along the wall from the popped shell to the hero pool, 40 mm (two marks) | Rain, ripples, arrows pulse; groundwater high | CUTAWAY A+C | as S16, S20 | EEVEE |
| **S26 P** | 17 | 62.17–64.17 (1865–1925) | Hero coping: rain rings, water climbs the last inch to the coping lip | Push down to the coping, 50 mm. **Out: W8 f1921–1930** | **flow/liquid_level** (rise) + **weather/rain** (ripples) | No: level visible at the edge | build coping, tile line | EEVEE |
| **S27 P** | 18 | 64.17–68.30 (1925–2049) | Hero lowers the pool ~1 ft with a pump; level slides down the tile, stops just above the skimmer mouth; tape mark on the tile | Out of W8; macro on tile line, slow track to the skimmer, 50 mm (two marks). **Out: W10 f2043–2055** | **machine/pump** + **flow/liquid_level** (drain) | No: level on tile is visible | build skimmer, tape | **Cycles C2 1930–2043** |
| **S28** | 19 | 68.30–71.43 (2049–2143) | Post-storm morning, back to the hook view; a faint kitchen-counter outline fades in beside the 36-in rim | Out of W10; crane up and back toward the S01 framing, 35 mm. **Swap at W10:** storm → clear morning, rain off, fronds and puddles | Counter outline alpha 0→0.6 (continuous), drips, palm sway | No (same as S01) | as S01 | EEVEE |
| **S29** | 19 | 71.43–74.57 (2143–2237) | Hold on the two pools: one counter-high, one level; label stays | Slow push in, 35→40 mm, no still run >1.5 s | Water sparkle, palm sway | No | as S01 | EEVEE |

## C. Animation spec per process shot (Animation SOP)

Floors from REF-PACK §2 at 30 fps. Stages = progress p at 0/25/50/75/100 %. Every driver is eased (Bezier, no CONSTANT keys).

| Shot | Driver (0→1), frames | 0 / 25 / 50 / 75 / 100 % | Tool–material contact | Debris / secondary | Dur (floor) | Module |
|---|---|---|---|---|---|---|
| S04 | `dig_p` f179–240 | flat lawn / turf cut, 1 ft / 3 ft, sand face / 5 ft, wet sand at band / 6 ft floor at band | Bucket teeth = boolean cutter; soil removed on the contact frame | Clods with gravity, spoil-pile growth, boom sway, track bounce | 61 fr | remove/dig |
| S05 | `seep_p` f240–305 | dry floor / dark wet patches / beads + rivulets / pooled film / 1.5 ft brown water | Groundwater band meets the floor plane (no tool) | Sand grains sinking, surface bubbles, side-wall slough | 65 fr | flow/groundwater_seep, flow/liquid_level |
| S06 | `pump_p` f310–468; `draw_p` f310–400 | idle / engine start, jets / band −1 ft, hole water ½ / −2 ft, puddles / dry floor, cone set | Riser tips draw water at the band (cone centred on each riser) | Engine vibration, hose recoil, discharge splash, mud sheen fading | 158 fr, 90 fr | machine/pump, flow/groundwater_level, flow/liquid_level |
| S07 | `coat_p` f387–462 | bare steel / 1 wall 50 % / 2 walls / floor / full coat | Nozzle spray cone hits the wall; coat thickness grows at the hit point | Rebound spatter, hose whip, mist | 75 fr | build/shotcrete_coat |
| S08 | `gw_p` f474–549; `lift_p` f483–559 | band low / ¼ back / at floor / mid-wall / at marker; shell 0 → 2 in + rock ±1.5° | Groundwater meets the shell underside | Sand trickle into the gap, coping dust, water sheen line | 75 fr, 76 fr | flow/groundwater_level, rigid/uplift |
| S09 | `seat_p` f559–599 | valve above pot / aligned / threaded in / seated / flap first lift | Gloved hand → valve body; valve → pot thread | Hand follow-through, grit fall | 40 fr | flow/valve_flap |
| S10 | `flow_p` f599–675 | flap shut / open, trickle / 2 in inside / 4 in / shell settled | Groundwater through flap into shell | Trickle stream, ripples, shell settle overshoot | 76 fr | flow/valve_flap, flow/liquid_level, rigid/uplift |
| S11 | `clog_p` f675–715 | clean grate / grains collect / grate half packed / flap twitch / packed, shut | Sand grains contact grate and lodge | Grain drift, flap twitch damped | 40 fr | flow/sand_clog |
| S12 | `creep_p` f715–792 | 0 in / ¼ / ½ / ¾ / 1 in up, gap open | Groundwater against underside; stake tick | Sand trickle, coping crumb | 77 fr | rigid/uplift |
| S13 | `grav_p` f803–859 | empty box, fabric / ¼ full / ½ / ¾ / full, levelled | Gravel stream lands on the pile; pile grows at landing point | Rigid-body pebbles bounce, dust puff | 56 fr | fill/gravel_pour |
| S14 | `set_p` f859–894; `xray_p` 1→0 | valve above / in gravel / seated / x-ray 50 % / solid floor | Valve base → gravel | Gravel settle, tiny dust | 35 fr | flow/valve_flap, fx/xray_fade |
| S15 | `gw_p` f906–993 | band low / ¼ / ½ / ¾ / at the same marker; flap opens at 50 %; shell 0 in throughout | Groundwater through gravel into flap | Clear trickle, ripples, micro-settle ≤2 mm | 87 fr | flow/groundwater_level, flow/valve_flap, rigid/uplift |
| S16 | `sky_p` f1006–1088; `rain_p` f1010–1066; `gw_p` f1032–1108 | sun / grey / dark green-grey / rain sheets / full storm; band 3 ft → 1 ft below grass | Raindrops hit pool and lawn (ripple spawn at hit) | Palm bend + recoil, deck chair slide, splash crowns | 82 fr, 56 fr, 76 fr | weather/storm_sky, weather/rain, flow/groundwater_level |
| S17 | `drain_p` f1108–1200 | full / ¾ / ½ / ¼ / empty floor | Pump intake at floor; hose jet at the street | Hose recoil, ripples to the pump, wet tile line | 92 fr | machine/pump, flow/liquid_level |
| S19 | `heave_p` f1248–1340; `crack_p` f1270–1340 | 0 / 9 in / 20 in / 33 in / 36 in after overshoot 39→36; cracks: hairline / 3 / 6 branches / pavers tip / spill | Shell coping edge → deck pavers (crack starts at the contact line on the same frame) | Paver rigid bodies, sand cascade into the gap, water spurts, pipe snaps | 92 fr, 70 fr | rigid/uplift, break/crack |
| S20 | `xray_p` f1340–1368; `arrow_p` f1358–1428 | solid / soil 50 % / x-ray / arrows ½ length / arrows full, deeper = longer | Arrow bases on the floor underside | Arrow pulse, groundwater shimmer | 28 fr, 70 fr | fx/xray_fade, fx/pressure_arrows |
| S21 | `merge_p` f1428–1486 | many arrows / converge / half merged / one arrow / tag "≈ 80 tons" | Arrows into the floor centre | Arrow overshoot | 58 fr | fx/pressure_arrows |
| S22 | `stack_p` f1503–1596; `beam_p` f1548–1608 | 0 cars / 10 / 20 / 30 / 40 cars, beam level | Each car lands on the pile (contact, settle) | Car bounce, beam wobble, pan sway | 93 fr, 60 fr | rigid/stack_drop, rigid/balance_beam |
| S23 | `drain_p` f1617–1708; `beam_p` f1649–1708 | full block / ¾ / ½ / ¼ / empty, beam tipped | Water exits the base outlet | Outflow splash, beam overshoot, car shuffle | 91 fr, 59 fr | flow/liquid_level, rigid/balance_beam |
| S24 | `pop_p` f1719–1752 | held / released / mid-rise / breaching / airborne, splash | Hand releases ball; ball breaks the surface | Bubbles, splash crown, ripples, spin | 33 fr | rigid/buoyancy_pop |
| S26 | `rise_p` f1865–1921 | 2 in below lip / 1½ / 1 / ½ / at lip, rain rings | Rain drops → water surface | Rain rings, spill onto coping at 100 % | 56 fr | flow/liquid_level, weather/rain |
| S27 | `drain_p` f1934–2024; `pump_p` f1930–2043 | at lip / 3 in down / 6 in / 9 in / 12 in, stops above skimmer mouth | Pump intake; level line on the tile | Wet band on tile, hose recoil, rain rings | 90 fr, 113 fr | machine/pump, flow/liquid_level |


## D. Hide/show swaps (all inside a whip or occluder)

| Swap | Range | What changes |
|---|---|---|
| W1 | f112–122 | Post-storm → pre-build sunny lawn (pools, deck out; neighbour pool covered; sky) |
| W1b | f300–310 | Excavator out; wellpoints, header, pump in |
| W2a | f377–387 | Rebar cage + shotcrete crew in |
| W2 | f462–474 | Crew, rebar, pumps out; shell finished and cured |
| W3 | f792–803 | Packed valve → open box under the valve; floor x-ray 30 % |
| W4 | f993–1006 | Build site → finished yards, deck, wall, neighbour pool; label overlay fades in |
| O1 / O2 | f1200–1212 / f1238–1248 | Camera dives into the deck-edge soil and rises out (no object swap; hides camera jump) |
| W5 | f1491–1503 | Yard → scale insert |
| W6 | f1706–1716 | Scale → underwater pool with beach ball |
| W7 | f1754–1763 | Underwater → storm yards (popped shell at 36 in) |
| W8 | f1921–1930 | Framing only (into the coping close-up) |
| W10 | f2043–2055 | Storm → clear morning: rain off, sky, fronds, puddles |

Continuous (no swap): x-ray fades (S14, S20), counter outline (S28), label (overlay).

```json
{"cuts":[1716,1754,1930,2043],"whips":[[112,122],[300,310],[377,387],[462,474],[792,803],[993,1006],[1491,1503],[1706,1716],[1754,1763],[1921,1930],[2043,2055]],"occluded":[[1200,1212],[1238,1248]],"process_shots":[[179,240,"remove/dig"],[240,305,"flow/groundwater_seep"],[310,400,"flow/groundwater_level"],[310,468,"machine/pump"],[387,462,"build/shotcrete_coat"],[483,559,"rigid/uplift"],[559,599,"flow/valve_flap"],[599,675,"flow/liquid_level"],[675,715,"flow/sand_clog"],[715,792,"rigid/uplift"],[803,859,"fill/gravel_pour"],[859,894,"fx/xray_fade"],[906,993,"flow/groundwater_level"],[1006,1088,"weather/storm_sky"],[1010,1066,"weather/rain"],[1108,1200,"flow/liquid_level"],[1248,1340,"rigid/uplift"],[1270,1340,"break/crack"],[1358,1486,"fx/pressure_arrows"],[1503,1596,"rigid/stack_drop"],[1617,1708,"flow/liquid_level"],[1719,1752,"rigid/buoyancy_pop"],[1865,1921,"flow/liquid_level"],[1934,2024,"flow/liquid_level"]]}
```
The four render-engine cuts match the continuous camera on whip edges. Cycles frame ranges are start-inclusive, end-exclusive: `[[1716,1754],[1930,2043]]`, both bounded by whip edges (W6 end → W7 start; W8 end → W10 start).

## E. Modules needed (`pipeline/blender/anim_lib/`, library v1: all 18 built)

| Module | Used in | Status |
|---|---|---|
| remove/dig | S04 | built, chief 3c PASS 3 Dec |
| flow/groundwater_seep | S05 | built, chief 3c PASS 3 Dec |
| flow/liquid_level | S05, S06, S10, S17, S23, S26, S27 | built, chief 3c PASS 3 Dec |
| flow/groundwater_level | S06, S08, S15, S16 (section band + drawdown cone) | built, chief 3c PASS 3 Dec |
| machine/pump | S06, S17, S27 | built, chief 3c PASS 3 Dec |
| build/shotcrete_coat | S07 | built, chief 3c PASS 3 Dec |
| rigid/uplift | S08, S10, S12, S15, S19 | built, chief 3c PASS 3 Dec |
| flow/valve_flap | S09, S10, S14, S15 | built, chief 3c PASS 3 Dec |
| flow/sand_clog | S11, S18 | built, chief 3c PASS 3 Dec |
| fill/gravel_pour | S13 | built, chief 3c PASS 3 Dec |
| fx/xray_fade | S14, S20 (wraps cutlib) | built, chief 3c PASS 3 Dec |
| weather/storm_sky (sky lerp + wind sway) | S16 | built, chief 3c PASS 3 Dec |
| weather/rain (onset + surface ripples) | S16, S25, S26, S27 | built, chief 3c PASS 3 Dec |
| break/crack | S19 | built, chief 3c PASS 3 Dec |
| fx/pressure_arrows | S20, S21, S25 | built, chief 3c PASS 3 Dec |
| rigid/stack_drop | S22 | built, chief 3c PASS 3 Dec |
| rigid/balance_beam | S22, S23 | built, chief 3c PASS 3 Dec |
| rigid/buoyancy_pop | S24 | built, chief 3c PASS 3 Dec |

Build order (riskiest first): rigid/uplift + break/crack (S19), flow/groundwater_level + seep (S05/S06), flow/liquid_level (seven shots). Each is tested alone (low-res clip + 4 fps strip vs REF-PACK) before any episode builder uses it.
