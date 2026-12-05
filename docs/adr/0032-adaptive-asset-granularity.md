# ADR-0032 — Adaptive asset granularity
2026-11-30 / Accepted by owner / PR #13 / S01.

## Context
A city of hundreds of thousands of buildings requires practical authoring and bounded build/runtime costs. GRAC supports shared nodes at arbitrary useful scales; maximal decomposition into every physical detail is not a goal.

## Decision
Prefer reusable, complete parameterized assemblies (window, storefront, floor, facade, roof, vehicle, tree, lamp). Promote a subpart to an independently versioned DAG node only for demonstrable cross-assembly reuse, independent variation/behavior, expensive production, or meaningful invalidation savings. Keep incidental hardware and detail internal to the asset; material slots can reference shared material profiles without requiring separate geometry nodes. Inheritance and composition remain independent; do not constrain the DAG to fixed levels or a tree. A complete building or chunk may itself be a cached resource when justified.

The compiler first resolves a compatible verified whole-node hit; only a miss requires descending into its dependencies, subject to the existing metadata/closure verification contract. Embedded vs external dependencies are explicit. Logical asset boundaries do not dictate runtime nodes, mesh splits, draw calls, or OCI package boundaries. Batch/merge, instance and generate LOD offline based on measured costs; do not create a network request/package for each cheap primitive. Preserve independent geometry/material/placement/state facets where implemented; do not force a geometry rebuild for placement-only changes. See the normative rules in [GRAC ICD](../RECURSIVE_ASSET_COMPILER.md).

## Consequences and verification
Trade-off: fewer independently replaceable internals, simpler recipes and less metadata/transport overhead. Split later if evidence justifies it; avoid changing published versions in place. Review candidate catalogs for reuse, authoring complexity, cold/warm builds, dependency invalidation, package count/bytes, geometry and runtime cost. Unknown cost is NOT_MEASURED. No new numeric gate, schema, component ownership, compiler implementation or CI policy is authorized by this decision. S01 remains REWORK. The previous DAG01–DAG04 proposal for compulsory atomization is superseded; migrate the current urban facade through reusable window/floor/facade modules, with actual geometry/render parity before adoption. Multi-building fixtures are diagnostic only; no city expansion before existing gates.
