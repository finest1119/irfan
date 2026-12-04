# Credits

## Kenney Car Kit (3.1)
- Author: Kenney — https://www.kenney.nl
- Licence: Creative Commons Zero (CC0 1.0), public domain — http://creativecommons.org/publicdomain/zero/1.0/
  (full text: `assets/kenney-car-kit/License.txt`). Credit is not required; we give it anyway.
- Used for: all 3D cars in the explainer videos (`pipeline/blender/scene_lib.py`).
- Kept in the repo: `Models/GLB format/*.glb`, `Models/GLB format/Textures/colormap.png`, `License.txt`
  (the FBX/OBJ copies, `Previews/` and the `.url` shortcuts were removed to keep the repo small).
  `Overview.html` and `Preview.png` (about 170 KB) from the kit are still in the folder; they are optional and can be deleted.

## Poly Haven (v2 look, 23 Nov 2026)
- HDRI `kloofendal_48d_partly_cloudy` (Greg Zaal) and textures `aerial_asphalt_01`, `aerial_grass_rock`,
  `concrete_floor_02` (Rob Tuytel) — https://polyhaven.com
- Licence: CC0 1.0 (public domain) — https://polyhaven.com/license. Files and source URLs: `assets/polyhaven/README.md`
  (folder is gitignored; re-download from the URLs there).
- Anim_lib process-test additions (2 Dec 2026, Irfan approved; `pipeline/quality/library.json`, files under
  `assets/polyhaven/library/`, gitignored): textures farm_soil, muddy_tracks, rocky_trail, excavated_soil_wall (Amal Kumar);
  brown_mud_03, dry_ground_rocks, bitumen, red_dirt_mud_01, brown_brick_02, large_red_bricks (Rob Tuytel); running_track
  (Dimitrios Savva, Rico Cilliers); oriented_strand_board, slumped_mortar_brick (Dimitrios Savva); scuffed_cement (Dario
  Barresi, Dimitrios Savva); concrete_floor_03 (Matterfield, Rob Tuytel); concrete_block_wall (Charlotte Baglioni). Models
  stone_01 (Dario Barresi, Rico Cilliers), sand_rocks_small_01 (Rico Cilliers, Rob Tuytel), namaqualand_stones_01 (Greg Zaal,
  Jenelle van Heerden), rock_07 (Jenelle van Heerden), picke_dirty_01 (Dennis Halbeck), cement_bag (PierreB3D),
  garden_hose_wall_mounted_01 (Kuutti Siitonen), wooden_bucket_02 (James Ray Cock), trowel_01 (Satyaki Mandal). HDRIs
  construction_yard (Sergej Majboroda), hilltop_construction (Greg Zaal). CC0 1.0.
- Calendar asset pack (2 Dec 2026, Irfan approved, cap 30 GB): 1,301 more Poly Haven assets (460 HDRIs, 497 textures,
  344 models) tagged `cal:<group>` in `pipeline/quality/library.json`, files under `assets/polyhaven/library/`
  (gitignored). All CC0 1.0, no attribution required; credited anyway. **Authors per asset are stored in `library.json`
  (`authors` field, 131 authors)**, chiefly Rob Tuytel, Greg Zaal, Dimitrios Savva, Rico Cilliers, Sergej Majboroda,
  Charlotte Baglioni, Jarod Guest, Amal Kumar, Dario Barresi and Jenelle van Heerden. Plan: `pipeline/quality/ASSET-PLAN.md`.

## Montserrat (Page 2 / Windows overlay font, 24 Nov 2026)
- Files: `assets/fonts/Montserrat-Bold.ttf`, `assets/fonts/Montserrat-ExtraBold.ttf` (static TTFs) + `assets/fonts/OFL.txt`.
- Authors: The Montserrat Project Authors (Julieta Ulanovsky et al.) — https://github.com/JulietaUla/Montserrat
  (static TTFs from `fonts/ttf/` at commit `cc8daf2e7085006b9c112542fc82b58afc13521d`, the upstream commit pinned by
  Google Fonts' `ofl/montserrat/METADATA.pb`; Google Fonts' own repo only ships the variable font). `OFL.txt` from
  https://github.com/google/fonts/tree/main/ofl/montserrat.
- Licence: SIL Open Font License 1.1 — bundling/redistribution allowed with the licence text.
- Used for: overlay captions/cards/labels when `OVERLAY_FONT_SET=montserrat` (default on Windows; the Mac/WJH keeps
  Avenir Next) — see `pipeline/platform_cfg.py`.

## Asset manifest
- `assets/manifest.json` lists every gitignored asset (the Poly Haven files above) with URL, size, md5, sha256;
  `python tools/fetch_assets.py` re-downloads missing/changed ones (Windows laptop setup).

## CC0 upgrade for Self-Made Engineer (25 Nov 2026) — `assets/cc0/` (gitignored; list + checksums in `assets/cc0/manifest.json`, re-download with `tools/fetch_cc0.py`)
- Poly Haven (CC0, polyhaven.com): island_tree_02, tree_small_02 (added 25 Nov, session 7), pine_sapling_small, shrub_02/03/04, grass_bermuda_01, grass_medium_02, rock_moss_set_01, rock_07 (1k models); white_planks_clean, grey_roof_01, gravel_road, river_small_rocks, grooved_concrete_driveway, excavated_soil_wall (2k textures).
- Kenney (CC0, kenney.nl): Furniture Kit, Survival Kit, Car Kit.
- Quaternius (CC0, quaternius.com, by @Quaternius; free "Standard" zips from itch.io, added 25 Nov, session 9): Universal Base Characters (Superhero_Male base body, Hair_Beard, Hair_Buzzed, eyes/eyebrows) and Universal Animation Library (UAL1_Standard: Idle_Loop, Walk_Loop retargeted) — Bolts on Page 2 (`page2/blender/characters_s9.py`).

## Oswald (Page 2 / SME thumbnail font, 25 Nov 2026)
- Files: `assets/fonts/Oswald-Bold.ttf`, `assets/fonts/Oswald-SemiBold.ttf` (static instances at wght 700 / 600, cut with fontTools from Google Fonts' variable `ofl/oswald/Oswald[wght].ttf`) + `assets/fonts/Oswald-OFL.txt`.
- Authors: The Oswald Project Authors (Vernon Adams et al.) — https://github.com/googlefonts/OswaldFont
- Licence: SIL Open Font License 1.1 (free for commercial use; may be bundled; may not be sold on its own).

## CC0 gap stock (2 Dec 2026, Irfan approved) — `assets/cc0/{kenney,polypizza,ambientcg}/` (gitignored)
All CC0 1.0 (public domain, https://creativecommons.org/publicdomain/zero/1.0/); credit not required, given anyway.
Need → path map: `pipeline/quality/ASSET-PLAN.md` § Gap stock. Registered in `assets/cc0/manifest.json`. Run `python3 tools/fetch_cc0.py` to restore the stock.
- **Kenney** (kenney.nl, licence https://kenney.nl/support + `License.txt` in each pack): City Kit (Roads) → `assets/cc0/kenney/city-kit-roads/` (traffic lights, road/highway signs, street lights, electricity poles, construction barriers). [City Kit (Commercial)](https://kenney.nl/assets/city-kit-commercial), [City Kit (Industrial)](https://kenney.nl/assets/city-kit-industrial) and [Train Kit](https://kenney.nl/assets/train-kit) are under `assets/cc0/kenney/` in their matching slug folders.
- **Poly Pizza** (poly.pizza; only models whose own page says "CC0 1.0"; each folder `assets/cc0/polypizza/<id>/` has `SOURCE.txt` with model URL, creator, licence). Creators: **Quaternius** (cars, SUV, taxi, police car, pickup, truck, high-speed train front, passenger carriage, locomotive, cargo train front/wagon/container, phone, washing machine, fridges, traffic lights, arrow sign, solar panels, palm trees, bamboo); **Kay Lousberg** (car hatchback, traffic lights, road bits, wind turbine); **MilkAndBanana** (rice cooker, refrigerator); **kazuma** (helicopter); **AliceCassie** (cartoony motorcycle); **smallbigsquare** (smartphone); **CreativeTrio** (stop sign shield); **michu** (flat solar panel).
- **ambientCG** (ambientcg.com, licence https://docs.ambientcg.com/license/), 2K-JPG PBR sets in `assets/cc0/ambientcg/<AssetId>/`: CorrugatedSteel005, CorrugatedSteel007A, CorrugatedSteel002, Metal055B (zinc/corrugated roofing), Plastic010, Plastic006, Fabric048 (tarpaulin/plastic sheet stand-ins), Asphalt025B, Asphalt025C, Ground050 (wet road, mud puddle), Leaking019C, Leaking013A (rain drip decals), Bark004 (smooth bark, rubber-tree stand-in).
- Quaternius packs on quaternius.com (e.g. Public Transport, Modular Train) are CC0 but download only via Google Drive/itch.io, which were not allowed hosts; Quaternius models were taken from Poly Pizza instead.

### Everyday Decoded · Pool Pop G2 revision

- The forty linked sedan meshes on the balance use [Car A, Poly Pizza](https://poly.pizza/m/unqqkULtRU), CC0. The production rotates the stock mesh to show its wheelbase and changes the body enamel. Windows, wheels and lamps use the model materials.
- The pump operators use [Universal Base Characters, Quaternius](https://quaternius.itch.io/universal-base-characters), Standard edition, CC0. The rain clothing, hood, hose and wrist contacts are episode adaptations. The torso and head motion is retargeted from Adobe Mixamo’s local skinless `Idle.fbx`, licensed for use in the rendered production.
- The daylight and storm skies use Poly Haven’s [Kloofendal partly cloudy](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) and [Approaching Storm](https://polyhaven.com/a/approaching_storm), CC0. Lawn, sand and finishing materials use the CC0 Poly Haven assets `leafy_grass`, `coast_sand_01`, `concrete_floor_01`, `grooved_concrete_driveway`, `excavated_soil_wall`, `brown_mud_leaves_01`, `blue_floor_tiles_01`, `white_plaster_02`, `painted_plaster_wall` and `clay_roof_tiles_02`.
- Yard palms use Poly Pizza’s CC0 [Palm A](https://poly.pizza/m/DsrrAYmucG), [Palm B](https://poly.pizza/m/P0tgwyXBgr) and [Palm C](https://poly.pizza/m/nr1B5DbICA).
