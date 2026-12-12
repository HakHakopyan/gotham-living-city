# Product Direction — universal world engine

## Product goal

World Factory turns an approved visual direction into a living 3D world. The city follows its visual references. Lighting, weather, transport, people, and the surroundings interact under shared world rules.

A persistent, fully three-dimensional world observable from arbitrary valid external viewpoints. Concrete world identity, reference set, visual direction, geography, categories and conditions belong to versioned Definition content selected through [CURRENT_STATE](CURRENT_STATE.md), never to generic engine defaults.

## Invariants

- Before creating a world or changing its direction, prepare the references, visual rules and world architecture map; record approval from the owner or explicitly delegated human reviewer. Follow [World Authoring](WORLD_AUTHORING.md).
- Stable approved topology, IDs, physical scale and placements; world-space lighting/weather and view independence. Cameras observe the world rather than drive its materials, topology or lights. LOD preserves the approved form and material character.
- Separate geometry, appearance and runtime state. Reuse complete parameterized families, shared materials, the Go GRAC/DAG/CAS and portable runtime adapters. [Definition Independence](DEFINITION_INDEPENDENCE.md) is mandatory. Never introduce product asset IDs or a default palette into generic code or tests.
- Retired producers, rejected models and superseded experiments remain historical evidence in Git, not active authoring tasks. No implicit revival, alternate pipeline or unapproved production expansion.
- The active task and authorized stage are determined by CURRENT_STATE. Existing [stage gates](DEVELOPMENT_STAGES.md), independent repeat, owner/device acceptance, privacy, signing and release restrictions remain mandatory. No change to production or other branches without approval.

## Workflow

Read AGENTS, the selected world contract, previous actual evidence and affected ICDs. Reconcile exact HEAD/CI. Work in large coherent increments, compare with the original approved target and inspect actual GRAC previews and matched Godot frames. Verify all canonical time/weather cases, representative valid views and motion; preserve controls in A/B. Missing evidence is BLOCKED/NOT_RUN; technical success is not art or physical approval. Update the world contract only after recorded human approval of changed direction/scope, and update the [shared architecture map](ARCHITECTURE_MAP.md) when shared boundaries or data flows actually change.

Historical decisions remain available in [ADR history](adr/README.md); current product-specific decisions and evidence are resolved via CURRENT_STATE.
