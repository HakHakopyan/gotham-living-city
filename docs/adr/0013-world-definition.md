# ADR-0013 — World Definition and contextual street fixture
30.11.2026 / S01 / Accepted design by owner; integration pending / PR #14.

## Context
Owner requests a separate reusable declarative world/preset module and a minimal contextual fragment: Gotham City → district → street → old_01, with one car, lamp, pedestrian and tree. Existing sdk/registry.json is a build registry, not a world definition; city/district_layout.gd is currently authoritative for geography.

## Decision
World Definition is a future independently versioned, engine-neutral data component in the local_snapshot monorepo. It owns JSON schemas, world placement definitions, catalogs of model references, preset composition and resolution. Architecture owns geometry, Materials owns PBR, Render owns export, Runtime owns simulation, Core orchestrates; no duplicate implementation or reverse dependency. Component registration and exact pins require coordinated integration and ICD update before activation. JSON is authoring source after verified migration; compile resolved data to mobile resources offline.

Hierarchy: city → district → street → placed entity; category → family → model → variant/preset → instance is a separate catalog axis (vehicle make/model/generation/trim included). Spatial parent and preset inheritance are independent. Typed per-domain defaults resolve city, district, street, model/variant then explicit instance overrides; model constraints cannot be overridden. Maps merge by key, arrays replace explicitly; no implicit null deletion; reject cycles, missing references, incompatible types and duplicate IDs. Stable seed and sorted IDs determine variants; persist resolved choices, never regenerate geography on application restart. Static definitions separate from mutable World State (traffic positions, occupancy, weather, pedestrian state).

## Minimal fixture
The non-runtime example in docs/examples/world-definition-s01.json is a proposed contract fixture, not a new city or authoritative map. Preserve old_01 at Godot X/Z -44/-44, dimensions 23×25×29 m and existing road grid. Proposed street along X at Z=-22 follows existing road center, width 12 m. New object IDs are provisional; coordinates illustrative and require sidewalk, curb, accessibility and collision validation before adoption. Building floor/roof presets are planned references, not claims about existing geometry. No new asset, population simulation, runtime change or S02/N05 implementation in S01.

## Alternatives
Engine scenes as source create coupling; independent per-building JSON duplicates shared context; universal untyped inheritance permits invalid overrides. Choose typed data composition with explicit provenance and versioning.

## Verification and rollout
First register schema and resolver after coordinated ICD/lock approval; validate refs, deterministic resolution, override order, bounds, stable IDs, migration equality against current layout, and exact pins. Migrate old_01 without geometry/render change, compare resolved manifests and actual A/B/C. Context props and full street runtime remain gated by S01 art/device acceptance; fixture may guide design now. No claim of implementation or acceptance from this ADR.

Integration destination: PR #13, source PR #14 / c2d583b85856c9411dcb7d5ed0cef9e9cab59649. Keep implementation and component registration separate from this documentation transfer.
