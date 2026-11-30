# Gotham Recursive Asset Compiler (GRAC) — design, ICD and implementation status

Status: ACCEPTED direction; EC01–EC11 active S01 raw geometry, EC12–EC16 prepared static export and verified consumer pilot. Date: 2026-11-30; PR #13. See [CURRENT_STATE](CURRENT_STATE.md), ADR-0026 through ADR-0029. S01 is the only production target; all other kinds remain future contracts/examples. Sections below preserve the original design intent; explicit current implementation notes govern where proposals differ. Definition/Mesh IR use cm, GLB/Godot metres. Old Python oracle was retired after actual EC09-R; preserve Git history and immutable baseline, not a second generator. Full default migration is not yet complete.

## 1. Scope and ownership

One offline Go compiler integrated into existing Gotham SDK/Pipeline Core, not a second scheduler or definition service. World Definition owns inheritance, typed definition validation and logical references; geometry domain owns Mesh IR, primitive/complex generator semantics and interface validation; Go compiler owns graph planning, recursive assembly, caching and scheduling; central integration owns authenticated GHCR transport; materials own material contracts; render owns Blender adapters and reference renders; quality owns equivalence checks; runtime consumes exported assets and placements. Proposed package boundaries are logical until component lock and ICD changes are approved. No new physical repository, service, Kotlin/JVM or object-specific Python orchestrator. Python/bpy only behind specialized offline Blender adapters; former pure-Python migration oracle removed in EC11, its pinned baseline remains. World Definition v1 remains readable unchanged; introduce versioned v2 schema with explicit migration and no implicit reinterpretation. No arbitrary code/eval in definitions.

## 2. Unified node and dependency model

All levels (primitive, element, assembly, floor, building, vehicle, pedestrian, scene chunk) use a single typed AssetNode, not separate caches by size or kind. A DAG permits many parents per node. Inheritance is separate from composition: parent presets resolve fields and constraints; composition references compiled dependencies with role, mount, placement, ordering and repeat pattern. Reject cross-kind inheritance, unknown fields, missing refs, cycles in either graph, incompatible interfaces, duplicate IDs, unsafe paths and unbounded expansion. Validate all pinned closure metadata before artifact reuse. A placement is not a new model: position, rotation, instance ID, time-varying state belong to placement records; only values actually baked into a resource enter its key. A deterministic seed belongs to generator inputs only when it affects output; never derive seeds from traversal order or run ID. Explicit per-domain contracts distinguish static mesh, skinned mesh, rig, animation, collision, material, texture, scene descriptor and rendered evidence; shared scheduler is not a universal mesh-merge operation.

Illustrative definition (JSON, not current implemented schema):
```json
{
  "schema": 2,
  "units": "cm",
  "id": "floor.office.standard",
  "version": "1.3.0",
  "kind": "assembly",
  "compiler": "mesh.assemble/v1",
  "parameters": {"height_cm":340},
  "parts": [
    {"role":"window","ref":"window.lancet.commercial@1.2.0",
     "mount":"bottom_center","pattern":{"kind":"linear","count":7,
       "start_cm":[-840,0,35],"step_cm":[280,0,0]}},
    {"role":"cornice","ref":"cornice.stone.standard@1.1.0",
     "mount":"bottom_center","transform":{"translation_cm":[0,0,320],"quarter_turns":0}}
  ],
  "outputs":["mesh_ir","interfaces"]
}
```
This example does not encode the actual old_01 recipe; no production definition is changed. Parameter schemas are typed, with unit/range/precision and explicit default rules; centimetres are the sole length unit of GRAC definitions and Mesh IR; normal city dimensions use whole centimetres, fractional centimetres are allowed for faithful legacy geometry. Use explicit unit marker, finite bounded numbers and deterministic encoding. Convert to metres only at export/runtime boundaries. Coordinate convention for intermediate geometry is right-handed +Z up, +Y outward in local facade space, origin/mount explicit; GLB export converts to glTF convention exactly once. Rotation order and mirroring/winding rules are part of the assembly contract. Repeat expansions must be bounded and ordered, can remain compressed in scene descriptors. No global mutable random source.

## 3. Three identities and two-stage resolution

Logical identity = (AssetID, immutable SemVer, variant, output kind/target). Dependency lock maps exact reference to normalized definition, compiler contract and trusted immutable package/content digests. A version already published cannot be changed in-place. A new compiler revision may create a new build identity for the same unmodified definition, but cannot silently replace a release lock. Human version is governance, not the cache lookup algorithm. Parent release version updates when its locked composition changes; unrelated parents pinned to the old child remain reproducible.

BuildKey = SHA-256 of canonical typed recipe: schema/domain tag, output kind, normalized effective relevant fields, generator identity (version + exact source/tool closure), ordered dependency edge records (role, placement/parameters and expected child BuildKeys), target/ABI/format and significant tool environment. Use deterministic encoding (canonical typed JSON with finite numeric centimetres, sorted maps, duplicate-key rejection, UTF-8, array order preserved when semantic; no unframed concatenation). Separate DefinitionKey includes provenance/inheritance chain and version; GeometryKey excludes logical name and material/state/placement unless geometry actually consumes them. Two logical IDs may alias a physical content object only for identical relevant build specs and compatible verified contracts. Whole Git SHA, run ID and unrelated sources are provenance, not key inputs. Source closure must be declared and validated; unknown changes/inputs or incomplete closure force fresh diagnostic or block acceptance.

ContentDigest = SHA-256 of canonical actual payload bytes or canonical sorted file inventory (path, size, hash), distinct from OCI manifest digest. Package digest addresses immutable OCI transport. No circular requirement to know new output bytes to compute a predictive key. Two phases: (1) compute candidate recipe keys from metadata, bottom-up, O(V+E) for unique nodes/edges; (2) resolve trusted mapping from BuildKey to actual ContentDigest/OCI digest, verify exact dependency content closure in manifests. Before publishing a consumer, pin actual dependency digest(s) and validate current selection. For a miss or ambiguous/quarantined child, build/resolve child and validate actual dependency closure before accepting any parent candidate; no parent hit by recipe key alone if actual child mapping cannot be established. A final realized identity can include actual dependency digests; recipe key is only discovery. Distinguish embedded dependencies (baked bytes) and external references (must be available at consumer deployment). Changing a child version in the lock changes only parents which opt into it, transitively; reverse index is derived, not source of truth.

Example: building A and B reference same window W@1.2; W references frame F and glass G. Compute F/G/W keys once in global map, A/B keys separately. Verified whole A self-contained hit -> do not fetch F/G/W payloads. B miss -> reuse W by its key, no F/G payloads if W is self-contained. If W is reference-only, fetch missing external bytes via manifest. If W miss and F/G hits -> only compose W then B. On G update, only consumers whose lock selects new G change, and only output facets depending on G. Existing A remains on old lock unless explicitly upgraded.

## 4. Compiler algorithm and concurrency

Plan all requested roots together. Registry index provides validated metadata, not geometry; memoize key computation by normalized variant/facet. Validate graph using DFS colors or Kahn, bounded expansion, reverse index, no recursive deadlock. Top-down materialization visits whole-node cache first, bottom-up executes missing nodes. Every unique build request has a single in-flight future per key inside process. Bounded worker pools per resource class (CPU, Blender, IO, memory), weighted semaphores; never hold a worker token while awaiting dependencies. Cancellation propagates, failed results not cached, successful independent outputs can be retained; caller cancellation should not invalidate unrelated shared work. Never start multiple Blender processes for every window. Group compatible misses into one invocation if equivalent output and memory bounds proven. Deterministic output ordering independent of execution order.

Proposed Go interfaces (illustrative, not implemented):
```go
type Planner interface { Plan(ctx context.Context, roots []Ref, lock Lock) (Plan, error) }
type Compiler interface {
    Describe(spec ResolvedSpec) (InputContract, error)
    Compile(ctx context.Context, spec ResolvedSpec, deps []VerifiedArtifact, dst Workspace) (OutputSet, error)
}
type Store interface {
    Lookup(ctx context.Context, key BuildKey) (Candidate, error)
    Fetch(ctx context.Context, ref Digest) (VerifiedArtifact, error)
    Publish(ctx context.Context, result VerifiedArtifact) (Digest, error)
}
```
Resolver distinguishes HIT, MISS, REJECTED, QUARANTINED, BLOCKED; receipts record provenance, actual hashes, timings, reason. Core existing scheduler invokes asset graph as bounded task family, uses existing journal/state conventions. No historical PASS copied into current run. Diagnostic mode only before promotion.

Within a run, singleflight by build key; across independent runners GHCR is not a distributed lock. First pilot uses bounded trusted publisher concurrency plus immutable digest uploads, resolve/verify before alias publication and no silent overwrite. Concurrent duplicate builds are acceptable if verified identical, not a correctness failure; different content for same key -> quarantine and reject all dependent candidate reuse until investigated. If distributed dedup is later shown worthwhile, use a real lease with expiry/fencing and compare-and-set registry index or GitHub Actions concurrency per bounded library group; no thousands of per-element jobs, no claim of exactly-once across machines. Consumers read only. A failed registry lookup falls back to fresh compilation if trusted inputs and clean workspace available; corruption never consumed. Partial restoration or incompatible interfaces block.

## 5. Storage and package contract

Three tiers: process map/futures, local CAS (atomic rename from verified staging, immutable objects under content digest, separate recipe-key index), GHCR OCI packages. Existing Actions cache for tools/deps and Actions Artifacts for current evidence, not canonical version registry. Local cache can be disposable. Trusted CI only publishes, least privilege, digest-pinned fetch and validated provenance, path inventory and size bounds. No secrets or credentials in archives. Verify manifest schema, expected output type, full hashes, dependencies and interfaces; reject symlinks, traversal, duplicate entries, oversized/decompression bombs, incompatible generator and unknown formats. GC via reachable locks and retained releases; never delete a referenced immutable artifact; policy/quotas measured before enabling. No physical split of repository needed.

Logical one resource does not imply one GHCR package. Small cheap meshes often cheaper to regenerate locally, or batch into immutable shards/packs by family/format/size with per-member manifest and digest. An immutable indexed pack may serve many keys; download each pack once, verify only trusted manifest + all consumed members. Avoid one HTTP request per window, mutable mega archive and whole-library invalidation. Keep expensive independent buildings, rigs, textures or baked models as standalone packages where measured cost justifies it. Prefer self-contained object package for top-level hit where cost/storage justified; reference-only descriptors for large scenes with shared dependencies. Record payload semantics explicitly, no hidden duplication. An index entry references package digest, member path, member content digest and build key; alias is discovery only. No need to traverse/load every child mesh for self-contained hit, but metadata closure and runtime external dependencies remain verified.

Manifest fields: schema, output kind, logical refs (aliases optional), recipe key, realized dependency lock (role, key, content digest, OCI digest if external), output inventory (path,size,sha256), coordinate/units/format/target/interface versions, compiler/tool closure, producer repository/checkout/run/attempt, deterministic settings, validation evidence, payload_mode=embedded|referenced. Source checkout provenance is never rewritten by consumer. Actual package output may be new current integration metadata, separate from old producer evidence.

## 6. Facets and invalidation

Cache separately: normalized definition; raw mesh geometry; material/texture; assembled geometry; UV/material binding; target export GLB; LOD/collision; rig/skin/animation (typed); reference renders and engine validation evidence. Graph declares exact dependencies per facet. Geometry is material-independent only if generator truly doesn't consume material (e.g. displacement or baked UV are exceptions). Scene placement/weather/time-of-day changes do not invalidate geometry unless baked. Geometry changes invalidate consuming assemblies/exports/visual evidence, but unrelated siblings remain reusable. Material binding changes affect export if embedded; texture changes can leave geometry/assembly unchanged. Camera changes only reference render and dependent comparison. Rebuild necessary consumer packaging, not every source library. Verification/acceptance rules unchanged; never reuse old checks as current execution.

Example table:
- W geometry changes -> W geometry, its selected parent floor and building assemblies, exports, evidence; F/G unchanged unless their own inputs change.
- G material changes -> G material and consumers' material/export/render facets; raw W geometry remains if material independent.
- Move building -> scene descriptor/affected chunk only, same building artifact.
- Change one facade section of one floor -> rebuild that section/floor/building; other floors and other buildings hit.
- New building composed of existing floors -> only building assembly/export, missing resources if any.
- Camera/weather runtime -> affected render/runtime tests; no geometry invalidation unless input closure says otherwise.

## 7. Mesh IR and assembly

Initial debug JSON representation with explicit schema: vertices (local coordinates), polygon indices/winding, surface-slot labels, bounds, mount points, opening/interface profile; optional normals, UVs, tangents, joints/weights only when declared and validated. Preserve face order, slot grouping and orientation when converting; reject NaN/Inf, invalid indices, degenerate faces, invalid transform, incompatible slot or joint mapping. Use canonical binary encoding after measured size/performance, version contract and check roundtrip. Domain generators may produce GLB directly or other typed formats where needed; universal composition accepts typed inputs, not arbitrary mixing of rigs and static meshes. No Python dependency for supported simple geometry (Go primitives and assembly). Existing Blender script contains mesh normal recalculation, world/building-coordinate UV, PBR binding, GLB export and six reference renders; don't reproduce entire Blender. Keep Blender reference export/render until equivalence; optional direct Go glTF export after validation.

old_01 pilot: source recipe currently generates 224 arched openings in 4 sides x 8 rows x 7 bays, with seven dimension tuples; material/glass variant and orientation excluded only from raw geometry where valid. Preserve masonry cap and bay interface: window and shell geometry interdependent. Use local window geometry plus declared opening envelope, transforms to all four sides; avoid duplicated opaque masonry and holes. Existing UV is calculated on assembled coordinates by dominant face normal and physical tile_m, so preserve existing final UV policy, normals, grouping, triangles, canonical dimensions and budget. Do not copy local UV unchanged. Window material slots resolve to WarmWindows/CoolWindows/UnlitWindows at placement/binding; retain current exact assignment and layout. Keep old_01_geometry.py as oracle until migration validated. Do not change runtime, art style, scale or appearance. Cars/people/trees examples only; no new production assets before S01 gate.

## 8. Original incremental implementation plan and gates (historical)

EC01: approve this ICD/ADR, schema/version policy and ownership before code. EC02: versioned World Definition v2 typed node/ref/lock and graph validation; deterministic golden keys and v1 compatibility. EC03: planner and fake compiler/store with shared DAG, top-down hit, bottom-up miss and concurrent dedup; test 100k unique nodes/instances synthetically, no production scene expansion. EC04: local CAS and manifests, corruption tests, atomic writes and receipts, deterministic restart. EC05: Mesh IR and Go primitive/arch/window generator; compare against existing Python oracle, exact topology/coordinate semantics within predeclared tolerances. EC06: declarative floor/facade and building composition, reuse 7 window shapes when proven; preserve UV/normal policy and budget; existing exporter remains. EC07: real cold/warm A/B (same checkout, fresh validation), then controlled single-leaf, placement-only, material-only, camera-only and cross-commit tests; report actual hits/misses, bytes, runner time, geometry and render metrics. EC08: GHCR indexed pack transport with immutable digest, corrupt/missing/quarantine fallback and concurrent publication tests; measured pack sizing. EC09: separate geometry/export/reference render; direct Go GLB optional only after equivalence and Godot checks. EC10: promote bounded default incremental execution only after clean repeat, compatibility/negative tests, measured net benefit and owner acceptance; FULL/explicit APK unchanged.

Mandatory tests: diamond graph W shared by A/B and 100 parallel requests -> one local compile; all roots hit -> zero compiler invocations/child geometry fetches for self-contained package; B miss with shared W hit -> B only; changing W lock invalidates only selected reverse closure; old pinned A still hits; equivalent aliases deduplicate; ordering/canonicalization stable across machines; cycle/missing/version mismatch blocked; stale/corrupt package not consumed; two candidate outputs same key but different hash quarantine; cancellation and racing publish not corrupt; reference-only package missing external deps blocks or rebuilds; source/ABI changes invalidate affected facets; no runtime-state pollution. Compare full assembly mesh/UV/normals/material slots and budgets, GLB decoded structure and actual SHA when deterministic, fresh Godot tests and existing six-frame comparison gates. Separate diagnostic vs acceptance. Do not claim byte equality for nondeterministic Blend/render metadata or visual equivalence without measured metrics and actual image inspection. Measure compiler/task time, restore/verify/network, bytes, unique nodes, expanded placements, hits by facet/tier, duplicate avoided builds, peak RAM and job wall/runner seconds. Full-vs-incremental total cost includes registry traffic. Track in CI_OPTIMIZATION; no performance claim from hypothetical counts.

## 9. Relation to current AC02

AC02 is existing task-level diagnostic transport for materials/lab_blender/hero_blender; it is not the recursive asset compiler and does not prove element-level reuse. Reuse its security/transport/evidence lessons, not its broad task key as future element identity. Existing task-level A/B continues separately. Do not add a competing workflow or change current workflow while checks run. GRAC is the next architectural direction after EC01 review. No source modifications in this draft.


### EC07 unit decision (owner, 30.11.2026)
Centimetres throughout new GRAC definitions, transforms, primitive dimensions and Mesh IR v2. No separate millimetre/micrometre offset. Catalog units=cm required; old draft schema without units is rejected, old mesh cache keys are invalidated by schema and generator source changes. Legacy Python and Godot remain in metres. Fractional centimetres preserve existing geometry; precision of the comparison oracle is not a new city unit. No change to world scale or appearance.

EC09 adapter boundary: existing S01 Blender normal/UV/material/export and reference code shared by legacy entry and diagnostic grac_bridge.py. Diagnostic output isolated under build/grac-blender; export produces GLB + model.blend, render consumes model.blend. No Blender geometry generator invoked on diagnostic path. Do not promote until actual equivalence.

### EC10 diagnostic integration
SDK CI runs actual old_01 cold/warm local CAS, legacy raw geometry comparison, pack/unpack into independent local store. Trusted component-package workflow marker invokes GHCR publication then an independent read-only restore and mesh comparison. Manual Android input grac_reference runs separate Blender material export and reference rendering from Go Mesh IR. All diagnostic, no production replacement or acceptance; legacy FULL unchanged. Owner approval required after measured equivalence.

### EC11 — active implementation supersedes legacy oracle policy
Owner approved removal of old_01_geometry.py and architecture.py after actual EC09-R equivalence. The verified raw mesh baseline lives at tools/blender/old_01.baseline.json, historical code in Git only. Existing Go Core hero_blender adapter compiles GRAC inside disposable verified workspace, Blender consumes Mesh IR for material/export/reference. No Python geometry fallback. Fresh FULL remains mandatory; recursive remote lookup stays diagnostic until further measured promotion. See ADR-0027 and CI_OPTIMIZATION.

### EC12–EC16 — Blender-free assembly target
ADR-0028 supersedes mandatory Blender export for supported prepared static surfaces. Go exporter supports explicit triangles, normals, UV and static PBR including embedded textures. Does not infer material/normal/UV from raw polygons, support rigs or replace reference production. Separate trusted producer from normal consumer; no implicit Blender fallback. Promotion needs real verification.

EC14 pilot packages prepared S01 materials, model GLBs and reference evidence as three independently hashed archives under a single immutable OCI manifest. Current producer source closure is conservative, not global Git SHA. Reference closure is tied to actual model/material hashes. No legacy .blend transferred to ordinary consumer; missing/incompatible package blocks. No historical journal copied.

EC15–EC16: producer explicitly invokes existing offline artwork pipeline and publishes prepared models/materials/references; independent consumer uses immutable registry, skips tool provisioning and Blender tasks and runs fresh preflight and Godot checks. Source miss blocks, not fallback. Controlled benchmark uses existing workflows. First consumer handles complete prepared S01 bundle, not arbitrary independently published subassemblies; Go prepared-surface exporter not yet S01 default.


### Confirmed EC16 result (30.11.2026)
Run 46484324131, exact checkout f1411ea90cf1b69e320ef58620ead104b08f1dc0: trusted fresh producer, publish, independent prepared consumer and fresh Godot handoff/captures PASS. Consumer never installed or ran Blender; restore used immutable digest sha256:b1d897cde0266d57a1b8fc62b16d58d69dc42443cb3970abaff7c28a06f3597d. Current prepared package has three facet hashes but one transport digest; no independent arbitrary subnode GHCR auto-discovery. Go prepared-static exporter exists; S01 raw → prepared binding not yet integrated. No release approval. See [CI_OPTIMIZATION](CI_OPTIMIZATION.md) for measured times and [CURRENT_STATE](CURRENT_STATE.md) for current limits.
