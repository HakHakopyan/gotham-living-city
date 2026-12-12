# Gotham Pipeline Core — execution contract

## Why

The existing SDK, Blender generators, material lab, lighting calibration and GitHub workflows had overlapping execution logic and informal file handoffs. Core is the single local execution layer on Go, not another renderer or service. GitHub Actions provisions pinned tools, transports artifacts between isolated jobs and handles Android signing/export. Core owns the work graph and technical evidence inside each job.

Current behavior: [CURRENT_STATE](CURRENT_STATE.md), [GRAC ICD](RECURSIVE_ASSET_COMPILER.md), [CI-14](adr/0029-ci-profiles.md). Lower historical sections describe the original diagnostic phases.

## Local DAG modes and dependency contracts

These are local execution modes, not the CI profiles Asset Build / Art Production / Engine Integration / APK Release / FULL.

| Profile | Tasks | Result |
|---|---|---|
| fast | preflight | Actual architecture and material tests (Python/Pillow, no graphics tools) |
| definition | world_definition | Deterministic resolved world catalog |
| art | preflight → materials → lab_blender → hero_blender → art_validate → art_package | GLBs, packed .blend, nine Blender frames, catalog/provenance and validation reports |
| engine | handoff → engine_import → engine_tests → lab_godot → lab_compare → hero_godot → hero_compare | Godot imports/tests/smoke; six hero and three lab frames and paired metrics |
| review | art and engine in one workspace; engine_import depends on art_package | Complete technical art/engine evidence locally; no deployment |
| lighting | preflight + handoff → lighting_reference → lighting_import → lighting_sweep → lighting_fit → lighting_actual → lighting_compare | Locked reference, 24 test frames, independently rerendered candidate and metrics |

Every task declares file inputs, outputs, dependencies and a trusted Go adapter. The graph rejects unknown dependencies, cycles, duplicate producers and generated inputs without a transitive producer dependency. Default art execution is isolated serial, with a bounded optional lab/hero pair; GRAC has its own recursive DAG/CAS. The existing producer task IDs remain stable. No arbitrary shell instructions from JSON manifests. Existing Python validators and Godot scripts remain authoritative; Core also validates registry budgets and hero frame evidence. Art and engine share the exact manifest through the artifact handoff.

## Commands

From the repository root:

```sh
(cd sdk && go build -trimpath -o ../build/gotham-sdk ./cmd/gotham)
build/gotham-sdk pipeline plan old_01 review
build/gotham-sdk pipeline run old_01 fast
build/gotham-sdk pipeline run old_01 review
build/gotham-sdk pipeline status old_01 review
build/gotham-sdk pipeline diagnose old_01 review
build/gotham-sdk pipeline resume old_01 review
```

The default profile is review. Legacy `run old_01 art|engine|fast` delegates to this runner. The existing `plan ID MODE` is a legacy asset fingerprint/roadmap interface, not the executable task graph. For actual task planning use `pipeline plan`.

Provision only selected mode tools: Python/Pillow for validators, Blender for art/review, Godot/display/Vulkan for engine/review/lighting. Go-only `gotham ci verify-asset` is separate from local fast. Set GOTHAM_PYTHON, GOTHAM_BLENDER and GOTHAM_GODOT to local executable paths; CI sets GOTHAM_CAPTURE_XVFB=1. Lighting profile requires the exact locked run-65 reference artifacts; if expired or changed, fail and prepare a reviewed new reference. It is not a cache of a full build.

## State, safety and recovery

- build/pipeline/old_01-<profile>.json is an atomically replaced journal: per-task status, attempts, timestamps, error, input/output SHA-256, source fingerprint and technical/review state. CI uploads art, engine and lighting journals, including on failure. No credentials in journal.
- A single workspace lock prevents concurrent runs writing shared generated paths. On abrupt termination the lock may remain; verify that no process is active before manually removing build/pipeline/active.lock. There is no automatic stale-lock deletion.
- Before Godot editor import, Core creates a safe `build/.gdignore` marker. Offline review sources, duplicated assets and evidence stay in the filesystem workspace, not Godot's resource/import graph. Actual runtime assets under assets/generated and assets/pbr_downloaded remain importable; captures/validators access build evidence via ordinary file paths. The marker is idempotent and rejects symlinks or non-regular files.
- Fresh run clears only declared generated files; reject path traversal/symlinks and never recursively delete directories. Missing/empty outputs fail, even if an old file existed before a command. Input mutations fail.
- Resume requires the same source fingerprint (tracked source bytes, asset config, graph, executable hashes and local tool/environment identifiers). It may reuse only a declared safe material checkpoint with matching input/output bytes; reruns validation, import, rendering and non-file tests. Local journal resume is not the GRAC CAS or GHCR prepared package cache. GRAC and bounded verified producer/consumer modes are separate; clean acceptance uses a fresh run, not resume.
- diagnose compares declared file hashes and propagates stale dependency state; it is not a substitute for re-execution or a complete external environment audit. status reports recorded state, not current artistic approval.
- Technical pass yields AWAITING_VISUAL_AND_REPEAT_VALIDATION. Lighting JSON CANDIDATE applies only to its experiment, not the building or stage. No automatic APK delivery. Android export/signature/manifest/ABI checks remain in existing CI outside Core. Actual artist judgment, independent repeat validation, phone testing and stage progression remain mandatory.

## Historical architecture audit / next work (initial Core v1)

Use this core for new tools instead of copy-pasted runner scripts. Each future adapter must specify input closure, owned output paths, validators and dependencies. Current v1 supports old_01 and fixed workspace layout only. Before adding many objects, implement per-asset workspaces and immutable material revision dependencies. Shared cache requires environment-complete keys, immutable artifacts and verified outputs; do not generalize local checkpoints prematurely. Add event summaries from the journal rather than a broker/database. Bake/LOD/reflection and performance tasks should be added only as needed for S01. Full CI remains separate from fast diagnostic runs. No city expansion.

Validation: unit tests cover DAG ordering, missing edges, cycles, duplicate producers, injected failure, verified resume, changed/tampered files, stale outputs and workspace lock. Cross-platform SDK CI exercises the real fast profile and plans. Existing art and Lighting Studio workflows now invoke Core. End-to-end results and repeat validation must be recorded separately in STAGE_VALIDATION.md.

## CI timing and optimization journal

See [CI_OPTIMIZATION.md](CI_OPTIMIZATION.md) for measured baselines, central toolchain provisioning experiments, affected-task and isolation roadmap, and clean-repeat evidence requirements. Central integration owns installation/provisioning; Core continues to own execution and the task graph. A faster diagnostic is not a clean acceptance build.

## Affected task planning (C05a, Core 0.1.5)

```sh
build/gotham-sdk pipeline affected old_01 review EXACT_BASE_COMMIT_SHA
```

Replace EXACT_BASE_COMMIT_SHA with the full 40-character ancestor SHA. Read-only diagnostic compares committed paths to HEAD and propagates known source/input/output changes through the existing graph; reports additional prerequisites and conservative fallbacks. It does not execute tasks or establish that unmapped tasks can be skipped. All profiles retain full_clean_required=true, execution_authorized=false until task-scoped input/environment closure and isolation are proven. SDK CI publishes affected plans; see [ADR-0007](adr/0007-bounded-incremental-pipeline.md) and [CI_OPTIMIZATION](CI_OPTIMIZATION.md).

## Isolated Blender execution (C04b, Core 0.1.6)

For the art/review profiles, optional GOTHAM_ART_WORKERS=1 runs isolated lab/hero serially (4 threads), =2 enables the audited pair after materials (2 threads each). Since EC11, unset also selects isolated serial; old non-isolated default is retired. Core copies only declared inputs to separate disposable source workspaces, checks exact file hashes before/after and publishes only declared outputs; scratch is separate. Art validation depends on both completed tasks. Main goroutine alone persists journal; any worker failure blocks downstream. No broad DAG parallelism, no OS security sandbox, no cache of generated outputs. CI PR uses 2; workflow_dispatch input art_workers=1 provides A/B serial mode. Real Blender CI, clean repeat, quality and measured gain required; see ADR-0008.

Core 0.1.7 correction: subprocess entry point is the verified absolute staged builder path and child PWD matches its staged cwd. Run #80 showed that relative --python with inherited environment could write into the parent checkout. Missing staged outputs correctly blocked packaging. The new adapter-level subprocess fixture exercises both worker settings; actual Blender validation remains separate.

C04b measured decision (30.11.2026): corrected parallel execution passed #81 twice but pair spans 141/232 s exceeded legacy serial #79 123/110 s. Central PR and manual workflow now default to isolated serial 1; parallel 2 remains diagnostic opt-in, local unset unchanged. No domain/SDK source or lock change. Serial CI and clean repeat pending. C05b deferred until environment closure and reproducibility; no new cache or partial execution.


## One hero-lighting diagnostic (S01-13, Core 0.1.8)

Engine/review profiles retain existing hero_godot and hero_compare IDs, dependencies and 12-frame checks; after official captures render adds 12 declared ABBA diagnostic frames and metadata. Quality validator reads these exact files, writes hero-lighting-ab.json and hero-lighting-ab.png; core hashes inputs/outputs through normal journal. Existing visual and Godot artifact directories contain the diagnostic; the integration manifest still records the original 13 evidence hashes including the engine journal. No runtime switch, cached result, new profile or task ID. SDK tests validate declared handoff and independent Python validator. First real CI and same-SHA repeat pending. See ADR-0009 and ICD. #83 isolated serial repeat verified; no further optimization/reuse planned.

## C09a/C09b — component impact (Core 0.1.9)
The existing affected command now includes component_impact. Canonical lock ownership and transitive consumer dependencies, validated workflow inventory and task references, isolated Weather research, unknown/shared paths; hints never authorize a partial run. FULL remains mandatory, existing plan and adapters own inputs/outputs and validators. Invalid contracts report errors; SDK CI rejects them. See COMPONENT_CI and ADR-0015. Tests/clean repeat pending.

## Diagnostic artifact experiment
`GOTHAM_ART_WORKERS=1 GOTHAM_DIAGNOSTIC_STORE=/absolute/private/local/store build/gotham-sdk pipeline incremental old_01 art` runs isolated serial tasks with local artifact lookup. Only lab_blender and hero_blender can reuse verified outputs; remaining tasks run. The separate art-incremental journal ends DIAGNOSTIC_PASS, not TECHNICAL_PASS. Key intentionally includes full source and run identity, so this is not cross-commit or cross-CI reuse. No shared or untrusted store; FULL remains unchanged. Missing/corrupt entries rebuild, corrupt immutable entries require manual replacement. Test and actual timing pending.

### Hierarchical units (ADR-0023)
`gotham pipeline modules old_01 fast EXACT_BASE_SHA` validates the submodule partition and exact dependency graph, compares prior canonical lock/catalog, rejects stale versions and reports transitive diagnostic source keys. No second runner and no task skip. Core binary packages are resolved by the existing central integration adapter, not by a new task executor.

### Asset Compiler v1 (ADR-0024)
Use the existing gotham pipeline plan old_01 art and pipeline run old_01 art, not a second task runner. The central adapter validates the exact task/output inventory and seals an immutable art package. The diagnostic consumer restores verified output files before Blender installation, runs pipeline run old_01 fast, and then the unchanged pipeline run old_01 engine in a clean engine job. No old art journal copied into the current run. Same-checkout/source identity only; no new model generation, no automatic skip of default PR or acceptance paths.

### Scoped candidate packages (ADR-0025, Core 0.1.13)
`GOTHAM_ART_WORKERS=1 GOTHAM_ASSET_TASKS=1 gotham pipeline assets old_01 art` uses the existing run loop, no second executor. Only materials, lab_blender, hero_blender can consult the authenticated registry adapter. Exit 3 = verified clean miss, normal Action runs; any other failure blocks. REUSED_VERIFIED status is distinct from PASS. Fresh art validation and art_package always execute. Journal old_01-art-assets.json is DIAGNOSTIC_PASS, not TECHNICAL_PASS. Full build paths and task graph unchanged. The central CI captures candidate environment and exact task keys; GHCR transport and fresh producer/consumer equivalence still need real manual runs.

GRAC diagnostic CLI is part of the existing Go SDK; see RECURSIVE_ASSET_COMPILER.md. `gotham grac plan|ab|build|pack|unpack|pull` on `world-definition/old_01.assets.json` uses typed recipe graph, local CAS and immutable packs, centimetre Mesh IR v2. The existing CI invokes it as a bounded diagnostic; no default art execution skip yet.


## Current CI profile boundary (EC16/CP02)
Go SDK chooses the profile before provisioning. `ci verify-asset` independently proves cold/warm/import and exact S01 geometry. `art` is the explicit fresh producer, `engine` consumes verified handoff, `review` runs both. Prepared GHCR consumption has distinct receipts; no historical art journal is fabricated. Engine capture/tests remain fresh. Default FULL and APK Release remain transitional fresh producer + engine until separately promoted; missing prepared resource in explicit engine profile blocks rather than invoking Blender. See ADR-0028/0029 and [CURRENT_STATE](CURRENT_STATE.md).

## Content-independent jobs — ADR-0052
The same task runner accepts a bounded JSON job via `pipeline job plan|run|resume MANIFEST`. Each task declares ID, dependencies, input, output, operation and ref for compile_mesh. Allowed operations are explicit adapters, not command strings. Output namespace is `build/jobs/<id>/`; dependency and output checks use existing DAG validation. External input bytes, manifest and SDK binary bind local checkpoint identity; output hashes verify reuse. Fresh disposable GRAC CAS per compile task. No release authorization or arbitrary execution. Legacy `pipeline ... ID MODE` adapter is still needed for historical S01 product checks, not the generic task contract. See [ADR-0052](adr/0052-content-independent-pipeline-contract.md) and [fixture](../sdk/cmd/gotham/testdata/pipeline-contract.job.json).
