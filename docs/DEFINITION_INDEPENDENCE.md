# Definition Independence — architecture and verification rules

01.12.2026 / ADR-0053 / applies to every generic component and service.

A Definition is an input instance of a versioned contract, not an engine dependency. Product composition chooses the city, catalog, asset refs, style and concrete adapters; the generic implementation receives those explicitly. A semantic kind, compiler identifier, schema or material-role contract is allowed; an individual building, palette or product ID is not a generic default.

| ID | Binding rule |
|---|---|
| DI-01 | No concrete product/object IDs in reusable components. |
| DI-02 | No embedded paths to concrete product Definitions, registries or assets. |
| DI-03 | Pass dependencies explicitly through constructors, parameters, job manifests or typed ports. |
| DI-04 | Version and verify contracts across components, not content-specific assumptions. |
| DI-05 | Missing selected content must be rejected or handled by an explicit contract; no silent product fallback. |
| DI-06 | Generic unit/component/integration tests use synthetic fixtures independent of city packages. |
| DI-07 | Test interchangeable IDs, sizes, material roles and compositions; reject invalid inputs. |
| DI-08 | Run the existing static import boundary gate plus Definition Independence checks. |
| DI-09 | Build and test components in isolated content-free workspaces; preserve actual content/device gates separately. |
| DI-10 | Dependency direction: product composition -> engine contracts; never engine -> concrete product content. |

## CI enforcement

The existing import boundary validator invokes a Definition Independence ratchet. Go AST (including direct literal concatenation), Python AST and lexical scanning of GDScript/shaders/scene files and shell identify concrete data paths and known IDs discovered from Definition files in the original, previous and current trees. It also scans source files outside the central component locks, including Weather Studio. Current product roots: world-definition, cities, content, products, and the historical registry. Versioned schema and exact structural lock paths are allowed. Workflow YAML is a composition boundary, not part of this source-literal scan. The rule implementation, its negative tests, and its explicit absence probe are three exact self-referential exclusions; no service or adapter is exempt.

Compare occurrence counts by path/kind/value against original commit 1e20de80e59b97083b3297651105b1ab6acf7727 and the immediate previous integration candidate. Fail on new occurrences, new source locations/files (at file granularity) or reintroduced retired occurrences. The report lists each surviving occurrence with source line. A green ratchet means no newly detected debt, not no debt. The original anchor is historical evidence; do not reset it, add broad exclusions or change detection to obtain a green build. Moving a dependency to a new source file is not a fix. Legitimate product selection belongs in explicit composition data.

Content-Free SDK is an additional job of the existing SDK workflow: copy tracked Go sources, go.mod/go.sum and JSON testdata only; no city data, registry, tools, artwork or documents. Run all packages with race tests, vet and build; then run the same binary against two synthetic job manifests with different asset IDs and dimensions. Verify actual mesh digest, bounds, face count and resume. No graphics tools required. No test filtering. Missing data fails the test, not a fallback. The workspace isolation is not a security sandbox.

Content-Free Weather creates a minimal Godot project from tracked addons/contracts, portable tests and explicitly needed Python helpers; no lab scene or city assets. All standalone test scripts and portable Python tests execute there. The existing external sample GLB roundtrip and real-weather captures remain separate. Existing Godot checks invoke the isolated probe; Weather Studio workflow preserves its separate evidence. Runtime/Lighting/Material Studio content-specific portions still need isolation migration; do not claim independent support until actual tests prove it.

## Review and completion

For each change: identify composition vs generic scope, declare inputs, update lock pins if owned source changes, run negative tests for new contracts, run actual isolated checks and selected content gates. New service onboarding requires its own independent test coverage; tests must not load a concrete product fixture from checkout. No weakening of public compatibility, device, art or release gates. Static scanning cannot prove dynamically computed dependencies or catch every ID/path; code review, dependency injection and actual isolation remain mandatory. No branch protection changes performed. The rejected model's legacy producer/scene/data still require migration and physical deletion from the active tree; history remains in Git. S01 REWORK.

### ADR-0054 — service isolation increment
Material/Lighting Python contract tests now use synthetic data and a no-product-data workspace. Portable Lighting Studio declares its inputs in [lighting-lab job](examples/lighting-lab-job.json) and uses the existing Pipeline Core without the city project or building registry. Runtime scene injection and semantic material roles have additional tests. Old visual candidate catalogs are retired; remaining original legacy production and historical capture still constitute migration debt. Verify actual CI before claiming these new checks passed.
