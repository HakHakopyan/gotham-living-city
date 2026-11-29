# ADR: central integration repository and independently versioned components

Status: agreed direction; migration pending. Scope: S01 tooling only. The existing gotham-living-city repository remains the central integrator and product source of truth. No city expansion, no changes to prod or currently running CI.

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
Go code: versioned Go modules with go.mod/go.sum; local go.work for development only, not a release dependency. Python/Blender/Godot adapters: versioned source bundle or package with an explicit entry point, runtime compatibility, declared input/output paths and schema versions. Materials/GLB/PNGs: immutable artifact manifest with content SHA-256, license and provenance; do not rely on an expiring Actions artifact as a durable source for a release. Blender and Godot remain external toolchain dependencies.

Central lock (future components.lock.json): component ID, repository URI, semantic version, exact commit SHA or immutable package digest, contract/schema version, compatibility constraints, dependencies and expected artifact hashes. No branch heads or latest in integration builds. Record exact resolved graph, toolchain, central source SHA and artifact hashes in release/build manifest. Do not use runtime reflection or network RPC where a simple process adapter or package suffices.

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
