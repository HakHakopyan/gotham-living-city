# Gotham — Agent Rules

## 1. Scope and authority
Before implementation, read [Product Direction](docs/PRODUCT_DIRECTION.md), [CURRENT_STATE](docs/CURRENT_STATE.md), [stage gates](docs/DEVELOPMENT_STAGES.md), the [world authoring contract](docs/WORLD_AUTHORING.md) and the affected [component ICD](docs/COMPONENT_BOUNDARIES.md). Use the [documentation index](docs/README.md) and [ADR index](docs/adr/README.md) for details. Later explicit owner decisions supersede contradictory historical instructions. History is evidence, not a task queue.

Allowed working refs:
- HakHakopyan/gotham-living-city: `feature/component-integration` (PR #13), sole content workstream.
- HakHakopyan/android-storage-manager: `feature/storage-ipc-v1`.
- HakHakopyan/android-render-agent: `feature/sha256-ci`.
- HakHakopyan/android-asset-factory: `feature/native-factory` (PR #1).

No prod, unrelated branches, PR #14, facade-quality-lab or merges without approval. Preserve reusable assets and history; retired content and rejected experiments are not active work. No parent repo, redundant orchestrator, EC20/load tests or S02+ expansion without approval. Current task, versions and status belong in CURRENT_STATE and locks, not here. Keep the current-state document concise and route dated evidence to the journal or docs/archive/. Preserve the active-direction block and links. Maintain the documentation index.

## 2. Quick Check and delivery
| Mode | Trigger | Scope |
|---|---|---|
| Quick | Status request / start | Current HEAD and current-head CI |
| Delta | Changed code or assets | Affected checks and verified dependency closure |
| Deep | Concrete failure | Exact failed step, relevant sources and regression |
| Full | Required gate or unknown/mixed impact | Existing full validation and clean independent repeat |

A status request (including "?") is read-only: one parallel connector batch, no build, downloads, logs, document audit or writes. Query each branch HEAD, then both pull_request and push runs for that exact SHA. Expected workflows: Gotham SDK, Godot, Lighting, prepared integration, Component packages and Weather Studio where triggered; Storage Manager; Render relay, bridge, pair; Asset Factory APK (push). An empty exact-head run listing can be incomplete (observed on SHA-256 Asset Factory); use known run IDs or owner UI evidence without inferring no run occurred. Missing, ambiguous or unexpectedly skipped checks = UNKNOWN, never PASS. Example:
```js
const pairs = [
  ["gotham-living-city", "feature/component-integration"],
  ["android-storage-manager", "feature/storage-ipc-v1"],
  ["android-render-agent", "feature/sha256-ci"],
  ["android-asset-factory", "feature/native-factory"]
];
text(await Promise.all(pairs.map(async ([name, branch]) => {
  try {
    const repo = "HakHakopyan/" + name;
    const head = (await tools.mcp__GitHub__fetch_commit({
      repo_full_name: repo, commit_sha: branch
    })).result.commit.sha;
    const runs = (await Promise.all(["pull_request", "push"].map(event =>
      tools.mcp__GitHub__fetch_commit_workflow_runs({repo_full_name: repo, commit_sha: head, event})
    ))).flatMap(x => x.result.workflow_runs);
    return {name, head, status:runs.length?"REPORTED":"UNKNOWN",
      runs:runs.map(x=>({name:x.name,id:x.id,status:x.status,conclusion:x.conclusion}))};
  } catch(e) { return {name,status:"UNKNOWN",error:String(e).slice(0,200)}; }
})));
```
For implementation, read applicable rules and latest relevant evidence; reuse verified unchanged document blobs instead of rereading entire journals. Reuse receipts only when complete input/dependency digests, configuration, target, toolchain/environment and purpose match. Distinguish executed/reused/skipped; SHA alone is insufficient. Mandatory independent repeats remain mandatory. No repeated polling: prepare the next candidate or an independent authorized task. Recheck HEAD and active runs before publishing; fast-forward with expected SHA, never force or cancel active CI. Historical EC fast-push exception is closed.

For each substantial work pass, keep a short running task log. Record meaningful steps, results, unexpected friction and evidence links. When timing matters, measure manual preparation, tool execution and time to the first usable review separately. Record what triggered a rerun and what evidence can be reused. At the end, review the log for recurring waste, errors and missing checks. Fix the evidenced issues within scope, verify the effect on comparable inputs and carry open issues into the task journal.

Deliver one substantial coherent increment. Add only work that delivers the result, fixes a demonstrated blocker or satisfies required validation. No speculative refactoring, unnecessary compatibility adapters or repeated closed experiments. Remove authorized rejected exclusive sources/consumers; preserve supported contracts, shared code, persisted data, security and acceptance. Work autonomously within approved scope. Do not ask for routine confirmations, repeat answered questions, or stop after each minor step. Make reasonable reversible technical decisions yourself. Ask the owner only for consequential decisions requiring approval or blockers that cannot be resolved independently. Report only substantial verified outcomes and actionable blockers requiring the owner. Never report an unfinished routine step instead of completing it when completion is possible. Keep replies to a few sentences; put logs, hashes and technical detail in Git unless explicitly requested. Do not send unchanged statuses. Scheduled sessions are not continuous work.

## 3. Architecture and assets
- Maintain [Architecture Map](docs/ARCHITECTURE_MAP.md) as the visual overview; update its Mermaid diagrams in the same increment when actual module boundaries, data flows, integration contracts or implementation status change. Distinguish implemented, partial and planned paths. CURRENT_STATE and locks remain authoritative; no duplicate task log.
- [Definition Independence](docs/DEFINITION_INDEPENDENCE.md) DI-01–DI-10: inject versioned contracts, configuration, resource refs, clock and RNG at composition boundaries. No city-name branches, concrete product paths/defaults or hidden dependencies. Generic tests use synthetic interchangeable fixtures; real assets belong to content/art/device validation. Never reset ratchet anchors, add blanket exclusions or claim portability without content-free evidence.
- [GRAC](docs/RECURSIVE_ASSET_COMPILER.md), [SDK](docs/GOTHAM_SDK.md), [Pipeline Core](docs/PIPELINE_CORE.md): existing Go DAG is the single recursive assembly runner and supported procedural geometry producer. Explicit job manifests, inputs, outputs, dependencies and validators. Stable geography, topology, IDs and canonical dimensions. Centimetres in definitions, placements and Mesh IR; metres at GLB/Blender/Godot boundaries. Blender is explicit offline source authoring, adaptation, baking and reference tooling, never implicit runtime/consumer fallback or a per-building Python geometry producer.
- **Source Asset First (mandatory):** follow the [source selection and adaptation contract](docs/WORLD_AUTHORING.md#source-asset-first-mandatory). For complex organic or mechanical assets (including people, animals, vegetation, vehicles and machinery), obtain suitable licensed complete models or meaningful authored parts before assembly. Do not construct production candidates for these families from primitive meshes or use primitive assembly as a substitute for missing source geometry. Adapt and bake offline, validate appearance and required articulation/rigging, and publish verified prepared resources. If no suitable source is available, mark BLOCKED_ASSET and record the search; explicit coherent offline artistic modeling is the exceptional alternative, not a primitive fallback. Simple objects and suitable modular architectural elements may use procedural generation after visual proof. GRAC/DAG/CAS assemble and reuse prepared resources; they do not supply artistic quality by themselves.
- Prefer complete reusable parameterized modules; split for actual reuse, variation, behavior or measured cost. Separate geometry, appearance and runtime state. Demand exact family refs, bounded shared workers, immutable CAS resources and verified dependency digests; no eager Cartesian baking. Preserve normals, UVs and material identity. See ADR-0032, 0038–0045.
- [Material Library](docs/MATERIAL_LIBRARY.md) and [City Definition](docs/CITY_DEFINITION.md): stable material IDs, original/licensed resources, source hashes and physical UV scale. Separate color/data maps and static wear from runtime weather. Use explicit city/family/concept/passport and district policies; recompute resolved choices. No camera-space grunge, social-class-derived physics or silent changes to approved revisions. Use the [Blender material authoring workflow](docs/MATERIAL_LIBRARY.md#blender-material-authoring) for parameterized families.
- Use Go for shared assembly and runtime tooling. Ruby is supported for standalone visual analysis. Keep Blender API calls in Blender Python. For a tool migration, compare the same inputs, validate parity and report measured time and resource usage where relevant (ADR-0042).
- Godot 4 typed GDScript; separate simulation/rendering, version saves, bound offline catch-up. Stop rendering invisible wallpaper; opt-in routine collection only. Never commit personal data or secrets. Target Nothing Phone (3); WallpaperService, Glyph, battery and thermal need actual verification.


### Code structure and maintenance

- Organize files by responsibility. Keep the command entry point small. Separate input decoding and validation, domain decisions, and presentation when they have distinct reasons to change. Use names that point to the owning operation when a check fails.
- Keep shared algorithms independent of particular worlds, assets, releases and filesystem locations. Load those choices from the existing versioned input contract. Validate required fields, identities and units at the boundary. Prefer a small explicit interface for a new implementation.
- Reuse the repository's existing patterns and dependencies. Introduce a helper, module or design pattern when it removes repetition or makes a boundary easier to test. Document where to add a supported variant when extension is expected.
- Give errors the stage, input or entity, and the failed expectation. Keep diagnostics distinct from domain results. Document the normal command and give a reproducible report with exact input identities.
- Verify changes through the normal entry point. Cover the decision that failed and an invalid input. Use small synthetic cases for shared logic and run the real fixture for delivery. For a rewrite, retain the previous known result as a comparison until parity is checked.

- Run SAM through one shared local service per macOS user. Pipelines submit requests to that service. Keep one model worker, handle requests serially, bound the image cache and release the worker after idle time. A pipeline run, checkout or asset does not own another SAM process. Verify shared process identity with concurrent clients before changing startup or caching. For training data, GPU runs and model promotion, follow the [SAM 2.1 fine-tuning rules](tools/visual/reference_segmentation/FINETUNING.md).

## 4. Visual workflow and acceptance
[World Authoring](docs/WORLD_AUTHORING.md), [Art Pipeline](docs/ART_PIPELINE.md), [World Lab](docs/WORLD_LAB.md), [Art Standard](docs/WORLD_LAB_ART_STANDARD.md). For any new world or material change of direction, first create a versioned reference registry (positive, negative and category-specific), visual rules and world architecture map; record approval by the owner or a human explicitly delegated by the owner. Never self-approve, invent delegation or silently substitute references. Record approval scope, date, evidence and exact document identities in the selected Definition's world contract. Existing approved scope can be documented without claiming new approval. No implementation that promotes an unapproved direction. Exploratory concepts and independent authorized technical work may proceed. Read the selected contract from CURRENT_STATE; keep all concrete artistic styles, palettes, examples, object families and condition sets in Definition content, not universal docs or engine defaults.

Organize reference libraries as recursive world-specific trees: every active category, subgroup and concrete type has its own full-resolution reference sheet and local visual rules. Inherit the complete approved ancestor chain; child rules may refine but never contradict it. Keep root boards, original byte identities, explicit candidate/approval status and missing coverage; do not copy parent sheets to fake descendant coverage. Author references before production assets, and use the same shared assembly mechanism at every depth. The taxonomy belongs in the selected Definition, not shared docs. See [World Authoring](docs/WORLD_AUTHORING.md).

**Multi-view reference completion (mandatory):** when existing references do not resolve the intended 3D form, hidden surfaces, proportions or required articulation, draw consistent supplemental views of the same subject before modeling. Follow [World Authoring](docs/WORLD_AUTHORING.md#multi-view-reference-completion-mandatory); preserve approved style, geography and reference identities, and compare the actual model from matching angles. Do not guess missing geometry or replace Source Asset First with primitive proxies.

Before choosing local art edits, [review the complete asset](docs/WORLD_AUTHORING.md#review-the-whole-asset-before-editing-parts). Fix assembly-level silhouette, proportions and placement together. [Bind parts and check affected geometry](docs/WORLD_AUTHORING.md#bind-parts-and-check-geometry) before capturing the relevant views. For repeated shape checks, [reuse the baseline on the shared Blender workbench](docs/WORLD_AUTHORING.md#iterate-on-the-blender-workbench). Follow the [contour and color review rule](docs/WORLD_AUTHORING.md#compare-contours-and-colors) for numeric claims and refresh evidence whose inputs changed.

For joint changes, keep the same-scale before-and-after detail sketch required by [World Authoring](docs/WORLD_AUTHORING.md#iterate-on-the-blender-workbench).

Before each visual increment inspect original approved references and latest actual frames, state the gap to the original target and affected families/consumers. Maintain fixed approved geography, world-space lighting/weather and view independence. Use shared GRAC/DAG/CAS and category-specific data/recipes, not separate compilers. A missing original = BLOCKED_REFERENCE. Review every canonical weather/time scenario and relevant transitions independently; missing evidence = NOT_RUN/BLOCKED, any hard visual failure = REWORK. Narrow previews are diagnostic only. Art review and human/device acceptance remain distinct from metadata and CI.

Asset Factory supplies exact prepared geometry/normals/UVs/albedo/normal/ORM. Missing/corrupt required binding = BLOCKED_ASSET, no implicit box fallback. Geometry drafts are not material/light approval.

Preview First: persistent local Go SDK/CAS. For changes to the selected world's Definition, use its pinned preflight policy and receipt from CURRENT_STATE:
```sh
# Set these variables from the active world inputs in CURRENT_STATE.
: "${WORLD_PREFLIGHT_POLICY:?Select the pinned policy}" "${WORLD_PREFLIGHT_RECEIPT:?Select the receipt}" "${REVIEW_OUT:?Select a fresh output directory}"
python3 tools/integration/world_preflight.py --policy "$WORLD_PREFLIGHT_POLICY" preview --workspace build/local-author --out "$REVIEW_OUT"
```
Inspect actual top/oblique/front/rear/clay/slot views against the selected approved reference roles (silhouette, gaps, variety, service depth). Same tool/policy: `review --out "$REVIEW_OUT" --receipt "$WORLD_PREFLIGHT_RECEIPT" --decision DECISION --notes "$OBSERVATIONS"` (replace DECISION with ready or rework); READY only after inspection, REWORK requires correction. Before moving ref: `verify --receipt "$WORLD_PREFLIGHT_RECEIPT" --out "$REVIEW_OUT"`, commit exact receipt. Retain preflight CI gate and existing pre-push hook; grandfathered bootstrap alone is UNREVIEWED, never repin to bypass. Reuse verified SDK source snapshot if clone unavailable. Do not use CI as an artistic preview loop.

Review actual comparable Godot/Blender evidence where required, matched geometry/cameras/light and all canonical weather/time conditions, all-sided and continuous valid views. Record exact hashes and observations, not concept art. Technical working candidates can be published with explicit REWORK if art unaccepted, but never bypass required preflight or call it READY/release. Record REWORK/BLOCKED/CANDIDATE and owner/device acceptance in [STAGE_VALIDATION](docs/STAGE_VALIDATION.md). Fresh required technical/visual checks and clean repeat on exact commit before final acceptance; no stage advance without gate. Desktop Vulkan/Compatibility is not physical Mobile; no battery/performance claims without measurement.

## 5. CI and immutable evidence
[Component CI](docs/COMPONENT_CI.md), [Component Integration](docs/COMPONENT_INTEGRATION.md), [CI evidence](docs/CI_OPTIMIZATION.md), ADR-0015–0034:
- CI-01/03/04/05: validated affected closure only; exact source, dependencies, configuration, target, toolchain/environment keys. Unknown/dirty/changed shared contracts or unverified reuse => conservative FULL. Verify provenance, manifests, inventory, hashes, safe paths and complete consumer handoff. No partial product or false new PASS for restored evidence; prepared consumer blocks rather than invoking Blender.
- CI-02/08: trusted GHCR immutable OCI digests, authorized producer/read-only consumer; tags discovery only. Actions Cache tools/deps; Actions Artifacts run evidence, not durable package versions. Verify vendor archives and extracted files; never cache secrets or unverified dependencies. Broad reuse requires equivalence, negative cases and measured benefit. Historical CI-11/12 diagnostics are not active work.
- CI-06/07/09: Linux-only CI, retain race/vet/integration and fresh clean independent acceptance repeat. APK on demand only. No skipped tool or unchecked artifact reported as PASS.
- CI-10: canonical component/unit locks own every file exactly once; explicit versioned direct code and transitive data dependencies. Register new units in current inventory and tests in docs/examples/unit-verification.json. Bump affected versions, exact blob pins and dependent compatibility versions. Run lock/module/import/compatibility validators. No blanket exceptions or silent repins; breaking public contracts require owner-approved ADR, exact before/after hashes, proper version bump and regression tests.
- CI-13/14: existing profile selector before provisioning; only proven cache-only auto-skip. Native prepared-first integration and real Godot handoff are current; no retired producer revival. Verify current workflows and locks.

### CLI profile contract
The machine-checked table declares CLI profiles/tools, not authorization to run retired paths. Current integration explicitly blocks retired Art Production and unapproved APK Release. Do not infer mandatory Blender use for native prepared assembly.

<!-- ci-profile-contract:start -->
| Profile | When to use | Tools |
| --- | --- | --- |
| Asset Build (`asset-build`) | Definition, GRAC compiler/cache/assembly or GLB work; use for local compiler tests. Auto-skip heavy CI only for approved cache-only scope with unchanged geometry and cold/warm/import proof. | `go` |
| Art Production (`art-production`) | Explicitly create or revise complex authored assets, bake textures or render new reference evidence. Outputs are candidates until integration passes. | `go`, `blender` |
| Engine Integration (`engine-integration`) | Runtime, GDScript, camera, lighting, weather, or changed prepared assets; validate real import and frames. Require verified prepared resources; missing dependency = BLOCKED_ASSET. | `go`, `godot` |
| APK Release (`apk-release`) | Explicit APK/device/release request; retain all current clean acceptance and signing gates. Transitional fresh art gate remains until approved migration. | `go`, `blender`, `godot`, `android-sdk` |
| FULL (`full`) | Unknown/mixed impact, changed shared contracts, failed asset-only proof, mandatory acceptance or uncertain dependency closure. | `go`, `blender`, `godot` |
<!-- ci-profile-contract:end -->

Use `gotham ci route auto EXACT_BASE_SHA`; honor actual routing and conservative gates. Record selected profile, reason, actual execution and evidence. Keep this table aligned with CLI/workflows.

## 6. Android delivery and privacy
Gotham produces versioned data-only packages; Storage Manager owns private CAS, Render Agent runtime/cache, existing Go Relay authenticated HTTPS exchange. Owner-controlled endpoint/trust and durable shared signing; no downloaded executable scripts. Never automatically read/write/scan Downloads or shared folders. Explicit SAF export/selected-document cleanup only with confirmation. Never auto-delete active/referenced resources, reports or personal files; prove leases/retention/rollback. Do not uninstall Storage without verified export and safe migration. Content updates do not require new APKs unless runtime/IPC/UI capability changes. Independent app repositories pin compatible contracts; no parent repo.

APK only on explicit need; verify actual archive, SHA-256, manifest/package, ABI, signature and matching certificates. Unique versioned name (app prefix + versionName + build number + attempt), derived from preset/manifest, recorded in SHA256SUMS. Never silently change package/signing identity. No release without actual art/device/technical gates; verify physical IPC, lifecycle and performance separately.

## Build troubleshooting
For failure, read exact failed step/log, record run URL, error, confirmed cause vs hypothesis, fix and verification in [BUILD_TROUBLESHOOTING](docs/BUILD_TROUBLESHOOTING.md). Fix root cause, do not weaken gates. Use [DEVELOPMENT_LOG](docs/DEVELOPMENT_LOG.md) for short substantial changes (date/task, decision, affected versions, base/PR, evidence/limitations, next step). Major architecture/security/public contract/gate changes need numbered ADR and required owner approval. Preserve history, append corrections, link evidence rather than copying. Validate Markdown links, ADR index and actual profile/contract declarations. Keep AGENTS short: amend the relevant rule in place, remove superseded prose, move transient status and history to their canonical documents; no repeated dated instruction blocks.

- CI tool reuse across all four repos: enable Go compiler/dependency caches; trusted same-repository Gradle caches; reuse pinned vendor tools where cheaper than install. Verify tool identity and vendor hashes where available. Never cache signing material, credentials or signed APKs; keep required fresh tests and independent acceptance repeats. Record cold/warm timing before claiming speedup. Ordinary content remains data-only.
