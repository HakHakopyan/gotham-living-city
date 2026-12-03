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

## Vehicles — initial tree

Each line below is a node, not an existing approved asset. Civilian and military are disjoint top-level branches; air and water types sit within their respective branches.

```text
vehicles/
  civilian/
    passenger/
      compact/
      sedan/
      executive/
      coupe/
      convertible/
      station_wagon/
    public_transport/
      taxi/
      bus/
      tram/
      trolleybus/
    commercial/
      postal/
      bakery/
      cargo/
      delivery/
      tow_truck/
    emergency/
      police/
      ambulance/
      fire_engine/
      utility/
    aviation/
      passenger_aircraft/
      transport_aircraft/
      helicopter/
      airship/
    naval/
      ferry/
      tugboat/
      cargo_ship/
      motorboat/
  military/
    wheeled/
      jeep/
      transport_truck/
      armored_car/
      apc/
    tracked/
      light_tank/
      medium_tank/
      heavy_tank/
      engineering_vehicle/
    aviation/
      fighter/
      bomber/
      transport_aircraft/
      helicopter/
    naval/
      patrol_boat/
      transport_ship/
      warship/
```

For example, the bakery delivery vehicle is reviewed against the world root, vehicles, civilian, commercial and its own bakery sheet, in that order. Fictional period-consistent designs; no new military placement or gameplay authorized.

## Other family trees — initial proposed taxonomy

```text
architecture/
  districts/poor, residential, wealthy, business, industrial
  buildings/residential, commercial, civic, industrial
  elements/windows, doors, cornices, fire_escapes, roofs
characters/
  civilian/adults, children
  civilian/occupations, uniforms
  military/adult_personnel, uniforms
animals/
  urban/cats, dogs, birds
  service/dogs, horses, messenger_birds
vegetation/
  trees/deciduous, coniferous
  shrubs/evergreen, deciduous
  climbers/vines, ivy
  flowers/beds, planters
  ground_cover/grasses, herbs
street_furniture/
  lighting/lamps, fixtures
  seating/benches
  services/kiosks, bins, hydrants
  signage/street_signs, bollards
urban_surfaces/
  roads/asphalt, cobbles
  sidewalks/paving, curbs
  facade/brick, stone, metal, wood, glass
```

Comma-separated names are sibling nodes; further subdivisions by function, species, clothing role, breed, etc. are allowed. Seasonal and weather states are variants unless they require a distinct semantic type. All active types still require the complete world weather/time review matrix. Children remain civilian; service animals use plausible equipment, not anthropomorphic clothing. Proposed branches are not acceptance of as-yet unseen images.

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

Existing root images are preserved at their archive paths; full-size binaries have not been published to Git. The new subgroup and leaf sheets, local rules and approvals are **NOT_RUN / BLOCKED_REFERENCE** for production adoption. Do not copy root boards into descendant directories to fake coverage or call a directory name an approved reference. Register nodes as they receive actual references. Latest four boards are candidates, not approvals. See [category registry](category-references.md) and [visual rules](visual-direction-lock.md).

Approval: owner approved hierarchical reference policy in conversation («Хорошо закрепи»). This records agreement on structure and inheritance; no separate approval of future images, proposed leaf designs or new world placements.
