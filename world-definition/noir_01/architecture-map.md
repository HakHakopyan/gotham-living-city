# World architecture — Noir_01

Scope: existing S01 street; diagram derived from approved boundaries. No new placement or engine is authorized. This is a world-specific map, not the shared architecture contract.

```mermaid
flowchart TB
    H["Owner-approved reference set<br/>3403 primary"] --> V["Visual Direction Lock"]
    V --> D["Noir_01 Definition<br/>candidate authoring profile"]
    C["Existing fixed world layout"] --> G["Shared GRAC / DAG / CAS"]
    D -.-> A["Architecture"]
    D -.-> B["Vehicles: civilian + military"]
    D -.-> P["Vegetation"]
    D -.-> S["Street furniture"]
    D -.-> R["Characters: civilians, adults and children, adult military"]
    D -.-> N["Animals: urban + service"]
    D -.-> U["Urban surfaces"]
    A --> G
    B --> G
    P --> G
    S --> G
    R --> G
    N --> G
    U --> G
    M["Shared Material Studio"] --> G
    G --> K["Prepared data"]
    K --> E["Godot Mobile"]
    L["Lighting Studio"] --> E
    W["Weather Studio / unified state"] --> E
    E --> Q["Art Quality Gate<br/>all canonical conditions"]
    V --> Q
    Q -->|REWORK| D
    Q -->|Candidate| O["Separate owner / device acceptance"]
```

- Solid: existing generic contracts or intended data flow; dashed: proposed category-profile integration, not implemented separate compilers.
- Existing art scope: no new military units, animals or other placement in the frozen comparison. Separate diagnostic content only until approved.
- Mandatory conditions: day, lilac dusk, wet night, snowfall, thunderstorm, foggy morning and future canonical states; storm/fog are targets, not verified support.
- Actual state: [CURRENT_STATE](../../docs/CURRENT_STATE.md). Shared [architecture](../../docs/ARCHITECTURE_MAP.md). [References](category-references.md) and [rules](visual-direction-lock.md).
