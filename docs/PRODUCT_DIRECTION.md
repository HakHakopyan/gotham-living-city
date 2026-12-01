# Product Direction — binding decision (ADR-0049)

01.12.2026 · owner clarification · S01 diagnostic scope.

## Product
Universal city engine; Gotham is its first data package. A persistent, fully three-dimensional stylized cinematic noir city, observable from arbitrary valid external viewpoints, not a set of staged shots or a fixed camera route. The accepted Concept Lock R1/R2/R3 hierarchy and Stylized Noir Art Bible are authoritative. Aim for expressive illustrated 3D animation, not photorealism, flat low-poly or childish caricature. Other cities may select their own art direction and district profiles without changing generic engine logic.

## Non-negotiable invariants
- World-space geometry, surface history, motivated light and weather. Camera can change viewpoint and LOD, never city topology, asset identity, material identity, lighting placement or weather state. No view-specific facade tricks. LOD preserves recognizable silhouette and material character; no unverified mobile savings.
- Build shared, complete, reusable asset families, not a collection of unrelated hero props. District profiles define what belongs where and condition/maintenance; an explicit city art direction defines how forms, materials, wear, light and atmosphere are expressed. Static age and stylized wear are independent of runtime wetness and snow.
- The old imported model, old_01 geometry recipe, historical hero captures and RQ photorealistic experiments are regression/comparison evidence only. Keep their IDs, geometry, coordinates and pins intact. old_01 also names the existing placement in the isolated lab; that placement is not a mandate to improve the old mesh. New candidate resources can occupy this slot in diagnostics, not silently replace production. No default return to old_01 art, no automatic new RQ experiment, no production migration.
- S01 remains REWORK. S02+ production expansion, APK/release and owner/device gates remain unchanged. Within S01, the approved World Lab and reusable style kit are the active visual work; multi-city/district fixtures are diagnostic only. This decision does not authorize edits to the separate PR #14 branch or prod.

## Work selection
Before each increment read this document, the current active task in CURRENT_STATE, AGENTS, the Art Bible and Concept Lock. Reconcile actual branch/CI and recent journal evidence. Record task ID, exact scope, previous result, expected new visual or technical evidence, affected components and next action. If work repeats a closed experiment, targets the legacy model, or shifts the art style without approval, stop that proposed work; use the current active task instead. A genuine regression in the historical fixture may be investigated to preserve required CI, without making it the art project again.

## Visual evidence
Review actual GRAC clay/slot preview before expensive rendering; then inspect actual Godot images and continuous camera motion at fixed world state: front/back/sides, elevated and street level, close and distant external views, day/dusk/night and representative weather. Use the same asset bytes, camera path and light/weather state for A/B; permit camera-dependent physically meaningful view response, culling and LOD only. Fixed views are reproducible tests, not the intended experience. Record hashes, observed defects and owner/device acceptance separately. If no real frames, mark visual result pending/blocked, never substitute concept art. No numerical aesthetic score or performance promise without evidence.

## Next bounded increment
AD01: validate the existing district window/entry and dry road candidates against the approved stylized concept; introduce an explicit data-driven Art Direction Profile (coarse form/detail scale, palette and illustrated wear, lighting/atmosphere intent). AD02: use existing World Lab and capture path for actual all-sided comparisons on those reusable candidates and shared world-space lighting/weather; no new renderer or duplicate pipeline. AD03: iterate only on visible defects, then owner and mobile acceptance. District GHCR variants, alternate-family catalog and physical surface adapters are separate open technical tasks; do not generate mass variants or new districts until visual evidence supports the chosen profile. Do not reopen closed EC/C/O1 cycles unless a concrete regression requires it.

## Retirement clarification — ADR-0051
Owner subsequently requested removal of old_01 and its active dependencies, rather than indefinite preservation as a fixture. The historical freeze above is now only a temporary migration restriction: no new dependency or visual work on that model; preserve its history via Git, not the active product tree. Separate generic engine tests on synthetic fixtures from city content validation and visual acceptance. Existing production compatibility checks are temporary until replaced by equivalent independent contracts; no silent renaming of the failed building, no gate bypass and no edits to prod or PR14. See [ADR-0051](adr/0051-content-independent-engine-tests.md).

### ADR-0052 — content independence
The generic engine is tested on independent fixtures and receives all object references and input/output contracts explicitly. No product asset ID or default city registry/palette may be a required input of generic planning or tests. Existing legacy adapter and content-specific checks are temporary migration scope only. The new job adapter is part of Pipeline Core, not a second pipeline. Keep actual art/device and release checks as distinct product gates.

### ADR-0053 — prevent repeated dependency drift
[Definition Independence](DEFINITION_INDEPENDENCE.md) is mandatory. New product-bound generic code and test dependencies must be rejected. Product composition is explicit; existing legacy debt must shrink. Content-free SDK and portable Weather verification do not replace actual visual/device acceptance or authorize expansion.

## Owner clarification — direct delivery (01.12.2026)
The [mandatory execution rule](../AGENTS.md) supersedes indefinite preservation of rejected pre-release implementations and obsolete compatibility checks. Deliver the requested outcome in coherent large increments, omit intermediate work that does not directly contribute, and remove rejected content and its exclusive dependencies instead of maintaining transitional adapters. Keep reusable components, Git history, actual supported consumers and current safety/art/device/release gates. Return to art after the direct retirement work; no new infrastructure project.

The rejected pre-release producer, its registry and original model are now deleted from the active tree, not maintained for compatibility. Historical records refer to Git history. Active integration uses native candidate resources with independent Godot validation; no APK/release authority until current acceptance. Use actual current CLI and CI contracts, not historical task examples.
