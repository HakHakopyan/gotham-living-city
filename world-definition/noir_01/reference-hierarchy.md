# Noir_01 — hierarchical reference library

Owner decision 03.12.2026: keep the existing category boards at the roots; each subgroup and concrete type has its own visual reference sheet. The hierarchy is an authoring taxonomy, not an instruction to place new objects in the current scene or create new compilers.

## Node contract

```text
<node>/
  RULES.md
  references/
    reference-v<N>.<format>
    candidates/
  <child-node>/
```

Every active node has its own full-resolution approved sheet and local rules (including negative examples when relevant); a leaf sheet depicts its particular object in consistent views and context. Store original bytes, provenance, SHA-256, Git blob identity, revision and approval scope. The existing root boards retain their filenames and identities. Optional variants and assembly recipes are separate data and share existing GRAC/DAG/CAS. No fixed maximum depth; subdivide only where meaningful. Parent style and immutable world constraints prevail. Inherited rules are not a substitute for a missing node sheet. A proposed sheet may be made under the approved ancestors, but production adoption is BLOCKED_REFERENCE until the node and its ancestors are approved and available. Never silently replace a board or generate a separate style per type.

## Vehicles — expanded taxonomy

Every node below requires its own reference and rules. Classify by primary function, not propulsion. Civilian tracked tractors, excavators and dozers are not military; wheeled/tracked running gear, cab, chassis, attachments and materials are reusable GRAC modules, not a second taxonomy or compiler. Trailers and implements have their own visual types; attachment compatibility belongs to Definition recipes. Rail, air, water and animal-drawn transport are civilian branches unless their primary role is military. No additional placement is authorized.

```text
vehicles/
  civilian/
    passenger/
      compact
      sedan
      executive
      coupe
      convertible
      station_wagon
      pickup
      van
      minivan
      suv
      limousine
    public_transport/
      taxi
      bus
      tram
      trolleybus
      minibus
    commercial/
      postal
      bakery
      cargo
      delivery
      tow_truck
      box_truck
      flatbed_truck
      tanker
      refrigerated_truck
      semi_tractor
      trailer
    emergency/
      police
      ambulance
      fire_engine
      utility
      rescue_vehicle
    aviation/
      passenger_aircraft
      transport_aircraft
      helicopter
      airship
      light_aircraft
      glider
    naval/
      ferry
      tugboat
      cargo_ship
      motorboat
      sailboat
      fishing_boat
      barge
    personal_mobility/
      bicycle
      cargo_bicycle
      motorcycle
      scooter
    rail/
      steam_locomotive
      diesel_locomotive
      electric_locomotive
      passenger_car
      freight_car
      maintenance_car
    agriculture/
      wheeled_tractor
      tracked_tractor
      combine_harvester
      forage_harvester
      sprayer
      implements/
        plough
        harrow
        cultivator
        seeder
        planter
        baler
        mower
        agricultural_trailer
    construction/
      wheeled_excavator
      tracked_excavator
      bulldozer
      backhoe_loader
      wheel_loader
      tracked_loader
      mobile_crane
      dump_truck
      concrete_mixer
      concrete_pump
      road_roller
      grader
      asphalt_paver
    municipal/
      snowplough
      snowblower
      gritter
      garbage_truck
      street_sweeper
      water_truck
      sewer_service_truck
    industrial/
      forklift
      reach_truck
      mining_haul_truck
      mining_loader
      quarry_drill
      logging_harvester
      forwarder
      skidder
    animal_drawn/
      cart
      carriage
      wagon
  military/
    wheeled/
      jeep
      transport_truck
      armored_car
      apc
      ambulance
      logistics_truck
    tracked/
      light_tank
      medium_tank
      heavy_tank
      engineering_vehicle
      tracked_transport
      recovery_vehicle
    aviation/
      fighter
      bomber
      transport_aircraft
      helicopter
    naval/
      patrol_boat
      transport_ship
      warship
      landing_craft
```

## Other family trees — expanded proposed taxonomy

```text
architecture/
  districts/
    poor
    residential
    wealthy
    business
    industrial
    suburban
    rural
    port
    railway
  buildings/
    residential/
      detached_house
      row_house
      apartment_block
      tenement
      mansion
    commercial/
      shop
      cafe
      restaurant
      hotel
      office
      skyscraper
      market
      warehouse
    civic/
      school
      library
      hospital
      fire_station
      police_station
      city_hall
      theatre
      museum
      station
      religious_building
    industrial/
      factory
      workshop
      depot
      power_station
      silo
    agricultural/
      barn
      greenhouse
      farmhouse
      stable
  elements/
    windows/
      sash
      casement
      bay
      arched
    doors/
      single
      double
      service
      revolving
    cornices
    fire_escapes
    roofs/
      flat
      pitched
      mansard
      skylight
    balconies
    stairs
    columns
    arches
    shutters
    canopies
    awnings
    storefronts
    shopfront_glazing
    foundations
    gutters
    chimneys
    parapets
    fences
    gates
characters/
  civilian/
    adults/
      young
      middle_aged
      elderly
    children/
      preschool
      school_age
      teen
    occupations/
      shopkeeper
      baker
      cook
      waiter
      driver
      mechanic
      construction_worker
      farmer
      cleaner
      postal_worker
      nurse
      physician
      teacher
      office_worker
      street_vendor
      railway_worker
    uniforms/
      police
      firefighter
      paramedic
      postal
      railway
      sanitation
      hospitality
      workwear
    clothing/
      outerwear
      everyday
      formal
      footwear
      hats
      bags
  military/
    adult_personnel/
      officer
      field_personnel
      driver
      mechanic
      medic
      logistics_personnel
    uniforms/
      service
      field
      dress
      medical
      engineering
animals/
  urban/
    cats
    dogs
    birds/
      pigeon
      sparrow
      crow
      gull
    rats
    mice
    squirrels
    bats
  service/
    dogs
    horses
    messenger_birds
    donkeys
  domestic/
    rabbits
  farm/
    cattle
    sheep
    goats
    pigs
    chickens
    ducks
    geese
    horses
  wildlife/
    foxes
    deer
    hedgehogs
  aquatic/
    freshwater_fish
    marine_fish
  invertebrates/
    butterflies
    bees
    beetles
vegetation/
  trees/
    deciduous/
      oak
      maple
      birch
      linden
      poplar
      willow
    coniferous/
      pine
      spruce
      fir
    fruit_trees
  shrubs/
    evergreen
    deciduous
    hedges
  climbers/
    vines
    ivy
  flowers/
    beds
    planters
    wildflowers
  ground_cover/
    grasses
    herbs
    moss
    ferns
  crops/
    cereals
    vegetables
    orchards
  wetland/
    reeds
    rushes
street_furniture/
  lighting/
    lamps
    fixtures
    wall_lamps
    traffic_lights
  seating/
    benches
    chairs
    tables
  services/
    kiosks
    bins
    hydrants
    bus_shelters
    phone_booths
    mailboxes
    newspaper_boxes
    bicycle_racks
    drinking_fountains
  signage/
    street_signs
    bollards
    shop_signs
    wayfinding
    street_numbers
  safety/
    barriers
    railings
    guardrails
  amenities/
    planters
    fountains
    monuments
urban_surfaces/
  roads/
    asphalt
    cobbles
    concrete
    gravel
    dirt
    rail_ballast
  sidewalks/
    paving
    curbs
    brick_paving
    tactile_paving
  facade/
    brick
    stone
    metal
    wood
    glass
    plaster
    painted_render
    concrete
    ceramic_tile
  roofs/
    slate
    roofing_tile
    sheet_metal
    bitumen
  interior/
    floorboards
    terrazzo
    linoleum
    wallpaper
    ceramic_tile
  ground/
    soil
    sand
    grass
    mud
infrastructure/
  transport/
    bridges
    tunnels
    viaducts
    railway_tracks
    platforms
    level_crossings
    docks
  utilities/
    utility_poles
    cables
    transformers
    manholes
    drains
    culverts
    pipes
    vents
    substations
  industrial/
    fixed_cranes
    conveyors
    storage_tanks
  siteworks/
    retaining_walls
    embankments
    foundations
interior_objects/
  furniture/
    chairs
    tables
    counters
    cabinets
    shelves
    beds
    sofas
  lighting/
    ceiling_fixtures
    desk_lamps
    wall_fixtures
  equipment/
    cash_registers
    telephones
    radios
    clocks
    kitchen_appliances
    workshop_tools
  store_display/
    display_cases
    mannequins
    merchandise_shelves
  fixtures/
    sinks
    radiators
    blinds
    curtains
small_props/
  packaging/
    crates
    pallets
    cardboard_boxes
    sacks
    bottles
    cans
  personal/
    umbrellas
    newspapers
    books
    luggage
    briefcases
  service/
    tools
    buckets
    cleaning_equipment
    traffic_cones
  street_debris/
    paper
    litter
    fallen_branches
terrain/
  landforms/
    hills
    slopes
    cliffs
    rocks
    fields
  water_bodies/
    rivers
    canals
    ponds
    shorelines
```

## Coverage audit and classification rules — 03.12.2026

Owner requested civilian tracked field tractors and a full review of omissions. Expanded the inventory from 133 to 520 nodes (387 added; 425 terminal types). All former paths are retained. The seven registered category roots remain unchanged; infrastructure, interior_objects, small_props and terrain are additional proposed roots, with no approved root sheets. No new direction, placements, runtime modules or stages are approved by this audit.

- Function determines the canonical vehicle path; chassis, wheel/track, drive, attachments and shared geometric parts are composition references. Tow trucks remain commercial; road construction and municipal maintenance are distinct. Fixed cranes are infrastructure, mobile cranes construction. Rail passenger cars and passenger vehicles are not duplicate IDs.
- Architecture owns building envelopes and attached elements; infrastructure owns networks and civil works; street furniture owns freestanding public amenities; interior objects own fixtures and indoor furnishings; small props own portable items. Contextual reuse is a reference to a canonical asset, not a cloned leaf.
- Animals have natural forms; service roles reuse species geometry with task-specific references and equipment. Children remain civilian; no implied combat role. Clothing and professions are appearance/role data; avoid a Cartesian product of age, clothing, role, species or color. Crop types are vegetation; fields and waterways are terrain; surface material IDs remain reusable across all categories.
- Use variants for wear, trim, colors, size where proportion rules permit, season, time and weather. All active types still require the complete world review matrix. Reference sheets stay under each canonical node, including proposed parents. No fake coverage by copying a root board. The order of authoring is ancestors first, then concrete type; the current street remains frozen.

## Coverage and source status

| Node root | Existing reference sheets in the archive | Status |
|---|---|---|
| World | primary, supporting, contrast, rejected | Locked roles |
| architecture | architecture-v1 | Locked category |
| vehicles | vehicles-v1, vehicles-v2; vehicles-v3 | Locked; conditional supplement; candidate |
| characters | characters-v1, characters-v2, characters-v3; characters-v4 | Locked; conditional supplement; candidate |
| animals | animals-v1, animals-v2; animals-v3 | Locked; conditional supplement; candidate |
| vegetation | vegetation-v1, vegetation-v2; vegetation-v3 | Locked; conditional supplement; candidate |
| street_furniture | street-furniture-v1 | Locked category |
| urban_surfaces | urban-surfaces-v1 | Locked category |
| infrastructure | None | PROPOSED / BLOCKED_REFERENCE |
| interior_objects | None | PROPOSED / BLOCKED_REFERENCE |
| small_props | None | PROPOSED / BLOCKED_REFERENCE |
| terrain | None | PROPOSED / BLOCKED_REFERENCE |

Existing root images are preserved at their archive paths; full-size binaries have not been published to Git. New subgroup and leaf coverage is tracked in the receipt below; all remain **BLOCKED_REFERENCE** for production adoption until complete approved chains exist. Do not copy root boards into descendant directories to fake coverage or call a directory name an approved reference. Register nodes as they receive actual references. Latest four boards are candidates, not approvals. See [category registry](category-references.md) and [visual rules](visual-direction-lock.md).

Approval: owner approved hierarchical reference policy in conversation («Хорошо закрепи»). This records agreement on structure and inheritance; no separate approval of future images, proposed leaf designs or new world placements.

## Candidate coverage receipt — 03 December 2026

This increment records the existing agricultural passport archive and recovered independent civilian board; it adds a root vehicle local-rules document. No new visual generation or art acceptance is claimed. Existing category approvals are unchanged. The archive `noir01_agriculture_increment.zip` SHA-256 `3f4527feb289e51e1dcc9b201be3bf1ab876fd3c07be5fa633a000c10108655c` was verified previously; 16 descriptions are incorporated here with explicit missing-reference status and the new civilian evidence. The two full-resolution candidate originals are recoverable from the conversation; neither binary is yet published in Git. Private Library copy of civilian board was attempted and returned AccessDeny; do not claim a successful copy. Original primary 3403 and vehicles-v2 byte hashes match the locked identities. No new inspection of engine frames is claimed.

| Scope | RULES.md | Own reviewed candidate sheets | Candidate rule/sheet pairs | Complete newly approved chains |
|---|---:|---:|---:|---:|
| Vehicles root + civilian + agriculture subtree | 17 | 2 | 2 | 0 |
| Agriculture subtree alone | 15 | 1 | 1 | 0 |

Existing vehicles root boards are recorded separately and are not counted as new candidate sheets. The 520-node taxonomy is unchanged. Every other node still needs its own rules/sheet where not already registered; these counts do not infer coverage from a directory or a parent board.

| Exact node | Original / size | SHA-256 | Git blob (computed, NOT uploaded) | Status |
|---|---|---|---|---|
| vehicles/civilian | noir_civilian_vehicles_showcase.png, 1672×941 | `bd8f1e86d1b8f5ef415eefa854af510a1abec4edcdef8d5fa3f5c7de08818756` | `5bfe5e2206846379bdec8c2ad81a6e3deb7a9f60` | CANDIDATE / BLOCKED_REFERENCE |
| vehicles/civilian/agriculture/tracked_tractor | tracked-tractor-v1.png, 1536×1024 | `d3e0928e3e3be7e46a324b61d70a0c8a99eaed454869b693b02c11479bc9f451` | `34c68ed09ae0c923bf2426e964223dac10e4ef25` | CANDIDATE / BLOCKED_REFERENCE |

Original generation IDs: civilian `1aec0f16-d8f6-4f3b-9f55-a3905cf67bb7`; tracked tractor `e4cc2218-c96a-49ad-92b2-781da6efd873`. The three general overview drafts are excluded. The agriculture parent sheet and implements parent sheet are missing. Next author agriculture group sheet and implements group sheet, then the remaining distinct individual machines/implements; no duplicate tractor generation. All descendants remain blocked for production until owner approval and available approved ancestors. No stage advance or engine change.

### Exact local-rules pins

| Node document | Git blob |
|---|---|
| [vehicles/RULES.md](vehicles/RULES.md) | `553c006473e58d2b3367dea56bd815d325a5df1c` |
| [vehicles/civilian/RULES.md](vehicles/civilian/RULES.md) | `d2e398b77e3de9ac596c88774328027bd79ef1f8` |
| [vehicles/civilian/agriculture/RULES.md](vehicles/civilian/agriculture/RULES.md) | `3b6b40f04eedfabfeb7773b1d29d0411d570615d` |
| [vehicles/civilian/agriculture/combine_harvester/RULES.md](vehicles/civilian/agriculture/combine_harvester/RULES.md) | `6e45b0e964952168bc3e893921140e73fb9fccdb` |
| [vehicles/civilian/agriculture/forage_harvester/RULES.md](vehicles/civilian/agriculture/forage_harvester/RULES.md) | `a065ec50c81ff17ff9c7a276a363fb16685ee87f` |
| [vehicles/civilian/agriculture/implements/RULES.md](vehicles/civilian/agriculture/implements/RULES.md) | `c03457d3e39751ed8b3f7abe8d6a95c1d6747f3a` |
| [vehicles/civilian/agriculture/implements/agricultural_trailer/RULES.md](vehicles/civilian/agriculture/implements/agricultural_trailer/RULES.md) | `7e7e4d2a14104fb395b4551403e75ac6f040708e` |
| [vehicles/civilian/agriculture/implements/baler/RULES.md](vehicles/civilian/agriculture/implements/baler/RULES.md) | `5ebd3a02f398b924410cca6c8d5faf45e033c1a2` |
| [vehicles/civilian/agriculture/implements/cultivator/RULES.md](vehicles/civilian/agriculture/implements/cultivator/RULES.md) | `898d12ccb8efa60ef4cb3632937dca729d348649` |
| [vehicles/civilian/agriculture/implements/harrow/RULES.md](vehicles/civilian/agriculture/implements/harrow/RULES.md) | `88f939dfb05805ec3f542a43e149b6619aa4cd9a` |
| [vehicles/civilian/agriculture/implements/mower/RULES.md](vehicles/civilian/agriculture/implements/mower/RULES.md) | `366be2fdd001739251ab723ab7e7df184b5dbaad` |
| [vehicles/civilian/agriculture/implements/planter/RULES.md](vehicles/civilian/agriculture/implements/planter/RULES.md) | `d5a99405e7863b2322c2bcd7dc2b303d2a0deb5a` |
| [vehicles/civilian/agriculture/implements/plough/RULES.md](vehicles/civilian/agriculture/implements/plough/RULES.md) | `92cd946b094cf207537f4be2a7e0594502764c40` |
| [vehicles/civilian/agriculture/implements/seeder/RULES.md](vehicles/civilian/agriculture/implements/seeder/RULES.md) | `53c7d87c320cdfbc5724a01cf96d9015ba9321c6` |
| [vehicles/civilian/agriculture/sprayer/RULES.md](vehicles/civilian/agriculture/sprayer/RULES.md) | `5241b581274a61d026bfbbc3d89037da45b5706a` |
| [vehicles/civilian/agriculture/tracked_tractor/RULES.md](vehicles/civilian/agriculture/tracked_tractor/RULES.md) | `31023409d14dc5118ceb872261e49a610f4bf7be` |
| [vehicles/civilian/agriculture/wheeled_tractor/RULES.md](vehicles/civilian/agriculture/wheeled_tractor/RULES.md) | `c562e4720f1512a49788c203600ceb9ad8d1568b` |
