# ADR-0026 — Recursive Asset Compiler (GRAC)
Date: 2026-11-30; status: Accepted direction (EC01; implementation and verification in progress); scope: existing Go SDK; baseline fcef6e2d6f49dc71e76d5e5dd56f12df91f76ba9, PR #13.

## Context
World Definition v1 resolves presets, but old_01_geometry.py is an imperative per-building recipe and the current Blender adapter produces complete geometry/export/reference frames together. AC02 reuses coarse task packages only. Owner requests common windows, floors, buildings, cars, people and arbitrary nested shared resources be reusable across objects and builds.

## Decision
Use one global typed DAG of immutable versioned AssetNodes in the existing Go Core, with separate inheritance and composition. Compute deterministic recipe keys from exact scoped inputs and dependency keys, then verify actual content/package digests and pinned dependency closure. Top-down lookup at every depth, bottom-up compile misses, global per-key memoization/singleflight; bounded concurrency. Local CAS plus trusted GHCR content packages (pack small elements, standalone expensive assets); no new registry service or per-element workflow. Separate model geometry/material/binding/export/render/state facets. Python only as Blender or transitional oracle adapter. See [GRAC ICD](../RECURSIVE_ASSET_COMPILER.md).

## Alternatives
Per-building scripts, tree of private copies, version-only cache, global SHA invalidation, GHCR as distributed lock, mandatory Blender per primitive and second scheduler rejected. Kotlin adds a new runtime without benefit for existing Go Core. Preserve existing adapter/geometry until tested replacement is equivalent.

## Consequences
Schema/ownership evolution requires explicit approval and pins. Metadata resolution before payload restore; standalone vs external refs must be distinguished. Concurrent cross-run duplicate work may happen; immutable publication and quarantine protect correctness. Added complexity and network cost must be measured, not assumed beneficial. No stage/runtime/art change; retain FULL and device/visual gates. Owner authorized EC01–EC10 implementation with consecutive fast-forward commits before final CI reconciliation. No default-path promotion before equivalence.

Owner clarification: GRAC public length unit is centimetres, including Mesh IR and placement. Fractional cm only as required; metres at Blender/Godot export boundary. Explicit schema and key invalidation; no released asset mutation.
