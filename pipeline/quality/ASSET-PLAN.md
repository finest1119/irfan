# Poly Haven calendar asset plan (2 Dec 2026, Irfan approved, cap 30 GB)

Source of needs: `codex/calendar-30/{ED,DBT,KBD,SME}.csv` (330 rows) and `codex/TOPIC-BACKLOG.md`.
Picked from api.polyhaven.com by keyword match on name/tags/categories, ranked by Poly Haven download count,
skipping anything already in `library.json` and off-brand sets (moon/space, weapons, churches/castles, ornate/Victorian,
statues). Full list = `library.json` entries tagged `cal:<group>` (first tag = best-fit group, further `cal:*` tags =
other groups it also serves). Textures 2k JPG (diff, nor_gl, rough, disp, metal), HDRIs 2k .hdr, **models 2k glTF**
(the 36 older models are 1k).

| group (tag) | calendar needs | Poly Haven categories / keywords | count h / t / m | examples |
|---|---|---|---|---|
| `cal:sky-weather` | rain, storms, overcast, sunsets, night, clouds over mountains (all Pages, WJH disasters) | hdris: skies, pure skies, overcast, sunrise-sunset, night, partly cloudy, storm, fog | 116 / – / – | kloofendal_48d_partly_cloudy_puresky, approaching_storm, the_sky_is_on_fire, satara_night, overcast_soil_puresky, belfast_sunset_puresky |
| `cal:studio` | ED/KBD clean product + cutaway shots | hdris: studio, softbox | 21 / – / – | studio_small_01…09, photo_studio_01, blue_photo_studio |
| `cal:urban-street` | DBT roads, drains, parking/R&R, toll/ATM, MRT stations; ED traffic, ramps, subway | hdris: urban, street, parking, station; textures: asphalt, pavement, paving, cobblestone; models: utility boxes, barriers, hydrant, manhole, poles, gutters, shutters | 92 / 73 / 28 | hansaplatz, park_parking, subway_entrance, metro_noord, asphalt_pit_lane, hexagonal_concrete_paving, concrete_road_barrier, water_manhole_cover, modular_electricity_poles |
| `cal:dbt-home` | DBT/KBD Malaysian house: kitchen (rice cooker, kettle, toaster, teh tarik), fridge, fan, TV, bathroom, laundry; ED microwave/Wi-Fi | hdris: indoor, room, kitchen, bathroom, shop; textures: tiles, terrazzo, linoleum, laminate, plaster, fabric; models: furniture, appliances, electronics, kitchenware, cleaning, food | 52 / 116 / 131 | modern_bathroom, en_suite, kiara_interior, phone_shop, terrazzo_tiles, laminate_floor_02, Television_01, ceiling_fan, electric_stove, vintage_electric_kettle, vintage_microwave, plunger |
| `cal:industrial-transport` | ED trains, planes, ships, ports, dams, power plants, data centre, factories, cranes, tunnels | hdris: warehouse, factory, hangar, harbour/dock, station, rail, dam, power plant; textures: metal, rust, corrugated, concrete, roofing; models: pipes, ducts, tanks, tyres, crates, barrels | 51 / 87 / 44 | hamburg_hbf, freight_station, docklands_01, small_harbor_01, dam_wall, peppermint_powerplant, small_hangar_01, aircraft_workshop_01, industrial_pipe_and_valve_01, green_metal_rust, overhead_crane, modular_industrial_pipes_01 |
| `cal:nature-water` | rivers, lakes, coast/sea, mountains, snow, forests, quakes/sand boils, orchards | hdris: river, lake, ocean, beach, mountain, forest, snow, field; textures: rock, sand, snow, soil, mud, moss, aerial; models: trees, shrubs, grass, rocks, coast rocks, roots | 127 / 148 / 82 | spiaggia_di_mondello, lilienstein, bamboo_tunnel, coast_sand_rocks_02, aerial_beach_01, snow_02, rocky_terrain_02, jacaranda_tree, island_tree_01, coast_rocks_01 |
| `cal:workshop-farm` | SME/KBD builds: shed, garden, greenhouse, compost, carts, pulleys, kampung wood/bamboo | hdris: workshop, farm, garden; textures: wood, planks, bamboo, hessian, woven; models: the_shed tools, crates, baskets, planters, ladders, hand truck | 1 / 73 / 59 | aloe_farm_shade_house, bamboo_wall, bamboo_veneer, oak_veneer_01, weathered_planks, metal_tool_chest, wicker_basket_01, planter_box_01, hand_truck, handsaw_wood |

Workshop/garage HDRIs mostly landed under `cal:industrial-transport` (machine_shop_02, autoshop) because they matched more
keywords there (e.g. machine_shop_02); they carry the `cal:workshop-farm` tag too. The older `autoshop_01` HDRI is
also usable for workshops.

## Gaps (Poly Haven catalog search 2 Dec 2026, zero hits)
Vehicles (car/truck/bus/train/aircraft/helicopter/motorcycle/excavator models), washing machine, rice cooker, fridge,
toaster, router/smartphone, ATM, escalator/elevator, traffic light, road signs/zebra crossing, wind turbine, solar
panel, tarpaulin/plastic sheet, zinc roofing (the older `corrugated_iron` texture is the stand-in), mosque/kampung house, durian/rubber tree,
puddle/rain-on-ground textures, lightning. These need modelling in Blender, Kenney/Quaternius CC0 kits, or another CC0
source.

## Gap stock (CC0, 2 Dec 2026, Irfan approved)
Kenney / Quaternius / Poly Pizza models are low-poly and stylised: use them for blocking, background and mid-ground
stock, or as a base to remodel, not as hero close-ups. `PP` = `assets/cc0/polypizza/<id>/` (one GLB + `SOURCE.txt`),
`ACG` = `assets/cc0/ambientcg/<AssetId>/` (2K-JPG PBR), `KC` = `assets/cc0/kenney/`. Credits: `assets/CREDITS.md`.

| Need | Stock (path) or plan |
|---|---|
| Car | `assets/kenney-car-kit/`, KC `car-kit/` (sedan, suv, taxi, police, hatchback-sports); PP `unqqkULtRU/car_a`, `Cz6yDaUcM9/car_b`, `xsMtZhBkxL/suv`, `x43lOScTpN/taxi`, `BwwnUrWGmV/police_car`, `BG0KAhmGDt/car_hatchback` |
| Truck / lorry | KC `car-kit/` (truck, truck-flat, delivery, garbage-truck, firetruck, van); PP `cXw6oiFtZ8/truck`, `qn4grQgHm8/pickup_truck` |
| Bus | **Build in Blender** (no CC0 bus on Kenney or Poly Pizza; Quaternius Public Transport is Google-Drive-only) |
| Commercial buildings | KC `city-kit-commercial/` |
| Industrial buildings | KC `city-kit-industrial/` |
| Train | KC `train-kit/` (rail and train models), PP `mJZDSqyzlk/high_speed_train_front`, `woQPFlzPHM/passenger_carriage`, `WY84FHug9s/locomotive_front`, `CdAKX30G6x/cargo_train_front`, `aD8HbWy8fD/cargo_train_wagon`, `AILdezfcv1/cargo_train_container` |
| Aircraft | **Build in Blender** (only spaceships on CC0 sources) |
| Excavator | **Build in Blender** (KC `car-kit/tractor-shovel` is a wheel loader, stand-in only) |
| Motorcycle | PP `j20srJUjpB/motorcycle_cartoony` (cartoony; remodel for realism) |
| Helicopter | PP `EQJ2MECUbx/helicopter` |
| Washing machine | KC `furniture-kit/` (washer, dryer, washerDryerStacked); PP `UFxsKNSl8W/washing_machine` |
| Rice cooker | PP `b1UsSWf1sy/rice_cooker` |
| Fridge | KC `furniture-kit/` (kitchenFridge, -Large, -Small, -BuiltIn); PP `3NYolcXB1o/fridge`, `8sjRm8fnHh/kitchen_fridge`, `AJbH78BWnn/refrigerator` |
| Phone / smartphone | PP `4DRZmTs3jq/smartphone`, `k2kgBepoMU/phone` |
| ATM | **Build in Blender** |
| Escalator | **Build in Blender** |
| Elevator / lift | **Build in Blender** |
| Traffic light | KC `city-kit-roads/` (traffic-light, -hanging, traffic-light-object-*); PP `lg9AKWejnF`, `apWcPbwhlq`, `aYC3t5ymln`, `miIn9cCbEg` (traffic_light_a–d) |
| Road signs | KC `city-kit-roads/` (road-sign-stop/-warning/-street/-empty, sign-highway*); PP `W4QrPNv8XK/stop_sign_shield`, `dwmvPHHCdq/arrow_sign`, `5BPCPOycxC/road_bits` |
| Wind turbine | PP `n9lfMIPumB/wind_turbine` |
| Solar panel | PP `ah89Y79JdT/solar_panel`, `LbGiYP5iJu/solar_panel_ground`, `bvw2d4XUKR/solar_panel_flat` |
| Mosque | **Build in Blender** |
| Kampung house (stilt wooden house) | **Build in Blender** |
| Durian | **Build in Blender** |
| Rubber tree | **Build in Blender**; closest tropical stock PP `DsrrAYmucG`, `P0tgwyXBgr`, `nr1B5DbICA` (palm_tree_a–c), `VYslw9DEi6/palm_trees`, `xBPj13w3JQ/bamboo`; bark ACG `Bark004` |
| Tarpaulin / plastic sheet | ACG `Fabric048`, `Plastic010`, `Plastic006` + Blender cloth sim; KC `survival-kit/` structure-canvas, tent-canvas |
| Zinc / corrugated roofing | ACG `CorrugatedSteel005`, `CorrugatedSteel007A`, `CorrugatedSteel002`, `Metal055B` (rusted) |
| Puddle / wet ground | ACG `Ground050` (mud puddle), `Asphalt025B`, `Asphalt025C` (wet asphalt); rain drip decals `Leaking019C`, `Leaking013A` |
| Lightning | **Build in Blender** (emissive curve/mesh + light flash) |
