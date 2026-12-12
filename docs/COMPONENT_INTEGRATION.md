# Central integration and independently versioned components

Decision index: [ADR-0002](adr/0002-component-boundaries.md). The historical extraction proposal below is not the current implementation plan; the binding [component boundaries](COMPONENT_BOUNDARIES.md) and owner-approved local_snapshot layout govern.

Status: local-snapshot integration is the owner-approved current layout; external extraction is optional and deferred. Scope: S01 tooling only. The existing gotham-living-city repository remains the central integrator and product source of truth. No city expansion, no changes to prod or currently running CI.

## Decision
Component source repositories can evolve independently. The central repository pins exact compatible versions, resolves dependencies and runs integration, visual review, clean repeat validation and APK production. A single executable is optional; use the appropriate packaging for each component. No network microservices or new runtime infrastructure merely to separate repositories.

## Proposed ownership
- gotham-living-city (existing): city layout, application, Android, Pipeline Core, central dependency lock and integration CI, approved product releases.
- gotham-materials (first extraction): material catalog contract, calibration and source locks, material adapter and lab tooling; immutable generated material bundles when available.
- gotham-architecture (later): architecture modules, geometry recipes and source/export adapters.
- gotham-render (later): renderer adapters, capture and lighting diagnostics; separate lighting repository only if independently useful.
- gotham-quality (later): geometry, artifact, visual and performance validators; separate optimizer only when needed.

Names other than the existing central repository are proposed, not created. Do not split all components at once. The existing monorepo remains buildable while extracting each module.

## Dependency and artifact contract
Go code: versioned Go modules with go.mod/go.sum; local go.work for development only, not a release dependency. Python/Blender/Godot adapters: versioned source bundle or package with an explicit entry point, runtime compatibility, declared input/output paths and schema versions. Materials/GLB/PNGs: immutable artifact manifest with content SHA-256, license and provenance; do not rely on an expiring Actions artifact as a durable source for a release. Blender is an external offline producer tool, Godot is the engine/runtime tool; neither is needed for Asset Build. Explicit prepared Engine Integration requires Godot, not Blender.

Target external lock (future extension of components.lock.json): component ID, repository URI, semantic version, exact commit SHA or immutable package digest, contract/schema version, compatibility constraints, dependencies and expected artifact hashes. No branch heads or latest in integration builds. Record exact resolved graph, toolchain, central source SHA and artifact hashes in release/build manifest. Do not use runtime reflection or network RPC where a simple process adapter or package suffices.

## Integration workflow
1. Develop component in its own repo; run unit/contract tests and publish a versioned immutable release/source bundle.
2. Open central PR updating that component's pin (and affected transitive pins if necessary). Do not automatically promote incompatible component releases.
3. Central CI resolves and verifies exact inputs; uses Pipeline Core DAG to run affected diagnostics. Invalidation based on complete input closures, including component versions and actual material bytes. A clean full run is still mandatory for acceptance.
4. Integration tests, real Blender/Godot frames, visual review, repeat validation and existing APK signature/manifest/ABI checks. Technical PASS is not art or device approval.
5. On rejection keep previous accepted pins intact; rollback by reverting the central dependency update. Only central repository publishes accepted product APKs; each carries version/build/attempt and manifest.
6. If private components are chosen, use least-privilege read access through GitHub App or scoped credentials. Never commit tokens; default GITHUB_TOKEN does not automatically access other private repos. Public visibility must be explicitly agreed before creating additional public repos.

## Migration order and acceptance
M0: finish current Core CI and preserve known-good baseline. M1: create only first component repo (materials), preserve source history where practical, define interface/contract tests and publish pinned baseline version; central repo can consume it in an isolated branch while preserving original local fallback during migration. M2: prove central clean build with external materials, compare actual hashes and frames to unchanged baseline, repeat validation; only then remove duplicate local implementation. M3: extract architecture/render/quality incrementally when there is a concrete benefit. S01 acceptance and existing DEVELOPMENT_STAGES.md gates remain authoritative.

Current limitation: available GitHub connector can manage branches/files/PRs in accessible repositories but has no repository-creation operation. New component repo creation and access need to be arranged before external dependency integration. No placeholder repository or fake released version is a valid dependency.

## Transitional central integration v0.6.0

Current seven production component groups are pinned in components.lock.json: architecture, materials, render (including lighting), quality, core (including GRAC), runtime and world_definition. This section originated at the six-component milestone; current lock is authoritative. Local snapshot versions are internal labels, not released external packages. Each records its Git blob IDs, base commit, contract version and exact component dependency versions. tools/integration/verify_components.py verifies actual source bytes, complete source ownership, absence of cycles, exact version compatibility and emits a SHA-256 manifest. The same lock is checked in artwork, engine, SDK and lighting workflows. The artwork and engine resolved manifests must match byte-for-byte before rendering/export.

The central Android CI preserves existing Pipeline Core checks and adds a build manifest with the central SHA, resolved components, both successful technical journals, geometry and visual-evidence hashes and versioned APK SHA-256. Product version 0.6.0-integration / Android versionCode 6; existing package ID remains unchanged. This is a technical integration candidate, not S01 artistic/device acceptance or actual live wallpaper. Previous APK signing identity is not stable (temporary CI debug key).

To update a local component: modify the owning files, explicitly bump the component version and update the lock to the exact new blob IDs/base commit; adjust exact dependent pins and run contract tests. No automatic lock rewriting during a build. Future external repositories use immutable release pins in an extended resolver; local layout currently cannot download external components. Physical separation needs repository creation and connector access. Prepare all components as groups now rather than waiting on materials; extract each in a separately tested PR without changing runtime behavior. Do not remove local sources until external handoff has been demonstrated.

Acceptance: current Linux SDK/contract tests, full clean CI, actual archive and manifest verification, second clean run, visual and device review. Earlier macOS tests were historical. No artistic improvement is claimed from repository restructuring.

## Normative boundary policy
The owner explicitly chose to keep source files in this repository for now. [COMPONENT_BOUNDARIES.md](COMPONENT_BOUNDARIES.md) is the binding ownership, ICD, dependency and extraction-readiness specification. The earlier extraction order is a future option, not an instruction to create repositories now. Do not mix responsibilities while sharing a repository.


## Current integration route (EC16/CP02)
The trusted GHCR prepared S01 bundle has completed the independent no-Blender consumer experiment, with fresh Godot handoff/tests/frames. Local snapshot source ownership remains unchanged. Select tool profiles before provisioning, restore by verified immutable digest, block on missing prepared dependency; do not invoke Blender implicitly. Existing FULL/APK fresh producer gates remain transitional and mandatory until separate acceptance. See [CURRENT_STATE](CURRENT_STATE.md), [COMPONENT_CI](COMPONENT_CI.md), [GRAC ICD](RECURSIVE_ASSET_COMPILER.md).
