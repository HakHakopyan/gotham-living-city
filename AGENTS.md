# Agent instructions
Use Godot 4 and typed GDScript. Keep city geometry, road topology and stable IDs fixed. Separate simulation from rendering; inject clock and seeded RNG for tests. Version saves; use bounded offline catch-up. Never collect routine data without opt-in or commit personal data. Stop rendering when wallpaper is invisible; profile on Nothing Phone (3). Use original/licensed assets. Validate Android WallpaperService and Glyph SDK before promising support. Keep changes small, document tests and limitations. Develop on Apple Silicon MacBook M2. Do not claim tests passed unless executed.

## Build troubleshooting
For every CI failure, read the failed job log and append the run URL, exact error, diagnosis (distinguish hypotheses from confirmed causes), fix commit and verification status to docs/BUILD_TROUBLESHOOTING.md. Do not waive APK signature or manifest validation to obtain a green build. Verify downloadable artifacts before reporting success. Device installation and wallpaper lifecycle tests are separate from CI.

## Art pipeline
Use the single-street milestone; do not expand city districts before device art/performance approval. Keep canonical dimensions and IDs. Blender sources or generators, GLB, reference renders, provenance and geometry budgets must remain traceable. Consume the same validated runtime artifact in Godot/Android. Offline renders are not mobile screenshots; no claim of photorealism or battery performance without physical device validation. See docs/ART_PIPELINE.md.

## APK naming and traceability
Every CI-generated APK must have a unique, human-readable filename: `gotham-v<versionName>-build<GitHub run number>-r<run attempt>.apk`. Derive the version from the Android export preset, not a hardcoded duplicate. Include the exact published filename in SHA256SUMS.txt and user-facing download instructions. Do not reuse generic names such as gotham-preview.apk for published APKs. Preserve package ID unless intentionally creating a separate app; a filename change does not change Android versionCode or signing identity. Carry this rule into all future Android build workflows.

## Mandatory stage gates
Before any project work read docs/DEVELOPMENT_STAGES.md and docs/STAGE_VALIDATION.md. The gated sequence is authoritative for implementation order: hero building → single street → integrate into fixed city and functional Android live wallpaper → device acceptance → expansion → simulation and personalization. Work only on the current permitted stage. After implementation run initial checks and a separate review plus repeat validation on a clean checkout of the exact commit, including affected regression tests. Log evidence, unresolved defects and acceptance in STAGE_VALIDATION.md; CI failures also go into BUILD_TROUBLESHOOTING.md. Do not mark DONE or advance without required device/art approval. No weakening gates, no unsupported performance claims. If criteria conflict with older ROADMAP.md, the staged plan governs execution; ask the owner before changing scope or acceptance thresholds.

## Visual quality gate
Follow P01–P10 in docs/ART_PIPELINE.md. Download and actually inspect the real Blender/Godot PNG artifacts before offering a device test candidate. Record explicit REWORK, BLOCKED or CANDIDATE with evidence in docs/STAGE_VALIDATION.md; never claim an unseen image was reviewed. Do not send routine intermediate APKs to the owner. Missing screenshots or failed image/technical checks block candidate delivery, and final physical-device acceptance remains mandatory.

## Gotham SDK
Read docs/GOTHAM_SDK.md before art tooling changes. Prefer the CLI and existing Blender/Godot adapters over per-asset CI rewrites. Keep registry IDs immutable, dependency graph explicit and geometry budgets enforced. Source fingerprint is not a trusted artifact cache key. No stage or art acceptance inferred from technical SDK success. Use a separate SDK test pass and real artifact verification; do not expand beyond S01.

## Material library
Use assets/materials/catalog.json and docs/MATERIAL_LIBRARY.md. Assign stable material IDs instead of per-building color constants. Lock source maps, keep color and data map semantics distinct, validate physical UV dimensions and catalog hashes. Do not mark material approved based on a swatch or a green CI; review real neutral and atmospheric renders. Approved revisions must not be silently changed; record new variants separately.

## Pipeline Core
Use docs/PIPELINE_CORE.md and `gotham pipeline` as the single task runner. Declare each new adapter's dependencies, exact input files, owned output files and validators. Preserve technical versus art/device review boundaries; do not treat local checkpoint reuse as clean acceptance or a shared cache. Use fresh clean CI for repeat validation. No S02 before S01 acceptance.

## Central component integration
Follow docs/COMPONENT_INTEGRATION.md. All current component source groups are pinned in components.lock.json; update component version, exact blob pins and dependent compatibility versions explicitly when changing owned files. Verify lock before integration. Do not claim external packages or separate repositories exist while layout is local_snapshot. Central integration manifest and actual APK verification are mandatory; stage/visual gates unchanged.

## Mandatory component boundaries and extraction readiness
Read [docs/COMPONENT_BOUNDARIES.md](docs/COMPONENT_BOUNDARIES.md) before any change. Treat it as the binding component ICD and ownership policy; the current local_snapshot layout is intentional. Identify the owner, declared dependencies, public contract and version impact before editing. Never mix domain responsibilities, introduce implicit dependencies, duplicate implementations, or let central orchestration absorb component logic. Update lock, tests and ICD together. Do not physically split repositories without the extraction checklist and clean integration evidence. Continue work automatically within the current permitted stage; stage and device/art gates remain mandatory.

## Mandatory project history and architectural decisions

Start with [docs/README.md](docs/README.md), [DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md), current stage and evidence, and applicable [ADRs](docs/adr/README.md). One canonical document per responsibility. For every substantial change add a short chronological log entry (stage/task ID, date, owner, reason, decision, alternatives when relevant, changed files/versions, base/PR/commit, verification or PENDING, limitations and next permitted action). Link detailed evidence rather than copying it. If the final commit SHA is not yet known, record the base and PR and reconcile the tested SHA after CI; never invent it. Major changes to architecture, dependencies, ICD/schema, tooling/cache, security or acceptance policy need a numbered ADR before implementation; record alternatives, trade-offs, verification and supersession. Changes to stage scope/gates, incompatible public contracts or prod require owner agreement. Keep historical records; corrections append, never silently rewrite. Update architecture/commands/ICD only when their contracts change. Do not start a new CI by moving the branch while current checks run; prepare records for the next permitted commit. Keep STAGE_VALIDATION, BUILD_TROUBLESHOOTING and CI_OPTIMIZATION as separate authoritative evidence journals. No new status or ADR replaces technical, artistic or device gates.

## Mandatory art direction — Urban Gothic Noir

Before any visual change read [docs/ART_DIRECTION.md](docs/ART_DIRECTION.md). Follow its architecture, materials, light and composition rules; never substitute a medieval castle, franchise copy, concept art or successful CI for actual mobile-rendered urban quality. Current task N01/S01, then N02–N04 only within S01; future steps do not authorize bypassing DEVELOPMENT_STAGES. Record real visual evidence and specific defects in STAGE_VALIDATION. Existing technical/device/art gates remain mandatory. Art workstream PR #14 is independent of CI optimization; do not make unrelated infrastructure changes.

Use the A–E layered evidence sequence in ART_DIRECTION/ART_PIPELINE. Capture the real same-asset A/B/C frames with matching cameras, unchanged neutral A/B lighting. Preserve existing visual and technical checks; label D/E NOT_IMPLEMENTED until actual effects exist. Follow ADR-0008. Do not equate evidence completeness with visual approval.


## Parallel workstream coordination
Before each art iteration follow the owner-approved [coordination rules in COMPONENT_BOUNDARIES](docs/COMPONENT_BOUNDARIES.md#координация-параллельных-потоков-s01-30112026). Inspect current parallel PRs and shared-file diffs read-only; preserve both implementations, avoid duplicate render mechanisms, and never modify or merge another workstream. Keep the existing stage gates and active-CI protection.

## Reference-to-Realtime / Performance by Design
Follow [ADR-0012](docs/adr/0012-reference-to-realtime.md) and ART_DIRECTION before art work. Build actual Cycles reference on the real asset, diagnose each visual gap, then transfer economical effects to Godot Mobile with matched evidence. Generalize algorithms, not individual recipes; no object-ID special cases in shared mechanisms. Preserve dynamic time/weather and existing budgets/gates; distinguish measured device cost from CI metrics. Coordinate material/geometry/weather work through current public contracts. Do not introduce a new registered component or infrastructure without separate integration approval.

## Architectural Realism and city-scale design
Follow ART_DIRECTION §11 on every art change: restrained, physically credible architecture; reusable components, LOD-compatible geometry, shared resources and measured cost. Long-term city size is not a device capacity claim. Preserve current S01 scope and budgets; do not implement later-stage streaming or duplicate World Definition/Weather Studio in PR #14.
