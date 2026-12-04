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
| [vehicles/RULES.md](vehicles/RULES.md) | `2f859b8ec956324b781d6a67d1fa9933adae97ae` |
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

## Civilian road transport — local-rule coverage (03 December 2026)

Independent description-only increment for five complete existing road/personal-mobility subtrees. The agricultural visual chain remains the first pending visual task; this batch does not claim that its missing sheets have been generated. No taxonomy nodes added or removed; no prior rule or visual pin changed. Source `4e662b16c386dcb226378621fab4c8af19d11238`. All new local descriptions are PROPOSED / BLOCKED_REFERENCE and distinguish functional forms, material families, reusable modules and node-specific sheet requirements. The proposed period-compatible visual details are authoring hypotheses, not accepted model geometry or engineering specifications. No visual art, new approvals, stage changes or runtime assets.

| Subtree | Own RULES.md | New own visual sheets | New reviewed pairs | New approved chains |
|---|---:|---:|---:|---:|
| passenger | 12 | 0 | 0 | 0 |
| public_transport | 6 | 0 | 0 | 0 |
| commercial | 12 | 0 | 0 | 0 |
| emergency | 6 | 0 | 0 | 0 |
| personal_mobility | 5 | 0 | 0 | 0 |
| New total | 41 | 0 | 0 | 0 |

Across the 520-node taxonomy: **58** pinned local rules, two previously reviewed descendant candidate sheets and two corresponding pairs; zero newly approved full descendant chains. Existing category-root boards remain separately registered, not counted as new sheets. The 15 agricultural node rules and civilian ancestor remain unchanged; the vehicles root is superseded by the owner-approved generation/motion rules below. No promotion or binary upload. All authoring directions remain subordinate to the locked primary reference.

### New exact local-rules pins

| Node document | Git blob |
|---|---|
| [vehicles/civilian/commercial/bakery/RULES.md](vehicles/civilian/commercial/bakery/RULES.md) | `799e22ef8729e3876effad992d4d4b82cf4f5ccf` |
| [vehicles/civilian/commercial/box_truck/RULES.md](vehicles/civilian/commercial/box_truck/RULES.md) | `066a1eb2648e19f6e5754df07a0ab842fc6ef21c` |
| [vehicles/civilian/commercial/cargo/RULES.md](vehicles/civilian/commercial/cargo/RULES.md) | `b3b7163beeb85ccde606d86e351dc74e26e1c12a` |
| [vehicles/civilian/commercial/delivery/RULES.md](vehicles/civilian/commercial/delivery/RULES.md) | `e5def6664fdc97c7943cb58a70d3e8c34bfe0abb` |
| [vehicles/civilian/commercial/flatbed_truck/RULES.md](vehicles/civilian/commercial/flatbed_truck/RULES.md) | `10e78707d7c89562130ed3845eb68d6bf0be89ca` |
| [vehicles/civilian/commercial/postal/RULES.md](vehicles/civilian/commercial/postal/RULES.md) | `284fec4d71f9578779c9045f4924a4d6a642a309` |
| [vehicles/civilian/commercial/refrigerated_truck/RULES.md](vehicles/civilian/commercial/refrigerated_truck/RULES.md) | `3213d3b31c91577a07c10fae6f0503758c8b48d9` |
| [vehicles/civilian/commercial/RULES.md](vehicles/civilian/commercial/RULES.md) | `f894bf0211680b84789516b282f10b4c472b5e2d` |
| [vehicles/civilian/commercial/semi_tractor/RULES.md](vehicles/civilian/commercial/semi_tractor/RULES.md) | `d40b7c2ede500de16d550a2ca8d5fe3ad7818467` |
| [vehicles/civilian/commercial/tanker/RULES.md](vehicles/civilian/commercial/tanker/RULES.md) | `f79d211de107c99f5865fee8accc6f7f5cc00e0b` |
| [vehicles/civilian/commercial/tow_truck/RULES.md](vehicles/civilian/commercial/tow_truck/RULES.md) | `c3058a1da959df421dc74a8e16a8e171aa47a03a` |
| [vehicles/civilian/commercial/trailer/RULES.md](vehicles/civilian/commercial/trailer/RULES.md) | `477eec5d9baecc5a157ddb10ecf35cef1c05e9ed` |
| [vehicles/civilian/emergency/ambulance/RULES.md](vehicles/civilian/emergency/ambulance/RULES.md) | `2c7800157e0c0d4c621813b749e49cb95009c364` |
| [vehicles/civilian/emergency/fire_engine/RULES.md](vehicles/civilian/emergency/fire_engine/RULES.md) | `eff49d125f732cb01e29f07a95c1b5fc55ce5889` |
| [vehicles/civilian/emergency/police/RULES.md](vehicles/civilian/emergency/police/RULES.md) | `706447f05c1a1293e286fc5e17bd598c82577039` |
| [vehicles/civilian/emergency/rescue_vehicle/RULES.md](vehicles/civilian/emergency/rescue_vehicle/RULES.md) | `0c78e8db80ca4f6cf6f26309ab28c630f976e91d` |
| [vehicles/civilian/emergency/RULES.md](vehicles/civilian/emergency/RULES.md) | `655ecd2126f16ca2d81452826a61a8527ef9e167` |
| [vehicles/civilian/emergency/utility/RULES.md](vehicles/civilian/emergency/utility/RULES.md) | `4c1a5ee74021f234bc41c4eeae3e8aef540f245e` |
| [vehicles/civilian/passenger/compact/RULES.md](vehicles/civilian/passenger/compact/RULES.md) | `28c3e28ce1831dd3643270e98ae2d10f8e790617` |
| [vehicles/civilian/passenger/convertible/RULES.md](vehicles/civilian/passenger/convertible/RULES.md) | `5ee2ecc3335fa221c1c2284fe8e567a1a20afe4d` |
| [vehicles/civilian/passenger/coupe/RULES.md](vehicles/civilian/passenger/coupe/RULES.md) | `bd307d8d3c9efea5b1405c3e0e677e9ed68d2c73` |
| [vehicles/civilian/passenger/executive/RULES.md](vehicles/civilian/passenger/executive/RULES.md) | `e84f592bd64ea959b350b358fd7b7482b537ca5d` |
| [vehicles/civilian/passenger/limousine/RULES.md](vehicles/civilian/passenger/limousine/RULES.md) | `5f87dbf55b2864fa8d2733c74df4624357bc66f8` |
| [vehicles/civilian/passenger/minivan/RULES.md](vehicles/civilian/passenger/minivan/RULES.md) | `d7775b59dc013e7deb2af48c653834df4c85614e` |
| [vehicles/civilian/passenger/pickup/RULES.md](vehicles/civilian/passenger/pickup/RULES.md) | `b6326c102290d3fd4f67c88ae1081996e080519f` |
| [vehicles/civilian/passenger/RULES.md](vehicles/civilian/passenger/RULES.md) | `0a97b7df13b0966eb531c55ab794c52cc53aaa66` |
| [vehicles/civilian/passenger/sedan/RULES.md](vehicles/civilian/passenger/sedan/RULES.md) | `190d47155cbf61e5369d858cf52eb77e2914e26b` |
| [vehicles/civilian/passenger/station_wagon/RULES.md](vehicles/civilian/passenger/station_wagon/RULES.md) | `9727310c1d5bb4b768df737cbad60c0e3acc604c` |
| [vehicles/civilian/passenger/suv/RULES.md](vehicles/civilian/passenger/suv/RULES.md) | `ec80dc479ecb28d3020edb58654580a1ada4867f` |
| [vehicles/civilian/passenger/van/RULES.md](vehicles/civilian/passenger/van/RULES.md) | `2549d552ef37a227e82b9ef8c7de92558f26ef31` |
| [vehicles/civilian/personal_mobility/bicycle/RULES.md](vehicles/civilian/personal_mobility/bicycle/RULES.md) | `7ece5579dccbedfd683c59c45928bbfa7817df3d` |
| [vehicles/civilian/personal_mobility/cargo_bicycle/RULES.md](vehicles/civilian/personal_mobility/cargo_bicycle/RULES.md) | `a80c33d6b55396d61ba189555b610c27eb66b857` |
| [vehicles/civilian/personal_mobility/motorcycle/RULES.md](vehicles/civilian/personal_mobility/motorcycle/RULES.md) | `41c9cd307df442160054e5233f75db782ac43f4b` |
| [vehicles/civilian/personal_mobility/RULES.md](vehicles/civilian/personal_mobility/RULES.md) | `5f4ef6686012b3380eaa0f1037c6d4404c5337f6` |
| [vehicles/civilian/personal_mobility/scooter/RULES.md](vehicles/civilian/personal_mobility/scooter/RULES.md) | `2511b7b25279587766b888141cd5e4cf031c5687` |
| [vehicles/civilian/public_transport/bus/RULES.md](vehicles/civilian/public_transport/bus/RULES.md) | `3d6b78dfaec042729806b3d3af066b2e39725d70` |
| [vehicles/civilian/public_transport/minibus/RULES.md](vehicles/civilian/public_transport/minibus/RULES.md) | `62928bf17ac138b5a4b5d0d07536c7adde202dc8` |
| [vehicles/civilian/public_transport/RULES.md](vehicles/civilian/public_transport/RULES.md) | `85cfb8353c83810f14d61256f6404f72ade009f0` |
| [vehicles/civilian/public_transport/taxi/RULES.md](vehicles/civilian/public_transport/taxi/RULES.md) | `924734d7bb7688f0543f9df9ffaa98f8d1a142f3` |
| [vehicles/civilian/public_transport/tram/RULES.md](vehicles/civilian/public_transport/tram/RULES.md) | `30522b836d6b92df356766ad03ffea0e26304df9` |
| [vehicles/civilian/public_transport/trolleybus/RULES.md](vehicles/civilian/public_transport/trolleybus/RULES.md) | `1e4a5d45a1de1bc36d58b0209a7d2b1683390e39` |

## Vehicle generation and motion policy — 03 December 2026

The owner approved general rules for the entire vehicles family: [Vehicles RULES.md](vehicles/RULES.md), sections V01–V08. Root rules are inherited by every descendant; keep all existing node-specific rules, approvals and original image identities. Minimal moving decomposition, independent pivots/contact, procedural body response and bounded effects apply by capability, not by class-specific compiler. This revision changes one existing local-rule pin; coverage stays 58/520, two reviewed descendant candidate pairs and zero newly approved full chains. No new model, bake, runtime capability, render or approval is claimed.

## Front entry doors — owner decision (03 December 2026)

[Vehicles RULES.md](vehicles/RULES.md) V08 requires functional front entry doors on applicable enclosed vehicles, a minimal cabin proxy and reserved driver-access anchors. No detailed interior or character boarding at this stage. All 58 node rules remain in scope; only the root rule pin changes. No reference approval, model, runtime implementation or new placement is claimed.

## Cross-family P01 reference prerequisites — 04 December 2026

Description-only increment to supply all missing local rule documents along the six paths in the [mixed source audit](../../docs/examples/source-intake-batch/README.md). Opened full primary 3403.webp, verified SHA-256 `10fb375f3395f3a7a99c1d19f1490fab90d74799a6b4ac917c2d513f1dae10b1`. Also opened original category boards from the private recovered archive (no copies published): characters-v1.png `247cc7a5406eb48f2f26426650636d8e52fea9353c3e4a1508c2f90d9e0adea2`, animals-v1.png `87ada4f6c67e32a08c60bbe2039e31bca8d50742b5420bef9e8f69fb66fb7616`, vegetation-v1.png `455810382a9e2f53dc41f5c11d7ef8538e92792ef1ad083bcbf8ec220b21d992`, street-furniture-v1.png `e3f60ce0cf549c58454e5543304fa0cd7cc23027c24fd2d58197d6e9c5a94afb`. Observed fitted clothing planes and readable posture; species-proportioned animals with broad coat patches; leafy negative spaces, taper and seasonal silhouettes; round slender cast lamps with separate glass and local amber. These are root-level observations and proposed constraints for new node sheets, not art review of new assets or newly approved descendants. No previous private candidate is regenerated, replaced or approved.

| Scope | New exact local rules | New own sheets | New reviewed pairs | New approved chains |
|---|---:|---:|---:|---:|
| characters / civilian / clothing / formal | 4 | 0 | 0 | 0 |
| animals / urban / dogs | 3 | 0 | 0 | 0 |
| vegetation / trees / deciduous | 3 | 0 | 0 | 0 |
| street_furniture / lighting / lamps | 3 | 0 | 0 | 0 |
| Total | 13 | 0 | 0 | 0 |

**71/520 exact node rules** (58 previous + 13 new); all six proposed P01 paths now have a local rules document at every ancestor depth, but still BLOCKED_REFERENCE for their missing/unapproved own sheet chains. No change to prior candidate sheet counts, approvals, taxonomy, placements, runtime or stage. Rule-only descriptions prioritize the active mixed P01; the agriculture visual chain remains the next pending separate visual task. Rules do not identify the technical probe Shiba, Suit or CommonTree as approved assets. Next visual task for these paths: review existing recovered civilian parent candidates without duplicates, then obtain independent missing group/type sheets. No artistically approved preparation before complete chain. No new Godot render or device evidence.

### New exact local-rules pins

| Node document | Git blob |
|---|---|
| [animals/RULES.md](animals/RULES.md) | `146ca77e9ba00db692be24725bf092e35acdafe5` |
| [animals/urban/RULES.md](animals/urban/RULES.md) | `88b9f0ab5cea404af9e6a6e92885fac4785931eb` |
| [animals/urban/dogs/RULES.md](animals/urban/dogs/RULES.md) | `59f3a87a67a2590d613aa85a4e0f784374c92327` |
| [characters/RULES.md](characters/RULES.md) | `d11e03d532271dc8ed6554b88eaaf7462631d93c` |
| [characters/civilian/RULES.md](characters/civilian/RULES.md) | `c1c71b17bed70d9684edd89e91892dce291e6bbc` |
| [characters/civilian/clothing/RULES.md](characters/civilian/clothing/RULES.md) | `efcb857d8773863ccab9b161a6e0166840a28796` |
| [characters/civilian/clothing/formal/RULES.md](characters/civilian/clothing/formal/RULES.md) | `dcffdd36b54aa5849fc6baa017798dc254a72e9e` |
| [street_furniture/RULES.md](street_furniture/RULES.md) | `9d2b44ce90a244082861b017f8a323d6fa07c9b5` |
| [street_furniture/lighting/RULES.md](street_furniture/lighting/RULES.md) | `2ad39740e3e485feebc8db4a3cb5615147736cea` |
| [street_furniture/lighting/lamps/RULES.md](street_furniture/lighting/lamps/RULES.md) | `f7c9cf0db8339bacd79032f0b6ec12d53350f9b8` |
| [vegetation/RULES.md](vegetation/RULES.md) | `02d069f82beaceea22f42152899f987d6b736842` |
| [vegetation/trees/RULES.md](vegetation/trees/RULES.md) | `ce4ea339876cb3e220f8b678af11cdb662bfae6e` |
| [vegetation/trees/deciduous/RULES.md](vegetation/trees/deciduous/RULES.md) | `6dc2634fbfd230afb9ddd36884485aa6b40912dc` |
